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
 *   reduce_all_damage_splitter 20 (Splitter_unique_2, Recording) R-T's head while his legs live (superfix_moves.c
 *                                                   superfix_split_partner) and the legs (starfx_pet_taken) take V1 % less
 *                                                   damage; by data id
 *   damage_buff_super 30 (Rosa_unique_2, Thorny Gloves) her main attack projectile (kind word +0x418 = 1) does V1 % more
 *                                                   while her super runs (skill instance 1, +0x8 its ActiveTime left > 0):
 *                                                   starfx_src_bonus. [?] V1 read as a percent: the text is "+<VALUE1> damage",
 *                                                   and 30 % of her 1000 punch at power 11 is the wiki's "+300"; by data id
 *   explosion_damage_increase 4000, 40 (SpawnerDude_unique, Handle With Care) every V1 ms (4000 / 50 = 80 ticks) Mr. P's next
 *                                                   suitcase explosion (his damage with a source that is not a projectile:
 *                                                   the SpawnerDudeExplosion area, which hits with no source object) does V2 %
 *                                                   more, on every target it hits in that tick: starfx_src_bonus. [?] the first charge comes V1
 *                                                   after the start, the next V1 after a charged explosion hit something
 *                                                   (an explosion that hits nothing keeps the charge); by data id
 *   wall_speed (Skater_unique, Kick, Push) Ollie walks WALL_SPEED_PCT % faster (status SkaterStarPowerSpeedBoost
 *                                                   SpeedBoostPercent 20) while a wall tile is within WALL_NEAR of him (env.c
 *                                                   env_wall_near); the move is re-sent when that changes; by data id
 *   consumable_shield_charge 3000, 80, -1 (Skater_unique_2, Renegade) when Ollie's super dash ends (env.c charge_end,
 *                                                   starfx_dash_end) he gets a V1 shield that decays to 0 over V2 ticks (80 =
 *                                                   4 s, the text: ticks as seconds); it takes damage before his hp (not the
 *                                                   storm's); a new dash restarts it. [?] Value3 (-1) has no known meaning; by data id
 * The cards still reach the config (+0x08, offline.c); libg's own readers of other cards run as before. NB_STAR_FX=0 turns
 * these off. State per player: NbeResp star_*. */
#include "nbhost.h"
#include "nbenv_proto.h"
#include <string.h>
#include <stdlib.h>

#define I32(p, o) (*(int32_t *)((uint8_t *)(p) + (o)))
#define PTR(p, o) (*(void **)((uint8_t *)(p) + (o)))

/* cards.csv Type enums (what star_audit prints for the cards, 2026-11-25) */
enum { K_NONE = 0, K_REDUCE_ALL, K_LOWHP_SHIELD, K_FULLHP_REDUCE, K_PREY, K_BERSERK, K_HEAL_MISSING, K_STEAL_HEAL, K_STEAL_DMG, K_SPEED_LOWHP, K_RELOAD_HIT, K_START_TOKENS, K_RELOAD_KILL, K_HEAL_BLINK, K_HEAL_PORTAL, K_AREA_RELOAD, K_ENV_PIERCE, K_ULTI_SHIELD, K_HEAT_KEEP, K_HEAT_SHIELD,
       K_SPLIT_REDUCE, K_SUPER_PUNCH, K_EXPLO_BOOST, K_WALL_SPEED, K_DASH_SHIELD };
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
/* round sp5: R-T's Recording, Rosa's Thorny Gloves, Mr. P's Handle With Care, Ollie's Kick, Push and Renegade */
#define CARD_SPLIT_REDUCE 23000554
#define CARD_SUPER_PUNCH 23000147
#define CARD_EXPLO_BOOST 23000204
#define CARD_WALL_SPEED 23000883
#define CARD_DASH_SHIELD 23000884
uint8_t *superfix_split_partner(uint8_t *c) __attribute__((weak));   /* superfix_moves.c: R-T's head's living legs / the legs' head */
int superfix_split_legs(uint8_t *c) __attribute__((weak));
int env_wall_near(int x, int y) __attribute__((weak));               /* env.c: a wall tile within WALL_NEAR of (x, y) */
#define WALL_SPEED_PCT 20   /* status_effects_logic SkaterStarPowerSpeedBoost SpeedBoostPercent (the card's StatusEffect) */
#define LEVEL 11   /* the sim's power level: heal_on_blink's <VALUE1> is Value1 at it (libg 0x90eb00: x + (level - 1) * (x / 10)) */
#define SPEED_LOWHP_BELOW_PCT 40
#define SPEED_LOWHP_PCT 35
#define TPS 20   /* sim ticks per second (the gear TID texts: 10 s = 200 ticks) */

typedef struct {
    int card, etype, kind, v[3];   /* card data id, Type enum, effect, Value1..3 */
    int next_heal;                 /* heal_continuous: the tick of the next heal */
    int buff_until, buff_pct;      /* steal_souls2: damage dealt +buff_pct % until that tick */
    int st[4];                     /* counts: hits reduced, hits boosted, heals / reload answers, kills used */
    int low;                       /* K_SPEED_LOWHP: below the hp line at the last tick; K_WALL_SPEED: by a wall */
    int ready;                     /* K_EXPLO_BOOST: the tick the next charge is ready */
    void *boost_src; int boost_tick;   /* K_EXPLO_BOOST: the charged explosion and its tick */
    int sh_until, sh_used;         /* K_DASH_SHIELD: the tick the shield is gone, the damage it took */
} SFx;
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
    if (card == CARD_SPLIT_REDUCE) return K_SPLIT_REDUCE;
    if (card == CARD_SUPER_PUNCH) return K_SUPER_PUNCH;
    if (card == CARD_EXPLO_BOOST) return K_EXPLO_BOOST;
    if (card == CARD_WALL_SPEED) return K_WALL_SPEED;
    if (card == CARD_DASH_SHIELD) return K_DASH_SHIELD;
    struct { int e, k; } t[] = { {ETYPE_REDUCE_ALL, K_REDUCE_ALL}, {ETYPE_LOWHP_SHIELD, K_LOWHP_SHIELD}, {ETYPE_FULLHP_REDUCE, K_FULLHP_REDUCE},
        {ETYPE_PREY, K_PREY}, {ETYPE_BERSERK, K_BERSERK}, {ETYPE_HEAL_MISSING, K_HEAL_MISSING}, {ETYPE_STEAL_HEAL, K_STEAL_HEAL},
        {ETYPE_STEAL_DMG, K_STEAL_DMG} };
    for (unsigned k = 0; k < sizeof t / sizeof *t; k++) if (t[k].e == etype && etype >= 0) return t[k].k;
    return K_NONE;
}

void starfx_clear(void) { memset(g_s, 0, sizeof g_s); }
/* RESET response (env.c div_publish): the card in the player's config (+0x08) */
void starfx_reset_player(int i, void *cfg) {
    if (i < 0 || i >= NBE_MAXP) return;
    SFx *S = &g_s[i]; memset(S, 0, sizeof *S);
    void *card = cfg ? PTR(cfg, 0x08) : NULL; if (!card) return;
    S->card = I32(card, 0x20); S->etype = I32(card, 0x100); S->kind = kind_of(S->etype, S->card);
    for (int k = 0; k < 3; k++) S->v[k] = I32(card, 0x110 + 4 * k);
    S->next_heal = S->v[1] > 0 ? S->v[1] : 0;
    if (S->kind == K_EXPLO_BOOST) { S->ready = S->v[0] / 50; S->boost_tick = -1; }   /* ms -> ticks (20 a second) */
    static int nlog; if (nlog++ < 40)
        LOG("[starfx] player %d: card %d type %d -> effect %d, values %d %d %d\n", i, S->card, S->etype, S->kind, S->v[0], S->v[1], S->v[2]);
}

/* damage d > 0 through the root 0xb422d0 from player ai's brawler (ach, ai = -1: not a player's) to player vi's (vch, vi = -1),
 * before the gear round's shield; storm = the storm's own hit */
int starfx_damage(uint8_t *ach, int ai, uint8_t *vch, int vi, int d, int storm, int tick) {
    if (!g_on || d <= 0 || storm) return d;
    long nd = d;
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
        else if (V->kind == K_SPLIT_REDUCE && superfix_split_partner && superfix_split_partner(vch)) red = V->v[0];
        if (red > 0) { nd = nd * (100 - (red > 100 ? 100 : red)) / 100; V->st[0]++; }
        if (V->kind == K_DASH_SHIELD && V->v[1] > 0 && tick < V->sh_until) {   /* Renegade: the decaying shield takes it first */
            long left = (long)V->v[0] * (V->sh_until - tick) / V->v[1] - V->sh_used, take = left < nd ? left : nd;
            if (take > 0) { nd -= take; V->sh_used += (int)take; V->st[0]++;
                static int nlog; if (nlog++ < 12) LOG("[starfx] Renegade: player %d's shield took %ld (left %ld) at tick %d\n", vi, take, left - take, tick); }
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
    return 0;
}

#define VTOF(o) ((int)((uint8_t *)PTR(o, 0) - g_libg->base))
#define B(off) ((uint8_t *)g_libg->base + (off))
extern Module *g_libg;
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
enum { SVT_PROJ = 0x1209318, SVT_CHAR = 0x1209020 };   /* env.c's projectile / character vtables */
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
/* env.c my_root, beside starfx_pierce_bonus: the extra damage of player ai's brawler ach on vch (player vi, -1: not a player's
 * brawler) through src, d the damage so far: Thorny Gloves, Handle With Care. 0: none */
int starfx_src_bonus(uint8_t *ach, int ai, uint8_t *vch, int vi, uint8_t *src, int d, int tick) {
    if (!g_on || !ach || !vch || ai < 0 || ai >= NBE_MAXP || d <= 0 || vi == ai) return 0;
    SFx *S = &g_s[ai]; if (S->kind != K_SUPER_PUNCH && S->kind != K_EXPLO_BOOST) return 0;
    if (I32(vch, 0x84) == I32(ach, 0x84)) return 0;   /* a teammate */
    int proj = src && VTOF(src) == SVT_PROJ;
    if (S->kind == K_SUPER_PUNCH) {
        uint8_t **sk = PTR(ach, 0x458); int n = I32(ach, 0x464); uint8_t *sk1 = sk && n >= 2 && n <= 16 ? sk[1] : NULL;
        if (!proj || PTR(src, 0xe0) != ach || I32(src, 0x418) != 1 || !sk1 || I32(sk1, 8) <= 0) return 0;
        S->st[1]++; return (int)((long)d * S->v[0] / 100);
    }
    /* K_EXPLO_BOOST */
    if (proj) return 0;   /* the suitcase's direct hit; its explosion is an area */
    if (src == S->boost_src && tick == S->boost_tick) { S->st[1]++; return (int)((long)d * S->v[1] / 100); }   /* the same explosion */
    if (tick < S->ready) return 0;
    S->boost_src = src; S->boost_tick = tick; S->ready = tick + S->v[0] / 50; S->st[1]++;
    return (int)((long)d * S->v[1] / 100);
}
/* env.c my_root: damage d to a character that is no player's brawler (vch): R-T's legs under Recording -> the damage */
int starfx_pet_taken(uint8_t *vch, uint8_t *ach, int d, int storm) {
    if (!g_on || !vch || d <= 0 || storm || !superfix_split_legs || !superfix_split_legs(vch)) return d;
    int own = I32(vch, 0x80); if (own < 0 || own >= NBE_MAXP || g_s[own].kind != K_SPLIT_REDUCE) return d;
    if (ach && VTOF(ach) == SVT_CHAR && I32(ach, 0x80) == own) return d;   /* his own */
    g_s[own].st[0]++; return d * (100 - g_s[own].v[0]) / 100;
}
/* env.c charge_end: player i's brawler ch ended its super's dash -> Renegade's shield starts */
void starfx_dash_end(int i, uint8_t *ch, int tick) {
    if (!g_on || i < 0 || i >= NBE_MAXP || !ch || g_s[i].kind != K_DASH_SHIELD) return;
    SFx *S = &g_s[i]; S->sh_until = tick + S->v[1]; S->sh_used = 0; S->st[2]++;
    static int nlog; if (nlog++ < 12) LOG("[starfx] Renegade: player %d's dash ended at tick %d: shield %d until tick %d\n", i, tick, S->v[0], S->sh_until);
}
void starfx_hit(uint8_t *ach, int ai, int vi, uint8_t *src, int removed) {
    if (!g_on || !ach || !src || removed <= 0 || ai < 0 || ai >= NBE_MAXP || vi < 0 || vi == ai) return;
    SFx *A = &g_s[ai];
    if (A->kind != K_RELOAD_HIT || VTOF(src) != SVT_PROJ || I32(src, 0x418) != 1) return;   /* the main attack's projectile only */
    uint8_t **sk = PTR(ach, 0x458); int n = I32(ach, 0x464);
    uint8_t *sk0 = sk && n >= 1 && n <= 16 ? sk[0] : NULL; if (!sk0) return;
    int mx = ((int (*)(void *, void *))B(0xb7aea4))(sk0, ach) * 1000; if (mx < 1000) mx = 1000;   /* full ammo (gadget.c max_ammo) */
    int a = I32(sk0, 0x18) + A->v[0] * 10; I32(sk0, 0x18) = a < mx ? a : mx; A->st[2]++;
    static int nlog; if (nlog++ < 12) LOG("[starfx] reload on hit: player %d hit player %d, ammo -> %d of %d\n", ai, vi, I32(sk0, 0x18), mx);
}

/* env.c rec_move: the move speed (units/s) for player i's brawler from base (the speed it would move with), 0 = unchanged */
int starfx_speed(int i, uint8_t *ch, int base) {
    if (!g_on || i < 0 || i >= NBE_MAXP || !ch || base <= 0) return 0;
    SFx *S = &g_s[i];
    if (S->kind == K_SPEED_LOWHP && I32(ch, 0x3c8) > 0 && I32(ch, 0x3c4) * 100 < SPEED_LOWHP_BELOW_PCT * I32(ch, 0x3c8)) {
        S->st[2]++; return base * (100 + SPEED_LOWHP_PCT) / 100;
    }
    if (S->kind == K_WALL_SPEED && env_wall_near && env_wall_near(I32(ch, 0x38), I32(ch, 0x3c))) { S->st[2]++; return base * (100 + WALL_SPEED_PCT) / 100; }
    return 0;
}

/* after every tick, per player i (ch = its brawler or NULL, alive) -> 1 if the move should be re-sent (the hp crossed a speed line) */
int starfx_tick_player(int i, uint8_t *ch, int alive, int tick) {
    if (!g_on || i < 0 || i >= NBE_MAXP || !ch || !alive) return 0;
    SFx *S = &g_s[i]; int resend = 0;
    if (S->kind == K_SPEED_LOWHP) {
        int low = I32(ch, 0x3c8) > 0 && I32(ch, 0x3c4) * 100 < SPEED_LOWHP_BELOW_PCT * I32(ch, 0x3c8);
        if (low != S->low) { S->low = low; resend = 1; }
    }
    if (S->kind == K_WALL_SPEED) {   /* Kick, Push: by a wall or not, a change re-sends the move */
        int w = env_wall_near && env_wall_near(I32(ch, 0x38), I32(ch, 0x3c));
        if (w != S->low) { S->low = w; resend = 1; }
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
