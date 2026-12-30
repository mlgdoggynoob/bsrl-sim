# Draco (codename DragonRider) - attack and super research (batch 3)

Build note: the tables carry values from patches up to 4 Aug 2026 (Meg's rework, R-T legs 1240, Carl 820) and not the
1 Sep 2026 changes, so build 68.278.1 is about Aug 2026. "After build" below means after that.

## 1. Identity
- Live name Draco, codename DragonRider, class tank, rarity Legendary (table `DragonRider_unlock` Rarity=legendary; fandom) [confirmed].
- HP lvl 1: sim 5600; live 5500 on gamewith (8 Jun 2025); a +100 like Meg's 16/12/25 HP buff is likely but not found [unconfirmed: tried fandom (stored copy), gamewith, noff (failed)]. [v68 table: different, characters DragonRider Hitpoints = 5600; Live 5500 is gamewith 8 Jun 2025, older than the ~Aug 2026 build.]
- Move speed: sim 720 (normal); live "normal" (gamewith) [confirmed].
- Playstyle: short-range tank who pokes with a lance (double damage at the tip), then mounts a dragon for 10 s of flamethrower.

## 2. Main attack: Lance Stab
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 700 / 1400 | 700 | yes | [confirmed] gamewith + table |
| tip damage (last 30 % of range) | 2x = 1400 / 2800 | DamagePercentStart/End 200 from 700 to 1000 promille | yes | [confirmed] fandom + table |
| range | "normal" | CastingRange 12 = 4.0 tiles | n/a | [wiki-only] table only [v68 table: table only, skills DragonRiderWeapon CastingRange = 12 (4 tiles)] |
| reload / ammo | "very fast" | 1000 ms / 3 | plausible | [wiki-only] table; gamewith word only [v68 table: table only, skills DragonRiderWeapon RechargeTime = 1000; MaxCharge 3] |
| projectiles per shot | 1 beam | 1, PiercesCharacters | yes | [confirmed] fandom + table |
| projectile speed / radius | n/a | 3800 u/s / 200 | n/a | [unconfirmed: tried fandom, gamewith] [v68 table: table only, projectiles_logic DragonRiderProjectile Speed = 3800; Radius 200] |
| hits to charge super | none: charges from damage TAKEN (2.4x max HP) | UltiChargeMul 100, UltiChargeUltiMul 80 | unknown | [wiki-only] fandom [v68 table: confirmed, characters DragonRider ChargeUltiFromDamage = 240 (2.4x)] |

**How it works**
- Straight piercing thrust, 4 tiles; every enemy on the line is hit [confirmed: fandom + table PiercesCharacters]. Sim: same (table projectile).
- Damage doubles in the outer part of the range (table: 200 % from 70 % to 100 % of the flight) [confirmed: fandom + table]. Sim: libg's DamagePercent columns, so same (not measured).
- Beam radius doubles at max range per fandom [single-source (wiki-only)]; table has no growth column for this projectile. Sim: radius stays 200 (unknown if live really grows).
- Super charges from damage he takes, not damage he deals [single-source (wiki-only): fandom]. Sim: unknown (no host code found for charge-on-damage-taken; issue notes silent).
- hyper_notes: Draco's attack showed 0 damage in an audit only at PayloadTrack spots (no host bug) [single-source (community): repo note]. Sim: works.

## 3. Super: Dragon Solo (MountUp)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| duration | 10 s, recast resets | CustomValue 200 ticks = 10 s | yes | [confirmed] fandom + table |
| ammo refund on mount | 50 % | CustomValue2 50 | yes | [confirmed] fandom + table |
| cast delay | n/a | CastingTime 500 ms | n/a | [unconfirmed: tried fandom, gamewith] [v68 table: table only, skills DragonRiderUlti CastingTime = 500] |
| mounted speed | +20 % (15 -> 20 in May 2026 notes) | DragonRiderUltiSpeed +20 % (720 -> 864) | yes | [confirmed] patch notes Apr/May 2026 + table |
| mounted damage reduction | 20 % (May 2026), 25 % since 11 Nov 2026 | ShieldPercent 20 | no (after build) | [confirmed] patch notes Nov 2026 |
| flame damage | 70 / 140 per flame, 4 flames per volley | Damage 70, NumBullets 4, Spread 90 | yes at build | [confirmed] table + gamewith "1280/s" (= 4 x 70 / 0.22 s) |
| super damage card | 1120 -> 1620 on 11 Nov 2026 | (none) | no (after build) | [confirmed] official notes Nov 2026; what 1120 counts is unclear |
| flame rate / fuel | one volley per 0.22 s, 8.8 s full bar | RechargeTime 220, MaxCharge 40, HoldToShoot | yes | [confirmed] fandom + table |
| flame range | "normal" | CastingRange 17 = 5.67 tiles | n/a | [wiki-only] table [v68 table: table only, skills DragonRiderDragonWeapon CastingRange = 17 (5.67 tiles)] |
| flame speed / radius | n/a | 3500 u/s, Radius 250, grows 10 -> 100 % | n/a | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic DragonRiderDragonProjectile Speed = 3500; Radius 250; ScaleStart 10 -> ScaleEnd 100] |

**How it works**
- On cast he mounts for 10 s; the weapon swaps to the dragon's flamethrower and back at dismount [confirmed: fandom + table SecondarySkill]. Sim: has it (superfix_cc weapon swap, superfix_status MountUp tick; status_check scene 5 ok).
- Flames: a cone of 4 projectiles per volley, hold to fire, fuel bar like Amber's [confirmed: fandom + table]. Sim: table data, same.
- Close targets take the most damage (more of the 4 flames land) [single-source (wiki-only): fandom]. Sim: emerges from the cone, not a falloff column.
- Mount gives +20 % speed and 20 % damage reduction, re-added every tick [confirmed: notes + table]. Sim: has it (stacking status counted once).
- Ammo while mounted: the new skill instance starts full in the sim; live refunds 50 % of lance ammo [single-source (wiki-only): fandom]. Sim: has it wrong? (issue19 open item: "ammo while mounted is the new instance's (full)").
- 11 Nov 2026: "more consistent damage application" for the super [confirmed: official]. Sim: older behaviour (after build).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| lance tip | 2x damage in the outer 30 % (about 2.8-4 tiles) | aimed shot | enemy 2.8-4 tiles away; keep that gap | has it (table columns) | like point_blank inverted: own rule |
| pierce line | hits all enemies on the line | aimed shot | two enemies roughly in line within 4 tiles | has it | own rule (minor) |
| charge from damage taken | super fills from 2.4x max HP of damage received | passive | tanking fire; super ready mid-fight | unknown (no host code seen) | own rule |
| Dragon Solo mount | 10 s flamethrower, +20 % speed, -20 % damage | summon-like transform | enemy within ~5.5 tiles, or hp < 50 % to engage/escape | has it (shield 20 % vs live 25 %) | super_engage |
| recast reset | recast while mounted resets to 10 s | super | super charged again while mounted | unknown | own rule |
| Shredding heal | mount heals 25 % max HP (1375 / 2750) | passive (star power) | hp < 60 % when super ready | missing (issue47 ulti_heal_self) | heal_panic-like: own rule |
| Expose | every 5 s next stab: target takes +35 % damage 5 s | stacking/mark | before a teammate burst | missing (issue47) | own rule |
| Last Stand | can't drop under 1 HP for 2 s | passive gadget | hp < 15 % under fire | has it (gadgets_batch3) | own rule |

Rule sketches:
- tip_band: enemy at 2.8-4.0 tiles and lance ammo >= 1 -> stab at enemy, hold that gap ("lance tip 2x").
- pierce_line: 2+ enemies within 4 tiles and within 15 degrees -> stab along them ("lance pierces").
- tank_to_charge: super < 100 %, hp > 60 %, enemies shooting -> stay in their range near cover ("Draco charges from damage taken").
- dragon_refresh: mounted, super charged, mount time < 3 s -> recast ("reset dragon timer").
- shredding_heal: hp < 60 %, super ready, has Shredding -> cast super ("mount heals").
- expose_open: Expose ready, teammate within 5 tiles of target -> stab first ("mark before burst").
- last_stand: hp < 15 %, enemy damage incoming, gadget ready -> Last Stand ("can't die 2 s").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| mounted damage reduction | 20 % | 25 % (11 Nov 2026) | official notes Nov 2026 | med | patch after 68.278.1 |
| dragon flame damage | ~1270/s lvl 1 (70 x 4) | card 1120 -> 1620 (+45 %), "more consistent" | official notes Nov 2026 | high | patch after 68.278.1 |
| ammo after mount | new instance full | 50 % refund | fandom; issue19 | low | host gap (issue19 open) |
| HP | 5600 | 5500 on gamewith Jun 2025 | gamewith | low | unknown (probably a Dec 2025 buff the sim already has) |
| Shredding / Expose | not done | heal 25 %, +35 % damage mark | fandom, gamewith | med | host gap (issue47) |

## 6. Planner note
super_role: engage_dash + heal_self (with Shredding); mount when within ~5.5 tiles of enemies; the 25 % (live) damage cut
also makes it a shield-ish escape. Lance gets a tip_band rule like snipe_band at 2.8-4 tiles.

## 7. Gaps
- What "super damage 1120 -> 1620" counts (per second? per volley?) and the new per-flame number.
- Whether the lance radius grows at max range (fandom says yes; no table column).
- Charge-from-damage-taken in the sim: measure super % after Draco takes fixed damage.
- Mounted ammo in the sim vs the 50 % refund; HP 5500 vs 5600.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Draco - fandom (stored copy): lance, Dragon Solo 10 s, 50 % ammo, 0.22 s / 8.8 s, charge from damage taken, star powers; history ends 25/06/24.
2. https://gamewith.net/brawl-stars/48057 - HP 5500, lance 700, super 1280/s, 20 % speed, 15 % reduction (8 Jun 2025).
3. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ - speed and reduction 15 -> 20 % (12 May 2026).
4. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - super damage 1120 -> 1620, reduction 20 -> 25 % (11 Nov 2026).
5. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-june-2025/ - hypercharge nerfs (13 Aug 2025).
6. https://seemeta.com/en/brawl-stars/balance-changes - change list Feb-Sep 2026.
7. https://www.sportskeeda.com/esports/brawl-stars-draco-abilities-stats - 12600 HP / 1200-2400 damage (pre-release numbers, not used).
8. https://www.noff.gg/brawl-stars/brawler/draco - FAILED (site error).
9. Repo: sim card, notes/history/issue19.md, notes/issue47.md, superfix_status.c, status_movement.patch, gadgets_batch3.patch; game tables (skills, projectiles, status_effects, cards).

SUMMARY | Draco | DragonRider | values confirmed=12 unconfirmed=8 | behaviours confirmed=6 single-source=5 no-source=0 | custom rules=8 (sim has=4 wrong=0 missing=2 unknown=2) | mismatches high=1 med=2 low=2 | top: dragon flame damage +45 % (Nov 2026) and 25 % shield not in sim
