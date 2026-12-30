# Finx (codename Chronomancer), batch 17

## 1. Identity
- Live name **Finx**, codename `Chronomancer` (texts.csv TID_CHRONOMANCER "FINX"), class controller (ClassArchetype
  controller; no short-desc text in this build) [wiki-only: table]. Rarity Mythic [unconfirmed: tried fandom
  (client_error), brawlify (client_error); general knowledge only].
- HP: table 3700 (7400 at lvl 11 by the formula) [unconfirmed: tried fandom, brawlify, S1 (no Finx card)]; sim 3700. [v68 table: table only, characters Chronomancer Hitpoints = 3700]
- Move speed: table 770 (2.57 tiles/s) [unconfirmed: same]; sim 770. [v68 table: table only, characters Chronomancer Speed = 770 (2.57 tiles/s)]
- Playstyle: long-range 3-shot poke; the Super is a zone that slows enemy shots and speeds and buffs his team's shots.
  No official core balance change found from Feb to Nov 2026 (only a Brawl Arena reload line), so the table is likely live.

## 2. Main attack: Chronocast
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| projectiles per shot | 3 | NumBulletsInOneAttack 3, AttackPattern 23 | yes | [confirmed: texts.csv TID_CHRONOMANCER_WEAPON_DESC + table] |
| center damage | not found on the web | Damage 900 (-> 1800 lvl 11) | n/a | [unconfirmed: tried fandom, brawlify, S1] [v68 table: table only, skills ChronomancerWeapon Damage = 900 (1800 lvl 11)] |
| side damage | 50 % of center | ChronomancerProjectileSecondary (450 if 50 %) | yes (text) | [confirmed: texts.csv "outer ones dealing 50%" + table second projectile] |
| range | "long range" | CastingRange 25 = 8.33 tiles | yes (text) | [confirmed: texts.csv + table] |
| reload | not found | RechargeTime 1300 | n/a | [unconfirmed: tried fandom, brawlify] [v68 table: table only, skills ChronomancerWeapon RechargeTime = 1300] |
| ammo | 3 | MaxCharge 3 | n/a | [wiki-only: table] [v68 table: table only, skills ChronomancerWeapon MaxCharge = 3] |
| projectile speed | not found | Speed 3000 (10 tiles/s), both projectiles | n/a | [wiki-only: table] [v68 table: table only, projectiles_logic ChronomancerProjectile Speed = 3000 (10 tiles/s)] |
| width | center wider | Radius 100 center, 60 sides | n/a | [wiki-only: table] [v68 table: table only, projectiles_logic ChronomancerProjectile Radius = 100] |
| super charge | slow | UltiChargeMul 50 | n/a | [wiki-only: table] [v68 table: table only, characters Chronomancer UltiChargeMul = 50] |
| Brawl Arena reload scaling 200 -> 300 | arena only | n/a | n/a | [wiki-only: S3 official, mode-only] [v68 table: confirmed, characters Chronomancer ArenaOverrideReloadBuff = 300] |

**How it works**
- Three straight long-range projectiles fired together, a stronger center and two weaker sides, each stopped by the
  first enemy or wall [confirmed: texts.csv + table]. Sim: libg Attack, AttackPattern 23 (game code).
- **Ranged, not melee**: the weapon lists two projectiles ("ChronomancerProjectile;ChronomancerProjectileSecondary"), so
  obs_v5.brawler_stats looks up the joined string, finds no projectile row and sets melee = 1, projectile speed 0
  [confirmed: repo obs_v5.py brawler_stats + sim card facts melee true]. The battle itself uses both rows (game code).
- Can move while shooting [single-source (wiki-only): table]. No status on hit by default [confirmed: texts.csv + table].
- Gadget Stasis shot: next shots freeze the target 2 s (immune to damage too); host has it (issue46: "Finx stasis 40
  ticks", gadget.c) [confirmed: desc_audit + repo log].
- Star power reload debuff (25 % for 6 s per desc_audit values 25/60) and Time Warp duration star power: not in the host
  (issue47 "no data-only hook") [single-source (wiki-only): desc_audit].

## 3. Super: Time Warp
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| throw range | not found | CastingRange 22 = 7.33 tiles, lobbed (Indirect, Gravity 300) | n/a | [unconfirmed: tried fandom, brawlify] [v68 table: table only, skills ChronomancerUlti CastingRange = 22 (7.33 tiles)] |
| area radius | not found | ChronomancerUltiTimebend Radius 900 = 3 tiles | n/a | [wiki-only: table] [v68 table: table only, area_effects_logic ChronomancerUltiTimebend Radius = 900 (3 tiles)] |
| duration | not found | TimeMs 7000 | n/a | [wiki-only: table] [v68 table: table only, area_effects_logic ChronomancerUltiTimebend TimeMs = 7000] |
| enemy projectile speed | decreased | SpeedReducePercent 70 | yes (text) | [confirmed: texts.csv ulti desc + table] |
| ally / own projectile speed | increased | SpeedBoostPercent 30 | yes (text) | [confirmed: texts.csv + table] |
| Finx damage buff | "damage buff" | DamageBoostPercent 25 (self status) | yes (text) | [confirmed: texts.csv + table] |
| damage dealt | none | no Damage | yes | [confirmed: texts.csv + table] |
| hypercharge | 2nd warp follows Finx | OverchargedAreaEffectObject, AreaEffectFollowType follow | yes | [confirmed: texts.csv + table] |

**How it works**
- Lobbed over walls to a spot up to 7.33 tiles away; a 3-tile time field stays 7 s [single-source (wiki-only): table]. Sim: area spawns
  (hyper-wave4/c3: "audit 2 areas"; super audit "works") [single-source (community): repo notes].
- Acts on projectiles inside the field, not on characters (AffectProjectiles, IgnoreCharacters): enemy shots crossing it
  slow by 70 %, allied and Finx's shots speed up 30 %, and Finx's shots get +25 % damage [confirmed: texts.csv + table].
  Sim: superfix_status.c skips IgnoreCharacters areas ("it slows projectiles"), so the projectile effect is left to
  libg; not measured (sim: unknown).
- Hypercharge: an extra field follows Finx; host shows it on Finx each sample while he walks (hyper-wave4/c3: works)
  [single-source (community): repo notes].
- Gadget rewind (back to position and ammo of 3 s ago) [single-source (wiki-only): desc_audit]; sim: not checked here.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| time field | 3-tile zone, 7 s: enemy shots -70 % speed, own team +30 % speed, Finx +25 % dmg | area (lobbed) | between own team and enemy shooters in a ranged trade (enemies 5-9 tiles), or on top of self/team when pushing an objective; good vs snipers and throwers in lanes | unknown (area spawns; projectile effect not measured) | own rule |
| 3-shot spread | center full, sides half | aimed shot | 6-8.33 tiles: aim center; groups: sides add chip | has it (game code) | own rule |
| stasis gadget | 2 s freeze but target immune | aimed shot | to stop an enemy super or hold an enemy for a teammate's zone, not for burst | has it (issue46 log) | own rule |

Rule sketches:
- warp_trade: super ready and >= 1 enemy shooter 5-9 tiles away and team in a ranged trade -> throw warp midway
  between self and enemy ("finx: slow their shots").
- warp_push: super ready and objective within 7 tiles and >= 2 mates near -> throw warp on own push line
  ("finx: buff the push").
- stasis_cancel: gadget ready and enemy within 8 tiles starts a super / dash -> stasis shot ("finx: freeze it").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| obs melee flag / projectile speed | melee = 1, proj speed 0 | ranged 8.33 tiles, 3000 speed | obs_v5.py + texts.csv | high (the policy sees a melee brawler) | host/obs bug (two-projectile weapon string) |
| time field effect on projectiles | not measured | -70 % enemy, +30 % own, +25 % dmg | texts.csv + table | unknown | needs sim measurement |

## 6. Planner note
- super_role: zone (projectile-slowing field) and utility (team shot speed / damage buff).

## 7. Gaps
- No live numbers reached for damage, reload, HP, range, field radius or duration (fandom / brawlify failed, search
  budget used up); only the table and in-game texts.
- Sim measurement needed: enemy projectile speed inside the field, Finx's +25 % damage, side projectile damage (450?).

## 8. Sources
1. S1 https://seemeta.com/en/brawl-stars/brawlers/pearl - no Finx card (tier list only: C, 49.0 % win rate).
2. S2 https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 (1 Sep 2026) - no Finx change.
3. S3 https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ (page dated 12 May 2026) - Brawl
   Arena only: reload 200 -> 300.
4. https://seemeta.com/en/brawl-stars/balance-changes - no Finx change listed; official Feb, June, Nov 2026 notes: none.
5. Game tables: skills.csv, projectiles_logic.csv, area_effects_logic.csv, status_effects_logic.csv, characters.csv,
   localization/texts.csv.
6. Repo: obs_v5.py brawler_stats, superfix_status.c, gadget.c, notes/history/issue46.md, issue47.md, desc_audit.md;
   /mnt/project-files/.task-notes/hyper-wave4/c3.md.
7. FAILED: https://brawlstars.fandom.com/wiki/Finx (client_error); https://brawlify.com/brawlers/detail/Finx
   (client_error); https://www.noff.gg/brawl-stars/brawler/finx (client_error); WebSearch budget used up.

SUMMARY | Finx | Chronomancer | values confirmed=8 unconfirmed=14 | behaviours confirmed=5 single-source=4 no-source=0 | custom rules=3 (sim has=2 wrong=0 missing=0 unknown=1) | mismatches high=1 med=0 low=0 | top: obs marks Finx melee with projectile speed 0; attack is ranged
