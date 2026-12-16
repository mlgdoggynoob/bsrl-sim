"""Live check of Ziggy's Fantastical Storm (Fury; engine/native/loader/superfix.c storm_tick, env.c's root: notes/broken_supers.md).
One boot, one battle on super_audit.MAP (storm off, every native AI off, teams of two: 0+5, 1+6, ...): Ziggy (player 0) and
a Bull enemy (1, 10000 HP: it lives through the whole storm) D_T ahead on a lane clear of the PayloadTrack:
  1. damage: no hit when the storm starts (FuryUltiArea DelayFirstTick), then HIT every EVERY ticks while the Bull is inside
     its 1500 radius, and no other HP loss (the projectile's own contact hits are dropped);
  2. slow: while the Bull is inside, the storm moves SLOW u a tick (TravelTypeVariable 50 % of Speed 1000 u/s); once it has
     passed, FAST u a tick;
  3. end: the storm flies to its max range (CastingRange 40, AlwaysCastAtMaxRange) and is gone; the Bull, put where it
     ended, takes nothing more (ExpireTypes followTargetGone: the area goes with its projectile).
python -m fury_check            python -m fury_check --check   (no host: the judging rules)"""
import argparse, sys, time
import numpy as np
import super_audit as SA
from doug_check import Run

HIT = 1400            # FuryUltiArea Damage 700 a second x2 power level (env.c's root); wiki: 700 / 1400 per second at power 1 / 11
EVERY = 20            # 1 s between two hits (superfix.c STORM_EVERY [?]: the Dot row has no interval)
SLOW, FAST = 25, 50   # u a tick: Speed 1000 u/s / 20 ticks, x TravelTypeVariable 50 % while an enemy is inside
RADIUS = 1500         # FuryUltiArea / FuryUltiProjectile Radius
RANGE = 4000          # FuryUlti CastingRange 40 x 100
D_T = 1500            # the Bull this far ahead
TOL = 0.1             # an HP loss within 10 % of HIT
TOLT = 2              # ticks of slack on a hit time
WATCH = 200           # ticks watched after the cast (the flight: 3000 u slow + 1000 u fast = 140 ticks)
NAMES = ["Fury", "BullDude"] + [SA.FILLER] * 8
EN = 1


def deltas(hp0, tr):
    """[(tick, HP change)] of [(tick, hp)] that started at hp0, non-zero changes only"""
    out, h = [], hp0
    for t, hp in tr:
        if hp != h: out.append((t, hp - h)); h = hp
    return out


def judge_damage(ch, t_spawn, last_inside):
    """HP changes of the Bull, the tick the storm appeared and the last tick it was inside the storm's radius"""
    loss = [(t, -d) for t, d in ch if d < 0]
    bad = []
    if not loss: return ["no HP loss"]
    if abs(loss[0][0] - (t_spawn + EVERY)) > TOLT: bad.append(f"first hit at tick {loss[0][0]} (want {t_spawn + EVERY}: DelayFirstTick)")
    odd = [(t, d) for t, d in loss if abs(d - HIT) > TOL * HIT]
    if odd: bad.append(f"losses other than {HIT}: {odd}")
    gaps = [b[0] - a[0] for a, b in zip(loss, loss[1:])]
    if any(abs(g - EVERY) > 1 for g in gaps): bad.append(f"gaps between hits {gaps} (want {EVERY})")
    want = (last_inside - t_spawn) // EVERY
    if len(loss) < want - 1: bad.append(f"{len(loss)} hits while inside for {last_inside - t_spawn} ticks (want ~{want})")
    late = [t for t, _ in loss if t > last_inside + TOLT]
    if late: bad.append(f"hits after the Bull was outside the storm: {late}")
    return bad


def judge_speed(tr):
    """[(tick, distance along the lane)] of the storm, the Bull D_T ahead: the mean step inside and past it"""
    st = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(tr, tr[1:]) if b[0] > a[0]]
    ins = [s for (t, x), s in zip(tr[1:], st) if 2 * FAST < x < D_T + RADIUS - 2 * FAST]
    out = [s for (t, x), s in zip(tr[1:], st) if D_T + RADIUS + 2 * FAST < x < RANGE - FAST]
    bad = []
    if len(ins) < 20 or abs(np.mean(ins) - SLOW) > 3: bad.append(f"inside: {np.mean(ins) if ins else 0:.1f} u a tick over {len(ins)} ticks (want {SLOW})")
    if len(out) < 5 or abs(np.mean(out) - FAST) > 3: bad.append(f"past the Bull: {np.mean(out) if out else 0:.1f} u a tick over {len(out)} ticks (want {FAST})")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="self-check of the judging (no host)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--host-args", default="", help="extra game host arguments")
    a = ap.parse_args()
    if a.check: return _check()
    from nbpc import diversity as D
    from nbpc.instance import Instance
    spots = SA.find_spots(SA.MAP)
    k, dirs = next(iter(sorted(SA.track_spots(spots, D_T).items()))); dx, dy = dirs[0]
    inst = Instance(0, tag="fury", extra_args=a.host_args.split()); t0 = time.time(); inst.start(); inst.wait_ready()
    print("fury_check: host ready in %.0f s" % (time.time() - t0), flush=True)
    fails = {}
    try:
        div = D.make_div(location=SA.MAP, chr=NAMES); div["team_groups"] = [1, 2, 3, 4, 5] * 2
        inst.reset(93601100 + a.seed, gas=0, flags=0, native_mask=0, obs_mask=0, div=div)
        R = Run(inst); R.step(ticks=10)
        home = {i: spots[i][:2] for i in range(10)}; home[0], home[k] = home[k], home[0]
        gx, gy = spots[k][:2]; fwd = float(np.degrees(np.arctan2(dy, dx)))
        home[EN] = (gx + dx * D_T, gy + dy * D_T)
        r = R.place(home)
        inst.setup(super_fill=[0]); r = R.step(ticks=1)
        hp0 = int(r.pl[EN].hp)
        r = R.step({0: (-1, 2, fwd, 1.0)}, 1); tc = int(r.tick)
        hp, pj, last, gone = [], [], None, None
        for _ in range(WATCH):
            r = R.step(ticks=1); t = int(r.tick) - tc
            hp.append((t, int(r.pl[EN].hp) if r.pl[EN].alive else 0))
            p = [q for q in SA.parse_state(inst.state_bytes())["pj"] if int(q[2]) != -1]
            if p: last = (int(p[0][3]), int(p[0][4])); pj.append((t, (last[0] - gx) * dx + (last[1] - gy) * dy))
            elif pj and gone is None: gone = t
            if gone is not None and t > gone + 10: break
        ch = deltas(hp0, hp)
        print(f"fury_check: Bull {D_T} u ahead, HP {hp0}: HP changes {ch}", flush=True)
        print(f"fury_check: storm along the lane (tick, u): {pj[::10]}; gone at tick {gone}", flush=True)
        if not pj: fails["the storm"] = ["no storm projectile seen"]
        else:
            t_spawn = pj[0][0]; inside = [t for t, x in pj if abs(x - D_T) <= RADIUS]
            fails["damage: none at the start, then a hit a second while inside"] = judge_damage(ch, t_spawn, max(inside) if inside else t_spawn)
            fails["slow while an enemy is inside"] = judge_speed(pj)
            # 3. the end
            bad = [] if gone is not None and abs(pj[-1][1] - RANGE) <= FAST else [f"the storm ended at {pj[-1][1]:.0f} u, tick {gone} (want {RANGE} u, gone)"]
            if gone is not None:
                r = R.place({EN: last}); h0 = int(r.pl[EN].hp); f = int(r.tick)
                tr = []
                for _ in range(2 * EVERY + 5): r = R.step(ticks=1); tr.append((int(r.tick), int(r.pl[EN].hp)))
                at = np.hypot(r.pl[EN].x - last[0], r.pl[EN].y - last[1])
                late = [(t, d) for t, d in deltas(h0, tr) if d < 0]
                print(f"fury_check: Bull put where the storm ended {last} (lands {at:.0f} u off): HP changes {deltas(h0, tr)}", flush=True)
                if at > RADIUS / 2: bad.append(f"could not put the Bull where the storm ended ({at:.0f} u off)")
                if late: bad.append(f"HP losses after the storm was gone: {late}")
            fails["the storm ends at max range, its area with it"] = bad
    finally:
        inst.close()
    nbad = 0
    for k_, v in fails.items():
        print(("FAIL " if v else "ok   ") + k_ + ("" if not v else ": " + "; ".join(v))); nbad += bool(v)
    print("fury_check: %d of %d scenes ok" % (len(fails) - nbad, len(fails)))
    sys.exit(1 if nbad else 0)


def _check():
    assert deltas(100, [(1, 100), (2, 90), (3, 90), (4, 95)]) == [(2, -10), (4, 5)]
    good = [(4 + EVERY * i, -HIT) for i in range(1, 6)]
    assert judge_damage(good, 4, 4 + 5 * EVERY + 3) == []
    assert judge_damage([(4, -2 * HIT)] + good, 4, 110)                       # a hit at the start
    assert judge_damage(good + [(5, -700)], 4, 110)                           # an extra loss
    assert judge_damage([(5 + i, -HIT) for i in range(1, 9)], 4, 110)        # a hit every tick (the contact hits)
    assert judge_damage(good + [(4 + 7 * EVERY, -HIT)], 4, 110)               # a hit after it left (gap and late)
    assert judge_damage([], 4, 110) == ["no HP loss"]
    tr, x, t = [], 0.0, 4
    while x < RANGE: tr.append((t, x)); x += SLOW if abs(x - D_T) <= RADIUS else FAST; t += 1
    assert judge_speed(tr) == []
    assert len(judge_speed([(t, FAST * t) for t in range(80)])) == 1          # never slowed
    assert HIT == 2 * 700 and SLOW == FAST // 2 and D_T + RADIUS < RANGE and WATCH > (D_T + RADIUS) // SLOW + (RANGE - D_T - RADIUS) // FAST
    print("fury_check ok: judging (damage ticks, speed), scene numbers")


if __name__ == "__main__":
    main()
