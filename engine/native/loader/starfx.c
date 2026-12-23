/* star power effects (bsrl-sim issue #47): star power cards whose reader is compiled out of this libg (notes/issue20.md,
 * notes/issue47.md), re-implemented in the host the way gear.c does the gears. Only cards whose whole effect is in their
 * own Value columns (cards.csv Value .. Value6, read here from the card at +0x110 + 4 x (k - 1), libg's 0xaa9568) and
 * whose condition the host can read off the brawler (hp, a kill) are here; the card's Type enum (+0x100, libg's 0xaa9500;
 * the numbers below are what star_audit's "[star] p" lines print for these cards) picks the effect. Each effect's text
 * is the card's TID_SPEC_ABI_..._DESC in localization/texts.csv; a number is a Value column, never a guess.
 *
 *   reduce_all_damage 20 (Driller_unique_2)         V1 % less damage taken, always
 *   low_health_shield 30, 30 (BullDude_unique_2)    below V1 % hp: V2 % less damage taken
 *   reduce_damage_full_health 50 (DoorMan_unique)   at full hp the hit taken is V1 % less (the next one finds hp below full)
 *   prey_on_the_weak 50, 30 (Crow_unique_2)         V1 % more damage dealt to a target at V2 % hp or less (any damage of the
 *                                                   attacker but the storm: [?] poison ticks too, the card says attack and Super)
 *   berserker 60 (BullDude_unique)                  below V1 % hp the reload doubles (+100 in the reload aggregate that
 *                                                   superfix_status.c my_reload_pct returns: T x 100 / (100 + r))
 *   heal_continuous 15, 40 (AssaultShotgun_unique_2) every V2 ticks (the text: ticksasseconds, 40 = 2 s) V1 % of the missing hp
 *   steal_souls 20 (Undertaker_unique)              a brawler this one defeats: V1 % of its max hp back
 *   steal_souls2 15, 12 (HammerDude_unique)         a brawler this one defeats: V1 % more damage dealt for V2 seconds (20 ticks/s)
 *   reload_on_hit 40 (Sniper_unique_2)              a main attack projectile (kind word +0x418 = 1) of the carrier that hits an
 *                                                   enemy brawler gives V1 % of one ammo bar back at once (40 = 0.4 bar; weapon
 *                                                   skill +0x18, 1000 a bar, capped at full; boxes do not count)
 *   start_power_tokens 2 (Crab_unique, Recon)       Clancy starts the match with V1 tokens: starfx_start_tokens, added to the
 *                                                   hit count of superfix_cc.c's token stages (picked by its data id)
 *   takedown_reload 300 (Crab_unique_2, Pumping Up) a brawler this one defeats: all of its ammo back (weapon skill +0x18 to
 *                                                   full; the text says "all of his ammo", V1 300 = his 3 bars; by data id)
 *   heal_on_blink 1200 (Daredevil_unique_2, A Helping Hand) Gigi's Shadow Puppet heals her for V1 at the power level after
 *                                                   its charge-up: starfx_blink, at the blink (superfix_moves.c blink_start;
 *                                                   not the return), capped at her max hp; by data id
 *   portal_healing 20 (DoorMan_unique_2, New Perspective) a character that goes through Gray's doors (his own move at the
 *                                                   cast too) heals V1 % of its max hp: starfx_portal, from superfix_moves.c
 *                                                   portal_pass, by the doors' owner's card; capped at max hp; by data id
 *   super_area_recharge_buff 20 (Meeple_unique_2, Rule Bending) brawlers of Meeple's team inside her super's zone reload V1 %
 *                                                   faster: starfx_area_reload, asked by superfix_status.c cheat_zone, by data id
 *   environment_pierce_damage 300 (Meeple_unique, Do Not Pass Go) a projectile of the carrier that hits an enemy through
 *                                                   environment (libg's line test 0xa56dc0 on the sim's tile map, from the
 *                                                   projectile's start +0xb0 to the victim, is blocked: it passed a wall in her
 *                                                   zone) deals V1 at the power level more (600; the card's <VALUE1>, libg
 *                                                   0x90c6bc / 0x90eb00): starfx_pierce_bonus, from env.c's damage root; by data id
 *   shield_while_ulti 80 (Controller_unique_2, Tempered Steel) V1 % less damage taken while Nani's super is active: while her
 *                                                   guided Peep flies (env.c env_guided); by data id
 *   ulti_consume_heat 50 (Cooker_unique, Heat Retention) Pearl's super leaves V1 % of her Heat in the bar (the text: "Super
 *                                                   will consume 50% less Heat"): starfx_heat_keep, from superfix_status.c
 *                                                   superfix_heat_vent; by data id
 *   heat_shield 80, 20 (Cooker_unique_2, Heat Shield) while her Heat bar (bar_fix.c type 6: +0xbf8 of max +0xc0c) is over V1 %,
 *                                                   V2 % less damage taken; by data id
 *   ulti_defense 60, 35 (Whirlwind_unique_2, Protective Pirouette) while Carl's super runs (super skill instance +8, its
 *                                                   ActiveTime left, > 0; as hyper.c's trail) V2 % less damage taken (the text's
 *                                                   <VALUE2>; V1 60 is not in the text); by data id
 *   speed_full_ammo 100 (Baseball_unique, Home Run) while Bibi's Home Run bar is full (bar_fix.c type 0xb: +0xbf8 at max +0xc0c)
 *                                                   she walks SpeedBoostPercent % faster (the card's status
 *                                                   BaseballStarPowerSpeedBoost, the text's <!card.statuseffect.speedboostpercent>:
 *                                                   12, read from the status row); a fill or an empty bar re-sends the move
 *   shield_homerun 20 (Baseball_unique_2, Batting Stance) while that bar is full, V1 % less damage taken; by data id
 *   shield_while_charged_shots 30 (BeeSniper_unique_2, Honeycomb) while Bea's next shot is supercharged, V1 % less damage taken.
 *                                                   Charged: a main attack projectile of hers hit an enemy brawler and she has
 *                                                   not fired since; a hit of a shot fired charged does not charge her again,
 *                                                   death empties it (the wiki's rules; kept here: this sim's Bea fires no
 *                                                   charged shot of its own, so the host reads her ammo); by data id
 *   electro_shield 20, 20 (ElectroSniper_unique, Positive Feedback) a main attack projectile of Belle that hits an enemy
 *                                                   brawler gives her V1 % less damage taken for V2 ticks [?] (V2 read as ticks,
 *                                                   20 = 1 s, as Byron's 70 / 180; the text names no time, the wiki 3 s); by data id
 *   cripple 15 (Crow_unique, Extra Toxic)           a projectile of Crow (his daggers, attack and super; not the poison ticks)
 *                                                   that hits an enemy brawler gives it the card's status CrowCrippleSP
 *                                                   (DurationTicks 80, DamageReducePercent 15 = V1) through libg's status add
 *                                                   0xb35dd0 with Crow as the source: superfix_status_mods cuts that brawler's
 *                                                   damage; by data id
 *   suppress_heals 75, 180 (SnakeOil_unique, Malaise) a hit of Byron's that is not a projectile (his super's explosion
 *                                                   SnakeOilUltiExplosion, an area) on an enemy brawler: V1 % less healing
 *                                                   for V2 ticks (180 = 9 s) through libg's heal 0xb41554 (starfx_heal_cut,
 *                                                   from hyper.c's wrapper); by data id
 *   attack_range 3 (Gunslinger_unique_2, Magnum Special) Colt's main attack projectiles (spawn kind 1) fly V1 range units
 *                                                   (100 u, CastingRange's unit: 27 = 9 tiles) farther and as much faster
 *                                                   (the text: "attack range and bullet speed are increased"): starfx_aim /
 *                                                   starfx_shot, from hyper.c's spawn 0xb78190; [?] the speed by the same
 *                                                   ratio as the range (27 -> 30: +11 %); by data id
 * bsrl-sim sp2 (Darryl, El Primo, Emz, Fang, Gale, Grom; by data id). A card with a StatusEffect row puts that row (looked up by
 * its cards.csv StatusEffect name through libg's StatusEffect table 0xad3378) into superfix_status.c's store through libg's
 * add wrapper 0xb35dd0, so its duration, shield, speed and damage are the store's:
 *   barrel_defense (BarrelBot_unique, Steel Hoops)  at the end of Darryl's roll (env.c charge_end of a super): his
 *                                                   BarrelbotAfterChargeShield (ShieldPercent 25 for DurationTicks 40)
 *   super_reload 100 (BarrelBot_unique_2, Rolling Reload) from the start of his super (env.c native_charge_start) for V1 ticks
 *                                                   (the text: ticksasseconds, 100 = 5 s) the reload doubles (+100, as berserker)
 *   fire_dot_ulti (Luchador_unique, El Fuego)       every enemy El Primo's super hits (env.c charge contact) gets LuchadorFire
 *                                                   (Damage 225 every TriggerRate 20 ticks for 80 ticks)
 *   speed_after_ulti (Luchador_unique_2, Meteor Rush) at the end of his super: LuchadorStarPowerSpeedBoost (+25 % for 80 ticks)
 *   increase_dmg_consecutive_dot 25 (Mummy_unique, Bad Karma) a hit of Emz's spray (main attack projectile) on an enemy that
 *                                                   her spray also hit at most KARMA_GAP ticks before deals V1 % more per hit
 *                                                   in that row (n-th consecutive hit: + (n - 1) x V1 %)
 *   charge_ulti_on_kill 100 (KickerDude_unique, Fresh Kicks) an enemy brawler Fang's super defeats (charge contact) gives
 *                                                   V1 % of his super back at once
 *   reduce_damage_periodically 60, 10, 90 (KickerDude_unique_2, Divine Soles) once every V1 ticks (60 = 3 s; the wiki's 3 s) a
 *                                                   hit taken loses V2 % of his max hp [?] (the column's unit is not decoded),
 *                                                   at most V3 % of that hit
 *   attack_gives_status_effect (Blower_unique_2, Freezing Snow) a main attack projectile of Gale that hits an enemy brawler
 *                                                   gives it BlowerStarPowerAttackProjectileSlow (SpeedReduceAbsolute 350, 10 ticks)
 *   speed_ulti (CrossBomber_unique, Foot Patrol)    while Grom's super is full (player +0x54 >= +0x58): CrossBomberStarPowerSpeedBoost
 *                                                   (+15 %, 2 ticks, re-added every tick)
 *   grow_damage_shrapnel 35 (CrossBomber_unique_2, X-Factor) a hit of his shrapnel (CrossBomberProjectile2) deals up to V1 % more:
 *                                                   V1 x (distance from its start +0xb0 to the victim) / its flight (the burst's
 *                                                   BulletExplosionBulletDistance 10 x 100 u) [?] (a straight ramp: the text says
 *                                                   "up to ... at max distance")
 * The cards still reach the config (+0x08, offline.c); libg's own readers of other cards run as before. NB_STAR_FX=0 turns
 * these off. State per player: NbeResp star_*. */
#include "nbhost.h"
#include "nbenv_proto.h"
#include <string.h>
#include <stdlib.h>
#include <math.h>

#define I32(p, o) (*(int32_t *)((uint8_t *)(p) + (o)))
#define PTR(p, o) (*(void **)((uint8_t *)(p) + (o)))

/* cards.csv Type enums (what star_audit prints for the cards, 2026-11-25) */
enum { K_NONE = 0, K_REDUCE_ALL, K_LOWHP_SHIELD, K_FULLHP_REDUCE, K_PREY, K_BERSERK, K_HEAL_MISSING, K_STEAL_HEAL, K_STEAL_DMG, K_SPEED_LOWHP, K_RELOAD_HIT, K_START_TOKENS, K_RELOAD_KILL, K_HEAL_BLINK, K_HEAL_PORTAL, K_AREA_RELOAD, K_ENV_PIERCE, K_ULTI_SHIELD, K_HEAT_KEEP, K_HEAT_SHIELD,
       K_SHIELD_ROLL, K_RELOAD_SUPER, K_BURN_SUPER, K_SPEED_SUPER, K_KARMA, K_KILL_SUPER, K_SOLES, K_SLOW_HIT, K_SPEED_FULL, K_XFACTOR,
       K_ULTI_DEFENSE, K_HR_SPEED, K_HR_SHIELD, K_BEE_SHIELD, K_ELECTRO_SHIELD, K_CRIPPLE, K_MALAISE, K_MAGNUM };
#define ETYPE_REDUCE_ALL      82   /* Driller_unique_2 */
#define ETYPE_LOWHP_SHIELD    38   /* BullDude_unique_2 */
#define ETYPE_FULLHP_REDUCE   150  /* DoorMan_unique */
#define ETYPE_PREY            2    /* Crow_unique_2 */
#define ETYPE_BERSERK         7    /* BullDude_unique */
#define ETYPE_HEAL_MISSING    115  /* AssaultShotgun_unique_2 */
#define ETYPE_STEAL_HEAL      14   /* Undertaker_unique */
#define ETYPE_STEAL_DMG       25   /* HammerDude_unique */
/* TrickshotDude_unique_2 (cards.csv row 23000156, Type trait_star_power: that Type is shared by every trait card, so the data id picks it):
 * character_components_logic.csv TrickshotDudeStarPowerNormalAndBuddyComponent, Values 40 / 10 / 35 / 60; the card text is "runs
 * Values[2] % faster when his health falls below Values[0] %" */
#define CARD_SPEED_LOWHP 23000156
/* Sniper_unique_2 (Snappy Sniping, row 23000152, Type reload_on_hit): picked by its data id like the trait card above */
#define CARD_RELOAD_HIT 23000152
/* Clancy's Recon (Crab_unique, row 23000772, Type start_power_tokens) and Pumping Up (Crab_unique_2, 23000773, takedown_reload) */
#define CARD_START_TOKENS 23000772
#define CARD_RELOAD_KILL 23000773
/* Gigi's A Helping Hand (Daredevil_unique_2, row 23001069, Type heal_on_blink) */
#define CARD_HEAL_BLINK 23001069
/* Gray's New Perspective (DoorMan_unique_2, row 23000536, Type portal_healing) */
#define CARD_HEAL_PORTAL 23000536
/* Meeple's Rule Bending (Meeple_unique_2, row 23000876, Type super_area_recharge_buff): superfix_status.c cheat_zone asks for its Value */
#define CARD_AREA_RELOAD 23000876
/* Meeple's Do Not Pass Go (Meeple_unique, row 23000875, Type environment_pierce_damage): starfx_pierce_bonus */
#define CARD_ENV_PIERCE 23000875
/* Nani's Tempered Steel (Controller_unique_2, row 23000235, Type shield_while_ulti) */
#define CARD_ULTI_SHIELD 23000235
int env_guided(uint8_t *ch) __attribute__((weak));   /* env.c: a guided projectile (Peep) of this brawler still flies */
/* Pearl's Heat Retention (Cooker_unique, row 23000601, ulti_consume_heat) and Heat Shield (Cooker_unique_2, 23000602, heat_shield) */
#define CARD_HEAT_KEEP 23000601
#define CARD_HEAT_SHIELD 23000602
/* bsrl-sim sp1: Carl, Bibi x 2, Bea, Belle, Crow, Byron, Colt (cards.csv data ids) */
#define CARD_ULTI_DEFENSE 23000145   /* Whirlwind_unique_2, ulti_defense */
#define CARD_HR_SPEED 23000134       /* Baseball_unique, speed_full_ammo */
#define CARD_HR_SHIELD 23000146      /* Baseball_unique_2, shield_homerun */
#define CARD_BEE_SHIELD 23000193     /* BeeSniper_unique_2, shield_while_charged_shots */
#define CARD_ELECTRO_SHIELD 23000369 /* ElectroSniper_unique, electro_shield */
#define CARD_CRIPPLE 23000088        /* Crow_unique, cripple */
#define CARD_MALAISE 23000331        /* SnakeOil_unique, suppress_heals */
#define CARD_MAGNUM 23000138         /* Gunslinger_unique_2, attack_range */
#define BAR_HOMERUN 0xb              /* bar_fix.c: Bibi's bar type */
#define RANGE_UNIT 100               /* world units per CastingRange unit (GunslingerWeapon 27 = 9 tiles of 300); [?] V1 read in that unit (the text shows "<VALUE1>%", the wiki +11 % = 27 -> 30) */
#define SE_SPD_BP 0xf8               /* StatusEffectData SpeedBoostPercent (superfix_status.c) */
/* bsrl-sim sp2: data ids (cards.csv rows) and, for the cards with one, the cards.csv StatusEffect row */
static const struct { int card, kind; const char *status; } SP2[] = {
    {23000094, K_SHIELD_ROLL, "BarrelbotAfterChargeShield"},      /* Darryl's Steel Hoops, barrel_defense */
    {23000157, K_RELOAD_SUPER, NULL},                             /* Darryl's Rolling Reload, super_reload */
    {23000086, K_BURN_SUPER, "LuchadorFire"},                     /* El Primo's El Fuego, fire_dot_ulti */
    {23000140, K_SPEED_SUPER, "LuchadorStarPowerSpeedBoost"},     /* El Primo's Meteor Rush, speed_after_ulti */
    {23000198, K_KARMA, NULL},                                    /* Emz's Bad Karma, increase_dmg_consecutive_dot */
    {23000438, K_KILL_SUPER, NULL},                               /* Fang's Fresh Kicks, charge_ulti_on_kill */
    {23000439, K_SOLES, NULL},                                    /* Fang's Divine Soles, reduce_damage_periodically */
    {23000229, K_SLOW_HIT, "BlowerStarPowerAttackProjectileSlow"},/* Gale's Freezing Snow, attack_gives_status_effect */
    {23000383, K_SPEED_FULL, "CrossBomberStarPowerSpeedBoost"},   /* Grom's Foot Patrol, speed_ulti */
    {23000384, K_XFACTOR, NULL} };                                /* Grom's X-Factor, grow_damage_shrapnel */
#define KARMA_GAP 8     /* ticks: MummyProjectile's DamagesConstantlyTickDelay 7 (the spray's tick on one target) + 1 */
#define XF_FLIGHT 1000  /* u: CrossBomberClusterExplosion BulletExplosionBulletDistance 10 x 100 (spawnfix.c) */
#define KARMA_N 8       /* victims Bad Karma follows per carrier */
#define LEVEL 11   /* the sim's power level: heal_on_blink's <VALUE1> is Value1 at it (libg 0x90eb00: x + (level - 1) * (x / 10)) */
#define SPEED_LOWHP_BELOW_PCT 40
#define SPEED_LOWHP_PCT 35
#define TPS 20   /* sim ticks per second (the gear TID texts: 10 s = 200 ticks) */

typedef struct {
    int card, etype, kind, v[3];   /* card data id, Type enum, effect, Value1..3 */
    int next_heal;                 /* heal_continuous: the tick of the next heal */
    int buff_until, buff_pct;      /* steal_souls2: damage dealt +buff_pct % until that tick */
    int st[4];                     /* counts: hits reduced, hits boosted, heals / reload answers, kills used */
    int low;                       /* K_SPEED_LOWHP: below the hp line at the last tick; K_HR_SPEED: the bar was full */
    void *srow;                    /* sp2: the card's StatusEffect row (NULL: none) */
    int until;                     /* K_RELOAD_SUPER: the doubled reload's end tick; K_SOLES: the next tick a hit is cut;
                                      K_ELECTRO_SHIELD: shield until this tick */
    int kv[KARMA_N][3];            /* K_KARMA: victim character id, tick of the last spray hit, hits in a row */
    int charged, fired_charged, ammo;   /* K_BEE_SHIELD: next shot charged, the last shot fired charged, ammo at the last tick */
} SFx;
static int g_tick;                 /* the last tick seen (starfx_reload_pct has none) */
static int g_heal_until[NBE_MAXP], g_heal_cut[NBE_MAXP];   /* Malaise on player i's brawler: until that tick, cut % */
static SFx g_s[NBE_MAXP];
static int g_on = 1;

static int kind_of(int etype, int card) {
    if (card == CARD_SPEED_LOWHP) return K_SPEED_LOWHP;
    if (card == CARD_RELOAD_HIT) return K_RELOAD_HIT;
    if (card == CARD_START_TOKENS) return K_START_TOKENS;
    if (card == CARD_RELOAD_KILL) return K_RELOAD_KILL;
    if (card == CARD_HEAL_BLINK) return K_HEAL_BLINK;
    if (card == CARD_HEAL_PORTAL) return K_HEAL_PORTAL;
    if (card == CARD_AREA_RELOAD) return K_AREA_RELOAD;
    if (card == CARD_ENV_PIERCE) return K_ENV_PIERCE;
    if (card == CARD_ULTI_SHIELD) return K_ULTI_SHIELD;
    if (card == CARD_HEAT_KEEP) return K_HEAT_KEEP;
    if (card == CARD_HEAT_SHIELD) return K_HEAT_SHIELD;
    for (unsigned k = 0; k < sizeof SP2 / sizeof *SP2; k++) if (SP2[k].card == card) return SP2[k].kind;
    { static const int c[][2] = { {CARD_ULTI_DEFENSE, K_ULTI_DEFENSE}, {CARD_HR_SPEED, K_HR_SPEED}, {CARD_HR_SHIELD, K_HR_SHIELD},
          {CARD_BEE_SHIELD, K_BEE_SHIELD}, {CARD_ELECTRO_SHIELD, K_ELECTRO_SHIELD}, {CARD_CRIPPLE, K_CRIPPLE}, {CARD_MALAISE, K_MALAISE},
          {CARD_MAGNUM, K_MAGNUM} };
      for (unsigned k = 0; k < sizeof c / sizeof *c; k++) if (c[k][0] == card) return c[k][1]; }
    struct { int e, k; } t[] = { {ETYPE_REDUCE_ALL, K_REDUCE_ALL}, {ETYPE_LOWHP_SHIELD, K_LOWHP_SHIELD}, {ETYPE_FULLHP_REDUCE, K_FULLHP_REDUCE},
        {ETYPE_PREY, K_PREY}, {ETYPE_BERSERK, K_BERSERK}, {ETYPE_HEAL_MISSING, K_HEAL_MISSING}, {ETYPE_STEAL_HEAL, K_STEAL_HEAL},
        {ETYPE_STEAL_DMG, K_STEAL_DMG} };
    for (unsigned k = 0; k < sizeof t / sizeof *t; k++) if (t[k].e == etype && etype >= 0) return t[k].k;
    return K_NONE;
}

#define B(off) ((uint8_t *)g_libg->base + (off))
extern Module *g_libg;
/* a table row by name (gadget_self.c status_by_name's pattern): fn = libg's lookup (0xad3378 StatusEffect, 0xad2f1c projectile,
 * 0xad2af0 area effect) */
static void *row_by(uint64_t fn, const char *name) {
    uint8_t *s = ((void *(*)(unsigned long))B(0x11a4d90))(16); char *c = strdup(name);
    ((void (*)(void *, const char *))B(0xe96e10))(s, c);
    void *d = ((void *(*)(void *, void *))B(fn))(s, NULL);
    ((void (*)(void *))B(0xe96d00))(s); free(c);
    static int nlog; if (nlog++ < 20) LOG("[starfx] row %s -> %p\n", name, d);
    return d;
}
static void *status_row(const char *name) { return row_by(0xad3378, name); }
/* the card's status row on ch (source player i's brawler src), through libg's add wrapper 0xb35dd0 into superfix_status.c's store */
static void st_put(uint8_t *ch, void *data, int i, uint8_t *src, int kind) {
    if (!ch || !data || !src || I32(ch, 0x3c4) <= 0) return;
    int team = ((int (*)(void *))B(0xb6a820))(src);
    ((void (*)(void *, void *, int, int, void *, void *, int, int, int, int, int))B(0xb35dd0))(ch, data, i, team, src, src, kind, 0, -1, -1, 0);
}
void starfx_clear(void) { memset(g_s, 0, sizeof g_s); memset(g_heal_until, 0, sizeof g_heal_until); memset(g_heal_cut, 0, sizeof g_heal_cut); }
static int bar_full(uint8_t *ch) { return I32(ch, 0xc08) == BAR_HOMERUN && I32(ch, 0xc0c) > 0 && I32(ch, 0xbf8) >= I32(ch, 0xc0c); }
static int ulti_on(uint8_t *ch) {   /* the super skill instance (slot 1) runs: +8 its ActiveTime left (hyper.c's trail) */
    uint8_t **sk = PTR(ch, 0x458); int n = I32(ch, 0x464);
    return sk && n >= 2 && n <= 16 && sk[1] && I32(sk[1], 8) > 0;
}
/* RESET response (env.c div_publish): the card in the player's config (+0x08) */
void starfx_reset_player(int i, void *cfg) {
    if (i < 0 || i >= NBE_MAXP) return;
    SFx *S = &g_s[i]; memset(S, 0, sizeof *S);
    void *card = cfg ? PTR(cfg, 0x08) : NULL; if (!card) return;
    S->card = I32(card, 0x20); S->etype = I32(card, 0x100); S->kind = kind_of(S->etype, S->card);
    for (int k = 0; k < 3; k++) S->v[k] = I32(card, 0x110 + 4 * k);
    S->next_heal = S->v[1] > 0 ? S->v[1] : 0;
    for (unsigned k = 0; k < sizeof SP2 / sizeof *SP2; k++) if (SP2[k].card == S->card && SP2[k].status) S->srow = status_row(SP2[k].status);
    static int nlog; if (nlog++ < 40)
        LOG("[starfx] player %d: card %d type %d -> effect %d, values %d %d %d\n", i, S->card, S->etype, S->kind, S->v[0], S->v[1], S->v[2]);
}

/* damage d > 0 through the root 0xb422d0 from player ai's brawler (ach, ai = -1: not a player's) to player vi's (vch, vi = -1),
 * before the gear round's shield; storm = the storm's own hit */
int starfx_damage(uint8_t *ach, int ai, uint8_t *vch, int vi, int d, int storm, int tick) {
    if (!g_on || d <= 0 || storm) return d;
    g_tick = tick; long nd = d;
    if (ach && ai >= 0 && ai < NBE_MAXP && ai != vi && vch) {   /* the attacker's card: damage dealt */
        SFx *A = &g_s[ai]; int hp = I32(vch, 0x3c4), mx = I32(vch, 0x3c8);
        if (A->kind == K_PREY && mx > 0 && hp * 100 <= A->v[1] * mx) { nd = nd * (100 + A->v[0]) / 100; A->st[1]++; }
        if (A->kind == K_STEAL_DMG && tick < A->buff_until) { nd = nd * (100 + A->buff_pct) / 100; A->st[1]++; }
    }
    if (vch && vi >= 0 && vi < NBE_MAXP && ai != vi) {   /* the victim's card: damage taken */
        SFx *V = &g_s[vi]; int hp = I32(vch, 0x3c4), mx = I32(vch, 0x3c8), red = 0;
        if (V->kind == K_REDUCE_ALL) red = V->v[0];
        else if (V->kind == K_LOWHP_SHIELD && mx > 0 && hp * 100 < V->v[0] * mx) red = V->v[1];
        else if (V->kind == K_FULLHP_REDUCE && hp >= mx) red = V->v[0];
        else if (V->kind == K_ULTI_SHIELD && env_guided && env_guided(vch)) red = V->v[0];
        else if (V->kind == K_HEAT_SHIELD && I32(vch, 0xc0c) > 0 && (long)I32(vch, 0xbf8) * 100 > (long)V->v[0] * I32(vch, 0xc0c)) red = V->v[1];
        else if (V->kind == K_ULTI_DEFENSE && ulti_on(vch)) red = V->v[1];
        else if (V->kind == K_HR_SHIELD && bar_full(vch)) red = V->v[0];
        else if (V->kind == K_BEE_SHIELD && V->charged) red = V->v[0];
        else if (V->kind == K_ELECTRO_SHIELD && tick < V->until) red = V->v[0];
        if (red > 0) { nd = nd * (100 - (red > 100 ? 100 : red)) / 100; V->st[0]++; }
        if (V->kind == K_SOLES && tick >= V->until && mx > 0) {   /* Divine Soles: V2 % of max hp [?], at most V3 % of the hit */
            long cut = (long)mx * V->v[1] / 100, cap = nd * V->v[2] / 100; if (cut > cap) cut = cap;
            if (cut > 0) { nd -= cut; V->st[0]++; V->until = tick + V->v[0]; }
        }
    }
    return (int)nd;
}

/* superfix_status.c cheat_zone: Rule Bending's Value1 (20: "+20% reload speed" for allies in Meeple's zone) for player i, 0
 * when player i does not carry the card */
int starfx_area_reload(int i) {
    if (!g_on || i < 0 || i >= NBE_MAXP || g_s[i].kind != K_AREA_RELOAD) return 0;
    g_s[i].st[2]++; return g_s[i].v[0];
}
/* superfix_status.c my_reload_pct: this card's part of the reload aggregate r for the brawler ch of player i */
int starfx_reload_pct(int i, uint8_t *ch) {
    if (!g_on || i < 0 || i >= NBE_MAXP || !ch) return 0;
    SFx *S = &g_s[i];
    if (S->kind == K_BERSERK && I32(ch, 0x3c8) > 0 && I32(ch, 0x3c4) * 100 < S->v[0] * I32(ch, 0x3c8)) { S->st[2]++; return 100; }
    if (S->kind == K_RELOAD_SUPER && g_tick < S->until) { S->st[2]++; return 100; }   /* Rolling Reload: double, as berserker */
    return 0;
}

#define VTOF(o) ((int)((uint8_t *)PTR(o, 0) - g_libg->base))
/* env.c my_root, after the root: the brawler vch (player vi) went from alive to dead; attacker ach (player ai or -1) */
void starfx_kill(uint8_t *ach, int ai, int vi, int tick) {
    if (!g_on || !ach || ai < 0 || ai >= NBE_MAXP || ai == vi || vi < 0) return;
    SFx *A = &g_s[ai];
    static int nlog; if (A->kind && nlog++ < 30) LOG("[starfx] kill: player %d (effect %d) defeated player %d at tick %d\n", ai, A->kind, vi, tick);
    if (A->kind == K_STEAL_HEAL) {
        int mx = I32(ach, 0x3c8), hp = I32(ach, 0x3c4);
        if (hp > 0 && mx > 0) { hp += mx * A->v[0] / 100; I32(ach, 0x3c4) = hp < mx ? hp : mx; A->st[3]++; }
    } else if (A->kind == K_STEAL_DMG) { A->buff_until = tick + A->v[1] * TPS; A->buff_pct = A->v[0]; A->st[3]++; }
    else if (A->kind == K_RELOAD_KILL && I32(ach, 0x3c4) > 0) {   /* all of his ammo: slot 0 to full (gadget.c max_ammo) */
        uint8_t **sk = PTR(ach, 0x458); int n = I32(ach, 0x464); uint8_t *sk0 = sk && n >= 1 && n <= 16 ? sk[0] : NULL;
        if (sk0) { int mx = ((int (*)(void *, void *))B(0xb7aea4))(sk0, ach) * 1000; I32(sk0, 0x18) = mx < 1000 ? 1000 : mx; A->st[3]++; }
    }
}
/* superfix_moves.c blink_start: player i's brawler ch blinked (her super, after its charge-up) -> the hp healed */
int starfx_blink(int i, uint8_t *ch) {
    if (!g_on || i < 0 || i >= NBE_MAXP || !ch || g_s[i].kind != K_HEAL_BLINK) return 0;
    SFx *S = &g_s[i]; int hp = I32(ch, 0x3c4), mx = I32(ch, 0x3c8), v = S->v[0] + (LEVEL - 1) * (S->v[0] / 10);
    if (hp <= 0 || mx <= 0) return 0;
    int nh = hp + v < mx ? hp + v : mx; I32(ch, 0x3c4) = nh; S->st[2]++;
    static int nlog; if (nlog++ < 12) LOG("[starfx] blink heal: player %d hp %d -> %d of %d\n", i, hp, nh, mx);
    return nh - hp;
}
/* superfix_moves.c portal_pass: ch went through a door of player i (the doors' owner) -> the hp healed */
int starfx_portal(int i, uint8_t *ch) {
    if (!g_on || i < 0 || i >= NBE_MAXP || !ch || g_s[i].kind != K_HEAL_PORTAL) return 0;
    SFx *S = &g_s[i]; int hp = I32(ch, 0x3c4), mx = I32(ch, 0x3c8);
    if (hp <= 0 || mx <= 0) return 0;
    long v = (long)mx * S->v[0] / 100; int nh = hp + v < mx ? hp + (int)v : mx; I32(ch, 0x3c4) = nh; S->st[2]++;
    static int nlog; if (nlog++ < 12) LOG("[starfx] portal heal: player %d's door, hp %d -> %d of %d\n", i, hp, nh, mx);
    return nh - hp;
}
/* superfix_status.c superfix_heat_vent: the % of her Heat player i's super leaves in the bar (Heat Retention's V1, else 0) */
int starfx_heat_keep(int i) {
    if (!g_on || i < 0 || i >= NBE_MAXP || g_s[i].kind != K_HEAT_KEEP) return 0;
    g_s[i].st[2]++; return g_s[i].v[0];
}
/* superfix_cc.c crab_*: the tokens player i starts the match with (Recon's V1, else 0) */
int starfx_start_tokens(int i) { return g_on && i >= 0 && i < NBE_MAXP && g_s[i].kind == K_START_TOKENS ? g_s[i].v[0] : 0; }

/* env.c my_root, after the root: removed hp of the brawler vch (player vi) by attacker ach (player ai) through src */
enum { SVT_PROJ = 0x1209318 };   /* env.c's projectile vtable */
/* env.c my_root, with the star power modifiers: Do Not Pass Go's extra damage for a hit of player ai's brawler ach on vch
 * through the projectile src, 0 when it is not one through environment */
int starfx_pierce_bonus(uint8_t *ach, int ai, uint8_t *vch, uint8_t *src) {
    if (!g_on || !ach || !vch || !src || ai < 0 || ai >= NBE_MAXP || g_s[ai].kind != K_ENV_PIERCE) return 0;
    if (VTOF(src) != SVT_PROJ || PTR(src, 0xe0) != ach) return 0;   /* her own projectile */
    void *sim = ((void *(*)(void *))B(0xb6a378))(src), *map = sim ? PTR(sim, 0x68) : NULL;
    if (!map) return 0;
    if (((int (*)(void *, int, int, int, int))B(0xa56dc0))(map, I32(src, 0xb0), I32(src, 0xb4), I32(vch, 0x38), I32(vch, 0x3c))) return 0;   /* 1: clear */
    SFx *S = &g_s[ai]; int v = S->v[0] + (LEVEL - 1) * (S->v[0] / 10); S->st[1]++;
    static int nlog; if (nlog++ < 12) LOG("[starfx] Do Not Pass Go: player %d's projectile %d through environment: +%d\n", ai, I32(src, 8), v);
    return v;
}
static void *status_named(const char *name) {   /* gadget_self.c status_by_name: the StatusEffect lookup 0xad3378 by a String */
    uint8_t *s = ((void *(*)(unsigned long))B(0x11a4d90))(16); char *c = strdup(name);
    ((void (*)(void *, const char *))B(0xe96e10))(s, c);
    void *d = ((void *(*)(void *, void *))B(0xad3378))(s, NULL);
    ((void (*)(void *))B(0xe96d00))(s); free(c);
    LOG("[starfx] status row %s -> %p\n", name, d);
    return d;
}
extern int superfix_status_tick_dmg __attribute__((weak));   /* superfix_status.c: a status's Damage tick is in the root */
static int sim_tick(uint8_t *ch) { uint8_t *sim = ((void *(*)(void *))B(0xb6a378))(ch); return sim ? I32(sim, 0x10) : -1; }
/* env.c my_root, after the root: the brawler of player vi (vch) lost `removed` hp to player ai's brawler ach through src */
static void hit_more(SFx *A, uint8_t *ach, int ai, uint8_t *vch, int vi, uint8_t *src) {
    int proj = src && VTOF(src) == SVT_PROJ, t = sim_tick(ach);
    if (A->kind == K_ELECTRO_SHIELD && proj && I32(src, 0x418) == 1 && t >= 0) { A->until = t + A->v[1]; A->st[1]++; }
    else if (A->kind == K_BEE_SHIELD && proj && I32(src, 0x418) == 1 && !A->fired_charged && !A->charged) { A->charged = 1; A->st[1]++; }
    else if (A->kind == K_CRIPPLE && proj && vch) {
        static void *row; static int done; if (!done) { row = status_named("CrowCrippleSP"); done = 1; }
        if (!row) return;
        int team = ((int (*)(void *))B(0xb6a820))(ach);
        ((void (*)(void *, void *, int, int, void *, void *, int, int, int, int, int))B(0xb35dd0))(vch, row, ai, team, ach, ach, 0, 0, -1, -1, 0);
        A->st[1]++;
    } else if (A->kind == K_MALAISE && !proj && !(&superfix_status_tick_dmg && superfix_status_tick_dmg) && t >= 0 && vi < NBE_MAXP) {
        if (g_heal_until[vi] < t + A->v[1]) g_heal_until[vi] = t + A->v[1];
        if (g_heal_cut[vi] < A->v[0]) g_heal_cut[vi] = A->v[0];
        A->st[1]++;
        static int nlog; if (nlog++ < 8) LOG("[starfx] Malaise: player %d hit player %d: healing -%d %% until tick %d\n", ai, vi, A->v[0], g_heal_until[vi]);
    }
}
/* hyper.c's heal wrapper (libg 0xb41554, before the heal): the % cut of a heal of ch (Malaise), 0 = none */
int env_char_owner(void *ch) __attribute__((weak));
int starfx_heal_cut(uint8_t *ch) {
    if (!g_on || !ch || !env_char_owner) return 0;
    int i = env_char_owner(ch), t = i >= 0 && i < NBE_MAXP && g_heal_cut[i] ? sim_tick(ch) : -1;
    if (t < 0 || t >= g_heal_until[i]) return 0;
    return g_heal_cut[i];
}
/* hyper.c my_spawn, before libg's spawn 0xb78190(x, y, ch, ch, data, tx, ty, ..., kind): Magnum Special moves the target of a
 * main attack projectile (kind 1) of player i's Colt V1 range units farther -> 1 when it moved */
int starfx_aim(void *ch, int kind, int x, int y, int *tx, int *ty) {
    int i = env_char_owner ? env_char_owner(ch) : -1;
    if (!g_on || kind != 1 || i < 0 || i >= NBE_MAXP || g_s[i].kind != K_MAGNUM) return 0;
    if (x == -1 && y == -1) { x = I32(ch, 0x38); y = I32(ch, 0x3c); }   /* the attack code's "from the owner" */
    double dx = *tx - x, dy = *ty - y, len = __builtin_sqrt(dx * dx + dy * dy), add = (double)g_s[i].v[0] * RANGE_UNIT;
    if (len < 1) return 0;
    *tx = x + (int)__builtin_lround(dx * (len + add) / len); *ty = y + (int)__builtin_lround(dy * (len + add) / len);
    return 1;
}
/* after that spawn: the projectile p of the moved aim (len -> len + add) gets its Speed (+0x14c) by the same ratio */
void starfx_shot(void *ch, int kind, uint8_t *p, int len0) {
    int i = env_char_owner ? env_char_owner(ch) : -1;
    if (!g_on || !p || kind != 1 || len0 <= 0 || i < 0 || i >= NBE_MAXP || g_s[i].kind != K_MAGNUM) return;
    SFx *S = &g_s[i]; int add = S->v[0] * RANGE_UNIT, sp = I32(p, 0x14c), e0 = I32(p, 0x2c);
    I32(p, 0x14c) = (int)((long)sp * (len0 + add) / len0); I32(p, 0x154) = I32(p, 0x14c); S->st[1]++;
    /* the end tick (+0x2c, from the spawn tick +0x28: the aim's length at the data's Speed) at the new speed */
    if (e0 > I32(p, 0x28)) I32(p, 0x2c) = I32(p, 0x28) + (int)(((long)(e0 - I32(p, 0x28)) * len0 + len0 + add - 1) / (len0 + add));
    static int nlog; if (nlog++ < 6) LOG("[starfx] Magnum Special: player %d's shot %d: range %d -> %d, speed %d -> %d\n", i, I32(p, 8), len0, len0 + add, sp, I32(p, 0x14c));
}
void starfx_hit(uint8_t *ach, int ai, uint8_t *vch, int vi, uint8_t *src, int removed) {
    if (!g_on || !ach || removed <= 0 || ai < 0 || ai >= NBE_MAXP || vi < 0 || vi == ai) return;
    SFx *A = &g_s[ai];
    if (A->kind == K_SLOW_HIT && A->srow && vch && src && VTOF(src) == SVT_PROJ && I32(src, 0x418) == 1 && PTR(src, 0xe0) == ach
        && I32(vch, 0x84) != I32(ach, 0x84)) {   /* Freezing Snow: his snowball's slow on the enemy it hit */
        st_put(vch, A->srow, ai, ach, 0); A->st[2]++;
        static int nlog; if (nlog++ < 12) LOG("[starfx] Freezing Snow: player %d slows player %d\n", ai, vi);
        return;
    }
    if (A->kind != K_RELOAD_HIT) {   /* the sp1 cards: an enemy brawler only (team +0x84) */
        if (vch && I32(vch, 0x84) != I32(ach, 0x84)) hit_more(A, ach, ai, vch, vi, src);
        return;
    }
    if (!src || VTOF(src) != SVT_PROJ || I32(src, 0x418) != 1) return;   /* the main attack's projectile only */
    uint8_t **sk = PTR(ach, 0x458); int n = I32(ach, 0x464);
    uint8_t *sk0 = sk && n >= 1 && n <= 16 ? sk[0] : NULL; if (!sk0) return;
    int mx = ((int (*)(void *, void *))B(0xb7aea4))(sk0, ach) * 1000; if (mx < 1000) mx = 1000;   /* full ammo (gadget.c max_ammo) */
    int a = I32(sk0, 0x18) + A->v[0] * 10; I32(sk0, 0x18) = a < mx ? a : mx; A->st[2]++;
    static int nlog; if (nlog++ < 12) LOG("[starfx] reload on hit: player %d hit player %d, ammo -> %d of %d\n", ai, vi, I32(sk0, 0x18), mx);
}

/* env.c my_root, with the star power modifiers: Bad Karma's and X-Factor's extra damage for a hit d of player ai's brawler ach
 * on vch (player vi, -1: not a player's) through the projectile src (0: none); own: env's own call (in_own_call) */
static void *g_xf_proj;   /* CrossBomberProjectile2's data (once) */
int starfx_proj_bonus(uint8_t *ach, int ai, uint8_t *vch, int vi, uint8_t *src, int d, int tick, int own) {
    if (!g_on || !ach || !vch || d <= 0 || ai < 0 || ai >= NBE_MAXP) return 0;
    SFx *S = &g_s[ai];
    if (!src || own) return 0;   /* own: an env call (in_own_call 2 / 3) */
    if (S->kind != K_KARMA && S->kind != K_XFACTOR) return 0;
    if (VTOF(src) != SVT_PROJ || PTR(src, 0xe0) != ach || I32(vch, 0x84) == I32(ach, 0x84)) return 0;
    if (S->kind == K_KARMA) {
        if (I32(src, 0x418) != 1) return 0;   /* her main attack's spray */
        int id = I32(vch, 8), k, old = 0;
        for (k = 0; k < KARMA_N && S->kv[k][0] != id; k++) {}
        if (k == KARMA_N) { for (k = 0; k < KARMA_N; k++) if (S->kv[k][1] < S->kv[old][1]) old = k; k = old;
                            S->kv[k][0] = id; S->kv[k][1] = -1000; S->kv[k][2] = 0; }
        int *e = S->kv[k];
        if (e[1] == tick) return (long)d * S->v[0] * (e[2] - 1) / 100;   /* a second hit in the same tick: the same step */
        e[2] = tick - e[1] <= KARMA_GAP ? e[2] + 1 : 1; e[1] = tick;
        int add = (int)((long)d * S->v[0] * (e[2] - 1) / 100);
        if (add > 0) { S->st[1]++; static int nlog; if (nlog++ < 12) LOG("[starfx] Bad Karma: player %d hit %d in a row on ch %d: +%d\n", ai, e[2], id, add); }
        return add;
    }
    if (!g_xf_proj) { g_xf_proj = row_by(0xad2f1c, "CrossBomberProjectile2"); if (!g_xf_proj) g_xf_proj = (void *)1; }   /* X-Factor */
    if (PTR(src, 0x10) != g_xf_proj) return 0;
    double dist = hypot(I32(vch, 0x38) - I32(src, 0xb0), I32(vch, 0x3c) - I32(src, 0xb4)), f = dist / XF_FLIGHT;
    if (f > 1) f = 1;
    int add = (int)(d * S->v[0] * f / 100);
    if (add > 0) { S->st[1]++; static int nlog; if (nlog++ < 12) LOG("[starfx] X-Factor: player %d shrapnel at %.0f u: +%d of %d\n", ai, dist, add, d); }
    return add;
}
/* env.c native_charge_start: player i's brawler ch started its super's charge */
void starfx_super_start(int i, uint8_t *ch, int tick) {
    if (!g_on || i < 0 || i >= NBE_MAXP || !ch) return;
    SFx *S = &g_s[i]; g_tick = tick;
    if (S->kind == K_RELOAD_SUPER) { S->until = tick + S->v[0]; S->st[3]++; }
}
/* env.c charge_end: player i's brawler ch ended its super's charge (alive) */
void starfx_super_end(int i, uint8_t *ch) {
    if (!g_on || i < 0 || i >= NBE_MAXP || !ch) return;
    SFx *S = &g_s[i];
    if ((S->kind == K_SHIELD_ROLL || S->kind == K_SPEED_SUPER) && S->srow) {
        st_put(ch, S->srow, i, ch, 0); S->st[3]++;
        static int nlog; if (nlog++ < 12) LOG("[starfx] super end: player %d status %d\n", i, S->kind);
    }
}
/* env.c charge contact: player i's super charge (brawler ch, player pl) hit the enemy vch; killed: an enemy brawler it defeated */
void starfx_super_hit(int i, uint8_t *ch, uint8_t *pl, uint8_t *vch, int killed) {
    if (!g_on || i < 0 || i >= NBE_MAXP || !ch || !vch || I32(vch, 0x84) == I32(ch, 0x84)) return;
    SFx *S = &g_s[i];
    if (S->kind == K_BURN_SUPER && S->srow && !killed) { st_put(vch, S->srow, i, ch, 2); S->st[2]++; }
    if (S->kind == K_KILL_SUPER && killed && pl && I32(pl, 0x58) > 0) {
        int sc = I32(pl, 0x54) + (int)((long)I32(pl, 0x58) * S->v[0] / 100); I32(pl, 0x54) = sc < I32(pl, 0x58) ? sc : I32(pl, 0x58); S->st[3]++;
        static int nlog; if (nlog++ < 12) LOG("[starfx] Fresh Kicks: player %d super -> %d of %d\n", i, I32(pl, 0x54), I32(pl, 0x58));
    }
}

/* env.c rec_move: the move speed (units/s) for player i's brawler from base (the speed it would move with), 0 = unchanged */
int starfx_speed(int i, uint8_t *ch, int base) {
    if (!g_on || i < 0 || i >= NBE_MAXP || !ch || base <= 0) return 0;
    SFx *S = &g_s[i];
    if (S->kind == K_SPEED_LOWHP && I32(ch, 0x3c8) > 0 && I32(ch, 0x3c4) * 100 < SPEED_LOWHP_BELOW_PCT * I32(ch, 0x3c8)) {
        S->st[2]++; return base * (100 + SPEED_LOWHP_PCT) / 100;
    }
    if (S->kind == K_HR_SPEED && bar_full(ch)) {   /* Home Run: the card's status row's SpeedBoostPercent */
        static void *row; static int done; if (!done) { row = status_named("BaseballStarPowerSpeedBoost"); done = 1; }
        int pct = row ? I32(row, SE_SPD_BP) : 0;
        if (pct > 0) { S->st[2]++; return base * (100 + pct) / 100; }
    }
    return 0;
}

/* after every tick, per player i (ch = its brawler or NULL, alive) -> 1 if the move should be re-sent (the hp crossed a speed line) */
int starfx_tick_player(int i, uint8_t *ch, uint8_t *pl, int alive, int tick) {
    if (g_on && i >= 0 && i < NBE_MAXP && !alive) { g_s[i].charged = 0; g_s[i].fired_charged = 0; }   /* Honeycomb: death empties the charge */
    if (!g_on || i < 0 || i >= NBE_MAXP || !ch || !alive) return 0;
    SFx *S = &g_s[i]; int resend = 0; g_tick = tick;
    if (S->kind == K_SPEED_FULL && S->srow && pl && I32(pl, 0x58) > 0 && I32(pl, 0x54) >= I32(pl, 0x58)) { st_put(ch, S->srow, i, ch, 0); S->st[2]++; }   /* Foot Patrol */
    if (S->kind == K_SPEED_LOWHP) {
        int low = I32(ch, 0x3c8) > 0 && I32(ch, 0x3c4) * 100 < SPEED_LOWHP_BELOW_PCT * I32(ch, 0x3c8);
        if (low != S->low) { S->low = low; resend = 1; }
    }
    if (S->kind == K_HR_SPEED) { int f = bar_full(ch); if (f != S->low) { S->low = f; resend = 1; } }   /* the bar filled / emptied */
    if (S->kind == K_BEE_SHIELD) {   /* a shot fired (ammo down by most of a bar): it carries the charge away */
        uint8_t **sk = PTR(ch, 0x458); int n = I32(ch, 0x464), a = sk && n >= 1 && n <= 16 && sk[0] ? I32(sk[0], 0x18) : 0;
        if (a < S->ammo - 500) { S->fired_charged = S->charged; S->charged = 0; }
        S->ammo = a;
    }
    if (S->kind == K_HEAL_MISSING && S->v[1] > 0 && tick >= S->next_heal) {
        int hp = I32(ch, 0x3c4), mx = I32(ch, 0x3c8);
        if (hp > 0 && hp < mx) {
            I32(ch, 0x3c4) = hp + (mx - hp) * S->v[0] / 100; S->st[2]++;
            static int nlog; if (nlog++ < 12) LOG("[starfx] heal: player %d tick %d hp %d -> %d of %d\n", i, tick, hp, I32(ch, 0x3c4), mx);
        }
        S->next_heal = tick + S->v[1];
    }
    return resend;
}

void starfx_publish(NbeResp *r) {   /* every response */
    r->star_valid = 1;
    for (int i = 0; i < NBE_MAXP; i++) {
        const SFx *S = &g_s[i];
        r->star_card[i] = S->card; r->star_kind[i] = S->kind;
        for (int k = 0; k < 4; k++) r->star_stat[i][k] = S->st[k];
    }
}
/* NB_STAR_VT=1 (a probe for notes/issue47.md): count the calls of 0xb2fe44 (the lazy init that calls the star power helper family at
 * 0xb3020c-0xb30620 with the player in x1) and how many had a player */
extern Module *g_libg;
void *hook_replace(Module *m, uint64_t off, void *repl);
static void (*o_init)(void *, void *); static long g_vt_n, g_vt_pl;
static void my_init(void *obj, void *player) {
    g_vt_n++; if (player) g_vt_pl++;
    if (g_vt_n <= 12 || g_vt_n % 500 == 0) LOG("[starfx] vt init #%ld obj %p player %p (with player %ld) lr %p\n", g_vt_n, obj, player, g_vt_pl, __builtin_return_address(0));
    o_init(obj, player);
}
void starfx_install(void) {
    int vt = getenv("NB_STAR_VT") ? atoi(getenv("NB_STAR_VT")) : 0;
    if (vt) o_init = hook_replace(g_libg, 0xb2fe44, (void *)my_init);
    const char *e = getenv("NB_STAR_FX"); g_on = !e || atoi(e) != 0;
    LOG("[starfx] star power effects: host effects %s\n", g_on ? "on" : "off");
}
