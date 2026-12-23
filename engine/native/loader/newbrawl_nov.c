/* newbrawl_nov.c (bsrl-sim #31): Thunder Frogs (FrogWizard), Rey (Tracker) and Ruby (CardDealer), the November 2026 brawlers
 * newer than this libg (v68.279) whose rows v70_port.py appends to the tables (the v70 rows, mapped to 68's columns). What
 * their rows name that this libg has no code for (the characters' Components and Traits, TravelType 16, the partner actions,
 * the percent-of-max-HP statuses) is done here. Every number below is from the v70 tables (BSRL dev/docs/game_data/
 * game_csvs.csv, game 70.756.1) unless marked [?]; with their rows not loaded (the port was not run) all of this is off.
 *
 * Thunder Frogs:
 *   - Triangle Trick (FrogWizardWeapon1 / 2, swapped on deactivation by libg, MaxCharge 2): each shot lobs a frog
 *     (FrogWizardProjectile1 / 2, 480 damage through libg's landing area FrogWizardWeaponArea, radius 400). Where it lands
 *     it stays (here: its spot; the SpawnItem frog is not spawned). Once the second frog is down, after RecallDelayTicks 8
 *     (component Brawler_FrogWizard) electricity joins the two frogs and the brawler in a triangle (FrogWizardRecallTriangle,
 *     TriangleShape): an enemy within Radius 100 of a side takes Damage 1500, one inside the triangle farther from the sides
 *     InnerRadiusDamagePercent 70 % of it (1050) [?] the side band read as Radius each way of the line (BorderWidth 200 in
 *     all); x2 power level as any main attack, scaled to the shot's level (480 = power 1). The hits charge his super as main
 *     attack hits. Then the frogs hop back: both ammo bars return (the weapon's own reload is off, VALUE_FIX in v70_port:
 *     NoExternalAmmoReload, "the frogs" are the ammo [?] read from the kit text "before they hop back together").
 *   - Frogzilla (FrogWizardUlti1 / 2 / 3, UltiUses 3): libg's own charge (ChargeType JumpAttack = 18, env.c's native
 *     charge) and its landing area FrogWizardUltiArea (1500, the inner 550 u 130 %: 1950 at the centre). Nothing here.
 * Rey:
 *   - Marked for Greatness (TrackerWeapon, UseHoldAim): while he aims, each enemy within the WeaponTrackingAngleDegrees 10
 *     cone (each side [?]) of the aim, in range (CastingRange 30 = 3000 u) and in sight fills a mark over MarkBuildTicks 22
 *     ticks, at most MaxMarks 3 enemies (component Brawler_Tracker). The aim here is the aim_deg his player's action sends
 *     each step, firing or not [?] (the sim's action has no "holding the aim"). A mark lasts TrackerMark's DurationTicks 60
 *     after the enemy leaves the cone, and stays after a hit [?]. His shot (TrackerProjectile, Damage 900) deals 900 + (1800
 *     - 900) x fill (MarkedDamage 1800, Brawler_TrackerProjectile) [?] linear in the fill.
 *   - Endgame (TrackerUlti, no projectile): the super input with a full super starts a channel of TrackerUltiChannel's 60
 *     ticks with its 30 % shield (superfix_status_shield); while it lasts every enemy in sight within TrackerUltiArea's Radius
 *     3000 fills its mark, he cannot attack (single source: timesaver), and the super input again fires at once (TrackerUlti-
 *     Recast). At the end one TrackerUltiMarkedProjectile (homing: hyper.c's steer) flies at each enemy in sight within 3000
 *     with Damage 900 -> 1800 by its mark as the shot.
 * Ruby:
 *   - Draw Two (CardDealerWeapon: CardDealerProjectile and CardDealerProjectile2, Damage 400 each, they pierce): TravelType 16
 *     (TravelTypeVariables 125;2;1500) has no code here, so the cards are steered projectiles (v70_port's VALUE_FIX
 *     SteerStrength 1, SteerLifeTime 17 = the range's flight, HomeDistance 0) whose path this writes (hyper.c on_travel asks first): along the aim at Speed, beside
 *     it by +/- W sin(pi x 2 x s / D), D the aimed length (at least 1500 [?]) and W = 125 promille of D [?]: from their
 *     spawn spots (a little apart) they cross near D / 2 and meet at D, Ruby + the aim x D, a figure eight (the kit text). An enemy both cards hit within Card-
 *     DealerWeaponSweetSpot's 5 ticks takes SweetSpotExtraDamage 400 more (Brawler_CardDealerProjectile), scaled as the hit.
 *   - Royal Flush (CardDealerUlti, CardDealerUltiProjectile lobbed): libg spawns CardDealerSuperArea (radius 800, 4 s) where
 *     it lands; here, for those 80 ticks: every enemy inside is grounded (no dash, jump or charge start: env.c asks
 *     newbrawl_nov_grounded) and takes CardDealerSuperZoneStatus's DamageMaxHealthPercent 15 % of its max HP when it enters
 *     and every TriggerRate 21 ticks it stays [?] (TriggerOnFirstTick; the status's Damage 1200 is not used [?]); and from
 *     tick 21 on (DelayFirstTick) every StatusEffectTickInterval 21 ticks CardDealerUltiBulletExplosionArea's CustomValue 5
 *     cards (CardDealerUltiExplosionProjectile, pierce) fly, 72 degrees apart, the burst turned by a random 0..180 degrees
 *     (CardDealerUltiBulletExplosionTrait BulletExplosionRandomAngle 180), each from the ring of BulletExplosionBulletOffset
 *     800 along the chord to the ring point 108 degrees on (a pentagram through the zone, at least 470 u from its centre)
 *     [?] the swirl (CurveBall 150 is not modelled), BulletExplosionBulletDistance 20 = 2000 u long; each card hit deals
 *     CardDealerUltiDotDebuff's 15 % of the enemy's max HP. These hits charge no super [?].
 * Rey and Ruby (TrackerCardDealerSynergy, TrackerHealPartnerAction / CardDealerHealPartnerAction): on one team, his shot that
 *     passes her heals her 800, her card that passes him heals him 400 (each projectile once, x2 power level as every heal
 *     here); while both move within MovementAngleMargin 30 degrees of each other's heading both get TrackerCardDealerSynergy-
 *     SpeedBoost (10 %, through libg's status apply) [?] the margin read as between their two headings.
 * Not modelled: star powers, gadgets and hypercharges of the three (their rows are not ported), Frogzilla's UltiReturnTicks
 * 160 timer (unused jumps stay), the frogs on the ground and the triangle in the observation, Rey's mark in invisible / bush
 * cases (only walls block the sight), the super's 25 % slow (a star power).
 * NB_NEWBRAWL=0 turns it off (as newbrawl.c); NB_NEWBRAWL_DBG=1 logs every frog, triangle, mark, channel, card and zone. */
#include "nbhost.h"
#include "nbenv_proto.h"
#include <stdlib.h>
#include <string.h>
extern Module *g_libg;
#define B(off) ((uint8_t *)g_libg->base + (off))
#define I32(p, o) (*(int32_t *)((uint8_t *)(p) + (o)))
#define U8(p, o) (*(uint8_t *)((uint8_t *)(p) + (o)))
#define PTR(p, o) (*(void **)((uint8_t *)(p) + (o)))
#define VTOF(o) ((int)((uint8_t *)PTR(o, 0) - g_libg->base))
enum { VT_CHAR = 0x1209020, VT_PROJ = 0x1209318 };
typedef int (*geti_t)(void *);
typedef void *(*getp_t)(void *);
void *div_data(int id);                                        /* env.c */
int env_char_owner(void *ch) __attribute__((weak));            /* env.c: player index of a brawler, -1 */
void *env_player_ptr(int i) __attribute__((weak));             /* env.c: player i (+0x54 super charge, +0x58 its full) */
int env_aim(int i, double *deg) __attribute__((weak));         /* env.c: the aim_deg player i's action sent this step */
void env_hit(uint8_t *atk, uint8_t *c, int dmg, int kind) __attribute__((weak));   /* env.c: a hit through the damage root */
void env_heal(uint8_t *c, int pid, int amt) __attribute__((weak));                  /* env.c: a heal through libg's heal */
void superfix_status_shield(uint8_t *ch, int pct, int ticks) __attribute__((weak));  /* superfix_status.c */

/* the numbers (v70 tables; see the header) */
#define FROG_DELAY 8         /* components Brawler_FrogWizard RecallDelayTicks */
#define TRI_DMG 1500         /* area_effects_logic FrogWizardRecallTriangle Damage */
#define TRI_SIDE 100         /* its Radius: the side band each way of a side [?] (BorderWidth 200 in all) */
#define TRI_INNER 70         /* its InnerRadiusDamagePercent */
#define FROG_DMG 480         /* skills FrogWizardWeapon1 Damage: power 1 (the shot's level scales the triangle) */
#define MARK_BUILD 22        /* components Brawler_Tracker MarkBuildTicks */
#define MARK_MAX 3           /* MaxMarks */
#define MARK_CONE 10         /* WeaponTrackingAngleDegrees, each side [?] */
#define MARK_KEEP 60         /* status_effects_logic TrackerMark DurationTicks */
#define REY_DMG 900          /* skills TrackerWeapon / TrackerUlti Damage */
#define REY_MARKED 1800      /* components Brawler_TrackerProjectile MarkedDamage */
#define REY_RANGE 3000       /* TrackerWeapon CastingRange 30 */
#define CHANNEL 60           /* status TrackerUltiChannel DurationTicks */
#define CHANNEL_SHIELD 30    /* its ShieldPercent */
#define ULTI_R 3000          /* area TrackerUltiArea Radius */
#define REY_HEAL 800         /* actions TrackerHealPartnerAction Values */
#define RUBY_HEAL 400        /* actions CardDealerHealPartnerAction Values */
#define SYN_MARGIN 30        /* components Brawler_TrackerSynergy MovementAngleMargin */
#define CARD_W 125           /* projectiles CardDealerProjectile TravelTypeVariables[0]: promille of the length [?] */
#define CARD_LOBES 2         /* TravelTypeVariables[1]: half turns of the sine [?] */
#define CARD_DMIN 1500       /* TravelTypeVariables[2]: the shortest aimed length [?] */
#define CARD_RANGE 2900      /* CardDealerWeapon CastingRange 29 */
#define CARD_DMG 400         /* CardDealerWeapon Damage */
#define SWEET_TICKS 5        /* status CardDealerWeaponSweetSpot DurationTicks */
#define SWEET_EXTRA 400      /* components Brawler_CardDealerProjectile SweetSpotExtraDamage */
#define ZONE_R 800           /* area CardDealerSuperArea Radius */
#define ZONE_TICKS 80        /* its TimeMs 4000 */
#define ZONE_PCT 15          /* status CardDealerSuperZoneStatus DamageMaxHealthPercent (and CardDealerUltiDotDebuff's) */
#define ZONE_RATE 21         /* its TriggerRate */
#define GROUND_KEEP 5        /* its DurationTicks: grounded this long after leaving */
#define BURST_N 5            /* area CardDealerUltiBulletExplosionArea CustomValue */
#define BURST_RATE 21        /* its StatusEffectTickInterval (DelayFirstTick: the first one after it) */
#define BURST_DIST 2000      /* its BulletExplosionBulletDistance 20 (x 100) */
#define BURST_TURN 180       /* traits CardDealerUltiBulletExplosionTrait Value (BulletExplosionRandomAngle) */
#define BURST_OFF 800        /* area CardDealerUltiBulletExplosionArea BulletExplosionBulletOffset: the cards start on this ring [?] */
#define BURST_CHORD 108      /* [?] each card flies to the ring point 108 degrees on (a pentagram: at least 470 u from the centre) */
#define CHAR_R 120           /* characters CollisionRadius of all three */

static int g_on, g_dbg, g_init, g_last_tick = -1;
static uint8_t *g_frogs, *g_rey, *g_ruby, *g_frog_pr[2], *g_rey_shot, *g_rey_ulti, *g_card[2], *g_ruby_ulti, *g_burst, *g_syn;
static long g_nfrog, g_ntri, g_ntri_hit, g_nmark, g_nchan, g_nchan_shot, g_ncard, g_nsweet, g_nzone, g_nzone_hit, g_nburst,
            g_nburst_hit, g_nheal, g_nsyn, g_nground;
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
static int brawler(uint8_t *c) { return alive(c) && (((int (*)(void *))B(0xb34de4))(c) & 1); }
static int pid_of(uint8_t *ch) { int i = env_char_owner ? env_char_owner(ch) : -1; return i >= 0 && i < NBE_MAXP ? i : -1; }
static long d2(int x0, int y0, int x1, int y1) { long dx = x1 - x0, dy = y1 - y0; return dx * dx + dy * dy; }
static int adiff(int a, int b) { int d = ((a - b) % 360 + 540) % 360 - 180; return d < 0 ? -d : d; }
static int sight(uint8_t *ch, uint8_t *c) {   /* superfix_status.c mender_sight: the tile map's and the sim's line tests */
    void *sim = sim_of(ch), *tm = sim ? ((getp_t)B(0xc2a588))(sim) : NULL;
    int x0 = I32(ch, 0x38), y0 = I32(ch, 0x3c), x1 = I32(c, 0x38), y1 = I32(c, 0x3c);
    if (tm && !(((int (*)(void *, int, int, int, int))B(0xa56398))(tm, x0, y0, x1, y1) & 1)) return 0;
    return !(((int (*)(void *, int, int, int, int))B(0xb937ec))(sim, x0, y0, x1, y1) & 1);
}

/* rows by name (newbrawl.c's lookups): characters (16) and statuses (117) by a scan, projectiles by libg's getter */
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
#define PJ(n) by_name(0xad2f1c, n)
static void init(void) {
    if (g_init) return;
    g_frogs = table_named(16, "FrogWizard"); g_rey = table_named(16, "Tracker"); g_ruby = table_named(16, "CardDealer");
    if (!g_frogs && !g_rey && !g_ruby) { g_init = -1; LOG("[newbrawl_nov] Thunder Frogs / Rey / Ruby not in the tables: off (python -m v70_port adds them)\n"); return; }
    if (g_frogs) { g_frog_pr[0] = PJ("FrogWizardProjectile1"); g_frog_pr[1] = PJ("FrogWizardProjectile2"); }
    if (g_rey) { g_rey_shot = PJ("TrackerProjectile"); g_rey_ulti = PJ("TrackerUltiMarkedProjectile"); }
    if (g_ruby) { g_card[0] = PJ("CardDealerProjectile"); g_card[1] = PJ("CardDealerProjectile2"); g_ruby_ulti = PJ("CardDealerUltiProjectile");
                  g_burst = PJ("CardDealerUltiExplosionProjectile"); }
    if (g_rey && g_ruby) g_syn = table_named(117, "TrackerCardDealerSynergySpeedBoost");
    g_init = 1;
    LOG("[newbrawl_nov] Thunder Frogs %s (frogs %s), Rey %s (shot %s, super shot %s), Ruby %s (cards %s, super %s, burst cards %s), synergy %s\n",
        g_frogs ? "loaded" : "not in the tables", g_frog_pr[0] && g_frog_pr[1] ? "ok" : "missing", g_rey ? "loaded" : "not in the tables",
        g_rey_shot ? "ok" : "missing", g_rey_ulti ? "ok" : "missing", g_ruby ? "loaded" : "not in the tables",
        g_card[0] && g_card[1] ? "ok" : "missing", g_ruby_ulti ? "ok" : "missing", g_burst ? "ok" : "missing", g_syn ? "ok" : "off");
}
static int is_(void *ch, uint8_t *d) { return d && ch && VTOF(ch) == VT_CHAR && cdata(ch) == d; }
static int proj_is(void *pr, void *d) { return d && pr && VTOF(pr) == VT_PROJ && PTR(pr, 0x10) == d; }
static int card_of(void *pr) { return proj_is(pr, g_card[0]) ? 0 : proj_is(pr, g_card[1]) ? 1 : -1; }

/* ------------------------------------------------------------------ flights (a lob's landing = its target) */
typedef struct { int id, owner_ch, kind, tx, ty; } Flight;   /* kind: 0 / 1 a frog, 2 Ruby's super */
#define FL_MAX 64
static Flight g_fl[FL_MAX];
static void flight_add(uint8_t *p, uint8_t *owner, int kind) {
    for (int k = 0; k < FL_MAX; k++) if (!g_fl[k].id) { g_fl[k] = (Flight){I32(p, 8), I32(owner, 8), kind, I32(p, 0xb8), I32(p, 0xbc)}; return; }
}
/* Ruby's cards: start, direction and aimed length at the spawn */
typedef struct { int id, owner, start, x0, y0, ex, ey, len, side; } Card;   /* from its spawn spot to the pair's common end */
#define CARD_MAX 64
static Card g_cd[CARD_MAX];
static Card *card_rec(uint8_t *pr) { for (int k = 0; k < CARD_MAX; k++) if (g_cd[k].id == I32(pr, 8)) return &g_cd[k]; return NULL; }

/* hyper.c my_spawn, after libg's projectile spawn 0xb78190 made p from these arguments (x, y, owner, owner2, data, tx, ty,
 * ...): the frogs' and Ruby's super flights, Ruby's card paths */
void newbrawl_nov_spawned(uint64_t *a, uint64_t pp) {
    uint8_t *p = (uint8_t *)pp, *ow = (uint8_t *)a[2];
    if (!on() || !p || !ow || VTOF(ow) != VT_CHAR) return;
    void *d = (void *)a[4];
    if ((d == g_frog_pr[0] || d == g_frog_pr[1]) && is_(ow, g_frogs)) { flight_add(p, ow, d == g_frog_pr[1]); g_nfrog++;
        if (g_dbg || g_nfrog <= 4) LOG("[newbrawl_nov] Thunder Frogs ch %d: frog %d thrown to %d,%d, tick %d\n", I32(ow, 8), I32(p, 8), I32(p, 0xb8), I32(p, 0xbc), now(p)); }
    else if (d == g_ruby_ulti && is_(ow, g_ruby)) flight_add(p, ow, 2);
    else if ((d == g_card[0] || d == g_card[1]) && is_(ow, g_ruby)) {
        int k = 0; while (k < CARD_MAX && g_cd[k].id && obj_id(sim_of(p), g_cd[k].id)) k++;
        if (k == CARD_MAX) return;
        /* the two cards spawn a little apart (AttackPattern FullSpreadFromStart): each from its own spot to the pair's common
         * end, Ruby's position + the aim x the aimed length, so they meet there (and pass within the spawn gap at the middle) */
        int x0 = I32(ow, 0x38), y0 = I32(ow, 0x3c), tx = (int)a[5], ty = (int)a[6], len = 0;
        { long L2 = d2(x0, y0, tx, ty); while ((long)(len + 1) * (len + 1) <= L2 && len < 20000) len++; }   /* integer sqrt */
        len = len < CARD_DMIN ? CARD_DMIN : len > CARD_RANGE ? CARD_RANGE : len;
        int dir = angle_to(tx - x0, ty - y0);
        int ex = x0 + ((sin1024(dir + 90) * len) >> 10), ey = y0 + ((sin1024(dir) * len) >> 10);
        /* the pair: libg spawns both from the list's first row (68 reads one row of a `;` Projectiles list), so the second
         * card of an attack is the one spawned the same tick by the same Ruby; it takes the other side */
        int side = 1;
        for (int j = 0; j < CARD_MAX; j++) if (j != k && g_cd[j].id && g_cd[j].owner == I32(ow, 8) && g_cd[j].start == now(p)) {
            ex = g_cd[j].ex = (g_cd[j].ex + ex) / 2; ey = g_cd[j].ey = (g_cd[j].ey + ey) / 2;   /* the pair's end: the mean of their two aims */
            side = -g_cd[j].side; break; }
        g_cd[k] = (Card){I32(p, 8), I32(ow, 8), now(p), I32(p, 0x38), I32(p, 0x3c), ex, ey, len, side};
        int sp = I32(p, 0x14c) / 20; if (sp > 0) I32(p, 0x2c) = now(p) + (len + sp - 1) / sp;   /* the end tick: the aimed length */
        g_ncard++;
        if (g_dbg || g_ncard <= 4) LOG("[newbrawl_nov] Ruby ch %d: card %d from %d,%d to %d,%d, length %d, ends tick %d\n", I32(ow, 8), I32(p, 8), I32(p, 0x38), I32(p, 0x3c), ex, ey, len, I32(p, 0x2c));
    }
}
/* hyper.c on_travel asks first: a Ruby card -> its spot on the figure eight written (proj +0x94 / +0x98), 1 */
int newbrawl_nov_path(uint8_t *pr, uint8_t *d) {
    (void)d;
    if (!on() || card_of(pr) < 0) return 0;
    Card *c = card_rec(pr); if (!c) return 0;
    int e = now(pr) - c->start; e = e < 0 ? 0 : e;
    static long npath; if (g_dbg && npath++ < 40) LOG("[newbrawl_nov] card %d path: tick %d (start %d), end %d, +0x28 %d, +0x410 %d, at %d,%d, ended %d\n",
        I32(pr, 8), now(pr), c->start, I32(pr, 0x2c), I32(pr, 0x28), I32(pr, 0x410), I32(pr, 0x38), I32(pr, 0x3c), I32(pr, 0x90));
    int s = (int)((long)I32(pr, 0x14c) * e / 20); s = s > c->len ? c->len : s;
    int w = (int)((long)c->len * CARD_W / 1000), dir = angle_to(c->ex - c->x0, c->ey - c->y0);
    int side = (int)((long)w * sin1024((int)(180L * CARD_LOBES * s / c->len) % 360) >> 10) * c->side;
    I32(pr, 0x94) = c->x0 + (int)((long)(c->ex - c->x0) * s / c->len) + ((sin1024(dir + 180) * side) >> 10);
    I32(pr, 0x98) = c->y0 + (int)((long)(c->ey - c->y0) * s / c->len) + ((sin1024(dir + 90) * side) >> 10);
    return 1;
}

/* ------------------------------------------------------------------ Thunder Frogs */
typedef struct { int n, x[2], y[2], due, scale_dmg; } Frogs;   /* landed frogs, the triangle's tick (0 none) */
static Frogs g_fr[NBE_MAXP];
static long seg_d2(int px, int py, int ax, int ay, int bx, int by) {   /* squared distance of p to segment ab */
    long vx = bx - ax, vy = by - ay, wx = px - ax, wy = py - ay, L = vx * vx + vy * vy;
    if (L <= 0) return wx * wx + wy * wy;
    long t = (wx * vx + wy * vy); if (t < 0) t = 0; if (t > L) t = L;
    double qx = ax + (double)vx * t / L - px, qy = ay + (double)vy * t / L - py;
    return (long)(qx * qx + qy * qy);
}
static int inside(int px, int py, const int *X, const int *Y) {
    long s = 0; int neg = 0, pos = 0;
    for (int i = 0; i < 3; i++) { int j = (i + 1) % 3; s = (long)(X[j] - X[i]) * (py - Y[i]) - (long)(Y[j] - Y[i]) * (px - X[i]); if (s < 0) neg = 1; if (s > 0) pos = 1; }
    return !(neg && pos);
}
static void triangle(void *sim, uint8_t *ch, Frogs *f, int t) {
    int X[3] = {f->x[0], f->x[1], I32(ch, 0x38)}, Y[3] = {f->y[0], f->y[1], I32(ch, 0x3c)}, n, hits = 0;
    void **v = objvec(sim, &n);
    int ids[64], dm[64], m = 0;
    for (int i = 0; v && i < n && m < 64; i++) {
        uint8_t *c = v[i]; if (!alive(c) || I32(c, 0x84) == I32(ch, 0x84)) continue;
        int cx = I32(c, 0x38), cy = I32(c, 0x3c);
        long e = seg_d2(cx, cy, X[0], Y[0], X[1], Y[1]), e1 = seg_d2(cx, cy, X[1], Y[1], X[2], Y[2]), e2 = seg_d2(cx, cy, X[2], Y[2], X[0], Y[0]);
        if (e1 < e) e = e1;
        if (e2 < e) e = e2;
        int dmg = e <= (long)TRI_SIDE * TRI_SIDE ? TRI_DMG : inside(cx, cy, X, Y) ? TRI_DMG * TRI_INNER / 100 : 0;
        if (dmg > 0) { ids[m] = I32(c, 8); dm[m++] = (int)((long)dmg * f->scale_dmg / FROG_DMG); }
    }
    for (int k = 0; k < m; k++) { uint8_t *c = obj_id(sim, ids[k]); if (alive(c) && env_hit) { env_hit(ch, c, dm[k], 0); hits++; } }
    g_ntri++; g_ntri_hit += hits;
    if (g_dbg || g_ntri <= 6) LOG("[newbrawl_nov] Thunder Frogs ch %d: triangle %d,%d / %d,%d / %d,%d hits %d (damage %d / %d inside, power 1), tick %d\n",
        I32(ch, 8), X[0], Y[0], X[1], Y[1], X[2], Y[2], hits, TRI_DMG * f->scale_dmg / FROG_DMG, TRI_DMG * TRI_INNER / 100 * f->scale_dmg / FROG_DMG, t);
    /* the frogs hop back: both ammo bars (skill instance 0 +0x18, 1000 a bar; its maximum 0xb7aea4) */
    uint8_t **sk = PTR(ch, 0x458); uint8_t *s0 = sk && I32(ch, 0x464) >= 1 ? sk[0] : NULL;
    if (s0) I32(s0, 0x18) = ((int (*)(void *, void *))B(0xb7aea4))(s0, ch) * 1000;
    memset(f, 0, sizeof *f);
}

/* ------------------------------------------------------------------ Rey */
typedef struct { int id, fill, last; } Mark;
typedef struct { int ch_id, chan_until, chan_start; Mark m[NBE_MAXP]; } Rey;
static Rey g_rey_st[NBE_MAXP];
static Rey *rey_of(uint8_t *ch, int i) { Rey *r = &g_rey_st[i]; if (r->ch_id != I32(ch, 8)) { memset(r, 0, sizeof *r); r->ch_id = I32(ch, 8); } return r; }
static Mark *mark_of(Rey *r, int id, int make) {
    Mark *fr = NULL;
    for (int k = 0; k < NBE_MAXP; k++) { if (r->m[k].id == id) return &r->m[k]; if (!r->m[k].id && !fr) fr = &r->m[k]; }
    return make ? fr : NULL;
}
static int marks(Rey *r) { int n = 0; for (int k = 0; k < NBE_MAXP; k++) n += r->m[k].id != 0; return n; }
static void mark_tick(void *sim, uint8_t *ch, Rey *r, int i, int t) {
    for (int k = 0; k < NBE_MAXP; k++) if (r->m[k].id && t - r->m[k].last > MARK_KEEP) memset(&r->m[k], 0, sizeof r->m[k]);
    int chan = t < r->chan_until; double deg = 0; int aim = !chan && env_aim && env_aim(i, &deg);
    if (!chan && !aim) return;
    int a = (int)deg, X = I32(ch, 0x38), Y = I32(ch, 0x3c), n, R = chan ? ULTI_R : REY_RANGE;
    void **v = objvec(sim, &n);
    for (int j = 0; v && j < n; j++) {
        uint8_t *c = v[j]; if (!brawler(c) || I32(c, 0x84) == I32(ch, 0x84)) continue;
        if (d2(X, Y, I32(c, 0x38), I32(c, 0x3c)) > (long)R * R) continue;
        if (!chan && adiff(angle_to(I32(c, 0x38) - X, I32(c, 0x3c) - Y), ((a % 360) + 360) % 360) > MARK_CONE) continue;
        if (!sight(ch, c)) continue;
        Mark *m = mark_of(r, I32(c, 8), chan || marks(r) < MARK_MAX); if (!m) continue;
        if (!m->id) { m->id = I32(c, 8); m->fill = 0; g_nmark++; }
        int f0 = m->fill;
        if (m->last != t) { m->fill += m->fill < MARK_BUILD; m->last = t; }
        if (g_dbg && m->fill != f0 && (m->fill == 1 || m->fill == MARK_BUILD)) LOG("[newbrawl_nov] Rey ch %d: mark on ch %d %d / %d%s, tick %d\n", I32(ch, 8), m->id, m->fill, MARK_BUILD, chan ? " (super)" : "", t);
    }
}
static int rey_scaled(Rey *r, int victim, int dmg) {
    Mark *m = mark_of(r, victim, 0); int fill = m ? m->fill : 0;
    return (int)((long)dmg * (REY_DMG * MARK_BUILD + (REY_MARKED - REY_DMG) * fill) / (REY_DMG * MARK_BUILD));
}
static void channel_fire(void *sim, uint8_t *ch, Rey *r, int t) {
    int X = I32(ch, 0x38), Y = I32(ch, 0x3c), n, shots = 0, tg[NBE_MAXP], m = 0; void **v = objvec(sim, &n);
    r->chan_until = 0;
    if (superfix_status_shield) superfix_status_shield(ch, 0, 0);
    for (int j = 0; v && j < n && m < NBE_MAXP; j++) {
        uint8_t *c = v[j]; if (!brawler(c) || I32(c, 0x84) == I32(ch, 0x84)) continue;
        if (d2(X, Y, I32(c, 0x38), I32(c, 0x3c)) > (long)ULTI_R * ULTI_R || !sight(ch, c)) continue;
        tg[m++] = I32(c, 8);
    }
    typedef uint64_t (*spawn16_t)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t,
                                  uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t);
    for (int k = 0; k < m && g_rey_ulti; k++) {
        uint8_t *c = obj_id(sim, tg[k]); if (!c) continue;
        uint8_t *q = (uint8_t *)((spawn16_t)B(0xb78190))((uint64_t)(uint32_t)X, (uint64_t)(uint32_t)Y, (uint64_t)ch, (uint64_t)ch, (uint64_t)g_rey_ulti,
            (uint64_t)(uint32_t)I32(c, 0x38), (uint64_t)(uint32_t)I32(c, 0x3c), REY_DMG, REY_DMG, 0, 0, 0, (uint64_t)sim, 0, 2, 0);   /* kind 2: a super's (+0x418) */
        if (q) shots++;
    }
    g_nchan_shot += shots;
    if (g_dbg || g_nchan <= 6) LOG("[newbrawl_nov] Rey ch %d: super fires %d shots after %d ticks, tick %d\n", I32(ch, 8), shots, t - r->chan_start, t);
}
/* env.c fire_input_now asks first: Rey's super input with a full super starts the channel (the input is taken here, libg's
 * TrackerUlti has nothing to do), again while it lasts fires at once, and his attacks wait for its end. -> 1: taken */
int newbrawl_nov_fire(int pidx, uint8_t *ch, int super) {
    if (!on() || !is_(ch, g_rey) || pidx < 0 || pidx >= NBE_MAXP) return 0;
    Rey *r = rey_of(ch, pidx); int t = now(ch);
    if (t < r->chan_until) {
        if (super) channel_fire(sim_of(ch), ch, r, t);   /* TrackerUltiRecast */
        return 1;
    }
    if (!super) return 0;
    uint8_t *pl = env_player_ptr ? env_player_ptr(pidx) : NULL;
    if (!pl || I32(pl, 0x58) <= 0 || I32(pl, 0x54) < I32(pl, 0x58)) return 1;   /* not charged: nothing (as libg) */
    I32(pl, 0x54) = 0; r->chan_start = t; r->chan_until = t + CHANNEL; g_nchan++;
    if (superfix_status_shield) superfix_status_shield(ch, CHANNEL_SHIELD, CHANNEL);
    if (g_dbg || g_nchan <= 6) LOG("[newbrawl_nov] Rey ch %d: super channel until tick %d (shield %d %%)\n", I32(ch, 8), r->chan_until, CHANNEL_SHIELD);
    return 1;
}

/* ------------------------------------------------------------------ Ruby */
typedef struct { int victim, tick, card, owner; } Sweet;
#define SW_MAX 32
static Sweet g_sw[SW_MAX];
typedef struct { int owner_ch, team, x, y, start, until, next_burst; uint32_t rng; } Zone;
#define ZONE_MAX 8
static Zone g_zone[ZONE_MAX];
typedef struct { int ch, zone, next; } InZone;   /* an enemy in a zone: its next percent hit */
#define IZ_MAX 64
static InZone g_iz[IZ_MAX];
typedef struct { int id, until; } Ground;
#define GR_MAX 64
static Ground g_gr[GR_MAX];
static void ground(int id, int until) {
    int fr = -1;
    for (int k = 0; k < GR_MAX; k++) { if (g_gr[k].id == id) { if (until > g_gr[k].until) g_gr[k].until = until; return; } if (fr < 0 && g_gr[k].until <= until - GROUND_KEEP - 1) fr = k; }
    if (fr >= 0) g_gr[fr] = (Ground){id, until};
}
/* env.c's dash / charge starts ask: 1 = this brawler is grounded (CardDealerSuperZoneStatus Grounded) */
int newbrawl_nov_grounded(uint8_t *ch) {
    if (!on() || !ch) return 0;
    int t = now(ch);
    for (int k = 0; k < GR_MAX; k++) if (g_gr[k].id == I32(ch, 8) && t < g_gr[k].until) { g_nground++; return 1; }
    return 0;
}
static int pct_hp(uint8_t *c) { return (int)((long)I32(c, 0x3c8) * ZONE_PCT / 100); }
static void zone_tick(void *sim, Zone *z, int zi, int t) {
    uint8_t *ow = obj_id(sim, z->owner_ch); int n; void **v = objvec(sim, &n);
    int ids[64], m = 0;
    for (int j = 0; v && j < n && m < 64; j++) {
        uint8_t *c = v[j]; if (!alive(c) || I32(c, 0x84) == z->team) continue;
        if (d2(z->x, z->y, I32(c, 0x38), I32(c, 0x3c)) > (long)ZONE_R * ZONE_R) continue;
        ground(I32(c, 8), t + GROUND_KEEP); ids[m++] = I32(c, 8);
    }
    for (int k = 0; k < m; k++) {
        InZone *iz = NULL, *fr = NULL;
        for (int q = 0; q < IZ_MAX; q++) { if (g_iz[q].ch == ids[k] && g_iz[q].zone == zi + 1) { iz = &g_iz[q]; break; } if (!fr && !g_iz[q].ch) fr = &g_iz[q]; }
        if (!iz && fr) { iz = fr; *iz = (InZone){ids[k], zi + 1, t}; }
        if (!iz || t < iz->next) continue;
        iz->next = t + ZONE_RATE;
        uint8_t *c = obj_id(sim, ids[k]);
        if (alive(ow) && alive(c) && env_hit) { env_hit(ow, c, pct_hp(c), 2); g_nzone_hit++;
            if (g_dbg || g_nzone_hit <= 6) LOG("[newbrawl_nov] Ruby zone hits ch %d for %d (%d %% of %d), tick %d\n", ids[k], pct_hp(c), ZONE_PCT, I32(c, 0x3c8), t); }
    }
    for (int q = 0; q < IZ_MAX; q++) if (g_iz[q].zone == zi + 1) {   /* the ones that left: a new entry hits at once */
        int in = 0; for (int k = 0; k < m; k++) in |= ids[k] == g_iz[q].ch;
        if (!in && t >= g_iz[q].next) memset(&g_iz[q], 0, sizeof g_iz[q]);
    }
    if (t >= z->next_burst && alive(ow) && g_burst) {
        z->next_burst = t + BURST_RATE; z->rng = z->rng * 1103515245u + 12345u;
        int turn = (int)((z->rng >> 8) % (BURST_TURN + 1)), shots = 0;
        typedef uint64_t (*spawn16_t)(uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t,
                                      uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t);
        for (int b = 0; b < BURST_N; b++) {   /* from the ring (BulletExplosionBulletOffset 800) along a chord to the ring point
                                                 * BURST_CHORD degrees on, BURST_DIST long: a five-pointed star through the zone */
            int a = turn + 360 * b / BURST_N, a2 = a + BURST_CHORD, sx = z->x + ((sin1024(a + 90) * BURST_OFF) >> 10), sy = z->y + ((sin1024(a) * BURST_OFF) >> 10);
            int h = angle_to(z->x + ((sin1024(a2 + 90) * BURST_OFF) >> 10) - sx, z->y + ((sin1024(a2) * BURST_OFF) >> 10) - sy);
            uint8_t *q = (uint8_t *)((spawn16_t)B(0xb78190))((uint64_t)(uint32_t)sx, (uint64_t)(uint32_t)sy, (uint64_t)ow, (uint64_t)ow, (uint64_t)g_burst,
                (uint64_t)(uint32_t)(sx + ((sin1024(h + 90) * BURST_DIST) >> 10)), (uint64_t)(uint32_t)(sy + ((sin1024(h) * BURST_DIST) >> 10)),
                1, 1, 0, 0, 0, (uint64_t)sim, 0, 2, 0);   /* kind 2, a super's; damage 1: newbrawl_nov_damage makes it 15 % of the max HP */
            shots += q != NULL;
        }
        g_nburst++;
        if (g_dbg || g_nburst <= 4) LOG("[newbrawl_nov] Ruby zone at %d,%d: %d cards turned %d, tick %d\n", z->x, z->y, shots, turn, t);
    }
}

/* ------------------------------------------------------------------ the tick */
typedef struct { int id, x, y, h, moving; } Mv;   /* last tick's spot and heading (synergy) */
static Mv g_mv[NBE_MAXP];
typedef struct { int pr, who; } Healed;   /* a partner heal given: projectile id, healed character id */
#define HL_MAX 64
static Healed g_hl[HL_MAX]; static int g_nhl;
static void partner(void *sim, int t) {
    int n; void **v = objvec(sim, &n); uint8_t *rey[NBE_MAXP], *ruby[NBE_MAXP]; int nr = 0, nu = 0;
    for (int j = 0; v && j < n; j++) { uint8_t *c = v[j]; if (!alive(c)) continue;
        if (is_(c, g_rey) && nr < NBE_MAXP) rey[nr++] = c; else if (is_(c, g_ruby) && nu < NBE_MAXP) ruby[nu++] = c; }
    if (!nr || !nu) return;
    for (int j = 0; v && j < n; j++) {   /* heals: his shot through her, her card through him */
        uint8_t *q = v[j]; if (!q || VTOF(q) != VT_PROJ || I32(q, 0x90)) continue;
        int rs = proj_is(q, g_rey_shot), rc = card_of(q) >= 0; if (!rs && !rc) continue;
        uint8_t *own = PTR(q, 0xe0), **to = rs ? ruby : rey; int nt = rs ? nu : nr;
        for (int k = 0; k < nt; k++) {
            uint8_t *c = to[k]; if (!own || I32(c, 0x84) != I32(own, 0x84) || c == own) continue;
            long rr = CHAR_R + 120; if (d2(I32(q, 0x38), I32(q, 0x3c), I32(c, 0x38), I32(c, 0x3c)) > rr * rr) continue;
            int done = 0; for (int h = 0; h < HL_MAX; h++) done |= g_hl[h].pr == I32(q, 8) && g_hl[h].who == I32(c, 8);
            if (done) continue;
            g_hl[g_nhl++ % HL_MAX] = (Healed){I32(q, 8), I32(c, 8)};
            int hp0 = I32(c, 0x3c4); if (env_heal) env_heal(c, I32(own, 0x80), rs ? REY_HEAL : RUBY_HEAL); g_nheal++;
            if (g_dbg || g_nheal <= 6) LOG("[newbrawl_nov] %s's shot heals %s ch %d: %d -> %d, tick %d\n", rs ? "Rey" : "Ruby", rs ? "Ruby" : "Rey", I32(c, 8), hp0, I32(c, 0x3c4), t);
        }
    }
    for (int a = 0; a < nr && g_syn; a++) for (int b = 0; b < nu; b++) {   /* the speed boost: both moving the same way */
        uint8_t *x = rey[a], *y = ruby[b]; if (I32(x, 0x84) != I32(y, 0x84)) continue;
        int i = pid_of(x), k = pid_of(y); if (i < 0 || k < 0) continue;
        if (!g_mv[i].moving || !g_mv[k].moving || adiff(g_mv[i].h, g_mv[k].h) > SYN_MARGIN) continue;
        for (int s = 0; s < 2; s++) { uint8_t *c = s ? y : x;
            ((void (*)(void *, void *, int, int, void *, void *, int, int, int, int, int))B(0xb35dd0))(c, g_syn, I32(c, 0x80), I32(c, 0x84), c, c, 0, 0, -1, -1, 0); }
        g_nsyn++;
    }
}
static void move_rec(void *sim) {
    int np = 0; void **v = objvec(sim, &np);
    for (int j = 0; v && j < np; j++) { uint8_t *c = v[j]; if (!alive(c) || !(is_(c, g_rey) || is_(c, g_ruby))) continue;
        int i = pid_of(c); if (i < 0) continue;
        Mv *m = &g_mv[i]; int x = I32(c, 0x38), y = I32(c, 0x3c);
        if (m->id == I32(c, 8)) { m->moving = d2(m->x, m->y, x, y) >= 25 * 25; if (m->moving) m->h = angle_to(x - m->x, y - m->y); }
        else m->moving = 0;
        m->id = I32(c, 8); m->x = x; m->y = y; }
}
static void sim_tick(void *sim, int t) {
    /* flights that ended: a frog down, Ruby's zone */
    for (int k = 0; k < FL_MAX; k++) {
        Flight *f = &g_fl[k]; if (!f->id) continue;
        uint8_t *p = obj_id(sim, f->id);
        if (p && VTOF(p) == VT_PROJ && !I32(p, 0x90)) continue;   /* still flying */
        uint8_t *ow = obj_id(sim, f->owner_ch);
        if (f->kind < 2 && alive(ow)) {
            int i = pid_of(ow);
            if (i >= 0 && g_fr[i].n < 2) { Frogs *fr = &g_fr[i]; fr->x[fr->n] = f->tx; fr->y[fr->n] = f->ty; fr->n++;
                fr->scale_dmg = FROG_DMG;   /* power 1: env_hit scales as every main attack */
                if (fr->n == 2) fr->due = t + FROG_DELAY;
                if (g_dbg || g_nfrog <= 4) LOG("[newbrawl_nov] Thunder Frogs ch %d: frog down at %d,%d (%d down), tick %d\n", f->owner_ch, f->tx, f->ty, fr->n, t); }
        } else if (f->kind == 2 && alive(ow)) {
            int z = 0; while (z < ZONE_MAX && g_zone[z].until > t) z++;
            if (z < ZONE_MAX) { g_zone[z] = (Zone){f->owner_ch, I32(ow, 0x84), f->tx, f->ty, t, t + ZONE_TICKS, t + BURST_RATE, 0x9e3779b9u ^ (uint32_t)(f->id * 7919 + t)};
                for (int q = 0; q < IZ_MAX; q++) if (g_iz[q].zone == z + 1) memset(&g_iz[q], 0, sizeof g_iz[q]);
                g_nzone++;
                if (g_dbg || g_nzone <= 4) LOG("[newbrawl_nov] Ruby ch %d: zone at %d,%d until tick %d\n", f->owner_ch, f->tx, f->ty, t + ZONE_TICKS); }
        }
        memset(f, 0, sizeof *f);
    }
    for (int z = 0; z < ZONE_MAX; z++) if (g_zone[z].until > t) zone_tick(sim, &g_zone[z], z, t);
    if (g_rey && g_ruby) { partner(sim, t); move_rec(sim); }
}
/* superfix_status.c's character update hook (with newbrawl_tick): once per tick the flights, zones and partners; per
 * brawler Thunder Frogs' triangle and Rey's marks and channel */
void newbrawl_nov_tick(uint8_t *ch) {
    if (!g_on || !mode()) return;
    if (!g_init) init();
    if (g_init < 0 || !ch || VTOF(ch) != VT_CHAR) return;
    void *sim = sim_of(ch); int t = now(ch);
    if (t != g_last_tick) { g_last_tick = t; sim_tick(sim, t); }
    if (I32(ch, 0x3c4) <= 0) return;
    int i;
    if (is_(ch, g_frogs) && (i = pid_of(ch)) >= 0) {
        Frogs *f = &g_fr[i];
        if (f->due && t >= f->due) triangle(sim, ch, f, t);
    } else if (is_(ch, g_rey) && (i = pid_of(ch)) >= 0) {
        Rey *r = rey_of(ch, i);
        mark_tick(sim, ch, r, i, t);
        if (r->chan_until && t >= r->chan_until) channel_fire(sim, ch, r, t);
    }
}
/* env.c my_root, before libg's root: the damage of a hit, scaled -> new damage */
int newbrawl_nov_damage(uint8_t *attacker, uint8_t *victim, void *src, int dmg) {
    if (!on() || dmg <= 0 || !victim || !src || VTOF(src) != VT_PROJ || !attacker || VTOF(attacker) != VT_CHAR) return dmg;
    if (proj_is(src, g_burst) && VTOF(victim) == VT_CHAR) { g_nburst_hit++; return pct_hp(victim); }   /* CardDealerUltiDotDebuff */
    if ((proj_is(src, g_rey_shot) || proj_is(src, g_rey_ulti)) && is_(attacker, g_rey)) {
        int i = pid_of(attacker); if (i < 0) return dmg;
        int nd = rey_scaled(rey_of(attacker, i), I32(victim, 8), dmg);
        if (g_dbg) LOG("[newbrawl_nov] Rey hit on ch %d: %d -> %d by its mark\n", I32(victim, 8), dmg, nd);
        return nd;
    }
    Card *cr = card_of(src) >= 0 ? card_rec(src) : NULL; int c = cr ? cr->side : -9;   /* which card of the pair */
    if (cr && is_(attacker, g_ruby)) {
        int t = now(victim), k, fr = -1;
        for (k = 0; k < SW_MAX; k++) {
            Sweet *s = &g_sw[k];
            if (s->victim == I32(victim, 8) && s->owner == I32(attacker, 8) && t - s->tick <= SWEET_TICKS && s->card != c) {
                memset(s, 0, sizeof *s); g_nsweet++;
                if (g_dbg || g_nsweet <= 4) LOG("[newbrawl_nov] Ruby: both cards on ch %d, +%d, tick %d\n", I32(victim, 8), (int)((long)dmg * SWEET_EXTRA / CARD_DMG), t);
                return dmg + (int)((long)dmg * SWEET_EXTRA / CARD_DMG);
            }
            if (fr < 0 && (!s->victim || t - s->tick > SWEET_TICKS)) fr = k;
        }
        if (fr >= 0) g_sw[fr] = (Sweet){I32(victim, 8), t, c, I32(attacker, 8)};
    }
    return dmg;
}
/* env.c env_on_build: a new battle */
void newbrawl_nov_clear(void) {
    memset(g_fl, 0, sizeof g_fl); memset(g_cd, 0, sizeof g_cd); memset(g_fr, 0, sizeof g_fr); memset(g_rey_st, 0, sizeof g_rey_st);
    memset(g_sw, 0, sizeof g_sw); memset(g_zone, 0, sizeof g_zone); memset(g_iz, 0, sizeof g_iz); memset(g_gr, 0, sizeof g_gr);
    memset(g_mv, 0, sizeof g_mv); memset(g_hl, 0, sizeof g_hl); g_last_tick = -1;
}
void newbrawl_nov_install(void) {
    const char *e = getenv("NB_NEWBRAWL"); g_on = !e || atoi(e); e = getenv("NB_NEWBRAWL_DBG"); g_dbg = e && atoi(e);
    if (!g_on) { LOG("[newbrawl_nov] Thunder Frogs / Rey / Ruby code off (NB_NEWBRAWL=0)\n"); return; }
    LOG("[newbrawl_nov] Thunder Frogs / Rey / Ruby hooks installed (active once their rows are loaded)\n");
}
void newbrawl_nov_status(void) {
    if (g_init <= 0) return;
    LOG("[newbrawl_nov] frogs %ld, triangles %ld (hits %ld); Rey marks %ld, channels %ld (shots %ld); Ruby cards %ld, both-card hits %ld, "
        "zones %ld (hits %ld), bursts %ld (hits %ld), grounded refusals %ld; partner heals %ld, synergy ticks %ld\n",
        g_nfrog, g_ntri, g_ntri_hit, g_nmark, g_nchan, g_nchan_shot, g_ncard, g_nsweet, g_nzone, g_nzone_hit, g_nburst, g_nburst_hit,
        g_nground, g_nheal, g_nsyn);
}
