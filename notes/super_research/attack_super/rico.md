# Rico (codename TrickshotDude), batch 7

The table's display name is "Ricochet"; the live name is Rico (card texts in notes/desc_audit.md). Build note: the sim
table has Rico's 30 Mar 2026 damage nerf but not the 1 Sep 2026 gadget nerf (Multiball 980 -> 900) nor the 11 Nov 2026
Robo Retreat nerf (35 % -> 25 %), so 68.278.1 is about Aug 2026 (see Nita.md).

## 1. Identity
- Live name Rico, codename TrickshotDude, class Damage Dealer, rarity Super Rare [unconfirmed: tried game8, gamewith, theclick (no rarity field)].
- HP: live 3000 lvl 1 / 6000 lvl 11 [confirmed: seemeta 3000 / 6000, theclick 6000 = sim 3000].
- Move speed: sim 720; seemeta lists 750 [community: seemeta lists every "normal" brawler at 750]. [v68 table: different, characters TrickshotDude Speed = 720 (2.4 tiles/s); seemeta lists every normal brawler at 750, likely its own scale, not a patch]
- Playstyle: long-range sharpshooter whose bullets bounce off walls and gain range, so he hits around corners and in
  narrow lanes; the super is a long piercing, bouncing stream.

## 2. Main attack: Bouncy Bullets
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per bullet | 300 / 600 | Damage 300 | yes | [confirmed] official 30 Mar 2026 (320 -> 300), seemeta 600, theclick 600 |
| bullets per attack | 5 | 1 per tick, ActiveTime 600 / MsBetweenAttacks 120 = 5 | yes | [confirmed] gamewith + game8 "5 x" = table |
| range | 9.67 tiles | CastingRange 29 = 9.67 | yes | [confirmed] seemeta + theclick = table |
| reload | 1.1 s | RechargeTime 1100 | yes | [confirmed] seemeta + theclick = table |
| ammo | 3 | MaxCharge 3 | yes | [unconfirmed: tried gamewith, game8, theclick (ammo not listed)] [v68 table: table only, skills TrickshotDudeWeapon MaxCharge = 3] |
| spread | small | Spread 15 (unit unclear) | n/a | [unconfirmed: tried gamewith, game8] [v68 table: table only, skills TrickshotDudeWeapon Spread = 15] |
| projectile speed | n/a | Speed 3478 | ? | [unconfirmed: tried game8, gamewith, theclick] [v68 table: table only, projectiles_logic TrickshotDudeProjectile Speed = 3478 (11.59 tiles/s)] |
| width / radius | n/a | Radius 101 | ? | [unconfirmed: tried game8, theclick] [v68 table: table only, projectiles_logic TrickshotDudeProjectile Radius = 101] |
| range added per bounce | "gains range" | DistanceAddFromBounce 500 (1.67 tiles) | ? | [unconfirmed: tried game8, gamewith, theclick (no number)] [v68 table: table only, projectiles_logic TrickshotDudeProjectile DistanceAddFromBounce = 500 (1.67 tiles)] |
| max bounces | n/a | MaxDistanceBounces 6 | ? | [unconfirmed: tried game8, gamewith, theclick] [v68 table: table only, projectiles_logic TrickshotDudeProjectile MaxDistanceBounces = 6] |
| hits to charge super | 16 direct hits (Oct 2026 guide); official Feb 2026: "12 to 15 shots" | UltiChargeMul 85 | ? | [community] theclick; official notes give 15 (conflict) [v68 table: not in tables; hits-to-super is a formula result; UltiChargeMul 85 and UltiChargeUltiMul 105 match notes] |

**How it works**
- Five bullets in a quick stream along the aim with a small spread, first one instant [confirmed: gamewith + game8 + table AttackPattern 1, 5 ticks]; sim: same (libg weapon).
- Bullets bounce off walls and gain range on each bounce, so they reach enemies behind cover [confirmed: gamewith + game8 = table IsBouncing / DistanceAddFromBounce]; sim: has it per the table (libg projectile); range per bounce and bounce count not measured.
- Main-attack bullets stop on the first enemy (no pierce) [single-source (wiki-only): table has no PiercesCharacters; guides call only the super piercing]; sim: same.
- Super Bouncy star power: bullets (attack and super) deal +120 lvl 1 / +240 lvl 11 after their first bounce [confirmed: theclick 240 + card text; older guides 124 / 128]; sim: missing (issue47 bounced_bullets_stronger, no host hook).
- Robo Retreat star power: +25 % move speed below 40 % HP (35 % until 11 Nov 2026) [confirmed: official Nov 2026 notes + theclick]; sim: has it at +35 % (starfx.c, measured 1.340x in notes/issue47.md) = wrong value now.

## 3. Super: Trick Shot
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per bullet | 360 / 720 | Damage 360 | yes | [confirmed] seemeta 720, theclick 720, gamewith 360 = table |
| bullets | 12 | 1 per tick, ActiveTime 1250 / MsBetweenAttacks 100 (about 12) | yes | [confirmed] gamewith + game8 "12 x" |
| range | "very long" | CastingRange 40 = 13.33 tiles | ? | [unconfirmed: tried game8, gamewith, theclick (no number)] [v68 table: table only, skills TrickshotDudeUlti CastingRange = 40 (13.33 tiles)] |
| projectile speed | n/a | Speed 4891 | ? | [unconfirmed: tried game8, theclick] [v68 table: table only, projectiles_logic TrickshotDudeUltiProjectile Speed = 4891 (16.3 tiles/s)] |
| pierce | yes | PiercesCharacters true | yes | [confirmed] gamewith + game8 = table |
| bounce | yes, same rules as attack | IsBouncing, +500 per bounce, 6 bounces | yes (bounce); numbers ? | [confirmed] gamewith "bounce off walls" = table |

**How it works**
- A 12-bullet stream over about 1.25 s, fired while moving, each bullet piercing every enemy in its path [confirmed: gamewith + game8 + table]; sim: has it (libg weapon, table).
- Super bullets bounce off walls like the attack, gaining range [confirmed: gamewith + table]; sim: has it (not measured).
- Hypercharge (Trick Shot King): super bullets bounce further [confirmed: gamewith + theclick]; sim: unknown (not checked for this batch).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| bank shot | bullets bounce off walls and gain range, hitting around cover | aimed shot | enemy behind a wall / around a corner within about 9.67 tiles + bounce, in narrow lanes | has it (table IsBouncing; not measured) | own rule |
| piercing bouncing super | 12 piercing, bouncing bullets over 13.3 tiles | aimed shot (stream) | 2+ enemies in a line or a corridor; enemy low within 13 tiles | has it (table) | own rule (finisher with pierce) |
| Super Bouncy | +40 % bullet damage after the first bounce | passive | prefer bank shots when a wall is near the line | missing (issue47) | own rule |
| Robo Retreat | +speed below 40 % HP | passive | low HP: kite away | wrong (sim +35 %, live +25 % since 11 Nov 2026) | own rule (feeds dash_escape / avoid_brawl, not a separate action) |

Rule sketches:
- bank_shot: enemy not in line of sight, a wall within 4 tiles whose mirror path reaches the enemy within 9.67 + 1.67 tiles -> aim at the wall point ("bounce around cover").
- trickshot_lane: super ready and (2+ enemies within 1 tile of the aim line within 13 tiles, or the lane between walls holds an enemy) -> super along the lane ("piercing bounce stream").
- (Super Bouncy: prefer bank_shot when equal, only once the sim has it.)

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Robo Retreat speed | +35 % below 40 % HP | +25 % | official Nov 2026 notes, theclick | med | patch after 68.278.1 |
| Super Bouncy damage | absent | +120 lvl 1 / +240 lvl 11 per bounced bullet | theclick, card text | med | host gap (issue47) |
| Multiball gadget damage / Launcher cooldown | 980 / 19 s | 900 / 22 s | official Aug 2026 notes (1 Sep 2026) | low | patch after 68.278.1 |
| move speed | 720 | 750 (seemeta) | seemeta | low | unknown (site convention, no patch note) |

## 6. Planner note
super_role: finisher (long piercing stream that bounces into cover); also zone in corridors. No movement in the super.

## 7. Gaps
- Bounce numbers (+500 units per bounce, 6 bounces), projectile speeds, super range 13.33: no live number found; measure
  in the sim (range of a shot that bounces once vs a straight one).
- Hits to charge: official 15 shots vs guide 16 direct hits; measure shots to super in the sim.
- Ammo 3: not stated anywhere I could read.

## 8. Sources
1. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 (31 Mar 2026): 320 -> 300; super charge "12 to 15 shots".
2. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ (1 Sep 2026): Multiball 980 -> 900, Launcher 19 -> 22 s, Robo Retreat buffie.
3. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ (11 Nov 2026): Robo Retreat 35 -> 25 %.
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ (3 Aug 2026): NanoPower only (Brawl Arena).
5. https://www.theclick.gg/?p=76572 (4 Oct 2026, updated 7 Dec 2026): 6000 HP, 600 / 720, 9.67 tiles, 1.1 s, 16 hits, Super Bouncy +240.
6. https://seemeta.com/en/brawl-stars/brawlers/pearl (multi-brawler table, Dec 2026): Rico 3000 / 6000 HP, 600, 720, 9.67, 1.1 s, speed 750.
7. https://gamewith.net/brawl-stars/48123 (8 Jun 2025): 5 x 320, 12 x 360, bounce / pierce text, hypercharge.
8. https://game8.co/games/Brawl-Stars/archives/317098 (stored copy, old): 5 x / 12 x, bounce, pierce.
9. Repo: notes/issue47.md (Robo Retreat measured 1.340x; Super Bouncy not implemented), engine/native/loader/starfx.c, notes/desc_audit.md.
10. Failed: https://brawlstars.fandom.com/wiki/Rico (client_error twice), https://zh.moegirl.org.cn/... (metadata only).

SUMMARY | Rico | TrickshotDude | values confirmed=8 unconfirmed=9 | behaviours confirmed=7 single-source=1 no-source=0 | custom rules=4 (sim has=2 wrong=1 missing=1 unknown=0) | mismatches high=0 med=2 low=2 | top: Robo Retreat +35 % speed in sim, live +25 % since Nov 2026
