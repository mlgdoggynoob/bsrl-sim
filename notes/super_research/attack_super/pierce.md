# Pierce (codename Bulletstorm), batch 23

Table display name "Pierce" is the live name (texts.csv TID_BULLETSTORM "PIERCE"; official notes Feb-Nov 2026 name him).
Build note: the table holds the Feb 2026 (31 Mar), April 2026 (12 May) and June 2026 (3 Aug) changes (super 1400,
Swimpossible 25 %, Bottomless Mags 22 s, You Only Brawl Twice 18 s) but not the 11 Nov 2026 last-shot nerf (1500 -> 1400).
Web note: the shared web-search budget ran out after one search, so no fandom / guide page could be opened.

## 1. Identity
- Live name Pierce, codename Bulletstorm, class Marksman [confirmed: texts.csv + table ClassArchetype], rarity Legendary [unconfirmed: tried official notes, seemeta; table cards.csv Bulletstorm_unlock Rarity=legendary].
- HP: sim 3000 lvl 1 / 6000 lvl 11 [unconfirmed: tried official notes, seemeta (Brawl Arena HP only)]. [v68 table: table only, characters Bulletstorm Hitpoints = 3000 (6000 at lvl 11)]
- Move speed: sim 720 [unconfirmed: tried official notes, seemeta]. [v68 table: table only, characters Bulletstorm Speed = 720 (2.4 tiles/s)]
- Playstyle: long-range sniper with no timed reload: hits drop shells that refill ammo and fire auto shots; the last
  shell in the clip hits harder; the super marks an area and auto-shoots everyone in it.

## 2. Main attack: Pool Sniper
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage (shots 1-2) | n/a | Damage 950 (1900 lvl 11) | ? | [unconfirmed: tried official notes, seemeta] [v68 table: table only, skills BulletstormWeapon Damage = 950 (1900 at lvl 11)] |
| last-shot damage | 1400 / 2800 (since 11 Nov 2026) | Damage 1500, AlwaysCriticalHit | no | [confirmed] official Nov 2026 notes (1500 -> 1400) |
| range | n/a | CastingRange 30 = 10 tiles | ? | [unconfirmed: tried official notes, seemeta] [v68 table: table only, skills BulletstormWeapon CastingRange = 30 (10 tiles)] |
| reload | only by collecting shells or emptying the clip | no RechargeTime | yes (shape) | [confirmed] game text + table |
| ammo | n/a | MaxCharge 3 | ? | [unconfirmed: tried official notes] [v68 table: table only, skills BulletstormWeapon MaxCharge = 3] |
| projectile speed | n/a | Speed 4000 | ? | [unconfirmed: tried official notes] [v68 table: table only, projectiles_logic BulletstormProjectile Speed = 4000 (13.33 tiles/s)] |
| width / radius | n/a | Radius 100 (last shot 110) | ? | [unconfirmed: tried official notes] [v68 table: table only, projectiles_logic BulletstormProjectile Radius = 100; BulletstormLastShotProjectile Radius 110] |
| super charge | 10 % slower (25 Feb 2026) | UltiChargeMul 65 | ? | [confirmed] official Feb 2026 + sportsdunia (no table check possible) |

**How it works**
- One straight long shot, stops on the first enemy, blocked by walls [single-source: tried official notes; table has no pierce flags]; sim: same rows.
- A hit drops a shell next to Pierce; collecting it fires an automatic piercing shot at the nearest visible target and
  refills ammo [confirmed: game text TID_BULLETSTORM_WEAPON_DESC + table BulletstormShellProjectile / OnShellPickedUpProjectile]; sim: unknown: superfix_status.c says the shell drop from his hits (listener char +0x280) is not done there, and the component tick that libg never calls holds his ammo logic; the hyper audit saw shells from the super's marked shots.
- No timed reload: ammo comes back only from shells or by emptying the clip [confirmed: game text + table (no RechargeTime)]; sim: unknown, needs a measurement (risk: no reload at all).
- The last ammo in the clip is a bigger critical shot [confirmed: game text + table SecondarySkill / AlwaysCriticalHit]; sim: has it (attack code swaps the skill, superfix_status.c comment).
- Mission Swimpossible: last shot slows 25 % for 1 s [confirmed: official April 2026 (30 -> 25 %) + table BulletstormLastShotSlow 25 %, 20 ticks]; sim: missing (issue47, card off).
- Slip 'n Snipe: +15 % speed for 1 s on shell pickup [single-source: tried official notes; table BulletstormShellPickupSpeedUp 15 %]; sim: missing (issue47).
- Bottomless Mags gadget 22 s, You Only Brawl Twice 18 s [confirmed: official June 2026 + table cooldown 440 / 360 ticks]; sim: unknown (custom gadget types reload_spawn_shell / absorb_shells_shield_pushback).

## 3. Super: Fish in a Barrel
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per marked shot | 1400 / 2800 (since 12 May 2026) | component Values[4] 1400 (sim measured 2800 lvl 11) | yes | [confirmed] official April 2026 (1600 -> 1400) + table |
| super range | n/a | CastingRange 25 = 8.33 tiles, lobbed (AimIndirectAsFlat) | ? | [unconfirmed: tried official notes] [v68 table: table only, skills BulletstormUlti CastingRange = 25 (8.33 tiles); AimIndirectAsFlat] |
| mark area | n/a | BulletstormUltiWarning 800 ms -> MarkArea Radius 900, mark 7 ticks | ? | [unconfirmed: tried official notes] [v68 table: table only, area_effects_logic BulletstormUltiWarning TimeMs = 800; MarkArea Radius 900 (3 tiles); BulletstormUltiMark DurationTicks 7] |
| marked shot | homing, passes walls | Speed 4500, TravelType 9, HomeDistance 8, PassesEnvironment | ? | [unconfirmed: tried official notes; table only] [v68 table: table only, projectiles_logic BulletstormUltiMarkedProjectile Speed = 4500; TravelType 9; HomeDistance 8; PassesEnvironment true] |
| hypercharge Second Wave | 2 waves, 2nd weaker, pierces Brawlers | 2nd wave 12 ticks later at 50 %, PiercesCharacters | yes | [confirmed] official Feb 2026 + texts.csv + component Values 12 / 50 |

**How it works**
- Pierce lobs a marker; after 0.8 s the area marks every enemy in it, and he fires one homing piercing shot at each
  marked Brawler [confirmed: game text TID_BULLETSTORM_ULTI_DESC + table warning / mark / marked-shot rows]; sim: has it (superfix_status.c pierce_mark, measured 2800 per target lvl 11).
- Each marked shot that hits drops a shell next to Pierce [confirmed: game text + table]; sim: has it (audit saw 1 shell per marked hit, .task-notes/hyper-wave4/pierce.md).
- The marked shots pass walls [single-source: tried official notes; table PassesEnvironment]; sim: same rows.
- Hypercharge: second wave 0.6 s later at 50 % damage, shots pierce [confirmed: official + texts.csv + table]; sim: has it (pierce_tick, measured 2940 + 1470).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| shell loop | hits drop shells: pick up for ammo + an auto piercing shot | stacking (pickup) | shell on the ground within 2 tiles, ammo < 3, no enemy within 4 tiles | unknown (shell drop from attack hits not done in superfix; reload unmeasured) | own rule |
| last-shot crit | last ammo hits harder (and slows with Swimpossible) | aimed shot | ammo = 1: save it for an enemy below last-shot damage or a sure hit | has it (damage 1500, live 1400) | own rule |
| marked barrage | area mark, then homing shots through walls | area (lobbed) | 1+ enemies within 3 tiles of a point 8.33 tiles away, incl. behind walls or in bushes | has it | own rule |

Rule sketches:
- shell_pickup: shell within 2 tiles, ammo < 3, no enemy within 4 tiles -> walk over it ("reload from shell").
- last_shot_hold: ammo = 1, target HP > last-shot damage and hit chance low -> wait for a clean line ("save the crit").
- mark_barrage: super ready, an enemy cluster or a hidden enemy within 3 tiles of a point within 8.33 tiles -> super there ("mark and shoot through cover").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| last-shot damage | 1500 | 1400 | official Nov 2026 | med | patch after 68.278.1 |
| super damage fact | sdmg 0 in the sim card facts | 1400 per marked enemy | table component, official April 2026 | med | facts read the skill row (damage lives in the component) |
| shells from attack hits / reload | not done in superfix; reload unmeasured | core of his kit | game text, superfix_status.c | high (if missing) | host gap (component tick never called) |
| Swimpossible / Slip 'n Snipe | absent | 25 % slow / 15 % speed | official April 2026, table | low | host gap (issue47) |

## 6. Planner note
super_role: zone (area mark that shoots through cover) and finisher (homing shots on low enemies); no movement.

## 7. Gaps
- Measure in the sim: does a main-attack hit drop a shell, does pickup refill ammo and fire, does he reload after
  emptying the clip (and how fast: component Values 60, 8, 40, 600 unknown).
- Live attack damage, range and HP: fandom not reachable (search budget out).

## 8. Sources
1. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 (31 Mar 2026): Bottomless Mags 16 -> 18 s, super charge 10 % slower, hypercharge text.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-april-2026/ (12 May 2026): super 1600 -> 1400, Swimpossible 30 -> 25 %.
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ (3 Aug 2026): Bottomless Mags 18 -> 22 s, YOBT 12 -> 18 s.
4. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ (11 Nov 2026): last shot 1500 -> 1400.
5. https://www.sportsdunia.com/gaming/brawl-stars-balance-changes-february-2026 (25 Feb 2026): same Feb changes.
6. https://seemeta.com/en/brawl-stars/balance-changes (Dec 2026): Feb / Apr / Jun changes.
7. Game data (bsrl-game assets): texts.csv (TID_BULLETSTORM_*), skills.csv, projectiles_logic.csv, area_effects_logic.csv, status_effects_logic.csv, character_components_logic.csv, cards.csv, accessories.csv.
8. Repo: engine/native/loader/superfix_status.c (pierce_mark / pierce_tick), notes/issue47.md; /mnt/project-files/.task-notes/hyper-wave4/pierce.md.
9. Failed / not tried: brawlstars.fandom.com (no search left).

SUMMARY | Pierce | Bulletstorm | values confirmed=5 unconfirmed=8 | behaviours confirmed=8 single-source=3 no-source=0 | custom rules=3 (sim has=2 wrong=0 missing=0 unknown=1) | mismatches high=1 med=2 low=1 | top: shell drop and reload from attack hits possibly missing in sim
