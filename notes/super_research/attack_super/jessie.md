# Jessie (codename Mechanic): main attack and super

Build window (batch 19): the 8 Jul 2026 Jessie projectile-speed buff (2870 -> 3050) is in the table; the 1 Sep 2026
turret damage buff (260 -> 300) is not. Consistent with 68.278.1 being from about late Jul / early Aug 2026.

## 1. Identity
- Live name Jessie; codename Mechanic; class Controller (since 28/02/23); rarity Super Rare [confirmed: fandom (stored copy) + table cards.csv Mechanic_unlock super_rare].
- HP: live 3300 lvl 1 / 6600 lvl 11 (seemeta; fandom 16/12/25 buff to 3300); sim 3300. Match [confirmed].
- Move speed: fandom 720 (normal), seemeta 750; sim 720. [confirmed] fandom + table (seemeta's 750 looks like a site scale: it lists 750 for every brawler checked).
- Playstyle: mid-to-long-range controller; a bouncing orb punishes grouped enemies, and the turret (Scrappy) holds a lane.

## 2. Main attack: Shock Rifle
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage (first hit) | 1060 / 2120 | 1060 | yes | [confirmed] seemeta + fandom + table |
| range | 9 tiles | 27 / 3 = 9 | yes | [confirmed] seemeta + table |
| reload | 1.8 s | 1800 ms | yes | [confirmed] seemeta + fandom + table |
| ammo | 3 | MaxCharge 3 | yes | [unconfirmed: tried fandom, seemeta; table only] [v68 table: table only, skills MechanicWeapon MaxCharge = 3] |
| projectiles per shot | 1 orb, up to 2 bounces (3 targets) | Projectile1 -> 2 -> 3 (ChainBullet) | yes | [confirmed] in-game text (texts.csv) + fandom + table |
| bounce damage | 25 % less per bounce | Projectile2/3 DamagePercentStart/End 75 | yes (per-bounce base unclear) | [confirmed] fandom + table |
| bounce reach | 6.67 tiles | ChainTravelDistance 20 (x100 u = 2000 u = 6.67 tiles) | yes | [confirmed] fandom + table |
| projectile speed | 3050 (8 Jul 2026, from 2870) | 3050; bounces 1522 | yes | [confirmed] official June 2026 notes + seemeta + table |
| width | not given | Radius 150 (1-tile wide) | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, projectiles_logic MechanicProjectile1 Radius = 150] |
| hits to charge super | not given | UltiChargeMul 63 | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, characters Mechanic UltiChargeMul = 63] |

How it works
- Straight shot; on hitting an enemy it bounces to the nearest enemy not yet hit, up to 3 enemies in total. [confirmed] texts.csv + fandom + table ChainsToEnemies 1. Sim: has it (spawnfix.c re-implements the compiled-out chain spawn; `toen` path picks the nearest other enemy within ChainTravelDistance x 100 units).
- Bounces find enemies behind walls and in bushes (and reveal them); bounces are slower (1522 u/s). [wiki-only] fandom; speed [confirmed] table. Sim: nearest_enemy has no line-of-sight test in the chain code, so likely the same; bush reveal unknown.
- Each bounce deals 25 % less. [confirmed] fandom + table. Sim: the chain passes the parent's damage and the child's DamagePercent 75 applies; whether the third hit is 75 % or 56 % of 1060 is not measured.
- Blocked by walls (the first shot). [unconfirmed: fandom silent]. Sim: libg default (blocked).
- Bounces never target her own turret; with Energize the first shot can hit Scrappy to heal it. [wiki-only] fandom. Sim: Energize (Mechanic_unique) is off (desc_audit, issue47).
- Can move while shooting. [confirmed] table CanMoveAtSameTime + normal behaviour. Sim: has it.

## 3. Super: Scrappy!
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| turret HP | 3600 / 7200 | MechanicTurret Hitpoints 3600 | yes | [confirmed] fandom (23/07/25) + table |
| turret damage per shot | 300 / 600 (1 Sep 2026) | AutoAttackDamage 260 | NO | [confirmed] official Aug 2026 notes (1 Sep) + seemeta |
| fire interval | 0.30 s | AutoAttackSpeedMs 300 | yes | [confirmed] fandom + table |
| turret range | medium (no number) | AutoAttackRange 27 = 9 tiles | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, characters MechanicTurret AutoAttackRange = 27 (9 tiles)] |
| turret projectile | not given | MechanicTurretProjectile 3478 u/s, spread 30 | ? | [unconfirmed: table only] [v68 table: table only, projectiles_logic MechanicTurretProjectile Speed = 3478 (11.6 tiles/s)] |
| throw range | short | CastingRange 15 = 5 tiles, lobbed (Indirect) | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, skills MechanicUlti CastingRange = 15 (5 tiles)] |
| duration | until destroyed (no decay since 20/06/17) | no lifetime column | yes | [wiki-only] fandom |
| max turrets | 1 | MaxSpawns 1 | yes | [unconfirmed: table only] [v68 table: table only, skills MechanicUlti MaxSpawns = 1] |
| hypercharge Scrappy 2.0 | +50 % HP, +20 % damage | Mechanic_overcharge 50 / 20 | yes | [confirmed] texts.csv + table + hyper.c (overcharge_pet_buff_stats Jessie 50 / 20) |

How it works
- Thrown (lobbed over walls) up to 5 tiles; lands as a stationary turret that auto-shoots the nearest enemy every 0.3 s. [confirmed] fandom + table (Indirect, Minion_Building). Sim: has it (libg summons; issue19-final lists Jessie in the summon audit, unchanged / works).
- A new super replaces the old turret (one at a time). [unconfirmed: table MaxSpawns 1 only]. Sim: libg.
- Ignores invisible enemies and enemies in bushes; blocks shots as a body. [wiki-only] fandom. Sim: unknown (libg target choice).
- Shocky star power: turret orbs bounce between enemies, range after a bounce 51 %. [confirmed] texts.csv + seemeta. Sim: has it (Mechanic_unique_2 "live" in desc_audit, libg reads it).
- Spark Plug gadget: shockwave from the turret slows enemies (MechanicSlowArea 4.33 tiles, -350 u/s for 3 s); Recoil Spring doubles turret fire rate for 5 s. [confirmed] texts + seemeta + table. Sim: gadget rows exist (desc_audit); not checked here.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status + evidence | same as another rule? |
|---|---|---|---|---|---|
| chain bounce | orb jumps to up to 2 more enemies within 6.67 tiles, -25 % each | aimed shot, chain | 2+ enemies within 6.67 tiles of each other; target the one nearest the group | has (spawnfix chain) | own rule |
| bounce scouting | bounce reaches enemies behind walls / in bushes | aimed shot | enemy hidden near a visible one | likely (no LOS test), reveal unknown | own rule |
| turret placement | stationary 9-tile auto-turret | summon (lobbed) | hold a lane or objective; drop behind a wall 3-5 tiles ahead; recast when turret < 30 % hp | has (libg summon) | super_engage-like but summon: own rule |
| Energize | attack heals turret 50 % of missing HP | passive (aimed at turret) | turret < 60 % hp, no enemy in range | missing (card off) | heal_mate-like but target is a summon: own rule |
| turret gadgets | slow around turret / double fire rate | area / passive | enemy within 4.3 tiles of turret | unknown (not checked) | own rule |

Rule sketches
- jessie_chain: 2+ enemies within 6.67 tiles of each other and one in 9 tiles -> attack the one closest to the others ("jessie: bounce chain").
- jessie_turret: super ready, enemy 5-12 tiles away, no turret alive or turret < 30 % hp -> throw turret 3-5 tiles toward the lane, behind cover if any ("jessie: scrappy holds lane").
- jessie_energize: Energize on, turret < 60 % hp, no enemy within 9 tiles -> shoot the turret ("jessie: repair scrappy").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| turret damage | 260 / 520 | 300 / 600 | official Aug 2026 notes (1 Sep 2026), seemeta | med (15 % less turret DPS) | patch after 68.278.1 |
| Energize star power | off | heals turret 50 % of missing HP | desc_audit, fandom | low-med | host: repair_turret not implemented |
| move speed | 720 | 750 (seemeta only) | seemeta | low | unknown (fandom says 720) |

## 6. Planner note
super_role: summon (primary), zone (the turret holds a lane). Why: the super is a stationary auto-turret with 9-tile reach.

## 7. Gaps
- Damage of the second and third bounce in the sim (75 % each of 1060, or compounding 75 % then 56 %): measure.
- Turret target rules (bushes, invisible) in the sim vs live.
- Hits to charge the super (UltiChargeMul 63); turret range live.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Jessie - fandom (stored copy, history to 16/12/25): HP, reload, bounce mechanics, turret HP / fire rate.
2. https://seemeta.com/en/brawl-stars/brawlers/jessie - seemeta (read 2026-12-08): HP 3300/6600, damage 1060/2120, 9 tiles, 1.8 s, turret 300/600, Shocky 51 %.
3. https://seemeta.com/en/brawl-stars/balance-changes - seemeta: 8 Jul 2026 speed 2870 -> 3050; 1 Sep 2026 turret 260 -> 300.
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official (3 Aug 2026 page; 8 Jul maintenance): projectile speed buff.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official (1 Sep 2026): turret damage 260 -> 300.
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official (11 Nov 2026): no Jessie balance change.
7. Local: /home/user/bsrl-game/assets/csv_logic (characters, skills, projectiles_logic/skin, area_effects_logic, status_effects_logic, cards), assets/localization/texts.csv; bsrl-sim notes/desc_audit.md, notes/issue47.md, notes/issue19-final.md, engine/native/loader/spawnfix.c, hyper.c.

SUMMARY | Jessie | Mechanic | values confirmed=14 unconfirmed=8 | behaviours confirmed=0 single-source=0 no-source=0 | custom rules=5 (sim has=3 wrong=0 missing=1 unknown=1) | mismatches high=0 med=1 low=2 | top: turret damage 260 in sim vs 300 live (1 Sep 2026 buff)
