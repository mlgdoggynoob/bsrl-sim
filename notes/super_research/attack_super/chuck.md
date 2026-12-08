# Chuck (codename Conductor), batch 17

## 1. Identity
- Live name **Chuck**, codename `Conductor`. Class: characters.csv ClassArchetype controller (the sim's class), but
  texts.csv TID_CONDUCTOR_SHORT_DESC says "DAMAGE DEALER" [confirmed: both in the game tables; they disagree].
  Rarity Mythic [unconfirmed: tried fandom (client_error); general knowledge only].
- HP: live 4400 / 8800 since 1 Sep 2026 (was 4700) [confirmed: S2 official + S1]; sim 4700.
- Move speed: S1 lists 800; table Speed 770 (2.57 tiles/s) [wiki-only: S1]. [v68 table: different, characters Conductor Speed = 770 (2.57 tiles/s); S1 lists 800; may follow the Sep/Nov 2026 reworks after v68, not stated]
- Playstyle: close-mid steam poke that pierces; throws up to 3 Posts and dashes between them (rail network) for damage,
  engage and escape. Heavily reworked on 1 Sep 2026 and again 11 Nov 2026, both after the build.

## 2. Main attack: Steam Engine
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 540 / 1080 | Damage 540 | yes | [confirmed: S1 + table] |
| damage falloff | removed 1 Sep 2026 (was 100 % near -> 50 % far) | DamagePercentStart 100, End 50 (15 %-100 % of travel) | **no** | [confirmed: S2 official + texts.csv "more damage the closer" + table] |
| range | 18 = 6 tiles (20 -> 18, 1 Sep 2026) | CastingRange 20 = 6.67 tiles | **no** | [confirmed: S2 + S1] |
| reload | 1.8 s (2000 -> 1800, 11 Nov 2026) | RechargeTime 2000 | **no** | [confirmed: S6 official + S1] |
| ammo | 3 | MaxCharge 3 | n/a | [wiki-only: table] [v68 table: table only, skills ConductorWeapon MaxCharge = 3] |
| projectile speed | 2700 (1750 -> 2700, 1 Sep 2026) | Speed 1750 (5.8 tiles/s) | **no** | [confirmed: S2 + S3] |
| width | grows | Radius 200, ScaleStart 20 -> ScaleEnd 100 | yes (text "cloud") | [wiki-only: table] [v68 table: table only, projectiles_logic ConductorProjectile Radius = 200] |
| pierce | yes | PiercesCharacters true | yes | [confirmed: texts.csv weapon desc + table] |
| super charge | auto-charge removed 1 Sep 2026 | ChargeUltiAutomatically 800 (host adds 800/4000 per s) | **no** | [confirmed: S2 + S3; host rate is a guess, env.c] |

**How it works**
- Cloud of steam fired straight, growing wider as it travels, piercing every enemy in its path; blocked by walls
  [confirmed: texts.csv + table PiercesCharacters / Scale]. Sim: libg Attack (game code).
- In the build, damage falls from 100 % to 50 % with distance; live since 1 Sep 2026 it is flat [confirmed: S2].
  Sim: has the old falloff (table) -> wrong for live.
- TravelType 1 / TravelTypeVariable 100: the cloud likely decelerates [single-source: tried texts.csv; table only].
  Sim: game code.
- Can move while shooting [single-source (wiki-only): table]. No status effect on hit [confirmed: texts.csv + table].
- In the build the super also charged by itself (5 s for a full bar by the host's guess, env.c
  "ChargeUltiAutomatically"); live: no auto charge, but every match starts with a full super and 4 super charges
  [confirmed: S2 official]. Sim: has the old auto charge.

## 3. Super: Choo-Choo! (place a Post / dash to a Post)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| post throw range | not given | ConductorUltiSpawn CastingRange 30 = 10 tiles, lobbed | n/a | [wiki-only: table] [v68 table: table only, skills ConductorUltiSpawn CastingRange = 30 (10 tiles)] |
| posts kept | 3 (SP +1) | MaxSpawns 3, UniquePropertyValue1 3 | yes | [confirmed: desc_audit SP text "+1 Post" + table] |
| post landing damage | not given | Damage 400, ConductorSignArea Radius 550 (1.83 tiles) | n/a | [wiki-only: table] [v68 table: table only, skills ConductorUltiSpawn Damage = 400 (800 at lvl 11)] |
| post landing knockback | removed 1 Sep 2026 | PushbackStrength 100 | **no** | [confirmed: S2 official] |
| dash damage | 800 / 1600 (1750 -> 800, 1 Sep 2026) | ConductorUltiCharge Damage 1750 | **no** (and dash missing) | [confirmed: S2 + S1] |
| dash speed | 3200 (3700 -> 3200) | ChargeSpeed 3700 | **no** | [confirmed: S2 + S3] |
| dash range | to nearest post in sight | CastingRange 20 (6.67 tiles), AlwaysCastAtMaxRange | n/a | [wiki-only: table + texts.csv] [v68 table: table only, skills ConductorUltiCharge CastingRange = 20 (6.67 tiles)] |
| shield while dashing | 35 % (50 -> 35, 1 Sep 2026) | UniquePropertyValue2 50 | **no** | [confirmed: S2 official; table 50 = old value] |
| super charges held | 4 baseline (1 Sep 2026); kept on death (11 Nov 2026) | not modelled | **no** | [confirmed: S2 + S6 official] |

**How it works**
- With no Post in line of sight, the super throws a Post (lobbed); landing deals 400 in a 1.83-tile area with
  knockback (knockback gone live since Sep 2026) [confirmed: texts.csv ulti desc + S2]. Sim: has it: libg never runs the
  sign's TriggerAreaEffect, superfix_items.c spawns ConductorSignArea once when the post lands [repo].
- With a Post in line of sight, the super instead dashes Chuck along the rail to the nearest Post, damaging every enemy
  he passes and with a damage shield [confirmed: texts.csv + S1 + S2]. Sim: **missing**: env.c "Chuck's dash (not in
  this host)": the secondary skill has no slot, so the super always places a post [repo env.c + hyper5/a.md].
- Gadget Ghost Train lets the dash pass walls; gadget Rerouting removes a post and refills the super (table 100 %, S1
  says 50 %) [single-source (wiki-only) each]. Sim: Ghost Train has nothing to act on (gadget.c) [repo].
- Hypercharge: unlimited dash range plus a steam trail (ConductorOverchargedArea) [confirmed: texts.csv + table].
  Sim: missing (card 308 has no reader; no dash) [repo].
- Star power Tickets Please steals ammo on dash (33 % per S1); Pit Stop slow on post placement (live text) [single-source (wiki-only)].
  Sim: no host effect (issue47).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| post network | up to 3 posts that persist; super aims at them | area (lobbed item) | set posts behind cover and near the objective early, one on the retreat path | has it (posts + landing area) | own rule |
| rail dash | dash to the nearest visible post, damaging enemies passed, with shield | dash | enemy between Chuck and a post (engage), or hp < 50 % with a post away from enemies (escape) | missing (env.c: secondary skill has no slot) | dash_escape / super_engage shape, but target is a post: own rule |
| damage falloff (build) / none (live) | steam weaker at range in the build | aimed shot | fight inside 3 tiles in the build | has it wrong (old falloff kept) | point_blank-like: own rule |
| auto super charge / full start | super refills by itself (build) or starts full with 4 charges (live) | passive | spend super freely early | has it wrong (old auto charge) | own rule |

Rule sketches:
- post_setup: no posts placed or < 3 and no enemy within 6 tiles -> throw post at cover near objective / retreat path
  ("chuck: lay rail").
- rail_engage: post in line of sight and enemy within 1 tile of the rail line and hp > 50 % -> dash ("chuck: run them over").
- rail_escape: hp < 40 % and post in sight farther from enemies -> dash ("chuck: escape by rail").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| super dash to post | missing (always places a post) | dashes along posts | env.c, texts.csv | high | host bug (secondary skill slot) |
| main attack falloff | 100 -> 50 % | flat | S2 | high | patch after 68.278.1 |
| super auto charge / full start / 4 charges | auto 800 per s (guess), 1 charge | none / full / 4 | S2 | high | patch after 68.278.1 + superfix guess |
| main attack projectile speed | 1750 | 2700 | S2 | med | patch after 68.278.1 |
| main attack range | 6.67 tiles | 6 tiles | S2 | med | patch after 68.278.1 |
| reload | 2000 | 1800 | S6 (11 Nov 2026) | med | patch after 68.278.1 |
| HP | 4700 | 4400 | S2 | med | patch after 68.278.1 |
| dash damage / speed / shield | 1750 / 3700 / 50 % | 800 / 3200 / 35 % | S2 | low (dash missing anyway) | patch after 68.278.1 |
| post landing knockback | 100 | none | S2 | low | patch after 68.278.1 |
| move speed | 770 | 800 per S1 | S1 only | low | unknown |
| super charges kept on death | n/a | kept (11 Nov 2026) | S6 | low | patch after 68.278.1 |

## 6. Planner note
- super_role: engage_dash and escape_dash (live, through posts); in the sim today only zone (post landing damage), so
  the planner should not expect a dash until the host gets one.

## 7. Gaps
- Whether the sim's post landing damage (400) and knockback match the build; super charges per use in the build
  (UniquePropertyValue1 3 may be max posts or charges).
- Shield percent mapping to UniquePropertyValue2 is inferred from the 50 -> 35 note.
- TravelType 1 meaning (deceleration?) unmeasured.

## 8. Sources
1. S1 https://seemeta.com/en/brawl-stars/brawlers/pearl (Chuck card section, stored copy) - HP 4400/8800, attack 540,
   super 800, speed 800, range 6, reload 1.8 s, SPs and gadgets (current numbers).
2. S2 https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 (dated 1 Sep 2026) - the
   Chuck rework lines (HP, auto charge, 4 charges, knockback, shield, dash damage/speed, falloff, range, projectile speed).
3. S3 https://seemeta.com/en/brawl-stars/balance-changes - same 1 Sep 2026 changes; 16 Sep 2026 Pit Stop changes.
4. Official notes Feb, Apr, June 2026: no Chuck change; Oct 2025 / June 2025 pages empty.
5. Game tables: skills.csv, projectiles_logic.csv, area_effects_logic.csv, items.csv, characters.csv, texts.csv.
6. S6 https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ (11 Nov 2026) - reload
   2000 -> 1800; super charges not lost on death.
7. Repo: env.c (Chuck's dash comment, ChargeUltiAutomatically), superfix_items.c, gadget.c, notes/issue47.md,
   desc_audit.md; /mnt/project-files/.task-notes/hyper5/a.md, hyper-wave4/c2.md.
8. FAILED: WebSearch (shared budget used up); fandom client_error.

SUMMARY | Chuck | Conductor | values confirmed=15 unconfirmed=7 | behaviours confirmed=7 single-source=3 no-source=0 | custom rules=4 (sim has=1 wrong=2 missing=1 unknown=0) | mismatches high=3 med=4 low=4 | top: super never dashes to posts in sim; host lacks the secondary skill slot
