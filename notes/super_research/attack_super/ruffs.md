# Ruffs (codename Ruffs; formerly "Colonel Ruffs"), batch 16

## 1. Identity
- Live name **Ruffs** (the build's texts.csv TID_RUFFS = "RUFFS"; older guides say Colonel Ruffs), codename `Ruffs`, class
  support [confirmed: S1 + texts.csv TID_RUFFS_SHORT_DESC], rarity Mythic [confirmed: S1 + cards.csv mega_epic].
- HP: live 3000 / 6000 (lvl 1 / 11) [confirmed: S1 matches sim table]; sim 3000 (power-11 6000 in battle, issue46_b34 sandbags 40 % of 6000).
- Move speed: "normal" [confirmed: S1 + S3]; sim Speed 720 (2.4 tiles/s).
- Playstyle: mid-long range poke that banks lasers off walls, and a super that both hits and drops a stat power-up for the team.

## 2. Main attack: Double-Barrel Laser
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per laser | 600 / 1200 | Damage 600 | yes | [confirmed: S1 + table] |
| lasers per shot | 2 (parallel) | NumBulletsInOneAttack 2, AttackPattern 7 | yes | [confirmed: S1 + S3 + table] |
| range | 9 tiles | CastingRange 27 = 9 | yes | [confirmed: S1 + table] |
| reload per ammo | 1.4 s | RechargeTime 1400 | yes | [confirmed: S1 + table] |
| ammo | 3 | MaxCharge 3 | yes | [confirmed: S1 + table] |
| projectile speed | n/a | Speed 3800 | n/a | [unconfirmed: tried S1, S3, S5] [v68 table: table only, projectiles_logic RuffsProjectile Speed = 3800 (12.67 tiles/s)] |
| laser width | n/a | Radius 70 (0.23 tiles) | n/a | [unconfirmed: tried S1, S3, S5] [v68 table: table only, projectiles_logic RuffsProjectile Radius = 70 (0.23 tiles)] |
| bounces | "multiple" (S1 card text), up to 3 (S5) | IsBouncing, MaxDistanceBounces 1 | unknown | [community: S5] [v68 table: different, projectiles_logic RuffsProjectile MaxDistanceBounces = 1; IsBouncing true; S5 is a community source, no patch named] |
| range added per bounce | 1 tile (S5) | DistanceAddFromBounce 500 = 1.67 tiles | **unclear** | [community: S5] [v68 table: different, projectiles_logic RuffsProjectile DistanceAddFromBounce = 500 (1.67 tiles); S5 community estimate; no patch named] |
| hits to charge super | n/a | UltiChargeMul 100 (live -20 % since 1 Sep 2026) | no (after build) | [confirmed: S4 + S2] |

**How it works**
- Two parallel straight lasers per shot; each hits the first enemy it touches, no pierce [confirmed: S1 + S5 + table].
  Sim: libg projectile code (pattern 7, 2 bullets); has it.
- Lasers bounce off walls and gain range on the bounce, so they hit enemies behind cover [confirmed: S1 card text + S3 + table
  IsBouncing]. Sim: libg bounce code reads IsBouncing / DistanceAddFromBounce; has it, bounce count not measured.
- No knockback, slow or other on-hit effect [single-source (wiki-only): S3]. Sim: same (no status on the row).
- Bushes do not stop the lasers; walls reflect rather than block [single-source (community): S5]. Sim: libg code; unknown, not measured.
- Star Power Field Promotion (max HP grows while in range of the power-up area) [confirmed: S3 + texts.csv]. Sim: missing (card off; area type IncreaseHealth 22 not done, superfix_status.c).

## 3. Super: Supply Drop
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| range | 7.67 tiles | CastingRange 23 = 7.67 | yes | [confirmed: S1 + table] |
| damage | 1000 / 2000 | Damage 1000 (host probe 2000 at P11) | yes | [confirmed: S1 + table + hyper-notes] |
| delay before the drop lands | "short delay" | RuffsSupplySpawn TimeMs 800 | likely | [community: S5] [v68 table: table only, area_effects_logic RuffsSupplySpawn TimeMs = 800 (0.8 s)] |
| damage radius | n/a | RuffsSupplyExplosion Radius 700 = 2.33 tiles | n/a | [unconfirmed: tried S1, S3, S5] [v68 table: table only, area_effects_logic RuffsSupplyExplosion Radius = 700 (2.33 tiles)] |
| knockback | yes | PushbackStrength 150 | yes | [confirmed: S5 + table] |
| power-up damage | +20 % | RuffsBuff Value 20 | yes | [confirmed: S5 + table] |
| power-up max HP | +700 | RuffsBuff Value2 700 | yes | [confirmed: S5 + table] |
| power-up duration | until death, no stacking | item, no Lifetime column | yes | [confirmed: S1 card text + S5] |
| pick-up range | n/a | TriggerRangeSubTiles 4 | n/a | [unconfirmed: tried S1, S5] [v68 table: table only, items RuffsBuff TriggerRangeSubTiles = 4] |
| hypercharge | +25 % super damage, power-up fills Hypercharge | Ruffs_overcharge 25 | yes | [confirmed: texts.csv + S1] |

**How it works**
- Targeted call-in: a marker shows the spot, the crate lands after ~0.8 s, damaging and pushing back enemies in a circle
  [confirmed: S5 + table RuffsSupplySpawn 800 ms -> RuffsSupplyExplosion]. Sim: superfix_items.c spawns the ChainAreaEffect;
  has it (host probe 2000 damage at P11).
- Lobbed, so it goes over walls; it does not break walls without Air Superiority [confirmed: S5 + texts.csv SP text].
  Sim: Indirect projectile; has it; Air Superiority missing (card off).
- The crate leaves a power-up item that Ruffs or a teammate picks up: +20 % damage and +700 max HP until death; one at a time
  [confirmed: S1 card text + S5 + items.csv]. Sim: the item spawns (superfix_items.c SpawnItem), but the host only finishes
  pick-ups of type 72 heal items; whether libg applies RuffsBuff's stats: unknown.
- Enemies cannot use the power-up [single-source (wiki-only): S5]. Sim: unknown.
- Hypercharge: +25 % damage and the power-up fully charges the picker's Hypercharge [confirmed: texts.csv + S1]. Sim: +25 %
  has it (hyper.c CT_RUFFS, probe 2625 vs 2000); hypercharge fill unknown.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| wall-bank lasers | lasers bounce and extend range off walls | aimed shot (bounce) | enemy behind a wall within ~9 tiles, a wall 2-5 tiles away at an angle | has it (not measured) | own rule |
| supply power-up | +20 % damage, +700 max HP for the picker | summon (item) via area | early in the fight: drop next to a mate (or self) not in contact, then pick it | unknown (pick-up effect) | own rule |
| drop strike | 2.33-tile hit + knockback after 0.8 s | area (delayed) | enemy slowed / standing / low hp within 7.67 tiles | has it | barrel_zone (lobbed area super, already assigned in roles.py) |

Rule sketches:
- bank shot: `no line of sight to an enemy within 9 tiles and a wall face reflects onto it -> aim at the wall ("bank the laser")`.
- power-up: `super ready and no buffed mate and a mate within 7 tiles not in contact -> drop at the mate, mate walks over it ("supply drop")`.

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| power-up stats on pick-up | item spawns; effect not confirmed | +20 % damage, +700 max HP | S5, items.csv, superfix_items.c | med (unknown) | unknown (pick-up of non-72 items not modelled by the host) |
| super charge rate | UltiChargeMul 100 | -20 % since 1 Sep 2026 | S2, S4 | low | patch after 68.278.1 |
| Field Promotion / Air Superiority | not run | max-HP area / wall-breaking bomb | texts.csv, notes/issue47.md | low | host (star powers off) |

## 6. Planner note
super_role: **finisher** (2.33-tile hit with knockback) + **utility** (team power-up). The drop is mostly used for the buff,
so prefer placing it near a mate over saving it to finish.

## 7. Gaps
- Does a picked RuffsBuff raise damage and max HP in the sim? Needs a probe (pick-up, then one shot and the max HP).
- Bounce count and range added per bounce (table 1 bounce adding 500 u vs a 2021 guide's 3 bounces x 1 tile).
- Live super radius and laser width; current hits to super.

## 8. Sources
1. https://metaforge.app/brawlstars/brawlers/ruffs - (stored copy) Mythic support, 3000 / 6000 HP, 600 x 2, 9 tiles, 1.4 s, 3 ammo, super 1000, 7.67 tiles, hypercharge text.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official notes posted 1 Sep 2026: Ruffs super charge rate -20 %.
3. https://game8.co/games/Brawl-Stars/archives/317349 - (stored copy, old) 2 x 500, bounces "multiple times", power-up text.
4. https://seemeta.com/en/brawl-stars/balance-changes - (last updated 2026-12-07) Feb 2026 Field Promotion 30 -> 40, sandbags 35 -> 40 %; Jun 2026 HC rate 40 -> 35; 1 Sep 2026 super charge -20 %.
5. https://stealthygaming.com/colonel-ruffs-super-attack-brawl-stars-explained - (stored copy, undated) +20 % damage / +700 HP, knockback, up to 3 bounces +1 tile each.
6. Game tables of the sim build: skills.csv, projectiles_logic.csv, area_effects_logic.csv, items.csv, characters.csv, texts.csv.
7. Repo: engine/native/loader/superfix_items.c, hyper.c (CT_RUFFS), notes/history/issue46_b34.md, notes/issue47.md, /mnt/project-files/.task-notes (Ruffs hyper probe 2625).
8. FAILED / not used: brawlstars.fandom.com Ruffs (no English page in search results).

SUMMARY | Ruffs | Ruffs | values confirmed=13 unconfirmed=7 | behaviours confirmed=7 single-source=3 no-source=0 | custom rules=3 (sim has=2 wrong=0 missing=0 unknown=1) | mismatches high=0 med=1 low=2 | top: power-up pick-up effect unverified in sim (+20 % dmg, +700 HP live)
