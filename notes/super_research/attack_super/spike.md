# Spike (codename Cactus) - attack + super research (batch 8, #96)

Build note: the tables carry Surge's July 8 2026 hypercharge range (16) but not Surge's Aug 4 2026 Power Shield ammo
cut (still 2) nor Tara's Sep 1 2026 pet buffs, so the sim's tables are from about July 8 - Aug 4 2026 [confirmed:
official notes [2][3][4] vs table rows]. Spike's March 30 2026 nerf (540 -> 490) and June 2026 revert (490 -> 540) are both
before that, so the table's 540 is current.

## 1. Identity
- Live name Spike; codename Cactus; class damage_dealer (Damage Dealer on the wiki since 27/10/21); rarity Legendary [confirmed: [1], cards.csv Cactus_unlock legendary].
- HP: sim 3000 lvl 1 (6000 lvl 11); live current value not found (wiki stored copy gives no number, game8 says 2400, a pre-2024 value) [unconfirmed: tried fandom, game8, noff]. [v68 table: table only, characters Cactus Hitpoints = 3000 (6000 lvl 11)]
- Move speed: sim 720; live 720 [confirmed: [1] (raised 650 -> 720 on 21/03/18) = table].
- Playstyle: mid-range thrower-like damage dealer; a straight cactus that bursts into 6 needles, and a lobbed slow / damage zone.

## 2. Main attack: Needle Grenade
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per spike (and the cactus itself) | 540 / 1080 | Damage 540 | yes | [confirmed: [2] June 2026 "490 to 540" = table] |
| range of the cactus | 7.67 tiles ("long") | CastingRange 23 = 7.67 tiles | yes | [wiki-only: [1] gives "long" only; table value] [v68 table: table only, skills CactusWeapon CastingRange = 23 (7.67 tiles)] |
| spike travel after the burst | 4.33 tiles | CactusSpikeExplosion BulletExplosionBulletDistance 13 = 4.33 tiles | yes | [confirmed: [1] 05/12/18 = table] |
| spikes per burst | 6 at fixed 60 deg | CustomValue 6 | yes | [confirmed: [1] = table] |
| cactus burst area | cactus hit counts as one spike | CactusExplosion Radius 300 (1 tile), Damage area | yes | [confirmed: [1] "cactus itself deals the same damage as one spike" = table area] |
| reload | 2000 ms | RechargeTime 2000 | yes | [confirmed: [1] 07/04/21 2.0 s = table] |
| ammo | 3 | MaxCharge 3 | yes | [wiki-only: table; wiki stored copy silent] [v68 table: table only, skills CactusWeapon MaxCharge = 3] |
| projectile speed | - | cactus 2174 u/s (7.2 tiles/s); spikes 3261 u/s | n/a | [unconfirmed: tried fandom, noff] [v68 table: table only, projectiles_logic CactusProjectile Speed = 2174 (7.25 tiles/s)] |
| projectile radius | - | cactus 150, spike 50 | n/a | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic CactusProjectile Radius = 150] |
| hits to charge super | "4 attacks" | UltiChargeMul 94 | ? | [community: [2] says rate 106 -> 90 = 4 attacks; table holds 94, see mismatches] [v68 table: different, characters Cactus UltiChargeMul = 94; Community June 2026 notes give rate 106 -> 90 (4 attacks); likely a change after v68.] |

**How it works**
- Straight shot that bursts into 6 needles flying out 4.33 tiles in a fixed 60-degree star, oriented on the shot's flight [confirmed: [1] + spawnfix.c BulletExplosion: N=CustomValue copies, start angle = parent's flight]. sim: has it (engine/native/loader/spawnfix.c re-implements the server's BulletExplosion children).
- The burst happens on an enemy hit or at max range, so needles reach enemies beside or behind the target and around corners [single-source (wiki-only): [1]]. sim: bursts are spawned at the projectile end; whether a wall stop (end reason 3) also bursts is unknown (needs a sim measurement).
- The cactus is blocked by walls; needles do not pierce [single-source (wiki-only): [1]]. sim: unknown.
- No falloff: every needle deals full damage; the cactus plus needles can stack on one big target at point blank [single-source (wiki-only): [1]]. sim: same table damage.
- Curveball star power bends the needles clockwise (75 deg) [confirmed: [1] 07/04/20 75 deg = cards.csv Cactus_unique_2 values 75/150]. sim: no host hook (notes/issue47.md: curve_ball not handed out).

## 3. Super: Stick Around!
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 400 / 800 per second | CactusUlti Damage 400 (card "damage per second") | yes | [confirmed: game8 [6] 400/s lvl 1 = table] |
| super range | lobbed, 7.67 tiles | CastingRange 23 = 7.67 tiles, Indirect, Gravity 240 | yes | [wiki-only: [1] "lobs over obstacles"; range from table] [v68 table: table only, skills CactusUlti CastingRange = 23 (7.67 tiles)] |
| area radius | - | CactusUltiExplosion Radius 800 = 2.67 tiles | n/a | [unconfirmed: tried fandom, noff, game8] [v68 table: table only, area_effects_logic CactusUltiExplosion Radius = 800 (2.67 tiles)] |
| duration | 4.5 s | TimeMs 4500 | yes | [confirmed: [1] = table] |
| slow | slows while inside; wears off after leaving | CactusUltiExplosionSlow SpeedReduceAbsolute 400, 21 ticks, refreshable | yes (shape) | [confirmed: [1] 04/09/17 = table status refresh] |
| slow amount | - | -400 u/s (720 -> 320) | n/a | [unconfirmed: tried fandom, noff] [v68 table: table only, status_effects_logic CactusUltiExplosionSlow SpeedReduceAbsolute = 400] |
| hypercharge | area +20 % | OverchargeChargeMul 30 | n/a | [community: noff [5]] [v68 table: confirmed, cards Cactus_overcharge Value = 20 (overcharge_area_radius)] |

**How it works**
- Lobbed grenade over walls; on landing a 2.67-tile spike patch lasts 4.5 s, damaging every tick and slowing enemies inside [confirmed: [1] + table Dot area]. sim: the slow works (notes/history/issue19.md: status_check uses Spike's super slow); per-tick damage of a hero Dot area is not measured in the notes (needs measurement).
- Slow is refreshed each tick (21-tick status), so it fades about 1 s after the enemy walks out [confirmed: [1] + table]. sim: libg status, same.
- Fertilize star power: in this build "Super heals for X % of damage dealt" (live June 2026: 50 % -> 75 %) [confirmed: [2] + desc_audit card text]. sim: trait not decoded/measured (notes/issue47.md).
- Sticky Spikes gear: super slows 30 % more [confirmed: noff [5] + notes/issue51.md SlowIncrease 30]. sim: gear row marked deprecated for Cactus (issue51).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another brawler's rule? |
|---|---|---|---|---|---|
| needle burst | 6 needles 4.33 tiles from the hit / end point | aimed shot | enemy 3-8 tiles, or several enemies within 4 tiles of each other; shoot at the front enemy so needles hit those behind | has it (spawnfix BulletExplosion) | own rule |
| slow-damage zone | 2.67-tile zone, 4.5 s, slows -400 u/s | area (lobbed) | enemy within 7.67 tiles that is chasing, in a choke, or on an objective; finish a slowed enemy with the main attack | has it (slow measured), damage per tick not measured | own rule (not barrel_zone: barrel_zone is a burst, this is a lingering slow) |
| Fertilize | super heals Spike by % of its damage | passive (star power) | standing in / near own zone when hp < 60 % | unknown (trait not measured) | own rule |

Rule sketches:
- needle_burst: enemy at 3-8 tiles and another enemy within 4 tiles of it -> aim the cactus at the nearer one ("needles catch the second").
- stick_zone: super ready, enemy within 7.67 tiles moving toward me or holding a choke/objective, ammo >= 1 -> lob the super on it, then shoot ("slow then burst").
- fertilize_stand: Fertilize equipped, own zone active, hp < 60 % -> fight from inside the zone ("heal off the zone").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| super charge per hit | UltiChargeMul 94 | June 2026 notes: "106 -> 90 (4 attacks)" | [2] | low | unknown (field mapping or a later tweak; needs a charge count in the sim) |

## 6. Planner note
- super_role: zone (lingering slow area denies a lane/objective), finisher (slowed low-HP enemy cannot run). CHECKLIST has finisher only; add zone.

## 7. Gaps
- Live HP at lvl 1 (sim 3000) and live super radius / slow amount: no current source found.
- Whether a cactus stopped by a wall bursts in the sim (needs a sim measurement: shoot a wall at 3 tiles, count spikes).
- Super Dot damage per tick in the sim (measure an enemy standing 4.5 s in the zone: expect about 1800 at lvl 1 if 400/s).
- Hits to charge the super (94 in table vs 90 live).

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Spike - fandom (stored copy): attack/super text, 6 spikes, 4.33 tiles, 4.5 s, history to 13/05/22.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official, page 3 Aug 2026: Spike 490 -> 540, charge 106 -> 90, Fertilize 50 % -> 75 %.
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 - official, 31 Mar 2026: Spike 540 -> 490 (Mar 30), Pincushion falloff, Life Plant 18 -> 20 s.
4. https://seemeta.com/en/brawl-stars/balance-changes - aggregator, covers Feb-Sep 2026; same Spike entries.
5. https://www.noff.gg/brawl-stars/brawler/spike - noff (stored copy): hypercharge +20 % area, Sticky Spikes 30 %.
6. https://game8.co/games/Brawl-Stars/archives/317114 - game8 (stale, coverage ended): super 400/s lvl 1; HP 2400 (old).
7. Repo: notes/history/issue19.md, notes/issue47.md, notes/issue51.md, engine/native/loader/spawnfix.c, notes/desc_audit.md; game tables /home/user/bsrl-game/assets/csv_logic.

SUMMARY | Spike | Cactus | values confirmed=10 unconfirmed=10 | behaviours confirmed=6 single-source=3 no-source=0 | custom rules=3 (sim has=2 wrong=0 missing=0 unknown=1) | mismatches high=0 med=0 low=1 | top: super charge rate 94 in table vs 90 live (June 2026)
