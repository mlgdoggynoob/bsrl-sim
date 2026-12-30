# Clancy (codename Crab), batch 5

## 1. Identity
- Live name Clancy, codename Crab, class Damage Dealer, rarity Mythic [wiki-only: fandom (stored copy, pre-release text)].
- HP: live 3800 lvl 1 / 7600 lvl 11 (raised 3500 -> 3800 on 30 Mar 2026); sim 3800 -> match [confirmed: official Feb 2026 notes (March 30 maintenance) + table].
- Move speed: sim 720 (normal); live "normal" [wiki-only: gamewith; no number found]. [v68 table: table only, characters Crab Speed = 720 (2.4 tiles/s)]
- Playstyle: long-range shooter that powers up in 3 stages as his bullets hit enemy brawlers (tokens), then a
  close-to-mid range bullet-cone super that hits hardest at the far end of its range.

## 2. Main attack: Power Wash
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per bullet, stage 1 | 700 / 1400 | 700 (CrabWeapon1) | yes | [confirmed: official Feb 2026 "1,200 -> 1,400" + table] |
| damage per bullet, stage 2 | 750 / 1500 | 750 (CrabWeapon2) | yes | [confirmed: official Feb 2026 "1,400 -> 1,500" + table] |
| damage per bullet, stage 3 | 800 / 1600 | not on card (CrabWeapon3) | ? | [unconfirmed: tried official Feb 2026 notes (lvl 11 1600 only), CrabWeapon3 not on sim card] [v68 table: confirmed, skills CrabWeapon3 Damage = 800 (1600 at lvl 11)] |
| range | 23 -> 7.67 tiles | 23 (7.67 tiles) | yes | [confirmed: official Apr 2026 notes "25 -> 23" + table] |
| reload per ammo | 1800 ms (since Sep 2026) | 2000 ms | NO | [confirmed: official Aug 2026 notes "2,000 -> 1,800"; seemeta] |
| ammo | 3 | 3 | n/a | [unconfirmed: tried fandom, gamewith, noff; table only] [v68 table: table only, skills CrabWeapon1 MaxCharge = 3] |
| bullets per shot (stage 1 / 2 / 3) | 1 / 2 / 4 (2 forward + 2 diagonal) | 1 (ActiveTime 200/200) / 2 (400/200) / ? | 1-2 yes | [confirmed: fandom + noff agree; stage 3 count not on card] |
| stage 3 spread | 100 (was 250) | not on card | ? | [wiki-only: official Mar 30 2026 maintenance; CrabWeapon3 not on card] [v68 table: confirmed, skills CrabWeapon3 Spread = 100] |
| projectile speed | ? | 3500 | ? | [unconfirmed: tried fandom, noff, gamewith, seemeta] [v68 table: table only, projectiles_logic CrabProjectile Speed = 3500 (11.67 tiles/s)] |
| projectile radius | ? | 150 | ? | [unconfirmed: same] [v68 table: table only, projectiles_logic CrabProjectile Radius = 150 (0.5 tile)] |
| tokens to stage 2 | 5 (since Sep 2026; 6 before) | 6 in build era | NO (patch) | [confirmed: official Aug 2026 notes + seemeta] |
| tokens to stage 3 | 24 (since Sep 2026; 21 before) | 21 in build era | NO (patch) | [confirmed: official Aug 2026 notes + seemeta] |
| super charge | ? | UltiChargeMul 64 | ? | [unconfirmed: tried fandom, gamewith] [v68 table: table only, characters Crab UltiChargeMul = 64] |

**How it works**
- Straight fast bullets; stage 1 one bullet, stage 2 two bullets in a row, stage 3 adds two diagonal bullets
  [confirmed: fandom + noff]. Sim: stage 1 and 2 rows have the right volley counts (ActiveTime / MsBetweenAttacks).
- Each projectile (attack or super) that hits an enemy brawler gives a token; enough tokens move him to stage 2 and 3
  [single-source (wiki-only): fandom stored copy]. Sim: unknown, likely missing. gadget.c lists "Clancy Snappy Shooting (token counter)"
  as not doable because the host has no token counter. No host code switches the SkillChangeType=1 stages.
- He keeps his stage after he respawns [single-source (wiki-only): fandom stored copy]. Sim: unknown.
- Blocked by walls, no pierce on the main attack [single-source: no source says; the table has no pierce flag].
- Gadget Tactical Retreat: a short dash that reloads 1 ammo [confirmed: fandom + noff + table]. Sim has it
  (issue46_b34: moved 1000, ammo +1000).

## 3. Super: Torrent
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| bullets | 12 (was 16) | 2 per volley x floor(1000/150) = 12 | yes | [confirmed: official Feb 2026 notes + table] |
| damage per bullet | 600 / 1200 at far range | 600 | yes | [wiki-only: gamewith (old copy, 600) + table] [v68 table: confirmed, skills CrabUlti1 Damage = 600 (1200 at lvl 11)] |
| close-range falloff | 50 % close, 100 % at max range | DamagePercentStart 50 -> End 100 over 0-75 % of travel | yes | [confirmed: official Feb 2026 notes + table] |
| range stage 1 | ? | 17 (5.67 tiles) | ? | [unconfirmed: tried fandom, noff, gamewith] [v68 table: table only, skills CrabUlti1 CastingRange = 17 (5.67 tiles)] |
| range stage 2+ | "travels further" | 25 (8.33 tiles, CrabUlti2) | yes (shape) | [confirmed: fandom + noff say longer; table gives the number] |
| stage 3 damage bonus | +26 % (noff) or +50 % (fandom pre-release) | CustomValue 50 | ? | [unconfirmed: sources disagree; table 50 may be the bonus] [v68 table: different, skills CrabUlti3 Damage = 700 (+16.7 % over CrabUlti1 600); CustomValue 50 sits on all three ulti stages, so likely not a stage 3 bonus] |
| spread | ? | 220 | ? | [unconfirmed: unit unclear] [v68 table: table only, skills CrabUlti1 Spread = 220] |
| projectile speed / radius | ? | 3000 / 150 | ? | [unconfirmed: tried fandom, noff] [v68 table: table only, projectiles_logic CrabUltiProjectile Speed = 3000 (10 tiles/s)] |
| hypercharged | pierces and returns | CrabOverchargedUltiProjectile: pierces, boomerang | yes | [wiki-only: table + sim audit (hyper-wave4 c2: return projectile works)] |

**How it works**
- Two streams of bullets fired in a cone that spread out then close in [single-source (wiki-only): fandom stored copy]. Sim: the native
  AttackPattern 22 pattern runs; shape not checked.
- Damage grows with distance: 50 % at point blank, full damage past 75 % of the range [confirmed: official notes +
  table]. Sim: the table columns are there; whether libg applies them in the host is unknown.
- Stage 2 raises the range (5.67 -> 8.33 tiles), stage 3 adds damage [confirmed: fandom + noff]. Sim: unknown (same
  missing token counter).
- He can move while firing (CanMoveAtSameTime) [single-source: table only].
- Hypercharge: bullets pierce and fly back [single-source (wiki-only): table; sim audit shows the return hits].

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as |
|---|---|---|---|---|---|
| token stages | hits give tokens; stage 2 = 2 bullets, stage 3 = 4 bullets and longer, stronger super | stacking | farm hits early, take safe long shots at 7.67 tiles; play aggressive once stage 3 | unknown (likely missing: no token counter in the host, gadget.c) | own rule |
| super distance falloff | 50 % damage close, 100 % at >= 75 % of range | aimed shot | fire the super at 4.3-5.7 tiles (stage 1) or 6.3-8.3 tiles (stage 2+), not point blank | unknown (table has it; host not checked) | own rule (inverse of point_blank) |
| Pumping Up (SP) | full reload on enemy takedown | passive | chain fights in Showdown / Knockout | missing (Crab_unique_2 off, issue47) | own rule |
| Tactical Retreat (gadget) | dash + 1 ammo | dash | escape or close the last tile with 0 ammo | has it (issue46_b34) | dash_escape |

Rule sketches
- token stages: stage < 3 and enemy at 6-7.67 tiles and HP > 50 % -> poke with main attack ("build tokens at range").
- super distance falloff: super ready and enemy at 0.75-1.0 x super range -> super ("Torrent full damage band");
  enemy closer than 0.4 x range -> main attack instead.
- Pumping Up: ammo <= 1 and enemy HP < one volley -> finish him ("reload on takedown").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| stage system | probably stuck at stage 1 (no token counter) | 3 stages by tokens | gadget.c note + fandom | high (unverified: measure) | host bug / server-side logic |
| main attack reload | 2000 ms | 1800 ms | official Aug 2026 notes | med | patch after 68.278.1 |
| tokens for stage 2 / 3 | 6 / 21 | 5 / 24 | official Aug 2026 notes | low (moot if stages are missing) | patch after 68.278.1 |

## 6. Planner note
- super_role: finisher (high burst at its far band) and zone (cone denies a lane). Not engage: it is weak point blank.

## 7. Gaps
- Measure in the sim: does Clancy ever switch to CrabWeapon2/3 and CrabUlti2/3 after hits? Does the super's 50 -> 100 %
  falloff apply? Stage 3 numbers (CrabWeapon3, CrabUlti3) are not on the sim card.
- Live super range stage 1, stage 3 bonus (26 % or 50 %), projectile speeds, super charge per hit: no source found.

## 8. Sources
1. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 : Feb 2026 Clancy rework and Mar 30 2026 buffs (stored copy, read 2026-11-11).
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-april-2026/ : range 25 -> 23 (May 2026).
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 : reload 2000 -> 1800, tokens 5 / 24 (Sep 2026).
4. https://seemeta.com/en/brawl-stars/balance-changes : 2026 change list, agrees with 1-3.
5. https://brawlstars.fandom.com/wiki/Clancy : fandom (stored copy, pre-release text): stages, tokens, gadgets.
6. https://www.noff.gg/brawl-stars/brawler/clancy : stages, stage 3 super +26 %.
7. https://gamewith.net/brawl-stars/48055 : old copy (2025): 600 dmg, 16 super bullets; partly garbled.
8. https://metaforge.app/brawlstars/brawlers/clancy : FAILED (client error).
9. Repo: sim card Crab.md; engine/native/loader/gadget.c (token counter note, DASH_RELOAD); notes/history/issue46_b34.md; notes/issue47.md; .task-notes/hyper-wave4/c2.md.

SUMMARY | Clancy | Crab | values confirmed=10 unconfirmed=12 | behaviours confirmed=4 single-source=6 no-source=0 | custom rules=4 (sim has=1 wrong=0 missing=1 unknown=2) | mismatches high=1 med=1 low=1 | top: stage/token system likely missing in host (no token counter): stuck at stage 1
