# Lily (codename Ambusher): main attack and super

Lily (Mythic Assassin, April 2024) launched with 1200 attack / 1000 super at lvl 1; the tables hold the later 1060 / 500
(gamewith, June 2025). No Lily balance change was found in the official notes from June 2025 to Nov 2026 (only an Upside
Showdown gadget tweak and a Nov 2026 Repot text / Spiky fix), so the sim's numbers look current; the gaps are in her passive
super charge and her gadgets.

## 1. Identity
- Live name Lily; codename Ambusher; class Assassin; rarity Mythic [confirmed: sportskeeda + gamewith].
- HP: live 4100 (gamewith, June 2025) or 4200 (8400 lvl 11 at launch, sportskeeda 2024); sim 4200. Unclear [unconfirmed: tried gamewith, sportskeeda, seemeta (card cut off), noff (failed)]. [v68 table: confirmed, characters Ambusher Hitpoints = 4200 (8400 lvl 11)]
- Move speed: live "very fast" (gamewith); sim 820 u/s = 2.73 tiles/s ("very fast" tier). Match [wiki-only: gamewith qualitative]. [v68 table: table only, characters Ambusher Speed = 820 (2.73 tiles/s)]
- Playstyle: short-range piercing stabs; a seed super that teleports her behind the enemy it hits; super charges by itself while enemies are near.

## 2. Main attack: Thorn in the Side
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1060 / 2120 (launch 1200 / 2400) | 1060 (AmbusherWeapon) | yes | [confirmed] gamewith + table |
| range | "short" / "close" | 6 / 3 = 2 tiles | ? | [unconfirmed: tried gamewith, clutchpoints] [v68 table: table only, skills AmbusherWeapon CastingRange = 6 (2 tiles)] |
| reload | "very fast"; 0.8 s | RechargeTime 800 | yes | [confirmed] clutchpoints (0.8) + table |
| ammo | "one ammo" (clutchpoints, launch) | MaxCharge 2 | unclear | [community] clutchpoints only [v68 table: different, skills AmbusherWeapon MaxCharge = 2; clutchpoints launch-time figure (Apr 2024); table holds 2] |
| attack delay | 0.4 s (launch) | ActiveTime 150 ms, first shot immediate | no? | [community] clutchpoints only [v68 table: different, skills AmbusherWeapon ActiveTime = 150; no 400 ms field; Cooldown 50, MsBetweenAttacks 150; live figure is from launch] |
| projectiles | 1 | NumBulletsInOneAttack 1, Spread 0 | yes | [wiki-only] guides [v68 table: confirmed, skills AmbusherWeapon NumBulletsInOneAttack = 1] |
| pierce | yes, hits several targets | PiercesCharacters | yes | [confirmed] clutchpoints + table |
| projectile speed / width | not given | 3500 u/s, Radius 300 (2-tile wide) | ? | [unconfirmed: tried gamewith, clutchpoints] [v68 table: table only, projectiles_logic AmbusherProjectile Speed = 3500 (11.67 tiles/s); Radius 300 (1 tile)] |

How it works
- A short, wide stab projectile straight ahead that pierces enemies. [confirmed] clutchpoints + table. Sim: libg projectile code.
- Can move while attacking. [unconfirmed: tried guides]. Sim: table (CanMoveAtSameTime).
- Blocked by walls, breaks nothing. [unconfirmed: tried guides]. Sim: libg default.
- Spiky: the first attack after a teleport deals +50 % (530 at lvl 1). [confirmed] gamewith (530) + card Value 50. Sim: missing (card off, desc_audit Ambusher_unique).
- Usable in the Shadow Realm (UsableInShadowRealm). [unconfirmed: tried guides]. Sim: table flag.

## 3. Super: Flourish
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 500 / 1000 (launch 1000) | 500 (AmbusherUlti) | yes | [confirmed] gamewith + table |
| range | 9 tiles | CastingRange 27 = 9 tiles | yes | [confirmed] clutchpoints + table |
| seed speed / width | not given | 3800 u/s, Radius 200 | ? | [unconfirmed: tried gamewith, clutchpoints] [v68 table: table only, projectiles_logic AmbusherUltiProjectile Speed = 3800 (12.67 tiles/s); Radius 200] |
| passive charge radius | "near" (Buzz-like) | AmbusherSuperChargeArea Radius 1800 = 6 tiles, personal, hidden from enemies | ? | [unconfirmed: tried clutchpoints, gamewith] [v68 table: table only, area_effects_logic AmbusherSuperChargeArea Radius = 1800 (6 tiles)] |
| passive charge rate | not given | CustomValue 270 per SC_TICKS 20 ticks (host guess) | ? | [unconfirmed: tried same]; notes/history/issue19-leftovers.md: rate is a guess [v68 table: table only, area_effects_logic AmbusherSuperChargeArea CustomValue = 270] |
| Repot super (gadget) | thrown, teleports to landing, double damage and charge | AmbusherUlti2 1000, lobbed (Indirect) projectile | yes (2 x 500) | [confirmed] official Nov 2026 notes + table |
| Vanish (gadget) | Shadow Realm 3 s | Ambusher_ShadowRealm CustomValue1 60 ticks = 3 s | yes | [confirmed] clutchpoints + table |
| hypercharge | super hit takes the enemy and Lily to the Shadow Realm; seed bounces | card Value 100; AmbusherOverchargedUltiProjectile 5000 u/s, bounces 5 x +1000 u | ? | [wiki-only] card text (hyper.c) [v68 table: table only, cards Ambusher_overcharge Value = 100] |
| Vigilance (star power) | +15 % speed while an enemy is in the charge radius | AmbusherStarPowerSpeedBoost 15 % | yes | [confirmed] gamewith + table |

How it works
- Throws a seed in a straight line; if it hits an enemy, Lily teleports behind it and the hit deals the super damage. [confirmed] gamewith + clutchpoints + table (UniqueProperty 21, AmbusherTeleport / AmbusherTeleportEnd areas). Sim: unknown, probably libg's own projectile-hit code (no host re-implementation; hyper.c cites the libg hit at 0xb7472c reading the hypercharge card); the teleport itself is unmeasured (super_audit checks damage).
- On a miss the seed flies to max range and nothing happens. [unconfirmed: tried clutchpoints, gamewith]. Sim: libg default.
- The super charges by itself while an enemy brawler is within her charge radius. [confirmed] clutchpoints + table (Type EnemyChargeSuper). Sim: has, RE-IMPLEMENTED (superfix_status.c area_extra: CustomValue every 20 ticks, a guessed rate).
- Repot: the next super is lobbed over walls and she teleports to the landing point. [confirmed] desc_audit card text + official Nov 2026 notes + table. Sim: missing (desc_audit kind None: gadget not usable).
- Vanish: Lily enters the Shadow Realm for 3 s (untargetable by those outside). [confirmed] clutchpoints + card text. Sim: missing (desc_audit kind None).
- Hypercharged: the hit sends target and Lily into the Shadow Realm (a 1v1). [wiki-only] card text. Sim: has (hyper.c card type 197 answers the libg reader).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status + evidence | same as another rule? |
|---|---|---|---|---|---|
| piercing stab | 2-tile wide stab, pierces | aimed shot | target <= 2 tiles; line up 2 enemies | has (table) | own rule (no falloff, unlike point_blank) |
| proximity super charge | super fills while an enemy is within 6 tiles | passive (area) | stay 4-6 tiles from an enemy (in a bush) to charge safely | has (guessed rate): superfix_status.c | own rule |
| seed teleport | hit = teleport behind the target + 500 | aimed shot -> teleport | target <= 9 tiles, low or isolated; then stab | unknown: teleport unmeasured | close to super_engage but needs a hit: own rule |
| Spiky follow-up | +50 % on the first stab after the teleport | star power | stab at once after landing | missing: card off | part of the teleport rule |
| Vigilance | +15 % speed while an enemy is in range | star power | chase / reposition near enemies | missing: card off (desc_audit Ambusher_unique_2) | own rule |
| Vanish | 3 s in the Shadow Realm | gadget | escape when hp < 30 % or dodge a super | missing: gadget not usable | own rule |
| Repot | lobbed super over walls, 2x damage, teleport to landing | gadget (super swap) | target behind a wall within 9 tiles | missing: gadget not usable | own rule |
| hyper Shadow Realm duel | takes the target out of the fight with her | hypercharge | isolate a low target from its team | has: hyper.c 197 | own rule |

Rule sketches
- lily_stab: target <= 2 tiles -> stab; 2 enemies in line within 2 tiles -> stab through ("lily: pierce").
- lily_charge_lurk: super not full, enemy 4-6 tiles away, Lily in a bush or behind cover -> hold position ("lily: passive charge").
- lily_seed_dive: super ready, target <= 9 tiles in a clear line, target hp <= super + 2 stabs (x scale) or isolated -> super then stab ("lily: teleport ambush").
- lily_vanish: hp < 30 % and enemy within 4 tiles -> gadget ("lily: shadow realm escape").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Vanish / Repot gadgets | not usable (kind None) | live | desc_audit; gadget.c | med | host gap |
| passive super charge rate | 270 per 20 ticks (guess) | not published | notes/history/issue19-leftovers.md | low | superfix guess |
| super teleport | unmeasured | teleports behind the target | guides | unknown (high if absent) | unknown |
| Spiky, Vigilance | off | live | desc_audit | low (build choice) | host: card kinds not implemented |
| HP | 4200 | 4100 (gamewith, June 2025) or 4200 | gamewith vs sportskeeda | low | unknown (no patch note found) |

## 6. Planner note
super_role: engage_dash (teleport onto a target; primary), finisher (500 + Spiky stab). Why: the super's value is the teleport behind the target, not its 500 damage; roles.py calls it finisher (BehaviorType Attack). avoid_brawl applies (range 2 <= 4).

## 7. Gaps
- Measure in the sim: does a super hit teleport Lily behind the target; how fast her passive charge fills with an enemy at 3 and 6 tiles.
- Live HP (4100 vs 4200), ammo (1 vs 2), attack delay: guides disagree with each other or the table; no 2026 stats page loaded.
- Hypercharge Shadow Realm duration (card Value 100: ticks = 5 s?) and the bouncing seed: no live numbers.

## 8. Sources
1. https://gamewith.net/brawl-stars/48058 - guide (updated 8 Jun 2025): HP 4100, 1060, super 500, Spiky 530, Vigilance 15 %, gadget texts.
2. https://clutchpoints.com/brawl-stars-lily-guide - guide (1 May 2024): launch numbers 1200 / 1000, 9-tile super, pierce, 0.8 s reload, Vanish 3 s, passive charge.
3. https://www.sportskeeda.com/esports/brawl-stars-lily-abilities-stats - guide (20 Apr 2024): 8400 HP / 2400 damage at lvl 11.
4. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-october-2025 - official, 24 Nov 2025: Upside Showdown gadget tweak only.
5. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026: Repot doubles super damage and charge (text fix), Spiky fix.
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-june-2025/, .../release-notes-february-2026, .../release-notes-april-2026/, .../release-notes-august-2026, .../patch-notes-godzilla-attacks-brawl - official: no Lily balance change.
7. Failed or empty: https://www.noff.gg/brawl-stars/brawler/lily (client_error), https://seemeta.com/en/brawl-stars/brawlers/lily (Lily's card not in the text), https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-september-2025/ (body did not load); no fandom page returned by search.
8. Local: csv_logic (characters, skills, projectiles_logic, area_effects_logic, status_effects_logic, accessories, cards); bsrl-sim hyper.c, superfix_status.c, gadget.c, notes/desc_audit.md, notes/history/issue19-leftovers.md, notes/issue47.md.

SUMMARY | Lily | Ambusher | values confirmed=8 unconfirmed=11 | behaviours confirmed=0 single-source=0 no-source=0 | custom rules=8 (sim has=3 wrong=0 missing=4 unknown=1) | mismatches high=0 med=1 low=3 | top: Vanish and Repot gadgets not usable in the sim; super teleport unmeasured
