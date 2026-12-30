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
python -m checks.damian_check            python -m checks.damian_check --check   (no host: the judging rules)"""
import numpy as np
from checks import super_audit as SA
from checks import check_scene as CS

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
MATE, ENEMY, OUTSIDER = 5, 9, 8   # his teammate, the enemy of scenes 1-5, the enemy outside the pit of scene 6
SEED = 93700000      # the battle's seed (+ --seed)
LAND_STEPS = 12      # 1: steps watched after the leap (the landing)
EDGE_STEPS = 4       # 2-4: steps watched after a player is put at a speaker
PIT_OVER_STEPS = 20  # 6: steps for the first pit (5 s) to be over
LAND_WATCH = 8       # 6: steps after the second leap
ASIDE = 300          # 2-3: the other player this far from the centre (inside, away from the speaker)


dir_of = CS.dir_of   # move_dir 0..15 (22.5 degree steps, x right, y down) of a unit vector
lane = CS.lane       # (spot index, direction) of the first spot with a clear corridor both ways along one direction


def table():
    """the numbers the checks expect, x2 power level: the speakers' bounce damage"""
    from checks import desc_values as DV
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
class Run(CS.Scene):
    """check_scene.Scene that keeps each player's lowest HP over its steps"""
    def place(self, pos):
        """teleport (and heal) players; -> (last response, {player: lowest HP during the placement steps})"""
        self.teleport(pos)
        low = {}
        for _ in range(CS.PLACE_STEPS):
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


class Scene:
    """Damian (player 0) on the lane spot (sx, sy), the leap along the lane (at(d, c): d along it from c)"""
    def __init__(self, R, spots, srange):
        self.R = R
        k, (dx, dy) = lane(spots)
        self.home = CS.swap_home(spots, k)
        self.sx, self.sy, _ = spots[k]; self.dx, self.dy = dx, dy
        self.aim = CS.aim_of(dx, dy)
        self.leap_dist = min(1.0, LEAP_D / srange)   # the super's share of its range for a LEAP_D leap

    def at(self, d, c=None):
        c = (self.sx, self.sy) if c is None else c
        return (c[0] + self.dx * d, c[1] + self.dy * d)

    def cast(self):
        """fill the super, leap -> the response of the cast step"""
        self.R.fill_super()
        return self.R.step({0: CS.act(CS.SUPER, self.aim, self.leap_dist)}, 1)

    def put(self, pos, i, d_put, c, what):
        """put players at pos, EDGE_STEPS steps -> (last response, player i's HP loss, its distance from c); prints the line"""
        r, low = self.R.place(pos); r, low, _ = self.R.watch(EDGE_STEPS, low=low)
        print("damian_check: %s: HP %d -> %d, %.0f -> %.0f u from the centre (tick %d)" %
              (what, r.pl[i].max_hp, low[i], d_put, dist(r, i, c), r.tick), flush=True)
        return r, int(r.pl[i].max_hp) - low[i], dist(r, i, c)


def leap(S):
    """scene 1: an enemy at LEAP_T, his teammate at TEAM_T, the pit's centre where he lands -> (problems, the pit's centre,
    the landing tick or None, the cast tick)"""
    R, at = S.R, S.at
    r, _ = R.place({**S.home, 0: (S.sx, S.sy), ENEMY: at(LEAP_T), MATE: at(TEAM_T)}); hp9 = int(r.pl[ENEMY].max_hp)
    r = S.cast(); t_fire = int(r.tick); low = {}; R._low(r, low); land = None
    for _ in range(LAND_STEPS):
        r = R.step(); R._low(r, low)
        if land is None and not r.pl[0].leaping and int(r.tick) > t_fire + 2: land = int(r.tick)
    c = (r.pl[0].x, r.pl[0].y)
    print("damian_check: leap: fired tick %d, landed by tick %s at %.0f u (want %d), enemy HP %d -> %d" %
          (t_fire, land, float(np.hypot(c[0] - S.sx, c[1] - S.sy)), LEAP_D, hp9, low[ENEMY]), flush=True)
    return ([] if low[ENEMY] >= hp9 else ["the landing took %d" % (hp9 - low[ENEMY])]), c, land, t_fire


def edge_scenes(S, ex, c, land, t_fire):
    """scenes 2-5 in the pit centred at c -> [(scene, problems)]"""
    at = S.at; d_put = ARENA_R - EDGE_IN; out = []
    # 2. his teammate at the -d edge
    r, loss, d = S.put({MATE: at(-d_put, c), ENEMY: at(ASIDE, c), 0: c}, MATE, d_put, c, "teammate at the edge")
    out.append(("teammate at the edge: untouched", judge_bounce(loss, d_put, d, ex, ally=True)))
    # 3. the enemy (inside since the landing) at the -d edge
    r, loss, d = S.put({ENEMY: at(-d_put, c), MATE: at(ASIDE, c)}, ENEMY, d_put, c, "enemy at the edge")
    out.append(("enemy inside at a speaker: bounced in, hit", judge_bounce(loss, d_put, d, ex)))
    # 4. the opposite speaker (+d edge)
    r, low = S.R.place({ENEMY: at(d_put, c)}); r, low, _ = S.R.watch(EDGE_STEPS, low=low); t_end = int(r.tick)
    print("damian_check: enemy at the opposite speaker: HP %d -> %d, %.0f -> %.0f u from the centre (tick %d, pit up %d)" %
          (r.pl[ENEMY].max_hp, low[ENEMY], d_put, dist(r, ENEMY, c), t_end, (land or t_fire) + ARENA_T), flush=True)
    bad = judge_bounce(int(r.pl[ENEMY].max_hp) - low[ENEMY], d_put, dist(r, ENEMY, c), ex)
    if t_end > (land or t_fire) + ARENA_T: bad.append("the scene ran past the pit's 5 s: void")
    out.append(("the opposite speaker still bounces and hits", bad))
    # 5. the first speaker again, walking out
    r, low = S.R.place({ENEMY: at(-d_put, c)})
    r, low, _ = S.R.watch(WALK_STEPS, {ENEMY: (dir_of(-S.dx, -S.dy), CS.NONE, 0.0, 0.0)}, low)
    print("damian_check: enemy walking out at the same speaker: HP %d -> %d, ends %.0f u from the centre (tick %d)" %
          (r.pl[ENEMY].max_hp, low[ENEMY], dist(r, ENEMY, c), r.tick), flush=True)
    out.append(("a speaker breaks after a bounce", judge_cross(int(r.pl[ENEMY].max_hp) - low[ENEMY], dist(r, ENEMY, c))))
    return out


def walk_in(S, ex):
    """scene 6: a second pit (the first one over): an enemy outside walks in -> [(scene, problems)]"""
    R = S.R
    R.place(S.home); R.watch(PIT_OVER_STEPS)
    r, _ = R.place({0: (S.sx, S.sy)}); S.cast(); r, _, _ = R.watch(LAND_WATCH); c2 = (r.pl[0].x, r.pl[0].y)
    far = dist(r, OUTSIDER, c2); d_out = ARENA_R + EDGE_OUT
    r, low = R.place({OUTSIDER: S.at(-d_out, c2)}); d_max = dist(r, OUTSIDER, c2); walk = {OUTSIDER: (dir_of(S.dx, S.dy), CS.NONE, 0.0, 0.0)}; ds = []
    for _ in range(WALK_IN):
        r, low, _ = R.watch(1, walk, low); ds.append(int(dist(r, OUTSIDER, c2))); d_max = max(d_max, ds[-1])
    print("damian_check: enemy outside (%.0f u away at the landing) walking in: HP %d -> %d, distance by step %s" %
          (far, r.pl[OUTSIDER].max_hp, low[OUTSIDER], ds), flush=True)
    bad = judge_bounce(int(r.pl[OUTSIDER].max_hp) - low[OUTSIDER], d_out, d_max, ex, inward=False)
    if far <= ARENA_R: bad.append("it was inside at the landing: void")
    return [("enemy outside: bounced away unhurt", bad), ("... then walks in at the broken speaker", judge_cross(0, ds[-1], outward=False))]


def main():
    a = CS.args(__doc__)
    if a.check: return _check()
    ex = table(); spots = SA.find_spots(SA.MAP); srange = SA.expected("Gladiator")["range"]
    print("damian_check: expected (x2 power level): %s" % ex, flush=True)
    inst, secs = CS.boot("damian", a.host_args)
    print("damian_check: host ready in %.0f s" % secs, flush=True)
    fails = {}
    try:
        CS.new_battle(inst, SEED + a.seed, NAMES)
        R = Run(inst); R.step(ticks=10)
        S = Scene(R, spots, srange); R.place(S.home)
        fails["the leap's landing deals nothing"], c, land, t_fire = leap(S)
        for k, v in edge_scenes(S, ex, c, land, t_fire): fails[k] = v
        for k, v in walk_in(S, ex): fails[k] = v
    finally:
        inst.close()
    CS.report(fails, "damian_check")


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
