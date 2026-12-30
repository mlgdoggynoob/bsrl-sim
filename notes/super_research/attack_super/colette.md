# Colette (codename Percenter), batch 5

## 1. Identity
- Live name Colette, codename Percenter, class Damage Dealer, rarity Epic (since 12 Dec 2023) [wiki-only: fandom (stored copy)].
- HP: live 3600 lvl 1 / 7200 lvl 11 (3500 -> 3600 on 16 Dec 2025); sim 3600 -> match [confirmed: fandom + seemeta 7200 + table].
- Move speed: sim 720; seemeta lists 750 (its own scale: it lists 750 for most normal-speed brawlers) [unconfirmed: tried fandom, pocketgamer]. [v68 table: different, characters Percenter Speed = 720 (2.4 tiles/s); seemeta lists 750 for most normal-speed brawlers; likely its own scale, not a change]
- Playstyle: anti-tank. Her shots take a share of the target's current HP and her super dash (out and back) takes a
  share of max HP, so she shreds high-HP brawlers and does little to low-HP ones.

## 2. Main attack: Taxing Shot
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| percent damage | 39 % of target's current HP (was 37 %) | PercentDamage 39 | yes | [confirmed: official Feb 2026 notes + table] |
| flat damage (minimum / special targets) | 1100 / 2200 (was 1000 / 2000) | Damage 1100 | yes | [confirmed: official Feb 2026 notes + seemeta 2200 + table] |
| range | 8.67 tiles | 26 -> 8.67 tiles | yes | [confirmed: seemeta + table] |
| reload | 1600 ms | 1600 | yes | [confirmed: fandom (1.6 s since 22/10/20) + seemeta + table] |
| ammo | 3 | 3 | n/a | [unconfirmed: tried fandom, pocketgamer; table only] [v68 table: table only, skills PercenterWeapon MaxCharge = 3] |
| projectiles per shot | 1 | 1 | yes | [confirmed: fandom ("fires a projectile") + table] |
| projectile speed | ? | 4000 | ? | [unconfirmed: tried fandom, pocketgamer, seemeta] [v68 table: table only, projectiles_logic PercenterProjectile Speed = 4000 (13.33 tiles/s)] |
| projectile radius | ? | 150 | ? | [unconfirmed: same] [v68 table: table only, projectiles_logic PercenterProjectile Radius = 150 (0.5 tile)] |
| super charge rate | 90 (Jun 2026 nerf), then +10 % (Sep 2026) | UltiChargeMul 90 | NO (patch) | [confirmed: official Jun + Aug 2026 notes + seemeta] |

**How it works**
- Straight long-range projectile, stopped by walls, single target [confirmed: fandom + pocketgamer].
  Sim: native projectile; the percent rule lives in the projectile hit (sim: unknown, not measured).
- Damage = 39 % of the target's CURRENT HP with a power-scaled minimum, so each later shot on the same target
  does less [confirmed: fandom + pocketgamer + official notes]. Sim: unknown (no host note on PercentDamage).
- Fixed damage (2x the minimum) against boxes, safes, IKE, spawnables [single-source (wiki-only): fandom]. Sim: unknown.
- Since 28 Oct 2025 the percentage ignores damage buffs and debuffs (the minimum does not); since 24 Jun 2025 it counts
  bonus hitpoints [single-source (wiki-only): fandom history]. Sim: unknown.
- Gadget Na-ah!: next shot adds 1200 flat damage; Gotcha!: shots heal 80 % for 5 s (desc: 3 lifesteal shots per
  cooldown) [single-source (wiki-only): fandom + desc_audit text]. Sim: the lifesteal shot is a gadget SHOT row (3 per cooldown, issue46).

## 3. Super: Time To Collect
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| percent damage per pass | 22 % of target's MAX HP (was 20 %) | PercentDamage 22 | yes (table) | [confirmed: official Feb 2026 notes + table] |
| passes | 2 (out and back) | sim hits each enemy once per charge | NO | [confirmed: fandom + pocketgamer; sim from env.c hit list] |
| flat damage (min / special targets) | 2200 / 4400 (was 2000) | Damage 2200 | yes (table) | [confirmed: official Feb 2026 notes + seemeta 4400 + table] |
| damage the sim applies | 22 % max HP per pass | flat 4400 (Damage x2) per enemy, percent ignored | NO | [confirmed: env.c charge_contact_tick + hyper-wave4 audit 4400] |
| range | 11 tiles, always max range | 33 -> 11 tiles, AlwaysCastAtMaxRange | yes | [wiki-only: table; fandom says "until max range or a wall"] [v68 table: table only, skills PercenterUlti CastingRange = 33 (11 tiles)] |
| dash speed | ? | ChargeSpeed 4000 | ? | [unconfirmed: tried fandom, pocketgamer] [v68 table: table only, skills PercenterUlti ChargeSpeed = 4000 (13.33 tiles/s)] |
| hit radius | ? | sim CHARGE_HIT_R 250 (guess) | ? | [unconfirmed: env.c constant, no data column] [v68 table: not in tables; CHARGE_HIT_R 250 is a sim env.c constant; skills has no charge hit radius column] |

**How it works**
- Dashes in a straight line to max range or the first wall, then dashes back to her start point [confirmed: fandom +
  pocketgamer]. Sim: native ChargeType 10 mover; whether the return leg runs in the host is unknown.
- Hits every enemy on the path on the way out AND on the way back [confirmed: fandom + pocketgamer]. Sim: env
  charge contact records each enemy once per charge (j->hit list), so one hit only.
- Damage per pass = 22 % of max HP with a minimum; special targets take a fixed amount [confirmed: fandom + official].
  Sim: flat Damage x2 = 4400 to every enemy (env.c), PercentDamage not read: too much on low-HP brawlers, about right on
  boxes.
- Crosses water [single-source (wiki-only): fandom]. Sim: unknown.
- Hypercharge Teen Spirit: a spirit follows the dash path at 66 % speed and hits again (min damage to brawlers)
  [single-source (wiki-only): fandom]. Sim: hyper.c hyper_spirit_damage, card value 66 taken as damage % (a guess, flagged in the notes).
- Star Power Push It: enemies hit are carried to the far end of the dash and hit twice, 0.2 s stun at max distance
  [confirmed: fandom + desc_audit card text]. Sim: missing (Percenter_unique push_charge: no host hook, issue47).
- Star Power Mass Tax: damage reduction during the super (75 -> 60 % in Jun 2026) and a shield after hitting
  [single-source (wiki-only): official Jun 2026 notes; desc text says 30 % shield 3 s]. Sim: libg trait, not measured (issue47).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as |
|---|---|---|---|---|---|
| current-HP percent shot | 39 % of current HP, min 1100/2200 | aimed shot | open on full-HP tanks; switch target when the target is low (shots fall off) | unknown (not measured) | own rule |
| max-HP percent dash, two passes | 22 % max HP out + 22 % back | dash | after 2 shots on a tank: shot, shot, super out and back finishes most brawlers; target in 11-tile line | wrong (flat 4400, one pass) | own rule |
| return dash | ends where she started | dash | dive and come back safe; steal gems / ball and return | unknown (return leg not checked) | own rule (engage and retreat in one) |
| Push It (SP) | carries hit enemies to max range, stun 0.2 s | dash | pull an enemy off a gem pile or into teammates | missing (issue47) | own rule |

Rule sketches
- percent shot: target HP > 60 % of max and tile range <= 8.67 -> shoot the highest-max-HP enemy ("Colette taxes tanks").
- two-pass dash: super ready and enemy in an 11-tile lane with no wall and his HP <= 44 % of max (+ shots in flight)
  -> super ("out and back finishes").
- return dash: super ready and HP < 40 % and enemy in lane -> super as hit-and-return ("dash comes back").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| super damage rule | flat 4400 per enemy | 22 % of max HP per pass (min 2200 lvl 11) | env.c + fandom + official | high | superfix guess (env charge contact uses Damage, not PercentDamage) |
| super hits per enemy | 1 | 2 (out and back) | env.c hit list + fandom | high | superfix / host (one hit per charge) |
| super charge rate | UltiChargeMul 90 | about 99 (+10 % in Sep 2026) | official Aug 2026 notes | low | patch after 68.278.1 |
| Push It star power | not applied | carry + 0.2 s stun | issue47 + desc text | low (star powers are off) | host missing |

## 6. Planner note
- super_role: finisher (max-HP share, two passes) and engage_dash with a built-in return (escape after the hit).

## 7. Gaps
- Measure: does the native ChargeType 10 mover bring her back? Does the main attack's PercentDamage apply in the host
  (shot a 7000 HP target: want 2730, then 1665)? What do sim supers do to a low-HP brawler?
- Live hit radius of the dash, projectile speed, ammo: no source found.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Colette : fandom (stored copy, history to 16/12/25): mechanics, gadgets, SPs.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 : 37 -> 39 %, 20 -> 22 %, 1000 -> 1100, 2000 -> 2200.
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ : charge 100 -> 90, Mass Tax 75 -> 60 %, Na-ah! 22 s (Aug 2026 post).
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 : super charge +10 % (Sep 2026).
5. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ : only a hypercharge second-projectile charge nerf.
6. https://seemeta.com/en/brawl-stars/balance-changes and https://seemeta.com/en/brawl-stars/brawlers/clancy (lvl 11 table: 7200 HP, 2200 / 4400, 8.67 tiles, 1.6 s).
7. https://www.pocketgamer.com/brawl-stars/brawl-stars-colette-guide/ : 2021 guide, out-and-back dash, percent rules.
8. Repo: sim card Percenter.md; engine/native/loader/env.c (charge_contact_tick, CHARGE_HIT_R), hyper.c; notes/issue47.md, history/issue46.md, desc_audit.md; .task-notes/hyper-wave4/c2.md.

SUMMARY | Colette | Percenter | values confirmed=10 unconfirmed=6 | behaviours confirmed=6 single-source=6 no-source=0 | custom rules=4 (sim has=0 wrong=1 missing=1 unknown=2) | mismatches high=2 med=0 low=2 | top: super deals flat 4400 once; live 22% max HP twice
