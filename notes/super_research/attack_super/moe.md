# Moe (codename Digger) - attack and super research (batch 6)

## 1. Identity
- Live name **Moe**, codename `Digger`, class damage_dealer, rarity Mythic [wiki-only: fandom (stored copy)].
- HP: sim 3600 (lvl 11: 7200); live 3400 per gamewith (Jun 2025), 6400 lvl 11 per a pre-release article (Aug 2024).
  No Moe HP change in the official notes Jun 2025 - Nov 2026 [unconfirmed: tried gamewith, sportskeeda, supercell notes].
- Move speed: sim 770 u/s (2.57 tiles/s, above the usual 720); live "fast" [wiki-only: fandom + gamewith call it fast, no number]. [v68 table: table only, characters Digger Speed = 770 (2.57 tiles/s)]
- Playstyle: mid-range thrower whose stone splits into shrapnel; the super is an untouchable tunnel dive that surfaces with
  an area hit and turns him into the Driller, a fast short-range drill form.

## 2. Main attack: Shovel Slinger
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per stone / rock | 500 / 1000 (540 -> 500, Nov 2024) | 500 | yes | [confirmed] official Nov 2024 notes (via esports.net) + gamewith [2][3] |
| range | "long" (no number) | 5.0 tiles (CastingRange 15) + shrapnel travel | ? | [unconfirmed: tried fandom, gamewith] [v68 table: table only, skills DiggerWeapon CastingRange = 15 (5 tiles)] |
| reload | "slow" | 1500 ms per bar | ? | [unconfirmed: tried gamewith, fandom] [v68 table: table only, skills DiggerWeapon RechargeTime = 1500] |
| ammo | not given | 3 | ? | [unconfirmed: tried fandom, gamewith] [v68 table: table only, skills DiggerWeapon MaxCharge = 3] |
| projectiles per shot | 1 stone, splits into 4 rocks | 1 (ChainBullet DiggerProjectileBounce, ChainBullets 1) | yes (shape) | [confirmed] fandom + sportskeeda [1][4] |
| shrapnel travel | 2.67 tiles, extra split 1.67 tiles | ChainTravelDistance 8 (unit unclear) | ? | [wiki-only: fandom] [v68 table: confirmed, projectiles_logic DiggerProjectile ChainTravelDistance = 8 (2.67 tiles)] |
| projectile speed | 3600 -> 2800 (Nov 2024) | 2800 | yes | [confirmed] official Nov 2024 notes [3] |
| radius | not given | 150 | ? | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic DiggerProjectile Radius = 150] |
| hits to charge super | 10 (7 -> 10, Oct 2024) | UltiChargeMul 80 | ? | [wiki-only: fandom history] [v68 table: not in tables; hits-to-super is a formula result; UltiChargeMul 80 (UltiChargeUltiMul 100) matches notes] |

**How it works**
- Straight throw; on hitting a target, a wall or max range the stone splits into 4 rocks in a cross that fly on
  ~2.67 tiles, each dealing the stone's damage [confirmed: fandom + sportskeeda]. Sim: the chain bullet is the client's own
  code (ChainBullet row); spawnfix rotates DiggerShrapnelArea by its BulletAngleOffset 45 (NB_SPAWNFIX_ANGLE), so the
  sim's pattern may be an X, not a + [unconfirmed: needs a sim measurement].
- Point blank more rocks hit the same target, so damage is highest up close [single-source (wiki-only): fandom]. Sim: follows from the
  chain if the split triggers on the hit; unknown.
- Shooting a wall behind an enemy splits the stone there and the shrapnel comes back over the area [single-source (wiki-only): fandom
  says it splits on walls]. Sim: unknown.
- Can move while attacking (CanMoveAtSameTime) [single-source: table only].
- Star power Skipping Stones adds one more split, same total range [confirmed: fandom + gamewith + desc_audit card text].
  Sim: Digger_unique `extra_bounce` has no host hook (notes/issue47.md) -> missing.

## 3. Super: Moe's Machine (dive) -> Driller form
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| surfacing damage | 600 / 1200 per gamewith 2025 (fandom history: 1000 -> 800, Aug 2024, level unclear) | 600 (skill Damage; area's own 100 inside it) | yes | [confirmed] gamewith + table [2] |
| surfacing radius | 2.67 tiles | 800 u = 2.67 tiles (DiggerDrillSurface) | yes | [confirmed] fandom + table [1] |
| knockback | yes | PushbackStrength 100 | yes (amount ?) | [confirmed] fandom + desc_audit gadget text; amount [unconfirmed] [v68 table: table only, area_effects_logic DiggerDrillSurface PushbackStrength = 100] |
| path damage (hit on the way) | yes (1640 lvl 11 pre-release) | none ("no contact hits on the path", env.c) | **no** | [confirmed] fandom + sportskeeda [1][4] |
| dive range | max range always unless blocked | 7.33 tiles (CastingRange 22) | ? | [unconfirmed: tried fandom, gamewith] [v68 table: table only, skills DiggerUlti CastingRange = 22 (7.33 tiles)] |
| dive speed | "very high speed" | ChargeSpeed 2500 u/s | ? | [unconfirmed: tried fandom, sportskeeda] [v68 table: table only, skills DiggerUlti ChargeSpeed = 2500 (8.33 tiles/s)] |
| Driller HP | not given | 3500 / 7000 (DiggerDrill) | ? | [unconfirmed: tried fandom, gamewith] [v68 table: table only, characters DiggerDrill Hitpoints = 3500 (7000 lvl 11)] |
| Driller move speed | "very fast", faster while attacking | 900 u/s | ? | [wiki-only: fandom, no number] [v68 table: table only, characters DiggerDrill Speed = 900 (3 tiles/s)] |
| Driller duration | ammo drains while drilling (4 s full burst); hypercharge "lasts longer" | 100 ticks = 5 s (UniquePropertyValue1), hyper x3 = 15 s (guess) | ? | [unconfirmed: tried fandom, official Jun 2025 notes] [v68 table: not in tables; 4 s = MaxCharge 40 x 100 ms (formula); 5 s reading and hyper x3 (Digger_overcharge Value2 300) are host guesses] |
| Driller attack | 2800 dps (Aug 2024 wiki), pierces, 0.1 s ticks | DiggerDrillWeapon (not on card), range 5 tiles (hyper.c) | ? | [wiki-only: fandom (stored copy)] [v68 table: confirmed, skills DiggerDrillWeapon Damage / MsBetweenAttacks = 280; 100; notes' sim value was wrong; 280 per 100 ms = 2800 dps lvl 1; pierces matches. Notes' '5 tiles' wrong: CastingRange 5 = 1.67 tiles] |

**How it works**
- Dives underground toward the aim; immune to damage except status / damage over time while under [confirmed: fandom +
  sim env.c untouchable through libg 0xb5033c]. Sim: has it (DoT exception unknown).
- Goes straight through obstacles [single-source (wiki-only): fandom]. Sim: the dive follows the pathfinder (notes/history/broken_supers.md
  guess), so it routes round walls -> has it wrong.
- Damages enemies along the path [confirmed: fandom + sportskeeda]. Sim: missing (env.c skips type 22 contact hits).
- Surfaces with an area hit and knockback, hitting enemies behind walls too [single-source (wiki-only) for the walls part: fandom]. Sim:
  has the area (DiggerDrillSurface r800, push 100, 600 damage); walls unknown.
- Destination in a lake extends to the nearest ground [single-source (wiki-only): fandom]. Sim: unknown.
- Becomes the Driller: fast, a short piercing drill that drains ammo while held, ammo refills when not drilling
  [single-source (wiki-only): fandom]. Sim: change to DiggerDrill done by dig_change (superfix); the drill weapon is client code, unmeasured.
- Driller super "Bail Out" turns him back early; ammo fraction is kept [single-source (wiki-only): fandom]. Sim: DiggerDrill has
  UltiChargeInitial 100 and an UltimateSkill; whether the bail-out works is unknown; the timer change-back is shipped code.
- Power cubes and their HP follow the character change [confirmed: notes/history/broken_supers.md env_char_changed]. Sim: has it.
- Gadget Rat Race: Driller dashes 3.33 tiles, breaks walls, knocks back [confirmed: fandom + gamewith + desc_audit].
  Sim: the dash moves; walls / push not modelled (notes/history/issue46_b34.md).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| stone split | stone breaks into 4 rocks on hit / wall / max range | aimed shot | enemy within ~2 tiles of a wall, or enemy at 3-5 tiles (rocks fan behind) | unknown (client chain; 45-degree rotation may change the cross) | own rule |
| untouchable dive | invulnerable while tunnelling | dash | own hp < 40 % and enemy within 4 tiles (escape) or enemy hp < 1200 within 7 tiles (engage) | has it | same as super_escape / super_engage (with invulnerability) |
| path + surface hit | damage on the route and r 2.67 at the end, knockback | dash + area | two or more enemies within 2.67 tiles of one spot, or enemy behind a wall | has it wrong (no path hit, pathfinder route) | own rule |
| Driller form | fast short-range piercing drill for a few seconds | passive (form) | after surfacing, enemies within 2-3 tiles | unknown (form change works, drill unmeasured) | own rule |
| bail out | super in Driller form returns to normal form | utility | Driller ammo empty or own hp < 30 % in Driller | unknown | own rule |

Rule sketches:
- stone split: enemy 3-5 tiles away and wall within 2 tiles behind them -> throw at the wall/enemy ("moe_wall_shrapnel").
- path + surface hit: >= 2 enemies within 2.67 tiles of a point <= 7.3 tiles away -> super at that point ("moe_dive_aoe").
- Driller form: in Driller form and enemy within 3 tiles -> close in and hold the drill ("driller_brawl").
- bail out: in Driller form, ammo < 20 % or hp < 30 % -> super (bail out) and back off ("driller_bail").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| dive path damage | none | enemies on the path are hit | fandom, sportskeeda | med | superfix guess (env.c skips contact hits for type 22) |
| dive route | follows the pathfinder round walls | straight, bypasses obstacles | fandom | med | superfix guess |
| HP | 3600 | 3400 (gamewith Jun 2025) | gamewith | low | unknown (maybe a buff not found in notes, or a stale guide) |
| Skipping Stones star power | no effect | one more bounce | fandom, gamewith, card text | low | host gap (no hook for extra_bounce) |
| hypercharged Driller time | 300 ticks (x3, guessed unit) | "lasts for longer" (no number) | official Jun 2025 notes | low | superfix guess |

## 6. Planner note
super_role: engage_dash (primary: invulnerable dive onto a group, area hit, then Driller DPS) + escape_dash (the same
dive away while untouchable). Not a finisher: 600 lvl 1 is low.

## 7. Gaps
- Live HP, range, reload, ammo, dive range / speed, Driller HP, Driller duration: no source with numbers.
- Needs sim measurement: shrapnel pattern (+ or X), whether the Driller's drill weapon fires, whether Bail Out turns him
  back, surfacing hit behind walls, the dive's arrival point vs aim.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Moe - fandom (stored copy): attack/super text, radius 2.67, path damage, Driller, history to Oct 2024.
2. https://gamewith.net/brawl-stars/48054 - gamewith, updated 8 Jun 2025: HP 3400, attack 500, super 600.
3. https://www.esports.net/news/mobile-games/brawl-stars-november-2024-balance-changes/ - Nov 14 2024 notes: speed 3600 -> 2800, damage 540 -> 500.
4. https://www.sportskeeda.com/esports/moe-brawl-stars-main-attack-super - pre-release (Aug 2024): path hit 1640, surface 3280, HP 6400 lvl 11.
5. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-june-2025/ - hypercharge "longer range and lasts longer".
6. Supercell notes Oct/Nov 2025 (only: hypercharged super uses ammo at once, Nov 12 2025, before the build), Feb/Mar 2026, Apr/May 2026, Jun/Aug 2026, Aug/Sep 2026, Nov 2026: no other Moe balance change.
7. Repo: notes/history/broken_supers.md, engine/native/loader/env.c dig_change, hyper.c CT_DIGGER, notes/desc_audit.md, notes/issue47.md.
8. Failed: noff.gg Moe page (client error).

SUMMARY | Moe | Digger | values confirmed=7 unconfirmed=12 | behaviours confirmed=6 single-source=8 no-source=0 | custom rules=5 (sim has=1 wrong=1 missing=0 unknown=3) | mismatches high=0 med=2 low=3 | top: super dive has no path damage and routes round walls
