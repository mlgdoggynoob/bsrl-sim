"""Live check of Damian's Mosh Pit (Gladiator, bsrl-sim #113): its speakers (env.c's EdgeCrossing zone). One boot, one
battle on super_audit.MAP (storm off, every native AI off, teams of two: 0+5, 1+6, ...), Damian (player 0) against Shelly
targets, his teammate player 5:
  1. his leap onto an enemy: the landing deals nothing;
  2. a teammate at the pit's edge: no damage, no push;
  3. an enemy inside at the edge: bounced back toward the centre (>= PUSH_IN) and hit for the bounce Damage
     (TID_GLADIATOR_ULTI_DESC: Brawler_Gladiator Values[2], x2 power level);
  4. the same enemy at the opposite speaker: bounced and hit again;
  5. the same enemy at the first speaker, walking out: that speaker broke on the first bounce, so it walks out, unhurt;
  6. (a second pit) an enemy outside walking in: bounced away (no damage: the card's damage is for enemies inside), then,
     that speaker broken, it walks in.
Damage expectations are x2 (power level 11) from the tables.
python -m damian_check            python -m damian_check --check   (no host: the judging rules)"""
import argparse, math, sys, time
import numpy as np
import super_audit as SA

TILE = SA.TILE
TOL = 3              # HP slack for integer rounding
LEAP_D = 900         # 1: the leap's length; the enemy stands at LEAP_T, the teammate at TEAM_T
LEAP_T, TEAM_T = 700, 1100
EDGE_IN = 100        # 2-5: a player is put this far inside the pit's 1500 u edge (env.c bounces from 150 u inside)
EDGE_OUT = 100       # 6: ... or this far outside it
PUSH_IN = 200        # 3, 4: the bounce moves it at least this much farther in (one knockback is 420 u)
PUSH_OUT = 200       # 6: ... or this much farther out
STILL = 100          # 2: a player that is not pushed stays within this of where it was put
WALK_STEPS = 10      # 5: steps (2 ticks, 77 u at 770 u/s) walking out
WALK_IN = 25         # 6: steps walking in: bounced ~400 u out, then across the edge, not as far as the opposite one
ARENA_R = 1500       # GladiatorUltiArenaAreaEffect Radius
ARENA_T = 100        # its TimeMs 5000 = 100 ticks
NAMES = ["Gladiator"] + [SA.FILLER] * 9


def dir_of(dx, dy):
    """move_dir 0..15 (22.5 degree steps, x right, y down) of a unit vector"""
    return int(round(math.degrees(math.atan2(dy, dx)) / 22.5)) % 16


def lane(spots):
    """(spot index, direction) of the first spot with a clear corridor both ways along one direction"""
    for k, (_, _, dirs) in enumerate(spots):
        for d in dirs:
            if (-d[0], -d[1]) in dirs: return k, d
    raise RuntimeError("no spot with a corridor both ways")


def table():
    """the numbers the checks expect, x2 power level: the speakers' bounce damage"""
    import desc_values as DV
    T = DV._t()
    bounce = int(T["comp"]["Brawler_Gladiator"]["_arr"]["Values"][2])   # TID_GLADIATOR_ULTI_DESC: component[0].value[2]
    return {"bounce": 2 * bounce}


# ------------------------------------------------------------------ judging
def judge_bounce(loss, d_put, d_end, ex, ally=False, inward=True):
    """a player put d_put from the pit's centre, d_end after; loss: its HP lost"""
    if ally:
        bad = [] if loss == 0 else ["the teammate lost %d" % loss]
        return bad + ([] if abs(d_end - d_put) <= STILL else ["the teammate moved %.0f -> %.0f u from the centre" % (d_put, d_end)])
    bad = []
    if inward:
        if abs(loss - ex["bounce"]) > TOL: bad.append("lost %d (want the bounce %d)" % (loss, ex["bounce"]))
        if d_end > d_put - PUSH_IN: bad.append("not pushed back in: %.0f -> %.0f u from the centre" % (d_put, d_end))
    else:
        if loss: bad.append("lost %d outside the pit (want 0)" % loss)
        if d_end < d_put + PUSH_OUT: bad.append("not pushed away: %.0f -> %.0f u from the centre" % (d_put, d_end))
    return bad


def judge_cross(loss, d_end, outward=True):
    """the enemy walked at a broken speaker: d_end its final distance from the centre"""
    bad = [] if loss == 0 else ["lost %d at a broken speaker" % loss]
    if outward and d_end < ARENA_R + EDGE_OUT: bad.append("did not walk out (%.0f u from the centre)" % d_end)
    if not outward and d_end > ARENA_R - EDGE_IN: bad.append("did not walk in (%.0f u from the centre)" % d_end)
    return bad


# ------------------------------------------------------------------ live
class Run:
    def __init__(self, inst):
        from nbpc import proto as P
        self.inst, self.P = inst, P
        self.idle = {i: (-1, 0, 0.0, 0.0) for i in range(10)}

    def step(self, acts=None, ticks=2):
        a = dict(self.idle); a.update(acts or {})
        return self.inst.step(actions=a, ticks=ticks, flags=self.P.F_STATE, native_mask=0)

    def place(self, pos):
        """teleport (and heal) players; -> (last response, {player: lowest HP during the placement steps})"""
        self.inst.setup(positions={i: (int(x), int(y)) for i, (x, y) in pos.items()}, ai_off=list(range(10)), unprotect=list(range(10)))
        low = {}
        for _ in range(3):
            r = self.step(); self._low(r, low)
        return r, low

    @staticmethod
    def _low(r, low):
        for i in range(10): low[i] = min(low.get(i, 1 << 30), int(r.pl[i].hp))

    def watch(self, n, acts=None, low=None):
        """n steps (2 ticks) -> (last response, {player: lowest HP}, [(tick, {player: hp})])"""
        low = {} if low is None else low; log = []
        for _ in range(n):
            r = self.step(acts); self._low(r, low); log.append((int(r.tick), {i: int(r.pl[i].hp) for i in range(10)}))
        return r, low, log


def dist(r, i, c):
    return float(np.hypot(r.pl[i].x - c[0], r.pl[i].y - c[1]))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="self-check of the judging (no host)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--host-args", default="", help="extra game host arguments")
    a = ap.parse_args()
    if a.check: return _check()
    from nbpc import diversity as D
    from nbpc.instance import Instance
    ex = table(); spots = SA.find_spots(SA.MAP); srange = SA.expected("Gladiator")["range"]
    print("damian_check: expected (x2 power level): %s" % ex, flush=True)
    inst = Instance(0, tag="damian", extra_args=a.host_args.split()); t0 = time.time(); inst.start(); inst.wait_ready()
    print("damian_check: host ready in %.0f s" % (time.time() - t0), flush=True)
    fails = {}
    try:
        div = D.make_div(location=SA.MAP, chr=NAMES); div["team_groups"] = [1, 2, 3, 4, 5] * 2
        inst.reset(93700000 + a.seed, gas=0, flags=0, native_mask=0, obs_mask=0, div=div)
        R = Run(inst); R.step(ticks=10)
        k, (dx, dy) = lane(spots)
        home = {i: spots[i][:2] for i in range(10)}; home[0], home[k] = home[k], home[0]; R.place(home)
        sx, sy, _ = spots[k]; aim = float(np.degrees(np.arctan2(dy, dx)))
        at = lambda d, c=(sx, sy): (c[0] + dx * d, c[1] + dy * d)

        # 1. the leap: an enemy at LEAP_T, his teammate at TEAM_T, the pit's centre where he lands
        r, _ = R.place({**home, 0: (sx, sy), 9: at(LEAP_T), 5: at(TEAM_T)}); hp9 = int(r.pl[9].max_hp)
        inst.setup(super_fill=[0]); R.step(ticks=1)
        r = R.step({0: (-1, 2, aim, min(1.0, LEAP_D / srange))}, 1); t_fire = int(r.tick); low = {}; R._low(r, low); land = None
        for _ in range(12):
            r = R.step(); R._low(r, low)
            if land is None and not r.pl[0].leaping and int(r.tick) > t_fire + 2: land = int(r.tick)
        c = (r.pl[0].x, r.pl[0].y)
        print("damian_check: leap: fired tick %d, landed by tick %s at %.0f u (want %d), enemy HP %d -> %d" %
              (t_fire, land, float(np.hypot(c[0] - sx, c[1] - sy)), LEAP_D, hp9, low[9]), flush=True)
        fails["the leap's landing deals nothing"] = [] if low[9] >= hp9 else ["the landing took %d" % (hp9 - low[9])]

        # 2. his teammate at the -d edge
        d_put = ARENA_R - EDGE_IN
        r, low = R.place({5: at(-d_put, c), 9: at(300, c), 0: c}); r, low, _ = R.watch(4, low=low)
        print("damian_check: teammate at the edge: HP %d -> %d, %.0f -> %.0f u from the centre (tick %d)" %
              (r.pl[5].max_hp, low[5], d_put, dist(r, 5, c), r.tick), flush=True)
        fails["teammate at the edge: untouched"] = judge_bounce(int(r.pl[5].max_hp) - low[5], d_put, dist(r, 5, c), ex, ally=True)

        # 3. the enemy (inside since the landing) at the -d edge
        r, low = R.place({9: at(-d_put, c), 5: at(300, c)}); r, low, _ = R.watch(4, low=low)
        print("damian_check: enemy at the edge: HP %d -> %d, %.0f -> %.0f u from the centre (tick %d)" %
              (r.pl[9].max_hp, low[9], d_put, dist(r, 9, c), r.tick), flush=True)
        fails["enemy inside at a speaker: bounced in, hit"] = judge_bounce(int(r.pl[9].max_hp) - low[9], d_put, dist(r, 9, c), ex)

        # 4. the opposite speaker (+d edge)
        r, low = R.place({9: at(d_put, c)}); r, low, _ = R.watch(4, low=low); t_end = int(r.tick)
        print("damian_check: enemy at the opposite speaker: HP %d -> %d, %.0f -> %.0f u from the centre (tick %d, pit up %d)" %
              (r.pl[9].max_hp, low[9], d_put, dist(r, 9, c), t_end, (land or t_fire) + ARENA_T), flush=True)
        bad = judge_bounce(int(r.pl[9].max_hp) - low[9], d_put, dist(r, 9, c), ex)
        if t_end > (land or t_fire) + ARENA_T: bad.append("the scene ran past the pit's 5 s: void")
        fails["the opposite speaker still bounces and hits"] = bad

        # 5. the first speaker again, walking out
        r, low = R.place({9: at(-d_put, c)}); r, low, _ = R.watch(WALK_STEPS, {9: (dir_of(-dx, -dy), 0, 0.0, 0.0)}, low)
        print("damian_check: enemy walking out at the same speaker: HP %d -> %d, ends %.0f u from the centre (tick %d)" %
              (r.pl[9].max_hp, low[9], dist(r, 9, c), r.tick), flush=True)
        fails["a speaker breaks after a bounce"] = judge_cross(int(r.pl[9].max_hp) - low[9], dist(r, 9, c))

        # 6. a second pit (the first one over): an enemy outside walks in
        R.place(home); R.watch(20)
        r, _ = R.place({0: (sx, sy)}); inst.setup(super_fill=[0]); R.step(ticks=1)
        R.step({0: (-1, 2, aim, min(1.0, LEAP_D / srange))}, 1); r, _, _ = R.watch(8); c2 = (r.pl[0].x, r.pl[0].y)
        far = dist(r, 8, c2); d_out = ARENA_R + EDGE_OUT
        r, low = R.place({8: at(-d_out, c2)}); d_max = dist(r, 8, c2); walk = {8: (dir_of(dx, dy), 0, 0.0, 0.0)}; ds = []
        for _ in range(WALK_IN):
            r, low, _ = R.watch(1, walk, low); ds.append(int(dist(r, 8, c2))); d_max = max(d_max, ds[-1])
        print("damian_check: enemy outside (%.0f u away at the landing) walking in: HP %d -> %d, distance by step %s" %
              (far, r.pl[8].max_hp, low[8], ds), flush=True)
        bad = judge_bounce(int(r.pl[8].max_hp) - low[8], d_out, d_max, ex, inward=False)
        if far <= ARENA_R: bad.append("it was inside at the landing: void")
        fails["enemy outside: bounced away unhurt"] = bad
        fails["... then walks in at the broken speaker"] = judge_cross(0, ds[-1], outward=False)
    finally:
        inst.close()
    bad = 0
    for k, v in fails.items():
        print(("FAIL " if v else "ok   ") + k + ("" if not v else ": " + "; ".join(v))); bad += bool(v)
    print("damian_check: %d of %d scenes ok" % (len(fails) - bad, len(fails)))
    sys.exit(1 if bad else 0)


def _check():
    ex = table()
    assert ex["bounce"] == 1600, ex   # 800 at power 1 in this build's table (live 400 since 4 Aug 2026: a later patch)
    assert judge_bounce(ex["bounce"], 1400, 1000, ex) == [] and len(judge_bounce(0, 1400, 1400, ex)) == 2
    assert judge_bounce(0, 1400, 1380, ex, ally=True) == [] and len(judge_bounce(ex["bounce"], 1400, 1000, ex, ally=True)) == 2
    assert judge_bounce(0, 1600, 2000, ex, inward=False) == [] and len(judge_bounce(ex["bounce"], 1600, 1600, ex, inward=False)) == 2
    assert judge_cross(0, 1700) == [] and len(judge_cross(ex["bounce"], 1300)) == 2 and judge_cross(0, 800, outward=False) == []
    sp = [(0, 0, [(1, 0), (0, 1)]), (0, 0, [(0, 1), (-1, 0), (0, -1)])]
    assert lane(sp) == (1, (0, 1)) and dir_of(1, 0) == 0 and dir_of(0, 1) == 4 and dir_of(-1, 0) == 8
    # scene geometry inside the find_spots corridor (CORR tiles both ways along the lane)
    assert LEAP_D + ARENA_R - EDGE_IN < SA.CORR * TILE and ARENA_R + EDGE_OUT - LEAP_D < SA.CORR * TILE
    # 6: bounced out ~420 u, then WALK_IN - 2 steps of 77 u end inside, short of the opposite edge
    walk = (WALK_IN - 2) * 77; assert ARENA_R + EDGE_OUT + 420 - walk < ARENA_R - EDGE_IN and walk - (EDGE_OUT + 420) < 2 * ARENA_R - 200
    print("damian_check ok: table numbers %s, judging (bounce, cross), lane pick, scene distances" % ex)


if __name__ == "__main__":
    main()
