"""Balance changes newer than the game build (bsrl-sim #113 part 3), behind one switch that is off by default.

The host runs build 68.278.1's libg and tables (about early Aug 2026). The rows below are the changes that official patch
notes published after that build confirm (4 Aug, 1 Sep, 16 Sep and 11 Nov 2026), each with its build value and its live
value. With the switch off (the default) nothing changes anywhere: the host and every Python reader see the build tables.

Switch: `NB_LIVE_NUMBERS=1` in the environment; a host boot inherits it.
- the host (engine/native/loader/android_shim.c, where libg opens its csv_logic tables): each table that has rows here is
  served with those cells changed. The rows reach C through `live_numbers_gen.h`, written by `python -m realgame.live_numbers --gen`;
- `CODE` rows: a number the host keeps in its own code (starfx.c), read through the same header and switch;
- Python: nbpc.diversity._rows applies the same cells (`apply`), so roles.facts, desc_values, super_audit and the checks
  see the live values. The observation's brawler identity (obs_v5._tables, brawler_stats) always reads the build tables
  (`live=False`), so the observation is the same with the switch on or off.

A row: (brawler, what, table, row, column, line, build, live, source). `line` counts the unnamed lines under a named row
(character_components_logic.csv arrays; 0 = the named line). A percent change keeps its formula in the comment beside it
(rounded half up). What the notes change but no table cell here holds with certainty is in `NOT_DONE`, with the reason.

    python -m realgame.live_numbers           # self-check: every row's build value is the current table's (a newer game build
                                     # shows which rows are now moot), the header is current, the switch applies them
    python -m realgame.live_numbers --gen     # write engine/native/loader/live_numbers_gen.h
    python -m realgame.live_numbers --list    # the rows and the rows not done
"""
import os, re, sys

ENV = "NB_LIVE_NUMBERS"
HEADER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine", "native", "loader", "live_numbers_gen.h")
AUG4, SEP1, SEP16, NOV11 = "4 Aug 2026", "1 Sep 2026", "16 Sep 2026", "11 Nov 2026"
CH, SK, PL, ST, AC, CA, CO = ("characters.csv", "skills.csv", "projectiles_logic.csv", "status_effects_logic.csv",
                              "accessories.csv", "cards.csv", "character_components_logic.csv")

ROWS = [
    ("8_bit", "super charge rate", CH, "Arcade", "UltiChargeMul", 0, 99, 80, AUG4),
    ("bo", "main attack damage", SK, "BowDudeWeapon", "Damage", 0, 640, 700, SEP1),
    ("clancy", "main attack reload, stage 1", SK, "CrabWeapon1", "RechargeTime", 0, 2000, 1800, SEP1),
    ("clancy", "main attack reload, stage 2", SK, "CrabWeapon2", "RechargeTime", 0, 2000, 1800, SEP1),
    ("clancy", "main attack reload, stage 3", SK, "CrabWeapon3", "RechargeTime", 0, 2000, 1800, SEP1),
    ("clancy", "tokens for stage 2", CH, "Crab", "UniquePropertyValue1", 0, 6, 5, SEP1),    # superfix_cc.c crab_stage
    ("clancy", "tokens for stage 3", CH, "Crab", "UniquePropertyValue2", 0, 21, 24, SEP1),
    ("colette", "super charge rate", CH, "Percenter", "UltiChargeMul", 0, 90, 99, SEP1),   # +10 %: 90 x 1.10 = 99
    ("crow", "main dagger damage", SK, "CrowWeapon", "Damage", 0, 380, 320, AUG4),
    ("crow", "Slowing Toxin gadget damage", SK, "CrowThrowPoisonDagger", "Damage", 0, 800, 600, AUG4),
    ("draco", "mounted damage reduction", ST, "DragonRiderUltiSpeed", "ShieldPercent", 0, 20, 25, NOV11),
    ("eve", "hatchlings per super egg volley", CH, "FleaBigEgg", "AutoAttackBulletsPerShot", 0, 3, 4, SEP1),
    ("eve", "super charge from super", CH, "Flea", "UltiChargeUltiMul", 0, 50, 59, SEP1),   # +17 %: 50 x 1.17 = 58.5 -> 59
    ("griff", "super charge from super", CH, "AssaultShotgun", "UltiChargeUltiMul", 0, 88, 70, SEP1),
    ("griff", "Coin Shower cooldown (ms)", SK, "AssaultShotgunBonusSkillCoinShower", "BonusSkillCooldown", 0, 15000, 18000, SEP1),
    ("jae_yong", "Party heal per hit", ST, "AlternatorProjectileHeal", "Healing", 0, 650, 750, SEP1),
    ("jae_yong", "Crowd Goes Mild speed per mate (%)", ST, "AlternatorStarPowerSpeedBoost", "SpeedBoostPercent", 0, 10, 15, SEP1),
    ("jessie", "turret damage", CH, "MechanicTurret", "AutoAttackDamage", 0, 260, 300, SEP1),
    ("leon", "Clone Projector clone damage", CH, "NinjaFake", "AutoAttackDamage", 0, 200, 800, SEP1),
    ("leon", "Clone Projector clone range (tiles x 3)", CH, "NinjaFake", "AutoAttackRange", 0, 5, 25, SEP1),
    ("lou", "Ice Block duration (ticks)", AC, "IceDude_Freeze", "ActiveTicks", 0, 20, 40, NOV11),   # 1 s -> 2 s
    ("lou", "Ice Block shield (ticks)", AC, "IceDude_Freeze", "ShieldTicks", 0, 20, 40, NOV11),
    ("lumi", "recall damage", SK, "MorningstarWeaponRecall", "Damage", 0, 900, 800, SEP1),
    ("meg", "Force Field damage reduction (%)", CA, "MechaDude_unique", "Value", 0, 40, 30, SEP1),
    ("melodie", "health", CH, "AxeJuggler", "Hitpoints", 0, 3800, 4000, SEP1),
    ("melodie", "shot damage", SK, "AxeJugglerWeapon", "Damage", 0, 460, 500, NOV11),
    ("melodie", "Perfect Pitch note speed (%)", AC, "AxeJuggler_ProjectileSpeed", "CustomValue1", 0, 25, 35, SEP1),
    ("melodie", "Perfect Pitch orbit (%)", AC, "AxeJuggler_ProjectileSpeed", "CustomValue2", 0, 60, 70, SEP1),
    ("nori", "health", CH, "KatanaKid", "Hitpoints", 0, 3800, 3500, SEP1),
    ("nori", "slash damage", SK, "KatanaKidWeaponSlash", "Damage", 0, 1100, 1000, SEP1),
    ("nori", "Sushi Snack cooldown (ticks)", AC, "KatanaKid_HealFish", "Cooldown", 0, 240, 360, SEP1),   # 12 s -> 18 s
    ("pierce", "last-shot damage", SK, "BulletstormWeaponLastShot", "Damage", 0, 1500, 1400, SEP1),
    ("r_t", "main attack projectile radius", PL, "SplitterProjectile", "Radius", 0, 50, 58, NOV11),   # +15 %: 57.5 -> 58
    ("rico", "Robo Retreat speed (%), table", CO, "TrickshotDudeStarPowerNormalAndBuddyComponent", "Values", 2, 35, 25, NOV11),
    ("rico", "Multiball Launcher damage", SK, "TrickshotDudeGadgetSkillSplitterShot", "Damage", 0, 980, 900, NOV11),
    ("rico", "Bouncy Castle cooldown (ms)", SK, "TrickshotDudeGadgetSkillSpawnContainer", "BonusSkillCooldown", 0, 19000, 22000, NOV11),
    ("shade", "health", CH, "Ghost", "Hitpoints", 0, 3700, 3400, NOV11),
    ("shade", "super duration (ticks)", ST, "GhostIncorporeal", "DurationTicks", 0, 120, 80, NOV11),   # 6 s -> 4 s
    ("shade", "super charge rate", CH, "Ghost", "UltiChargeMul", 0, 100, 88, NOV11),   # -12 %: 100 x 0.88 = 88
    ("starr_nova", "health", CH, "MagicalGirl", "Hitpoints", 0, 4000, 3700, AUG4),
    ("starr_nova", "attack reload", SK, "MagicalGirlWeapon", "RechargeTime", 0, 1400, 1600, AUG4),
    ("starr_nova", "Power Level: Maximum per hit (%)", ST, "MagicalGirlUltiAttackBuff", "DamageBoostPercent", 0, 5, 4, AUG4),
    ("starr_nova", "Floaty Time duration", CH, "MagicalGirlFlyArea", "HealthPromilleLostPerSecond", 0, 100, 143, AUG4),
    #                                       10 s -> 7 s: the area's HP drains 1000 promille in 1000 / 100 s; 1000 / 7 = 142.9 -> 143
    ("trunk", "ant speed boost (%)", ST, "DomainOnAreaBuff", "SpeedBoostPercent", 0, 25, 30, SEP16),
    ("trunk", "super charge rate", CH, "Domain", "UltiChargeMul", 0, 70, 75, SEP16),
    ("ziggy", "main attack damage", SK, "FuryWeapon", "Damage", 0, 950, 1050, NOV11),
    ("ziggy", "Great Ziggini critical shot damage", SK, "FuryWeaponSp", "Damage", 0, 1130, 1124, NOV11),
    #                                       +7 % on the new 1050: 1050 x 1.07 = 1123.5 -> 1124 (build: 950 x 1.19 = 1130)
    ("ziggy", "super charge rate", CH, "Fury", "UltiChargeMul", 0, 80, 85, SEP1),   # +6 %: 80 x 1.06 = 84.8 -> 85
]

# numbers in the host's own code: (brawler, what, file, C macro the header defines, build, live, source)
CODE = [
    ("rico", "Robo Retreat speed (%), host", "starfx.c", "LN_SPEED_LOWHP_PCT", 35, 25, NOV11),   # starfx.c SPEED_LOWHP_PCT
]

NOT_DONE = [
    ("draco", "dragon flame damage", "a rework (card 1120 -> 1620, 'more consistent'): no per-tick number to set"),
    ("gale", "North Wind Wall gadget", "not in the build's tables (a new gadget)"),
    ("griff", "Piggy Bank radius", "r800 was measured (issue64); no table cell holds it"),
    ("kenji", "no heal from hitting shields", "a bug fix in server code, not a number"),
    ("kenji", "super dash cut by walls", "a bug fix, not a number"),
    ("lola", "Ego move speed / Ego stops at walls", "behaviour of the build's code (bug fixes); no number"),
    ("lou", "Avalanche gadget (replaces Cryo Syrup)", "a new gadget, not in the build's tables"),
    ("mandy", "Focus in the base kit; Caramelize / Cookie Crumbs rework", "reworks of her kit and gadgets"),
    ("melodie", "orbiting note damage 1000", "the note's row is unknown"),
    ("melodie", "Perfect Pitch 10 s", "the build's 14 s is the cooldown (280 ticks) and its text says 5 s: which one became 10 s is unclear"),
    ("melodie", "super charges kept on death", "a game rule, not a table number"),
    ("mr_p", "Porter Reinforcements 26 s, uses ammo", "the build's SpawnerDude_ExtraPorter Cooldown is 340 ticks (17 s), not the notes' 22 s: the cell is not certain; ammo use is code"),
    ("nita", "hypercharged bear speed as a percentage", "behaviour of the hypercharge code"),
    ("nori", "hypercharge", "none in the build's tables"),
    ("nori", "max charge time +25 %", "component Brawler_KatanaKid Values 10 / 4, unit unknown"),
    ("nori", "damage per fish 3 %", "not in a column (server code)"),
    ("shade", "super charge -15 % near enemies, -13 % trait", "trait numbers with no known cell; only the -12 % rate is done"),
    ("shade", "Jump Scare rework", "a rework (a short jump that fears); the build's gadget is a slow area"),
    ("starr_nova", "Power Level: Maximum cap 20 %", "the build's 30 % cap is not in a known cell; only the per-hit 4 % is done"),
]


def on():
    """the switch (NB_LIVE_NUMBERS=1)"""
    return os.environ.get(ENV) == "1"


def cells(table):
    """[(row, line, column, live)] of a table"""
    return [(r, ln, c, lv) for _, _, t, r, c, ln, _, lv, _ in ROWS if t == table]


def apply(table, rows):
    """a table's rows (nbpc.diversity._rows dicts, the 2 header lines dropped) with the live cells set, in place -> rows.
    A row name that is missing is skipped (the self-check reports it)."""
    want = cells(table)
    if not want: return rows
    first = {}
    for i, r in enumerate(rows):
        n = r[next(iter(r))] if r else ""
        if n and n not in first: first[n] = i
    for row, ln, col, lv in want:
        i = first.get(row)
        if i is not None and i + ln < len(rows) and col in rows[i + ln]: rows[i + ln][col] = str(lv)
    return rows


def header():
    """the C header the host includes (android_shim.c: LN_CELLS; starfx.c: the CODE macros)"""
    # the first line names the command of before the move into realgame/: another text would make setup.sh rebuild the host
    out = ["/* Written by `python -m live_numbers --gen` (bsrl-sim live_numbers.py): the balance changes newer than this build,",
           " * applied only with NB_LIVE_NUMBERS=1. Do not edit by hand. */",
           "#ifndef LIVE_NUMBERS_GEN_H", "#define LIVE_NUMBERS_GEN_H"]
    for b, w, f, m, bv, lv, src in CODE:
        out.append("#define %s %d   /* %s: %s, build %d (%s) */" % (m, lv, b, w, bv, src))
    out += ["#ifdef LN_WANT_CELLS", "/* table, row, column, line under the named row, build value, live value */",
            "static const struct { const char *table, *row, *col; int line; const char *build, *live; } LN_CELLS[] = {"]
    for b, w, t, r, c, ln, bv, lv, src in ROWS:
        out.append('    {"%s", "%s", "%s", %d, "%d", "%d"},   /* %s: %s (%s) */' % (t, r, c, ln, bv, lv, b, w, src))
    out += ["};", "#endif", "#endif", ""]
    return "\n".join(out)


def build_rows(table):
    """a table's build rows (the switch ignored)"""
    from nbpc import diversity as D
    return D._rows(table, live=False)


def moot():
    """[(row of ROWS / CODE, what the build has now)] whose build value is not the current one"""
    out, cache = [], {}
    for x in ROWS:
        b, w, t, r, c, ln, bv, lv, src = x
        rows = cache.setdefault(t, build_rows(t)); i = next((k for k, y in enumerate(rows) if y and y[next(iter(y))] == r), None)
        have = None if i is None or i + ln >= len(rows) else rows[i + ln].get(c)
        if have != str(bv): out.append((x, have))
    for x in CODE:
        src = open(os.path.join(os.path.dirname(HEADER), x[2])).read()
        m = re.search(r"#define SPEED_LOWHP_PCT\s+\(?\s*live_numbers_on\(\)\s*\?\s*%s\s*:\s*(\d+)" % x[3], src)
        if not m or int(m.group(1)) != x[4]: out.append((x, m.group(1) if m else None))
    return out


def _check():
    import tempfile
    # apply: named rows, a line under a named row, a missing row skipped, other tables untouched
    rows = [{"Name": "A", "V": "1", "W": "x"}, {"Name": "", "V": "2", "W": ""}, {"Name": "B", "V": "3", "W": ""}]
    saved = list(ROWS)
    try:
        ROWS[:] = [("t", "w", "x.csv", "A", "V", 1, 2, 7, "d"), ("t", "w", "x.csv", "B", "V", 0, 3, 9, "d"), ("t", "w", "x.csv", "Z", "V", 0, 1, 1, "d")]
        apply("x.csv", rows); assert [r["V"] for r in rows] == ["1", "7", "9"] and rows[0]["W"] == "x"
        assert apply("y.csv", [{"Name": "A", "V": "1"}]) == [{"Name": "A", "V": "1"}]
    finally:
        ROWS[:] = saved
    # the data: one row per cell, sources set, every row's build != live
    keys = [(t, r, c, ln) for _, _, t, r, c, ln, _, _, _ in ROWS]
    assert len(keys) == len(set(keys)), "a cell twice"
    assert all(bv != lv and src for *_, bv, lv, src in ROWS) and all(bv != lv for *_, bv, lv, _ in CODE)
    # the header is current
    assert open(HEADER).read() == header(), "engine/native/loader/live_numbers_gen.h is stale: python -m realgame.live_numbers --gen"
    # the build values are the tables' (needs the game tables)
    from nbpc import diversity as D
    if not os.path.isdir(os.path.join(D.ASSETS, "csv_logic")):
        print("live_numbers: no game tables, build values not checked"); print("live_numbers ok (%d cells, %d code)" % (len(ROWS), len(CODE))); return
    bad = moot()
    for x, have in bad: print("moot: %s %s: build %s, table now %s" % (x[0], x[1], x[-3] if len(x) == 9 else x[4], have))
    assert not bad, "%d rows no longer match the build (moot rows: drop them)" % len(bad)
    # the switch: off = build, on = live, through nbpc.diversity (the readers' path); the observation's identity stays
    old = os.environ.get(ENV)
    try:
        os.environ[ENV] = "0"; off = {t: D._rows(t) for t in {x[2] for x in ROWS}}
        os.environ[ENV] = "1"; lv = {t: D._rows(t) for t in off}
        for b, w, t, r, c, ln, bv, lvv, _ in ROWS:
            i = next(k for k, y in enumerate(off[t]) if y[next(iter(y))] == r)
            assert off[t][i + ln][c] == str(bv) and lv[t][i + ln][c] == str(lvv), (b, w)
        assert D.table("characters.csv", live=True)["Ghost"][1]["Hitpoints"] == "3400" and D.table("characters.csv", live=False)["Ghost"][1]["Hitpoints"] == "3700"
        from realgame import obs_v5 as O
        assert O.brawler_stats.__wrapped__("Ghost")[8] == 3700 / 10000.0   # identity: build HP with the switch on
    finally:
        if old is None: os.environ.pop(ENV, None)
        else: os.environ[ENV] = old
    print("live_numbers ok (%d cells, %d code, %d not done; build values match the tables)" % (len(ROWS), len(CODE), len(NOT_DONE)))


def main():
    a = sys.argv[1:]
    if a == ["--gen"]:
        open(HEADER, "w").write(header()); print("wrote", HEADER); return
    if a == ["--list"]:
        for b, w, t, r, c, ln, bv, lv, src in ROWS: print("%-10s %-42s %s %s.%s%s: %d -> %d (%s)" % (b, w, t, r, c, "[%d]" % ln if ln else "", bv, lv, src))
        for b, w, f, m, bv, lv, src in CODE: print("%-10s %-42s %s %s: %d -> %d (%s)" % (b, w, f, m, bv, lv, src))
        for b, w, why in NOT_DONE: print("not done: %s, %s: %s" % (b, w, why))
        return
    if a: sys.exit(__doc__)
    _check()


if __name__ == "__main__":
    main()
