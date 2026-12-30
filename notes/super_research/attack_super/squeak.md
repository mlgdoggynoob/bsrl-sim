# Squeak (codename StickyBomb), batch 20

## 1. Identity
- Live name **Squeak**, codename `StickyBomb`, class controller, rarity Mythic [confirmed: S4 cards.csv mega_epic + S1].
- HP: live 3800 / 7600 (lvl 1 / 11) [confirmed: S1 + table]; sim Hitpoints 3800 (power-11 hp in battle).
- Move speed: live 720 ("normal") [confirmed: S1 + table]; sim Speed 720.
- Playstyle: delayed-blast area control: sticky bombs that blow 1.15 s later in a big 2.67-tile splash, through walls; the
  super scatters six more around a point. Zones chokes and punishes enemies who stay put.

## 2. Main attack: Sticky Blomb
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1160 / 2320 | Damage 1160 (host measured 2320 at P11) | yes | [confirmed: S1 + table + .task-notes hyper5/g.md] (S2 2021: 1080) |
| range | 7.67 tiles | CastingRange 23 = 7.67 | yes | [confirmed: S1 + S2 (Windup doubles to 15.33) + table] |
| reload per ammo | 2.1 s | RechargeTime 2100 | yes | [confirmed: S1 + table] |
| ammo | 3 | MaxCharge 3 | yes | [confirmed: S1 + table] |
| projectiles per shot | 1 blob | NumBulletsInOneAttack 1 | yes | [confirmed: S4 text + table] |
| blob speed / width | n/a | Speed 4000, Radius 50 | n/a | [unconfirmed: tried S1, S2] [v68 table: table only, projectiles_logic StickyBombProjectile Speed = 4000] |
| fuse (delay) | 1.15 s | StickyBomb item Value2 1150 ms (host fuse) | yes | [confirmed: S2 + table] |
| blast radius | 2.67 tiles | StickyBombExplosion Radius 800 = 2.67 | yes | [confirmed: S2 + table] |
| hits to charge super | n/a | UltiChargeMul 88 | unknown | [unconfirmed: tried S1, S2] [v68 table: table only, characters StickyBomb UltiChargeMul = 88] |

**How it works**
- A fast straight blob that sticks to the first thing it reaches: an enemy, a wall, or the ground at the end of its range
  [confirmed: S2 + S4 card text "attach to any opponent they hit"]. Sim: libg makes and attaches the blomb on a character hit;
  stuck to a character it rides on it (host, centre: a guess). Ground / wall blombs: sim unknown.
- 1.15 s after it sticks it explodes for full damage in a 2.67-tile circle; the blast goes through walls [confirmed: S2 +
  table]. Sim: has it since superfix_items.c (client stub 0xb6e388 was a bare ret, blombs never blew; now fuse Value2 from
  the start tick, then the TriggerAreaEffect); measured 2320 on a standing target.
- If a new blob hits an enemy that already carries one, the older one blows at once (chain) [single-source (wiki-only): S2]. Sim: has it
  (the client's re-hit loop calls the blow stub, now host-implemented).
- A stuck blob moves with its carrier, so the splash lands where the carrier ends up, often among its own teammates [single-source (wiki-only): S2 "attach to targets"]. Sim: has it (blomb rides on the character).
- Several blobs can stack on the ground or a wall [single-source (wiki-only): S2]. Sim: unknown (no host fuse check for un-stuck blombs measured).
- Star Power Chain Reaction (+15 % per extra enemy in the blast) [confirmed: S1 + S4]. Sim: missing (card off, notes/issue47.md).
- Gadget Windup (next blob +50 % dmg, 2x range) [confirmed: S2 + desc_audit]. Sim: works since the blombs blow (notes/history/issue46.md).

## 3. Super: Big Blob
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| super range | 8.33 tiles | CastingRange 25 = 8.33 | yes | [confirmed: S1 + table] |
| throw | lobbed, fixed flight time, no delay on landing | StickyBombUltiProjectile Indirect, ConstantFlyTime, Speed 800 | yes | [confirmed: S2 (change 2021-08-25) + table] |
| secondary blombs | 6 | StickyBombClusterExplosion CustomValue 6 | yes | [confirmed: S1 + S2 + S4 text + table] |
| blomb travel | 6.67 tiles, hexagon pattern | BulletExplosionBulletDistance 20 = 6.67, BulletAngleOffset 45 | yes | [confirmed: S2 + table] |
| damage per blomb | 1000 / 2000 | skill Damage 1000 | yes | [confirmed: S1 + table] |
| blomb blast radius | 1.33 tiles | StickyBombUltiExplosion Radius 400 = 1.33 | yes | [confirmed: S2 + table] |
| blomb fuse | as main attack | StickyBombUlti item Value2 1150 ms | likely | [wiki-only: S2] [v68 table: confirmed, items StickyBombUlti Value2 = 1150 (1.15 s)] |
| hypercharge Bouncy Blob | blombs bounce and split once more | OverchargedUltiProjectile ChainBullets 1 + Bounce rows | yes | [confirmed: S1 + S4 text + table] |

**How it works**
- A slow lobbed blob (goes over walls) lands at the aim point and at once bursts into 6 smaller blombs that fly 6.67 tiles
  outward in a hexagon; each sticks like a main-attack blob and blows 1.15 s later for 1000 / 2000 in 1.33 tiles
  [confirmed: S2 + S4 text + table]. Sim: has it (host measured super total 5200 -> 7800 on a target once the blombs blew).
- The landing blob itself deals no damage (the cluster area is a BulletExplosion with no Damage) [single-source: tried S2; table only].
  Sim: same table.
- An enemy at the landing point can be hit by several blombs (they start at the centre) [single-source (wiki-only): S2]. Sim: client geometry.
- Star Power Super Sticky: secondary blasts slow for 4 s (StickyBombUltiSlow 80 ticks, -350 speed) [confirmed: S1 + table].
  Sim: missing (card off).
- Hypercharge: blombs bounce once and split into 12 [confirmed: S1 + S4]. Sim: has it (.task-notes/hyper-wave4/c5.md: works,
  Bounce projectiles + 12 splits).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| delayed sticky blast | 2.67-tile blast 1.15 s after sticking, through walls | aimed shot + delayed area | enemy behind a wall or in a bush within 7.67 tiles; enemy that stands still (healing, capturing, camping) | has it (stuck on a character); ground / wall blombs unknown | own rule |
| stick to the carrier | blob follows the hit enemy | aimed shot | hit the enemy nearest to its mates so the carrier brings the blast to them | has it | own rule |
| chain re-hit | 2nd blob on a carrier blows the 1st at once | stacking | enemy already carrying a blob and within range: shoot again for instant burst | has it | own rule |
| cluster super | 6 blombs in a hexagon around a point, over walls | area (lobbed) | 2+ enemies within 3 tiles of each other, or one enemy in a corner / choke / objective | has it | own rule (barrel_zone is one area, not a scatter) |

Rule sketches:
- wall bomb: `enemy within 7.67 tiles behind a wall or in a bush and ammo >= 1 -> shoot the wall / ground next to it ("blast through cover")`.
- carrier: `two enemies within 3 tiles of each other -> shoot the one closer to me ("sticky carrier")`.
- chain: `enemy carrying my blob and within 7.67 tiles -> shoot it again ("pop the blomb")`.
- super: `super ready and (2 enemies within 3 tiles of each other or an enemy on an objective / in a choke) within 8.33 tiles -> lob the super onto them ("blob the group")`.

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| blombs stuck to the ground or a wall | not measured (host fuse counts from start tick +0xd4, set on a character hit) | blow 1.15 s after landing | superfix_items.c, S2 | med (if they never blow or blow at once, the wall-bomb play changes) | unknown: host re-implementation, needs a probe |
| blomb position on its carrier | at the carrier's centre | where it hit | superfix_items.c ([guess: centre]) | low | superfix guess |
| Chain Reaction / Super Sticky | not run | +15 % per extra target / 4 s slow | S1, notes/issue47.md | low | host (star powers off) |

## 6. Planner note
super_role: **zone** (scattered delayed blasts over walls that deny an area for about 1 s) with **finisher** value against
slow or cornered targets.

## 7. Gaps
- Sim: a blob that misses (ground / wall) and the super's blombs that land without a character: do they blow after 1150 ms?
- Live balance history 2022-2026 (damage 1080 -> 1160 date); live super charge per hit; whether the landing blob deals damage.
- Search budget ran out before patch notes for Squeak could be searched.

## 8. Sources
1. https://metaforge.app/brawlstars/brawlers/squeak - (stored copy, datamined) Mythic, 3800 / 7600, 1160 / 2320, 7.67 tiles, 2.1 s, 3 ammo, super 8.33 tiles, 1000, 6 blombs, Bouncy Blob, star powers.
2. https://brawlstars.fandom.com/wiki/Squeak - (stored copy, history to 2024-05) fuse 1.15 s, blast 2.67 tiles through walls, sticks to walls / ground / targets, chain re-hit, 6 blombs 6.67 tiles 1.33 radius, fixed lob time (2021-08-25), damage 1080 (2021).
3. https://liquipedia.net/brawlstars/Squeak - failed (client_error).
4. Game tables of the sim build: skills.csv, characters.csv, projectiles_logic.csv, projectiles_skin.csv, items.csv, area_effects_logic.csv, status_effects_logic.csv, cards.csv, localization/texts.csv.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - (stored copy) only a gadget VFX line, no balance.
6. https://seemeta.com/en/brawl-stars/balance-changes - no Squeak entries (fetched 2026-12-08).
7. Repo: engine/native/loader/superfix_items.c, notes/history/issue46.md, notes/issue47.md; /mnt/project-files/.task-notes/hyper5/g.md, hyper-wave4/c5.md, hyper-notes.md.

SUMMARY | Squeak | StickyBomb | values confirmed=17 unconfirmed=3 | behaviours confirmed=7 single-source=5 no-source=0 | custom rules=4 (sim has=3 wrong=0 missing=0 unknown=1) | mismatches high=0 med=1 low=2 | top: sim fuse for blombs stuck on ground or walls is unverified
