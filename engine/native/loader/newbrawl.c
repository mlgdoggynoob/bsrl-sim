/* newbrawl.c (bsrl-sim #31): Cosmo (Attractor) and Vince (Stacker), the two brawlers newer than this libg (v68.279) whose
 * rows v70_port.py appends to the tables (the v70 rows, mapped to 68's columns). What their rows name that this libg has no
 * code for (characters Components, actions, the CirclingProjectiles component) is done here. Every number below is from
 * the v70 tables (BSRL dev/docs/game_data/game_csvs.csv, game 70.756.1) unless marked [?]; a row that is not loaded (the
 * port was not run) leaves all of this off.
 *
 * Cosmo:
 *   - Orbit (AttractorWeapon): the weapon fires AttractorCarrierProjectile (Damage 0, pierces, passes walls); the component
 *     AttractorWeaponCirclingProjectiles (Type CirclingProjectiles, Values 3 / 0 / 1000, Projectiles AttractorOrbiter-
 *     Projectile / 2 / 3) has no code here, so at the carrier's spawn (hyper.c's spawn hook -> newbrawl_spawned) the three
 *     orbiters are spawned with the carrier's arguments and Damage 1000 (Values[2], power 1: the bot config's "attack 1000"
 *     from the 69.414 tables, and Clutchpoints' 1000 maximum). They are TravelType 8 (circling), so hyper.c's travel hook
 *     places them; newbrawl_orbit puts their circle on the carrier instead of the owner: radius from TravelTypeVariables
 *     100 to 600 over SteerLifeTime (31 ticks) [?] linear, 120 degrees apart, turning at Speed (4000) units/s along the
 *     circle (hyper.c's rule for every circling projectile [?]). The flight ends at SteerLifeTime (libg's end tick).
 *     Damage: DamagePercentStart 25 -> DamagePercentEnd 100 over DamageChangeStart / EndPromille 0 -> 800 of that life
 *     (newbrawl_proj_pct, env.c's proj_pct asks first) [?] read as promille of the orbiter's life.
 *   - Gravitational Pull (AttractorUlti, AttractorSuperProjectileMagnet, Damage 500): OnEnemyHitActions = AttachAreaEffect_
 *     Target (no code here): the hit attaches AttractorProjectileMagnetAreaStatuses (Radius 1200, TimeMs 6000, follows the
 *     enemy, ends when it is gone) to the enemy hit (newbrawl_hit). While it lives, a projectile of Cosmo's team (his own and
 *     his teammates', ActionsSelf / ActionsAlly) within its Radius of the enemy homes onto it (AttractorProjectileMagnetStatus:
 *     SteerStrength +26, SteerIgnoreTicks 1, HomeDistance 10, TravelType 9) and flies 20 % faster (SpeedBoostPercent 20), for
 *     DurationTicks 5 after it last was inside: newbrawl_steer (libg's steer strength getter, hooked) makes libg take the
 *     steered path, hyper.c's travel hook steers it at the marked enemy (newbrawl_magnet). Cosmo's orbiters keep circling
 *     (their TravelType 8 path comes first) [?].
 * Vince:
 *   - Caterpillars (component Brawler_Stacker): every PetSpawnMinTicks 80 .. PetSpawnMaxTicks 140 ticks a StackerPet
 *     (Minion_Building, 1 HP) appears at a random walkable spot within StackerAmmoSpawnArea's Radius 2400 of him, at most
 *     MaxPetsAlive 5 at a time (libg's summon factory, as gadget.c's summons) [?] the spot rule.
 *   - Moths: a caterpillar his main attack touches (StackerProjectile OnAllyHitActions Stacker_CollectPet; the shot ends
 *     there) or that he walks over (Clutchpoints' guide, single source) becomes MothsPerCaterpillar 1 moth, up to
 *     MaxPowerLevel 99. A knock-out loses UniquePropertyValue1 50 % of them (Supercell's August 2026 notes: half).
 *     Caterpillars are Untargetable for enemies (StackerPetStatus); here an enemy hit on one deals nothing, but the shot
 *     still stops on it [?].
 *   - Barista Barrage (StackerUlti): at SuperPowerThreshold1 / 2 / 3 = 5 / 10 / 20 moths his super slot holds the row's
 *     SecondarySkill / 2 / 3 (StackerUltiLevel1 / 2 / 3: 3 / 5 / 7 projectiles), swapped while it is idle (as Clancy's
 *     stages, superfix_cc.c). Each projectile deals Damage 400 + SuperExtraDamagePerMoth 20 per moth (component Brawler_
 *     StackerProjectile; Clutchpoints: "400 + 20 per moth"), read as per projectile [?].
 *   - The super's hit marks the enemy for StackerDebuffSuper's 200 ticks: his main attack deals MainAttackSuperDebuff-
 *     ExtraDamage 50 more on it, read as percent [?] (the unit is not in the data). From stage 2 on a super hit reloads one
 *     ammo bar, from stage 3 on each super projectile bounces once to the nearest other enemy within SuperBounceRadius 2000
 *     of the one it hit, at stage 4 a super hit slows by StackerDebuffSlow (20 % for 60 ticks) (Clutchpoints, single source;
 *     one bounce per projectile [?]).
 * Not modelled: star powers, gadgets and hypercharges of both (their rows are not ported), Vince's moth followers
 * (StackerMoth, looks only), the Precession orbit speed.
 * NB_NEWBRAWL=0 turns it off; NB_NEWBRAWL_DBG=1 logs every orbit spawn, magnet, caterpillar, moth and stage swap. */
#include "nbhost.h"
#include "nbenv_proto.h"
#include <stdlib.h>
#include <string.h>
extern Module *g_libg;
void *hook_replace(Module *m, uint64_t off, void *repl);
#define B(off) ((uint8_t *)g_libg->base + (off))
#define I32(p, o) (*(int32_t *)((uint8_t *)(p) + (o)))
#define U8(p, o) (*(uint8_t *)((uint8_t *)(p) + (o)))
#define PTR(p, o) (*(void **)((uint8_t *)(p) + (o)))
#define VTOF(o) ((int)((uint8_t *)PTR(o, 0) - g_libg->base))
enum { VT_CHAR = 0x1209020, VT_PROJ = 0x1209318 };
void *div_data(int id);                                       /* env.c */
int env_char_owner(void *ch) __attribute__((weak));           /* env.c: player index of a brawler, -1 */
void superfix_valid_spot(void *sim, int x0, int y0, int *tx, int *ty) __attribute__((weak));   /* superfix_moves.c */
void *gadget_summon_at(void *sim, uint8_t *ch, uint8_t *cd, int x, int y, int maxn) __attribute__((weak));   /* gadget.c */

/* the numbers (v70 tables; see the header) */
#define ORB_N 3              /* components AttractorWeaponCirclingProjectiles Values[0] */
#define ORB_DMG 1000         /* Values[2], power 1 */
#define ORB_R0 100           /* projectiles_logic AttractorOrbiterProjectile TravelTypeVariables 100;600;2 */
#define ORB_R1 600
#define MAG_R 1200           /* area_effects_logic AttractorProjectileMagnetAreaStatuses Radius */
#define MAG_TICKS 120        /* its TimeMs 6000 */
#define MAG_STEER 26         /* traits AttractorProjectileMagnet_SteerStrength (AddProjectileSteerStrength) */
#define MAG_IGNORE 1         /* AttractorProjectileMagnet_SteerIgnoreTicks */
#define MAG_HOME 10          /* AttractorProjectileMagnet_SteerHomeDistance (x 100 units, as libg's HomeDistance) */
#define MAG_SPEED 20         /* status AttractorProjectileMagnetStatus SpeedBoostPercent */
#define MAG_KEEP 5           /* its DurationTicks (Refreshable) */
#define PET_MIN 80           /* components Brawler_Stacker PetSpawnMinTicks */
#define PET_MAX 140          /* PetSpawnMaxTicks */
#define PET_ALIVE 5          /* MaxPetsAlive */
#define PET_AREA 2400        /* area_effects_logic StackerAmmoSpawnArea Radius */
#define PET_TOUCH 145        /* characters StackerPet CollisionRadius */
#define VINCE_R 120          /* characters Stacker CollisionRadius */
#define SHOT_R 150           /* projectiles_logic StackerProjectile Radius */
#define MOTHS_PER 1          /* MothsPerCaterpillar */
#define MOTHS_MAX 99         /* MaxPowerLevel */
#define MOTH_LOSS 50         /* characters Stacker UniquePropertyValue1 (%) */
static const int STAGE_AT[3] = {5, 10, 20};   /* SuperPowerThreshold1 / 2 / 3 */
#define SUPER_BASE 400       /* skills StackerUlti Damage */
#define SUPER_PER_MOTH 20    /* components Brawler_StackerProjectile SuperExtraDamagePerMoth */
#define DEBUFF_TICKS 200     /* status_effects_logic StackerDebuffSuper DurationTicks */
#define DEBUFF_PCT 50        /* MainAttackSuperDebuffExtraDamage [?] read as percent */
#define BOUNCE_R 2000        /* SuperBounceRadius */

static int g_on, g_dbg, g_init;
static uint8_t *g_cosmo, *g_vince, *g_pet, *g_carrier, *g_orb[ORB_N], *g_magnet, *g_vshot, *g_vsuper, *g_mag_area, *g_slow;
static long g_norb, g_nmag, g_nhome, g_npet, g_ncollect, g_nlost, g_nswap, g_nbounce, g_nreload, g_nslow;
static int mode(void) { return I32(g_libg->base, 0x12eefb4) == 3; }
static int on(void) { return g_on && g_init > 0 && mode(); }
static void *sim_of(void *o) { return ((void *(*)(void *))B(0xb6a378))(o); }
static int now(void *o) { uint8_t *s = sim_of(o); return s ? I32(s, 0x10) : -1; }
static uint8_t *cdata(void *ch) { return ((uint8_t *(*)(void *))B(0xb6a384))(ch); }
static int sin1024(int deg) { return ((int (*)(int))B(0xd005e0))(deg); }
static int angle_to(int dx, int dy) { return (dx | dy) ? ((int (*)(int, int))B(0xd00960))(dx, dy) : 0; }
static void **objvec(void *sim, int *n) { void *h = sim ? PTR(sim, 0) : NULL; *n = h ? I32(h, 0xc) : 0; if (*n < 0 || *n > 8192) *n = 0; return h ? (void **)PTR(h, 0) : NULL; }
static void *obj_id(void *sim, int id) { int n; void **v = objvec(sim, &n); for (int i = 0; v && i < n; i++) if (v[i] && I32(v[i], 8) == id) return v[i]; return NULL; }
static int alive(uint8_t *c) { return c && VTOF(c) == VT_CHAR && I32(c, 0x3c4) > 0; }

/* rows by name: getXByName(LogicString, referer) for characters (0xad2b60) and projectiles (0xad2f1c), as offline.c's
 * char_data; areas (17) and statuses (117) by a scan of their table (hyper.c's data_named) */
static void *by_name(uint64_t fn, const char *name) {
    uint8_t *s = ((void *(*)(unsigned long))B(0x11a4d90))(16); char *c = strdup(name);
    ((void (*)(void *, const char *))B(0xe96e10))(s, c);
    void *d = ((void *(*)(void *, void *))B(fn))(s, NULL);
    ((void (*)(void *))B(0xe96d00))(s); free(c);
    return d;
}
static void *table_named(int table, const char *name) {
    for (int idx = 0, miss = 0; idx < 4000 && miss < 64; idx++) {
        uint8_t *d = div_data(table * 1000000 + idx);
        if (!d) { miss++; continue; }
        miss = 0;
        void *s = PTR(d, 8) ? ((void *(*)(void *, int))B(0xcf6a28))(PTR(d, 8), 0) : NULL;
        if (s && (((int (*)(void *, const char *))B(0xe9779c))(s, name) & 1)) return d;
    }
    return NULL;
}
static void init(void) {
    if (g_init) return;
    /* the characters by a table scan first (div_data is NULL-safe): the name lookups below only once the port's rows exist */
    g_cosmo = table_named(16, "Attractor"); g_vince = table_named(16, "Stacker"); g_pet = g_vince ? table_named(16, "StackerPet") : NULL;
    if (!g_cosmo && !g_vince) { g_init = -1; LOG("[newbrawl] Cosmo / Vince not in the tables: off (python -m v70_port adds them)\n"); return; }
    g_carrier = by_name(0xad2f1c, "AttractorCarrierProjectile"); g_magnet = by_name(0xad2f1c, "AttractorSuperProjectileMagnet");
    g_orb[0] = by_name(0xad2f1c, "AttractorOrbiterProjectile"); g_orb[1] = by_name(0xad2f1c, "AttractorOrbiterProjectile2");
    g_orb[2] = by_name(0xad2f1c, "AttractorOrbiterProjectile3");
    g_vshot = by_name(0xad2f1c, "StackerProjectile"); g_vsuper = by_name(0xad2f1c, "StackerUltiProjectile");
    g_mag_area = table_named(17, "AttractorProjectileMagnetAreaStatuses"); g_slow = table_named(117, "StackerDebuffSlow");
    g_init = 1;
    LOG("[newbrawl] Cosmo %s (orbiters %s, magnet %s / area %s), Vince %s (caterpillar %s, shots %s / %s, slow %s)%s\n",
        g_cosmo ? "loaded" : "not in the tables", g_orb[0] && g_orb[1] && g_orb[2] && g_carrier ? "ok" : "missing",
        g_magnet ? "ok" : "missing", g_mag_area ? "ok" : "missing", g_vince ? "loaded" : "not in the tables",
        g_pet ? "ok" : "missing", g_vshot ? "ok" : "missing", g_vsuper ? "ok" : "missing", g_slow ? "ok" : "missing", "");
}
static int is_cosmo(void *ch) { return g_cosmo && ch && VTOF(ch) == VT_CHAR && cdata(ch) == g_cosmo; }
static int is_vince(void *ch) { return g_vince && ch && VTOF(ch) == VT_CHAR && cdata(ch) == g_vince; }
static int proj_is(void *pr, void *d) { return d && pr && VTOF(pr) == VT_PROJ && PTR(pr, 0x10) == d; }

/* ------------------------------------------------------------------ Cosmo: orbit */
typedef struct { uint8_t *carrier; int cid, orb[ORB_N], start, cx, cy; long turn[ORB_N]; int last[ORB_N]; } Orbit;
#define ORBIT_MAX 32
static Orbit g_orbit[ORBIT_MAX];
/* hyper.c my_spawn, after libg's projectile spawn 0xb78190 made p from these arguments (x, y, owner, owner2, data, tx, ty,
 * damage, damage2, ..., sim, 0, kind, ...; spawnfix.c's call): a Cosmo carrier gets its three orbiters */
typedef uint64_t (*spawn16_t)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t,
                              uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t);
static int g_in_spawn;
void newbrawl_spawned(uint64_t *a, uint64_t p) {
    if (!on() || g_in_spawn || !p || !g_carrier || (void *)a[4] != g_carrier || !is_cosmo((void *)a[2])) return;
    int k = 0, t = now((void *)p);
    while (k < ORBIT_MAX && g_orbit[k].carrier && obj_id(sim_of((void *)p), g_orbit[k].cid) == g_orbit[k].carrier) k++;
    if (k == ORBIT_MAX) return;   /* more live carriers than a battle can have: leave this one bare */
    Orbit *o = &g_orbit[k]; memset(o, 0, sizeof *o);
    o->carrier = (uint8_t *)p; o->cid = I32(p, 8); o->start = t;
    g_in_spawn = 1;
    for (int j = 0; j < ORB_N; j++) {
        if (!g_orb[j]) continue;
        uint8_t *q = (uint8_t *)((spawn16_t)B(0xb78190))(a[0], a[1], a[2], a[3], (uint64_t)g_orb[j], a[5], a[6], ORB_DMG, ORB_DMG,
                                                        a[9], a[10], a[11], a[12], a[13], a[14], a[15]);
        if (q) { o->orb[j] = I32(q, 8); o->turn[j] = 360L * 1000 * j / ORB_N; o->last[j] = t; g_norb++; }
    }
    g_in_spawn = 0;
    if (g_dbg || g_norb <= 3) LOG("[newbrawl] Cosmo carrier %d at %d,%d: orbiters %d %d %d, tick %d\n", o->cid, I32(p, 0x38), I32(p, 0x3c),
                                  o->orb[0], o->orb[1], o->orb[2], t);
}
static Orbit *orbit_of(uint8_t *pr, int *j) {
    int id = I32(pr, 8);
    for (int k = 0; k < ORBIT_MAX; k++) for (int i = 0; i < ORB_N; i++) if (g_orbit[k].carrier && g_orbit[k].orb[i] == id) { *j = i; return &g_orbit[k]; }
    return NULL;
}
/* hyper.c circle_travel asks first: an orbiter of a Cosmo carrier -> its spot written (proj +0x94 / +0x98), 1 */
int newbrawl_orbit(uint8_t *pr, uint8_t *d) {
    if (!on()) return 0;
    int j; Orbit *o = orbit_of(pr, &j); if (!o) return 0;
    int t = now(pr), life = I32(d, 0x22c) > 0 ? I32(d, 0x22c) : 31, e = t - o->start; e = e < 0 ? 0 : e > life ? life : e;
    uint8_t *c = obj_id(sim_of(pr), o->cid);
    int cx, cy;
    if (c == o->carrier) { o->cx = cx = I32(c, 0x38); o->cy = cy = I32(c, 0x3c); }   /* the carrier gone: its last spot */
    else { cx = o->cx; cy = o->cy; if (!cx && !cy) return 0; }
    int r = ORB_R0 + (ORB_R1 - ORB_R0) * e / life;   /* [?] linear over the life */
    /* turn: Speed (proj +0x14c, u/s) / 20 along a circle of radius r per tick, in milli-degrees, summed tick by tick */
    for (int s = o->last[j] + 1; s <= t && s <= o->last[j] + 8; s++) {
        int rs = ORB_R0 + (ORB_R1 - ORB_R0) * (s - o->start < life ? s - o->start : life) / life;
        o->turn[j] += (long)I32(pr, 0x14c) * 180L * 1000 / 20 * 10000 / (31416L * (rs > 0 ? rs : 1));
    }
    if (t > o->last[j]) o->last[j] = t;
    int a = (int)((o->turn[j] / 1000 % 360 + 360) % 360);
    I32(pr, 0x94) = cx + ((sin1024(a + 90) * r) >> 10); I32(pr, 0x98) = cy + ((sin1024(a) * r) >> 10);
    return 1;
}
/* env.c proj_pct asks first: an orbiter's damage percent, DamagePercentStart -> End over DamageChangeStart -> EndPromille of
 * its life (SteerLifeTime), -1 = not an orbiter */
int newbrawl_proj_pct(uint8_t *src) {
    if (!on() || !src || VTOF(src) != VT_PROJ) return -1;
    int j; Orbit *o = orbit_of(src, &j); uint8_t *d = PTR(src, 0x10); if (!o || !d) return -1;
    int life = I32(d, 0x22c) > 0 ? I32(d, 0x22c) : 31, pm = (now(src) - o->start) * 1000 / life;
    int s0 = I32(d, 0x1bc) ? I32(d, 0x1bc) : 100, e0 = I32(d, 0x1c0) ? I32(d, 0x1c0) : 100, ps = I32(d, 0x1c4), pe = I32(d, 0x1c8);
    if (pm <= ps) return s0;
    if (pm >= pe) return e0;
    return s0 + (e0 - s0) * (pm - ps) / (pe - ps > 0 ? pe - ps : 1);
}

/* ------------------------------------------------------------------ Cosmo: magnet */
typedef struct { int target, team, until; } Magnet;
#define MAG_MAX 16
static Magnet g_mag[MAG_MAX];
typedef struct { uint8_t *pr; int id, last; } Homing;
#define HOM_MAX 64
static Homing g_hom[HOM_MAX];
static void magnet_attach(uint8_t *owner, uint8_t *victim) {
    int t = now(victim), k = 0;
    for (; k < MAG_MAX && g_mag[k].target && g_mag[k].until > t && g_mag[k].target != I32(victim, 8); k++) {}
    if (k == MAG_MAX) return;
    g_mag[k] = (Magnet){I32(victim, 8), I32(owner, 0x84), t + MAG_TICKS}; g_nmag++;
    if (g_mag_area) {   /* the area the game shows (superfix.c my_spawn_area's calls): create, follow, add to the sim */
        void *a = ((void *(*)(void *, void *, int, int, int, int, int))B(0xb2aefc))(g_mag_area, owner, I32(victim, 0x38), I32(victim, 0x3c), 0, 0, 0);
        if (a) { ((void (*)(void *, void *))B(0xb29350))(a, victim); ((void (*)(void *, void *))B(0xb63198))(PTR(owner, 0x20), a); }
    }
    if (g_dbg || g_nmag <= 5) LOG("[newbrawl] Cosmo magnet on ch %d (team %d) until tick %d\n", I32(victim, 8), I32(owner, 0x84), t + MAG_TICKS);
}
/* the marked enemy the magnet steers pr at (inside a live magnet's radius now, or within MAG_KEEP ticks of it), NULL */
static uint8_t *magnet_for(uint8_t *pr, int t) {
    uint8_t *own = PTR(pr, 0xe0), *best = NULL; void *sim = sim_of(pr);
    if (!own || VTOF(pr) != VT_PROJ) return NULL;
    for (int k = 0; k < MAG_MAX; k++) {
        Magnet *m = &g_mag[k];
        if (!m->target || m->until <= t || m->team != I32(pr, 0x84)) continue;
        uint8_t *v = obj_id(sim, m->target);
        if (!alive(v)) { m->target = 0; continue; }   /* ExpireTypes followTargetGone */
        long dx = I32(pr, 0x38) - I32(v, 0x38), dy = I32(pr, 0x3c) - I32(v, 0x3c);
        if (dx * dx + dy * dy <= (long)MAG_R * MAG_R) { best = v; break; }
    }
    int k = 0, fr = -1;
    for (; k < HOM_MAX && !(g_hom[k].pr == pr && g_hom[k].id == I32(pr, 8)); k++) if (fr < 0 && (!g_hom[k].pr || t - g_hom[k].last > 200)) fr = k;
    if (best) {
        if (k == HOM_MAX && fr >= 0) { k = fr; g_hom[k].pr = pr; g_hom[k].id = I32(pr, 8); g_nhome++; }
        if (k < HOM_MAX) g_hom[k].last = t;
        return best;
    }
    if (k < HOM_MAX && t - g_hom[k].last <= MAG_KEEP) {   /* left the area: the status lasts MAG_KEEP more ticks */
        for (int j = 0; j < MAG_MAX; j++) { uint8_t *v = g_mag[j].target && g_mag[j].team == I32(pr, 0x84) ? obj_id(sim, g_mag[j].target) : NULL; if (alive(v)) return v; }
    }
    return NULL;
}
/* libg's steer strength getter 0xb7634c (hooked): a magnetised projectile steers (+MAG_STEER) */
static int homed(uint8_t *pr) { for (int k = 0; k < HOM_MAX; k++) if (g_hom[k].pr == pr && g_hom[k].id == I32(pr, 8)) return 1; return 0; }
/* libg's steer strength getter 0xb7634c (hooked): a magnetised projectile steers (+MAG_STEER), and keeps steering (on its
 * heading, hyper.c) once the magnet lets go, so it does not jump back onto its straight line */
static int (*o_steer)(void *);
static int my_steer(uint8_t *pr) {
    int s = o_steer(pr);
    if (on() && pr && VTOF(pr) == VT_PROJ && ((int (*)(void *))B(0xb7625c))(pr) != 8 && (magnet_for(pr, now(pr)) || homed(pr))) s += MAG_STEER;
    return s;
}
/* hyper.c on_travel asks for a steering projectile: the magnet's target, its ignore ticks, home distance and speed percent */
uint8_t *newbrawl_magnet(uint8_t *pr, int *ignore, int *home, int *speed_pct) {
    if (!on()) return NULL;
    uint8_t *v = magnet_for(pr, now(pr));
    if (v) { *ignore = MAG_IGNORE; *home = MAG_HOME * 100; *speed_pct = 100 + MAG_SPEED; }
    return v;
}

/* ------------------------------------------------------------------ Vince */
typedef struct { int ch_id, moths, next, pets[PET_ALIVE], down; uint32_t rng; } Vin;
static Vin g_vin[NBE_MAXP];
typedef struct { int victim, until, owner; } Mark;
#define MARK_MAX 32
static Mark g_mark[MARK_MAX];
#define BNC_MAX 32
static int g_bnc[BNC_MAX], g_nbnc;   /* ids of the bounce projectiles (they do not bounce again) */
static int rnd(Vin *v, int n) { v->rng = v->rng * 1103515245u + 12345u; return n > 0 ? (int)((v->rng >> 8) % (uint32_t)n) : 0; }
static int stage_of(int moths) { return moths >= STAGE_AT[2] ? 3 : moths >= STAGE_AT[1] ? 2 : moths >= STAGE_AT[0] ? 1 : 0; }
static int pid_of(uint8_t *ch) { int i = env_char_owner ? env_char_owner(ch) : -1; return i >= 0 && i < NBE_MAXP ? i : -1; }
static void collect(Vin *v, uint8_t *vch, uint8_t *pet, int k, const char *how) {
    I32(pet, 0x3c4) = 0; U8(pet, 3273) = 1;   /* retired (gadget.c retire_char) */
    v->pets[k] = 0;
    int before = stage_of(v->moths);
    v->moths = v->moths + MOTHS_PER < MOTHS_MAX ? v->moths + MOTHS_PER : MOTHS_MAX; g_ncollect++;
    if (g_dbg || g_ncollect <= 5 || stage_of(v->moths) != before)
        LOG("[newbrawl] Vince ch %d: caterpillar %s -> %d moths (stage %d), tick %d\n", I32(vch, 8), how, v->moths, stage_of(v->moths) + 1, now(vch));
}
static void vince_tick(uint8_t *ch, int i) {
    Vin *v = &g_vin[i]; void *sim = sim_of(ch); int t = now(ch);
    if (v->ch_id != I32(ch, 8)) { int m = v->moths; memset(v, 0, sizeof *v); v->moths = m; v->ch_id = I32(ch, 8); v->rng = 0x9e3779b9u ^ (uint32_t)(i * 7919 + t);
        v->next = t + PET_MIN + rnd(v, PET_MAX - PET_MIN + 1); }
    if (I32(ch, 0x3c4) <= 0) return;
    v->down = 0;
    /* caterpillars: drop the gone ones, spawn the next */
    int n = 0;
    for (int k = 0; k < PET_ALIVE; k++) { uint8_t *p = v->pets[k] ? obj_id(sim, v->pets[k]) : NULL; if (!alive(p)) v->pets[k] = 0; else n++; }
    if (t >= v->next && g_pet && gadget_summon_at) {
        v->next = t + PET_MIN + rnd(v, PET_MAX - PET_MIN + 1);
        if (n < PET_ALIVE) {
            int a = rnd(v, 360), r = PET_TOUCH * 2 + rnd(v, PET_AREA - PET_TOUCH * 2), X = I32(ch, 0x38), Y = I32(ch, 0x3c);
            int x = X + ((sin1024(a + 90) * r) >> 10), y = Y + ((sin1024(a) * r) >> 10);
            if (superfix_valid_spot) superfix_valid_spot(sim, X, Y, &x, &y);
            uint8_t *s = gadget_summon_at(sim, ch, g_pet, x, y, 99);
            if (s) { for (int k = 0; k < PET_ALIVE; k++) if (!v->pets[k]) { v->pets[k] = I32(s, 8); break; } g_npet++;
                     if (g_dbg || g_npet <= 3) LOG("[newbrawl] Vince ch %d: caterpillar %d at %d,%d (%d alive), tick %d\n", I32(ch, 8), I32(s, 8), I32(s, 0x38), I32(s, 0x3c), n + 1, t); }
        }
    }
    /* collection: walking over, or his main attack's shot (which ends there) */
    int nob; void **ob = objvec(sim, &nob);
    for (int k = 0; k < PET_ALIVE; k++) {
        uint8_t *p = v->pets[k] ? obj_id(sim, v->pets[k]) : NULL; if (!alive(p)) continue;
        long dx = I32(p, 0x38) - I32(ch, 0x38), dy = I32(p, 0x3c) - I32(ch, 0x3c), rr = PET_TOUCH + VINCE_R;
        if (dx * dx + dy * dy <= rr * rr) { collect(v, ch, p, k, "walked over"); continue; }
        for (int j = 0; ob && j < nob; j++) {
            uint8_t *q = ob[j];
            if (!proj_is(q, g_vshot) || PTR(q, 0xe0) != ch || I32(q, 0x90)) continue;
            long qx = I32(q, 0x38) - I32(p, 0x38), qy = I32(q, 0x3c) - I32(p, 0x3c), qr = PET_TOUCH + SHOT_R;
            if (qx * qx + qy * qy <= qr * qr) { collect(v, ch, p, k, "shot"); I32(q, 0x2c) = t; break; }   /* the shot ends (its end tick) */
        }
    }
    /* the super slot on the stage's row (Clancy's swap: the instance's data pointer, once it is idle) */
    uint8_t **sk = PTR(ch, 0x458); int ns = I32(ch, 0x464);
    uint8_t *u = cdata(ch) ? PTR(cdata(ch), 0x268) : NULL;   /* UltimateSkill StackerUlti */
    if (sk && ns >= 2 && ns <= 16 && sk[1] && u) {
        int st = stage_of(v->moths); uint8_t *want = st ? PTR(u, 0x158 + 8 * (st - 1)) : u, *cur = PTR(sk[1], 0);
        int ours = cur == u || (cur && (cur == PTR(u, 0x158) || cur == PTR(u, 0x160) || cur == PTR(u, 0x168)));
        if (want && ours && cur != want && I32(sk[1], 8) <= 0 && !U8(sk[1], 0x30) && I32(ch, 0x6d8) != 2) {
            PTR(sk[1], 0) = want; g_nswap++;
            if (g_dbg || g_nswap <= 4) LOG("[newbrawl] Vince ch %d: super -> skill %d (stage %d, %d moths), tick %d\n", I32(ch, 8), I32(want, 0x20), st + 1, v->moths, t);
        }
    }
}
/* superfix_status.c's character update hook (with superfix_cc_tick): Vince's caterpillars, moths and super stage */
void newbrawl_tick(uint8_t *ch) {
    if (!g_on || !mode()) return;
    if (!g_init) init();
    if (g_init < 0 || !is_vince(ch)) return;
    int i = pid_of(ch); if (i >= 0) vince_tick(ch, i);
}
/* env.c my_root, before libg's root: the damage of a hit, scaled -> new damage */
int newbrawl_damage(uint8_t *attacker, uint8_t *victim, void *src, int dmg) {
    if (!on() || dmg <= 0 || !victim) return dmg;
    if (g_pet && VTOF(victim) == VT_CHAR && cdata(victim) == g_pet && attacker && I32(attacker, 0x84) != I32(victim, 0x84)) return 0;   /* Untargetable */
    if (!src || VTOF(src) != VT_PROJ || !is_vince(attacker)) return dmg;
    int i = pid_of(attacker); if (i < 0) return dmg;
    if (PTR(src, 0x10) == g_vsuper) return (int)((long)dmg * (SUPER_BASE + SUPER_PER_MOTH * g_vin[i].moths) / SUPER_BASE);
    if (PTR(src, 0x10) == g_vshot) {
        int t = now(victim);
        for (int k = 0; k < MARK_MAX; k++) if (g_mark[k].victim == I32(victim, 8) && g_mark[k].owner == I32(attacker, 8) && g_mark[k].until > t)
            return (int)((long)dmg * (100 + DEBUFF_PCT) / 100);
    }
    return dmg;
}
/* env.c my_root, after libg's root: attacker's src took `removed` HP off victim */
void newbrawl_hit(uint8_t *attacker, uint8_t *victim, void *src, int removed) {
    if (!on() || !src || VTOF(src) != VT_PROJ || !victim || VTOF(victim) != VT_CHAR) return;
    if (I32(victim, 0x84) == (attacker ? I32(attacker, 0x84) : -1)) return;
    if (PTR(src, 0x10) == g_magnet && is_cosmo(attacker)) { magnet_attach(attacker, victim); return; }
    if (PTR(src, 0x10) != g_vsuper || !is_vince(attacker) || removed <= 0) return;
    int i = pid_of(attacker); if (i < 0) return;
    int t = now(victim), st = stage_of(g_vin[i].moths), k = 0;
    for (; k < MARK_MAX && g_mark[k].until > t && g_mark[k].victim != I32(victim, 8); k++) {}
    if (k < MARK_MAX) g_mark[k] = (Mark){I32(victim, 8), t + DEBUFF_TICKS, I32(attacker, 8)};
    if (st >= 1) {   /* stage 2: a super hit reloads one ammo bar (1000 = one bar; starfx.c's reload on hit) */
        uint8_t **sk = PTR(attacker, 0x458); uint8_t *s0 = sk && I32(attacker, 0x464) >= 1 ? sk[0] : NULL;
        if (s0) { int mx = ((int (*)(void *, void *))B(0xb7aea4))(s0, attacker) * 1000, a = I32(s0, 0x18) + 1000; I32(s0, 0x18) = a < mx ? a : mx; g_nreload++; }
    }
    int bounced = 0; for (int b = 0; b < BNC_MAX; b++) bounced |= g_bnc[b] == I32(src, 8);
    if (st >= 2 && !bounced) {   /* stage 3: one bounce to the nearest other enemy within BOUNCE_R (not of a bounce) */
        void *sim = sim_of(victim); int nob; void **ob = objvec(sim, &nob); uint8_t *best = NULL; long bd = (long)BOUNCE_R * BOUNCE_R;
        for (int j = 0; ob && j < nob; j++) {
            uint8_t *c = ob[j];
            if (!alive(c) || c == victim || I32(c, 0x84) == I32(attacker, 0x84) || !(((int (*)(void *))B(0xb34de4))(c) & 1)) continue;   /* brawlers */
            long dx = I32(c, 0x38) - I32(victim, 0x38), dy = I32(c, 0x3c) - I32(victim, 0x3c), d2 = dx * dx + dy * dy;
            if (d2 < bd) { bd = d2; best = c; }
        }
        if (best) {
            g_in_spawn = 1;
            uint8_t *q = (uint8_t *)((spawn16_t)B(0xb78190))((uint64_t)(uint32_t)I32(victim, 0x38), (uint64_t)(uint32_t)I32(victim, 0x3c),
                (uint64_t)attacker, (uint64_t)attacker, (uint64_t)g_vsuper, (uint64_t)(uint32_t)I32(best, 0x38), (uint64_t)(uint32_t)I32(best, 0x3c),
                (uint64_t)(uint32_t)I32(src, 0xd4), (uint64_t)(uint32_t)I32(src, 0xd8), 0, 0, 0, (uint64_t)sim, 0, (uint64_t)(uint32_t)I32(src, 0x418), 0);
            g_in_spawn = 0;
            if (q) { g_bnc[g_nbnc++ % BNC_MAX] = I32(q, 8); g_nbounce++; }
        }
    }
    if (st >= 3 && g_slow && VTOF(victim) == VT_CHAR)   /* stage 4: the slow (into superfix_status.c's store) */
        { ((void (*)(void *, void *, int, int, void *, void *, int, int, int, int, int))B(0xb35dd0))(victim, g_slow, I32(attacker, 0x80), I32(attacker, 0x84),
                                                                                                     attacker, attacker, 0, 0, -1, -1, 0); g_nslow++; }
}
/* env.c my_root: a brawler whose HP the hit took to 0 (before a respawn parks it) */
void newbrawl_down(uint8_t *ch) {
    if (!on() || !is_vince(ch)) return;
    int i = pid_of(ch); if (i < 0 || g_vin[i].down) return;
    g_vin[i].down = 1; int m = g_vin[i].moths; g_vin[i].moths = m - m * MOTH_LOSS / 100; g_nlost += m - g_vin[i].moths;
    if (g_dbg || g_nlost <= 10) LOG("[newbrawl] Vince ch %d knocked out: moths %d -> %d\n", I32(ch, 8), m, g_vin[i].moths);
}
/* env.c env_on_build: a new battle */
void newbrawl_clear(void) { memset(g_orbit, 0, sizeof g_orbit); memset(g_mag, 0, sizeof g_mag); memset(g_hom, 0, sizeof g_hom); memset(g_vin, 0, sizeof g_vin); memset(g_mark, 0, sizeof g_mark); memset(g_bnc, 0, sizeof g_bnc); }

void newbrawl_install(void) {
    const char *e = getenv("NB_NEWBRAWL"); g_on = !e || atoi(e); e = getenv("NB_NEWBRAWL_DBG"); g_dbg = e && atoi(e);
    if (!g_on) { LOG("[newbrawl] Cosmo / Vince code off (NB_NEWBRAWL=0)\n"); return; }
    if (*(uint32_t *)B(0xb7634c) != 0xa9bd7bfd) { LOG("[newbrawl] 0xb7634c: libg bytes differ from v68.279, off\n"); g_on = 0; return; }   /* stp x29, x30, [sp, #-48]! */
    o_steer = (int (*)(void *))hook_replace(g_libg, 0xb7634c, (void *)my_steer);
    LOG("[newbrawl] Cosmo / Vince hooks installed (active once their rows are loaded)\n");
}
void newbrawl_status(void) {
    if (!g_on || g_init <= 0) return;
    LOG("[newbrawl] Cosmo: orbiters %ld, magnets %ld, homing shots %ld; Vince: caterpillars %ld, collected %ld, moths lost %ld, "
        "stage swaps %ld, reloads %ld, bounces %ld, slows %ld\n", g_norb, g_nmag, g_nhome, g_npet, g_ncollect, g_nlost, g_nswap, g_nreload, g_nbounce, g_nslow);
}
