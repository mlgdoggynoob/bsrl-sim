/* spawn_fix (2026-11-04): the child objects that the shipped client libg does NOT create.
 *
 * Evidence (see the report): libg v68.279 is the client build of the shared logic; the server-only code that creates the children
 * of an explosion is compiled out. Examples: the area apply 0xb29494 returns early for every area type outside the mask
 * 0x10400440000001 (Damage, ...), BulletExplosion (type 5) is only read at 0xb76e80 (z of the area), the projectile end 0xb75998
 * calls the ChainBullet getter 0xafa920 at 0xb76118 and throws the result away. The offline battle therefore never has the
 * server's part; here it is re-implemented with libg's own spawn function.
 *
 * BulletExplosion (area data +0x118 == 5): N = CustomValue (+0x13c) copies of BulletExplosionBullet (+0x78) leave the area's
 * position evenly spread over 360 degrees, starting at the angle of the parent's flight (area +0x140; a chained area, which has
 * no projectile, the angle of the area it chains from) plus BulletAngleOffset (+0x188, degrees: Grom's hypercharged second
 * burst 45 = the diagonals; NB_SPAWNFIX_ANGLE=0 leaves it out), each flying
 * BulletExplosionBulletDistance (+0x144) * 100 world units. BulletExplosionBulletOffset (+0x148, units, 31 rows: Bonnie's
 * hypercharged teeth 500, Byron's 600, Chester's 300, 8-Bit's bonus shot 600, bosses) is the start distance from the centre
 * on each bullet's own line, so the bullets leave a ring instead of all hitting whoever stands at the centre (issue #6:
 * Bonnie's 6 teeth all hit an enemy on her landing spot). [?] the server's spawn is compiled out; the column's name and
 * that it is never an angle (no row above 600) are the evidence. NB_SPAWNFIX_OFFSET=0: all from the centre again. */
#include "nbhost.h"
#include <stdlib.h>
#include <string.h>
extern Module *g_libg; extern void *g_sim;
void hook_enter(Module *m, uint64_t off, void (*fn)(uint64_t *ctx));
#define B(off) ((uint8_t *)g_libg->base + (off))
#define I32(p, o) (*(int32_t *)((uint8_t *)(p) + (o)))
#define PTR(p, o) (*(void **)((uint8_t *)(p) + (o)))
static int mode(void) { return I32(g_libg->base, 0x12eefb4) == 3; }
int g_spawn_fix = 1, g_spawn_dbg = 0, g_spawn_offset = 1;
static long g_nbe, g_nbe_proj;

typedef long (*spawn_t)(int, int, void *, void *, void *, int, int, int, int, int, int, void *, void *, int, int, void *);
typedef int (*i1_t)(int);
typedef int (*i2_t)(int, int);
static void *g_cur_proj; static int g_cur_tick = -1;
static int rec;
extern void *g_client_obj;
int g_spawn_chain = 1;
static long g_nchain, g_nchain_proj, g_nchain_skip[4];
static int place_one_force(uint8_t *tm, void *data, int x, int y) {
    if (!tm || !data) return 0;
    int w = I32(tm, 0xc4), h = I32(tm, 0xc8);
    if (x < 1 || y < 1 || x >= w - 1 || y >= h - 1) return 0;
    uint8_t **cells = (uint8_t **)PTR(tm, 0x20); if (!cells || !cells[y * w + x]) return 0;
    ((void (*)(void *, void *, int, int, int))B(0xa52df0))(tm, data, x, y, 0);
    return 1;
}

/* ---- WallSpawn (area type 15): dynamic wall tiles. The server-side tile setter is present but unreferenced in libg: 0xa52df0
 * (tilemap, tileData, x, y, value): cell.setData + dynamic list + dirty flag. Tile data by DynamicCode: 0xa50dec. The sim's tile
 * map is *(sim+0x68); the client keeps a copy at *(client+0xf8) (filled from the sim's snapshot; the client listener is a stub
 * here), so both are set. */
int g_spawn_walls = 1;
static int tile_id(void *d);
static void *g_mapview;
static void on_mapview(uint64_t *c) { g_mapview = (void *)c[0]; }
static long g_nwall_areas, g_nwall_tiles; static int g_last_ring[2] = {-1, -1};
static int cell_id(uint8_t *tm, int x, int y) { if (!tm) return -1; uint8_t **c = (uint8_t **)PTR(tm, 0x20); uint8_t *ce = c ? c[y * I32(tm, 0xc4) + x] : NULL; return ce ? tile_id(PTR(ce, 0)) : -2; }
void spawnfix_walldiag(const char *why) { if (g_last_ring[0] < 0 || !g_spawn_dbg) return; uint8_t *ts = g_sim ? PTR(g_sim, 0x68) : NULL, *tc = g_client_obj ? PTR(g_client_obj, 0xf8) : NULL; LOG("[spawnfix] walldiag %s tick %d: shape tile (%d,%d) sim %d client %d; (%d,%d) sim %d client %d dynlist sim %d client %d\\n", why, g_sim ? I32(g_sim, 0x10) : -1, g_last_ring[0] + 1, g_last_ring[1], cell_id(ts, g_last_ring[0] + 1, g_last_ring[1]), cell_id(tc, g_last_ring[0] + 1, g_last_ring[1]), g_last_ring[0] + 1, g_last_ring[1] + 1, cell_id(ts, g_last_ring[0] + 1, g_last_ring[1] + 1), cell_id(tc, g_last_ring[0] + 1, g_last_ring[1] + 1), ts ? I32(ts, 0x34) : -1, tc ? I32(tc, 0x34) : -1); }
static void *tile_by_code(int code) { return ((void *(*)(int))B(0xa50dec))(code); }
static int tile_id(void *d) { return d ? I32(d, 0x20) : 0; }
static int place_one(uint8_t *tm, void *data, int x, int y) {
    if (!tm || !data) return 0;
    int w = I32(tm, 0xc4), h = I32(tm, 0xc8);
    if (x < 1 || y < 1 || x >= w - 1 || y >= h - 1) return 0;
    uint8_t **cells = (uint8_t **)PTR(tm, 0x20); if (!cells) return 0;
    uint8_t *cell = cells[y * w + x]; if (!cell) return 0;
    void *cur = PTR(cell, 0);
    if (tile_id(cur) != 27000000) return 0;     /* only open ground */
    ((void (*)(void *, void *, int, int, int))B(0xa52df0))(tm, data, x, y, 0);
    return 1;
}
static const struct { int skin_proj, code; } g_wall_codes[] = {
#include "wall_codes.h"
    {0, 0}};
static int wall_code_for(uint8_t *pr) {
    if (!pr) return 1;
    uint8_t *d = PTR(pr, 0x10); if (!d || !PTR(d, 0x58)) return 1;
    int id = ((int (*)(void *))B(0xac3a80))(PTR(d, 0x58));
    for (int i = 0; g_wall_codes[i].skin_proj; i++) if (g_wall_codes[i].skin_proj == id) return g_wall_codes[i].code;
    return 1;
}
/* The walls go again by themselves: the setter puts them on the tile map's dynamic list, and the game removes them after
 * the tile's Lifetime (tiles.csv: 200 ticks for every Wally* wall). Sprout audit, issue #21: 13 of 13 ring tiles open
 * again between placed + 199 and + 220.
 * Shape (issue #21): every tile whose centre is closer than the area's Radius (+0x12c) to the centre of the area's tile.
 * The one size with a published shape agrees: Rosa's Grow Light (BushGrowArea, Radius 600) grows a 3x3 of bushes (wiki).
 * Sprout's WallyUltiArea (Radius 400) gives a plus of 5 tiles. [?] the server's rule is not in the client; the earlier
 * ring 2 tiles out was a guess too. Tiles with all 4 neighbours in the shape get the Filler wall (code + 1), the rest the
 * wall (both block alike; [?] which one the game draws where is a guess).
 * Bush-grow areas (BushGrowArea, MutantBushGrowArea, TankBushGrowArea(Large): area_effects_skin rows 314, 692, 1024, 1025,
 * the only skin rows whose Logic is one of them) grow ExtraBush (DynamicCode 3, no Lifetime: Rosa's bushes stay until
 * destroyed) instead of the default wall code 1. */
#define AREA_BUSH_CODE 3
static int bush_area(uint8_t *d) {
    int id = I32(d, 0x20);   /* the area's data id = its area_effects_skin row (17000292 logged for Sprout's WallyUltiArea) */
    return id == 17000314 || id == 17000692 || id == 17001024 || id == 17001025;
}
static int in_shape(int dx, int dy, int r) { return 300L * 300 * (dx * dx + dy * dy) < (long)r * r; }
/* Issue #19 final: MeepleWallSpawn (42, Meeple's wall gadget / EndOfLineProjectile) and GladiatorWallSpawn (55, Damian's
 * wall gadget) areas build the same shape from their CustomValue (+0x13c), a DynamicCode (MeepleWallDefault 18,
 * OutOfLineWall 23 / 24, GladiatorWallDefault 26: Lifetime 80..140 ticks), for every tile of it (no Filler variant). [?]
 * MeepleWallArea's CustomValue2 20 (the last of three MeepleWallDefault codes 18-20) is not used. */
static void wall_ring(uint8_t *a, uint8_t *d) {
    uint8_t *pr = (g_cur_proj && g_cur_tick == (g_sim ? I32(g_sim, 0x10) : -1)) ? (uint8_t *)g_cur_proj : NULL;
    int typed = I32(d, 0x118) == 42 || I32(d, 0x118) == 55;
    int bush = bush_area(d), code = typed ? I32(d, 0x13c) : bush ? AREA_BUSH_CODE : wall_code_for(pr), r = I32(d, 0x12c);
    if (r <= 0 || r > 3000) r = 400;    /* WallyUltiArea's Radius */
    void *wall = tile_by_code(code), *fill = bush || typed ? wall : tile_by_code(code + 1);
    int cx = I32(a, 0x38) / 300, cy = I32(a, 0x3c) / 300, n = 0, k = r / 300 + 1;
    uint8_t *tm_sim = g_sim ? PTR(g_sim, 0x68) : NULL, *tm_cl = g_client_obj ? PTR(g_client_obj, 0xf8) : NULL;
    g_nwall_areas++;
    for (int dy = -k; dy <= k; dy++) for (int dx = -k; dx <= k; dx++) {
        if (!in_shape(dx, dy, r)) continue;
        int inner = in_shape(dx + 1, dy, r) && in_shape(dx - 1, dy, r) && in_shape(dx, dy + 1, r) && in_shape(dx, dy - 1, r);
        void *td = inner ? fill : wall;
        if (!td) continue;
        int ok = place_one(tm_sim, td, cx + dx, cy + dy);
        if (ok && tm_cl && tm_cl != tm_sim) place_one_force(tm_cl, td, cx + dx, cy + dy);
        if (ok && g_mapview) ((void (*)(void *, void *, int, int))B(0x5459bc))(g_mapview, td, cx + dx, cy + dy);
        n += ok;
    }
    g_nwall_tiles += n; g_last_ring[0] = cx; g_last_ring[1] = cy;
    spawnfix_walldiag("placed");
    if (g_spawn_dbg) LOG("[spawnfix] wall shape at tile %d,%d area %d radius %d code %d: %d tiles (sim tm %p, client tm %p, mapview %p)\n", cx, cy, I32(d, 0x20), r, code, n, tm_sim, tm_cl, g_mapview);
}

/* ---- items (BulletExplosionItem +0x80 / SpawnItem +0x110 of the area data): the item factory 0xb55684 is the one the
 * shipped projectile end uses for its own SpawnItem (call at 0xb75ca8). Signature (data, x, y, count, maxItems, dmg, dmg2, v754, v818,
 * v884, owner, source, sim, kind) -> item; afterwards 0xb6e4e4(item, source+0x468, 0, 1) and item+0xd4 = current tick. */
int g_spawn_items = 1;
static long g_nitem;
typedef long (*mkitem_t)(void *, int, int, int, int, int, int, int, int, int, void *, void *, void *, int);
static void make_item(uint8_t *a, uint8_t *pr, void *idata, int x, int y) {
    void *owner = PTR(a, 0x108); if (!owner || !idata) return;
    void *sim = ((void *(*)(void *))B(0xb6a378))(owner);
    int kind = I32(a, 0xf8);
    long it = ((mkitem_t)B(0xb55684))(idata, x, y, 1, 99, I32(a, 0xe8), I32(a, 0xec), I32(a, 0x80), I32(a, 0x84), I32(a, 0x88), owner, pr ? (void *)pr : (void *)a, sim, kind);
    if (!it) return;
    g_nitem++;
    if (pr) {
        I32(it, 0xd4) = ((int (*)(void *))B(0xc27278))(sim);
        ((void (*)(long, void *, int, int))B(0xb6e4e4))(it, pr + 0x468, 0, 1);
    }
}
static int angle_of(int dx, int dy) { return (dx | dy) ? ((i2_t)B(0xd00960))(dx, dy) : 0; }
/* Projectile::end(proj, reason) 0xb75998: reason 1 = range/time end, 3 = stopped by a wall or a character it does not
 * pierce (see spawnfix_proj_hit below), 2 / 4 = other stops (Bibi's split balls at a PayloadTrack tile), 5 = removed.
 * The shipped code ends with `if (reason != 3 && hasChainBullet) getChainBullet();` (0xb76114..0xb76118: the result is dropped,
 * the server's spawn call is compiled out). Re-implemented for the plain cases (ChainsToEnemies = 0, ExecuteChainSpecialCase 0..2; Surge: superfix_surge_chain). */
static const int g_ret_parents[] = {
#include "ret_codes.h"
    0};
/* the list holds skin row ids (6000xxx): the data's own id +0x20; d+0x58 is its logic row in this build (125000xxx, which
 * the list never matched: Griff's notes were not sent back), kept for a build where it is the skin row */
static int is_return_parent(uint8_t *d) {
    if (!d) return 0;
    int id = I32(d, 0x20), id2 = PTR(d, 0x58) ? ((int (*)(void *))B(0xac3a80))(PTR(d, 0x58)) : 0;
    for (int i = 0; g_ret_parents[i]; i++) if (g_ret_parents[i] == id || g_ret_parents[i] == id2) return 1;
    return 0;
}
static long g_nchain_enemy, g_nchain_ret;
void *hyper_chain_extra(void *owner, uint8_t *child, int reason, int *n);   /* hyper.c */
typedef int (*i1p_t)(void *);
/* nearest living enemy hero of projectile `pr` within `range` of (x,y), farther than `minr` (the one just hit) */
static void *nearest_enemy(uint8_t *pr, int x, int y, int range, int minr) {
    uint8_t *mgr = PTR(pr, 0x20); if (!mgr) return NULL;
    void **arr = PTR(mgr, 0x28); int cnt = I32(mgr, 0x34); if (!arr || cnt < 1 || cnt > 512) return NULL;
    int team = I32(pr, 0x84), kind = I32(pr, 0x88); void *best = NULL; long bd = (long)range * range;
    for (int i = 0; i < cnt; i++) {
        uint8_t *o = arr[i]; if (!o || o == pr) continue;
        void **vt = *(void ***)o; if (!vt) continue;
        if (I32(o, 0x88) != kind || I32(o, 0x84) == team) continue;
        if (!(((uint64_t (*)(void *))vt[0x68 / 8])(o) & 1)) continue;
        if (!(((uint64_t (*)(void *))B(0xc70134))(o) & 1)) continue;
        long dx = I32(o, 0x38) - x, dy = I32(o, 0x3c) - y, d2 = dx * dx + dy * dy;
        if (d2 < (long)minr * minr || d2 >= bd) continue;
        bd = d2; best = o;
    }
    return best;
}
/* env.c's damage root hook: the last object a projectile damaged and when. A non-piercing projectile that stops on an
 * enemy ends with reason 3 (live traces: Bibi's hypercharged ball BaseballOverchargedUltiProjectile, one end call at the
 * hit tick, 370 u from the target = ball Radius 250 + the character's; Bea's 7 hypercharged bees), the reason the shipped
 * end skips for the chain. Their descriptions split them on a hit (TID_BASEBALL_OVERCHARGE_DESC "splits when hitting an
 * enemy", TID_BEE_SNIPER_OVERCHARGE_DESC "and on hit"), so a reason-3 end in the tick of a recorded hit by that
 * projectile spawns the chain, and the enemy hit goes in the children's hit list (below). */
static void *g_hit_proj, *g_hit_ch; static int g_hit_tick = -1; static long g_nchain_hit3;
void spawnfix_proj_hit(void *src, void *victim) {
    if (!src || !victim || !g_sim || (int)((uint8_t *)PTR(src, 0) - g_libg->base) != 0x1209318) return;   /* VT_PROJ */
    g_hit_proj = src; g_hit_ch = victim; g_hit_tick = I32(g_sim, 0x10);
}
void hyper_proj_end(uint8_t *pr, int reason) __attribute__((weak));   /* hyper.c: Gus's hypercharged spirits */
int superfix_surge_chain(void *owner, int hit, int n) __attribute__((weak));   /* superfix_status.c: Surge's splits */
void superfix_grapple_end(uint8_t *pr, int reason) __attribute__((weak));   /* superfix_moves.c: Buzz's pull */
static void on_explode(uint64_t *c) {
    uint8_t *pr = (uint8_t *)c[0]; int reason = (int)c[1];
    if (hyper_proj_end && mode()) hyper_proj_end(pr, reason);
    if (superfix_grapple_end && mode()) superfix_grapple_end(pr, reason);
    int hit3 = reason == 3 && pr && pr == g_hit_proj && g_sim && g_hit_tick == I32(g_sim, 0x10);
    g_cur_proj = pr; g_cur_tick = g_sim ? I32(g_sim, 0x10) : -1;
    if (g_spawn_dbg && pr && PTR(PTR(pr, 0x10), 0x180)) LOG("[spawnfix] explode call reason %d%s end90 %d tick %d at %d,%d\n", reason, hit3 ? " (at a hit)" : "", I32(pr, 0x90), g_cur_tick, I32(pr, 0x38), I32(pr, 0x3c));
    if (!g_spawn_fix || !g_spawn_chain || !mode() || !pr || rec || I32(pr, 0x90) != 0 || reason == 5 || reason == 0) return;
    uint8_t *d = PTR(pr, 0x10); if (!d) return;
    /* reason 3 (the shipped code's `reason != 3`): a chain only at a recorded hit (hit3, above: Bibi's split, Bea's) or for
     * ExecuteChainSpecialCase 2, the rows that chain on every contact (Bea's hypercharged split "at max distance (and on
     * hit)"; Mr. P's suitcase hopping over what it hits) */
    if (reason == 3 && !hit3 && I32(d, 0x1b4) != 2) return;
    uint8_t *child = PTR(d, 0x180); if (!child) return;
    if (g_spawn_dbg) LOG("[spawnfix] explode with chain child: reason %d n %d spec %d toen %d tick %d\n", reason, I32(d, 0x1a4), I32(d, 0x1b4), d[0x1a0] & 1, g_cur_tick);
    int n = I32(d, 0x1a4), spec = I32(d, 0x1b4), spread = I32(d, 0x1ac), cd = I32(d, 0x1b0), toen = d[0x1a0] & 1;
    void *owner = PTR(pr, 0xe0);
    if (!owner) { g_nchain_skip[0]++; return; }
    if (superfix_surge_chain && !toen && n > 0 && !(n = superfix_surge_chain(owner, hit3, n))) return;   /* Surge: on a hit only; 6 at stage 3 */
    int x = I32(pr, 0x38), y = I32(pr, 0x3c), sx = I32(pr, 0xfc), sy = I32(pr, 0x100);
    int base = angle_of(x - sx, y - sy), dist = cd * 100;
    void *sim = ((void *(*)(void *))B(0xb6a378))(owner);
    int kind = I32(pr, 0x418), dmg = I32(pr, 0xd4), dmg2 = I32(pr, 0xd8);
    int nspawn = 0, tx[8], ty[8];
    if (toen) {          /* chain to the nearest other enemy within the travel distance */
        void *en = nearest_enemy(pr, x, y, dist > 0 ? dist : 2000, 250);
        if (!en) { g_nchain_skip[1]++; return; }
        tx[0] = I32(en, 0x38); ty[0] = I32(en, 0x3c); nspawn = 1; g_nchain_enemy++;
    } else if (n < 1) {   /* boomerang return to the owner */
        if (!is_return_parent(d)) { g_nchain_skip[2]++; return; }
        tx[0] = I32(owner, 0x38); ty[0] = I32(owner, 0x3c); nspawn = 1; g_nchain_ret++;
        int more; uint8_t *mc = hyper_chain_extra(owner, child, reason, &more);   /* a hypercharge card's extra notes */
        for (int k = 0; mc && k < more && k < 4; k++) {
            rec = 1;
            if (((spawn_t)B(0xb78190))(x, y, owner, owner, mc, tx[0], ty[0], dmg, dmg2, 0, 0, NULL, sim, 0, kind, NULL)) g_nchain_proj++;
            rec = 0;
        }
    } else {
        if (spec > 3) { g_nchain_skip[3]++; return; }
        nspawn = n > 8 ? 8 : n;
        for (int i = 0; i < nspawn; i++) {
            /* ChainSpread 0 with 2+ bullets (only Surge's three rows): evenly round the circle from a right angle to the
             * flight ("splits into 2 at right angles", fandom; 6 at his stage 3 -> 60 degrees apart) [?] the server's rule */
            int ang = nspawn > 1 && !spread ? (base + 90 + 360 * i / nspawn) % 360
                    : nspawn > 1 ? base - spread / 2 + (spread * i) / (nspawn - 1) : base;
            int vx = ((i1_t)B(0xd005e0))(ang + 0x5a), vy = ((i1_t)B(0xd005e0))(ang);
            tx[i] = x + ((vx * dist) >> 10); ty[i] = y + ((vy * dist) >> 10);
        }
    }
    g_nchain++; g_nchain_hit3 += hit3;
    for (int i = 0; i < nspawn; i++) {
        rec = 1;
        void *p = (void *)((spawn_t)B(0xb78190))(x, y, owner, owner, child, tx[i], ty[i], dmg, dmg2, 0, 0, NULL, sim, 0, kind, NULL);
        rec = 0;
        if (p) g_nchain_proj++;
        if (p && hit3) {   /* the split balls leave the enemy just hit: its id goes in their hit list as the hit code puts it
                            * (0xb73094..0xb730b4: id vector proj +0x160, ticks-left vector +0x170, 99999 = never again) */
            int id = ((int (*)(void *))B(0xb6a5d4))(g_hit_ch), never = 99999;
            ((void (*)(void *, int *))B(0x90320c))((uint8_t *)p + 0x160, &id);
            ((void (*)(void *, int *))B(0x770ecc))((uint8_t *)p + 0x170, &never);
        }
        if (g_spawn_dbg && i < 2) LOG("[spawnfix] chain %d/%d reason %d%s base %d spread %d dist %d -> %d,%d proj %p\n", i, nspawn, reason, toen ? " enemy" : (n < 1 ? " return" : ""), base, spread, dist, tx[i], ty[i], p);
    }
}
void hyper_area_mark(uint8_t *a) __attribute__((weak));   /* hyper.c: an overcharged area's +0x2e4 (Ruffs' hypercharge) */
/* The start angle of a BulletExplosion's ring: the parent projectile's flight (as above), remembered per owner and spot, so
 * that a ChainAreaEffect spawned there later (superfix_items.c, at the area's end: no projectile then) starts from the same
 * angle; else 0. BulletAngleOffset (AreaEffectData +0x188, loader 0xa96340; degrees) turns the whole ring: Grom's hypercharged
 * second burst OverchargedCrossBomberUltiClusterExplosion2 (45: the X after the +), Moe's DiggerShrapnelArea (45), the
 * cluster bombs (15). NB_SPAWNFIX_ANGLE=0: no offset (the earlier host). */
int g_spawn_angle = 1;
static struct { void *owner; int x, y, base, tick; } g_beb[8]; static int g_nbeb;
static int be_base(uint8_t *pr, void *owner, int x, int y) {
    int t = g_sim ? I32(g_sim, 0x10) : -1;
    if (pr) {
        int b = angle_of(I32(pr, 0x38) - I32(pr, 0xfc), I32(pr, 0x3c) - I32(pr, 0x100)), k = g_nbeb++ & 7;
        g_beb[k].owner = owner; g_beb[k].x = x; g_beb[k].y = y; g_beb[k].base = b; g_beb[k].tick = t;
        return b;
    }
    for (int k = 0; k < 8; k++)   /* a chain: same owner, same spot, within 10 s (an area lives TimeMs, 700 for Grom's) */
        if (g_beb[k].owner == owner && owner && abs(g_beb[k].x - x) <= 50 && abs(g_beb[k].y - y) <= 50 && t >= g_beb[k].tick && t - g_beb[k].tick <= 200)
            return g_beb[k].base;
    return 0;
}
static int be_offset(uint8_t *d) { int o = g_spawn_angle ? I32(d, 0x188) : 0; return o > -360 && o < 360 ? o : 0; }
static void on_area(uint64_t *c) {
    if (hyper_area_mark && c[0]) hyper_area_mark((uint8_t *)c[0]);
    if (!g_spawn_fix || !mode() || rec) return;
    uint8_t *a = (uint8_t *)c[0]; uint8_t *d = PTR(a, 0x10);
    if (a && d && (I32(d, 0x118) == 15 || I32(d, 0x118) == 42 || I32(d, 0x118) == 55) && g_spawn_walls && I32(d, 0x13c) >= 0) {
        static void *last_a; static int last_t = -1; int t = g_sim ? I32(g_sim, 0x10) : -1;
        if (I32(d, 0x118) == 15 || a != last_a || t != last_t) wall_ring(a, d);   /* 42 / 55: once per spawn apply */
        last_a = a; last_t = t;
    }
    if (a && d && I32(d, 0x118) == 15 && g_spawn_dbg && getenv("NB_SPAWNFIX_TILEDIAG")) {
        uint8_t *cl = (uint8_t *)g_client_obj, *dec = cl ? PTR(cl, 0x38) : NULL, *L = dec ? PTR(dec, 0x10) : NULL;
        void **vt = L ? *(void ***)L : NULL;
        void *ownr = PTR(a, 0x108); void *sm = ownr ? ((void *(*)(void *))B(0xb6a378))(ownr) : NULL;
        LOG("[spawnfix] tile diag: g_sim %p sim(owner) %p client %p; tm(g_sim) %p tm(client) %p tm(sim) %p; dims %d %d %d / %d %d / %d %d\n", g_sim, sm, cl, g_sim ? PTR(g_sim, 0xf8) : NULL, cl ? PTR(cl, 0xf8) : NULL, sm ? PTR(sm, 0xf8) : NULL,
            g_sim && PTR(g_sim, 0xf8) ? I32(PTR(g_sim, 0xf8), 0xc4) : -1, g_sim && PTR(g_sim, 0xf8) ? I32(PTR(g_sim, 0xf8), 0xc8) : -1, g_sim && PTR(g_sim, 0xf8) ? I32(PTR(g_sim, 0xf8), 0xdc) : -1,
            cl && PTR(cl, 0xf8) ? I32(PTR(cl, 0xf8), 0xc4) : -1, cl && PTR(cl, 0xf8) ? I32(PTR(cl, 0xf8), 0xc8) : -1, sm && PTR(sm, 0xf8) ? I32(PTR(sm, 0xf8), 0xc4) : -1, sm && PTR(sm, 0xf8) ? I32(PTR(sm, 0xf8), 0xdc) : -1);
        LOG("[spawnfix] sim+0x68 %p (dims c4 %d c8 %d cc %d d0 %d) client+0xf8 %p\n", g_sim ? PTR(g_sim, 0x68) : NULL, g_sim && PTR(g_sim, 0x68) ? I32(PTR(g_sim, 0x68), 0xc4) : -1, g_sim && PTR(g_sim, 0x68) ? I32(PTR(g_sim, 0x68), 0xc8) : -1, g_sim && PTR(g_sim, 0x68) ? I32(PTR(g_sim, 0x68), 0xcc) : -1, g_sim && PTR(g_sim, 0x68) ? I32(PTR(g_sim, 0x68), 0xd0) : -1, cl ? PTR(cl, 0xf8) : NULL);
        LOG("[spawnfix] WallSpawn area %p data %p client %p dec %p L %p vt %lx slot50 %lx slot38 %lx slot30 %lx pos %d,%d cv %d cv2 %d skinned? a2dc %d\n", a, d, cl, dec, L, vt ? (unsigned long)((uint8_t *)vt - g_libg->base) : 0,
            vt ? (unsigned long)((uint8_t *)vt[10] - g_libg->base) : 0, vt ? (unsigned long)((uint8_t *)vt[7] - g_libg->base) : 0, vt ? (unsigned long)((uint8_t *)vt[6] - g_libg->base) : 0, I32(a, 0x38), I32(a, 0x3c), I32(d, 0x13c), I32(d, 0x140), I32(a, 0x2dc));
    }
    if (!a || !d || I32(d, 0x118) != 5) return;
    uint8_t *bullet = PTR(d, 0x78); void *owner = PTR(a, 0x108);
    int n = I32(d, 0x13c), dist = I32(d, 0x144);
    if (g_spawn_dbg) LOG("[spawnfix] area %p data %p type 5 bullet %p owner %p n %d dist %d off %d pos %d,%d,%d a140 %d a144 %d e8 %d ec %d f8 %d tick %d proj %p\n", a, d, bullet, owner, n, dist, I32(d, 0x148),
        I32(a, 0x38), I32(a, 0x3c), I32(a, 0x40), I32(a, 0x140), I32(a, 0x144), I32(a, 0xe8), I32(a, 0xec), I32(a, 0xf8), g_sim ? I32(g_sim, 0x10) : -1, g_cur_proj);
    g_nbe++;
    if (I32(d, 0x118) == 5 && getenv("NB_SPAWNFIX_TILEDIAG")) {}

    if (g_spawn_items && g_spawn_fix && owner && n >= 1 && n <= 32 && (PTR(d, 0x80) || (!bullet && PTR(d, 0x110)))) {
        uint8_t *pr = (g_cur_proj && g_cur_tick == (g_sim ? I32(g_sim, 0x10) : -1)) ? (uint8_t *)g_cur_proj : NULL;
        void *idata = PTR(d, 0x80);
        int x = I32(a, 0x38), y = I32(a, 0x3c);
        int base0 = be_base(pr, owner, x, y) + be_offset(d);
        for (int i = 0; i < n; i++) {
            int ang = base0 + (360 * i) / n;
            int vx = ((i1_t)B(0xd005e0))(ang + 0x5a), vy = ((i1_t)B(0xd005e0))(ang);
            make_item(a, pr, idata, x + ((vx * dist * 100) >> 10), y + ((vy * dist * 100) >> 10));
        }
        if (g_spawn_dbg) LOG("[spawnfix] BulletExplosionItem %d items so far %ld\n", n, g_nitem);
    }
    if (!bullet || !owner || n < 1 || n > 32) return;
    void *sim = ((void *(*)(void *))B(0xb6a378))(owner);
    int x = I32(a, 0x38), y = I32(a, 0x3c), kind = I32(a, 0xf8);
    int dmg = I32(a, 0xe8), off = g_spawn_offset && I32(d, 0x148) > 0 && I32(d, 0x148) <= 3000 ? I32(d, 0x148) : 0;
    int base = be_base(g_cur_proj && g_cur_tick == (g_sim ? I32(g_sim, 0x10) : -1) ? (uint8_t *)g_cur_proj : NULL, owner, x, y)
               + be_offset(d);
    for (int i = 0; i < n; i++) {
        int ang = base + (360 * i) / n;
        int vx = ((i1_t)B(0xd005e0))(ang + 0x5a), vy = ((i1_t)B(0xd005e0))(ang);
        int sx = x + ((vx * off) >> 10), sy = y + ((vy * off) >> 10);   /* BulletExplosionBulletOffset: the ring it starts on */
        int tx = sx + ((vx * dist * 100) >> 10), ty = sy + ((vy * dist * 100) >> 10);
        rec = 1;
        void *p = (void *)((spawn_t)B(0xb78190))(sx, sy, owner, owner, bullet, tx, ty, dmg, dmg, 0, 0, NULL, sim, 0, kind, NULL);
        rec = 0;
        if (p) g_nbe_proj++;
        if (g_spawn_dbg && i < 2) LOG("[spawnfix]   child %d ang %d -> %d,%d proj %p\n", i, ang, tx, ty, p);
    }
}
void spawnfix_install(void) {
    const char *e = getenv("NB_SPAWNFIX"); if (e) g_spawn_fix = atoi(e);
    if (getenv("NB_SPAWNFIX_DBG")) g_spawn_dbg = 1;
    if ((e = getenv("NB_SPAWNFIX_OFFSET"))) g_spawn_offset = atoi(e);
    if ((e = getenv("NB_SPAWNFIX_CHAIN"))) g_spawn_chain = atoi(e);
    if ((e = getenv("NB_SPAWNFIX_WALLS"))) g_spawn_walls = atoi(e);
    if ((e = getenv("NB_SPAWNFIX_ANGLE"))) g_spawn_angle = atoi(e);
    if (!g_spawn_fix) { LOG("[spawnfix] disabled\n"); return; }
    hook_enter(g_libg, 0xb75998, on_explode);
    hook_enter(g_libg, 0x53e614, on_mapview);
    hook_enter(g_libg, 0xb29494, on_area);
    LOG("[spawnfix] installed (BulletExplosion children)\n");
}
void spawnfix_status(void) { spawnfix_walldiag("status"); LOG("[spawnfix] BulletExplosion areas %ld, child projectiles %ld; chains %ld (enemy %ld, return %ld, at a reason-3 hit %ld, walls %ld areas/%ld tiles, items %ld), child projectiles %ld, skipped (no owner %ld, no enemy %ld, count 0 not a return %ld, special>3 %ld)\n", g_nbe, g_nbe_proj, g_nchain, g_nchain_enemy, g_nchain_ret, g_nchain_hit3, g_nwall_areas, g_nwall_tiles, g_nitem, g_nchain_proj, g_nchain_skip[0], g_nchain_skip[1], g_nchain_skip[2], g_nchain_skip[3]); }
