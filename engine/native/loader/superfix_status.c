/* superfix_status.c (bsrl-sim issue #6, see superfix.c): status effects. The shipped client libg compiles the character's
 * status-effect manager (char +0x890) out: add 0xba3230(cont, ch, data, w3 source player, w4 team, x5 source object,
 * x6 source character, w7 kind, ...) is `mov x0, xzr; ret` (40 callers: the skill's ActivationSelfStatusEffects 0xb8061c via
 * 0xb807ac, the wrapper 0xb35dd0(ch, data, ...) = 0xba3230(ch+0x890, ch, data, ...), the area enemy status 0xb2a71c, the
 * MountUp tick 0xba0048, ...), the removes 0xba3260(cont, data, -2) / 0xba3264(cont, data, source) are bare `ret`, and
 * nothing writes the aggregates the character code reads. So no status effect ever existed in a battle here.
 *
 * Store: a host-side list of instances (character, data, source, start / end tick, next trigger). The add still returns
 * NULL, the stub's own result (every caller tests it and then skips its own bookkeeping on the instance, e.g. 0xb807b0),
 * so libg's instance list (char +0x918) stays empty and nothing libg-side points at our records.
 * Per character and tick (enter hook on the character update 0xb3941c = VT_CHAR slot +0x28, before libg's own update):
 *   expiry (DurationTicks +0x98, until = add tick + duration; a non-Stacking re-add (+0xac) refreshes the end tick),
 *   Damage +0xb8 / Healing +0xf0 every TriggerRate +0xa0 ticks (TriggerOnFirstTick +0xab: also at the add; TriggerRate 0:
 *   once) through the damage root 0xb422d0 (env.c's hook on it applies the env's damage model and events, as for its own
 *   calls) and the heal 0xb41554(ch, source player, amount x P11_SCALE, 1, NULL, 0, 0, 0, 0, 0) (the argument pattern of
 *   0xb43ae8; Healing is a power-1 number, issue #22),
 *   then the aggregates: char +0x954 = max ShieldPercent +0xf4 (the damage root 0xb422d0 reads it at 0xb428fc:
 *   pct = max(skill shield, +0x954), damage * (100 - pct) / 100), char +0x97c = max Invisibility +0x12c (0 none ..
 *   3 full; libg's reader 0xb3931c and the char update). Pulsating effects (+0xb0 on / +0xb4 off ticks) count only in
 *   their on phases. Nothing else in this libg writes those two words.
 *   The modifiers no client code reads are read from the store by other host code (issue #19): superfix_status_speed
 *   (SpeedBoostPercent +0xf8 / Absolute +0xfc, SpeedReducePercent +0x100 / Absolute +0x104) for env.c's mover hook,
 *   superfix_status_mods (DamageBoostPercent +0x108, DamageReducePercent +0x118, DamageReceivedBoost +0x11c / +0x120) for
 *   env.c's damage root, and the crowd-control bytes, written here each tick: char +0x984 LosePlayerControl +0x131,
 *   +0x987 Stasis +0x137, +0x988 Silence +0x138, +0x989 FullStun +0x139, +0x982 CcImmunity +0x12a (immunity clears the
 *   others and the stun counter +0xe1c). libg's own "can't act" 0xb38b54 (mover and fire abort) reads +0x984, +0x987 and
 *   +0xe1c; the silence getter 0xb38dec reads +0x988. Stuns from projectiles, areas and Bo's trap: superfix_cc.c.
 *   Stacking statuses sum once per source (DragonRiderUltiSpeed is re-added every tick), others take the max.
 *   Issue #19 leftovers: DecreaseReloadTimePercent +0x124 through libg's compiled-out reload query 0xb38e04 (my_reload_pct; plus
 *   the ReloadSpeed gear's percent, gear.c, issue #51),
 *   LifeSteal +0x10c / SourceLifeSteal +0x110 through the damage root's compiled-out lifesteal query 0xba3258
 *   (my_lifesteal_pct), Taunt +0x132 / Fear +0x133 for env.c (superfix_status_taunt), and the area types the area apply
 *   drops (area_extra: SmokeScreen, DamageBoost, Heal, HealRegen, Cleanse, super charge areas; issue #19 final: ChargeSuper,
 *   GiveUlti, EnragerOverchargeSuper, SwitchSkill, BulletSpin, HotAndOverheals).
 * DamagePercentRedirectToSource +0x190 (Wendy's dome, issue #113): env.c's damage root (superfix_status_redirect).
 * DamageBoostTargetCurrentHealthPercent +0x114 (Alli's super): env.c's damage root (superfix_status_hp_boost), CancelOnChargeEnd
 *   +0xa6 at the charge end (my_charge_end; env.c's gadget charge end, superfix_status_charge_end).
 * Not modelled: boolean attributes other than Fear (Kaze's HasStormVision),
 *   the other CancelOn* conditions. Those statuses are stored (so their duration and target are right) but change nothing.
 *   0xba3274 (called at stop / charge end / respawn) and the other manager stubs are left alone.
 *
 * StatusEffect areas (AreaEffectData +0x118 == 36: Max, Jae-Yong, Najia's jars, Kaze's storm, slows ...): the area apply
 * 0xb29494 returns before its status code for type 36 (its type gate) and libg reads StatusEffectSelf +0x88 / Ally +0x90
 * nowhere. From the area tick (superfix.c's enter hook on 0xb28c0c calls superfix_status_area): at the area's first tick
 * (or after StatusEffectTickInterval +0xa0 ticks with DelayFirstTick +0x17c) and then every TickInterval ticks (0: once),
 * every live character within 0xb2b298(data, ch) (libg's own range: radius + the character's radius - 50) of the area gets
 * Self (the area's owner +0x108), Ally (same team, 0xb6a820) or Enemy +0x98 through 0xb35dd0 with the arguments of the
 * area enemy call 0xb2a71c (source player 0xb6a754(area), team 0xb6a820(area), area, owner, kind +0xf8, 0, -1, -1, 0).
 * AffectOnlyHeroes +0x1b4 keeps brawlers only (0xb34de4); IgnoreCharacters +0x1b6 areas (projectile slows) are skipped.
 * MountUp (Draco): the component's tick 0xba0048 is never called in this libg; it is run from the character tick (below).
 * Brawler_Rock (Bolt: his speed ramp, ram, vent and the super's speed boost and trail; its component tick 0xb99070 is a bare
 *   `ret`): re-implemented from the character tick (rock_tick, below).
 * Brawler_PowerLeveler (Surge's stage ladder: speed, range, splits; its component tick 0xb98aa8 is a bare `ret`): re-implemented
 *   from the character tick and the charge start (surge_tick, superfix_surge_*, below).
 * Ash's Rage meter (its fill and its damage and speed are server code): re-implemented at env.c's damage root and in
 *   superfix_status_speed (superfix_rage_*, below).
 * Pearl's Heat (libg fills her bar and reads it for her damage; nothing spends it): her cookies spend it at the projectile
 *   spawn, her super scales by it and empties it (superfix_heat_*, below).
 * NB_SUPERFIX=0 turns this off with the rest, NB_SUPERFIX_STATUS=0 this part alone; NB_SUPERFIX_DBG=1 logs adds, area hits, triggers and brawler HP drops. */
#include "nbhost.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>
extern Module *g_libg;
extern int g_superfix, g_superfix_dbg;
void *hook_replace(Module *m, uint64_t off, void *repl);
void hook_enter(Module *m, uint64_t off, void (*fn)(uint64_t *ctx));
void hook_bl(Module *m, uint64_t off, void *fn);
#define B(off) ((uint8_t *)g_libg->base + (off))
#define I32(p, o) (*(int32_t *)((uint8_t *)(p) + (o)))
#define U8(p, o) (*(uint8_t *)((uint8_t *)(p) + (o)))
#define PTR(p, o) (*(void **)((uint8_t *)(p) + (o)))
static int mode(void) { return I32(g_libg->base, 0x12eefb4) == 3; }   /* battle running (spawnfix.c mode()) */
typedef void *(*getp_t)(void *);
typedef int (*geti_t)(void *);

/* StatusEffectData fields (loader 0xba3814) */
enum { SE_DUR = 0x98, SE_RATE = 0xa0, SE_SRCDEATH = 0xa8, SE_FIRST = 0xab, SE_STACK = 0xac, SE_REFRESH = 0xad,
       SE_PON = 0xb0, SE_POFF = 0xb4, SE_DMG = 0xb8, SE_HEAL = 0xf0, SE_SHIELD = 0xf4, SE_INVIS = 0x12c,
       /* issue #19 (loader 0xba3814, from the column-name strings): ints */
       SE_SPD_BP = 0xf8, SE_SPD_BA = 0xfc, SE_SPD_RP = 0x100, SE_SPD_RA = 0x104, SE_DMG_BP = 0x108, SE_DMG_RP = 0x118,
       SE_RECV_BP = 0x11c, SE_RECV_BA = 0x120,
       /* issue #19 leftovers (stores at 0xba4198 / 0xba41c4 / 0xba42a0 / 0xba4478; Fear is a BooleanAttributes word, 0xba4bc8) */
       SE_LIFESTEAL = 0x10c, SE_SRC_LIFESTEAL = 0x110, SE_RELOAD = 0x124, SE_CHARGE = 0xc4 /* UltiChargeBoostPercent (#46) */,
       /* DamageBoostTargetCurrentHealthPercent (store 0xba41f0), CancelOnChargeEnd (byte, store 0xba3ac0) */
       SE_HPBOOST = 0x114, SE_CANCEL_CHARGE_END = 0xa6,
       /* bytes */
       SE_CCIMM = 0x12a, SE_LOSECTL = 0x131, SE_TAUNT = 0x132, SE_FEAR = 0x133, SE_STASIS = 0x137, SE_SILENCE = 0x138,
       SE_FULLSTUN = 0x139,
       SE_LEVITATE = 0x157 /* Levitation (BooleanAttributes, store 0xba4ce0; issue #64) */,
       SE_REDIRECT = 0x190 /* DamagePercentRedirectToSource (store 0xba470c; issue #113) */ };
/* character aggregates (manager +0xc4 / +0xec); issue #19: the bytes libg's own checks read. 0xb38b54 ("cannot act": the
 * mover 0xb4790c and the fire code 0xb48bf4 / 0xb48c9c return early on it) = LosePlayerControl +0x984 || Stasis +0x987 ||
 * stun ticks +0xe1c > 0 (the character update counts +0xe1c down at 0xb39a5c); the silence getter 0xb38dec (+0x988) blocks
 * the super at 0xb48bf8; FullStun +0x989 is read at 0xb3b5b8; CcImmunity +0x982. Nothing in the client writes them. The
 * int aggregates +0x958..+0x978 (speed, damage) have no reader that matters here (the mover never reads speed from them),
 * so speed and damage are applied by env.c from superfix_status_mods() instead and those ints are left alone. */
enum { CH_SHIELD = 0x954, CH_INVIS = 0x97c, CH_CCIMM = 0x982, CH_LOSECTL = 0x984, CH_TAUNT = 0x985, CH_FEAR = 0x986,
       CH_STASIS = 0x987, CH_SILENCE = 0x988, CH_FULLSTUN = 0x989, CH_STUN_TICKS = 0xe1c,
       CH_LEVITATE = 0x9b0 };
/* issue #64: char +0x9b0 is libg's "levitating" byte, read next to the leap / flight bytes +0x490 / +0x491: the hit test 0xb5033c
 * (not hit unless the source has HitLevitating, AreaEffectData +0x204), the knockback 0xb49834 (skipped, b49884), the obstacle
 * tests 0xb511c8 / 0xb51240 and the damage code (0xb41e00, 0xb3bfa4). Nothing in the client writes it (server code). It is
 * set here while the character has a Levitation status that an area gave (Starr Nova's MagicalGirlLevitation from her
 * gadget's MagicalGirlFlyArea: "allowing teammates to float inside of the area"). Janet's own JetpackGirlLevitation (her
 * skill's self status) is left out: her flight is superfix_moves.c's FlyJump. Not in the observation (obs_v5 has no
 * levitation bit; an enemy sees only the device): adding one is an OBS_VERSION change. */
/* taunt / fear (+0x985 / +0x986, the client aggregator 0xba7060's bytes): nothing in libg reads them (no AI or mover code);
 * written for the record, the effect is env.c's (superfix_status_taunt) */
#define VT_CHAR 0x1209020

typedef struct {   /* lev: a Levitation status an area added (lev_from_area, decided at the add: src_obj is only compared
                   * afterwards, the area may be gone while its status lives) */
    uint8_t *ch; int ch_id; void *data, *src_obj, *src_ch; int src_id, src_player, start, until, next, lev;
} St;
static long g_nlev;          /* issue #64: levitation starts (CH_LEVITATE) */
#define ST_MAX 512            /* 10 brawlers + summons x a few effects; Draco re-adds a 2-tick status every tick */
static St g_st[ST_MAX]; static int g_nst;
static long g_ntrail, g_nmech;
static long g_nstun, g_nmount, g_nadd, g_nrefresh, g_nfull, g_nexpire, g_nremove, g_ndmg, g_nheal, g_narea_hits, g_narea_apply;

static int now_tick(void *obj) { uint8_t *sim = ((getp_t)B(0xb6a378))(obj); return sim ? I32(sim, 0x10) : -1; }
static int data_id(void *d) { return d ? I32(d, 0x20) : -1; }            /* LogicData global id (table * 1e6 + row) */
static int is_char(void *o) { return o && (int)((uint8_t *)PTR(o, 0) - g_libg->base) == VT_CHAR; }
static void **objects(uint8_t *ch, int *n) {                            /* the object manager's list (spawnfix.c) */
    uint8_t *mgr = ch ? PTR(ch, 0x20) : NULL; *n = 0;
    if (!mgr) return NULL;
    int c = I32(mgr, 0x34); if (c < 0 || c > 4096) return NULL;
    *n = c; return PTR(mgr, 0x28);
}
static uint8_t *by_id(uint8_t *any, int id) {
    int n; void **v = objects(any, &n);
    for (int i = 0; v && i < n; i++) if (v[i] && I32(v[i], 8) == id) return v[i];
    return NULL;
}

/* issue #19 leftovers: what a character standing in an area gets while it stands there (SmokeScreen: invisibility level,
 * DamageBoost: damage percent; issue #19 final: Edgar's reload and super charge percents, Angelo's weapon switch), marked by superfix_status_area at the area's tick and read at the character's next update /
 * damage: a mark lasts until the tick after it was made */
enum { ZN_SMOKE = 1, ZN_DMG = 2, ZN_RELOAD = 3, ZN_CHARGE = 4, ZN_SWITCH = 5,   /* 3-5: issue #19 final (area_extra) */
       ZN_SHIELD = 6,     /* issue #55: a gadget's own ShieldPercent for ShieldTicks (superfix_status_shield) */
       ZN_TOTEM = 7 };    /* issue #64: Bo's totem's charge percent (ExtraSuperCharge), added to ZN_CHARGE's */
typedef struct { uint8_t *ch; int ch_id, kind, val, until; } Zone;
#define ZN_MAX 64
static Zone g_zn[ZN_MAX]; static int g_nzn; static long g_nzone;
static void zone_hold(uint8_t *ch, int kind, int val, int t, int until) {   /* val from t to until (inclusive) */
    int k, id = I32(ch, 8);
    for (k = 0; k < g_nzn && !(g_zn[k].ch == ch && g_zn[k].ch_id == id && g_zn[k].kind == kind); k++) {}
    if (k == g_nzn) {
        for (int i = g_nzn - 1; i >= 0; i--) if (g_zn[i].until < t) g_zn[i] = g_zn[--g_nzn];
        if (g_nzn >= ZN_MAX) return;
        k = g_nzn++; g_zn[k] = (Zone){ch, id, kind, 0, 0};
    }
    if (g_zn[k].until < t) g_zn[k].val = 0;
    if (val > g_zn[k].val) g_zn[k].val = val;
    if (until > g_zn[k].until) g_zn[k].until = until;
    g_nzone++;
}
static void zone_mark(uint8_t *ch, int kind, int val, int t) { zone_hold(ch, kind, val, t, t + 1); }
/* issue #55: a damage shield of pct percent for `ticks` ticks from now (gadget.c: an accessory's ShieldPercent /
 * ShieldTicks, Tick's ClusterBombDude_Explosion), folded into char +0x954 with the status effects' shields */
void superfix_status_shield(uint8_t *ch, int pct, int ticks) {
    int t = ch ? now_tick(ch) : -1;
    if (g_superfix && t >= 0 && pct > 0 && ticks > 0) zone_hold(ch, ZN_SHIELD, pct > 100 ? 100 : pct, t, t + ticks - 1);
}
static int zone_get(uint8_t *ch, int kind, int t) {
    int id = I32(ch, 8), v = 0;
    for (int i = 0; i < g_nzn; i++)
        if (g_zn[i].ch == ch && g_zn[i].ch_id == id && g_zn[i].kind == kind && g_zn[i].until >= t && g_zn[i].val > v) v = g_zn[i].val;
    return v;
}

static void pierce_mark(uint8_t *src, uint8_t *target, void *data);   /* Pierce's marked shots (below) */
/* 0xba3230 */
void env_status_added(uint8_t *ch, void *data, int until) __attribute__((weak));   /* env.c */
static int lev_from_area(void *data, void *src_obj) {   /* issue #64: a Levitation status whose source is an area */
    if (!U8(data, SE_LEVITATE) || !src_obj || *(uint8_t **)src_obj == B(VT_CHAR)) return 0;
    uint8_t *sd = ((getp_t)B(0xb6a384))(src_obj); return sd && I32(sd, 0x20) / 1000000 == 17;
}
static void *my_status_add(void *cont, uint8_t *ch, void *data, int src_player, int team, void *src_obj, uint8_t *src_ch) {
    (void)cont; (void)team;
    if (!g_superfix || !mode() || !ch || !data) return NULL;
    int dur = I32(data, SE_DUR), t = now_tick(ch);
    if (dur <= 0 || t < 0) return NULL;
    int lev = lev_from_area(data, src_obj);
    if (env_status_added) env_status_added(ch, data, t + dur);   /* env.c: hypercharged Bolt's wall pass (RockUltiDamageReduction) */
    if (!U8(data, SE_STACK))
        for (int i = 0; i < g_nst; i++) if (g_st[i].ch == ch && g_st[i].ch_id == I32(ch, 8) && g_st[i].data == data) {
            if (U8(data, SE_REFRESH) || g_st[i].until < t + dur) g_st[i].until = t + dur;   /* refresh: a new full duration */
            g_st[i].lev |= lev;
            /* issue #113: a source that no longer stands hands the status to the new one (Wendy's second generator refreshes
             * the first one's dome status, and superfix_status_redirect reads the source) */
            uint8_t *old = g_st[i].src_id >= 0 ? by_id(ch, g_st[i].src_id) : NULL;
            if (src_ch && src_ch != old && (!old || I32(old, 0x3c4) <= 0)) {
                g_st[i].src_obj = src_obj; g_st[i].src_ch = src_ch; g_st[i].src_id = I32(src_ch, 8); g_st[i].src_player = src_player;
                static int nlog; if (nlog++ < 10) LOG("[superfix] st: %d on ch %d: source ch %d gone, now ch %d\n", data_id(data), I32(ch, 8), old ? I32(old, 8) : -1, g_st[i].src_id);
            }
            g_nrefresh++; pierce_mark(src_ch, ch, data); return NULL;
        }
    if (g_nst >= ST_MAX) { g_nfull++; return NULL; }
    int rate = I32(data, SE_RATE);
    St *s = &g_st[g_nst++];
    *s = (St){ch, I32(ch, 8), data, src_obj, src_ch, src_ch ? I32(src_ch, 8) : -1, src_player, t, t + dur,
              U8(data, SE_FIRST) || rate <= 0 ? t : t + rate, lev};
    g_nadd++;
    if (g_superfix_dbg) LOG("[superfix] st: add %d to ch %d (hp %d) from ch %d player %d: %d ticks, tick %d, shield %d dmg %d heal %d invis %d, live %d\n",
                            data_id(data), I32(ch, 8), I32(ch, 0x3c4), s->src_id, src_player, dur, t, I32(data, SE_SHIELD),
                            I32(data, SE_DMG), I32(data, SE_HEAL), I32(data, SE_INVIS), g_nst);
    pierce_mark(src_ch, ch, data);
    return NULL;
}
/* Pierce (Bulletstorm): his super's marked shots. The Brawler_Bulletstorm component (type 11, built by 0xb8e95c: vtable
 * 0x1209910) registers a listener on its owner's status manager event (char +0x8b0, functor 0x12099b0 -> 0xb8f864) that the
 * server's status add fires; with the add compiled out (above) it never runs, so his mark area marked enemies and nothing
 * shot them (a host run: 0 damage to an enemy 700 u inside the r900 mark). The handler is in the client: 0xb8f864(component,
 * event) with event +8 the marked character, +24 the StatusEffectData, +32 == 2. It fires the component's Projectiles[2]
 * (BulletstormUltiMarkedProjectile; Projectiles[3] BulletstormUltiOverchargedMarkedProjectile, PiercesCharacters, when the
 * status is StatusEffects[1] BulletstormUltiOverchargedMark) at that character through 0xb8f69c (spawn 0xb78190, homing on
 * the target: projectile +0xe8) with Values[4] = 1400 damage; for the hypercharged mark it also queues {target, tick} at
 * component +0x88 (count +0x94). The queue is drained by 0xb8f190 (the tail of the component tick 0xb8ef78, which libg never
 * calls): Values[7] = 12 ticks later it fires Projectiles[3] again with Values[4] x Values[8] / 100 = 1400 x 50 % = 700, the
 * second wave (the card text's "2nd wave deals <VALUE1>% less damage": the data says 50 %). Here: after a mark is stored,
 * the source's type-11 component gets the event (only for its own two mark statuses, component data +0xb8 [0] / [1]), and
 * once per character update its queue is drained through 0xb8f190 alone (the rest of the tick swaps his weapon and ammo,
 * which pierce_ammo below does), after dropping entries whose target left the object list (the queue keeps a raw
 * pointer). The shells his hits drop (the other listener, char +0x280, 0xb8fa54 -> 0xb8f4c4) fall in the sim already. */
static uint8_t *pierce_comp(uint8_t *ch) {
    int nc = I32(ch, 0xa6c); void **c = PTR(ch, 0xa60);
    for (int i = 0; c && i < nc && i < 64; i++)
        if (c[i] && I32(c[i], 0x10) == 11 && PTR(c[i], 8) == ch && PTR(c[i], 0x30) &&
            (*(void ***)c[i])[0x40 / 8] == (void *)B(0xb8ef78)) return c[i];
    return NULL;
}
static long g_npierce_mark, g_npierce_wave2, g_npierce_drop;
static void pierce_mark(uint8_t *src, uint8_t *target, void *data) {
    if (!is_char(src) || I32(src, 0x3c4) <= 0 || !is_char(target)) return;
    uint8_t *comp = pierce_comp(src); if (!comp) return;
    void **marks = PTR(PTR(comp, 0x30), 0xb8);   /* component data StatusEffects: BulletstormUltiMark, ...OverchargedMark */
    if (!marks || (data != marks[0] && data != marks[1])) return;
    uint8_t ev[48] = {0};
    *(void **)(ev + 8) = target; *(void **)(ev + 24) = data; *(int32_t *)(ev + 32) = 2;
    ((void (*)(void *, void *))B(0xb8f864))(comp, ev);
    g_npierce_mark++;
    if (g_superfix_dbg) LOG("[superfix] pierce: mark %d on ch %d -> marked shot (queue %d)\n", data_id(data), I32(target, 8), I32(comp, 0x94));
}
/* bsrl-sim #113: Pierce's clip. The rest of that component tick 0xb8ef78 (with 0xb8f034) is his weapon: a clip of
 * BulletstormWeapon (MaxCharge 3, no RechargeTime) that never reloaded by time, so after his third shot he had no ammo for
 * the rest of the battle (a host run: 0 ammo 200 ticks after the clip ran out), and his last shot was a plain one. libg's
 * tick: a partial charge drops to the whole charges below it; Values[0] = 60 ticks at 0 ammo give a full clip on the
 * component's Skills[0] (mode +0x78 = 0, the empty count +0x7c, the reload tick +0x80); in mode 0 at <= 1000 ammo slot 0
 * becomes Skills[1] BulletstormWeaponLastShot (Damage 1500, AlwaysCriticalHit) with 1000 ammo (mode 1), and back to Skills[0]
 * with the same ammo once a shell takes it over 1000. Its skill change 0xb35c3c is a stub, so the swap here is
 * superfix_cc.c's (superfix_cc_weapon: it waits while the old weapon still runs; this tick asks again until it is done,
 * then sets the ammo and carries the shot's cooldown +0x10 over). Unlike libg, mode 0 at 0 ammo waits for the reload (no
 * free last shot). */
void superfix_cc_weapon(uint8_t *ch, void *want) __attribute__((weak));   /* superfix_cc.c */
static long g_npierce_reload, g_npierce_last, g_npierce_back, g_npierce_shell, g_npierce_auto;
static void pierce_ammo(uint8_t *ch, uint8_t *comp) {
    uint8_t *cd = PTR(comp, 0x30), **sk = PTR(ch, 0x458);
    void **sks = PTR(cd, 0xa8); int32_t *val = PTR(cd, 0x58);   /* component data Skills, Values */
    if (!superfix_cc_weapon || !sks || !sks[0] || !sks[1] || !val || !sk || I32(ch, 0x464) < 1 || !sk[0]) return;
    void *cur = PTR(sk[0], 0), *want = cur;
    if (cur != sks[0] && cur != sks[1]) return;   /* another swap owns slot 0 */
    int mx = ((int (*)(void *, void *))B(0xb7aea4))(sk[0], ch) * 1000, a = I32(sk[0], 0x18), carry = -1, reload = 0;
    if (a > 0 && a < mx && a % 1000) I32(sk[0], 0x18) = a = a / 1000 * 1000;   /* 0xb8f034's loop */
    if (a > 0) I32(comp, 0x7c) = 0;
    else if (I32(comp, 0x7c) < val[0]) I32(comp, 0x7c)++;
    if (a <= 0 && I32(comp, 0x7c) >= val[0]) { want = sks[0]; carry = mx; reload = 1; }
    else if (cur == sks[0] && a > 0 && a <= 1000) { want = sks[1]; carry = a; }
    else if (cur == sks[1] && a > 1000) { want = sks[0]; carry = a; }
    if (carry < 0) return;
    if (want != cur) {
        int cool = I32(sk[0], 0x10);
        superfix_cc_weapon(ch, want); sk = PTR(ch, 0x458);
        if (!sk || !sk[0] || PTR(sk[0], 0) != want) return;   /* the weapon still runs: next tick */
        I32(sk[0], 0x10) = cool;
        if (want == sks[1]) g_npierce_last++; else if (!reload) g_npierce_back++;
    }
    I32(sk[0], 0x18) = carry; I32(comp, 0x78) = want == sks[1];
    if (reload) { I32(comp, 0x7c) = 0; I32(comp, 0x80) = now_tick(ch); g_npierce_reload++; }
    if (g_superfix_dbg) LOG("[superfix] pierce: ch %d slot 0 -> skill %d, ammo %d -> %d%s, tick %d\n", I32(ch, 8), I32(want, 0x20), a,
                            carry, reload ? " (reload)" : "", now_tick(ch));
}
/* superfix_items.c: a shell (item type 69, BulletstormShell: PickUpOnlyBySource) Pierce picked up. The client's item update
 * flies it to him; what it gives is server code (compiled out). Here: one ammo [?] (the text: he "can only reload by
 * collecting shells"; no table gives the amount), then "a piercing shot automatically towards the nearest visible target":
 * the component's Projectiles[1] BulletstormOnShellPickedUpProjectile (PassesEnvironment) through libg's own aimed shot
 * 0xb8f69c (as the marked shots), at the nearest living enemy character not invisible (CH_INVIS) within Values[6] = 30 x
 * 100 u [?] (the client never reads Values[2], [3], [6]; 30 is also the weapon's CastingRange), Values[3] = 600 damage [?]
 * (power 1, 0xb8f69c's level scale makes it 1200 at power 11). Bushes are not looked at [?]. 0xb8f69c spawns with the
 * marked shots' hit kind 2, which his hit listener (0xb8fa54: kinds 1 and 2) answers with a shell; no source says the auto
 * shot drops one, and it would make an endless shell loop, so its hits drop none [?] (my_pierce_hit). */
#define SHELL_AMMO 1000   /* [?] one ammo a shell */
#define AUTO_MAX 16
#define AUTO_LIFE 40    /* ticks an auto shot is looked for (it flies 3000 u at 4000 u/s: 15 ticks) */
static struct { void *p; int id, t; } g_auto[AUTO_MAX]; static int g_auto_pos; static long g_npierce_noshell;
typedef void (*hitl_t)(void *, void **);
static hitl_t o_pierce_hit;
static void my_pierce_hit(void *fn, void **evp) {   /* 0xb8fa54(functor, &event): functor +8 the component (its +8 Pierce), */
    uint8_t *comp = fn ? PTR(fn, 8) : NULL, *ch = comp ? PTR(comp, 8) : NULL;        /* event +16 the projectile (host runs) */
    uint8_t *ev = evp ? (uint8_t *)*evp : NULL, *src = ev ? PTR(ev, 16) : NULL; int t = ch ? now_tick(ch) : -1;
    for (int i = 0; src && g_superfix && i < AUTO_MAX; i++)
        if (g_auto[i].p == src && g_auto[i].id == I32(src, 8) && t >= g_auto[i].t && t - g_auto[i].t <= AUTO_LIFE) {
            g_auto[i].p = NULL; g_npierce_noshell++; return;
        }
    o_pierce_hit(fn, evp);
}
void superfix_pierce_shell(uint8_t *ch) {
    uint8_t *comp = is_char(ch) && I32(ch, 0x3c4) > 0 ? pierce_comp(ch) : NULL, **sk = ch ? PTR(ch, 0x458) : NULL;
    if (!comp || !sk || I32(ch, 0x464) < 1 || !sk[0]) return;
    uint8_t *cd = PTR(comp, 0x30); int32_t *val = PTR(cd, 0x58); void **pj = PTR(cd, 0x78);
    int mx = ((int (*)(void *, void *))B(0xb7aea4))(sk[0], ch) * 1000, a = I32(sk[0], 0x18);
    I32(sk[0], 0x18) = a + SHELL_AMMO > mx ? mx : a + SHELL_AMMO; g_npierce_shell++;
    long r = val ? (long)val[6] * 100 : 0, best = r * r + 1; uint8_t *tg = NULL; int n, team = ((geti_t)B(0xb6a820))(ch); void **v = objects(ch, &n);
    for (int i = 0; v && i < n; i++) {
        uint8_t *c = v[i];
        if (!is_char(c) || c == ch || I32(c, 0x3c4) <= 0 || ((geti_t)B(0xb6a820))(c) == team || I32(c, CH_INVIS) > 0) continue;
        long dx = I32(c, 0x38) - I32(ch, 0x38), dy = I32(c, 0x3c) - I32(ch, 0x3c), d2 = dx * dx + dy * dy;
        if (d2 < best) { best = d2; tg = c; }
    }
    if (tg && pj && pj[1]) {
        uint8_t *p = ((uint8_t *(*)(void *, void *, void *, int))B(0xb8f69c))(comp, tg, pj[1], val[3]);
        int t = now_tick(ch);
        if (p && o_pierce_hit) {
            g_auto[g_auto_pos].p = p; g_auto[g_auto_pos].id = I32(p, 8); g_auto[g_auto_pos].t = t; g_auto_pos = (g_auto_pos + 1) % AUTO_MAX;
        }
        g_npierce_auto++;
    }
    if (g_superfix_dbg) LOG("[superfix] pierce: ch %d picked up a shell: ammo %d -> %d, auto shot at %d, tick %d\n", I32(ch, 8), a,
                            I32(sk[0], 0x18), tg ? I32(tg, 8) : -1, now_tick(ch));
}
static void pierce_tick(uint8_t *ch) {
    uint8_t *comp = I32(ch, 0x3c4) > 0 ? pierce_comp(ch) : NULL;
    if (comp) pierce_ammo(ch, comp);
    if (!comp || I32(comp, 0x94) <= 0) return;
    int n, k = 0, q = I32(comp, 0x94); void **v = objects(ch, &n), **e = PTR(comp, 0x88);
    for (int i = 0; e && i < q; i++) {   /* entries {target, tick}, new'd by 0xb8f864, deleted by 0xb8f190 with 0x11a4d60 */
        void *t = *(void **)e[i]; int ok = 0;
        for (int j = 0; v && j < n && !ok; j++) ok = v[j] == t && is_char(t) && I32(t, 0x3c4) > 0;
        if (ok) e[k++] = e[i]; else { ((void (*)(void *))B(0x11a4d60))(e[i]); g_npierce_drop++; }
    }
    I32(comp, 0x94) = k;
    int before = k;
    if (k > 0) ((void (*)(void *))B(0xb8f190))(comp);
    g_npierce_wave2 += before - I32(comp, 0x94);
}
/* 0xba3264(cont, data, source) / 0xba3260(cont, data, -2 = any source) */
static void my_status_remove(void *cont, void *data, void *src) {
    if (!g_superfix || !cont) return;
    uint8_t *ch = (uint8_t *)cont - 0x890;
    for (int i = g_nst - 1; i >= 0; i--) {
        St *s = &g_st[i];
        if (s->ch != ch || s->data != data) continue;
        if ((int32_t)(intptr_t)src != -2 && src && src != s->src_ch && src != s->src_obj) continue;
        g_st[i] = g_st[--g_nst]; g_nremove++;
    }
}

static int pulse_on(const St *s, int t) {
    int on = I32(s->data, SE_PON), off = I32(s->data, SE_POFF);
    return on <= 0 || off <= 0 || (t - s->start) % (on + off) < on;
}
int superfix_status_tick_dmg;   /* 1 while a status's Damage tick runs through the root (starfx.c) */
static void trigger(St *s, int t) {
    uint8_t *ch = s->ch, *src = s->src_id >= 0 ? by_id(ch, s->src_id) : NULL;
    int dmg = I32(s->data, SE_DMG), heal = I32(s->data, SE_HEAL) * P11_SCALE, hp0 = I32(ch, 0x3c4);   /* Healing: power 1 (#22) */
    if (dmg > 0) {   /* the argument pattern of env.c's own root calls (charge contact, leap bombs) */
        superfix_status_tick_dmg = 1;   /* starfx.c: a status tick, not a hit (Malaise) */
        ((uint64_t (*)(void *, int, int, int, int, void *, void *, int, int, int, void *, int, int, int, int, int, int, int))B(0xb422d0))(
            ch, s->src_player, dmg, dmg, 0, src, NULL, 1, I32(ch, 0x38), I32(ch, 0x3c), NULL, 0, 0, 0, 1, 0, 0, 0);
        superfix_status_tick_dmg = 0;
        g_ndmg++;
    }
    if (heal > 0 && I32(ch, 0x3c4) > 0) {
        ((void (*)(void *, int, int, int, void *, int, int, int, long, long))B(0xb41554))(ch, s->src_player, heal, 1, NULL, 0, 0, 0, 0, 0);
        g_nheal++;
    }
    if (g_superfix_dbg && (dmg > 0 || heal > 0))
        LOG("[superfix] st: trigger %d on ch %d tick %d (+%d): dmg %d heal %d, hp %d -> %d\n", data_id(s->data), I32(ch, 8), t, t - s->start,
            dmg, heal, hp0, I32(ch, 0x3c4));
}

/* Bolt (Rock). His Brawler_Rock component (character_components_logic: Values 900 / 13 / 500 / 740 / 4 / 21 / 75 / 490,
 * AreaEffects RockUltiTrail, StatusEffects RockSpeedUpMovement / RockUltiOverchargedWallPass) is type 25 (the type-name
 * table 0xaaddd8), built by the factory 0xb9e688 with the ctor 0xb98fe8 (vtable 0x120a538), whose tick (vtable +0x40 =
 * 0xb99070) is a bare `ret` in this build: the server code is compiled out (the client keeps only the encode 0xb99074, a
 * speed-like word +0xac sent / 5 and a few flags, no reader of Values). RE-IMPLEMENTED from the texts and the data, once per
 * character update (rock_tick):
 * - speed ramp (TID_ROCK_DESC "reaches dangerous speeds"; live: speed builds while he keeps moving and is lost when he
 *   stops): his ramp distance grows with the distance he moves each tick and drops to 0 when he has not moved for
 *   ROCK_STOP_TICKS ticks, or while he is in a charge (Bouncy Ball's jump: TID_ROCK_GADGET_2_DESC "loses all speed when
 *   landing"); his move speed is base + (top - base) x min(1, ramp / ROCK_RAMP_DIST), base the CharacterData Speed (540),
 *   top the component's Values[0] (900). superfix_status_speed scales the mover's speed by it (in ROCK_Q steps: a step
 *   re-sends env.c's move), under his statuses. During the super (RockUltiDamageReduction on him) the ramp is full ("speed
 *   jumps to top", official notes) and RockSpeedUpMovement's +20 % comes on top.
 * - ram (TID_ROCK_WEAPON_DESC "Bolt can deal damage by rolling into other Brawlers! The faster his speed, the higher his
 *   damage"): while he moves, each living enemy character that comes within ROCK_HIT_R of him takes ROCK_RAM_MIN ..
 *   ROCK_RAM_MAX by his ramp speed through the (env-hooked) damage root, once per contact (again only after it left
 *   ROCK_HIT_R x 3 / 2). RockWeapon's DamageForUlti -1: a ram gives no super charge (the trait charges it by moving).
 * - vent (the weapon text's "With his main attack Bolt vents excess heat, dealing double damage and gaining speed!"):
 *   RockWeapon (a StatusEffect skill) adds RockWeaponDamageBoost (16 ticks, DamageBoostPercent 100) through libg's own
 *   ActivationSelfStatusEffects add (stored above), which doubles his hits at env.c's damage root (superfix_status_mods).
 *   When that status is (re)added: every enemy within ROCK_HIT_R takes a ram at his current speed (doubled by it) and his
 *   ramp grows by ROCK_VENT_GAIN.
 * - super (TID_ROCK_ULTI_DESC "Bolt goes into overdrive, gaining speed and damage reduction, leaving a damaging trail behind
 *   him"). RockUlti (a StatusEffect skill) adds its ActivationSelfStatusEffects (skill data +0x1d0, read by 0xb8061c)
 *   RockUltiDamageReduction (80 ticks, ShieldPercent 40) through the add above: the damage reduction. While it is on him
 *   (its 80 ticks: the super's window), each tick re-adds the component's StatusEffects[0] (component data +0xb8,
 *   RockSpeedUpMovement: DurationTicks 2, Refreshable, SpeedBoostPercent 20: re-added every tick it never lapses) through
 *   0xb35dd0 with the arguments of libg's own component status add 0xb99530, and lays AreaEffects[0] (component data +0x88,
 *   RockUltiTrail: a StatusEffect area, Radius 300, TimeMs 3900, RockUltiTrailStatus on enemies) at his feet through the
 *   shipped helper 0xb35c40 (kind 2, a super's area as 0xb2aefc names it) by the rule of libg's one trail component tick
 *   (Carl's 0xba1028, hyper.c): when he has laid none in this super yet, when the last one's TimeMs has passed, or when he
 *   is more than Radius x 150 % from the last one. [guess] that spacing: the server's own rule is gone.
 * Not modelled: Toss Up's knock-up at full speed (rock_knock_up_max_speed), Oil Change's speed-based shield. */
#define CT_ROCK 25
#define ROCK_TICK 0xb99070    /* the component's tick (vtable 0x120a538 +0x40): `ret` */
#define ROCK_TOP_DEF 900      /* top speed when the component data has no Values[0] (its value in this build) */
#define ROCK_RAMP_DIST 2400   /* [?] ramp distance to top speed: 8 tiles (one guide, lootbar; no table column) */
#define ROCK_STOP_U 4         /* moved less than this in a tick = not moving (a walk moves 27 u a tick at 540 u/s) */
#define ROCK_STOP_TICKS 2     /* [?] ticks without moving that lose the ramp (2: a move re-send can idle one tick) */
#define ROCK_JUMP_U 400       /* moved more than this in a tick = placed / respawned, not driven: the ramp restarts */
#define ROCK_RAM_MIN 540      /* [?] ram damage at base speed (power 1; one guide, clutchpoints: "540"; no table column) */
#define ROCK_RAM_MAX 760      /* ram damage at top speed (power 1): official notes (Ramen Rebellion, in this build) "Max damage
                               * reduced from 900 -> 760"; no table column */
#define ROCK_HIT_R 250        /* [?] contact radius: env.c's charge contact radius CHARGE_HIT_R (both CollisionRadius 120) */
#define ROCK_VENT_GAIN 600    /* [?] the vent's speed gain as ramp distance (a quarter of the ramp; not in the data) */
#define ROCK_Q 25             /* speed steps in permille of the base (each step re-sends an env-controlled move) */
#define ROCK_NHIT 12
typedef struct { uint8_t *ch; int id, x, y, tick, on;                    /* the super's trail (last area) */
                 int px, py, pt, still, ramp, top, base, q, vent_t, nhit, hit[ROCK_NHIT]; } Rock;
static Rock g_rock[16];   /* one per Bolt; 16 > the 10 brawlers of a battle */
static long g_nrock_spd, g_nrock_trail, g_nrock_ram, g_nrock_vent, g_nrock_stop;
typedef uint64_t (*rock_root_t)(void *, int, int, int, int, void *, void *, int, int, int, void *, int, int, int, int, int, int, int);
static int rock_speed_q(uint8_t *ch) {   /* his ramp speed in permille of his base speed, 0 = not a Bolt we track */
    for (int k = 0; k < 16; k++) if (g_rock[k].ch == ch && g_rock[k].id == I32(ch, 8)) return g_rock[k].q;
    return 0;
}
static int rock_ram_dmg(const Rock *r) {   /* power-1 ram damage at his current ramp speed */
    long sp = r->base + (long)(r->top - r->base) * (r->ramp < ROCK_RAMP_DIST ? r->ramp : ROCK_RAMP_DIST) / ROCK_RAMP_DIST;
    if (r->top <= r->base) return ROCK_RAM_MIN;
    return ROCK_RAM_MIN + (int)((ROCK_RAM_MAX - ROCK_RAM_MIN) * (sp - r->base) / (r->top - r->base));
}
/* ram / vent: every living enemy character within ROCK_HIT_R not already in contact takes a ram (once per contact) */
static void rock_contact(uint8_t *ch, Rock *r, int t, int moving, int vent) {
    int n; void **v = objects(ch, &n); if (!v) return;
    int x = I32(ch, 0x38), y = I32(ch, 0x3c), team = I32(ch, 0x84);
    for (int h = 0; h < r->nhit; h++) {   /* contacts that ended (gone, dead or out of ROCK_HIT_R x 3 / 2) re-arm */
        uint8_t *c = by_id(ch, r->hit[h]); long dx = c ? I32(c, 0x38) - x : 0, dy = c ? I32(c, 0x3c) - y : 0;
        if (!c || I32(c, 0x3c4) <= 0 || dx * dx + dy * dy > (long)ROCK_HIT_R * ROCK_HIT_R * 9 / 4) r->hit[h--] = r->hit[--r->nhit];
    }
    if (!moving && !vent) return;
    int dmg = rock_ram_dmg(r);
    for (int i = 0; i < n; i++) {
        uint8_t *c = v[i];
        if (!is_char(c) || c == ch || I32(c, 0x3c4) <= 0 || I32(c, 0x84) == team) continue;
        long dx = I32(c, 0x38) - x, dy = I32(c, 0x3c) - y; if (dx * dx + dy * dy > (long)ROCK_HIT_R * ROCK_HIT_R) continue;
        int cid = I32(c, 8), seen = 0; for (int h = 0; h < r->nhit; h++) seen |= r->hit[h] == cid;
        if (seen && !vent) continue;
        if (!seen && r->nhit < ROCK_NHIT) r->hit[r->nhit++] = cid;
        void *sim = ((getp_t)B(0xb6a378))(ch); int owner = I32(ch, 0x80), np = sim ? I32(sim, 0x7c) : 0;
        uint8_t *pl = sim && owner >= 0 && owner < np && np <= 64 ? ((uint8_t **)PTR(sim, 0x70))[owner] : NULL;
        int c0 = pl ? I32(pl, 0x54) : 0, hp0 = I32(c, 0x3c4);
        ((rock_root_t)B(0xb422d0))(c, owner, dmg, dmg, 0, ch, NULL, 1, x, y, NULL, 0, 0, 0, 1, 0, 0, 0);   /* superfix_moves.c hit() */
        if (pl) I32(pl, 0x54) = c0;   /* DamageForUlti -1 */
        g_nrock_ram++;
        if (g_superfix_dbg) LOG("[superfix] Bolt's %s: ch %d -> ch %d, %d (power 1, ramp %d) hp %d -> %d, tick %d\n", vent ? "vent" : "ram",
                                I32(ch, 8), cid, dmg, r->ramp, hp0, I32(c, 0x3c4), t);
        v = objects(ch, &n); if (!v) return;
    }
}
static int rock_on(uint8_t *ch, void *data, int t, int *start) {   /* data's status is on ch now; *start = its last (re)add tick */
    for (int i = 0; data && i < g_nst; i++)
        if (g_st[i].ch == ch && g_st[i].ch_id == I32(ch, 8) && g_st[i].data == data && g_st[i].start <= t && t < g_st[i].until) {
            if (start) *start = g_st[i].until - I32(data, SE_DUR);
            return 1; }
    return 0;
}
static void *rock_self_status(uint8_t *ch, int slot) {   /* skill slot's ActivationSelfStatusEffects[0] (data +0x1d0, count +0x1dc) */
    void **sk = PTR(ch, 0x458); if (!sk || I32(ch, 0x464) <= slot || !sk[slot]) return NULL;
    uint8_t *sd = ((uint8_t *(*)(void *, int))B(0xb7adfc))(sk[slot], 0);
    void **self = sd && I32(sd, 0x1d0 + 12) > 0 ? PTR(sd, 0x1d0) : NULL;
    return self ? self[0] : NULL;
}
static void rock_tick(uint8_t *ch, uint8_t *comp, int t) {
    uint8_t *cd = PTR(comp, 0x30); if (!cd) return;
    int k; for (k = 0; k < 16 && g_rock[k].ch && !(g_rock[k].ch == ch && g_rock[k].id == I32(ch, 8)); k++) {}
    if (k == 16) k = (int)(g_nrock_trail % 16);   /* full: reuse a slot (never with 10 brawlers) */
    Rock *r = &g_rock[k];
    int x = I32(ch, 0x38), y = I32(ch, 0x3c);
    if (r->ch != ch || r->id != I32(ch, 8)) {
        void *dat = ((getp_t)B(0xb6a384))(ch); int *vals = I32(cd, 0x58 + 12) > 0 ? PTR(cd, 0x58) : NULL;   /* Values (count +0x64) */
        *r = (Rock){.ch = ch, .id = I32(ch, 8), .px = x, .py = y, .pt = t, .q = 1000, .vent_t = -1,
                    .base = dat ? ((geti_t)B(0xab31e0))(dat) : 540, .top = vals && vals[0] > 0 ? vals[0] : ROCK_TOP_DEF};
        if (g_superfix_dbg) LOG("[superfix] Bolt: ch %d base speed %d, top %d (Values[0] %d)\n", r->id, r->base, r->top, vals ? vals[0] : -1);
    }
    /* the super's window: RockUlti's self status RockUltiDamageReduction is on him */
    int on = rock_on(ch, rock_self_status(ch, 1), t, NULL);
    /* the ramp */
    long dx = x - r->px, dy = y - r->py, d2 = dx * dx + dy * dy; int moving = 0;
    if (r->pt != t - 1 || d2 > (long)ROCK_JUMP_U * ROCK_JUMP_U || I32(ch, 0x3c4) <= 0 || U8(ch, 0x490)) { r->ramp = 0; r->still = 0; }
    else if (d2 < (long)ROCK_STOP_U * ROCK_STOP_U) { if (++r->still >= ROCK_STOP_TICKS && r->ramp) { r->ramp = 0; g_nrock_stop++; } }
    else { r->still = 0; moving = 1; r->ramp += (int)sqrt((double)d2); }
    int vs = -1, vent = 0;
    if (rock_on(ch, rock_self_status(ch, 0), t, &vs) && vs > r->vent_t) { r->vent_t = vs; vent = 1; r->ramp += ROCK_VENT_GAIN; g_nrock_vent++; }
    if (on) r->ramp = ROCK_RAMP_DIST;
    if (r->ramp > ROCK_RAMP_DIST) r->ramp = ROCK_RAMP_DIST;
    r->px = x; r->py = y; r->pt = t;
    {   int top = r->base > 0 ? (int)(1000L * r->top / r->base) : 1000, q = 1000 + (int)((long)(top - 1000) * r->ramp / ROCK_RAMP_DIST);
        if (r->ramp < ROCK_RAMP_DIST) q = 1000 + (q - 1000) / ROCK_Q * ROCK_Q;
        if (q != r->q && g_superfix_dbg) LOG("[superfix] Bolt's speed: ch %d %d permille (ramp %d) tick %d\n", r->id, q, r->ramp, t);
        r->q = q; }
    if (I32(ch, 0x3c4) > 0) rock_contact(ch, r, t, moving, vent);
    if (!on) { r->on = 0; return; }
    void **sl = I32(cd, 0xb8 + 12) > 0 ? PTR(cd, 0xb8) : NULL;   /* StatusEffects (count +0xc4) */
    if (sl && sl[0]) {
        ((void (*)(void *, void *, int, int, void *, void *, int, int, int, int, int))B(0xb35dd0))(ch, sl[0], I32(ch, 0x80), I32(ch, 0x84), ch, ch, 0, 0, -1, -1, 0);   /* 0xb99530's pattern */
        g_nrock_spd++;
    }
    void **al = I32(cd, 0x88 + 12) > 0 ? PTR(cd, 0x88) : NULL; uint8_t *ad = al ? al[0] : NULL;   /* AreaEffects (count +0x94) */
    if (!ad) return;
    long rr = (long)I32(ad, 0x12c) * 150 / 100; dx = x - r->x; dy = y - r->y;   /* Radius x 150 % (0xba10e4) */
    if (r->on && (long)(t - r->tick) * 50 < I32(ad, 0x124) && dx * dx + dy * dy <= rr * rr) return;   /* +0x124 TimeMs */
    void *a = ((void *(*)(void *, void *, int, int, int, int, void *))B(0xb35c40))(ch, ad, x, y, 0, 2, NULL);
    r->x = x; r->y = y; r->tick = t; r->on = 1;
    if (a) g_nrock_trail++;
    if (g_superfix_dbg) LOG("[superfix] Bolt's trail: ch %d area %d at %d,%d tick %d (%p)\n", I32(ch, 8), data_id(ad), x, y, t, a);
}

/* Glowy (Mender): his glowbeam tethers (bsrl-sim #113). His Brawler_Mender component (character_components_logic Values
 * 90 / 110 / 4, StatusEffects MenderWeaponAllyTether / MenderWeaponEnemyTether / the star power's two buffs) is type 15 (the
 * type-name table 0xaaddd8), built by the factory 0xb9e688 with the ctor 0xb95ac8 (vtable 0x120a128). The client keeps the
 * whole tether model (tick 0xb964cc = vtable +0x40: ally tick 0xb9679c, enemy ticks 0xb969e4 / 0xb96b9c; range 0xb972c0,
 * sight 0xb9739c), but the status manager drives it: a tether starts when MenderWeapon...Tether is added to the hit brawler
 * (the add 0xba3230 is a stub, so its listener 0xb97b40 never runs) and lives while the status is found on the target (the
 * lookup 0xba3240 is a stub too); the tick itself is never called. In a host run (no trains) his beam only did its hit:
 * 560 to an enemy 600 u ahead and nothing more for 100 ticks, and the same 560 to a hurt teammate (charging his super).
 * RE-IMPLEMENTED here from that client code:
 * - the beam's hit (superfix_mender_hit, from env.c's damage root before libg's root; TID_MENDER_WEAPON_DESC "If it hits,
 *   it creates a tether which damages enemies and heals teammates"): a hit of his weapon's Projectiles[0] on an enemy
 *   brawler keeps its damage and makes that brawler his enemy tether; on a teammate it deals nothing (the root is skipped)
 *   and makes a teammate brawler his ally tether. One tether of each kind: a new one replaces the old.
 * - a tether's effect (mender_tick, once per update of a living Glowy), every Values[2] (4) ticks counted from its start,
 *   while the target is within range and in sight: enemy Values[1] (110, power 1; env.c's root scales it) damage through
 *   the root with the arguments of 0xb96b9c's call, teammate Values[0] (90) x P11_SCALE healing through 0xb41554 (it caps
 *   at max HP and charges his super: ChargeUltiFromHealing 100). At power 11: 1100 damage / 900 healing a second, the
 *   client's own formula (0xb5c0c4 / 0xb969e4: Values x (1 + (level - 1) / 10)).
 * - range (0xb972c0): his weapon's CastingRange x 100 + twice the projectile's Radius (2200 + 300), centre to centre. Sight
 *   (0xb9739c): the tile map's line test 0xa56398 and the obstacle test 0xb937ec between the two, skipped when either is
 *   above z 300 (a jump). Out of range or out of sight the tether does nothing; it breaks once that lasted the tether
 *   status's DurationTicks (30: libg refreshes the status only while both hold), or when the target is gone or dead.
 * - all his tethers break when he loses control or is silenced (the listener 0xb97cc4 on his own statuses: LosePlayerControl
 *   +0x131, Silence +0x138; here the aggregates and the stun ticks) and when he was not updated for a tick (knocked out).
 * Not modelled: the star powers (cards 325 / 326: Biotic Ecosystem, Parasitism; not handed out here), More Lumens (the
 *   component's +96 / +100 rate override, gadget code), the cards 331 / 371 / 377 (range, second enemy tether, sight). */
#define CT_MENDER 15
#define VT_PROJ 0x1209318     /* (also below) the projectile vtable */
static int g_st_on;   /* (below) the status part is installed */
#define MENDER_TICK 0xb964cc  /* the component's tick (vtable 0x120a128 +0x40), never called in this libg */
#define MENDER_HIT_Z 300      /* above this z (0xb6a638) the sight test is skipped (0xb973f8) */
typedef struct { int id, start, ok; } MTether;   /* target character id (-1 none), start tick, last tick in range and sight */
typedef struct { uint8_t *ch; int id, pt; MTether ally, enemy; } Mender;
static Mender g_mender[16];   /* one per Glowy */
static long g_nmender_hit, g_nmender_mate, g_nmender_dmg, g_nmender_heal, g_nmender_break;
static uint8_t *mender_comp(uint8_t *ch) {   /* his Brawler_Mender component (char +0xa60, count +0xa6c), or NULL */
    int nc = I32(ch, 0xa6c); void **c = PTR(ch, 0xa60);
    for (int i = 0; c && i < nc && i < 64; i++)
        if (c[i] && I32(c[i], 0x10) == CT_MENDER && PTR(c[i], 8) == ch && (*(void ***)c[i])[0x40 / 8] == (void *)B(MENDER_TICK)) return c[i];
    return NULL;
}
static Mender *mender_of(uint8_t *ch, int t) {
    int k; for (k = 0; k < 16 && g_mender[k].ch && !(g_mender[k].ch == ch && g_mender[k].id == I32(ch, 8)); k++) {}
    if (k == 16) k = (int)(g_nmender_hit % 16);   /* full: reuse a slot (never with 10 brawlers) */
    Mender *m = &g_mender[k];
    if (m->ch != ch || m->id != I32(ch, 8)) *m = (Mender){.ch = ch, .id = I32(ch, 8), .pt = t, .ally.id = -1, .enemy.id = -1};
    return m;
}
static void mender_drop(Mender *m, MTether *tt, const char *why, int t) {
    if (tt->id < 0) return;
    if (g_superfix_dbg) LOG("[superfix] Glowy's %s tether: ch %d -> ch %d breaks (%s), tick %d\n", tt == &m->ally ? "ally" : "enemy",
                            m->id, tt->id, why, t);
    tt->id = -1; g_nmender_break++;
}
/* from env.c's damage root (before libg's): src is his beam (his weapon's Projectiles[0]) -> the tether; 1 = drop the hit */
int superfix_mender_hit(void *victim, void *attacker, void *src) {
    if (!g_superfix || !g_st_on || !mode() || !src || !is_char(victim) || !is_char(attacker) || victim == attacker) return 0;
    if ((int)((uint8_t *)PTR(src, 0) - g_libg->base) != VT_PROJ || PTR(src, 0xe0) != attacker || !mender_comp(attacker)) return 0;
    uint8_t *sd = ((getp_t)B(0xb35c00))(attacker), *pd = sd ? ((void *(*)(void *, int))B(0xb0dbb0))(sd, 0) : NULL;
    if (!pd || ((getp_t)B(0xb6a384))(src) != pd) return 0;
    int t = now_tick(attacker), mate = I32(victim, 0x84) == I32(attacker, 0x84);
    if (I32(victim, 0x3c4) > 0 && ((geti_t)B(0xb34de4))(victim) & 1) {   /* a living brawler: the tether */
        Mender *m = mender_of(attacker, t); MTether *tt = mate ? &m->ally : &m->enemy;
        if (tt->id >= 0 && tt->id != I32(victim, 8)) mender_drop(m, tt, "replaced", t);
        *tt = (MTether){.id = I32(victim, 8), .start = t, .ok = t};
        g_nmender_hit++;
        if (g_superfix_dbg) LOG("[superfix] Glowy's beam: ch %d -> ch %d (%s tether), tick %d\n", m->id, tt->id, mate ? "ally" : "enemy", t);
    }
    if (mate) g_nmender_mate++;
    return mate;
}
static int mender_sight(uint8_t *ch, uint8_t *c) {   /* 0xb9739c without the cards: 1 = in sight */
    if (((geti_t)B(0xb6a638))(ch) > MENDER_HIT_Z || ((geti_t)B(0xb6a638))(c) > MENDER_HIT_Z) return 1;
    void *sim = ((getp_t)B(0xb6a378))(ch), *tm = sim ? ((getp_t)B(0xc2a588))(sim) : NULL;
    int x0 = I32(ch, 0x38), y0 = I32(ch, 0x3c), x1 = I32(c, 0x38), y1 = I32(c, 0x3c);
    if (tm && !(((int (*)(void *, int, int, int, int))B(0xa56398))(tm, x0, y0, x1, y1) & 1)) return 0;
    return !(((int (*)(void *, int, int, int, int))B(0xb937ec))(sim, x0, y0, x1, y1) & 1);
}
static void mender_tick(uint8_t *ch, uint8_t *comp, int t) {
    uint8_t *cd = PTR(comp, 0x30); if (!cd) return;
    Mender *m = mender_of(ch, t);
    if (m->pt != t - 1 && m->pt != t) { mender_drop(m, &m->ally, "knocked out", t); mender_drop(m, &m->enemy, "knocked out", t); }
    m->pt = t;
    if (m->ally.id < 0 && m->enemy.id < 0) return;
    int *vals = I32(cd, 0x58 + 12) >= 3 ? PTR(cd, 0x58) : NULL;   /* Values (count +0x64): heal, damage, ticks */
    void **sts = I32(cd, 0xb8 + 12) >= 2 ? PTR(cd, 0xb8) : NULL;    /* StatusEffects: ally / enemy tether */
    uint8_t *sd = ((getp_t)B(0xb35c00))(ch), *pd = sd ? ((void *(*)(void *, int))B(0xb0dbb0))(sd, 0) : NULL;
    if (!vals || !sts || !sts[0] || !sts[1] || !pd || vals[2] <= 0) return;
    if (U8(ch, CH_LOSECTL) || U8(ch, CH_SILENCE) || I32(ch, CH_STUN_TICKS) > 0) {
        mender_drop(m, &m->ally, "he lost control", t); mender_drop(m, &m->enemy, "he lost control", t); return; }
    int owner = I32(ch, 0x80), reach = 100 * ((geti_t)B(0xb0d948))(sd) + 2 * ((geti_t)B(0xafa710))(pd);
    for (int a = 0; a < 2; a++) {
        MTether *tt = a ? &m->enemy : &m->ally; if (tt->id < 0) continue;
        uint8_t *c = by_id(ch, tt->id);
        if (!c || I32(c, 0x3c4) <= 0) { mender_drop(m, tt, "target gone", t); continue; }
        long dx = I32(c, 0x38) - I32(ch, 0x38), dy = I32(c, 0x3c) - I32(ch, 0x3c);
        if (dx * dx + dy * dy > (long)reach * reach || !mender_sight(ch, c)) {
            if (t - tt->ok >= I32(sts[a], SE_DUR)) mender_drop(m, tt, "out of range or sight", t);
            continue;
        }
        tt->ok = t;
        if ((t - tt->start) % vals[2]) continue;
        int hp0 = I32(c, 0x3c4);
        if (a) {   /* 0xb96b9c's root call: power 1 (env.c scales it), from his position */
            ((rock_root_t)B(0xb422d0))(c, owner, vals[1], vals[1], 0, ch, NULL, 1, I32(ch, 0x38), I32(ch, 0x3c), NULL, 0, 0, 0, 1, 0, 0, 0);
            g_nmender_dmg++;
        } else if (hp0 < I32(c, 0x3c8)) {   /* 0xb9679c's heal (power 1 x P11_SCALE, as the status heals above) */
            ((void (*)(void *, int, int, int, void *, int, int, int, long, long))B(0xb41554))(c, owner, vals[0] * P11_SCALE, 1, NULL, 0, 0, 0, 0, 0);
            g_nmender_heal++;
        }
        if (g_superfix_dbg) LOG("[superfix] Glowy's %s tether: ch %d -> ch %d hp %d -> %d, tick %d\n", a ? "enemy" : "ally", m->id, tt->id,
                                hp0, I32(c, 0x3c4), t);
    }
}

/* Ash (Knight): his Rage meter (bsrl-sim #113). His CharacterData UniqueProperty 1 gives him the special bar of type 8,
 * max 1000 (bar_fix.c: value +0xbf8, max +0xc0c, type +0xc08). What libg still has of it: the character update's decay
 * (0xb39984..0xb39a48: for UniqueProperty 1, once 21 ticks have passed since the tick in +0xbfc, the bar loses 3 a tick,
 * less with a card of type 0x169) and the client encode of his Rage level min(2, 3 x value / max) (0xb36fb0..0xb36fe8, the
 * level the client draws as rage_level_1 / rage_level_2). The rest is server code, compiled out of this build: nothing
 * fills the bar and nothing reads the level for his damage or speed (no writer of +0xbf8 / +0xbfc for type 8, no reader
 * of AddKnightRageSpeedPercent with a row). RE-IMPLEMENTED here from the texts ("explode on contact, dealing damage to
 * opponents and greatly increasing Ash's Rage level", TID_KNIGHT_ULTI_DESC; the Rotten Banana / First Bash / Chill Pill
 * texts speak of his Rage going up and of "how enraged he's become") and the research (notes/super_research/attack_super/
 * ash.md: Rage from his hits, his rats and damage taken, more damage and speed with it):
 * - gain (superfix_rage_hit, from env.c's damage root after libg's root): a hit of his main attack on an enemy RAGE_HIT,
 *   a hit of one of his summons (the rats' blast) on an enemy RAGE_RAT, damage an enemy deals him RAGE_TAKEN_PCT % of max
 *   HP for a full bar. Each sets +0xbfc to the tick, so libg's own decay waits 21 ticks again. The bar is emptied when
 *   he is knocked out. Teammates and the storm give none.
 * - damage (superfix_rage_damage, at the damage root): his main attack's hits are scaled by the Rage level, as his weapon's
 *   KnightProjectile2 / 3 rows would (DamagePercentStart = End 150 / 200; KnightWeapon itself only lists KnightProjectile1),
 *   level by libg's formula above. [?] that the server picks the row by that level, and at the hit (live picks it at the
 *   fire: the wave flies at most 0.3 s).
 * - speed (superfix_status_speed): + RAGE_SPEED x level u/s on his base, under his statuses. */
#define RAGE_HIT 145         /* [?] bar per attack hit on an enemy: 14.5 % (one source, fandom; no table column) */
#define RAGE_RAT 150         /* [?] bar per rat blast hit on an enemy: the super's 15 % (one source, fandom) */
#define RAGE_TAKEN_PCT 125   /* [?] damage taken that fills the bar, % of max HP (one source, fandom) */
#define RAGE_SPEED 50        /* [?] u/s per Rage level: 720 -> 770 -> 820 (one source, fandom; no table column) */
static const int g_rage_pct[3] = {100, 150, 200};   /* damage % by level: KnightProjectile1 / 2 / 3 DamagePercentStart */
static long g_nrage_gain, g_nrage_dmg, g_nrage_reset;
static int g_st_on;   /* (below) the status part is installed: NB_SUPERFIX_STATUS=0 leaves Rage out too */
static int rage_is(void *c) {   /* Ash: a character whose data has UniqueProperty 1 (bar_fix.c's bar type 8) */
    if (!is_char(c)) return 0;
    void *d = ((getp_t)B(0xb6a384))(c);
    return d && ((geti_t)B(0xab3d04))(d) == 1 && I32(c, 0xc0c) > 0;
}
static int rage_level(uint8_t *ch) {   /* libg's own level (the encode 0xb36fcc): min(2, 3 x value / max), >= 0 */
    int mx = I32(ch, 0xc0c), l = mx > 0 ? 3 * I32(ch, 0xbf8) / mx : 0;
    return l < 0 ? 0 : l > 2 ? 2 : l;
}
/* src is a projectile (VT_PROJ below): of an Ash, his main attack's wave (his super's rat throw deals no damage) */
static int rage_wave(void *src) { return src && (int)((uint8_t *)PTR(src, 0) - g_libg->base) == 0x1209318; }
static uint8_t *rage_owner(uint8_t *c) {   /* the Ash that owns summon c (same player and team), or NULL */
    int n; void **v = objects(c, &n);
    for (int i = 0; v && i < n; i++)
        if (v[i] != c && rage_is(v[i]) && I32(v[i], 0x80) == I32(c, 0x80) && I32(v[i], 0x84) == I32(c, 0x84)) return v[i];
    return NULL;
}
static void rage_add(uint8_t *ch, int add, const char *why) {
    int mx = I32(ch, 0xc0c), v0 = I32(ch, 0xbf8), v = v0 + add; if (add <= 0 || I32(ch, 0x3c4) <= 0) return;
    I32(ch, 0xbf8) = v < mx ? v : mx; I32(ch, 0xbfc) = now_tick(ch); g_nrage_gain++;
    if (g_superfix_dbg) LOG("[superfix] Ash's Rage: ch %d +%d (%s) %d -> %d of %d, level %d, tick %d\n", I32(ch, 8), add, why, v0,
                            I32(ch, 0xbf8), mx, rage_level(ch), I32(ch, 0xbfc));
}
static int heat_is(void *c); static int heat_damage(void *attacker, void *src, int dmg);   /* Pearl's Heat (below) */
/* the damage of a hit of `attacker` (src: its projectile, if any) scaled by Ash's Rage level when it is his main attack, or
 * by Pearl's Heat when it is her super's area */
int superfix_rage_damage(void *attacker, void *victim, void *src, int dmg) {
    if (!g_superfix || !g_st_on || !mode() || dmg <= 0 || !is_char(victim)) return dmg;
    if (heat_is(attacker)) return heat_damage(attacker, src, dmg);   /* Pearl's super (her Heat, below) */
    if (!src || !rage_is(attacker)) return dmg;
    if (!rage_wave(src)) return dmg;
    int l = rage_level(attacker); if (!l) return dmg;
    g_nrage_dmg++;
    return (int)((long)dmg * g_rage_pct[l] / 100);
}
/* after a hit that removed `removed` HP of victim: Rage for the Ash who dealt it (or whose rat did) and the Ash who took it */
void superfix_rage_hit(void *attacker, void *victim, void *src, int removed, int storm) {
    if (!g_superfix || !g_st_on || !mode() || !is_char(victim)) return;
    if (rage_is(victim) && I32(victim, 0x3c4) <= 0 && I32(victim, 0xbf8)) { I32(victim, 0xbf8) = 0; g_nrage_reset++; return; }
    if (removed <= 0 || storm || !is_char(attacker) || I32(attacker, 0x84) == I32(victim, 0x84)) return;
    if (rage_is(victim)) {
        long full = (long)I32(victim, 0x3c8) * RAGE_TAKEN_PCT / 100;
        if (full > 0) rage_add(victim, (int)((long)removed * I32(victim, 0xc0c) / full), "taken");
    }
    if (rage_is(attacker)) { if (rage_wave(src)) rage_add(attacker, RAGE_HIT, "hit"); }
    else { uint8_t *a = rage_owner(attacker); if (a) rage_add(a, RAGE_RAT, "rat"); }
}

/* Surge (PowerLeveler): his stage ladder (bsrl-sim #113). His Brawler_PowerLeveler component (type 36, the type-name table
 * 0xaaddd8; factory 0xb9e688 -> ctor 0xb988b0, vtable 0x120a3c0) keeps nothing of it in this build: its tick (vtable +0x40 =
 * 0xb98aa8) is a bare `ret`, the stage getter 0xb38fe0 is `mov w0, wzr; ret` (its four callers: the component's listener
 * 0xb98aac, the buddy trait PowerLevelerStatusOnUltiAtStage, and three HUD reads), and nothing reads CharacterData
 * PowerLevelsType (+0x288, loader 0xaaf524) or PowerLevelsSpeedBuff (+0x28c, 0xaaf538) but the loader. In a host run his
 * speed stayed 680 and his shot 2 splits after any number of supers. RE-IMPLEMENTED from the texts and the data:
 * - each super raises his stage by one, up to SURGE_MAX ("every time Surge uses his Super he upgrades", fandom + ldshop;
 *   superfix_surge_super, from env.c's charge start of the jump); the stages are lost when he is knocked out (env.c's
 *   teammate respawn and Doug's revive keep his character: superfix_surge_down; else surge_tick: HP 0, a gap in his
 *   updates, a new character id).
 * - stage 1+: + PowerLevelsSpeedBuff (140 -> 820 u/s) move speed (superfix_status_speed);
 * - stage 2+: his main attack reaches SURGE_RANGE instead of its CastingRange (superfix_surge_aim, from hyper.c's projectile
 *   spawn: the shot that has a ChainBullet is aimed SURGE_RANGE out);
 * - stage 3: the shot splits into SURGE_SPLITS instead of ChainBullets (2); and at every stage the shot splits only on an
 *   enemy hit, not at its range end (fandom; superfix_surge_chain, from spawnfix.c's chain at the projectile end).
 * Not modelled: the stage reset on a Brawl Ball goal or a Knockout round end (no such modes here), the hypercharge's extra
 *   stage (overcharge_powerleveler), the buddy trait PowerLevelerSpeedBurstOnUltiAt2 (no buddies here), immunity while
 *   airborne in the jump. Not in the observation: the stage is not an obs field (an OBS_VERSION change). */
#define CT_SURGE 36
#define SURGE_TICK 0xb98aa8   /* the component's tick (vtable 0x120a3c0 +0x40): `ret` */
#define CD_PL_TYPE 0x288      /* CharacterData PowerLevelsType (1 = Surge's ladder) */
#define CD_PL_SPEED 0x28c     /* CharacterData PowerLevelsSpeedBuff (Surge 140) */
#define SURGE_MAX 3           /* stages: speed, range, splits (fandom + ldshop; no table column) */
#define SURGE_RANGE 2600      /* [?] stage 2+ attack range: 8.67 tiles (fandom + ldshop; no table column) */
#define SURGE_SPLITS 6        /* [?] stage 3 split shots (fandom + ldshop; no table column) */
typedef struct { uint8_t *ch; int id, pt, stage; } Surge;
static Surge g_surge[16];   /* one per Surge */
static long g_nsurge_up, g_nsurge_reset, g_nsurge_aim, g_nsurge_end;
static int surge_is(uint8_t *ch) {
    if (!is_char(ch)) return 0;
    uint8_t *cd = ((getp_t)B(0xb6a384))(ch); return cd && I32(cd, CD_PL_TYPE) == 1;
}
static Surge *surge_of(uint8_t *ch, int make) {
    int k; for (k = 0; k < 16 && g_surge[k].ch && !(g_surge[k].ch == ch && g_surge[k].id == I32(ch, 8)); k++) {}
    if (k < 16 && g_surge[k].ch) return &g_surge[k];
    if (!make) return NULL;
    if (k == 16) k = (int)(g_nsurge_up % 16);   /* full: reuse a slot (never with 10 brawlers) */
    g_surge[k] = (Surge){.ch = ch, .id = I32(ch, 8), .pt = now_tick(ch)};
    return &g_surge[k];
}
static void surge_tick(uint8_t *ch, int t) {   /* once per update of a Surge: the stages go when he is knocked out */
    Surge *s = surge_of(ch, 1);
    if ((I32(ch, 0x3c4) <= 0 || t > s->pt + 1) && s->stage) {
        if (g_superfix_dbg) LOG("[superfix] Surge: ch %d loses stage %d (hp %d, last update %d) tick %d\n", s->id, s->stage, I32(ch, 0x3c4), s->pt, t);
        s->stage = 0; g_nsurge_reset++; }
    s->pt = t;
}
void superfix_surge_down(void *ch) {   /* env.c: knocked out and kept for a teammate respawn (or Doug's revive) */
    if (!g_superfix || !mode() || !surge_is(ch)) return;
    Surge *s = surge_of(ch, 0);
    if (s && s->stage) { if (g_superfix_dbg) LOG("[superfix] Surge: ch %d knocked out at stage %d\n", s->id, s->stage); s->stage = 0; g_nsurge_reset++; }
}
int superfix_surge_stage(void *ch) {   /* Surge's stage, -1 if ch is not a Surge */
    if (!g_superfix || !mode() || !surge_is(ch)) return -1;
    Surge *s = surge_of(ch, 0); return s ? s->stage : 0;
}
void superfix_surge_super(void *ch) {   /* env.c: a charge (his super's jump) starts */
    if (!g_superfix || !mode() || !surge_is(ch) || I32(ch, 0x3c4) <= 0) return;
    Surge *s = surge_of(ch, 1);
    if (s->stage < SURGE_MAX) { s->stage++; g_nsurge_up++; }
    if (g_superfix_dbg) LOG("[superfix] Surge: ch %d super -> stage %d, tick %d\n", s->id, s->stage, now_tick(ch));
}
/* hyper.c's projectile spawn: a stage-2+ Surge's main shot (the projectile with a ChainBullet, data +0x180; its splits have
 * none) aimed SURGE_RANGE out along its aim from (x, y) (-1, -1: from him) -> 1 if *tx / *ty changed */
int superfix_surge_aim(void *ch, void *data, int x, int y, int *tx, int *ty) {
    if (!data || !PTR(data, 0x180) || superfix_surge_stage(ch) < 2) return 0;
    if (x == -1 && y == -1) { x = I32(ch, 0x38); y = I32(ch, 0x3c); }
    double dx = *tx - x, dy = *ty - y, len = sqrt(dx * dx + dy * dy);
    if (len < 1 || len >= SURGE_RANGE) return 0;
    *tx = x + (int)lround(dx * SURGE_RANGE / len); *ty = y + (int)lround(dy * SURGE_RANGE / len);
    g_nsurge_aim++;
    return 1;
}
/* spawnfix.c's chain at a projectile end: how many splits a Surge's shot makes (hit: it ended on an enemy it hit), n its
 * ChainBullets; n itself when the owner is not a Surge */
int superfix_surge_chain(void *owner, int hit, int n) {
    int st = superfix_surge_stage(owner);
    if (st < 0) return n;
    if (!hit) { g_nsurge_end++; return 0; }
    return st >= 3 ? SURGE_SPLITS : n;
}
int superfix_surge_speed(uint8_t *ch) {   /* the speed his stage adds (u/s), 0 below stage 1 */
    if (superfix_surge_stage(ch) < 1) return 0;
    uint8_t *cd = ((getp_t)B(0xb6a384))(ch); return cd ? I32(cd, CD_PL_SPEED) : 0;
}

/* Pearl (Cooker): her Heat (bsrl-sim #113). Her CharacterData UniqueProperty 17 gives her the special bar of type 6, max
 * UniquePropertyValue1 9000 (bar_fix.c). libg still fills it 50 a tick (the character update's 0xb420ac, type 6 in its
 * mask 0x1844) and still adds value x UniquePropertyValue2 (75) / max to her damage percent (0xb4b660, read when a cookie
 * is fired: +75 % at a full bar). What is compiled out is the spending, so the bar stayed full and every cookie hit for
 * x1.75 (a host run: 980 per cookie at power 11, volley after volley), and her super never used it:
 * - cookies (superfix_heat_spend): the projectile spawn 0xb4b79c reads a UniqueProperty 15 projectile's
 *   CustomUniquePropertyValue (CookerProjectile -380, plus a card of type 0x137) through 0xbb0d40 at 0xb4c31c and drops the
 *   result. The bl is redirected: the value is added to her bar (clamped to 0..max), after the cookie took its damage.
 * - super (superfix_heat_vent, from superfix.c's area spawn: her only area is her super's): the area takes her Heat percent
 *   at the spawn ("damage grows with the Heat spent", the guides; libg's area damage has no Heat term: 3100 at a full bar in
 *   a host run), its hits are scaled by it at env.c's damage root (heat_damage, through superfix_rage_damage: the area apply
 *   0xb2a4c0 passes the area's owner and no source object, so a hit of hers with no source in the spawn tick or the next;
 *   the Damage area hits once, at its start in the spawn), and
 *   the bar is emptied ("the super empties the Heat bar"), or keeps the share of a Heat Retention card (starfx_heat_keep:
 *   "Super will consume 50% less Heat"). */
#define HEAT_AREAS 16
#define HEAT_AREA_TICKS 1    /* ticks after the spawn tick a super's Heat percent is kept (its area hits at the start) */
static struct { void *owner; int pct, until; } g_heat_area[HEAT_AREAS];
static long g_nheat_spend, g_nheat_vent, g_nheat_dmg;
int starfx_heat_keep(int i) __attribute__((weak)); int env_char_owner(void *ch) __attribute__((weak));
static int heat_is(void *c) {   /* Pearl: a character whose data has UniqueProperty 17 and a bar (bar_fix.c's type 6) */
    if (!is_char(c)) return 0;
    void *d = ((getp_t)B(0xb6a384))(c);
    return d && ((geti_t)B(0xab3d04))(d) == 17 && I32(c, 0xc0c) > 0;
}
static int heat_pct(uint8_t *ch) {   /* libg's Heat term of 0xb4b660: value x UniquePropertyValue2 / max */
    void *d = ((getp_t)B(0xb6a384))(ch);
    return d ? ((geti_t)B(0xab436c))(d) * I32(ch, 0xbf8) / I32(ch, 0xc0c) : 0;
}
static int my_heat_spend(void *pdata, uint8_t *cards) {   /* at 0xb4c31c: x1 = the firing character + 0x48 (its card list) */
    int v = ((int (*)(void *, void *))B(0xbb0d40))(pdata, cards);
    if (!g_superfix || !g_st_on || !mode() || !cards || !v) return v;
    uint8_t *ch = cards - 0x48; if (!heat_is(ch)) return v;
    int mx = I32(ch, 0xc0c), h0 = I32(ch, 0xbf8), h = h0 + v;
    I32(ch, 0xbf8) = h < 0 ? 0 : h > mx ? mx : h; g_nheat_spend++;
    if (g_superfix_dbg) LOG("[superfix] Pearl's Heat: ch %d cookie %+d: %d -> %d of %d\n", I32(ch, 8), v, h0, I32(ch, 0xbf8), mx);
    return v;
}
/* superfix.c my_spawn_area: area a of owner ch was spawned (Pearl's: it takes her Heat percent; her bar is spent) */
void superfix_heat_vent(void *owner, void *a) {
    uint8_t *ch = owner;
    if (!g_superfix || !g_st_on || !mode() || !a || !heat_is(ch)) return;
    int p = heat_pct(ch), h0 = I32(ch, 0xbf8), t = now_tick(ch), k = 0;
    int keep = starfx_heat_keep && env_char_owner ? starfx_heat_keep(env_char_owner(ch)) : 0;
    for (int i = 0; i < HEAT_AREAS; i++) if (!g_heat_area[i].owner || g_heat_area[i].until < t) { k = i; break; }
    if (p > 0) { g_heat_area[k].owner = ch; g_heat_area[k].pct = p; g_heat_area[k].until = t + HEAT_AREA_TICKS; }
    I32(ch, 0xbf8) = keep > 0 && keep < 100 ? h0 * keep / 100 : 0; g_nheat_vent++;
    if (g_superfix_dbg) LOG("[superfix] Pearl's super: ch %d Heat %d -> %d, area %p +%d %%, tick %d\n", I32(ch, 8), h0, I32(ch, 0xbf8), a, p, t);
}
/* a hit of Pearl (`attacker`) with no source object (an area's): x the Heat percent her super took (superfix_heat_vent) */
static int heat_damage(void *attacker, void *src, int dmg) {
    if (src || !attacker) return dmg;
    for (int i = 0; i < HEAT_AREAS; i++)
        if (g_heat_area[i].owner == attacker && g_heat_area[i].until >= now_tick(attacker)) {
            g_nheat_dmg++; return (int)((long)dmg * (100 + g_heat_area[i].pct) / 100);
        }
    return dmg;
}

static int g_noil; static void oil_tick(uint8_t *ch, int t);   /* Amber's oil (below, before area_extra) */
/* enter hook on the character update 0xb3941c: ctx[0] = character */
static int g_last_tick = -1;
static void on_char_update(uint64_t *ctx) {
    uint8_t *ch = (uint8_t *)ctx[0];
    if (!g_superfix || !mode() || !is_char(ch)) return;
    int t = now_tick(ch); if (t < 0) return;
    if (t != g_last_tick) {   /* once per tick: drop the records of characters that left the object list */
        g_last_tick = t;
        int n; void **v = objects(ch, &n);
        for (int i = g_nst - 1; i >= 0 && v; i--) {
            int alive = 0;
            for (int k = 0; k < n && !alive; k++) alive = v[k] == g_st[i].ch && I32(v[k], 8) == g_st[i].ch_id;
            if (!alive) { g_st[i] = g_st[--g_nst]; g_nexpire++; }
        }
    }
    {   /* MountUp (Draco): libg never runs this component's tick (vtable +0x40 = 0xba0048; its mount ticks +0x38 stayed at
         * CustomValue 200 for 100 ticks after the mount in a host run, so a mounted Draco stayed mounted): run it once per
         * tick while mounted. It counts +0x38 down, adds the component data's +0xb8 / +0xc8 statuses (DragonRiderUltiSpeed:
         * shield 20, 2 ticks) through 0xb35dd0 each tick and dismounts at 0 (weapon swap 0xb35c3c, still a stub). */
        int nc = I32(ch, 0xa6c); void **c = PTR(ch, 0xa60);
        for (int i = 0; c && i < nc && i < 64; i++)
            if (c[i] && I32(c[i], 0x10) == 21 && I32(c[i], 0x38) > 0 && PTR(c[i], 8) == ch &&
                (*(void ***)c[i])[0x40 / 8] == (void *)B(0xba0048)) { ((void (*)(void *))B(0xba0048))(c[i]); g_nmount++; }
    }
    pierce_tick(ch);   /* Pierce's clip and second wave (above) */
    {   /* Two more component ticks libg never calls (hypercharge wave, issue #56):
         * - AreaEffectTrail (component type 19, ctor 0xb85514, tick 0xb855ac = vtable 0x1209568 +0x40; only
         *   OverchargedRedirecterSnakePet has one in its CharacterData: "the snakes from those jars leave a poison trail",
         *   TID_REDIRECTER_OVERCHARGE_DESC): every Values[0] (10) ticks it spawns its AreaEffects[0]
         *   (RedirecterOverchargedSnakePetPoisonTrailArea, a StatusEffect area: above) where the character stood (0xb2adcc +
         *   start 0xb29494). Run each tick.
         * - Brawler_MechaDude (type 28, ctor 0xb94f94, tick 0xb95154): the ctor sets +76 for a mech built after tick 20 (Meg's
         *   super); the tick's mech branch 0xb95214 then spawns, once, AreaEffects[0] (MechaDudeUltiSpawnExplosion) or, for
         *   a hypercharged mech (isOvercharged), [1] and [2] (MechaDudeUltiSpawnExplosionHyperCharged and the ...StatusArea
         *   slow: "enemies hit when Meg deploys the Mecha are slowed", TID_MECHA_DUDE_OVERCHARGE_DESC). Only that branch is
         *   run (the tick's other branch, small Meg's charge over time, stays off as before). */
        int nc = I32(ch, 0xa6c); void **c = PTR(ch, 0xa60);
        for (int i = 0; c && i < nc && i < 64 && I32(ch, 0x3c4) > 0; i++) {
            if (!c[i] || PTR(c[i], 8) != ch) continue;
            void *tk = (*(void ***)c[i])[0x40 / 8];
            if (I32(c[i], 0x10) == 19 && tk == (void *)B(0xb855ac)) { ((void (*)(void *))B(0xb855ac))(c[i]); g_ntrail++; }
            else if (I32(c[i], 0x10) == CT_ROCK && tk == (void *)B(ROCK_TICK)) rock_tick(ch, c[i], t);   /* Bolt's super (above) */
            else if (I32(c[i], 0x10) == CT_MENDER && tk == (void *)B(MENDER_TICK)) mender_tick(ch, c[i], t);   /* Glowy's tethers (above) */
            else if (I32(c[i], 0x10) == CT_SURGE && tk == (void *)B(SURGE_TICK)) surge_tick(ch, t);   /* Surge's stages (above) */
            else if (I32(c[i], 0x10) == 28 && tk == (void *)B(0xb95154) && U8(c[i], 76)) {
                ((void (*)(void *))B(0xb95214))(c[i]); g_nmech++;
                if (g_superfix_dbg) LOG("[superfix] mech deploy areas: ch %d tick %d\n", I32(ch, 8), t);
            }
        }
    }
    int shield = 0, invis = 0, any = 0, cc = 0, lose = 0, stasis = 0, silence = 0, full = 0, taunt = 0, fear = 0, lev = 0;
    for (int i = 0; i < g_nst; i++) {
        St *s = &g_st[i];
        if (s->ch != ch || s->ch_id != I32(ch, 8)) continue;
        int rate = I32(s->data, SE_RATE), dur = s->until - s->start;
        /* last trigger: e < duration with TriggerOnFirstTick, e <= duration without (both give duration / rate triggers) */
        int last = U8(s->data, SE_FIRST) ? s->until - 1 : s->until;
        while (s->next <= t && s->next <= last && I32(ch, 0x3c4) > 0) {
            trigger(s, t);
            s->next = rate > 0 ? s->next + rate : 0x7fffffff;
            if (rate > 0 && dur / rate > 64) break;   /* belt and braces for long effects added long ago */
        }
        if (t >= s->until || (U8(s->data, SE_SRCDEATH) && s->src_id >= 0 && !by_id(ch, s->src_id))) {
            if (g_superfix_dbg) LOG("[superfix] st: end %d on ch %d tick %d (%d ticks)\n", data_id(s->data), I32(ch, 8), t, t - s->start);
            g_st[i--] = g_st[--g_nst]; g_nexpire++; continue;
        }
        any = 1;
        if (!pulse_on(s, t)) continue;
        int sp = I32(s->data, SE_SHIELD), iv = I32(s->data, SE_INVIS);
        if (sp > shield) shield = sp;
        if (iv > invis) invis = iv;
        cc |= U8(s->data, SE_CCIMM); lose |= U8(s->data, SE_LOSECTL); stasis |= U8(s->data, SE_STASIS);
        silence |= U8(s->data, SE_SILENCE); full |= U8(s->data, SE_FULLSTUN);
        taunt |= U8(s->data, SE_TAUNT); fear |= U8(s->data, SE_FEAR);
        lev |= s->lev;   /* issue #64: a Levitation status from an area (Starr Nova's device) */
    }
    if (lev != U8(ch, CH_LEVITATE)) {
        if (lev) g_nlev++;
        if (g_superfix_dbg) LOG("[superfix] st: ch %d levitating %d tick %d\n", I32(ch, 8), lev, t);
        U8(ch, CH_LEVITATE) = lev;
    }
    (void)any;
    {   int z = zone_get(ch, ZN_SMOKE, t); if (z > invis) invis = z; }   /* SmokeScreen areas (superfix_status_area) */
    {   int z = zone_get(ch, ZN_SHIELD, t); if (z > shield) shield = z; }   /* a gadget's shield (superfix_status_shield) */
    I32(ch, CH_SHIELD) = shield;   /* nothing in this libg writes these: ours */
    I32(ch, CH_INVIS) = invis;
    {   /* issue #19: crowd control. A CcImmunity status keeps LosePlayerControl / FullStun / Silence off and clears the stun
         * ticks (Mortis's bats, Kenji's hide, Rico's star power ...); Stasis is not crowd control there (it freezes the
         * character itself). Host-side silences (projectile SilenceDurationMS, Silence areas: superfix_cc.c) add theirs. */
        extern int superfix_cc_silenced(uint8_t *, int) __attribute__((weak));
        if (superfix_cc_silenced && superfix_cc_silenced(ch, t)) silence = 1;
        if (cc) { lose = full = silence = taunt = fear = 0; I32(ch, CH_STUN_TICKS) = 0; }
        if (lose && !U8(ch, CH_LOSECTL) && !stasis && !U8(ch, CH_STASIS) && I32(ch, CH_STUN_TICKS) <= 0) g_nstun++;
        U8(ch, CH_CCIMM) = cc; U8(ch, CH_LOSECTL) = lose; U8(ch, CH_STASIS) = stasis; U8(ch, CH_SILENCE) = silence;
        U8(ch, CH_FULLSTUN) = full; U8(ch, CH_TAUNT) = taunt; U8(ch, CH_FEAR) = fear;
        extern void superfix_cc_tick(uint8_t *) __attribute__((weak)); if (superfix_cc_tick) superfix_cc_tick(ch);
        extern void newbrawl_tick(uint8_t *) __attribute__((weak)); if (newbrawl_tick) newbrawl_tick(ch);   /* bsrl-sim #31: Vince */
        extern void newbrawl_nov_tick(uint8_t *) __attribute__((weak)); if (newbrawl_nov_tick) newbrawl_nov_tick(ch);   /* #31: Thunder Frogs, Rey, Ruby */
        extern void superfix_summon_area(uint8_t *) __attribute__((weak)); if (superfix_summon_area) superfix_summon_area(ch);   /* issue #19 final */
        if (g_noil) oil_tick(ch, t);   /* Amber's oil (below) */
        extern void superfix_cc_switch(uint8_t *, int) __attribute__((weak));   /* issue #19 final: Angelo's SwitchSkill area */
        if (superfix_cc_switch) superfix_cc_switch(ch, zone_get(ch, ZN_SWITCH, t));
    }
    if (g_superfix_dbg) {   /* MountUp (component type 21, char +0xa60 / count +0xa6c): its mount ticks +0x38 (0xb50be8) */
        int nc = I32(ch, 0xa6c); void **c = PTR(ch, 0xa60);
        for (int i = 0; c && i < nc && i < 64; i++) if (c[i] && I32(c[i], 0x10) == 21) {
            static void *last_c; static int last_v = -1;
            if (c[i] != last_c || I32(c[i], 0x38) != last_v) {
                if (I32(c[i], 0x38) == 0 || last_v <= 0 || I32(c[i], 0x38) % 10 == 0)
                    LOG("[superfix] st: mount ch %d ticks %d tick %d\n", I32(ch, 8), I32(c[i], 0x38), t);
                last_c = c[i]; last_v = I32(c[i], 0x38);
            }
        }
    }
    if (g_superfix_dbg && ((geti_t)B(0xb34de4))(ch) & 1) {   /* brawlers: HP drops, with the shield in force */
        static struct { int id, hp, tick; } hp[64]; static int nhp;
        int id = I32(ch, 8), h = I32(ch, 0x3c4), k;
        for (k = 0; k < nhp && hp[k].id != id; k++) {}
        if (k == nhp) { if (nhp == 64) return; hp[nhp++] = (typeof(hp[0])){id, h, t}; return; }
        if (h < hp[k].hp) LOG("[superfix] st: hp ch %d %d -> %d (-%d) tick %d shield %d invis %d\n", id, hp[k].hp, h, hp[k].hp - h, t, shield, invis);
        hp[k].hp = h; hp[k].tick = t;
    }
}

/* issue #19: speed and damage modifiers of a character's live statuses (in their on phases), for env.c's mover hook
 * (rec_move) and damage root (my_root). Combined per field like the client's own aggregator 0xba7060 / 0xba78d0 (which the
 * client only runs on network-decoded statuses): Stacking statuses add up (one per source: the same data re-added by the same
 * source counts once), the others count with their largest value, and the field is the larger of the two. Returns 0 if the character has no speed or damage modifier. */
/* end the statuses a character gave itself in the last `within` ticks (Kenji's SamuraiHide from his super's cast, which
 * CancelOnCharge ends when the slash goes off: superfix_moves.c); the aggregates drop at its next update */
void superfix_status_cancel(uint8_t *ch, int within) {
    if (!ch) return;
    int t = now_tick(ch), id = I32(ch, 8);
    for (int i = 0; i < g_nst; i++) { St *s = &g_st[i];
        if (s->ch == ch && s->ch_id == id && s->src_ch == ch && t < s->until && t - s->start <= within) s->until = t; }
}
typedef struct { int spd_bp, spd_ba, spd_rp, spd_ra, dmg_bp, dmg_rp, recv_bp, recv_ba; } StMods;
/* Alli's super (StalkerUltiDamageTargetCurrentHpBoost: DamageBoostTargetCurrentHealthPercent 25, CancelOnChargeEnd): the
 * character's largest live DamageBoostTargetCurrentHealthPercent, for env.c's damage root (the client's own use of it, the
 * area apply at 0xb2a314, reads an aggregate +0x96c that only the network decode writes; env.c applies it to every hit
 * instead, so +0x96c stays 0). CancelOnChargeEnd: the charge tick 0xb3ae74 calls the manager's 0xba3274(char +0x890), a bare
 * `ret`, where a charge ends (0xb3e16c, after it clears the active charge +0x6d8); my_charge_end ends those statuses after that tick
 * ("the next main attack", her dash). The other 0xba3274 calls (0xb41060, 0xb41148, 0xb4a168) are left alone. */
static int st_field(uint8_t *ch, int off, uint8_t *src);
int superfix_status_hp_boost(uint8_t *ch) { return st_field(ch, SE_HPBOOST, NULL); }
/* Wendy's dome (issue #113; FutureGirlTurretArea, a StatusEffect area that follows her generator FutureGirlTurret, gives
 * FutureGirlTurretAreaStatusEffect, DamagePercentRedirectToSource 75, 10 ticks, Refreshable, every 5 ticks to the heroes
 * of her team inside its Radius 2000). No client code reads the column (store 0xba470c, the loader's only use). Returns
 * the largest such percent over ch's live statuses whose source character (the generator, the area's owner) still
 * stands, and that source in *src; 0 when none: the dome ends with its generator, though the 10-tick status outlives it. */
int superfix_status_redirect(uint8_t *ch, uint8_t **src) {
    *src = NULL;
    if (!g_superfix || !mode() || !g_nst || !ch) return 0;
    int t = now_tick(ch), id = I32(ch, 8), best = 0; if (t < 0) return 0;
    for (int i = 0; i < g_nst; i++) {
        const St *s = &g_st[i];
        if (s->ch != ch || s->ch_id != id || t >= s->until || !pulse_on(s, t) || s->src_id < 0) continue;
        int v = I32(s->data, SE_REDIRECT); if (v <= best) continue;
        uint8_t *g = by_id(ch, s->src_id);
        if (!is_char(g) || g == ch || I32(g, 0x3c4) <= 0) continue;
        best = v; *src = g;
    }
    return best > 100 ? 100 : best;
}
static long g_ncharge_end;
/* ch's charge ended: its CancelOnChargeEnd statuses end with this tick. Also env.c's charge_end for a gadget's charge
 * (issue #46 batch 4, Max's SpeedyGadgetDashShield), so the shield ends with the dash whichever end path libg took; a
 * second call in the same tick leaves the statuses as the first one set them. */
void superfix_status_charge_end(uint8_t *ch) {
    if (!g_superfix || !ch) return;
    int t = now_tick(ch), id = I32(ch, 8);
    for (int i = 0; i < g_nst; i++) { St *s = &g_st[i];
        if (s->ch == ch && s->ch_id == id && t < s->until && U8(s->data, SE_CANCEL_CHARGE_END)) {
            s->until = t + 1; g_ncharge_end++;   /* through this tick: the charge's last hit comes after this call */
            if (g_superfix_dbg) LOG("[superfix] st: %d on ch %d ends with the charge, tick %d\n", data_id(s->data), id, t);
        } }
}
static void my_charge_end(void *cont) {
    if (!g_superfix || !cont || (uint64_t)__builtin_return_address(0) != (uint64_t)B(0xb3e170)) return;
    superfix_status_charge_end((uint8_t *)cont - 0x890);
}
int superfix_status_mods(uint8_t *ch, StMods *m) {
    memset(m, 0, sizeof *m);
    if (!g_superfix || !mode() || !ch || (!g_nst && !g_nzn)) return 0;
    int t = now_tick(ch); if (t < 0) return 0;
    static const int off[8] = {SE_SPD_BP, SE_SPD_BA, SE_SPD_RP, SE_SPD_RA, SE_DMG_BP, SE_DMG_RP, SE_RECV_BP, SE_RECV_BA};
    int sum[8] = {0}, mx[8] = {0}, any = 0, id = I32(ch, 8);
    for (int i = 0; i < g_nst; i++) {
        const St *s = &g_st[i];
        if (s->ch != ch || s->ch_id != id || t >= s->until || !pulse_on(s, t)) continue;
        int dup = 0;   /* a Stacking status re-added by the same source counts once (Draco's 2-tick mount speed, re-added each tick) */
        if (U8(s->data, SE_STACK))
            for (int j = 0; j < i && !dup; j++) dup = g_st[j].ch == ch && g_st[j].ch_id == id && g_st[j].data == s->data &&
                                                   g_st[j].src_obj == s->src_obj && g_st[j].src_id == s->src_id && t < g_st[j].until;
        if (dup) continue;
        for (int k = 0; k < 8; k++) {
            int v = I32(s->data, off[k]); if (v <= 0) continue;
            any = 1;
            if (U8(s->data, SE_STACK)) sum[k] += v; else if (v > mx[k]) mx[k] = v;
        }
    }
    {   int zb = zone_get(ch, ZN_DMG, t); if (zb > 0) { any = 1; if (zb > mx[4]) mx[4] = zb; } }   /* DamageBoost areas */
    if (!any) return 0;
    int *o = (int *)m; for (int k = 0; k < 8; k++) o[k] = sum[k] > mx[k] ? sum[k] : mx[k];
    return 1;
}
/* the move speed (units/s) a character with base speed `base` moves at under its statuses (and R-T's split speed,
 * superfix_split_speed; Bolt's speed ramp, rock_tick, scales the base first, Ash's Rage adds to it), -1 = no speed modifier.
 * Boosts first (base * (100 + percent) / 100 + absolute), then slows ((...) * (100 - percent) / 100 - absolute), floored at
 * 0 (SpeedReducePercent 100 = a root: Kenji's hide, Morningstar's root). The order and the floor are this host's choice:
 * the server code that does it is not in the client build. */
int superfix_split_speed(uint8_t *ch) __attribute__((weak));   /* superfix_moves.c: R-T's split speed (absolute) */
int hyper_slow_pct(uint8_t *ch) __attribute__((weak));         /* hyper.c: Cordelius's hypercharged realm slow (percent) */
int superfix_status_speed(uint8_t *ch, int base) {
    StMods m; if (base <= 0) return -1;
    int rq = g_superfix && mode() && ch ? rock_speed_q(ch) : 0;   /* Bolt's speed ramp (rock_tick): base x permille */
    if (rq > 1000) base = (int)((long)base * rq / 1000);
    int rl = g_superfix && g_st_on && mode() && rage_is(ch) ? rage_level(ch) : 0;   /* Ash's Rage level: + RAGE_SPEED each */
    if (rl) base += RAGE_SPEED * rl;
    int sb = g_superfix && mode() && ch ? superfix_surge_speed(ch) : 0;   /* Surge's stage 1+ speed (surge_tick) */
    base += sb;
    int own = rq > 1000 || rl || sb;
    int extra = superfix_split_speed ? superfix_split_speed(ch) : 0, slow = hyper_slow_pct ? hyper_slow_pct(ch) : 0;
    if (!superfix_status_mods(ch, &m)) { if (extra <= 0 && slow <= 0) return own ? base : -1; memset(&m, 0, sizeof m); }
    m.spd_ba += extra > 0 ? extra : 0;   /* added like a status's SpeedBoostAbsolute */
    if (slow > m.spd_rp) m.spd_rp = slow;   /* like a non-Stacking status's SpeedReducePercent */
    if (!m.spd_bp && !m.spd_ba && !m.spd_rp && !m.spd_ra) return own ? base : -1;
    long v = (long)base * (100 + m.spd_bp) / 100 + m.spd_ba;
    int rp = m.spd_rp > 100 ? 100 : m.spd_rp;
    v = v * (100 - rp) / 100 - m.spd_ra;
    return v > 0 ? (int)v : 0;
}
/* 1 if the character cannot move or attack now (the game's own 0xb38b54 test: lose control, stasis, stun ticks) */
int superfix_status_blocked(uint8_t *ch) {
    return ch && (U8(ch, CH_LOSECTL) || U8(ch, CH_STASIS) || I32(ch, CH_STUN_TICKS) > 0);
}
int superfix_status_silenced(uint8_t *ch) { return ch && U8(ch, CH_SILENCE); }
int superfix_status_cc_immune(uint8_t *ch) { return ch && U8(ch, CH_CCIMM); }
int superfix_status_feared(uint8_t *ch) { return ch && (U8(ch, CH_TAUNT) || U8(ch, CH_FEAR)); }   /* taunted or feared */
/* ticks until superfix_status_blocked ends (the longest of the stun ticks and the statuses that set the two bytes), 0 = not
 * blocked; a read for env.c's status_publish: changes nothing */
int superfix_status_stun_left(uint8_t *ch) {
    if (!superfix_status_blocked(ch)) return 0;
    int t = now_tick(ch), id = I32(ch, 8), left = I32(ch, CH_STUN_TICKS) > 1 ? I32(ch, CH_STUN_TICKS) : 1;
    for (int i = 0; i < g_nst; i++) { const St *s = &g_st[i];
        if (s->ch == ch && s->ch_id == id && ((U8(ch, CH_LOSECTL) && U8(s->data, SE_LOSECTL)) || (U8(ch, CH_STASIS) && U8(s->data, SE_STASIS))) &&
            s->until - t + 1 > left) left = s->until - t + 1; }   /* + 1: the bytes still hold in the tick the status ends in */
    return left;
}

/* one int field over a character's live statuses (in their on phases), combined like superfix_status_mods: Stacking
 * statuses add up once per source, the others count with their largest value, the larger of the two wins. src != NULL:
 * only the statuses that character gave. */
static int st_field(uint8_t *ch, int off, uint8_t *src) {
    if (!g_nst || !ch) return 0;
    int t = now_tick(ch); if (t < 0) return 0;
    int sum = 0, mx = 0, id = I32(ch, 8), sid = src ? I32(src, 8) : -1;
    for (int i = 0; i < g_nst; i++) {
        const St *s = &g_st[i];
        if (s->ch != ch || s->ch_id != id || t >= s->until || !pulse_on(s, t)) continue;
        if (src && s->src_id != sid) continue;
        int v = I32(s->data, off); if (v <= 0) continue;
        if (!U8(s->data, SE_STACK)) { if (v > mx) mx = v; continue; }
        int dup = 0;
        for (int j = 0; j < i && !dup; j++) dup = g_st[j].ch == ch && g_st[j].ch_id == id && g_st[j].data == s->data &&
                                               g_st[j].src_obj == s->src_obj && g_st[j].src_id == s->src_id && t < g_st[j].until;
        if (!dup) sum += v;
    }
    return sum > mx ? sum : mx;
}
/* issue #19: reload. The skill tick 0xb7b268 adds dt * 1000 / T to the ammo charge (skill +0x18) at 0xb7cbd8, T from
 * 0xb80b58(skill, ch), which ends with T = T * 100 / (100 + max(r, -99)), r = 0xb38e04(ch): the status reload aggregate,
 * compiled out (`mov w0, wzr; ret`, its only caller 0xb80c84). DecreaseReloadTimePercent p (Starr Nova's hypercharged
 * super 90, Nita's and Surge's buddy statuses) shortens T to T * (100 - p) / 100, so r = 100 p / (100 - p); p is capped at
 * 95 (r 1900, a 20x faster reload) so T never reaches 0. */
static long g_nreload, g_nsteal;
int gear_reload_pct(int i); int starfx_reload_pct(int i, uint8_t *ch); int env_char_owner(void *ch);   /* gear.c (bsrl-sim #51): ReloadSpeed's r; env.c: the brawler's player */
static int my_reload_pct(uint8_t *ch) {
    if (!g_superfix || !mode() || !is_char(ch)) return 0;
    int g = gear_reload_pct(env_char_owner(ch)) + starfx_reload_pct(env_char_owner(ch), ch);   /* gear round: ReloadSpeed adds its percent to the aggregate; star power round (#47): Berserker */
    int p = st_field(ch, SE_RELOAD, NULL), z = zone_get(ch, ZN_RELOAD, now_tick(ch));   /* z: Edgar's area, already r */
    if (p <= 0 && z <= 0) return g;
    if (p > 95) p = 95;
    g_nreload++;
    int r = p > 0 ? 100 * p / (100 - p) : 0;
    return (r > z ? r : z) + g;
}
/* issue #19: lifesteal. The damage root heals the attacker by damage x pct / 100 at 0xb439c4 (0xb41554 with the attacker's
 * CharacterData, kind 4) when pct = 0xba3258(victim +0x890, attacker) >= 1, a manager query compiled out (`mov w0, wzr;
 * ret`, one caller 0xb43954). In the shipped data it is SourceLifeSteal (+0x110: the victim's statuses the attacker gave it;
 * Bull's first gadget 25) and, added here, the attacker's own LifeSteal (+0x10c: Starr Nova's super 30). The damage it
 * scales is the root's w21, the amount env.c's my_root passed in. */
static int my_lifesteal_pct(void *cont, uint8_t *att) {
    if (!g_superfix || !mode() || !cont || !is_char(att)) return 0;
    uint8_t *victim = (uint8_t *)cont - 0x890;
    int p = (is_char(victim) ? st_field(victim, SE_SRC_LIFESTEAL, att) : 0) + st_field(att, SE_LIFESTEAL, NULL);
    if (p > 0) { g_nsteal++; if (g_superfix_dbg) LOG("[superfix] st: lifesteal ch %d -> ch %d: %d %%\n", I32(att, 8), is_char(victim) ? I32(victim, 8) : -1, p); }
    return p;
}
/* issue #19: taunt and fear. 1 = taunted (Ollie's super and gadgets, Colette's charm: it walks to the status's source and
 * does not attack), 2 = feared (Glowy's super: it walks away from the source and does not attack), 0 = neither (or CC
 * immune, or the source is gone). *x, *y = the source's position. The newest such status wins. libg has no code for either
 * (no reader of char +0x985 / +0x986): env.c applies it to the policy's actions (apply_actions), the native AI's moves
 * (rec_move) and attacks (my_skill_block). Not attacking is this host's reading of the game: the real rule is server code. */
int superfix_status_taunt(uint8_t *ch, int *x, int *y) {
    if (!g_superfix || !mode() || !is_char(ch) || !g_nst || U8(ch, CH_CCIMM)) return 0;
    int t = now_tick(ch), id = I32(ch, 8), kind = 0, best = -1;
    if (t < 0) return 0;
    for (int i = 0; i < g_nst; i++) {
        const St *s = &g_st[i];
        if (s->ch != ch || s->ch_id != id || t >= s->until || s->src_id < 0 || !pulse_on(s, t)) continue;
        int k = U8(s->data, SE_TAUNT) ? 1 : U8(s->data, SE_FEAR) ? 2 : 0;
        if (!k || s->start < best) continue;
        uint8_t *src = by_id(ch, s->src_id);
        if (!src || src == ch || I32(src, 0x3c4) <= 0) continue;
        best = s->start; kind = k; *x = I32(src, 0x38); *y = I32(src, 0x3c);
    }
    return kind;
}

/* issue #19 final: Edgar's hypercharged super area (EnragerOverchargeSuper): extra percent on the super charge his hits
 * give (env.c my_charge), 0 = none. Issue #46: plus the UltiChargeBoostPercent (+0xc4) of every status in the store, as the
 * table gives it: Surge's PowerLevelerExtraUltiCharge 30 and Moe's gadget 50, and also two non-gadget rows that were stored
 * with no effect before, RockWeaponDamageBoost 50 and DaredevilSpUltiChargeRate 30 */
int superfix_status_charge_pct(uint8_t *ch) {
    if (!g_superfix || !mode() || !is_char(ch)) return 0;
    int t = now_tick(ch);   /* the kinds add up [?]: Bo's totem with Edgar's hypercharge, a status's UltiChargeBoostPercent */
    return zone_get(ch, ZN_CHARGE, t) + zone_get(ch, ZN_TOTEM, t) + st_field(ch, SE_CHARGE, NULL);
}
static int g_st_on;
int superfix_status_live(void) { return g_superfix && g_st_on; }   /* issue #46: gadget_self.c puts statuses in this store */

/* StatusEffect (type 36) areas, from superfix.c's area tick hook (0xb28c0c) */
typedef struct { void *a, *d; int start, end, next, n; } AreaRec;
#define AR_MAX 128
static AreaRec g_ar[AR_MAX]; static int g_nar;
typedef void (*apply_t)(void *, void *, int, int, void *, void *, int, int, int, int, int);   /* 0xb35dd0 */
static AreaRec *area_rec(uint8_t *a, uint8_t *d, int t, int first) {   /* this area's record, made at its first tick */
    int k;
    for (k = 0; k < g_nar && !(g_ar[k].a == a && g_ar[k].d == d && g_ar[k].start == I32(a, 0xd0)); k++) {}
    if (k == g_nar) {   /* forget the areas whose end tick (+0xd8, start +0xd0) has passed */
        for (int i = g_nar - 1; i >= 0; i--) if (g_ar[i].end < t) g_ar[i] = g_ar[--g_nar];
        if (g_nar >= AR_MAX) { g_nar = 0; LOG("[superfix] status: area records full, reset\n"); }
        k = g_nar++;
        g_ar[k] = (AreaRec){a, d, I32(a, 0xd0), I32(a, 0xd8), first, 0};
    }
    return &g_ar[k];
}
/* SameAreaEffectCanNotDamageMs (area data +0x164, the loader's column read at 0xa95a04): a character an area of this data
 * touched is left alone by every area of the same data for that long. Max's drinks (SpeedyOverchargedArea2, 1000 ms):
 * two drinks landing next to each other (two teammates side by side, or a teammate beside Max) give 25 %, not 50 %. */
typedef struct { void *d; int id, from, until; } Imm;
#define IMM_MAX 64
static Imm g_imm[IMM_MAX]; static int g_nimm; static long g_nimm_skip;
static int same_area_immune(uint8_t *d, uint8_t *o, int t) {   /* 1 = skip o; else o is marked now */
    int ms = I32(d, 0x164), id = I32(o, 8);
    if (ms <= 0) return 0;
    for (int i = 0; i < g_nimm; i++)
        if (g_imm[i].d == d && g_imm[i].id == id && t >= g_imm[i].from && t < g_imm[i].until) { g_nimm_skip++; return 1; }
    int k = -1;
    for (int i = 0; i < g_nimm && k < 0; i++) if (g_imm[i].until <= t || g_imm[i].from > t) k = i;   /* a lapsed slot */
    if (k < 0) k = g_nimm < IMM_MAX ? g_nimm++ : 0;
    g_imm[k] = (Imm){d, id, t, t + (ms + 49) / 50};   /* 50 ms ticks */
    return 0;
}
/* issue #19 leftovers: area types the area apply 0xb29494 drops at its type gate (mask 0x10400440000015 at 0xb29600 after
 * env.c's Dot / Hot patch, plus the list at 0xb296b4) and nothing else in libg reads. Type ints from the loader 0xa96604.
 *   SmokeScreen 1 (Sandy's super, Leon's NinjaInvisibleArea, Daredevil's hide gadget): the owner's team inside is invisible
 *     (level 1: encode.c hides it from enemies beyond 1200 u) while inside.
 *   DamageBoost 10 (8-Bit's booster): the owner's team inside deals Damage +0x134 percent more (my_root, as DamageBoostPercent).
 *   Heal 3 (no pushback: the gate admits type 3 only with PushbackStrength +0x154 > 0) and HealRegen 17 (Poco's regen
 *     gadget): libg's own heal-over-time body runs once, at the area's first tick, with the data's type set to Hot 4 for the
 *     call (superfix.c's re-apply: +0xd0 / +0xd4 / +0xd8 and the type are restored), so the heal amount, its DamageScaleType
 *     and the team come from libg. HealRegen's CustomValue (100) is not used.
 *   Cleanse 23 (Poco's cleanse gadget): once, the owner's team inside loses every status an enemy gave it, its stun ticks and
 *     lose-control. Its CustomValue (80) is not used (an immunity after the cleanse is not modelled).
 *   Super charge areas, every SC_TICKS ticks while they live: CustomValue +0x13c through libg's super charge add
 *     0xb4f7f8(ch, amount, 5, 0xb6a884(area)) (the call and the field of the shipped ChargeSuperFromProjectiles code 0xb2aa00,
 *     without its modifier): EnemyChargeSuper 26 / AllyChargeSuper 29 (personal passive areas; Buster for 29), the owner,
 *     while an enemy / a teammate brawler is inside.
 *   ExtraSuperCharge 31 (Bo's totem, issue #64; the card's "increases allies' Super charging rate by <customValue1>%"):
 *     every tick, each brawler of the owner's team inside holds a ZN_TOTEM mark of CustomValue (50) percent for that tick,
 *     which superfix_status_charge_pct adds to the charge of each of his hits (env.c my_charge) [?] that "charging rate"
 *     means the charge per hit (the client has no other super charge source to scale).
 * Issue #19 final (libg reads none of these types; Max's drink projectiles: superfix.c my_spawn_area):
 *   ChargeSuper 18 (Max's hypercharged drink, SpeedyOverchargedArea2: "granting them 25% Super charge"): once, every brawler
 *     of the owner's team inside (Max too: the area has no owner rule) gets CustomValue (1000 = 25 % of the 4000 maximum)
 *     through 0xb4f7f8, once per SameAreaEffectCanNotDamageMs (same_area_immune) however many drinks land on it. [?] Max.
 *   GiveUlti 57 (Max's hypercharged main attack hit, SpeedyOverchargedBuddyWeaponArea at Max): once, every teammate brawler
 *     inside (not Max) gets Damage (300 = 7.5 %; the card text shows Damage "ultiChargeAsPercent") through 0xb4f7f8. [?]
 *     that the owner is left out.
 *   EnragerOverchargeSuper 32 (Edgar's hypercharged super, EnragerOverchargedUlti, 7 s): while it lives its owner reloads
 *     CustomValue % faster (50: my_reload_pct's r) and his hits charge his super CustomValue2 % more (150: env.c
 *     my_charge), wherever he is ("after using Super gain charging speed and reload speed for few seconds"). [?] which
 *     value is which and that both are percents: the texts give no numbers.
 *   SwitchSkill 33 (Angelo's InsectManUltiSwitchSkillArea, IsPersonal): while the owner is inside, his weapon is its
 *     SecondarySkill (InsectManWeaponPoison: "while in the cloud, Angelo's arrows become poisoned"), superfix_cc_switch.
 *   BulletSpin 40 (Darryl's hypercharged roll, BarrelBotOverchargeChargeArea, a trail area): at its first tick, CustomValue
 *     (2) BulletExplosionBullets leave it evenly spread, flying BulletExplosionBulletDistance x 100 units, the spread turned
 *     by SPIN_STEP degrees per tick of the battle ("shoots his shotguns around himself"). [?] the server's pattern.
 *   PetrolDistribution 19 (Amber's oil; the puddle and its ignition into PetrolFire, oil_add / oil_tick).
 *   HotAndOverheals 45 (Pam's hypercharged turret, MinigunOverchargedHealingStationHeal): the data's type is set to Hot 4 at
 *     its first area tick (and the apply run once), so libg heals with it as with the normal turret's HealingStationHeal;
 *     the overheal shield (OverHealTicks / MaxOverHeal / OverHealMultiplier) is superfix.c's turret heal + hyper.c's hyper_overheal.
 *   MeepleCheatArea 44 (Meeple's super, bsrl-sim #113): its wall pierce is libg's; Rule Bending's reload (cheat_zone).
 * Not done: SpeedBuff 11 / IncreaseHealth 22 (no row in use), ReloadSpeedBuff 12 (only MechaDudeReloadTower's area, a
 *   summon nothing spawns), ShootsProjectileToSource 51 (Mortis's hypercharged dash: its MortisOverchargedBulletSpawner area is
 *   never spawned in this build). Walls (MeepleWallSpawn 42, GladiatorWallSpawn 55) and HpBasedStun 43: spawnfix.c and
 *   superfix_cc.c. Notes: notes/issue19-final.md. */
#define SC_TICKS 20   /* super charge areas: CustomValue once a second (a guess: the rate is server code, not in the client) */
static long g_nsmoke_hits, g_nheal_area, g_ncleanse, g_ncharge, g_nspin;
#define SPIN_STEP 45   /* BulletSpin: degrees the spread turns per tick [?] (a trail area spawns every few ticks of the roll) */
long superfix_area_reach(uint8_t *a, uint8_t *d, uint8_t *o) __attribute__((weak));   /* superfix_cc.c: libg's target test */
/* Amber's oil (PetrolDistribution 19: PetrolDistributionArea r 800, OverchargedPetrolDistributionArea r 1600, the flask's
 * PetrolDistributionTrail r 300, PetrolDistributionGadget r 600; each lives 500 ms). The puddle they leave and its ignition
 * into PetrolFire are server state; libg reads neither (its one "PetrolFire" reference is the card text 0xaa9890). Here:
 * at its first tick each such area leaves an oil circle (its centre, Radius +0x12c) for its owner; a new spill after OIL_GAP
 * ticks replaces the owner's older oil ("One flask at a time!", TID_FIRE_DUDE_ULTI_DESC). From the character update, once
 * a projectile of the owner's main attack (CharacterData +0x260 weapon, Projectiles +0x58: her firebreathing, "that she can
 * then light up with her firebreathing") is inside one of her circles, the whole puddle burns: an area of PetrolFire (r 300,
 * 500 ms, enemy status PetrolFire 480 a second for 80 ticks every 10 ticks) is spawned every FIRE_STEP units over the oil
 * (the area chain of superfix.c's spawnAreaEffect: create 0xb2aefc, add 0xb63198, start 0xb29494), or of
 * PetrolFireOvercharged (2000 ms: "Oil keeps burning for 3 seconds after being lit on fire" - the data says 2 s) when the oil
 * came from the hypercharged OverchargedPetrolDistributionArea ("Super's oil spill area is increased"), and the oil is gone.
 * The StatusEffect areas then burn enemies through superfix_status_area. [?] the grid, OIL_GAP; the oil lasts until it is
 * lit or replaced (no lifetime in the data). Lit oil burns the bushes under it (bsrl-sim sp1, oil_ignite). Not modelled: the star powers' second puddle and reload. */
void *div_data(int id);   /* env.c: data row by global id */
#define OIL_MAX 48
#define OIL_GAP 40       /* [?] ticks: the flask's flight (CastingRange 22 at Speed 1750, ~1.3 s) leaves trail areas, a gap
                          * longer than that starts a new spill */
#define FIRE_STEP 400    /* a fire area every 400 units: PetrolFire's Radius 300 covers the square between (half diagonal 283) */
#define FIRE_MAX 48      /* fire areas per ignition (OverchargedPetrolDistributionArea's r 1600 needs ~50) */
typedef struct { uint8_t *owner; int owner_id, x, y, r, oc, kind, t; } Oil;
static Oil g_oil[OIL_MAX]; static int g_noil;
static void *g_fire, *g_fire_oc, *g_oil_oc; static int g_oil_init;
static long g_noil_add, g_nignite, g_nfire, g_noil_bush;
static void *row_named(int table, const char *name) {   /* hyper.c data_named: column 0 (0xcf6a28(row, 0)) == name */
    for (int idx = 0, miss = 0; idx < 4000 && miss < 64; idx++) {
        uint8_t *d = div_data(table * 1000000 + idx);
        if (!d) { miss++; continue; }
        miss = 0;
        void *s = PTR(d, 8) ? ((void *(*)(void *, int))B(0xcf6a28))(PTR(d, 8), 0) : NULL;
        if (s && (((int (*)(void *, const char *))B(0xe9779c))(s, name) & 1)) return d;
    }
    return NULL;
}
static void oil_init(void) {
    if (g_oil_init) return;
    g_oil_init = 1;
    g_fire = row_named(17, "PetrolFire"); g_fire_oc = row_named(17, "PetrolFireOvercharged");
    g_oil_oc = row_named(17, "OverchargedPetrolDistributionArea");
    LOG("[superfix] st: Amber's oil: fire areas %p / %p, hypercharged spill %p\n", g_fire, g_fire_oc, g_oil_oc);
}
static void oil_add(uint8_t *a, uint8_t *d, int t) {
    uint8_t *ow = PTR(a, 0x108);
    if (!is_char(ow)) return;
    oil_init();
    int last = -1;
    for (int i = 0; i < g_noil; i++) if (g_oil[i].owner == ow && g_oil[i].owner_id == I32(ow, 8) && g_oil[i].t > last) last = g_oil[i].t;
    if (last >= 0 && (t - last > OIL_GAP || t < last))   /* a new flask: the old puddle goes */
        for (int i = g_noil - 1; i >= 0; i--) if (g_oil[i].owner == ow && g_oil[i].owner_id == I32(ow, 8)) g_oil[i] = g_oil[--g_noil];
    if (g_noil >= OIL_MAX) return;
    g_oil[g_noil++] = (Oil){ow, I32(ow, 8), I32(a, 0x38), I32(a, 0x3c), I32(d, 0x12c), d == g_oil_oc, I32(a, 0xf8), t};
    g_noil_add++;
    static int nlog; if (nlog++ < 12 || g_superfix_dbg) LOG("[superfix] st: oil of ch %d at %d,%d r %d%s, tick %d\n", I32(ow, 8), I32(a, 0x38),
                                                       I32(a, 0x3c), I32(d, 0x12c), d == g_oil_oc ? " (hypercharged)" : "", t);
}
static void oil_ignite(uint8_t *ch, int t) {
    int oc = 0, np = 0, px[FIRE_MAX], py[FIRE_MAX], kind = 2;
    for (int i = 0; i < g_noil; i++) if (g_oil[i].owner == ch && g_oil[i].owner_id == I32(ch, 8)) {
        Oil *o = &g_oil[i]; oc |= o->oc; kind = o->kind;
        for (int gx = (o->x - o->r) / FIRE_STEP; gx <= (o->x + o->r) / FIRE_STEP + 1; gx++)
            for (int gy = (o->y - o->r) / FIRE_STEP; gy <= (o->y + o->r) / FIRE_STEP + 1; gy++) {
                long x = (long)gx * FIRE_STEP, y = (long)gy * FIRE_STEP, dx = x - o->x, dy = y - o->y; int k = 0;
                if (dx * dx + dy * dy > (long)o->r * o->r || np >= FIRE_MAX) continue;
                while (k < np && !(px[k] == x && py[k] == y)) k++;
                if (k == np) { px[np] = (int)x; py[np] = (int)y; np++; }
            }
        int k = 0;   /* a small circle no grid point falls in (a trail area): its centre */
        while (k < np && (long)(px[k] - o->x) * (px[k] - o->x) + (long)(py[k] - o->y) * (py[k] - o->y) > (long)o->r * o->r) k++;
        if (k == np && np < FIRE_MAX) { px[np] = o->x; py[np] = o->y; np++; }
    }
    /* bsrl-sim sp1: lit oil burns the bushes under it ("burns bushes": the research's card text and guides, no table column):
     * libg's circle tile destroy 0xa53b60 (env.c charge_break's call) with onlyBushes over each oil circle of ch */
    uint8_t *sim = ((getp_t)B(0xb6a378))(ch); void *map = sim ? PTR(sim, 0x68) : NULL;
    for (int i = 0; map && PTR(ch, 0x20) && i < g_noil; i++) if (g_oil[i].owner == ch && g_oil[i].owner_id == I32(ch, 8)) {
        ((int (*)(void *, int, int, int, int, int, int, int, int, void *))B(0xa53b60))(map, g_oil[i].x, g_oil[i].y, g_oil[i].r, 0,
            I32(ch, 0x80), I32(ch, 0x84), 0, 1, PTR(ch, 0x20));
        g_noil_bush++;
    }
    for (int i = g_noil - 1; i >= 0; i--) if (g_oil[i].owner == ch && g_oil[i].owner_id == I32(ch, 8)) g_oil[i] = g_oil[--g_noil];
    void *fd = oc && g_fire_oc ? g_fire_oc : g_fire;
    if (!fd || !PTR(ch, 0x20)) return;
    g_nignite++;
    for (int k = 0; k < np; k++) {
        void *f = ((void *(*)(void *, void *, int, int, int, int, int))B(0xb2aefc))(fd, ch, px[k], py[k], 0, kind, 0);
        if (!f) continue;
        ((void (*)(void *, void *))B(0xb63198))(PTR(ch, 0x20), f);
        ((void (*)(void *))B(0xb29494))(f);
        g_nfire++;
    }
    static int nlog; if (nlog++ < 10) LOG("[superfix] st: Amber's oil lit (ch %d, tick %d): %d %s areas\n", I32(ch, 8), t, np,
                                          fd == g_fire_oc ? "PetrolFireOvercharged" : "PetrolFire");
}
#define VT_PROJ 0x1209318
static void oil_tick(uint8_t *ch, int t) {   /* from the character update: one of ch's main attack projectiles in its oil? */
    int k = 0;
    while (k < g_noil && !(g_oil[k].owner == ch && g_oil[k].owner_id == I32(ch, 8))) k++;
    if (k == g_noil || I32(ch, 0x3c4) <= 0) return;
    uint8_t *cd = ((getp_t)B(0xb6a384))(ch), *wd = cd ? PTR(cd, 0x260) : NULL;   /* CharacterData WeaponSkill */
    void **wp = wd ? PTR(wd, 0x58) : NULL; int nwp = wd ? I32(wd, 0x64) : 0;      /* its Projectiles */
    uint8_t *sim = ((getp_t)B(0xb6a378))(ch), *h = sim ? PTR(sim, 0) : NULL;   /* the battle's object list (env.c snap2) */
    void **v = h ? PTR(h, 0) : NULL; int n = h ? I32(h, 12) : 0;
    for (int i = 0; wp && v && i < n; i++) {
        uint8_t *p = v[i];
        if (!p || (int)((uint8_t *)PTR(p, 0) - g_libg->base) != VT_PROJ || PTR(p, 0xe0) != ch) continue;   /* ch's own */
        void *pd = ((getp_t)B(0xb6a384))(p); int w = 0;
        while (w < nwp && w < 8 && wp[w] != pd) w++;
        if (w == nwp || w == 8) continue;
        for (int j = 0; j < g_noil; j++) {
            Oil *o = &g_oil[j]; long dx = I32(p, 0x38) - o->x, dy = I32(p, 0x3c) - o->y;
            if (o->owner == ch && o->owner_id == I32(ch, 8) && dx * dx + dy * dy <= (long)o->r * o->r) { oil_ignite(ch, t); return; }
        }
    }
}
/* bsrl-sim #113: Meeple's Critical Success (MeepleCheatArea 44: MeepleSuperArea r 1000, the hypercharged
 * MeepleOverchargedSuperArea r 1300, 10 s). Its wall pierce ("allowing all team projectiles in the Super area to pierce
 * through environment", TID_MEEPLE_ULTI_DESC) is libg's own: measured (meeple_check), her shots and her teammates' from inside
 * the zone go through walls, an enemy's from inside do not, and none once the zone is gone. Rule Bending (Meeple_unique_2,
 * super_area_recharge_buff, Value 20: "Critical success also increases allies reload speed within the area by 20%") has no
 * reader in this libg: here, at every tick of the area, every live brawler of the owner's team within libg's reach of the
 * area (0xb2b298; Meeple too) gets the Value in the reload aggregate (zone mark ZN_RELOAD, already r: T x 100 / (100 + r))
 * when the area's owner carries the card (starfx.c starfx_area_reload).
 * Not done: the hypercharged MeepleOverchargedPassWall status's MoveThroughWalls / Water (no mover reader). */
static long g_ncheat_reload;
int starfx_area_reload(int i);   /* starfx.c: Rule Bending's Value of player i's card, 0 without it */
static void cheat_zone(uint8_t *a, uint8_t *d, uint8_t *owner, int t) {
    int rb = is_char(owner) ? starfx_area_reload(env_char_owner(owner)) : 0;
    if (rb <= 0) return;
    int n, team = ((geti_t)B(0xb6a820))(a), ax = I32(a, 0x38), ay = I32(a, 0x3c); void **v = objects(owner, &n);
    for (int i = 0; v && i < n; i++) {
        uint8_t *o = v[i];
        if (!is_char(o) || I32(o, 0x3c4) <= 0 || ((geti_t)B(0xb6a820))(o) != team || !(((geti_t)B(0xb34de4))(o) & 1)) continue;
        long dx = I32(o, 0x38) - ax, dy = I32(o, 0x3c) - ay, rr = ((int (*)(void *, void *))B(0xb2b298))(d, o);
        if (dx * dx + dy * dy <= rr * rr) { zone_mark(o, ZN_RELOAD, rb, t); g_ncheat_reload++; }
    }
}
static void area_extra(uint8_t *a, uint8_t *d, int type) {
    uint8_t *owner = PTR(a, 0x108);
    if (!owner) return;
    int t = now_tick(a); if (t < 0) return;
    if (type == 44) { cheat_zone(a, d, owner, t); return; }   /* Meeple's super (above) */
    if (type == 3 && I32(d, 0x154) > 0) return;   /* libg's gate let it through */
    if (type == 19) { AreaRec *r = area_rec(a, d, t, t); if (r->n++ == 0) oil_add(a, d, t); return; }   /* Amber's oil (above) */
    if (type == 32 || type == 33) {   /* issue #19 final: the owner's marks, every tick of the area */
        if (type == 32) { zone_mark(owner, ZN_RELOAD, I32(d, 0x13c), t); zone_mark(owner, ZN_CHARGE, I32(d, 0x140), t); }
        else if (I32(owner, 0x3c4) > 0 && superfix_area_reach && superfix_area_reach(a, d, owner) >= 0) zone_mark(owner, ZN_SWITCH, 1, t);
        return;
    }
    if (type == 45) {   /* Pam's hypercharged turret: from now on a Hot area for libg; run its first apply as one */
        int d0 = I32(a, 0xd0), d4 = I32(a, 0xd4), d8 = I32(a, 0xd8);
        I32(d, 0x118) = 4; ((void (*)(void *))B(0xb29494))(a);
        I32(a, 0xd0) = d0; I32(a, 0xd4) = d4; I32(a, 0xd8) = d8; g_nheal_area++;
        LOG("[superfix] st: HotAndOverheals area %d now Hot (owner ch %d)\n", data_id(d), I32(owner, 8));
        return;
    }
    if (type == 40) {   /* Darryl's hypercharged roll: bullets around the trail area, once */
        AreaRec *r = area_rec(a, d, t, t); if (t < r->next) return; r->next = 0x7fffffff;
        uint8_t *bullet = PTR(d, 0x78); int n = I32(d, 0x13c), dist = I32(d, 0x144) * 100, dmg = I32(a, 0xe8) > 0 ? I32(a, 0xe8) : I32(d, 0x134);
        if (!bullet || n < 1 || n > 16) return;
        void *sim = ((getp_t)B(0xb6a378))(owner); int x = I32(a, 0x38), y = I32(a, 0x3c);
        for (int i = 0; i < n; i++) {
            int ang = (t * SPIN_STEP + 360 * i / n) % 360;
            int vx = ((int (*)(int))B(0xd005e0))(ang + 0x5a), vy = ((int (*)(int))B(0xd005e0))(ang);   /* spawnfix.c's sin table */
            void *p = ((void *(*)(int, int, void *, void *, void *, int, int, int, int, int, int, void *, void *, int, int, void *))B(0xb78190))(
                x, y, owner, owner, bullet, x + ((vx * dist) >> 10), y + ((vy * dist) >> 10), dmg, dmg, 0, 0, NULL, sim, 0, I32(a, 0xf8), NULL);
            if (p) g_nspin++;
        }
        return;
    }
    int charge = type == 26 || type == 29, once = type == 23 || type == 18 || type == 57;
    AreaRec *r = area_rec(a, d, t, U8(d, 0x17c) && charge ? t + SC_TICKS : t);
    if (t < r->next) return;
    if (type == 3 || type == 17) {   /* once, through libg's Hot body */
        r->next = 0x7fffffff;
        int d0 = I32(a, 0xd0), d4 = I32(a, 0xd4), d8 = I32(a, 0xd8);
        I32(d, 0x118) = 4; ((void (*)(void *))B(0xb29494))(a); I32(d, 0x118) = type;
        I32(a, 0xd0) = d0; I32(a, 0xd4) = d4; I32(a, 0xd8) = d8;
        g_nheal_area++;
        if (g_superfix_dbg) LOG("[superfix] st: heal area %d type %d (owner ch %d) tick %d, damage %d\n", data_id(d), type,
                                I32(owner, 8), t, I32(d, 0x134));
        return;
    }
    r->next = once ? 0x7fffffff : charge ? t + SC_TICKS : t + 1;
    int n; void **v = objects(owner, &n); if (!v) return;
    int team = ((geti_t)B(0xb6a820))(a), ax = I32(a, 0x38), ay = I32(a, 0x3c), near_enemy = 0, near_ally = 0;
    for (int i = 0; i < n; i++) {
        uint8_t *o = v[i];
        if (!is_char(o) || I32(o, 0x3c4) <= 0) continue;
        long dx = I32(o, 0x38) - ax, dy = I32(o, 0x3c) - ay, rr = ((int (*)(void *, void *))B(0xb2b298))(d, o);
        if (dx * dx + dy * dy > rr * rr) continue;
        int same = ((geti_t)B(0xb6a820))(o) == team, hero = ((geti_t)B(0xb34de4))(o) & 1;
        if (type == 1 && same) { zone_mark(o, ZN_SMOKE, 1, t); g_nsmoke_hits++; }
        else if (type == 10 && same && I32(d, 0x134) > 0) zone_mark(o, ZN_DMG, I32(d, 0x134), t);
        else if (type == 23 && same) {
            int id = I32(o, 8), removed = 0;
            for (int k = g_nst - 1; k >= 0; k--) {
                St *s = &g_st[k]; uint8_t *src = s->src_id >= 0 ? by_id(o, s->src_id) : NULL;
                if (s->ch != o || s->ch_id != id || !src || ((geti_t)B(0xb6a820))(src) == team) continue;
                g_st[k] = g_st[--g_nst]; removed++;
            }
            I32(o, CH_STUN_TICKS) = 0; U8(o, CH_LOSECTL) = 0;
            g_ncleanse++;
            if (g_superfix_dbg) LOG("[superfix] st: cleanse ch %d tick %d: %d statuses removed\n", id, t, removed);
        } else if (type == 31 && same && hero) {   /* issue #64: Bo's totem, "+CustomValue % Super charging rate" */
            zone_mark(o, ZN_TOTEM, I32(d, 0x13c), t); g_ncharge++;
        } else if ((type == 18 && same && hero) || (type == 57 && same && hero && o != owner)) {
            int amount = type == 57 ? I32(d, 0x134) : I32(d, 0x13c);
            if ((type == 18 || type == 57) && superfix_area_reach && superfix_area_reach(a, d, o) < 0) continue;
            if (same_area_immune(d, o, t)) continue;
            ((void (*)(void *, int, int, int))B(0xb4f7f8))(o, amount, 5, ((geti_t)B(0xb6a884))(a)); g_ncharge++;
            if (g_superfix_dbg && type != 31) LOG("[superfix] st: charge area %d type %d: ch %d +%d tick %d\n", data_id(d), type, I32(o, 8), amount, t);
        }
        if (o != owner && hero) { if (same) near_ally = 1; else near_enemy = 1; }
    }
    if ((type == 26 && near_enemy) || (type == 29 && near_ally)) {
        ((void (*)(void *, int, int, int))B(0xb4f7f8))(owner, I32(d, 0x13c), 5, ((geti_t)B(0xb6a884))(a)); g_ncharge++;
        if (g_superfix_dbg) LOG("[superfix] st: charge area %d type %d: owner ch %d +%d tick %d\n", data_id(d), type, I32(owner, 8), I32(d, 0x13c), t);
    }
}

static int ptrail_area(void *a);   /* (below) a projectile trail area */
void superfix_status_area(uint8_t *a) {
    if (!g_superfix || !mode() || !a) return;
    uint8_t *d = ((getp_t)B(0xb6a384))(a);
    if (d && (I32(d, 0x118) == 16 || I32(d, 0x118) == 24 || I32(d, 0x118) == 43 || I32(d, 0x160) > 0 || I32(d, 0x118) == 20)) {   /* issue #19: Stun / Silence / HpBasedStun areas
        * and any area with StunTicks (+0x160: Mico's hypercharged landing; libg reads it only when it loads the table); Slippery
        * 20 (Lou's freeze build-up; its damage is superfix.c's slippery_tick) (superfix_cc.c) */
        extern void superfix_cc_area(uint8_t *, uint8_t *) __attribute__((weak)); if (superfix_cc_area) superfix_cc_area(a, d);
        return;
    }
    if (d) { int ty = I32(d, 0x118);   /* issue #19 leftovers: the dropped types above */
        if (ty == 1 || ty == 3 || ty == 10 || ty == 17 || ty == 23 || ty == 26 || ty == 29 || ty == 31 ||
            ty == 18 || ty == 19 || ty == 32 || ty == 33 || ty == 40 || ty == 44 || ty == 45 || ty == 57) { area_extra(a, d, ty); return; } }
    if (!d || I32(d, 0x118) != 36) return;
    void *self = PTR(d, 0x88), *ally = PTR(d, 0x90), *enemy = PTR(d, 0x98);
    uint8_t *owner = PTR(a, 0x108);
    if ((!self && !ally && !enemy) || U8(d, 0x1b6) || !owner) return;   /* IgnoreCharacters: it slows projectiles */
    int t = now_tick(a), interval = I32(d, 0xa0);
    AreaRec *ar = area_rec(a, d, t, U8(d, 0x17c) && interval > 0 ? t + interval : t);
    if (t < ar->next) return;
    /* an area without TickInterval applies once; one that only a hypercharged super makes (hyper.c) gives its Self / Ally
     * statuses every tick while it lives: Sandy's SandStormOverchargedUltiAreaSpeedBuff (9 s) carries a Refreshable 10-tick
     * SpeedBoostAbsolute 200, "increased movement speed while inside of Sandstorm" */
    extern int hyper_area_oc_only(uint8_t *) __attribute__((weak));
    /* issue #64: so does a summon's own area (superfix_summon_area: it lives as long as its summon) whose Self / Ally status is
     * Refreshable: Starr Nova's MagicalGirlFlyArea (MagicalGirlLevitation, 10 ticks, "float inside of the area") */
    int summon_own = !(((geti_t)B(0xb34de4))(owner) & 1) && ((self && U8(self, SE_REFRESH)) || (ally && U8(ally, SE_REFRESH)));
    int rep = interval <= 0 && ((hyper_area_oc_only && hyper_area_oc_only(a)) || summon_own || ptrail_area(a)), again = ar->n++ > 0;
    ar->next = interval > 0 ? t + interval : rep ? t + 1 : 0x7fffffff;
    int n; void **v = objects(owner, &n); if (!v) return;
    int team = ((geti_t)B(0xb6a820))(a), player = ((geti_t)B(0xb6a754))(a), ax = I32(a, 0x38), ay = I32(a, 0x3c);
    int heroes = U8(d, 0x1b4), hits = 0;
    g_narea_apply++;
    for (int i = 0; i < n; i++) {
        uint8_t *o = v[i];
        if (!is_char(o) || I32(o, 0x3c4) <= 0) continue;
        if (heroes && !(((geti_t)B(0xb34de4))(o) & 1)) continue;
        long dx = I32(o, 0x38) - ax, dy = I32(o, 0x3c) - ay, r = ((int (*)(void *, void *))B(0xb2b298))(d, o);
        if (dx * dx + dy * dy > r * r) continue;
        void *st = o == owner ? self : ((geti_t)B(0xb6a820))(o) == team ? ally : enemy;
        if (!st || (rep && again && st == enemy)) continue;
        if (g_superfix_dbg && (!again || t % 20 == 0)) LOG("[superfix] st: area %d (owner ch %d) tick %d: %s %d -> ch %d at %ld u\n", data_id(d), I32(owner, 8), t,
                                st == enemy ? "enemy" : o == owner ? "self" : "ally", data_id(st), I32(o, 8), (long)__builtin_sqrt((double)(dx * dx + dy * dy)));
        ((apply_t)B(0xb35dd0))(o, st, player, team, a, owner, I32(a, 0xf8), 0, -1, -1, 0);
        hits++; g_narea_hits++;
        v = objects(owner, &n); if (!v) break;   /* a trigger cannot run here (deferred to the char tick), but stay safe */
    }
}

/* Projectile trails (bsrl-sim #113, Jae-Yong's slipstream; RE-IMPLEMENTED): ProjectileData +0x158 is the skin's
 * SpawnAreaEffectTrail (table loader 0xaf9284, getter 0xafa814; AlternatorProjectileSpeedTrail) and +0x160 its
 * AreaEffectTrailMinDistance (0xafa81c; 300); the projectile init at 0xb6ff58 copies them into the projectile, but nothing
 * in this libg spawns the areas (none was ever seen live). Here, once per tick (env.c env_tick_leave), every flying
 * projectile (+0x90 finished 0) whose trail area is a StatusEffect area (+0x118 == 36) and whose source (+0xe0) is a live
 * character drops that area at its position when first seen and again each MinDistance units it travelled since the last
 * one (the shipped helper 0xb35c40, kind 2, as Bolt's trail); superfix_status_area then gives its StatusEffectSelf / Ally
 * (AlternatorProjectileSpeedTrail: +20 % speed for 15 ticks) every tick while it lives to the owner and his teammates
 * inside (a trail speeds whoever walks on it later; such an area has no TickInterval, so it would apply only once). Other trail kinds
 * (Amber's PetrolDistribution flask trail, Berry's HotAndDot paint) keep their own code. */
#define PTRAIL_MAX 64
typedef struct { uint8_t *pj; int id, x, y, seen; } PTrail;
static PTrail g_ptrail[PTRAIL_MAX]; static long g_nptrail;
#define PTAREA_MAX 128   /* trail areas this file spawned (2.5 s each: a few shots' worth), so superfix_status_area repeats them */
static struct { void *a; int id; } g_ptarea[PTAREA_MAX]; static int g_ptarea_pos;
static int ptrail_area(void *a) {
    for (int k = 0; k < PTAREA_MAX; k++) if (g_ptarea[k].a == a && g_ptarea[k].id == I32(a, 8)) return 1;
    return 0;
}
void superfix_proj_trail(void *sim) {
    if (!g_superfix || !g_st_on || !sim || !PTR(sim, 0)) return;
    void *h = PTR(sim, 0); int n = I32(h, 0xc); void **o = PTR(h, 0);
    static int stamp; stamp++;
    for (int i = 0; o && i < n; i++) {
        uint8_t *pj = o[i];
        if (!pj || (int)((uint8_t *)PTR(pj, 0) - g_libg->base) != VT_PROJ || I32(pj, 0x90)) continue;
        uint8_t *d = PTR(pj, 0x10), *ad = d ? PTR(d, 0x158) : NULL, *src = PTR(pj, 0xe0);
        if (!ad || I32(ad, 0x118) != 36 || !is_char(src) || I32(src, 0x3c4) <= 0 || !PTR(src, 0x20)) continue;
        int x = I32(pj, 0x38), y = I32(pj, 0x3c), md = I32(d, 0x160), k, f = -1;
        for (k = 0; k < PTRAIL_MAX && !(g_ptrail[k].pj == pj && g_ptrail[k].id == I32(pj, 8)); k++)
            if (f < 0 && (!g_ptrail[k].pj || g_ptrail[k].seen != stamp - 1)) f = k;   /* empty, or a projectile gone */
        int fresh = k == PTRAIL_MAX;
        if (fresh) { if (f < 0) continue; k = f; g_ptrail[k] = (PTrail){pj, I32(pj, 8), x, y, stamp}; }
        PTrail *t = &g_ptrail[k]; t->seen = stamp;
        long dx = x - t->x, dy = y - t->y;
        if (!fresh && (md <= 0 || dx * dx + dy * dy < (long)md * md)) continue;
        t->x = x; t->y = y;
        void *a = ((void *(*)(void *, void *, int, int, int, int, void *))B(0xb35c40))(src, ad, x, y, 0, 2, NULL);
        if (a) { g_nptrail++; g_ptarea[g_ptarea_pos].a = a; g_ptarea[g_ptarea_pos].id = I32(a, 8); g_ptarea_pos = (g_ptarea_pos + 1) % PTAREA_MAX; }
        if (g_superfix_dbg) LOG("[superfix] st: projectile %d trail area %d at %d,%d (%p)\n", I32(pj, 8), data_id(ad), x, y, a);
    }
}

static void on_mount_trigger(uint64_t *ctx) {   /* dbg: 0xba0244(component, skillData), the MountUp "skill triggered" handler */
    uint8_t *comp = (uint8_t *)ctx[0], *sd = (uint8_t *)ctx[1]; uint8_t *ch = comp ? PTR(comp, 8) : NULL;
    LOG("[superfix] st: mount handler ch %d skill type %d bt %d mounted %d\n", ch ? I32(ch, 8) : -1, sd ? I32(sd, 0x1ac) : -1,
        sd ? I32(sd, 0x1a8) : -1, comp ? I32(comp, 0x38) : -1);
}
void superfix_status_install(void) {
    const char *e = getenv("NB_SUPERFIX_STATUS");
    if (e && !atoi(e)) { LOG("[superfix] status effects off (NB_SUPERFIX_STATUS=0)\n"); return; }
    if (*(uint32_t *)B(0xba3230) != 0xaa1f03e0 || *(uint32_t *)B(0xba3234) != 0xd65f03c0 ||   /* mov x0, xzr; ret */
        *(uint32_t *)B(0xba3260) != 0xd65f03c0 || *(uint32_t *)B(0xba3264) != 0xd65f03c0 ||   /* ret; ret */
        *(uint32_t *)B(0xb3941c) != 0xa9bd7bfd) {                                              /* stp x29, x30, [sp, #-48]! */
        LOG("[superfix] status: libg bytes differ from v68.279, status effects left out\n"); return;
    }
    hook_replace(g_libg, 0xba3230, (void *)my_status_add);
    hook_replace(g_libg, 0xba3260, (void *)my_status_remove);
    hook_replace(g_libg, 0xba3264, (void *)my_status_remove);
    hook_enter(g_libg, 0xb3941c, on_char_update); g_st_on = 1;
    if (*(uint32_t *)B(0xba3274) == 0xd65f03c0 && *(uint32_t *)B(0xb3e16c) == 0x94019442)   /* ret; bl 0xba3274 */
        hook_replace(g_libg, 0xba3274, (void *)my_charge_end);
    else LOG("[superfix] status: charge-end notify 0xba3274 bytes differ, CancelOnChargeEnd left out\n");
    /* issue #19 leftovers: the reload and lifesteal queries (both `mov w0, wzr; ret`) */
    if (*(uint32_t *)B(0xb38e04) == 0x2a1f03e0 && *(uint32_t *)B(0xb38e08) == 0xd65f03c0) hook_replace(g_libg, 0xb38e04, (void *)my_reload_pct);
    else LOG("[superfix] status: reload query 0xb38e04 bytes differ, reload statuses left out\n");
    if (*(uint32_t *)B(0xba3258) == 0x2a1f03e0 && *(uint32_t *)B(0xba325c) == 0xd65f03c0) hook_replace(g_libg, 0xba3258, (void *)my_lifesteal_pct);
    else LOG("[superfix] status: lifesteal query 0xba3258 bytes differ, lifesteal left out\n");
    if (g_superfix_dbg && *(uint32_t *)B(0xba0244) == 0xa9bd7bfd) hook_enter(g_libg, 0xba0244, on_mount_trigger);
    if (*(uint32_t *)B(0xb4c31c) == 0x94019289) hook_bl(g_libg, 0xb4c31c, (void *)my_heat_spend);   /* bl 0xbb0d40 (Pearl's Heat) */
    else LOG("[superfix] status: heat spend 0xb4c31c bytes differ, Pearl's Heat stays full\n");
    if (*(uint32_t *)B(0xb8fa54) == 0xa9be7bfd && *(uint32_t *)B(0xb8faa0) == 0x97fffe89)   /* stp x29, x30, [sp, #-32]!; bl 0xb8f4c4 */
        o_pierce_hit = (hitl_t)hook_replace(g_libg, 0xb8fa54, (void *)my_pierce_hit);
    else LOG("[superfix] status: Pierce's hit listener 0xb8fa54 bytes differ, his auto shots drop shells\n");
    LOG("[superfix] status effects installed (store, shield / invisibility aggregates, damage / heal triggers, type-36 areas, reload, lifesteal, taunt / fear, issue #19 area types)\n");
}
void superfix_status_status(void) {
    LOG("[superfix] status: added %ld, refreshed %ld, full %ld, ended %ld, removed %ld, live %d; damage %ld, heal %ld; "
        "type-36 area applies %ld, characters hit %ld; MountUp ticks %ld; lose-control starts %ld; "
        "reload queries %ld, lifesteal hits %ld; smoke marks %ld, zone marks %ld, heal areas %ld, cleanses %ld, super charges %ld "
        "(same-area skips %ld), spin bullets %ld, charge-end cancels %ld; Pierce marked shots %ld, second-wave shots %ld (dropped %ld), "
        "reloads %ld, last-shot swaps %ld (back %ld), shells %ld, auto shots %ld (hits with no shell %ld); "
        "trail ticks %ld, mech deploys %ld; projectile trail areas %ld; oil circles %ld, lit %ld, fire areas %ld, bush burns %ld; Bolt speed adds %ld, trail areas %ld, rams %ld, vents %ld, stops %ld; levitation starts %ld; Ash Rage gains %ld, raged hits %ld, resets %ld; Glowy tethers %ld (teammate hits dropped %ld), tether damage %ld, heals %ld, breaks %ld; Surge stage ups %ld, resets %ld, long shots %ld, range-end splits dropped %ld; Meeple's Rule Bending marks %ld; Pearl Heat spends %ld, supers %ld, Heat-scaled super hits %ld\n",
        g_nadd, g_nrefresh, g_nfull, g_nexpire, g_nremove, g_nst, g_ndmg, g_nheal, g_narea_apply, g_narea_hits, g_nmount, g_nstun,
        g_nreload, g_nsteal, g_nsmoke_hits, g_nzone, g_nheal_area, g_ncleanse, g_ncharge, g_nimm_skip, g_nspin, g_ncharge_end,
        g_npierce_mark, g_npierce_wave2, g_npierce_drop,
        g_npierce_reload, g_npierce_last, g_npierce_back, g_npierce_shell, g_npierce_auto, g_npierce_noshell, g_ntrail, g_nmech, g_nptrail, g_noil_add, g_nignite, g_nfire, g_noil_bush, g_nrock_spd, g_nrock_trail, g_nrock_ram, g_nrock_vent, g_nrock_stop, g_nlev,
        g_nrage_gain, g_nrage_dmg, g_nrage_reset, g_nmender_hit, g_nmender_mate, g_nmender_dmg, g_nmender_heal, g_nmender_break, g_nsurge_up, g_nsurge_reset, g_nsurge_aim, g_nsurge_end, g_ncheat_reload, g_nheat_spend, g_nheat_vent, g_nheat_dmg);
}
