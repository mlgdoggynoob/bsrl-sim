# Mandy (codename Beamer), batch 23

Table display name is "Mandy" = live name (texts.csv TID_BEAMER "MANDY"). Build note: the table holds the official June
2026 notes (dated 3 Aug 2026: attack 1300 -> 1400, Hard Candy 40 -> 50 %) but none of the 11 Nov 2026 kit rework (gadgets,
star powers, In My Sights moved into the base kit). Web note: the shared web-search budget ran out after one search, so no
fandom / guide page could be opened; live numbers come from official notes, seemeta and the game's own texts and tables.

## 1. Identity
- Live name Mandy, codename Beamer, class Marksman [confirmed: texts.csv TID_BEAMER_SHORT_DESC + table ClassArchetype], rarity Epic [unconfirmed: tried official notes, seemeta; table cards.csv Beamer_unlock Rarity=epic].
- HP: sim 3000 lvl 1 / 6000 lvl 11 [unconfirmed: tried official notes, seemeta (no HP listed)]. [v68 table: table only, characters Beamer Hitpoints = 3000 (6000 lvl 11)]
- Move speed: sim 720 [unconfirmed: tried official notes, seemeta]. [v68 table: table only, characters Beamer Speed = 720 (2.4 tiles/s)]
- Playstyle: long-range marksman who stands still to gain Focus (longer range), and whose super is a map-crossing
  piercing beam that goes through walls.

## 2. Main attack: Candy Dispenser
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1400 / 2800 | Damage 1400 | yes | [confirmed] official June 2026 notes (1300 -> 1400) + seemeta = table |
| range (unfocused) | n/a | CastingRange 27 = 9 tiles | ? | [unconfirmed: tried official notes, seemeta] [v68 table: table only, skills BeamerWeapon CastingRange = 27 (9 tiles)] |
| range bonus while Focused | "increasing her attack range" | characters UniqueProperty 12, Value1 450, Value2 9 (meaning not decoded) | ? | [unconfirmed: tried official notes, seemeta; game text gives no number] [v68 table: table only, characters Beamer UniqueProperty / UniquePropertyValue1 / UniquePropertyValue2 = 12; 450; 9] |
| reload | n/a | RechargeTime 1500 | ? | [unconfirmed: tried official notes, seemeta] [v68 table: table only, skills BeamerWeapon RechargeTime = 1500] |
| ammo | n/a | MaxCharge 3 | ? | [unconfirmed: tried official notes, seemeta] [v68 table: table only, skills BeamerWeapon MaxCharge = 3] |
| projectiles per shot | 1 candy | NumBulletsInOneAttack 1 | yes | [confirmed] game text "shoots candy" + table |
| projectile speed | faster while Focused (In My Sights, base kit since 11 Nov 2026) | Speed 3800; In My Sights card charged_bullet_speed 600 (off in sim) | no (post-build) | [confirmed] official Nov 2026 notes + card text |
| width / radius | n/a | Radius 100 | ? | [unconfirmed: tried official notes] [v68 table: table only, projectiles_logic BeamerProjectile Radius = 100] |
| super charge | rate 75 -> 60 (13 May 2026) | UltiChargeMul 83 (unit differs) | ? | [community] seemeta only [v68 table: not in tables; seemeta charge 'rate' is a site metric in other units, no such table field; UltiChargeMul 83, UltiChargeUltiMul 80 match notes] |

**How it works**
- One straight candy shot, stops on the first enemy, blocked by walls [confirmed: game text + table (no pierce / PassesEnvironment flags)]; sim: same (libg weapon).
- Focus: standing still builds Focus, which increases her attack range; moving breaks it [confirmed: game text TID_BEAMER_WEAPON_DESC + table UniqueProperty 12]; sim: bar_fix.c sets up the special bar for UniqueProperty 12, whether range actually grows in the sim is not measured = unknown.
- Since 11 Nov 2026 the base kit also gives faster candies while Focused (old In My Sights) [confirmed: official Nov 2026 notes]; sim: missing (card "off", issue47 charged_bullet_speed has no host hook).
- Hard Candy star power: 50 % shield while Focused [confirmed: official June 2026 (40 -> 50) + table Beamer_unique_2 Value 50]; sim: missing (issue47 shield_while_charged_up not implemented).
- Caramelize gadget (build version): next candy slows enemies for 2.5 s, flat 350 speed [confirmed: card text + table BeamerProjectileSlow 50 ticks, SpeedReduceAbsolute 350]; sim: has it (gadget.c, "Mandy Slow" works live). Live since 11 Nov 2026: aimable, uses ammo, 2 s, 10-25 % by distance [confirmed: official Nov 2026].
- Cookie Crumbs gadget (build version): next candy pierces enemies and walls [confirmed: card text + table SubType 16]; sim: masked ("armed, never consumed, no pierce", notes/history/issue46.md, gadget.c).

## 3. Super: Sugar Ray
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | n/a ("massive damage") | Damage 2500 (5000 lvl 11) | ? | [unconfirmed: tried official notes, seemeta] [v68 table: table only, skills BeamerUlti Damage = 2500 (5000 lvl 11)] |
| range | "a long ray" | CastingRange 120 = 40 tiles, AlwaysCastAtMaxRange, IgnoreLevelBorder | ? | [unconfirmed: tried official notes; game text has no number] [v68 table: table only, skills BeamerUlti CastingRange = 120 (40 tiles)] |
| windup | winds up (Gobstopper buffie: 50 % faster while Focused, Nov 2026) | CastingTime 750 ms | ? | [unconfirmed: tried official notes (no base number)] [v68 table: table only, skills BeamerUlti CastingTime = 750] |
| width / radius | n/a | Radius 250 | ? | [unconfirmed: tried official notes] [v68 table: table only, projectiles_logic BeamerUltiProjectile Radius = 250] |
| projectile speed | n/a | Speed 5000 | ? | [unconfirmed: tried official notes] [v68 table: table only, projectiles_logic BeamerUltiProjectile Speed = 5000] |
| pierce enemies / walls | yes / passes | PiercesCharacters, PassesEnvironment | yes | [confirmed] game text + table |
| hypercharge | Super fired in 3 directions | BeamerOverchargedUlti: 3 bullets, Spread 170 | yes | [confirmed] official Nov 2026 + texts.csv + table |

**How it works**
- After a 0.75 s windup a wide beam flies to maximum range (40 tiles, off the map edge), hitting every enemy on the line [confirmed: game text "passing through enemies and environment" + table]; sim: same (libg skill rows).
- Passes walls without breaking them [confirmed: game text + table PassesEnvironment, no DestroysEnvironment]; sim: same.
- Hypercharge Sugar For All: three beams in a fan [confirmed: official + texts.csv + table]; sim: has it (hyper.c swaps in the OverchargedUltimateSkill; "Beamer (retry)" works in a hyper audit, .task-notes).
- Gobstopper star power (since 11 Nov 2026): super 20 % bigger [confirmed: official Nov 2026]; sim: missing (not in the build's cards).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| Focus | standing still extends range (and since Nov 2026 candy speed) | passive (stand still) | enemy beyond 9 tiles but within focused range; no enemy within ~5 tiles; behind cover | unknown (bar set up by bar_fix.c, range effect not measured) | own rule (close to snipe_band) |
| Sugar Ray | 40-tile piercing beam through walls | aimed shot (windup 0.75 s) | 2+ enemies on a line, or a low-HP enemy behind a wall, anywhere on the map | has it (table) | own rule (finisher through walls) |
| Hard Candy | 50 % shield while Focused | passive | standing Focused under fire | missing (issue47) | own rule (feeds Focus) |
| Caramelize slow | slows the target 2.5 s | aimed shot (gadget) | enemy chasing within 5 tiles | has it (build version) | own rule |

Rule sketches:
- focus_hold: enemy 9-12 tiles away, no enemy within 5 tiles, not in gas -> stop moving and shoot ("focus for range").
- sugar_ray_line: super ready and (2+ enemies within 1 tile of a line from Mandy, or an enemy below 5000 HP visible or behind walls on a known line) -> super along that line ("beam through walls").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Focus candy speed (old In My Sights) | off (card not applied) | base kit since 11 Nov 2026 | official Nov 2026 | med | patch after 68.278.1 (and issue47 host gap) |
| gadgets Caramelize / Cookie Crumbs | next-shot versions; Cookie Crumbs masked | aimable, use ammo, % slow, refund | official Nov 2026 | med | patch after 68.278.1 / host gap |
| Hard Candy shield | absent | 50 % while Focused | official June 2026 + table | low | host gap (issue47) |
| Focus range growth | not measured | yes | game text | unknown | needs measurement |

## 6. Planner note
super_role: finisher (long piercing beam, through walls); zone as a second role (threatens a whole lane).

## 7. Gaps
- Focus: time to Focus (Value1 450, ms?) and range bonus (Value2 9, units?) not decoded; measure range of a shot after
  standing still vs moving in the sim.
- Attack range, reload, super damage and windup: no live number read (fandom not reachable: search budget out).
- Rarity and HP from the table only.

## 8. Sources
1. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ (3 Aug 2026, stored copy): attack 1300 -> 1400, Hard Candy 40 -> 50 %.
2. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ (11 Nov 2026, stored copy): kit rework, In My Sights into base kit, gadgets, Gobstopper, hypercharge text.
3. https://seemeta.com/en/brawl-stars/balance-changes (Dec 2026): 1300 -> 1400, Hard Candy, super charge 75 -> 60 (13 May 2026; its other "Fire Punch" lines look misattributed).
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 (1 Sep 2026): skins only.
5. Game data (bsrl-game assets): texts.csv (TID_BEAMER_*), skills.csv, projectiles_logic.csv, characters.csv, cards.csv, accessories.csv, status_effects_logic.csv.
6. Repo: notes/history/issue46.md, notes/issue47.md, engine/native/loader/gadget.c, bar_fix.c, hyper.c; .task-notes hyper wave notes.
7. Failed / not tried: brawlstars.fandom.com (no search left to return its URL); release notes Oct 2025 / Jun 2025 (page body "Loading...").

SUMMARY | Mandy | Beamer | values confirmed=5 unconfirmed=11 | behaviours confirmed=10 single-source=0 no-source=0 | custom rules=4 (sim has=2 wrong=0 missing=1 unknown=1) | mismatches high=0 med=2 low=1 | top: Nov 2026 Focus-speed base kit and gadget rework absent from sim
