# Brock (codename RocketGirl), batch 22

## 1. Identity
- Live name Brock, codename RocketGirl, class Marksman [unconfirmed: table only; fandom copy (2021) predates classes]; rarity Rare [unconfirmed: fandom copy says Common (2018), newer source not found].
- HP: sim 3000 lvl 1 (6000 lvl 11); metaforge (datamine) 3000 / 6000; gamewith 2700 (8 Jun 2025), game8 / fandom 2400 (older) [community: metaforge = table; no official note for the 2700 -> 3000 buffs found]. [v68 table: confirmed, characters RocketGirl Hitpoints = 3000]
- Move speed: live 720 (since 21 Mar 2018), sim 720 -> match [confirmed: fandom + table].
- Playstyle: long-range rocket poker with splash; super is a lobbed rain of 9 rockets that zones an area and breaks cover.

## 2. Main attack: Rockin' Rocket
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1160 / 2320 | 1160 | yes | [confirmed: gamewith + game8 + metaforge + table] |
| range | 9 tiles | 27 -> 9 tiles | yes | [confirmed: metaforge + table] |
| reload | 2.1 s | RechargeTime 1950 ms | NO | [community: metaforge 2.10 s + fandom 2.1 s (2017-2021); no newer source] [v68 table: different, skills RocketGirlWeapon RechargeTime = 1950; live sources are 2017-2021; no later patch named] |
| ammo | 3 (4 with Rocket No. Four) | MaxCharge 3 | yes | [confirmed: fandom + metaforge + table] |
| projectiles per shot | 1 | 1 | yes | [confirmed: fandom + table] |
| projectile speed | n/a | 2700 | ? | [unconfirmed: tried fandom, metaforge] [v68 table: table only, projectiles_logic RocketGirlProjectile Speed = 2700 (9 tiles/s)] |
| rocket width | n/a | Radius 101 | ? | [unconfirmed: table only] [v68 table: table only, projectiles_logic RocketGirlProjectile Radius = 101] |
| splash radius | 1 tile | no explosion row on the card | ? | [wiki-only: fandom (2021)] [v68 table: different, area_effects_logic RocketGirlExplosion Radius = 600 (2 tiles); RocketGirlExplosion row exists but no table row links it; projectile has AreaEffect2DamagePercent 30 only; live source 2021] |
| hits to charge super | n/a | UltiChargeMul 69, UltiChargeUltiMul 80 | ? | [unconfirmed: tried fandom, gamewith] [v68 table: table only, characters RocketGirl UltiChargeMul = 69] |

**How it works**
- One straight rocket that explodes on impact (wall, enemy or end of range), hurting enemies within about 1 tile [single-source (wiki-only): fandom (2021)]. Sim: the card shows no explosion area row -> unknown, measure.
- Fixed damage, no falloff; slow reload is the main limit [confirmed: gamewith "slow reload" + table 1950 ms]. Sim: native.
- Plain rockets do not break walls; the Rocket Fuel gadget's mega rocket does (+50 % damage, faster, bigger) [confirmed: fandom + game8 + desc_audit RocketGirl_MegaRocket "destroys terrain"]. Sim: gadget SHOT row (gadget.c); wall break not measured.
- Can move while shooting [single-source: table only].
- Star Power Rocket No. Four: 4th ammo [confirmed: fandom + gamewith + desc_audit]. Sim: no host hook (issue47) -> missing. Buffie version adds extra range for 6 s (4 -> 6 s on 8 Jul 2026) [confirmed: official June 2026 notes + seemeta]; not modelled.
- Star Power More Rockets!: +44 % rockets in Rocket Rain (gamewith); desc_audit raw Value 2050 [single-source (wiki-only): gamewith]. Sim: no host hook (issue47) -> missing.

## 3. Super: Rocket Rain
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| rockets | 9 (fixed pattern since 13 May 2020) | ActiveTime 1850 / MsBetweenAttacks 200 -> 9 | yes | [confirmed: fandom + gamewith + game8 + table] |
| damage per rocket | 1040 / 2080 | 1040 | yes | [confirmed: gamewith + game8 + table] |
| range | 8.33 tiles | 25 -> 8.33 tiles | yes | [confirmed: metaforge + table] |
| duration | 2.05 s | 1850 ms + flight | ~yes | [wiki-only: fandom (2021)] [v68 table: different, skills RocketGirlUlti ActiveTime = 1850; consistent if ~200 ms flight is added; no flight-time field (ConstantFlyTime, Speed 900)] |
| spread | "large area", fixed pattern | Spread 160, AttackPattern 9 | ? | [unconfirmed: spread unit unknown] [v68 table: table only, skills RocketGirlUlti Spread = 160] |
| rocket flight | lobbed | Indirect, Speed 900, Gravity 93, ConstantFlyTime | yes | [confirmed: fandom "fires over" + table] |
| super charge | 80 -> 70 on 16 Sep 2026 | UltiChargeUltiMul 80 (UltiChargeMul 69) | NO (old value) | [wiki-only: seemeta; which table field is unchecked] [v68 table: different, characters RocketGirl UltiChargeUltiMul = 80; live 80 -> 70 is the 16 Sep 2026 change, after v68; table equals the old 80] |
| hypercharge Rocket Barrage | 4 waves (gamewith) | 3 volleys x 7 = 21 (hyper.c 192, measured) | ? | [unconfirmed: gamewith only] [v68 table: different, cards RocketGirl_overcharge Value / Value3 = 750 ms, 7 rockets (3 volleys in ActiveTime 1850); 3 volleys derived: first immediate, then every 750 ms inside 1850 ms (hyper.c 192)] |

**How it works**
- Brock fires 9 lobbed rockets that land in a fixed pattern around the target point over ~2 s; they fly over walls [confirmed: fandom + table Indirect/AttackPattern]. Sim: native skill.
- Rockets destroy walls and bushes where they land [single-source (wiki-only): fandom]. Sim: unknown (wall break not measured).
- Brock can move during the super; rockets keep falling [single-source (wiki-only): fandom (2021)]. The table has IndirectProjectileTracksSource on the rocket, and the 8 Jul 2026 Buffies rework says "Rocket Rain now tracks his movement" (listed in the Buffies section) [single-source: official June 2026 notes (Buffie only?) + table flag]. Sim: whatever libg does with the flag; whether base Brock's rain follows him live is unknown.
- Hypercharge: extra volleys (sim 21 rockets in 3 volleys, hyper-wave4 c1 "works"); Buffie adds two side rockets at -60 % [confirmed for the sim: hyper.c + c1 notes]. Live wave count 4 (gamewith) vs sim 3 [unconfirmed]. [v68 table: different, cards RocketGirl_overcharge Value / Value3 = 750 ms, 7 rockets (3 volleys in ActiveTime 1850); same as the table row above; volley count derived from Value 750 and ActiveTime 1850]
- Gadget Rocket Laces: jump with a knockback blast on take-off and landing, 500 dmg lvl 1, 2.67 tiles; now aimable; cooldown 20 -> 22 s on 16 Sep 2026 [confirmed: fandom + desc_audit + official June 2026 notes + seemeta]. Sim: works (issue46_b34: moved 450, push 1260 u).
- Hypercharge Buffie damage 60 -> 40 % (1 Sep 2026) [confirmed: seemeta + timesaver]. Sim: Buffies not modelled.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as |
|---|---|---|---|---|---|
| Rocket Rain zone | 9 lobbed rockets over walls on an area, breaks cover | area (lobbed) | enemy behind a wall or holding a choke within 8.33 tiles; enemy in a bush; finish a low-HP target that cannot leave the area | has it (native; wall break unknown) | barrel_zone-like (lobbed area) |
| splash rocket | explodes on walls, ~1 tile splash | aimed shot | aim at the wall next to a hidden enemy; poke at 7-9 tiles | unknown (no explosion row) | own rule |
| long poke, slow reload | 9 tiles, 3 ammo, ~2 s reload | aimed shot | keep 7-9 tiles; do not dump all ammo at a dodging target | has it (reload 1950 vs 2100) | snipe_band (7-9 tiles) |
| Rocket Laces jump | knockback jump over walls | dash (gadget) | enemy within 2.5 tiles and hp < 50 %, or cross a wall to escape | has it | dash_escape |
| Rocket Fuel mega rocket | +50 % damage, breaks walls | aimed shot (gadget) | enemy behind a destructible wall in range | has it (gadget shot; wall break unmeasured) | own rule |

Rule sketches
- splash rocket: enemy hidden 1 tile behind a wall within 9 tiles -> shoot the wall tile next to it ("splash behind cover").
- Rocket Fuel: enemy behind a breakable wall within 9 tiles and gadget ready -> gadget then shoot ("open cover").
- Rocket Rain (if barrel_zone does not fit): enemy behind cover or 2+ enemies within 2 tiles of a point within 8.33 tiles -> super at that point ("rocket rain on cover").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| super charge | 80 (UltiChargeUltiMul) | 70 since 16 Sep 2026 | seemeta | low | patch after 68.278.1 |
| reload | 1950 ms | 2.1 s (metaforge, old fandom) | metaforge, fandom | low | unknown (the table may be newer) |
| HP | 3000 | 3000 (metaforge) / 2700 (gamewith Jun 2025) | metaforge, gamewith | low | unknown (probably a later buff the table has) |
| Rocket No. Four / More Rockets! | not applied | 4 ammo / +44 % rockets | issue47 + fandom + gamewith | low (star powers off) | host missing |
| hypercharge waves | 3 volleys x 7 | 4 waves (gamewith) | gamewith + c1 notes | low | unknown |

## 6. Planner note
- super_role: zone (lobbed area over walls that denies a spot for ~2 s) and finisher (9 x 1040 on a trapped target).

## 7. Gaps
- Splash radius of the basic rocket and whether the sim's rocket explodes (no area row on the card): measure.
- Whether base Rocket Rain follows Brock live (table flag IndirectProjectileTracksSource) or only the Buffie version.
- Which table field the 80 -> 70 super charge change maps to; HP 3000 official date.
- Measure: Rocket Rain wall break; reload in ticks.
- Web search budget ran out after one search; fandom pages were fetched directly.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Brock : fandom (stored copy, history to 19 May 2021): mechanics, splash 1 tile, reload 2.1 s, walls.
2. https://gamewith.net/brawl-stars/48132 : HP 2700, 1160, 9 x 1040, More Rockets +44 %, 4 waves (8 Jun 2025).
3. https://game8.co/games/Brawl-Stars/archives/317088 : 2400 HP, 1160, 9 x 1040 (undated, older).
4. https://metaforge.app/brawlstars/brawlers/brock : HP 3000 / 6000, 1160 / 2320, 9 tiles, 2.10 s, super 8.33 tiles (datamine, undated).
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ : 8 Jul 2026 Rocket No. 4 Buffie, Rocket Barrage gadget, Buffie reworks.
6. https://seemeta.com/en/brawl-stars/balance-changes : 16 Sep 2026 Rocket Laces 20 -> 22 s, super charge 80 -> 70; 1 Sep Buffie 60 -> 40 %.
7. https://timesaver.gg/blog/brawl-stars-september-2026-balance-changes : 1 Sep 2026 Buffie damage 60 -> 40 %.
8. Repo: sim card RocketGirl.md; notes/history/issue46_b34.md, issue47.md, desc_audit.md; engine/native/loader/hyper.c; .task-notes/hyper-wave4/c1.md.

SUMMARY | Brock | RocketGirl | values confirmed=9 unconfirmed=12 | behaviours confirmed=7 single-source=5 no-source=0 | custom rules=5 (sim has=4 wrong=0 missing=0 unknown=1) | mismatches high=0 med=0 low=5 | top: none high; super charge 80->70 (16 Sep 2026) not in table
