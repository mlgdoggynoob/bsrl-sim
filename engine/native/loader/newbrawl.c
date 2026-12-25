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
 *     appears at a random walkable spot within StackerAmmoSpawnArea's Radius 2400 of him, at most MaxPetsAlive 5 at a time
 *     [?] the spot rule. They are kept here, not as libg characters: StackerPetStatus makes them Untargetable, and a summon
 *     here stops every enemy shot that meets it (no such flag in this libg). So the observation does not show them.
 *   - Moths: a caterpillar his main attack touches (StackerProjectile OnAllyHitActions Stacker_CollectPet; the shot ends
 *     there) or that he walks over (Clutchpoints' guide, single source) becomes MothsPerCaterpillar 1 moth, up to
 *     MaxPowerLevel 99. A knock-out loses UniquePropertyValue1 50 % of them (Supercell's August 2026 notes: half).
 *   - Barista Barrage (StackerUlti): at SuperPowerThreshold1 / 2 / 3 = 5 / 10 / 20 moths his super slot holds the row's
 *     SecondarySkill / 2 / 3 (StackerUltiLevel1 / 2 / 3: 3 / 5 / 7 projectiles), swapped while it is idle (as Clancy's
 *     stages, superfix_cc.c). Each projectile deals Damage 400 + SuperExtraDamagePerMoth 20 per moth (component Brawler_
 *     StackerProjectile; Clutchpoints: "400 + 20 per moth"), read as per projectile [?].
 *   - The super's hit marks the enemy for StackerDebuffSuper's 200 ticks: his main attack deals MainAttackSuperDebuff-
 *     ExtraDamage 50 more on it, read as percent [?] (the unit is not in the data). From stage 2 on a super hit reloads one
 *     ammo bar, from stage 3 on each super projectile bounces once to the nearest other enemy within SuperBounceRadius 2000
 *     of the one it hit, at stage 4 a super hit slows by StackerDebuffSlow (20 % for 60 ticks) (Clutchpoints, single source;
 *     one bounce per projectile [?]).
 * Star powers (cards Attractor_unique_1 / 2, Stacker_unique_1 / 2; their Types have no code here, so the equipped card's
 * data id picks the effect, newbrawl_reset_player):
 *   - Precession: the orbiters turn AttractorOrbitSpeedStarPower's Value 25 % faster (AddProjectileCircleSpeedPercent).
 *   - Ammo Attractor: a magnet hit on an enemy reloads the card's Value 2 ammo bars.
 *   - Come to Papa (override_minion_type): his caterpillars within PAPA_R [?] (the text: "nearby"; the spawn ring's 2400)
 *     crawl to him at StackerPet's Speed 220 u/s.
 *   - Bug Bandage: each caterpillar turned into a moth heals him the card's Value 600 at the power level (1200 at 11).
 * Gadgets (accessories rows; the gadget round's SHOT / AREA kinds, gadget.c, fire them):
 *   - Planetary Pushback: libg's own Pushback area where its projectile lands (AttractorGadgetPushbackArea, nothing here).
 *   - Telescope Trap: its area (AttractorGadgetGroundedArea, RevealInForest) is libg's; the Grounded status attribute has no
 *     code here, so for the area's TimeMs 6000 an enemy inside its Radius 1000 makes no dash, jump or charge
 *     (newbrawl_grounded, asked by env.c's env_dash_start / env_charge_start: gadget dashes and charges and the superfix
 *     moves that use them; a charge super run by libg itself is not stopped [?]).
 *   - Hot Coffee: its damage area is libg's; its action area (Stacker_CollectPet) has no code here: where it lands, his own
 *     caterpillars within StackerGadgetActionArea's Radius 600 become moths (land_tick).
 *   - Metamothosis (Type spawn_area_effect, ported with no Type: gadget.c's AREA kind spawns its area at him): every own
 *     caterpillar within StackerGadgetPetAutocollectArea's Radius 2000 becomes MothsPerCaterpillar 1 + ExtraMothsCollected-
 *     ByGadget 1 moths (newbrawl_gadget_area).
 * Hypercharges (cards Attractor_ / Stacker_overcharge, hyper.c's round runs the Overcharged* columns):
 *   - Cosmic Capture: the hypercharged super fires AttractorSuperProjectileMagnetOvercharged (TravelType 4: homes, hyper.c);
 *     its hit attaches the magnet (as the normal one) and roots the enemy with AttractorOverchargeRoot (SpeedReducePercent
 *     100 for 40 ticks; the row's StatusEffectEnemy column is not in 68's projectile table, so newbrawl_hit adds it).
 *   - Bug Swarm (OverchargedUltimateSkill StackerOverchargedUlti, 7 projectiles): "always at max power", read as MaxPowerLevel
 *     99 moths for the damage and the last stage's extras (reload, bounce, slow) [?]; the cast summons OverchargedPetSpawnCount
 *     6 StackerOverchargedPet (Minion_FindEnemies, 2200 HP, 500 a hit) OverchargedPetSpawnRadius 400 around him (gadget.c's
 *     summon). Supercell's November 2026 notes say 4 caterpillars; the tables (70.756.1) say 6, which is kept.
 * Not modelled: Vince's moth followers (StackerMoth, looks only).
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
/* star powers, gadgets, hypercharges (cards Attractor_ / Stacker_unique_1 / 2, gadget_1 / 2, overcharge) */
#define PREC_PCT 25          /* traits AttractorOrbitSpeedStarPower (AddProjectileCircleSpeedPercent) Value */
#define PAPA_SPEED 220       /* characters StackerPet Speed (u/s): Come to Papa's caterpillars crawl at it */
#define PAPA_R 2400          /* [?] "nearby": StackerAmmoSpawnArea's Radius, the ring they spawn in */
#define LEVEL 11             /* the sim's power level: a card's scaleStatToLevel value is V + (LEVEL - 1) x V / 10 (starfx.c) */
#define COFFEE_R 600         /* area_effects_logic StackerGadgetActionArea Radius (ActionsAlly Stacker_CollectPet) */
#define META_R 2000          /* StackerGadgetPetAutocollectArea Radius */
#define META_EXTRA 1         /* components Brawler_Stacker ExtraMothsCollectedByGadget */
#define TRAP_R 1000          /* AttractorGadgetGroundedArea Radius */
#define TRAP_TICKS 120       /* its TimeMs 6000 */
#define TRAP_KEEP 5          /* AttractorGadgetGroundedStatus DurationTicks (Refreshable) */
#define OC_PETS 6            /* OverchargedPetSpawnCount (the November 2026 notes say 4: the table is kept) */
#define OC_PET_R 400         /* OverchargedPetSpawnRadius */

static int g_on, g_dbg, g_init;
static int g_tick;   /* the battle tick, from the character update (a projectile's sim clock does not move) */
static uint8_t *g_cosmo, *g_vince, *g_carrier, *g_orb[ORB_N], *g_magnet, *g_vshot, *g_vsuper, *g_mag_area, *g_slow;
static long g_norb, g_nmag, g_nhome, g_npet, g_ncollect, g_nlost, g_nswap, g_nbounce, g_nreload, g_nslow;
static uint8_t *g_magnet_oc, *g_root, *g_vsuper_oc, *g_ocpet, *g_coffee, *g_tele, *g_meta_area;
static int c_prec, c_ammo, c_papa, c_bandage;   /* the star power cards' data ids */
static int g_star[NBE_MAXP], g_star_v[NBE_MAXP];   /* player i's star power card (data id) and its Value */
static long g_nammo, g_npapa, g_nheal, g_ncoffee, g_nmeta, g_ntrap, g_nground, g_nroot, g_nocpet;
void *gadget_summon_at(void *sim, uint8_t *ch, uint8_t *cd, int x, int y, int maxn) __attribute__((weak));   /* gadget.c */
static int mode(void) { return I32(g_libg->base, 0x12eefb4) == 3; }
static int on(void) { return g_on && g_init > 0 && mode(); }
static void *sim_of(void *o) { return ((void *(*)(void *))B(0xb6a378))(o); }
static int now(void *o) { uint8_t *s = sim_of(o); return s ? I32(s, 0x10) : -1; }
/* a projectile's own clock (hyper.c on_travel's: proj +0x410 + 0xc26bd8(sim)); its start tick is proj +0x28 */
static int pnow(void *pr) { return I32(pr, 0x410) + ((int (*)(void *))B(0xc26bd8))(sim_of(pr)); }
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
    g_cosmo = table_named(16, "Attractor"); g_vince = table_named(16, "Stacker");
    if (!g_cosmo && !g_vince) { g_init = -1; LOG("[newbrawl] Cosmo / Vince not in the tables: off (python -m v70_port adds them)\n"); return; }
    g_carrier = by_name(0xad2f1c, "AttractorCarrierProjectile"); g_magnet = by_name(0xad2f1c, "AttractorSuperProjectileMagnet");
    g_orb[0] = by_name(0xad2f1c, "AttractorOrbiterProjectile"); g_orb[1] = by_name(0xad2f1c, "AttractorOrbiterProjectile2");
    g_orb[2] = by_name(0xad2f1c, "AttractorOrbiterProjectile3");
    g_vshot = by_name(0xad2f1c, "StackerProjectile"); g_vsuper = by_name(0xad2f1c, "StackerUltiProjectile");
    g_mag_area = table_named(17, "AttractorProjectileMagnetAreaStatuses"); g_slow = table_named(117, "StackerDebuffSlow");
    /* the kit's extras (rows of the second port; any of them missing leaves that part off) */
    g_magnet_oc = table_named(6, "AttractorSuperProjectileMagnetOvercharged");
    g_vsuper_oc = table_named(6, "StackerOverchargedUltiProjectile");
    g_coffee = table_named(6, "StackerGadgetProjectile");
    g_tele = table_named(6, "AttractorGadgetGroundedProjectile");
    g_ocpet = table_named(16, "StackerOverchargedPet");
    g_root = table_named(117, "AttractorOverchargeRoot"); g_meta_area = table_named(17, "StackerGadgetPetAutocollectArea");
    { const char *cn[4] = {"Attractor_unique_1", "Attractor_unique_2", "Stacker_unique_1", "Stacker_unique_2"}; int *ci[4] = {&c_prec, &c_ammo, &c_papa, &c_bandage};
      for (int k = 0; k < 4; k++) { uint8_t *d = table_named(23, cn[k]); *ci[k] = d ? I32(d, 0x20) : -1; } }
    g_init = 1;
    LOG("[newbrawl] extras: star cards %d %d %d %d, gadgets coffee %s / trap %s / metamothosis %s, hyper magnet %s root %s / swarm %s pet %s\n",
        c_prec, c_ammo, c_papa, c_bandage, g_coffee ? "ok" : "-", g_tele ? "ok" : "-", g_meta_area ? "ok" : "-",
        g_magnet_oc ? "ok" : "-", g_root ? "ok" : "-", g_vsuper_oc ? "ok" : "-", g_ocpet ? "ok" : "-");
    LOG("[newbrawl] Cosmo %s (orbiters %s, magnet %s / area %s), Vince %s (shots %s / %s, slow %s)%s\n",
        g_cosmo ? "loaded" : "not in the tables", g_orb[0] && g_orb[1] && g_orb[2] && g_carrier ? "ok" : "missing",
        g_magnet ? "ok" : "missing", g_mag_area ? "ok" : "missing", g_vince ? "loaded" : "not in the tables",
        g_vshot ? "ok" : "missing", g_vsuper ? "ok" : "missing", g_slow ? "ok" : "missing", "");
}
static int is_cosmo(void *ch) { return g_cosmo && ch && VTOF(ch) == VT_CHAR && cdata(ch) == g_cosmo; }
static int is_vince(void *ch) { return g_vince && ch && VTOF(ch) == VT_CHAR && cdata(ch) == g_vince; }
static int proj_is(void *pr, void *d) { return d && pr && VTOF(pr) == VT_PROJ && PTR(pr, 0x10) == d; }

static int star_of(uint8_t *ch);   /* player's star power card (data id), 0 */
static void add_ammo(uint8_t *ch, int bars1000) {   /* ammo into the weapon skill (+0x18, 1000 a bar), capped at full (starfx.c) */
    uint8_t **sk = PTR(ch, 0x458); uint8_t *s0 = sk && I32(ch, 0x464) >= 1 ? sk[0] : NULL;
    if (s0) { int mx = ((int (*)(void *, void *))B(0xb7aea4))(s0, ch) * 1000, a = I32(s0, 0x18) + bars1000; I32(s0, 0x18) = a < mx ? a : mx; }
}
static void add_status(uint8_t *victim, uint8_t *st, uint8_t *by) {   /* superfix_status.c's store (libg's status add wrapper) */
    ((void (*)(void *, void *, int, int, void *, void *, int, int, int, int, int))B(0xb35dd0))(victim, st, I32(by, 0x80), I32(by, 0x84), by, by, 0, 0, -1, -1, 0);
}

/* ------------------------------------------------------------------ Cosmo: orbit */
typedef struct { uint8_t *carrier; int cid, orb[ORB_N], start, cx, cy; long turn[ORB_N]; int last[ORB_N]; } Orbit;
#define ORBIT_MAX 32
static Orbit g_orbit[ORBIT_MAX];
/* hyper.c my_spawn, after libg's projectile spawn 0xb78190 made p from these arguments (x, y, owner, owner2, data, tx, ty,
 * damage, damage2, ..., sim, 0, kind, ...; spawnfix.c's call): a Cosmo carrier gets its three orbiters */
typedef uint64_t (*spawn16_t)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t,
                              uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t);
static int g_in_spawn;
static void kit_spawned(uint64_t *a, uint64_t p);
void newbrawl_spawned(uint64_t *a, uint64_t p) {
    if (!on() || g_in_spawn || !p) return;
    if (!g_carrier || (void *)a[4] != g_carrier || !is_cosmo((void *)a[2])) { kit_spawned(a, p); return; }
    int k = 0, t = pnow((void *)p);
    while (k < ORBIT_MAX && g_orbit[k].carrier && obj_id(sim_of((void *)p), g_orbit[k].cid) == g_orbit[k].carrier) k++;
    if (k == ORBIT_MAX) return;   /* more live carriers than a battle can have: leave this one bare */
    Orbit *o = &g_orbit[k]; memset(o, 0, sizeof *o);
    o->carrier = (uint8_t *)p; o->cid = I32(p, 8); o->start = t;
    g_in_spawn = 1;
    for (int j = 0; j < ORB_N; j++) {
        if (!g_orb[j]) continue;
        uint8_t *q = (uint8_t *)((spawn16_t)B(0xb78190))(a[0], a[1], a[2], a[3], (uint64_t)g_orb[j], a[5], a[6], ORB_DMG, ORB_DMG,
                                                        a[9], a[10], a[11], a[12], a[13], a[14], a[15]);
        if (q) { o->orb[j] = I32(q, 8); o->turn[j] = 360L * 1000 * j / ORB_N; o->last[j] = t; g_norb++;
                 int life = I32(g_orb[j], 0x22c) > 0 ? I32(g_orb[j], 0x22c) : 31; I32(q, 0x2c) = I32(q, 0x28) + life; }   /* ends at SteerLifeTime */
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
    int t = pnow(pr), life = I32(d, 0x22c) > 0 ? I32(d, 0x22c) : 31, e = t - o->start; e = e < 0 ? 0 : e > life ? life : e;
    uint8_t *c = obj_id(sim_of(pr), o->cid);
    int cx, cy;
    if (c == o->carrier) { o->cx = cx = I32(c, 0x38); o->cy = cy = I32(c, 0x3c); }   /* the carrier gone: its last spot */
    else { cx = o->cx; cy = o->cy; if (!cx && !cy) return 0; }
    int r = ORB_R0 + (ORB_R1 - ORB_R0) * e / life;   /* [?] linear over the life */
    /* turn: Speed (proj +0x14c, u/s) / 20 along a circle of radius r per tick, in milli-degrees, summed tick by tick */
    for (int s = o->last[j] + 1; s <= t && s <= o->last[j] + 8; s++) {
        int rs = ORB_R0 + (ORB_R1 - ORB_R0) * (s - o->start < life ? s - o->start : life) / life;
        long sp = I32(pr, 0x14c); if (c_prec > 0 && star_of(PTR(pr, 0xe0)) == c_prec) sp = sp * (100 + PREC_PCT) / 100;   /* Precession */
        o->turn[j] += sp * 180L * 1000 / 20 * 10000 / (31416L * (rs > 0 ? rs : 1));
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
    int life = I32(d, 0x22c) > 0 ? I32(d, 0x22c) : 31, pm = (pnow(src) - o->start) * 1000 / life;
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
    if (on() && pr && VTOF(pr) == VT_PROJ && ((int (*)(void *))B(0xb7625c))(pr) != 8 && (magnet_for(pr, g_tick) || homed(pr))) s += MAG_STEER;
    return s;
}
/* hyper.c on_travel asks for a steering projectile: the magnet's target, its ignore ticks, home distance and speed percent */
uint8_t *newbrawl_magnet(uint8_t *pr, int *ignore, int *home, int *speed_pct) {
    if (!on()) return NULL;
    uint8_t *v = magnet_for(pr, g_tick);
    if (v) { *ignore = MAG_IGNORE; *home = MAG_HOME * 100; *speed_pct = 100 + MAG_SPEED; }
    return v;
}

/* ------------------------------------------------------------------ Vince */
typedef struct { int ch_id, moths, next, n, px[PET_ALIVE], py[PET_ALIVE], pid[PET_ALIVE], down, last, swarm; uint32_t rng; } Vin;   /* pid 0 = free */
static int g_pet_id;
static Vin g_vin[NBE_MAXP];
typedef struct { int victim, until, owner; } Mark;
#define MARK_MAX 32
static Mark g_mark[MARK_MAX];
#define BNC_MAX 32
static int g_bnc[BNC_MAX], g_nbnc;   /* ids of the bounce projectiles (they do not bounce again) */
static int rnd(Vin *v, int n) { v->rng = v->rng * 1103515245u + 12345u; return n > 0 ? (int)((v->rng >> 8) % (uint32_t)n) : 0; }
static int stage_of(int moths) { return moths >= STAGE_AT[2] ? 3 : moths >= STAGE_AT[1] ? 2 : moths >= STAGE_AT[0] ? 1 : 0; }
static int pid_of(uint8_t *ch) { int i = env_char_owner ? env_char_owner(ch) : -1; return i >= 0 && i < NBE_MAXP ? i : -1; }
static int star_of(uint8_t *ch) { int i = pid_of(ch); return i >= 0 ? g_star[i] : 0; }
static void collect(Vin *v, uint8_t *vch, int k, const char *how, int add) {
    int id = v->pid[k]; v->pid[k] = 0;
    int before = stage_of(v->moths);
    v->moths = v->moths + add < MOTHS_MAX ? v->moths + add : MOTHS_MAX; g_ncollect++;
    int i = pid_of(vch);
    if (c_bandage > 0 && star_of(vch) == c_bandage && I32(vch, 0x3c4) > 0) {   /* Bug Bandage: Value at the power level */
        int val = i >= 0 && g_star_v[i] > 0 ? g_star_v[i] : 600, h = val + (LEVEL - 1) * (val / 10), mx = I32(vch, 0x3c8);
        int hp = I32(vch, 0x3c4); I32(vch, 0x3c4) = hp + h < mx ? hp + h : mx; g_nheal++;
        if (g_dbg || g_nheal <= 3) LOG("[newbrawl] Vince ch %d: Bug Bandage %d -> %d of %d\n", I32(vch, 8), hp, I32(vch, 0x3c4), mx);
    }
    if (g_dbg || g_ncollect <= 5 || stage_of(v->moths) != before)
        LOG("[newbrawl] Vince ch %d: caterpillar %d %s -> %d moths (stage %d), tick %d\n", I32(vch, 8), id, how, v->moths, stage_of(v->moths) + 1, now(vch));
}
static void vince_tick(uint8_t *ch, int i) {
    Vin *v = &g_vin[i]; void *sim = sim_of(ch); int t = now(ch);
    if (v->ch_id != I32(ch, 8)) { int m = v->moths; memset(v, 0, sizeof *v); v->moths = m;   /* a new brawler object: its caterpillars go */ v->ch_id = I32(ch, 8); v->rng = 0x9e3779b9u ^ (uint32_t)(i * 7919 + t);
        v->next = t + PET_MIN + rnd(v, PET_MAX - PET_MIN + 1); }
    if (I32(ch, 0x3c4) <= 0) return;
    v->down = 0;
    /* caterpillars: kept here, not as libg characters (Untargetable: a summon would stop enemy shots), spawn the next */
    int n = 0;
    for (int k = 0; k < PET_ALIVE; k++) n += v->pid[k] != 0;
    if (t >= v->next) {
        v->next = t + PET_MIN + rnd(v, PET_MAX - PET_MIN + 1);
        if (n < PET_ALIVE) {
            int a = rnd(v, 360), r = PET_TOUCH * 2 + rnd(v, PET_AREA - PET_TOUCH * 2), X = I32(ch, 0x38), Y = I32(ch, 0x3c);
            int x = X + ((sin1024(a + 90) * r) >> 10), y = Y + ((sin1024(a) * r) >> 10);
            if (superfix_valid_spot) superfix_valid_spot(sim, X, Y, &x, &y);   /* walkable, not across a wall */
            for (int k = 0; k < PET_ALIVE; k++) if (!v->pid[k]) { v->pid[k] = ++g_pet_id; v->px[k] = x; v->py[k] = y; break; }
            g_npet++;
            LOG("[newbrawl] Vince ch %d: caterpillar %d at %d,%d (%d alive), tick %d\n", I32(ch, 8), g_pet_id, x, y, n + 1, t);
        }
    }
    /* Come to Papa: the caterpillars within PAPA_R crawl to him at StackerPet's Speed */
    if (c_papa > 0 && star_of(ch) == c_papa && v->last > 0 && t > v->last) {
        int step = PAPA_SPEED * (t - v->last < 8 ? t - v->last : 8) / 20;
        for (int k = 0; k < PET_ALIVE; k++) {
            if (!v->pid[k]) continue;
            long dx = I32(ch, 0x38) - v->px[k], dy = I32(ch, 0x3c) - v->py[k], d2 = dx * dx + dy * dy;
            if (d2 > (long)PAPA_R * PAPA_R || d2 == 0) continue;
            int a = angle_to((int)dx, (int)dy); v->px[k] += (sin1024(a + 90) * step) >> 10; v->py[k] += (sin1024(a) * step) >> 10; g_npapa++;
        }
    }
    v->last = t;
    /* collection: walking over, or his main attack's shot (which ends there) */
    int nob; void **ob = objvec(sim, &nob);
    for (int k = 0; k < PET_ALIVE; k++) {
        if (!v->pid[k]) continue;
        long dx = v->px[k] - I32(ch, 0x38), dy = v->py[k] - I32(ch, 0x3c), rr = PET_TOUCH + VINCE_R;
        if (dx * dx + dy * dy <= rr * rr) { collect(v, ch, k, "walked over", MOTHS_PER); continue; }
        for (int j = 0; ob && j < nob; j++) {
            uint8_t *q = ob[j];
            if (!proj_is(q, g_vshot) || PTR(q, 0xe0) != ch || I32(q, 0x90)) continue;
            long qx = I32(q, 0x38) - v->px[k], qy = I32(q, 0x3c) - v->py[k], qr = PET_TOUCH + SHOT_R;
            if (qx * qx + qy * qy <= qr * qr) { collect(v, ch, k, "shot", MOTHS_PER); I32(q, 0x2c) = I32(q, 0x28); break; }   /* the shot ends (its end tick) */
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
/* ------------------------------------------------------------------ the kits' extras */
typedef struct { int id, gad, owner, team, x, y; } Land;   /* a thrown gadget in flight: Hot Coffee (gad 1), Telescope Trap (2) */
#define LAND_MAX 16
static Land g_land[LAND_MAX];
typedef struct { int x, y, team, until; } Trap;
#define TRAP_MAX 8
static Trap g_trap[TRAP_MAX];
static int g_land_tick;
static void spawn_swarm(uint8_t *ch) {   /* Bug Swarm: OverchargedPetSpawnCount StackerOverchargedPet around him */
    if (!g_ocpet || !gadget_summon_at) return;
    void *sim = sim_of(ch); int X = I32(ch, 0x38), Y = I32(ch, 0x3c);
    for (int k = 0; k < OC_PETS; k++) {
        int a = 360 * k / OC_PETS, x = X + ((sin1024(a + 90) * OC_PET_R) >> 10), y = Y + ((sin1024(a) * OC_PET_R) >> 10);
        if (superfix_valid_spot) superfix_valid_spot(sim, X, Y, &x, &y);
        if (gadget_summon_at(sim, ch, g_ocpet, x, y, OC_PETS)) g_nocpet++;
    }
    if (g_dbg || g_nocpet <= OC_PETS) LOG("[newbrawl] Vince ch %d: Bug Swarm, %ld hypercharged caterpillars so far, tick %d\n", I32(ch, 8), g_nocpet, now(ch));
}
static void kit_spawned(uint64_t *a, uint64_t p) {
    void *d = (void *)a[4]; uint8_t *own = (uint8_t *)a[2];
    if (!own || VTOF(own) != VT_CHAR) return;
    if ((d == g_coffee && g_coffee && is_vince(own)) || (d == g_tele && g_tele && is_cosmo(own))) {   /* where it lands: its target */
        for (int k = 0; k < LAND_MAX; k++) if (!g_land[k].id) {
            g_land[k] = (Land){I32(p, 8), d == g_coffee ? 1 : 2, I32(own, 8), I32(own, 0x84), (int)a[5], (int)a[6]}; break; }
    } else if (d == g_vsuper_oc && g_vsuper_oc && is_vince(own)) {   /* the first projectile of a hypercharged super's volley */
        int i = pid_of(own), t = pnow((void *)p);
        if (i >= 0 && g_vin[i].swarm != t && g_vin[i].swarm != t - 1) { g_vin[i].swarm = t; spawn_swarm(own); }
    }
}
static Vin *vin_of_id(int ch_id) { for (int i = 0; i < NBE_MAXP; i++) if (g_vin[i].ch_id == ch_id) return &g_vin[i]; return NULL; }
/* own caterpillars within r of (x, y) become moths (add each): Hot Coffee's landing, Metamothosis */
static int collect_near(Vin *v, uint8_t *ch, int x, int y, int r, int add, const char *how) {
    int n = 0;
    for (int k = 0; k < PET_ALIVE; k++) {
        if (!v->pid[k]) continue;
        long dx = v->px[k] - x, dy = v->py[k] - y;
        if (dx * dx + dy * dy <= (long)(r + PET_TOUCH) * (r + PET_TOUCH)) { collect(v, ch, k, how, add); n++; }
    }
    return n;
}
static void land_tick(void *sim, int t) {   /* once a tick: a thrown gadget whose projectile is gone has landed */
    for (int k = 0; k < LAND_MAX; k++) {
        Land *l = &g_land[k]; if (!l->id) continue;
        uint8_t *q = obj_id(sim, l->id);
        if (q && VTOF(q) == VT_PROJ && !I32(q, 0x90)) continue;
        if (l->gad == 1) {
            Vin *v = vin_of_id(l->owner); uint8_t *ch = obj_id(sim, l->owner);
            if (v && ch) { int n = collect_near(v, ch, l->x, l->y, COFFEE_R, MOTHS_PER, "hot coffee"); g_ncoffee++;
                           if (g_dbg || g_ncoffee <= 3) LOG("[newbrawl] Vince ch %d: Hot Coffee landed at %d,%d, %d caterpillars taken, tick %d\n", l->owner, l->x, l->y, n, t); }
        } else {
            int j = 0; for (; j < TRAP_MAX && g_trap[j].until > t; j++) {}
            if (j < TRAP_MAX) { g_trap[j] = (Trap){l->x, l->y, l->team, t + TRAP_TICKS}; g_ntrap++; }
            if (g_dbg || g_ntrap <= 3) LOG("[newbrawl] Cosmo team %d: Telescope Trap at %d,%d until tick %d\n", l->team, l->x, l->y, t + TRAP_TICKS);
        }
        l->id = 0;
    }
}
/* env.c env_dash_start / env_charge_start: an enemy of a live Telescope Trap's team inside it (or within its status's
 * DurationTicks of leaving: not kept, [?]) makes no dash, jump or charge */
int newbrawl_grounded(uint8_t *ch) {
    if (!on() || !ch || VTOF(ch) != VT_CHAR) return 0;
    int t = now(ch);
    for (int j = 0; j < TRAP_MAX; j++) {
        Trap *tr = &g_trap[j];
        if (tr->until <= t || tr->team == I32(ch, 0x84)) continue;
        long dx = I32(ch, 0x38) - tr->x, dy = I32(ch, 0x3c) - tr->y;
        if (dx * dx + dy * dy <= (long)TRAP_R * TRAP_R) { g_nground++; return 1; }
    }
    return 0;
}
/* gadget.c's AREA kind, after it spawned a gadget's area at the brawler: Metamothosis takes every caterpillar within its
 * Radius, each worth MothsPerCaterpillar + ExtraMothsCollectedByGadget */
void newbrawl_gadget_area(uint8_t *ch, void *area) {
    if (!on() || !g_meta_area || area != g_meta_area || !is_vince(ch)) return;
    int i = pid_of(ch); if (i < 0) return;
    int n = collect_near(&g_vin[i], ch, I32(ch, 0x38), I32(ch, 0x3c), META_R, MOTHS_PER + META_EXTRA, "metamothosis"); g_nmeta++;
    LOG("[newbrawl] Vince ch %d: Metamothosis, %d caterpillars -> %d moths, tick %d\n", I32(ch, 8), n, g_vin[i].moths, now(ch));
}
/* env.c div_publish, per player (beside starfx_reset_player): the star power card in its config (+0x08) and its Value */
void newbrawl_reset_player(int i, void *cfg) {
    if (i < 0 || i >= NBE_MAXP) return;
    g_star[i] = g_star_v[i] = 0;
    void *card = cfg ? PTR(cfg, 0x08) : NULL; if (!card) return;
    g_star[i] = I32(card, 0x20); g_star_v[i] = I32(card, 0x110);
}

/* superfix_status.c's character update hook (with superfix_cc_tick): Vince's caterpillars, moths and super stage */
void newbrawl_tick(uint8_t *ch) {
    if (!g_on || !mode()) return;
    if (!g_init) init();
    if (g_init < 0) return;
    g_tick = now(ch);
    if (g_tick != g_land_tick) { g_land_tick = g_tick; land_tick(sim_of(ch), g_tick); }
    if (!is_vince(ch)) return;
    int i = pid_of(ch); if (i >= 0) vince_tick(ch, i);
}
/* env.c my_root, before libg's root: the damage of a hit, scaled -> new damage */
int newbrawl_damage(uint8_t *attacker, uint8_t *victim, void *src, int dmg) {
    if (!on() || dmg <= 0 || !victim) return dmg;
    if (!src || VTOF(src) != VT_PROJ || !is_vince(attacker)) return dmg;
    int i = pid_of(attacker); if (i < 0) return dmg;
    if (PTR(src, 0x10) == g_vsuper) return (int)((long)dmg * (SUPER_BASE + SUPER_PER_MOTH * g_vin[i].moths) / SUPER_BASE);
    if (g_vsuper_oc && PTR(src, 0x10) == g_vsuper_oc)   /* Bug Swarm: "always at max power", read as MaxPowerLevel moths */
        return (int)((long)dmg * (SUPER_BASE + SUPER_PER_MOTH * MOTHS_MAX) / SUPER_BASE);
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
    if ((PTR(src, 0x10) == g_magnet || (g_magnet_oc && PTR(src, 0x10) == g_magnet_oc)) && is_cosmo(attacker)) {
        magnet_attach(attacker, victim);
        if (g_magnet_oc && PTR(src, 0x10) == g_magnet_oc && g_root) { add_status(victim, g_root, attacker); g_nroot++; }   /* Cosmic Capture's root */
        int i = pid_of(attacker);
        if (c_ammo > 0 && i >= 0 && g_star[i] == c_ammo) { add_ammo(attacker, (g_star_v[i] > 0 ? g_star_v[i] : 2) * 1000); g_nammo++; }   /* Ammo Attractor */
        return;
    }
    int oc = g_vsuper_oc && PTR(src, 0x10) == g_vsuper_oc;
    if ((PTR(src, 0x10) != g_vsuper && !oc) || !is_vince(attacker) || removed <= 0) return;
    int i = pid_of(attacker); if (i < 0) return;
    int t = now(victim), st = oc ? 3 : stage_of(g_vin[i].moths), k = 0;   /* Bug Swarm: the last stage's extras */
    for (; k < MARK_MAX && g_mark[k].until > t && g_mark[k].victim != I32(victim, 8); k++) {}
    if (k < MARK_MAX) g_mark[k] = (Mark){I32(victim, 8), t + DEBUFF_TICKS, I32(attacker, 8)};
    if (st >= 1) {   /* stage 2: a super hit reloads one ammo bar (1000 = one bar; starfx.c's reload on hit) */
        add_ammo(attacker, 1000); g_nreload++;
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
        { add_status(victim, g_slow, attacker); g_nslow++; }
}
/* env.c my_root: a brawler whose HP the hit took to 0 (before a respawn parks it) */
void newbrawl_down(uint8_t *ch) {
    if (!on() || !is_vince(ch)) return;
    int i = pid_of(ch); if (i < 0 || g_vin[i].down) return;
    g_vin[i].down = 1; int m = g_vin[i].moths; g_vin[i].moths = m - m * MOTH_LOSS / 100; g_nlost += m - g_vin[i].moths;
    if (g_dbg || g_nlost <= 10) LOG("[newbrawl] Vince ch %d knocked out: moths %d -> %d\n", I32(ch, 8), m, g_vin[i].moths);
}
/* env.c env_on_build: a new battle */
void newbrawl_clear(void) { memset(g_orbit, 0, sizeof g_orbit); memset(g_mag, 0, sizeof g_mag); memset(g_hom, 0, sizeof g_hom); memset(g_vin, 0, sizeof g_vin); memset(g_mark, 0, sizeof g_mark); memset(g_bnc, 0, sizeof g_bnc);
                        memset(g_land, 0, sizeof g_land); memset(g_trap, 0, sizeof g_trap); g_land_tick = 0; }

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
    LOG("[newbrawl] extras: Ammo Attractor %ld, Come to Papa steps %ld, Bug Bandage heals %ld, Hot Coffee %ld, Metamothosis %ld, "
        "traps %ld (grounded %ld), Cosmic Capture roots %ld, Bug Swarm caterpillars %ld\n", g_nammo, g_npapa, g_nheal, g_ncoffee, g_nmeta, g_ntrap, g_nground, g_nroot, g_nocpet);
}
