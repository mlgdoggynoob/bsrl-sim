# Bolt (codename Rock), batch 1

## 1. Identity
- Live name Bolt, codename Rock, class tank, Epic; new in the April 2026 notes (dated 12 May 2026), full release
  22 Jun 2026 [confirmed: S1 official + S2].
- HP: live 5400 lvl 1 / 10800 lvl 11 (S2, S3, S4) vs sim Hitpoints 5000 [confirmed live 5400: three guides, no official
  number]. Mismatch, see section 5.
- Move speed: base 540, "very slow", rises while he keeps moving (trait); ~8 tiles of travel to top speed [confirmed
  540: S3 + sim 540; ramp: S1 official, 8 tiles wiki-only S3].
- Build note: the sim tables match the "Ramen Rebellion" update (star power text "immune to crowd control for 1
  seconds", UltiChargeUltiMul 90, trail 700) but not the Aug 4 2026 nerfs (shield 40 %), so 68.278.1 sits between them.
- Playstyle: a toy bumper car that builds speed by rolling, rams brawlers for speed-scaled damage, vents heat for an
  area burst, and goes into Overdrive (speed, damage reduction, burning trail) to run through fights.

## 2. Main attack: Battle Bumper
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| contact damage | 540 -> 900 by speed at launch; max 900 -> 760 (Ramen Rebellion) | RockWeapon has no Damage column | ? | [confirmed: S2 table + S5 official] |
| vent (button) damage | double the rolling damage, as area damage, plus speed | BehaviorType StatusEffect, no area on card | ? | [confirmed text: S1 official + S4] |
| ammo | 2 | MaxCharge 2 | yes | [confirmed: S3 + S6 + sim] |
| reload | 2.2 s | RechargeTime 2200 ms | yes | [confirmed: S3 + S6 + sim] |
| range | contact / melee | no CastingRange (facts melee true) | yes | [confirmed: S1 + sim] |
| vent radius / speed gain | not stated | not on card | ? | [unconfirmed: tried S1, S2, S3, S4, S6] [v68 table: not in tables; no vent area or speed-gain field; RockWeapon only self-applies DamageBoostPercent 100, 16 ticks; Brawler_Rock Values unlabelled] |
| top speed / ramp | ~8 tiles to top; Sep 2026 acceleration -15 % | Brawler_Rock component (tick is a bare ret) | ? | [wiki-only: S3; S7 official for -15 %] [v68 table: not in tables; component Values unlabelled, no ramp/top-speed field identifiable; ramp is server logic; -15 % is Sep 2026, after v68] |

**How it works**
- Rolling into a brawler deals damage that grows with his current speed [confirmed: S1 official + S2 + S3]. Sim:
  unknown, probably missing: the attack audit leaves Bolt "unverified" (nothing seen, .task-notes hyper5/att.md) and the
  Brawler_Rock component tick, where the server logic lived, is a bare `ret` in this client (superfix_status.c).
- Pressing attack vents heat: an area burst for double the rolling damage plus a speed gain, using 1 of 2 ammo
  [confirmed: S1 official + S4]. Sim: RockWeapon is a StatusEffect self skill (RockWeaponDamageBoost status, whose only
  modelled field is UltiChargeBoostPercent 50, history/issue46.md); no area damage seen: unknown / likely missing.
- Speed builds while moving and is lost when he stops (the light bar empties) [single-source (wiki-only): S3]. Sim: probe saw a flat
  545 u/s without the super (hyper-notes.md), so the ramp looks missing [?].
- Toss Up star power: at full speed his hits knock enemies upward [confirmed: S1 + S2]; sim: not modelled (issue47.md).
- Walls stop him; only the hypercharged super and Bouncy Ball break walls [confirmed: S1 + S7 hyper text]. Sim: normal
  Bolt stops at walls (walls.md probe).

## 3. Super: Overdrive
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage reduction | 40 % at release; Aug 4 2026: 30 % | RockUltiDamageReduction ShieldPercent 40 (probe 4320 -> 2592) | no (post-build) | [confirmed: S3 + S5 + sim] |
| duration | not stated (trail lasts 4 s) | 80 ticks = 4 s | ? | [unconfirmed: tried S2, S3, S4] [v68 table: table only, status_effects_logic RockUltiDamageReduction DurationTicks = 80 (4 s)] |
| speed boost | "significant"; fills the speed bar | RockSpeedUpMovement +20 % (probe 545 -> 667) | ? | [unconfirmed amount: tried S1, S2, S3] [v68 table: table only, status_effects_logic RockSpeedUpMovement SpeedBoostPercent = 20] |
| trail damage | 550 -> 700 (Ramen Rebellion) per second / 1100 -> 1400 lvl 11 | RockUltiTrail status: 700 per trigger (1400 at lvl 11) | yes | [confirmed: S5 + sim probe hyper5/bolt.md] |
| trail size / life | burn 4 s | Radius 300 (1 tile), TimeMs 3900 | yes (life) | [community: S3; radius unconfirmed] [v68 table: table only, area_effects_logic RockUltiTrail Radius = 300 (1 tile)] |
| charge from super | 100 -> 90 (Ramen Rebellion) | UltiChargeUltiMul 90 | yes | [confirmed: S5 + sim] |
| charge by moving (trait) | Aug 4 2026: -23 % | UltiChargeMul 25, Traits RockChargeUltiOnMove | no (post-build) | [confirmed: S5 official] |
| hypercharge | destroys all walls while the hyper super is on | wall pass breaks tiles (env.c) | yes | [confirmed: S5 + walls.md probe] |

**How it works**
- Instant self buff: speed jumps to top, damage reduction on, and he leaves a lightning trail that burns enemies who
  touch it [confirmed: S1 official + S2 + S3]. Sim: superfix rock_tick re-implements speed +20 % and the trail (its
  spacing is a [guess] copied from Carl); the damage reduction comes from libg (bolt_overdrive.patch).
- Trail ticks damage on enemies inside it (status), set on fire [confirmed: S2 + S3]. Sim: RockUltiTrailStatus, 3
  triggers of 700 measured.
- Unstoppaball: crowd-control immunity for 1 s after the super [confirmed: S5 + sim card text]; sim: not modelled
  (issue47.md Rock_unique_2).
- Super charges only while moving (trait) [confirmed: S2 + S3]; sim: libg trait RockChargeUltiOnMove, rate not checked
  ("ChargeUltiOnMove trait not looked at", hyper5/bolt.md): unknown.
- Gadgets: Bouncy Ball jump works in the sim (720 u, 1000 damage, history/issue46_b34.md) but the speed loss on landing is not
  modelled; Oil Change speed-based shield (2000-4000) is not implemented (history/issue46.md "Bolt's speed shield") [single-source (wiki-only): S3].

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| speed ramp | speed builds while moving, lost on stop | passive | keep moving in long straight lines; avoid stopping near walls | missing [?] (flat 545 in probe) | own rule |
| ram damage by speed | contact damage 540 -> 760/900 by speed | dash (body contact) | ram only at high speed; target hp < ram damage | unknown (likely missing; attack unverified) | own rule |
| heat vent burst | area x2 rolling damage + speed | area (self) | 1+ enemy within ~1-2 tiles at high speed | unknown | own rule |
| Overdrive | speed + 40 % DR + burning trail | self buff + trail area | engage when enemy <= 6 tiles; escape at hp < 35 %; drag trail through choke points | has it (spacing guess; DR 40 vs live 30) | super_engage / super_escape |
| charge by moving | super fills while moving | passive | never idle | unknown (libg trait, rate unchecked) | same as Max's keep_running |
| hyper wall break | breaks walls during hyper super | self buff | open walls to reach campers | has it | own rule |

Rule sketches
- build_speed: no enemy within 3 tiles -> move along the longest open line toward the target, never stop ("speed ramp").
- ram_at_speed: speed near top and enemy <= 3 tiles in the move line -> drive through it ("ram damage scales with speed").
- vent_burst: ammo >= 1 and enemy <= 1.5 tiles -> attack ("vent: double damage area + speed").
- wall_break: hypercharged super on and target behind a wall <= 4 tiles -> drive through the wall ("hyper wall break").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| ram / vent damage | none seen (attack audit unverified) | 540-760 by speed, vent x2 area | S1, S5, hyper5/att.md | high | host: server logic in the Brawler_Rock component is compiled out |
| speed ramp | flat 540 (545 measured) | builds to top speed while moving | S1, S3, hyper-notes.md | high | host: component tick is `ret` [?] |
| HP lvl 1 | 5000 | 5400 (three guides) | S2, S3, S4 | med | unknown (guides may copy pre-release stats) |
| super damage reduction | 40 % | 30 % since Aug 4 2026 | S5 | med | patch after 68.278.1 |
| super charge by moving | UltiChargeMul 25 | -23 % since Aug 4 2026 | S5 | med | patch after 68.278.1 |
| acceleration | n/a | -15 % (Sep 2026) | S7 | low | patch after 68.278.1 |
| Unstoppaball 1 s CC immunity | not applied | applied | S5, issue47.md | low | host: no hook |
| Oil Change shield / Bouncy Ball speed loss | missing | live | S3, history/issue46.md | low | host: not implemented |
| trail spacing | 1.5 x Radius or 3.9 s | unknown | bolt_overdrive.patch | low | superfix guess |

## 6. Planner note
- super_role: engage_dash (speed + damage reduction to run in) with zone (burning trail) and escape_dash. Why: Overdrive
  is a speed and survival buff whose trail punishes chasers and choke points.

## 7. Gaps
- Contact (ram) damage and the vent burst in the sim: measure a moving Bolt touching a dummy, and a vent next to one.
- Speed ramp: log Bolt's speed over 3 s of straight movement without the super.
- Live super duration, speed boost size, vent radius: no source gives them.
- HP 5000 vs 5400: no official number found; check a 2026 stat page or the game's own card.
- Fandom Bolt page and Version History/2026 failed to load (client_error).

## 8. Sources
1. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-april-2026/ - official (dated 12 May 2026):
   Epic tank, trait, attack (vent x2), super, gadgets, star powers text.
2. https://clutchpoints.com/gaming/brawl-stars-bolt-guide - guide: HP 5400/10800, contact 540-900, super 550/s, release 22 Jun 2026.
3. https://www.lootbar.com/blog/en/brawl-stars-bolt-guide.html - guide: HP 5400, speed 540, reload 2.2 s, 2 ammo, 40 % DR,
   trail 4 s burn, 8 tiles to top speed, gadget numbers.
4. https://www.noff.gg/brawl-stars/brawler/bolt - noff.gg (stored copy): vent x2 + speed, gadget cooldowns.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official (3 Aug 2026):
   Ramen Rebellion (max 900 -> 760, super 550 -> 700, charge 100 -> 90, star power), Aug 4 (DR 40 -> 30, trait -23 %).
6. https://metaforge.app/brawlstars/brawlers/bolt - metaforge (stored copy): 5400 / 10800 HP, 2 ammo, 2.2 s.
7. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ - official (1 Sep 2026): acceleration -15 %.
8. FAILED: https://brawlstars.fandom.com/wiki/Bolt and /wiki/Version_History/2026 (client_error).
9. Repo: superfix_status.c rock_tick, bolt_overdrive.patch, env.c wall pass, notes/history/issue46*.md, issue47.md,
   hyper-notes.md, .task-notes/hyper5/bolt.md, hyper-wave4/walls.md.

SUMMARY | Bolt | Rock | values confirmed=11 unconfirmed=5 | behaviours confirmed=8 single-source=2 no-source=0 | custom rules=6 (sim has=2 wrong=0 missing=1 unknown=3) | mismatches high=2 med=3 low=4 | top: ram and vent damage absent in sim (server component compiled out)
