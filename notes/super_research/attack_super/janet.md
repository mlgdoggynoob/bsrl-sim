# Janet (codename JetpackGirl), batch 22

## 1. Identity
- Live name Janet, codename JetpackGirl, class Marksman [confirmed: gamewith + table cls marksman]; rarity Mythic (was Chromatic at release, 2 May 2022) [wiki-only: gamewith].
- HP: sim 3400 lvl 1 (6800 lvl 11); metaforge (datamine) 3400 / 6800; gamewith 3200 (8 Jun 2025) [community: metaforge = table; no official note for the buff found]. [v68 table: confirmed, characters JetpackGirl Hitpoints = 3400 (6800 lvl 11)]
- Move speed: sim 720; live "normal" [unconfirmed: tried fandom, gamewith, metaforge (words only)]. [v68 table: table only, characters JetpackGirl Speed = 720 (2.4 tiles/s)]
- Playstyle: mid-range piercing wave whose spread narrows and range grows while aimed; super is a 6-7 s
  invulnerable jetpack flight dropping bombs, used to dive, scout or escape.

## 2. Main attack: High Note
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1100 / 2200 (1000 -> 1100 on 1 Sep 2026) | 1000 | NO | [confirmed: seemeta + timesaver] |
| range (unfocused) | 4 tiles, growing as she focuses | 12 -> 4 tiles | yes (base) | [community: metaforge = table; fandom "short at first, grows"] [v68 table: confirmed, skills JetpackGirlWeapon CastingRange = 12 (4 tiles)] |
| max focused range | n/a | AttackPattern 13 (focus pattern) | ? | [unconfirmed: tried fandom, gamewith, metaforge] [v68 table: table only, skills JetpackGirlWeapon AttackPattern = 13] |
| reload | 1.5 s | RechargeTime 1500 | yes | [community: metaforge = table] [v68 table: confirmed, skills JetpackGirlWeapon RechargeTime = 1500 (1.5 s)] |
| ammo | 3 | MaxCharge 3 | yes | [community: metaforge = table] [v68 table: confirmed, skills JetpackGirlWeapon MaxCharge = 3] |
| projectiles per shot | 4 (one wave) | NumBulletsInOneAttack 4, DamageOnlyWithOneProj | yes | [community: metaforge = table] [v68 table: confirmed, skills JetpackGirlWeapon NumBulletsInOneAttack = 4] |
| spread | wide, narrows while aimed | Spread 160 | ? | [wiki-only: fandom] [v68 table: table only, skills JetpackGirlWeapon Spread = 160] |
| projectile speed | +4.2 % on 31 Mar 2026 | 3650 (3500 x 1.043) | likely in table | [unconfirmed: official Feb 2026 notes give the % only] [v68 table: table only, projectiles_logic JetpackGirlProjectile Speed = 3650 (12.2 tiles/s)] |
| width | n/a | Radius 100 | ? | [unconfirmed: table only] [v68 table: table only, projectiles_logic JetpackGirlProjectile Radius = 100] |

**How it works**
- A piercing shockwave of 4 side-by-side projectiles; a target takes damage once per shot (DamageOnlyWithOneProj) [confirmed: fandom "piercing shockwave" + table PiercesCharacters]. Sim: native.
- Focus: held aim narrows the spread and extends the range; with no ammo, aiming does not change the shape [single-source (wiki-only): fandom]. Sim: AttackPattern 13 is libg's; whether the bot's aim hold is long enough to focus is unknown.
- Pierces enemies, stopped by walls [single-source: table has no wall flag; fandom silent]. Sim: native.
- Can move while shooting [single-source: table only].
- Star Power Vocal Warm Up: focuses 30 % faster [confirmed: metaforge + desc_audit Value 30]. Sim: no host hook (issue47) -> missing.
- Gadget Backstage Pass: next High Note pushes her back, even over walls, farther the more focused [confirmed: metaforge + desc_audit]. Sim: listed in gadget_check.DESC_OPEN, not checked -> unknown.
- Gadget Drop the Bass: speaker turret, 100 dmg/s (fandom 2022) / 63 % of weapon (desc_audit code), 1500 HP decaying, cooldown 20 -> 18 s on 31 Mar 2026 [confirmed: official Feb 2026 notes + seemeta for the cooldown]. Sim: works (issue46_b34: 1220 damage over 80 ticks).

## 3. Super: Crescendo (jetpack flight)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| bomb damage | 800 / 1600 | 800 | yes | [confirmed: gamewith + table] |
| bombs | 7 | 6000 / 760 -> 7 | yes | [confirmed: gamewith "7 x 800" + table] |
| bomb interval | 1 per second (2022 copy) | 760 ms | ? | [wiki-only: fandom (2022)] [v68 table: different, skills JetpackGirlUlti MsBetweenAttacks = 760 (0.76 s); live from a 2022 copy; likely older than v68] |
| flight duration | 7 s (2022 copy) | ActiveTime 6000 ms | ? | [wiki-only: fandom (2022)] [v68 table: different, skills JetpackGirlUlti ActiveTime = 6000 (6 s); live from a 2022 copy; likely older than v68] |
| bomb drop distance | short distance ahead | 7 -> 2.33 tiles | yes (likely) | [community: metaforge 2.33 = table; fandom words] [v68 table: confirmed, skills JetpackGirlUlti CastingRange = 7 (2.33 tiles)] |
| flight speed | boosted | ChargeSpeed 1400 u/s (vs 720 walk) | ? | [wiki-only: fandom] [v68 table: table only, skills JetpackGirlUlti ChargeSpeed = 1400 (4.67 tiles/s)] |
| bombs | lobbed | Indirect, Speed 1500, Gravity 20 | yes | [unconfirmed: table only] [v68 table: table only, projectiles_logic JetpackGirlUltiProjectile Speed = 1500] |
| hypercharge Magnum Opus | full movement control, +20 % speed, +5 % dmg / shield | LevitationFullControl status | ? | [community: metaforge + c3 notes] [v68 table: confirmed, characters JetpackGirl OverchargeSpeedPercent = 20] |

**How it works**
- Janet flies for several seconds at boosted speed, steering with the joystick, and drops a bomb slightly ahead of her about once a second [single-source (wiki-only): fandom (2022)]. Sim: c3 notes "walks under joystick during super"; bombs native.
- In flight she is immune to all damage except statuses / damage-over-time applied before the super [single-source (wiki-only): fandom]. Sim: JetpackGirlLevitation is left out of superfix_status (comment says FlyJump handles her, but FlyJump code covers type 19 only) -> unknown, measure.
- She flies over walls and water [single-source (wiki-only): fandom]. Sim: unknown (no flight code found for her).
- Star Power Stage View: while flying, reveals bushes around her (13 tiles in fandom) [confirmed: fandom + desc_audit]. Sim: libg reads it (issue47 "LIVE").
- Hypercharge gives full control of the flight [single-source (community): metaforge]. Sim: normal == hyper (c3 notes: control already full).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as |
|---|---|---|---|---|---|
| focus aim | hold aim to narrow spread and extend range | aimed shot | target 4+ tiles away: hold aim ~1 s before release; at < 3 tiles fire at once (wide) | unknown (libg pattern; bot hold time) | own rule |
| piercing wave | one wave hits all enemies in its path once | aimed shot | 2+ enemies roughly in a line within range | has it (native) | own rule |
| invulnerable flight | 6-7 s flight, immune, over walls, bombs every ~0.8-1 s | dash (flight) | escape at hp < 35 % with enemies within 5 tiles; dive a low-HP enemy behind walls; cross water | unknown (immunity not found in host) | super_escape (flight variant) / super_engage |
| Stage View scouting | reveals bushes while flying | passive | bush-heavy maps, Showdown | has it (libg reads it) | own rule |
| Backstage Pass recoil | knocks herself back over walls | dash (gadget) | enemy within 3 tiles and hp < 50 %, wall behind her | unknown (not checked) | dash_escape |

Rule sketches
- focus aim: enemy at 4-8 tiles and not about to reach her -> hold aim 1 s, then fire ("High Note focused").
- piercing wave: two enemies within 1 tile of the same aim line -> fire along it ("pierce both").
- Stage View: super ready and bushes within 6 tiles with no known enemies in Showdown -> fly over them only if hp > 60 % ("scout bushes").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| attack damage | 1000 | 1100 since 1 Sep 2026 | seemeta + timesaver | med | patch after 68.278.1 |
| super duration | 6000 ms | 7 s (2022 copy) | fandom (stored) | low | unknown (wiki old, table probably right) |
| HP | 3400 | 3200 (gamewith Jun 2025) | gamewith, metaforge | low | unknown (probably a later buff the table has) |
| Vocal Warm Up | not applied | 30 % faster focus | issue47 + metaforge | low (star powers off) | host missing |

## 6. Planner note
- super_role: escape_dash (long invulnerable flight over walls) and engage_dash (bombs on a target);
  utility (Stage View scouting).

## 7. Gaps
- Is Janet untouchable and able to cross walls/water during the super in the sim? Measure (would be high if not).
- Max focused range and focus time of High Note; live flight duration and bomb interval after 2022.
- Backstage Pass recoil over walls in the sim (DESC_OPEN).
- Web search budget ran out after one search; fandom pages were fetched directly.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Janet : fandom (stored copy, history to 2 May 2022): focus, pierce, flight 7 s, immunity, Stage View, Drop the Bass.
2. https://gamewith.net/brawl-stars/48079 : HP 3200, 1000, 7 x 800, Mythic, Marksman (8 Jun 2025).
3. https://metaforge.app/brawlstars/brawlers/janet : HP 3400 / 6800, 4 tiles, 1.5 s, 3 ammo, 4 projectiles, super 2.33 tiles, SPs (datamine, undated).
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 : projectile speed +4.2 %, Drop the Bass 20 -> 18 s (31 Mar 2026).
5. https://seemeta.com/en/brawl-stars/balance-changes : damage 1000 -> 1100 (1 Sep 2026) and the Mar 2026 changes.
6. https://timesaver.gg/blog/brawl-stars-september-2026-balance-changes : damage 1000 -> 1100 (1 Sep 2026).
7. Repo: sim card JetpackGirl.md; notes/history/issue46.md, history/issue46_b34.md, issue47.md, desc_audit.md; superfix_status.c, superfix_moves.c; .task-notes/hyper-wave4/c3.md.

SUMMARY | Janet | JetpackGirl | values confirmed=4 unconfirmed=17 | behaviours confirmed=5 single-source=7 no-source=0 | custom rules=5 (sim has=2 wrong=0 missing=0 unknown=3) | mismatches high=0 med=1 low=3 | top: High Note damage 1000 vs 1100 live (1 Sep 2026)
