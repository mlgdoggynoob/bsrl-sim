# Buzz (codename RopeDude): main attack and super

Build window: the table has the Feb/Mar 2026 Buzz buff (minimum stun 0.6 s = PullRopeStun CustomValue2 12 ticks) and the
June 2026 super charge 100; no Buzz balance change after the build was found (4 Aug 2026 only touched a Nano-Power).

## 1. Identity
- Live name Buzz; codename RopeDude; class Assassin; rarity Chromatic (game8, stored copy) [wiki-only]. Released 21 Jun 2021.
- HP: sim 5000 lvl 1 / 10000 lvl 11. Live: gamewith 4800 (8 Jun 2025), game8 4200 (2021); no 2025-2026 patch line found for a raise. [unconfirmed: tried game8, gamewith, fandom (no HP), noff, seemeta] [v68 table: different, characters RopeDude Hitpoints = 5000; live gamewith Jun 2025 (game8 4200 from 2021); a later buff before v68 likely]
- Move speed: live "Fast" (game8, gamewith); sim 770 u/s = 2.57 tiles/s (the "fast" tier). [community] game8 + gamewith (qualitative), table number. [v68 table: table only, characters RopeDude Speed = 770 (2.57 tiles/s)]
- Playstyle: short-range brawler with a passive super charge from nearby enemies; the Super grapples to an enemy or wall and stuns around the landing.

## 2. Main attack: Buzz Off (whistle)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per hit | 420 / 840 | 420 (RopeDudeWeapon Damage) | yes | [confirmed] game8 + gamewith + table |
| hits per ammo | 5 in a left-to-right arc | ActiveTime 750 / MsBetweenAttacks 150 = 5 waves, first at once | yes | [confirmed] fandom + game8 + table |
| bullets per wave | not given | 3 (Spread 165, AttackPattern 2), DamageOnlyWithOneProj | n/a | table only: one wave hits once |
| range | "Short" | CastingRange 8 = 2.67 tiles | ? | [unconfirmed: tried fandom, game8, gamewith (no number)] [v68 table: table only, skills RopeDudeWeapon CastingRange = 8 (2.67 tiles)] |
| reload | "Very Fast" | 1000 ms | ? | [community] game8 + gamewith (qualitative only) [v68 table: table only, skills RopeDudeWeapon RechargeTime = 1000] |
| ammo | not given | 3 | ? | [unconfirmed: tried fandom, game8] [v68 table: table only, skills RopeDudeWeapon MaxCharge = 3] |
| attack duration | 0.9 s | 750 ms of waves | close | [wiki-only] fandom [v68 table: different, skills RopeDudeWeapon ActiveTime = 750; MsBetweenAttacks 150, 5 waves; fandom value, date not given] |
| spread | reduced 10 % (Mar 2026) | Spread 165 | not flagged (units) | [wiki-only] official 31 Mar 2026 (no from/to) [v68 table: table only, skills RopeDudeWeapon Spread = 165] |
| projectile speed / width | not given | 4000 u/s, Radius 250 | ? | [unconfirmed: tried fandom, game8] [v68 table: table only, projectiles_logic RopeDudeProjectile Speed = 4000 (13.3 tiles/s)] |
| super charge rate | 100 (from 96, June 2026) | UltiChargeMul 100 | yes | [confirmed] official June 2026 notes + seemeta + table |

How it works
- Five sound waves swept left to right in an arc; each wave pierces enemies. [confirmed] fandom ("piercing") + game8 + table PiercesCharacters. Sim: libg's attack code runs the table rows.
- Hitting all five needs point-blank range or circling the target. [wiki-only] fandom. Sim: same geometry (libg).
- Blocked by walls. [unconfirmed: tried fandom (not stated)]. Sim: libg default projectile.
- Can move while attacking. [unconfirmed: tried fandom]. Sim: table CanMoveAtSameTime.
- Trait: his Super charges while enemies are within 6 tiles of him, 6.67 % per second per enemy (15 s for one enemy), also from enemies in bushes or invisible. [confirmed] fandom + game8 + table RopeDudeSuperChargeArea (r 1800, CustomValue 270 of 4000 per s). Sim: has it (superfix_status.c EnemyChargeSuper 26, every SC_TICKS 20 ticks; rate a host guess that matches the wiki).

## 3. Super: Torpedo Throw
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| throw range | "Very Long" | CastingRange 30 = 10 tiles | ? | [unconfirmed: tried fandom, game8, gamewith (no number)] [v68 table: table only, skills RopeDudeUlti CastingRange = 30 (10 tiles)] |
| buoy speed / width | +3 % in Mar 2026 (no number) | 3800 u/s, Radius 150 | ? | [wiki-only] official 31 Mar 2026 [v68 table: table only, projectiles_logic RopeDudeUltiProjectile Speed = 3800] |
| stun, minimum | 0.6 s (from 0.5, Mar 2026) | PullRopeStun CustomValue2 12 ticks = 0.6 s; host GR_STUN_MIN 10 = 0.5 s | table yes, host no | [confirmed] official + seemeta + table |
| stun, maximum | 1.5 s | CustomValue 30 ticks = 1.5 s; host GR_STUN_MAX 30 | yes | [confirmed] fandom + game8 + table |
| stun radius | 2.33 tiles | PullRopeStun Radius 700 = 2.33 tiles; host GR_STUN_R 600 = 2 tiles | table yes, host no | [confirmed] fandom + table |
| pull speed | not given | host GR_SPEED 3800 [?] | ? | [unconfirmed: tried fandom, game8] [v68 table: not in tables; no pull-speed field in RopeDudeUlti or PullRopeStun; host GR_SPEED 3800 equals the buoy projectile Speed] |
| damage | none | none | yes | [confirmed] fandom + table |
| hypercharge | torpedo reusable after a wall hit | OverchargedProjectiles row; host refills the super on a wall hit | yes | [confirmed] gamewith + noff + host superfix_moves.c |
| hypercharge stats | gamewith: +25 % speed, +15 % dmg, +15 % shield (2025) | Overcharge Speed 20, Damage 5, Shield 5 | no | [community] gamewith (pre-28/10/25 copy) [v68 table: different, characters RopeDude OverchargeSpeedPercent = 20; OverchargeDamagePercent 5, OverchargeShieldPercent 5 vs live 15/15; gamewith copy predates 28 Oct 2025] |

How it works
- A straight buoy; if it hits an enemy or a wall, Buzz pulls himself there; a miss does nothing. [confirmed] fandom + game8 + noff (hit enemy or wall); the miss case [unconfirmed: tried fandom, game8]. Sim: has it (superfix_moves.c: end reason 2-4 pulls, reason 1 = range end, no pull; task notes: char pull 1200 u, wall pull 1649 u).
- On landing every enemy within 2.33 tiles is stunned, 0.6 s after the shortest pull up to 1.5 s after a long one. [confirmed] fandom + official + table. Sim: has it wrong: radius 600 not 700, minimum 10 not 12 ticks, scale to 3000 u a guess.
- If the hooked enemy moves, Buzz is pulled to its new position, even behind a wall. [wiki-only] fandom. Sim: missing (superfix_moves.c clears the follow target and pulls to where it hit).
- He passes over obstacles and water while pulled, and is not immune to damage. [wiki-only] fandom. Sim: straight dash (env_dash_start, Bull's straight-path flags); wall pass [unconfirmed: not measured]; no immunity (same).
- Pulled, stunned or knocked back mid-flight interrupts it. [wiki-only] fandom. Sim: unknown.
- Reserve Buoy gadget fills the super but the next torpedo does not stun. [confirmed] fandom + game8 + desc_audit. Sim: has it (gadget.c BUOY + gadget_buoy_nostun, measured in notes/history/issue46.md).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status + evidence | same as another rule? |
|---|---|---|---|---|---|
| proximity super charge | super fills 6.67 %/s per enemy within 6 tiles | passive (area) | hover 4-6 tiles from enemies, out of their range, to charge | has: superfix_status.c EnemyChargeSuper | own rule (Cordelius has the same trait: shared rule) |
| grapple to enemy | pull to the hit enemy | dash (aimed shot) | enemy within 10 tiles, hp < 60 % or isolated, no wall between the line and target | has, wrong on a moving target: superfix_moves.c | super_engage (generic) for the engage part |
| grapple to wall | pull to a wall tile | dash (aimed shot) | escape when hp < 35 %: aim at a wall away from enemies | has: superfix_moves.c wall pull | dash_escape |
| distance stun | 0.6-1.5 s stun in 2.33 tiles at landing, longer after a longer pull | area at landing | throw from 7-10 tiles for the long stun, then burst with 5 waves | has wrong (r 600, min 0.5 s): superfix_moves.c guesses | own rule |
| point-blank waves | 5 piercing waves, all hit only up close | aimed shot | attack within 1.5 tiles, best right after the stun | has: libg | point_blank-like but main attack: own rule |

Rule sketches
- buzz_hover_charge: super not full, nearest enemy 4-6 tiles, enemy not stronger at range -> keep distance 4-6 ("buzz: charge from proximity").
- buzz_long_stun: super ready, target 6-10 tiles, line clear, target hp < 70 % -> super at target, then attack ("buzz: long pull = long stun").
- buzz_wall_escape: hp < 35 %, super ready, wall tile 5-10 tiles away from enemies -> super at the wall ("buzz: grapple escape").
- buzz_close_waves: target within 1.5 tiles or stunned -> attack ("buzz: all 5 waves land").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| stun radius | 600 u (2 tiles) | 2.33 tiles (table 700) | fandom + table | med | superfix guess (table row PullRopeStun not read) |
| minimum stun | 10 ticks (0.5 s) | 0.6 s (table 12 ticks) | official 31 Mar 2026 + table | low | superfix guess (table value not read) |
| pull on a moving target | to the hit point | follows the enemy | fandom | med | superfix guess |
| hypercharge stats | 20 / 5 / 5 % | 25 / 15 / 15 % (2025 copy) | gamewith | low | unknown (likely the 28/10/25 change; source stale) |
| star powers (Tougher Torpedo, Eyes Sharp) | off | live | desc_audit RopeDude_unique/_2 | low (build choice) | host: card kinds not implemented |

## 6. Planner note
super_role: engage_dash (primary: grapple onto a target with an area stun) and escape_dash (grapple to a wall). Why: the super moves Buzz and its value is the stun at the landing; no damage of its own.

## 7. Gaps
- Live HP (5000 in the table vs 4800 in a 2025 guide): no patch line found.
- Range, reload, pull speed: no live number in any source tried.
- Whether the sim's pull crosses walls and water, and whether CC interrupts it: measure.
- Stun scaling: the host scales over 0-3000 u; the live curve is not documented.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Buzz - fandom (stored copy): 5 piercing waves, 0.9 s, stun 0.5-1.5 s, radius 2.33 tiles, trait 6 tiles 6.67 %/s, moving-target pull, history to 2021.
2. https://game8.co/games/Brawl-Stars/archives/333955 - game8 (stored copy): 5 x 420, HP 4200 (2021), stun 0.5-1.5 s, Reserve Buoy.
3. https://gamewith.net/brawl-stars/48082 - gamewith (8 Jun 2025): HP 4800, 420 x 5, hypercharge stats and wall reuse.
4. https://noff.gg/brawl-stars/app/brawler/buzz - noff (stored copy): texts, hypercharge reuse, bush vision gadget.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 - official (31 Mar 2026): spread -10 %, buoy +3 % speed, min stun 0.5 -> 0.6 s.
6. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official (stored 2026-11-11): super charge 96 -> 100; 4 Aug Nano-Power only.
7. https://seemeta.com/en/brawl-stars/balance-changes - seemeta: same lines.
8. Local: /home/user/bsrl-game/assets/csv_logic (skills, projectiles_logic, area_effects_logic PullRopeStun / RopeDudeSuperChargeArea, characters); bsrl-sim engine/native/loader/superfix_moves.c (grapple guesses), superfix_status.c, gadget.c, gadget_self.c; notes/history/issue46.md, notes/issue19-final.md; /mnt/project-files/.task-notes/hyper5/c.md.

SUMMARY | Buzz | RopeDude | values confirmed=8 unconfirmed=14 | behaviours confirmed=0 single-source=0 no-source=0 | custom rules=5 (sim has=3 wrong=2 missing=0 unknown=0) | mismatches high=0 med=2 low=3 | top: landing stun radius 2 tiles in sim vs 2.33 live
