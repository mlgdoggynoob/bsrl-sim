# Byron (codename SnakeOil), batch 14

The table's display name is Byron, the live name. Official notes since 2025 that mention Byron: Oct 2025 notes
(24 Nov 2025: hypercharge darts 12 -> 6, projectile speed slightly reduced, hypercharge charge 40 -> 30), Jun 2026
notes (8 Jul 2026: bug fix for the hypercharged attack's damage). No 2026 balance line for his attack or super found.

## 1. Identity
- Live name Byron, codename SnakeOil, class Support, rarity Mythic [unconfirmed: tried gamewith, game8, theriagames (no rarity field)].
- HP: sim 2600; guides say 2400 lvl 1 (gamewith Jun 2025, game8, theriagames May 2025) [unconfirmed: no 2026 source; [v68 table: different, characters SnakeOil Hitpoints = 2600; live guides dated May-Jun 2025; table 2600 suggests a later buff before v68]
  the table's own gadget card text (1300/s = 25 % of 5200) is built on 2600, so a later buff is likely].
- Move speed: sim 720; mobi.gg "2.4 squares per second" = 720 [confirmed: mobi.gg = table].
- Playstyle: long-range healer-sniper whose darts poison enemies and heal teammates over time; the super is a lobbed
  vial that heals allies and hurts enemies in an area.

## 2. Main attack: Careful Dose
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per tick | 380 (one value given) | SnakeOilDot Damage 380, TriggerRate 20 (1 s) | yes | [confirmed] gamewith 380 = table |
| heal per tick | same as damage | SnakeOilHot Healing 380 | yes | [confirmed] mobi.gg "heals allies for the same amount" + table |
| ticks / duration | n/a | DurationTicks 40 (2 s), TriggerOnFirstTick, Stacking | ? | [unconfirmed: tried gamewith, game8, mobi.gg, theriagames] [v68 table: table only, status_effects_logic SnakeOilDot DurationTicks = 40 (2 s)] |
| range | 10 tiles | CastingRange 30 = 10 | yes | [confirmed] mobi.gg "10 squares" + gamewith "very long" = table |
| reload | "fast" | RechargeTime 1450 | ? | [unconfirmed: tried gamewith, game8 (words only)] [v68 table: table only, skills SnakeOilWeapon RechargeTime = 1450] |
| ammo | 3 | MaxCharge 3 | ? | [unconfirmed: tried gamewith, game8, mobi.gg] [v68 table: table only, skills SnakeOilWeapon MaxCharge = 3] |
| projectile speed | slightly reduced (Nov 2025, hypercharge context) | Speed 4000 (13.3 tiles/s) | ? | [unconfirmed: tried official Oct 2025 notes (no number)] [v68 table: table only, projectiles_logic SnakeOilProjectile Speed = 4000 (13.3 tiles/s)] |
| width / radius | n/a | Radius 150 | ? | [unconfirmed: same] [v68 table: table only, projectiles_logic SnakeOilProjectile Radius = 150] |
| super charge per hit | n/a | SnakeOilDot UltiChargePercent 68, UltiChargeMul 175 | ? | [unconfirmed: tried gamewith, game8] [v68 table: table only, status_effects_logic SnakeOilDot UltiChargePercent = 68] |

**How it works**
- One long dart in a straight line that hits the first character, enemy or teammate (no pierce) [confirmed: gamewith
  + game8 "hit both opponents and friendlies" + table (no PiercesCharacters)]; sim: same for enemies (libg projectile);
  whether the dart stops on and heals a teammate in the sim is unknown.
- Enemies hit get a stacking damage-over-time status (380 a second), teammates a stacking heal-over-time (380 a
  second) [confirmed: gamewith + game8 + table SnakeOilDot / SnakeOilHot]; sim: has the dots ("Byron's dots" in the
  host log, notes/history/issue46.md) and SnakeOilHot heal scaled x2 (notes/issue22.md).
- Walls block the dart [single-source (wiki-only): table, no Indirect]; sim: same.
- Injection star power: every 3.5 s the next dart pierces [confirmed: gamewith + game8 + theriagames + card 70 ticks];
  sim: missing (notes/issue47.md SnakeOil_unique_2).
- Booster Shots gadget: next attack fires 3 darts, -20 % damage, -40 % heal [confirmed: gamewith + theriagames = table
  SnakeOilGadgetDot 304 = 80 %, SnakeOilGadgetHot 228 = 60 %]; sim: gadget.c next-attack change (not measured here).

## 3. Super: Full Treatment
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage / heal | 1500 / 3000 (mobi.gg 1500 to 2100 by level, old scale) | Damage 1500 | yes | [confirmed] gamewith + game8 + mobi.gg 1500 = table |
| range | "long" | CastingRange 22 = 7.33 tiles | ? | [unconfirmed: tried gamewith, game8, mobi.gg] [v68 table: table only, skills SnakeOilUlti CastingRange = 22 (7.33 tiles)] |
| radius | n/a | SnakeOilUltiExplosion Radius 800 (2.67 tiles) | ? | [unconfirmed: tried same] [v68 table: table only, area_effects_logic SnakeOilUltiExplosion Radius = 800 (2.67 tiles)] |
| projectile | lobbed vial | SnakeOilUltiProjectile Indirect, Speed 2000 | yes | [confirmed] mobi.gg "lobbed over walls" = table |
| hypercharge darts | 6 | BulletExplosion CustomValue 6, offset 600 | yes | [confirmed] official Oct 2025 notes 12 -> 6 = table |

**How it works**
- A lobbed vial thrown at a point, over walls [confirmed: mobi.gg + table Indirect]; sim: same (libg projectile).
- On landing a 2.67-tile burst heals teammates and damages enemies for 1500 (HealAndDamage) [confirmed: gamewith +
  game8 + table]; sim: has the burst (libg HealAndDamage area; super_audit normal: works); the heal half was not
  checked separately.
- Malaise star power: enemies hit receive 75 % less healing for 9 s [confirmed: gamewith + game8 + card 75 / 180
  ticks]; sim: missing (notes/issue47.md SnakeOil_unique, no host hook).
- Hypercharge: the vial also bursts into 6 darts that carry the dart effects [confirmed: official Oct 2025 + table];
  sim: has it (spawnfix.c offset ring, 3150 on target, notes/history/issue6-leftovers.md; "missing: heal" in the audit's own
  check).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| poison / heal dart | 10-tile dart: enemy takes a stacking DoT, teammate a stacking HoT | aimed shot | teammate below 80 % HP on a clear line within 10 tiles; else poke enemies at 7-10 tiles | has it (dots; ally hit unknown) | own rule (heal_mate by ranged shot) |
| stacking poke | repeated darts stack damage on one target | stacking | keep 7-10 tiles and chain darts on one enemy | has it (Stacking in table) | same as snipe_band (Piper: keep 7-10 tiles) |
| heal-damage vial | lobbed 2.67-tile burst, 1500 heal / damage | aimed shot (lobbed) | 2+ teammates hurt close together, or enemy behind a wall, within 7.33 tiles | has it | same as heal_mate / heal_panic for the heal part |
| Malaise heal cut | super cuts enemy healing 75 % for 9 s | area | enemy healer or self-healer in range | missing (issue47) | own rule |
| Injection pierce | every 3.5 s the dart pierces | stacking / passive | line of an ally and an enemy | missing (issue47) | own rule |

Rule sketches:
- byron_dart_heal: attack ready, teammate HP < 80 % with a clear line within 10 tiles and no enemy in front of it -> shoot the teammate ("heal dart").
- byron_vial: super ready, 2+ teammates below 60 % HP within 2.67 tiles of a point within 7.33 tiles, or 2+ enemies there -> lob ("full treatment").
- (Malaise: prefer the vial on an enemy healer, once the sim has it.)

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Malaise heal cut | absent | 75 % less healing for 9 s | gamewith, game8, card | med | host gap (issue47) |
| Injection pierce | absent | pierce every 3.5 s | gamewith, game8, card | low | host gap (issue47) |

## 6. Planner note
super_role: heal_team (area heal over walls); secondary finisher (1500 burst on grouped or low enemies). Not a
movement super.

## 7. Gaps
- HP 2600 (sim) vs 2400 (2025 guides): no 2026 source found; check the in-game card.
- Dart ticks: table gives 2 s with a first-tick trigger (2 or 3 ticks of 380); measure in the sim.
- Whether the dart stops on and heals a teammate in the sim; the vial's heal half in the sim.
- Reload 1450, super range 7.33, radius 2.67: no live numbers.

## 8. Sources
1. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-october-2025 (24 Nov 2025, stored copy): hypercharge darts 12 -> 6, projectile speed down, charge 40 -> 30.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ (3 Aug 2026): 8 Jul bug fix only.
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026, .../release-notes-august-2026/, .../release-notes-november-2026/: no Byron balance lines.
4. https://gamewith.net/brawl-stars/48086 (8 Jun 2025): 2400 HP, 380, 1500, star powers, Booster Shots.
5. https://game8.co/games/Brawl-Stars/archives/317119 (stored copy, undated): 2400, 340, 1500, Malaise, Injection.
6. https://theriagames.com/?p=62789 (May 2025): 2400, 380, 1500, star powers, gadgets.
7. https://mobi.gg/en/tips/byron-guide-brawl-stars/ (2021, updated 28 Jul 2026): 10 squares, heal = damage, vial over walls, speed 2.4 squares/s.
8. Repo: notes/issue22.md, notes/history/issue46.md, notes/issue47.md, notes/history/issue6-leftovers.md, game tables (skills, status_effects, area_effects, projectiles).
9. Failed: theclick.gg (client_error); seemeta byron card not in the readable parts.

SUMMARY | Byron | SnakeOil | values confirmed=7 unconfirmed=10 | behaviours confirmed=8 single-source=1 no-source=0 | custom rules=5 (sim has=3 wrong=0 missing=2 unknown=0) | mismatches high=0 med=1 low=1 | top: Malaise heal cut missing in sim (75 % less healing for 9 s)
