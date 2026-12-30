# Trunk (codename Domain): main attack and super

Build window: the sim's table has Trunk's super charge 70 and ant speed boost 25 %, both changed on 16 Sep 2026 (official
release notes of 1 Sep 2026, "Maintenance - September 16th"), so these are post-build changes, as expected for 68.278.1.

## 1. Identity
- Live name Trunk; codename Domain; class Tank; rarity Epic [confirmed: sportskeeda "latest Epic rarity Brawler" + table cards.csv Domain_unlock "epic"]. Released 21 Aug 2025.
- HP: live 5200 lvl 1 (noff stored copy 2026-10-18) / 10400 lvl 11; sim 5200. Match [confirmed: noff + table]. Sportskeeda's "10000 HP" at max is the 2025 launch value (5000 lvl 1), no patch line found for the raise.
- Move speed: live "Fast" (noff, no number); sim 770 u/s = 2.57 tiles/s (the "fast" tier). [unconfirmed: tried noff, mobilematters, sportskeeda (no number)] [v68 table: table only, characters Domain Speed = 770 (2.57 tiles/s)]
- Playstyle: close-range bruiser; a delayed spin around himself hits harder on its outer ring and drops ant patches that make him faster and stronger while he stands on them; the Super is a long charge that lays an ant trail.

## 2. Main attack: Ant Attack! (spin)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage, outer ring | 1400 / 2800 | 1400 (DomainDamageArea Damage) | yes | [confirmed] noff "Edge Damage 1400" + table |
| damage, inner circle | 980 (70 %) / 1960 | InnerRadiusDamagePercent 75 = 1050 / 2100 | no | [community] noff "Center Damage 980" [v68 table: different, area_effects_logic DomainDamageArea InnerRadiusDamagePercent = 75 (1050 lvl 1 / 2100 lvl 11); noff stored copy "Center Damage 980"; Damage 1400 x 70 %. Possibly a later balance change.] |
| area radius (outer) | "short" | 1000 u = 3.33 tiles (CastingRange 10 = 3.33 tiles) | ? | [unconfirmed: tried noff, sportskeeda, mobilematters (no number)] [v68 table: table only, area_effects_logic DomainDamageArea Radius = 1000 (3.33 tiles)] |
| inner radius | not given | 800 u = 2.67 tiles | ? | [unconfirmed: tried noff, mobilematters] [v68 table: table only, area_effects_logic DomainDamageArea InnerRadius = 800 (2.67 tiles)] |
| windup before the hit | "after a short delay" | CastingTime 350 ms (red warning area 350 ms), damage area lives 300 ms | ? | [community] mobilematters text; ms from table only [v68 table: table only, skills DomainWeapon CastingTime = 350] |
| reload | "Normal" | 1500 ms | ? | [unconfirmed: tried noff (qualitative only)] [v68 table: table only, skills DomainWeapon RechargeTime = 1500] |
| ammo | not given | 3 | ? | [unconfirmed: tried noff, mobilematters] [v68 table: table only, skills DomainWeapon MaxCharge = 3] |
| ant patch (from each spin) | radius / duration not given | DomainOwnedArea r 500 u = 1.67 tiles, 20 s (ChainAreaEffect of the spin) | ? | [unconfirmed: tried noff, sportskeeda ("old piles disappear over time")] [v68 table: table only, area_effects_logic DomainOwnedArea Radius = 500 (1.67 tiles)] |
| ant buff, move speed | 25 % until 16 Sep 2026, 30 % after | DomainOnAreaBuff SpeedBoostPercent 25 | yes for the build | [confirmed] official 1 Sep 2026 notes "25% -> 30%" + table (noff's "20 %" is stale) |
| ant buff, damage | +30 % | DamageBoostPercent 30 | yes | [confirmed] noff + table |
| hits to charge super | not given | UltiChargeMul 70 (75 from 16 Sep 2026) | build yes | [confirmed] official 1 Sep 2026 "70 -> 75" + table |

How it works
- A circle around Trunk (the area follows him, AreaEffectFollowType follow), not a projectile: it hits every enemy in 3.33 tiles once, after a 350 ms windup shown as a red circle. [community] noff + mobilematters (spin after a short delay); numbers from the table. Sim: libg's own area code runs it (AreaEffectObject + warning area). [v68 table: table only, area_effects_logic DomainDamageArea Radius = 1000 (3.33 tiles)]
- Damage grows toward the edge: the outer ring takes full damage, the inside less (live 70 %, table 75 %). [confirmed] noff + sportskeeda + mobilematters ("more damage to enemies on the edge") + table InnerRadius columns. Sim: has it (libg reads InnerRadius / InnerRadiusDamagePercent), value 75 % vs 70 %.
- Each spin drops an ant patch where he stands (20 s). [confirmed] noff + sportskeeda + table ChainAreaEffect. Sim: libg chain area [unconfirmed: not measured]. [v68 table: table only, area_effects_logic DomainOwnedArea TimeMs = 20000 (20 s)]
- While Trunk stands in his own ants (re-applied every 2 ticks) he gets +25 % speed and +30 % damage; the buff is his alone (StatusEffectSelf). [confirmed] noff/mobilematters ("gives Trunk") + table. Sim: has it (superfix_status.c type-36 areas give Self to the owner; speed via superfix_status_speed, damage via superfix_status_mods).
- Can move while attacking (CanMoveAtSameTime); not blocked by walls (area, not a shot). [unconfirmed: tried noff, mobilematters]. Sim: table + libg.

## 3. Super: Driven by Revenge (And Ants)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| charge distance | "Long" | CastingRange 21 = 7 tiles, AlwaysCastAtMaxRange | ? | [unconfirmed: tried noff, mobilematters (no number)] [v68 table: table only, skills DomainUlti CastingRange = 21 (7 tiles)] |
| charge speed | not given | ChargeSpeed 2400 u/s = 8 tiles/s | ? | [unconfirmed: tried noff, mobilematters] [v68 table: table only, skills DomainUlti ChargeSpeed = 2400 (8 tiles/s)] |
| damage | 150 "Continuous Damage" / 300 | Damage 150 | value yes | [confirmed] noff + table |
| wall bounces | "can bounce off walls" (count not given) | CustomValue 3 (likely the bounce count) | ? | [community] noff + mobilematters + sportskeeda (no count) [v68 table: table only, skills DomainUlti CustomValue = 3] |
| ant trail | ants along the path | DomainOwnedArea as a trail (r 500, 20 s each) | yes | [confirmed] noff + sportskeeda + table AreaEffectFollowType trail |
| shield at start | not given | ActivationSelfStatusEffects BarrelbotShield: 50 % for 18 ticks (0.9 s) | ? | [unconfirmed: tried noff, mobilematters] [v68 table: table only, status_effects_logic BarrelbotShield ShieldPercent = 50] |
| hypercharge Retread | ants on hit enemies deal damage over time | DomainOverchargedUlti: OnChargeHitStatusEffect 150 per tick, 20 ticks | ? | [community] noff (no number); [unconfirmed] the per-tick number [v68 table: table only, status_effects_logic DomainOverchargedUltiDamage Damage = 150] |
| hypercharge stats | noff: +15 % damage, +25 % speed, +10 % shield | OverchargeDamage 5, Speed 20, Shield 5 | no | [community] noff (likely pre-28/10/25 all-hypercharge change) [v68 table: different, characters Domain OverchargeDamagePercent = 5; Shield table 5 vs 10, speed 20 vs 25. noff likely predates the 28/10/25 hypercharge change, older than v68.] |

How it works
- A long straight charge (always the full 7 tiles) that damages enemies it touches and lays ants behind him. [confirmed] noff + mobilematters + table. Sim: env.c native charge (type 27) + env charge contact: the skill's Damage once per enemy passed within 250 u (RE-IMPLEMENTED, notes/history/issue5.md); live "continuous damage" wording suggests repeated ticks [unconfirmed: tried noff, mobilematters].
- Bounces off walls instead of stopping. [community] three guides, no count. Sim: unknown (no bounce code in env.c; libg's per-tick charge mover runs type 27, not measured).
- Ant trail: a 20 s ant patch every ~1.67 tiles along the path, which feeds his ant buff. [confirmed] guides + table. Sim: has it (env.c trail +0x550, "Trunk's ants"; super_audit saw DomainOwnedArea r500 x3).
- Hypercharged: the charge puts a damage-over-time ant status on each enemy hit. [community] noff. Sim: has it (env.c OnChargeHitStatusEffect, task notes: hyper total 7258 = 20 ticks x 315 + contact; "real-game number not verified"). [v68 table: not in tables; 7258 is a sim measurement; 315 per tick = 300 lvl 11 x 1.05 hypercharge damage, consistent with table.]
- Short 50 % shield at the start (Darryl's roll shield row). [unconfirmed: table only, no live text]. Sim: superfix_status adds ActivationSelfStatusEffects [unconfirmed: not measured for Trunk]. [v68 table: table only, status_effects_logic BarrelbotShield ShieldPercent = 50]

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status + evidence | same as another rule? |
|---|---|---|---|---|---|
| outer-ring spin | full damage only 2.67-3.33 tiles out | area around self | spin when the target is 2.5-3.3 tiles away, not on top of him | has (75 % inside vs live 70 %): table InnerRadius | own rule (point_blank wants the opposite: closest) |
| ant buff ground | +25 % speed, +30 % damage on own ants | passive (area) | fight on or next to own ant patches; retreat across them | has: superfix_status.c type-36 Self | own rule |
| ant-trail charge | 7-tile charge, contact damage, ant trail, wall bounce | dash | engage a target 4-7 tiles away; or charge through a lane to pave ants before a fight | has (contact once, bounce unknown): env.c charge | super_engage (generic engage) for the engage part |
| ant DoT (hyper) | ants stick to hit enemies, DoT | dash + status | hypercharge and enemy within 7 tiles | has: env.c OnChargeHitStatusEffect | own rule |
| start shield | 50 % for 0.9 s | self status | (automatic) | unknown: not measured | own rule (no planner use) |

Rule sketches
- trunk_ring_spin: enemy at 2.4-3.3 tiles and ammo >= 1 -> attack ("trunk: outer ring full damage").
- trunk_ant_ground: own ant patch within 2 tiles and enemy within 5 tiles -> move onto the patch, then fight ("trunk: ant buff +30 % dmg").
- trunk_pave: super ready, no enemy within 7 tiles, a fight lane known -> charge along it ("trunk: lay ants").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| ant speed boost | 25 % | 30 % (16 Sep 2026) | official notes 1 Sep 2026 | med | patch after 68.278.1 |
| super charge rate | 70 | 75 (16 Sep 2026) | official notes 1 Sep 2026 | low | patch after 68.278.1 |
| inner-circle damage | 75 % (1050) | 70 % (980) | noff (stored copy 2026-10-18) | low | unknown (no patch line found) |
| super contact damage | once per enemy passed | "continuous damage" | noff wording | med | superfix guess (env charge contact) |
| star powers (damage cut, reveal) | off | live | desc_audit Domain_unique_1/2 | low (build choice) | host: domain_additional_status not implemented |

## 6. Planner note
super_role: engage_dash (primary: a 7-tile charge with contact damage) and zone (the ant trail is ground he fights better on). Why: the charge closes distance for a close-range tank and lays his buff ground.

## 7. Gaps
- Wall bounce in the sim (count, CustomValue 3) and whether live damage repeats while touching: measure a charge into a wall and through an enemy.
- Area radius, windup, reload, ant radius/duration: no live number in any source tried; table only.
- Whether the spin itself drops its ant patch in the sim (ChainAreaEffect) and how many patches can live at once.
- HP raise 5000 -> 5200 and inner 75 % vs 70 %: no patch note found.

## 8. Sources
1. https://www.noff.gg/brawl-stars/app/brawler/trunk - noff (stored copy 2026-10-18): HP 5200, edge 1400 / centre 980, super 150, ant buff 20 %/30 %, hyper text, star powers, gadgets.
2. https://widgets.sportskeeda.com/mobile-games/trunk-brawl-stars-main-attack-super - sportskeeda (2025): Epic tank, 10000 HP at max, edge bonus, wall bounce.
3. https://mobilematters.gg/guides/brawl-stars/trunk-best-build - mobilematters (21 Aug 2025): delay, edge damage, ants buff, bounce.
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official (1 Sep 2026): ants 25 -> 30 %, charge 70 -> 75 (16 Sep).
5. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-october-2025 - official (Oct/Nov 2025): damage +7 %, cripple fix.
6. https://seemeta.com/en/brawl-stars/balance-changes - seemeta: same 16 Sep 2026 lines.
7. Fandom Trunk page: not found by search (no fetch).
8. Local: /home/user/bsrl-game/assets/csv_logic (skills, area_effects_logic, status_effects_logic, characters); bsrl-sim engine/native/loader/env.c (charge, trail), superfix_status.c (type-36 areas), notes/history/issue5.md, notes/desc_audit.md; /mnt/project-files/.task-notes (Trunk hyper DoT).

SUMMARY | Trunk | Domain | values confirmed=8 unconfirmed=14 | behaviours confirmed=0 single-source=0 no-source=0 | custom rules=5 (sim has=4 wrong=0 missing=0 unknown=1) | mismatches high=0 med=2 low=3 | top: ant speed buff 25 % in sim vs 30 % live since 16 Sep 2026
