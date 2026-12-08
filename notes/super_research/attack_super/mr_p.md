# Mr. P (codename SpawnerDude): main attack and super

Table display name "Mr.P"; live name Mr. P (texts.csv TID_SPAWNER_DUDE = MR. P). No Mr. P balance change in 2026 official
notes up to 1 Sep 2026; the Nov 2026 gadget change (Porter Reinforcements 22 -> 26 s, uses ammo) is after the build.

## 1. Identity
- Live name Mr. P; codename SpawnerDude; class Controller (since 28/02/23); rarity Mythic [confirmed: fandom (stored copy) + table cards.csv mega_epic].
- HP: live 3700 lvl 1 / 7400 lvl 11 (seemeta; fandom's 3400 is a 2023 copy); sim 3700. Match [confirmed].
- Move speed: seemeta 750; sim 720. [unconfirmed: one source; fandom gives none] (seemeta lists 750 for every brawler checked). [v68 table: different, characters SpawnerDude Speed = 720 (2.4 tiles/s); seemeta lists 750 for all normal brawlers; its own ~+4 % scale, likely not a real change]
- Playstyle: mid-range controller; a suitcase that hits, bounces over and explodes behind cover, and a home base that keeps
  sending robo-porters to harass.

## 2. Main attack: Your Suitcase, Sir!
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage (hit and explosion, "each way") | 760 / 1520 | 760 (card stat TID_STAT_DAMAGE_EACH_WAY) | yes | [confirmed] seemeta + fandom + table |
| range | 7 tiles | 21 / 3 = 7 | yes | [confirmed] seemeta + fandom + table |
| reload | 1.6 s | 1600 ms | yes | [confirmed] seemeta + table |
| ammo | 3 | MaxCharge 3 | yes | [unconfirmed: tried fandom, seemeta; table only] [v68 table: confirmed, skills SpawnerDudeWeapon MaxCharge = 3] |
| explosion radius | 1.5 tiles | SpawnerDudeExplosion Radius 450 = 1.5 tiles | yes | [confirmed] fandom + table |
| bounce | bounces on hitting an enemy / obstacle or at max range, then lands | ChainBullet SpawnerDudeIndirectProjectile, ExecuteChainSpecialCase 2, ChainTravelDistance 10 (1000 u = 3.33 tiles), BouncePercent 35 | yes (shape) | [confirmed] texts.csv + fandom + table |
| bounce delay | not given | TriggerWithDelayMs 600, ConstantFlyTime | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, projectiles_logic SpawnerDudeIndirectProjectile TriggerWithDelayMs = 600] |
| projectile speed / width | not given | 3000 u/s, Radius 200 | ? | [unconfirmed: table only] [v68 table: table only, projectiles_logic SpawnerDudeProjectile Speed / Radius = 3000 (10 tiles/s), Radius 200] |
| hits to charge super | 8 (28/10/25, was 6) | UltiChargeMul 66 | ? | [wiki-only] fandom [v68 table: not in tables; hits-to-super is a formula result; UltiChargeMul 66 matches notes (UltiChargeUltiMul 86)] |

How it works
- Straight throw; the suitcase damages the first enemy it hits (no pierce), then bounces forward a short distance and lands with an area explosion; on a wall or at max range it also bounces and explodes. [confirmed] texts.csv + fandom + table. Sim: has it (spawnfix.c: ExecuteChainSpecialCase 2 chains "on every contact", "Mr. P's suitcase hopping over what it hits").
- The bounce goes over the obstacle, so the explosion hits enemies behind walls; a target that stays put or runs straight back can take both hits. [wiki-only] fandom. Sim: has it (lobbed child projectile); distances not measured.
- The explosion area carries PushbackStrengthSelf 150 (meaning unclear: no live source mentions a push). [unconfirmed: table only]. Sim: libg. [v68 table: table only, area_effects_logic SpawnerDudeExplosion PushbackStrengthSelf = 150]
- Handle With Care star power: every 4 s the next explosion deals +40 %. [confirmed] texts.csv + fandom + seemeta + table 4000 / 40. Sim: missing (SpawnerDude_unique off, issue47).
- Can move while throwing. [confirmed] table CanMoveAtSameTime + normal play. Sim: has it.

## 3. Super: Porters! Attack!
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| throw range | short | CastingRange 15 = 5 tiles, lobbed | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, skills SpawnerDudeUlti CastingRange = 15 (5 tiles)] |
| home base HP | 2500 / 5000 (23/04/24) | SpawnerDudeTurret 2500 | yes | [confirmed] fandom + table |
| porter HP | 1400 / 2800 | SpawnerPet 1400 | yes | [confirmed] fandom + table (seemeta's "1520" looks mislabeled) |
| porter damage | not given | 260 per shot, every 700 ms | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, characters SpawnerPet AutoAttackDamage / AutoAttackSpeedMs = 260, 700 ms] |
| porter speed | 1000 | 1000 | yes | [confirmed] fandom + table |
| porter range | short | AutoAttackRange 14 = 4.67 tiles | ? | [unconfirmed: table only] [v68 table: table only, characters SpawnerPet AutoAttackRange = 14 (4.67 tiles)] |
| porter respawn | 4 s after the last one dies, 1 at a time | PetAutoSpawnDelay 4, MaxSpawns 1 | yes | [confirmed] fandom + table |
| hypercharge base HP | "more health" | 3000 | ? | [wiki-only] fandom + table [v68 table: table only, characters OverchargedSpawnerDudeTurret Hitpoints = 3000] |
| hypercharge porters | 4000 HP (lvl 11), speed 1300, lose 400 HP/s, 2 at a time | OverchargedSpawnerPet 2000 (x2 = 4000), 1300, HealthPromilleLostPerSecond 100 (400/s at lvl 11), ExtraMinions 1 | yes | [confirmed] fandom + texts.csv + table |

How it works
- Lobbed base (over walls) lands as a stationary building; a porter walks out and chases the nearest enemy, shooting at short range; when it dies a new one comes 4 s later; porters return to the base when no enemy is around. [confirmed] texts.csv + fandom + table (spawn rule); return-to-base [wiki-only] fandom. Sim: has the spawning (superfix_moves.c bpet_tick, from hyper5/d; first porter 4 s after landing is a guess [?]); porter AI is libg (Minion_FindEnemies).
- One base at a time; a new super replaces it. [unconfirmed: table MaxSpawns 1 only]. Sim: libg. [v68 table: table only, skills SpawnerDudeUlti MaxSpawns = 1]
- Hypercharge: up to 2 stronger porters at once that decay. [confirmed] texts.csv + fandom + table. Sim: has the count (bpet cap 1 + ExtraMinions); the decay (HealthPromilleLostPerSecond) not checked.
- Revolving Door star power: home-base porters +20 % HP, +30 % damage. [confirmed] texts.csv + seemeta + fandom. Sim: missing (SpawnerDude_unique_2 off).
- Gadgets: Service Bell buffs the porter (+228 damage / +1480 HP at lvl 11); Porter Reinforcements (next attack spawns a weak porter). [confirmed] desc_audit + seemeta. Live since 11 Nov 2026: Reinforcements 26 s and uses ammo. Sim: build version.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status + evidence | same as another rule? |
|---|---|---|---|---|---|
| bounce-over explosion | suitcase hits, hops ~3 tiles further and explodes 1.5 tiles wide | aimed shot, chain | enemy behind a wall within 7 tiles: aim at the wall in front of them; or enemy retreating in a line | has (spawnfix chain) | own rule |
| double hit | direct hit + explosion on a target that stays in line | aimed shot | target within 4 tiles moving away or standing still | has (not measured) | own rule |
| porter base | building that spawns a chasing porter every 4 s after death | summon (lobbed) | drop 3-5 tiles behind own front line, out of enemy sight; recast when base is gone | has (bpet_tick, timing guessed) | own rule (Jessie's turret is stationary; porters chase) |
| Handle With Care | +40 % explosion every 4 s | passive | wait for the charged shot on a key target | missing (card off) | own rule |
| hyper twin porters | 2 decaying strong porters | summon | push / objective fights | has count; decay unknown | own rule |

Rule sketches
- mrp_wall_lob: enemy within 7 tiles behind a wall (no line of sight) -> attack aimed at the wall tile in front of them ("mrp: bounce over cover").
- mrp_base: super ready, no base alive, enemy within 12 tiles -> throw base 3-5 tiles toward the enemy side behind cover ("mrp: porter pressure").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| first porter timing | 4 s after the base lands | not documented | superfix_moves.c [?] | low | superfix guess |
| Handle With Care / Revolving Door | off | live | desc_audit, issue47 | med (Revolving Door +30 % porter damage) | host: card kinds not implemented |
| Porter Reinforcements | 22 s, no ammo cost (build) | 26 s, uses ammo (11 Nov 2026) | official Nov 2026 | low | patch after 68.278.1 |
| hypercharge porter decay | not checked | 400 HP/s at lvl 11 | fandom | low (unknown) | unknown: measure |
| move speed | 720 | 750 (seemeta only) | seemeta | low | unknown |

## 6. Planner note
super_role: summon (primary), zone (the base keeps a lane under pressure). Why: the super is a building that keeps producing a chasing porter.

## 7. Gaps
- Live porter damage, porter / base range, bounce distance and delay (table: 3.33 tiles, 600 ms): measure in the sim that the explosion lands about 3.3 tiles past a wall.
- Whether both the direct hit and the explosion deal 760 in the sim (card says "each way").
- Hypercharged porter HP decay in the sim; porter return-to-base when no enemy.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Mr._P - fandom (stored copy, history to 19/11/25): range, explosion radius, base / porter HP, respawn 4 s, hypercharge porters, super charge 8 hits.
2. https://seemeta.com/en/brawl-stars/brawlers/mr-p - seemeta (read 2026-12-08): HP 3700/7400, 760/1520, 7 tiles, 1.6 s, speed 750, gadgets and star powers.
3. https://seemeta.com/en/brawl-stars/balance-changes - seemeta: no Mr. P change listed for 2026.
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official (3 Aug 2026 page): NanoPower only (4 Aug).
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official (1 Sep 2026): skin audio fix only.
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official (11 Nov 2026): Porter Reinforcements 22 -> 26 s and uses ammo; Buffies.
7. Local: /home/user/bsrl-game/assets/csv_logic (characters, skills, projectiles_logic/skin, area_effects_logic, cards), localization/texts.csv; bsrl-sim notes/desc_audit.md, notes/issue47.md, engine/native/loader/spawnfix.c, superfix_moves.c; /mnt/project-files/.task-notes/hyper5/d.md, hyper-wave4/c4.md.

SUMMARY | Mr. P | SpawnerDude | values confirmed=12 unconfirmed=9 | behaviours confirmed=0 single-source=0 no-source=0 | custom rules=5 (sim has=3 wrong=0 missing=1 unknown=1) | mismatches high=0 med=1 low=4 | top: star powers Handle With Care and Revolving Door are off in the sim
