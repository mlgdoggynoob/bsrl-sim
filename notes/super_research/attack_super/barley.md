# Barley (codename Barkeep), batch 23

Table display name "Barley" = live name (texts.csv TID_BARKEEP "BARLEY"). Build note: the table holds the June 2026 notes
(dated 3 Aug 2026) super projectile speeds (1504 -> 1700, hyper 2104 -> 2300); the 4 Aug NanoPower change is Brawl Arena
only. No later Barley balance change was found (Nov 2026: audio / animation fix only). Web note: the shared web-search
budget ran out after one search, so no fandom / guide page could be opened.

## 1. Identity
- Live name Barley, codename Barkeep, class Artillery [confirmed: texts.csv TID_BARKEEP_SHORT_DESC + table ClassArchetype], rarity Rare [unconfirmed: tried official notes, seemeta; table cards.csv Barkeep_unlock Rarity=rare].
- HP: sim 2700 lvl 1 / 5400 lvl 11 [unconfirmed: tried official notes, seemeta]. [v68 table: table only, characters Barkeep Hitpoints = 2700 (5400 lvl 11)]
- Move speed: sim 720 [unconfirmed: tried official notes, seemeta]. [v68 table: table only, characters Barkeep Speed = 720 (2.4 tiles/s)]
- Playstyle: thrower who lobs bottles over walls; each bottle leaves a damaging puddle that denies an area; the super
  covers a huge area in flames.

## 2. Main attack: Undiluted
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | n/a (card stat is damage per second) | Damage 800 (1600 lvl 11) | ? | [unconfirmed: tried official notes, seemeta] [v68 table: table only, skills BarkeepWeapon Damage = 800 (1600 lvl 11)] |
| range | n/a | CastingRange 22 = 7.33 tiles | ? | [unconfirmed: tried official notes, seemeta] [v68 table: table only, skills BarkeepWeapon CastingRange = 22 (7.33 tiles)] |
| reload | n/a | RechargeTime 2000 | ? | [unconfirmed: tried official notes] [v68 table: table only, skills BarkeepWeapon RechargeTime = 2000 (2 s)] |
| ammo | n/a | MaxCharge 3 | ? | [unconfirmed: tried official notes] [v68 table: table only, skills BarkeepWeapon MaxCharge = 3] |
| projectiles per shot | 1 bottle | NumBulletsInOneAttack 1 | yes | [confirmed] game text "lobs a bottle" + table |
| projectile speed | n/a | Speed 1750, Gravity 240 (lobbed) | ? | [unconfirmed: tried official notes] [v68 table: table only, projectiles_logic BarkeepProjectile Speed / Gravity = 1750; 240] |
| puddle radius / time | n/a | Barley_def_atk Dot, Radius 600, 1900 ms | ? | [unconfirmed: tried official notes] [v68 table: table only, area_effects_logic Barley_def_atk Radius / TimeMs = 600 (2 tiles); 1900] |

**How it works**
- Lobbed bottle that flies over walls and lands at the aim point [confirmed: game text "lobs" + table Indirect projectile]; sim: same (libg weapon).
- On landing it splashes and leaves a puddle that keeps damaging enemies standing in it [confirmed: game text + table skin SpawnAreaEffectObject Barley_def_atk, Type Dot 1900 ms]; sim: has it: env.c admits Dot / Hot areas (--area-dot, on by default), shipped libg had them off.
- No knockback or slow on the attack [single-source: tried official notes; table has none]; sim: same.
- Medical Use star power: heals Barley per attack; Extra Noxious: more puddle damage [single-source: tried official notes; card texts, Values 10 / 200 not decoded]; sim: missing (issue47).
- Sticky Syrup Mixer gadget: slow puddle (radius 1000, 4 s, -400 speed) [single-source: tried official notes; card text + table]; sim: has it (area gadgets at the brawler, PR #28).
- Herbal Tonic gadget: healing potion area for allies [confirmed: card text "810 health per second" + table code 59]; sim: has it (gadget.c REPEAT, works live, .task-notes).

## 3. Super: Last Call
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per area | n/a (card: damage per second each) | Damage 800 (1600 lvl 11) | ? | [unconfirmed: tried official notes] [v68 table: table only, skills BarkeepUlti Damage = 800 (1600 lvl 11)] |
| bottles | "a flurry" | AttackPattern 9, ActiveTime 1050 / MsBetweenAttacks 200 = 5 (sim audit: 5 + 5 areas) | ? | [unconfirmed: tried official notes; table + audit only] [v68 table: table only, skills BarkeepUlti ActiveTime / MsBetweenAttacks = 1050; 200] |
| super range | n/a | CastingRange 28 = 9.33 tiles | ? | [unconfirmed: tried official notes] [v68 table: table only, skills BarkeepUlti CastingRange = 28 (9.33 tiles)] |
| projectile speed | 1700 (since 3 Aug 2026) | Speed 1700 | yes | [confirmed] official June 2026 notes + seemeta = table |
| area radius / time | "a huge area" | BarkeepUltiExplosion Dot, Radius 600, 3900 ms | ? | [unconfirmed: tried official notes] [v68 table: table only, area_effects_logic BarkeepUltiExplosion Radius / TimeMs = 600 (2 tiles); 3900] |
| spread | n/a | Spread 75, MinDistanceForSpread 2100 | n/a | [unconfirmed: tried official notes (unit unclear)] [v68 table: table only, skills BarkeepUlti Spread; projectiles_logic BarkeepUltiProjectile MinDistanceForSpread = 75; 2100] |
| hypercharge Bottled-Up Rage | 3 big brews, destroy bushes, speed 2300 | 3 projectiles, area r1100, DestroysOnlyBushes, Speed 2300 | yes | [confirmed] official June 2026 (2104 -> 2300) + texts.csv + table |

**How it works**
- A stream of fiery bottles lobbed over walls across a wide band around the aim point, each leaving a burning area
  [confirmed: game text TID_BARKEEP_ULTI_DESC + table AttackPattern 9 / Dot areas]; sim: has it (libg skill, Dot areas admitted by env.c).
- Areas do not stack on one enemy faster than once per second (SameAreaEffectCanNotDamageMs 1000) [single-source: tried official notes; table only]; sim: same rows.
- Barley can move while throwing [single-source: tried official notes; table CanMoveAtSameTime]; sim: same.
- Hypercharge: 3 big brews (radius 1100) that also burn bushes [confirmed: official + texts.csv + table]; sim: has it (hyper.c card 201; bushes destroyed live, .task-notes/hyper-wave4/c1.md).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| lob over walls + puddle | bottle over cover, damage over time on the spot | area (lobbed) | enemy behind a wall within 7.33 tiles; enemy in a choke or on an objective | has it | barrel_zone? only if that rule is a lobbed area-denial throw (same delivery, same conditions); else own rule |
| Last Call carpet | many burning areas over a wide band | area (lobbed) | 2+ enemies within ~3 tiles in a choke, on a hot zone or capture point, or an enemy behind walls | has it | own rule (zone) |
| bush burn (hyper) | hyper super destroys bushes | area | enemies hiding in bushes, hypercharge ready | has it | own rule |
| Herbal Tonic | heal area for allies | area (gadget) | ally below 50 % HP within 10 tiles | has it | heal_mate (same trigger) |

Rule sketches:
- puddle_zone: enemy behind a wall or in a choke within 7.33 tiles -> lob at the enemy's path, not its feet ("deny the lane").
- last_call: super ready, 2+ enemies within 3 tiles of a point within 9.33 tiles, or an enemy holding an objective -> super there ("flame carpet").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Medical Use / Extra Noxious | absent | heal per attack / more puddle damage | card texts | low | host gap (issue47) |

No balance mismatch found: the build already holds the newest official Barley change (super speeds, 3 Aug 2026).

## 6. Planner note
super_role: zone (wide lasting fire over a choke or objective); finisher on enemies stuck behind walls.

## 7. Gaps
- Live attack / super damage, ranges, puddle size and duration: fandom not reachable (search budget out).
- Barley's damage is per second in a Dot area: measure total damage per bottle on a standing target in the sim.
- Star power values (10, 200) not decoded.

## 8. Sources
1. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ (3 Aug 2026, stored copy): super speed 1504 -> 1700, hyper 2104 -> 2300; NanoPower (Brawl Arena).
2. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ (11 Nov 2026): hypercharge audio / animation fix only.
3. https://seemeta.com/en/brawl-stars/balance-changes (Dec 2026): same super speeds.
4. Game data (bsrl-game assets): texts.csv (TID_BARKEEP_*), skills.csv, projectiles_logic / _skin.csv, area_effects_logic.csv, cards.csv, accessories.csv, status_effects_logic.csv.
5. Repo: engine/native/loader/env.c (Dot / Hot area patch), hyper.c (card 201), gadget.c, notes/issue47.md; /mnt/project-files/.task-notes (hyper-wave4/c1.md, gadget notes).
6. Failed / not tried: brawlstars.fandom.com (no search left).

SUMMARY | Barley | Barkeep | values confirmed=3 unconfirmed=11 | behaviours confirmed=5 single-source=5 no-source=0 | custom rules=4 (sim has=4 wrong=0 missing=0 unknown=0) | mismatches high=0 med=0 low=1 | top: none (only star powers absent, a host gap)
