# Unconfirmed numbers checked against the v68 game tables

Made 2026-12-08. Every line of the brawler notes in this folder that carries a number tag no live source settled
(`[unconfirmed ...]`, `[wiki-only ...]`, `[community ...]`, "number unconfirmed") was matched to the game-table field it
should come from, in the full tables of the build the sim runs (bsrl-game `assets/csv_logic`, build 68.278.1, close to
the sim's 68.279): characters, skills, projectiles, area effects, status effects, components, cards, items, traits. Notes
only: no sim code changed.

Each checked line now ends with a `[v68 table: ...]` tag. The original tag and its sources are left as they were.

## Counts

1087 tagged lines; 179 hold no number (a rarity or a behaviour) and are left untagged. The other 908:

| result | lines | meaning |
|---|---|---|
| confirmed | 82 | a live source gives a number and the table agrees (two sources now) |
| different | 98 | a live source gives a number and the table says otherwise (table value in the tag) |
| table only | 620 | no live source gives a number; the value the notes quote is the table's, checked |
| not in tables | 108 | not a table field: formula results (hits to charge a super, shot counts), host or server logic, sim constants such as `KIT_GRAB_R` |

So 702 of the 908 numbers are now known to be the game data of v68 (82 also match a live source),
98 disagree with their single live source, and 108 still need a live source or a measurement.
"Table only" means the number is right for the build the sim runs; whether the live game changed it since (roughly Aug 2026
on) is still open.

The tables are about 4 months old, so a difference is often a later balance change, and just as often an old web copy.

## The differences (98)

### Unexplained: worth a look (19)

No date or unit explains these. The table is what the sim plays.

| line | live | field | table | note |
|---|---|---|---|---|
| [8_bit:17](8_bit.md#L17) | 1.50 s | skills ArcadeWeapon RechargeTime | 1350 (1.35 s) | S3 gives 1.50 s; no patch date named on the line, so source may be stale or newer |
| [bonnie:37](bonnie.md#L37) | 700 u (2.33 tiles) | area_effects_logic CannonGirlExplosion Radius | 200 (0.67 tile) | CannonGirlExplosion is Type=Effect (visual, no damage); landing damage 1000 sits on CannonGirlUlti with no radius field |
| [bonnie:41](bonnie.md#L41) | no damage (0) | skills CannonGirlSmallUlti Damage | 620 | its AreaEffectObject CannonGirlExplosion is Type=Effect, so the 620 may never be applied |
| [brock:19](brock.md#L19) | 1 tile | area_effects_logic RocketGirlExplosion Radius | 600 (2 tiles) | RocketGirlExplosion row exists but no table row links it; projectile has AreaEffect2DamagePercent 30 only; live source 2021 |
| [chester:20](chester.md#L20) | 200 % | cards Jester_unique Value | 150 | desc: first bell does VALUE1 % damage = 150 %; no later patch named |
| [clancy:46](clancy.md#L46) | +26 % or +50 % | skills CrabUlti3 Damage | 700 (+16.7 % over CrabUlti1 600) | CustomValue 50 sits on all three ulti stages, so likely not a stage 3 bonus |
| [damian:17](damian.md#L17) | 2 s (1 s +100 %) | status_effects_logic GladiatorFire DurationTicks | 30 (1.5 s) | 13 May 2026 change; table 1.5 s matches neither 1 s nor 2 s. |
| [glowy:49](glowy.md#L49) | 19 | status_effects_logic MenderUltiOverchargedDamageReceiveBoost DamageReceivedBoostPercent | 25 | Card text shows <VALUE1> = Mender_overcharge Value 19 (the attack-pattern id); applied status is 25 %. |
| [jacky:38](jacky.md#L38) | 3 tiles | area_effects_logic DrillerUltiArea Radius | 1500 (5 tiles) | no patch date named; live 3 tiles vs table 5 tiles |
| [jacky:43](jacky.md#L43) | 8.67 tiles | area_effects_logic DrillerOverchargedUltiArea Radius | 1500 (5 tiles) | tag is on radius; slow DurationTicks 30 (1.5 s) and SpeedReducePercent 10 match |
| [juju:44](juju.md#L44) | 1.67 tiles | projectiles_logic VoodooPetProjectile Radius | 100 (0.67 tiles wide) | VoodooPetSlowProjectile Radius 100 matches the 0.67 Numbing value; normal needle same width |
| [melodie:51](melodie.md#L51) | 300 dmg | cards AxeJuggler_overcharge Value2 | 120 | note count Value 3 matches; Value2 120 (240 lvl 11), not 300; display formula not decoded, could be post-build change |
| [r_t:8](r_t.md#L8) | 3900 | characters Splitter Hitpoints | 4100 (legs SplitterLegs 3900) | head 4100 in v68 vs live 3900 both forms; legs match; line names a 25/04/23 nerf |
| [ruffs:20](ruffs.md#L20) | up to 3 (S5) | projectiles_logic RuffsProjectile MaxDistanceBounces | 1 | IsBouncing true; S5 is a community source, no patch named |
| [ruffs:21](ruffs.md#L21) | 1 tile (S5) | projectiles_logic RuffsProjectile DistanceAddFromBounce | 500 (1.67 tiles) | S5 community estimate; no patch named |
| [sprout:22](sprout.md#L22) | 1 tile | area_effects_logic WallyExplosion Radius | 600 (2 tiles) | WallyExplosion is the seed blast (projectiles_skin SpawnAreaEffectObject). Overgrowth WallyExplosionBig 750 = +25 %, live says +40 %. |
| [tara:42](tara.md#L42) | 25 | characters BlackHole OverchargeDamagePercent | 5 | Area +20 % matches cards BlackHole_overcharge Value 20; speed: table OverchargeSpeedPercent 20 vs live 24. |
| [trunk:16](trunk.md#L16) | 980 (70 %) | area_effects_logic DomainDamageArea InnerRadiusDamagePercent | 75 (1050 lvl 1 / 2100 lvl 11) | noff stored copy "Center Damage 980"; Damage 1400 x 70 %. Possibly a later balance change. |
| [wendy:42](wendy.md#L42) | 10 tiles | area_effects_logic FutureGirlTurretArea Radius | 2000 (6.67 tiles) | S3 says 10 tiles; no patch named; table radius 6.67 tiles (13.3 diameter) |

### Changed after v68 (4)

The live source names a patch after the build; the sim runs the old value.

| line | live | field | table | note |
|---|---|---|---|---|
| [brock:39](brock.md#L39) | 70 | characters RocketGirl UltiChargeUltiMul | 80 | live 80 -> 70 is the 16 Sep 2026 change, after v68; table equals the old 80 |
| [nori:43](nori.md#L43) | 50 -> 28 | characters KatanaKid OverchargeChargeMul | 30 | no KatanaKid_overcharge card in v68; hypercharge and rates come from 16 Sep 2026 notes, after the build |
| [spike:26](spike.md#L26) | 90 | characters Cactus UltiChargeMul | 94 | Community June 2026 notes give rate 106 -> 90 (4 attacks); likely a change after v68. |
| [wendy:16](wendy.md#L16) | 1000 | skills FutureGirlWeapon Damage | 1100 | tag is on the Sep 2026 value 1000, after v68; launch 1100 matches table |

### Live source older than the build (37)

Dated or undated copies from before the build (2017 to mid 2025); the table holds the newer value. Nothing to do.

| line | live | field | table | note |
|---|---|---|---|---|
| [ash:8](ash.md#L8) | 5400 | characters Knight Hitpoints | 5900 (11800 lvl 11) | 5400 is a 12/12/23 stored copy, likely pre-buff; Knight_Heal CustomValue1 30 gives 3540 at 11800, fits table |
| [bea:6](bea.md#L6) | 2500 | characters BeeSniper Hitpoints | 2800 (5600 lvl 11) | 2500 is a 25/03/24 fandom copy, likely stale before a raise |
| [bea:16](bea.md#L16) | 2000 (+150 %) | skills BeeSniperWeapon DamageModifier | 275 (2200 lvl 1) | live 2.5x is a 15/05/23 copy, stale; table gives 2.75x |
| [bonnie:5](bonnie.md#L5) | 4800 | characters CannonGirl Hitpoints | 5000 | live sources dated Jun 2024 / Jun 2025; a later buff to 5000 before v68 is likely |
| [bonnie:6](bonnie.md#L6) | 3000 | characters CannonGirlSmall Hitpoints | 3100 | live source gamewith 8 Jun 2025, likely older than v68 |
| [bonnie:39](bonnie.md#L39) | 3000 | characters CannonGirlSmall Hitpoints | 3100 | live source gamewith Jun 2025, likely older than v68 |
| [brock:14](brock.md#L14) | 2.1 s | skills RocketGirlWeapon RechargeTime | 1950 | live sources are 2017-2021; no later patch named |
| [buzz:8](buzz.md#L8) | 4800 | characters RopeDude Hitpoints | 5000 | live gamewith Jun 2025 (game8 4200 from 2021); a later buff before v68 likely |
| [buzz:44](buzz.md#L44) | 25 % | characters RopeDude OverchargeSpeedPercent | 20 | OverchargeDamagePercent 5, OverchargeShieldPercent 5 vs live 15/15; gamewith copy predates 28 Oct 2025 |
| [byron:9](byron.md#L9) | 2400 | characters SnakeOil Hitpoints | 2600 | live guides dated May-Jun 2025; table 2600 suggests a later buff before v68 |
| [carl:35](carl.md#L35) | 0.25 s | skills WhirlwindUlti MsBetweenAttacks | 600 (0.6 s) | live from a 2020 fandom copy; table 600 ms |
| [colt:5](colt.md#L5) | 2800 | characters Gunslinger Hitpoints | 3100 (6200 at lvl 11) | game8 copy is undated, likely older than v68 |
| [colt:16](colt.md#L16) | 1.4 s | skills GunslingerWeapon RechargeTime | 1300 | live from 2024 wiki copies; table is newer |
| [colt:20](colt.md#L20) | 0.8 s | skills GunslingerWeapon ActiveTime | 650 | fandom only |
| [colt:43](colt.md#L43) | 1.4 s | skills GunslingerUlti ActiveTime | 1250 | fandom only |
| [cordelius:41](cordelius.md#L41) | +24 % | characters Duelist OverchargeSpeedPercent | 20 | fandom copy predates 28 Oct 2025; OverchargeDamagePercent 5 vs live 25, Shield 5 matches |
| [crow:40](crow.md#L40) | 300 | skills CrowUlti Damage | 320 (640 at lvl 11) | live from a stale 2022 fandom copy, older than v68 |
| [darryl:7](darryl.md#L7) | 5300 (game8) / 5000 (fandom) | characters BarrelBot Hitpoints | 5500 | Both live copies are older or undated; table 5500. |
| [draco:8](draco.md#L8) | 5500 | characters DragonRider Hitpoints | 5600 | Live 5500 is gamewith 8 Jun 2025, older than the ~Aug 2026 build. |
| [frank:14](frank.md#L14) | 2480 | skills HammerDudeWeapon Damage | 1160 (2320 lvl 11) | Live figure is a 2023 stored copy (1240 lvl 1); v68 table 1160, matching host measurement 2320. |
| [gray:9](gray.md#L9) | 3300 | characters DoorMan Hitpoints | 3400 | Live 3300 from 2022 / June 2025 copies, older than the v68 build; table 3400 lvl 1. |
| [gray:17](gray.md#L17) | 8.6 | skills DoorManWeapon CastingRange | 27 (9.0 tiles) | Live 8.6 tiles is a 2022 copy; current text only 'long'. |
| [grom:40](grom.md#L40) | 5.67 | skills CrossBomberUlti CastingRange | 25 (8.33 tiles) | 2022 stored copy; ulti shrapnel BulletExplosionBulletDistance 17 = 5.67 tiles, maybe the source's figure. |
| [gus:41](gus.md#L41) | 10 % per 0.5 s (2022) | projectiles_logic SoulCollectorUltiProjectile ConsumableShieldTicks | 200 (10 s) | 2022 rate implies ~5 s linear decay vs 200 ticks; decay curve may differ, old copy |
| [janet:37](janet.md#L37) | 1 per second | skills JetpackGirlUlti MsBetweenAttacks | 760 (0.76 s) | live from a 2022 copy; likely older than v68 |
| [janet:38](janet.md#L38) | 7 s | skills JetpackGirlUlti ActiveTime | 6000 (6 s) | live from a 2022 copy; likely older than v68 |
| [leon:16](leon.md#L16) | 144 (30 %) | projectiles_logic LeonDefProjectile DamagePercentEnd | 35 (168 of 480) | wiki figure dates from 25/03/24; table holds 35 % |
| [leon:45](leon.md#L45) | 1224-1360 /s | cards Ninja_unique_2 Value | 20 (20 % of lvl 11 HP 6600 = 1320 /s) | fandom range fits older HP; card text 1320 is decoded from this table, not independent |
| [lily:20](lily.md#L20) | 1 (one ammo) | skills AmbusherWeapon MaxCharge | 2 | clutchpoints launch-time figure (Apr 2024); table holds 2 |
| [lily:21](lily.md#L21) | 0.4 s | skills AmbusherWeapon ActiveTime | 150 | no 400 ms field; Cooldown 50, MsBetweenAttacks 150; live figure is from launch |
| [max:19](max.md#L19) | 0.55 s | skills SpeedyWeapon ActiveTime | 450 | 2021 wiki copy; table 450 ms, not 550 |
| [ollie:5](ollie.md#L5) | 5600 | characters Skater Hitpoints | 5400 (10800 lvl 11) | live 5600 is launch value (Feb/Jun 2025 sources); the 5600 -> 5400 nerf patch not found |
| [penny:20](penny.md#L20) | same as pouch (100 %) | projectiles_logic ArtilleryDudeProjectile2 DamagePercentStart | 75 (DamagePercentEnd 75) | coins deal 75 % in v68; S2 is 2021, may predate a change |
| [stu:42](stu.md#L42) | none (0) | skills RollerUlti ChargePushback | 100 | Live: game8 Sep 2021 says no knockback; v68 table still holds ChargePushback 100. Sim 600 u is the sim's conversion. |
| [tick:8](tick.md#L8) | 2200 | characters ClusterBombDude Hitpoints | 2400 (4800 lvl 11) | Live 2200 is from an old brawlify stored copy; table matches the sim 2400. |
| [trunk:44](trunk.md#L44) | 15 | characters Domain OverchargeDamagePercent | 5 | Shield table 5 vs 10, speed 20 vs 25. noff likely predates the 28/10/25 hypercharge change, older than v68. |
| [ziggy:7](ziggy.md#L7) | 2800 | characters Fury Hitpoints | 3200 | 2800 is the launch value, before the Feb 2026 buff and the v68 build |

### Site speed scale (17)

seemeta and brawlplanet list speeds about 4 % above the table for every brawler (720 shown as 750, 820 as 855). Not a balance change.

| line | live | field | table | note |
|---|---|---|---|---|
| [berry:9](berry.md#L9) | 750 | characters Painter Speed | 720 (2.4 tiles/s) | brawlplanet lists normal-speed brawlers at 750 by site convention, not a balance change |
| [bo:8](bo.md#L8) | 750 | characters BowDude Speed | 720 (2.4 tiles/s) | S1 (seemeta) uses its own ~+4 % speed scale (bibi.md), so likely not a real change |
| [chuck:8](chuck.md#L8) | 800 | characters Conductor Speed | 770 (2.57 tiles/s) | S1 lists 800; may follow the Sep/Nov 2026 reworks after v68, not stated |
| [colette:6](colette.md#L6) | 750 | characters Percenter Speed | 720 (2.4 tiles/s) | seemeta lists 750 for most normal-speed brawlers; likely its own scale, not a change |
| [emz:9](emz.md#L9) | 750 | characters Mummy Speed | 720 (2.4 tiles/s) | seemeta uses its own scale (~+4 %, see El Primo 770 vs 800). |
| [juju:10](juju.md#L10) | 750 | characters Voodoo Speed | 720 (2.4 tiles/s) | seemeta lists every normal brawler at 750 (own scale); Voodoo CanWalkOverWater true also on table |
| [kaze:11](kaze.md#L11) | 855 | characters Geisha Speed | 820 (2.73 tiles/s) | brawlplanet 855 = 820 x 1.043, the same +4 % scale as seemeta; GeishaTransformed Speed 720 matches |
| [larry_lawrie:10](larry_lawrie.md#L10) | 800 | characters Twins Speed | 770 (2.57 tiles/s) | seemeta lists normal brawlers ~30 above the table (own scale); likely not a real change |
| [lou:9](lou.md#L9) | 750 | characters IceDude Speed | 720 (2.4 tiles/s) | seemeta lists 750 for normal-speed brawlers (own scale); likely not a real change |
| [mr_p:9](mr_p.md#L9) | 750 | characters SpawnerDude Speed | 720 (2.4 tiles/s) | seemeta lists 750 for all normal brawlers; its own ~+4 % scale, likely not a real change |
| [nita:11](nita.md#L11) | 750 | characters Shaman Speed | 720 (2.4 tiles/s) | seemeta lists 750 for all normal brawlers; its own ~+4 % scale, likely not a real change |
| [nori:10](nori.md#L10) | 855 | characters KatanaKid Speed | 820 (2.73 tiles/s) | seemeta's own ~+4 % speed scale (820 x 1.04 = 853); likely not a real change |
| [pearl:9](pearl.md#L9) | 750 | characters Cooker Speed | 720 (2.4 tiles/s) | brawlplanet/seemeta list 750 for all normal brawlers; their own ~+4 % scale, likely not a real change |
| [rico:10](rico.md#L10) | 750 | characters TrickshotDude Speed | 720 (2.4 tiles/s) | seemeta lists every normal brawler at 750, likely its own scale, not a patch |
| [sprout:9](sprout.md#L9) | 750 | characters Wally Speed | 720 | seemeta lists every normal brawler at 750; a site scale, not a balance change. |
| [starr_nova:11](starr_nova.md#L11) | 855 | characters MagicalGirl Speed | 820 | Site scale: these sites list normal 720 brawlers as 750; 820 x 750/720 = 854, so likely the same speed. |
| [stu:9](stu.md#L9) | 750 | characters Roller Speed | 720 | seemeta lists every normal brawler at 750; a site scale, not a balance change. |

### Unit or derived value unclear (21)

The live figure is a sum, a derived count or in a unit the field may not use; a measurement would settle them.

| line | live | field | table | note |
|---|---|---|---|---|
| [alli:15](alli.md#L15) | 0.67 tiles | skills StalkerWeaponDash CastingRange | 8 (2.67 tiles) | units of live figure unclear; table range 2.67 tiles, AlwaysCastAtMaxRange true |
| [alli:16](alli.md#L16) | 1 tile | skills StalkerWeaponJump CastingRange | 11 (3.67 tiles) | units of live figure unclear |
| [alli:19](alli.md#L19) | 1970 / 2680 u/s | skills StalkerWeaponDash ChargeSpeed | 4000 (13.3 tiles/s); StalkerWeaponJump ChargeSpeed 9000 | both differ; live units likely not table units |
| [belle:20](belle.md#L20) | 3 tiles | projectiles_logic ElectroSniperProjectile ChainTravelDistance | 15 | units unknown: 15 thirds = 5 tiles, super_audit's x10 = 0.5 tiles; neither gives 3 |
| [bibi:21](bibi.md#L21) | 1.3 s | skills BaseballWeapon ActiveTime | 700 (0.7 s) | MsBetweenAttacks 600; 700+600 = 1300 only as a sum; live text is from 2019 |
| [bibi:46](bibi.md#L46) | 5 s | skills BaseballUlti CastingRange | 120 (40 tiles = 4 s at 3000 u/s) | no lifetime field on the projectile; 4 s is derived from range and speed |
| [bonnie:40](bonnie.md#L40) | 16 s | characters CannonGirlSmall ChargeUltiAutomatically | 3500 | unit unknown; the host's per-4000/s reading (Darryl 132 = 30 s) gives 1.1 s, not 16 s |
| [brock:36](brock.md#L36) | 2.05 s | skills RocketGirlUlti ActiveTime | 1850 | consistent if ~200 ms flight is added; no flight-time field (ConstantFlyTime, Speed 900) |
| [brock:40](brock.md#L40) | 4 waves | cards RocketGirl_overcharge Value / Value3 | 750 ms, 7 rockets (3 volleys in ActiveTime 1850) | 3 volleys derived: first immediate, then every 750 ms inside 1850 ms (hyper.c 192) |
| [brock:46](brock.md#L46) | 4 waves | cards RocketGirl_overcharge Value / Value3 | 750 ms, 7 rockets (3 volleys in ActiveTime 1850) | same as the table row above; volley count derived from Value 750 and ActiveTime 1850 |
| [buzz:21](buzz.md#L21) | 0.9 s | skills RopeDudeWeapon ActiveTime | 750 | MsBetweenAttacks 150, 5 waves; fandom value, date not given |
| [darryl:21](darryl.md#L21) | 0.8 s | skills BarrelBotWeapon ActiveTime | 550 (0.55 s) | ActiveTime 550 + MsBetweenAttacks 250 = 800 would match if the wiki sums them. |
| [el_primo:19](el_primo.md#L19) | 0.85 s | skills LuchadorWeapon ActiveTime | 650 (0.65 s) | Plus Cooldown 50 still 0.7 s. |
| [emz:24](emz.md#L24) | 0.5 s | projectiles_logic MummyProjectile DamagesConstantlyTickDelay | 7 (350 ms at 20 ticks/s) | Unit of the column unconfirmed; needs a measurement. |
| [fang:32](fang.md#L32) | equal to a kick | projectiles_logic KickerDudeProjectile2 UltiChargeChangePercent | 300 (25 % dmg x 3 = 75 % of a kick) | Only if charge scales with damage dealt; unmeasured. |
| [leon:25](leon.md#L25) | 0.55 s | skills NinjaWeapon ActiveTime | 450 | wiki 0.55 s vs ActiveTime 450 ms; MsBetweenAttacks 100, Cooldown 50 |
| [nori:21](nori.md#L21) | 8.33 tiles | skills KatanaKidWeaponRanged MaxCastingRange | 24 (8 tiles) | CastingRange 8 (2.67 tiles) min; seemeta 8.33 = 25, may be its rounding or a later change |
| [penny:19](penny.md#L19) | 4 tiles | projectiles_logic ArtilleryDudeProjectile ChainTravelDistance | 16 (5.33 tiles if thirds) | unit of ChainTravelDistance unproven; S2 is a 2021 source |
| [penny:49](penny.md#L49) | 2 (S1) | cards ArtilleryDude_overcharge Value4 | 5 | Type overcharge_pet_buff_stats; Value4 meaning undecoded, may not be ball count; base turret fires 2 per shot |
| [r_t:37](r_t.md#L37) | 29 % | characters SplitterLegs UniquePropertyValue2 | 30 (UniqueProperty 13) | meaning of UniquePropertyValue2 unproven; 30 vs live 29 % shield |
| [rosa:18](rosa.md#L18) | 1.1 s | skills RosaWeapon ActiveTime | 800 (0.8 s); MsBetweenAttacks 250 | no patch named; live may count windup or recovery beyond ActiveTime |

## Mistakes in the notes the check found

- [Darryl:54](darryl.md#L54): the hypercharge area quoted as "BulletSpin 40"; the row has no 40 (CustomValue 2, BulletExplosionBulletDistance 13, Damage 300, TimeMs 700).
- [El Primo:20](el_primo.md#L20): "no growth column" for the punch; PrimoDefProjectile has ScaleStart 20 -> ScaleEnd 100, so it grows as live says.
- [Grom:42](grom.md#L42): "no ConstantFlyTime flag"; CrossBomberUltiProjectile has ConstantFlyTime=true.
- [Moe:49](moe.md#L49): the drill range given as 5 tiles; DiggerDrillWeapon CastingRange 5 is 1.67 tiles.

Values the notes called "not on card" that the tables do hold (the sim cards carry only some rows): Bibi, El Primo, Rosa
and others' hypercharge rates and buffs (characters OverchargeChargeMul, OverchargeSpeed/Damage/ShieldPercent); Clancy's
stage 3 weapon (CrabWeapon3: Damage 800, Spread 100); Draco's and Jacky's charge from damage taken (ChargeUltiFromDamage
240); Juju's explosion radii and water slow; Kenji's lifesteal (traits SamuraiLifeSteal 35); Grom's 4-way splits and super
knockback; Max's +300 super speed; Lumi's blast radii and root; Willow's 30 % HP hex break; Ziggy's storm duration
(FuryUltiArea MinTimeMs 3000); Tick's 2 s mine fuse (items ClusterMine Value2, not the throw's TriggerWithDelayMs 900).
Each is marked `confirmed` on its line.

## Open questions

- **Spread unit.** Seven sources give exactly half the table Spread (Bibi 150/300, Shade 150/300, Frank and Mina 65/130,
  Emz 40/80, Pam 30/60, Pearl 20/40). gadget_check.py reads Spread as the full fan in degrees, so these count as
  confirmed if the sources quote the half-angle. A sim measurement of one cone would settle it.
- **Hits to charge a super** are formula results over UltiChargeMul / UltiChargeUltiMul; there is no per-hit field. Every
  UltiChargeMul the notes quote matches the table.
- **Card text vs effect.** Glowy's hypercharge text shows 19 % (Mender_overcharge Value) while the applied status is 25 %;
  Otis's hypercharge text says 1 s while SilencerUltiOvercharged lasts 30 ticks (1.5 s). The sim follows the status.
- **Bonnie's landing.** CannonGirlExplosion is Type=Effect (visual only); the 1000 landing damage sits on CannonGirlUlti
  with no radius field, and her return to Clyde has Damage 620 that may never land. The 2.33-tile live radius has no field.
- Some confirmations rest on an inferred unit and say so in their tag (Gigi's component Values as ticks, Gus's
  UniquePropertyValue1 as hits per spirit, Emz's card Value as % of max HP, Surge's ChainTravelDistance in thirds of a tile).
