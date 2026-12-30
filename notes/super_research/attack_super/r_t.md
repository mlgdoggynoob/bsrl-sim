# R-T (codename Splitter; table display name "Artie" is a placeholder) - attack and super research (batch 3)

Live name: R-T (desc_audit card texts "R-T's Super", skins "TID_TRUE_GOLD_R-T_SKIN"; fandom page R-T). Build is about
Aug 2026 (the table has the 8 Jul 2026 legs damage 1240, not the 16 Sep 2026 Recording 25 %).

## 1. Identity
- Live name R-T, codename Splitter, class damage_dealer (table), rarity Mythic (table mega_epic; fandom: Mythic since 12/12/23) [confirmed].
- HP lvl 1: sim head 4100, legs (SplitterLegs) 3900; live 3900 "in both forms" (fandom stored copy, 25/04/23 nerf from 4100; gamewith Jun 2025 3900 each) [unconfirmed: no source after Jun 2025 for the head's 4100]. [v68 table: different, characters Splitter Hitpoints = 4100 (legs SplitterLegs 3900); head 4100 in v68 vs live 3900 both forms; legs match; line names a 25/04/23 nerf]
- Speed: sim 720 whole, 820 split (card Value2 +100, measured 756 -> 867 u per 20 ticks); live "normal", +14 % split [confirmed: fandom + table].
- Playstyle: long-range marker; splits to plant his legs as a stationary area-damage zone while the head roams faster.

## 2. Main attack: Tap Target (head) / Eat Static (legs, while split)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 700 / 1400 | 700 | yes | [confirmed] gamewith + table |
| range | "very long" | CastingRange 30 = 10 tiles | n/a | [wiki-only] table [v68 table: table only, skills SplitterWeapon CastingRange = 30 (10 tiles)] |
| reload / ammo | "normal" | 1500 ms / 3 | n/a | [wiki-only] table [v68 table: table only, skills SplitterWeapon RechargeTime = 1500 ms; MaxCharge 3] |
| projectiles | 1 siren | 1, Spread 0 | yes | [confirmed] fandom + table |
| projectile speed / radius | radius +15 % on 11 Nov 2026 | 4500 / 50 | no (after build) | [confirmed] official Nov 2026 |
| mark bonus | extra damage = his attack damage | SplitterTag DamageReceivedBoostAbsolute 700 | yes | [confirmed] fandom + table |
| mark duration | 5 s (8 with Quick Maths) | DurationTicks 100 = 5 s; Splitter_unique Value 3 | yes | [confirmed] fandom + table |
| Eat Static damage | 1240 / 2480 (740 Apr-Jul 2026, back to 1240 on 8 Jul 2026) | SplitterLegsDamageArea 1240 | yes | [confirmed] official Jun 2026 notes + gamewith + table |
| Eat Static radius | "short", around head and legs | Radius 1000 = 3.33 tiles | n/a | [wiki-only] table [v68 table: table only, area_effects_logic SplitterLegsDamageArea Radius = 1000 (3.33 tiles)] |
| Eat Static reload | 500 ms between attacks (25/04/23) | Cooldown 500, RechargeTime 1800, 3 ammo | yes | [confirmed] fandom + table |

**How it works**
- Head: a straight long shot that marks the first enemy hit [confirmed: fandom + table]. Sim: table skill (same).
- Mark: the next damage from anyone consumes it for +700 (lvl 1); R-T's own hit refreshes it, an ally's removes it [single-source (wiki-only): fandom]. Sim: libg status (CancelOnDamage, Refreshable), not checked (issue6-leftovers: "not checked").
- Eat Static: no aim, instant ring around BOTH head and legs, passes walls, damages and marks [confirmed: fandom + table DamageAndStatusEffect]. Sim: has it (2480 next to head and 2480 next to legs, issue6-leftovers).
- Head and legs marking the same enemy dealt double damage: fixed live 13 May 2026 [confirmed: official Apr 2026 notes]. Sim: unknown (build later, client data may include the fix).

## 3. Super: Hide and Seek (split) / Radar Waves (rejoin)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| split speed | +14 % | card Value2 +100 abs (720 -> 820, +13.9 %) | yes | [confirmed] fandom + table |
| legs HP | full HP (3900) | SplitterLegs 3900 | yes | [confirmed] fandom + gamewith + table |
| legs damage reduction | 29 % shield | UniquePropertyValue2 30 (meaning unproven) | unknown | [wiki-only] fandom [v68 table: different, characters SplitterLegs UniquePropertyValue2 = 30 (UniqueProperty 13); meaning of UniquePropertyValue2 unproven; 30 vs live 29 % shield] |
| Recording (SP) | 20 % (25 % since 16 Sep 2026) | Value 20 | yes at build | [confirmed] seemeta + table |
| rejoin heal | 1000 | Splitter_ulti / SplitterLegs_ulti Value3 1000 | yes | [confirmed] fandom + gamewith + table |
| legs speed | "very fast" (gamewith) / stationary (fandom) | Speed 580 | unclear | [unconfirmed: sources disagree] [v68 table: table only, characters SplitterLegs Speed = 580 (1.93 tiles/s)] |

**How it works**
- First super: legs drop at his feet, the head keeps his current HP and moves faster, both get Eat Static [confirmed: fandom + gamewith]. Sim: has it (split_and_paint.patch: legs spawn, weapon swap, speed).
- Second super: head teleports to the legs, rejoins and heals 1000 [confirmed: fandom + gamewith + table]. Sim: has it (rejoin measured 0 u from legs, +1000 HP).
- If either part is knocked out, R-T is out [single-source (wiki-only): fandom]. Sim: has it wrong / partial (head KO removes the legs; legs KO killing the head not shown).
- The legs regenerate; a second split's legs had 4454 / 7800 HP in the sim [single-source (wiki-only): fandom; sim: client summon code]. Sim: has it wrong? (fandom: legs at full HP).
- Hypercharge: security lasers circle head and legs (SplitterCirclingProjectile x16) [confirmed: official Aug 2025 + table]. Sim: has it.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| mark + consume | hit marks; next damage +700 / 1400 | aimed shot / stacking | follow-up on a marked enemy within 5 s; teammates focus it | unknown (status from table, not checked) | own rule |
| split legs zone | legs stay as a 3.33-tile damage ring | summon | zone modes (hot zone, gem mine), chokepoints | has it | barrel_zone-like: own rule |
| two-body damage | Eat Static hits around head and legs | area | enemies near either body; walls do not block | has it | own rule |
| faster head | +100 u/s while split | passive | scout / flank while legs hold | has it | own rule |
| rejoin teleport + heal | head jumps to legs, +1000 | dash | head hp < 40 % and legs safe | has it | dash_escape-like: own rule |
| shared life | either part KO = out | passive | protect the legs; rejoin if legs hp low | has it wrong (legs KO not proven) | own rule |
| Recording | -20 % damage while split | passive | split before a fight | missing (issue47) | own rule |

Rule sketches:
- mark_followup: enemy marked (< 5 s) and in range -> shoot it ("consume mark").
- plant_legs: zone or choke within 3 tiles, super ready, whole -> split ("legs hold the zone").
- radar_rejoin: split, head hp < 40 % or legs hp < 30 %, legs >= 4 tiles from enemies -> rejoin ("teleport + heal 1000").
- guard_legs: split, enemy within 3.3 tiles of legs -> Eat Static ("legs ring").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| main attack projectile size | Radius 50 | +15 % (11 Nov 2026) | official Nov 2026 | low | patch after 68.278.1 |
| Recording | 20 % (not run) | 25 % since 16 Sep 2026 | seemeta | low | patch after 68.278.1 + host gap |
| head HP | 4100 | 3900 (fandom, gamewith Jun 2025) | fandom, gamewith | low | unknown (maybe a later buff) |
| legs KO ends R-T | not shown | either part KO = out | fandom | med | superfix gap |
| second split legs HP | 4454 / 7800 | full | fandom; issue6-leftovers | low | host bug or client summon |
| legs 29 % shield | unknown | 29 % | fandom | med | unknown |

## 6. Planner note
super_role: zone (legs ring) + escape_dash (rejoin teleport with heal) + heal_self (1000 on rejoin).

## 7. Gaps
- Live head HP after June 2025; the legs' own 29 % shield in the sim; legs-KO rule in the sim.
- Whether the sim's mark refresh / consume rules match fandom (own hit refreshes, ally hit removes).

## 8. Sources
1. https://brawlstars.fandom.com/wiki/R-T - fandom (stored copy): marks, split, rejoin 1000, 29 % legs shield, history to 11/07/24.
2. https://gamewith.net/brawl-stars/48075 - 700 / 1240 / 3900 / heal 1000 (8 Jun 2025).
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - Eat Static 740 -> 1240 (8 Jul 2026).
4. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ - legs 1240 -> 740 temporary, double-mark fix (12 May 2026).
5. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - main projectile +15 % (11 Nov 2026).
6. https://seemeta.com/en/brawl-stars/balance-changes - Recording 20 -> 25 % (16 Sep 2026).
7. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-june-2025/ - hypercharge text (13 Aug 2025).
8. https://www.noff.gg/brawl-stars/brawler/r-t - descriptions only, no numbers.
9. Repo: sim card, notes/history/issue6-leftovers.md, notes/history/broken_supers.md, notes/issue47.md, split_and_paint.patch, split_extras.patch, notes/desc_audit.md; game tables.

SUMMARY | R-T | Splitter | values confirmed=13 unconfirmed=6 | behaviours confirmed=6 single-source=3 no-source=0 | custom rules=7 (sim has=4 wrong=1 missing=1 unknown=1) | mismatches high=0 med=2 low=4 | top: legs knock-out ending R-T not modelled; legs 29 % shield unknown
