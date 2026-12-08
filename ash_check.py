"""Live check of Ash's Rage (Knight, bsrl-sim #113; superfix_status.c superfix_rage_*: the meter's fill and its damage and
speed are server code, compiled out of the client). One boot, one battle on super_audit.MAP (storm off, every native AI
off), Ash (player 0) against Shelly targets (super_audit.FILLER), one at a time in front of him on an open lane:
  1. no Rage: his wave deals its table damage W0 (KnightWeapon Damage 800, x the power level), he walks at his base 720;
  2. Rage from his hits: over HITS waves, each on one Shelly, the damage climbs W0 -> 1.5 W0 -> 2 W0 (KnightProjectile2 / 3
     DamagePercentStart 150 / 200, by libg's level min(2, 3 x Rage / max)) and never goes above 2 W0;
  3. speed: then, at full Rage, he walks RAGE_SPEED x 2 u/s faster than in 1;
  4. decay: after IDLE ticks out of combat (libg's own decay: 3 a tick once 21 ticks pass without a gain) his wave is
     back to W0;
  5. damage taken: a Shelly shoots him point blank SHOTS times: his next wave is scaled by the level that the HP he lost
     gives (RAGE_TAKEN_PCT % of his max HP fills the bar);
  6. (after another decay) his super's rats blast a Shelly: his next wave deals at least 1.5 W0.
Numbers with [?] in superfix_status.c (RAGE_HIT, RAGE_RAT, RAGE_TAKEN_PCT, RAGE_SPEED) are single-source guesses; the
scenes judge their effect with slack where a guess sets it.
python -m ash_check            python -m ash_check --check   (no host: the judging rules)"""
import argparse, sys, time
import numpy as np
import super_audit as SA
import charge_check as CC
from bolt_check import find_lane, DIRS

TILE = SA.TILE
BASE = 720                 # characters.csv Knight Speed
W_PCT = (100, 150, 200)    # KnightProjectile1 / 2 / 3 damage % by Rage level
RAGE_MAX = 1000            # his bar's max (bar_fix.c type 8)
RAGE_SPEED = 50            # u/s per level (superfix_status.c RAGE_SPEED, [?])
RAGE_TAKEN_PCT = 125       # % of max HP taken for a full bar (superfix_status.c, [?])
TOL = 3                    # HP slack for integer rounding
SPD_TOL = 30               # u/s slack on a speed difference (one 2-tick step of 50 ms is 72 u at base)
BASE_TOL = 0.08           # 1: the walked speed within this fraction of BASE (a 1 s walk reads ~5 % high: one tick of lead)
EDGE = 60                  # 5: a Rage this close to a level's edge accepts either level (decay, rounding)
LANE = 10                  # open tiles in a row: Ash at 0, the target at TGT_AT, room to walk 1 s
TGT_AT = 2.0               # tiles ahead of Ash his target stands (his wave reaches 4.67)
HITS = 8                   # 2: waves (8 x 145 > 1000: a full bar)
WALK = 10                  # 1, 3: steps of 2 ticks walked (1 s)
IDLE = 400                 # 4, 6: ticks idle (the bar empties in 21 + 1000 / 3 = 354)
SHOTS = 3                  # 5: Shelly's shots
NAMES = ["Knight"] + [SA.FILLER] * 9


def level(rage):
    """libg's Rage level (the encode 0xb36fcc): min(2, 3 x value / max)"""
    return max(0, min(2, 3 * int(rage) // RAGE_MAX))


def near(v, want, tol=TOL):
    return abs(v - want) <= tol


def judge_base(w, w0, spd):
    """1: the first wave's damage w (want w0), the walked speed (want BASE)"""
    bad = []
    if not near(w, w0): bad.append(f"wave {w} (want {w0})")
    if abs(spd - BASE) > BASE_TOL * BASE: bad.append(f"speed {spd:.0f} u/s (want {BASE})")
    return bad


def judge_climb(ws, w0):
    """2: the waves' damage in order -> [problems]: starts at w0, reaches 1.5 w0 then 2 w0, never falls, never above"""
    bad = []; lv = [W_PCT.index(p) if p in W_PCT else -1 for p in [round(100 * w / w0) if w0 else 0 for w in ws]]
    if any(not any(near(w, w0 * p // 100) for p in W_PCT) for w in ws): bad.append(f"waves {ws} not all W0 x {W_PCT} %")
    if not ws or not near(ws[0], w0): bad.append(f"first wave {ws[:1]} (want {w0})")
    if 1 not in lv: bad.append("never 1.5 x W0")
    if 2 not in lv: bad.append("never 2 x W0")
    kn = [l for l in lv if l >= 0]
    if any(b < a for a, b in zip(kn, kn[1:])): bad.append(f"levels fell: {lv}")
    return bad


def judge_speed(spd, spd0):
    """3: walked speed at full Rage vs in 1"""
    want = spd0 + 2 * RAGE_SPEED
    return [] if abs(spd - want) <= SPD_TOL else [f"speed {spd:.0f} u/s at full Rage (want {want:.0f} = {spd0:.0f} + {2 * RAGE_SPEED})"]


def judge_decay(w, w0):
    return [] if near(w, w0) else [f"wave {w} after {IDLE} idle ticks (want {w0}: the bar empties)"]


def judge_taken(w, w0, taken, max_hp):
    """5: his wave w after taking `taken` HP (of max_hp): scaled by the level the gain gives (either level near an edge)"""
    rage = min(RAGE_MAX, taken * RAGE_MAX * 100 // (max_hp * RAGE_TAKEN_PCT)) if max_hp else 0
    ok = {level(rage), level(rage - EDGE), level(rage + EDGE)}
    if taken <= 0: return [f"he took no damage ({taken})"]
    if not any(near(w, w0 * W_PCT[l] // 100) for l in ok):
        return [f"wave {w} after taking {taken} HP (Rage ~{rage}: want {[w0 * W_PCT[l] // 100 for l in sorted(ok)]})"]
    return []


def judge_rats(w, w0, rat_dmg):
    bad = []
    if rat_dmg <= 0: bad.append("the rats dealt nothing")
    if w < w0 * W_PCT[1] // 100 - TOL: bad.append(f"wave {w} after the rats (want >= {w0 * W_PCT[1] // 100})")
    return bad


class Ash(CC.Run):
    def wave(self, aim, t):
        """Ash's main attack once he has a bar of ammo -> the HP Shelly t lost over 16 ticks"""
        r = self.step()
        for _ in range(60):
            if r.pl[0].ammo >= 1000: break
            r = self.step()
        h0 = r.pl[t].hp; r = self.step({0: (-1, 1, aim, 0.5)}, 1); low = h0
        for _ in range(8): r = self.step(); low = min(low, r.pl[t].hp)
        return h0 - low

    def walk(self, md, along):
        """WALK steps along the lane -> speed in u/s"""
        r = self.step(); x0 = along(r.pl[0])
        for _ in range(WALK): r = self.step({0: (md, 0, 0.0, 0.0)})
        return (along(r.pl[0]) - x0) / (WALK * 0.1)

    def rest(self, n):
        for _ in range(n // 2): r = self.step()
        return r


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="self-check of the judging (no host)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--host-args", default="", help="extra game host arguments")
    a = ap.parse_args()
    if a.check: return _check()
    from nbpc import diversity as D
    from nbpc.instance import Instance
    g = CC.grid(); spots = SA.find_spots(SA.MAP)
    lane = find_lane(g, n=LANE, avoid=[(int(sx // TILE), int(sy // TILE)) for sx, sy, _ in spots[1:]])
    if not lane: sys.exit(f"{SA.MAP}: no open lane of {LANE} tiles")
    x0, y0, dx, dy = lane; md = DIRS[(dx, dy)]; aim = float(np.degrees(np.arctan2(dy, dx)))
    at = lambda k: ((x0 + 0.5 + k * dx) * TILE, (y0 + 0.5 + k * dy) * TILE)
    along = lambda p: (p.x - (x0 + 0.5) * TILE) * dx + (p.y - (y0 + 0.5) * TILE) * dy
    park = {i: spots[i][:2] for i in range(1, 10)}
    inst = Instance(0, tag="ash", extra_args=a.host_args.split()); t0 = time.time(); inst.start(); inst.wait_ready()
    print("ash_check: host ready in %.0f s, lane %s" % (time.time() - t0, lane), flush=True)
    fails = {}
    try:
        inst.reset(93800000 + a.seed, gas=0, flags=0, native_mask=0, obs_mask=0, div=D.make_div(location=SA.MAP, chr=NAMES))
        R = Ash(inst); R.step(ticks=10)
        r = R.place({**park, 0: at(0)}); max_hp = r.pl[0].max_hp; w0 = 800 * max_hp // 5900   # KnightWeapon Damage x power
        tgt = [1]
        def target():   # the next Shelly in front of Ash (the last one back to its spot): a full-HP target each wave
            i = tgt[0]; tgt[0] = tgt[0] % 6 + 1; R.place({**park, 0: at(0), i: at(TGT_AT)}); return i

        # 1. no Rage
        spd0 = R.walk(md, along); R.place({**park, 0: at(0)})
        w = R.wave(aim, target())
        print(f"ash_check: no Rage: wave {w} (W0 {w0}, max HP {max_hp}), walk {spd0:.0f} u/s", flush=True)
        fails["no Rage: W0, base speed"] = judge_base(w, w0, spd0)

        # 2. Rage from his hits
        ws = [w]
        for _ in range(HITS - 1): ws.append(R.wave(aim, target()))
        print(f"ash_check: hits: waves {ws}", flush=True)
        fails["Rage from hits: 1.5 then 2 x W0"] = judge_climb(ws, w0)

        # 3. speed at full Rage (one more wave first: the bar full, the decay timer fresh)
        R.wave(aim, target()); R.place({**park, 0: at(0)}); spd = R.walk(md, along)
        print(f"ash_check: full Rage: walk {spd:.0f} u/s (base {spd0:.0f})", flush=True)
        fails["full Rage: faster"] = judge_speed(spd, spd0)

        # 4. decay
        R.rest(IDLE); w = R.wave(aim, target())
        print(f"ash_check: after {IDLE} idle ticks: wave {w}", flush=True)
        fails["decay out of combat"] = judge_decay(w, w0)

        # 5. damage taken: Shelly 9 shoots him point blank (his own wave in 4 is over: decay first)
        R.rest(IDLE); r = R.place({**park, 0: at(0), 9: at(1)}); h0 = r.pl[0].hp
        for _ in range(SHOTS):
            for _ in range(30):
                if r.pl[9].ammo >= 1000: break
                r = R.step()
            r = R.step({9: (-1, 1, (aim + 180) % 360, 0.5)}, 1)
            for _ in range(5): r = R.step()
        taken = h0 - r.pl[0].hp; R.place({**park, 0: at(0), 1: at(TGT_AT)}); w = R.wave(aim, 1)
        print(f"ash_check: took {taken} HP of {max_hp}: wave {w}", flush=True)
        fails["Rage from damage taken"] = judge_taken(w, w0, taken, max_hp)

        # 6. rats
        R.rest(IDLE); r = R.place({**park, 0: at(0), 2: at(4)}); h0 = r.pl[2].hp
        r = R.fire(0, aim, 0.5, watch=80); rat = h0 - r.pl[2].hp
        R.place({**park, 0: at(0), 3: at(TGT_AT)}); w = R.wave(aim, 3)
        print(f"ash_check: rats dealt {rat}: wave {w}", flush=True)
        fails["Rage from his rats"] = judge_rats(w, w0, rat)
    finally:
        inst.close()
    bad = 0
    for k, v in fails.items():
        print(("FAIL " if v else "ok   ") + k + ("" if not v else ": " + "; ".join(v))); bad += bool(v)
    print("ash_check: %d of %d scenes ok" % (len(fails) - bad, len(fails)))
    sys.exit(1 if bad else 0)


def _check():
    assert [level(v) for v in (0, 333, 334, 666, 667, 1000, 1500)] == [0, 0, 1, 1, 2, 2, 2]
    assert judge_base(1600, 1600, 725.0) == [] and len(judge_base(2400, 1600, 820.0)) == 2
    assert judge_climb([1600, 1600, 1600, 2400, 2400, 3200, 3200, 3200], 1600) == []
    assert len(judge_climb([1600] * 8, 1600)) == 2                       # no Rage at all
    assert len(judge_climb([1600, 2400, 1600, 3200], 1600)) == 1         # a fall
    assert len(judge_climb([1600, 2400, 3200, 6400], 1600)) == 1         # libg's row and the host's scaling both
    assert judge_speed(820.0, 720.0) == [] and len(judge_speed(720.0, 720.0)) == 1
    assert judge_decay(1600, 1600) == [] and len(judge_decay(3200, 1600)) == 1
    assert judge_taken(2400, 1600, 9000, 11800) == []                    # 9000 of 14750 -> Rage 610: level 1
    assert judge_taken(3200, 1600, 9000, 11800) == []                    # ... near the level 2 edge (667): either
    assert len(judge_taken(1600, 1600, 9000, 11800)) == 1 and len(judge_taken(1600, 1600, 0, 11800)) == 1
    assert judge_taken(1600, 1600, 3000, 11800) == []                    # Rage 203: level 0
    assert judge_rats(2400, 1600, 3000) == [] and len(judge_rats(1600, 1600, 0)) == 2
    print("ash_check ok: judging (base, climb, speed, decay, damage taken, rats), Rage levels")


if __name__ == "__main__":
    main()
