# Crow (codename Crow): main attack and super

Build window: the table has every 2026 Crow change up to 8 Jul 2026 (380 damage, 1600 reload, 3 s poison, 50 % heal cut,
projectile speed 3261, HP 2800) but not the 4 Aug 2026 maintenance nerf (380 -> 320), as with Max's 4 Aug change in batch 1.

## 1. Identity
- Live name Crow; codename Crow; class Assassin; rarity Legendary. [wiki-only] fandom (stored copy).
- HP: live 2800 lvl 1 (from 3000, June 2026 notes) / 5600 lvl 11; sim 2800. Match [confirmed: official + seemeta + table].
- Move speed: live 820 (fandom, raised from 750 on 21/03/18); sim 820 u/s = 2.73 tiles/s. Match [confirmed: fandom + table].
- Playstyle: long-range poke assassin; three daggers that poison and cut healing; the Super is a leap that throws a ring of daggers at take-off and at landing, used to dive a low target or to escape.

## 2. Main attack: Switchblade
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per dagger | 320 / 640 (since 4 Aug 2026; 380 from 8 Jul) | 380 | no | [confirmed] official June 2026 notes (Aug 4 section) + playnews + seemeta |
| daggers per shot | 3 in a slight spread | NumBulletsInOneAttack 3, Spread 45 | yes | [confirmed] fandom + table |
| range | 8.67 tiles | CastingRange 26 = 8.67 tiles | yes | [confirmed] fandom + table |
| reload | 1600 ms (from 1400, June 2026) | 1600 | yes | [confirmed] official + table |
| ammo | not given | 3 | ? | [unconfirmed: tried fandom, official] [v68 table: table only, skills CrowWeapon MaxCharge = 3] |
| projectile speed | 3261 (from 3600, 30 Mar 2026) | 3261 | yes | [confirmed] official + table |
| projectile width | not given | Radius 50 | ? | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic CrowProjectile Radius = 50] |
| poison duration | 3 s (from 4 s, June 2026) | CrowPoison DurationTicks 60 = 3 s | yes | [confirmed] official + table |
| poison per tick | not given now (75 in a 2022 copy) | 80 / 160, every 1 s (TriggerRate 20) | ? | [unconfirmed: tried fandom (stale), official] [v68 table: table only, status_effects_logic CrowPoison Damage = 80 (160 at lvl 11)] |
| healing reduction | 50 % (from 60 %, 28 Apr 2026) | SuppressHealing 50, 80 ticks (4 s) | yes | [confirmed] official + seemeta + table; the 4 s length table only |
| hits to charge super | not given (8 daggers in 2018) | UltiChargeMul 82; poison ticks charge 30 % (UltiChargePercent) | ? | [wiki-only] fandom (stale) [v68 table: table only, characters Crow UltiChargeMul = 82] |

How it works
- Three straight daggers in a narrow fan, no pierce, stopped by the first enemy and by walls. [wiki-only] fandom (spread); pierce/walls [unconfirmed: tried fandom]. Sim: libg's attack code. [v68 table: confirmed, skills CrowWeapon NumBulletsInOneAttack = 3]
- Each hit poisons for 3 s, one tick per second; poison does not stack, a new hit refreshes it. [confirmed] official (3 s) + fandom (one stack) + table Refreshable. Sim: has it (poison ticks seen in notes/issue47.md and history/issue6-leftovers.md).
- Each hit also cuts the target's healing by 50 % and stops its passive regeneration. [confirmed] official (50 %) + fandom (no auto-heal) + table SuppressHealing. Sim: has it (libg reads the projectile's SuppressHealing columns [unconfirmed: not measured]). [v68 table: confirmed, projectiles_logic CrowProjectile SuppressHealing = 50]
- Poison damage also charges his super (30 % of a hit). [unconfirmed: table UltiChargePercent only]. Sim: superfix_status ticks through the damage root. [v68 table: table only, status_effects_logic CrowPoison UltiChargePercent = 30]
- Can move while attacking. [unconfirmed: tried fandom]. Sim: table flag.

## 3. Super: Swoop
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| leap range | not given | CastingRange 26 = 8.67 tiles | ? | [unconfirmed: tried fandom, official] [v68 table: table only, skills CrowUlti CastingRange = 26 (8.67 tiles)] |
| leap speed | not given | ChargeSpeed 3000 u/s = 10 tiles/s | ? | [unconfirmed: tried fandom] [v68 table: table only, skills CrowUlti ChargeSpeed = 3000 (10 tiles/s)] |
| daggers at take-off / landing | 14 + 14 | CrowUltiKnifes CustomValue 14, spawned at take-off and landing | yes | [confirmed] fandom + table + env.c |
| damage per super dagger | 300 in a 2022 copy (= main then) | 320 / 640 | ? | [wiki-only] fandom (stale) [v68 table: different, skills CrowUlti Damage = 320 (640 at lvl 11); live from a stale 2022 fandom copy, older than v68] |
| ring radius | not given | area Radius 300, dagger distance 22 | ? | [unconfirmed: tried fandom] [v68 table: table only, area_effects_logic CrowUltiKnifes Radius = 300] |
| poison on super daggers | yes, same as main | no SuppressHealing column on CrowUltiProjectile | ? | [wiki-only] fandom |
| hypercharge | daggers return (returning damage -40 %, June 2026) | CrowOverchargedProjectile / OverchargedUltiKnifes rows | ? | [confirmed] official (the -40 % line) ; sim effect unknown |
| hypercharge stats | not found | Overcharge Speed 20, Damage 5, Shield 5 | ? | [unconfirmed: tried fandom, official] [v68 table: table only, characters Crow OverchargeSpeedPercent = 20] |

How it works
- A leap (charge type 2) over walls to a point up to 8.67 tiles away; it hits nobody by contact. [wiki-only] fandom (leap); range table only. Sim: env.c native charge type 2, ChargePushback 0. [v68 table: table only, skills CrowUlti CastingRange = 26 (8.67 tiles)]
- A ring of 14 daggers flies outward at take-off and again at landing, each a normal hit. [confirmed] fandom + table. Sim: has it (env.c charge_area "Crow: knives at take-off (and at landing)", notes/history/issue5.md; charge_check uses Crow's super).
- The super daggers poison like the main attack. [wiki-only] fandom. Sim: unknown (not measured; the ulti projectile row has no heal-cut columns).
- Immune to damage while in the air, except damage over time. [wiki-only] fandom. Sim: unknown (no immunity code found for type 2).
- Hypercharged daggers come back toward him and hit again at reduced damage. [community] official one-line + table rows. Sim: unknown.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status + evidence | same as another rule? |
|---|---|---|---|---|---|
| poison + heal cut | 3 s poison, 50 % heal cut for 4 s, no regen | aimed shot (stacking refresh) | keep every visible enemy poisoned from 7-8.67 tiles; prioritise healers' targets and regenerating enemies | has: libg + superfix poison | own rule |
| dagger ring leap | 14 + 14 daggers at take-off and landing | dash (leap) | dive: target hp < 35 % within 8 tiles; escape: hp < 35 % and enemy within 4 tiles, leap away over a wall | has: env.c charge_area | dash_escape for the escape use; own rule for the dive |
| air immunity | no direct damage during the leap | dash | leap to dodge a big incoming hit (a super) | unknown: not measured | own rule |
| Carrion Crow | +30 % damage to targets at <= 50 % hp | passive (star power) | focus targets under 50 % | has wrong: host +50 % at <= 30 % (starfx.c) | own rule (build choice) |
| Extra Toxic | poisoned enemies deal 15 % less | passive (star power) | (build choice) | missing: card off (desc_audit Crow_unique) | own rule |

Rule sketches
- crow_poison_all: enemy within 8.67 tiles and not poisoned (or poison ends within 1 s) -> attack it ("crow: keep poison up").
- crow_dive_finish: super ready, target hp < 35 %, target within 8 tiles -> super onto the target, then attack ("crow: leap finisher").
- crow_dodge_leap: super ready, an enemy super incoming or hp < 35 % with enemy within 4 tiles -> super away over a wall ("crow: air immunity escape").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| main dagger damage | 380 | 320 (4 Aug 2026) | official June 2026 notes, playnews, seemeta | med | patch after 68.278.1 |
| Carrion Crow values | +50 % at <= 30 % hp | +30 % (from 40 %, 28 Apr 2026) at <= 50 % hp | seemeta + fandom (threshold) + card text order | med | host bug (the two Values read the wrong way round; or data order, check the in-game card) |
| Slowing Toxin gadget damage | 800 | 600 (4 Aug 2026) | official + playnews | low | patch after 68.278.1 |
| Extra Toxic star power | off | live | desc_audit Crow_unique | low (build choice) | host: cripple not implemented |

## 6. Planner note
super_role: finisher (dive a low target with two dagger rings) and escape_dash (leap away, immune in the air). Why: the super is a leap whose damage comes from the rings at both ends.

## 7. Gaps
- Live poison per tick (80 in the table; no 2025-2026 number found) and super dagger damage (320 in the table).
- Air immunity, poison on super daggers and the hypercharged return in the sim: measure.
- Live leap range, ring radius, hypercharge stats: no number in any source tried.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Crow - fandom (stored copy, history to 02/03/22): 3 daggers, 8.67 tiles, speed 820, poison rules, 14 + 14 daggers, air immunity, star powers.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official (stored 2026-11-11): 4 Aug 380 -> 320 and gadget 800 -> 600; 8 Jul 420 -> 380; June HP 3000 -> 2800, reload 1400 -> 1600, poison 4 -> 3 s, hyper return -30 -> -40 %.
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 - official (31 Mar 2026): projectile speed 3600 -> 3261, Insta Poison 15 -> 20 s.
4. https://seemeta.com/en/brawl-stars/balance-changes - seemeta: all of the above plus 28 Apr 2026 heal cut 60 -> 50 %, Carrion Crow 40 -> 30 %.
5. https://www.playnews.gg/en/guides/brawl-stars-august-4-2026-balance-changes-who-to-play-in-ranked-after-the-crow-and-starr-nova-nerfs - playnews (10 Aug 2026): Crow 380 -> 320, gadget 800 -> 600.
6. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official (1 Sep 2026): Crow only in Brawl Arena.
7. Local: /home/user/bsrl-game/assets/csv_logic (skills, projectiles_logic, area_effects_logic CrowUltiKnifes, status_effects_logic CrowPoison / CrowCrippleSP, cards, characters), localization (Carrion Crow text); bsrl-sim engine/native/loader/env.c (charge_area), starfx.c (prey_on_the_weak); notes/history/issue5.md, notes/issue47.md, notes/desc_audit.md.

SUMMARY | Crow | Crow | values confirmed=11 unconfirmed=11 | behaviours confirmed=0 single-source=0 no-source=0 | custom rules=5 (sim has=2 wrong=1 missing=1 unknown=1) | mismatches high=0 med=2 low=2 | top: main dagger 380 in sim vs 320 live since 4 Aug 2026
