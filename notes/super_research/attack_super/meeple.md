# Meeple (codename Meeple): main attack and super

"Meeple" is the live name too (texts.csv TID_MEEPLE = MEEPLE). Live numbers are scarce: the fandom page failed
(client_error), seemeta's card did not render, and the web search budget ran out, so most numbers rest on the table and
the in-game texts. Build window: the June 2026 Rage Quit nerf (radius 2000 -> 1600) is in the table.

## 1. Identity
- Live name Meeple; codename Meeple; class Controller (table class) [unconfirmed: tried noff, seemeta]; rarity Epic (cards.csv Meeple_unlock epic) [unconfirmed: table only].
- HP: sim 3300 lvl 1 (6600 lvl 11). Live [unconfirmed: tried seemeta (card not in the read part), noff (no HP), fandom (failed)]. [v68 table: table only, characters Meeple Hitpoints = 3300 (6600 lvl 11)]
- Move speed: sim 720 (normal). Live [unconfirmed: same sources]. [v68 table: table only, characters Meeple Speed = 720 (2.4 tiles/s)]
- Playstyle: mid-range controller with a strong, slightly homing single shot; the super is a team buff zone that lets
  every allied shot inside it go through walls (a board-game "cheat").

## 2. Main attack: Boomhaven
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | not found | 1260 (2520 at lvl 11) | ? | [unconfirmed: tried seemeta, noff, fandom] [v68 table: table only, skills MeepleWeapon Damage = 1260 (2520 lvl 11)] |
| range | not found | 23 / 3 = 7.67 tiles | ? | [unconfirmed: same] [v68 table: table only, skills MeepleWeapon CastingRange = 23 (7.67 tiles)] |
| reload | not found | 1700 ms | ? | [unconfirmed: same] [v68 table: table only, skills MeepleWeapon RechargeTime = 1700] |
| ammo | not found | MaxCharge 3 | ? | [unconfirmed: same] [v68 table: table only, skills MeepleWeapon MaxCharge = 3] |
| projectiles per shot | 1 ("a powerful projectile") | NumBulletsInOneAttack 1 | yes | [confirmed] texts.csv + table |
| homing | slight, towards the nearest enemy | TravelType 4, SteerStrength 2 (deg/tick), SteerIgnoreTicks 5, HomeDistance 5 (500 u = 1.67 tiles), SteerLifeTime 15 | yes | [confirmed] texts.csv + noff + table |
| projectile speed | not found | 3000 u/s (10 tiles/s) | ? | [unconfirmed: table only] [v68 table: table only, projectiles_logic MeepleProjectile Speed = 3000 (10 tiles/s)] |
| width | not found | Radius 101 | ? | [unconfirmed: table only] [v68 table: table only, projectiles_logic MeepleProjectile Radius = 101] |
| time between shots | not found | Cooldown 500 ms (most brawlers 250) | ? | [unconfirmed: table only] [v68 table: table only, skills MeepleWeapon Cooldown = 500] |
| hits to charge super | not found | UltiChargeMul 70 | ? | [unconfirmed: table only] [v68 table: table only, characters Meeple UltiChargeMul = 70] |

How it works
- Straight shot that, after 5 ticks (250 ms), turns up to 2 degrees per tick toward the nearest enemy within 1.67 tiles of the projectile, for its 15-tick life. [confirmed] texts.csv + noff ("slightly home in") + table. Sim: has it (hyper.c on_travel steers every TravelType 4 projectile with SteerStrength, not only in hypercharge; target radius HomeDistance x 100 u).
- No pierce, blocked by walls unless inside the super's area. [confirmed] texts.csv (super grants the pierce) + table (no pierce flag on MeepleProjectile). Sim: libg default (blocked).
- Do Not Pass Go star power: +300 damage when a shot goes through environment. [confirmed] texts.csv + noff + table Value 300. Sim: card "live" (desc_audit), but the shots never pass walls in the sim (below), so it never triggers.
- Mansions of Meeple gadget: next attack builds dice towers (walls) around the impact and deals damage (table 1000 via MeepleWallWeapon 500 x 2 at lvl 11; noff stored copy says 500). [wiki-only] noff + texts.csv. Sim: missing (issue19-final: MeepleWallSpawn implemented but unreached; swap_weapon_skill not in gadget.c). [v68 table: confirmed, skills MeepleWallWeapon Damage = 500 (1000 lvl 11)]

## 3. Super: Critical Success
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| throw range | not found | CastingRange 15 = 5 tiles, lobbed (Indirect, AutoAttackTargetingType 2) | ? | [unconfirmed: table only] [v68 table: table only, skills MeepleUlti CastingRange = 15 (5 tiles)] |
| area radius | not found | MeepleSuperArea Radius 1000 = 3.33 tiles | ? | [unconfirmed: table only] [v68 table: table only, area_effects_logic MeepleSuperArea Radius = 1000 (3.33 tiles)] |
| duration | 10 s | TimeMs 10000 | yes | [confirmed] noff + table (texts.csv "for <VALUE1> seconds") |
| effect | all team projectiles in the area pierce environment | status MeepleSuperArea: AttackThroughWalls, UltiAttackThroughWalls, AttackPierceCharacters (10 ticks, refreshed) | yes (data) | [confirmed] texts.csv + noff + table |
| damage | none | no Damage | yes | [confirmed] texts.csv + table |
| hypercharge (The Last Rulebender) | larger area; Meeple and teammates walk through walls and over water | MeepleOverchargedSuperArea 1300 (4.33 tiles) + PassWall status (MoveThroughWalls, MoveThroughWater) | yes (data) | [wiki-only] texts.csv + table [v68 table: table only, area_effects_logic MeepleOverchargedSuperArea Radius = 1300 (4.33 tiles)] |
| Rule Bending | +20 % reload speed for allies in the area | Meeple_unique_2 Value 20 | yes (data) | [confirmed] texts.csv + noff + table |

How it works
- Lobbed (over walls) up to 5 tiles; leaves a 3.33-tile zone for 10 s; allies (and Meeple) whose shots start in the zone shoot through walls; the status data also adds pierce through characters. [confirmed] texts.csv + noff + table; pierce-through-characters [unconfirmed: table only, texts mention only environment]. Sim: missing: the area spawns but its status flags have no reader (superfix_status.c "MeepleCheatArea 44 ... have no reader here"; issue19-final).
- Does no damage by itself; its value is letting the team hit enemies hiding behind walls. [confirmed] texts.csv + table. Sim: since the pierce is missing, the super has no effect at all.
- Hypercharge lets the team walk through walls and water inside the bigger zone. [wiki-only] texts.csv. Sim: missing (same reader gap).
- Rage Quit gadget: stun + knockback around Meeple, stronger at low HP; radius 1600 (5.33 tiles) since June 2026, cooldown 20 s. [confirmed] official June 2026 + seemeta + table. Sim: has it (superfix_cc.c HpBasedStun; issue19-final measured).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status + evidence | same as another rule? |
|---|---|---|---|---|---|
| homing shot | turns 2 deg/tick toward an enemy within 1.67 tiles | aimed shot | moving targets at 4-7.67 tiles; aim slightly ahead | has (hyper.c steer) | own rule (no special action) |
| wall-pierce zone | team shots in a 3.33-tile zone go through walls, 10 s | area (lobbed, buff) | enemies behind walls / in cover within 7.67 tiles; 1+ ally near; siege / hold modes | missing (status flags unread) | own rule |
| Do Not Pass Go | +300 damage through walls | passive | inside own zone, shoot enemies behind walls | wrong in effect (card live, never triggers) | own rule |
| Rule Bending | allies in zone reload 20 % faster | passive (area) | 2+ allies near | missing (card off) | own rule |
| Rage Quit | stun + knockback, stronger at low hp | area gadget | enemy within 5.33 tiles and hp < 50 % | has (superfix_cc) | dash_escape-like peel but area: own rule |
| hyper wall walk | team walks through walls / water in zone | area | escape or flank through a wall | missing | own rule |

Rule sketches
- meeple_cheat_zone: super ready, enemy within 7.67 tiles with a wall between, (ally within 4 tiles or the enemy is behind cover) -> super on own position or between ally and enemy, then attack through the wall ("meeple: shoot through walls").
- meeple_ragequit: Rage Quit ready, enemy within 5 tiles, hp < 50 % -> gadget, then step back ("meeple: peel diver").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| super wall-pierce zone | spawns, does nothing | team shots pierce walls for 10 s | superfix_status.c, issue19-final, texts.csv | high (the super has no effect) | host bug / missing server logic (status reader) |
| hypercharge wall walk | missing | walk through walls and water | same | med | same |
| Do Not Pass Go | never triggers | +300 through walls | desc_audit, texts.csv | low (follows from the super) | host gap |
| Rule Bending | off | +20 % reload in zone | desc_audit, issue47 | low | host: card kind not implemented |
| Mansions of Meeple gadget | unreached | dice-tower walls + damage | issue19-final | low | host: swap_weapon_skill not in gadget.c |
| attack numbers | 1260 / 7.67 tiles / 1.7 s | not found | - | unknown | unchecked |

## 6. Planner note
super_role: utility (primary: team buff zone that lets shots pass walls), zone. Why: no damage, no heal; it changes what the team can hit inside a 3.33-tile area for 10 s. In the sim today it is a no-op, so the planner should not spend it until the pierce is implemented.

## 7. Gaps
- Live attack damage, range, reload, HP: no source read (fandom failed, seemeta card not rendered, search budget out).
- Whether the pierce also covers enemy characters (table AttackPierceCharacters) live.
- Sim: confirm the zone does nothing (shoot from inside the zone at a target behind a wall).

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Meeple - FAILED (client_error).
2. https://www.noff.gg/brawl-stars/brawler/meeple - noff (stored copy): homing shot, super 10 s pierce zone, gadgets, star powers 300 / 20 %.
3. https://www.noff.gg/brawl-stars/app/brawler/meeple - FAILED (client_error).
4. https://seemeta.com/en/brawl-stars/brawlers/meeple - seemeta (read 2026-12-08): tier / win rate only; card not in the text.
5. https://seemeta.com/en/brawl-stars/balance-changes - seemeta: June 2026 Rage Quit 18 -> 20 s, 2000 -> 1600.
6. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official (3 Aug 2026 page): Rage Quit nerf.
7. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026, .../release-notes-august-2026, .../release-notes-november-2026/ - official: no Meeple change.
8. Local: /home/user/bsrl-game/assets/csv_logic (characters, skills, projectiles_logic/skin, area_effects_logic, status_effects_logic, cards), localization/texts.csv (TID_MEEPLE_*); bsrl-sim notes/issue19-final.md, notes/desc_audit.md, notes/issue47.md, engine/native/loader/hyper.c, superfix_status.c, superfix_cc.c, spawnfix.c.

SUMMARY | Meeple | Meeple | values confirmed=6 unconfirmed=15 | behaviours confirmed=0 single-source=0 no-source=0 | custom rules=6 (sim has=2 wrong=1 missing=3 unknown=0) | mismatches high=1 med=1 low=3 | top: super's wall-pierce zone does nothing in the sim (status flags unread)
