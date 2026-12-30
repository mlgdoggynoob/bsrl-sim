# Amber (codename FireDude), batch 16

## 1. Identity
- Live name **Amber**, codename `FireDude`, class controller [confirmed: S1 + texts.csv TID_FIRE_DUDE_SHORT_DESC], rarity
  Legendary [confirmed: S1 + cards.csv legendary].
- HP: live 3400 / 6800 (lvl 1 / 11) [confirmed: S1 matches sim table]; sim 3400 (power-11 6800 in battle).
- Move speed: "normal" [confirmed: S1 + S3]; sim Speed 720 (2.4 tiles/s).
- Playstyle: hold-to-fire flamethrower with a big fuel bar that pierces crowds, plus an oil flask she lights with her flames to
  zone areas and burn bushes.

## 2. Main attack: Dragon's Breath
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per flame | 210 / 420 | Damage 210 | yes | [confirmed: S1 + table] |
| flames per second | ~10 (card shows damage per second; 2000/s in 2021) | MsBetweenAttacks 100 (2100 a second) | yes | [confirmed: S3 + table] |
| range | 8.33 tiles | CastingRange 25 = 8.33 | yes | [confirmed: S1 + table] |
| fuel (ammo) | 40 | MaxCharge 40 | yes | [confirmed: S1 + table] |
| reload per unit | 0.22 s (8.8 s to full) | RechargeTime 220 | yes | [confirmed: S1 + table] |
| pierce | yes | PiercesCharacters | yes | [confirmed: S3 + table] |
| flame size | grows along its path | Radius 200, ScaleStart 10 -> ScaleEnd 100 | likely | [unconfirmed: tried S1, S3, S4] [v68 table: table only, projectiles_logic FireDudeProjectile Radius / ScaleStart / ScaleEnd = 200 (0.67 tiles); 10 -> 100] |
| spread | wavy stream | Spread 30 | unit unclear | [unconfirmed: tried S1, S3] [v68 table: table only, skills FireDudeWeapon Spread = 30] |
| projectile speed | n/a | Speed 3500 | n/a | [unconfirmed: tried S1, S3] [v68 table: table only, projectiles_logic FireDudeProjectile Speed = 3500 (11.67 tiles/s)] |
| hits to charge super | n/a | UltiChargeMul 82 | n/a | [unconfirmed: tried S1, S3, S4] [v68 table: table only, characters FireDude UltiChargeMul = 82] |

**How it works**
- Hold to fire (HoldToShoot): a continuous stream of flames, one every 100 ms, while she moves; fuel drains one unit a flame
  and refills slowly [confirmed: S1 + S3 + table]. Sim: libg hold-fire code; has it (the policy must keep firing).
- Flames pierce every enemy in the stream [confirmed: S3 + table PiercesCharacters]. Sim: has it (client projectile flag).
- Each flame swells as it flies, so the stream is wider far out [single-source: tried S1, S3; table ScaleStart / ScaleEnd].
  Sim: unknown whether libg uses ScaleStart / ScaleEnd for the hit radius.
- Short delay before the stream starts [single-source (wiki-only): S3]. Sim: unknown.
- No knockback or status on a flame; walls block it [unconfirmed: tried S1, S3]. Sim: client projectile code.
- Her flames ignite her own oil puddle [confirmed: S6 card text + S1]. Sim: superfix_status.c oil_tick lights the puddle when
  one of her main-attack projectiles is inside it; has it.

## 3. Super: Torch 'Em!
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| throw range | 7.33 tiles | CastingRange 22 = 7.33 | yes | [confirmed: S1 + table] |
| flask | lobbed, speed 1750 | Indirect, Speed 1750, Gravity 240 | yes | [confirmed: S1 card text + table] |
| oil puddle radius | n/a | PetrolDistributionArea Radius 800 = 2.67 tiles | n/a | [unconfirmed: tried S1, S3, S4] [v68 table: table only, area_effects_logic PetrolDistributionArea Radius = 800 (2.67 tiles)] |
| burn damage | 1920 total at lvl 1 (2021) = 480 a second for 4 s | status PetrolFire 480 every 20 ticks, 80 ticks | yes | [confirmed: S3 + table] |
| burn after the oil is lit | short; hypercharge "burns for 3 s" | PetrolFire area 500 ms; OC 2000 ms | **no** for OC (2 s vs 3 s) | [confirmed: texts.csv + S1] |
| oil lifetime | until lit (no timer known) | no column; host keeps it until lit or replaced | unknown | [unconfirmed: tried S1, S3] [v68 table: not in tables; 500 ms is the spreading area, not puddle life; no puddle lifetime column found in Petrol rows] |
| flasks at once | one at the build; since the Sep 2026 update old oil stays | host: a new flask removes the old puddle | **no** (after build) | [confirmed: S2 + S6 card text] |
| hypercharged puddle | larger area | OverchargedPetrolDistributionArea Radius 1600 | yes | [confirmed: texts.csv + S1 + table] |

**How it works**
- Lobbed flask over walls that leaves a puddle of fire fluid; the puddle does nothing until she sets it on fire with her main
  attack, then everything inside burns over time [confirmed: S6 card text + S3]. Sim: superfix_status.c oil_add / oil_ignite
  re-implements it (the puddle and ignition are server state); has it (probe: 11 PetrolFire areas lit).
- Burning oil also burns bushes [confirmed: S6 card text + S3]. Sim: missing ("Not modelled: burning bushes").
- Burn: 480 a second (lvl 1) for 4 s, refreshed while standing in fire; it charges her super [confirmed: S3 + table
  UltiChargePercent 100]. Sim: superfix_status_area applies the status; has it.
- One flask at a time: a new flask replaced the old puddle at the build; the 1 Sep 2026 update made old super oil stay
  [confirmed: S2 + S6 card text]. Sim: replaces (OIL_GAP 40 ticks guess); matches the build, not live.
- Star Powers Wild Flames / Scorchin' Siphon (reworked Sep 2026), oil slow gear [confirmed: S1 + S2 + texts.csv]. Sim: missing
  (cards off; notes/issue47.md, issue51.md).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| oil + ignite | lobbed puddle (2.67 tiles), lit by her flames: 480/s burn for 4 s | area (two-step: flask then aimed flame) | enemies in or walking into a choke / bush within 7.33 tiles; light when an enemy stands in it | has it | own rule |
| bush burn | lit oil clears bushes | area | enemy hidden in a bush within 7.33 tiles; Showdown / bush maps | missing | own rule |
| piercing stream | hold fire through a line of enemies | aimed shot (hold) | 2+ enemies roughly in a line within 8.33 tiles; fuel > 30 % | has it | own rule |
| fuel budget | 40-unit bar, slow refill | stacking (ammo) | stop firing at < 25 % fuel unless finishing | has it | own rule |

Rule sketches:
- oil: `super ready and enemy within 7.33 tiles near a wall / in a bush -> throw flask on it; enemy inside my oil -> fire into the oil ("light it up")`.
- bush burn: `enemy last seen entering a bush within 7.33 tiles -> flask on the bush, then light ("burn the bush")`.
- stream: `enemies within 8.33 tiles and fuel >= 10 -> hold fire on the line through most enemies ("pierce the line")`.
- fuel: `fuel < 10 and target hp > 30 % -> stop firing and kite ("save fuel")`.

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| old super oil | removed by a new flask | stays since the 1 Sep 2026 update | S2 | med | patch after 68.278.1 |
| lit bushes | not burned | lit oil burns bushes | texts.csv, S3, superfix_status.c | med | superfix gap |
| hypercharged burn time | PetrolFireOvercharged 2 s | card says 3 s | texts.csv, table | low | data vs card (server value unknown) |
| oil lifetime and spill grouping | OIL_GAP 40 ticks, no expiry | unknown | superfix_status.c | low | superfix guess |
| Sep 2026 Buffie / star power rework | build kit | reworked gadgets and star powers | S2, S4 | low | patch after 68.278.1 |

## 6. Planner note
super_role: **zone** (a delayed burn puddle that denies an area and bushes; damage needs her own follow-up flame).

## 7. Gaps
- Live puddle radius and lifetime; whether the stream's hit radius grows with ScaleStart / ScaleEnd in libg.
- Whether walls block single flames (assumed); delay before the stream.
- Live burn numbers after 2021 (480/s matches the table, no newer source).

## 8. Sources
1. https://metaforge.app/brawlstars/brawlers/amber - (stored copy) 3400 / 6800 HP, 210, 8.33 tiles, 0.22 s, 40 ammo, super 7.33 tiles, hypercharge text.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official notes posted 1 Sep 2026: Amber Buffies rework, "Using Super no longer removes her old Super oil", 16 Sep gadget / star power nerfs.
3. https://game8.co/games/Brawl-Stars/archives/317110 - (stored copy, page dated Jun 2021) pierce, delay, super 1920, burns bushes.
4. https://seemeta.com/en/brawl-stars/balance-changes - (last updated 2026-12-07) 16 Sep 2026: Fire Starters 1750 -> 1300, Wild Flames trail 3 -> 1 s, HC Buffie burn 500 -> 240.
5. Game tables: skills.csv, projectiles_logic.csv, area_effects_logic.csv, status_effects_logic.csv, cards.csv.
6. Game texts.csv: TID_FIRE_DUDE_ULTI_DESC, TID_FIRE_DUDE_OVERCHARGE_DESC, star power texts.
7. Repo: engine/native/loader/superfix_status.c (oil_add / oil_tick / oil_ignite), notes/issue19-final.md, notes/history/issue63.md, /mnt/project-files/.task-notes hyper5 (oil probe).

SUMMARY | Amber | FireDude | values confirmed=12 unconfirmed=6 | behaviours confirmed=8 single-source=2 no-source=1 | custom rules=4 (sim has=3 wrong=0 missing=1 unknown=0) | mismatches high=0 med=2 low=3 | top: new flask removes old oil in sim; live keeps it since Sep 2026
