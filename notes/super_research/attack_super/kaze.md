# Kaze (codename Geisha; second form GeishaTransformed): main attack and super

Kaze (Ultra Legendary, June 2025) has two forms. The table's base character Geisha is her Geisha Aspect (short dash strike
with a Strike Spot, Fan Storm super); her Pet GeishaTransformed is the Ninja Aspect (thrown knives, a marking dash super).
The tables hold the Oct/Nov 2025 values (hypercharge rate 30, Ninja mark 2720 at lvl 11, gadget invisibility 1.5 s); no Kaze
balance change was found after the build (Aug 2026, Sep 2026 and Nov 2026 notes list only a respawn-shield bug fix).

## 1. Identity
- Live name Kaze (row ItemName kaze); codename Geisha; class Assassin; rarity Ultra Legendary [confirmed: sportskeeda + esports.net + official notes].
- HP: live 4100 lvl 1 (brawlplanet, Dec 2026; history 3300 at launch, "3800 > 4000" in June 2025 notes); sim 4100 both forms. Match [confirmed: brawlplanet + table].
- Move speed: Geisha "very fast" / brawlplanet 855; sim Geisha 820 u/s, Ninja 720 u/s ("slower movement" in Ninja). [community: brawlplanet, theriagames] [v68 table: different, characters Geisha Speed = 820 (2.73 tiles/s); brawlplanet 855 = 820 x 1.043, the same +4 % scale as seemeta; GeishaTransformed Speed 720 matches]
- Playstyle: Geisha dashes in and strikes, aiming for a moving Strike Spot for double damage; Fan Storm traps enemies in a blinding ring. Ninja form pokes with knives and dashes to mark enemies for delayed burst.

## 2. Main attack: Delivery Service (Geisha Aspect)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 750 / 1500 | 750 (GeishaWeapon Damage) | yes | [confirmed] brawlplanet + theriagames + table |
| Strike Spot damage | 200 % | GeishaWeakSpotAttack CustomValue 200 | yes | [confirmed] theriagames + table |
| range (dash) | 2.7 tiles | CastingRange 8 = 2.67 tiles, ChargeSpeed 2700 u/s | yes | [confirmed] brawlplanet + table |
| strike area | not given | WeakSpotAttack area Radius 600 (2 tiles), line of sight, destroys decorations; CustomValue 120 / CustomValue2 90 (arc?) | ? | [unconfirmed: tried brawlplanet, sportskeeda, theriagames] [v68 table: table only, area_effects_logic GeishaWeakSpotAttack Radius = 600 (2 tiles)] |
| reload | 1 s | RechargeTime 1000 | yes | [confirmed] brawlplanet + table |
| ammo | not given | 3 | ? | [unconfirmed: tried brawlplanet, theriagames] [v68 table: table only, skills GeishaWeapon MaxCharge = 3] |
| Ninja form attack | 2 knives, more damage up close; 750 | GeishaTransformedWeapon 750, range 20 = 6.67 tiles, reload 1900, falloff 100 -> 50 % | partly | [wiki-only] theriagames (count, falloff) + table [v68 table: confirmed, skills GeishaTransformedWeapon ActiveTime = 350 / MsBetweenAttacks 150 (2 shots)] |

How it works
- Geisha: a short dash (aim path hidden) that ends in an arc strike in front of her. [confirmed] sportskeeda + theriagames + table (BehaviorType Charge, ChargeType 4, HideAimPath, end area). Sim: has the dash (env.c native charge) and spawns the end area (AreaEffect2AtEndOfCharge).
- Hitting the enemy's Strike Spot deals 200 % and moves the spot. [confirmed] theriagames + table. Sim: unknown (WeakSpotAttack area type: no host code found; whether libg's area apply handles it is unmeasured).
- Sim extra: env.c charge_contact_tick also deals the skill Damage (750) to every enemy within 250 u of the dash path, then the end area hits. Live: one strike. [wiki-only: guides describe one strike]. Sim: possibly has wrong (double hit); needs measurement.
- The strike breaks decorations and needs line of sight. [unconfirmed: tried guides]. Sim: table flags (DestroysDecorations, RequireLineOfSight).
- Ninja form: two knives in quick succession, more damage up close. [wiki-only] theriagames + sportskeeda. Sim: libg projectile code (DamagePercent 100 -> 50 %). [v68 table: confirmed, projectiles_logic GeishaTransformedProjectile DamagePercentEnd = 50]

## 3. Super: Fan Storm (Geisha Aspect)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| storm damage | 1300 at lvl 11 (card text); guides 1300 / 1500 | GeishaUlti 650, GeishaStormDamage Dot 650 | yes (650 x 2) | [confirmed] card text in c5 notes + table; sim ring hit 1365 hypercharged |
| cast range | "long" | CastingRange 22 = 7.33 tiles, lobbed (Indirect, ConstantFlyTime) | ? | [unconfirmed: tried brawlplanet, theriagames] [v68 table: table only, skills GeishaUlti CastingRange = 22 (7.33 tiles)] |
| storm radius | not given | outer 1500 = 5 tiles, damage ring from 1200 = 4 tiles | ? | [unconfirmed: tried same] [v68 table: table only, area_effects_logic GeishaStormDamage Radius = 1500 (5 tiles)] |
| duration | not given | 5000 ms | ? | [unconfirmed: tried same] [v68 table: table only, area_effects_logic GeishaStormDamage TimeMs = 5000] |
| ammo loss (star power) | 34 % | GeishaStormLoseAmmo CustomValue 34, Radius 1200 | yes | [confirmed] theriagames + table |
| hypercharge rate | 55 -> 45 (Jul 2025) -> 30 (Nov 2025) | Geisha OverchargeChargeMul 30; GeishaTransformed 45 | Geisha yes, Ninja form old | [confirmed] official June 2025 + Oct 2025 notes + table |
| Ninja super mark damage | 2720 lvl 11 (Nov 2025, from 3000) | GeishaTransformedUltiDamageMark 1360 lvl 1, after 50 ticks = 2.5 s | yes | [confirmed] official Oct 2025 notes + table |
| Ninja super dash | "long path" | GeishaTransformedUlti range 27 = 9 tiles, always max, ChargeSpeed 4000 | ? | [unconfirmed: tried sportskeeda, theriagames] [v68 table: table only, skills GeishaTransformedUlti CastingRange = 27 (9 tiles)] |

How it works
- Geisha lobs a fan that opens a 5-tile storm for 5 s; enemies inside cannot see out. [confirmed] sportskeeda + brawlplanet + table (GeishaStormVisibility -> GeishaStormDebuff HasStormVision). Sim: storm and damage have; the vision effect missing (superfix_status.c: HasStormVision not modelled).
- Damage is dealt at the edge (ring 4-5 tiles): an enemy who tries to leave is hit; the centre is safe. [confirmed] sportskeeda ("take damage if they try to escape") + table (InnerRadius 1200) + c5 notes (centre 0 normal). Sim: has.
- Hypercharged: the centre also deals damage over time. [confirmed] theriagames + brawlplanet + table (GeishaStormOverchargedCenterDamage). Sim: has, repeat every 20 ticks is a guess (hyper.c; .task-notes/hyper5/e.md).
- If Kaze died before the storm landed it dealt only 1 damage (fixed 4 Mar 2026, before the build). [confirmed] official Feb 2026 notes. Sim: unknown.
- Ninja super: a long dash that marks every enemy passed; marks explode after a delay; hypercharged marks kill instantly if hp is low enough. [confirmed] sportskeeda + theriagames + table (OnChargeHitStatusEffect, InstantTriggerIfKills). Sim: has the mark (env.c hit_st), unmeasured.
- Form switch: by gadget (trait); gadget 1 Ninja +30 % speed 2.5 s, gadget 2 Ninja 1.5 s invisibility. [confirmed] official Oct 2025 (2 s -> 1.5 s) + theriagames + table (GeishaTransformSpeedBoost 50 ticks, GeishaTransformInvisibility 30 ticks). Sim: has the form change (superfix_moves.c ChangeCharacter, hyper.c hyper_char_changed).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status + evidence | same as another rule? |
|---|---|---|---|---|---|
| dash strike | 2.67-tile dash then strike | dash (main attack) | close the gap to a target <= 3 tiles; dash away when low | has: env.c native charge (contact may double-hit) | dash_escape (same delivery, Mortis-like) |
| Strike Spot | 200 % on the spot, which moves | aimed shot | aim at the spot side when target within 2.7 tiles | unknown: WeakSpotAttack area unmeasured | own rule |
| Fan Storm trap | 5-tile ring, edge damage, blinds those inside | area (lobbed) | land it centred on 1+ enemies within 7.3 tiles, then fight inside it | has wrong: damage yes, blindness missing | own rule |
| storm ammo drain | -34 % ammo on cast | star power | storm before an all-in | missing: card off (desc_audit Geisha_unique_2) | own rule |
| Ninja mark dash | 9-tile dash marks, 2720 burst after 2.5 s | dash (Ninja super) | dash through 2+ enemies or a low one; hyper: through any low-hp enemy | has: env.c OnChargeHitStatusEffect | super_engage-like but delayed damage: own rule |
| form switch | swap Geisha / Ninja via gadget | utility | Ninja for range poke (6.7 tiles), Geisha for close fights | has: ChangeCharacter + hyper.c | own rule |
| Strike Spot slow | 30 % slow 2.5 s on a spot hit | star power | chase | missing: card off (desc_audit Geisha_unique_1) | own rule |

Rule sketches
- kaze_spot_strike: Geisha, target <= 2.7 tiles -> dash strike aimed at the spot side ("kaze: strike spot").
- kaze_storm_trap: Geisha, super ready, 1+ enemies within 7.3 tiles and Kaze can follow in -> storm on them ("kaze: fan storm").
- kaze_mark_dash: Ninja, super ready, 2+ enemies in a 9-tile lane or one under 2720 x scale -> super through them ("kaze: mark and burst").
- kaze_form_swap: no enemy within 4 tiles and target 4-7 tiles -> Ninja; enemy within 3 tiles -> Geisha ("kaze: pick aspect").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| storm blinds enemies inside (HasStormVision) | not modelled | cannot see out | superfix_status.c; guides | med | host gap |
| dash contact damage | 750 to enemies within 250 u of the path, plus the end strike | one strike | env.c charge_contact_tick | med (if it double-hits; unmeasured) | host bug (superfix guess) |
| Ninja form hypercharge rate | GeishaTransformed OverchargeChargeMul 45 | 30 (Nov 2025; "secondary forms had old values" fix) | official Oct 2025 notes | low | table row of the form not updated / unknown |
| hypercharged centre tick interval | 20 ticks (guess) | not given | hyper.c, hyper5/e.md | low | superfix guess |
| Geisha speed | 820 | 855 (brawlplanet) | brawlplanet | low | unknown (site scale?) |

## 6. Planner note
super_role: zone (Geisha Fan Storm, primary), engage_dash (Ninja mark dash), utility (form swap). Why: the Geisha super is a lobbed trap zone, not a finisher; roles.py would call it finisher (BehaviorType Attack). The main attack already gets dash_escape (roles.py adash > 0) and avoid_brawl.

## 7. Gaps
- Whether the Strike Spot (WeakSpotAttack area) works in the sim, and whether the dash double-hits: measure.
- Live storm radius, duration, cast range, Ninja dash length: no source gave numbers; table only.
- Which form the sim starts in and whether the form-switch gadget is usable in sim battles.

## 8. Sources
1. https://www.sportskeeda.com/mobile-games/kaze-brawl-stars-main-attack-super - guide (stored copy): forms, attacks, supers, hypercharges.
2. https://theriagames.com/guide/brawl-stars-kaze/ - guide (14 Jun 2025, mod. 2 Jul 2025): names, 200 % spot, gadgets, star powers (30 % 2.5 s, 34 %).
3. https://www.brawlplanet.com/brawlers/kaze - community (Dec 2026): HP 4100, 750, 2.7 tiles, reload 1 s, speed 855.
4. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-june-2025/ - official, 13 Aug 2025: HP 3800 -> 4000, hypercharge 55 -> 45.
5. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-october-2025 - official, 24 Nov 2025: invisibility 2 -> 1.5 s, Ninja super 3000 -> 2720, hypercharge 45 -> 30.
6. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 - official, 31 Mar 2026: storm 1-damage bug fix.
7. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026, .../release-notes-june-2026/, .../game-updates/release-notes-november-2026/ - official: no Kaze balance change after the build.
8. https://supercell.com/en/games/brawlstars/blog/release-notes/updated-june-12-release-notes-the-battle-for-katana-kingdom - official (12 Jun 2025): page body did not load Kaze (failed in part).
9. Local: csv_logic (characters, skills, projectiles_logic, area_effects_logic, status_effects_logic, accessories, cards); bsrl-sim env.c, hyper.c, superfix_status.c, notes/desc_audit.md, notes/issue47.md, roles.py; /mnt/project-files/.task-notes/hyper-wave4/c5.md, hyper5/e.md.

SUMMARY | Kaze | Geisha | values confirmed=9 unconfirmed=8 | behaviours confirmed=0 single-source=0 no-source=0 | custom rules=7 (sim has=3 wrong=1 missing=2 unknown=1) | mismatches high=0 med=2 low=3 | top: Fan Storm does not blind enemies inside in the sim
