# Fang (codename KickerDude): main attack and super

Build window: the tables hold Fang's HP 4800 (release notes April 2026, 12 May 2026) and super 1500 (24 Jun 2025); nothing of
Fang's changed on 1 Sep 2026 or 11 Nov 2026 except Brawl Arena scaling. So the numbers match the live game; the gaps are in
how the host runs his super.

## 1. Identity
- Live name Fang; codename KickerDude; class Assassin (since 28/02/23); rarity Mythic (since 12/12/23) [wiki-only: fandom stored copy].
- HP: live 4800 lvl 1 / 9600 lvl 11 ("Base Health increased from 4500 to 4800", release notes April 2026); sim 4800. Match [confirmed: official + table].
- Move speed: live "fast" (fandom, no number); sim 770 u/s = 2.57 tiles/s (the "fast" tier). [wiki-only: fandom qualitative] [v68 table: table only, characters KickerDude Speed = 770 (2.57 tiles/s)]
- Playstyle: close-range bruiser-assassin; a kick that becomes a long shoe throw on a miss; a long dash super that chains between enemies.

## 2. Main attack: Wu-Shoe
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| kick damage | 1360 / 2720 | 1360 (KickerDudeWeapon Damage) | yes | [confirmed] fandom (24/10/23 1400 -> 1360) + table |
| kick range | "short" | 8 / 3 = 2.67 tiles | ? | [unconfirmed: tried fandom, gamewith (no number)] [v68 table: table only, skills KickerDudeWeapon CastingRange = 8 (2.67 tiles)] |
| shoe (on a miss) extra range | +6.67 tiles | ChainTravelDistance 20 = 2000 u = 6.67 tiles | yes | [confirmed] fandom + table |
| shoe damage | 25 % of the kick (340 / 680) | KickerDudeProjectile2 DamagePercent 25 | yes | [confirmed] fandom + table |
| reload | "very fast" | 1000 ms | ? | [unconfirmed: tried fandom, gamewith] [v68 table: table only, skills KickerDudeWeapon RechargeTime = 1000] |
| ammo | not given | 3 | ? | [unconfirmed: tried fandom] [v68 table: table only, skills KickerDudeWeapon MaxCharge = 3] |
| projectiles per attack | 1 (kick, then the shoe only on a miss) | 1, ChainBullets 1, ExecuteChainSpecialCase 1 | yes | [confirmed] fandom + table |
| projectile speed | not given | kick 3200 u/s, shoe 4500 u/s | ? | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic KickerDudeProjectile Speed = 3200; KickerDudeProjectile2 4500] |
| width | not given | kick Radius 300 (2-tile wide), shoe 100 | ? | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic KickerDudeProjectile Radius = 300 (ScaleStart 50 -> 100); shoe 100] |
| hits to charge super | 4 (since 05/09/23); kick and shoe charge equally | UltiChargeMul 75; shoe UltiChargeChangePercent 300 (25 % x 3 = 75 %) | close, not equal | [wiki-only] fandom; sim needs measurement [v68 table: not in tables; Hits-to-charge is a formula result; both fields match notes.] |

How it works
- A short melee-range kick (a wide, short projectile); no pierce, stops on the first enemy. [confirmed] fandom + table (DamageOnlyWithOneProj, no PiercesCharacters). Sim: libg projectile code with the table rows.
- If the kick hits nothing, the shoe flies on 6.67 tiles more for 25 % damage. [confirmed] fandom + table. Sim: has (spawnfix.c chain on a non-hit end, dist = ChainTravelDistance x 100).
- Can move while attacking (CanMoveAtSameTime). [unconfirmed: tried fandom]. Sim: table flag.
- Blocked by walls, breaks nothing. [unconfirmed: tried fandom (not stated)]. Sim: libg default.
- The shoe charges the super as much as a kick despite 25 % damage. [wiki-only] fandom. Sim: has the 300 % charge column; equal charge unmeasured. [v68 table: different, projectiles_logic KickerDudeProjectile2 UltiChargeChangePercent = 300 (25 % dmg x 3 = 75 % of a kick); Only if charge scales with damage dealt; unmeasured.]

## 3. Super: Sneak Ahead
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per kick | 1500 / 3000 | 1500 (KickerDudeUlti Damage) | yes | [confirmed] official June 2025 notes ("1200 > 1500") + fandom + table |
| dash length | up to 10 tiles | CastingRange 30 = 10 tiles, AlwaysCastAtMaxRange | yes | [confirmed] fandom + table |
| dash speed | "fast" | ChargeSpeed 4000 u/s = 13.3 tiles/s | ? | [unconfirmed: tried fandom] [v68 table: table only, skills KickerDudeUlti ChargeSpeed = 4000 (13.3 tiles/s)] |
| chain radius | 7 tiles, not behind walls | none in the row (ChargeType 8; server code) | not in data | [wiki-only] fandom [v68 table: not in tables; No chain-radius field in KickerDudeUlti or related rows; server code.] |
| enemies per super | up to 4 | none in the row | not in data | [wiki-only] fandom [v68 table: not in tables; No target-count field found.] |
| knockback | none | ChargePushback 0 | yes | [confirmed] fandom + table |
| hypercharge popcorn damage | 1500 / piece (24/06/25) | KickerDudeMineTrail Damage -50, DamageScaleType 3 -> KickerDudeMineOC items | unknown | [wiki-only] fandom; sim unmeasured [v68 table: not in tables; No 1500 field; -50 may mean 50 % of super 1500 = 750 lvl 1 (1500 lvl 11), unverified.] |
| hypercharge stats | +20 % speed, +5 % dmg, +5 % shield | OverchargeSpeed 20, Damage 5, Shield 5 | yes | [confirmed] official Oct 2025 notes + table |

How it works
- Dashes forward toward the aim, always the full range; stops at walls (does not break them). [confirmed] fandom + c3 notes (.task-notes/hyper-wave4/c3.md: normal super stops at the wall, 898 u). Sim: has (env.c native charge, pathfinder lane).
- The dash kicks the first enemy and then bounces to another enemy within 7 tiles not behind a wall, up to 4 enemies. [wiki-only] fandom. Sim: missing as far as the code shows (env.c native_charge_start / charge_contact_tick: one straight lane, Damage once to every enemy within 250 u of the path, no stop on a hit, no re-target). [v68 table: not in tables; Chain numbers not in KickerDudeUlti; 250 u is the sim constant CHARGE_HIT_R.]
- Fang can be damaged, stunned or slowed during the dash. [wiki-only] fandom. Sim: unknown.
- Landing in a lake pushes him to the nearest ground. [wiki-only] fandom. Sim: charge_walkable pulls the end back only for the hypercharged lane.
- Hypercharged (Dragon Kick): goes through walls and drops popcorn along the path. [confirmed] fandom + card text TID_KICKER_DUDE_OVERCHARGE_DESC. Sim: has, RE-IMPLEMENTED (env.c fang_oc_super: straight lane through walls, KickerDudeMineTrail laid every 800 u: spacing is a guess).
- Popcorn does not charge the super (27/02/24). [wiki-only] fandom. Sim: unknown.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status + evidence | same as another rule? |
|---|---|---|---|---|---|
| kick / shoe split | point blank = full kick; a miss throws a 25 % shoe to 9.3 tiles | aimed shot | kick when target <= 2.5 tiles; poke with the shoe at 3-9 tiles to build super | has: spawnfix.c chain | own rule |
| chain dash super | dash 10 tiles, bounce to enemies within 7 tiles (max 4) | dash | 2+ enemies within 7 tiles of each other, first target <= 10 tiles in a clear lane | has wrong: no stop-on-hit, no bounce (env.c) | close to super_engage but multi-target: own rule |
| super stops at walls | wall cuts the dash short | dash | needs a clear lane to the first target | has: c3 notes | part of the chain rule |
| Fresh Kicks | super kill refunds the super | star power | dash at a target with hp <= one super kick | missing: card off (desc_audit KickerDude_unique) | own rule |
| Divine Soles | cuts one hit by 90 % (cap 8 % max hp) every 3 s | star power (passive) | (build choice) | missing: card off (issue47: values not decoded) | own rule |
| Dragon Kick | super through walls + popcorn trail | hypercharge | hyper ready and target behind a wall within 10 tiles | has (re-implemented, spacing guessed): env.c | own rule |
| Roundhouse Kick | 0.5 s stun, 2.33 tiles, needs line of sight | gadget (area) | enemy within 2.33 tiles in the open before a kick combo | has: status_check scene 18 | own rule |

Rule sketches
- fang_kick_or_shoe: target <= 2.5 tiles -> kick; 3-9 tiles and super not full -> throw at target for charge ("fang: shoe poke").
- fang_chain_dash: super ready, target within 10 tiles in a clear lane, another enemy within 7 tiles of it -> super ("fang: chain kicks").
- fang_reset_dash: super ready (Fresh Kicks) and target hp <= 1500 x level scale -> super at it ("fang: kill refunds super").
- fang_dragon_wall: hypercharge ready, target behind a wall within 10 tiles -> hyper + super ("fang: through walls").
- fang_roundhouse: enemy within 2.3 tiles, line of sight -> gadget then kick ("fang: stun combo").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| super chain between enemies | none: one straight lane, hits all enemies passed | stops at first hit, bounces to up to 4 enemies within 7 tiles | fandom; env.c | med | superfix guess / host gap (server code, ChargeType 8) |
| super contact radius | any enemy within 250 u of the path | the kick target | env.c CHARGE_HIT_R | low | superfix guess |
| hypercharged popcorn spacing / damage | one trail area each 800 u; damage unmeasured | 1500 per piece | fandom; env.c | low | superfix guess |
| Fresh Kicks, Divine Soles | off | live | desc_audit | low (build choice) | host: card kinds not implemented |

## 6. Planner note
super_role: engage_dash (primary), finisher (with Fresh Kicks). Why: a 10-tile always-max-range dash that hits for 1500+ and chains; roles.py gives Charge on an assassin engage_dash, and avoid_brawl (range 2.67 <= 4) already applies.

## 7. Gaps
- Measure in the sim: what the super does when it meets an enemy (stop or pass through) and whether any bounce happens.
- Reload, ammo, kick range, projectile speed: no live number from fandom or gamewith; table only.
- Hypercharged popcorn damage in the sim (KickerDudeMineTrail Damage -50 with DamageScaleType 3: unclear base).
- Super charge per kick vs per shoe (75 vs 75 %?): measure.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Fang - fandom (stored copy): numbers, chain mechanics, history to 25/11/25.
2. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ - official, 12 May 2026: HP 4500 -> 4800.
3. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-june-2025/ - official, 13 Aug 2025: super 1200 -> 1500.
4. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-october-2025 - official, 24 Nov 2025: hypercharge stats, shield card.
5. https://seemeta.com/en/brawl-stars/balance-changes - community (updated 7 Dec 2026): Fang HP 4500 -> 4800.
6. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/, .../release-notes-august-2026, .../game-updates/release-notes-november-2026/ - official: no Fang balance change after the build (NanoPower and Brawl Arena only).
7. https://www.noff.gg/brawl-stars/app/brawler/fang - failed (client_error).
8. Local: /home/user/bsrl-game/assets/csv_logic (characters, skills, projectiles_logic, area_effects_logic, items, cards); bsrl-sim engine/native/loader/env.c (native charge, fang_oc_super), spawnfix.c (chain), notes/desc_audit.md, notes/issue47.md, notes/history/issue63.md, status_check.py; /mnt/project-files/.task-notes/hyper-wave4/c3.md.

SUMMARY | Fang | KickerDude | values confirmed=9 unconfirmed=11 | behaviours confirmed=0 single-source=0 no-source=0 | custom rules=7 (sim has=4 wrong=1 missing=2 unknown=0) | mismatches high=0 med=1 low=3 | top: super never bounces between enemies; one straight lane hits everyone passed
