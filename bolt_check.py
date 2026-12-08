"""Live check of Bolt (Rock): the host's speed ramp, ram and vent (superfix_status.c rock_tick; his Brawler_Rock component's
server code is compiled out of the client) and his trait's super charge while moving. One boot, one battle on
super_audit.MAP (storm off, every native AI off), Bolt is player 0, Shellys (super_audit.FILLER) are the targets:
  1. ramp: Bolt drives straight along a long open lane for RUN_STEPS steps: his speed over the last second is at least
     RAMP_MIN x his speed over the first half second, and that first speed is his base (BASE_TOL);
  2. stop: he stands still STOP_STEPS steps and drives on: his first half second is at his base speed again;
  3. ram at speed: a Shelly stands on his lane far ahead (he reaches top speed first): she loses one ram's HP when he rolls
     through her, and a Shelly met right after a start (low speed) loses less, but some;
  4. vent: Bolt stands next to a Shelly and fires his main attack: she loses at least VENT_MIN x the low-speed ram;
  5. super: right after Overdrive he drives at top speed from a standstill (the ramp is full while it lasts; its +20 %
     RockSpeedUpMovement comes on top): his first half second is at least SUPER_MIN x his base;
  6. trait (ChargeUltiOnMove, measured, not judged): his super charge rise over the ramp run and over the same time
     standing still (printed: % of the bar per second).
Numbers: base 540 (characters.csv Speed), top 900 (Brawler_Rock Values[0]), ram 540..760 at power 1 (x2 at power 11).
python -m bolt_check            python -m bolt_check --check   (no host: the lane finder and the judging rules)"""
import argparse, sys, time
import numpy as np
import super_audit as SA
import charge_check as CC

TILE = SA.TILE
LANE = 20                 # open tiles (and their side tiles) in a row needed for the runs (the ramp is 8 tiles)
RUN_STEPS = 40            # steps of 2 ticks the ramp run lasts (4 s: 8 tiles at 540..900 u/s take ~3.4 s)
STOP_STEPS = 3            # steps standing still (6 ticks > the host's 2-tick stop rule)
RAMP_MIN = 1.4            # last second / first half second speed (900 / 540 = 1.67 with the host's ramp, 1.0 without)
BASE = 540                # characters.csv Rock Speed
BASE_TOL = 0.15           # the first half second within this fraction of BASE
FAST_AT = 11              # tiles ahead the fast target stands (ramp 8 tiles + margin)
RAM_STEPS = 50            # steps he drives toward it (5 s: ~12.5 tiles with the ramp)
SLOW_AT = 1.5             # tiles ahead the slow target stands
SUPER_MIN = 1.5           # first half second after the super / base (900 x 1.2 / 540 = 2.0; 1.2 without the ramp)
VENT_MIN = 1.5            # vent damage / slow ram damage (the vent's DamageBoostPercent 100 doubles it)
AVOID = 3                 # tiles kept between the lane and the parked Shellys
DIRS = {(1, 0): 0, (0, 1): 4, (-1, 0): 8, (0, -1): 12}   # unit step -> move_dir (16 directions, pi / 8 each)
NAMES = ["Rock"] + [SA.FILLER] * 9


def find_lane(g, n=LANE, avoid=()):
    """(x, y, dx, dy): n open tiles in a row from (x, y) with open tiles on both sides and no avoid point (tile x, y) within
    AVOID tiles of the lane, the one whose middle is nearest the map centre; None when the map has none"""
    H, W = g.shape; best = None
    for y in range(H):
        for x in range(W):
            for dx, dy in DIRS:
                c = CC._cells(g, x, y, dx, dy, 0, n - 1)
                if not c or any(k != ("o", "o", "o") for k in c): continue
                mx, my = x + dx * (n - 1) / 2, y + dy * (n - 1) / 2
                if any(min(abs(ax - (x + k * dx)) + abs(ay - (y + k * dy)) for k in range(n)) <= AVOID for ax, ay in avoid): continue
                d = (mx - W / 2) ** 2 + (my - H / 2) ** 2
                if best is None or d < best[0]: best = (d, (x, y, dx, dy))
    return best and best[1]


def speeds(xs, dt):
    """xs: positions along the lane (u) every dt seconds -> (speed over the first 0.5 s, speed over the last 1 s) in u/s"""
    a, b = max(1, int(round(0.5 / dt))), max(1, int(round(1.0 / dt)))
    return (xs[a] - xs[0]) / (a * dt), (xs[-1] - xs[-1 - b]) / (b * dt)


def judge_ramp(first, last):
    bad = []
    if abs(first - BASE) > BASE_TOL * BASE: bad.append("first half second at %.0f u/s (base %d)" % (first, BASE))
    if last < RAMP_MIN * first: bad.append("last second at %.0f u/s, first %.0f (want x%.1f)" % (last, first, RAMP_MIN))
    return bad


def judge_stop(first):
    return [] if abs(first - BASE) <= BASE_TOL * BASE else ["after a stop he starts at %.0f u/s (base %d)" % (first, BASE)]


def judge_ram(fast, slow):
    """HP lost by the Shelly met at top speed / right after a start"""
    bad = []
    if slow <= 0: bad.append("no ram damage at low speed")
    if fast <= 0: bad.append("no ram damage at top speed")
    elif fast <= slow: bad.append("ram at top speed %d <= at low speed %d" % (fast, slow))
    return bad


def judge_vent(vent, slow):
    if vent <= 0: return ["the vent dealt no damage"]
    return [] if slow <= 0 or vent >= VENT_MIN * slow else ["vent %d < %.1f x the low-speed ram %d" % (vent, VENT_MIN, slow)]


def judge_super(first):
    return [] if first >= SUPER_MIN * BASE else ["after the super he starts at %.0f u/s (want >= %.0f)" % (first, SUPER_MIN * BASE)]


def _check():
    g = np.full((30, 30), "o"); g[0, :] = g[-1, :] = g[:, 0] = g[:, -1] = "x"
    lane = find_lane(g); assert lane is not None and lane[2:] in DIRS, lane
    g2 = g.copy(); g2[:, 10] = "x"; l2 = find_lane(g2, 25); assert l2 is not None and l2[2] == 0, l2   # rows are cut: a column
    assert find_lane(g, 20, avoid=[(x, y) for x in range(30) for y in range(30)]) is None
    xs = [27 * k for k in range(11)] + [270 + 45 * k for k in range(1, 31)]   # 540 u/s, then 900 u/s (0.05 s apart)
    f, l = speeds(xs, 0.05); assert abs(f - 540) < 1 and abs(l - 900) < 1, (f, l)
    assert judge_ramp(f, l) == [] and judge_ramp(540, 560) and judge_ramp(700, 1000)
    assert judge_stop(545) == [] and judge_stop(800)
    assert judge_ram(1520, 1100) == [] and judge_ram(0, 0) and judge_ram(1000, 1100)
    assert judge_super(1080) == [] and judge_super(650)
    assert judge_vent(2200, 1100) == [] and judge_vent(0, 1100) and judge_vent(1200, 1100)
    print("bolt_check --check: ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="self-check of the lane finder and the judging (no host)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--host-args", default="", help="extra game host arguments")
    a = ap.parse_args()
    if a.check: return _check()
    from nbpc import diversity as D
    from nbpc.instance import Instance
    g = CC.grid(); spots = SA.find_spots(SA.MAP)
    lane = find_lane(g, avoid=[(int(sx // TILE), int(sy // TILE)) for sx, sy, _ in spots[1:]])
    if not lane: sys.exit(f"{SA.MAP}: no open lane of {LANE} tiles")
    x0, y0, dx, dy = lane; md = DIRS[(dx, dy)]
    at = lambda k: ((x0 + 0.5 + k * dx) * TILE, (y0 + 0.5 + k * dy) * TILE)   # lane tile k's centre (k may be fractional)
    along = lambda p: (p.x - (x0 + 0.5) * TILE) * dx + (p.y - (y0 + 0.5) * TILE) * dy
    inst = Instance(0, tag="bolt", extra_args=a.host_args.split()); t0 = time.time(); inst.start(); inst.wait_ready()
    print("bolt_check: host ready in %.0f s, lane %s" % (time.time() - t0, lane), flush=True)
    fails, dt = {}, 0.1   # a step is 2 ticks of 50 ms
    try:
        inst.reset(93700000 + a.seed, gas=0, flags=0, native_mask=0, obs_mask=0, div=D.make_div(location=SA.MAP, chr=NAMES))
        R = CC.Run(inst); R.step(ticks=10)
        park = {i: spots[i][:2] for i in range(1, 10)}   # the Shellys off the lane
        R.place({**park, 0: at(0)})

        # 1. ramp + 6. trait while moving
        r = R.step(); xs = [along(r.pl[0])]; c0 = r.pl[0].super_charge; mx = max(1, r.pl[0].super_max)
        for _ in range(RUN_STEPS): r = R.step({0: (md, 0, 0.0, 0.0)}); xs.append(along(r.pl[0]))
        f, l = speeds(xs, dt); c_move = r.pl[0].super_charge - c0
        print("bolt_check: ramp run %.0f u: first 0.5 s %.0f u/s, last 1 s %.0f u/s; super charge +%d / %d" % (xs[-1] - xs[0], f, l, c_move, mx), flush=True)
        fails["ramp"] = judge_ramp(f, l)

        # 2. stop: stand still, then drive on (back along the lane: room for half a second)
        for _ in range(STOP_STEPS): r = R.step()
        back = (md + 8) % 16; xs = [-along(r.pl[0])]
        for _ in range(5): r = R.step({0: (back, 0, 0.0, 0.0)}); xs.append(-along(r.pl[0]))
        f2 = (xs[5] - xs[0]) / (5 * dt)
        print("bolt_check: after a stop: %.0f u/s" % f2, flush=True)
        fails["stop"] = judge_stop(f2)

        # 6. trait standing still (as long as the run)
        r = R.place({**park, 0: at(0)}); c1 = r.pl[0].super_charge
        for _ in range(RUN_STEPS): r = R.step()
        c_still = r.pl[0].super_charge - c1
        print("bolt_check: trait: moving %.1f %% of the bar / s, standing %.1f %% / s" % (100 * c_move / mx / (RUN_STEPS * dt), 100 * c_still / mx / (RUN_STEPS * dt)), flush=True)

        # 3. rams: Shelly 1 far ahead (top speed), then Shelly 2 right after a start (low speed)
        r = R.place({**park, 0: at(0), 1: at(FAST_AT)}); hp = r.pl[1].hp
        for _ in range(RAM_STEPS): r = R.step({0: (md, 0, 0.0, 0.0)})
        fast = hp - r.pl[1].hp
        r = R.place({**park, 0: at(0), 2: at(SLOW_AT)}); hp = r.pl[2].hp
        for _ in range(8): r = R.step({0: (md, 0, 0.0, 0.0)})
        slow = hp - r.pl[2].hp
        print("bolt_check: ram damage at top speed %d, at low speed %d" % (fast, slow), flush=True)
        fails["ram"] = judge_ram(fast, slow)

        # 4. vent next to Shelly 3 (standing still: no ram)
        r = R.place({**park, 0: at(0), 3: at(0.5)}); hp = r.pl[3].hp
        r = R.step({0: (-1, 1, float(np.degrees(np.arctan2(dy, dx))), 1.0)})
        for _ in range(4): r = R.step()
        vent = hp - r.pl[3].hp
        print("bolt_check: vent damage %d" % vent, flush=True)
        fails["vent"] = judge_vent(vent, slow)

        # 5. super: Overdrive from a standstill, then drive
        r = R.place({**park, 0: at(0)}); inst.setup(super_fill=[0]); R.step(ticks=1)
        r = R.step({0: (-1, 2, float(np.degrees(np.arctan2(dy, dx))), 1.0)}, 1); xs = [along(r.pl[0])]
        for _ in range(5): r = R.step({0: (md, 0, 0.0, 0.0)}); xs.append(along(r.pl[0]))
        fs = (xs[5] - xs[0]) / (5 * dt)
        print("bolt_check: after the super: %.0f u/s" % fs, flush=True)
        fails["super"] = judge_super(fs)
    finally:
        inst.close()
    bad = {k: v for k, v in fails.items() if v}
    for k, v in fails.items(): print("bolt_check: %-6s %s" % (k, "ok" if not v else "FAIL " + "; ".join(v)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
