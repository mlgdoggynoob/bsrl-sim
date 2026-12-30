# Ash (codename Knight) - attack + super research (batch 8, #96)

Build note: the sim's tables are from about July 8 - Aug 4 2026 (see Surge.md); Ash's Sep 1 and Nov 11 2026 super-charge
nerfs came after it [confirmed: official notes [2][3]].

## 1. Identity
- Live name Ash; codename Knight; class tank; rarity Epic (Chromatic until 12/12/23) [confirmed: [1] + table ClassArchetype tank].
- HP: sim 5900 lvl 1 (11800 lvl 11); live current value not found: wiki stored copy 5400 (12/12/23), noff's Chill Pill 1620 = 30 % of 5400 [unconfirmed: tried fandom, noff, gamewith; the table's Knight_Heal 3540 = 30 % of 11800 fits 5900]. [v68 table: different, characters Knight Hitpoints = 5900 (11800 lvl 11); 5400 is a 12/12/23 stored copy, likely pre-buff; Knight_Heal CustomValue1 30 gives 3540 at 11800, fits table]
- Move speed: sim 720 base; live base not given, 770 / 820 with 1 / 2 Rage segments [wiki-only: [1]]. [v68 table: not in tables; base 720 matches; no Rage speed column found for Knight (only a nano trait)]
- Playstyle: short-range tank whose Rage meter (filled by dealing and taking damage) raises his damage and speed; super throws 5 exploding robot rats.

## 2. Main attack: Clean-Up
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage (no Rage) | 800 / 1600 | Damage 800 | ? | [unconfirmed: wiki/noff give no number; table value] [v68 table: table only, skills KnightWeapon Damage = 800 (1600 lvl 11)] |
| damage with Rage | +50 % / +100 % (1 / 2 segments) | KnightProjectile2 150 %, KnightProjectile3 200 % | yes | [confirmed: [1] "+100 % at full" = table] |
| range | "short" | CastingRange 14 = 4.67 tiles | yes (class) | [wiki-only: [1] "short"; table value] [v68 table: table only, skills KnightWeapon CastingRange = 14 (4.67 tiles)] |
| reload | "relatively quick" | RechargeTime 1400 | n/a | [wiki-only: [1] no number] [v68 table: table only, skills KnightWeapon RechargeTime = 1400 (1.4 s)] |
| ammo | 3 | MaxCharge 3 | n/a | [unconfirmed: tried fandom, noff] [v68 table: table only, skills KnightWeapon MaxCharge = 3] |
| windup | attack takes 0.7 s | ActiveTime 400 + MsBetweenAttacks 300 = 700 ms | yes | [confirmed: [1] 0.7 s = table sum] |
| wave width | - | Radius 250 (wave about 1.7 tiles wide) | n/a | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic KnightProjectile1 Radius = 250 (wave 500 u = 1.67 tiles wide)] |
| projectile speed | - | 5000 u/s | n/a | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic KnightProjectile1 Speed = 5000 (16.7 tiles/s)] |
| Rage per attack hit | 14.5 % (16 % faster since 27/02/24) | not in the card | ? | [wiki-only: [1]] [v68 table: not in tables; no Rage-per-hit column in characters, skills, projectiles or components for Knight] |

**How it works**
- Broom smash after a windup sends a short, wide, piercing shockwave in a straight line [confirmed: [1] + table PiercesCharacters, Radius 250]. sim: has the wave (libg projectile).
- The wave's damage rises with the Rage segments (1.5x, 2x): the weapon fires KnightProjectile2 / 3 [confirmed: [1] + table CustomObject rows]. sim: unknown: the host does not expose the Rage meter (notes/issue47.md, history/issue46.md); bar_fix.c only sets up the bar's type.
- Rage fills from hits (14.5 %), from the super (15 %) and from damage taken (125 % of max HP fills it); it empties over 15 s out of combat [single-source (wiki-only): [1]]. sim: unknown (no host code for Rage gain/decay seen; likely missing).
- Full Rage gives 820 move speed [single-source (wiki-only): [1]]. sim: unknown.
- Walls block the wave [unconfirmed: tried fandom]. sim: libg default.
- Tank trait: super charges from damage taken (ChargeUltiFromDamage 240) [confirmed: [2] "Tank Trait Super Charge from taking damage" + table column]. sim: unknown (not measured).

## 3. Super: Little Helpers
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| rats | 5 | NumSpawns 5 / MaxSpawns 5 | yes | [confirmed: [1] = table] |
| explosion radius | 2 tiles | KnightPetExplosion Radius 600 = 2 tiles | yes | [confirmed: [1] = table] |
| rat damage | "low" | AutoAttackDamage 300 / 600 | n/a | [unconfirmed: tried fandom, noff] [v68 table: table only, characters KnightPet AutoAttackDamage = 300 (600 lvl 11)] |
| rat HP | "low" | Hitpoints 300 / 600 | n/a | [unconfirmed: tried fandom, noff] [v68 table: table only, characters KnightPet Hitpoints = 300 (600 lvl 11)] |
| rat speed | - | 1200 u/s (4 tiles/s) | n/a | [unconfirmed: tried fandom] [v68 table: table only, characters KnightPet Speed = 1200 (4 tiles/s)] |
| throw range | lobbed | CastingRange 15 = 5 tiles, Indirect, ForceValidTile | n/a | [unconfirmed: tried fandom, noff] [v68 table: table only, skills KnightUlti CastingRange = 15 (5 tiles)] |
| hypercharge | 5 more rats | Knight_overcharge Value2 5 (hyper.c) | yes | [confirmed: hyper.c comment card text + .task-notes host test "Ash x10 works"] |

**How it works**
- Lobs a pack of 5 robot rats that run at the nearest enemy and explode on contact (2-tile blast), adding a lot of Rage [confirmed: [1] + table KnightPet Minion_FindEnemies, DeathAreaEffect]. sim: has the rats (notes/issue19-final.md: Ash among summon supers that work); the Rage gain is unknown.
- Rats have low HP, so enemies can shoot them down before they arrive [single-source (wiki-only): [1]]. sim: same table HP.
- The super does no damage itself; all damage is in the rat blasts [confirmed: [1] + table KnightUlti has no Damage]. sim: same; roles.py facts show sdmg 0 ("lobbed no dmg"), which hides the rat damage from the planner.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another brawler's rule? |
|---|---|---|---|---|---|
| Rage meter | damage +50 / +100 %, speed up to 820; fills from hits / damage taken; decays in 15 s | passive (stacking) | keep fighting while Rage is high; engage at 2 segments, back off when it is low and the enemy is ranged | unknown (likely missing) | own rule |
| rat pack | 5 homing rats, 2-tile blasts, add Rage | summon | enemy within 5-8 tiles behind cover or kiting me; before an engage to build Rage | has it | own rule (not a turret: rats chase and die) |
| piercing broom wave | wide short wave pierces brawlers | aimed shot | 2+ enemies within 4.67 tiles, or an enemy behind its tank | has it | own rule |

Rule sketches:
- rage_push: Rage >= 50 % (1 segment) and enemy within 5 tiles -> engage and keep attacking ("hit while enraged"); Rage < 25 % and enemy range > 5 tiles -> do not chase ("no Rage, no dive").
- rat_pack: super ready, enemy within 8 tiles not reachable by a straight walk (wall between) or retreating -> throw rats toward it, then follow ("rats find it, Rage up").
- broom_line: 2 enemies within 4.67 tiles and near one aim line -> attack along it ("wave pierces both").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Rage effects (damage, speed, gain, decay) | not modelled by the host as far as the notes show | core mechanic | [1], notes/issue47.md | high (if missing; needs measurement) | superfix gap (server logic) / unknown |
| super charge rate | UltiChargeMul 84 | -15 % (Nov 11 2026) | [3] | med | patch after the build |
| super charge from own super | UltiChargeUltiMul 50 | -40 % (Nov 11 2026) | [3] | med | patch after the build |
| tank trait charge from damage taken | ChargeUltiFromDamage 240 | -15 % (Sep 1 2026) | [2] | low | patch after the build |
| HP | 5900 | 5400 in the newest numbers found (stored copies) | [1][4] | low (unconfirmed) | unknown (sources may be stale) |

## 6. Planner note
- super_role: summon (homing rats), engage support (build Rage before a dive), finisher (rats chase a low enemy). The current "lobbed no dmg" kind and finisher-only role miss that the rats deal the damage.

## 7. Gaps
- Whether the sim gains Rage and switches to KnightProjectile2/3 (measure damage after taking 3000 damage, and move speed).
- Rat damage per blast in live; super throw range; live HP (5900 vs 5400).
- Exact old and new values for the Sep / Nov 2026 charge nerfs (notes give percentages only).

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Ash - fandom (stored copy): attack/super text, Rage rules, 5 rats, 2-tile blast, 0.7 s attack, history to 06/06/24.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official, 1 Sep 2026: tank trait charge from damage -15 %.
3. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026: super charge rate -15 %, charge from super -40 %.
4. https://www.noff.gg/brawl-stars/brawler/ash - noff (stored copy): Chill Pill 1620, Rotten Banana 10 %, star powers.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official, page 3 Aug 2026: no Ash balance change.
6. https://seemeta.com/en/brawl-stars/balance-changes - aggregator, Feb-Sep 2026: only the Sep 1 tank trait change.
7. Repo: engine/native/loader/bar_fix.c, hyper.c, gadget.c; notes/issue19-final.md, history/issue46.md, issue47.md, notes/desc_audit.md; .task-notes; game tables.

SUMMARY | Ash | Knight | values confirmed=6 unconfirmed=13 | behaviours confirmed=5 single-source=3 no-source=1 | custom rules=3 (sim has=2 wrong=0 missing=0 unknown=1) | mismatches high=1 med=2 low=2 | top: Rage meter (damage/speed boost) not modelled by the host
