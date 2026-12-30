# Stu (codename Roller), batch 14

The table's display name is Stu, the live name. Build note: the table has Stu's 31 Mar 2026 HP buff (6800 -> 7000 at
lvl 11 = 3500 lvl 1); no later Stu change outside Brawl Arena was found (Sep and Nov 2026 notes list Brawl Arena only).

## 1. Identity
- Live name Stu, codename Roller, class Assassin, rarity Epic [confirmed: gamewith "Epic" + seemeta "Hero" (the Korean name of Epic)].
- HP: live 3500 lvl 1 / 7000 lvl 11 = sim 3500 [confirmed: official Feb 2026 notes 6800 -> 7000, seemeta 3500 / 7000].
- Move speed: sim 720; seemeta lists 750 [community: seemeta lists every normal brawler at 750]. [v68 table: different, characters Roller Speed = 720; seemeta lists every normal brawler at 750; a site scale, not a balance change.]
- Playstyle: hit-and-run stunt man; every hit fully charges a short dash that leaves fire, so he chains shot, dash,
  shot to dodge, chase and burn.

## 2. Main attack: Razzle Dazzle
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per shot | 540 / 1080 | Damage 540 | yes | [confirmed] seemeta 540 / 1080, gamewith 2 x 540 = table |
| shots per attack | 2 | TwoGuns, ActiveTime 250, MsBetweenAttacks 100 | yes | [confirmed] gamewith + game8 + mobi.gg "two" = table TwoGuns |
| range | 7.67 tiles | CastingRange 23 = 7.67 | yes | [confirmed] seemeta + mobi.gg = table |
| reload | 1.5 s | RechargeTime 1500 | yes | [confirmed] seemeta + mobi.gg = table |
| ammo | 3 | MaxCharge 3 | ? | [unconfirmed: tried gamewith, seemeta, mobi.gg] [v68 table: table only, skills RollerWeapon MaxCharge = 3] |
| spread | n/a | Spread 0 (two guns side by side) | n/a | [unconfirmed: tried gamewith, mobi.gg] [v68 table: table only, skills RollerWeapon Spread = 0] |
| projectile speed | n/a | Speed 3300 (11 tiles/s) | ? | [unconfirmed: tried gamewith, theriagames, mobi.gg] [v68 table: table only, projectiles_logic RollerProjectile Speed = 3300 (11 tiles/s)] |
| width / radius | n/a | Radius 150 | ? | [unconfirmed: same] [v68 table: table only, projectiles_logic RollerProjectile Radius = 150] |
| hits to charge super | 1 hit | UltiChargeMul 800 | yes | [confirmed] game8 + mobi.gg "one attack" (table 800 is the largest charge rate) |

**How it works**
- Two fireworks side by side, straight line, stop on the first enemy (no pierce) [confirmed: gamewith + game8 + table
  (no PiercesCharacters)]; sim: same (libg weapon).
- One hit of either shot fully charges the super; super damage (the fire) does not charge the next super
  [confirmed: game8 + mobi.gg; table RollerFire UltiChargePercent 100 is the fire's own share]; sim: charge from the
  table (not measured).
- Walls block the shots [single-source (wiki-only): table, no Indirect]; sim: same.

## 3. Super: Nitro Boost
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| dash length | 2.33 tiles | CastingRange 7 = 2.33, AlwaysCastAtMaxRange, ChargeSpeed 3000 | yes | [confirmed] mobi.gg 2.33 = table |
| dash contact damage | none | Damage none | yes | [confirmed] seemeta super = fire only + table |
| fire damage | 200 / 400 per second, 800 total lvl 1 | RollerFire status Damage 200, TriggerRate 20 (1 s) | yes | [confirmed] seemeta 200 / 400 + mobi.gg 800 total = table |
| fire burn duration | 4 s | DurationTicks 80 = 4 s, Refreshable | yes | [confirmed] mobi.gg 4 s = table |
| trail area | n/a | RollerFire area Radius 300 (1 tile), TimeMs 3000 | ? | [unconfirmed: tried mobi.gg, gamewith, theriagames] [v68 table: table only, area_effects_logic RollerFire Radius = 300 (1 tile)] |
| knockback | none ("can't knockback enemies anymore") | ChargePushback 100 (sim: 600 u) | no | [wiki-only] game8 (2021) [v68 table: different, skills RollerUlti ChargePushback = 100; Live: game8 Sep 2021 says no knockback; v68 table still holds ChargePushback 100. Sim 600 u is the sim's conversion.] |
| cooldown between supers | n/a | Cooldown 0 | ? | [unconfirmed: tried gamewith, mobi.gg] [v68 table: table only, skills RollerUlti Cooldown = 0] |

**How it works**
- A short fixed-length dash in the aimed direction (always full length) [confirmed: mobi.gg + table AlwaysCastAtMaxRange];
  sim: has it (env.c native charge, type 12; .task-notes hyper-wave4/c5.md "dashes 700 u").
- The dash leaves a trail of fire patches (1 tile radius, 3 s); an enemy who touches one burns for 200 a second for
  4 s, refreshed while inside [confirmed: gamewith + game8 + mobi.gg + table]; sim: has it (charge trail spawns
  RollerFire, superfix_status.c applies type-36 StatusEffect areas; earlier notes/history/issue5.md said they acted on nobody,
  fixed later: "Stu fire" listed as working in a #19 task note).
- No knockback on enemies he dashes through [single-source (wiki-only): game8 2021]; sim: pushes them 600 u (env.c charge contact
  applies ChargePushback 100 even with no damage, comment "Surge / Stu 100") -> mismatch.
- The dash is stopped by walls unless the Breakthrough gadget is active [single-source (wiki-only): gadget text "can bash through
  obstacles" implies it]; sim: native mover stops at walls; Breakthrough unknown.
- Zero Drag star power: dash +71 % [confirmed: gamewith + theriagames]; sim: missing (notes/issue47.md Roller_unique).
- Gaso-Heal star power: each super restores 560 HP at lvl 11 [confirmed: official Feb 2026 544 -> 560 + seemeta];
  sim: missing (notes/issue47.md Roller_unique_2).
- Hypercharge Infinitro: super can be used continuously while hypercharged [confirmed: gamewith + theriagames +
  card Roller_overcharge 4000]; sim: has it (env.c charge_end refills 4000 super charge, measured in hyper-wave4/c5.md).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| one-hit super | any attack hit fully charges the dash | passive | after every landed shot: dash is free | has it (table charge rate) | own rule |
| fire trail | 2.33-tile dash leaves 1-tile fire, 200/s for 4 s | dash + area | dash across an enemy's path or through a choke; chase a fleeing enemy | has it (superfix_status type-36 areas) | own rule |
| dash dodge / reposition | short dash out of a line of fire | dash | incoming projectile or enemy within 3 tiles and super ready | has it | same as dash_escape (short dash) |
| dash knockback | (live: none) | dash | n/a | wrong (sim pushes 600 u) | n/a |
| Gaso-Heal | +560 HP per super | passive | HP < 70 %: dash even without a target | missing (issue47) | own rule (feeds dash_escape) |

Rule sketches:
- stu_chain: attack hit landed and super ready, enemy within 7.67 tiles -> dash sideways or toward cover, then shoot ("shot, dash, shot").
- stu_burn: super ready, enemy within 2.33 tiles ahead or retreating along the dash line -> dash through it ("fire trail").
- (Gaso-Heal: once the sim has it, dash when HP < 70 % and no enemy close.)

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| dash knockback | 600 u push on enemies passed | no knockback | game8 (2021, one source) | med | superfix guess (env.c applies the table's ChargePushback 100) |
| Gaso-Heal star power | absent | +560 HP per super | official Feb 2026, seemeta | low | host gap (issue47) |
| Zero Drag star power | absent | dash +71 % | gamewith, theriagames | low | host gap (issue47) |

## 6. Planner note
super_role: utility (one-hit recharge, fire trail as zone) and escape_dash / engage_dash (2.33 tiles, every hit);
the dash itself deals no damage, so not a finisher.

## 7. Gaps
- Knockback: only an old (2021) game8 line says it was removed, but the table still has ChargePushback 100: measure
  live behaviour if possible; sim pushes 600 u.
- Trail patch radius 300 / lifetime 3 s, projectile speed and radius: no live numbers.
- Breakthrough gadget (wall bash) in the sim not checked.

## 8. Sources
1. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 (31 Mar 2026): HP 6800 -> 7000, star power 544 -> 560.
2. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-october-2025 (24 Nov 2025): hypercharge charge 38 -> 32 shots.
3. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ (11 Nov 2026, stored copy): Brawl Arena only.
4. https://seemeta.com/ko/brawl-stars/brawlers/byron (offset part, Dec 2026): Stu card 3500 / 7000, 540 / 1080, super 200 / 400, 7.67 tiles, 1.5 s, speed 750, 560 heal, debris 216.
5. https://gamewith.net/brawl-stars/48115 (8 Jun 2025): 2 x 540, Epic, super text, star powers, hypercharge.
6. https://game8.co/games/Brawl-Stars/archives/323033 (7 Sep 2021, stored copy): one hit charges super, "can't knockback enemies anymore".
7. https://mobi.gg/en/tips/brawl-stars-stu-guide (2021, updated 29 Sep 2026): 7.67 tiles, 1.5 s, dash 2.33, fire 800 over 4 s.
8. https://theriagames.com/?p=62423 (May 2025): star powers, hypercharge.
9. Repo: engine/native/loader/env.c (charge contact, ChargePushback, charge_end), superfix_status.c, notes/history/issue5.md, notes/issue47.md, game tables (skills, status_effects, area_effects).
10. Failed: metaforge.app (client_error); seemeta.com/en/.../stu (card not in the readable part).

SUMMARY | Stu | Roller | values confirmed=11 unconfirmed=8 | behaviours confirmed=7 single-source=3 no-source=0 | custom rules=5 (sim has=3 wrong=1 missing=1 unknown=0) | mismatches high=0 med=1 low=2 | top: sim dash knocks enemies back 600 u; live dash has no knockback
