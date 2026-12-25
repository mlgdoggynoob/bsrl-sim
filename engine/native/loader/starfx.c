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
 * bsrl-sim sp3 (Hank, Kenji, Larry, Jacky, Leon, Kaze; by data id):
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
 * bsrl-sim sp4 (Lola, Meg, Mandy, Lily, Lou; by data id):
 *   last_shot_damage 66, 30 (Duplicator_unique, Improvise) a main attack projectile (kind 1) of Lola's own brawler that hits
 *                                                   while her ammo (weapon skill +0x18) is under one bar (the shot came from
 *                                                   her last round [?]: read at the hit, not at the fire) deals V2 % more:
 *                                                   starfx_shot_damage, from env.c's damage root; V1 66 is not in the text
 *   downgrade_shield 40, 100 (MechaDude_unique, Force Field) V1 % less damage taken for V2 ticks (the text: "ticks as
 *                                                   seconds", 100 = 5 s) after her mech breaks: starfx_mech_pop, from env.c
 *                                                   mech_pop; by data id
 *   heal_ulti 600 (MechaDude_unique_2, Heavy Metal) a hit of the mech (MechaDudeBig, UniqueProperty 2) on an enemy brawler while
 *                                                   its super runs (skill 1 activated <= HM_ULTI_TICKS ago) heals the mech V1 at the power level (1200),
 *                                                   capped at its max hp; [?] every damage event of a swing counts as one
 *                                                   enemy hit; by data id
 *   shield_while_charged_up 50 (Beamer_unique_2, Hard Candy) V1 % less damage taken while Mandy is Focused: her Focus bar
 *                                                   (bar_fix.c, UniqueProperty 12: +0xbf8 of max +0xc0c) is full [?]; by data id
 *   enemy_area_increase_speed (Ambusher_unique_2, Vigilance) Lily walks VIGIL_PCT % faster while an enemy brawler is within
 *                                                   VIGIL_R of her (her Super charge radius); by data id
 *   freeze_damage (IceDude_unique_2, Hypothermia) a brawler with a freeze meter (superfix_cc.c superfix_freeze_pm, promille)
 *                                                   deals HYPO_PCT % x meter / 1000 less damage while any player carries the
 *                                                   card ([?] the meter does not keep who froze it); by data id
 * bsrl-sim sp5 (R-T, Rosa, Mr. P, Ollie; by data id):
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
 * bsrl-sim sp6 (Stu, Sprout, Willow, Ziggy, Shade; by data id):
 *   heal_on_charge 8 (Roller_unique_2, Gaso-Heal) Stu's super (his dash: env.c native_charge_start with the super's slot
 *                                                   active) heals him V1 % of his max hp at its start: starfx_charge (the text
 *                                                   "restores <VALUE1> of Stu's health" names no unit; V1 % of max: 8 % x 7000 =
 *                                                   560, the official Feb 2026 notes' 560); by data id
 *   bush_shield 30, 60 (Wally_unique_2, Photosynthesis) V1 % less damage taken while Sprout stands on a bush tile (env.c
 *                                                   env_ground) and for V2 ticks after the last tick on one; by data id
 *   reload_debuff 30, 60 (Puppeteer_unique, Love Is Blind) an enemy brawler Willow damages (her Lantern's Curse and its poison
 *                                                   ticks) reloads V1 % slower for V2 ticks after that damage (the text: "for 3
 *                                                   seconds", ticksasseconds): -V1 in that brawler's reload aggregate; by data id
 *   ulti_area_status (Fury_unique_1, Thunderstruck) an enemy brawler Ziggy's storm (superfix.c superfix_storm_area) damages
 *                                                   gets the card's StatusEffect FurySlowdown (status_effects_logic: 20 %
 *                                                   slower for 20 ticks) through libg's add 0xb35dd0; by data id
 *   melee_dead_center_reward 1 (Ghost_unique, Spooky Speedster) libg's dead-centre branch of the melee hit (0xb5ad54..) asks
 *                                                   0xba98b0(attacker +0x48, 133) for the status of the attacker's trait 133 and
 *                                                   adds it (0xba3230); no trait 133 is built from the card in this libg, so
 *                                                   that call (bl at 0xb5ae10) answers the card's StatusEffect
 *                                                   GhostDeadCenterReward (15 % faster for 20 ticks) for a carrier; by data id
 * The cards still reach the config (+0x08, offline.c); libg's own readers of other cards run as before. NB_STAR_FX=0 turns
 * these off. State per player: NbeResp star_*. */
#include "nbhost.h"
#include "nbenv_proto.h"
#include <string.h>
#include <stdlib.h>
#include <math.h>

#define I32(p, o) (*(int32_t *)((uint8_t *)(p) + (o)))
#define PTR(p, o) (*(void **)((uint8_t *)(p) + (o)))
#define VTOF(o) ((int)((uint8_t *)PTR(o, 0) - g_libg->base))
#define B(off) ((uint8_t *)g_libg->base + (off))
extern Module *g_libg;
enum { SVT_PROJ = 0x1209318, SVT_CHAR = 0x1209020 };   /* env.c's projectile and character vtables */

/* cards.csv Type enums (what star_audit prints for the cards, 2026-11-25) */
enum { K_NONE = 0, K_REDUCE_ALL, K_LOWHP_SHIELD, K_FULLHP_REDUCE, K_PREY, K_BERSERK, K_HEAL_MISSING, K_STEAL_HEAL, K_STEAL_DMG, K_SPEED_LOWHP, K_RELOAD_HIT, K_START_TOKENS, K_RELOAD_KILL, K_HEAL_BLINK, K_HEAL_PORTAL, K_AREA_RELOAD, K_ENV_PIERCE, K_ULTI_SHIELD, K_HEAT_KEEP, K_HEAT_SHIELD,
       K_SHIELD_ROLL, K_RELOAD_SUPER, K_BURN_SUPER, K_SPEED_SUPER, K_KARMA, K_KILL_SUPER, K_SOLES, K_SLOW_HIT, K_SPEED_FULL, K_XFACTOR,
       K_ULTI_DEFENSE, K_HR_SPEED, K_HR_SHIELD, K_BEE_SHIELD, K_ELECTRO_SHIELD, K_CRIPPLE, K_MALAISE, K_MAGNUM,
       K_WALL_SHIELD, K_SAMURAI_SHIELD, K_PET_SHARE, K_PET_AMMO, K_REFLECT, K_SPEED_INVIS, K_HEAL_INVIS, K_STORM_AMMO,
       K_LAST_SHOT, K_DOWN_SHIELD, K_HEAL_ULTI, K_FOCUS_SHIELD, K_ENEMY_SPEED, K_FREEZE_DMG,
       K_SPLIT_REDUCE, K_SUPER_PUNCH, K_EXPLO_BOOST, K_WALL_SPEED, K_DASH_SHIELD,
       K_HEAL_CHARGE, K_BUSH_SHIELD, K_RELOAD_DEBUFF, K_STORM_SLOW, K_DC_REWARD };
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
/* Lola's Improvise (Duplicator_unique, row 23000431), Meg's Force Field / Heavy Metal (MechaDude_unique 23000421 / _2 23000422),
 * Mandy's Hard Candy (Beamer_unique_2 23000544), Lily's Vigilance (Ambusher_unique_2 23000753), Lou's Hypothermia
 * (IceDude_unique_2 23000325) */
#define CARD_LAST_SHOT 23000431
#define CARD_DOWN_SHIELD 23000421
#define CARD_HEAL_ULTI 23000422
#define CARD_FOCUS_SHIELD 23000544
#define CARD_ENEMY_SPEED 23000753
#define CARD_FREEZE_DMG 23000325
#define VIGIL_PCT 15   /* the card's StatusEffect AmbusherStarPowerSpeedBoost: SpeedBoostPercent 15 */
#define VIGIL_R 1800   /* "her Super charge radius": area_effects_logic AmbusherSuperChargeArea Radius 1800 */
#define HYPO_PCT 50    /* the card's StatusEffect IceDudeHypothermia: DamageReducePercent 50, PartialStunBasedDamageReduce */
int superfix_freeze_pm(uint8_t *ch) __attribute__((weak));   /* superfix_cc.c: the freeze meter of ch, promille (0 = none) */
int env_char_owner(void *ch) __attribute__((weak));          /* env.c: the player whose brawler ch is, -1 */
int env_bf_chars(void *sim, uint8_t **ch, int *team, int max) __attribute__((weak));   /* env.c: the live brawlers and teams */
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
/* Stu's Gaso-Heal (Roller_unique_2, row 23000363), Sprout's Photosynthesis (Wally_unique_2, 23000241), Willow's Love Is Blind
 * (Puppeteer_unique, 23000561), Ziggy's Thunderstruck (Fury_unique_1, 23001047), Shade's Spooky Speedster (Ghost_unique,
 * 23000832) */
#define CARD_HEAL_CHARGE 23000363
#define CARD_BUSH_SHIELD 23000241
#define CARD_RELOAD_DEBUFF 23000561
#define CARD_STORM_SLOW 23001047
#define CARD_DC_REWARD 23000832
int env_ground(void *sim, int x, int y) __attribute__((weak));      /* env.c: 1 = a bush tile at world (x, y) */
int superfix_storm_area(uint8_t *a) __attribute__((weak));          /* superfix.c: a is one of Ziggy's storm areas */
#define LEVEL 11   /* the sim's power level: heal_on_blink's <VALUE1> is Value1 at it (libg 0x90eb00: x + (level - 1) * (x / 10)) */
#define SPEED_LOWHP_BELOW_PCT 40
#include "live_numbers_gen.h"
#define SPEED_LOWHP_PCT (live_numbers_on() ? LN_SPEED_LOWHP_PCT : 35)   /* Robo Retreat: 25 since 11 Nov 2026 (NB_LIVE_NUMBERS=1) */
#define TPS 20   /* sim ticks per second (the gear TID texts: 10 s = 200 ticks) */

typedef struct {
    int card, etype, kind, v[3];   /* card data id, Type enum, effect, Value1..3 */
    int next_heal;                 /* heal_continuous: the tick of the next heal */
    int buff_until, buff_pct;      /* steal_souls2: damage dealt +buff_pct % until that tick */
    int st[4];                     /* counts: hits reduced, hits boosted, heals / reload answers, kills used */
    int low;                       /* K_SPEED_LOWHP: below the hp line at the last tick; K_HR_SPEED: the bar was full;
                                      K_SPEED_INVIS: invisible at the last tick; K_WALL_SPEED: by a wall */
    void *srow;                    /* sp2: the card's StatusEffect row (NULL: none) */
    int until;                     /* K_RELOAD_SUPER: the doubled reload's end tick; K_SOLES: the next tick a hit is cut;
                                      K_ELECTRO_SHIELD: shield until this tick; K_DOWN_SHIELD: the shield's end tick */
    int kv[KARMA_N][3];            /* K_KARMA: victim character id, tick of the last spray hit, hits in a row */
    int charged, fired_charged, ammo;   /* K_BEE_SHIELD: next shot charged, the last shot fired charged, ammo at the last tick */
    int last_hit;                  /* K_SAMURAI_SHIELD: the tick of the last damage taken */
    int inv_heal;                  /* K_HEAL_INVIS: the tick of the next heal while invisible (0: not invisible) */
    int pet_tick;                  /* K_PET_AMMO: the tick of the last ammo given (one a Lawrie attack) */
    int near;                      /* K_ENEMY_SPEED: an enemy brawler within VIGIL_R at the last tick */
    int ready;                     /* K_EXPLO_BOOST: the tick the next charge is ready */
    void *boost_src; int boost_tick;   /* K_EXPLO_BOOST: the charged explosion and its tick */
    int sh_until, sh_used;         /* K_DASH_SHIELD: the tick the shield is gone, the damage it took */
    int bush_tick;                 /* K_BUSH_SHIELD: the last tick on a bush tile */
    int rd_until, rd_pct;          /* any player: Love Is Blind's slower reload (rd_pct %) until that tick */
} SFx;
static int g_tick;                 /* the last tick seen (starfx_reload_pct has none) */
static int g_heal_until[NBE_MAXP], g_heal_cut[NBE_MAXP];   /* Malaise on player i's brawler: until that tick, cut % */
static SFx g_s[NBE_MAXP];
static int g_on = 1, g_hypo;       /* g_hypo: players carrying Hypothermia */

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
    { static const int ids[][2] = { {CARD_WALL_SHIELD, K_WALL_SHIELD}, {CARD_SAMURAI_SHIELD, K_SAMURAI_SHIELD}, {CARD_PET_SHARE, K_PET_SHARE},
        {CARD_PET_AMMO, K_PET_AMMO}, {CARD_REFLECT, K_REFLECT}, {CARD_SPEED_INVIS, K_SPEED_INVIS}, {CARD_HEAL_INVIS, K_HEAL_INVIS},
        {CARD_STORM_AMMO, K_STORM_AMMO} };
      for (unsigned k = 0; k < sizeof ids / sizeof *ids; k++) if (card == ids[k][0]) return ids[k][1]; }
    if (card == CARD_LAST_SHOT) return K_LAST_SHOT;
    if (card == CARD_DOWN_SHIELD) return K_DOWN_SHIELD;
    if (card == CARD_HEAL_ULTI) return K_HEAL_ULTI;
    if (card == CARD_FOCUS_SHIELD) return K_FOCUS_SHIELD;
    if (card == CARD_ENEMY_SPEED) return K_ENEMY_SPEED;
    if (card == CARD_FREEZE_DMG) return K_FREEZE_DMG;
    if (card == CARD_SPLIT_REDUCE) return K_SPLIT_REDUCE;
    if (card == CARD_SUPER_PUNCH) return K_SUPER_PUNCH;
    if (card == CARD_EXPLO_BOOST) return K_EXPLO_BOOST;
    if (card == CARD_WALL_SPEED) return K_WALL_SPEED;
    if (card == CARD_DASH_SHIELD) return K_DASH_SHIELD;
    if (card == CARD_HEAL_CHARGE) return K_HEAL_CHARGE;
    if (card == CARD_BUSH_SHIELD) return K_BUSH_SHIELD;
    if (card == CARD_RELOAD_DEBUFF) return K_RELOAD_DEBUFF;
    if (card == CARD_STORM_SLOW) return K_STORM_SLOW;
    if (card == CARD_DC_REWARD) return K_DC_REWARD;
    struct { int e, k; } t[] = { {ETYPE_REDUCE_ALL, K_REDUCE_ALL}, {ETYPE_LOWHP_SHIELD, K_LOWHP_SHIELD}, {ETYPE_FULLHP_REDUCE, K_FULLHP_REDUCE},
        {ETYPE_PREY, K_PREY}, {ETYPE_BERSERK, K_BERSERK}, {ETYPE_HEAL_MISSING, K_HEAL_MISSING}, {ETYPE_STEAL_HEAL, K_STEAL_HEAL},
        {ETYPE_STEAL_DMG, K_STEAL_DMG} };
    for (unsigned k = 0; k < sizeof t / sizeof *t; k++) if (t[k].e == etype && etype >= 0) return t[k].k;
    return K_NONE;
}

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
void starfx_clear(void) { memset(g_s, 0, sizeof g_s); memset(g_heal_until, 0, sizeof g_heal_until); memset(g_heal_cut, 0, sizeof g_heal_cut); g_hypo = 0; }
static int bar_full(uint8_t *ch) { return I32(ch, 0xc08) == BAR_HOMERUN && I32(ch, 0xc0c) > 0 && I32(ch, 0xbf8) >= I32(ch, 0xc0c); }
static int ulti_on(uint8_t *ch) {   /* the super skill instance (slot 1) runs: +8 its ActiveTime left (hyper.c's trail) */
    uint8_t **sk = PTR(ch, 0x458); int n = I32(ch, 0x464);
    return sk && n >= 2 && n <= 16 && sk[1] && I32(sk[1], 8) > 0;
}
/* RESET response (env.c div_publish): the card in the player's config (+0x08) */
void starfx_reset_player(int i, void *cfg) {
    if (i < 0 || i >= NBE_MAXP) return;
    SFx *S = &g_s[i]; if (S->kind == K_FREEZE_DMG && g_hypo > 0) g_hypo--;
    memset(S, 0, sizeof *S); S->bush_tick = -1000000;
    void *card = cfg ? PTR(cfg, 0x08) : NULL; if (!card) return;
    S->card = I32(card, 0x20); S->etype = I32(card, 0x100); S->kind = kind_of(S->etype, S->card);
    for (int k = 0; k < 3; k++) S->v[k] = I32(card, 0x110 + 4 * k);
    S->next_heal = S->v[1] > 0 ? S->v[1] : 0;
    if (S->kind == K_FREEZE_DMG) g_hypo++;
    for (unsigned k = 0; k < sizeof SP2 / sizeof *SP2; k++) if (SP2[k].card == S->card && SP2[k].status) S->srow = status_row(SP2[k].status);
    if (S->kind == K_EXPLO_BOOST) { S->ready = S->v[0] / 50; S->boost_tick = -1; }   /* ms -> ticks (20 a second) */
    static int nlog; if (nlog++ < 40)
        LOG("[starfx] player %d: card %d type %d -> effect %d, values %d %d %d\n", i, S->card, S->etype, S->kind, S->v[0], S->v[1], S->v[2]);
}

/* Heavy Metal: player ai's brawler ach hits the brawler of player vi; while ach is the mech (UniqueProperty 2) and its super
 * runs (skill 1's last activation tick +0x34, -1 before the first, at most HM_ULTI_TICKS ago), it heals V1 at the power level */
#define HM_ULTI_TICKS 8   /* MechaDudeBigUlti ActiveTime 350 ms = 7 ticks, and the tick of the cast */
static void heal_ulti(SFx *A, uint8_t *ach, int ai, int vi, int tick) {
    uint8_t **sk = VTOF(ach) == SVT_CHAR ? PTR(ach, 0x458) : NULL; int n = sk ? I32(ach, 0x464) : 0;
    void *cd = sk ? ((void *(*)(void *))B(0xb6a384))(ach) : NULL;
    if (!sk || n < 2 || n > 16 || !sk[1] || I32(sk[1], 0x34) < 0 || tick - I32(sk[1], 0x34) > HM_ULTI_TICKS || !cd || ((int (*)(void *))B(0xab3d04))(cd) != 2) return;
    int hp = I32(ach, 0x3c4), mx = I32(ach, 0x3c8), v = A->v[0] + (LEVEL - 1) * (A->v[0] / 10);
    if (hp <= 0 || mx <= 0) return;
    I32(ach, 0x3c4) = hp + v < mx ? hp + v : mx; A->st[2]++;
    static int nlog; if (nlog++ < 12) LOG("[starfx] Heavy Metal: player %d's mech hit player %d at tick %d (super at %d), hp %d -> %d of %d\n", ai, vi, tick, I32(sk[1], 0x34), hp, I32(ach, 0x3c4), mx);
}
static void *g_st_slow, *g_st_dc; static int g_st_done;
static void rows(void) {   /* the cards' StatusEffect columns (cards.csv), looked up once */
    if (g_st_done) return;
    g_st_done = 1;
    g_st_slow = status_row("FurySlowdown"); g_st_dc = status_row("GhostDeadCenterReward");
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
    g_tick = tick; long nd = d;
    if (ach && ai >= 0 && ai < NBE_MAXP && ai != vi && vch) {   /* the attacker's card: damage dealt */
        SFx *A = &g_s[ai]; int hp = I32(vch, 0x3c4), mx = I32(vch, 0x3c8);
        if (A->kind == K_PREY && mx > 0 && hp * 100 <= A->v[1] * mx) { nd = nd * (100 + A->v[0]) / 100; A->st[1]++; }
        if (A->kind == K_STEAL_DMG && tick < A->buff_until) { nd = nd * (100 + A->buff_pct) / 100; A->st[1]++; }
        if (A->kind == K_HEAL_ULTI && vi >= 0) heal_ulti(A, ach, ai, vi, tick);
    }
    if (ach && g_hypo > 0 && superfix_freeze_pm && (ai < 0 || g_s[ai].kind != K_FREEZE_DMG) && ai != vi) {   /* Hypothermia: a frozen attacker */
        int pm = superfix_freeze_pm(ach); if (pm > 1000) pm = 1000;
        if (pm > 0) { nd = nd * (100000 - (long)HYPO_PCT * pm) / 100000;   /* the carrier's st[0]: hits reduced, st[3]: the last meter */
            for (int k = 0; k < NBE_MAXP; k++) if (g_s[k].kind == K_FREEZE_DMG) { g_s[k].st[0]++; g_s[k].st[3] = pm; break; } }
    }
    if (vch && vi >= 0 && vi < NBE_MAXP && ai != vi) {   /* the victim's card: damage taken */
        SFx *V = &g_s[vi]; int hp = I32(vch, 0x3c4), mx = I32(vch, 0x3c8), red = 0;
        if (V->kind == K_REDUCE_ALL) red = V->v[0];
        else if (V->kind == K_LOWHP_SHIELD && mx > 0 && hp * 100 < V->v[0] * mx) red = V->v[1];
        else if (V->kind == K_FULLHP_REDUCE && hp >= mx) red = V->v[0];
        else if (V->kind == K_ULTI_SHIELD && env_guided && env_guided(vch)) red = V->v[0];
        else if (V->kind == K_BUSH_SHIELD && tick - V->bush_tick <= V->v[1]) red = V->v[0];
        else if (V->kind == K_HEAT_SHIELD && I32(vch, 0xc0c) > 0 && (long)I32(vch, 0xbf8) * 100 > (long)V->v[0] * I32(vch, 0xc0c)) red = V->v[1];
        else if (V->kind == K_DOWN_SHIELD && tick < V->until) red = V->v[0];
        else if (V->kind == K_FOCUS_SHIELD && I32(vch, 0xc0c) > 0 && I32(vch, 0xbf8) >= I32(vch, 0xc0c)) red = V->v[0];
        else if (V->kind == K_WALL_SHIELD && near_wall(vch)) red = V->v[0];
        else if (V->kind == K_SAMURAI_SHIELD) {
            if (tick - V->last_hit >= V->v[0] * TPS) { red = SAMURAI_SHIELD_PCT;
                static int nlog; if (nlog++ < 12) LOG("[starfx] Nigiri Nemesis: player %d, %d ticks untouched: hit %d -> %d\n", vi, tick - V->last_hit, d, d * (100 - red) / 100); }
            V->last_hit = tick;
        }
        else if (V->kind == K_ULTI_DEFENSE && ulti_on(vch)) red = V->v[1];
        else if (V->kind == K_HR_SHIELD && bar_full(vch)) red = V->v[0];
        else if (V->kind == K_BEE_SHIELD && V->charged) red = V->v[0];
        else if (V->kind == K_ELECTRO_SHIELD && tick < V->until) red = V->v[0];
        else if (V->kind == K_SPLIT_REDUCE && superfix_split_partner && superfix_split_partner(vch)) red = V->v[0];
        if (red > 0) { nd = nd * (100 - (red > 100 ? 100 : red)) / 100; V->st[0]++; }
        if (V->kind == K_SOLES && tick >= V->until && mx > 0) {   /* Divine Soles: V2 % of max hp [?], at most V3 % of the hit */
            long cut = (long)mx * V->v[1] / 100, cap = nd * V->v[2] / 100; if (cut > cap) cut = cap;
            if (cut > 0) { nd -= cut; V->st[0]++; V->until = tick + V->v[0]; }
        }
        if (V->kind == K_DASH_SHIELD && V->v[1] > 0 && tick < V->sh_until) {   /* Renegade: the decaying shield takes it first */
            long left = (long)V->v[0] * (V->sh_until - tick) / V->v[1] - V->sh_used, take = left < nd ? left : nd;
            if (take > 0) { nd -= take; V->sh_used += (int)take; V->st[0]++;
                static int nlog; if (nlog++ < 12) LOG("[starfx] Renegade: player %d's shield took %ld (left %ld) at tick %d\n", vi, take, left - take, tick); }
        }
    }
    return (int)nd;
}

/* env.c my_root, with the star power modifiers: the damage d of a hit of player ai's brawler ach through src (Improvise) */
int starfx_shot_damage(uint8_t *ach, int ai, uint8_t *src, int d) {
    if (!g_on || !ach || !src || d <= 0 || ai < 0 || ai >= NBE_MAXP || g_s[ai].kind != K_LAST_SHOT) return d;
    if (VTOF(src) != SVT_PROJ || PTR(src, 0xe0) != ach || I32(src, 0x418) != 1 || (env_char_owner && env_char_owner(ach) != ai)) return d;
    uint8_t **sk = PTR(ach, 0x458); int n = I32(ach, 0x464); uint8_t *sk0 = sk && n >= 1 && n <= 16 ? sk[0] : NULL;
    if (!sk0 || I32(sk0, 0x18) >= 1000) return d;   /* one bar or more left: not her last round */
    SFx *S = &g_s[ai]; S->st[1]++;
    static int nlog; if (nlog++ < 12) LOG("[starfx] Improvise: player %d's last-round shot, ammo %d: %d -> %d\n", ai, I32(sk0, 0x18), d, d * (100 + S->v[1]) / 100);
    return d * (100 + S->v[1]) / 100;
}
/* env.c mech_pop: player i's mech broke at tick (Force Field) */
void starfx_mech_pop(int i, int tick) {
    if (!g_on || i < 0 || i >= NBE_MAXP || g_s[i].kind != K_DOWN_SHIELD) return;
    g_s[i].until = tick + g_s[i].v[1]; g_s[i].st[2]++;
    LOG("[starfx] Force Field: player %d shielded %d %% until tick %d\n", i, g_s[i].v[0], g_s[i].until);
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
    int r = 0;
    if (S->kind == K_BERSERK && I32(ch, 0x3c8) > 0 && I32(ch, 0x3c4) * 100 < S->v[0] * I32(ch, 0x3c8)) { S->st[2]++; r += 100; }
    if (S->kind == K_RELOAD_SUPER && g_tick < S->until) { S->st[2]++; r += 100; }   /* Rolling Reload: double, as berserker */
    if (g_tick < S->rd_until) r -= S->rd_pct;   /* Love Is Blind on this brawler: T x 100 / (100 - pct) */
    return r;
}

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
void starfx_hit(uint8_t *ach, int ai, uint8_t *vch, int vi, uint8_t *src, int removed) {
    if (!g_on || !ach || removed <= 0 || ai < 0 || ai >= NBE_MAXP || vi < 0 || vi == ai) return;
    SFx *A = &g_s[ai];
    if (A->kind == K_RELOAD_DEBUFF || A->kind == K_STORM_SLOW) {   /* sp6: the brawler of an enemy player (not a pet) */
        if (!vch || vi >= NBE_MAXP || I32(vch, 0x84) == I32(ach, 0x84) || !env_brawler || env_brawler(vi) != vch) return;
        if (A->kind == K_RELOAD_DEBUFF) { g_s[vi].rd_until = g_tick + A->v[1]; g_s[vi].rd_pct = A->v[0]; A->st[2]++; return; }
        if (superfix_storm_area && superfix_storm_area(src)) {
            rows(); if (!g_st_slow) return;
            ((void (*)(void *, void *, int, int, void *, void *, int, int, int, int, int))B(0xb35dd0))(vch, g_st_slow, I32(ach, 0x80),
                I32(ach, 0x84), ach, ach, 2, 0, -1, -1, 0);   /* the area enemy status's arguments (env.c's OnChargeHitStatusEffect) */
            A->st[2]++;
            static int nlog; if (nlog++ < 12) LOG("[starfx] Thunderstruck: player %d's storm slows player %d\n", ai, vi);
        }
        return;
    }
    if (A->kind == K_SLOW_HIT && A->srow && vch && src && VTOF(src) == SVT_PROJ && I32(src, 0x418) == 1 && PTR(src, 0xe0) == ach
        && I32(vch, 0x84) != I32(ach, 0x84)) {   /* Freezing Snow: his snowball's slow on the enemy it hit */
        st_put(vch, A->srow, ai, ach, 0); A->st[2]++;
        static int nlog; if (nlog++ < 12) LOG("[starfx] Freezing Snow: player %d slows player %d\n", ai, vi);
        return;
    }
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
/* env.c native_charge_start: player i's brawler ch started its super's dash -> the hp healed (Gaso-Heal) */
int starfx_charge(int i, uint8_t *ch) {
    if (!g_on || i < 0 || i >= NBE_MAXP || !ch || g_s[i].kind != K_HEAL_CHARGE) return 0;
    SFx *S = &g_s[i]; int hp = I32(ch, 0x3c4), mx = I32(ch, 0x3c8);
    if (hp <= 0 || mx <= 0) return 0;
    long v = (long)mx * S->v[0] / 100; int nh = hp + v < mx ? hp + (int)v : mx; I32(ch, 0x3c4) = nh; S->st[2]++;
    static int nlog; if (nlog++ < 12) LOG("[starfx] Gaso-Heal: player %d hp %d -> %d of %d\n", i, hp, nh, mx);
    return nh - hp;
}
/* in place of the bl 0xba98b0 at 0xb5ae10 (libg's dead-centre melee hit; x0 = the attacker + 0x48, w1 = 133) */
static void *dc_status(uint8_t *tl, int type) {
    uint8_t *ch = tl - 0x48; int i = I32(ch, 0x80);
    if (g_on && i >= 0 && i < NBE_MAXP && g_s[i].kind == K_DC_REWARD) {
        rows(); g_s[i].st[2]++;
        static int nlog; if (nlog++ < 12) LOG("[starfx] Spooky Speedster: player %d's dead-centre hit -> status %p\n", i, g_st_dc);
        if (g_st_dc) return g_st_dc;
    }
    return ((void *(*)(void *, int))B(0xba98b0))(tl, type);
}

/* env.c rec_move: the move speed (units/s) for player i's brawler from base (the speed it would move with), 0 = unchanged */
int starfx_speed(int i, uint8_t *ch, int base) {
    if (!g_on || i < 0 || i >= NBE_MAXP || !ch || base <= 0) return 0;
    SFx *S = &g_s[i];
    if (S->kind == K_SPEED_LOWHP && I32(ch, 0x3c8) > 0 && I32(ch, 0x3c4) * 100 < SPEED_LOWHP_BELOW_PCT * I32(ch, 0x3c8)) {
        S->st[2]++; return base * (100 + SPEED_LOWHP_PCT) / 100;
    }
    if (S->kind == K_WALL_SPEED && env_wall_near && env_wall_near(I32(ch, 0x38), I32(ch, 0x3c))) { S->st[2]++; return base * (100 + WALL_SPEED_PCT) / 100; }
    if (S->kind == K_ENEMY_SPEED && S->near) { S->st[2]++; return base * (100 + VIGIL_PCT) / 100; }
    if (S->kind == K_SPEED_INVIS && env_invis && env_invis(i)) { S->st[2]++; return base * (100 + SPEED_INVIS_PCT) / 100; }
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
    if (S->kind == K_BUSH_SHIELD && env_ground) {
        void *sim = ((void *(*)(void *))B(0xb6a378))(ch);
        if (sim && env_ground(sim, I32(ch, 0x38), I32(ch, 0x3c)) == 1) S->bush_tick = tick;
    }
    if (S->kind == K_SPEED_LOWHP) {
        int low = I32(ch, 0x3c8) > 0 && I32(ch, 0x3c4) * 100 < SPEED_LOWHP_BELOW_PCT * I32(ch, 0x3c8);
        if (low != S->low) { S->low = low; resend = 1; }
    }
    if (S->kind == K_WALL_SPEED) {   /* Kick, Push: by a wall or not, a change re-sends the move */
        int w = env_wall_near && env_wall_near(I32(ch, 0x38), I32(ch, 0x3c));
        if (w != S->low) { S->low = w; resend = 1; }
    }
    if (S->kind == K_ENEMY_SPEED && env_bf_chars) {   /* Vigilance: an enemy brawler within VIGIL_R */
        uint8_t *cs[NBE_MAXP]; int tm[NBE_MAXP], near = 0;
        int np = env_bf_chars(((void *(*)(void *))B(0xb6a378))(ch), cs, tm, NBE_MAXP);
        for (int j = 0; j < np && !near; j++) if (j != i && cs[j] && tm[j] != tm[i]) {
            long dx = I32(cs[j], 0x38) - I32(ch, 0x38), dy = I32(cs[j], 0x3c) - I32(ch, 0x3c);
            near = dx * dx + dy * dy <= (long)VIGIL_R * VIGIL_R;
        }
        if (near != S->near) { S->near = near; resend = 1; }
    }
    if (S->kind == K_FOCUS_SHIELD) {   /* Hard Candy: her Focus bar (for the log) */
        static int nlog; if (tick % 20 == 0 && nlog++ < 30) LOG("[starfx] Mandy player %d: bar type %d value %d of %d at tick %d\n", i, I32(ch, 0xc08), I32(ch, 0xbf8), I32(ch, 0xc0c), tick);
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
    void hook_bl(Module *m, uint64_t off, void *fn);
    { uint32_t *pc = (uint32_t *)B(0xb5ae10);   /* bl 0xba98b0 (Spooky Speedster, above) */
      if ((*pc & 0xfc000000) == 0x94000000 && (uint8_t *)pc + (((int32_t)(*pc << 6)) >> 4) == B(0xba98b0)) hook_bl(g_libg, 0xb5ae10, (void *)dc_status);
      else LOG("[starfx] 0xb5ae10: unexpected bytes, Spooky Speedster is off\n"); }
    const char *e = getenv("NB_STAR_FX"); g_on = !e || atoi(e) != 0;
    LOG("[starfx] star power effects: host effects %s\n", g_on ? "on" : "off");
}
