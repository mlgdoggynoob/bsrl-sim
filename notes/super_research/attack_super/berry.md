# Berry (codename Painter), batch 14

The table's display name is Berry, the live name. No Berry balance line in the official 2026 notes I read (Feb, Apr,
Jun / Aug, Aug / Sep, Nov 2026); the Dec 2026 stat site matches the table (HP 2600, 660, 6.3 tiles, 2.4 s).

## 1. Identity
- Live name Berry, codename Painter, class Support, rarity [unconfirmed: tried gamewith, brawlplanet, theriagames (no rarity field)].
- HP: live 2600 lvl 1 / 5200 lvl 11 = sim 2600 [confirmed: brawlplanet Dec 2026 = table; 2025 guides said 2500, so a later buff].
- Move speed: sim 720; brawlplanet 750 [community: site convention, normal brawlers listed at 750]. [v68 table: different, characters Painter Speed = 720 (2.4 tiles/s); brawlplanet lists normal-speed brawlers at 750 by site convention, not a balance change]
- Playstyle: healer-controller who lobs ice cream that hurts enemies and heals allies, leaving puddles that keep doing
  both; the super is a long dash that heals teammates it passes, hits enemies, and paints a trail of puddles.

## 2. Main attack: Meltdown
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| impact damage | 660 / 1320 | Damage 660 | yes | [confirmed] gamewith + theriagames + brawlplanet = table |
| impact heal | 330 / 660 | PainterAreaExplosion CustomValue 50 (% of damage) | yes | [confirmed] theriagames 330 = table 50 % |
| range | 6.33 tiles | CastingRange 19 = 6.33 | yes | [confirmed] brawlplanet 6.3 = table |
| reload | 2.4 s | RechargeTime 2400 | yes | [confirmed] brawlplanet 2.4 s + gamewith "very slow" = table |
| ammo | 3 | MaxCharge 3 | ? | [unconfirmed: tried brawlplanet, gamewith] [v68 table: table only, skills PainterWeapon MaxCharge = 3] |
| splash radius | n/a | PainterAreaExplosion Radius 500 (1.67 tiles) | ? | [unconfirmed: tried gamewith, sportskeeda, brawlplanet] [v68 table: table only, area_effects_logic PainterAreaExplosion Radius = 500 (1.67 tiles)] |
| puddle damage / heal | 660 / 330 per s lvl 1 (1320 / 660 lvl 11) | PainterAreaEffect HotAndDot 100 % / 50 % of 660 per s | yes | [confirmed] sportskeeda 1320 / 660 + gamewith 660 / 330 = table |
| puddle duration | n/a | TimeMs 5999 (6 s), DelayFirstTick | ? | [unconfirmed: tried gamewith, sportskeeda, brawlplanet] [v68 table: table only, area_effects_logic PainterAreaEffect TimeMs = 5999 (6 s)] |
| projectile speed | n/a | Speed 2200, Gravity 330 (lobbed) | ? | [unconfirmed: tried same] [v68 table: table only, projectiles_logic PainterProjectile Speed / Gravity = 2200; 330] |
| hits to charge super | n/a (trait: healing charges it) | UltiChargeMul 75, UltiChargeUltiMul 60 | ? | [wiki-only] sportskeeda (trait) [v68 table: table only, characters Painter UltiChargeMul / UltiChargeUltiMul = 75; 60] |

**How it works**
- A lobbed scoop thrown at a target point, over walls [confirmed: brawlplanet "targeted area" + table Indirect];
  sim: same (libg projectile).
- On impact a 1.67-tile splash hits enemies for 660 and heals allies for 330 (HealAndDamage) [confirmed: theriagames +
  brawlplanet "on impact" + table]; sim: impact likely works (libg HealAndDamage area); super_audit lists "Berry heal"
  as a partial attack check (hyper-notes.md, .task-notes hyper5/att.md), cause not traced.
- The splash leaves a puddle (chain PainterAreaEffect, HotAndDot, about 6 s) that does 660/s to enemies and heals
  allies 330/s inside [confirmed: sportskeeda + brawlplanet "over time" + table]; sim: likely missing: libg's area
  apply skips HotAndDot (type 35) and env.c only runs zones for a charge's own areas (env.c zone_add comment,
  notes/history/issue5.md "Zones are env-side and only for the charge's own areas") -> needs a measurement.
- Floor Is Fine star power: +50 % reload on own ice cream [confirmed: gamewith + theriagames + card text]; sim:
  missing (notes/issue47.md Painter_unique).
- Making a Mess star power: +20 % impact damage where there is no ice cream [confirmed: gamewith + card text]; sim:
  missing (notes/issue47.md Painter_unique_2).

## 3. Super: Sweet Swirl
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| dash contact damage (enemies) | 1520 / 3040 | Damage 1520 (sim x2 = 3040) | yes | [confirmed] gamewith 1520 + theriagames = table |
| dash contact heal (allies) | 1520 / 3040 | env.c heals Damage x2 | yes | [confirmed] gamewith "damage/heal 1520" + theriagames heal 1520 |
| dash length | n/a ("long") | CastingRange 25 = 8.33 tiles, AlwaysCastAtMaxRange, ChargeSpeed 3000 | ? | [unconfirmed: tried gamewith, sportskeeda, theriagames] [v68 table: table only, skills PainterUlti CastingRange / ChargeSpeed = 25 (8.33 tiles); 3000] |
| trail damage / heal | 660 / 330 per s lvl 1 | PainterAreaEffect 100 % / 50 % of 660 | yes | [confirmed] gamewith 660 / 330 + sportskeeda 1320 / 660 = table |
| trail patch radius / duration | n/a | Radius 500, 6 s, one patch per 500 u | ? | [unconfirmed: tried same] [v68 table: table only, area_effects_logic PainterAreaEffect Radius / TimeMs = 500; 5999] |

**How it works**
- A spinning dash in a straight line, always to full length [confirmed: sportskeeda + table Charge
  AlwaysCastAtMaxRange]; sim: has it (env.c native charge, type 21).
- Enemies on the path take 1520 (3040 at lvl 11), teammates on the path are healed the same [confirmed: gamewith +
  theriagames + sportskeeda (launch value 3400)]; sim: has it (env.c charge contact, ally heal Damage x2, measured
  4240 -> 7280 in notes/history/issue6-leftovers.md).
- The dash drops a trail of ice cream puddles, same values as the attack's puddle [confirmed: gamewith + sportskeeda +
  table]; sim: has it (env.c zones, measured 1320 / 660 per s at power 11, notes/history/issue6-leftovers.md).
- Whether the dash passes over walls or water: unknown [unconfirmed: tried sportskeeda, gamewith, brawlplanet]; sim:
  native charge path (card facts: jump charge).
- Hypercharge Double Scoops: the trail drops twice the scoops [confirmed: gamewith + theriagames + brawlplanet]; sim:
  has it (env.c painter_scoops, live areas 4 -> 8 in .task-notes hyper-wave4/c1.md; placement is a guess).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| heal-damage splash | one lobbed shot hurts enemies and heals allies in 1.67 tiles | aimed shot (lobbed) | teammate below 70 % HP within 6.33 tiles, or enemy behind a wall | has it (impact; heal check partial) | same as heal_mate for the ally part; own rule for over-wall poke |
| lingering puddle | 6 s area, 660/s damage, 330/s heal | area (from the shot) | zone a choke, an objective, or where a teammate stands and fights | missing (likely; needs measurement) | own rule |
| dash heal pass | 8.33-tile dash heals allies 1520 and hits enemies 1520 | dash | teammate low within 8.33 tiles on a line, or escape through allies | has it (measured) | own rule (heal_mate by dash) |
| trail paint | dash leaves puddles along 8.33 tiles | dash + area | lay a heal path behind a push, or cut a lane | has it (measured) | own rule |
| Floor Is Fine | +50 % reload on own puddle | passive | stand in own puddle while trading | missing (issue47) | own rule |

Rule sketches:
- berry_splash: attack ready, teammate HP < 70 % within 6.33 tiles and an enemy within 1.67 tiles of the teammate -> lob at the pair ("heal and hurt in one").
- berry_zone: attack ready, no direct target, objective or choke within 6.33 tiles -> lob onto it ("puddle zone").
- berry_dash_heal: super ready, teammate HP < 50 % within 8.33 tiles on a clear line -> dash through the teammate ("swirl heal").
- (Floor Is Fine: prefer fighting from own puddle, once the sim has it.)

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| main-attack puddle (HotAndDot chain) | likely inert (env zones only for charge areas) | 660 / 330 per s for about 6 s | sportskeeda, brawlplanet, table | high | host gap (area type 35 outside the charge) - needs sim measurement |
| Floor Is Fine / Making a Mess | absent | +50 % reload / +20 % damage | gamewith, card texts | low | host gap (issue47) |

## 6. Planner note
super_role: heal_team (dash heals every teammate it passes, then a heal trail); secondary zone (puddles) and
escape_dash (8.33-tile dash). Contact damage 1520 can finish low enemies on a line.

## 7. Gaps
- Measure in the sim whether the attack's puddle (PainterAreaEffect chained from PainterAreaExplosion) damages and
  heals; and why the attack's heal check is partial.
- Dash length 8.33 tiles, puddle radius 1.67 tiles and 6 s life, hits to charge: no live numbers found.
- brawlplanet (Dec 2026) names star power "Sticky Toppings" and gadget "Secret Formula", not in the table's cards
  (Making a Mess, Healthy Additives): could be a post-build change; not confirmed by official notes I read.
- Rarity not found.

## 8. Sources
1. https://www.brawlplanet.com/brawlers/berry (Dec 2026): 2600 HP, 660, 6.3 tiles, 2.4 s, speed 750, ability text, other gadget / star power names.
2. https://gamewith.net/brawl-stars/48056 (8 Jun 2025): 660, super 1520, 660 / 330 per s, star powers, gadget, hypercharge.
3. https://theriagames.com/?p=54555 (May 2025): 660 / 330 heal, super heal 1520, star powers, hypercharge.
4. https://sportskeeda.com/esports/berry-brawl-stars-main-attack-super (Brawl Talk 22 Jun 2024, stored copy): puddle 1320 / 660 per s, dash 3400 damage and heal (launch), trait.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/, .../release-notes-august-2026/, .../release-notes-november-2026/, .../release-notes-february-2026: no Berry balance lines (2026).
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-june-2025/ (13 Aug 2025): Brawl Arena only.
7. Repo: engine/native/loader/env.c (zones, charge heal, painter_scoops), notes/history/issue5.md, notes/history/issue6-leftovers.md, notes/issue47.md, hyper-notes.md, game tables (skills, area_effects, projectiles_skin).
8. Failed: seemeta.com/en/.../berry (card not in the readable parts), metaforge (not tried after other failures).

SUMMARY | Berry | Painter | values confirmed=9 unconfirmed=9 | behaviours confirmed=9 single-source=0 no-source=1 | custom rules=5 (sim has=3 wrong=0 missing=2 unknown=0) | mismatches high=1 med=0 low=1 | top: attack's lingering puddle likely inert in sim (HotAndDot zones only for dashes)
