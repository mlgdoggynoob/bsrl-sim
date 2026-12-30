# Nani (codename Controller), batch 23

Table display name "Nani" = live name (texts.csv TID_CONTROLLER "NANI"); her super drone is Peep. No 2025-2026 official
balance change to Nani's numbers was found (only a June 2026 aim-indicator bug fix), so the table is taken as current.
Web note: the shared web-search budget ran out after one search, so no fandom / guide page could be opened; live numbers
come from official notes, seemeta and the game's own texts and tables.

## 1. Identity
- Live name Nani, codename Controller, class Marksman [confirmed: texts.csv TID_CONTROLLER_SHORT_DESC + table ClassArchetype], rarity Epic [unconfirmed: tried official notes, seemeta; table cards.csv Controller_unlock Rarity=epic].
- HP: sim 2500 lvl 1 / 5000 lvl 11 [unconfirmed: tried official notes, seemeta (no stats)]. [v68 table: table only, characters Controller Hitpoints = 2500 (5000 lvl 11)]
- Move speed: sim 720 [unconfirmed: tried official notes, seemeta]. [v68 table: table only, characters Controller Speed = 720 (2.4 tiles/s)]
- Playstyle: fragile long-range marksman whose three orbs converge on the aim point (full damage only at the right
  distance); her super is a remote-steered drone (Peep) that explodes for big damage, during which she stands exposed.

## 2. Main attack: Trigger-nometry
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per orb | n/a | Damage 800 (1600 lvl 11) | ? | [unconfirmed: tried official notes, seemeta] [v68 table: table only, skills ControllerWeapon Damage = 800 (1600 lvl 11)] |
| orbs per shot | 3 | NumBulletsInOneAttack 3 | yes | [confirmed] game text "3 light orbs" + table |
| range | n/a | CastingRange 26 = 8.67 tiles | ? | [unconfirmed: tried official notes, seemeta] [v68 table: table only, skills ControllerWeapon CastingRange = 26 (8.67 tiles)] |
| reload | n/a | RechargeTime 1800 | ? | [unconfirmed: tried official notes, seemeta] [v68 table: table only, skills ControllerWeapon RechargeTime = 1800] |
| ammo | n/a | MaxCharge 3 | ? | [unconfirmed: tried official notes, seemeta] [v68 table: table only, skills ControllerWeapon MaxCharge = 3] |
| spread | orbs fan out then converge | Spread 50, TravelType 6 | yes (shape) | [confirmed] game text "move at different angles and converge" + table TravelType 6 |
| projectile speed | n/a | Speed 4000 | ? | [unconfirmed: tried official notes] [v68 table: table only, projectiles_logic ControllerProjectile Speed = 4000 (13.3 tiles/s)] |
| width / radius | n/a | Radius 40 (thin) | ? | [unconfirmed: tried official notes] [v68 table: table only, projectiles_logic ControllerProjectile Radius = 40] |

**How it works**
- Three orbs leave at different angles and converge on the aimed point, so all three hit only an enemy near the aim
  point; closer or farther, the side orbs miss [confirmed: game text + table TravelType 6 / Spread 50]; sim: TravelType 6
  is libg's own travel code (hyper.c only steers types 4 and 8); her attack deals damage in the audits (hyper-notes.md
  lists no Nani attack gap); the convergence point is not measured = unknown.
- Each orb stops on the first enemy and is blocked by walls [single-source: tried official notes; table has no pierce / PassesEnvironment flags]; sim: same table rows.
- No status effect, no falloff [single-source: tried official notes; table has none]; sim: same.

## 3. Super: Manual Override (Peep)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| explosion damage | n/a | Damage 1800 (3600 lvl 11; measured 3600 in the sim) | ? | [unconfirmed: tried official notes, seemeta] [v68 table: table only, skills ControllerUlti Damage = 1800 (3600 lvl 11)] |
| explosion radius | n/a | ControllerUltiExplosion Radius 500, 700 ms | ? | [unconfirmed: tried official notes] [v68 table: table only, area_effects_logic ControllerUltiExplosion Radius / TimeMs = 500 (1.67 tiles), 700 ms] |
| knockback | n/a | PushbackStrength 150 (sim measured push 900 u) | ? | [unconfirmed: tried official notes] [v68 table: table only, area_effects_logic ControllerUltiExplosion PushbackStrength = 150] |
| breaks walls | n/a | DestroysEnvironment true | ? | [unconfirmed: tried official notes; table only] [v68 table: table only, area_effects_logic ControllerUltiExplosion DestroysEnvironment = true] |
| Peep speed | n/a | Speed 2500 | ? | [unconfirmed: tried official notes] [v68 table: table only, projectiles_logic ControllerUltiProjectile Speed = 2500 (8.33 tiles/s)] |
| Peep flight time | until contact | SteerLifeTime 200 ticks = 10 s, SteerStrength 7 | ? | [unconfirmed: tried official notes] [v68 table: table only, projectiles_logic ControllerUltiProjectile SteerLifeTime / SteerStrength = 200 (10 s), 7] |
| aim range | steered freely | CastingRange 10 = 3.33 tiles (launch aim only) | n/a | [unconfirmed: tried official notes] [v68 table: table only, skills ControllerUlti CastingRange = 10 (3.33 tiles)] |
| hypercharge Big Peep | Peep grows during travel | overcharge_projectile_scale Value 100 / Value2 200 | yes (text) | [confirmed] texts.csv + cards.csv |

**How it works**
- Nani launches Peep and steers him remotely; he explodes on contact with an enemy [confirmed: game text TID_CONTROLLER_ULTI_DESC + table TravelType 5 steer rows]; sim: Peep is not player-steerable: hyper.c on_travel turns a steering projectile only towards an enemy within HomeDistance x 100 units, and Peep's HomeDistance is 0, so he flies straight along the aim (from the code, not measured).
- The explosion damages an area, knocks enemies back and breaks walls [single-source: tried official notes; table area row only]; sim: has it (notes/history/broken_supers.md: 3600 damage, push 900 u).
- Nani stands still while she steers Peep (the skill has no CanMoveAtSameTime) [single-source: tried official notes; table only]; sim: same rows, not measured.
- Warp Blast gadget: Nani teleports to Peep and ends her super [confirmed: card text + accessories.csv kill_projectile / ArcadeTeleport]; sim: unknown (not in the host's gadget lists I read).
- Tempered Steel star power: 80 % less damage while her super is active [single-source: tried official notes; card text + Value 80]; sim: missing (issue47 shield_while_ulti).
- Autofocus star power: Peep deals up to extra damage with travel distance [single-source: tried official notes; card text, Value 125 not decoded]; sim: missing (issue47).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| converging orbs | full 3-orb damage only near the aim point | aimed shot | enemy at a known distance up to 8.67 tiles; aim exactly at the enemy, not past | unknown (libg TravelType 6, not measured) | own rule |
| steered Peep | remote drone explodes on contact, breaks walls, knocks back | summon / aimed shot (steered) | enemy behind cover or at long range; Nani safe (no enemy within 6 tiles, in a bush or behind a wall) while steering | has it wrong (flies straight, no steering) | own rule |
| Tempered Steel | 80 % less damage during super | passive | steering Peep with an enemy nearby | missing (issue47) | own rule |
| Return to Sender | 80 % of the next hit within 2 s sent back | passive (gadget) | an enemy about to burst her | missing (gadget.c "guesses for later") | own rule |

Rule sketches:
- orb_converge: enemy within 8.67 tiles -> aim at the enemy's predicted position, never past it ("converge on target").
- peep_strike: super ready, no enemy within 6 tiles of Nani, an enemy below 3600 HP or behind a breakable wall within ~15 tiles -> launch Peep at it ("remote finisher"); in the sim only on a clear straight line until steering exists.

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Peep steering | straight flight along the aim (HomeDistance 0, no input path) | steered by the player | game text, hyper.c on_travel | high | host gap (server / input steer code compiled out) |
| super range fact | srange 3.33 tiles in the sim card facts | Peep flies until contact (up to 10 s x 2500 u/s) | table | med | facts use CastingRange (units of the launch aim only) |
| Tempered Steel / Autofocus | absent | 80 % reduction / distance damage | card texts | low | host gap (issue47) |
| Return to Sender gadget | absent | 80 % reflect | card text | low | host gap (gadget.c) |

## 6. Planner note
super_role: finisher (big single explosion at range) and utility (breaks walls, knocks back); not an escape (Nani is
locked in place while steering).

## 7. Gaps
- Every live number (orb damage, range, reload, Peep damage): fandom not reachable (search budget out).
- Measure in the sim: Peep's path (straight?), whether Nani can move during the super, orb convergence distance.
- Autofocus Value 125: unit unknown.

## 8. Sources
1. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ (3 Aug 2026, stored copy): Nani aim indicator bug fix only.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 (1 Sep 2026): skins only.
3. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ (11 Nov 2026): no Nani lines.
4. https://seemeta.com/en/brawl-stars/balance-changes (Dec 2026): no Nani changes listed.
5. Game data (bsrl-game assets): texts.csv (TID_CONTROLLER_*), skills.csv, projectiles_logic.csv, area_effects_logic.csv, cards.csv, accessories.csv.
6. Repo: notes/history/broken_supers.md (Peep 3600 dmg, push 900 u), notes/issue47.md, engine/native/loader/hyper.c (on_travel), gadget.c.
7. Failed / not tried: brawlstars.fandom.com (no search left); release notes Oct 2025 / Jun 2025 (body "Loading...").

SUMMARY | Nani | Controller | values confirmed=3 unconfirmed=13 | behaviours confirmed=3 single-source=6 no-source=0 | custom rules=4 (sim has=0 wrong=1 missing=2 unknown=1) | mismatches high=1 med=1 low=2 | top: Peep flies straight in the sim; live he is steered by the player
