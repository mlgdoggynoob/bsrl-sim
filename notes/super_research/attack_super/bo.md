# Bo (codename BowDude), batch 17

## 1. Identity
- Live name **Bo**, codename `BowDude`, class controller (texts.csv TID_BOW_DUDE_SHORT_DESC "CONTROLLER" and
  characters.csv ClassArchetype controller) [confirmed: texts.csv + table]. Rarity Epic [unconfirmed: tried fandom
  (client_error); from general knowledge only].
- HP: live 3800 / 7600 [confirmed: S1 seemeta card + table Hitpoints 3800]; sim 3800.
- Move speed: S1 lists 750; table Speed 720 (2.4 tiles/s) [wiki-only: S1; table differs, see mismatches]. [v68 table: different, characters BowDude Speed = 720 (2.4 tiles/s); S1 (seemeta) uses its own ~+4 % speed scale (bibi.md), so likely not a real change]
- Playstyle: long-range poke with a 3-arrow fan, area denial with hidden mines that knock back; Super Totem gadget
  speeds allies' super charge.

## 2. Main attack: Eagle-Eyed
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per arrow | 700 / 1400 (640 -> 700 on 1 Sep 2026) | Damage 640 | **no** | [confirmed: S2 official + S1] |
| arrows per attack | 3 ("a trio of exploding arrows") | AttackPattern 2, NumBulletsInOneAttack 1 | yes (pattern) | [confirmed: texts.csv TID_BOW_DUDE_WEAPON_DESC + table] |
| range | 8.67 tiles | CastingRange 26 = 8.67 tiles | yes | [confirmed: S1 + table] |
| reload | 1.7 s | RechargeTime 1700 | yes | [confirmed: S1 + table] |
| ammo | 3 | MaxCharge 3 | n/a | [wiki-only: table] [v68 table: table only, skills BowDudeWeapon MaxCharge = 3] |
| spread | fan | Spread 30 | n/a | [wiki-only: table] [v68 table: table only, skills BowDudeWeapon Spread = 30] |
| arrow timing | staggered | MsBetweenAttacks 200, ActiveTime 650 | n/a | [wiki-only: table] [v68 table: table only, skills BowDudeWeapon MsBetweenAttacks = 200] |
| projectile speed / width | not given | Speed 2800 (9.3 tiles/s), Radius 70 | n/a | [wiki-only: table] [v68 table: table only, projectiles_logic BowDudeProjectile Speed = 2800 (9.33 tiles/s)] |
| arrow blast radius | small; hypercharge "increased area damage radius" | BowDudeExplosion / Bo_def_atk_area Radius 300 (1 tile), hyper 400 | yes (text) | [confirmed: texts.csv TID_BOW_DUDE_BUDDY_OVERCHARGE_DIFF + table] |
| super charge per hit | not given | UltiChargeMul 74 | n/a | [unconfirmed: tried S1, S2] [v68 table: table only, characters BowDude UltiChargeMul = 74] |

**How it works**
- Three straight arrows fired one after another in a fan (AttackPattern 2, 200 ms apart), each stopped by the first
  enemy or wall [single-source (wiki-only): table; texts.csv says "trio"]. Sim: libg Attack, attack audit "works" for Bo (hyper-notes).
- Each arrow explodes on impact for a small (1-tile) area of damage, so near misses still hit [confirmed: texts.csv
  weapon + hypercharge texts + table area rows]. Sim: area row present; splash not measured separately (sim: unknown).
- Can move while shooting (CanMoveAtSameTime) [single-source (wiki-only): table]. Sim: same (game code).
- No status effect on hit [confirmed: texts.csv + table]. Sim: same.
- Observation side: obs_v5.brawler_stats reads NumBulletsInOneAttack 1, so Bo's "bullets" feature says 1 arrow, not 3
  [confirmed: repo obs_v5.py brawler_stats + table]. Low impact.

## 3. Super: Catch a Fox
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per mine | 1440 / 2880 | Damage 1440 | yes | [confirmed: S1 + table] |
| mines per super | 3 | BoxOfMines Value 3 | yes | [confirmed: texts.csv TID_BOW_DUDE_OVERCHARGE_DESC ("5 instead of 3") + table] |
| mines kept on map | hyper text implies a cap (">7 possible with hyper") | BoxOfMines Value2 6 | n/a | [unconfirmed: tried S1; table only] [v68 table: table only, items BoxOfMines Value2 = 6] |
| throw range | not given | CastingRange 26 = 8.67 tiles, lobbed (Indirect, Gravity 405) | n/a | [wiki-only: table] [v68 table: table only, skills BowDudeUlti CastingRange = 26 (8.67 tiles)] |
| trigger range | not given | Mine TriggerRangeSubTiles 3 | n/a | [wiki-only: table] [v68 table: table only, items Mine TriggerRangeSubTiles = 3] |
| arm / fuse | "explode after a short delay" | Mine Value 800, Value2 1150 (ms) | yes (text) | [confirmed: texts.csv ulti desc + table; exact meaning of 800 unconfirmed] |
| blast radius | not given | Bo_def_ulti2_area Radius 600 (2 tiles) | n/a | [wiki-only: table] [v68 table: table only, area_effects_logic Bo_def_ulti2_area Radius = 600 (2 tiles)] |
| knockback | yes | PushbackStrength 70 | yes | [confirmed: texts.csv ulti desc + table] |
| walls | not given | DestroysEnvironment true | n/a | [wiki-only: table] [v68 table: table only, area_effects_logic Bo_def_ulti2_area DestroysEnvironment = true] |
| SP Snare-a-Bear stun | 2 s | card value 40 ticks = 2 s | yes | [confirmed: S1 + desc_audit row] |

**How it works**
- Lobbed box over walls that lands and scatters 3 mines; mines hide in the ground and are invisible to enemies
  [confirmed: texts.csv ulti desc + table Indirect]. Sim: libg spawns the items; super audit "works" after the #f fix
  (hyper-notes: "Bo target now walks onto a mine after 40 ticks").
- An enemy inside the trigger range starts a fuse; the mine then explodes for 1440 in a 2-tile radius with knockback
  [confirmed: texts.csv + table]. Sim: has it, re-implemented: libg never spawns the item's TriggerAreaEffect, so
  superfix_items.c spawns Bo_def_ulti2_area when the fuse runs out [repo superfix_items.c header].
- Mine blast breaks walls per table (DestroysEnvironment) [single-source (wiki-only): table]. Sim: area flag from the table (likely same).
- Hypercharge: 5 mines that do not replace old ones, 4th arrow, bigger arrow blasts [confirmed: texts.csv]. Sim:
  hyper audit "partial (Bo)" earlier, later called an audit artifact (hyper-notes) [single-source (community): repo notes].
- Star power Snare-a-Bear: stun instead of knockback; host has it (superfix_cc.c 0xb47358, issue19) [confirmed: repo +
  S1]; Circling Eagle (bush spotting) has no host effect (issue47 "none/ui").
- Gadget Super Totem: +50 % super charge to allies in 1600-unit area; host re-implements (issue64) [confirmed: desc_audit
  + S1]. Gadget Tripwire triggers all mines after 1.5 s (desc_audit; S1 words it differently).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| hidden mines | 3 invisible traps, 1440 each, 2-tile blast, knockback | area (lobbed, persistent) | choke points, bushes, objective (gem mine, ball goal, safe), enemy path within 8.67 tiles; ahead of a retreat | has it (superfix_items.c fuse -> area) | barrel_zone-like but persistent and hidden: own rule |
| arrow splash | each arrow explodes 1 tile | aimed shot | lead targets at 6-8.67 tiles, aim at feet near walls | unknown (area row present, not measured) | own rule (aim offset only) |
| mine stun (SP) | stun 2 s instead of knockback | area | same as mines; follow up with arrows | has it (superfix_cc.c) | own rule |

Rule sketches:
- mine_zone: super ready and (objective tile or choke within 8.67 tiles) and no enemy within 3 tiles -> throw super at
  the choke / objective ("bo: mine the path").
- mine_retreat: super ready and hp < 50 % and enemy chasing within 5 tiles -> throw super between self and enemy
  ("bo: trap the chaser").
- arrow_splash: target 6-8.67 tiles near a wall -> aim at the wall-side feet ("bo: splash").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| main attack damage | 640 | 700 (1 Sep 2026) | S2 official, S1 | med | patch after 68.278.1 |
| move speed | 720 | 750 per S1 | S1 only | low | unknown (S1 may use another scale) |
| obs bullets feature | 1 | 3 arrows | obs_v5.py + texts.csv | low | units (AttackPattern not read) |

## 6. Planner note
- super_role: zone (persistent hidden mines that hold a choke or objective), utility (knockback / stun to stop a chase).

## 7. Gaps
- Mine arm time vs fuse: Value 800 / Value2 1150 meaning not confirmed; measure trigger-to-blast ticks in the sim.
- Whether mines really destroy walls live (table says yes); measure in the sim with a wall next to a mine.
- Arrow splash damage vs direct hit, and whether all 3 arrows can hit one target; measure.
- Mine cap per player (Value2 6); rarity not checked on the web (search budget ran out).

## 8. Sources
1. S1 https://seemeta.com/en/brawl-stars/brawlers/pearl (Bo card section) - stored copy, read 2026-12-08: HP 3800/7600,
   attack 700/1400, super 1440/2880, speed 750, range 8.67, reload 1.7 s, star powers, gadgets.
2. S2 https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 (dated 1 Sep 2026, stored
   copy) - Bo main attack 640 -> 700.
3. https://seemeta.com/en/brawl-stars/balance-changes - same Sep 2026 change; no other Bo change since Feb 2026.
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ and the playnews 4 Aug 2026 page
   - only a Brawl Arena NanoPower change (25 % -> 40 %), not core stats.
5. Official notes Feb 2026, Apr 2026, Nov 2026: no Bo change. Oct 2025 and June 2025 pages loaded empty ("Loading...").
6. Game tables (build 68.278.1): skills.csv, projectiles_logic.csv, area_effects_logic.csv, items.csv, characters.csv,
   localization/texts.csv.
7. Repo: obs_v5.py, superfix_items.c, superfix_cc.c, superfix_status.c, notes/history/issue19.md, issue47.md, history/issue64.md,
   notes/desc_audit.md; /mnt/project-files/hyper-notes.md.
8. FAILED: WebSearch (shared search budget used up before the first query); fandom not reachable.

SUMMARY | Bo | BowDude | values confirmed=12 unconfirmed=12 | behaviours confirmed=8 single-source=3 no-source=0 | custom rules=3 (sim has=2 wrong=0 missing=0 unknown=1) | mismatches high=0 med=1 low=2 | top: main attack damage 640 in sim vs 700 live (Sep 2026)
