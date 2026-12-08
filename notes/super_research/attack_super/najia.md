# Najia (codename Redirecter), batch 7

The table's display name "Redirecter" is a placeholder; the card texts in notes/desc_audit.md name her Najia (Mythic,
brawler #101, released 20 Mar 2026). Build note: the sim table already has her 30 Mar, 28 Apr and June 2026 (notes of
3 Aug 2026) changes, so 68.278.1 is about Aug 2026 (see Nita.md).

## 1. Identity
- Live name Najia, codename Redirecter, class Damage Dealer (pinkcrow: "Damage / Controller"), rarity Mythic [confirmed: pinkcrow + esports.gg].
- HP: live 3400 lvl 1 / 6800 lvl 11 [confirmed: mumuplayer 3400 / 6800, gamingonphone 6800 = sim 3400].
- Move speed: live 770 ("fast") [confirmed: mumuplayer 770 = sim 770].
- Playstyle: one-ammo thrower-like poke; a piercing jar whose snake she releases mid-flight in a new direction, poison
  that stacks; the super throws three jars whose snakes hunt and poison enemies (bush flush).

## 2. Main attack: Ssssnake Delivery
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| jar (1st hit) damage | 300 / 600 | RedirecterWeapon Damage 300 | yes | [confirmed] official notes 30 Mar 2026 (400 -> 300) = table |
| snake (2nd hit) damage | 600 / 1200 | RedirecterWeaponSecondary Damage 600 | yes | [confirmed] official notes 30 Mar 2026 (800 -> 600) = table |
| snake damage over travel | 60 % near, 100 % far | DamagePercentStart 60 -> End 100 over 0-800 promille of travel | yes | [confirmed] pinkcrow = table |
| jar range | 6 tiles | CastingRange 18 = 6.0 | yes | [confirmed] official 19 Mar 2026 (16 -> 18), pinkcrow 6 |
| snake range | 6.67 tiles | CastingRange 20 = 6.67 | yes | [confirmed] official 19 Mar 2026 (18 -> 20), pinkcrow 6.67 |
| snake projectile speed | 3100 | Speed 3100 | yes | [confirmed] official 19 Mar 2026 (2800 -> 3100) = table |
| jar projectile speed | n/a | Speed 1700 | ? | [unconfirmed: tried pinkcrow, esports.gg, mumuplayer] [v68 table: table only, projectiles_logic RedirecterProjectile Speed = 1700 (5.67 tiles/s)] |
| reload | "slow" | RechargeTime 800 (per skill) | ? | [unconfirmed: tried esports.gg ("slow"), pinkcrow, mumuplayer] [v68 table: table only, skills RedirecterWeapon RechargeTime = 800] |
| ammo | 1 | MaxCharge 1 | yes | [confirmed] pinkcrow "1 slot" = table |
| width | n/a | jar Radius 100, snake Radius 80 | ? | [unconfirmed: tried pinkcrow, mumuplayer] [v68 table: table only, projectiles_logic RedirecterProjectile / RedirecterProjectileSecondary Radius = 100 / 80] |
| min poison damage | 350 | status row not on the card | ? | [confirmed] official 19 Mar 2026 (170 -> 350); sim value not read |
| super charge rate | 85 | UltiChargeMul 85 | yes | [confirmed] official 19 Mar 2026 (80 -> 85) = table |

**How it works**
- Jar flies straight and pierces enemies [confirmed: pinkcrow + table PiercesCharacters]; sim: same (libg projectile).
- Pressing attack again while the jar flies releases the snake from it toward the new aim (the "redirect"); the weapon swaps
  to the secondary skill after the first shot (SkillChangeType 1) [confirmed: pinkcrow + gamingonphone + esports.gg]; sim: unknown (libg owns the swap; not measured whether the env's action can fire the secondary while the jar flies, or whether the snake starts at the jar).
- With no second input the snake used to auto-release at the nearest brawler; since Apr 2026 it no longer auto-aims at brawlers [confirmed: official April 2026 notes; pinkcrow describes the old behaviour]; sim: unknown.
- Snake hit damage grows with its travel, 60 % to 100 % over the first 80 % [confirmed: pinkcrow + table]; sim: has it (table, libg).
- Both hits poison; poison stacks (two hits = double ticks), minimum 350 [confirmed: official min 350 + pinkcrow stacking; mumuplayer: about 2-3 s]; sim: has the poison (Najia poison verified in host runs, .task-notes working notes); stacking not measured.
- The snake shot may be aimed outside the map (AllowAimOutsideMap) [single-source (wiki-only): table only].
- Walls block both projectiles (no Indirect flag) [unconfirmed: tried pinkcrow, gamingonphone]; sim: table has no wall flag.

## 3. Super: Danger Noodles
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| jars thrown | 3 | NumBulletsInOneAttack 3, Spread 270 | yes | [confirmed] pinkcrow, gamingonphone, mumuplayer = table |
| throw range | n/a | CastingRange 16 = 5.33 tiles | ? | [unconfirmed: tried pinkcrow, gamingonphone] [v68 table: table only, skills RedirecterUlti CastingRange = 16 (5.33 tiles)] |
| jar landing damage | n/a | Damage 750 | ? | [unconfirmed: tried pinkcrow, gamingonphone, mumuplayer] [v68 table: table only, skills RedirecterUlti Damage = 750] |
| snakes alive at once | 3 | MaxSpawns 3 | yes | [confirmed] guides "3 snakes" = table |
| snake HP | 1200 | RedirecterSnakePet Hitpoints 1200 | yes | [confirmed] official April 2026 (1600 -> 1200) = table |
| snake HP decay | n/a | HealthPromilleLostPerSecond 160 (about 6.25 s life) | ? | [unconfirmed: tried pinkcrow, mumuplayer] [v68 table: table only, characters RedirecterSnakePet HealthPromilleLostPerSecond = 160 (6.25 s life)] |
| snake move speed | n/a | Speed 950 | ? | [unconfirmed: tried pinkcrow, gamingonphone] [v68 table: table only, characters RedirecterSnakePet Speed = 950 (3.17 tiles/s)] |
| super charge from super hits | 50 | UltiChargeUltiMul 50 | yes | [confirmed] official June 2026 (80 -> 50) = table |

**How it works**
- Three lobbed jars (Indirect, ConstantFlyTime) land over walls in a spread around the aim point; each releases a snake [confirmed: pinkcrow + gamingonphone + table]; sim: has it (summon; super_audit: Najia works, notes/issue19-final.md).
- Snakes chase the nearest enemy, find brawlers in bushes, and dash at them when close [confirmed: gamingonphone + esports.gg]; sim: libg Minion_FindEnemies AI (has it; bush finding not measured).
- Snakes explode and poison only when they strike an enemy brawler; since Apr 2026 they do not explode when killed [confirmed: official April 2026 notes]; sim: unknown.
- Snakes lose 16 % of their HP per second, so they expire on their own [single-source (wiki-only): table only].
- Hypercharge: snakes leave a poison trail [confirmed: card text + official June 2026 (hyper snake HP 2000 -> 1500)]; sim: has it (superfix_status.c AreaEffectTrail; live run dmg 4000 -> 7800, .task-notes/hyper-wave4/c4.md).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| snake redirect | 2nd press releases the snake from the flying jar toward a new aim | aimed shot (two-stage) | jar in flight and an enemy within 6.67 tiles of the jar off its line (dodged or behind the jar) | unknown (libg swap; env timing not measured) | own rule |
| far-release bonus | snake damage 60 -> 100 % with its travel | aimed shot | release when the target is 5+ tiles from the jar | has it (table) | own rule |
| stacking poison | each hit adds a poison stack, min 350 | stacking | keep hitting one target; poisoned enemy retreating | has it (poison verified; stacking not measured) | own rule |
| snake swarm super | 3 lobbed jars, short-lived snakes hunt and poison, flush bushes | summon | enemy in a bush or behind a wall within 5.3 tiles; 2+ enemies grouped | has it (super_audit works) | close to Nita's bear but short-lived kamikaze snakes: own rule |
| Venomous | poison up to +200 (lvl 11) more on healthy targets | passive | open on full-hp enemies | missing (issue47) | own rule |
| Poisonous Protector | brawler killed while poisoned spawns a snake | passive | n/a | missing (issue47) | own rule |

Rule sketches:
- snake_redirect: own jar in flight and nearest enemy not on the jar's line and enemy within 6.67 tiles of the jar -> fire secondary at the enemy ("redirect the snake").
- far_release: target 5+ tiles from the jar -> release late ("snake hits harder at range").
- snake_flush: super ready and (enemy in bush or behind wall within 5.3 tiles, or 2+ enemies within 2 tiles of each other) -> throw super at them ("snakes flush and poison").
- poison_chase: enemy poisoned and retreating, own ammo 1 -> shoot again at it ("stack poison").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Venomous star power | absent | +poison on healthy targets (up to 200 lvl 11) | pinkcrow, mumuplayer, card | med | host gap (issue47) |
| Poisonous Protector | absent | snake from a poisoned kill | guides, card | low | host gap (issue47) |
| redirect / no-input snake | not verified | press-to-redirect; no auto-aim since Apr 2026 | official April 2026, pinkcrow | med (unknown) | unknown (needs a measurement) |
| snakes exploding on death | not verified | only on striking brawlers since Apr 2026 | official April 2026 | low (unknown) | unknown |

No number on the card disagrees with a live source.

## 6. Planner note
super_role: summon (primary) and zone (bush flush / area denial with poison); the main attack's redirect is the skill
expression, not a super role.

## 7. Gaps
- Jar speed 1700, reload 800, widths, super throw range 5.33, jar landing damage 750, snake speed 950 and lifetime: no live number.
- Poison per tick and duration (status rows not on the card): measure in the sim and compare with min 350.
- Measure: can the policy fire the secondary while the jar flies, and does the snake start from the jar; snake explode-on-death.
- Brawl Arena-only "damage scaling 6 -> 7" (Nov 2026) is mode-specific; not checked.

## 8. Sources
1. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 (31 Mar 2026): 19 Mar buffs (85 charge, 3100 speed, ranges 18 / 20, min poison 350), 30 Mar nerfs (300 / 600).
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-april-2026/ (12 May 2026): no auto-aim, snake HP 1600 -> 1200, no explode on death, super recharge and gadget changes.
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ (3 Aug 2026): super from super 80 -> 50, hyper snake HP 2000 -> 1500.
4. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ (11 Nov 2026): Brawl Arena-only scaling, bug fix.
5. https://pinkcrow.net/brawl-stars/najia-brawler-from-brawl-stars/ (22 Mar 2026, modified 23 Aug 2026): redirect, 60-100 % ramp, stacking, ranges, ammo 1.
6. https://gamingonphone.com/news/brawl-stars-najia-guide-attacks-star-power-gadgets-gears-and-more (20 Mar 2026): 800 / 1600 launch damage, 6800 HP, snake behaviour.
7. https://www.mumuplayer.com/blog/brawl-stars-najia-build-guide.html (Mar 2026): 3400 HP, speed 770, launch damage 400 / 800.
8. https://esports.gg/news/mobile/najia-brawl-stars-best-build-guide-unlock (stored copy): redirect text, Mythic.
9. https://www.appspy.com/brawl-stars/brawl-stars-march-update-brings-much-awaited-clancy-buffs-while-nerfing-najia/ (31 Mar 2026): 300 / 600.
10. Repo: notes/desc_audit.md (Najia card texts), notes/issue47.md, notes/issue19-final.md, engine/native/loader/superfix_status.c, .task-notes working notes.
11. Failed: https://brawlstars.fandom.com/wiki/Najia (client_error), https://www.noff.gg/brawl-stars/brawler/najia (client_error), seemeta Najia page (card cut off).

SUMMARY | Najia | Redirecter | values confirmed=13 unconfirmed=7 | behaviours confirmed=9 single-source=2 no-source=1 | custom rules=6 (sim has=3 wrong=0 missing=2 unknown=1) | mismatches high=0 med=2 low=2 | top: Venomous star power missing; redirect timing unverified
