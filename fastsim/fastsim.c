/* fastsim: Solo Showdown's core rules in plain C, for practice at a few hundred thousand decisions a second.
 * The real game (engine/) stays the judge: numbers come from its tables, rules are fitted to its recordings
 * (python -m fastsim.calib), and a policy trained here is rated on it (python -m fastsim.host).
 * One World = one battle of 10 players on a shipped map, 20 ticks a second, one decision every DT ticks (fs_ticks; 2 as the live bot).
 * The observation and the aim are computed by the same functions for a World simulated here and for one filled from the
 * real host's state (fs_fill), so the policy sees the same thing in both.
 * Left out: gadgets, star powers, gears, hypercharge, summons, status effects, destructible walls. Supers are three
 * families (volley, dash with a landing hit, self heal). */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define NP 10
#define MPJ 160
#define MBOX 48
#define MCUBE 64
#define TL 300.0f
#define MAXW 64
#define NBR 24            /* floats per brawler row (fastsim/__init__.py BR) */
#define KE 6
#define KP 8
#define KB 4
#define KC 4
#define FE 27
#define FP 8
#define FB 6
#define FC 4
#define FS 50
#define NRAY 16
#define NOBS (FS + NRAY * 3 + KE * FE + KP * FP + KB * FB + KC * FC)
#define NTGT (KE + KB)
#define NTERM 8           /* dealt taken healed box cubes kills place win */
#define PI 3.14159265f

enum { SPEED, HP, DMG, NBUL, SPREAD, RANGE, PJS, PJR, RELOAD, WAVES, WGAP, CD, THROWN, MELEE, DS, DE, CRAD, SCH, STYPE, SRANGE, SDMG, SNB, SPJS, SPLASH };

typedef struct { int W, H, nspawn, nbox; uint8_t c[MAXW * MAXW]; /* bit0 blocks shots, bit1 blocks moves, bit2 bush */
    uint8_t ray[MAXW * MAXW][NRAY][3]; float sx[16], sy[16], bx[MBOX], by[MBOX]; } Map;
typedef struct { uint8_t on, kind, sup; int own; float x, y, vx, vy, left, len, dmg, rad, ds, de; int land; } Pj;
typedef struct {
    int br, alive, rank, burst, burst_sup; float x, y, vx, vy, hp, mhp, ammo, sup, aim, adist; int cd, gap, cubes, tdmg, tatk, reveal, air;
    float dvx, dvy; int dash; float acc[NTERM]; int bot; float bskill, bnoise, bagg; int bdir, bhold; int gast, gasdead;
} Pl;
typedef struct { float x, y, hp; int t; } Mem;
typedef struct {
    int map, tick, nalive, over, npj; uint32_t rng; Pl p[NP]; Pj pj[MPJ]; float bx[MBOX], by[MBOX], bhp[MBOX]; int nbox;
    float cx[MCUBE], cy[MCUBE]; int con[MCUBE]; Mem mem[NP][NP]; int gasring; float ab[NP][NTGT], ad[NP][NTGT];
} World;

static Map *M; static int nM; static float *B; static int nB;
static float BOXHP = 8500, REGEN = 0.13f, CUBEHP = 400, CUBEDMG = 0.10f; static int REGEN_T = 60, GAS0 = 240, GASN = 100;
static float DX[NRAY], DY[NRAY]; static int DT = 2;   /* ticks per decision */
static inline const float *BR(const Pl *p) { return B + p->br * NBR; }
static inline uint32_t rnd(World *w) { uint32_t x = w->rng; x ^= x << 13; x ^= x >> 17; x ^= x << 5; return w->rng = x; }
static inline float uf(World *w) { return (rnd(w) >> 8) * (1.0f / 16777216.0f); }
static inline float nf(World *w) { return sqrtf(-2 * logf(uf(w) + 1e-7f)) * cosf(2 * PI * uf(w)); }
static inline int cell(const Map *m, float x, float y) {
    int tx = (int)floorf(x / TL), ty = (int)floorf(y / TL); return tx < 0 || ty < 0 || tx >= m->W || ty >= m->H ? 3 : m->c[ty * m->W + tx]; }
static int los(const Map *m, float x0, float y0, float x1, float y1) {
    float dx = x1 - x0, dy = y1 - y0, d = sqrtf(dx * dx + dy * dy); int n = (int)(d / 100) + 1;
    for (int i = 1; i < n; i++) if (cell(m, x0 + dx * i / n, y0 + dy * i / n) & 1) return 0; return 1; }
static inline int ring_at(int tick) { int t = tick - GAS0; return t > 0 ? t / GASN : 0; }
static inline float gasm(const Map *m, const World *w, float x, float y) {   /* tiles to the gas edge, < 0 = inside the gas */
    float a = fminf(x, y) / TL, b = fminf(m->W * TL - x, m->H * TL - y) / TL; return fminf(a, b) - w->gasring; }

void fs_ticks(int n) { DT = n; }
void fs_config(float boxhp, float regen, int regen_t, float cubehp, float cubedmg, int gas0, int gasn) {
    BOXHP = boxhp; REGEN = regen; REGEN_T = regen_t; CUBEHP = cubehp; CUBEDMG = cubedmg; GAS0 = gas0; GASN = gasn; }
int fs_sizes(int *o) { o[0] = NOBS; o[1] = sizeof(World); o[2] = NTGT; o[3] = NTERM; o[4] = FS + NRAY * 3; o[5] = KE; o[6] = FE; o[7] = KP; o[8] = FP; o[9] = KB; o[10] = FB; o[11] = KC; o[12] = FC; return 13; }
void fs_brawlers(const float *b, int n) { free(B); B = malloc(sizeof(float) * n * NBR); memcpy(B, b, sizeof(float) * n * NBR); nB = n; }
void fs_maps(int n) { free(M); M = calloc(n, sizeof(Map)); nM = n; for (int k = 0; k < NRAY; k++) { DX[k] = cosf(k * PI / 8); DY[k] = sinf(k * PI / 8); } }
void fs_map(int i, int W, int H, const uint8_t *c, int ns, const float *sx, const float *sy, int nb, const float *bx, const float *by) {
    Map *m = M + i; m->W = W; m->H = H; memcpy(m->c, c, W * H); m->nspawn = ns; m->nbox = nb;
    memcpy(m->sx, sx, 4 * ns); memcpy(m->sy, sy, 4 * ns); memcpy(m->bx, bx, 4 * nb); memcpy(m->by, by, 4 * nb);
    for (int t = 0; t < W * H; t++) for (int k = 0; k < NRAY; k++) {
        float x = (t % W + .5f) * TL, y = (t / W + .5f) * TL; int d[3] = {20, 20, 20};
        for (int s = 1; s < 20; s++) { int q = cell(m, x + DX[k] * s * 150, y + DY[k] * s * 150);
            for (int b = 0; b < 3; b++) if ((q >> b & 1) && d[b] == 20) d[b] = s; }
        for (int b = 0; b < 3; b++) m->ray[t][k][b] = d[b]; } }

/* ---------------------------------------------------------------- battle */
static void drop_cubes(World *w, float x, float y, int n) {
    for (int i = 0; i < MCUBE && n > 0; i++) if (!w->con[i]) { float a = uf(w) * 2 * PI, r = n > 1 ? 250 : 60; w->con[i] = 1;
        w->cx[i] = x + cosf(a) * r; w->cy[i] = y + sinf(a) * r; if (cell(M + w->map, w->cx[i], w->cy[i]) & 2) { w->cx[i] = x; w->cy[i] = y; } n--; } }
static void hurt(World *w, int v, int by, float d) {
    Pl *p = w->p + v; if (!p->alive || p->air > 0) return; if (d > p->hp) d = p->hp; p->hp -= d; p->tdmg = w->tick; p->acc[1] += d;
    if (by >= 0) { Pl *q = w->p + by; q->acc[0] += d; q->sup = fminf(1, q->sup + d * BR(q)[SCH]); }
    if (p->hp <= 0.5f) { p->hp = 0; p->alive = 0; p->gasdead = by < 0; p->rank = w->nalive--; if (by >= 0) w->p[by].acc[5] += 1; drop_cubes(w, p->x, p->y, p->cubes / 3 + 1 > 5 ? 5 : p->cubes / 3 + 1); } }
static void hurt_box(World *w, int b, int by, float d) {
    if (w->bhp[b] <= 0) return; if (d > w->bhp[b]) d = w->bhp[b]; w->bhp[b] -= d; if (by >= 0) w->p[by].acc[3] += d;
    if (w->bhp[b] <= 0) drop_cubes(w, w->bx[b], w->by[b], 1); }
static void splash(World *w, int own, float x, float y, float r, float d) {
    for (int i = 0; i < NP; i++) if (i != own && w->p[i].alive && hypotf(w->p[i].x - x, w->p[i].y - y) < r + BR(w->p + i)[CRAD]) hurt(w, i, own, d);
    for (int b = 0; b < w->nbox; b++) if (w->bhp[b] > 0 && hypotf(w->bx[b] - x, w->by[b] - y) < r + 150) hurt_box(w, b, own, d); }
static void shoot(World *w, int i, float a, float dist, int sup) {   /* one wave of the main attack or a volley super */
    Pl *p = w->p + i; const float *b = BR(p); float mul = 1 + CUBEDMG * p->cubes, dmg = (sup ? b[SDMG] : b[DMG]) * mul, rng = sup ? b[SRANGE] : b[RANGE];
    int n = (int)(sup ? b[SNB] : b[NBUL]); if (n < 1) n = 1;
    if (!sup && b[MELEE] > .5f) {
        float half = fmaxf(b[SPREAD], 60) * PI / 360;
        for (int j = 0; j < NP; j++) { Pl *q = w->p + j; if (j == i || !q->alive) continue; float dx = q->x - p->x, dy = q->y - p->y, d = hypotf(dx, dy);
            float da = fabsf(remainderf(atan2f(dy, dx) - a, 2 * PI)); if (d < rng + BR(q)[CRAD] && (da < half || d < 200) && los(M + w->map, p->x, p->y, q->x, q->y)) hurt(w, j, i, dmg); }
        for (int k = 0; k < w->nbox; k++) if (w->bhp[k] > 0) { float dx = w->bx[k] - p->x, dy = w->by[k] - p->y; if (hypotf(dx, dy) < rng + 150 && fabsf(remainderf(atan2f(dy, dx) - a, 2 * PI)) < half) hurt_box(w, k, i, dmg); }
        return; }
    float sp = (sup ? b[SPJS] : b[PJS]), wide = sup ? 0 : b[SPREAD] * PI / 180;
    for (int k = 0; k < n; k++) {
        int s = 0; while (s < MPJ && w->pj[s].on) s++; if (s == MPJ) return; Pj *q = w->pj + s; float aa = a + (n > 1 ? wide * ((float)k / (n - 1) - .5f) : 0);
        if (!sup && b[WAVES] > 1.5f && n == 1) aa += wide * (uf(w) - .5f);
        *q = (Pj){1, b[THROWN] > .5f && !sup, sup, i, p->x, p->y, cosf(aa) * sp, sinf(aa) * sp, rng, rng, dmg, b[PJR], b[DS], b[DE], 0};
        if (q->kind) { float d = fminf(fmaxf(dist, 100), rng); q->len = q->left = d; q->rad = b[SPLASH]; } } }
static void fire(World *w, int i, int f, float a, float dist) {
    Pl *p = w->p + i; const float *b = BR(p); if (p->air > 0 || p->dash > 0) return;
    if (f == 1 && p->ammo >= 1 && p->cd <= 0 && p->burst == 0) { p->ammo -= 1; p->cd = (int)b[CD]; p->burst = (int)b[WAVES]; p->gap = 0; p->burst_sup = 0; p->aim = a; p->adist = dist; p->tatk = w->tick; p->reveal = w->tick + 20; }
    else if (f == 2 && p->sup >= 1) { p->sup = 0; p->tatk = w->tick; p->reveal = w->tick + 20;
        if (b[STYPE] < .5f) shoot(w, i, a, dist, 1);
        else if (b[STYPE] < 1.5f) { float d = fminf(fmaxf(dist, 300), b[SRANGE]); int t = (int)ceilf(d / 75); if (t < 1) t = 1; p->dash = t; p->air = t; p->dvx = cosf(a) * d / t; p->dvy = sinf(a) * d / t; splash(w, i, p->x, p->y, 450, b[SDMG] * (1 + CUBEDMG * p->cubes)); }
        else { float h = p->mhp * .35f; p->hp = fminf(p->mhp, p->hp + h); } } }
static void place(World *w, int seat, int br) {
    Pl *p = w->p + seat; p->br = br; p->hp = p->mhp = BR(p)[HP]; p->ammo = 3; p->alive = 1; p->rank = 0; p->tdmg = p->tatk = -1000; p->reveal = -1; }
void fs_reset(World *w, int map, const int *br, const float *bot, uint32_t seed) {   /* bot[seat * 4]: on, lead skill, aim noise, aggression */
    memset(w, 0, sizeof *w); w->rng = seed * 2654435761u + 12345u; if (!w->rng) w->rng = 1; for (int i = 0; i < 4; i++) rnd(w);
    w->map = map; Map *m = M + map; w->nalive = NP; int o[16]; for (int i = 0; i < m->nspawn; i++) o[i] = i;
    for (int i = m->nspawn - 1; i > 0; i--) { int j = rnd(w) % (i + 1), t = o[i]; o[i] = o[j]; o[j] = t; }
    for (int i = 0; i < NP; i++) { place(w, i, br[i]); w->p[i].x = m->sx[o[i]]; w->p[i].y = m->sy[o[i]]; Pl *p = w->p + i; p->bot = bot[i * 4] > .5f; p->bskill = bot[i * 4 + 1]; p->bnoise = bot[i * 4 + 2]; p->bagg = bot[i * 4 + 3]; }
    w->nbox = m->nbox; for (int b = 0; b < m->nbox; b++) { w->bx[b] = m->bx[b]; w->by[b] = m->by[b]; w->bhp[b] = BOXHP; }
    for (int k = 17 + rnd(w) % 4, n = w->nbox; n > k; n--) { int b = rnd(w) % n; w->nbox = n - 1; w->bx[b] = w->bx[n - 1]; w->by[b] = w->by[n - 1]; w->bhp[n - 1] = 0; }
    for (int i = 0; i < NP; i++) for (int j = 0; j < NP; j++) w->mem[i][j].t = -100000; }
static inline int blocked(const Map *m, float x, float y) {   /* a brawler's body is about half a tile wide */
    const float r = 125; return (cell(m, x - r, y - r) | cell(m, x + r, y - r) | cell(m, x - r, y + r) | cell(m, x + r, y + r)) & 2; }
static void walk(const Map *m, Pl *p, float vx, float vy) {
    float x = p->x + vx, y = p->y + vy;
    if (!blocked(m, x, y)) { p->x = x; p->y = y; } else if (vx != 0 && !blocked(m, x, p->y)) p->x = x; else if (vy != 0 && !blocked(m, p->x, y)) p->y = y; }
static void tick(World *w, const int *mv) {
    Map *m = M + w->map; w->tick++; if ((w->tick & 7) == 0) w->gasring = ring_at(w->tick);
    for (int i = 0; i < NP; i++) { Pl *p = w->p + i; if (!p->alive) { p->vx = p->vy = 0; continue; } const float *b = BR(p); float ox = p->x, oy = p->y;
        if (p->dash > 0) { p->x = fminf(fmaxf(p->x + p->dvx, 150), m->W * TL - 150); p->y = fminf(fmaxf(p->y + p->dvy, 150), m->H * TL - 150);
            if (--p->dash == 0) { for (int r = 0; r < 12 && blocked(m, p->x, p->y); r++) for (int k = 0; k < 8; k++) { float x = p->x + cosf(k * PI / 4) * 75 * (r + 1), y = p->y + sinf(k * PI / 4) * 75 * (r + 1); if (!blocked(m, x, y)) { p->x = x; p->y = y; break; } } } }
        else if (mv[i] > 0) walk(m, p, DX[mv[i] - 1] * b[SPEED], DY[mv[i] - 1] * b[SPEED]);
        p->vx = p->x - ox; p->vy = p->y - oy; if (p->air > 0) p->air--; if (p->cd > 0) p->cd--;
        if (p->ammo < 3) p->ammo = fminf(3, p->ammo + 1 / b[RELOAD]);
        if (p->burst > 0 && --p->gap < 0) { shoot(w, i, p->aim, p->adist, 0); p->burst--; p->gap = (int)b[WGAP] - 1; }
        for (int c = 0; c < MCUBE; c++) if (w->con[c] && fabsf(w->cx[c] - p->x) < 260 && hypotf(w->cx[c] - p->x, w->cy[c] - p->y) < 260 && p->air <= 0) { w->con[c] = 0; p->cubes++; p->mhp += CUBEHP; p->hp += CUBEHP; p->acc[4] += 1; }
        float g = gasm(m, w, p->x, p->y);
        if (g < 0) { p->gast++; if (w->tick % 20 == 0) { float s = p->gast / 20.0f, pc = .20f + (s > 5 ? (s - 5) * .05f : 0); hurt(w, i, -1, p->mhp * pc); } } else p->gast = 0;
        if (p->alive && w->tick % 20 == 0 && p->hp < p->mhp && w->tick - p->tdmg > REGEN_T && w->tick - p->tatk > REGEN_T) { float h = fminf(p->mhp - p->hp, p->mhp * REGEN); p->hp += h; p->acc[2] += h; } }
    for (int s = 0; s < MPJ; s++) { Pj *q = w->pj + s; if (!q->on) continue; float v = hypotf(q->vx, q->vy);
        if (q->kind) { q->x += q->vx; q->y += q->vy; q->left -= v; if (q->left <= 0) { splash(w, q->own, q->x, q->y, q->rad, q->dmg); q->on = 0; } continue; }
        float st = fminf(v, q->left); int n = (int)(st / 100) + 1; float dx = q->vx / v * st / n, dy = q->vy / v * st / n;
        for (int k = 0; k < n && q->on; k++) { q->x += dx; q->y += dy; q->left -= st / n; if (cell(m, q->x, q->y) & 1) { q->on = 0; break; }
            float f = 1; if (q->de > 0) { float t = (1 - q->left / q->len) / .85f; f = (q->ds + (q->de - q->ds) * fminf(t, 1)) / 100; }
            for (int i = 0; i < NP; i++) { Pl *p = w->p + i; if (i == q->own || !p->alive || p->air > 0) continue; float r = q->rad + BR(p)[CRAD], ex = p->x - q->x, ey = p->y - q->y; if (ex * ex + ey * ey < r * r) { hurt(w, i, q->own, q->dmg * f); q->on = 0; break; } }
            if (q->on) for (int b = 0; b < w->nbox; b++) if (w->bhp[b] > 0) { float ex = w->bx[b] - q->x, ey = w->by[b] - q->y, r = q->rad + 150; if (ex * ex + ey * ey < r * r) { hurt_box(w, b, q->own, q->dmg * f); q->on = 0; break; } } }
        if (q->left <= 0) q->on = 0; } }

/* ---------------------------------------------------------------- what a player can see */
static int visible(const World *w, int i, int j) {   /* nbpc.fair: the camera trapezoid and the bush rule */
    const Map *m = M + w->map; const Pl *a = w->p + i, *b = w->p + j; float cam = fminf(fmaxf(a->x, 3000), m->W * TL - 3000), rx = b->x - cam, ry = b->y - a->y;
    if (!(fabsf(rx) < 3850 - .138f * ry && ry > -3090 && ry < 2330)) return 0;
    if ((cell(m, b->x, b->y) & 4) && hypotf(b->x - a->x, b->y - a->y) > 900 && w->tick >= b->reveal) return 0; return 1; }
static int inview(const World *w, int i, float x, float y) {
    const Map *m = M + w->map; const Pl *a = w->p + i; float cam = fminf(fmaxf(a->x, 3000), m->W * TL - 3000), rx = x - cam, ry = y - a->y; return fabsf(rx) < 3850 - .138f * ry && ry > -3090 && ry < 2330; }
void fs_see(World *w) { for (int i = 0; i < NP; i++) if (w->p[i].alive) for (int j = 0; j < NP; j++) if (j != i) { if (!w->p[j].alive) w->mem[i][j].t = -100000; else if (visible(w, i, j)) w->mem[i][j] = (Mem){w->p[j].x, w->p[j].y, w->p[j].hp, w->tick}; } }
static void meet(float dx, float dy, float vx, float vy, float s, float *a, float *d) {   /* where a shot fired now meets a mover */
    float t = 0; for (int k = 0; k < 4; k++) { float x = dx + vx * t, y = dy + vy * t; t = hypotf(x, y) / fmaxf(s, 1) + 1; if (t > 30) t = 30; } dx += vx * t; dy += vy * t; *a = atan2f(dy, dx); *d = hypotf(dx, dy); }
void fs_obs1(World *w, int i, float *o) {
    memset(o, 0, sizeof(float) * NOBS); Pl *p = w->p + i; for (int k = 0; k < NTGT; k++) { w->ab[i][k] = 0; w->ad[i][k] = -1; } if (!p->alive) return;
    const Map *m = M + w->map; const float *b = BR(p); float W = m->W * TL, H = m->H * TL, R = 3000; int k = 0;
    float s[] = {p->hp / p->mhp, p->hp / 10000, p->ammo / 3, p->ammo >= 1, p->ammo - floorf(p->ammo), p->sup >= 1, (cell(m, p->x, p->y) >> 2) & 1, p->vx / 40, p->vy / 40, p->cubes / 10.0f, w->nalive / 10.0f, w->tick / 3000.0f, w->gasring / 30.0f,
        ((w->tick < GAS0 ? GAS0 - w->tick : GASN - (w->tick - GAS0) % GASN)) / 240.0f, fmaxf(fminf(gasm(m, w, p->x, p->y), 10), -5) / 10, gasm(m, w, p->x, p->y) < 0,
        (p->x - W / 2) / (W / 2), (p->y - H / 2) / (H / 2), fminf(p->x / TL - w->gasring, 10) / 10, fminf((W - p->x) / TL - w->gasring, 10) / 10, fminf(p->y / TL - w->gasring, 10) / 10, fminf((H - p->y) / TL - w->gasring, 10) / 10,
        fminf(w->tick - p->tdmg, 100) / 100.0f, fminf(w->tick - p->tatk, 100) / 100.0f, p->cd / 10.0f, p->air > 0, (w->tick - p->tdmg > REGEN_T && w->tick - p->tatk > REGEN_T), 1,
        b[RANGE] / 3000, b[SPEED] / 40, b[RELOAD] / 60, b[PJS] / 200, b[SPREAD] / 100, b[NBUL] / 5, b[WAVES] / 6, b[THROWN], b[MELEE], b[HP] / 10000, b[DMG] / 4000, b[DE] > 0 ? b[DS] / 100 : 1, b[STYPE] < .5f, b[STYPE] > .5f && b[STYPE] < 1.5f, b[STYPE] > 1.5f, b[SRANGE] / 3000, b[SDMG] / 4000, b[CD] / 20, b[SPLASH] / 600, b[PJR] / 300};
    _Static_assert(sizeof s / 4 <= FS, "self"); memcpy(o, s, sizeof s); k = FS;
    int tx = (int)(p->x / TL), ty = (int)(p->y / TL); tx = tx < 0 ? 0 : tx >= m->W ? m->W - 1 : tx; ty = ty < 0 ? 0 : ty >= m->H ? m->H - 1 : ty;
    for (int r = 0; r < NRAY; r++) for (int c = 0; c < 3; c++) o[k++] = 1 - m->ray[ty * m->W + tx][r][c] / 20.0f;
    /* enemies: seen now, or remembered for 10 s */
    int id[NP], n = 0; float key[NP]; for (int j = 0; j < NP; j++) { Mem *q = &w->mem[i][j]; int age = w->tick - q->t; if (j == i || !w->p[j].alive || age > 200) continue; float d = hypotf(q->x - p->x, q->y - p->y) + age * 15; int a = n++; while (a > 0 && key[a - 1] > d) { key[a] = key[a - 1]; id[a] = id[a - 1]; a--; } key[a] = d; id[a] = j; }
    for (int a = 0; a < KE; a++, k += FE) { if (a >= n) continue; int j = id[a]; Pl *q = w->p + j; Mem *u = &w->mem[i][j]; const float *c = BR(q); int now = u->t == w->tick; float dx = u->x - p->x, dy = u->y - p->y, d = hypotf(dx, dy) + 1, vx = now ? q->vx : 0, vy = now ? q->vy : 0, ma, md; meet(dx, dy, vx, vy, b[PJS], &ma, &md);
        w->ab[i][a] = ma; w->ad[i][a] = md; float e[FE] = {1, now, (w->tick - u->t) / 200.0f, dx / R, dy / R, d / R, dx / d, dy / d, vx / 40, vy / 40, u->hp / 10000, u->hp / q->mhp, q->cubes / 10.0f, los(m, p->x, p->y, u->x, u->y), md < b[RANGE] + 150, d < c[RANGE] + 150,
            cosf(ma), sinf(ma), fminf(u->hp / fmaxf(b[DMG] * b[NBUL] * b[WAVES], 1), 12) / 4, c[RANGE] / 3000, c[SPEED] / 40, c[RELOAD] / 60, c[PJS] / 200, c[THROWN], c[MELEE], c[DMG] * c[NBUL] * c[WAVES] / 6000, (cell(m, u->x, u->y) >> 2) & 1}; memcpy(o + k, e, sizeof e); }
    /* enemy shots, the soonest to pass first */
    int pi[KP]; float pk[KP]; n = 0; for (int s2 = 0; s2 < MPJ; s2++) { Pj *q = w->pj + s2; if (!q->on || q->own == i || !inview(w, i, q->x, q->y)) continue; float rx = p->x - q->x, ry = p->y - q->y, vv = q->vx * q->vx + q->vy * q->vy + 1, t = (rx * q->vx + ry * q->vy) / vv; if (t < 0 && !q->kind) t = 40; float key2 = t; int a = n < KP ? n++ : KP; if (a == KP) { if (pk[KP - 1] <= key2) continue; a = KP - 1; } while (a > 0 && pk[a - 1] > key2) { pk[a] = pk[a - 1]; pi[a] = pi[a - 1]; a--; } pk[a] = key2; pi[a] = s2; }
    for (int a = 0; a < KP; a++, k += FP) { if (a >= n) continue; Pj *q = w->pj + pi[a]; float t = fmaxf(fminf(pk[a], 40), 0), mx = q->x + q->vx * t - p->x, my = q->y + q->vy * t - p->y; float e[FP] = {1, (q->x - p->x) / R, (q->y - p->y) / R, q->vx / 200, q->vy / 200, t / 40, fmaxf(fminf(mx, 1500), -1500) / 1500, fmaxf(fminf(my, 1500), -1500) / 1500}; memcpy(o + k, e, sizeof e); }
    int bi[KB]; float bk[KB]; n = 0; for (int c = 0; c < w->nbox; c++) if (w->bhp[c] > 0 && inview(w, i, w->bx[c], w->by[c])) { float d = hypotf(w->bx[c] - p->x, w->by[c] - p->y); int a = n < KB ? n++ : KB; if (a == KB) { if (bk[KB - 1] <= d) continue; a = KB - 1; } while (a > 0 && bk[a - 1] > d) { bk[a] = bk[a - 1]; bi[a] = bi[a - 1]; a--; } bk[a] = d; bi[a] = c; }
    for (int a = 0; a < KB; a++, k += FB) { if (a >= n) continue; int c = bi[a]; float dx = w->bx[c] - p->x, dy = w->by[c] - p->y; w->ab[i][KE + a] = atan2f(dy, dx); w->ad[i][KE + a] = hypotf(dx, dy); float e[FB] = {1, dx / R, dy / R, hypotf(dx, dy) / R, w->bhp[c] / 10000, los(m, p->x, p->y, w->bx[c], w->by[c])}; memcpy(o + k, e, sizeof e); }
    n = 0; for (int c = 0; c < MCUBE; c++) if (w->con[c] && inview(w, i, w->cx[c], w->cy[c])) { float d = hypotf(w->cx[c] - p->x, w->cy[c] - p->y); int a = n < KC ? n++ : KC; if (a == KC) { if (bk[KC - 1] <= d) continue; a = KC - 1; } while (a > 0 && bk[a - 1] > d) { bk[a] = bk[a - 1]; bi[a] = bi[a - 1]; a--; } bk[a] = d; bi[a] = c; }
    for (int a = 0; a < KC; a++, k += FC) { if (a >= n) continue; int c = bi[a]; float dx = w->cx[c] - p->x, dy = w->cy[c] - p->y; float e[FC] = {1, dx / R, dy / R, hypotf(dx, dy) / R}; memcpy(o + k, e, sizeof e); } }
/* policy action (move 0-16, fire 0-2, target 0..NTGT-1, offset 0-8) -> aim (radians) and distance; a missing target aims along the move */
void fs_aim(const World *w, int i, const int *a, float *ang, float *dist) {
    float d = w->ad[i][a[2]], base = d < 0 ? (a[0] > 0 ? (a[0] - 1) * PI / 8 : 0) : w->ab[i][a[2]]; if (a[1] == 2 && BR(w->p + i)[STYPE] > .5f) { base = a[0] > 0 ? (a[0] - 1) * PI / 8 : base; d = 1e9; *ang = base; *dist = d; return; }
    *ang = base + (a[3] - 4) * 4.0f * PI / 180; *dist = d < 0 ? 1e9 : d; }

/* ---------------------------------------------------------------- scripted opponents: roughly the native AI */
static void bot(World *w, int i, int *mv, int *f, float *ang, float *dist) {
    Pl *p = w->p + i; const Map *m = M + w->map; const float *b = BR(p); int e = -1; float ed = 1e9; *f = 0; *ang = 0; *dist = 0;
    for (int j = 0; j < NP; j++) if (j != i && w->p[j].alive && w->mem[i][j].t == w->tick) { float d = hypotf(w->p[j].x - p->x, w->p[j].y - p->y); if (d < ed) { ed = d; e = j; } }
    float gx = 0, gy = 0; int go = 0; float rng = b[RANGE];
    if (e >= 0) { Pl *q = w->p + e; int l = los(m, p->x, p->y, q->x, q->y) || b[THROWN] > .5f; float a, d; meet(q->x - p->x, q->y - p->y, q->vx * p->bskill, q->vy * p->bskill, b[PJS], &a, &d);
        if (l && d < rng && uf(w) < .3f + .5f * p->bagg) { *f = p->sup >= 1 && b[STYPE] < .5f && d < b[SRANGE] ? 2 : 1; *ang = a + nf(w) * p->bnoise; *dist = d; }
        float want = rng * (.45f + .4f * (1 - p->bagg)); if (p->hp < p->mhp * .35f && p->bagg < .8f) want = 3000; gx = q->x - p->x; gy = q->y - p->y; if (ed < want) { gx = -gx; gy = -gy; } go = ed < 2700 || p->bagg > .5f; }
    if (!go || ed > 2400) { float bd = 1e9; int t = 0; for (int c = 0; c < MCUBE; c++) if (w->con[c]) { float d = hypotf(w->cx[c] - p->x, w->cy[c] - p->y); if (d < bd && d < 2700) { bd = d; gx = w->cx[c] - p->x; gy = w->cy[c] - p->y; go = 1; t = 1; } }
        if (!t) for (int c = 0; c < w->nbox; c++) if (w->bhp[c] > 0) { float d = hypotf(w->bx[c] - p->x, w->by[c] - p->y); if (d < bd && d < 3600) { bd = d; gx = w->bx[c] - p->x; gy = w->by[c] - p->y; go = 1; if (d < rng * .8f && *f == 0 && los(m, p->x, p->y, w->bx[c], w->by[c])) { *f = uf(w) < .4f; *ang = atan2f(gy, gx); *dist = d; if (d < 600) go = 0; } } } }
    if (gasm(m, w, p->x, p->y) < 2.5f) { gx = m->W * TL / 2 - p->x; gy = m->H * TL / 2 - p->y; go = 1; p->bhold = 0; }
    if (p->bhold > 0) { p->bhold--; *mv = p->bdir; } else { int d = go ? ((int)lroundf(atan2f(gy, gx) / (PI / 8)) & 15) : (int)(rnd(w) & 15);
        for (int k = 0; k < 9; k++) { int s = uf(w) < .5f ? 1 : -1, c = (d + s * ((k + 1) / 2) + 16) & 15, u = (d - s * ((k + 1) / 2) + 16) & 15; if (!blocked(m, p->x + DX[c] * 200, p->y + DY[c] * 200)) { d = c; break; } if (!blocked(m, p->x + DX[u] * 200, p->y + DY[u] * 200)) { d = u; break; } }
        p->bdir = d + 1; p->bhold = 1 + rnd(w) % (go ? 4 : 12); *mv = p->bdir; } }

/* one decision of a battle; act[seat * 4]; term[seat * NTERM], done[seat] = 1 on a player's last step. Units: damage and heal / 1000 */
void fs_step1(World *w, const int *act, float *term, uint8_t *done) {
    int mv[NP]; int was[NP]; for (int i = 0; i < NP; i++) { Pl *p = w->p + i; was[i] = p->alive; mv[i] = 0; memset(p->acc, 0, sizeof p->acc); if (!p->alive) continue; float a, d; int f;
        if (p->bot) bot(w, i, mv + i, &f, &a, &d); else { mv[i] = act[i * 4]; f = act[i * 4 + 1]; fs_aim(w, i, act + i * 4, &a, &d); }
        if (f) fire(w, i, f, a, d); }
    for (int t = 0; t < DT; t++) tick(w, mv);
    if (w->nalive <= 1) { w->over = 1; for (int i = 0; i < NP; i++) if (w->p[i].alive) w->p[i].rank = 1; } else if (w->tick > 4000) { w->over = 1; for (int i = 0; i < NP; i++) if (w->p[i].alive) w->p[i].rank = (1 + w->nalive) / 2; }
    for (int i = 0; i < NP; i++) { Pl *p = w->p + i; float *t = term + i * NTERM; done[i] = was[i] && p->rank > 0; for (int k = 0; k < NTERM; k++) t[k] = p->acc[k] / (k < 4 ? 1000 : 1); if (done[i]) { t[6] = (NP - p->rank) / 9.0f; t[7] = p->rank == 1; } }
    fs_see(w); }
void fs_step(World *w, int n, const int *act, float *term, uint8_t *done, uint8_t *over, float *obs, int threads) {
    #pragma omp parallel for num_threads(threads) schedule(static)
    for (int e = 0; e < n; e++) { fs_step1(w + e, act + e * NP * 4, term + e * NP * NTERM, done + e * NP); over[e] = w[e].over; for (int i = 0; i < NP; i++) if (!w[e].p[i].bot) fs_obs1(w + e, i, obs + (e * NP + i) * NOBS); } }
void fs_reset_obs(World *w, int map, const int *br, const float *bot, uint32_t seed, float *obs) { fs_reset(w, map, br, bot, seed); fs_see(w); for (int i = 0; i < NP; i++) fs_obs1(w, i, obs + i * NOBS); }
void fs_info(const World *w, int *o) { for (int i = 0; i < NP; i++) { const Pl *p = w->p + i; int r[8] = {p->br, p->alive, p->rank, (int)p->hp, p->cubes, (int)p->x, (int)p->y, p->bot | p->gasdead << 1}; memcpy(o + i * 8, r, sizeof r); } }

/* ---------------------------------------------------------------- the real host's state -> World (the observation's inputs only) */
/* pl[seat * 12]: brawler, alive, x, y, vx, vy, hp, max hp, ammo (0-3), super ready, cubes, attack running */
void fs_fill(World *w, int map, int tick, int ring, const float *pl, int npj, const float *pj, int nb, const float *bx, int nc, const float *cx) {
    if (w->tick == 0 || tick < w->tick) { for (int i = 0; i < NP; i++) { w->p[i].tdmg = w->p[i].tatk = -1000; w->p[i].reveal = -1; for (int j = 0; j < NP; j++) w->mem[i][j].t = -100000; } }
    w->map = map; w->gasring = ring; w->nalive = 0;
    for (int i = 0; i < NP; i++) { Pl *p = w->p + i; const float *r = pl + i * 12; float ohp = p->hp, oam = p->ammo; p->br = (int)r[0]; p->alive = r[1] > .5f; p->x = r[2]; p->y = r[3]; p->vx = r[4]; p->vy = r[5]; p->hp = r[6]; p->mhp = fmaxf(r[7], 1); p->ammo = r[8]; p->sup = r[9]; p->cubes = (int)r[10]; w->nalive += p->alive;
        if (w->tick && p->hp < ohp - 1) p->tdmg = tick; if (w->tick && p->ammo < oam - .5f) { p->tatk = tick; p->reveal = tick + 20; p->cd = (int)BR(p)[CD]; } else p->cd = p->cd > DT ? p->cd - DT : 0; if (r[11] > .5f) p->reveal = tick + 2; }
    w->tick = tick; for (int s = 0; s < MPJ; s++) w->pj[s].on = 0;
    for (int s = 0; s < npj && s < MPJ; s++) { const float *r = pj + s * 6; w->pj[s] = (Pj){.on = 1, .kind = r[5] > .5f, .own = (int)r[0], .x = r[1], .y = r[2], .vx = r[3], .vy = r[4]}; }
    w->nbox = nb < MBOX ? nb : MBOX; for (int b = 0; b < w->nbox; b++) { w->bx[b] = bx[b * 3]; w->by[b] = bx[b * 3 + 1]; w->bhp[b] = bx[b * 3 + 2]; }
    for (int c = 0; c < MCUBE; c++) { w->con[c] = c < nc; if (c < nc) { w->cx[c] = cx[c * 2]; w->cy[c] = cx[c * 2 + 1]; } } fs_see(w); }
