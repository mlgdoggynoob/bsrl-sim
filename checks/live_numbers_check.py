"""Live check of live_numbers.py's switch (NB_LIVE_NUMBERS, engine/native/loader/android_shim.c ln_open). Two boots, the
same battle on super_audit.MAP in each (storm off, every native AI off, solo): the first with the switch off, the second
with it on. One sample of each kind of row, each measured in both boots: off must give the build's number, on the live one.
  1. health: Shade (Ghost), Starr Nova (MagicalGirl), Melodie (AxeJuggler) and Nori (KatanaKid) start at their table
     Hitpoints x the power level's factor (a Shelly's max HP / her 3900);
  2. damage: Bo's volley (BowDudeWeapon, 3 arrows) at a Shelly D ahead takes a whole number of arrows of Damage x2 (640 off,
     700 on) off her;
  3. reload: Clancy's ammo (CrabWeapon1 RechargeTime 2000 off, 1800 on) grows by 1000 per RechargeTime ms (50 ms a tick);
  4. super charge rate: the super charge 8-Bit's volley gains (the same scene in both boots), on / off = his
     UltiChargeMul 80 / 99;
  5. a duration: Griff's Coin Shower gadget (AssaultShotgunBonusSkillCoinShower BonusSkillCooldown 15000 off, 18000 on)
     fires (gad_used) and starts a cooldown (NbeResp gad_cd, ticks) that is (18000 - 15000) / 50 = 60 ticks longer with
     the switch on. The cooldown it shows while the shower runs is 30 ticks under the row's ms / 50 in both boots (270 /
     330) [?] the host's own count (gadget.c), so the check compares the two boots and keeps off within CD_SLACK of 300.
python -m checks.live_numbers_check            python -m checks.live_numbers_check --check   (no host: the judging rules)"""
import os
import numpy as np
from checks import super_audit as SA
from checks import check_scene as CS
from realgame import live_numbers as LN

SEED = 93602300
NAMES = ["BowDude", "ShotgunGirl", "Ghost", "MagicalGirl", "AxeJuggler", "KatanaKid", "Crab", "Arcade", "AssaultShotgun", "ShotgunGirl"]
BO, EN, CLANCY, BIT8, GRIFF, EN2 = 0, 1, 6, 7, 8, 9
HP_OF = {2: "Ghost", 3: "MagicalGirl", 4: "AxeJuggler", 5: "KatanaKid"}
SHELLY_HP = 3900      # ShotgunGirl Hitpoints (no live row)
COIN_SHOWER = "AssaultShotgun_Projectiles"
D = 600               # the target this far ahead (Bo's 3 arrows, 30 degrees of spread, all land at this distance)
WATCH = 30            # ticks watched after a shot
RELOAD_T = 30         # ticks of reload measured, after REST ticks
REST = 12
TICK_MS = 50
TOL_RATE = 0.04       # reload slope (whole ammo a tick: 27 for 27.8) and charge ratio: within 4 %
TOL_CD = 2            # gadget cooldown difference, ticks
CD_SLACK = 40         # off: the cooldown seen within this many ticks under the row's 300
TOL_HP = 2


def cell(row, col, live):
    """the build or live value of a live_numbers row"""
    x = next(x for x in LN.ROWS if x[3] == row and x[4] == col)
    return x[7] if live else x[6]


def judge_hp(maxhp, shelly, live):
    """scene 1: {slot: max HP}, a Shelly's max HP -> [problems]"""
    k = shelly / SHELLY_HP; bad = []
    for i, n in HP_OF.items():
        want = k * cell(n, "Hitpoints", live)
        if abs(maxhp[i] - want) > TOL_HP: bad.append(f"{n} max HP {maxhp[i]} (want {want:.0f})")
    return bad


def judge_damage(loss, live):
    """scene 2: the Shelly's HP loss from one volley -> [problems]: a whole number (1..3) of arrows of Damage x2"""
    a = 2 * cell("BowDudeWeapon", "Damage", live); n = round(loss / a)
    return [] if 1 <= n <= 3 and loss == n * a else [f"volley took {loss} (want 1..3 x {a})"]


def judge_reload(slope, live):
    """scene 3: ammo gained a tick -> [problems]"""
    want = 1000.0 * TICK_MS / cell("CrabWeapon1", "RechargeTime", live)
    return [] if abs(slope - want) <= TOL_RATE * want else [f"reload {slope:.2f} ammo a tick (want {want:.2f})"]


def judge_charge(off, on):
    """scene 4: 8-Bit's super charge gained, off and on -> [problems]: on / off = live / build UltiChargeMul"""
    if not off or not on: return [f"no charge measured (off {off}, on {on})"]
    want = cell("Arcade", "UltiChargeMul", True) / cell("Arcade", "UltiChargeMul", False)
    return [] if abs(on / off - want) <= TOL_RATE * want else [f"charge on / off {on / off:.3f} (want {want:.3f})"]


def judge_fired(m):
    """scene 5, one boot: the gadget is implemented and fired once"""
    return [] if m["kind"] and m["used"] == 1 else [f"Coin Shower kind {m['kind']}, used {m['used']} (want a kind, 1 use)"]


def judge_cd(off, on):
    """scene 5: the largest gad_cd seen after the gadget fired, off and on -> [problems]"""
    c = lambda live: cell("AssaultShotgunBonusSkillCoinShower", "BonusSkillCooldown", live) / TICK_MS
    bad = [] if abs((on - off) - (c(True) - c(False))) <= TOL_CD else [f"cooldown on - off = {on - off} ticks (want {c(True) - c(False):.0f})"]
    return bad + ([] if c(False) - CD_SLACK <= off <= c(False) else [f"cooldown off {off} ticks (want {c(False) - CD_SLACK:.0f}..{c(False):.0f})"])


class Run(CS.Scene):
    def setup(self, spots):
        k, (dx, dy) = lane(spots)
        self.home = CS.home(spots); self.home[k], self.home[0] = self.home[0], self.home[k]
        self.gx, self.gy = spots[k][:2]; self.dx, self.dy = dx, dy; self.fwd = CS.aim_of(dx, dy)

    def at(self, d): return (self.gx + self.dx * d, self.gy + self.dy * d)

    def duel(self, s, t):
        """everyone home, then s at the lane's origin and t D ahead -> the response"""
        self.place(self.home)
        return self.place({s: self.at(0), t: self.at(D)})

    def shot(self, s, t, fire=CS.ATTACK):
        """s fires at t once; WATCH ticks -> (t's HP loss, s's super charge gained, the responses)"""
        r = self.duel(s, t); hp0, sc0 = int(r.pl[t].hp), int(r.pl[s].super_charge); rs = []
        for k in range(WATCH): rs.append(self.step({s: CS.act(fire, self.fwd, 1.0)} if k == 0 else None, 1))
        return hp0 - min(int(x.pl[t].hp) for x in rs), int(rs[-1].pl[s].super_charge) - sc0, rs


def lane(spots):
    for k, dirs in sorted(SA.track_spots(spots, D).items()): return k, dirs[0]
    raise RuntimeError("no spot with a lane clear of the track")


def measure(inst, seed, spots):
    """one boot's numbers: {hp: {slot: max HP}, shelly, loss, slope, charge, cd, kind}"""
    from realgame import env_v5 as E
    cs = [c for c in E.gadget_cards().get("AssaultShotgun", []) if SA.data_name(c) == COIN_SHOWER or _card_name(c) == COIN_SHOWER]
    gad = [0] * CS.PLAYERS; gad[GRIFF] = cs[0]
    CS.new_battle(inst, seed, NAMES, teams=False, gadget=gad)
    R = Run(inst); r = R.step(ticks=CS.SETTLE); R.setup(spots)
    out = {"hp": {i: int(r.pl[i].max_hp) for i in HP_OF}, "shelly": int(r.pl[EN].max_hp)}
    out["loss"], _, _ = R.shot(BO, EN)
    # reload: two shots away from everyone, REST ticks, then the ammo's slope over RELOAD_T ticks
    R.duel(CLANCY, EN2); back = (R.fwd + 180) % 360
    for k in range(2):
        R.step({CLANCY: CS.act(CS.ATTACK, back, 1.0)}, 1); R.step(ticks=10)
    for _ in range(REST): r = R.step(ticks=1)
    a0 = int(r.pl[CLANCY].ammo)
    for _ in range(RELOAD_T): r = R.step(ticks=1)
    out["slope"] = (int(r.pl[CLANCY].ammo) - a0) / RELOAD_T; out["ammo"] = (a0, int(r.pl[CLANCY].ammo))
    _, out["charge"], _ = R.shot(BIT8, EN2)
    u0 = int(R.duel(GRIFF, EN).gad_used[GRIFF])
    _, _, rs = R.shot(GRIFF, EN, fire=CS.GADGET)
    tr = [int(x.gad_cd[GRIFF]) for x in rs]; out["cd_trace"] = tr[:4] + tr[-2:]
    out["cd"] = max(tr); out["kind"] = int(rs[-1].gad_kind[GRIFF]); out["used"] = int(rs[-1].gad_used[GRIFF]) - u0
    return out


def _card_name(c):
    from nbpc import diversity as D
    rows = [r for r in D._rows("cards.csv") if r[next(iter(r))]]
    return rows[c % 1000000]["Name"]


def judge(m, live):
    tag = "on " if live else "off"
    return {f"{tag}: health": judge_hp(m["hp"], m["shelly"], live), f"{tag}: Bo's damage": judge_damage(m["loss"], live),
            f"{tag}: Clancy's reload": judge_reload(m["slope"], live), f"{tag}: Coin Shower fires": judge_fired(m)}


def _check():
    k = 2.0; hp = lambda live: {i: int(k * cell(n, "Hitpoints", live)) for i, n in HP_OF.items()}
    assert judge_hp(hp(False), 7800, False) == [] and judge_hp(hp(True), 7800, True) == [] and judge_hp(hp(False), 7800, True)
    assert judge_damage(3 * 1280, False) == [] and judge_damage(2 * 1400, True) == [] and judge_damage(3 * 1280, True) and judge_damage(0, False)
    assert judge_reload(25.0, False) == [] and judge_reload(27.8, True) == [] and judge_reload(25.0, True)
    assert judge_charge(2016, 1632) == [] and judge_charge(1.0, 1.0) and judge_charge(0, 1.0)
    assert judge_cd(270, 330) == [] and judge_cd(300, 360) == [] and judge_cd(300, 300) and judge_cd(200, 260)
    assert judge_fired({"kind": 5, "used": 1}) == [] and judge_fired({"kind": 0, "used": 1}) and judge_fired({"kind": 5, "used": 0})
    assert {x[3] for x in LN.ROWS} >= set(HP_OF.values()) | {"BowDudeWeapon", "CrabWeapon1", "Arcade", "AssaultShotgunBonusSkillCoinShower"}
    print("live_numbers_check --check ok")


def main():
    a = CS.args(__doc__)
    if a.check: return _check()
    spots = SA.find_spots(SA.MAP); res, fails = {}, {}
    old = os.environ.get(LN.ENV)
    try:
        for live in (False, True):
            os.environ[LN.ENV] = "1" if live else "0"
            inst, secs = CS.boot("livenums", a.host_args)
            print("live_numbers_check: switch %s, host ready in %.0f s" % ("on" if live else "off", secs), flush=True)
            try:
                res[live] = m = measure(inst, SEED + a.seed, spots)
            finally:
                inst.close()
            print("live_numbers_check: switch %s: %s" % ("on" if live else "off", m), flush=True)
            fails.update(judge(m, live))
    finally:
        if old is None: os.environ.pop(LN.ENV, None)
        else: os.environ[LN.ENV] = old
    fails["super charge rate (8-Bit, on / off)"] = judge_charge(res[False]["charge"], res[True]["charge"])
    fails["a duration (Coin Shower cooldown, on - off)"] = judge_cd(res[False]["cd"], res[True]["cd"])
    CS.report(fails, "live_numbers_check")


if __name__ == "__main__":
    main()
