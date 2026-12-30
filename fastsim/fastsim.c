/* fastsim: Solo Showdown in plain C, for practice at millions of decisions a second.
 * The real game (engine/) stays the judge: every number comes from its tables (kits.py), rules are fitted to its recordings
 * (python -m fastsim.parity) and a policy trained here is rated on it (python -m fastsim.host).
 *
 * One World = one battle of 10 players on a shipped map, 20 ticks a second, one decision every DT ticks (fs_ticks).
 * A kit is data: a skill row (S_) points at projectile (P_), area (A_), status (T_), unit (U_) and item (I_) rows and the code
 * follows them as the game does: shot -> hit -> area -> status, chain shots, traps, summons, dashes, jumps. UniqueProperty
 * numbers that change a fight are handled by number (special()). Destructible tiles break, so each World has its own map.
 * What a player knows is not the World: perceive() turns what the camera and the bush rule show into tracks with the bot's
 * detector errors (misses, jitter, unknown brawlers) and fs_obs1 reads only those. The same two functions run on a World
 * filled from the real host (fs_fill), so the policy sees the same thing in both. */
#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define NP 10
#define NU 24             /* summons alive in a battle */
#define MPJ 200
#define NAR 72
#define NIT 64
#define MBOX 48
#define MCUBE 64
#define NDOT 5
#define TL 300.0f
#define MAXW 64
#define KE 6
#define KU 3
#define KP 8
#define KA 4
#define KB 4
#define KC 4
#define FE 43
#define FU 9
#define FP 11
#define FA 8
#define FB 6
#define FC 4
#define FS 80
#define NRAY 16
#define FR 4              /* per ray: blocks shots, blocks moves, bush, gas */
#define NPATCH 11         /* tiles around me: blocks moves / bush */
#define NSEE (FS + NRAY * FR + NPATCH * NPATCH * 2 + KE * FE + KU * FU + KP * FP + KA * FA + KB * FB + KC * FC)
#define NORD 8            /* orders on their way: the two before the last one, where they will have taken her */
#define NLATE 4           /* shots waiting for the finger (Pl.slag) */
#define NMV 17            /* per move: what walking that way leads to */
#define FM 6
#define NPUB (NSEE + NORD + NMV * FM)      /* what the policy sees: all of it can be made from BrawlNet's output and the buttons */
#define FV 13
#define NPRIV (9 * FV + 6)                 /* the truth about everyone, for the value function in training only */
#define NOBS (NPUB + NPRIV)
#define NDIR 16
#define NTGT (KE + KU + KB + NDIR)
#define NTERM 8           /* dealt taken healed box cubes kills place win */
#define NSEAT 28          /* floats per seat in fs_reset (kits: Seat) */
#define NST 5             /* what a style changes: how much damage dealt, damage taken, cubes, kills, place count for that player */
#define NHAB 12           /* per enemy: its habits as far as the player saw them (fs_habits, off) */
#define NBK 4             /* fs_tally: her 1st-3rd, 4th-6th, 7th-12th, later shots at the same enemy */
#define PI 3.14159265f

enum { B_SPEED, B_HP, B_CRAD, B_SCH, B_SCHU, B_OCH, B_WPN, B_ULT, B_OWPN, B_OULT, B_GD1, B_GD2, B_UP, B_SPB, B_DMB, B_SHB, B_LOWSP, B_D0, NBR = B_D0 + 20 };
enum { S_KIND, S_DMG, S_PCT, S_NB, S_SPREAD, S_PAT, S_RANGE, S_WAVES, S_WGAP, S_CD, S_CAST, S_RELOAD, S_AMMO, S_PJ, S_PJ2, S_AR, S_AR2, S_ITEM, S_NITEM, S_RITEM, S_UNIT, S_NUNIT, S_MAXUNIT, S_CHSPD, S_CHTYPE, S_CHPUSH, S_SELFST, S_HITST, S_MAXR, S_DUR, S_MSPD, S_MOVE, S_FOLLOW, S_CHARGED, S_STEP, S_KICK, NSK };
enum { P_SPD, P_RAD, P_LOB, P_PC, P_PASS, P_BREAK, P_DS, P_DE, P_C0, P_C1, P_PUSH, P_STUN, P_PSTUN, P_ONE, P_DOT, P_CFT, P_DELAY, P_HEAL, P_LIFE, P_STE, P_STS, P_A1, P_A2, P_CHAIN, P_NCH, P_CHSP, P_CHDIST, P_CHCASE, P_TOENEMY, P_ITEM, P_UNIT, P_HOMS, P_HOMD, P_HOMI, P_HOML, P_BOOM, P_BOUNCE, P_BADD, P_GRAP, P_UP, P_UPV, P_TRAIL, P_CSH, P_CST, P_SC0, P_SC1, P_SLOWT, P_PRE, P_A2P, NPJC };
enum { A_TYPE, A_RAD, A_T, A_DMG, A_PUSH, A_BREAK, A_STE, A_STS, A_TICK, A_DELAY1, A_CHAIN, A_BULLET, A_NB, A_BRANGE, A_ITEM, A_DEAD, A_INNER, A_CV, A_LOS, A_ITEMR, A_INP, A_ANG, A_SAME, NARC };
enum { T_DUR, T_RATE, T_DMG, T_HEAL, T_SLOWA, T_SLOWP, T_SPDA, T_SPDP, T_SHIELD, T_DMGB, T_INVIS, T_CTRL, T_RECV, T_CHG, T_FIRST, NSTC };
enum { U_KIND, U_SPD, U_HP, U_CRAD, U_ASPD, U_ADMG, U_RANGE, U_PJ, U_NBS, U_SPREAD, U_AURA, U_DEATH, U_DECAY, U_LIFE, U_PET, U_PDELAY, NUNC };
enum { I_TRIG, I_AR, I_ARM, I_WAIT, I_LIFE, NITC };
enum { G_KIND, G_CD, G_SK, G_A, G_B, G_C, G_PJ, G_AR, G_ITEM, G_UNIT, G_N, NGDC };
enum { AT_EFFECT, AT_DAMAGE, AT_DOT, AT_STATUS, AT_BULLETS, AT_PUSH, AT_DELAYED, AT_HEALDMG, AT_HOT, AT_BOOST, AT_SMOKE, AT_WALLS, AT_HOTDOT, AT_STUN };
enum { K_SHOTS, K_CHARGE, K_AREA, K_BUFF, K_SHIELD, K_INVIS, K_WW, K_FLYJUMP, K_BLINK, K_MELEE, K_STATUS, K_CHANGE, K_RAPID, K_NONE };
enum { TB_BR, TB_SK, TB_PJ, TB_AR, TB_ST, TB_UN, TB_IT, TB_GD, NTAB };
static const int NCOL[NTAB] = {NBR, NSK, NPJC, NARC, NSTC, NUNC, NITC, NGDC};

typedef struct { int W, H, nspawn, nbox; uint8_t c[MAXW * MAXW]; /* 1 blocks shots, 2 blocks moves, 4 bush, 8 can be destroyed */
    float sx[16], sy[16], bx[MBOX], by[MBOX]; } Map;
typedef struct { uint8_t on, sup, bounce, back; int16_t row, own, src; uint8_t bk; int hitp, hitu; uint64_t hitb; float x, y, vx, vy, left, len, dmg, sch; int t, th, delay, vol; } Pj;   /* src: 0 brawler, 1 + unit slot; vol: volley id (one hit per volley); bk: 1 + which part of her fight with its target it belongs to, 0: not counted */
typedef struct { uint8_t on, sup; int16_t row, own, src, follow; int hit; float x, y, dmg, sch; int t0, until; } Ar;
typedef struct { uint8_t on, sup; int16_t row, own; float x, y, dmg, sch; int t0, trig; } It;
typedef struct { uint8_t on; int16_t row, own; float x, y, vx, vy, hp, mhp, tx, ty; int t0, cd, stun; } Un;
typedef struct { float dmg, heal, chg; int by, next, left, rate, row; } Dot;
typedef struct {                                       /* what stands between the game and the player, fixed per battle and seat */
    float on, known, latn, loc, lat; int kno; uint32_t salt; } Nz;       /* on: BrawlNet's recorded errors times this (0 = none) */
typedef struct {
    int br, alive, rank; float x, y, vx, vy, hp, mhp, ammo, sup, hyp; int cubes, tdmg, tatk, reveal;
    int sk, wave, gap, cast, cd; float aim, adist; uint8_t bsup, side, charged;       /* the attack that is running */
    int act, actuntil, actnext;                                                         /* a lasting super: spin, flight, field */
    int dash, dashsk, dashhitp, dashhitu, dashback; uint64_t dashhitb; float dvx, dvy, dx0, dy0, ddmg; uint8_t air, dsup;
    int kt, stun, silence, ctrl, ctrlby, ctrluntil, hypon, slowu, spdu, shu, dmbu, recvu, invu, csu; float kx, ky, slowa, slowp, spda, spdp, shield, dmb, recv, cs; uint8_t inv;
    Dot dot[NDOT]; int gad, gadcd, nextpj, sp, gears; float gearsh; int shfull, vol, frz; float frzv, held; int imm;
    float acc[NTERM]; int bot; float ease, bskill, bnoise, bagg, bstrafe, bkit; int bdir, bhold, bside; int gast, gasdead;
    int mv, nq, qmv[4], qf[4], qdue[4]; float qa[4], qd[4]; int lastmv, lastf, omv[2], of[2], ot[3]; float bdodge, dmgx, spdx, relx; int slag, ns, sf[NLATE], sdue[NLATE]; float sa[NLATE], sd[NLATE], style[NST], bfix; int bk, at[NP], tl[2][NBK]; Nz nz;       /* omv, of: the orders before the last one; ot: when the last three were given; slag: ticks a shot leaves after the move of its order, s*: those shots; bfix: 1 = this scripted one never changes the side it strafes to; at: her attacks at each enemy, tl: how many of them were fired / hit someone, by NBK */
} Pl;
typedef struct { float x, y, vx, vy, hp, ammo; int cubes, t, tshot; } Mem;         /* a track of an enemy as he was when last seen: place, speed, share of his HP, cubes; shots counted */
typedef struct { float n, mag, side, kxy, kxx, t, sid, rec, app, cxy, cxx, att, near, nm, miss, lx, ll, ux, uy, x0, y0, l0, x1, y1, a1, l1; int t0, due, t1, pad; } Hab;      /* sums behind the habits of one enemy (habits()), the shot of hers he is dealing with (from 0, due), the last look at his course (1) */
typedef struct {
    int map, tick, nalive, over, nbox, gasring, vol; uint32_t rng; Pl p[NP]; Pj pj[MPJ]; Ar ar[NAR]; It it[NIT]; Un u[NU]; float bx[MBOX], by[MBOX], bhp[MBOX];
    float cx[MCUBE], cy[MCUBE]; int con[MCUBE]; Mem mem[NP][NP]; float ab[NP][NTGT], ad[NP][NTGT]; int hipj, hiar, hiit; uint8_t c[MAXW * MAXW]; _Alignas(8) Hab hab[NP][NP];      /* last: a battle has it only with fs_habits(1) */
} World;

static Map *M; static int nM; static float *TB[NTAB]; static int nT[NTAB];
static float MEANHP = 7000; static float BOXHP = 8500, REGEN = 0.13f, CUBEHP = 400, CUBEDMG = 0.10f; static int REGEN_T = 60, GAS0 = 240, GASN = 100;
static int HAB = 0;      /* 1: the habits of every enemy are kept and stand between what the policy sees and the truth */
#define WSZ (offsetof(World, hab) + HAB * sizeof(((World *)0)->hab))
#define NHO (HAB * KE * NHAB)
static float DX[NRAY], DY[NRAY]; static int DT = 4;    /* ticks per decision */
#define ROW(t, i) (TB[t] + (int)(i) * NCOL[t])
#define BR(p) ROW(TB_BR, (p)->br)
static inline uint32_t rnd(World *w) { uint32_t x = w->rng; x ^= x << 13; x ^= x >> 17; x ^= x << 5; return w->rng = x; }
static inline float uf(World *w) { return (rnd(w) >> 8) * (1.0f / 16777216.0f); }
static inline float nf(World *w) { return sqrtf(-2 * logf(uf(w) + 1e-7f)) * cosf(2 * PI * uf(w)); }
static inline float hyp2(float x, float y) { return sqrtf(x * x + y * y); }
static inline float clampf(float v, float a, float b) { return v < a ? a : v > b ? b : v; }
static inline int cell(const World *w, float x, float y) {
    const Map *m = M + w->map; int tx = (int)floorf(x / TL), ty = (int)floorf(y / TL); return tx < 0 || ty < 0 || tx >= m->W || ty >= m->H ? 3 : w->c[ty * m->W + tx]; }
static int los(const World *w, float x0, float y0, float x1, float y1) {
    float dx = x1 - x0, dy = y1 - y0, d = hyp2(dx, dy); int n = (int)(d / 100) + 1;
    for (int i = 1; i < n; i++) if (cell(w, x0 + dx * i / n, y0 + dy * i / n) & 1) return 0; return 1; }
static inline int ring_at(int tick) { int t = tick - GAS0; return t > 0 ? t / GASN : 0; }
static inline float gasm(const World *w, float x, float y) {   /* tiles to the gas edge, < 0 = inside the gas */
    const Map *m = M + w->map; float a = fminf(x, y) / TL, b = fminf(m->W * TL - x, m->H * TL - y) / TL; return fminf(a, b) - w->gasring; }

void fs_ticks(int n) { DT = n; }
static int SHOTS = 0;    /* 1: she notices the attacks of scripted players too. They attack on the first tick of a decision, one before the ones perceive() looks at, so without it their last shot is never "just now" and their bars always look full */
void fs_shots(int on) { SHOTS = on > 0; }
int fs_habits(int on) { HAB = on > 0; return HAB * NHAB; }      /* changes the size of an observation and of a World: before any is made */
int fs_every(void) { return DT; }
void fs_config(float boxhp, float regen, int regen_t, float cubehp, float cubedmg, int gas0, int gasn) {
    BOXHP = boxhp; REGEN = regen; REGEN_T = regen_t; CUBEHP = cubehp; CUBEDMG = cubedmg; GAS0 = gas0; GASN = gasn; }
int fs_sizes(int *o) { int s[] = {NPUB + NHO, NOBS + NHO, NORD, NMV, FM, (int)WSZ, NTGT, NTERM, FS + NRAY * FR + NPATCH * NPATCH * 2, KE, FE, KU, FU, KP, FP, KA, FA, KB, FB, KC, FC, NDIR, NSEAT, FS, NBR, NSK, NPJC, NARC, NSTC, NUNC, NITC, NGDC}; memcpy(o, s, sizeof s); return sizeof s / 4; }
void fs_table(int k, const float *b, int n) { free(TB[k]); TB[k] = malloc(sizeof(float) * (n + 1) * NCOL[k]); memcpy(TB[k], b, sizeof(float) * n * NCOL[k]); nT[k] = n;
    if (k == TB_BR && n) { MEANHP = 0; for (int i = 0; i < n; i++) MEANHP += b[i * NBR + B_HP] / n; } }
void fs_maps(int n) { free(M); M = calloc(n, sizeof(Map)); nM = n; for (int k = 0; k < NRAY; k++) { DX[k] = cosf(k * PI / 8); DY[k] = sinf(k * PI / 8); } }
void fs_map(int i, int W, int H, const uint8_t *c, int ns, const float *sx, const float *sy, int nb, const float *bx, const float *by) {
    Map *m = M + i; m->W = W; m->H = H; memcpy(m->c, c, W * H); m->nspawn = ns; m->nbox = nb;
    memcpy(m->sx, sx, 4 * ns); memcpy(m->sy, sy, 4 * ns); memcpy(m->bx, bx, 4 * nb); memcpy(m->by, by, 4 * nb); }

/* ---------------------------------------------------------------- damage, heal, statuses */
enum { GR_BUSH = 1, GR_REGEN = 2, GR_DMG = 4, GR_SHIELD = 8, GR_RELOAD = 16, GR_GADGET = 32, GR_SUPER = 64 };   /* gears */
enum { SP_AMBUSH = 1, SP_SNAPPY = 2 };                                                                          /* Piper's star powers */
static void area(World *w, int row, int own, int src, float x, float y, float dmg, float sch, int sup, int follow);
static void break_tiles(World *w, float x, float y, float r) {
    const Map *m = M + w->map; int x0 = (int)((x - r) / TL), x1 = (int)((x + r) / TL), y0 = (int)((y - r) / TL), y1 = (int)((y + r) / TL);
    for (int ty = y0 < 1 ? 1 : y0; ty <= y1 && ty < m->H - 1; ty++) for (int tx = x0 < 1 ? 1 : x0; tx <= x1 && tx < m->W - 1; tx++) if (w->c[ty * m->W + tx] & 8) {
        float dx = fmaxf(fabsf((tx + .5f) * TL - x) - TL / 2, 0), dy = fmaxf(fabsf((ty + .5f) * TL - y) - TL / 2, 0); if (dx * dx + dy * dy < r * r) w->c[ty * m->W + tx] = 0; } }
static void drop_cubes(World *w, float x, float y, int n) {
    for (int i = 0; i < MCUBE && n > 0; i++) if (!w->con[i]) { float a = uf(w) * 2 * PI, r = n > 1 ? 250 : 60; w->con[i] = 1;
        w->cx[i] = x + cosf(a) * r; w->cy[i] = y + sinf(a) * r; if (cell(w, w->cx[i], w->cy[i]) & 2) { w->cx[i] = x; w->cy[i] = y; } n--; } }
static inline float x1(float x) { return x > 0 ? x : 1; }      /* a multiplier of the seat row: 0 = not given */
static inline float power(const World *w, const Pl *p) {   /* a brawler's damage multiplier now */
    float m = (1 + CUBEDMG * p->cubes) * x1(p->dmgx); if (p->hypon > w->tick) m *= 1 + BR(p)[B_DMB] / 100; if (p->dmbu > w->tick) m *= 1 + p->dmb / 100; if ((p->gears & GR_DMG) && p->hp < p->mhp * .5f) m *= 1.15f; return m; }
static void charge(World *w, int by, float d, float sch) {
    if (by < 0) return; Pl *q = w->p + by; if (!q->alive) return; q->sup = fminf(1, q->sup + d * sch * ((q->gears & GR_SUPER) ? 1.1f : 1)); if (q->hypon <= w->tick && sch > 0) q->hyp = fminf(1, q->hyp + d * BR(q)[B_OCH]); }
static void hurt(World *w, int v, int by, float d, float sch) {
    Pl *p = w->p + v; if (!p->alive || (p->air && by >= 0) || d <= 0) return;
    if (by >= 0) { float s = 0; if (p->shu > w->tick) s = p->shield; if (p->hypon > w->tick) s = 100 - (100 - s) * (1 - BR(p)[B_SHB] / 100); d *= 1 - fminf(s, 100) / 100; if (p->recvu > w->tick) d *= 1 + p->recv / 100; if (d <= 0) return;
        if (p->csu > w->tick && p->cs > 0) { float a = fminf(d, p->cs); p->cs -= a; d -= a; } if (p->gearsh > 0) { float a = fminf(d, p->gearsh); p->gearsh -= a; d -= a; } }
    p->tdmg = w->tick; if (d > p->hp) d = p->hp; p->hp -= d; p->acc[1] += d; if (by >= 0) { w->p[by].acc[0] += d; charge(w, by, d, sch); }
    if (p->hp <= 0.5f) { p->hp = 0; p->alive = 0; p->gasdead = by < 0; p->rank = w->nalive--; if (by >= 0) w->p[by].acc[5] += 1; drop_cubes(w, p->x, p->y, p->cubes / 3 + 1 > 5 ? 5 : p->cubes / 3 + 1);
        for (int k = 0; k < NU; k++) if (w->u[k].on && w->u[k].own == v) w->u[k].on = 0; for (int k = 0; k < NAR; k++) if (w->ar[k].on && w->ar[k].own == v && w->ar[k].follow) w->ar[k].on = 0; } }
static void heal(Pl *p, float h) { if (!p->alive || h <= 0) return; h = fminf(h, p->mhp - p->hp); if (h <= 0) return; p->hp += h; p->acc[2] += h; }
static void hurt_unit(World *w, int k, int by, float d, float sch) {
    Un *u = w->u + k; if (!u->on) return; if (d > u->hp) d = u->hp; u->hp -= d; charge(w, by, d, sch);
    if (u->hp <= 0.5f) { const float *r = ROW(TB_UN, u->row); int own = u->own; float x = u->x, y = u->y; u->on = 0; if (r[U_DEATH] >= 0) area(w, (int)r[U_DEATH], own, 1 + k, x, y, r[U_ADMG] * power(w, w->p + own), 0, 1, 0); } }
static void hurt_box(World *w, int b, int by, float d) {
    if (w->bhp[b] <= 0) return; if (d > w->bhp[b]) d = w->bhp[b]; w->bhp[b] -= d; if (by >= 0) w->p[by].acc[3] += d;
    if (w->bhp[b] <= 0) drop_cubes(w, w->bx[b], w->by[b], 1); }
static void push(World *w, int v, float sx, float sy, float s, float dead) {   /* the game's knockback: 6 x strength units over 10 ticks, away from (sx, sy); < 0 pulls */
    Pl *p = w->p + v; if (!p->alive || p->air || s == 0) return; float dx = p->x - sx, dy = p->y - sy, d = hyp2(dx, dy); if (d < 1) { dx = 1; dy = 0; d = 1; }
    float l = 6 * s; if (BR(p)[B_CRAD] >= 150) l /= 2; if (l < 0 && -l > d - dead) l = -fmaxf(d - dead, 0); p->kt = 10; p->kx = dx / d * l / 10; p->ky = dy / d * l / 10; p->wave = 0; if (p->dash > 0 && p->dashsk >= 0) p->dash = 0; }
static void stun(World *w, int v, int t) { Pl *p = w->p + v; if (!p->alive || p->air) return; if (w->tick + t > p->stun) p->stun = w->tick + t; p->wave = 0; p->dash = 0; }
static void status(World *w, int v, int by, int row, float mul) {   /* v < 0: nobody */
    if (row < 0 || v < 0) return; Pl *p = w->p + v; if (!p->alive || (p->air && by != v)) return; const float *s = ROW(TB_ST, row); int until = w->tick + (int)s[T_DUR];
    if (s[T_SLOWA] > 0 || (s[T_SLOWP] > 0 && s[T_SLOWP] < 100)) { p->slowa = s[T_SLOWA]; p->slowp = s[T_SLOWP]; p->slowu = until; } if (s[T_SPDA] > 0 || s[T_SPDP] > 0) { p->spda = s[T_SPDA]; p->spdp = s[T_SPDP]; p->spdu = until; }
    if (s[T_SHIELD] > 0) { p->shield = s[T_SHIELD]; p->shu = until; } if (s[T_DMGB] > 0) { p->dmb = s[T_DMGB]; p->dmbu = until; } if (s[T_INVIS] > 0) { p->inv = (uint8_t)s[T_INVIS]; p->invu = until; } if (s[T_RECV] > 0) { p->recv = s[T_RECV]; p->recvu = until; }
    if (s[T_CTRL] == 1) stun(w, v, (int)s[T_DUR]); else if (s[T_CTRL] > 1) { p->ctrl = (int)s[T_CTRL]; p->ctrlby = by; p->ctrluntil = until; }
    if (s[T_DMG] > 0 || s[T_HEAL] > 0) { int rate = s[T_RATE] > 0 ? (int)s[T_RATE] : 20, left = (int)(s[T_DUR] / rate); if (left < 1) left = 1; Dot *q = NULL;
        for (int k = 0; k < NDOT && !q; k++) if (p->dot[k].left > 0 && p->dot[k].row == row && p->dot[k].by == by) q = p->dot + k; int fresh = !q; for (int k = 0; k < NDOT && !q; k++) if (p->dot[k].left <= 0) q = p->dot + k; if (!q) q = p->dot;
        q->row = row; q->by = by; q->rate = rate; q->left = left; q->dmg = s[T_DMG] * mul; q->heal = s[T_HEAL] * mul; q->chg = s[T_CHG] / 100; if (fresh) q->next = w->tick + (s[T_FIRST] > .5f ? 1 : rate); } }

/* ---------------------------------------------------------------- shots, areas, summons, traps */
static int nearest(const World *w, int own, float x, float y, float r, int not) {   /* the nearest enemy brawler of own */
    int b = -1; for (int i = 0; i < NP; i++) { const Pl *p = w->p + i; if (i == own || i == not || !p->alive || p->air) continue; float d = hyp2(p->x - x, p->y - y); if (d < r) { r = d; b = i; } } return b; }
static Pj *emit(World *w, int row, int own, int src, float x, float y, float a, float range, float aimd, float dmg, float sch, int sup, int vol) {
    if (row < 0) return NULL; int s = 0; while (s < MPJ && w->pj[s].on) s++; if (s == MPJ) return NULL; if (s >= w->hipj) w->hipj = s + 1; const float *r = ROW(TB_PJ, row); Pj *q = w->pj + s; float v = r[P_SPD]; int del = 0;
    if (r[P_LOB] > .5f) { float d = clampf(aimd, 100, range); int t = r[P_DELAY] > 0 ? (int)r[P_DELAY] : r[P_CFT] > .5f ? (int)(850 / v) : (int)(d / v); if (t < 1) t = 1; v = d / t; range = d; del = t + (int)r[P_PRE]; }      /* a lob's fuse runs from the throw; constant fly time = 850 units at its speed (host) */
    if (v < 1) v = 1; *q = (Pj){.on = 1, .sup = (uint8_t)sup, .bounce = (uint8_t)r[P_BOUNCE], .row = (int16_t)row, .own = (int16_t)own, .src = (int16_t)src, .x = x, .y = y, .vx = cosf(a) * v, .vy = sinf(a) * v, .left = range, .len = range, .dmg = dmg, .sch = sch, .delay = del, .vol = vol}; return q; }
static int put_item(World *w, int row, int own, float x, float y, float dmg, float sch, int sup) {
    if (row < 0) return -1; int s = 0; while (s < NIT && w->it[s].on) s++; if (s == NIT) return -1; if (s >= w->hiit) w->hiit = s + 1; w->it[s] = (It){1, (uint8_t)sup, (int16_t)row, (int16_t)own, x, y, dmg, sch, w->tick, 0}; return s; }
static void put_unit(World *w, int row, int own, float x, float y, int most) {
    if (row < 0) return; const float *r = ROW(TB_UN, row); int s = -1, n = 0, old = -1; for (int k = 0; k < NU; k++) { Un *u = w->u + k; if (!u->on) { if (s < 0) s = k; } else if (u->own == own && u->row == row) { n++; if (old < 0 || u->t0 < w->u[old].t0) old = k; } }
    if (n >= most && old >= 0) s = old; if (s < 0) return; if (cell(w, x, y) & 2) { x = w->p[own].x; y = w->p[own].y; } float hp = r[U_HP] * (1 + .1f * w->p[own].cubes); w->u[s] = (Un){1, (int16_t)row, (int16_t)own, x, y, 0, 0, hp, hp, x, y, w->tick, 20, 0}; }
static void area_tick(World *w, Ar *q);
static void area(World *w, int row, int own, int src, float x, float y, float dmg, float sch, int sup, int follow) {
    if (row < 0) return; const float *a = ROW(TB_AR, row); int ty = (int)a[A_TYPE]; float R = a[A_RAD], d = dmg > 0 ? dmg : a[A_DMG] * power(w, w->p + own); if (a[A_BREAK] > .5f && ty != AT_DELAYED) break_tiles(w, x, y, R);
    if (ty == AT_DAMAGE || ty == AT_HEALDMG || ty == AT_STUN || ty == AT_PUSH) {
        for (int i = 0; i < NP; i++) { Pl *p = w->p + i; if (i == own || !p->alive) continue; float e = hyp2(p->x - x, p->y - y); if (e > R + BR(p)[B_CRAD] || (a[A_LOS] > .5f && !los(w, x, y, p->x, p->y))) continue;
            if (ty == AT_STUN) stun(w, i, a[A_CV] > 0 ? (int)a[A_CV] : 20); if (ty != AT_PUSH) hurt(w, i, own, a[A_INP] > 0 && e < a[A_INNER] ? d * a[A_INP] : d, sch); if (a[A_PUSH] != 0 && e >= a[A_DEAD]) push(w, i, x, y, a[A_PUSH], a[A_DEAD]); status(w, i, own, (int)a[A_STE], power(w, w->p + own)); }
        if (ty != AT_PUSH) { for (int k = 0; k < NU; k++) if (w->u[k].on && w->u[k].own != own && hyp2(w->u[k].x - x, w->u[k].y - y) < R + 120) hurt_unit(w, k, own, d, sch); for (int b = 0; b < w->nbox; b++) if (w->bhp[b] > 0 && hyp2(w->bx[b] - x, w->by[b] - y) < R + 150) hurt_box(w, b, own, d); }
        if (ty == AT_HEALDMG) { Pl *p = w->p + own; if (hyp2(p->x - x, p->y - y) < R) heal(p, d * .5f); }
    } else if (ty == AT_BULLETS) {
        int n = (int)a[A_NB]; float a0 = a[A_ANG] * PI / 180; int vol = ++w->vol;
        for (int k = 0; k < n; k++) { float g = a0 + 2 * PI * k / n; if (a[A_BULLET] >= 0) emit(w, (int)a[A_BULLET], own, src, x + cosf(g) * (a[A_RAD] <= 400 ? a[A_RAD] : 0), y + sinf(g) * (a[A_RAD] <= 400 ? a[A_RAD] : 0), g, a[A_BRANGE], a[A_BRANGE], d, sch, sup, vol); else put_item(w, (int)a[A_ITEM], own, x + cosf(g) * a[A_ITEMR], y + sinf(g) * a[A_ITEMR], d, sch, sup); }
    }
    if (ty == AT_DOT || ty == AT_STATUS || ty == AT_DELAYED || ty == AT_HOT || ty == AT_BOOST || ty == AT_SMOKE || ty == AT_WALLS || ty == AT_HOTDOT || a[A_CHAIN] >= 0) {
        int s = 0; while (s < NAR && w->ar[s].on) s++; if (s == NAR) return; if (s >= w->hiar) w->hiar = s + 1; int T = ty == AT_DELAYED ? (int)a[A_CV] : ty == AT_WALLS ? 200 : (int)a[A_T]; w->ar[s] = (Ar){1, (uint8_t)sup, (int16_t)row, (int16_t)own, (int16_t)src, (int16_t)follow, 0, x, y, d, sch, w->tick, w->tick + (T < 1 ? 1 : T + (ty == AT_DOT))};
        if (ty == AT_WALLS) { const Map *m = M + w->map; int tx = (int)(x / TL), ty2 = (int)(y / TL); for (int k = -1; k <= 1; k++) for (int j = -1; j <= 1; j++) { int px = tx + j, py = ty2 + k, ok = px > 0 && py > 0 && px < m->W - 1 && py < m->H - 1; if (!ok || (j && k)) continue;
            for (int i = 0; i < NP && ok; i++) if (w->p[i].alive && fabsf(w->p[i].x - (px + .5f) * TL) < 280 && fabsf(w->p[i].y - (py + .5f) * TL) < 280) ok = 0; if (ok && !(w->c[py * m->W + px] & 3)) { w->c[py * m->W + px] = 3 | 8; w->ar[s].hit |= 1 << ((k + 1) * 3 + j + 1); } } }
        else area_tick(w, w->ar + s); } }
static void area_tick(World *w, Ar *q) {
    const float *a = ROW(TB_AR, q->row); int ty = (int)a[A_TYPE], age = w->tick - q->t0; float R = a[A_RAD], mul = power(w, w->p + q->own); Pl *o = w->p + q->own; if (q->follow) { if (q->src > 0) { Un *u = w->u + q->src - 1; if (!u->on) { q->on = 0; return; } q->x = u->x; q->y = u->y; } else { q->x = o->x; q->y = o->y; } }
    if (w->tick >= q->until) { q->on = 0; Ar z = *q;
        if (ty == AT_DELAYED) { if (a[A_BREAK] > .5f) break_tiles(w, z.x, z.y, R); for (int i = 0; i < NP; i++) if (i != z.own && w->p[i].alive && hyp2(w->p[i].x - z.x, w->p[i].y - z.y) < R + 120) { hurt(w, i, z.own, z.dmg, z.sch); push(w, i, z.x, z.y, a[A_PUSH], 0); } for (int b = 0; b < w->nbox; b++) if (w->bhp[b] > 0 && hyp2(w->bx[b] - z.x, w->by[b] - z.y) < R + 150) hurt_box(w, b, z.own, z.dmg); }
        if (ty == AT_WALLS) { const Map *m = M + w->map; int tx = (int)(z.x / TL), ty2 = (int)(z.y / TL); for (int k = 0; k < 9; k++) if (z.hit >> k & 1) { int px = tx + k % 3 - 1, py = ty2 + k / 3 - 1; if (w->c[py * m->W + px] == (3 | 8)) w->c[py * m->W + px] = m->c[py * m->W + px] & 3 ? 0 : m->c[py * m->W + px]; } }
        if (a[A_CHAIN] >= 0) area(w, (int)a[A_CHAIN], z.own, z.src, z.x, z.y, z.dmg, z.sch, z.sup, z.follow); return; }
    if ((ty == AT_DOT || ty == AT_HOTDOT) && age > 0 && age % 20 == (a[A_T] < 45 ? 18 : 0)) {
        for (int i = 0; i < NP; i++) { Pl *p = w->p + i; if (i == q->own || !p->alive) continue; float e = hyp2(p->x - q->x, p->y - q->y); if (e < R + 100 && (a[A_INNER] <= 0 || e > a[A_INNER] - 100) && !(a[A_SAME] > 0 && w->tick < p->imm)) { hurt(w, i, q->own, q->dmg, q->sch); if (a[A_SAME] > 0) p->imm = w->tick + (int)a[A_SAME]; } }
        for (int k = 0; k < NU; k++) if (w->u[k].on && w->u[k].own != q->own && hyp2(w->u[k].x - q->x, w->u[k].y - q->y) < R + 100) hurt_unit(w, k, q->own, q->dmg, q->sch); for (int b = 0; b < w->nbox; b++) if (w->bhp[b] > 0 && hyp2(w->bx[b] - q->x, w->by[b] - q->y) < R + 150) hurt_box(w, b, q->own, q->dmg); }
    if (age % (int)a[A_TICK] == 0) { if (a[A_STE] >= 0) for (int i = 0; i < NP; i++) if (i != q->own && w->p[i].alive && hyp2(w->p[i].x - q->x, w->p[i].y - q->y) < R + 100) status(w, i, q->own, (int)a[A_STE], mul);
        if (a[A_STS] >= 0 && o->alive && hyp2(o->x - q->x, o->y - q->y) < R) status(w, q->own, q->own, (int)a[A_STS], mul); }
    if (ty == AT_HOT && age % 20 == 0 && hyp2(o->x - q->x, o->y - q->y) < R) heal(o, o->mhp * a[A_CV] / 100); if (ty == AT_BOOST && hyp2(o->x - q->x, o->y - q->y) < R) { o->dmb = a[A_CV]; o->dmbu = w->tick + 2; } if (ty == AT_SMOKE && hyp2(o->x - q->x, o->y - q->y) < R) { if (o->invu <= w->tick) o->inv = 1; o->invu = w->tick + 2; } }
static void leap(World *w, int i, int sk, float a, float d, float spd, int ty, int sup, float dmg) {   /* a dash (on the ground) or a jump (over walls, untouchable) */
    Pl *p = w->p + i; int t = (int)ceilf(d / fmaxf(spd, 20)); if (t < 1) t = 1; p->dash = t; p->dashsk = sk; p->dashhitp = 1 << i; p->dashhitu = 0; p->dashhitb = 0; p->dashback = ty == 10; p->dvx = cosf(a) * d / t; p->dvy = sinf(a) * d / t; p->dx0 = p->x; p->dy0 = p->y; p->ddmg = dmg; p->dsup = (uint8_t)sup; p->wave = 0; p->kt = 0;
    p->air = ty == 2 || ty == 3 || ty == 6 || ty == 9 || ty == 11 || ty == 16 || (ty >= 18 && ty <= 20) || ty == 22; }
static void special(World *w, Pj *q, int v) {   /* what a hit does by the shot's UniqueProperty */
    const float *r = ROW(TB_PJ, q->row); Pl *o = w->p + q->own, *p = w->p + v; int up = (int)r[P_UP]; float a = atan2f(p->y - o->y, p->x - o->x), d = hyp2(p->x - o->x, p->y - o->y); if (!p->alive) return;
    if (r[P_GRAP] > .5f) { float l = fmaxf(d - 350, 0); p->kt = 12; p->kx = -cosf(a) * l / 12; p->ky = -sinf(a) * l / 12; stun(w, v, 14); }        /* Gene's hand */
    if (!o->alive || q->src) return;
    if (up == 5) { stun(w, v, d > 1500 ? 30 : 16); leap(w, q->own, -1, a, fmaxf(d - 300, 60), 200, 0, 1, 0); }                                 /* Buzz pulls himself in */
    if (up == 7) p->silence = w->tick + 50;                                                                                                       /* Otis */
    if (up == 12) stun(w, v, (int)r[P_UPV]); if (up == 17) { stun(w, v, 60); }                                                                    /* Willow, Charlie */
    if (up == 13) p->silence = w->tick + 40;                                                                                                      /* Cordelius' realm, as a short silence */
    if (up == 21) { float x = p->x + cosf(a) * 350, y = p->y + sinf(a) * 350; if (!(cell(w, x, y) & 2)) { o->x = x; o->y = y; } else { o->x = p->x - cosf(a) * 350; o->y = p->y - sinf(a) * 350; if (cell(w, o->x, o->y) & 2) { o->x = p->x; o->y = p->y; } } } }   /* Lily */
static void chain(World *w, Pj *q, int hit) {   /* hit: the brawler hit, -1 = a wall, a box or the end of the range */
    const float *r = ROW(TB_PJ, q->row); int row = (int)r[P_CHAIN]; if (row < 0 || q->back) return; float a = atan2f(q->vy, q->vx); int cs = (int)r[P_CHCASE], n = (int)r[P_NCH], vol = ++w->vol; if (n < 1) n = 1;
    if (r[P_BOOM] > .5f) { Pj *z = emit(w, row, q->own, q->src, q->x, q->y, a + PI, 6000, 6000, q->dmg, q->sch, q->sup, vol); if (z) { z->back = 1; if (r[P_PC] < .5f) z->hitp = q->hitp; } return; }
    if (r[P_TOENEMY] > .5f || cs == 1) { if (hit < 0 && !(cs == 1 && r[P_CHSP] > 0)) return;
        if (hit >= 0 && r[P_CHSP] <= 0) { int j = nearest(w, q->own, q->x, q->y, r[P_CHDIST], hit); if (j < 0) return; Pj *z = emit(w, row, q->own, q->src, q->x, q->y, atan2f(w->p[j].y - q->y, w->p[j].x - q->x), r[P_CHDIST], r[P_CHDIST], q->dmg, q->sch, q->sup, vol); if (z) z->hitp = 1 << hit; return; }
        if (hit >= 0) return; }
    if (cs == 0 && hit < 0 && r[P_CHSP] <= 0) return;                                                                                              /* Surge splits on a hit */
    for (int k = 0; k < n; k++) { float g = cs == 0 && r[P_CHSP] <= 0 ? a + (k & 1 ? -PI / 2 : PI / 2) : a + (n > 1 ? r[P_CHSP] * PI / 180 * ((float)k / (n - 1) - .5f) * (cs == 1 ? 1 : n) : 0); Pj *z = emit(w, row, q->own, q->src, q->x, q->y, g, r[P_CHDIST], r[P_CHDIST], q->dmg, q->sch, q->sup, vol); if (z && hit >= 0) z->hitp = 1 << hit; } }
static void finish(World *w, Pj *q, int hit) {   /* the end of a shot: its areas, its trap or summon, its chain */
    const float *r = ROW(TB_PJ, q->row); q->on = 0; Pj z = *q; if (z.back) return; if (r[P_A1] >= 0) area(w, (int)r[P_A1], z.own, z.src, z.x, z.y, z.dmg, z.sch, z.sup, 0); if (r[P_A2] >= 0) area(w, (int)r[P_A2], z.own, z.src, z.x, z.y, z.dmg * r[P_A2P], z.sch, z.sup, 0);
    if (r[P_ITEM] >= 0 && !(z.src == 0 && ROW(TB_SK, BR(w->p + z.own)[z.sup ? B_ULT : B_WPN])[S_ITEM] < -1.5f)) put_item(w, (int)r[P_ITEM], z.own, z.x, z.y, z.dmg, z.sch, z.sup); if (z.src == 0 && z.sup) { const float *b = BR(w->p + z.own); int sk = (int)(z.sup == 2 ? b[B_OULT] : b[B_ULT]); if (sk >= 0) { const float *s = ROW(TB_SK, sk);
        if (s[S_UNIT] >= 0) for (int k = 0; k < (int)s[S_NUNIT]; k++) { float g = 2 * PI * k / s[S_NUNIT]; put_unit(w, (int)s[S_UNIT], z.own, z.x + (s[S_NUNIT] > 1 ? cosf(g) * 250 : 0), z.y + (s[S_NUNIT] > 1 ? sinf(g) * 250 : 0), (int)s[S_MAXUNIT]); }
        if (s[S_NITEM] > 0 && s[S_CHTYPE] == 0) for (int k = 0; k < (int)s[S_NITEM]; k++) { float g = atan2f(z.vy, z.vx) + PI / 2, off = (k - (s[S_NITEM] - 1) / 2) * s[S_RITEM]; put_item(w, (int)s[S_ITEM], z.own, z.x + cosf(g) * off, z.y + sinf(g) * off, s[S_DMG] * power(w, w->p + z.own), z.sch, z.sup); } } }
    chain(w, &z, hit); }
static void hit_player(World *w, Pj *q, int v, float f) {
    const float *r = ROW(TB_PJ, q->row); Pl *o = w->p + q->own, *p = w->p + v; float d = q->dmg * f, before = p->hp; if (q->bk) { o->tl[1][q->bk - 1]++; q->bk = 0; }
    if (!q->src && !q->sup) { const float *s = ROW(TB_SK, BR(o)[B_WPN]); if (s[S_PCT] > 0) d = fmaxf(p->hp * s[S_PCT] / 100, d * .45f); }
    if ((r[P_A1] < 0 || r[P_PC] > .5f) && !(r[P_ITEM] >= 0 && ROW(TB_IT, r[P_ITEM])[I_AR] >= 0 && !(q->src == 0 && ROW(TB_SK, BR(o)[q->sup ? B_ULT : B_WPN])[S_ITEM] < -1.5f))) hurt(w, v, q->own, d, q->sch); if (!q->src && o->alive) { if (r[P_LIFE] > 0) heal(o, (before - p->hp) * r[P_LIFE] / 100); if ((o->sp & SP_SNAPPY) && !q->sup) o->ammo = fminf(3, o->ammo + .4f); status(w, q->own, q->own, (int)r[P_STS], power(w, o)); }
    if (r[P_PUSH] != 0) push(w, v, q->x - q->vx, q->y - q->vy, r[P_PUSH], 0); if (r[P_STUN] > 0) stun(w, v, (int)r[P_STUN]); if (r[P_PSTUN] > 0) { if (p->frz < w->tick) p->frzv = 0; p->frz = w->tick + 60; p->frzv += r[P_PSTUN]; if (p->frzv >= .99f) { p->frzv = 0; stun(w, v, 20); } }
    status(w, v, q->own, (int)r[P_STE], power(w, o)); if (r[P_SLOWT] > .5f && p->alive && p->slowu < w->tick) { } if (r[P_UP] > 0 || r[P_GRAP] > .5f) special(w, q, v); }

/* ---------------------------------------------------------------- attacks, supers, gadgets */
static void wave(World *w, int i) {   /* one wave of the running attack */
    Pl *p = w->p + i; const float *s = ROW(TB_SK, p->sk), *b = BR(p); int sup = p->bsup, k = (int)s[S_KIND], n = (int)s[S_NB], total = (int)s[S_WAVES], done = total - p->wave; float dmg = s[S_DMG] * power(w, p), sch = sup ? b[B_SCHU] : b[B_SCH], rng = s[S_RANGE], a = p->aim; int row = (int)s[S_PJ];
    if (!sup && s[S_CHARGED] > 1) { if (p->charged) { dmg *= s[S_CHARGED]; p->charged = 0; if (s[S_PJ2] >= 0) row = (int)s[S_PJ2]; } }                                     /* Bea's loaded shot */
    else if (s[S_PJ2] >= 0 && total == 1) { if (p->side) row = (int)s[S_PJ2]; p->side ^= 1; }                                                                           /* shots that take turns */
    if (s[S_STEP] > 0) dmg *= 1 + s[S_STEP] * done; if (!sup && s[S_KICK] == 1) { n = 1 + p->side % 4; p->side = (p->side + 1) % 4; }                                              /* Eve's eggs grow, Chester's bells come 1, 2, 3, 4 */
    if (!sup && (b[B_UP] == 14 || b[B_UP] == 54)) dmg *= p->held;                                                                                                     /* Hank's bubble, Angelo's arrow: held longer, hits harder */
    if (!sup && p->nextpj >= 0) { row = p->nextpj; p->nextpj = -1; }
    if (k == K_AREA || k == K_RAPID) { area(w, (int)s[S_AR], i, 0, p->x, p->y, dmg, sch, sup, s[S_FOLLOW] > .5f); if (s[S_AR2] >= 0 && k == K_AREA && sup) area(w, (int)s[S_AR2], i, 0, p->x, p->y, dmg, sch, sup, 0); return; }
    if (k == K_MELEE) { float half = fmaxf(s[S_SPREAD], 60) * PI / 360;
        for (int j = 0; j < NP; j++) { Pl *q = w->p + j; if (j == i || !q->alive) continue; float dx = q->x - p->x, dy = q->y - p->y, d = hyp2(dx, dy); if (d < rng + BR(q)[B_CRAD] && (d < 200 || fabsf(remainderf(atan2f(dy, dx) - a, 2 * PI)) < half) && los(w, p->x, p->y, q->x, q->y)) { hurt(w, j, i, dmg, sch); if (p->held >= 1) push(w, j, p->x, p->y, s[S_CHPUSH], 0); } }
        for (int j = 0; j < NU; j++) if (w->u[j].on && w->u[j].own != i) { float dx = w->u[j].x - p->x, dy = w->u[j].y - p->y; if (hyp2(dx, dy) < rng + 120 && fabsf(remainderf(atan2f(dy, dx) - a, 2 * PI)) < half) hurt_unit(w, j, i, dmg, sch); }
        for (int j = 0; j < w->nbox; j++) if (w->bhp[j] > 0) { float dx = w->bx[j] - p->x, dy = w->by[j] - p->y; if (hyp2(dx, dy) < rng + 150 && fabsf(remainderf(atan2f(dy, dx) - a, 2 * PI)) < half) hurt_box(w, j, i, dmg); } return; }
    if (row >= 0 && ROW(TB_PJ, row)[P_HEAL] > 0) { if (done == 0) heal(p, dmg); dmg = 0; }                                                                          /* Poco heals, he does not hurt */
    float wide = s[S_SPREAD] * PI / 180; int pat = (int)s[S_PAT], lanes = pat == 7 || (n > 1 && wide < .01f && s[S_KICK] != 2); if (pat == 3) wide *= .25f; if (s[S_KICK] == 2) wide = 24 * PI / 180; int vol = ++w->vol, lob = row >= 0 && ROW(TB_PJ, row)[P_LOB] > .5f; float cx = -sinf(a), cy = cosf(a);
    for (int j = 0; j < n; j++) { float aa = a, off = 0, d = p->adist; if (lanes) off = (j - (n - 1) * .5f) * 100; else if (n > 1) aa += wide * ((float)j / (n - 1) - .5f);
        if (total > 1 && wide > .01f && (n == 1 || pat)) aa += (pat == 2 || pat == 6) ? wide * ((float)done / (total - 1) - .5f) * (n == 1 ? 1 : 0) : wide * (uf(w) - .5f) * (n == 1 ? 1 : .3f); if (pat == 22) aa = a + (j ? 1 : -1) * wide * .5f * (1 - (float)done / fmaxf(total - 1, 1)); if (lob && total > 2) d *= .55f + .75f * uf(w);      /* a rain of lobs lands around the aim */
        Pj *z = emit(w, row, i, 0, p->x + cx * off, p->y + cy * off, aa, rng, d, dmg, sch, sup, vol); if (z && !sup && j == 0 && done == 0) z->bk = p->bk; } }
static void start(World *w, int i, int sk, float a, float dist, int sup) {   /* begin a skill; sup: 0 attack, 1 super, 2 hypercharged super, 3 gadget */
    Pl *p = w->p + i; const float *s = ROW(TB_SK, sk), *b = BR(p); int k = (int)s[S_KIND]; float dmg = s[S_DMG] * power(w, p), d = s[S_MAXR] > .5f ? s[S_RANGE] : clampf(dist, 300, s[S_RANGE]), sch = sup ? b[B_SCHU] : b[B_SCH]; if (sup == 3) sch = 0;
    p->held = clampf((w->tick - p->tatk) / 40.0f, b[B_UP] == 14 ? .25f : .1f, 1); p->tatk = w->tick; if (sup < 3 && k != K_INVIS) p->reveal = w->tick + 20; if (p->invu > w->tick && p->inv < 2 && k != K_INVIS && !sup) p->invu = w->tick; status(w, i, i, (int)s[S_SELFST], power(w, p));
    if (k == K_SHOTS || k == K_MELEE || k == K_AREA || k == K_RAPID) { p->sk = sk; p->wave = (int)s[S_WAVES]; p->gap = (int)s[S_CAST]; p->aim = a; p->adist = dist; p->bsup = (uint8_t)sup; if (!sup) p->cd = (int)(s[S_CD] + s[S_CAST] + s[S_WAVES] * s[S_WGAP] * (s[S_WAVES] > 1)); }
    else if (k == K_CHARGE) { int ty = (int)s[S_CHTYPE]; if (s[S_NITEM] > 0) for (int j = 0; j < (int)s[S_NITEM]; j++) { float g = 2 * PI * (j + .5f) / s[S_NITEM]; int q = put_item(w, (int)s[S_ITEM], i, p->x + cosf(g) * s[S_RITEM], p->y + sinf(g) * s[S_RITEM], dmg, sch, sup); if (q >= 0) w->it[q].t0 += j > 1 ? 2 * j - 1 : j; }   /* Piper's bombs go off 22, 23, 25, 27 (29, 31) ticks after the throw */
        if (s[S_AR] >= 0 && ty != 16 && ty != 18 && ty != 27) area(w, (int)s[S_AR], i, 0, p->x, p->y, dmg, sch, sup, s[S_FOLLOW] > .5f); leap(w, i, sk, a, d, s[S_CHSPD], ty, sup, dmg); if (!sup) p->cd = (int)s[S_CD] + p->dash; }
    else if (k == K_BUFF) { if (s[S_AR] >= 0) area(w, (int)s[S_AR], i, 0, p->x, p->y, dmg, sch, sup, 1); }
    else if (k == K_SHIELD) { p->shield = 70; p->shu = w->tick + (int)s[S_DUR]; }
    else if (k == K_INVIS) { p->inv = 1; p->invu = w->tick + (int)s[S_DUR]; }
    else if (k == K_WW) { p->act = sk; p->actuntil = w->tick + (int)s[S_DUR]; p->actnext = w->tick; p->dsup = (uint8_t)sup; }
    else if (k == K_FLYJUMP) leap(w, i, sk, a, fminf(dist, 2600), 54, 11, sup, dmg);
    else if (k == K_BLINK) { float x = p->x + cosf(a) * d, y = p->y + sinf(a) * d; if (s[S_AR] >= 0) area(w, (int)s[S_AR], i, 0, p->x, p->y, dmg, sch, sup, 0); for (int r = 0; r < 8 && (cell(w, x, y) & 2); r++) { x -= cosf(a) * 150; y -= sinf(a) * 150; } if (!(cell(w, x, y) & 2)) { p->x = x; p->y = y; } if (s[S_AR2] >= 0) area(w, (int)s[S_AR2], i, 0, p->x, p->y, dmg, sch, sup, 0); if (dmg > 0) for (int j = 0; j < NP; j++) if (j != i && w->p[j].alive && hyp2(w->p[j].x - p->x, w->p[j].y - p->y) < 700) hurt(w, j, i, dmg, sch); }
    else if (k == K_CHANGE) { p->shield = 45; p->shu = w->tick + 200; heal(p, p->mhp * .3f); } }
static int gadget_ready(const World *w, const Pl *p) { return p->gad >= 0 && ROW(TB_GD, p->gad)[G_KIND] > .5f && w->tick >= p->gadcd; }
static int gadget_useful(const World *w, int i) {   /* ready, and it would do something: Auto Aimer needs a seen enemy in reach */
    const Pl *p = w->p + i; if (!gadget_ready(w, p)) return 0; const float *g = ROW(TB_GD, p->gad); if (g[G_KIND] == 6) return p->nextpj < 0; if (g[G_KIND] != 5 || g[G_C] <= .5f) return 1;
    for (int j = 0; j < NP; j++) { const Mem *q = &w->mem[i][j]; if (j != i && w->tick - q->t <= DT && hyp2(q->x - p->x, q->y - p->y) < g[G_B]) return 1; } return 0; }
static void gadget(World *w, int i, float a, float dist) {
    Pl *p = w->p + i; if (!gadget_ready(w, p)) return; const float *g = ROW(TB_GD, p->gad); int k = (int)g[G_KIND]; float mul = power(w, p);
    if (k == 5 && g[G_C] > .5f) { int j = nearest(w, i, p->x, p->y, g[G_B], -1); if (j < 0) return; emit(w, (int)g[G_PJ], i, 0, p->x, p->y, atan2f(w->p[j].y - p->y, w->p[j].x - p->x), g[G_B], g[G_B], g[G_A] * mul, BR(p)[B_SCH], 0, ++w->vol); }
    else if (k == 5) { int vol = ++w->vol; for (int j = 0; j < (int)g[G_N]; j++) emit(w, (int)g[G_PJ], i, 0, p->x, p->y, 2 * PI * j / g[G_N], fminf(g[G_B], 1500), 900, g[G_A] * mul, 0, 3, vol); }
    else if (k == 1) start(w, i, (int)g[G_SK], a, dist, 3); else if (k == 2) leap(w, i, -1, a, g[G_A], g[G_B], 0, 3, 0);
    else if (k == 3) { Dot *q = p->dot; for (int j = 0; j < NDOT; j++) if (p->dot[j].left <= 0) q = p->dot + j; *q = (Dot){0, p->mhp * g[G_A] / 100, 0, i, w->tick + 5, 20, (int)g[G_B], -2}; }
    else if (k == 4) area(w, (int)g[G_AR], i, 0, p->x, p->y, g[G_A] * mul, 0, 3, 0); else if (k == 6) { if (p->nextpj >= 0) return; if (g[G_PJ] >= 0) p->nextpj = (int)g[G_PJ]; else { p->dmb = 40; p->dmbu = w->tick + 30; } }
    else if (k == 7) { put_unit(w, (int)g[G_UNIT], i, p->x, p->y, 1); put_item(w, (int)g[G_ITEM], i, p->x, p->y, g[G_A] * mul, 0, 3); } else if (k == 8) { p->cs = g[G_A]; p->csu = w->tick + (int)g[G_B]; } else if (k == 9) { p->spdp = g[G_A]; p->spda = 0; p->spdu = w->tick + (int)g[G_B]; }
    p->gadcd = w->tick + (int)(g[G_CD] * ((p->gears & GR_GADGET) ? .85f : 1)); }
static void tally(World *w, int i, float a) {   /* which enemy this attack is meant for: in reach, in the clear, within 900 units of its line; how many she had fired at him before (fs_tally) */
    Pl *p = w->p + i; int b = -1; float bd = 900, ux = cosf(a), uy = sinf(a), R = BR(p)[B_D0] * 3000; p->bk = 0; for (int j = 0; j < NP; j++) { const Pl *q = w->p + j; float dx = q->x - p->x, dy = q->y - p->y, m = fabsf(dy * ux - dx * uy); if (j == i || !q->alive || dx * ux + dy * uy <= 0 || hyp2(dx, dy) > R || m >= bd || !los(w, p->x, p->y, q->x, q->y)) continue; bd = m; b = j; }
    if (b < 0) return; int n = p->at[b]++; p->bk = n < 3 ? 1 : n < 6 ? 2 : n < 12 ? 3 : 4; p->tl[0][p->bk - 1]++; }
static void fire(World *w, int i, int f, float a, float dist) {
    Pl *p = w->p + i; const float *b = BR(p); if (!p->alive || p->stun > w->tick || p->silence > w->tick || p->ctrluntil > w->tick || p->dash > 0) return; int hy = p->hypon > w->tick;
    if (f == 1 && p->cd <= 0 && p->wave <= 0 && p->act < 0) { int sk = (int)(hy && b[B_OWPN] >= 0 ? b[B_OWPN] : b[B_WPN]); if (p->ammo < 1 || sk < 0) return; float m = 1; p->ammo -= 1; if (!p->bot) tally(w, i, a);
        if ((p->sp & SP_AMBUSH) && (cell(w, p->x, p->y) & 4)) m = 1.35f; start(w, i, sk, a, dist, 0); if (m > 1) { p->dmb = fmaxf(p->dmbu > w->tick ? p->dmb : 0, 35); p->dmbu = fmaxf(p->dmbu, w->tick + 2); } if (ROW(TB_SK, sk)[S_CAST] <= 0 && p->wave > 0) { wave(w, i); p->wave--; p->gap = (int)ROW(TB_SK, sk)[S_WGAP] - 1; } }
    else if (f == 2 && p->sup >= 1 && p->wave <= 0) { int sk = (int)(hy && b[B_OULT] >= 0 ? b[B_OULT] : b[B_ULT]); if (sk < 0) return; p->sup = 0; start(w, i, sk, a, dist, hy ? 2 : 1); }
    else if (f == 3) gadget(w, i, a, dist); else if (f == 4 && p->hyp >= 1 && !hy) { p->hyp = 0; p->hypon = w->tick + 100; } }

/* ---------------------------------------------------------------- one tick of the game */
static inline int blocked(const World *w, float x, float y) {   /* a brawler's body is about half a tile wide */
    const float r = 125; return (cell(w, x - r, y - r) | cell(w, x + r, y - r) | cell(w, x - r, y + r) | cell(w, x + r, y + r)) & 2; }
static int slide(const World *w, float *px, float *py, float vx, float vy) {
    float x = *px + vx, y = *py + vy; if (!blocked(w, x, y)) { *px = x; *py = y; return 1; } if (vx != 0 && !blocked(w, x, *py)) { *px = x; return 0; } if (vy != 0 && !blocked(w, *px, y)) *py = y; return 0; }
static void unstick(const World *w, float *px, float *py) { for (int r = 0; r < 14 && blocked(w, *px, *py); r++) for (int k = 0; k < 8; k++) { float x = *px + DX[k * 2] * 75 * (r + 1), y = *py + DY[k * 2] * 75 * (r + 1); if (!blocked(w, x, y)) { *px = x; *py = y; break; } } }
static void land(World *w, int i) {   /* the end of a dash or a jump */
    Pl *p = w->p + i; int air = p->air; p->air = 0; if (air || blocked(w, p->x, p->y)) unstick(w, &p->x, &p->y); if (p->dashsk < 0) return; const float *s = ROW(TB_SK, p->dashsk); int ty = (int)s[S_CHTYPE], sup = p->dsup; float sch = sup == 3 ? 0 : sup ? BR(p)[B_SCHU] : BR(p)[B_SCH];
    if (p->dashback) { float d = hyp2(p->dx0 - p->x, p->dy0 - p->y); if (d > 100) { float a = atan2f(p->dy0 - p->y, p->dx0 - p->x); leap(w, i, p->dashsk, a, d, s[S_CHSPD], ty, sup, p->ddmg); p->dashback = 0; return; } }
    float R = ty == 3 ? 450 : ty == 19 ? 350 : ty == 9 ? 400 : ty == 16 ? 700 : 0; if (R > 0) { for (int j = 0; j < NP; j++) if (j != i && w->p[j].alive && hyp2(w->p[j].x - p->x, w->p[j].y - p->y) < R + 60) { hurt(w, j, i, p->ddmg, sch); if (s[S_CHPUSH] < 0) push(w, j, p->x, p->y, s[S_CHPUSH], 0); else push(w, j, w->p[j].x - p->dvx, w->p[j].y - p->dvy, s[S_CHPUSH], 0); } if (ty == 3) break_tiles(w, p->x, p->y, 300); for (int b = 0; b < w->nbox; b++) if (w->bhp[b] > 0 && hyp2(w->bx[b] - p->x, w->by[b] - p->y) < R + 60) hurt_box(w, b, i, p->ddmg); }
    if (s[S_AR] >= 0 && (ty == 2 || ty == 16 || ty == 18 || (int)s[S_KIND] == K_FLYJUMP)) { int r = (int)s[S_AR]; const float *a = ROW(TB_AR, r); if ((int)s[S_KIND] == K_FLYJUMP && a[A_CHAIN] >= 0) r = (int)a[A_CHAIN]; area(w, r, i, 0, p->x, p->y, p->ddmg, sch, sup, 0); } if (s[S_AR2] >= 0) area(w, (int)s[S_AR2], i, 0, p->x, p->y, p->ddmg, sch, sup, 0); if (ty == 11) status(w, i, i, (int)s[S_HITST], 1); }
static void contacts(World *w, int i) {   /* what a ground dash runs into */
    Pl *p = w->p + i; if (p->air || p->dashsk < 0 || p->ddmg <= 0) return; const float *s = ROW(TB_SK, p->dashsk); int ty = (int)s[S_CHTYPE]; float sch = p->dsup == 3 ? 0 : p->dsup ? BR(p)[B_SCHU] : BR(p)[B_SCH]; if (ty == 1) break_tiles(w, p->x, p->y, 200);
    for (int j = 0; j < NP; j++) { Pl *q = w->p + j; if ((p->dashhitp >> j & 1) || !q->alive || q->air || hyp2(q->x - p->x, q->y - p->y) > 250 + 60) continue; p->dashhitp |= 1 << j; float d = p->ddmg; if (s[S_PCT] > 0) d = fmaxf(q->mhp * s[S_PCT] / 100, d * .3f); hurt(w, j, i, d, sch); if (ty != 12) push(w, j, p->x - p->dvx, p->y - p->dvy, s[S_CHPUSH], 0); }
    for (int k = 0; k < NU; k++) if (w->u[k].on && w->u[k].own != i && !(p->dashhitu >> k & 1) && hyp2(w->u[k].x - p->x, w->u[k].y - p->y) < 300) { p->dashhitu |= 1 << k; hurt_unit(w, k, i, p->ddmg, sch); }
    for (int b = 0; b < w->nbox; b++) if (w->bhp[b] > 0 && !(p->dashhitb >> b & 1) && hyp2(w->bx[b] - p->x, w->by[b] - p->y) < 330) { p->dashhitb |= 1ull << b; hurt_box(w, b, i, p->ddmg); } }
static float speed(const World *w, const Pl *p) {
    const float *b = BR(p); float v = b[B_SPEED] * x1(p->spdx); if (p->hypon > w->tick) v *= 1 + b[B_SPB] / 100; if (p->spdu > w->tick) v = v * (1 + p->spdp / 100) + p->spda; if ((p->gears & GR_BUSH) && (cell(w, p->x, p->y) & 4)) v *= 1.15f; if (p->act >= 0) v += 150; if (p->slowu > w->tick) v = (v - p->slowa) * (1 - p->slowp / 100); if (p->frz > w->tick) v *= 1 - .25f * p->frzv; return fmaxf(v, 60) / 19.2f; }
static void player_tick(World *w, int i) {
    Pl *p = w->p + i; if (!p->alive) { p->vx = p->vy = 0; return; } const Map *m = M + w->map; float ox = p->x, oy = p->y; int st = p->stun > w->tick;
    if (p->dash > 0) { float x = p->x + p->dvx, y = p->y + p->dvy, xm = m->W * TL - 150, ym = m->H * TL - 150; x = clampf(x, 150, xm); y = clampf(y, 150, ym); int ty = p->dashsk >= 0 ? (int)ROW(TB_SK, p->dashsk)[S_CHTYPE] : 0;
        if (!p->air && ty != 1 && ty != 25 && blocked(w, x, y)) { if (!slide(w, &p->x, &p->y, p->dvx, p->dvy) && fabsf(p->x - ox) + fabsf(p->y - oy) < 20) p->dash = 1; } else { p->x = x; p->y = y; if (ty == 1 && !p->air) { contacts(w, i); if (blocked(w, x, y)) { p->x = ox; p->y = oy; p->dash = 1; } } }
        contacts(w, i); if (p->alive && p->dash > 0 && --p->dash == 0) land(w, i); }
    else if (p->kt > 0) { p->kt--; slide(w, &p->x, &p->y, p->kx, p->ky); }
    else if (!st) { float v = speed(w, p), dx = 0, dy = 0; if (p->ctrluntil > w->tick && p->ctrlby >= 0) { Pl *q = w->p + p->ctrlby; dx = q->x - p->x; dy = q->y - p->y; float d = hyp2(dx, dy) + 1; if (p->ctrl == 2) d = -d; dx /= d; dy /= d; } else if (p->mv > 0) { dx = DX[p->mv - 1]; dy = DY[p->mv - 1]; }
        if (p->wave > 0 && ROW(TB_SK, p->sk)[S_MOVE] < .5f) dx = dy = 0; if (dx != 0 || dy != 0) slide(w, &p->x, &p->y, dx * v, dy * v); }
    if (blocked(w, p->x, p->y) && !p->air && p->dash <= 0) unstick(w, &p->x, &p->y); p->vx = p->x - ox; p->vy = p->y - oy; if (p->cd > 0) p->cd--;
    if (p->gears & GR_SHIELD) { if (p->hp < p->mhp) p->shfull = 0; else if (p->gearsh < 900 && ++p->shfull >= 200) { p->gearsh = 900; p->shfull = 0; } }      /* 10 s at full HP bring the shield back (engine gear.c) */
    const float *s = ROW(TB_SK, BR(p)[B_WPN]); if (p->ammo < s[S_AMMO]) p->ammo = fminf(s[S_AMMO], p->ammo + ((p->gears & GR_RELOAD) ? 1.15f : 1) * x1(p->relx) / s[S_RELOAD]);
    if (p->wave > 0 && !st && --p->gap < 0) { int sk = p->sk; wave(w, i); if (p->wave > 0) p->wave--; p->gap = (int)ROW(TB_SK, sk)[S_WGAP] - 1; if (p->wave == 0 && !p->bsup) p->reveal = w->tick + 20; }
    if (p->act >= 0) { const float *z = ROW(TB_SK, p->act); if (w->tick >= p->actuntil) p->act = -1; else if (w->tick >= p->actnext) { p->actnext = w->tick + (int)fmaxf(z[S_WGAP], 4); p->reveal = w->tick + 10; float d = z[S_DMG] * power(w, p), R = z[S_RANGE] * .85f; for (int j = 0; j < NP; j++) if (j != i && w->p[j].alive && hyp2(w->p[j].x - p->x, w->p[j].y - p->y) < R + 100) hurt(w, j, i, d, BR(p)[B_SCHU]); for (int b = 0; b < w->nbox; b++) if (w->bhp[b] > 0 && hyp2(w->bx[b] - p->x, w->by[b] - p->y) < R + 150) hurt_box(w, b, i, d); } }
    if (!p->air) for (int c = 0; c < MCUBE; c++) if (w->con[c] && fabsf(w->cx[c] - p->x) < 260 && hyp2(w->cx[c] - p->x, w->cy[c] - p->y) < 260) { w->con[c] = 0; p->cubes++; p->mhp += CUBEHP; p->hp += CUBEHP; p->acc[4] += 1; }
    for (int k = 0; k < NDOT; k++) if (p->dot[k].left > 0 && w->tick >= p->dot[k].next) { Dot *q = p->dot + k; q->left--; q->next += q->rate; if (q->dmg > 0) hurt(w, i, q->by, q->dmg, q->by >= 0 ? BR(w->p + q->by)[B_SCH] * q->chg : 0); if (q->heal > 0) heal(p, q->heal); if (!p->alive) return; }
    float g = gasm(w, p->x, p->y); if (g < 0) { p->gast++; if (w->tick % 20 == 0) { float s2 = p->gast / 20.0f, pc = .20f + (s2 > 5 ? (s2 - 5) * .05f : 0); hurt(w, i, -1, p->mhp * pc, 0); } } else p->gast = 0;
    if (p->alive && w->tick % 20 == 0 && p->hp < p->mhp && w->tick - p->tdmg > REGEN_T && w->tick - p->tatk > REGEN_T) heal(p, p->mhp * REGEN * ((p->gears & GR_REGEN) ? 1.5f : 1)); }
static void unit_tick(World *w, int k) {
    Un *u = w->u + k; const float *r = ROW(TB_UN, u->row); int kind = (int)r[U_KIND], age = w->tick - u->t0; float ox = u->x, oy = u->y; Pl *o = w->p + u->own;
    if (r[U_DECAY] > 0) { u->hp -= u->mhp * r[U_DECAY]; if (u->hp <= 0) { hurt_unit(w, k, u->own, 1, 0); u->on = 0; return; } } if (r[U_LIFE] > 0 && age > r[U_LIFE]) { if (r[U_PET] >= 0) { float x = u->x, y = u->y; int own = u->own; u->on = 0; for (int j = 0; j < 3; j++) put_unit(w, (int)r[U_PET], own, x + 100 * j - 100, y, 6); return; } u->on = 0; return; }
    if (age == 1 && r[U_AURA] >= 0) area(w, (int)r[U_AURA], u->own, 1 + k, u->x, u->y, 0, 0, 1, 1); if (kind == 0 && r[U_PET] >= 0 && r[U_LIFE] <= 0 && age % (int)fmaxf(r[U_PDELAY], 60) == 10) put_unit(w, (int)r[U_PET], u->own, u->x + 200, u->y, 3); if (u->cd > 0) u->cd--;
    if (kind == 3) return; int e = -1; float ed = kind == 0 ? r[U_RANGE] : 3600; if ((w->tick + k) % 3 == 0 || kind == 0) { for (int j = 0; j < NP; j++) { Pl *q = w->p + j; if (j == u->own || !q->alive || q->air || (q->invu > w->tick)) continue; if ((cell(w, q->x, q->y) & 4) && w->tick >= q->reveal && hyp2(q->x - u->x, q->y - u->y) > 900) continue; float d = hyp2(q->x - u->x, q->y - u->y); if (d < ed) { ed = d; e = j; } }
        if (e >= 0) { u->tx = w->p[e].x; u->ty = w->p[e].y; } else { u->tx = o->x; u->ty = o->y; }
        if (e >= 0 && u->cd <= 0 && u->hp > 0) { Pl *q = w->p + e; float a = atan2f(q->y - u->y, q->x - u->x), dmg = r[U_ADMG] * (1 + CUBEDMG * o->cubes) * x1(o->dmgx), sch = BR(o)[B_SCHU];
            if (r[U_PJ] >= 0 && ed < r[U_RANGE] && (ROW(TB_PJ, r[U_PJ])[P_LOB] > .5f || los(w, u->x, u->y, q->x, q->y))) { int n = (int)r[U_NBS], vol = ++w->vol; for (int j = 0; j < n; j++) emit(w, (int)r[U_PJ], u->own, 1 + k, u->x, u->y, a + (n > 1 ? r[U_SPREAD] * PI / 180 * ((float)j / (n - 1) - .5f) : 0), r[U_RANGE], ed, dmg, sch, 1, vol); u->cd = (int)r[U_ASPD]; }
            else if (r[U_PJ] < 0 && ed < fmaxf(r[U_RANGE], 250) && dmg > 0) { u->cd = (int)r[U_ASPD]; if (r[U_DEATH] >= 0) { hurt_unit(w, k, u->own, 1e9f, 0); return; } hurt(w, e, u->own, dmg, sch); } } }
    if (r[U_SPD] > 0) { float dx = u->tx - u->x, dy = u->ty - u->y, d = hyp2(dx, dy); if (d > (kind == 2 ? r[U_RANGE] * .6f : 200)) { dx /= d; dy /= d; if (!slide(w, &u->x, &u->y, dx * r[U_SPD], dy * r[U_SPD])) { float s = (k & 1) ? 1 : -1; slide(w, &u->x, &u->y, -dy * s * r[U_SPD], dx * s * r[U_SPD]); } } }
    u->vx = u->x - ox; u->vy = u->y - oy; }
static void item_tick(World *w, It *q) {
    const float *r = ROW(TB_IT, q->row); int age = w->tick - q->t0, go = 0; if (age < r[I_ARM]) return; if (q->trig) go = w->tick >= q->trig; else if (r[I_LIFE] > 0 && age >= r[I_ARM] + r[I_LIFE]) go = 1; else if (r[I_TRIG] > 0) for (int i = 0; i < NP; i++) if (i != q->own && w->p[i].alive && !w->p[i].air && hyp2(w->p[i].x - q->x, w->p[i].y - q->y) < r[I_TRIG] + 100) { if (r[I_WAIT] > 0) q->trig = w->tick + (int)r[I_WAIT]; else go = 1; break; }
    if (go) { It z = *q; q->on = 0; area(w, (int)r[I_AR], z.own, 0, z.x, z.y, z.dmg, z.sch, z.sup, 0); } else if (age > 1200) q->on = 0; }
static void shot_tick(World *w, Pj *q) {
    const float *r = ROW(TB_PJ, q->row); float v = fmaxf(hyp2(q->vx, q->vy), .01f); q->t++;
    if (r[P_LOB] > .5f) { if (q->left > 0) { float st = fminf(v, q->left); q->x += q->vx / v * st; q->y += q->vy / v * st; q->left -= st; } if (q->left <= 0 && q->t >= q->delay) finish(w, q, -1); return; }
    if (q->back) { Pl *o = w->p + q->own; float dx = o->x - q->x, dy = o->y - q->y, d = hyp2(dx, dy); if (!o->alive || d < 200) { q->on = 0; return; } q->vx = dx / d * v; q->vy = dy / d * v; }
    if (r[P_HOMS] > 0 && q->t > r[P_HOMI] && (r[P_HOML] <= 0 || q->t < r[P_HOMI] + r[P_HOML])) { int j = nearest(w, q->own, q->x, q->y, r[P_HOMD], -1); if (j >= 0) { float a = atan2f(q->vy, q->vx), e = remainderf(atan2f(w->p[j].y - q->y, w->p[j].x - q->x) - a, 2 * PI), t = r[P_HOMS] * PI / 180; a += clampf(e, -t, t); q->vx = cosf(a) * v; q->vy = sinf(a) * v; } }
    if (r[P_DOT] > 0 && q->th > 0 && q->t - q->th >= r[P_DOT]) { q->hitp = 0; q->hitu = 0; q->hitb = 0; q->th = 0; }
    float st = fminf(v, q->left); int n = (int)(st / 100) + 1; float dx = q->vx / v * st / n, dy = q->vy / v * st / n;
    for (int k = 0; k < n && q->on; k++) { q->x += dx; q->y += dy; q->left -= st / n; int c = cell(w, q->x, q->y);
        if ((c & 1) && r[P_PASS] < .5f) { if (r[P_BREAK] > .5f && (c & 8)) break_tiles(w, q->x, q->y, r[P_RAD] + 30); else if (q->bounce > 0) { q->bounce--; float bx = q->x - dx, by = q->y - dy; int hx = cell(w, q->x, by) & 1, hy = cell(w, bx, q->y) & 1; if (hx || !hy) { q->vx = -q->vx; dx = -dx; } if (hy || !hx) { q->vy = -q->vy; dy = -dy; } q->x = bx; q->y = by; q->left += r[P_BADD]; q->hitp = 0; } else { q->x -= dx; q->y -= dy; finish(w, q, -1); break; } }
        else if (r[P_BREAK] > .5f && (c & 8)) break_tiles(w, q->x, q->y, r[P_RAD]);
        float t = 1 - q->left / q->len, f = 1, rad = r[P_RAD] * (r[P_SC0] + (r[P_SC1] - r[P_SC0]) * t); if (t < r[P_C0] && r[P_DS] > 100) f = 1; else if (r[P_DS] != r[P_DE] || r[P_DS] != 100) { float z = clampf((t - r[P_C0]) / fmaxf(r[P_C1] - r[P_C0], .01f), 0, 1); f = (r[P_DS] + (r[P_DE] - r[P_DS]) * z) / 100; }
        for (int i = 0; i < NP; i++) { Pl *p = w->p + i; if (i == q->own || !p->alive || p->air || (q->hitp >> i & 1)) continue; float R = rad + BR(p)[B_CRAD], ex = p->x - q->x, ey = p->y - q->y; if (ex * ex + ey * ey >= R * R) continue; q->hitp |= 1 << i; if (!q->th) q->th = q->t; if (r[P_ONE] > .5f) { int vo = q->vol * 64 + (r[P_DOT] > 0 ? q->t / (int)r[P_DOT] : 0); if (p->vol == vo) continue; p->vol = vo; } hit_player(w, q, i, f); if (r[P_PC] < .5f) { finish(w, q, i); break; } }
        if (q->on) for (int j = 0; j < NU; j++) if (w->u[j].on && w->u[j].own != q->own && !(q->hitu >> j & 1)) { float ex = w->u[j].x - q->x, ey = w->u[j].y - q->y, R = rad + 120; if (ex * ex + ey * ey < R * R) { q->hitu |= 1 << j; hurt_unit(w, j, q->own, q->dmg * f, q->sch); if (r[P_PC] < .5f) { finish(w, q, -1); break; } } }
        if (q->on) for (int b = 0; b < w->nbox; b++) if (w->bhp[b] > 0 && !(q->hitb >> b & 1)) { float ex = w->bx[b] - q->x, ey = w->by[b] - q->y, R = rad + 150; if (ex * ex + ey * ey < R * R) { q->hitb |= 1ull << b; if (r[P_A1] < 0 || r[P_PC] > .5f) hurt_box(w, b, q->own, q->dmg * f); if (r[P_PC] < .5f) { finish(w, q, -1); break; } } } }
    if (q->on && q->left <= 0) finish(w, q, -1); }
static void shoot(World *w, int i, int f, float a, float d, int now) {   /* fire, or as late as the bot's finger is: it presses, drags and lets go on ticks of their own */
    Pl *p = w->p + i; if (p->slag <= 0 || f > 2) { fire(w, i, f, a, d); return; } if (p->ns == NLATE) return; int k = p->ns++; p->sf[k] = f; p->sa[k] = a; p->sd[k] = d; p->sdue[k] = now + p->slag; }
static void tick(World *w) {
    w->tick++; if ((w->tick & 7) == 0) w->gasring = ring_at(w->tick);
    for (int i = 0; i < NP; i++) { Pl *p = w->p + i; while (p->nq > 0 && p->qdue[0] <= w->tick) { p->mv = p->qmv[0]; if (p->qf[0]) shoot(w, i, p->qf[0], p->qa[0], p->qd[0], w->tick); p->nq--; for (int k = 0; k < p->nq; k++) { p->qmv[k] = p->qmv[k + 1]; p->qf[k] = p->qf[k + 1]; p->qdue[k] = p->qdue[k + 1]; p->qa[k] = p->qa[k + 1]; p->qd[k] = p->qd[k + 1]; } }
        while (p->ns > 0 && p->sdue[0] <= w->tick) { fire(w, i, p->sf[0], p->sa[0], p->sd[0]); p->ns--; for (int k = 0; k < p->ns; k++) { p->sf[k] = p->sf[k + 1]; p->sdue[k] = p->sdue[k + 1]; p->sa[k] = p->sa[k + 1]; p->sd[k] = p->sd[k + 1]; } } player_tick(w, i); }
    for (int k = 0; k < NU; k++) if (w->u[k].on) unit_tick(w, k); for (int s = 0; s < w->hiit; s++) if (w->it[s].on) item_tick(w, w->it + s); for (int s = 0; s < w->hiar; s++) if (w->ar[s].on) area_tick(w, w->ar + s); for (int s = 0; s < w->hipj; s++) if (w->pj[s].on) shot_tick(w, w->pj + s);
    while (w->hipj > 0 && !w->pj[w->hipj - 1].on) w->hipj--; while (w->hiar > 0 && !w->ar[w->hiar - 1].on) w->hiar--; while (w->hiit > 0 && !w->it[w->hiit - 1].on) w->hiit--; }

/* ---------------------------------------------------------------- what a player can see, and what the bot makes of it */
static inline int inview(const World *w, int i, float x, float y) {   /* nbpc.fair: the camera trapezoid */
    const Map *m = M + w->map; const Pl *a = w->p + i; float cam = clampf(a->x, 3000, m->W * TL - 3000), rx = x - cam, ry = y - a->y; return fabsf(rx) < 3850 - .138f * ry && ry > -3090 && ry < 2330; }
static int visible(const World *w, int i, int j) {   /* + the bush rule and invisibility */
    const Pl *a = w->p + i, *b = w->p + j; if (!inview(w, i, b->x, b->y)) return 0; float d = hyp2(b->x - a->x, b->y - a->y);
    if (b->invu > w->tick && (b->inv >= 2 || d > 1200)) return 0; if ((cell(w, b->x, b->y) & 4) && d > 900 && w->tick >= b->reveal) return 0; return 1; }
/* BrawlNet's errors as recorded on drawn battles (bsrl-sim notes/brawlnet.md): share never seen, share missed per look, place (units, sd per axis), speed (units a tick, sd per axis) */
enum { E_FOE, E_UNIT, E_SHOT, E_AREA, E_BOX, E_CUBE };
static float ERR[6][4], GHOST;      /* fastsim.ERR, .GHOST */
void fs_errors(const float *e, float ghost) { memcpy(ERR, e, sizeof ERR); GHOST = ghost; }
static inline float hashf(uint32_t x) { x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return (x >> 8) * (1.0f / 16777216.0f); }
static inline int missed(World *w, const Nz *z, int k, uint32_t id) { return z->on > 0 && (hashf(id * 2654435761u ^ z->salt ^ (uint32_t)k * 97u) < ERR[k][0] * z->on || uf(w) < ERR[k][1] * z->on); }
#define OFF(k) (z->on > 0 ? nf(w) * ERR[k][2] * z->on : 0)
/* what the player saw each enemy do, one look every DT ticks. Speeds are shares of his walking speed (720 / 19.2 units a tick when his brawler is not known), crosswise = across the line
 * a shot would take to him. A shot is new when it is 1 .. DT ticks of its flight away from whoever fired it. Her shot is taken to be meant for the enemy its line passes nearest to (now or
 * where he is heading, 500 units at most); when it is due, how far he got crosswise is his answer. Seen in no way: hidden enemies, shots off camera, thrown shots of known brawlers (they land, they do not pass) */
static void habits(World *w, int i) {
    const Pl *me = w->p + i; int now = w->tick; const float s = DT / 20.0f; float sp[NP]; for (int j = 0; j < NP; j++) sp[j] = ((me->nz.kno >> j & 1) ? BR(w->p + j)[B_SPEED] : 720) / 19.2f;
    for (int j = 0; j < NP; j++) { const Mem *q = &w->mem[i][j]; Hab *h = &w->hab[i][j]; if (j == i) continue; if (q->t != now) { h->t1 = 0; if (h->due && now > h->due + 8) h->due = 0; continue; }
        float dx = q->x - me->x, dy = q->y - me->y, d = hyp2(dx, dy) + 1, ux = dx / d, uy = dy / d, v = sp[j], vl = clampf((q->vy * ux - q->vx * uy) / v, -1.5f, 1.5f), vr = clampf(-(q->vx * ux + q->vy * uy) / v, -1.5f, 1.5f);
        if (h->due && now >= h->due) { float l = clampf(((q->y - h->y0) * h->ux - (q->x - h->x0) * h->uy) / (now - h->t0) / v, -1.5f, 1.5f); h->n += 1; h->mag += fminf(fabsf(l), 1); h->side += l; h->kxy += l * h->l0; h->kxx += h->l0 * h->l0; h->due = 0; }
        if (d > 3500) { h->t1 = 0; continue; } h->t += s; h->sid += vl * s; h->app += vr * s; h->rec += (vl - h->rec) * s / 2; float reach = (me->nz.kno >> j & 1) ? BR(w->p + j)[B_D0] * 3000 : 2500; if (d < reach + 150) h->near += s; if (w->p[j].tatk >= now - DT && w->p[j].tatk < now) h->att += 1;      /* not tshot: it misses the attacks that start with the step, as the scripted ones' do */
       
        if (h->t1 && now - h->t1 >= 12) { float l = clampf(((q->y - h->y1) * cosf(h->a1) - (q->x - h->x1) * sinf(h->a1)) / (now - h->t1) / v, -1.5f, 1.5f); h->cxy += l * h->l1; h->cxx += h->l1 * h->l1; h->t1 = 0; }      /* does he keep his course over 12 ticks, about the flight of a shot */
        if (!h->t1) { h->t1 = now; h->x1 = q->x; h->y1 = q->y; h->a1 = atan2f(dy, dx); h->l1 = vl; } }
    for (int k = 0; k < w->hipj; k++) { const Pj *q = w->pj + k; if (!q->on || q->src || !inview(w, i, q->x, q->y)) continue; float v = hyp2(q->vx, q->vy) + .01f, ux = q->vx / v, uy = q->vy / v; const Pl *o = w->p + q->own; if (q->own != i && w->mem[i][q->own].t != now) continue;
        float ox = q->own == i ? o->x : w->mem[i][q->own].x, oy = q->own == i ? o->y : w->mem[i][q->own].y, gone = (q->x - ox) * ux + (q->y - oy) * uy; int fresh = gone > .5f * v && gone <= (DT + .5f) * v; if (q->own == i || (me->nz.kno >> q->own & 1)) if (ROW(TB_PJ, q->row)[P_LOB] > .5f) continue;
        if (q->own == i) { if (!fresh || q->sup) continue; int b = -1; float bd = 500, bt = 0; for (int j = 0; j < NP; j++) { const Mem *e = &w->mem[i][j]; if (j == i || e->t != now) continue; float dx = e->x - q->x, dy = e->y - q->y, t = (dx * ux + dy * uy) / v; if (t < 3 || t > 20) continue; float c = dy * ux - dx * uy, m = fminf(fabsf(c), fabsf(c + (e->vy * ux - e->vx * uy) * t)); if (m < bd) { bd = m; b = j; bt = t; } }
            if (b < 0 || w->hab[i][b].due) continue; Hab *h = &w->hab[i][b]; const Mem *e = &w->mem[i][b]; h->t0 = now; h->due = now + (int)(bt + .5f); h->ux = ux; h->uy = uy; h->x0 = e->x; h->y0 = e->y; h->l0 = clampf((e->vy * ux - e->vx * uy) / sp[b], -1.5f, 1.5f); continue; }
        Hab *h = &w->hab[i][q->own]; float dx = me->x - q->x, dy = me->y - q->y, t = (dx * ux + dy * uy) / v, c = dy * ux - dx * uy, m = (me->vy * ux - me->vx * uy) * t; if (t < 0) continue;      /* c: she stands this far beside its line, m: she will have walked this far across it when it is there */
        if (t < DT) { h->nm += 1; h->miss += fminf(fabsf(c + m) / 600, 1); } if (fresh && fabsf(c) < 900 && t < 25) { m = clampf(m, -600, 600) / 200; h->lx -= c / 200 * m; h->ll += m * m; } } }      /* aimed -c beside her: the share of m he leads by */
static void perceive(World *w, int i) {   /* tracks of the enemies after one decision step */
    Pl *me = w->p + i; const Nz *z = &me->nz; for (int j = 0; j < NP; j++) { if (j == i) continue; Mem *q = &w->mem[i][j]; const Pl *b = w->p + j; if (!b->alive) { if (w->tick - q->t <= 2 * DT && visible(w, i, j)) q->t = -100000; continue; }      /* seen dying: gone; one who dies out of sight is remembered as anyone out of sight */
        const float *s = ROW(TB_SK, BR(b)[B_WPN]); int gone = w->tick - q->t; q->ammo = fminf(s[S_AMMO], q->ammo + DT / s[S_RELOAD]); if (!visible(w, i, j) || missed(w, z, E_FOE, j)) continue; if (gone > 200) q->ammo = s[S_AMMO];
        q->x = b->x + OFF(E_FOE); q->y = b->y + OFF(E_FOE); q->vx = b->vx; q->vy = b->vy; q->hp = b->hp / b->mhp; q->cubes = b->cubes; if (z->on > 0) { q->vx += nf(w) * ERR[E_FOE][3] * z->on; q->vy += nf(w) * ERR[E_FOE][3] * z->on; q->hp = clampf(q->hp + nf(w) * .03f * z->on, .001f, 1); }
        if (b->tatk > w->tick - DT - SHOTS && b->tatk <= w->tick) { q->ammo = fmaxf(q->ammo - 1, 0); q->tshot = w->tick; } q->t = w->tick; } if (HAB) habits(w, i); }
static void meet(float dx, float dy, float vx, float vy, float s, float wait, float *a, float *d) {   /* where a shot fired `wait` ticks from now meets a mover */
    float t = wait; for (int k = 0; k < 4; k++) { float x = dx + vx * t, y = dy + vy * t; t = hyp2(x, y) / fmaxf(s, 1) + 1 + wait; if (t > 34) t = 34; } dx += vx * t; dy += vy * t; *a = atan2f(dy, dx); *d = hyp2(dx, dy); }
#define KEEP(n, K, key, idx, kv, iv) do { int a_ = (n) < (K) ? (n)++ : (K); if (a_ == (K)) { if ((key)[(K) - 1] <= (kv)) break; a_ = (K) - 1; } while (a_ > 0 && (key)[a_ - 1] > (kv)) { (key)[a_] = (key)[a_ - 1]; (idx)[a_] = (idx)[a_ - 1]; a_--; } (key)[a_] = (kv); (idx)[a_] = (iv); } while (0)
typedef struct { float x, y, vx, vy, rad, dmg, lob; } Seen;       /* a shot as the player sees it */
static inline int blocked(const World *w, float x, float y);
static void ahead(const World *w, int i, float *x, float *y) {   /* where she is when an order given now arrives: the orders on their way are walked first */
    const Pl *p = w->p + i; float v = BR(p)[B_SPEED] * x1(p->spdx) / 19.2f; int L = (int)(p->nz.lat + .5f); *x = p->x; *y = p->y;
    for (int t = 1; t <= L; t++) { int at = w->tick - (L - t), mv = p->ot[0] < at ? p->lastmv : p->ot[1] < at ? p->omv[0] : p->omv[1]; if (mv <= 0) continue; float nx = *x + DX[mv - 1] * v, ny = *y + DY[mv - 1] * v; if (!blocked(w, nx, ny)) { *x = nx; *y = ny; } } }
static void truth(const World *w, int i, float *o) {   /* everyone as they really are, nearest first: only the value function reads it, in training */
    const Pl *p = w->p + i; int id[NP], n = 0; float key[NP]; for (int j = 0; j < NP; j++) if (j != i && w->p[j].alive) KEEP(n, 9, key, id, hyp2(w->p[j].x - p->x, w->p[j].y - p->y), j);
    for (int a = 0; a < n; a++) { const Pl *q = w->p + id[a]; float dx = q->x - p->x, dy = q->y - p->y; float f[FV] = {1, clampf(dx / 3000, -4, 4), clampf(dy / 3000, -4, 4), q->vx / 40, q->vy / 40, q->hp / 10000, q->hp / q->mhp, q->ammo / 3, q->sup, q->hyp >= 1, q->cubes / 10.0f, visible(w, i, id[a]), BR(q)[B_D0]}; memcpy(o + a * FV, f, sizeof f); }
    float f[6] = {p->nz.lat / 8, p->stun > w->tick, p->slowu > w->tick, p->silence > w->tick, fmaxf(p->hyp, 0), p->nextpj >= 0}; memcpy(o + 9 * FV, f, sizeof f); }
static void known(const Hab *h, float *o) {   /* an enemy's habits as the policy reads them: 0 = nothing seen yet, every number pulled to 0 while little was. Crosswise: + = the way a larger angle turns */
    float f[NHAB] = {h->n / (h->n + 3), (h->mag - .35f * h->n) / (h->n + 3), h->side / (h->n + 3), (h->kxy - .5f * h->kxx) / (h->kxx + .5f), h->t / (h->t + 10), h->sid / (h->t + 2), h->rec, h->app / (h->t + 2), (h->cxy - .5f * h->cxx) / (h->cxx + .5f), h->att / (h->near + 3), (h->miss - .5f * h->nm) / (h->nm + 2), (h->lx - .5f * h->ll) / (h->ll + 1)};
    for (int k = 0; k < NHAB; k++) o[k] = clampf(f[k], -2, 2); }
void fs_obs1(World *w, int i, float *o) {
    memset(o, 0, sizeof(float) * (NOBS + NHO)); Pl *p = w->p + i; for (int k = 0; k < NTGT; k++) { w->ab[i][k] = 0; w->ad[i][k] = -1; } if (!p->alive) return; const Nz *z = &p->nz;
    const Map *m = M + w->map; const float *b = BR(p), *s = ROW(TB_SK, b[B_WPN]); int hy = p->hypon > w->tick, wr = p->nextpj >= 0 ? p->nextpj : (int)s[S_PJ]; const float *pr = wr >= 0 ? ROW(TB_PJ, wr) : NULL; float spd = pr ? pr[P_SPD] : 400, rng = b[B_D0] * 3000, R = 3000, W = m->W * TL, H = m->H * TL, loc = z->loc, wait = z->lat, ws = wait + p->slag; int k = 0;
    float gm = gasm(w, p->x, p->y), hx, hy2, dmg = s[S_DMG] * s[S_NB] * s[S_WAVES] * (1 + CUBEDMG * p->cubes);
    ahead(w, i, &hx, &hy2);
    float v[] = {p->hp / p->mhp, p->hp / 10000, p->ammo / s[S_AMMO], p->ammo >= 1, p->ammo - floorf(p->ammo), p->sup >= 1, p->sup, gadget_useful(w, i), p->hyp >= 1 && !hy, (p->gears & GR_SHIELD) > 0, hy, (cell(w, p->x, p->y) >> 2) & 1, p->vx / 40, p->vy / 40, p->cubes / 10.0f, w->nalive / 10.0f, w->tick / 3000.0f, w->gasring / 30.0f,
        ((w->tick < GAS0 ? GAS0 - w->tick : GASN - (w->tick - GAS0) % GASN)) / 240.0f, gm < 0, loc, loc * clampf(gm, -5, 10) / 10, loc * (p->x - W / 2) / (W / 2), loc * (p->y - H / 2) / (H / 2), loc * fminf(p->x / TL - w->gasring, 10) / 10, loc * fminf((W - p->x) / TL - w->gasring, 10) / 10, loc * fminf(p->y / TL - w->gasring, 10) / 10, loc * fminf((H - p->y) / TL - w->gasring, 10) / 10,
        fminf(w->tick - p->tdmg, 100) / 100.0f, fminf(w->tick - p->tatk, 100) / 100.0f, p->cd / 10.0f, 0, 0, (w->tick - p->tdmg > REGEN_T && w->tick - p->tatk > REGEN_T), p->style[0], p->style[1], p->style[2], p->style[3], p->style[4], wait / 8, 0,      /* the zeros: air, dash, loaded shot; the screen does not say them reliably. The style (fastsim.STYLE; 0 = the normal weights) stands where stun, slow, fast, silence, shield were */
        p->lastmv > 0 ? DX[p->lastmv - 1] : 0, p->lastmv > 0 ? DY[p->lastmv - 1] : 0, p->lastf / 4.0f, p->gad >= 0 ? ROW(TB_GD, p->gad)[G_KIND] / 9 : 0, (p->sp & SP_AMBUSH) > 0, (p->sp & SP_SNAPPY) > 0, (p->gears & GR_DMG) > 0, (p->gears & GR_BUSH) > 0, (p->gears & GR_SHIELD) > 0, dmg / 6000, pr && pr[P_DE] > 0 ? pr[P_DS] / 100 : 1, 1};
    _Static_assert(sizeof v / 4 + 20 <= FS, "self"); memcpy(o, v, sizeof v); k = sizeof v / 4; memcpy(o + k, b + B_D0, 20 * sizeof(float)); k = FS;
    int tx = (int)(p->x / TL), ty = (int)(p->y / TL); float cam = clampf(p->x, 3000, W - 3000);
    for (int r = 0; r < NRAY; r++, k += FR) { int d[4] = {20, 20, 20, 20}; for (int st = 1; st < 20; st++) { float x = p->x + DX[r] * st * 150, y = p->y + DY[r] * st * 150, ry = y - p->y; if (!(fabsf(x - cam) < 3850 - .138f * ry && ry > -3090 && ry < 2330)) break; int q = cell(w, x, y); for (int c = 0; c < 3; c++) if ((q >> c & 1) && d[c] == 20) d[c] = st; if (d[3] == 20 && gasm(w, x, y) < 0) d[3] = st; if (d[0] < 20 && d[1] < 20 && d[2] < 20 && d[3] < 20) break; }
        for (int c = 0; c < 4; c++) o[k + c] = 1 - d[c] / 20.0f; }
    for (int y = -NPATCH / 2; y <= NPATCH / 2; y++) for (int x = -NPATCH / 2; x <= NPATCH / 2; x++, k++) { int q = tx + x < 0 || ty + y < 0 || tx + x >= m->W || ty + y >= m->H ? 2 : w->c[(ty + y) * m->W + tx + x]; o[k] = (q >> 1) & 1; o[k + NPATCH * NPATCH] = (q >> 2) & 1; } k += NPATCH * NPATCH;
    /* enemies: seen now, or remembered for 10 s */
    int who[KE] = {-1, -1, -1, -1, -1, -1}, id[NP], n = 0; float key[NP]; for (int j = 0; j < NP; j++) { Mem *q = &w->mem[i][j]; int age = w->tick - q->t; if (j == i || age > 200) continue; float d = hyp2(q->x - p->x, q->y - p->y) + age * 15; KEEP(n, KE, key, id, d, j); }
    for (int a = 0; a < KE; a++, k += FE) { if (a >= n) continue; int j = who[a] = id[a]; Pl *q = w->p + j; Mem *c = &w->mem[i][j]; const float *e = BR(q); int age = w->tick - c->t, now = age <= DT, kn = z->kno >> j & 1; float ex = fminf(age, 10), x = c->x + c->vx * ex, y = c->y + c->vy * ex, dx = x - p->x, dy = y - p->y, d = hyp2(dx, dy) + 1, ma, md, er = kn ? e[B_D0] * 3000 : 2500, full = (kn ? e[B_HP] : MEANHP) + CUBEHP * c->cubes, hp = c->hp * full;
        meet(x - hx, y - hy2, age <= 10 ? c->vx * (1 - p->ease) : 0, age <= 10 ? c->vy * (1 - p->ease) : 0, spd, ws, &ma, &md); w->ab[i][a] = ma; w->ad[i][a] = md;
        float f[FE] = {1, now, age / 200.0f, dx / R, dy / R, d / R, dx / d, dy / d, c->vx / 40, c->vy / 40, hp / 10000, c->hp, c->cubes / 10.0f, los(w, p->x, p->y, x, y), md < rng + 100, d < er + 150, cosf(ma), sinf(ma), fminf(hp / fmaxf(dmg, 1), 4) / 4, (cell(w, x, y) >> 2) & 1, kn ? c->ammo / 3 : 0, fminf(w->tick - c->tshot, 60) / 60.0f, kn};
        if (kn) memcpy(f + 23, e + B_D0, 20 * sizeof(float)); memcpy(o + k, f, sizeof f); }
    n = 0; for (int j = 0; j < NU; j++) if (w->u[j].on && w->u[j].own != i && inview(w, i, w->u[j].x, w->u[j].y) && !missed(w, z, E_UNIT, 64 + j)) KEEP(n, KU, key, id, hyp2(w->u[j].x - p->x, w->u[j].y - p->y), j);
    for (int a = 0; a < KU; a++, k += FU) { if (a >= n) continue; Un *q = w->u + id[a]; float dx = q->x + OFF(E_UNIT) - p->x, dy = q->y + OFF(E_UNIT) - p->y, ma, md; meet(p->x + dx - hx, p->y + dy - hy2, q->vx, q->vy, spd, ws, &ma, &md); w->ab[i][KE + a] = ma; w->ad[i][KE + a] = md; float f[FU] = {1, dx / R, dy / R, hyp2(dx, dy) / R, q->vx / 40, q->vy / 40, q->hp / fmaxf(q->mhp, 1) * .3f, hyp2(q->vx, q->vy) < 3, los(w, p->x, p->y, q->x, q->y)}; memcpy(o + k, f, sizeof f); }
    /* enemy shots, the soonest to pass first. Of its kind the player knows what its shooter's main attack is, when it knows the shooter */
    Seen sh[KP]; int ns = 0; float t0[KP]; for (int j = 0; j < w->hipj; j++) { Pj *q = w->pj + j; if (!q->on || q->own == i || !inview(w, i, q->x, q->y)) continue; int real = !missed(w, z, E_SHOT, 128 + j * 131 + q->vol * 7919);
        for (int g = 0; g < 2; g++) { if (g ? !(z->on > 0 && uf(w) < GHOST * z->on) : !real) continue; Seen e = {q->x + OFF(E_SHOT), q->y + OFF(E_SHOT), q->vx, q->vy, 100, 1200, 0}; if (z->on > 0) { e.vx += nf(w) * ERR[E_SHOT][3] * z->on; e.vy += nf(w) * ERR[E_SHOT][3] * z->on; }
            if (g) { float a = uf(w) * 2 * PI, r = 300 + 1500 * uf(w); e.x += cosf(a) * r; e.y += sinf(a) * r; a = uf(w) * 2 * PI; e.vx = cosf(a) * 150; e.vy = sinf(a) * 150; }
            else if ((z->kno >> q->own & 1) && w->tick - w->mem[i][q->own].t <= 12) { const float *c = ROW(TB_SK, BR(w->p + q->own)[B_WPN]); if (c[S_PJ] >= 0) { const float *r = ROW(TB_PJ, c[S_PJ]); e.lob = r[P_LOB] > .5f; e.rad = r[P_RAD]; } e.dmg = c[S_DMG]; }
            float t = ((p->x - e.x) * e.vx + (p->y - e.y) * e.vy) / (e.vx * e.vx + e.vy * e.vy + 1); if (t < 0) t = 40; int a_ = ns < KP ? ns++ : KP; if (a_ == KP) { if (t0[KP - 1] <= t) continue; a_ = KP - 1; } while (a_ > 0 && t0[a_ - 1] > t) { t0[a_] = t0[a_ - 1]; sh[a_] = sh[a_ - 1]; a_--; } t0[a_] = t; sh[a_] = e; } }
    for (int a = 0; a < KP; a++, k += FP) { if (a >= ns) continue; Seen *q = sh + a; float t = clampf(t0[a], 0, 40), mx = q->x + q->vx * t - p->x, my = q->y + q->vy * t - p->y; float f[FP] = {1, (q->x - p->x) / R, (q->y - p->y) / R, q->vx / 200, q->vy / 200, t / 40, clampf(mx, -1500, 1500) / 1500, clampf(my, -1500, 1500) / 1500, q->lob, fminf(q->rad, 400) / 400, fminf(q->dmg, 6000) / 6000}; memcpy(o + k, f, sizeof f); }
    /* areas on the ground and traps: place and size are all the picture says */
    n = 0; for (int j = 0; j < w->hiar; j++) { Ar *q = w->ar + j; if (!q->on || q->own == i || !inview(w, i, q->x, q->y) || missed(w, z, E_AREA, 9000 + j * 37 + q->t0)) continue; float rr = ROW(TB_AR, q->row)[A_RAD]; if (rr < 50) continue; KEEP(n, KA, key, id, hyp2(q->x - p->x, q->y - p->y) - rr, j); }
    for (int j = 0; j < w->hiit; j++) { It *q = w->it + j; if (!q->on || q->own == i || !inview(w, i, q->x, q->y) || missed(w, z, E_AREA, 19000 + j * 37 + q->t0)) continue; int ar = (int)ROW(TB_IT, q->row)[I_AR]; float rr = ar >= 0 ? ROW(TB_AR, ar)[A_RAD] : 500; if (rr < 50) continue; KEEP(n, KA, key, id, hyp2(q->x - p->x, q->y - p->y) - rr, 1000 + j); }
    for (int a = 0; a < KA; a++, k += FA) { if (a >= n) continue; int it = id[a] >= 1000; float x, y, r; if (it) { It *q = w->it + id[a] - 1000; int ar = (int)ROW(TB_IT, q->row)[I_AR]; x = q->x; y = q->y; r = ar >= 0 ? ROW(TB_AR, ar)[A_RAD] : 500; } else { Ar *q = w->ar + id[a]; x = q->x; y = q->y; r = ROW(TB_AR, q->row)[A_RAD]; }
        float dx = x + OFF(E_AREA) - p->x, dy = y + OFF(E_AREA) - p->y, d = hyp2(dx, dy); float f[FA] = {1, dx / R, dy / R, d / R, r / 1500, d < r + 100, 0, 0}; memcpy(o + k, f, sizeof f); }
    n = 0; for (int c = 0; c < w->nbox; c++) if (w->bhp[c] > 0 && inview(w, i, w->bx[c], w->by[c]) && !missed(w, z, E_BOX, 5000 + c)) KEEP(n, KB, key, id, hyp2(w->bx[c] - p->x, w->by[c] - p->y), c);
    for (int a = 0; a < KB; a++, k += FB) { if (a >= n) continue; int c = id[a]; float dx = w->bx[c] - p->x, dy = w->by[c] - p->y; w->ab[i][KE + KU + a] = atan2f(w->by[c] - hy2, w->bx[c] - hx); w->ad[i][KE + KU + a] = hyp2(dx, dy); float f[FB] = {1, dx / R, dy / R, hyp2(dx, dy) / R, w->bhp[c] / BOXHP * .85f, los(w, p->x, p->y, w->bx[c], w->by[c])}; memcpy(o + k, f, sizeof f); }
    n = 0; for (int c = 0; c < MCUBE; c++) if (w->con[c] && inview(w, i, w->cx[c], w->cy[c]) && !missed(w, z, E_CUBE, 6000 + c)) KEEP(n, KC, key, id, hyp2(w->cx[c] - p->x, w->cy[c] - p->y), c);
    for (int a = 0; a < KC; a++, k += FC) { if (a >= n) continue; int c = id[a]; float dx = w->cx[c] - p->x, dy = w->cy[c] - p->y; float f[FC] = {1, dx / R, dy / R, hyp2(dx, dy) / R}; memcpy(o + k, f, sizeof f); }
    for (int d = 0; d < NDIR; d++) { w->ab[i][KE + KU + KB + d] = d * 2 * PI / NDIR; w->ad[i][KE + KU + KB + d] = 1e9f; }
    /* orders on their way, then what each move leads to */
    for (int q = 0; q < 2; q++) { int mv = p->omv[q]; o[k++] = mv > 0 ? DX[mv - 1] : 0; o[k++] = mv > 0 ? DY[mv - 1] : 0; o[k++] = p->of[q] / 4.0f; } o[k++] = (hx - p->x) / 300; o[k++] = (hy2 - p->y) / 300;
    { int foe = -1; float fd = 1e9f; for (int j = 0; j < NP; j++) if (j != i && w->tick - w->mem[i][j].t <= DT) { float d = hyp2(w->mem[i][j].x - p->x, w->mem[i][j].y - p->y); if (d < fd) { fd = d; foe = j; } }
      int on[KP]; for (int a = 0; a < ns; a++) on[a] = los(w, p->x, p->y, sh[a].x, sh[a].y);
      for (int m_ = 0; m_ < NMV; m_++, k += FM) { float x = hx, y = hy2, step = b[B_SPEED] * x1(p->spdx) / 19.2f * 2, t = wait, near = 1, when = 1; int free = 0;
        for (int q = 0; q < 8; q++) { if (m_ > 0) { float nx = x + DX[m_ - 1] * step, ny = y + DY[m_ - 1] * step; if (free == q && !blocked(w, nx, ny)) { x = nx; y = ny; free++; } } t += 2;
            for (int a = 0; a < ns; a++) if (on[a]) { float d = (hyp2(sh[a].x + sh[a].vx * t - x, sh[a].y + sh[a].vy * t - y) - sh[a].rad - 120) / 300; if (d < near) { near = d; when = t / 20; } } }
        float f[FM] = {1 - fmaxf(near, 0), near < 1 ? 1 - fminf(when, 1) : 0, free / 8.0f, (cell(w, x, y) >> 2) & 1, gasm(w, x, y) < .5f, foe >= 0 ? hyp2(w->mem[i][foe].x - x, w->mem[i][foe].y - y) / R : 1}; memcpy(o + k, f, sizeof f); } }
    if (HAB) for (int a = 0; a < KE; a++, k += NHAB) if (who[a] >= 0) known(&w->hab[i][who[a]], o + k);
    truth(w, i, o + k); }
/* policy action (move 0-16, fire 0-4, target 0..NTGT-1, offset 0-8) -> aim (radians) and distance. Targets: enemies, summons, boxes, then 16 fixed directions */
void fs_aim(const World *w, int i, const int *a, float *ang, float *dist) {
    float d = w->ad[i][a[2]]; if (d < 0) { *ang = a[0] > 0 ? (a[0] - 1) * PI / 8 : 0; *dist = 1e9f; return; } *ang = w->ab[i][a[2]] + (a[3] - 4) * 4.0f * PI / 180; *dist = d; }

/* ---------------------------------------------------------------- scripted opponents: from clumsy to led, strafing, dodging, kit-using */
static int dodge(const World *w, int i, int mv) {   /* the move whose next 12 ticks keep farthest from the shots about to pass */
    const Pl *p = w->p + i; const Pj *q[6]; int n = 0; for (int j = 0; j < w->hipj && n < 6; j++) { const Pj *s = w->pj + j; if (!s->on || s->own == i) continue; float dx = p->x - s->x, dy = p->y - s->y; if (dx * dx + dy * dy < 1800.0f * 1800.0f && dx * s->vx + dy * s->vy > 0) q[n++] = s; }
    if (!n) return mv; float v = BR(p)[B_SPEED] * x1(p->spdx) / 19.2f, best = -1; int bm = mv; for (int k = 0; k < 9; k++) { int m = k ? (k - 1) * 2 + 1 : mv; float x = p->x, y = p->y, near = 300; for (int t = 2; t <= 12; t += 2) { if (m > 0 && !blocked(w, x + DX[m - 1] * v * 2, y + DY[m - 1] * v * 2)) { x += DX[m - 1] * v * 2; y += DY[m - 1] * v * 2; }
        for (int a = 0; a < n; a++) { float d = hyp2(q[a]->x + q[a]->vx * t - x, q[a]->y + q[a]->vy * t - y) - ROW(TB_PJ, q[a]->row)[P_RAD] - 120; if (d < near) near = d; } } if (near > best + (k ? 20 : 0)) { best = near; bm = m; } } return bm; }
static void bot(World *w, int i, int *mv, int *f, float *ang, float *dist) {
    Pl *p = w->p + i; const Map *m = M + w->map; const float *b = BR(p), *s = ROW(TB_SK, b[B_WPN]), *u = ROW(TB_SK, b[B_ULT]); int e = -1, wr = (int)s[S_PJ]; float ed = 1e9, rng = b[B_D0] * 3000, spd = wr >= 0 ? ROW(TB_PJ, wr)[P_SPD] : 400; int thr = wr >= 0 && ROW(TB_PJ, wr)[P_LOB] > .5f; *f = 0; *ang = 0; *dist = 0;
    for (int j = 0; j < NP; j++) if (j != i && w->p[j].alive && w->mem[i][j].t == w->tick) { float d = hyp2(w->p[j].x - p->x, w->p[j].y - p->y); if (d < ed) { ed = d; e = j; } }
    float gx = 0, gy = 0; int go = 0, fight = 0;
    if (e >= 0) { Pl *q = w->p + e; int l = los(w, p->x, p->y, q->x, q->y) || thr; float a, d, no = nf(w) * p->bnoise; meet(q->x - p->x, q->y - p->y, q->vx * p->bskill, q->vy * p->bskill, spd, 0, &a, &d);
        if (l && d < rng + 100 && uf(w) < .3f + .5f * p->bagg) { *f = 1; *ang = a + no; *dist = d; }
        if (uf(w) < p->bkit) { int k = (int)u[S_KIND], ty = (int)u[S_CHTYPE]; float hp = p->hp / p->mhp, sr = b[B_D0 + 10] * 3000;
            if (p->sup >= 1) { int use = 0; float aa = a + no, dd = d; if (b[B_D0 + 12] > .5f || b[B_D0 + 19] > .5f) use = d < sr && (l || (u[S_PJ] >= 0 && ROW(TB_PJ, u[S_PJ])[P_LOB] > .5f)); else if (b[B_D0 + 13] > .5f) use = d < sr && l; else if (b[B_D0 + 14] > .5f) { if (ty == 6) { use = d < 1500; aa = a + PI; dd = 1e9f; } else use = d < sr; } else if (b[B_D0 + 15] > .5f) use = d < fmaxf(sr, 600); else if (b[B_D0 + 16] > .5f) use = d < 3000; else use = d < 1800 || hp < .5f; (void)k; if (use) { *f = 2; *ang = aa; *dist = dd; } }
            if (*f < 2 && gadget_ready(w, p) && d < 2000) { *f = 3; *ang = a; *dist = d; } if (*f < 2 && p->hyp >= 1 && d < 2400) *f = 4; }
        float want = rng * (.45f + .4f * (1 - p->bagg)); if (p->hp < p->mhp * .35f && p->bagg < .8f) want = 3000; gx = q->x - p->x; gy = q->y - p->y; if (ed < want) { gx = -gx; gy = -gy; } go = ed < 2700 || p->bagg > .5f; fight = go;
        if (fight && uf(w) < p->bstrafe) { if (uf(w) < .15f * (1 - p->bfix)) p->bside = -p->bside; float x = gx, y = gy, mixv = 1.3f * p->bside; gx = x - y * mixv; gy = y + x * mixv; } }
    int rush = w->tick < 700 && ed > 1500 && p->hp > p->mhp * .5f; if (!go || ed > 2400 || rush) { float bd = 1e9; int t = 0; for (int c = 0; c < MCUBE; c++) if (w->con[c]) { float d = hyp2(w->cx[c] - p->x, w->cy[c] - p->y); if (d < bd && d < 2700) { bd = d; gx = w->cx[c] - p->x; gy = w->cy[c] - p->y; go = 1; t = 1; } }
        if (!t) for (int c = 0; c < w->nbox; c++) if (w->bhp[c] > 0) { float d = hyp2(w->bx[c] - p->x, w->by[c] - p->y); if (d < bd && d < (rush ? 9000 : 6000)) { bd = d; gx = w->bx[c] - p->x; gy = w->by[c] - p->y; go = 1; if (d < rng * .8f && *f == 0 && (thr || los(w, p->x, p->y, w->bx[c], w->by[c]))) { *f = uf(w) < .8f; *ang = atan2f(gy, gx); *dist = d; if (d < 600) go = 0; } } } }
    if (gasm(w, p->x, p->y) < 2.5f) { gx = m->W * TL / 2 - p->x; gy = m->H * TL / 2 - p->y; go = 1; p->bhold = 0; }
    if (p->bhold > 0) { p->bhold--; *mv = p->bdir; } else { int d = go ? ((int)lroundf(atan2f(gy, gx) / (PI / 8)) & 15) : (int)(rnd(w) & 15);
        for (int k = 0; k < 9; k++) { int sg = uf(w) < .5f ? 1 : -1, c = (d + sg * ((k + 1) / 2) + 16) & 15, v = (d - sg * ((k + 1) / 2) + 16) & 15; if (!blocked(w, p->x + DX[c] * 200, p->y + DY[c] * 200)) { d = c; break; } if (!blocked(w, p->x + DX[v] * 200, p->y + DY[v] * 200)) { d = v; break; } }
        p->bdir = d + 1; p->bhold = (fight && p->bstrafe > .3f ? 0 : 1) + rnd(w) % (go ? 3 : 12); *mv = p->bdir; } if (p->bdodge > 0 && uf(w) < p->bdodge) *mv = dodge(w, i, *mv); }

/* ---------------------------------------------------------------- battles */
/* seat row (NSEAT floats): bot on, lead skill, aim noise, aggression, strafe, kit use | gadget 0 / 1 / 2, star power bits, gear bits, hypercharge | eyes (0 = perfect, 1 = BrawlNet's recorded errors) | a scripted bot's dodging, damage and HP multipliers (0 = 1) | brawler known, latency, latency jitter, knows its place | walking speed and reload multipliers (0 = 1) | ticks a shot leaves after the move of its order | the style (NST) | a scripted bot that always strafes to the same side | the share of an enemy's walk that her aim does not lead by */
void fs_reset(World *w, int map, const int *br, const float *seat, uint32_t seed) {
    memset(w, 0, WSZ); w->rng = seed * 2654435761u + 12345u; if (!w->rng) w->rng = 1; for (int i = 0; i < 4; i++) rnd(w);
    w->map = map; Map *m = M + map; memcpy(w->c, m->c, m->W * m->H); w->nalive = NP; int o[16]; for (int i = 0; i < m->nspawn; i++) o[i] = i;
    for (int i = m->nspawn - 1; i > 0; i--) { int j = rnd(w) % (i + 1), t = o[i]; o[i] = o[j]; o[j] = t; }
    for (int i = 0; i < NP; i++) { Pl *p = w->p + i; const float *s = seat + i * NSEAT; p->br = br[i]; const float *b = BR(p); p->hp = p->mhp = b[B_HP] * x1(s[13]); p->bdodge = s[11]; p->dmgx = s[12]; p->spdx = s[18]; p->relx = s[19]; p->slag = (int)s[20]; memcpy(p->style, s + 21, sizeof p->style); p->bfix = s[26]; p->ease = s[27]; p->ammo = ROW(TB_SK, b[B_WPN])[S_AMMO]; p->alive = 1; p->tdmg = p->tatk = -1000; p->reveal = p->stun = -1; p->act = -1; p->nextpj = -1; p->dashsk = -1; p->gad = -1; p->bside = rnd(w) & 1 ? 1 : -1; p->vol = -1;
        p->x = m->sx[o[i]]; p->y = m->sy[o[i]]; p->bot = s[0] > .5f; p->bskill = s[1]; p->bnoise = s[2]; p->bagg = s[3]; p->bstrafe = s[4]; p->bkit = s[5]; if (s[6] > .5f) p->gad = (int)b[s[6] < 1.5f ? B_GD1 : B_GD2]; p->sp = (int)s[7]; p->gears = (int)s[8]; if (p->gears & GR_SHIELD) p->gearsh = 900; p->hyp = 0; if (s[9] < .5f) p->hyp = -1e9f;
        p->nz = (Nz){s[10], s[14], s[16], s[17], s[15], 0, rnd(w)}; for (int j = 0; j < NP; j++) if (uf(w) < s[14]) p->nz.kno |= 1 << j; }
    w->nbox = m->nbox; for (int b = 0; b < m->nbox; b++) { w->bx[b] = m->bx[b]; w->by[b] = m->by[b]; w->bhp[b] = BOXHP; }
    for (int k = 17 + rnd(w) % 4, n = w->nbox; n > k; n--) { int b = rnd(w) % n; w->nbox = n - 1; w->bx[b] = w->bx[n - 1]; w->by[b] = w->by[n - 1]; w->bhp[n - 1] = 0; }
    for (int i = 0; i < NP; i++) for (int j = 0; j < NP; j++) { w->mem[i][j].t = -100000; w->mem[i][j].tshot = -1000; } }
static void see(World *w) { for (int i = 0; i < NP; i++) if (w->p[i].alive) { if (w->p[i].bot) { for (int j = 0; j < NP; j++) if (j != i && w->p[j].alive && visible(w, i, j)) w->mem[i][j].t = w->tick; } else perceive(w, i); } }
static void remember(Pl *p, int mv, int f, int now) { p->ot[2] = p->ot[1]; p->ot[1] = p->ot[0]; p->ot[0] = now; p->omv[1] = p->omv[0]; p->of[1] = p->of[0]; p->omv[0] = p->lastmv; p->of[0] = p->lastf; p->lastmv = mv; p->lastf = f; }
static void order(World *w, int i, int mv, int f, float a, float d) {   /* a decision reaches the game `lat` ticks later */
    Pl *p = w->p + i; remember(p, mv, f, w->tick); if (p->nz.lat <= 0 && p->nq == 0) { p->mv = mv; if (f) shoot(w, i, f, a, d, w->tick + 1); return; }
    int due = w->tick + 1 + (int)(p->nz.lat + (uf(w) - .5f) * 2 * p->nz.latn + .5f); if (p->nq > 0 && due <= p->qdue[p->nq - 1]) due = p->qdue[p->nq - 1] + 1; if (p->nq == 4) p->nq = 3; int k = p->nq++; p->qmv[k] = mv; p->qf[k] = f; p->qa[k] = a; p->qd[k] = d; p->qdue[k] = due; }
/* one decision of a battle; act[seat * 4] (move < 0: no new order, she goes on as she was); term[seat * NTERM], done[seat] = 1 on a player's last step. Units: damage and heal / 1000 */
void fs_step1(World *w, const int *act, float *term, uint8_t *done) {
    int was[NP]; for (int i = 0; i < NP; i++) { Pl *p = w->p + i; was[i] = p->alive; memset(p->acc, 0, sizeof p->acc); if (!p->alive) continue; float a, d; int f, mv;
        if (p->bot) { bot(w, i, &mv, &f, &a, &d); p->mv = mv; if (f) fire(w, i, f, a, d); } else { if (act[i * 4] < 0) continue; fs_aim(w, i, act + i * 4, &a, &d); order(w, i, act[i * 4], act[i * 4 + 1], a, d); } }
    for (int t = 0; t < DT; t++) tick(w);
    if (w->nalive <= 1) { w->over = 1; for (int i = 0; i < NP; i++) if (w->p[i].alive) w->p[i].rank = 1; } else if (w->tick > 4000) { w->over = 1; for (int i = 0; i < NP; i++) if (w->p[i].alive) w->p[i].rank = (1 + w->nalive) / 2; }
    for (int i = 0; i < NP; i++) { Pl *p = w->p + i; float *t = term + i * NTERM; done[i] = was[i] && p->rank > 0; for (int k = 0; k < NTERM; k++) t[k] = p->acc[k] / (k < 4 ? 1000 : 1); if (done[i]) { t[6] = (NP - p->rank) / 9.0f; t[7] = p->rank == 1; } }
    see(w); }
void fs_step(char *w0, int n, const int *act, float *term, uint8_t *done, uint8_t *over, float *obs, int threads) {
    #pragma omp parallel for num_threads(threads) schedule(dynamic, 8)
    for (int e = 0; e < n; e++) { World *w = (World *)(w0 + e * WSZ); fs_step1(w, act + e * NP * 4, term + e * NP * NTERM, done + e * NP); over[e] = w->over; for (int i = 0; i < NP; i++) if (!w->p[i].bot) fs_obs1(w, i, obs + (size_t)(e * NP + i) * (NOBS + NHO)); } }
void fs_reset_obs(World *w, int map, const int *br, const float *seat, uint32_t seed, float *obs) { fs_reset(w, map, br, seat, seed); see(w); for (int i = 0; i < NP; i++) fs_obs1(w, i, obs + i * (NOBS + NHO)); }
void fs_info(const World *w, int *o) { for (int i = 0; i < NP; i++) { const Pl *p = w->p + i; int r[8] = {p->br, p->alive, p->rank, (int)p->hp, p->cubes, (int)p->x, (int)p->y, p->bot | p->gasdead << 1}; memcpy(o + i * 8, r, sizeof r); } }

/* player i's attacks that were meant for an enemy (tally) and those of them that hit one, by NBK: how her aim changes over a fight */
void fs_tally(const World *w, int i, int *o) { memcpy(o, w->p[i].tl, sizeof w->p[i].tl); }

/* ---------------------------------------------------------------- trying actions out before one is taken */
static void imagine(World *w, int i, int honest) {   /* a copy of the battle as player i can know it, everyone in it scripted; honest 0: as it is */
    for (int j = 0; j < NP; j++) { Pl *q = w->p + j; Mem *c = &w->mem[i][j]; int me = j == i; q->bot = 1; q->bskill = me ? 1 : .8f; q->bnoise = me ? .03f : .08f; q->bagg = me ? .5f : .6f; q->bstrafe = .5f; q->bkit = me ? 0 : .2f; q->bdodge = me ? .8f : .3f; q->bhold = 0; if (!q->bside) q->bside = 1; if (me || !honest) continue; q->nq = q->ns = 0;
        int age = w->tick - c->t; if (!q->alive) continue; if (age > 100) { q->alive = 0; continue; } if (age <= 0) { q->x = c->x; q->y = c->y; } else { float e = fminf(age, 10); q->x = c->x + c->vx * e; q->y = c->y + c->vy * e; if (blocked(w, q->x, q->y)) { q->x = c->x; q->y = c->y; } } q->hp = fmaxf(c->hp * q->mhp, 1); q->ammo = c->ammo; q->sup = fminf(q->sup, .7f); }
    for (int k = 0; k < NAR; k++) if (w->ar[k].own < 0) w->ar[k].on = 0; for (int k = 0; k < NIT; k++) if (w->it[k].own < 0) w->it[k].on = 0;      /* nobody's: the host has some */
    if (!honest) return; for (int k = 0; k < w->hipj; k++) if (w->pj[k].on && w->pj[k].own != i && !inview(w, i, w->pj[k].x, w->pj[k].y)) w->pj[k].on = 0; for (int k = 0; k < NU; k++) if (w->u[k].on && w->u[k].own != i && !inview(w, i, w->u[k].x, w->u[k].y)) w->u[k].on = 0; }
/* players left, when only some of them were filled in */
void fs_left(World *w, int n) { w->nalive = n; }
int fs_alive(const World *w) { return w->nalive; }
/* the ticks at which player i was last hurt and last attacked: both stop healing */
void fs_since(World *w, int i, int hurt_, int shot) { w->p[i].tdmg = hurt_; w->p[i].tatk = shot; }
/* player i's move now and the orders on their way to the game, 4 at most: (due tick, move, fire, angle, distance) each; move < 0: a shot whose move has arrived already */
void fs_pend(World *w, int i, int mv, int n, const float *q) { Pl *p = w->p + i; p->mv = mv; p->nq = p->ns = 0; for (int j = 0; j < n; j++, q += 5) {
    if (q[1] < 0) { if (p->ns < NLATE) { int k = p->ns++; p->sdue[k] = w->tick + (int)q[0]; p->sf[k] = (int)q[2]; p->sa[k] = q[3]; p->sd[k] = q[4]; } }
    else if (p->nq < 4) { int k = p->nq++; p->qdue[k] = w->tick + (int)q[0]; p->qmv[k] = (int)q[1]; p->qf[k] = (int)q[2]; p->qa[k] = q[3]; p->qd[k] = q[4]; } } }
static World *spare(int n) { static _Thread_local World *b = NULL; static _Thread_local int m = 0; if (n > m) { free(b); b = malloc(n * sizeof(World)); m = n; } return b; }
/* K actions (move, fire, target, offset) of player i, each tried `reps` times for `steps` decisions with everyone scripted afterwards -> their mean reward (weights wt of the NTERM terms; still alive counts as the middle of the places left by then). own_: how many decisions she goes on with the tried move */
static float try1(const World *w0, int i, int mv0, int f0, float a, float d, int rep, int steps, int own_, int honest, const float *wt) {
    World *w = spare(1); memcpy(w, w0, WSZ); w->rng = (uint32_t)(rep + 1) * 2654435761u ^ (uint32_t)w0->tick * 40503u; if (!w->rng) w->rng = 1; imagine(w, i, honest); for (int j = 0; j < NP; j++) memset(w->p[j].acc, 0, sizeof w->p[j].acc);
        for (int s = 0; s < steps && w->p[i].alive && w->nalive > 1; s++) { see(w); for (int j = 0; j < NP; j++) { Pl *p = w->p + j; if (!p->alive) continue; if (j == i && s == 0) { order(w, i, mv0, f0, a, d); continue; } float aa, dd; int f, mv; bot(w, j, &mv, &f, &aa, &dd); if (j == i) { if (s < own_) { mv = mv0; f = 0; } order(w, i, mv, f, aa, dd); } else { p->mv = mv; if (f) fire(w, j, f, aa, dd); } } for (int t = 0; t < DT; t++) tick(w); }
        const Pl *p = w->p + i; float r = 0; for (int t = 0; t < 6; t++) r += wt[t] * p->acc[t] / (t < 4 ? 1000 : 1); r += p->alive ? wt[6] * (NP - (1 + w->nalive) * .5f) / 9 + (w->nalive == 1 ? wt[7] : 0) : wt[6] * (NP - p->rank) / 9.0f; return r; }
void fs_try(const World *w0, int i, int K, const int *act, int reps, int steps, int own_, int honest, const float *wt, float *score, int threads) {
    #pragma omp parallel for num_threads(threads) schedule(dynamic, 1)
    for (int k = 0; k < K * reps; k++) { const int *x = act + k / reps * 4; float a, d; fs_aim(w0, i, x, &a, &d); float r = try1(w0, i, x[0], x[1], a, d, k % reps, steps, own_, honest, wt);
        #pragma omp atomic
        score[k / reps] += r / reps; } }
/* the same without OpenMP and with the aim given: act (K, 4) = move, fire, angle, distance. The bot's own threads share the K between them (its brain/tryout.py) */
void fs_try_aimed(const World *w0, int i, int K, const float *act, int reps, int steps, int own_, int honest, const float *wt, float *score) {
    for (int k = 0; k < K; k++, act += 4) { float r = 0; for (int q = 0; q < reps; q++) r += try1(w0, i, (int)act[0], (int)act[1], act[2], act[3], q, steps, own_, honest, wt); score[k] = r / reps; } }
/* K x reps copies of the battle as player i can know it, her action given in each, for a network that plays them on (fastsim.tryout.NetTryout): out = K * reps Worlds,
 * obs = what everyone sees in them now, (K * reps * 10, NOBS).
 * everyone: the others in the copy are seats for the network too (they see at once, know everyone and their place), else scripted; honest -1: a plain copy with other dice, what the battle itself does next */
void fs_copies(const World *w0, int i, int K, const int *act, int reps, int honest, int everyone, char *out, float *obs, int threads) {
    #pragma omp parallel for num_threads(threads) schedule(dynamic, 8)
    for (int k = 0; k < K * reps; k++) { World *w = (World *)(out + (size_t)k * WSZ); memcpy(w, w0, WSZ); w->rng = (uint32_t)(k % reps + 1) * 2654435761u ^ (uint32_t)w0->tick * 40503u; if (!w->rng) w->rng = 1; Nz mine = w0->p[i].nz; const int *x = act + k / reps * 4; float a, d; fs_aim(w0, i, x, &a, &d);
        if (honest >= 0) { imagine(w, i, honest); w->p[i].bot = 0; w->p[i].nz = mine; if (everyone) for (int j = 0; j < NP; j++) if (j != i) { Pl *q = w->p + j; q->bot = 0; q->nz = (Nz){0, 1, 0, 1, 0, (1 << NP) - 1, 1}; for (int h = 0; h < NP; h++) { w->mem[j][h].t = -100000; w->mem[j][h].tshot = -1000; } } }
        see(w); order(w, i, x[0], x[1], a, d); for (int j = 0; j < NP; j++) if (j != i && !w->p[j].bot) fs_obs1(w, j, obs + ((size_t)k * NP + j) * (NOBS + NHO)); } }
/* the same for n players at once: seat[k] = battle * 10 + player, act (n, K, 4), score (n, K) */
void fs_lessons(const char *w0, int n, const int *seat, int K, const int *act, int reps, int steps, int own_, int honest, const float *wt, float *score, int threads) {
    #pragma omp parallel for num_threads(threads) schedule(dynamic, 1)
    for (int k = 0; k < n * K; k++) { const World *w = (const World *)(w0 + (size_t)(seat[k / K] / NP) * WSZ); const int *x = act + k * 4; float r = 0, a, d; fs_aim(w, seat[k / K] % NP, x, &a, &d); for (int q = 0; q < reps; q++) r += try1(w, seat[k / K] % NP, x[0], x[1], a, d, q, steps, own_, honest, wt); score[k] = r / reps; } }

/* ---------------------------------------------------------------- scenes for the checks (parity.py): set, order, run, read */
void fs_put(World *w, int i, float x, float y, float hp, float ammo, float sup, float hyp) { Pl *p = w->p + i; p->x = x; p->y = y; p->alive = hp > 0; if (hp > 0) p->hp = p->mhp = hp; p->ammo = ammo; p->sup = sup; p->hyp = hyp; p->cd = 0; p->tdmg = p->tatk = -1000; }
void fs_do(World *w, int i, int mv, int f, float a, float d) { w->p[i].mv = mv; if (f) fire(w, i, f, a, d); }
void fs_run(World *w, int n) { for (int t = 0; t < n; t++) tick(w); }
void fs_get(const World *w, int i, float *o) { const Pl *p = w->p + i; int nu = 0, na = 0, np = 0; for (int k = 0; k < NU; k++) nu += w->u[k].on && w->u[k].own == i; for (int k = 0; k < NAR; k++) na += w->ar[k].on && w->ar[k].own == i; for (int k = 0; k < MPJ; k++) np += w->pj[k].on && w->pj[k].own == i;
    float r[16] = {p->x, p->y, p->hp, p->ammo, p->sup, p->hyp, p->stun > w->tick, p->slowu > w->tick, nu, na, np, p->alive, p->air, p->shu > w->tick || (p->csu > w->tick && p->cs > 0), p->invu > w->tick, p->acc[0]}; memcpy(o, r, sizeof r); }

/* for drift.py: what fs_fill does not set, because the observation does not read it: ticks of stun left, walking speed in % and for how long, damage taken off in % and for how long, silence, shield HP, ticks in the gas */
void fs_hold(World *w, int i, const float *s) { Pl *p = w->p + i; int now = w->tick; if (s[0] > 0) p->stun = now + (int)s[0]; if (s[1] < 100) { p->slowa = 0; p->slowp = 100 - s[1]; p->slowu = now + (int)s[2]; } else if (s[1] > 100) { p->spda = 0; p->spdp = s[1] - 100; p->spdu = now + (int)s[2]; }
    if (s[3] > 0) { p->shield = s[3]; p->shu = now + (int)s[4]; } if (s[5] > 0) p->silence = now + (int)s[5]; p->gearsh = s[6]; p->gast = (int)s[7]; }
/* player i now: x, y, hp, alive, ammo, super, cubes, damage dealt, taken, healed, dealt to boxes, moved by something else than walking, traps of his own */
void fs_tell(const World *w, int i, float *o) { const Pl *p = w->p + i; int n = 0; for (int k = 0; k < NIT; k++) n += w->it[k].on && w->it[k].own == i; float r[13] = {p->x, p->y, p->hp, p->alive, p->ammo, p->sup, p->cubes, p->acc[0], p->acc[1], p->acc[2], p->acc[3], p->dash > 0 || p->kt > 0 || p->air, n}; memcpy(o, r, sizeof r); }

/* ---------------------------------------------------------------- the real host's state -> World (what the observation reads) */
/* pl[seat * 16]: brawler, alive, x, y, vx, vy, hp, max hp, ammo (0-3 bars), super fraction, cubes, attack running, gadget ready, hyper ready, hyper on, hidden
 * pj[k * 9]: owner, x, y, vx, vy, row, damage, ticks left, -; un[k * 6]: owner, row, x, y, hp, max; ar[k * 4]: owner, row, x, y; it[k * 4]: owner, row, x, y */
void fs_fill(World *w, int map, int tick, int ring, const uint8_t *tiles, const float *seat, const float *pl, int npj, const float *pj, int nu, const float *un, int na, const float *ar, int ni, const float *it, int nb, const float *bx, int nc, const float *cx) {
    int fresh = w->tick == 0 || tick < w->tick; if (fresh) { if (!w->rng) w->rng = 2463534242u; for (int i = 0; i < NP; i++) { Pl *p = w->p + i; p->tdmg = p->tatk = -1000; p->reveal = p->stun = -1; p->act = -1; p->nextpj = -1; p->dashsk = -1; p->vol = -1; p->br = (int)pl[i * 16]; const float *s = seat + i * NSEAT; p->gad = s[6] > .5f ? (int)BR(p)[s[6] < 1.5f ? B_GD1 : B_GD2] : -1; p->sp = (int)s[7]; p->gears = (int)s[8]; p->slag = (int)s[20]; p->ease = s[27]; memcpy(p->style, s + 21, sizeof p->style); p->nz = (Nz){s[10], s[14], s[16], s[17], s[15], 0, rnd(w)}; for (int j = 0; j < NP; j++) { w->mem[i][j].t = -100000; w->mem[i][j].tshot = -1000; if (uf(w) < s[14]) p->nz.kno |= 1 << j; } } }
    const Map *m = M + map; w->map = map; w->gasring = ring; w->nalive = 0; memcpy(w->c, tiles, m->W * m->H);
    for (int i = 0; i < NP; i++) { Pl *p = w->p + i; const float *r = pl + i * 16; float ohp = p->hp, oam = p->ammo; p->br = (int)r[0]; p->alive = r[1] > .5f; p->x = r[2]; p->y = r[3]; p->vx = r[4]; p->vy = r[5]; p->hp = r[6]; p->mhp = fmaxf(r[7], 1); p->ammo = r[8]; p->sup = r[9]; p->cubes = (int)r[10]; w->nalive += p->alive;
        if (!fresh && p->hp < ohp - 1) p->tdmg = tick; if (!fresh && p->ammo < oam - .5f) { p->tatk = tick; p->reveal = tick + 20; p->cd = (int)ROW(TB_SK, BR(p)[B_WPN])[S_CD]; } else p->cd = p->cd > DT ? p->cd - DT : 0; if (r[11] > .5f) p->reveal = tick + 2; p->gadcd = r[12] > .5f ? 0 : 1 << 29; p->hyp = r[13] > .5f ? 1 : 0; p->hypon = r[14] > .5f ? tick + 2 : 0; if (r[15] > .5f) { p->inv = 1; p->invu = tick + 1; } else p->invu = 0; }
    w->tick = tick; memset(w->pj, 0, sizeof w->pj); w->hipj = npj < MPJ ? npj : MPJ; for (int s = 0; s < w->hipj; s++) { const float *r = pj + s * 9; int o = (int)r[0]; float left = fmaxf(r[7] * hyp2(r[3], r[4]), 1), len = left; for (int k = 0; k < 2; k++) { int sk = (int)BR(w->p + o)[k ? B_ULT : B_WPN]; if (sk >= 0 && (int)ROW(TB_SK, sk)[S_PJ] == (int)r[5]) { len = fmaxf(len, ROW(TB_SK, sk)[S_RANGE]); break; } }      /* how far it has flown sets its damage and width */
        w->pj[s] = (Pj){.on = 1, .own = (int16_t)o, .x = r[1], .y = r[2], .vx = r[3], .vy = r[4], .row = (int16_t)r[5], .dmg = r[6], .left = left, .len = len, .vol = 1 + o}; } w->vol = NP + 1;      /* one volley a player: the shots of a volley may hit once only */
    for (int k = 0; k < NU; k++) { int was = w->u[k].on; w->u[k].on = k < nu; if (k < nu) { const float *r = un + k * 6; Un *u = w->u + k; float ox = u->x, oy = u->y; if (!was || u->row != (int16_t)r[1] || hyp2(r[2] - ox, r[3] - oy) > 400) { u->t0 = tick; u->cd = 10; u->tx = r[2]; u->ty = r[3]; } u->own = (int16_t)r[0]; u->row = (int16_t)r[1]; u->x = r[2]; u->y = r[3]; u->hp = r[4]; u->mhp = r[5]; u->vx = fabsf(r[2] - ox) < 400 ? (r[2] - ox) / DT : 0; u->vy = fabsf(r[3] - oy) < 400 ? (r[3] - oy) / DT : 0; } }
    w->hiar = na < NAR ? na : NAR; for (int k = 0; k < NAR; k++) { Ar *q = w->ar + k; int was = q->on; q->on = k < na; if (k < na) { const float *r = ar + k * 4, *a = ROW(TB_AR, r[1]); if (!was || q->row != (int16_t)r[1] || hyp2(r[2] - q->x, r[3] - q->y) > 400) { *q = (Ar){.on = 1, .t0 = tick}; } q->own = (int16_t)r[0]; q->row = (int16_t)r[1]; q->x = r[2]; q->y = r[3];
        int T = (int)a[A_TYPE] == AT_DELAYED ? (int)a[A_CV] : (int)a[A_T]; q->until = q->t0 + T > tick + 5 ? q->t0 + T : tick + 5; q->dmg = q->own >= 0 ? a[A_DMG] * power(w, w->p + q->own) : 0; } }      /* known since it was first seen; an older one than its kind lasts is about to end */
    w->hiit = ni < NIT ? ni : NIT; for (int k = 0; k < NIT; k++) { It *q = w->it + k; int was = q->on; q->on = k < ni; if (k < ni) { const float *r = it + k * 4; if (!was || q->row != (int16_t)r[1] || hyp2(r[2] - q->x, r[3] - q->y) > 400) *q = (It){.on = 1, .t0 = tick}; q->own = (int16_t)r[0]; q->row = (int16_t)r[1]; q->x = r[2]; q->y = r[3]; if (q->own >= 0) { const Pl *o = w->p + q->own; const float *b = BR(o); q->dmg = 0; for (int s = 0; s < 2 && q->dmg <= 0; s++) { int sk = (int)b[s ? B_WPN : B_ULT]; if (sk >= 0) { const float *z = ROW(TB_SK, sk); if ((int)z[S_ITEM] == q->row || (z[S_PJ] >= 0 && (int)ROW(TB_PJ, z[S_PJ])[P_ITEM] == q->row)) q->dmg = z[S_DMG] * power(w, o); } } } } }
    w->nbox = nb < MBOX ? nb : MBOX; for (int b = 0; b < w->nbox; b++) { w->bx[b] = bx[b * 3]; w->by[b] = bx[b * 3 + 1]; w->bhp[b] = bx[b * 3 + 2]; }
    for (int c = 0; c < MCUBE; c++) { w->con[c] = c < nc; if (c < nc) { w->cx[c] = cx[c * 2]; w->cy[c] = cx[c * 2 + 1]; } } see(w); }
/* the other way: a World as fs_fill takes one, pl (10, 16), pj (MPJ, 10), un (NU, 7), ar (NAR, 5), it (NIT, 5), bx (MBOX, 3), cx (MCUBE, 2), tiles; the last column of pj, un, ar, it is a number that the thing keeps. n = how many of each, then tick, ring */
void fs_dump(const World *w, float *pl, float *pj, float *un, float *ar, float *it, float *bx, float *cx, uint8_t *tiles, int *n) {
    int k[6] = {0}; const Map *m = M + w->map; memcpy(tiles, w->c, m->W * m->H);
    for (int i = 0; i < NP; i++) { const Pl *p = w->p + i; float r[16] = {p->br, p->alive, p->x, p->y, p->vx, p->vy, p->hp, p->mhp, p->ammo, p->sup, p->cubes, p->wave > 0, gadget_ready(w, p), p->hyp >= 1, p->hypon > w->tick, p->invu > w->tick}; memcpy(pl + i * 16, r, sizeof r); }
    for (int s = 0; s < w->hipj; s++) { const Pj *q = w->pj + s; if (!q->on) continue; float r[10] = {q->own, q->x, q->y, q->vx, q->vy, q->row, q->dmg, q->left / fmaxf(hyp2(q->vx, q->vy), 1), 0, s + MPJ * (q->vol % 10000)}; memcpy(pj + 10 * k[0]++, r, sizeof r); }
    for (int s = 0; s < NU; s++) { const Un *q = w->u + s; if (!q->on) continue; float r[7] = {q->own, q->row, q->x, q->y, q->hp, q->mhp, s + NU * q->t0}; memcpy(un + 7 * k[1]++, r, sizeof r); }
    for (int s = 0; s < w->hiar; s++) { const Ar *q = w->ar + s; if (!q->on) continue; float r[5] = {q->own, q->row, q->x, q->y, s + NAR * q->t0}; memcpy(ar + 5 * k[2]++, r, sizeof r); }
    for (int s = 0; s < w->hiit; s++) { const It *q = w->it + s; if (!q->on) continue; float r[5] = {q->own, q->row, q->x, q->y, s + NIT * q->t0}; memcpy(it + 5 * k[3]++, r, sizeof r); }
    for (int b = 0; b < w->nbox; b++) if (w->bhp[b] > 0) { float r[3] = {w->bx[b], w->by[b], w->bhp[b]}; memcpy(bx + 3 * k[4]++, r, sizeof r); } for (int c = 0; c < MCUBE; c++) if (w->con[c]) { float r[2] = {w->cx[c], w->cy[c]}; memcpy(cx + 2 * k[5]++, r, sizeof r); }
    memcpy(n, k, sizeof k); n[6] = w->tick; n[7] = w->gasring; }
void fs_sees(const World *w, int i, int *o) { for (int j = 0; j < NP; j++) o[j] = j != i && w->p[j].alive && visible(w, i, j); }
void fs_last(World *w, int i, int mv, int f) { remember(w->p + i, mv, f, w->tick); if (f == 3 && w->p[i].gad >= 0) { const float *g = ROW(TB_GD, w->p[i].gad); if (g[G_KIND] == 6 && g[G_PJ] >= 0) w->p[i].nextpj = (int)g[G_PJ]; } if (f == 1) w->p[i].nextpj = -1; }
