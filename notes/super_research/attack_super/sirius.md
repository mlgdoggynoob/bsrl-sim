# Sirius (codename Shadowdemon; table display name Shadowdemon is a placeholder), batch 20

## 1. Identity
- Live name **Sirius** (TID_SHADOWDEMON = "SIRIUS"; the 100th brawler, out early 2026), codename `Shadowdemon`, class controller,
  rarity Ultra Legendary [confirmed: S4 cards.csv ultra_legendary + S2 + S1 class].
- HP: live 3400 / 6800 (lvl 1 / 11) since 28 Apr / 13 May 2026 (3700 -> 3400) [confirmed: S2 + S3 + table]; sim Hitpoints 3400.
- Move speed: live 720 since 19 Mar 2026 (770 -> 720) [confirmed: S3 + table]; sim Speed 720. S1 (stored copy) still says 770.
- Playstyle: mid-range controller who steals enemies: every 4th hit stores a shadow of the brawler hit (max 3); the super
  releases them as AI copies with 55 % damage / 60 % HP that he can send to guard an area.

## 2. Main attack: Binary Starr
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per projectile | 600 / 1200 | Damage 600 | yes | [confirmed: S1 + S2 + table] |
| projectiles per attack | 2 (Starr Bomb + Shadow Strike) | NumBulletsInOneAttack 2, Projectiles Indirect;Direct, AlternateProjectiles | yes | [confirmed: S1 + S2 + S4 text + table] |
| range | 7.33 tiles | CastingRange 22 = 7.33 | yes | [confirmed: S1 + S2 + table] |
| reload per ammo | 1.6 s | RechargeTime 1600 | yes | [confirmed: S1 + S2 + table] |
| ammo | 3 | MaxCharge 3 | yes | [confirmed: S2 + table] |
| time between the two | slowed 20 % on 19 Mar 2026 | MsBetweenAttacks 250, ActiveTime 250 | likely (post-nerf) | [wiki-only: S3 (no number)] [v68 table: table only, skills ShadowdemonWeapon MsBetweenAttacks = 250; ActiveTime 250] |
| projectile speed | 2500 | both rows Speed 2500 | yes | [confirmed: S1 + table] |
| Starr Bomb blast radius | area damage | ShadowdemonIndirectExplosion Radius 450 = 1.5 tiles | n/a | [unconfirmed: tried S1, S2] [v68 table: table only, area_effects_logic ShadowdemonIndirectExplosion Radius = 450 (1.5 tiles)] |
| Shadow Strike width | single target | Direct Radius 70 | n/a | [unconfirmed: tried S1, S2] [v68 table: table only, projectiles_logic ShadowdemonProjectileDirect Radius = 70] |
| super charge per hit | 25.05 % (4 hits) | UltiChargeMul 167 | likely | [wiki-only: S1] [v68 table: not in tables; per-hit charge is a formula result; UltiChargeMul 167 matches notes] |
| shadow collection | every 4th hit, max 3 stored | Brawler_Shadowdemon Values 4 (and 3) | yes | [confirmed: S1 + S2 + S4 text + table] |

**How it works**
- Each attack throws two projectiles at the aim point, one after the other: a Starr Bomb lobbed in an arc (over walls) that
  explodes in a 1.5-tile area, and a Shadow Strike that flies straight and hits one target [confirmed: S1 + S4 card text +
  table Indirect / Direct]. Sim: libg's attack code with both rows; has it in battle.
- **It is ranged (7.33 tiles), not melee.** Sim observation/planner facts are wrong: obs_v5.brawler_stats looks up
  `Projectiles` as one key, gets nothing for "ShadowdemonProjectileIndirect;ShadowdemonProjectileDirect", and so sets
  melee = 1, projectile speed 0, thrown 0 (also the sim card facts `"melee": true`) [confirmed: table + obs_v5.py line 568-572].
- Every 4th hit (on brawlers) stores that brawler as a shadow, at most 3 [confirmed: S1 + S2 + S4 text]. Sim: has it since
  superfix_moves.c superfix_hit_event (the hit listener is server-fired; host calls libg's handler 0xb9aad8).
- No knockback, slow or other on-hit effect in the base attack [unconfirmed: tried S1, S2]. Sim: table has none.
- Star Power The Darkest Starr (Shadow Strike hits count 2) [confirmed: S1 + S2 + S4]. Sim: missing (card off, notes/issue47.md).

## 3. Super: Shadow Summon (then Command)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| super range (command aim) | 10 tiles | CastingRange 30 = 10 | yes | [confirmed: S1 + S2 + table] |
| shadows released | all stored, max 3 | component Values (4, 3) | yes | [confirmed: S1 + S4 text] |
| shadow damage | 55 % of the brawler | trait DamageOutputReducePercent 45 | yes | [confirmed: S1 + table] |
| shadow health | 60 % since 28 Apr 2026 (was 70 %) | trait IncreaseMaxHp -40 (host: Shelly shadow 4680 at P11) | yes | [confirmed: S3 + table; S1 stored copy 70 %] |
| hypercharged shadows | 70 % damage, 85 % health | Overcharged traits 30 / -15 (host: 6630) | yes | [confirmed: S1 + table] |
| guard area | aim to give them an area | ShadowdemonMinionTarget Radius 1500 = 5 tiles, 300 s | n/a | [unconfirmed: tried S1, S2] [v68 table: table only, area_effects_logic ShadowdemonMinionTarget Radius = 1500 (5 tiles); TimeMs 300000 (300 s)] |
| summon flash | n/a | ShadowdemonMinionSummon Radius 700 (Effect, no damage) | n/a | [unconfirmed: tried S1] [v68 table: table only, area_effects_logic ShadowdemonMinionSummon Radius = 700 (2.33 tiles); Type Effect] |

**How it works**
- Pressing the super releases every stored shadow around Sirius at once; each is an AI copy of the brawler hit, with its
  attacks, 55 % damage and 60 % health [confirmed: S1 + S4 text + table traits]. Sim: has it (host d handoff: shadows summoned,
  Shelly shadow 4680 HP normal / 6630 hyper).
- After the summon the button becomes Command: tap to have the shadows return and follow, aim (10 tiles) to send them to
  guard a 5-tile area [confirmed: S1 + S2 + S4 text; radius table-only]. Sim: unknown (ShadowdemonUltiCommand / SkillChangeType
  rows are client code; shadow AI and the MinionTarget area not measured).
- With nothing stored the super does nothing (live: the client component disables it) [single-source (wiki-only): repo note on 0xb9a290].
  Sim: the component tick 0xb9a290 is not run, so the super is not disabled when empty: **wrong** (a bot can waste it).
- Shadows are removed when Sirius dies (since 19 Mar 2026) [confirmed: S3 + table/host death listener 0xb9b2e4 fired by libg].
  Sim: has it.
- Gadget A Starr is Born (summons a shadow on hit, 20 % slow 2 s) and Master of Shadows (recall, heal 25 %) [confirmed: S1 + S2 + S4].
  Sim: unknown (character action TriggerShadowClone; not checked).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| shadow collection | every 4th brawler hit stores a shadow (max 3) | stacking | keep trading at 6-7 tiles; prefer hitting the strongest enemy brawler (its shadow is the copy) | has it | own rule |
| shadow summon | releases up to 3 AI copies at 55 % dmg / 60 % HP | summon | super ready and >= 2 shadows stored, before a push or when an enemy dives; never with 0 stored | has it wrong (super not disabled with 0 stored) | own rule |
| command / guard | send shadows to hold a 5-tile area 10 tiles away | summon (aimed area) | objective / lane to hold, or shadows idle away from fights | unknown | own rule |
| lobbed Starr Bomb | half the attack goes over walls (1.5-tile blast) | aimed shot (lobbed) | enemy behind a wall within 7.33 tiles | has it | same delivery as thrower pokes; own rule here |

Rule sketches:
- collect: `enemy brawler within 7.33 tiles and shadows stored < 3 -> attack the highest-HP brawler in range ("steal a shadow")`.
- summon: `super ready and shadows stored >= 2 and (enemy within 8 tiles or team pushing) -> super ("release the shadows")`; never when stored = 0.
- guard: `shadows alive and objective / lane 5-10 tiles away -> aim command there ("shadows guard")`.

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| melee flag in obs / facts | brawler_stats melee 1, proj speed 0, thrown 0; card facts melee true | ranged 7.33 tiles (lobbed + straight) | obs_v5.py, table, S1, S2 | med (planner treats an enemy Sirius as a close-up threat; obs features wrong) | host bug (obs code reads a multi-projectile list as one key) |
| super usable with 0 shadows | not disabled (component tick 0xb9a290 skipped) | disabled until a shadow is stored | superfix_moves.c comment | med | superfix choice (tick skipped) |
| command / shadow AI | not measured | shadows guard an aimed 5-tile area or follow | S1, S4 | low | unknown |
| Darkest Starr / Dusk Runners | not run | 2x collection / +15 % shadow speed | S1, notes/issue47.md | low | host (star powers off) |

## 6. Planner note
super_role: **summon** (up to 3 AI copies of stolen enemies) + **zone** (command them to guard an area). Not a finisher; useless with 0 stored.

## 7. Gaps
- Exact order and gap of the two projectiles per attack (250 ms?) and whether both count toward the 4-hit counter separately.
- Sim: shadow AI behaviour, Command guard area, gadget A Starr is Born; whether the super fires with 0 stored and what it does.
- Live hits to super (25.05 % per hit from a stored copy, pre-nerf); search budget ran out.

## 8. Sources
1. https://liquipedia.net/brawlstars/Sirius - (stored copy, pre-nerf) 1200 per projectile, 7.33 tiles, 1.6 s, speed 2500, 25.05 % charge, 4th hit / 3 stored, super 10 tiles, shadows 55 % / 70 % (hyper 70 / 85), speed 770.
2. https://metaforge.app/brawlstars/brawlers/sirius - (stored copy, datamined) Ultra Legendary, 3400 / 6800, 600 x2, 3 ammo, 1.6 s, 7.33 / 10 tiles.
3. https://seemeta.com/en/brawl-stars/balance-changes - (fetched 2026-12-08) 19 Mar 2026: attack 20 % slower, speed 770 -> 720, gadget cd 17 -> 20 s, shadows die with owner; 28 Apr 2026: HP 3700 -> 3400, shadow HP 70 -> 60 % (13 May lists HP again).
4. Game tables of the sim build: skills.csv, characters.csv, projectiles_logic.csv, projectiles_skin.csv, traits.csv, character_components_logic.csv, area_effects_logic.csv, cards.csv, localization/texts.csv.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - (stored copy) Dusk Runners stacks with other speed boosts again (16 Sep 2026); no stat change.
6. Repo: obs_v5.py brawler_stats, roles.py, planner.py (melee use), engine/native/loader/superfix_moves.c (superfix_hit_event), notes/issue47.md; /mnt/project-files/.task-notes/hyper5/d.md, hyper-wave4/c5.md.

SUMMARY | Sirius | Shadowdemon | values confirmed=15 unconfirmed=6 | behaviours confirmed=8 single-source=1 no-source=1 | custom rules=4 (sim has=2 wrong=1 missing=0 unknown=1) | mismatches high=0 med=2 low=2 | top: obs_v5 marks Sirius melee, projectile speed 0; live ranged 7.33 tiles
