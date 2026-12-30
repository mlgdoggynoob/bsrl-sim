"""Live check of Surge's stage ladder and his shot's splits (PowerLeveler, bsrl-sim #113; engine/native/loader/
superfix_status.c surge_tick / superfix_surge_*, spawnfix.c's chain, hyper.c's spawn: his Brawler_PowerLeveler component's
server code is compiled out of the client). One boot, one battle on super_audit.MAP (storm off, every native AI off, teams
of two: 0+5, 1+6, ...), Surge is player 0, Shellys (super_audit.FILLER) are the targets, on a lane whose cells the shots and
splits cross (CELLS) are open, off the PayloadTrack and away from every parked player:
  1. stage 0: he walks at his base speed (BASE), and his shot misses an enemy FAR tiles out (range 20 = 6.67 tiles) and
     makes no split at its range end (two enemies beside the range end stay whole);
  2. stage 0: a shot that hits an enemy splits into 2 half-damage shots at right angles (the two enemies beside the hit
     lose SPLIT), none goes straight on or at 30 degrees;
  3. one super: stage 1, he walks at BASE + PowerLevelsSpeedBuff (STAGE1);
  4. a second super: stage 2, his shot reaches the enemy FAR tiles out (8.67 tiles), still at the stage-1 speed;
  5. a third super: stage 3, the hit splits into 6 (the 30-degree pair is hit too, still none straight on);
  6. he is knocked out and comes back (duo respawn at his teammate): stage 0 again (BASE speed, 2 splits).
Numbers: Speed 680 and PowerLevelsSpeedBuff 140 (characters.csv), Damage 1180 x2 (power 11), splits DamagePercent 50
(PowerLevelerProjectile2). Stage 2's 8.67 tiles and stage 3's 6 splits are wiki / guide numbers ([?] in the host).
python -m checks.surge_check            python -m checks.surge_check --check   (no host: the block finder and the judging rules)"""
import numpy as np
from checks import super_audit as SA
from checks import charge_check as CC
from checks import check_scene as CS

TILE = SA.TILE
AVOID = 2                 # tiles kept between the lane cells and every parked player
BASE, STAGE1 = 680, 820   # characters.csv PowerLeveler Speed, + PowerLevelsSpeedBuff 140
SPEED_TOL = 0.08          # a measured speed within this fraction (680 vs 820: 21 % apart; the walk reads ~5 % fast)
HIT, SPLIT = 2360, 1180   # the shot (1180 x2 power 11) and a split (DamagePercent 50)
TOL = 0.2                 # an HP loss within 20 % of its number
FAR = 8                   # tiles out: past range 20 (6.67 tiles + the two radii 270 u), inside 8.67 tiles
END_K, END_L = 6.5, 2     # the pair beside the range end: k tiles out, l tiles each side
A_K = 4                   # the enemy hit in the split scenes
SIDE_K, SIDE_L = 3.5, 2   # the right-angle pair (level with where the hit shot stops, 2 tiles each side)
ON_K = 6                  # straight on, 2 tiles past the hit
DIAG_K, DIAG_L = 5.07, 1  # the 30-degree pair (320 u past the hit, 300 u each side)
RUN = 12                  # steps of 2 ticks walked; the speed is over steps 2..12 (1 s)
DT = 0.1                  # seconds a step of 2 ticks lasts
WATCH = 16                # steps watched after a shot (the stage-2 shot flies 15 ticks, a split 8 more)
RELOAD = 12               # steps between shots (his ammo: 3, one back each 2 s)
SUPER_SETTLE = 10         # steps after a super (the jump, the landing)
RESPAWN = 260             # at most this many steps waited for the duo respawn (17 s = 170 steps)
KILL = 60                 # at most this many steps of the killers' fire
MATE = 5                  # Surge's teammate (parked)
RANGE_T = {"far": 1, "end_l": 2, "end_r": 3}
SPLIT_T = {"hit": 1, "side_l": 2, "side_r": 3, "on": 4, "diag_l": 6, "diag_r": 7}
KILLERS = (8, 9)
# the lane cells (k tiles along, l to the left) the shots and splits cross: open, off the PayloadTrack
CELLS = [(k, 0) for k in range(FAR + 1)] + [(k, l) for k in range(3, 7) for l in range(-2, 3) if l]
SEED = 93800000           # the battle's seed (+ --seed)
NAMES = ["PowerLeveler"] + [SA.FILLER] * 9


def find_block(g, trk, avoid, cells=None):
    """(x, y, dx, dy): the lane cells (k, l) (tile x + k dx - l dy, y + k dy + l dx) all open and off the PayloadTrack (it
    ends projectiles on this host), every avoid tile (x, y) more than AVOID tiles (Chebyshev) from them; the one farthest
    from the avoid tiles; None if none"""
    H, W = g.shape; best = None; cells = CELLS if cells is None else cells
    for y in range(H):
        for x in range(W):
            for dx, dy in CS.DIRS:
                c = [(x + k * dx - l * dy, y + k * dy + l * dx) for k, l in cells]
                if any(not (1 <= cx < W - 1 and 1 <= cy < H - 1) or g[cy, cx] != "o" or trk[cy, cx] for cx, cy in c): continue
                md = min((min(max(abs(ax - cx), abs(ay - cy)) for cx, cy in c) for ax, ay in avoid), default=99)
                if md > AVOID and (best is None or md > best[0]): best = (md, (x, y, dx, dy))
    return best and best[1]


def near(v, want, tol=TOL): return abs(v - want) <= tol * want


def judge_speed(v, want):
    return [] if near(v, want, SPEED_TOL) else [f"speed {v:.0f} u/s (want {want})"]


def judge_range(loss, reach):
    """scene 1 / 4: HP losses {far, end_l, end_r}; reach: the shot should reach the far enemy (the right-angle splits of
    that hit pass the pair beside the old range end, so the pair is judged only when it should not reach)"""
    if reach: return [] if near(loss["far"], HIT) else [f"the enemy {FAR} tiles out lost {loss['far']} (want {HIT})"]
    bad = [f"the enemy {FAR} tiles out lost {loss['far']} (want 0: out of range)"] if loss["far"] else []
    if loss["end_l"] or loss["end_r"]: bad.append(f"the pair beside the range end lost {loss['end_l']} / {loss['end_r']} (want 0: no split there)")
    return bad


def judge_split(loss, six):
    """scenes 2 / 5 / 6: HP losses {hit, side_l, side_r, on, diag_l, diag_r}; six: stage 3"""
    bad = []
    if not near(loss["hit"], HIT): bad.append(f"the enemy hit lost {loss['hit']} (want {HIT})")
    for k in ("side_l", "side_r") + (("diag_l", "diag_r") if six else ()):
        if not near(loss[k], SPLIT): bad.append(f"{k} lost {loss[k]} (want {SPLIT}: a split)")
    for k in ("on",) + (() if six else ("diag_l", "diag_r")):
        if loss[k]: bad.append(f"{k} lost {loss[k]} (want 0)")
    return bad


class Block:
    """the lane of the block: at(k, l) the world centre k tiles along it, l tiles to its left (l < 0: right)"""
    def __init__(self, x, y, dx, dy):
        self.L = CS.Lane(x, y, dx, dy); self.dx, self.dy = dx, dy

    def at(self, k, l=0):
        cx, cy = self.L.at(k); return (cx - l * self.dy * TILE, cy + l * self.dx * TILE)


class Scenes:
    def __init__(self, R, B, park):
        self.R, self.B, self.park = R, B, park

    def walk(self):
        """Surge walks RUN steps from lane tile 0 -> speed (u/s) over the last 1 s"""
        R, L = self.R, self.B.L
        R.place({**self.park, 0: L.at(0)})
        xs = []
        for _ in range(RUN):
            r = R.step({0: (L.md, 0, 0.0, 0.0)}); xs.append(L.along(r.pl[0]))
        return (xs[-1] - xs[1]) / ((RUN - 2) * DT)

    def shoot(self, targets):
        """targets {player: (k, l)}, Surge at tile 0 with his ammo back, one shot along the lane -> {player: HP lost}"""
        R, B = self.R, self.B
        r = R.place({**self.park, 0: B.at(0), **{i: B.at(*kl) for i, kl in targets.items()}})
        for _ in range(RELOAD): r = R.step()
        hp0 = {i: int(r.pl[i].hp) for i in targets}; lo = dict(hp0)
        R.step({0: CS.act(CS.ATTACK, B.L.aim, 1.0)}, 1)
        for _ in range(WATCH):
            r = R.step()
            for i in targets: lo[i] = min(lo[i], int(r.pl[i].hp) if r.pl[i].alive else 0)
        return {i: hp0[i] - lo[i] for i in targets}

    def range_scene(self, reach):
        t = {RANGE_T["far"]: (FAR, 0), RANGE_T["end_l"]: (END_K, END_L), RANGE_T["end_r"]: (END_K, -END_L)}
        got = self.shoot(t); loss = {k: got[i] for k, i in RANGE_T.items()}
        print(f"surge_check: range shot: HP lost {loss}", flush=True)
        return judge_range(loss, reach)

    def split_scene(self, six):
        t = {SPLIT_T["hit"]: (A_K, 0), SPLIT_T["side_l"]: (SIDE_K, SIDE_L), SPLIT_T["side_r"]: (SIDE_K, -SIDE_L),
             SPLIT_T["on"]: (ON_K, 0), SPLIT_T["diag_l"]: (DIAG_K, DIAG_L), SPLIT_T["diag_r"]: (DIAG_K, -DIAG_L)}
        got = self.shoot(t); loss = {k: got[i] for k, i in SPLIT_T.items()}
        print(f"surge_check: split shot: HP lost {loss}", flush=True)
        return judge_split(loss, six)

    def speed_scene(self, want):
        v = self.walk(); print(f"surge_check: walk {v:.0f} u/s", flush=True)
        return judge_speed(v, want)

    def super_up(self):
        """one super along the lane from tile 0 (everyone parked) -> Surge's position after the landing"""
        R = self.R
        R.place({**self.park, 0: self.B.at(0)})
        r = R.cast(0, self.B.L.aim, 1.0)
        for _ in range(SUPER_SETTLE): r = R.step()
        return int(r.pl[0].x), int(r.pl[0].y)

    def knock_out(self):
        """the killers next to Surge fire until he is down, then wait for his respawn -> (down tick, back tick) or Nones"""
        R, B = self.R, self.B
        k1, k2 = KILLERS
        R.place({**self.park, 0: B.at(0), k1: B.at(0, 1), k2: B.at(0, -1)})
        aim = {k1: CS.aim_of(B.dy, -B.dx), k2: CS.aim_of(-B.dy, B.dx)}   # each toward Surge
        down = back = None; r = None
        for _ in range(KILL):
            r = R.step({k: CS.act(CS.ATTACK, aim[k], 1.0) for k in KILLERS})
            if not r.pl[0].alive or r.pl[0].hp <= 0: down = int(r.tick); break
        if down is None: return None, None
        R.place({k1: self.park[k1], k2: self.park[k2]})
        for _ in range(RESPAWN):
            r = R.step()
            if r.pl[0].alive and r.pl[0].hp > 0: back = int(r.tick); break
        for _ in range(4): R.step()
        return down, back


def main():
    a = CS.args(__doc__)
    if a.check: return _check()
    spots = SA.find_spots(SA.MAP)
    blk = find_block(CC.grid(), SA._track_map(), [(int(sx // TILE), int(sy // TILE)) for sx, sy, _ in spots])
    if not blk: raise SystemExit(f"{SA.MAP}: no lane with its CELLS open and off the PayloadTrack")
    B = Block(*blk)
    inst, secs = CS.boot("surge", a.host_args)
    print("surge_check: host ready in %.0f s, block %s" % (secs, blk), flush=True)
    fails = {}
    try:
        CS.new_battle(inst, SEED + a.seed, NAMES)
        R = CS.Scene(inst); R.step(ticks=CS.SETTLE)
        park = {i: spots[i][:2] for i in range(1, 10)}
        S = Scenes(R, B, park)
        fails["stage 0: base speed, shot misses 8 tiles out, no split at its range end"] = S.speed_scene(BASE) + S.range_scene(False)
        fails["stage 0: a hit splits into 2 at right angles"] = S.split_scene(False)
        S.super_up()
        fails["super 1, stage 1: +140 speed"] = S.speed_scene(STAGE1)
        S.super_up()
        fails["super 2, stage 2: shot reaches 8 tiles out"] = S.range_scene(True) + S.speed_scene(STAGE1)
        S.super_up()
        fails["super 3, stage 3: a hit splits into 6"] = S.split_scene(True)
        down, back = S.knock_out()
        print(f"surge_check: knocked out at tick {down}, back at tick {back}", flush=True)
        fails["knocked out: the stages are lost"] = (["not knocked out / not back: the scene is void"] if back is None else
                                                    S.speed_scene(BASE) + S.split_scene(False))
    finally:
        inst.close()
    CS.report(fails, "surge_check")


def _check():
    g = np.full((20, 20), "o"); trk = np.zeros((20, 20), bool)
    b = find_block(g, trk, [])
    assert b is not None
    x, y, dx, dy = b
    assert all(1 <= x + k * dx - l * dy < 19 and 1 <= y + k * dy + l * dx < 19 for k, l in CELLS)
    g2 = g.copy(); g2[:, 6:14] = "x"; g2[6:14, :] = "x"; assert find_block(g2, trk, []) is None   # no 9-tile open run
    t2 = trk.copy(); t2[:, ::5] = True; t2[::5, :] = True; assert find_block(g, t2, []) is None   # the track crosses every lane
    x, y, dx, dy = find_block(g, trk, [(10, 10)])                                                # away from a parked player
    assert min(max(abs(10 - x - k * dx + l * dy), abs(10 - y - k * dy - l * dx)) for k, l in CELLS) > AVOID
    assert find_block(g, trk, [(i, j) for i in range(0, 20, 4) for j in range(0, 20, 4)]) is None   # players everywhere
    blk = Block(2, 3, 1, 0)
    assert blk.at(0) == (2.5 * TILE, 3.5 * TILE) and blk.at(2, 1) == (4.5 * TILE, 4.5 * TILE) and blk.at(2, -1) == (4.5 * TILE, 2.5 * TILE)
    assert judge_speed(690, BASE) == [] and judge_speed(820, BASE) and judge_speed(815, STAGE1) == []
    z = {"far": 0, "end_l": 0, "end_r": 0}
    assert judge_range(z, False) == [] and len(judge_range(z, True)) == 1
    assert judge_range({**z, "far": HIT}, True) == [] and len(judge_range({**z, "end_l": SPLIT}, False)) == 1
    assert judge_range({"far": HIT, "end_l": SPLIT, "end_r": SPLIT}, True) == []     # the far hit's own splits
    two = {"hit": HIT, "side_l": SPLIT, "side_r": SPLIT, "on": 0, "diag_l": 0, "diag_r": 0}
    six = {**two, "diag_l": SPLIT, "diag_r": SPLIT}
    assert judge_split(two, False) == [] and judge_split(six, True) == []
    assert len(judge_split(six, False)) == 2 and len(judge_split(two, True)) == 2
    assert len(judge_split({**two, "on": SPLIT}, False)) == 1                         # both splits straight on (no spread)
    # the 30-degree pair sits on the 30-degree rays from where the hit shot stops (270..95 u short of the enemy)
    for stop in (270, 95):
        f = (DIAG_K - A_K) * TILE + stop; assert abs(f * np.tan(np.radians(30)) - DIAG_L * TILE) * np.cos(np.radians(30)) < 150 + 120
        assert abs((SIDE_K - A_K) * TILE + stop) < 270                                   # the right-angle pair on the 90-degree rays
    assert FAR * TILE > 2000 + 150 + 120 and FAR * TILE < 2600 + 150 and ON_K <= FAR
    assert MATE not in RANGE_T.values() and MATE not in SPLIT_T.values() and MATE not in KILLERS
    print("surge_check ok: lane finder, lane points, judging (speed, range, splits), scene geometry")


if __name__ == "__main__":
    main()
