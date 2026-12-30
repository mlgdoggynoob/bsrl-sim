# Meg (codename MechaDude) - attack and super research (batch 3)

Build note: the tables already hold Meg's 4 Aug 2026 rework (entry explosion 1500 / 3000, Heavy Metal heal 600 / 1200,
Force Field 40 %) and the 8 Jul 2026 mech charge nerf (UltiChargeChangePercent -60), but not the 1 Sep 2026 Force Field
40 -> 30 %: the build is about Aug 2026.

## 1. Identity
- Live name Meg, codename MechaDude, class tank, rarity Legendary [confirmed: fandom + table HP/role].
- HP lvl 1: small Meg 2400, Mecha 3700 (both raised 16/12/25); sim 2400 / 3700 (MechaDudeBig) [confirmed: fandom + table].
- Speed: small 820 (raised 30/04/25), Mecha "reduced"; sim 820 / 720 [confirmed small: fandom + table; Mecha 720 wiki-only: table].
- Playstyle: a fragile long-range girl who spends most of the match in a tanky Mecha with a bullet-hose and a big swing; she starts each life in the Mecha.

## 2. Main attack: Target Acquired (small) / Crowd Control (Mecha)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| small: damage per bolt | 300 / 600 | 300 | yes | [confirmed] gamewith + table |
| small: bolts per attack | 2 | NumBullets 1, ActiveTime 250, MsBetweenAttacks 100, AttackPattern 6 | unknown | [unconfirmed: count not measured in sim] [v68 table: not in tables; bolt count is host logic from ActiveTime and MsBetweenAttacks (AttackPattern 6); no count field. Values match notes] |
| small: range | "long" | CastingRange 27 = 9 tiles | n/a | [wiki-only] table [v68 table: table only, skills MechaDudeWeapon CastingRange = 27 (9 tiles)] |
| small: reload / ammo | "very fast" | 1300 ms / 3 | n/a | [wiki-only] table [v68 table: table only, skills MechaDudeWeapon RechargeTime / MaxCharge = 1300; 3] |
| small: projectile speed / radius | n/a | 4000 / 150 | n/a | [unconfirmed: tried fandom, gamewith] [v68 table: table only, projectiles_logic MechaDudeProjectile Speed / Radius = 4000; 150] |
| Mecha: damage per bolt | 150 / 300 | 150 | yes | [confirmed] fandom + gamewith + table |
| Mecha: bolts per attack | 16 in two streams | 2 per volley (TwoGuns), ActiveTime 850, 100 ms apart, Spread 20 | likely | [confirmed] fandom + table |
| Mecha: range | 7.33 tiles | CastingRange 22 = 7.33 | yes | [confirmed] fandom + table |
| Mecha: reload / ammo | 1.1 s | 1100 ms / 3 | yes | [confirmed] fandom + table |
| Mecha: projectile | n/a | 4500 u/s, Radius 100, IgnoreCloseWalls | n/a | [wiki-only] table [v68 table: table only, projectiles_logic MechaDudeBigProjectile Speed / Radius / IgnoreCloseWalls = 4500; 100; true] |
| Mecha: super charge per hit | cut by 60 % (8 Jul 2026) | UltiChargeChangePercent -60 | yes | [confirmed] official Aug 2026 + table |
| hits to charge | small 8; Mecha 15 (before the -60 %) | UltiChargeMul 180 | unknown | [wiki-only] fandom [v68 table: not in tables; hits-to-super is a formula result; UltiChargeMul 180 (UltiChargeUltiMul 50) matches notes; MechaDudeBig has no own charge mul] |

**How it works**
- Small Meg: two quick long-range bolts, 0.4 s unload [single-source (wiki-only): fandom]. Sim: client skill; bolt count unknown (needs a probe).
- Mecha: 16 bolts in two staggered streams, a cone that sprays a lane [confirmed: fandom + table TwoGuns/Spread]. Sim: table data, same.
- Mecha bolts ignore walls right next to the Mecha (IgnoreCloseWalls) [single-source (wiki-only): table]. Sim: libg column, same.
- Mecha bolts give 60 % less super charge (July 2026) [confirmed: official + table]. Sim: same.

## 3. Super: Mega Machina (small) and Feel the Steel (Mecha)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| summon delay | 1 s, no move or attack | CastingTime 1000 | yes | [confirmed] fandom + table |
| entry explosion damage | 3000 at lvl 11 | MechaDudeUltiSpawnExplosion 1500 (scale 5) = 3000 at lvl 11 | yes | [confirmed] official Aug 2026 + table |
| entry explosion radius / push | "nearby" | Radius 1000 = 3.33 tiles, Pushback 250 | n/a | [wiki-only] table [v68 table: table only, area_effects_logic MechaDudeUltiSpawnExplosion Radius / PushbackStrength = 1000 (3.33 tiles); 250] |
| Mecha HP | 3700 / 7400 | 3700 | yes | [confirmed] fandom + table |
| Feel the Steel damage | 1700 / 3400 | 1700 | yes | [confirmed] fandom + gamewith + table |
| Feel the Steel range | "normal"; hyper +2.33 tiles | CastingRange 13 = 4.33 tiles; hyper 20 = 6.67 | yes (diff 2.33) | [confirmed] fandom + table |
| Feel the Steel width | wide piercing swing, 0.2 s delay | Spread 300, ActiveTime 350 | plausible | [wiki-only] fandom [v68 table: confirmed, skills MechaDudeBigUlti MsBetweenAttacks = 200] |
| Heavy Metal (SP) | +1200 Mecha HP per enemy hit by the swing | Value 600 (= 1200 at lvl 11) | yes | [confirmed] official Aug 2026 + table |
| Force Field (SP) | 40 % (Aug 2026), 30 % since 1 Sep 2026 | Value 40, Value2 100 | no (after build) | [confirmed] seemeta + official |

**How it works**
- She starts each life in the Mecha (respawns with it) [confirmed: fandom + history/broken_supers.md]. Sim: has it (spawner puts her in MechaDudeBig).
- Small Meg's super: 1 s channel (cancelled by stun / knockback / pull), then the Mecha appears with an explosion that damages and pushes enemies within ~3.3 tiles [confirmed: official + table]. Sim: has it (hyper_desc_match runs the Brawler_MechaDude tick that spawns MechaDudeUltiSpawnExplosion for a mech built after tick 20).
- Mecha super: wide melee swing in front, pierces, hits after 0.2 s [single-source (wiki-only): fandom]. Sim: table skill (no projectile); measured as works in super_audit.
- When the Mecha hits 0 HP she pops out as small Meg with 1 ammo; she is only knocked out in small form [confirmed: fandom + history/broken_supers.md]. Sim: has it (mech_pop: full-HP Meg, hop, super 0); ammo count unknown.
- A charged Mecha super is lost when the Mecha breaks [single-source (wiki-only): fandom]. Sim: super set to 0 at the eject (same).
- Hypercharge: swing range +2.33 tiles, the entry explosion slows (MechaDudeUltiSpawnExplosionHyperChargedStatusArea) [confirmed: fandom + table]. Sim: spawn slow has it; swing slow (MeleeAttackOnHitActions) unknown.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| two forms / eject | Mecha absorbs damage, then small Meg pops out | passive | Mecha hp < 25 %: pull back before the pop | has it (mech_pop) | own rule |
| entry explosion | 3000 (lvl 11) + push in 3.33 tiles on summon | area | small Meg, super ready, enemy within 3 tiles | has it (hyper_desc_match tick) | own rule |
| summon channel | 1 s, cancelled by CC | super | no enemy CC in range; behind a wall | unknown (cancel rule) | own rule |
| Feel the Steel | 1700 / 3400 wide swing at 4.33 tiles | aimed melee | enemy within 4 tiles, esp. 2+ | has it | point_blank-like: own rule |
| Heavy Metal heal | +1200 Mecha HP per enemy hit by swing | passive | Mecha hp < 60 % and swing ready | missing (issue47 heal_ulti) | own rule |
| bolt cone | 16 x 150 spray, 7.33 tiles | aimed shot | enemy within 7 tiles; more bolts hit up close | has it | own rule (minor) |
| Force Field | 40 % shield 5 s after the pop | passive | right after eject: fight or flee | missing (issue47 downgrade_shield) | own rule |

Rule sketches:
- mech_guard: in Mecha, mech hp < 25 %, enemies within 6 tiles -> retreat to cover ("save the Mecha").
- entry_blast: small form, super ready, enemy within 3 tiles, no enemy stun ready -> summon ("Mecha landing blast").
- swing_range: in Mecha, super ready, enemy within 4.3 tiles (6.6 if hypercharged) -> swing at it ("Feel the Steel").
- steel_heal: Heavy Metal, Mecha hp < 60 %, 1+ enemy within 4.3 tiles -> swing ("heal the Mecha").
- popped_out: small form, super not ready -> keep 7-9 tiles, kite (snipe_band-like) ("small Meg is fragile").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Force Field shield | 40 % (and not run) | 30 % since 1 Sep 2026 | seemeta, official | low | patch after 68.278.1 + host gap |
| Heavy Metal heal | not run | +1200 per swing hit | official Aug 2026 | med | host gap (issue47) |
| small Meg bolts | unknown count | 2 bolts | fandom, gamewith | low | unknown (needs probe) |
| eject state | full HP, super 0, ammo ? | 1 ammo; super charge rules per wiki | fandom; history/broken_supers.md guess | low | superfix guess |
| hypercharged swing slow | unknown | slows on hit | table MechadDudeOverchargedSlow | low | unknown |

## 6. Planner note
super_role: summon (Mecha) + zone (entry blast) for small Meg; finisher for the Mecha swing (1700 / 3400 at 4.3 tiles).

## 7. Gaps
- Small Meg bolt count in the sim, and her ammo after the eject.
- Whether the 1 s summon is cancelled by CC in the sim.
- Exact Feel the Steel arc (Spread 300 unit unclear).
- Hits to charge after the July 2026 -60 % change.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Meg - fandom (stored copy): HP 2400/3700, Mecha 16 x 150, 7.33 tiles, 1.1 s, swing 1700, history to 16/12/25.
2. https://gamewith.net/brawl-stars/48064 - small 2 x 300, Mecha 16 x 150, swing 1700 (8 Jun 2025).
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - Jul 8 charge -60 %, Aug 4 rework: entry 3000, Heavy Metal 1200 heal, Force Field 40 % (3 Aug 2026).
4. https://seemeta.com/en/brawl-stars/balance-changes - 1 Sep 2026 Force Field 40 -> 30 %, Repurpose changes.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 - Force Field 25 -> 30 % (31 Mar 2026).
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - no Meg balance change (11 Nov 2026).
7. https://www.noff.gg/brawl-stars/brawler/meg - gadget/star power texts only (stored copy).
8. Repo: sim card, notes/history/broken_supers.md, notes/issue47.md, hyper_desc_match.patch, gadgets_batch3.patch; game tables.

SUMMARY | Meg | MechaDude | values confirmed=16 unconfirmed=8 | behaviours confirmed=6 single-source=4 no-source=0 | custom rules=7 (sim has=4 wrong=0 missing=2 unknown=1) | mismatches high=0 med=1 low=4 | top: Heavy Metal per-hit Mecha heal (Aug 2026 rework) not run in sim
