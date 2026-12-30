# Jae-Yong (codename Alternator, table display name Jae): main attack and super

Build window of the sim's tables (this batch): the table's party heal 650 and star power 10 % are the values before the
1 Sep 2026 notes, and Gray's 1280 (3 Aug 2026) is in: 68.278.1 is from Aug 2026.

## 1. Identity
- Live name Jae-Yong (released 24 Apr 2025, liquipedia); codename Alternator; class Support; rarity Mythic [community: guides].
- HP: live 3700 lvl 1 / 7400 lvl 11 ("HP increased from 7,000 to 7,400", official notes Feb 2026); sim 3700. Match [confirmed].
- Move speed: live 770 (liquipedia); sim 770. Match [confirmed].
- Playstyle: support who toggles between Work mode (piercing shots that leave speed trails) and Party mode (piercing shots
  that heal mates); the Super, which charges by itself, flips the mode and gives a burst (speed or heal) around him.

## 2. Main attack: Work Hard, Play Hard (two modes)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| Work damage | 750 / 1500 | AlternatorWeaponSpeed Damage 750 | yes | [confirmed] liquipedia + table |
| Party damage | 850 / 1700 | AlternatorWeaponHeal Damage 850 | yes | [confirmed] liquipedia + table |
| Party heal per hit (mates) | 750 / 1500 since 1 Sep 2026 (650 / 1300 before) | AlternatorProjectileHeal Healing 650 | no | [confirmed] official Aug 2026 notes + liquipedia 1300 (old) + table |
| range | 8.33 tiles | 25 / 3 = 8.33 | yes | [confirmed] liquipedia + table |
| reload | 1.5 s | RechargeTime 1500 | yes | [confirmed] liquipedia + table |
| ammo | not given | 3 | ? | [unconfirmed: tried liquipedia, sportskeeda, esports.gg] [v68 table: table only, skills AlternatorWeaponSpeed MaxCharge = 3] |
| projectiles per shot | 1, piercing | NumBulletsInOneAttack 1, PiercesCharacters | yes | [confirmed] liquipedia + table |
| width | 1.5 tiles (trail 1.33) | Radius 225 (1.5 tiles); trail area Radius 200 (1.33) | yes | [confirmed] liquipedia + table |
| projectile speed | 3700 Work / 3500 Party | 3700 / 3500 | yes | [confirmed] liquipedia + table |
| slipstream speed | 770 -> 924 (+20 %) | AlternatorProjectileSpeedTrail +20 % for 15 ticks, area 2.5 s | yes | [confirmed] liquipedia + table |
| super charge per attack | 0.175 % Work, 0.2 % Party | UltiChargeMul 1 | ? | [wiki-only] liquipedia [v68 table: not in tables; per-hit charge % is a formula result (ratio follows damage 750/850); UltiChargeMul 1 matches notes] |
| Extra High Note | +20 % damage per target pierced | card live in sim (libg reads it) | yes | [confirmed] liquipedia + desc_audit (Alternator_unique_2 live) |

How it works
- Both modes fire one straight, wide, fast shot that pierces every character in its path. [confirmed] liquipedia + table. Sim: libg from the table.
- Work mode: the shot leaves a slipstream trail; Jae-Yong and mates on it get +20 % speed. [confirmed] liquipedia + table (AreaEffectTrailMinDistance, AlternatorProjectileSpeedTrail). Sim: likely has it (superfix rebuilds the trail areas, superfix_status applies StatusEffect areas, the mover applies speed); not measured. Note: env.c skips a NULL-owner attach for "Alternator's attack".
- Party mode: the shot heals mates it passes through and damages enemies. [confirmed] liquipedia + sportskeeda + esports.gg. Sim: unknown: the heal is a status (AlternatorProjectileHeal) with no link on the projectile row shown in the card, and the sim may never reach Party mode (see the Super).
- Blocked by walls. [unconfirmed: tried liquipedia, sportskeeda]. Sim: libg default.
- Oct 2025: attack unload speed slightly decreased (before the build). [confirmed] official Oct 2025 notes; table MsBetweenAttacks 250.

## 3. Super: Mix It Up!
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| charge | automatic over time (trait); "recharges pretty quickly" | ChargeUltiAutomatically 600; host reads it as 600 / 4000 per s = 6.7 s per super | ? | [unconfirmed: liquipedia and esports.gg give no seconds; host unit is a guess] [v68 table: table only, characters Alternator ChargeUltiAutomatically = 600] |
| radius | 4.17 tiles | AlternatorHealAura / SpeedAura Radius 1250 | yes | [confirmed] liquipedia + table |
| Party burst heal | 750 / 1500 to self and mates | AlternatorHealAura Healing 750 | yes | [confirmed] liquipedia + table |
| Work burst speed | 770 -> 1001 (+30 %) for 2 s | AlternatorSpeedAura +30 %, 40 ticks | yes | [confirmed] liquipedia + table |
| hypercharged | faster super charge; heal 1000, speed +40 % | card Value 600 added to the rate; HealAuraOvercharged 1000; SpeedAuraOvercharged 40 % | yes | [confirmed] liquipedia + table |
| hypercharge stats | +20 % speed, +5 % dmg, +5 % shield | Overcharge 20 / 5 / 5 | yes | [confirmed] liquipedia + table |

How it works
- The Super flips the mode: main attack and next Super swap between Work and Party; entering Party heals everyone near him, entering Work speeds them up. [confirmed] liquipedia + sportskeeda + esports.gg + table (SkillChangeType 5 on the super, 1 on the weapons, SecondarySkill pairs). Sim: unknown, probably missing: the change-skill function 0xb35c3c is a stub the host serves only for Draco, R-T and Angelo call sites (superfix_cc.c), so the weapon likely stays in Work mode and the super likely always heals. Needs a measurement.
- The burst is a self-centred aura that affects only brawlers (AffectOnlyHeroes). [confirmed] table + liquipedia (radius). Sim: has the heal ("Jae-Yong heal" works in the superfix audit, .task-notes working notes) through superfix_status's type-36 areas.
- The Super charges by itself; hits add almost nothing. [confirmed] esports.gg + table (ChargeUltiAutomatically, UltiChargeMul 1). Sim: has it (env.c auto_charge, re-implemented; unit guessed).
- The Crowd Goes Mild star power: +10 % speed per mate within 4.17 tiles (15 % since 1 Sep 2026). [confirmed] liquipedia + official Aug 2026 notes. Sim: missing (Alternator_unique_1 off, issue47).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status + evidence | same as another rule? |
|---|---|---|---|---|---|
| mode toggle by super | swaps attack (speed trail / heal) and gives a burst | self aura + weapon swap | Party when a mate within 4 tiles is < 60 % hp; Work to engage, chase or rotate | unknown (probably missing swap; superfix_cc.c) | own rule |
| party burst heal | 750 to self and mates within 4.17 tiles | area around him | mates hurt within 4 tiles, or self hp < 50 % | has (superfix area + status) | heal_mate / heal_panic, area delivery: close; own rule |
| work burst speed | +30 % for 2 s around him | area around him | push or escape with mates in 4 tiles; gas closing | has data; mover speed status (status_movement); not measured | close to Max's speed super: own rule |
| speed slipstream | +20 % trail for 0.75 s | aimed shot trail | shoot along the route the team takes | likely has, unmeasured | own rule |
| party heal shot | heals mates it pierces | aimed shot | aim through a hurt mate toward an enemy | unknown | heal_mate (aimed): same effect, attack delivery |
| auto-charging super | super every few seconds without hits | passive | use freely; keep flipping to the mode the fight needs | has (env.c auto_charge, unit guessed) | own rule |
| Crowd Goes Mild | +10-15 % speed per mate near | passive | stay within 4 tiles of mates | missing (card off) | own rule |

Rule sketches
- jae_party: in Work mode, super ready, a mate (or self) < 60 % hp within 4 tiles -> super ("jae: switch to party, heal burst").
- jae_work: in Party mode, super ready, nobody < 70 % hp, an engage or a gas move needed -> super ("jae: switch to work, speed burst").
- jae_heal_shot: Party mode, hurt mate in line between Jae and an enemy within 8.33 tiles -> shoot through the mate ("jae: heal shot").
- jae_trail: Work mode, team rotating -> shoot along the path ("jae: slipstream").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| mode swap on super | probably no swap (stub) | swaps attack and super | liquipedia, guides | high (if confirmed: no Party heal shots, no Work burst) | host gap (change-skill stub) |
| Party heal per hit | 650 | 750 (1 Sep 2026) | official Aug 2026 notes | med | patch after 68.278.1 |
| super charge time | 6.7 s (600 / 4000 per s, guessed unit) | "pretty quickly", no number | esports.gg | med (unconfirmed) | superfix guess (units) |
| Crowd Goes Mild | off (10 % in table) | 15 % (1 Sep 2026) | official Aug 2026 notes | low | host: card off; patch after build |
| Time for a Slow Song gadget cooldown | table value | 12 s (12 May 2026) | official Apr 2026 notes | low (gadget; SWAP gadgets not ported, notes/history/issue46_swap_cook.patch) | host gap |

## 6. Planner note
super_role: heal_team (Party burst), utility (Work speed burst, mode switch). Why: the super is a frequent, self-charging aura that heals or speeds the team and decides which attack he has.

## 7. Gaps
- Live super charge time in seconds (no source gave one); the host's unit for ChargeUltiAutomatically is a guess.
- Whether the sim swaps the weapon on super at all: watch the weapon skill in slot 0 before and after a cast.
- Whether the Party heal shot heals in the sim (status link not on the projectile row in the card).
- Fandom page for Jae-Yong failed to load; history before 2026 comes only from official notes read here.

## 8. Sources
1. https://liquipedia.net/brawlstars/Jae-yong - liquipedia (stored copy): all main numbers, both modes, super effects, star powers, hypercharge.
2. https://www.sportskeeda.com/mobile-games/jae-yong-brawl-stars-main-attack-super - guide (no date): mode behaviour (its "Party deals less damage" is contradicted by liquipedia + table).
3. https://esports.gg/guides/mobile/jae-yong-in-brawl-stars-gameplay-best-build - guide (Apr 2025): super auto-recharges, mode effects.
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 - official (31 Mar 2026): HP 7000 -> 7400.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official (1 Sep 2026): heal 650 -> 750, Crowd Goes Mild 10 -> 15 %.
6. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ - official (12 May 2026): Slow Song cooldown 15 -> 12 s.
7. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-october-2025 - official (24 Nov 2025): unload speed, gadget changes.
8. https://www.dtgre.com/2025/04/brawl-stars-jae-yong-guide-work-party-mode-star-powers-gadgets-tips.html - guide: contradicts the others on which mode heals; not used.
9. https://brawlstars.fandom.com/wiki/Jae-Yong - failed (site error).
10. Local: /home/user/bsrl-game/assets/csv_logic (characters, skills, projectiles, area_effects, status_effects); bsrl-sim engine/native/loader/env.c (auto_charge), superfix.c, superfix_status.c, superfix_cc.c (change-skill stub), notes/issue47.md, notes/desc_audit.md, notes/history/issue46_swap_cook.patch; /mnt/project-files/.task-notes/hyper5/a.md.

SUMMARY | Jae-Yong | Alternator | values confirmed=15 unconfirmed=3 | behaviours confirmed=0 single-source=0 no-source=0 | custom rules=7 (sim has=4 wrong=0 missing=1 unknown=2) | mismatches high=1 med=2 low=2 | top: super probably never swaps Work/Party mode (change-skill stub)
