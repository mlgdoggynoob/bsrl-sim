# Bonnie (codename CannonGirl, small form CannonGirlSmall), batch 22

## 1. Identity
- Live name Bonnie (cannon form "Clyde"), codename CannonGirl, small form CannonGirlSmall; class Marksman (since 28 Feb 2023) [confirmed: fandom (stored copy) + table cls marksman]; rarity Epic [unconfirmed: tried fandom, gamewith (neither states it)].
- HP Clyde form: sim 5000 lvl 1 (10000 lvl 11); live 4800 in fandom (to Jun 2024) and gamewith (8 Jun 2025) [unconfirmed: no 2025-26 source for 5000 found; a later buff is possible]. [v68 table: different, characters CannonGirl Hitpoints = 5000; live sources dated Jun 2024 / Jun 2025; a later buff to 5000 before v68 is likely]
- HP Bonnie form: sim 3100; gamewith 3000 (8 Jun 2025) [unconfirmed: same as above]. [v68 table: different, characters CannonGirlSmall Hitpoints = 3100; live source gamewith 8 Jun 2025, likely older than v68]
- Move speed: Clyde 620 ("slow"), Bonnie form 820 ("very fast") [unconfirmed: fandom and gamewith give words only; table numbers]. [v68 table: table only, characters CannonGirl Speed = 620 (2.07 tiles/s)]
- Playstyle: two forms. Clyde pokes with a fast one-ammo long shot, then launches Bonnie over walls onto a target;
  Bonnie bursts at short range and her super (auto-charging) hops back into Clyde.

## 2. Main attack: Loose Tooth (Clyde form)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1220 / 2440 (1120 -> 1220 on 8 Jul 2026) | 1220 | yes | [confirmed: official June 2026 notes (Jul 8 maintenance) + seemeta + table] |
| range | long (no tile count found) | 27 -> 9 tiles | ? | [unconfirmed: tried fandom, gamewith] [v68 table: table only, skills CannonGirlWeapon CastingRange = 27 (9 tiles)] |
| reload | "very fast" | 1000 ms | ? | [unconfirmed: gamewith words only] [v68 table: table only, skills CannonGirlWeapon RechargeTime = 1000] |
| ammo | 1 | MaxCharge 1 | yes | [confirmed: fandom + table] |
| projectiles per shot | 1 | 1 | yes | [confirmed: fandom + table] |
| projectile speed | fast (-5 % on 5 Sep 2023) | 3800 | ? | [unconfirmed: fandom gives no number] [v68 table: table only, projectiles_logic CannonGirlProjectile Speed = 3800] |
| width | n/a | Radius 150 | ? | [unconfirmed: table only] [v68 table: table only, projectiles_logic CannonGirlProjectile Radius = 150] |
| hits to charge super | 5 shots (6 -> 5 on 31 Mar 2026; 4 with Epic gear) | UltiChargeMul 75 | ? (mapping unknown) | [confirmed for live: official Feb 2026 notes + seemeta; table link unchecked] |
| hypercharge charge | 11 shots (12 -> 11 on 31 Mar 2026) | n/a | ? | [confirmed: official Feb 2026 notes + seemeta] |

**How it works**
- One fast straight tooth, 1 ammo bar with a 1 s reload, so Clyde fires as often as he reloads [confirmed: fandom + gamewith + table]. Sim: native skill.
- No pierce, stopped by walls [single-source: table has no pierce flag; no wiki text]. Sim: native.
- Can move while shooting (CanMoveAtSameTime) [single-source: table only].
- Star Power Wisdom Tooth: the tooth shatters on hit into 4 cross-pattern shards at 25 % damage, 2 tiles each [confirmed: fandom + gamewith + desc_audit Value 4]. Sim: table has CannonGirlChainProjectile (ChainBullets 0 unless the SP adds them); issue47: no host hook, star power off -> missing.
- Gadget Sugar Rush (Clyde only): +30 % move and reload speed for 5 s [confirmed: fandom + gamewith + desc_audit]. Sim: has it (issue46 measured 634 -> 831 u/s; reload row a guess).
- Bonnie form attack Bomber Jacket: 3 shells in a small spread, each a small explosion, 3 x 580, short range, slow reload, does NOT charge her super, she lands with 3 full ammo [single-source (wiki-only): fandom + gamewith 3 x 580]. Sim: CannonGirlSmallWeapon row not on the card -> unknown.

## 3. Super: Star Launcher (Clyde) and the return to Clyde (Bonnie form)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| launch range | 7.33 tiles (10 with Black Powder, +36 %) | 22 -> 7.33 tiles | yes | [confirmed: fandom + table] |
| landing damage | 1000 / 2000 | Damage 1000 | yes | [confirmed: gamewith + table] |
| landing radius | 2.33 tiles (700 u) | 200 u (0.67 tiles), CannonGirlExplosion | NO | [wiki-only: fandom; sim value from history/broken_supers.md] [v68 table: different, area_effects_logic CannonGirlExplosion Radius = 200 (0.67 tile); CannonGirlExplosion is Type=Effect (visual, no damage); landing damage 1000 sits on CannonGirlUlti with no radius field] |
| flight speed | n/a | ChargeSpeed 2500 u/s | ? | [unconfirmed: table only] [v68 table: table only, skills CannonGirlUlti ChargeSpeed = 2500] |
| Bonnie-form HP | 3000 (gamewith Jun 2025) | 3100 | ? | [unconfirmed: one dated source] [v68 table: different, characters CannonGirlSmall Hitpoints = 3100; live source gamewith Jun 2025, likely older than v68] |
| Bonnie-form super charge | auto-charges in 16 s | ChargeUltiAutomatically 3500 | ? (unit unknown) | [wiki-only: fandom] [v68 table: different, characters CannonGirlSmall ChargeUltiAutomatically = 3500; unit unknown; the host's per-4000/s reading (Darryl 132 = 30 s) gives 1.1 s, not 16 s] |
| return-to-Clyde hit | no damage (fandom 2024 copy) | CannonGirlSmallUlti Damage 620 area | ? | [unconfirmed: fandom only, table has a damage area] [v68 table: different, skills CannonGirlSmallUlti Damage = 620; its AreaEffectObject CannonGirlExplosion is Type=Effect, so the 620 may never be applied] |
| hypercharged landing | bigger blast + stun + teeth | r800 + stun ~20 ticks + 6 teeth, 2100 dmg (measured) | ? | [unconfirmed: sim measured (issue6-leftovers), no live numbers] [v68 table: table only, area_effects_logic CannonGirlExplosionOvercharged Radius = 800] |

**How it works**
- Clyde launches Bonnie in an arc to a target point, over obstacles; on landing she becomes Bonnie and hits enemies around her [single-source (wiki-only): fandom; table sjump + Charge type 16]. Sim: the launch, the change into CannonGirlSmall and a landing hit work (history/broken_supers.md, superfix re-implementation), but the flight follows the pathfinder, not a straight line over walls -> has it wrong.
- Landing area is 2.33 tiles in the wiki; the sim uses CannonGirlExplosion's Radius 200 (a guess, the server rule is compiled out) [single-source (wiki-only): fandom; history/broken_supers.md "Guesses"]. Sim: has it wrong.
- No contact hits during the flight [unconfirmed: sim choice in history/broken_supers.md, no live text]. Sim: no hits in the air.
- Bonnie form: very fast, short-range burst; her super auto-charges in ~16 s and after a 0.5 s delay she hops back into Clyde, restoring some health; a stun, knockback or pull during the change cancels it [single-source (wiki-only): fandom]. Sim: ChangeCharacter works and auto-charge exists (hyper5 notes, NB_AUTOCHARGE); the return spawns CannonGirlExplosion and hits for 620 (change_site), which the wiki copy does not mention; cancel and heal unknown.
- Power cubes and their max HP follow the form change [single-source: sim only, env_char_changed]. Sim: has it.
- Gadget Crash Test (Bonnie form): 2-tile dash, knocks back and deals 1856 lvl 1 (scales), cut short by walls/water [single-source (wiki-only): fandom]. Sim: dash moves only, no damage or push (issue46_b34 "partial") -> has it wrong.
- Star Power Black Powder: +36 % launch range (10 tiles) [confirmed: fandom + gamewith]. Sim: ulti_range, no host hook (issue47) -> missing.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as |
|---|---|---|---|---|---|
| Star Launcher dive | jump 7.33 tiles over walls, AoE on landing, turns into fast Bonnie | dash (jump) | enemy at 4-7.3 tiles with HP < ~50 % or two enemies grouped, own HP > 50 %, not into 3 enemies | has it wrong (radius 200 u, no straight flight over walls) | super_engage (jump variant) |
| two-form switch | Clyde = long poke, Bonnie = close burst, timer back to Clyde | passive | stay Clyde at 6-9 tiles; in Bonnie form close to < 3 tiles or retreat until the auto super is up | has it (character change works) | own rule |
| auto return to Clyde | super refills by itself in Bonnie form, restores some HP | passive | use when Bonnie HP < 40 % or no target within 5 tiles | has it (return hits for 620, wiki says no damage) | own rule |
| one-ammo poke | 1 bar, 1 s reload | aimed shot | fire every reload at 7-9 tiles; no need to hold ammo | has it (native) | snipe_band-like (7-9 tiles) |
| Crash Test dash | 2-tile dash with knockback + damage | dash | Bonnie form, enemy within 2 tiles at low HP, or to break contact | has it wrong (movement only) | dash_escape (partly) |
| Wisdom Tooth shards | 4 shards at 25 % around the hit target | passive | grouped enemies or enemy next to a wall | missing (star power off) | own rule |

Rule sketches
- two-form switch: form == Clyde and nearest enemy < 4 tiles and super not ready -> back off to 7 tiles ("Clyde is slow, keep range").
- auto return: form == Bonnie and (hp < 40 % or no enemy within 5 tiles) and super ready -> super ("hop back into Clyde").
- Wisdom Tooth: two enemies within 1 tile of each other in range -> shoot the closer one ("shard splash").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| landing radius | 200 u (0.67 tiles) | 2.33 tiles | fandom (stored) + history/broken_supers.md | high | superfix guess |
| launch path | pathfinder, around walls | straight arc over walls | fandom + history/broken_supers.md | high | superfix guess (not done) |
| Crash Test | dash only | damage 1856 + knockback | fandom + issue46_b34 | med | host missing (partial) |
| return-to-Clyde hit | 620 damage area | no damage (2024 copy) | fandom (stored) + history/broken_supers.md | low | unknown (table has the damage) |
| Clyde HP | 5000 | 4800 (Jun 2025) | gamewith, fandom | low | unknown (maybe a later buff) |
| Bonnie-form HP | 3100 | 3000 (Jun 2025) | gamewith | low | unknown |
| Black Powder / Wisdom Tooth | not applied | +36 % range / 4 shards | fandom + issue47 | low (star powers off) | host missing |

## 6. Planner note
- super_role (Clyde): engage_dash (7.33-tile jump over walls with a landing hit); also finisher on low-HP targets.
- super_role (Bonnie form): utility (return to the safe long-range form, small heal).

## 7. Gaps
- Current Clyde / Bonnie HP (5000 / 3100 in the table): no 2025-26 source; Clyde range, reload, projectile speed in tiles/ms.
- Does the return to Clyde deal damage live? Bonnie-form attack numbers in the table (row not on the card).
- How many hits charge the super in table units (UltiChargeMul 75 vs "5 shots").
- Measure in the sim: landing radius after a fix, flight over a wall line, auto-charge time of the small form.
- Web search budget ran out after one search; fandom pages were fetched directly.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Bonnie : fandom (stored copy, history to 25 Jun 2024): forms, ranges, radius 2.33, Crash Test, SPs.
2. https://gamewith.net/brawl-stars/48105 : HP 4800 / 3000, 1120, 3 x 580, 1000 super, Crash Test 1160 (8 Jun 2025).
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 : super 6 -> 5 shots, hyper 12 -> 11 (31 Mar 2026).
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ : Loose Tooth 1120 -> 1220 (8 Jul 2026).
5. https://seemeta.com/en/brawl-stars/balance-changes : same two changes (list to 16 Sep 2026).
6. https://metaforge.app/brawlstars/brawlers/bonnie : FAILED (client_error).
7. Repo: sim card CannonGirl.md; notes/history/broken_supers.md, history/issue6-leftovers.md, history/issue46.md, history/issue46_b34.md, issue47.md, desc_audit.md.

SUMMARY | Bonnie | CannonGirl | values confirmed=8 unconfirmed=14 | behaviours confirmed=4 single-source=8 no-source=1 | custom rules=6 (sim has=3 wrong=2 missing=1 unknown=0) | mismatches high=2 med=1 low=4 | top: Star Launcher landing radius 0.67 tiles vs 2.33 live; no straight flight over walls
