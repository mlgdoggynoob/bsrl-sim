# Pearl (codename Cooker), batch 7

Build note: the sim table already has the June 2026 heat change (380 per attack; notes dated 3 Aug 2026), so 68.278.1 is
about Aug 2026 (see Nita.md for the dating). No Pearl change found in the Aug or Nov 2026 notes.

## 1. Identity
- Live name Pearl, codename Cooker, class Damage Dealer, rarity Epic [unconfirmed: tried mobilematters, gamewith, brawlplanet (no rarity field)].
- HP: live 4300 lvl 1 / 8600 lvl 11 [confirmed: brawlplanet 4300, seemeta 8600 = sim 4300].
- Move speed: sim 720; brawlplanet and seemeta list 750 [community: both sites list normal-speed brawlers at 750]. [v68 table: different, characters Cooker Speed = 720 (2.4 tiles/s); brawlplanet/seemeta list 750 for all normal brawlers; their own ~+4 % scale, likely not a real change]
- Playstyle: long-range 6-cookie burst whose damage grows with a Heat bar that fills over time; the super dumps all Heat
  in a wall-breaking, knockback blast around her.

## 2. Main attack: Hot Cookies
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per cookie (no heat bonus) | 280 / 560 | Damage 280 | yes | [confirmed] official Feb 2026 notes "6 x 540 -> 6 x 560" (lvl 11), brawlplanet 280 lvl 1 = table |
| cookies per attack | 6 | 1 bullet per tick, ActiveTime 650 / MsBetweenAttacks 100 (about 6 ticks) | yes | [confirmed] official notes "6 x", clutchpoints 6 |
| range | 9 tiles | CastingRange 27 = 9.0 | yes | [confirmed] brawlplanet, clutchpoints, seemeta = table |
| reload | 1.5 s | RechargeTime 1500 | yes | [confirmed] brawlplanet, clutchpoints, seemeta |
| ammo | 3 | MaxCharge 3 | yes | [unconfirmed: tried brawlplanet, gamewith, clutchpoints (no ammo field)] [v68 table: confirmed, skills CookerWeapon MaxCharge = 3] |
| spread | "20 degrees" | Spread 40 (unit unclear) | n/a | [wiki-only] clutchpoints (2023); not flagged [v68 table: confirmed, skills CookerWeapon Spread = 40 (AttackPattern 1); matches if the source quotes the half-angle (table Spread is the full fan in degrees, gadget_check.py); same 2:1 for 7 brawlers] |
| projectile speed | 4000 | Speed 4000 | yes | [confirmed] clutchpoints = table |
| width / radius | n/a | Radius 100 | ? | [unconfirmed: tried clutchpoints, gamewith] [v68 table: table only, projectiles_logic CookerProjectile Radius = 100] |
| heat used per attack | 380 (was 450) | CookerProjectile CustomUniquePropertyValue -380, UniqueProperty 15 | yes | [confirmed] official June 2026 notes = table |
| heat bar fill time | 12 s (empty to full) | not on the card | ? | [wiki-only] clutchpoints (2023) [v68 table: not in tables; no decoded heat-rate field; Cooker UniqueProperty 17 values 9000 / 75 are candidates, unverified] |
| max heat damage bonus | n/a | not on the card | ? | [unconfirmed: tried gamewith, clutchpoints, mobilematters, brawlplanet] [v68 table: not in tables; no decoded heat-bonus field; UniquePropertyValue2 75 may be a max bonus %, unverified] |
| super charge per hit | 6.5 % per cookie | UltiChargeMul 93 | ? | [wiki-only] clutchpoints (2023) [v68 table: not in tables; charge per hit is a formula result; UltiChargeMul 93 matches notes] |

**How it works**
- Burst of 6 straight cookies fired one after another along the aim with a small spread, single target each (no pierce flag) [confirmed: official "6 x", mobilematters "rapid-fire ... small spread", table AttackPattern 1, no PiercesCharacters]; sim: same (libg weapon).
- Heat bar (shown under the ammo bar) fills passively over time; every attack spends 380 Heat [confirmed: official June 2026 notes + mobilematters]; sim: unknown (heat is libg UniqueProperty 15 on the projectile; no host code or note names heat, and the observation has no heat input).
- Higher Heat = more damage on cookies and on the super [confirmed: mobilematters + gamewith + brawlplanet]; sim: unknown (same reason).
- Can fire while moving [single-source (wiki-only): table CanMoveAtSameTime only]; sim: same.
- Blocked by walls, no knockback on cookies outside Brawl Ball (clutchpoints mentions knockback only in Brawl Ball) [unconfirmed: tried clutchpoints, mobilematters]; sim: unknown.
- Gadgets change the next attack: Overcooked burn (1040 extra over time, card) and Made With Love (heals allies 2800 over time instead, card) [single-source (wiki-only): desc_audit card text, guides give % values]; sim: has them (issue46: Pearl poison and healing seen in host log).

## 3. Super: Let Out Some Steam
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage (min heat) | 1550 / 3100 | CookerUltiExplosion Damage 1550 | yes | [confirmed] gamewith 1550, clutchpoints 3100 lvl 11, seemeta 3100 = table |
| damage at max heat | n/a | not on the card | ? | [unconfirmed: tried gamewith, clutchpoints, brawlplanet] [v68 table: not in tables; max-heat damage is runtime heat logic (UniqueProperty 17), no table field for it] |
| radius | 3.33 tiles | Radius 1000 = 3.33 tiles | yes | [confirmed] clutchpoints 3.33 = table |
| windup | n/a | CastingTime 300 ms, area TimeMs 700 | ? | [unconfirmed: tried clutchpoints, gamewith] [v68 table: table only, skills CookerUlti CastingTime / area_effects_logic CookerUltiExplosion TimeMs = 300, 700] |
| knockback | yes, size n/a | PushbackStrength 50 | partly | [confirmed] mobilematters "knocks back" = table pushback |
| wall break | yes | DestroysEnvironment true | yes | [confirmed] mobilematters, clutchpoints = table |
| heat consumed | all (50 % with Heat Retention) | not on the card | ? | [confirmed] gamewith + mobilematters (all heat; SP halves) |
| super charge from super hits | 38.75 % per enemy hit | UltiChargeUltiMul 100 | ? | [wiki-only] clutchpoints (2023) [v68 table: not in tables; charge per hit is a formula result; UltiChargeUltiMul 100 matches notes] |

**How it works**
- Self-centred circular blast (no aim, AttackFacing), 3.33-tile radius, after a 300 ms cast [confirmed: guides "explosion around Pearl" + table Radius 1000, CastingTime 300]; sim: has it (superfix.c re-creates the area, which libg compiled out; Pearl verified in host runs, .task-notes working notes).
- Destroys walls and bushes in the radius, knocks enemies back [confirmed: mobilematters + clutchpoints + table]; sim: has it (libg area apply with DestroysEnvironment / PushbackStrength).
- Damage grows with the Heat spent; the super empties the Heat bar [confirmed: gamewith + mobilematters]; sim: unknown (superfix passes the scaled base damage; no heat term found).
- Hypercharge (Pyrolytic): leaves a burning area for a few seconds [confirmed: mobilematters + gamewith]; sim: unknown (not checked for this batch).
- Heat Retention: super uses 50 % less Heat; Heat Shield: -20 % damage taken while Heat > 80 % [confirmed: gamewith + mobilematters + card 50 / 80 / 20]; sim: missing (issue47: ulti_consume_heat, heat_shield not implemented).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| heat-scaled damage | cookies and super hit harder at high Heat; each attack spends 380 | stacking (resource bar) | hold fire to build Heat when no enemy within 9 tiles; open on a target with full Heat | unknown (libg UniqueProperty 15, no host note, not in obs) | own rule |
| steam blast | self-centred 3.33-tile blast, scales with Heat | area | enemy within 3 tiles, Heat high, or enemy pushing a low-HP ally | has it (superfix area, verified) | own rule (point_blank is an aimed cone at Shelly's full-damage range; different delivery) |
| wall-breaking super | super removes walls within 3.33 tiles | area | enemy camping behind a wall within 3 tiles; Brawl Ball goal walls | has it (DestroysEnvironment) | own rule |
| knockback blast | pushes enemies out | area | enemy assassin on top of her (within 2 tiles) and hp < 50 % | has it (PushbackStrength 50) | same as super_escape (self area that peels) |
| Heat Shield | -20 % damage while Heat > 80 % | passive | n/a until modelled | missing (issue47) | own rule |

Rule sketches:
- heat_bank: no enemy within 9 tiles and heat known < 80 % -> hold fire, keep moving ("let the oven heat up before poking"). Needs heat in obs.
- steam_blast: super ready and enemy within 3 tiles (better: 2+ enemies or heat high) -> cast super ("full-heat blast in range").
- steam_wall: super ready and enemy behind a wall within 3 tiles -> walk next to the wall, cast super ("open the wall and hit").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Heat damage scaling | unknown, nothing in the host for it | core mechanic of both attack and super | official notes, all guides | high (if libg does not run it) | host gap / unknown (needs a measurement) |
| Heat not in observation | absent | visible bar the player plays around | guides | med | obs contract (would need OBS_VERSION bump) |
| Heat Retention / Heat Shield | absent | 50 % less heat / -20 % damage | gamewith, mobilematters, card | low | host gap (issue47) |
| move speed | 720 | 750 (brawlplanet, seemeta) | brawlplanet, seemeta | low | unknown (sites list every normal brawler at 750) |

## 6. Planner note
super_role: finisher (point-blank blast, strongest at full Heat), utility (wall breaking; knockback peel, as super_escape).

## 7. Gaps
- Max-heat damage multiplier for cookies and super: no source gave it; measure in the sim (super at full vs empty Heat, cookie damage after 12 s idle vs right after a volley).
- Whether libg runs the Heat bar in the host at all (UniqueProperty 15): measure cookie damage across time.
- Ammo 3, cookie width, windup timings: not found live.
- Hit-charge numbers are 2023 guide values.

## 8. Sources
1. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 (31 Mar 2026): damage 6 x 540 -> 6 x 560.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ (3 Aug 2026): heat per attack 450 -> 380.
3. https://www.brawlplanet.com/brawlers/pearl (Dec 2026): HP 4300, 280 per hit, speed 750, range 9, reload 1.5 s.
4. https://clutchpoints.com/gaming/brawl-stars-pearl-guide (2023): 6 cookies, 20 deg spread, speed 4000, 12 s heat fill, super 3.33 tiles, 3100, walls, charge %.
5. https://mobilematters.gg/brawl-stars/brawl-stars-pearl-guide (20 Sep 2023): heat mechanic text, knockback, star powers, hypercharge.
6. https://gamewith.net/brawl-stars/48095 (8 Jun 2025): super 1550, heat text, star powers.
7. https://seemeta.com/en/brawl-stars/brawlers/pearl (Dec 2026): 8600 HP, 560 attack, 3100 super, 9 tiles, 1.5 s.
8. Release notes April, August, November 2026 (supercell.com): no Pearl change.
9. Repo: engine/native/loader/superfix.c (Pearl area re-created), notes/history/issue46.md (gadgets), notes/issue47.md (star powers missing), notes/desc_audit.md (card texts).
10. Failed: https://brawlstars.fandom.com/wiki/Pearl (client_error), https://www.noff.gg/brawl-stars/brawler/pearl (client_error).

SUMMARY | Pearl | Cooker | values confirmed=11 unconfirmed=9 | behaviours confirmed=8 single-source=2 no-source=1 | custom rules=5 (sim has=3 wrong=0 missing=1 unknown=1) | mismatches high=1 med=1 low=2 | top: Heat damage scaling not modelled or verified in the host
