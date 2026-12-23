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
 *   wall_shield 20 (FishTank_unique_2, Take Cover)   V1 % less damage taken while a wall is within WALL_NEAR of Hank (libg's
 *                                                   line test 0xa56dc0 on the sim's tile map, 8 directions); by data id
 *   samurai_shield 5 (Samurai_unique_2, Nigiri Nemesis) after V1 seconds with no damage taken, the next hit of an enemy (not
 *                                                   the storm; the storm's damage restarts the wait) is SAMURAI_SHIELD_PCT % less
 *                                                   (the card's StatusEffect SamuraiShield: ShieldPercent 60, CancelOnDamage)
 *   transfer_damage_to_pet 24, 30 (Twins_unique, Protect) while Lawrie (a living character of Larry's player that is not his
 *                                                   brawler) is within V1 x PET_RANGE_UNIT, V2 % of each hit on Larry goes to
 *                                                   Lawrie instead: starfx_pet_share, asked by env.c's damage root (as Wendy's
 *                                                   dome: the share through the root on Lawrie, counted as dealt damage)
 *   ammo_from_pet_damage 24, 30 (Twins_unique_2, Assist) a hit of Lawrie on an enemy character, Lawrie within V1 x
 *                                                   PET_RANGE_UNIT of Larry: Larry gets V2 % of an ammo bar back (starfx_hit;
 *                                                   [?] once a tick, so once for the pellets of one wave)
 *   reflect_damage_aoe 30 (Driller_unique, Counter Crush) V1 % of the hp Jacky loses to a hit (not the storm [?]) hits every
 *                                                   enemy character within REFLECT_R of her at once, she the attacker:
 *                                                   starfx_reflect, from env.c's damage root (the card's AreaEffect
 *                                                   DrillerReflectArea: Damage type, Radius 1200; its 500 ms life is one hit)
 *   speed_invisible (Ninja_unique, Smoke Trails)      while Leon is invisible (env.c env_invis: his super or an invisibility
 *                                                   status) he walks SPEED_INVIS_PCT % faster (the card's StatusEffect
 *                                                   NinjaUltiSpeedBoost: SpeedBoostPercent 30)
 *   heal_invisible 20 (Ninja_unique_2, Invisiheal)  while Leon is invisible, every TPS ticks V1 % of his max hp back (the text's
 *                                                   1320 a second: Hitpoints at power 11 6600 x 20 %), capped at max hp
 *   storm_steal_ammo... 150 (Geisha_unique_2)       Kaze's Fan Storm (its GeishaStormDamage area, at the area's first tick) takes
 *                                                   STORM_AMMO_PCT % of a full magazine [?] from every enemy brawler within
 *                                                   STORM_AMMO_R of its centre (the card's AreaEffect GeishaStormLoseAmmo:
 *                                                   LoseAmmo, Radius 1200, CustomValue 34): starfx_area, from env.c env_area_tick.
 *                                                   Value1 150 (the "longer transform status effect" half of the Type) is not used
 * The cards still reach the config (+0x08, offline.c); libg's own readers of other cards run as before. NB_STAR_FX=0 turns
 * these off. State per player: NbeResp star_*. */
#include "nbhost.h"
#include "nbenv_proto.h"
#include <string.h>
#include <stdlib.h>

#define I32(p, o) (*(int32_t *)((uint8_t *)(p) + (o)))
#define PTR(p, o) (*(void **)((uint8_t *)(p) + (o)))
#define B(off) ((uint8_t *)g_libg->base + (off))
extern Module *g_libg;

/* cards.csv Type enums (what star_audit prints for the cards, 2026-11-25) */
enum { K_NONE = 0, K_REDUCE_ALL, K_LOWHP_SHIELD, K_FULLHP_REDUCE, K_PREY, K_BERSERK, K_HEAL_MISSING, K_STEAL_HEAL, K_STEAL_DMG, K_SPEED_LOWHP, K_RELOAD_HIT, K_START_TOKENS, K_RELOAD_KILL, K_HEAL_BLINK, K_HEAL_PORTAL, K_AREA_RELOAD, K_ENV_PIERCE, K_ULTI_SHIELD, K_HEAT_KEEP, K_HEAT_SHIELD,
       K_WALL_SHIELD, K_SAMURAI_SHIELD, K_PET_SHARE, K_PET_AMMO, K_REFLECT, K_SPEED_INVIS, K_HEAL_INVIS, K_STORM_AMMO };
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
/* sp3 (bsrl-sim #113): Hank's Take Cover, Kenji's Nigiri Nemesis, Larry's Protect / Assist, Jacky's Counter Crush, Leon's
 * Smoke Trails / Invisiheal, Kaze's Fan Storm ammo card (Geisha_unique_2) */
#define CARD_WALL_SHIELD 23000578
#define CARD_SAMURAI_SHIELD 23000816
#define CARD_PET_SHARE 23000659
#define CARD_PET_AMMO 23000660
#define CARD_REFLECT 23000222
#define CARD_SPEED_INVIS 23000119
#define CARD_HEAL_INVIS 23000141
#define CARD_STORM_AMMO 23000939
#define WALL_NEAR 450           /* [?] "near a wall": a wall within 1.5 tiles of Hank's centre; the data has no distance */
#define SAMURAI_SHIELD_PCT 60   /* status_effects_logic SamuraiShield ShieldPercent (the card's StatusEffect) */
#define PET_RANGE_UNIT 100      /* Twins Value1 24 in the CastingRange unit (100 u, a third of a tile): 2400 = 8 tiles */
#define REFLECT_R 1200          /* area_effects_logic DrillerReflectArea Radius (the card's AreaEffect) */
#define SPEED_INVIS_PCT 30      /* status_effects_logic NinjaUltiSpeedBoost SpeedBoostPercent (the card's StatusEffect) */
#define STORM_AMMO_R 1200       /* area_effects_logic GeishaStormLoseAmmo Radius (the card's AreaEffect) */
#define STORM_AMMO_PCT 34       /* GeishaStormLoseAmmo CustomValue */
int env_invis(int i) __attribute__((weak));                 /* env.c: player i's brawler is invisible now */
uint8_t *env_brawler(int i) __attribute__((weak));          /* env.c: player i's living brawler, or NULL */
int env_bf_chars(void *sim, uint8_t **ch, int *team, int max) __attribute__((weak));   /* env.c: the brawlers per player */
void *div_data(int id) __attribute__((weak));               /* env.c: a data row by global id */
#define LEVEL 11   /* the sim's power level: heal_on_blink's <VALUE1> is Value1 at it (libg 0x90eb00: x + (level - 1) * (x / 10)) */
#define SPEED_LOWHP_BELOW_PCT 40
#define SPEED_LOWHP_PCT 35
#define TPS 20   /* sim ticks per second (the gear TID texts: 10 s = 200 ticks) */

typedef struct {
    int card, etype, kind, v[3];   /* card data id, Type enum, effect, Value1..3 */
    int next_heal;                 /* heal_continuous: the tick of the next heal */
    int buff_until, buff_pct;      /* steal_souls2: damage dealt +buff_pct % until that tick */
    int st[4];                     /* counts: hits reduced, hits boosted, heals / reload answers, kills used */
    int low;                       /* K_SPEED_LOWHP: below the hp line at the last tick; K_SPEED_INVIS: invisible at the last tick */
    int last_hit;                  /* K_SAMURAI_SHIELD: the tick of the last damage taken */
    int inv_heal;                  /* K_HEAL_INVIS: the tick of the next heal while invisible (0: not invisible) */
    int pet_tick;                  /* K_PET_AMMO: the tick of the last ammo given (one a Lawrie attack) */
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
    { static const int ids[][2] = { {CARD_WALL_SHIELD, K_WALL_SHIELD}, {CARD_SAMURAI_SHIELD, K_SAMURAI_SHIELD}, {CARD_PET_SHARE, K_PET_SHARE},
        {CARD_PET_AMMO, K_PET_AMMO}, {CARD_REFLECT, K_REFLECT}, {CARD_SPEED_INVIS, K_SPEED_INVIS}, {CARD_HEAL_INVIS, K_HEAL_INVIS},
        {CARD_STORM_AMMO, K_STORM_AMMO} };
      for (unsigned k = 0; k < sizeof ids / sizeof *ids; k++) if (card == ids[k][0]) return ids[k][1]; }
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
    static int nlog; if (nlog++ < 40)
        LOG("[starfx] player %d: card %d type %d -> effect %d, values %d %d %d\n", i, S->card, S->etype, S->kind, S->v[0], S->v[1], S->v[2]);
}

/* damage d > 0 through the root 0xb422d0 from player ai's brawler (ach, ai = -1: not a player's) to player vi's (vch, vi = -1),
 * before the gear round's shield; storm = the storm's own hit */
static int near_wall(uint8_t *ch) {   /* Take Cover: a wall within WALL_NEAR (a line from his centre that libg's line test blocks) */
    void *sim = ((void *(*)(void *))B(0xb6a378))(ch), *map = sim ? PTR(sim, 0x68) : NULL;
    if (!map) return 0;
    static const int dx[8] = {1000, 707, 0, -707, -1000, -707, 0, 707}, dy[8] = {0, 707, 1000, 707, 0, -707, -1000, -707};
    int x = I32(ch, 0x38), y = I32(ch, 0x3c);
    for (int k = 0; k < 8; k++)
        if (!((int (*)(void *, int, int, int, int))B(0xa56dc0))(map, x, y, x + dx[k] * WALL_NEAR / 1000, y + dy[k] * WALL_NEAR / 1000)) return 1;
    return 0;
}
int starfx_damage(uint8_t *ach, int ai, uint8_t *vch, int vi, int d, int storm, int tick) {
    if (!g_on || d <= 0) return d;
    if (storm) { if (vi >= 0 && vi < NBE_MAXP && g_s[vi].kind == K_SAMURAI_SHIELD) g_s[vi].last_hit = tick; return d; }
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
        else if (V->kind == K_WALL_SHIELD && near_wall(vch)) red = V->v[0];
        else if (V->kind == K_SAMURAI_SHIELD) {
            if (tick - V->last_hit >= V->v[0] * TPS) { red = SAMURAI_SHIELD_PCT;
                static int nlog; if (nlog++ < 12) LOG("[starfx] Nigiri Nemesis: player %d, %d ticks untouched: hit %d -> %d\n", vi, tick - V->last_hit, d, d * (100 - red) / 100); }
            V->last_hit = tick;
        }
        if (red > 0) { nd = nd * (100 - (red > 100 ? 100 : red)) / 100; V->st[0]++; }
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

/* env.c my_root: Protect's share for a hit on player vi's brawler: the % (V2) and the range (*range) within which Lawrie takes it, 0: none */
int starfx_pet_share(int vi, int *range) {
    if (!g_on || vi < 0 || vi >= NBE_MAXP || g_s[vi].kind != K_PET_SHARE) return 0;
    *range = g_s[vi].v[0] * PET_RANGE_UNIT; g_s[vi].st[0]++; return g_s[vi].v[1];
}
/* env.c my_root, after the root: Counter Crush's damage for player vi's brawler, which lost `lost` hp to a hit (not the storm);
 * *range: the radius; 0: no card */
int starfx_reflect(int vi, int lost, int *range) {
    if (!g_on || vi < 0 || vi >= NBE_MAXP || g_s[vi].kind != K_REFLECT || lost <= 0) return 0;
    *range = REFLECT_R; g_s[vi].st[1]++; return lost * g_s[vi].v[0] / 100;
}
/* a data row by name (hyper.c data_named) */
static void *row_named(int table, const char *name) {
    if (!div_data) return NULL;
    for (int idx = 0, miss = 0; idx < 4000 && miss < 64; idx++) {
        uint8_t *d = div_data(table * 1000000 + idx);
        if (!d) { miss++; continue; }
        miss = 0;
        void *s = PTR(d, 8) ? ((void *(*)(void *, int))B(0xcf6a28))(PTR(d, 8), 0) : NULL;
        if (s && (((int (*)(void *, const char *))B(0xe9779c))(s, name) & 1)) return d;
    }
    return NULL;
}
static int max_ammo(uint8_t *ch, uint8_t **sk0) {   /* slot 0's full ammo (gadget.c max_ammo), *sk0 its skill; 0: none */
    uint8_t **sk = PTR(ch, 0x458); int n = I32(ch, 0x464); *sk0 = sk && n >= 1 && n <= 16 ? sk[0] : NULL;
    if (!*sk0) return 0;
    int mx = ((int (*)(void *, void *))B(0xb7aea4))(*sk0, ch) * 1000; return mx < 1000 ? 1000 : mx;
}
/* env.c env_area_tick, every area tick: area a (data d) whose owner is player oi's brawler own. Kaze's Fan Storm card: at the
 * storm area's first tick, enemy brawlers within STORM_AMMO_R of its centre lose STORM_AMMO_PCT % of a full magazine */
void starfx_area(uint8_t *a, uint8_t *d, uint8_t *own, int oi, void *sim) {
    if (!g_on || !a || !d || !own || !sim || oi < 0 || oi >= NBE_MAXP || g_s[oi].kind != K_STORM_AMMO || !env_bf_chars) return;
    static void *storm; static int looked;
    if (!looked) { looked = 1; storm = row_named(17, "GeishaStormDamage"); LOG("[starfx] Fan Storm area row %p\n", storm); }
    if (!storm || d != storm) return;
    static struct { uint8_t *a; int id; } seen[16]; static int nseen;
    for (int k = 0; k < 16; k++) if (seen[k].a == a && seen[k].id == I32(a, 8)) return;
    seen[nseen].a = a; seen[nseen].id = I32(a, 8); nseen = (nseen + 1) % 16;
    uint8_t *ch[NBE_MAXP]; int team[NBE_MAXP], n = env_bf_chars(sim, ch, team, NBE_MAXP), x = I32(a, 0x38), y = I32(a, 0x3c);
    for (int j = 0; j < n; j++) {
        if (!ch[j] || j == oi || I32(ch[j], 0x84) == I32(own, 0x84)) continue;   /* enemies only */
        long dx = I32(ch[j], 0x38) - x, dy = I32(ch[j], 0x3c) - y; if (dx * dx + dy * dy > (long)STORM_AMMO_R * STORM_AMMO_R) continue;
        uint8_t *sk0; int mx = max_ammo(ch[j], &sk0); if (!mx) continue;
        int a0 = I32(sk0, 0x18), a1 = a0 - mx * STORM_AMMO_PCT / 100; I32(sk0, 0x18) = a1 > 0 ? a1 : 0; g_s[oi].st[2]++;
        static int nlog; if (nlog++ < 12) LOG("[starfx] Fan Storm: player %d's storm %d takes player %d's ammo %d -> %d of %d\n", oi, I32(a, 8), j, a0, I32(sk0, 0x18), mx);
    }
}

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
void starfx_hit(uint8_t *ach, int ai, int vi, uint8_t *src, int removed) {
    if (!g_on || !ach || !src || removed <= 0 || ai < 0 || ai >= NBE_MAXP || vi < 0 || vi == ai) return;
    SFx *A = &g_s[ai];
    if (A->kind == K_PET_AMMO) {   /* Assist: a hit of Lawrie (not Larry himself) within range of Larry */
        uint8_t *br = env_brawler ? env_brawler(ai) : NULL, *sk0; if (!br || br == ach || I32(br, 0x84) != I32(ach, 0x84)) return;
        long dx = I32(br, 0x38) - I32(ach, 0x38), dy = I32(br, 0x3c) - I32(ach, 0x3c), r = (long)A->v[0] * PET_RANGE_UNIT;
        if (dx * dx + dy * dy > r * r) return;
        void *sim = ((void *(*)(void *))B(0xb6a378))(ach); int t = sim ? I32(sim, 0x10) + 1 : 0;
        if (t == A->pet_tick) return;   /* [?] once a Lawrie attack: the pellets of one wave land in the same tick */
        A->pet_tick = t;
        int mx = max_ammo(br, &sk0); if (!mx) return;
        int a0 = I32(sk0, 0x18), a = a0 + A->v[1] * 10; I32(sk0, 0x18) = a < mx ? a : mx; A->st[2]++;   /* V2 % of a 1000 bar */
        static int nlog; if (nlog++ < 12) LOG("[starfx] Assist: player %d's pet hit player %d, ammo %d -> %d of %d\n", ai, vi, a0, I32(sk0, 0x18), mx);
        return;
    }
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
    if (S->kind == K_SPEED_INVIS && env_invis && env_invis(i)) { S->st[2]++; return base * (100 + SPEED_INVIS_PCT) / 100; }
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
    if (S->kind == K_SPEED_INVIS) { int inv = env_invis && env_invis(i); if (inv != S->low) { S->low = inv; resend = 1; } }
    if (S->kind == K_HEAL_INVIS) {
        int inv = env_invis && env_invis(i);
        if (!inv) S->inv_heal = 0;
        else if (!S->inv_heal) S->inv_heal = tick + TPS;   /* "health per second": the first after a second invisible */
        else if (tick >= S->inv_heal) {
            int hp = I32(ch, 0x3c4), mx = I32(ch, 0x3c8);
            if (hp > 0 && hp < mx) { long h = hp + (long)mx * S->v[0] / 100; I32(ch, 0x3c4) = h < mx ? (int)h : mx; S->st[2]++;
                static int nlog; if (nlog++ < 12) LOG("[starfx] Invisiheal: player %d tick %d hp %d -> %d of %d\n", i, tick, hp, I32(ch, 0x3c4), mx); }
            S->inv_heal = tick + TPS;
        }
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
