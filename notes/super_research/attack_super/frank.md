# Frank (codename HammerDude), batch 10

## 1. Identity
- Live name Frank, codename HammerDude, class tank (Heavyweight until 27/10/21), rarity Epic [confirmed: S1 + S2].
- HP: live 13600 at lvl 11 since the Feb 2026 notes (14000 -> 13600) = sim Hitpoints 6800 lvl 1 (6800 + 10*680 = 13600)
  [confirmed: S3 + sim table].
- Move speed: live "fast" [wiki-only: S1]; sim Speed 770 = 2.57 tiles/s [unconfirmed: tried S1, S2 (no number)]. [v68 table: table only, characters HammerDude Speed = 770 (2.57 tiles/s)]
- Playstyle: slow-swinging hammer tank; wide piercing shockwaves at 6 tiles, a wall-breaking 2 s stun super, punishes
  groups that bunch up; easily kited and interrupted.

## 2. Main attack: Hammer Hit
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 2480 lvl 11 on the 2023 copy (1240 lvl 1, set 07/04/21) | Damage 1160 (2320 lvl 11; host measured 2320, issue47) | differs from old copy | [unconfirmed: tried S2 (stored 2023), S3-S7 (no Frank damage line)] [v68 table: different, skills HammerDudeWeapon Damage = 1160 (2320 lvl 11); Live figure is a 2023 stored copy (1240 lvl 1); v68 table 1160, matching host measurement 2320.] |
| range | 6 tiles (since 27/9/18) | CastingRange 18 = 6.0 tiles | yes | [confirmed: S1 + S2 + sim] |
| reload | 0.8 s | RechargeTime 800 | yes | [confirmed: S2 + sim] |
| ammo | not stated | MaxCharge 3 | ? | [unconfirmed: tried S1, S2] [v68 table: table only, skills HammerDudeWeapon MaxCharge = 3] |
| projectiles per swing | "4 Nita blasts" (shockwave) | NumBulletsInOneAttack 4, DamageOnlyWithOneProj | yes | [confirmed: S1 + sim] |
| spread | 65 deg (S2) | Spread 130 | not flagged (unit unclear) | [wiki-only: S2] [v68 table: confirmed, skills HammerDudeWeapon Spread = 130 (65 deg if Spread = 2 x degrees); matches if the source quotes the half-angle (table Spread is the full fan in degrees, gadget_check.py); same 2:1 for 7 brawlers] |
| projectile speed | 5000 | Speed 5000 | yes | [confirmed: S2 + sim] |
| width | not stated | Radius 150 (0.5 tile) | ? | [unconfirmed: tried S1, S2] [v68 table: table only, projectiles_logic HammerDudeProjectile Radius = 150 (0.5 tile)] |
| windup | 1.3 s, cannot move | ActiveTime 700 + MsBetweenAttacks 600 = 1300 ms, no CanMoveAtSameTime | yes | [confirmed: S1 + sim] |
| hits to charge super | 3 (37.2 % per hit) + trait: charges from damage taken | UltiChargeMul 120 | ? | [wiki-only: S2] [v68 table: not in tables; Hits-to-charge is a formula result; UltiChargeMul 120 matches quote but no table field gives 3 hits / 37.2 %.] |

**How it works**
- Long windup (1.3 s) standing still, then the hammer slams and sends a wide cone shockwave out to 6 tiles
  [confirmed: S1 + sim ActiveTime/MsBetweenAttacks]. Sim: shipped weapon code with these rows.
- The shockwave pierces brawlers and hits every enemy in the cone, one damage instance per target (4 projectiles,
  DamageOnlyWithOneProj) [confirmed: S1 "can hit multiple enemies" + sim PiercesCharacters]. Sim: same.
- Walls block it; only the super breaks walls [single-source (wiki-only): S1]. Sim: HammerDudeProjectile has no PiercesEnvironment, same.
- A stun or knockback during the windup cancels the swing (and the super) [single-source (wiki-only): S1]. Sim: unknown.
- No falloff, knockback or status on the plain attack [confirmed: S1 + sim card]. Sim: same.
- Hypercharge makes swings fast: HammerDudeOverchargedWeapon ActiveTime 300 / MsBetweenAttacks 200 [single-source: sim
  table only, tried S1, S2]; S4 (12 May 2026) fixed "Frank no longer trigger 3 hits with 1 ammo when Hypercharge is
  active" [confirmed: S4 official]. Sim: hypercharge fixed (task notes: Frank 5208 x10 "works").
- Power Grab star power: a kill gives +15 % damage for 12 s (Feb 2026: 25 % -> 15 %) [confirmed: S3 + sim]. Sim: has it,
  measured 2320 -> 2668 = 1.150 x (notes/issue47.md).

## 3. Super: Stunning Blow
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1240 / 2480 | Damage 1240 | yes | [confirmed: S2 + sim] |
| range | 7 tiles (since 27/9/18) | CastingRange 21 = 7.0 tiles | yes | [confirmed: S1 + S2 + sim] |
| width | 1.67 tiles | Radius 250 (0.83 tile half-width = 1.67 wide) | yes | [confirmed: S2 + sim] |
| projectiles | 4 (cone, as the attack) | NumBulletsInOneAttack 4, Spread 130 | yes | [wiki-only: S2 spread 65 deg] [v68 table: confirmed, skills HammerDudeUlti NumBulletsInOneAttack = 4] |
| projectile speed | 6000 | Speed 6000 | yes | [confirmed: S2 + sim] |
| stun | 2 s | StunLengthMS 2000 | yes | [confirmed: S1 + S2 + sim] |
| windup | not stated | ActiveTime 1200, MsBetweenAttacks 1100 | ? | [unconfirmed: tried S1, S2] [v68 table: table only, skills HammerDudeUlti ActiveTime = 1200] |
| wall break | breaks obstacles in the cone | PiercesEnvironmentLikeButter | yes | [confirmed: S1 + sim] |

**How it works**
- Bigger slam: a wider cone shockwave to 7 tiles after a ~1.1 s windup, piercing all enemies and dealing 1240 lvl 1
  [confirmed: S1 + S2 + sim]. Sim: shipped code.
- Every enemy hit is stunned for 2 s [confirmed: S1 + S2 + sim]. Sim: has it, but by a host re-implementation:
  the client never reads StunLengthMS, and Frank's super hits do not reach the hit code, so env.c's damage root applies
  the stun (notes/history/issue19.md, superfix_cc.c); status_check scene 4 checks the target cannot move or fire for 40 ticks.
- Destroys walls and bushes it passes through [confirmed: S1 + sim PiercesEnvironmentLikeButter]. Sim: shipped code
  (sim: unknown whether every wall type breaks; not measured here).
- A stun or knockback during the windup cancels the super [single-source (wiki-only): S1]. Sim: unknown.
- Super charges from hits (3) and from damage taken (trait, 20 % rate since 2021) [single-source (wiki-only): S2]. Sim: unknown for the trait.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| slow piercing cone swing | 1.3 s rooted windup, cone to 6 tiles, hits all in it | aimed shot | enemy 3-6 tiles and not able to leave the cone in 1.3 s (slow, stunned, or 2+ grouped); never into a fast diver at < 2 tiles | has it (shipped code, rows match) | own rule |
| stun super | 2 s stun on everyone in a 7-tile cone | aimed shot (area cone) | 2+ enemies within 7 tiles, or one enemy within 5 tiles while a teammate can follow up | has it (host re-impl in env.c, status_check scene 4) | own rule (closest: super_engage, but ranged, no dash) |
| super breaks walls | removes cover in the cone | aimed shot | enemy camping behind a wall within 7 tiles; opening a lane in Heist / Brawl Ball | has it (PiercesEnvironmentLikeButter) | own rule |
| windup interrupt | stun / knockback cancels his swing | passive (weakness) | do not start a swing when an enemy with a stun or knockback is within its range | unknown | own rule |
| Power Grab | +15 % damage for 12 s after a kill | passive | push on after a kill | has it (issue47, 1.150 x) | own rule |

Rule sketches
- hammer_cone: enemy within 6 tiles and (target slowed / stunned or 2+ enemies inside a 65 deg cone or target hp < 1
  swing) and no enemy within 2 tiles -> swing at the target ("1.3 s windup: only hit what cannot leave").
- stun_slam: super ready and (2+ enemies within 7 tiles in one cone or 1 enemy within 5 tiles with an ally within 6
  tiles of it) -> fire super ("2 s stun on everyone in the cone").
- wall_open: super ready and target within 7 tiles behind a wall -> super through the wall ("Stunning Blow breaks cover").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| main attack damage | 1160 lvl 1 (2320 lvl 11) | 1240 / 2480 on the 2023 wiki copy; no 2024-26 line found | S2, S3-S7 | low (may be stale wiki) | unknown (likely the table is current) |
| Sponge star power | not implemented (issue47 "no number to use") | now 10 % damage reduction (Feb 2026) | S3, notes/issue47.md | low (star power) | host: no hook |
| windup cancel by stun / knockback | not checked | cancels swing and super | S1 | low until measured | unknown |

## 6. Planner note
- super_role: zone + finisher (stun). Why: a ranged 7-tile cone that stuns everyone 2 s and breaks walls; it sets up kills
  for the team rather than moving Frank.

## 7. Gaps
- Live main attack damage after 2023 (1160 vs 1240 lvl 1): no 2024-2026 source; measure nothing, check official notes 2024-25.
- Whether a stun / knockback cancels his windup in the sim: measure a Frank swing interrupted by a Shelly super.
- Move speed number, ammo 3, attack width: sim table only.
- Super-charge trait (damage taken) in the sim: measure charge after 2000 damage taken with no hits dealt.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Frank - fandom (stored copy, history to 21/12/20): text, ranges, 1.3 s windup, stun 2 s, wall break.
2. https://liquipedia.net/brawlstars/Frank - liquipedia (stored copy, history to 24/10/23): damage, reload, speeds, width, hits.
3. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-february-2026/ - official, 31 Mar 2026: HP 14000 -> 13600, Power Grab 25 -> 15 %, Sponge 15 -> 10 %.
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-april-2026/ - official, 12 May 2026: hypercharge 3-hit bug fix.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official, 3 Aug 2026 (Aug 4 maintenance): only a NanoPower and Arena line.
6. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ - official, 1 Sep 2026: no Frank lines.
7. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026 - official, 11 Nov 2026: no Frank lines.
8. /home/user/bsrl-sim notes/history/issue19.md, issue47.md, history/issue64.md, superfix_cc.c, status_check.py; game tables
   /home/user/bsrl-game/assets/csv_logic (skills.csv, projectiles_logic.csv); sim card HammerDude.md.

SUMMARY | Frank | HammerDude | values confirmed=13 unconfirmed=8 | behaviours confirmed=8 single-source=4 no-source=0 | custom rules=5 (sim has=4 wrong=0 missing=0 unknown=1) | mismatches high=0 med=0 low=3 | top: main attack 1160 lvl 1 vs 1240 on 2023 wiki (likely stale)
