# Hank (codename FishTank, table name Fishtank), batch 9

## 1. Identity
- Live name Hank (the table's display name Fishtank is the codename; the card texts say "Hank": desc_audit.md
  TID_ACCESSORY_FISHTANK_GADGET_2_DESC), codename FishTank, class tank, rarity Epic [confirmed: S1 + S3 + game text].
- HP: sim Hitpoints 5200 lvl 1. Live: 5200 in the build era, 5500 from 1 Sep 2026, 6000 / 12000 from 11 Nov 2026
  [confirmed: S5 + S6 official + S3]. Sim is the pre-September value (fandom's 5600 from 2024 is stale).
- Move speed: sim 720 (normal, 2.4 tiles/s); seemeta lists 750 (its own scale, about +4 % on every brawler); fandom gives
  no number [unconfirmed: tried S1, S3, S4]. [v68 table: table only, characters FishTank Speed = 720 (2.4 tiles/s)]
- Playstyle: close-range tank who holds the attack to inflate a water balloon in front of him (bigger and stronger over
  3 s) and pops it on release; the super fires 6 torpedoes in all directions and heals him.

## 2. Main attack: Balloon Blast
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage, full charge | 2100 / 4200 | FishTankBlast Damage 2100 | yes | [confirmed: S2 + S4 + sim] |
| damage, tap (min) | 525 / 1050 (25 % of full) | not on card | ? | [confirmed: S1 + S3 + S4] |
| charge time to full | about 3 s | not on card (AttackPattern 15) | ? | [confirmed: S1 + S4] |
| auto burst | after 6 s held | not on card | ? | [confirmed: S1 + S4] |
| range (balloon centre) | 3.33 tiles | CastingRange 10 = 3.33 tiles | yes | [confirmed: S3 + sim] |
| reload | 0.25 s | RechargeTime 250 | yes | [confirmed: S3 + sim] |
| ammo | 1 (one balloon at a time) | MaxCharge 1, NoExternalAmmoReload | ? | [unconfirmed: tried S1, S3, S4] [v68 table: table only, skills FishTankWeapon MaxCharge = 1] |
| blast radius (full) | not stated | Radius 800 = 2.67 tiles | ? | [unconfirmed: tried S1, S2, S4] [v68 table: table only, area_effects_logic FishTankBlast Radius = 800 (2.67 tiles)] |
| hits to charge super | 4 full blasts (05/09/23); charge scales with damage | UltiChargeMul 50 | ? | [wiki-only: S1] [v68 table: not in tables; blast count is a charge-formula result, not a field; UltiChargeMul 50 matches notes] |

**How it works**
- Holding the attack grows a balloon in front of him for up to 3 s (damage and size grow); release, or 6 s of holding,
  pops it as an area blast [confirmed: S1 + S4]. Sim: AttackPattern 15 in shipped code; how the bot's one-step fire
  action holds or releases it is not documented anywhere in the repo [unconfirmed: sim unknown, needs a probe].
- He can move while charging; the balloon shows even in bushes / invisible areas, and his auto-regen stops while charging
  (27/06/23) [single-source (wiki-only): S1; moving also S4].
- Knockback, pull or stun cancels the charge (wiki 2024); since 11 Nov 2026 a balloon burst by silence or crowd control
  no longer always deals base damage (bug fix) [confirmed: S1 + S6 official]. Sim: unknown.
- The blast reaches through walls (area, not a projectile) [single-source (community): S4]. Sim: area effect, walls: unknown.
- Water Balloons gadget: the next blast slows for 3 s [confirmed: game text + S2]. Sim: masked; armed and consumed but no
  slow is ever added (gadget.c 23000579, history/issue46.md).

## 3. Super: Fish Torpedoes
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| torpedoes | 6, at 60 degree steps | FishTankUltiArea CustomValue 6 (BulletExplosion) | yes | [confirmed: S1 + S2 + sim] |
| damage per torpedo | 1320 / 2640 | Damage 1320 | yes | [confirmed: S2 + S3 + S4 + sim] |
| self heal | 50 % of missing hp | HealSelfOnActivationType 2, Power 50 | yes | [confirmed: S1 + S4 + sim] |
| area / torpedo reach | "far targets can't take all 6" | area Radius 1000 (3.33 tiles), BulletExplosionBulletDistance 60 | ? | [unconfirmed: tried S1, S4] [v68 table: table only, area_effects_logic FishTankUltiArea Radius = 1000 (3.33 tiles)] |
| aim | not aimed (fixed pattern) | no Targeted, no CastingRange | yes | [confirmed: S1 + sim] |

**How it works**
- Instant: heals 50 % of missing hp and fires 6 torpedoes outward in a fixed star; close enemies can take several
  [confirmed: S1 + S4 + sim card]. Sim: spawnfix.c spreads the area's children over 360 degrees from world angle 0
  (super_audit.py note), so the pattern does not turn with Hank [unconfirmed: whether live turns it with facing].
- He can move while using it (CanMoveAtSameTime) [single-source: sim data only].
- Hypercharge (Homing Fish-iles): the torpedoes home in on targets [single-source (community): S4; sim notes]. Sim: hyper.c on_travel
  steers the homing (TravelType 4) projectiles; the turn rate is a guess and they miss at 450-600 u
  (notes/history/hyper_supers.md).
- Barricade gadget: 40 % less damage for 3 s [confirmed: game text + S2]. Sim: works (shield kind).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| charged balloon | 525 -> 2100 over 3 s, pops on release | stacking (charge-up) | start charging before the enemy is in range; release when the enemy is <= 3.3 tiles from the balloon; tap only to finish a low enemy | unknown (no doc of hold / release for the bot) | own rule (like charge_cover only in that he charges while walking) |
| torpedo star + heal | 6 x 1320 around him, heals 50 % missing hp | area (self) | hp < 50 % and 1+ enemy within 2-3 tiles (most torpedoes land, biggest heal) | has it | own rule (close to heal_panic, but heal grows with missing hp) |
| blast through walls | balloon damage ignores cover | area | enemy hiding behind a 1-tile wall | unknown | own rule |
| homing torpedoes (hyper) | torpedoes seek enemies | area (self) + homing | enemies 3-6 tiles away | has it wrong (turn rate guessed, close misses) | own rule |
| It's Gonna Blow / Take Cover (star powers) | +10 % speed above 80 % charge / 20 % less damage near walls | passive | charge while walking; fight next to walls | missing (issue47.md FishTank_unique, _2) | own rule |

Rule sketches
- balloon_charge: enemy 3-6 tiles and closing, balloon not charging -> start holding; enemy <= 3.3 tiles from balloon
  or charge >= 3 s -> release ("full balloon 2100").
- torpedo_heal: super ready and (hp < 50 % or 2+ enemies <= 3 tiles) -> fire super ("6 torpedoes + heal 50 % missing").
- wall_blast: enemy behind a wall within 3.3 tiles -> charge and pop on it ("blast passes walls").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| HP | 5200 | 5500 (1 Sep 2026), 6000 (11 Nov 2026) | S5, S6 | med | patch after 68.278.1 |
| hypercharge homing | guessed turn rate, misses at 450-600 u | homes in | history/hyper_supers.md, S4 | med | superfix guess |
| Water Balloons slow | no slow applied | 3 s slow | history/issue46.md, gadget.c | low | host bug |
| silence / CC burst damage | unknown | fixed 11 Nov 2026 | S6 | low | patch after 68.278.1 |
| star powers | not applied | applied when equipped | issue47.md | low | host: no hook |

## 6. Planner note
- super_role: heal_self (primary: 50 % of missing hp), zone / finisher (6 torpedoes around him at close range). Why: the
  heal is biggest when he is low, and the torpedoes reward using it in the middle of enemies.

## 7. Gaps
- Biggest open item: how the sim's fire action drives the hold-to-charge attack (always tap = 525? always full = 2100?):
  measure the damage of one fire action, and with fire held for 60 ticks.
- Torpedo reach and speed (FishTankUltiProjectile row not on the card); balloon radius at min charge.
- Whether live turns the torpedo star with his facing (sim fixes it at world angle 0).
- Move speed: no live number found.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Hank - fandom (stored copy, history to 25/06/24): charge rules, 525 min, 6
   torpedoes, 50 % heal.
2. https://gamewith.net/brawl-stars/48096 - gamewith (8 Jun 2025): 2100 attack, 6 x 1320, gadgets.
3. https://seemeta.com/ko/brawl-stars/brawlers/hank - seemeta (2026-12-07): 6000 / 12000 HP, 525 / 1045, 1320 / 2640,
   3.33 tiles, 0.25 s.
4. https://www.theclick.gg/?p=78252 - The Click guide (4 Oct 2026, updated 5 Dec 2026): 3 s charge, 6 s burst,
   525-2100 / 1050-4200, 2640 per torpedo, heal example, homing hypercharge, blast through walls.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official, 1 Sep 2026: HP
   5200 -> 5500.
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026: HP
   5500 -> 6000, silence / CC burst fix.
7. /home/user/bsrl-sim: sim card, notes/history/hyper_supers.md, history/issue46.md, issue47.md, desc_audit.md, gadget.c, super_audit.py.
8. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-october-2025 - official, 24 Nov 2025: Upside
   Showdown modifier lines only.

SUMMARY | Hank | FishTank | values confirmed=12 unconfirmed=5 | behaviours confirmed=5 single-source=4 no-source=0 | custom rules=5 (sim has=1 wrong=1 missing=1 unknown=2) | mismatches high=0 med=2 low=3 | top: HP 5200 vs live 6000 (patches 1 Sep and 11 Nov 2026)
