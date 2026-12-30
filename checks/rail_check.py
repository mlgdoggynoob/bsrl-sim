"""Live check of Chuck's super (Conductor, bsrl-sim #113; env.c rail_dash). One boot, one battle on super_audit.MAP (storm
off, every native AI off), Chuck (player 0) against Shelly targets:
  1. no post in sight: his super throws a post (ConductorSign, item type 53, owned by him) about POST_D ahead, and he stays;
  2. the post in sight, a target halfway between him and the post: his super dashes him to the post (ends within END_R of
     it), the target loses HP (the dash's Damage, ConductorUltiCharge 1750 x2 power level, less the target's regen), the
     super is spent and no new post is thrown;
  3. the post out of the dash's range (CastingRange 20 -> 2000 u) but still in sight: the super throws a second post;
  4. the post in sight but the super not full (only the auto charge since scene 3): neither a dash nor a throw.
python -m checks.rail_check            python -m checks.rail_check --check   (no host: the judging rules)"""
import numpy as np
from checks import super_audit as SA
from checks import check_scene as CS

TILE = SA.TILE
SIGN = 53            # ConductorSign's item type (ItemData +0x54)
POST_D = 1500        # the thrown post lands this far ahead (5 tiles, inside a find_spots corridor of 8)
END_R = 300          # the dash ends this close to the post (the host stops at the post; a tile of slack)
DASH_RANGE = 2000    # ConductorUltiCharge CastingRange 20 x 100
FAR_D = 2400         # scene 3: Chuck this far from the post (out of the dash's range, inside the corridor)
MIN_HIT = 1000       # the target loses at least this (3500 at power 11; a Shelly has 7200 at power 11)
WATCH = 40           # ticks after a fire (2 s: the lobbed post lands in ~1 s, the dash takes ~8 ticks)
NAMES = ["Conductor"] + [SA.FILLER] * 9


lane = CS.lane   # (spot index, direction): the first spot with a clear corridor both ways along one direction


def judge_throw(posts_before, posts_after, moved):
    """scenes 1 and 3: posts of Chuck before / after the super, how far he moved -> [problems]"""
    bad = []
    if posts_after != posts_before + 1: bad.append(f"posts {posts_before} -> {posts_after} (want one more)")
    if moved > END_R: bad.append(f"Chuck moved {moved:.0f} u (a throw does not move him)")
    return bad


def judge_idle(sc0, sc_max, posts_before, posts_after, moved):
    """scene 4: Chuck's super charge at the fire (of sc_max), his posts before / after, how far he moved -> [problems]"""
    bad = []
    if sc0 >= sc_max: bad.append(f"the super was full ({sc0} of {sc_max}): the scene is void")
    if posts_after != posts_before: bad.append(f"posts {posts_before} -> {posts_after} (a super that is not full throws none)")
    if moved > END_R: bad.append(f"Chuck moved {moved:.0f} u (a super that is not full does not dash)")
    return bad


def judge_dash(end_d, start_d, hp_loss, sc_after, sc_max, posts_before, posts_after):
    """scene 2: Chuck's distance to the post after / before, the target's HP loss, Chuck's super charge after (of sc_max),
    his posts before / after -> [problems]"""
    bad = []
    if end_d > END_R: bad.append(f"Chuck ended {end_d:.0f} u from the post (started {start_d:.0f} u away)")
    if hp_loss < MIN_HIT: bad.append(f"the target lost {hp_loss} HP (want >= {MIN_HIT})")
    if sc_after >= sc_max: bad.append(f"the super was not spent ({sc_after} of {sc_max})")
    if posts_after != posts_before: bad.append(f"posts {posts_before} -> {posts_after} (a dash throws none)")
    return bad


class Run(CS.Scene):
    def fire(self, s, aim, sd, watch=WATCH, fill=True):
        """player s's super (filled first unless fill=False), then watch ticks -> (last response, {player: lowest HP});
        self.sc: s's super charge at the fire and after each step (a response is a view of the host's buffer: read it at once)"""
        if fill: self.inst.setup(super_fill=[s])
        r = self.step(ticks=1); self.sc = [r.pl[s].super_charge]
        r = self.step({s: CS.act(CS.SUPER, aim, sd)}, 1); n = 1; low = {}; self.sc.append(r.pl[s].super_charge)
        while n < watch:
            r = self.step(); n += 2; self.sc.append(r.pl[s].super_charge)
            for i in range(10): low[i] = min(low.get(i, 1 << 30), r.pl[i].hp)
        return r, low

    def posts(self, owner=0):
        """[(x, y)] of the owner's posts"""
        st = SA.parse_state(self.inst.state_bytes())
        return [(int(x[3]), int(x[4])) for x in st["it"] if int(x[6]) == SIGN and int(x[2]) == owner]


def throw(R, sx, sy, aim, throw_r):
    """1. no post: the super throws one -> (problems, Chuck's posts after it)"""
    p0 = len(R.posts()); r, _ = R.fire(0, aim, min(1.0, POST_D / throw_r))
    moved = float(np.hypot(r.pl[0].x - sx, r.pl[0].y - sy)); posts = R.posts()
    print(f"rail_check: throw: posts {p0} -> {len(posts)} {posts}, Chuck moved {moved:.0f} u, super {R.sc[:4]}..{R.sc[-1]} of {r.pl[0].super_max}", flush=True)
    return judge_throw(p0, len(posts), moved), posts


def dash(R, sx, sy, aim, px, py):
    """2. the post (px, py) in sight, a target on the rail halfway: the dash -> [problems]"""
    mx, my = (sx + px) / 2, (sy + py) / 2
    r = R.place({0: (sx, sy), 9: (mx, my)}); hp0 = r.pl[9].hp; p1 = len(R.posts())
    start_d = float(np.hypot(px - r.pl[0].x, py - r.pl[0].y))
    r, low = R.fire(0, (aim + 180) % 360, 0.5)   # aimed away: the dash goes to the post anyway
    end_d = float(np.hypot(px - r.pl[0].x, py - r.pl[0].y)); loss = hp0 - low[9]
    print(f"rail_check: dash: Chuck {start_d:.0f} -> {end_d:.0f} u from the post, target HP {hp0} -> {low[9]} (lowest), "
          f"super {R.sc[:4]}..{R.sc[-1]} of {r.pl[0].super_max}, posts {p1} -> {len(R.posts())}", flush=True)
    return judge_dash(end_d, start_d, loss, min(R.sc[1:]), r.pl[0].super_max, p1, len(R.posts()))


def far_throw(R, px, py, dx, dy, aim, home9):
    """3. the post in sight beyond the dash's range: a throw again -> [problems]"""
    fx, fy = px - dx * FAR_D, py - dy * FAR_D
    R.place({0: (fx, fy), 9: home9}); p2 = len(R.posts())
    r, _ = R.fire(0, (aim + 180) % 360, 0.3)   # thrown back, away from the post
    moved = float(np.hypot(r.pl[0].x - fx, r.pl[0].y - fy))
    print(f"rail_check: out of range ({FAR_D} > {DASH_RANGE} u): posts {p2} -> {len(R.posts())}, Chuck moved {moved:.0f} u, super {R.sc[:4]}..{R.sc[-1]}", flush=True)
    return judge_throw(p2, len(R.posts()), moved)


def not_full(R, sx, sy, aim, home9):
    """4. the post in sight, the super not full (the auto charge since scene 3): neither a dash nor a throw -> [problems]"""
    r = R.place({0: (sx, sy), 9: home9}); p3 = len(R.posts())
    r, _ = R.fire(0, (aim + 180) % 360, 0.5, fill=False)
    moved = float(np.hypot(r.pl[0].x - sx, r.pl[0].y - sy))
    print(f"rail_check: super not full: posts {p3} -> {len(R.posts())}, Chuck moved {moved:.0f} u, super {R.sc[:4]}..{R.sc[-1]}", flush=True)
    return judge_idle(R.sc[0], r.pl[0].super_max, p3, len(R.posts()), moved)


def main():
    a = CS.parser(__doc__).parse_args()
    if a.check: return _check()
    spots = SA.find_spots(SA.MAP); info = SA.expected("Conductor"); throw_r = info["range"]
    inst, secs = CS.boot("rail", a.host_args)
    print("rail_check: host ready in %.0f s" % secs, flush=True)
    fails = {}
    try:
        R = CS.battle(inst, 93600000 + a.seed, CS.div(NAMES), Run)
        k, (dx, dy) = lane(spots)   # Chuck's spot: clear both ways along one axis (scene 3 stands behind it)
        pos = CS.home(spots); pos[0], pos[k] = pos[k], pos[0]; R.place(pos)
        sx, sy, _ = spots[k]; aim = CS.aim_of(dx, dy)
        fails["no post in sight: throws a post"], posts = throw(R, sx, sy, aim, throw_r)
        if not posts: raise RuntimeError("no post thrown: the dash cannot be checked")
        px, py = min(posts, key=lambda p: np.hypot(p[0] - sx, p[1] - sy))
        fails["post in sight: dash to it"] = dash(R, sx, sy, aim, px, py)
        fails["post beyond the dash's range: throws"] = far_throw(R, px, py, dx, dy, aim, pos[9])
        fails["super not full: nothing"] = not_full(R, sx, sy, aim, pos[9])
    finally:
        inst.close()
    CS.report(fails, "rail_check")


def _check():
    assert judge_throw(0, 1, 0.0) == [] and len(judge_throw(1, 1, 0.0)) == 1 and len(judge_throw(0, 1, 900.0)) == 1
    assert len(judge_throw(0, 2, 0.0)) == 1
    good = (40.0, 1500.0, 3500, 0, 4000, 1, 1)
    assert judge_dash(*good) == []
    assert len(judge_dash(1500.0, 1500.0, 0, 4000, 4000, 1, 2)) == 4   # a throw where a dash was due fails every rule
    assert len(judge_dash(400.0, *good[1:])) == 1 and len(judge_dash(*good[:2], 900, *good[3:])) == 1
    assert len(judge_dash(*good[:3], 4000, *good[4:])) == 1
    assert judge_idle(1800, 4000, 2, 2, 0.0) == [] and len(judge_idle(4000, 4000, 2, 3, 1500.0)) == 3
    sp = [(0, 0, [(1, 0), (0, 1)]), (0, 0, [(0, 1), (-1, 0), (0, -1)])]
    assert lane(sp) == (1, (0, 1))
    assert POST_D < SA.CORR * TILE and FAR_D - POST_D < SA.CORR * TILE and FAR_D > DASH_RANGE + END_R and POST_D < DASH_RANGE - END_R
    print("rail_check ok: judging (throw, dash), lane pick, scene distances")


if __name__ == "__main__":
    main()
