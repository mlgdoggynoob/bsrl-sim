# Penny (codename ArtilleryDude), batch 20

## 1. Identity
- Live name **Penny**, codename `ArtilleryDude`, class controller, rarity Super Rare [confirmed: S5 cards.csv super_rare + S1].
- HP: live 3500 / 7000 (lvl 1 / 11) [confirmed: S1 + table]; sim Hitpoints 3500 (power-11 hp in battle). S2 (stored copy, 2021) has 3400, older.
- Move speed: live 720 ("normal") [confirmed: S1 + table]; sim Speed 720.
- Playstyle: mid-range splash poke that punishes grouped enemies, plus a long-range cannon dropped behind cover that zones over walls.

## 2. Main attack: Plunderbuss
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage (pouch) | 980 / 1960 | Damage 980 | yes | [confirmed: S1 + table] (S2 2021: 940) |
| range | 8.67 tiles | CastingRange 26 = 8.67 | yes | [confirmed: S1 + table] |
| reload per ammo | 2.0 s | RechargeTime 2000 | yes | [confirmed: S1 + table] |
| ammo | 3 | MaxCharge 3 | yes | [confirmed: S1 + table] |
| projectiles per shot | 1 pouch | NumBulletsInOneAttack 1 | yes | [confirmed: S5 text + table] |
| pouch speed / width | n/a | Speed 3400, Radius 150 (1 tile wide) | n/a | [unconfirmed: tried S1, S2] [v68 table: table only, projectiles_logic ArtilleryDudeProjectile Speed = 3400 (11.33 tiles/s); Radius 150 (0.5 tile)] |
| coins on burst | 3 behind the target | ChainBullets 3, ChainSpread 20 | yes | [confirmed: S2 + table] |
| coin travel | 4 tiles (S2, 2021) | ChainTravelDistance 16 (5.33 tiles if /3) | unit unclear | [unconfirmed: tried S1, S2] [v68 table: different, projectiles_logic ArtilleryDudeProjectile ChainTravelDistance = 16 (5.33 tiles if thirds); unit of ChainTravelDistance unproven; S2 is a 2021 source] |
| coin damage | same as pouch (S2, 2021) | ArtilleryDudeProjectile2 DamagePercent 75 | **no** (S2 is old) | [unconfirmed: tried S1, S2] [v68 table: different, projectiles_logic ArtilleryDudeProjectile2 DamagePercentStart = 75 (DamagePercentEnd 75); coins deal 75 % in v68; S2 is 2021, may predate a change] |
| coin speed / width | n/a | Speed 2500, Radius 101, PiercesCharacters | n/a | [unconfirmed: tried S2] [v68 table: table only, projectiles_logic ArtilleryDudeProjectile2 Speed = 2500; Radius 101; PiercesCharacters true] |
| hits to charge super | n/a | UltiChargeMul 89 | unknown | [unconfirmed: tried S1, S2] [v68 table: table only, characters ArtilleryDude UltiChargeMul = 89] |

**How it works**
- One straight pouch; on hitting an enemy it bursts and 3 coin clumps fly on in a cone behind that enemy [confirmed: S5 card
  text + S2 + table ChainBullets]. Sim: libg's own chain-bullet code; has it (not measured here).
- Coins pierce every character they pass and each deals a share of the pouch damage (75 % in the table) [confirmed: S2 pierce
  + table PiercesCharacters; share wiki-old]. Sim: table values, client code.
- So a hit on the front enemy also hits enemies standing 1-5 tiles behind it in the cone: best into groups and summons
  [single-source (wiki-only): S2]. Sim: same.
- On a miss the pouch ends at range without bursting [unconfirmed: tried S1, S2]. Sim: client code.
- Walls block pouch and coins; her own Salty Barrel (gadget) can be shot to burst the pouch [confirmed: S1 + S5 gadget text].
  Sim: barrel summon works (notes/history/issue46_b34.md: barrel took the target's shot); bursting on it not measured.
- Star Power Heavy Coffers (40 % wider cone after each hit) [confirmed: S1 + S5]. Sim: missing (card off, notes/issue47.md).

## 3. Super: Old Lobber
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| throw range | 5 tiles | CastingRange 15 = 5 | yes | [confirmed: S1 + table] |
| throw | lobbed | ArtilleryDudeUltiProjectile Indirect, Speed 1196, ForceValidTile | yes | [confirmed: S5 text "over cover" + table] |
| cannon HP | 3400 / 6800 | ArtilleryDudeTurret Hitpoints 3400; host keeps summons at data hp (3400 at P11) | **no** at lvl 11 | [unconfirmed: tried S1, S2; host from notes/issue22.md] [v68 table: confirmed, characters ArtilleryDudeTurret Hitpoints = 3400 (6800 at lvl 11)] |
| cannonball damage | n/a | AutoAttackDamage 1200 | unknown | [unconfirmed: tried S1, S2] [v68 table: table only, characters ArtilleryDudeTurret AutoAttackDamage = 1200] |
| fire interval | slow (S2) | AutoAttackSpeedMs 3300 | likely | [wiki-only: S2] [v68 table: table only, characters ArtilleryDudeTurret AutoAttackSpeedMs = 3300 (3.3 s)] |
| cannon range | "extremely large" (S2) | AutoAttackRange 40 = 13.33 tiles | likely | [wiki-only: S2] [v68 table: table only, characters ArtilleryDudeTurret AutoAttackRange = 40 (13.33 tiles)] |
| blast radius | n/a | ArtilleryDudeTurretExplosion Radius 450 = 1.5 tiles | n/a | [unconfirmed: tried S2] [v68 table: table only, area_effects_logic ArtilleryDudeTurretExplosion Radius = 450 (1.5 tiles)] |
| fire on the ground | burns (card text) | second area BurnUlti: 3.9 s, Radius 600 = 2 tiles, AreaEffect2DamagePercent 22 | yes (shape) | [confirmed: S5 text + table] |
| flight time | n/a | PreExplosionTimeMs 1200, ConstantFlyTime | n/a | [unconfirmed: tried S2] [v68 table: table only, projectiles_logic ArtilleryDudeTurretProjectile PreExplosionTimeMs = 1200; ConstantFlyTime true] |
| cannons at once | 1 | MaxSpawns 1 | yes | [wiki-only: S2] [v68 table: confirmed, skills ArtilleryDudeUlti MaxSpawns = 1] |
| hypercharge New Lobber | bigger cannon, several balls at once | card Value4 5; host fires 5 (hyper.c pet_volley); S1 says 2 | unclear | [unconfirmed: tried S1, S5] [v68 table: different, cards ArtilleryDude_overcharge Value4 = 5; Type overcharge_pet_buff_stats; Value4 meaning undecoded, may not be ball count; base turret fires 2 per shot] |

**How it works**
- Penny lobs the cannon over walls to a walkable tile within 5 tiles; it becomes a stationary turret with HP that enemies
  can shoot [confirmed: S1 + S5 + table Minion_Building]. Sim: has it (summon, notes/issue19-final.md lists Penny's turret).
- The cannon picks the nearest enemy in 13.33 tiles and lobs a cannonball every 3.3 s over walls; the ball lands after a
  fixed 1.2 s, blasts 1.5 tiles and leaves burning ground [confirmed: S5 text + table; timing table-only]. Sim: libg's
  turret auto-attack; has it (burn area as a skin AreaEffect2; not measured).
- Slow, dodgeable shots: they punish campers and enemies who stand still [single-source (wiki-only): S2]. Sim: same physics.
- A new cannon replaces the old one [single-source (wiki-only): S2]. Sim: MaxSpawns 1 in libg.
- Gadget Trusty Spyglass: cannon fires at every visible enemy in range [confirmed: S1 + S5]. Sim: masked (notes/history/issue46.md: turret rules).
- Hypercharge: overcharged cannonballs come in a volley [confirmed: S5 text]. Sim: has it (hyper.c Value4 volley of 5 on a
  450-u ring; spread is a guess).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| splash behind the target | coins pierce 3 ways behind the first hit | aimed shot (chain) | two enemies (or an enemy + its summon) lined up within 8.67 tiles, the far one within 5 tiles behind the near | has it | own rule |
| cannon over cover | turret lobs 1200-dmg balls 13 tiles over walls | summon (lobbed) | super ready, enemy 6-13 tiles away, a wall between me and it: drop the cannon 1-3 tiles behind my wall | has it wrong (turret HP half at P11) | own rule |
| cannon as bait / zone | enemies must leave or break it | summon | holding a lane or an objective; mates near | has it | own rule (barrel_zone is a drop-in area, not a turret) |

Rule sketches:
- splash: `enemy A within 8.67 tiles and enemy or summon B within 5 tiles behind A in a 20-degree cone -> shoot A ("pierce the line")`.
- cannon: `super ready and enemy 6-13 tiles away behind a wall and no cannon alive -> throw cannon to a tile 1-3 tiles behind my cover ("cannon over cover")`.
- keep cannon alive: `cannon alive and enemy within 4 tiles of it -> fight from beside it, it shoots over walls ("hold by the cannon")`.

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| cannon HP | 3400 (data hp, never scaled) | 6800 at lvl 11 | notes/issue22.md (summons keep data hp), S1 | med | host bug (summons keep power-1 HP) |
| hypercharge volley | 5 cannonballs on a guessed ring | "several"; S1 says 2 | S1, hyper.c | low | superfix guess / unknown |
| Heavy Coffers / Master Blaster | not run | wider cone / landing knockback 70 dmg | S1, notes/issue47.md | low | host (star powers off) |
| planner facts sdmg 0 | super counted as no damage | cannon deals 1200 / 2400 a ball | sim card facts | low | units (facts read the ulti skill's Damage only) |

## 6. Planner note
super_role: **summon** + **zone** (a long-range turret that shoots over walls; area denial, chip damage).

## 7. Gaps
- Live cannon damage, HP and fire rate now (only 2021 stored copies and datamined values; no search budget left).
- Whether the cannonball damage is scaled x2 at P11 in the sim like brawler damage; the burn's per-tick damage.
- Whether the pouch bursts at max range on a miss; coin travel units (16 = 5.33 tiles?).

## 8. Sources
1. https://metaforge.app/brawlstars/brawlers/penny - (stored copy, datamined) Super Rare, 3500 / 7000, 980 / 1960, 8.67 tiles, 2 s, 3 ammo, super 5 tiles, New Lobber 2 balls, gadgets, star powers.
2. https://brawlstars.fandom.com/wiki/Penny - (stored copy, history ends 2021-12-16) 3 coins, 4 tiles, pierce, same damage as pouch, HP 3400, damage 940.
3. https://liquipedia.net/brawlstars/Penny - failed (client_error).
4. https://seemeta.com/en/brawl-stars/balance-changes - no Penny entries (fetched 2026-12-08).
5. Game tables of the sim build: skills.csv, characters.csv, projectiles_logic.csv, projectiles_skin.csv, area_effects_logic.csv, cards.csv, localization/texts.csv.
6. Repo: notes/issue22.md, notes/history/issue46.md, notes/history/issue46_b34.md, notes/issue47.md, engine/native/loader/hyper.c (pet_volley).

SUMMARY | Penny | ArtilleryDude | values confirmed=12 unconfirmed=13 | behaviours confirmed=8 single-source=3 no-source=1 | custom rules=3 (sim has=2 wrong=1 missing=0 unknown=0) | mismatches high=0 med=1 low=3 | top: cannon HP 3400 in sim (data hp); live 6800 at lvl 11
