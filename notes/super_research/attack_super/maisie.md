# Maisie (codename Maisie), batch 22

## 1. Identity
- Live name Maisie, codename Maisie, class Marksman [unconfirmed: table only; fandom does not list a class]; rarity Epic (Chromatic until 12 Dec 2023) [wiki-only: fandom (stored copy)].
- HP: live 4000 (3600 -> 3700 on 28 Oct 2025, -> 4000 on 16 Dec 2025), sim 4000 lvl 1 (8000 lvl 11) -> match [confirmed: fandom + table].
- Move speed: sim 720; live not stated [unconfirmed: tried fandom, gamewith (words only)]. [v68 table: table only, characters Maisie Speed = 720 (2.4 tiles/s)]
- Playstyle: long-range marksman whose rocket speeds up as it travels; super is a self-centred shockwave after a
  0.5 s windup that damages and knocks enemies away (peel), and refunds most of its own charge when it hits.

## 2. Main attack: Pressure Rocket
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1500 / 3000 (1400 -> 1500 on 10 Dec 2024) | 1500 | yes | [confirmed: fandom + gamewith + table] |
| range | long (no tile count found) | 26 -> 8.67 tiles | ? | [unconfirmed: tried fandom, gamewith] [v68 table: table only, skills MaisieWeapon CastingRange = 26 (8.67 tiles)] |
| reload | "normal" | 1500 ms | ? | [unconfirmed: gamewith words only] [v68 table: table only, skills MaisieWeapon RechargeTime = 1500] |
| ammo | 3 | MaxCharge 3 | yes | [confirmed: fandom + table] |
| projectiles per shot | 1 | 1 | yes | [confirmed: fandom + table] |
| projectile speed | 3200 (3000 -> 3200 on 1 Sep 2026) | 3000 | NO | [confirmed: seemeta + timesaver] |
| speed profile | starts slow, speeds up with distance | TravelType 2 | yes | [confirmed: fandom + table] |
| width | n/a | Radius 101 | ? | [unconfirmed: table only] [v68 table: table only, projectiles_logic MaisieProjectile Radius = 101] |
| hits to charge super | 2 super hits + 1 attack hit (since 25 Jun 2024) | UltiChargeMul 70, UltiChargeUltiMul 125 | ? | [wiki-only: fandom] [v68 table: not in tables; hits-to-super is a formula result; UltiChargeMul 70 and UltiChargeUltiMul 125 match notes] |

**How it works**
- One straight rocket that accelerates as it flies: slow and dodgeable up close, fast at long range [confirmed: fandom + table TravelType 2]. Sim: native (libg travel type).
- Flat damage at any distance in the base kit [single-source (wiki-only): fandom]. Sim: native.
- No pierce, stopped by walls [single-source: table has no pierce flag; fandom silent].
- Can move while shooting [single-source: table only].
- Star Power Pinpoint Precision: +25 % damage (and super charge) at max distance (20 -> 25 % on 13 May 2026) [confirmed: seemeta + desc_audit Value 25]. Sim: libg reads it (issue47 / star_audit "LIVE").
- Gadget Finish Them!: reloads 1 ammo, next rocket +30 % of the target's missing HP; not on immobile targets [confirmed: fandom + gamewith + desc_audit]. Sim: next_attack_change SubType 19 -> unknown.

## 3. Super: Shockwave
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1240 / 2480 | 1240 (MaisieUltiShockwave) | yes | [confirmed: gamewith + table] |
| radius | "large", centred on Maisie | 1500 u = 5 tiles | ? | [unconfirmed: tried fandom, gamewith (no number)] [v68 table: table only, area_effects_logic MaisieUltiShockwave Radius = 1500 (5 tiles)] |
| windup | 0.5 s | CastingTime 500 ms | yes | [confirmed: fandom + table] |
| knockback | about 3 tiles | PushbackStrength 150 | ? (unit unclear) | [wiki-only: fandom] [v68 table: not in tables; knockback distance is host logic from PushbackStrength 150 (matches notes); no distance field found] |
| aim range | none (self-centred, aim only previews) | CastingRange 10 -> 3.33 tiles | n/a | [wiki-only: fandom] [v68 table: table only, skills MaisieUlti CastingRange = 10 (3.33 tiles)] |
| area lifetime | instant | TimeMs 300 | ? | [unconfirmed: table only] [v68 table: table only, area_effects_logic MaisieUltiShockwave TimeMs = 300] |
| hypercharge Aftermath | + 6 attack clouds at 60 degrees, half damage, +20 % speed, +5 % dmg / shield | not checked | ? | [wiki-only: fandom (28 Oct 2025 changes)] [v68 table: confirmed, area_effects_logic MaisieOverchargedUltiBulletExplosion CustomValue = 6] |

**How it works**
- After a 0.5 s windup a ring blast around Maisie damages every enemy inside and pushes them away from her [confirmed: fandom + table area at the brawler with pushback]. Sim: superfix rebuilds the area at the brawler (spawnAreaEffect is compiled out of libg; superfix.c header lists Maisie); damage and push come from libg's apply -> has it.
- A stun, pull or knockback on Maisie during the windup cancels the super [single-source (wiki-only): fandom]. Sim: unknown.
- The shockwave goes through walls [single-source (wiki-only): fandom]. Sim: area apply has no wall test as far as the notes say -> likely the same, unmeasured.
- Hitting with the super refunds a large part of the next one (2 super hits + 1 attack hit = full) [single-source (wiki-only): fandom]. Sim: table UltiChargeUltiMul 125 points that way; unmeasured.
- Star Power Tremors: enemies hit are slowed for 2 s, stacks with other slows since 3 Sep 2025 [confirmed: fandom + gamewith]. Sim: ulti_area_status, no hook (issue47) -> missing.
- Gadget Disengage!: dashes ~2.67 tiles forward and stuns enemies within ~2.33 tiles of the start for 0.5 s; stops at walls/water [confirmed: fandom + desc_audit (MaisieDashArea r700 Stun, dash 800 u)]. Sim: has it (issue46_b34: moved 800, target held 0 u/s).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as |
|---|---|---|---|---|---|
| self-centred shockwave peel | 0.5 s windup, then damage + knockback in ~5 tiles around her | area (self) | enemy within 2-4 tiles (a diver or a thrower), her hp < 60 %, she is not being stunned; or 2+ enemies near her | has it (superfix area) | super_escape (area variant) |
| super refund chain | a super hit gives back most of the next super | passive | fire the super whenever 1+ enemy is surely inside, do not hoard it | unknown (unmeasured) | own rule |
| accelerating rocket | slow near, fast far | aimed shot | prefer shots at 6-8.67 tiles; at < 3 tiles aim at the body, lead less | has it (native) | snipe_band-like (6-8.67 tiles) |
| Pinpoint max-range bonus | +25 % at max distance | passive | targets at 8-8.67 tiles | has it (libg reads it) | snipe_band (own band 8-8.67) |
| Disengage! stun dash | dash + 0.5 s stun around the start | dash (gadget) | enemy within 2.3 tiles and hp < 50 % | has it | dash_escape |

Rule sketches
- shockwave peel: super ready and enemy within 3 tiles and own hp < 60 % -> super now ("Shockwave peel").
- refund chain: super ready and 1+ enemy within 4 tiles -> super ("Shockwave refunds itself").
- accelerating rocket: nearest enemy < 3 tiles and no super -> back off toward 6 tiles before shooting ("rocket too slow up close").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| attack projectile speed | 3000 | 3200 since 1 Sep 2026 | seemeta + timesaver | low | patch after 68.278.1 |
| Tremors slow | not applied | 2 s slow on super hits | issue47 + fandom | low (star powers off) | host missing |
none other found.

## 6. Planner note
- super_role: zone (self-centred knockback that pushes divers out of a 5-tile ring; she does not move, so not
  escape_dash) and finisher (1240 / 2480 on enemies near her).

## 7. Gaps
- Live super radius and knockback distance in units (5 tiles / push 150 in the table, "large" / 3 tiles in the wiki).
- Attack range and reload in numbers; Finish Them! in the sim; windup cancel in the sim.
- Measure: super charge refund per super hit; knockback distance.
- Web search budget ran out after one search per brawler.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Maisie : fandom (stored copy, history to 16 Dec 2025): mechanics, HP, history, SPs, gadgets, hypercharge.
2. https://gamewith.net/brawl-stars/48097 : 1500, super 1240, SP / gadget text (8 Jun 2025, HP 3600 then).
3. https://seemeta.com/en/brawl-stars/balance-changes : Pinpoint 20 -> 25 % (13 May 2026), projectile speed 3000 -> 3200 (1 Sep 2026).
4. https://timesaver.gg/blog/brawl-stars-september-2026-balance-changes : projectile speed 3000 -> 3200 (1 Sep 2026).
5. https://www.noff.gg/brawl-stars/brawler/maisie : no numbers (mixed-up texts), not used.
6. https://seemeta.com/en/brawl-stars/brawlers/maisie : tier page only, no stats.
7. Repo: sim card Maisie.md; notes/history/issue46_b34.md, issue47.md, desc_audit.md; engine/native/loader/superfix.c header.

SUMMARY | Maisie | Maisie | values confirmed=8 unconfirmed=12 | behaviours confirmed=6 single-source=6 no-source=0 | custom rules=5 (sim has=4 wrong=0 missing=0 unknown=1) | mismatches high=0 med=0 low=2 | top: none high; rocket speed 3000 vs 3200 live (1 Sep 2026)
