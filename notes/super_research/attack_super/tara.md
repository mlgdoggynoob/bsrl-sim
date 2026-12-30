# Tara (codename BlackHole) - attack + super research (batch 8, #96)

Build note: the tables carry Tara's June 2026 reload (1800) and the pre-Sep 1 2026 shadow pets (3400 / 800, 3000 / 400),
consistent with a build from about July 8 - Aug 4 2026 [confirmed: official notes [2][3] vs table rows].

## 1. Identity
- Live name Tara; codename BlackHole; class damage_dealer in the tables (wiki stored copy still says Fighter, the old class name); rarity Mythic [wiki-only: [1]; cards.csv BlackHole_unlock mega_epic = Mythic].
- HP: sim 3300 lvl 1 (6600 lvl 11); live 3300 [confirmed: noff [4] 3300 lvl 1 = table; wiki stored 3200 is older].
- Move speed: sim 720; live 720 [confirmed: [1] = table].
- Playstyle: long-range poke with 3 piercing cards; a lobbed gravity well that pulls a group together and blows up.

## 2. Main attack: Triple Tarot
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per card | 480 / 960 | Damage 480 | yes | [confirmed: noff [4] 3 x 480 = table] |
| cards per shot | 3 | NumBulletsInOneAttack 3 | yes | [confirmed: [1] + [4] = table] |
| range | "long" | CastingRange 24 = 8 tiles | yes (class) | [wiki-only: [1] "long"; table value] [v68 table: table only, skills BlackHoleWeapon CastingRange = 24 (8 tiles)] |
| reload | 1800 ms | RechargeTime 1800 | yes | [confirmed: [2] June 2026 "2000 to 1800" = table] |
| ammo | 3 | MaxCharge 3 | n/a | [unconfirmed: tried fandom, noff] [v68 table: table only, skills BlackHoleWeapon MaxCharge = 3] |
| spread | "slight" fan | Spread 50 (unit unclear) | n/a | [wiki-only: [1]; spread units not compared] [v68 table: table only, skills BlackHoleWeapon Spread = 50] |
| projectile speed | - | 3152 u/s (10.5 tiles/s) | n/a | [unconfirmed: tried fandom, noff] [v68 table: table only, projectiles_logic BlackHoleProjectile Speed = 3152 (10.5 tiles/s)] |
| projectile radius | - | 100 | n/a | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic BlackHoleProjectile Radius = 100] |
| hits to charge super | 12 (2020) | UltiChargeMul 70 | ? | [wiki-only: [1] 10/09/20; not re-checked] [v68 table: not in tables; Hits to charge is a formula result, not a table field; UltiChargeMul 70 matches the notes.] |

**How it works**
- Three straight cards in a slight fan; each pierces through brawlers and keeps flying to max range [confirmed: [1] + table PiercesCharacters].
  sim: has it (libg projectile flag from the table).
- Cards are stopped by walls (they pierce characters only) [single-source (wiki-only): [1]]. sim: libg default; not measured.
- No falloff; at point blank all 3 cards hit one target (1440 lvl 1), at range the fan spreads so fewer cards connect [single-source (community): [1] + guides]. sim: same table geometry.
- Piercing lets one shot hit 2+ enemies lined up, and charges the super per enemy hit [single-source (wiki-only): [1]]. sim: unknown (charge per hit not measured).

## 3. Super: Gravity
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 800 / 1600 | Damage 800 | yes | [confirmed: [1] 16/1/18 + [4] = table] |
| super range | lobbed | CastingRange 20 = 6.67 tiles, Indirect | ? | [unconfirmed: wiki stored copy says "4 tiles", which looks like the pull radius] [v68 table: table only, skills BlackHoleUlti CastingRange = 20 (6.67 tiles)] |
| pull radius | 4 tiles | BlackHoleUltiSuck Radius 1200 = 4 tiles | yes | [confirmed: [1] = table] |
| pull time | 0.7 s | Suck TimeMs 700, PushbackStrength -150 | yes | [confirmed: [1] = table] |
| explosion time | after the pull (wiki: 1.4 s) | BlackHoleUltiExplosion TimeMs 1400, damage at CustomValue 700 ms | ? | [unconfirmed: wiki "1.4 s" vs table 700 ms damage tick] [v68 table: confirmed, area_effects_logic BlackHoleUltiExplosion TimeMs = 1400 (1.4 s)] |
| explosion radius | - | 450 = 1.5 tiles | n/a | [unconfirmed: tried fandom, noff] [v68 table: table only, area_effects_logic BlackHoleUltiExplosion Radius = 450 (1.5 tiles)] |
| breaks walls | yes | DestroysEnvironment true | yes | [confirmed: [1] = table] |
| hypercharge | area +20 %, dmg +25 %, speed +24 % | OverchargeDamagePercent 5 / SpeedPercent 20 | no? | [community: noff [4]; table shows 5 / 20] [v68 table: different, characters BlackHole OverchargeDamagePercent = 5; Area +20 % matches cards BlackHole_overcharge Value 20; speed: table OverchargeSpeedPercent 20 vs live 24.] |

**How it works**
- Lobbed over walls; a gravity well pulls every enemy within 4 tiles toward its centre for 0.7 s, then explodes, damaging and breaking walls [confirmed: [1] + table rows]. sim: damage works (superfix.c re-applies the DelayedDamage area after CustomValue 700 ms; host-verified list in .task-notes); the pull (Pushback area, strength -150) is not shown measured anywhere (needs measurement).
- Pull goes through walls? not stated [unconfirmed: tried fandom, noff]. sim: unknown.
- Black Portal / Healing Shade star powers: a shadow Tara spawns with the super (attacks, or heals the closest ally) [confirmed: [1] + traits.csv Tara1 SpawnCharacterOnUlti BlackHolePet]. sim: unknown (pet rows present; not measured).
- Support From Beyond gadget: 3 weak shadows for 6 s [confirmed: [4] + notes/history/issue46_b34.md measured, retired by tick 127]. sim: has it.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another brawler's rule? |
|---|---|---|---|---|---|
| piercing card fan | 3 cards pierce brawlers | aimed shot | 2+ enemies roughly in line within 8 tiles; poke from max range | has it (table flag) | own rule |
| gravity pull + blast | pull all enemies within 4 tiles for 0.7 s, then 800 + wall break | area (lobbed) | 2+ enemies within 4 tiles of a spot, or one enemy near my team / the gas / a wall line to break | has it for damage + wall break; pull unknown | own rule (README: "pull: area super", not Gene's aimed pull; barrel_zone is a burst without pull) |
| shadow on super | summons an attacking or healing shadow | summon (star power) | super into a fight my team can follow | unknown | own rule |

Rule sketches:
- pierce_line: two enemies within 8 tiles and within 1 tile of the same aim line -> shoot along that line ("cards pierce both").
- gravity_pull: super ready, 2+ enemies within 4 tiles of a point inside 6.67 tiles, or 1 enemy + an ally within 3 tiles of it -> lob the super there, then shoot the clump ("pull then burst").
- gravity_gas: showdown, enemy within 4 tiles of a point and the gas within 2 tiles of that enemy -> pull it toward the gas ("pull into gas").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Black Portal shadow | 3400 HP / 800 dmg | 4000 / 1000 (Sep 1 2026) | [3] | low | patch after the build |
| Healing Shade shadow | 3000 HP / 400 heal | 4000 / 600 (Sep 1 2026) | [3] | low | patch after the build |
| super pull | not shown measured | 4-tile pull, 0.7 s | [1] | med (if missing; unconfirmed) | unknown: Pushback area may be refused by libg's area type gate (superfix_status.c names the gate); needs measurement |

## 6. Planner note
- super_role: zone (pull + blast on a group or a choke), utility (breaks walls, pulls an enemy out of cover), finisher (800 burst + follow-up). CHECKLIST has finisher, zone; barrel_zone? fits only for the burst part.

## 7. Gaps
- Whether the sim's BlackHoleUltiSuck pull moves enemies at all (measure an enemy 3 tiles from the landing point).
- Live super cast range (table 6.67 tiles), explosion radius (table 1.5 tiles) and timing (table: damage 0.7 s after landing).
- Hypercharge numbers (noff +25 % damage vs table 5 %): may be a different field; not compared further.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Tara - fandom (stored copy): attack/super text, 4-tile pull, 0.7 s, breaks walls, history to 15/12/20.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official, page 3 Aug 2026: reload 2000 -> 1800.
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official, 1 Sep 2026: shadow pets buffed.
4. https://www.noff.gg/brawl-stars/brawler/tara - noff (stored copy, 22 Oct 2026): HP 3300, 3 x 480, super 800, hypercharge.
5. https://seemeta.com/en/brawl-stars/balance-changes - aggregator, Feb-Sep 2026 entries (same Tara changes).
6. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026: no Tara change.
7. Repo: engine/native/loader/superfix.c, superfix_status.c; notes/history/issue46.md, history/issue46_b34.md, super_research/README.md; .task-notes host-verified list; game tables.

SUMMARY | Tara | BlackHole | values confirmed=9 unconfirmed=11 | behaviours confirmed=4 single-source=3 no-source=1 | custom rules=3 (sim has=2 wrong=0 missing=0 unknown=1) | mismatches high=0 med=1 low=2 | top: super pull not shown to work in the sim (needs measurement)
