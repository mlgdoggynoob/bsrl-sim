/* botfx.c: harder, more human-like native bots for training (notes/native_bot_level.md, part 2). Every knob is an env var,
 * read once at install; unset / 0 = off, and with every knob off nothing here changes the battle.
 *
 * Which bots: a brawler whose native AI is on (char +0x469) and whose player index is in NB_BOT_MASK (default: all).
 *
 * Human-like skills (fair: only what a player on screen could know):
 *   NB_BOT_GAS=m      keep m tiles inside the safe ring: the AI's own move targets are clamped into it, and a bot in the
 *                     gas or within m tiles of it walks back in
 *   NB_BOT_DODGE=1    an enemy projectile whose path passes the bot within DODGE_R in the next DODGE_T ticks: a side step
 *   NB_BOT_BUSH=1     an enemy seen in the last MEM_TICKS that is now hidden in a bush gets main attacks at its last-seen
 *                     point (in range, ammo ready, no enemy in view, 1 shot per BUSH_GAP ticks, MEM_SHOTS per memory);
 *                     =2 also a "check" shot into a bush in range after CHECK_TICKS without an enemy in view
 *   NB_BOT_MATE=1     the enemy that hit a mate in the last MATE_TICKS: aimed at when in range, approached (to 0.8 x range)
 *                     by a bot above half HP when not
 *   NB_BOT_RETREAT=1  below RETREAT_HP % with an enemy whose range reaches it: walk away (to a bush within 4 tiles when one
 *                     lies away from the enemy) until healed to RETREAT_UNTIL or the enemy is out of reach
 *   NB_BOT_FOCUS=1    the targeted attack goes to the lowest-HP enemy in range when that one is below half HP
 *   NB_BOT_LEAD=f     "native + lead" aim (env.c lead_aim) for the masked bots at frac f, when the command sets no lead
 * Advantages (unfair on purpose):
 *   NB_BOT_DMG=pct    damage dealt x (1 + pct / 100)     NB_BOT_HP=pct      max HP x (1 + pct / 100)
 *   NB_BOT_CHARGE=pct super charge x (1 + pct / 100)    NB_BOT_SPEED=pct   move speed x (1 + pct / 100)
 *   NB_BOT_SEE=1      bush vision: the bush shots use a hidden enemy's true position (no memory needed)
 *   NB_BOT_REPLAN=t   the AI re-plans every t ticks (libg's level rule: level 2 = 20, 3 = 10, 4 = 6). Global (every bot)
 * Profiles: NB_BOT_PROFILE=human | hard | brutal sets a group; an explicit knob overrides it.
 *   human: gas 1, dodge, bush 1, mate, retreat, focus, lead 0.7
 *   hard:  human + dmg 15, hp 15, charge 25, replan 6
 *   brutal: human + dmg 40, hp 40, charge 50, speed 10, see, replan 3
 * NB_BOT_DBG=1 logs per-battle behaviour counters of every native bot (masked or not) every DBG_EVERY battles. */
#include "nbhost.h"
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
#include <math.h>

#define I32(p, o) (*(volatile int32_t *)((uint8_t *)(p) + (o)))
#define U8(p, o) (*(volatile uint8_t *)((uint8_t *)(p) + (o)))
#define MAXP 16
#define TILE 300
#define VIEW_X 4500        /* the client's view box around a brawler (env.c emulate_client_flags INVIEW) */
#define VIEW_Y 3500
#define BUSH_SEEN 900      /* a brawler in a bush is seen from closer than this (env.c emulate_client_flags) */
#define MEM_TICKS 60       /* bush memory: 3 s */
#define MEM_SHOTS 3
#define BUSH_GAP 20        /* 1 shot / s */
#define CHECK_TICKS 60
#define DODGE_T 10         /* ticks ahead */
#define DODGE_R 220        /* units: a brawler's body (~100-150) + a margin */
#define DODGE_STEP 450
#define RETREAT_HP 45      /* %: a player backs off around half HP (low_hp_close starts at 40 %) */
#define RETREAT_UNTIL 80
#define MATE_TICKS 60      /* 3 s */
#define DBG_EVERY 50

/* env.c */
void *env_obj_by_id(void *sim, int id);
int env_bf_chars(void *sim, uint8_t **ch, int *team, int max);   /* per player index: the living brawler (NULL) + team */
int env_bf_safe(void *sim, int *x0, int *y0, int *x1, int *y1);  /* the safe ring in tiles (inclusive), 0: no storm */
int env_bf_bush(void *sim, int x, int y);
int env_bf_walk(void *sim, int x, int y);
void env_bf_move(void *sim, int i, int x, int y);
void env_bf_fire(void *sim, int i, uint8_t *ch, int x, int y);
int env_bf_attacking(int i);
int env_bf_range(uint8_t *ch);
int env_bf_ammo(uint8_t *ch);
int env_bf_projs(void *sim, int32_t *out, int max);              /* rows id, owner, x, y */
void env_bf_lead(uint32_t mask, float frac);
extern Module *g_libg;
void patch_u32(Module *m, uint64_t off, uint32_t v);

static int k_gas = -1, k_dodge, k_bush, k_mate, k_retreat, k_focus, k_dmg, k_hp, k_charge, k_speed, k_see, k_replan, k_dbg;
static float k_lead;
static uint32_t k_mask = 0xffffffffu;
int g_bf_on;   /* any per-bot knob (env.c skips the calls when 0) */

typedef struct { int x, y, tick, shots; } Mem;
static struct {
    int tick, built;
    int hp_done[MAXP], hp_id[MAXP];
    int it_x[MAXP], it_y[MAXP], it_until[MAXP], it_kind[MAXP], it_sent[MAXP];   /* the bot's current intent (a move) */
    int px[MAXP], py[MAXP], ppx[MAXP], ppy[MAXP];                                /* positions this tick and 2 ticks ago */
    Mem mem[MAXP][MAXP];
    int last_shot[MAXP], last_seen_any[MAXP], retreating[MAXP];
    int mate_hit_by[MAXP], mate_hit_tick[MAXP], mate_hit_v[MAXP];   /* per team id (low 4 bits): the last enemy that hit one of it, whom */
    int pj_id[64], pj_x[64], pj_y[64], pj_n;
} B;
static struct { long alive, gas, hits, hits_moving, low, low_away, n_gas, n_dodge, n_bush, n_mate_aim, n_mate_move, n_retreat, n_focus, battles; } D;

static int envi(const char *k, int def) { const char *e = getenv(k); return e && *e ? atoi(e) : def; }
void botfx_install(void) {
    const char *pr = getenv("NB_BOT_PROFILE"); int lvl = 0;
    if (pr && *pr) lvl = !strcmp(pr, "human") ? 1 : !strcmp(pr, "hard") ? 2 : !strcmp(pr, "brutal") ? 3 : -1;
    if (lvl < 0) { LOG("[botfx] NB_BOT_PROFILE=%s ignored (human | hard | brutal)\n", pr); lvl = 0; }
    int h = lvl >= 1;
    k_gas = envi("NB_BOT_GAS", h ? 1 : 0); k_dodge = envi("NB_BOT_DODGE", h); k_bush = envi("NB_BOT_BUSH", h);
    k_mate = envi("NB_BOT_MATE", h); k_retreat = envi("NB_BOT_RETREAT", h); k_focus = envi("NB_BOT_FOCUS", h);
    k_dmg = envi("NB_BOT_DMG", lvl == 2 ? 15 : lvl == 3 ? 40 : 0); k_hp = envi("NB_BOT_HP", lvl == 2 ? 15 : lvl == 3 ? 40 : 0);
    k_charge = envi("NB_BOT_CHARGE", lvl == 2 ? 25 : lvl == 3 ? 50 : 0); k_speed = envi("NB_BOT_SPEED", lvl == 3 ? 10 : 0);
    k_see = envi("NB_BOT_SEE", lvl == 3); k_replan = envi("NB_BOT_REPLAN", lvl == 2 ? 6 : lvl == 3 ? 3 : 0);
    { const char *e = getenv("NB_BOT_LEAD"); k_lead = e && *e ? (float)atof(e) : h ? 0.7f : 0; }
    { const char *e = getenv("NB_BOT_MASK"); if (e && *e) k_mask = (uint32_t)strtoul(e, NULL, 0); }
    k_dbg = envi("NB_BOT_DBG", 0);
    g_bf_on = k_gas > 0 || k_dodge || k_bush || k_mate || k_retreat || k_focus || k_dmg || k_hp || k_charge || k_speed || k_see || k_lead > 0 || k_dbg;
    /* the AI tick 0xb871c8: w23 = the re-plan interval, 0xb87254 csel w23, w11, w9, eq (w11 = the level's 20 / 10 / 6) */
    if (k_replan > 0 && k_replan < 4096) {
        if (*(uint32_t *)((uint8_t *)g_libg->base + 0xb87254) == 0x1a890177) {
            patch_u32(g_libg, 0xb87254, 0x52800017u | ((uint32_t)k_replan << 5));   /* mov w23, #t */
            LOG("[botfx] re-plan interval %d ticks (0xb87254)\n", k_replan);
        } else LOG("[botfx] 0xb87254: unexpected bytes %08x, re-plan left as is\n", *(uint32_t *)((uint8_t *)g_libg->base + 0xb87254));
    }
    if (g_bf_on || k_replan) LOG("[botfx] mask %#x gas %d dodge %d bush %d mate %d retreat %d focus %d lead %.2f | dmg %d hp %d charge %d speed %d see %d replan %d | dbg %d\n",
        k_mask, k_gas, k_dodge, k_bush, k_mate, k_retreat, k_focus, k_lead, k_dmg, k_hp, k_charge, k_speed, k_see, k_replan, k_dbg);
}
static int masked(int i) { return i >= 0 && i < MAXP && ((k_mask >> i) & 1); }
static int is_bot(uint8_t *ch, int i) { return ch && masked(i) && U8(ch, 0x469) && I32(ch, 0x3c4) > 0; }
static int hp_pct(uint8_t *ch) { int mx = I32(ch, 0x3c8); return mx > 0 ? (int)(100LL * I32(ch, 0x3c4) / mx) : 100; }
static double dist(int ax, int ay, int bx, int by) { return hypot((double)(ax - bx), (double)(ay - by)); }
/* what bot b's player would see of brawler c on its screen: the view box, a bush hides beyond BUSH_SEEN unless it attacks */
static int sees(void *sim, uint8_t *b, uint8_t *c, int ci) {
    int bx = I32(b, 0x38), by = I32(b, 0x3c), x = I32(c, 0x38), y = I32(c, 0x3c);
    if (abs(x - bx) > VIEW_X || abs(y - by) > VIEW_Y) return 0;
    return !(env_bf_bush(sim, x, y) && dist(x, y, bx, by) > BUSH_SEEN && !env_bf_attacking(ci));
}
static void dbg_dump(void) {
    if (!k_dbg || !D.battles || D.battles % DBG_EVERY) return;
    double a = D.alive > 0 ? (double)D.alive : 1;
    LOG("[botfx] %ld battles: bot ticks %ld, in gas %.3f, hits %ld (moving %.2f), low-hp-near ticks %ld (moving away %.2f) | "
        "intents gas %ld dodge %ld retreat %ld mate-move %ld; bush shots %ld, mate aims %ld, focus aims %ld\n", D.battles, D.alive,
        D.gas / a, D.hits, D.hits ? (double)D.hits_moving / D.hits : 0, D.low, D.low ? (double)D.low_away / D.low : 0,
        D.n_gas, D.n_dodge, D.n_retreat, D.n_mate_move, D.n_bush, D.n_mate_aim, D.n_focus);
}
void botfx_build(void *sim) {   /* a new battle was built */
    (void)sim; if (!g_bf_on) return;
    if (B.built) { D.battles++; dbg_dump(); }
    memset(&B, 0, sizeof B); B.built = 1;
    for (int t = 0; t < MAXP; t++) B.mate_hit_by[t] = -1;
}
/* intent: a move the bot makes instead of the AI's, until a tick; re-sent every 4 ticks or when the target moves */
static void intent(void *sim, int i, int kind, int x, int y, int until, int tick) {
    int fresh = B.it_until[i] <= tick || B.it_kind[i] != kind;
    if (fresh) { if (kind == 1) D.n_gas++; else if (kind == 2) D.n_dodge++; else if (kind == 3) D.n_retreat++; else D.n_mate_move++; }
    int moved = abs(x - B.it_x[i]) + abs(y - B.it_y[i]) > 150;
    B.it_x[i] = x; B.it_y[i] = y; B.it_until[i] = until; B.it_kind[i] = kind;
    if (fresh || moved || tick - B.it_sent[i] >= 4) { B.it_sent[i] = tick; env_bf_move(sim, i, x, y); }
}
static int walk_near(void *sim, int *x, int *y, int x0, int y0, int x1, int y1) {   /* nearest walkable tile centre in a tile box */
    int tx = *x / TILE, ty = *y / TILE;
    for (int r = 0; r <= 4; r++) for (int dy = -r; dy <= r; dy++) for (int dx = -r; dx <= r; dx++) {
        if (abs(dx) != r && abs(dy) != r) continue;
        int ux = tx + dx, uy = ty + dy; if (ux < x0 || ux > x1 || uy < y0 || uy > y1) continue;
        int wx = ux * TILE + TILE / 2, wy = uy * TILE + TILE / 2;
        if (env_bf_walk(sim, wx, wy)) { *x = wx; *y = wy; return 1; }
    }
    return 0;
}
static int inner_ring(void *sim, int *x0, int *y0, int *x1, int *y1) {   /* the safe ring shrunk by k_gas tiles */
    if (k_gas <= 0 || !env_bf_safe(sim, x0, y0, x1, y1)) return 0;
    int m = k_gas;
    while (m > 0 && (*x1 - *x0 < 2 * m || *y1 - *y0 < 2 * m)) m--;
    *x0 += m; *y0 += m; *x1 -= m; *y1 -= m;
    return 1;
}
/* env.c rec_move: the AI's own move target of a bot -> 1 when changed */
int botfx_move(uint8_t *ch, int i, int *tx, int *ty) {
    if (!g_bf_on || !is_bot(ch, i) || !B.built) return 0;
    if (B.it_until[i] > B.tick) { if (*tx == B.it_x[i] && *ty == B.it_y[i]) return 0; *tx = B.it_x[i]; *ty = B.it_y[i]; return 1; }
    extern void *env_bf_sim(void); void *sim = env_bf_sim(); int x0, y0, x1, y1;
    if (sim && inner_ring(sim, &x0, &y0, &x1, &y1)) {
        int lo_x = x0 * TILE, hi_x = x1 * TILE + TILE - 1, lo_y = y0 * TILE, hi_y = y1 * TILE + TILE - 1;
        if (*tx >= lo_x && *tx <= hi_x && *ty >= lo_y && *ty <= hi_y) return 0;
        int x = *tx < lo_x ? lo_x + TILE / 2 : *tx > hi_x ? hi_x - TILE / 2 : *tx, y = *ty < lo_y ? lo_y + TILE / 2 : *ty > hi_y ? hi_y - TILE / 2 : *ty;
        walk_near(sim, &x, &y, x0, y0, x1, y1); *tx = x; *ty = y; return 1;
    }
    return 0;
}
int botfx_speed(uint8_t *ch, int i, int base) {   /* env.c rec_move: -> the new speed, 0 = unchanged */
    if (k_speed <= 0 || !is_bot(ch, i) || base <= 0) return 0;
    return (int)floor(base * (100.0 + k_speed) / 100 + 0.5);
}
/* env.c my_root, before libg's damage: a = attacker brawler (owner ai) or NULL, v = victim brawler (owner vi) or NULL */
int botfx_damage(uint8_t *a, int ai, uint8_t *v, int vi, int dmg, int proj) {
    if (!g_bf_on || !B.built) return dmg;
    if (v && vi >= 0 && vi < MAXP && a && ai >= 0 && ai < MAXP && I32(a, 0x84) != I32(v, 0x84)) {
        int t = I32(v, 0x84) & 15; B.mate_hit_by[t] = ai; B.mate_hit_tick[t] = B.tick; B.mate_hit_v[t] = vi;
    }
    if (proj && v && vi >= 0 && vi < MAXP && U8(v, 0x469) && dmg > 0) {   /* dbg: was it moving when hit */
        D.hits++; if (abs(B.px[vi] - B.ppx[vi]) + abs(B.py[vi] - B.ppy[vi]) > 20) D.hits_moving++;
    }
    if (k_dmg > 0 && dmg > 0 && a && is_bot(a, ai)) dmg = (int)floor(dmg * (100.0 + k_dmg) / 100 + 0.5);
    return dmg;
}
int botfx_charge(int i, uint8_t *ch, int d) {   /* env.c my_charge: the super charge of player i */
    if (k_charge <= 0 || d <= 0 || !is_bot(ch, i)) return d;
    return (int)floor(d * (100.0 + k_charge) / 100 + 0.5);
}
/* env.c my_skill_block, the AI's targeted main attack (before lead_aim): its aim point */
void botfx_aim(void *sim, uint8_t *ch, int i, int *ax, int *ay) {
    if (!g_bf_on || !(k_mate || k_focus) || !is_bot(ch, i) || !B.built) return;
    uint8_t *c[MAXP]; int team[MAXP], n = env_bf_chars(sim, c, team, MAXP), x = I32(ch, 0x38), y = I32(ch, 0x3c);
    int rng = env_bf_range(ch), best = -1, bhp = 1 << 30;
    if (k_mate) {   /* the enemy that hit a mate */
        int t = I32(ch, 0x84) & 15, e = B.mate_hit_by[t];
        if (e >= 0 && e < n && c[e] && B.mate_hit_v[t] != i && B.tick - B.mate_hit_tick[t] <= MATE_TICKS && team[e] != team[i] &&
            dist(I32(c[e], 0x38), I32(c[e], 0x3c), x, y) <= rng && sees(sim, ch, c[e], e)) {
            *ax = I32(c[e], 0x38); *ay = I32(c[e], 0x3c); D.n_mate_aim++; return;
        }
    }
    if (k_focus) {   /* finish the weakest */
        for (int k = 0; k < n; k++) {
            if (!c[k] || k == i || team[k] == team[i] || hp_pct(c[k]) >= 50) continue;
            if (dist(I32(c[k], 0x38), I32(c[k], 0x3c), x, y) > rng || !sees(sim, ch, c[k], k)) continue;
            if (I32(c[k], 0x3c4) < bhp) { bhp = I32(c[k], 0x3c4); best = k; }
        }
        if (best >= 0 && dist(I32(c[best], 0x38), I32(c[best], 0x3c), *ax, *ay) > 300) { *ax = I32(c[best], 0x38); *ay = I32(c[best], 0x3c); D.n_focus++; }
    }
}
/* env.c pre_snapshot, once per tick */
void botfx_tick(void *sim) {
    if (!g_bf_on || !sim || !B.built) return;
    int tick = I32(sim, 0x10); B.tick = tick;
    uint8_t *c[MAXP]; int team[MAXP], n = env_bf_chars(sim, c, team, MAXP);
    for (int i = 0; i < n; i++) if (c[i]) {   /* positions, 2-tick history */
        if (tick % 2 == 0) { B.ppx[i] = B.px[i]; B.ppy[i] = B.py[i]; }
        B.px[i] = I32(c[i], 0x38); B.py[i] = I32(c[i], 0x3c);
    }
    if (k_lead > 0) env_bf_lead(k_mask, k_lead);
    /* projectiles: velocity from the last tick's position (by id) */
    int32_t pr[64 * 4]; int np = env_bf_projs(sim, pr, 64); int vx[64], vy[64];
    for (int k = 0; k < np; k++) {
        vx[k] = vy[k] = 0;
        for (int j = 0; j < B.pj_n; j++) if (B.pj_id[j] == pr[k * 4]) { vx[k] = pr[k * 4 + 2] - B.pj_x[j]; vy[k] = pr[k * 4 + 3] - B.pj_y[j]; break; }
    }
    for (int k = 0; k < np; k++) { B.pj_id[k] = pr[k * 4]; B.pj_x[k] = pr[k * 4 + 2]; B.pj_y[k] = pr[k * 4 + 3]; }
    B.pj_n = np;
    int r0x, r0y, r1x, r1y, ring = inner_ring(sim, &r0x, &r0y, &r1x, &r1y);
    for (int i = 0; i < n; i++) {
        uint8_t *b = c[i]; if (!b || !U8(b, 0x469)) continue;
        int x = I32(b, 0x38), y = I32(b, 0x3c), rng = env_bf_range(b);
        /* dbg counters (every native bot) */
        D.alive++;
        { int sx0, sy0, sx1, sy1; if (env_bf_safe(sim, &sx0, &sy0, &sx1, &sy1) && (x / TILE < sx0 || x / TILE > sx1 || y / TILE < sy0 || y / TILE > sy1)) D.gas++; }
        int near = -1; double nd = 1e18;
        for (int k = 0; k < n; k++) if (c[k] && k != i && team[k] != team[i] && sees(sim, b, c[k], k)) {
            double d = dist(I32(c[k], 0x38), I32(c[k], 0x3c), x, y); if (d < nd) { nd = d; near = k; } }
        if (hp_pct(b) < RETREAT_HP && near >= 0 && nd <= env_bf_range(c[near]) + 300) {
            D.low++; if (tick % 2 == 0 && dist(x, y, I32(c[near], 0x38), I32(c[near], 0x3c)) > dist(B.ppx[i], B.ppy[i], I32(c[near], 0x38), I32(c[near], 0x3c)) + 10) D.low_away++;
        }
        if (!is_bot(b, i)) continue;
        /* advantages: max HP once per brawler */
        if (k_hp > 0 && B.hp_id[i] != I32(b, 8)) {
            B.hp_id[i] = I32(b, 8); int mx = I32(b, 0x3c8), add = mx * k_hp / 100;
            I32(b, 0x3c8) = mx + add; I32(b, 0x3c4) += add;
        }
        /* memory of the enemies in view */
        for (int k = 0; k < n; k++) if (c[k] && k != i && team[k] != team[i] && sees(sim, b, c[k], k)) {
            Mem *m = &B.mem[i][k]; if (m->tick != tick - 1 || abs(m->x - I32(c[k], 0x38)) > 600) m->shots = 0;
            m->x = I32(c[k], 0x38); m->y = I32(c[k], 0x3c); m->tick = tick; B.last_seen_any[i] = tick;
        }
        int busy = B.it_until[i] > tick;
        /* 1. gas */
        if (ring) {
            int tx = x / TILE, ty = y / TILE;
            if (tx < r0x || tx > r1x || ty < r0y || ty > r1y) {
                int gx = tx < r0x ? r0x : tx > r1x ? r1x : tx, gy = ty < r0y ? r0y : ty > r1y ? r1y : ty;
                int wx = gx * TILE + TILE / 2, wy = gy * TILE + TILE / 2;
                walk_near(sim, &wx, &wy, r0x, r0y, r1x, r1y);
                intent(sim, i, 1, wx, wy, tick + 10, tick); continue;
            } else if (busy && B.it_kind[i] == 1) B.it_until[i] = tick;
        }
        /* 2. dodge */
        if (k_dodge && !(busy && B.it_kind[i] == 1)) {
            for (int k = 0; k < np; k++) {
                int ow = pr[k * 4 + 1]; if (ow < 0 || ow >= n || team[ow] == team[i] || (!vx[k] && !vy[k])) continue;
                double px = x - pr[k * 4 + 2], py = y - pr[k * 4 + 3], vv = (double)vx[k] * vx[k] + (double)vy[k] * vy[k];
                double t = (px * vx[k] + py * vy[k]) / vv; if (t <= 0 || t > DODGE_T) continue;
                double cx = px - vx[k] * t, cy = py - vy[k] * t, cd = hypot(cx, cy); if (cd > DODGE_R) continue;
                double L = sqrt(vv), ux = -vy[k] / L, uy = vx[k] / L;           /* perpendicular, the side the bot already is */
                if (ux * cx + uy * cy < 0) { ux = -ux; uy = -uy; }
                int dx = (int)(x + ux * DODGE_STEP), dy = (int)(y + uy * DODGE_STEP);
                if (!env_bf_walk(sim, dx, dy)) { dx = (int)(x - ux * DODGE_STEP); dy = (int)(y - uy * DODGE_STEP); if (!env_bf_walk(sim, dx, dy)) continue; }
                intent(sim, i, 2, dx, dy, tick + 6, tick); busy = 1; break;
            }
            if (busy && B.it_kind[i] == 2) goto shoot;
        }
        /* 3. retreat */
        if (k_retreat) {
            int hp = hp_pct(b), threat = near >= 0 && nd <= env_bf_range(c[near]) + 300;
            if (hp < RETREAT_HP && threat) B.retreating[i] = 1;
            if (B.retreating[i] && (hp >= RETREAT_UNTIL || !threat)) { B.retreating[i] = 0; if (busy && B.it_kind[i] == 3) B.it_until[i] = tick; }
            if (B.retreating[i] && near >= 0) {
                int ex = I32(c[near], 0x38), ey = I32(c[near], 0x3c); double ax = x - ex, ay = y - ey, al = hypot(ax, ay); if (al < 1) { ax = 1; al = 1; }
                ax /= al; ay /= al;
                int bx = 0, by = 0; double bs = -1e18;
                for (int dy = -4; dy <= 4; dy++) for (int dx = -4; dx <= 4; dx++) {   /* a bush away from the enemy */
                    int wx = (x / TILE + dx) * TILE + TILE / 2, wy = (y / TILE + dy) * TILE + TILE / 2;
                    if (!env_bf_bush(sim, wx, wy) || !env_bf_walk(sim, wx, wy)) continue;
                    double s = (wx - x) * ax + (wy - y) * ay - 0.3 * dist(wx, wy, x, y);
                    if ((wx - x) * ax + (wy - y) * ay >= -150 && s > bs) { bs = s; bx = wx; by = wy; }
                }
                if (bs > -1e17) intent(sim, i, 3, bx, by, tick + 10, tick);
                else { int wx = (int)(x + ax * 900), wy = (int)(y + ay * 900);
                    if (ring) walk_near(sim, &wx, &wy, r0x, r0y, r1x, r1y); else if (!env_bf_walk(sim, wx, wy)) walk_near(sim, &wx, &wy, 0, 0, 1 << 20, 1 << 20);
                    intent(sim, i, 3, wx, wy, tick + 10, tick); }
                goto shoot;
            }
        }
        /* 4. mate */
        if (k_mate && hp_pct(b) > 50) {
            int t = I32(b, 0x84) & 15, e = B.mate_hit_by[t];
            if (e >= 0 && e < n && e != i && c[e] && B.mate_hit_v[t] != i && team[e] != team[i] && tick - B.mate_hit_tick[t] <= MATE_TICKS) {
                int ex = I32(c[e], 0x38), ey = I32(c[e], 0x3c); double d = dist(ex, ey, x, y);
                if (d > rng && d < 3 * VIEW_X) {
                    double f = 0.8 * rng / d; int wx = (int)(ex + (x - ex) * f), wy = (int)(ey + (y - ey) * f);
                    if (!env_bf_walk(sim, wx, wy)) walk_near(sim, &wx, &wy, 0, 0, 1 << 20, 1 << 20);
                    intent(sim, i, 4, wx, wy, tick + 10, tick);
                }
            }
        }
    shoot:
        /* 5. bush shots */
        if ((k_bush || k_see) && tick - B.last_shot[i] >= BUSH_GAP && env_bf_ammo(b) >= 1000 && near < 0) {
            int sx = 0, sy = 0, ok = 0; Mem *pick = NULL;
            for (int k = 0; k < n && !ok; k++) {
                if (!c[k] || k == i || team[k] == team[i]) continue;
                int kx = I32(c[k], 0x38), ky = I32(c[k], 0x3c);
                if (k_see && env_bf_bush(sim, kx, ky) && dist(kx, ky, x, y) <= rng) { sx = kx; sy = ky; ok = 1; break; }
                Mem *m = &B.mem[i][k];
                if (k_bush && m->tick && tick - m->tick <= MEM_TICKS && m->tick != tick && m->shots < MEM_SHOTS &&
                    env_bf_bush(sim, m->x, m->y) && dist(m->x, m->y, x, y) <= rng) { sx = m->x; sy = m->y; ok = 1; pick = m; }
            }
            if (!ok && k_bush >= 2 && tick - B.last_seen_any[i] >= CHECK_TICKS && tick - B.last_shot[i] >= 3 * BUSH_GAP) {
                for (int r = 0; r < 12 && !ok; r++) {
                    unsigned h = (unsigned)(tick * 2654435761u + i * 40503u + r * 2246822519u);
                    int wx = x + (int)(h % (2u * rng + 1)) - rng, wy = y + (int)((h >> 12) % (2u * rng + 1)) - rng;
                    if (dist(wx, wy, x, y) <= rng && dist(wx, wy, x, y) > BUSH_SEEN && env_bf_bush(sim, wx, wy)) { sx = wx; sy = wy; ok = 1; }
                }
            }
            if (ok) { env_bf_fire(sim, i, b, sx, sy); B.last_shot[i] = tick; if (pick) pick->shots++; D.n_bush++; }
        }
    }
}
