# Eve (codename Flea) - attack and super research (batch 6)

## 1. Identity
- Live name **Eve**, codename `Flea`, class damage_dealer. Rarity: released as Chromatic (Mar 2022); Chromatic was folded
  into other rarities in Dec 2023 and her current rarity was not found [unconfirmed: tried fandom (stored copy), noff.gg].
- HP: sim 3100 (lvl 11: 6200); live 3100 lvl 1 [confirmed: noff.gg (stored copy, Oct 2026) + table].
- Move speed: sim 720 u/s (2.4 tiles/s); live "Normal" [confirmed: noff.gg + table, 720 is the normal speed].
- Playstyle: long-range sniper with a three-egg volley who floats over water; the super lobs a big egg that hatches
  hatchlings that chase and poison enemies.

## 2. Main attack: Egg Shooter
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per egg (small / mid / big) | 400 / 520 / 640 (lvl 11: 800 / 1040 / 1280); noff: big 640 | 400 base, DamageModifier 30 (+30 % per egg) | yes | [confirmed] noff.gg + table [2] |
| range | 9.33 tiles (10 -> 9.33, Mar 2022) | 9.33 tiles (CastingRange 28) | yes | [confirmed] fandom + table [1] |
| reload | "Normal" | 1600 ms per bar | ? | [unconfirmed: tried noff.gg, fandom] [v68 table: table only, skills FleaWeapon RechargeTime = 1600] |
| ammo | not given | 3 | ? | [unconfirmed: tried noff.gg, fandom] [v68 table: table only, skills FleaWeapon MaxCharge = 3] |
| eggs per shot | 3 in a row | 3 projectiles (AttackPattern 11), 150 ms apart | yes | [confirmed] fandom + table |
| projectile speed | -5 % in Apr 2022, no number | 3500 (egg 1; eggs 2-3 not on card) | ? | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic FleaProjectile1 Speed = 3500] |
| projectile radius | not given | 100 (egg 1) | ? | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic FleaProjectile1 Radius = 100] |
| attack cooldown | "very long cooldown" | Cooldown 500 ms | ? | [wiki-only: fandom] [v68 table: table only, skills FleaWeapon Cooldown = 500] |
| hits to charge super | not given | UltiChargeMul 120 | ? | [unconfirmed: tried fandom, noff.gg] [v68 table: table only, characters Flea UltiChargeMul = 120] |

**How it works**
- Three eggs fired one after another along the aim line, each bigger and harder hitting than the last; the biggest egg
  flies last [confirmed: fandom + table AttackPattern 11 with three projectile rows]. Sim: has it (client attack pattern).
- Straight shots, no pierce or bounce on the card [unconfirmed: tried fandom]. Sim: same as table.
- She moves and attacks on water [confirmed: fandom + characters.csv CanWalkOverWater, notes/history/issue6-split-extras.md].
  Sim: has it (the client flag is kept).
- Star power Unnatural Order reverses the egg order [confirmed: fandom + desc_audit card]. Sim: no host hook
  (`projectile_reversion`, notes/issue47.md) -> missing.
- Star power Happy Surprise: the big egg spawns a hatchling on a brawler hit, on a timer [confirmed: fandom + noff.gg].
  Sim: `spawn_pet_on_hit` listed as none/sim in notes/issue20.md; effect unknown.

## 3. Super: Baby Boom
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| super range | not given (thrown over walls) | 5.0 tiles (CastingRange 15), lobbed | ? | [unconfirmed: tried fandom, noff.gg] [v68 table: table only, skills FleaUlti CastingRange = 15 (5 tiles)] |
| big egg HP | 1900 / 3800 | 1900 (FleaBigEgg) | yes | [confirmed] noff.gg + table |
| egg time to hatch | 5 s | LifeTimeTicks 100 = 5 s | yes | [confirmed] fandom + table |
| hatchlings | 3 until build; **4 since 1 Sep 2026** | 3 per volley (AutoAttackBulletsPerShot 3) | no (post-build) | [confirmed] official Aug/Sep 2026 notes [4] |
| hatchling HP | 1700 | FleaPet row not on card | ? | [wiki-only: noff.gg] [v68 table: confirmed, characters FleaPet Hitpoints = 1700] |
| hatchling damage | 800 (poison over 4 s) | not on card | ? | [wiki-only: noff.gg; fandom gives the 4 s] [v68 table: confirmed, status_effects_logic FleaPetDot Damage = 200 x 4 (TriggerRate 20, DurationTicks 80 = 4 s) = 800] |
| hatchling decay | -10 % HP per second | not on card | ? | [wiki-only: fandom] [v68 table: confirmed, characters FleaPet HealthPromilleLostPerSecond = 100 (10 %/s)] |
| super charge from super | +17 % since 1 Sep 2026 | UltiChargeUltiMul 50 | no (post-build) | [confirmed] official notes [4] |
| egg projectile speed | not given | 1200, Gravity 139 | ? | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic FleaUltiProjectile Speed = 1200; Gravity 139] |

**How it works**
- The big egg is lobbed over walls to the target tile [confirmed: fandom + table Indirect projectile]. Sim: has it.
- The egg sits as a building with 1900 HP; if destroyed before it hatches, no hatchlings come [single-source (wiki-only): fandom].
  Sim: FleaBigEgg is Minion_Building; whether a killed egg spawns none: unknown.
- After 5 s it hatches 3 (now 4) hatchlings that run at enemies, latch on and poison over 4 s [single-source (wiki-only): fandom].
  Sim: the hypercharge audit saw the BigEgg summon (.task-notes/hyper-wave4/c2.md); hatchling spawn and poison
  unmeasured. Risk: Mr. P's building pets never spawn on the host (.task-notes/hyper-wave4/c4.md) -> unknown.
- Hatchlings lose 10 % HP per second; power cubes do not raise their HP [single-source (wiki-only): fandom]. Sim: unknown.
- Hypercharge: hatchlings spawn over time instead of at once [single-source (wiki-only): noff.gg]. Sim: unknown (hyper audit "works").

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| water walking | moves and shoots over water | passive | water tile within 2 tiles and an enemy within 9 tiles, or own hp < 50 % | has it | own rule |
| growing egg volley | 3 eggs, the last biggest; full damage needs the whole line to land | aimed shot | enemy 6-9.3 tiles away moving straight / still | has it | same as snipe_band (keep long range) |
| lobbed hatchery | egg over a wall hatches chasing poison hatchlings | summon (lobbed) | enemy within 5 tiles behind a wall or in a bush, or a choke point | unknown (egg yes, hatchlings unmeasured) | own rule |

Rule sketches:
- water walking: water within 2 tiles, enemy within 9 tiles, map has water -> step onto water and fight from it ("eve_water_kite").
- lobbed hatchery: enemy <= 5 tiles away and a wall between, or enemy holding a choke -> super onto their side ("eve_egg_over_wall").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| hatchlings per super | 3 | 4 | official notes 1 Sep 2026 | med | patch after 68.278.1 |
| super charge from super | table value | +17 % | official notes 1 Sep 2026 | low | patch after 68.278.1 |
| Unnatural Order | no effect | reverses egg order | fandom, card text | low | host gap (no hook) |

## 6. Planner note
super_role: summon (hatchlings chase and poison) + zone (a lobbed egg holds a choke or flushes a bush behind a wall).

## 7. Gaps
- Live reload, ammo, egg speeds, super range, hatchling numbers beyond noff.gg: not confirmed.
- Needs sim measurement: do hatchlings spawn from FleaBigEgg on the host (building-pet risk), their HP / damage /
  poison / decay, and what happens when the egg is destroyed early.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Eve - fandom (stored copy): text, range 9.33, 5 s egg, hatchling behaviour, history to Apr 2022 (stale numbers).
2. https://www.noff.gg/brawl-stars/app/brawler/eve - noff.gg (stored copy, 21 Oct 2026): HP 3100, big egg 640, egg HP 1900, hatchlings 3 x 1700 HP / 800.
3. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-october-2025 - only Brawl Arena changes for Eve.
4. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ - published 1 Sep 2026: hatchlings 3 -> 4, super charge from super +17 %.
5. Supercell notes Feb/Mar 2026, Apr/May 2026, Jun/Aug 2026, Nov 2026: no other Eve balance change (Brawl Arena only).
6. Repo: notes/history/issue6-split-extras.md, issue20.md, issue47.md, issue51.md, desc_audit.md; .task-notes/hyper-wave4/c2.md, c4.md.

SUMMARY | Eve | Flea | values confirmed=7 unconfirmed=11 | behaviours confirmed=5 single-source=4 no-source=1 | custom rules=3 (sim has=2 wrong=0 missing=0 unknown=1) | mismatches high=0 med=1 low=2 | top: super spawns 3 hatchlings, live 4 since Sep 2026
