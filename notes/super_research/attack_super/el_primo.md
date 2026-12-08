# El Primo (codename Luchador, table name Elprimo), batch 9

## 1. Identity
- Live name El Primo, codename Luchador, class tank (since 27/10/21), rarity Rare [confirmed: S1 + S3].
- HP: live 6500 lvl 1 / 13000 lvl 11 (6300 -> 6500 on 16/12/25) = sim Hitpoints 6500 [confirmed: S1 + S3 + sim table].
- Move speed: 770 (fast, 2.57 tiles/s) = sim Speed 770 [confirmed: S1 + sim table]; seemeta lists 800 (its own scale, about
  +4 % on every brawler), not a mismatch.
- Playstyle: very tanky short-range brawler; punches a flurry of piercing fists and leaps over walls with the super to
  land on enemies, knocking them away and breaking walls.

## 2. Main attack: Fists of Fury
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per punch | 380 / 760 (360 -> 380 on 27/02/24) | Damage 380 | yes | [confirmed: S1 + S3 + sim] |
| punches per attack | 4 | 1 bullet every 150 ms over ActiveTime 650, first at once, TwoGuns | ? (4 or 5) | [wiki-only: S1] [v68 table: not in tables; Punch count is derived: shots at 0,150,...,600 ms within 650 gives 5, not 4.] |
| range | 3 tiles | CastingRange 9 = 3 tiles | yes | [confirmed: S3 + sim] |
| reload | 0.8 s | RechargeTime 800 | yes | [confirmed: S3 + sim] |
| ammo | not stated (a tip hints 2) | MaxCharge 3 | ? | [unconfirmed: tried S1, S3] [v68 table: table only, skills LuchadorWeapon MaxCharge = 3] |
| attack time | 0.85 s | ActiveTime 650 | close | [wiki-only: S1] [v68 table: different, skills LuchadorWeapon ActiveTime = 650 (0.65 s); Plus Cooldown 50 still 0.7 s.] |
| punch width | grows as it travels | Radius 150 (0.5 tile), no growth column on the card | ? | [wiki-only: S1] [v68 table: table only, projectiles_logic PrimoDefProjectile Radius = 150; ScaleStart 20 -> ScaleEnd 100; notes' sim value was wrong; Notes say no growth column, but table has ScaleStart 20 -> ScaleEnd 100 (grows), as live says.] |
| projectile speed | not stated | 3261 u/s = 10.9 tiles/s | ? | [unconfirmed: tried S1, S3] [v68 table: table only, projectiles_logic PrimoDefProjectile Speed = 3261 (10.9 tiles/s)] |
| pierce | yes | PiercesCharacters true | yes | [confirmed: S1 + sim] |
| hits to charge super | 11 (12 -> 11 on 25 Nov 2025) | UltiChargeMul 100 | ? | [confirmed: S1 + S5 official] |

**How it works**
- A quick flurry of short straight punches alternating fists; each punch pierces and hits every enemy in its lane
  [confirmed: S1 + sim card (TwoGuns, PiercesCharacters)]. Sim: shipped weapon code.
- Rectangle-shaped (since 2017), punches get wider the farther they travel [single-source (wiki-only): S1]. Sim: card shows only Radius
  150; whether the shipped code grows it is unknown.
- No falloff, no knockback, no status on the main attack [single-source (wiki-only): S1]. Sim: same data.
- Walls block punches [unconfirmed: tried S1]. Sim: no PiercesEnvironment.
- Hypercharged: punches 20 % larger and burn 400 over 2 s (Buffied hypercharge, 1 Sep 2026 notes) [single-source (wiki-only): S4]; the
  Buffies arrived after the build, so not in the sim.

## 3. Super: Flying Elbow Drop
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 960 / 1920 | Damage 960 | yes | [confirmed: S1 + S3 + sim] |
| leap range | "variable" | CastingRange 27 = 9 tiles | ? | [unconfirmed: tried S1, S3] [v68 table: table only, skills LuchadorUlti CastingRange = 27 (9 tiles)] |
| leap speed | not stated | ChargeSpeed 1600 (5.3 tiles/s) | ? | [unconfirmed: tried S1] [v68 table: table only, skills LuchadorUlti ChargeSpeed = 1600 (5.33 tiles/s)] |
| knockback | 2.6 tiles | ChargePushback 130 (host: 6 x 130 = 780 u = 2.6 tiles) | yes | [confirmed: S1 + sim] |
| wall break on landing | yes, "in a radius around him" | CHARGE_LAND_WALL_R 300 u (guess, one tile ring) | ? | [wiki-only: S1] [v68 table: not in tables; CHARGE_LAND_WALL_R 300 is a sim guess; no landing wall-break radius in LuchadorUlti.] |
| hypercharge pull | 2 tiles to the landing point | OverchargedChargePushback -100 (600 u = 2 tiles) | yes | [confirmed: S1 + sim] |
| hypercharge buffs | +20 % speed, +5 % damage, +5 % shield | not on card | ? | [wiki-only: S1] [v68 table: confirmed, characters Luchador OverchargeSpeedPercent = 20; OverchargeDamagePercent 5; OverchargeShieldPercent 5] |

**How it works**
- A leap to the aimed point (shorter throws land sooner), over walls and water; on landing it damages and knocks back
  every enemy around him and destroys obstacles [confirmed: S1 + sim card ChargeType 3, sjump]. Sim: env.c charge code,
  hit radius CHARGE_HIT_R 250, knockback via 0xb49834, landing break CHARGE_LAND_WALL_R 300 (a guess: issue22.md).
- Tank trait: the super also charges from damage taken (2.4x max HP for a full bar) [single-source (wiki-only): S1]. Sim: unknown
  (needs a measurement; same open item as Rosa).
- Hypercharge Gravity Leap: enemies hit are pulled 2 tiles to the landing point, and pulled enemies in bushes or invisible
  are revealed [single-source (wiki-only): S1; pull also in S4 text]. Sim: env.c charge_end pulls on a negative pushback (merged);
  super_audit cannot tell pull from push (TODO in .task-notes); reveal: unknown.
- Super charge from the super's own hits was nerfed slightly (25 Nov 2025, no number) [confirmed: S5 official]. Before the
  build, so in the tables.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| elbow drop leap | up to 9 tiles over walls, damage + 2.6-tile knockback | dash (jump) | enemy 3-9 tiles, low hp enemy or one behind a wall; El Primo hp > 50 % | has it | super_engage (jump instead of a straight dash) |
| leap to escape | same jump away over walls | dash (jump) | hp < 30 %, enemies <= 4 tiles, a wall to jump over | has it | dash_escape |
| landing wall break | removes cover around the landing point | area | enemy camping behind 1-tile walls; open a lane for teammates | has it wrong? (radius 300 a guess) | own rule |
| piercing punch flurry | 4 piercing punches, 3 tiles | aimed shot | enemies within 3 tiles; 2+ lined up | has it (punch count to check) | Rosa's punch_line sketch (piercing punches, about 3.5 tiles) |
| tank trait charge | super charges from damage taken | passive | walk into fire to charge the leap | unknown | own rule (shared by all tanks) |
| hypercharge pull | pulls hit enemies 2 tiles in | dash (jump) + pull | 2+ enemies within 2 tiles of the landing point | has it (not verified by audit) | own rule |
| El Fuego / Meteor Rush (star powers) | burn after super / +25 % speed after super | passive | always when equipped | missing (issue47.md) | own rule |

Rule sketches
- wall_open: super ready, enemy 3-9 tiles behind a wall within 1 tile of the landing point -> leap onto it ("elbow drop
  breaks the cover").
- tank_soak: El Primo hp > 60 %, super not ready, ally under fire -> step into the enemy's line ("tank trait: charge from damage").
- hyper_pull: hypercharge ready and 2+ enemies within 2 tiles of one point <= 9 tiles away -> hypercharged leap there
  ("Gravity Leap pulls them together").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| gadgets reworked (Suplex = dash grab, Asteroid Belt = destroys projectiles) | old throw / meteor gadgets | reworked 1 Sep 2026 | S4 | low | patch after 68.278.1 |
| Asteroid Belt / Meteor Rush nerfs (16 Sep 2026) | build values | 20 s cooldown, -50 % charge; 3 s, 15 % shield | S4 | low | patch after 68.278.1 |
| landing wall-break radius | 300 u (one tile ring) | "a radius around him" | S1, issue22.md | low | superfix guess |
| El Fuego / Meteor Rush | not applied | applied when equipped | issue47.md | low | host: no hook |
| Buffied hypercharge (bigger burning punches) | not modelled | Buffies only | S4 | low | patch after 68.278.1 |

## 6. Planner note
- super_role: engage_dash (primary: the leap over walls with knockback), escape_dash (secondary). Why: the super is a long
  jump that ignores walls and lands with damage and knockback; it is his only way to reach ranged enemies.

## 7. Gaps
- Punch count in the host (ActiveTime 650 / 150 ms could give 4 or 5): measure hits on a static target.
- Ammo count (sim 3, wiki hint 2) and leap range in tiles: no live source.
- Tank trait charge from damage in the host; hypercharge pull vs push on host (audit can't tell).
- Landing wall-break radius: count broken tiles in a block of walls (issue22.md lead).

## 8. Sources
1. https://brawlstars.fandom.com/wiki/El_Primo - fandom (stored copy, history to 16/12/25): stats, attack/super text,
   Gravity Leap 2-tile pull, history.
2. /home/user/bsrl-sim: sim card, env.c (charge, CHARGE_LAND_WALL_R), notes/issue22.md, issue47.md, issue51.md,
   desc_audit.md; .task-notes (El Primo pull merged; audit TODO).
3. https://seemeta.com/en/brawl-stars/brawlers/darryl (page lists El Primo) - 2026-12-07: 6500/13000, 380/760,
   960/1920, 3 tiles, 0.8 s, gadgets (reworked).
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official, 1 Sep 2026 (16 Sep
   maintenance): gadget reworks, Asteroid Belt and Meteor Rush nerfs, Buffies texts.
5. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-october-2025 - official, 24 Nov 2025: super
   charge 12 -> 11 shots, small nerf to charge from the super.
6. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official, 3 Aug 2026: Brawl
   Arena only lines.
7. https://seemeta.com/en/brawl-stars/balance-changes - aggregator: 16 Sep 2026 El Primo nerfs.

SUMMARY | El Primo | Luchador | values confirmed=11 unconfirmed=9 | behaviours confirmed=3 single-source=5 no-source=1 | custom rules=7 (sim has=4 wrong=1 missing=1 unknown=1) | mismatches high=0 med=0 low=5 | top: gadgets reworked 1 Sep 2026, sim has the old ones
