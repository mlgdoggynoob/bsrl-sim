# Surge (codename PowerLeveler) - attack + super research (batch 8, #96)

Build note: the tables hold Surge's July 8 2026 values (hypercharge CastingRange 16, PowerLevelsSpeedBuff 140, Speed 680)
and the Power Shield's 2 ammo that Aug 4 2026 cut to 1, so the sim's tables are from about July 8 - Aug 4 2026
[confirmed: official notes [2] vs table rows].

## 1. Identity
- Live name Surge; codename PowerLeveler; class damage_dealer; rarity Legendary (Chromatic until 12/12/23) [confirmed: [1] + table ClassArchetype].
- HP: sim 3300 lvl 1 (6600 lvl 11); live 3300 [confirmed: [1] 11/01/24 3000 -> 3300 = table].
- Move speed: sim 680 at stage 0; live 680 [confirmed: [2] June 2026 "650 to 680" = table]. Stage 1: +140 -> 820 [confirmed: [2] "170 to 140" = table PowerLevelsSpeedBuff 140; wiki/ldshop 820].
- Playstyle: mid-range damage dealer who grows stronger with each super (speed, range, 6-way split) and loses the stages on death.

## 2. Main attack: Juice of Justice
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1180 / 2360 | Damage 1180 | yes | [confirmed: [1] 07/04/21 1180 = table] |
| split damage | 50 % each (590 / 1180) | PowerLevelerProjectile2 DamagePercent 50 | yes | [confirmed: [1] + ldshop [5] = table] |
| range (stage 0-1) | 6.67 tiles | CastingRange 20 = 6.67 tiles | yes | [wiki-only: [1] gives stage-2 range 8.67 only; table value] [v68 table: table only, skills PowerLevelerWeapon CastingRange = 20 (6.67 tiles)] |
| range (stage 2+) | 8.67 tiles | no table column seen | ? | [confirmed: [1] + [5] agree on 8.67; sim unknown] |
| splits | 2 at right angles; 6 from stage 3 | ChainBullets 2 | yes (stage 0) | [confirmed: [1] = table] |
| split travel | about 4 tiles | ChainTravelDistance 12 (= 4 tiles if x100 u) | likely | [wiki-only: [1]] [v68 table: confirmed, projectiles_logic PowerLevelerProjectile ChainTravelDistance = 12 (4 tiles at 100 u per unit)] |
| reload | 2000 ms ("slow") | RechargeTime 2000 | yes | [wiki-only: gamewith [4] "slow"] [v68 table: table only, skills PowerLevelerWeapon RechargeTime = 2000] |
| ammo | 3 | MaxCharge 3 | n/a | [unconfirmed: tried fandom, gamewith] [v68 table: table only, skills PowerLevelerWeapon MaxCharge = 3] |
| unload speed | 400 (Nov 2026; 470 Aug-Nov) | not mapped | ? | [confirmed: official [2][3]] |
| projectile speed | - | 3500 u/s (splits 3000) | n/a | [unconfirmed: tried fandom, gamewith] [v68 table: table only, projectiles_logic PowerLevelerProjectile Speed = 3500] |
| projectile radius | - | 150 | n/a | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic PowerLevelerProjectile Radius = 150] |

**How it works**
- Straight shot; on an enemy hit it splits into 2 half-damage shots at right angles that fly on about 4 tiles [confirmed: [1] + [5]]. sim: has it (spawnfix.c re-implements ChainBullet: at a recorded hit the split leaves with the hit enemy on its no-hit list).
- Base shot does not split at max range or on walls (To the Max! once split at max distance; removed 10/09/20) [single-source (wiki-only): [1]]. sim: possibly wrong: spawnfix.c chains on every projectile end with reason != 3 (that includes the range end, reason 1) for ExecuteChainSpecialCase 0, so the sim may split at max range (needs a sim measurement).
- Split shots do not split again [unconfirmed: tried fandom, ldshop]. sim: chain children carry no ChainBullet row, so no.
- Wall stop: shot ends, no split (base) [single-source (wiki-only): [1]]. sim: reason-3 end without a hit -> no chain (same).
- To the Max! (star power, this build): main attack bounces off walls [confirmed: desc_audit card text + traits.csv OverrideIsBouncing]. sim: generic trait, not measured (notes/issue47.md).

## 3. Super: Party Tricks
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| jump range | 3.33 tiles | CastingRange 10 = 3.33 tiles | yes | [confirmed: [1] 27/04/22 + [5] = table] |
| landing damage | 1000 / 2000 | Damage 1000 | yes | [confirmed: gamewith [4] 1000 = table] |
| knockback | yes, on landing | ChargePushback 100 (env.c: x6 -> 600 u, 2 tiles) | yes (distance ?) | [confirmed: [1] + [5]; distance unconfirmed] |
| jump speed | - | ChargeSpeed 4000 | n/a | [unconfirmed: tried fandom] [v68 table: table only, skills PowerLevelerUlti ChargeSpeed = 4000] |
| stage 1 | +140 speed (820) | PowerLevelsSpeedBuff 140 | yes | [confirmed: [2] = table] |
| stage 2 | range 8.67 tiles | not seen | ? | [confirmed: [1] + [5]] |
| stage 3 | 6 split shots | not seen | ? | [confirmed: [1] + [5]] |
| hypercharge | extra stage: range up, 8 shots on landing | PowerLevelerUltiOvercharged CastingRange 16; 8 x 40 % shots, 6 tiles | yes (range 16) | [confirmed: [2] July 8 range 20 -> 16 = table] |

**How it works**
- Jumps up to 3.33 tiles toward the aim, immune to direct damage while airborne, lands with a small burst that knocks enemies back [confirmed: [1] + [5]]. sim: charge type 9 runs through env.c's charge code (ChargePushback applied, "Surge / Stu 100"); airborne immunity unknown.
- Each super raises the stage by one, up to 3; stages reset on death, a Brawl Ball goal or a Knockout round end [confirmed: [1] + [5]]. sim: unknown: Brawler_PowerLeveler component / PowerLevelsType 1 are in the tables but no note or host code shows the stage applied (needs a sim measurement: speed and range after one and three supers).
- Serve Ice Cold (this build): Surge spawns with a full super [confirmed: notes/issue47.md measured 4000 vs 0 + desc_audit]. sim: has it.
- Power Surge gadget: +30 % super charge for 5 s (June 2026 rework from "+1 stage") [confirmed: theclick [6] + table PowerLevelerExtraUltiCharge 30]. sim: has it (notes/history/issue46.md 0.600 -> 0.780 per damage).
- Power Shield gadget: absorbs 50 % of the next hit within 2 s, gives ammo [confirmed: [1] + table]. sim: has it, gives 2 ammo (gadget_self.c COD_AMMO 2).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another brawler's rule? |
|---|---|---|---|---|---|
| split on hit | hit enemy -> 2 (stage 3: 6) half-damage shots | aimed shot | shoot the front enemy when others stand within 4 tiles beside/behind it | has it, maybe wrong (may also split at max range) | own rule |
| stage ladder | each super: speed, then range, then 6 splits; lost on death | passive (super-driven) | super early and often when safe; play safer at stage 2-3 (avoid deaths), stage 0 respawn -> rebuild | unknown | own rule |
| jump + knockback | 3.33-tile jump, immune in air, knocks back | dash | engage a squishy within 3.33 tiles, or peel a diver off me; dodge a big shot in the air | has it (charge + pushback); immunity unknown | super_engage / super_escape (same dash use) |

Rule sketches:
- split_shot: enemy within 6.67 tiles (8.67 at stage 2+) with another enemy within 4 tiles of it -> shoot the nearer one ("split hits both").
- stage_up: super ready, stage < 3, no enemy within 5 tiles or a safe hop available -> use super for the stage ("bank the upgrade"); stage >= 2 and hp < 40 % -> retreat before trading ("keep the stages").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| stage upgrades (speed / range / 6 splits) | not shown to run | core of the brawler | [1][5] | high (if missing; unconfirmed) | superfix gap / unknown: needs measurement |
| split at max range | spawnfix chains at range end (reason 1) | splits only on enemy hit | [1] | med (suspected) | host bug (suspected) |
| Power Shield ammo | 2 | 1 (Aug 4 2026) | [2] | low | patch after the build |
| Power Shield cooldown | table value | 22 s (Jul 8) -> 18 s (Nov 11 2026) | [2][3] | low | patch after the build |
| hypercharge | as table | no longer gives an instant stage-5 upgrade (Nov 2026) | [3] | low | patch after the build |

## 6. Planner note
- super_role: engage_dash (short hop with knockback), escape_dash, utility (self-upgrade: the stage ladder is the main reason to use it early). CHECKLIST has engage_dash only.

## 7. Gaps
- Whether the sim applies the stage ladder at all (speed 820, range 8.67, 6 splits): measure after 1 and 3 supers.
- Whether the sim splits at max range; airborne immunity during the jump; live knockback distance.
- Live unload speed field (400) has no table column the card shows; ammo 3 table-only.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Surge - fandom (stored copy): attack/super text, stages, 3.33 tiles, history to 01/07/24.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official, page 3 Aug 2026: speed 650 -> 680, bonus 170 -> 140; Jul 8 hyper range 20 -> 16, Power Shield 22 s; Aug 4 unload 400 -> 470, shield ammo 2 -> 1.
3. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026: unload 470 -> 400, no instant level 5, Power Shield 22 -> 18 s.
4. https://gamewith.net/brawl-stars/48063 - gamewith (stored copy, article 8 Jun 2025): damage 1180, super 1000, reload slow; HP 3000 (old).
5. https://www.ldshop.gg/blog/brawl-stars-gp/brawl-stars-surge-guide.html - guide, 24 Mar 2026: stages, 820 speed, 8.67 tiles, split on hit.
6. https://www.theclick.gg/?p=73871 and ?p=73869 - theclick, 3 Oct 2026: Power Surge rework, stage 5 hypercharge.
7. https://seemeta.com/en/brawl-stars/balance-changes - aggregator, Feb-Sep 2026 entries.
8. https://www.noff.gg/brawl-stars/brawler/surge - FAILED (client_error).
9. Repo: engine/native/loader/spawnfix.c, env.c, gadget_self.c, superfix_status.c; notes/history/issue46.md, issue47.md; game tables.

SUMMARY | Surge | PowerLeveler | values confirmed=16 unconfirmed=7 | behaviours confirmed=7 single-source=2 no-source=1 | custom rules=3 (sim has=1 wrong=1 missing=0 unknown=1) | mismatches high=1 med=1 low=3 | top: stage upgrades (speed/range/6 splits) not shown to run in the sim
