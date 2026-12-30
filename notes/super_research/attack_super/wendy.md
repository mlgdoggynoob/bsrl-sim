# Wendy (codename FutureGirl), batch 16

## 1. Identity
- Live name **Wendy** (the table name is the real one: texts.csv TID_FUTURE_GIRL = "WENDY"), codename `FutureGirl`, class
  support, rarity Mythic [confirmed: S1 + S3 + cards.csv mega_epic]. Released in Early Access on 13 Aug 2026 (Windstock
  season), Starr Road from 24 Aug [wiki-only: S1]. The sim build holds her launch kit (brawler_early_access.csv row). [v68 table: not in tables; Starr Road release date; no release-date field in the game tables.]
- HP: launch 2000 / 4000 (lvl 1 / 11) [confirmed: S2 + S3 + table]; since 16 Sep 2026 2500 / 5000 [confirmed: S4 + S5 + S6].
  Sim 2000.
- Move speed: 770, fast [confirmed: S3 + table]; sim Speed 770 (2.57 tiles/s).
- Playstyle: shield support: a wide blast that shields herself (and a teammate it passes), a big spawn shield, and a dome
  generator that takes most of the damage her team takes inside it.

## 2. Main attack: Blow Dryer
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1100 / 2200 at launch; 1000 / 2000 listed in Sep 2026 | Damage 1100 | yes at launch | [confirmed: S2 + S3 + table]; later value [community: S6] [v68 table: different, skills FutureGirlWeapon Damage = 1100; tag is on the Sep 2026 value 1000, after v68; launch 1100 matches table] |
| range | 8 tiles | CastingRange 24 = 8 | yes | [confirmed: S3 + table] |
| reload per ammo | 1.45 s | RechargeTime 1450 | yes | [confirmed: S3 + table] |
| ammo | n/a | MaxCharge 3 | n/a | [unconfirmed: tried S1, S2, S3] [v68 table: table only, skills FutureGirlWeapon MaxCharge = 3] |
| projectile speed | 4000 | Speed 4000 | yes | [confirmed: S3 + table] |
| blast width | "wide" | Radius 250 (0.83 tiles) | n/a | [unconfirmed: tried S1, S2, S3] [v68 table: table only, projectiles_logic FutureGirlProjectile Radius = 250 (0.83 tiles)] |
| shield to self on hit | 580 / 1264 at launch; 300 / 600 since 16 Sep 2026 | trait AddConsumableShieldWhenDealingDamage Value 58 (ServerOnly) | launch likely | [confirmed: S4 + S5 + S2 + S3] |
| shield to the ally it passes | 1000 / 2000 at launch (760 / 1520 listed in Sep 2026) | action GiveConsumableShieldToAlly 1000 | yes at launch | [confirmed: S2 + S3 + character_actions.csv] |
| ally shield decay | 10 % a second | no column | n/a | [wiki-only: S3] [v68 table: not in tables; no decay field in character_actions FutureGirlGiveConsumableShield (value 1000), traits or globals] |
| super charge | -20 % and shield-damage charge 50 -> 30 % since 1 Sep 2026 | UltiChargeMul 80 | no (after build) | [confirmed: S4 + S5] |

**How it works**
- Straight, fairly slow blast that damages the first enemy hit [confirmed: S1 + S3]. Sim: libg projectile; has it.
- Hitting an enemy gives Wendy a shield; passing a teammate gives the teammate a shield that decays [confirmed: S1 + S2 +
  S3 + texts.csv TID_FUTURE_GIRL_WEAPON_DESC]. Sim: missing (the trait is ServerOnly and OnAllyHitActions has no host code;
  no grep hit in engine/native/loader).
- No pierce, no knockback or slow on the main attack [single-source: tried S1, S3; table has no pierce flag]. Sim: same.
- Walls block the blast [unconfirmed: tried S1, S3]. Sim: client projectile code.

## 3. Super: Planet Protector
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| throw range | 5 tiles | CastingRange 15 = 5 | yes | [confirmed: S3 + table] |
| flight | lobbed, speed 1196 | Indirect, Speed 1196, ForceValidTile | yes | [confirmed: S3 + table] |
| generator HP | 3500 / 7000 at launch; 2500 / 5000 since 1 Sep 2026 | FutureGirlTurret 3500 (kept power-1 in battle) | no at lvl 11 | [confirmed: S3 + S4 + S5 + table] |
| damage absorbed | 75 % at launch; 60 % since 1 Sep 2026 | status DamagePercentRedirectToSource 75 | yes at launch | [confirmed: S1 + S3 + S4 + table] |
| dome radius | "10 tiles" (S3) | FutureGirlTurretArea Radius 2000 = 6.67 tiles | **unclear** | [wiki-only: S3] [v68 table: different, area_effects_logic FutureGirlTurretArea Radius = 2000 (6.67 tiles); S3 says 10 tiles; no patch named; table radius 6.67 tiles (13.3 diameter)] |
| who is protected | Wendy and teammates inside (brawlers only) | StatusEffectSelf + Ally, AffectOnlyHeroes | yes | [confirmed: texts.csv + table] |
| duration | until destroyed | area TimeMs 600000, MaxSpawns 1 | likely | [unconfirmed: tried S1, S3] [v68 table: table only, area_effects_logic FutureGirlTurretArea TimeMs = 600000 (600 s)] |
| hypercharge | none at the build; added later (90 % absorb, HC generator 4500 -> 3500 on 16 Sep) | no OC rows | no (after build) | [confirmed: S5 + S4 + table] |

**How it works**
- Lobbed over walls; lands as a stationary generator with its own HP that enemies can shoot [confirmed: S3 + table].
  Sim: has it (summon spawns; hyper-notes "Wendy's super works"; superfix_summon_area gives it its area).
- While it stands, Wendy and teammates in the dome take 75 % less damage; the blocked part drains the generator's HP
  [confirmed: S1 + S3 + texts.csv + table DamagePercentRedirectToSource 75]. Sim: missing (notes/issue19-final.md: the column
  is stored with no effect), so the dome protects nobody.
- Star Power Slowing Shield slows enemies inside; Solar Shield adds HP [confirmed: texts.csv + S1]. Sim: Solar Shield read by
  libg (star_audit LIVE, issue47.md); slow missing (trait_star_power not measured).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| shield dome | -75 % (now -60 %) damage for allies inside, generator soaks it | summon (area) | before a team fight or while a mate is low: drop it 1-3 tiles behind the line, fight inside 6.67 tiles of it | missing (redirect not applied) | own rule |
| shield on hit | self shield per enemy hit; ally shield when the blast passes a mate | aimed shot | poke every reload; shoot through a mate in front that is taking damage | missing | own rule |
| spawn shield | starts with a shield of 100 % (now 40 %) of max HP | passive | play forward early in a life, retreat once it is gone | missing (ServerOnly trait) | own rule |
| shield damage charges super | super charges while her shield is hit | passive | trade while the shield is up | missing | own rule |
| water walking | moves over water | passive | water maps: escape over water | unknown | own rule |

Rule sketches:
- dome: `super ready and (2+ allies within 5 tiles of me and an enemy within 9 tiles) or a mate < 50 % -> drop generator 2 tiles behind us ("shield dome")`.
- dome hold: `generator alive -> stay within 6 tiles of it while trading ("inside the dome")`.
- ally shield: `mate between me and an enemy within 8 tiles and mate hp < 70 % -> fire through the mate ("shield the mate")`.
- spawn shield: `shield > 0 -> push to 6-8 tiles; shield 0 and hp < 60 % -> back off ("spend the shield first")`.

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| dome damage reduction | none (generator is only a target) | 75 % at the build, 60 % now, drained from the generator | S1, S3, S4, notes/issue19-final.md | high | host bug (DamagePercentRedirectToSource has no effect) |
| self / ally / spawn shields | none | shield on hit, ally shield, 40-100 % spawn shield | S2, S3, S4, texts.csv | high | host (ServerOnly traits, no host code) |
| base HP | 2000 | 2500 since 16 Sep 2026 | S4, S5 | med | patch after 68.278.1 |
| generator HP | 3500 (power-1 kept) | 7000 at the build lvl 11; 5000 since 1 Sep | S3, S4 | med | host bug (summon HP not scaled) + patch |
| hypercharge | none | added after the build | S5 | low | patch after 68.278.1 |
| water walking | unknown | yes | S1, S3 | low | unknown |

## 6. Planner note
super_role: **shield** (team damage reduction zone) + **summon** (the generator); in the sim, until the redirect is built,
it behaves as a decoy summon only.

## 7. Gaps
- Unit of the self-shield trait (Value 58) vs live 580 / 1264; live ammo, blast width, dome radius (table 6.67 vs a guide's 10).
- Whether the Sep 2026 damage 1000 and ally shield 760 are real changes (only one guide lists them).
- Sim: confirm in a probe that the dome reduces nothing and no shields appear.

## 8. Sources
1. https://esports.gg/guides/mobile/wendy-brawl-stars-guide-best-build/ - (stored copy) Mythic support, early access 13 Aug 2026, 75 % less damage, traits (water, super from shield damage), gadgets, star powers.
2. https://roonby.com/2026/08/14/brawl-stars-wendy-guide-abilities-gadgets-star-powers-best-modes-and-gears/ - (14 Aug 2026) lvl 11: 4000 HP, 2200 damage, self shield 1264, ally shield 2000.
3. https://www.sportsdunia.com/gaming/brawl-stars-best-wendy-build - (pre-release) speed 770, range 8, reload 1.45 s, projectile 4000, 75 %, generator 7000 at lvl 11, range 5, radius "10 tiles", ally shield decays 10 %/s.
4. https://seemeta.com/en/brawl-stars/balance-changes - (last updated 2026-12-07) 1 Sep 2026: super charge -20 %, shield-damage charge 50 -> 30 %, generator 3500 -> 2500, 75 -> 60 %; 16 Sep: HP 2000 -> 2500, spawn shield 100 -> 40 %, attack shield 580 -> 300, Solar Shield 1000 -> 600, HC generator 4500 -> 3500.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official notes posted 1 Sep 2026: same lines, new Hypercharge (90 % absorb).
6. https://clutchpoints.com/gaming/brawl-stars-wendy-guide - (Sep 2026 values) 2500 / 5000 HP, 1000 / 2000 damage, shield 300 / 600, ally 760 / 1520.
7. Game tables: characters.csv, skills.csv, projectiles_logic.csv, area_effects_logic.csv, status_effects_logic.csv, traits.csv, character_actions.csv, texts.csv.
8. Repo: notes/issue19-final.md, notes/issue47.md, notes/history/issue46_b34.md, super_audit.py (no_hyper for FutureGirl), /mnt/project-files/hyper-notes.md.
9. FAILED: metaforge.app/brawlstars/brawlers/wendy, timesaver.gg Wendy guide, exitlag.com Wendy, lootbar.com Windstock (client_error).

SUMMARY | Wendy | FutureGirl | values confirmed=13 unconfirmed=5 | behaviours confirmed=5 single-source=1 no-source=1 | custom rules=5 (sim has=0 wrong=0 missing=4 unknown=1) | mismatches high=2 med=2 low=2 | top: shield dome absorbs nothing in sim; live 75 % (now 60 %)
