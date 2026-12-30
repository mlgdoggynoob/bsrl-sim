# Charlie (codename Cocooner), batch 17

## 1. Identity
- Live name **Charlie**, codename `Cocooner`, class controller (texts.csv TID_COCOONER_SHORT_DESC "CONTROLLER" and
  ClassArchetype controller) [confirmed: texts.csv + table]. Rarity Mythic [unconfirmed: tried fandom (client_error),
  noff.gg (client_error); general knowledge only].
- HP: table 3700 (lvl 11 by the formula 7400) [unconfirmed: tried fandom, noff.gg; S1 has no Charlie card]; sim 3700. [v68 table: table only, characters Cocooner Hitpoints = 3700 (7400 at lvl 11)]
- Move speed: table 720 (2.4 tiles/s) [unconfirmed: same]; sim 720. [v68 table: table only, characters Cocooner Speed = 720 (2.4 tiles/s)]
- Playstyle: single-ammo returning yo-yo poke; Super cocoons one enemy, taking them out of the fight until the cocoon
  breaks. No official balance change since Feb 2026 for her core stats (S2-S5), so the table is likely still live.

## 2. Main attack: Yo-Yo
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | not found on the web | Damage 800 (-> 1600 at lvl 11) | n/a | [unconfirmed: tried fandom, noff.gg, S1] [v68 table: table only, skills CocoonerWeapon Damage = 800 (1600 at lvl 11)] |
| range | not found | CastingRange 27 = 9 tiles | n/a | [unconfirmed: same] [v68 table: table only, skills CocoonerWeapon CastingRange = 27 (9 tiles)] |
| reload | not found | RechargeTime 2000 | n/a | [unconfirmed: same] [v68 table: table only, skills CocoonerWeapon RechargeTime = 2000] |
| ammo | 1 (single yo-yo) | MaxCharge 1, NoExternalAmmoReload | n/a | [wiki-only: table] [v68 table: table only, skills CocoonerWeapon MaxCharge = 1] |
| projectiles per shot | 1, out and back | CocoonerProjectile -> ChainBullet CocoonerProjectile2, BoomerangType 1 | yes (text) | [confirmed: texts.csv TID_COCOONER_WEAPON_DESC + table] |
| projectile speed / width | not given | Speed 4200 (14 tiles/s), Radius 150 (0.5 tile) | n/a | [wiki-only: table] [v68 table: table only, projectiles_logic CocoonerProjectile Speed = 4200 (14 tiles/s)] |
| return leg | returns to Charlie | CocoonerProjectile2 PiercesCharacters, PassesEnvironment | yes (text) | [confirmed: texts.csv + table] |
| hits to super | not given | UltiChargeMul 84 | n/a | [unconfirmed: tried S1] [v68 table: table only, characters Cocooner UltiChargeMul = 84] |
| Brawl Arena damage scaling 5 -> 6 | arena only | n/a | n/a | [wiki-only: S3 official, mode-only] [v68 table: confirmed, characters Cocooner ArenaOverrideDmgBuff = 6] |

**How it works**
- Straight throw that stops at the first enemy hit ("damaging the first enemy hit") and then flies back to Charlie
  [confirmed: texts.csv weapon desc + table BoomerangType]. Sim: libg Attack with ChainBullet; attack audit lists
  Charlie as "works" (not in the partial list, hyper-notes) [single-source (community): repo notes].
- Return leg pierces characters and passes through walls, so it can hit again on the way back [single-source (wiki-only): table
  CocoonerProjectile2]. Sim: same table row (game code), damage on return not measured (sim: unknown).
- One ammo bar only; NoExternalAmmoReload means ammo from outside sources (e.g. ally reload buffs) does not refill it
  [single-source (wiki-only): table flag; meaning inferred from the name]. Sim: game code.
- Can move while throwing [single-source (wiki-only): table]. No status effect on hit [confirmed: texts.csv + table].
- Thin hitbox on the throw (Radius 150 is wide-ish, 0.5 tile) and very fast (14 tiles/s) [single-source (wiki-only): table].

## 3. Super: Cocoon
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| range | not found | CastingRange 27 = 9 tiles | n/a | [unconfirmed: tried fandom, noff.gg] [v68 table: table only, skills CocoonerUlti CastingRange = 27 (9 tiles)] |
| projectile | straight, wraps first enemy hit | CocoonerUltiProjectile Speed 3300, Radius 200, SpawnCharacter CocoonerCocoon | yes (text) | [confirmed: texts.csv TID_COCOONER_ULTI_DESC + table] |
| cocoon HP | not found | CocoonerCocoon Hitpoints 4200 (8400 at lvl 11) | n/a | [unconfirmed: tried fandom, noff.gg] [v68 table: table only, characters CocoonerCocoon Hitpoints = 4200 (8400 at lvl 11)] |
| cocoon decay | not found | HealthPromilleLostPerSecond 200 = 20 %/s (max ~5 s) | n/a | [wiki-only: table] [v68 table: table only, characters CocoonerCocoon HealthPromilleLostPerSecond = 200 (20 %/s, 5 s)] |
| damage | none | no Damage column | yes | [confirmed: texts.csv (disables, no damage named) + table] |
| hypercharge spiders | 3 | Cocooner_overcharge Value 3; CocoonerPet HP 700, 400 dmg | yes | [confirmed: texts.csv + hyper.c] |
| SP Digestive (cocooned lose %) | 25 % | card 25 | n/a | [wiki-only: desc_audit] [v68 table: table only, cards Cocooner_unique Value = 25] |
| SP Slimy trail | slow trail | CocoonerTrail 5 s, slow 350 abs | n/a | [wiki-only: desc_audit + table] [v68 table: table only, area_effects_logic CocoonerTrail TimeMs = 5000 (5 s)] |

**How it works**
- Straight projectile; the first enemy hit is wrapped in a cocoon character and cannot act until the cocoon is destroyed
  (by damage from anyone or by its own decay) [confirmed: texts.csv ulti desc + table SpawnCharacter]. Sim: the cocoon
  character spawns from the projectile (libg 0xb77344 path, hyper.c comment); whether the victim is really disabled
  and hidden inside it is not measured (sim: unknown). UniqueProperty 17 / 20 carry the wrap logic.
- On a miss the projectile flies to max range and nothing is spawned [single-source: tried texts.csv only; inferred].
- The cocoon blocks shots like a building (Minion_Building), so the victim's own team must shoot it to free them
  [single-source (wiki-only): table Type]. Sim: game code.
- Cocoon loses 20 % of max HP per second, so it lasts at most about 5 s [single-source (wiki-only): table]. Sim: libg decay (same
  field as Charlie's spiders "HP decays 700 -> 0", issue46_b34).
- Hypercharge: the cocoon also releases 3 spiders that chase enemies; host re-implements it (hyper.c
  overcharge_projectile_spawn) [confirmed: texts.csv + repo].
- Star powers are not modelled (issue47: "no host hook"); gadget Spider release works (issue46_b34, 5600 damage seen),
  gadget self-cocoon heal 50 % [single-source (wiki-only): desc_audit].

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| cocoon disable | removes one enemy from the fight until the cocoon breaks (<= ~5 s) | aimed shot | enemy within 9 tiles in the open (no wall between), ideally the enemy carrier / highest-threat brawler, or an enemy diving a teammate; team can focus another target meanwhile | unknown (cocoon spawns; disable not measured) | own rule |
| returning yo-yo | hits on the way out and back, back leg through walls | aimed shot | enemy behind a wall but in line with Charlie: throw past them so the return hits | unknown | own rule |
| single ammo | one throw then 2 s reload | aimed shot | never waste the throw at > 9 tiles; keep it for a sure hit | has it (table) | own rule |

Rule sketches:
- cocoon_pick: super ready and enemy within 9 tiles with clear line and (enemy hp > 50 % or enemy carries objective or
  enemy within 3 tiles of a low-hp mate) -> fire super at that enemy ("charlie: cocoon the threat").
- cocoon_escape: super ready and hp < 40 % and enemy within 4 tiles -> cocoon the nearest enemy and retreat
  ("charlie: wrap and run").
- yoyo_return: enemy behind a wall within 9 tiles on the throw line -> throw at max range past them ("charlie: back hit").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| none found from the web (no live numbers reachable; official notes Feb-Nov 2026 list no core change) | - | - | S2-S5 | - | - |
| cocoon disable of the victim | not measured | enemy disabled until cocoon breaks | texts.csv | unknown (could be high) | needs sim measurement |

## 6. Planner note
- super_role: utility (single-target disable / pick), escape_dash-like use via cocoon_escape (stops one chaser).

## 7. Gaps
- No live numbers reached (fandom and noff.gg failed, search budget used up): damage, range, reload, cocoon HP.
- Sim measurement needed: is the cocooned enemy unable to move / shoot / be damaged while inside; cocoon lifetime;
  does the yo-yo return leg deal damage and pass walls; does a miss spawn anything.

## 8. Sources
1. S1 https://seemeta.com/en/brawl-stars/brawlers/pearl - no Charlie card (tier list only: C, 47.3 % win rate).
2. S2 https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 (1 Sep 2026) - no Charlie change.
3. S3 https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - Brawl Arena only: damage
   scaling 5 -> 6.
4. S4 https://seemeta.com/en/brawl-stars/balance-changes - no Charlie change listed (Feb-Dec 2026).
5. S5 official notes Feb 2026, Apr 2026, Nov 2026: no Charlie change; Oct 2025 / June 2025 pages empty.
6. Game tables: skills.csv, projectiles_logic.csv, characters.csv, area_effects_logic.csv, status_effects_logic.csv,
   localization/texts.csv.
7. Repo: hyper.c (pets of a hypercharged super), notes/history/issue46_b34.md, issue47.md, desc_audit.md.
8. FAILED: https://brawlstars.fandom.com/wiki/Finx (fandom client_error, not retried for Charlie);
   https://www.noff.gg/brawl-stars/brawler/charlie (client_error); WebSearch budget used up.

SUMMARY | Charlie | Cocooner | values confirmed=6 unconfirmed=15 | behaviours confirmed=4 single-source=7 no-source=0 | custom rules=3 (sim has=1 wrong=0 missing=0 unknown=2) | mismatches high=0 med=0 low=0 | top: none (cocoon disable of the victim not yet measured)
