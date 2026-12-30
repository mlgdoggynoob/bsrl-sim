# Gene (codename HookDude) - attack and super research (batch 18)

## 1. Identity
- Live name **Gene**, codename `HookDude`, class controller, rarity Mythic [confirmed: gamewith [2] + metaforge [3];
  class also = table].
- HP: sim 3800 (lvl 11: 7600); live 3800 / 7600 [confirmed: metaforge [3] + clutchpoints level table (5 Aug 2026) [4] +
  table]. The gamewith stored copy shows 3600 (old).
- Move speed: sim 720 u/s (2.4 tiles/s); live "normal" [confirmed: gamewith [2] + metaforge [3] + table 720 = normal].
- Playstyle: mid-range controller; a slow ball that splits into a cone at the end of its range for poke, and a long
  hand (through walls) that pulls one enemy onto Gene and his team.

## 2. Main attack: Smoke Blast
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage (direct hit) | 1000 / 2000 | 1000 | yes | [confirmed] clutchpoints [4] + metaforge [3] + gamewith [2] + table |
| split pieces | 6 | ChainBullets 6 | yes | [confirmed] clutchpoints [4] + table |
| split damage per piece | 166 / 326 | HookProjectile2 not on the card | ? | [wiki-only: clutchpoints [4]] [v68 table: not in tables; HookProjectile2 has no Damage; split damage set by chain code (ExecuteChainSpecialCase 1). 166 is about 1000/6.] |
| range | 5.67 tiles | 5.67 (CastingRange 17) | yes | [confirmed] metaforge [3] + table |
| reload | 2.0 s | 2000 ms | yes | [confirmed] metaforge [3] + table |
| ammo | 3 | 3 | yes | [confirmed] metaforge [3] + table |
| projectile speed / radius | "slow" | 3200 / 150 | ? | [unconfirmed: table only; tried metaforge, clutchpoints, gamewith] [v68 table: table only, projectiles_logic HookProjectile Speed = 3200 (10.7 tiles/s)] |
| split cone | "spreads out farther" | ChainSpread 40, ChainTravelDistance 17 | ? | [unconfirmed: table only] [v68 table: table only, projectiles_logic HookProjectile ChainSpread = 40] |

**How it works**
- A single slow ball flies straight; on a hit it deals the full 1000; if it reaches the end of its range without
  hitting, it bursts into 6 smaller pieces that fly on in a cone for 166 each [confirmed: clutchpoints [4] + gamewith
  [2] + table ChainBullets 6 / ExecuteChainSpecialCase 1]. Sim: client chain-bullet code (table rows); the split piece
  damage is not on the card.
- So he does the most damage up close-mid (direct) and chips groups beyond 5.67 tiles with the split [confirmed:
  clutchpoints [4] + gamewith [2]].
- The ball and pieces stop on walls (no PassesEnvironment flag) [single-source: table only; tried clutchpoints, gamewith].

## 3. Super: Magic Hand
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| range | 7.67 tiles | 7.67 (CastingRange 23) | yes | [confirmed] metaforge [3] + table |
| damage | none (Spirit Slap adds it) | no Damage | yes | [confirmed] gamewith [2] + metaforge [3] + table |
| Spirit Slap damage | 1000 / 2000 on hit | HookDude_unique_2 off | no | [confirmed] gamewith [2] + noff [5] + clutchpoints 2000 [4] |
| pull distance | to Gene | GrapplesEnemy (no number) | ? | [unconfirmed: tried gamewith, clutchpoints, metaforge] |
| hand speed / width | not given | 3200 / Radius 200 | ? | [unconfirmed: table only] [v68 table: table only, projectiles_logic HookUltiProjectile Speed = 3200] |
| Magic Puffs heal | 288 /s (gamewith, noff) or 304 /s (metaforge) | HookDude_unique off | no | [unconfirmed: sources disagree] [v68 table: not in tables; aoe_regenerate Value 8 has no decodable heal-per-second scale; 288 / 304 per s not in tables.] |
| hypercharge (Hyper Hands) | 3 hands (one straight, two diagonal), faster pull | hyper.c type 194: Spread 150, 3 bullets | yes | [confirmed] gamewith [2] + metaforge [3] + hyper.c |

**How it works**
- A hand flies straight out to 7.67 tiles and goes through walls and obstacles (PassesEnvironment) [confirmed:
  clutchpoints "goes past obstacles" [4] + table].
- If it grabs an enemy, the enemy is pulled all the way back to Gene [confirmed: gamewith [2] + clutchpoints [4] + noff
  [5] + table GrapplesEnemy]. Sim: client GrapplesEnemy flag; no superfix / host code for Gene (the host grapple in
  superfix_moves.c is Buzz's); not in notes/history/broken_supers.md; unknown, needs a measurement.
- On the way back the pulled enemy destroys obstacles in its path; the hypercharged hands do not [single-source (wiki-only):
  clutchpoints [4]].
- It can pull spawned turrets but not Heist safes or gems [single-source (wiki-only): clutchpoints [4]].

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| split blast | a miss bursts into 6 pieces in a cone at 5.67 tiles | aimed shot (split at max range) | enemies beyond 5.67 tiles or a group behind cover: aim past them at max range | has it (client chain bullets, table ChainBullets 6) | own rule |
| magic hand pull | pulls one enemy to Gene, through walls | aimed shot (super) | a squishy or low-hp enemy 3-7.67 tiles away, Gene's team within 3 tiles with ammo, or an enemy carrying the ball / gems | unknown (client flag, not measured) | own rule (README "pull: aimed super") |
| Spirit Slap | the hand also deals 1000 (lvl 1) on hit | passive (on super) | with the pull | missing (HookDude_unique_2 off, issue47) | own rule |
| Magic Puffs | heals allies around Gene ~288 /s | passive (aura) | stay within ~3 tiles of hurt teammates | missing (HookDude_unique off, issue47) | own rule (not heal_mate: passive aura) |

Rule sketches:
- split blast: nearest enemy 5.7-8 tiles or 2+ enemies clustered there -> aim at max range toward them
  ("gene_split_poke").
- magic hand pull: super ready, target 3-7.67 tiles, target hp < 60 % or squishy, >= 1 teammate within 3 tiles with
  ammo or own ammo >= 2 -> pull ("gene_pull_pick").
- Spirit Slap: as the pull, and the target hp < Spirit Slap damage + one blast -> pull ("gene_pull_finish").
- Magic Puffs: a teammate below 70 % hp within 6 tiles and no enemy within 4 -> move within 3 tiles of it
  ("gene_puff_heal").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Spirit Slap damage | no damage | 1000 / 2000 on pull hit | gamewith [2], issue47 | low | host bug (grapple_damage values not decoded) |
| Magic Puffs heal | no heal | ~288 /s to nearby allies | gamewith [2], issue47 | low | host bug (aoe_regenerate values not decoded) |

No balance change for Gene was found in the official 2026 notes (Feb, Apr, June, Aug, Nov) [confirmed: official [6]
[7] [8]]; the only items are bug fixes (Apr 2026 CC-immunity bypass, Aug 2026 Nori's dash breaking the super).

## 6. Planner note
super_role: utility (pull a pick onto the team; through walls), secondary engage (pull and burst).

## 7. Gaps
- Split piece damage and pull distance / speed are not on the card.
- Needs sim measurement: does the host pull an enemy to Gene with GrapplesEnemy (no host code found); split piece
  damage (expected 166 at lvl 1); obstacles broken on the way back.
- Magic Puffs value: 288 vs 304 per second.

## 8. Sources
1. Repo: sim_cards/HookDude.md; notes/issue47.md, desc_audit.md, history/broken_supers.md, super_research/README.md;
   engine/native/loader/hyper.c (type 194), superfix_moves.c (Buzz-only grapple).
2. https://gamewith.net/brawl-stars/48090 - gamewith (stored copy, Nov 2026): Mythic, 1000, Spirit Slap 1000, Magic Puffs 288, hypercharge.
3. https://metaforge.app/brawlstars/brawlers/gene - metaforge (stored copy): 3800 / 7600, 5.67 tiles, 2.0 s, 3 ammo, super 7.67 tiles.
4. https://clutchpoints.com/gaming/brawl-stars-gene-guide - clutchpoints (5 Aug 2026): level table 1000 / 166 split, 6 pieces, hand passes obstacles.
5. https://www.noff.gg/brawl-stars/brawler/gene - noff (stored copy): star power texts.
6. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official: no Gene balance change (Nori bug fix, 4 Aug).
7. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ - official: CC-immunity bug fix only.
8. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ and the Feb / Aug 2026 notes - official: no Gene lines.
9. https://seemeta.com/en/brawl-stars/balance-changes - seemeta (Feb-Sep 2026): no Gene entries.

SUMMARY | Gene | HookDude | values confirmed=12 unconfirmed=6 | behaviours confirmed=4 single-source=3 no-source=0 | custom rules=4 (sim has=1 wrong=0 missing=2 unknown=1) | mismatches high=0 med=0 low=2 | top: Spirit Slap and Magic Puffs star powers do nothing in the sim
