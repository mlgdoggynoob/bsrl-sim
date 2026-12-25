/* Written by `python -m live_numbers --gen` (bsrl-sim live_numbers.py): the balance changes newer than this build,
 * applied only with NB_LIVE_NUMBERS=1. Do not edit by hand. */
#ifndef LIVE_NUMBERS_GEN_H
#define LIVE_NUMBERS_GEN_H
#define LN_SPEED_LOWHP_PCT 25   /* rico: Robo Retreat speed (%), host, build 35 (11 Nov 2026) */
#ifdef LN_WANT_CELLS
/* table, row, column, line under the named row, build value, live value */
static const struct { const char *table, *row, *col; int line; const char *build, *live; } LN_CELLS[] = {
    {"characters.csv", "Arcade", "UltiChargeMul", 0, "99", "80"},   /* 8_bit: super charge rate (4 Aug 2026) */
    {"skills.csv", "BowDudeWeapon", "Damage", 0, "640", "700"},   /* bo: main attack damage (1 Sep 2026) */
    {"skills.csv", "CrabWeapon1", "RechargeTime", 0, "2000", "1800"},   /* clancy: main attack reload, stage 1 (1 Sep 2026) */
    {"skills.csv", "CrabWeapon2", "RechargeTime", 0, "2000", "1800"},   /* clancy: main attack reload, stage 2 (1 Sep 2026) */
    {"skills.csv", "CrabWeapon3", "RechargeTime", 0, "2000", "1800"},   /* clancy: main attack reload, stage 3 (1 Sep 2026) */
    {"characters.csv", "Crab", "UniquePropertyValue1", 0, "6", "5"},   /* clancy: tokens for stage 2 (1 Sep 2026) */
    {"characters.csv", "Crab", "UniquePropertyValue2", 0, "21", "24"},   /* clancy: tokens for stage 3 (1 Sep 2026) */
    {"characters.csv", "Percenter", "UltiChargeMul", 0, "90", "99"},   /* colette: super charge rate (1 Sep 2026) */
    {"skills.csv", "CrowWeapon", "Damage", 0, "380", "320"},   /* crow: main dagger damage (4 Aug 2026) */
    {"skills.csv", "CrowThrowPoisonDagger", "Damage", 0, "800", "600"},   /* crow: Slowing Toxin gadget damage (4 Aug 2026) */
    {"status_effects_logic.csv", "DragonRiderUltiSpeed", "ShieldPercent", 0, "20", "25"},   /* draco: mounted damage reduction (11 Nov 2026) */
    {"characters.csv", "FleaBigEgg", "AutoAttackBulletsPerShot", 0, "3", "4"},   /* eve: hatchlings per super egg volley (1 Sep 2026) */
    {"characters.csv", "Flea", "UltiChargeUltiMul", 0, "50", "59"},   /* eve: super charge from super (1 Sep 2026) */
    {"characters.csv", "AssaultShotgun", "UltiChargeUltiMul", 0, "88", "70"},   /* griff: super charge from super (1 Sep 2026) */
    {"skills.csv", "AssaultShotgunBonusSkillCoinShower", "BonusSkillCooldown", 0, "15000", "18000"},   /* griff: Coin Shower cooldown (ms) (1 Sep 2026) */
    {"status_effects_logic.csv", "AlternatorProjectileHeal", "Healing", 0, "650", "750"},   /* jae_yong: Party heal per hit (1 Sep 2026) */
    {"status_effects_logic.csv", "AlternatorStarPowerSpeedBoost", "SpeedBoostPercent", 0, "10", "15"},   /* jae_yong: Crowd Goes Mild speed per mate (%) (1 Sep 2026) */
    {"characters.csv", "MechanicTurret", "AutoAttackDamage", 0, "260", "300"},   /* jessie: turret damage (1 Sep 2026) */
    {"characters.csv", "NinjaFake", "AutoAttackDamage", 0, "200", "800"},   /* leon: Clone Projector clone damage (1 Sep 2026) */
    {"characters.csv", "NinjaFake", "AutoAttackRange", 0, "5", "25"},   /* leon: Clone Projector clone range (tiles x 3) (1 Sep 2026) */
    {"accessories.csv", "IceDude_Freeze", "ActiveTicks", 0, "20", "40"},   /* lou: Ice Block duration (ticks) (11 Nov 2026) */
    {"accessories.csv", "IceDude_Freeze", "ShieldTicks", 0, "20", "40"},   /* lou: Ice Block shield (ticks) (11 Nov 2026) */
    {"skills.csv", "MorningstarWeaponRecall", "Damage", 0, "900", "800"},   /* lumi: recall damage (1 Sep 2026) */
    {"cards.csv", "MechaDude_unique", "Value", 0, "40", "30"},   /* meg: Force Field damage reduction (%) (1 Sep 2026) */
    {"characters.csv", "AxeJuggler", "Hitpoints", 0, "3800", "4000"},   /* melodie: health (1 Sep 2026) */
    {"skills.csv", "AxeJugglerWeapon", "Damage", 0, "460", "500"},   /* melodie: shot damage (11 Nov 2026) */
    {"accessories.csv", "AxeJuggler_ProjectileSpeed", "CustomValue1", 0, "25", "35"},   /* melodie: Perfect Pitch note speed (%) (1 Sep 2026) */
    {"accessories.csv", "AxeJuggler_ProjectileSpeed", "CustomValue2", 0, "60", "70"},   /* melodie: Perfect Pitch orbit (%) (1 Sep 2026) */
    {"characters.csv", "KatanaKid", "Hitpoints", 0, "3800", "3500"},   /* nori: health (1 Sep 2026) */
    {"skills.csv", "KatanaKidWeaponSlash", "Damage", 0, "1100", "1000"},   /* nori: slash damage (1 Sep 2026) */
    {"accessories.csv", "KatanaKid_HealFish", "Cooldown", 0, "240", "360"},   /* nori: Sushi Snack cooldown (ticks) (1 Sep 2026) */
    {"skills.csv", "BulletstormWeaponLastShot", "Damage", 0, "1500", "1400"},   /* pierce: last-shot damage (1 Sep 2026) */
    {"projectiles_logic.csv", "SplitterProjectile", "Radius", 0, "50", "58"},   /* r_t: main attack projectile radius (11 Nov 2026) */
    {"character_components_logic.csv", "TrickshotDudeStarPowerNormalAndBuddyComponent", "Values", 2, "35", "25"},   /* rico: Robo Retreat speed (%), table (11 Nov 2026) */
    {"skills.csv", "TrickshotDudeGadgetSkillSplitterShot", "Damage", 0, "980", "900"},   /* rico: Multiball Launcher damage (11 Nov 2026) */
    {"skills.csv", "TrickshotDudeGadgetSkillSpawnContainer", "BonusSkillCooldown", 0, "19000", "22000"},   /* rico: Bouncy Castle cooldown (ms) (11 Nov 2026) */
    {"characters.csv", "Ghost", "Hitpoints", 0, "3700", "3400"},   /* shade: health (11 Nov 2026) */
    {"status_effects_logic.csv", "GhostIncorporeal", "DurationTicks", 0, "120", "80"},   /* shade: super duration (ticks) (11 Nov 2026) */
    {"characters.csv", "Ghost", "UltiChargeMul", 0, "100", "88"},   /* shade: super charge rate (11 Nov 2026) */
    {"characters.csv", "MagicalGirl", "Hitpoints", 0, "4000", "3700"},   /* starr_nova: health (4 Aug 2026) */
    {"skills.csv", "MagicalGirlWeapon", "RechargeTime", 0, "1400", "1600"},   /* starr_nova: attack reload (4 Aug 2026) */
    {"status_effects_logic.csv", "MagicalGirlUltiAttackBuff", "DamageBoostPercent", 0, "5", "4"},   /* starr_nova: Power Level: Maximum per hit (%) (4 Aug 2026) */
    {"characters.csv", "MagicalGirlFlyArea", "HealthPromilleLostPerSecond", 0, "100", "143"},   /* starr_nova: Floaty Time duration (4 Aug 2026) */
    {"status_effects_logic.csv", "DomainOnAreaBuff", "SpeedBoostPercent", 0, "25", "30"},   /* trunk: ant speed boost (%) (16 Sep 2026) */
    {"characters.csv", "Domain", "UltiChargeMul", 0, "70", "75"},   /* trunk: super charge rate (16 Sep 2026) */
    {"skills.csv", "FuryWeapon", "Damage", 0, "950", "1050"},   /* ziggy: main attack damage (11 Nov 2026) */
    {"skills.csv", "FuryWeaponSp", "Damage", 0, "1130", "1124"},   /* ziggy: Great Ziggini critical shot damage (11 Nov 2026) */
    {"characters.csv", "Fury", "UltiChargeMul", 0, "80", "85"},   /* ziggy: super charge rate (1 Sep 2026) */
};
#endif
#endif
