# Leon (codename Ninja): main attack and super

Build window of the sim's tables (from this batch): Leon HP 3300 (patch of 12 May 2026) and Gray damage 1280 (3 Aug 2026)
are in; Jae-Yong's heal 650 -> 750 and Leon's clone 200 -> 800 damage (1 Sep 2026) are not. So 68.278.1 is from Aug 2026.

## 1. Identity
- Live name Leon; codename Ninja; class Assassin; rarity Legendary [community: fandom stored copy, not re-checked].
- HP: live 3300 lvl 1 / 6600 lvl 11 ("Base Health reduced from 3600 to 3300", release notes April 2026, 12 May 2026); sim 3300. Match [confirmed].
- Move speed: live "very fast" (fandom, game8, noff: no number); sim 820 u/s = 2.73 tiles/s (the "very fast" tier). [unconfirmed: tried fandom, game8, noff] [v68 table: table only, characters Ninja Speed = 820 (2.73 tiles/s)]
- Playstyle: fast flanker; four blades that hit hard up close and fall off with distance; Super makes him invisible for an approach or an escape.

## 2. Main attack: Spinner Blades
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per blade, close | 480 / 960 | 480 (NinjaWeapon Damage) | yes | [confirmed] fandom + noff (4 x 480) + table |
| damage per blade, max range | 144 (30 %) / 288 | 35 % = 168 (LeonDefProjectile DamagePercentEnd 35) | no | [wiki-only] fandom history 25/03/24 "144 (from 192)" [v68 table: different, projectiles_logic LeonDefProjectile DamagePercentEnd = 35 (168 of 480); wiki figure dates from 25/03/24; table holds 35 %] |
| falloff start | not given | at 15 % of the flight (DamageChangeStartPromille 150), linear to 100 % | ? | [unconfirmed: tried fandom, noff] [v68 table: table only, projectiles_logic LeonDefProjectile DamageChangeStartPromille = 150] |
| range | "long" / "very long" | 29 / 3 = 9.67 tiles | ? | [unconfirmed: tried fandom, game8, noff (no number)] [v68 table: table only, skills NinjaWeapon CastingRange = 29 (9.67 tiles)] |
| reload | "relatively slow" / "normal" | 1900 ms | ? | [unconfirmed: tried fandom, noff, game8] [v68 table: table only, skills NinjaWeapon RechargeTime = 1900] |
| ammo | not given | 3 | ? | [unconfirmed: tried fandom, noff] [v68 table: table only, skills NinjaWeapon MaxCharge = 3] |
| blades per attack | 4 | 1 per sub-attack, MsBetweenAttacks 100 over ActiveTime 450, TwoGuns | count unmeasured | [confirmed] 4: fandom + game8 + noff; sim count needs a measurement |
| spread | cone swept left to right | Spread 35, AttackPattern 2 | not flagged (units) | [wiki-only] fandom [v68 table: table only, skills NinjaWeapon Spread = 35] |
| projectile speed | not given | 3500 u/s = 11.7 tiles/s | ? | [unconfirmed: tried fandom, noff] [v68 table: table only, projectiles_logic LeonDefProjectile Speed = 3500 (11.67 tiles/s)] |
| projectile radius | not given | 100 (0.67-tile wide) | ? | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic LeonDefProjectile Radius = 100 (0.33 tile radius)] |
| attack duration | 0.55 s | ActiveTime 450 ms | close | [wiki-only] fandom [v68 table: different, skills NinjaWeapon ActiveTime = 450; wiki 0.55 s vs ActiveTime 450 ms; MsBetweenAttacks 100, Cooldown 50] |
| hits to charge super | 8 blades at close range (range-dependent since 25/03/24) | UltiChargeMul 105 | not comparable | [wiki-only] fandom [v68 table: not in tables; hits-to-super is a formula result with range-dependent charge; UltiChargeMul 105 matches notes] |

How it works
- Straight thin blades fired one after another, sweeping across a cone; no pierce, no bounce, no return. [wiki-only] fandom. Sim: libg's own attack code with the table rows (AttackPattern 2, TwoGuns) runs it.
- Damage falls from 100 % to the end value with distance flown, so full damage only within about 1.5 tiles; the burst is a close-range tool. [confirmed] fandom (close/far numbers) + table DamagePercent columns. Sim: has it (libg reads the columns), end value 35 % vs wiki 30 %.
- Blocked by walls; does not break them. [unconfirmed: tried fandom (not stated)]. Sim: libg default for a plain projectile.
- Can move while attacking (CanMoveAtSameTime). [unconfirmed: tried fandom]. Sim: table flag.
- Attacking during the Super ends his invisibility (except hypercharged). [confirmed] fandom + table BreakInvisibilityOnAttack. Sim: has it (env.c invis_update runs every step).
- Super charge depends on range of the hit (less at max range since 03/2024). [wiki-only] fandom. Sim: unknown.

## 3. Super: Smoke Bomb
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| invisibility duration | 6 s | NinjaUlti ActiveTime 6000 ms | yes | [confirmed] fandom + game8 + noff + table |
| enemy reveal distance | 4 tiles | SeeInvisibilityDistance 1200 = 4 tiles | yes | [confirmed] fandom + table |
| reveal distance for enemies in bushes | 2 tiles | none (one distance) | no | [wiki-only] fandom [v68 table: not in tables; no bush-reveal field in skills, characters or globals; only the one 1200 distance] |
| aim / range | self-cast, no aim | no CastingRange | yes | [confirmed] fandom + table |
| damage / heal / shield | none (Invisiheal star power heals) | none | yes | [confirmed] fandom + table |
| Smoke Trails speed | +30 % while invisible | NinjaUltiSpeedBoost 30 % (card off in sim) | value yes, effect missing | [confirmed] fandom + table; desc_audit Ninja_unique "off" |
| Invisiheal | 1224-1360 /s (page inconsistent); card text 1320 /s lvl 11 | card off in sim | missing | [wiki-only] fandom; desc_audit text [v68 table: different, cards Ninja_unique_2 Value = 20 (20 % of lvl 11 HP 6600 = 1320 /s); fandom range fits older HP; card text 1320 is decoded from this table, not independent] |
| hypercharge (Limbo) | stays invisible while attacking, +20 % speed, +5 % dmg, +5 % shield | OverchargeSpeedPercent 20, Damage 5, Shield 5 | yes | [confirmed] fandom (speed) + table; 5/5 from the 28/10/25 all-hypercharge change |

How it works
- Leon turns invisible for 6 s; enemy brawlers see him only within 4 tiles. [confirmed] fandom + table. Sim: has it in the observation (encode.c drops an invisible enemy beyond 1200 u; notes/history/issue19.md).
- Attacking ends it until the super is over; a hypercharged super does not end on attack. [confirmed] fandom + env.c (hyper latch, verified trace in .task-notes/hyper-wave4/c4.md). Sim: has it.
- Taking damage briefly reveals him. [wiki-only] fandom. Sim: missing (invis_reach looks only at the status and the attack).
- Enemies hiding in bushes see him from 2 tiles. [wiki-only] fandom. Sim: missing (one distance). [v68 table: not in tables; no bush-reveal distance field found; only SeeInvisibilityDistance 1200]
- Does not work against IKE turrets (since 18/09/19). [wiki-only] fandom. Sim: unknown (not relevant to showdown).
- He can move and attack at once; super charge does not come from the super itself. [unconfirmed: tried fandom]. Sim: table.
- Sim side gaps: env_v5.fair_vis (rewards, intents) and the native bots do not use the invisibility (notes/history/issue19.md); the normal-super audit lists Leon "unverified" (hyper-notes.md), status_check scenes ok.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status + evidence | same as another rule? |
|---|---|---|---|---|---|
| close-range burst falloff | blades do 100 % near, 30-35 % far | aimed shot | fire all ammo when target <= 2 tiles; poke only to finish | has (end value 35 % vs live 30 %): table DamagePercent columns | own rule (point_blank is Shelly's super, not a main attack) |
| invisibility super | unseen beyond 4 tiles for 6 s | self buff (stealth) | approach from > 4 tiles to a squishy or low target; escape when hp < 40 % and no enemy within 4 tiles | has: obs v5.9 (issue19), env.c invis_update | close to cloak_* (Sandy) but self-only and broken by attacking: own rule |
| attack breaks stealth | first shot reveals him | rule of the super | hold fire until the target is within ~2 tiles | has: env.c | part of the stealth rule |
| hit reveals briefly | damage taken shows him | passive | avoid crossing sprayed ground / area damage while stealthed | missing: invis_reach has no damage hook | own rule |
| Smoke Trails | +30 % speed while invisible | star power | (build choice) | missing: card off (desc_audit Ninja_unique) | own rule |
| Invisiheal | heal per second while invisible | star power | super as heal when hp < 50 % and no enemy within 4 tiles | missing: card off (desc_audit Ninja_unique_2) | heal_self-like, but stealth delivery: own rule |
| Limbo hypercharge | stays invisible while attacking | hypercharge | hyper + super, then fight inside 4 tiles | has: env.c inv_oc latch | own rule |

Rule sketches
- leon_close_burst: target within 2 tiles and ammo >= 2 -> dump all blades ("leon: full-damage range").
- leon_stealth_dive: super ready, target hp < 60 % or squishy, distance 5-12 tiles, no enemy within 4 tiles -> super, path to target, hold fire until within 2 tiles ("leon: invisible approach").
- leon_stealth_escape: hp < 35 %, super ready, enemy within 6 tiles -> super and move away, no attack ("leon: invisible escape").
- leon_no_reveal: invisible and not hypercharged -> do not attack unless target within 2 tiles or target hp <= one volley ("leon: attack reveals").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| damage at max range | 35 % (168 lvl 1) | 30 % (144 lvl 1) | fandom stored copy, 25/03/24 | low | unknown (wiki may be stale or rounded; no patch found) |
| reveal when damaged | not modelled | brief reveal | fandom | med | host gap (obs only checks status + attack) |
| bush reveal distance | 4 tiles for all | 2 tiles from bushes | fandom | low | host gap |
| invisibility in rewards / native bots | not used (fair_vis, native AI see him) | hidden | notes/history/issue19.md | med | host gap |
| star powers Smoke Trails / Invisiheal | off | live | desc_audit | low (build choice) | host: card kinds not implemented |
| Clone Projector clone damage 200, range 5 | table | 800, range 25, speed = Leon (1 Sep 2026) | release notes Aug 2026 | low (gadget) | patch after 68.278.1 |

## 6. Planner note
super_role: stealth (primary), engage_dash-like use for dives, escape_dash-like use when low. Why: the super moves nothing and hits nothing; its value is not being seen for 6 s.

## 7. Gaps
- Blades per attack in the sim (table gives 1 bullet per sub-attack, 100 ms apart over 450 ms): measure the count and spread.
- Range, reload, projectile speed have no live number from any source tried; the table is the only number.
- Max-range damage 30 % vs 35 %: no patch note found either way; a newer wiki copy or a live test would settle it.
- Super charge per blade and how range changes it: measure in the sim.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Leon - fandom (stored copy): numbers, mechanics, history to 20/05/24.
2. https://brawlstars.fandom.com/zh/wiki/Leon - fandom zh (stored copy): older numbers, history to 15/12/20.
3. https://game8.co/games/Brawl-Stars/archives/317112 - game8 (updated 2021-09-21): 4 blades, 6 s, qualitative stats.
4. https://www.noff.gg/brawl-stars/app/brawler/leon - noff (copy 2026-10-18): 4 x 480, 6 s; HP 3600 (before the May 2026 nerf).
5. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ - official, 12 May 2026: HP 3600 -> 3300.
6. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official, 1 Sep 2026: clone buffs.
7. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026, .../release-notes-june-2026/, .../game-updates/release-notes-november-2026/, .../game-updates/release-notes-october-2025 - official: no Leon balance change (Lollipop fixes only).
8. https://seemeta.com/en/brawl-stars/brawlers/leon - failed (Leon's card not in the fetched text).
9. Local: /home/user/bsrl-game/assets/csv_logic (characters, skills, projectiles, status_effects rows); bsrl-sim notes/history/issue19.md, notes/desc_audit.md, engine/native/loader/env.c (invis_reach), /mnt/project-files/hyper-notes.md, .task-notes/hyper-wave4/c4.md.

SUMMARY | Leon | Ninja | values confirmed=8 unconfirmed=12 | behaviours confirmed=0 single-source=0 no-source=0 | custom rules=7 (sim has=4 wrong=0 missing=3 unknown=0) | mismatches high=0 med=2 low=4 | top: damage taken does not reveal invisible Leon in the sim
