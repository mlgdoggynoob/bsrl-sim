"""Shared pieces of the one-boot live checks of brawler scenes: charge_check, bolt_check, ash_check, chester_check,
clancy_check, rail_check, berry_check and meeple_check (supers), doug_check, fury_check, glowy_check, gigi_check, damian_check,
draco_check, gray_check, surge_check, nani_check, live_numbers_check, pearl_check, jae_yong_check, nori_check, pierce_check, sp1_check, sp2_check, sp3_check, sp4_check, sp5_check and sp6_check (scripted scenes). Here: the actions (fire kinds, IDLE, act), the command line, the host boot,
a battle's div and reset (`battle`: a runner after SETTLE ticks; `new_battle`: the div of a battle with these brawlers,
teams of two by default), the scene runner `Scene` (every player idle and every native AI off unless a scene says
otherwise, the state read every step; step, teleport, place, fill a super, cast it, read the live map), aim angles and
move_dirs, the lane picks on super_audit.find_spots spots, start positions, HP deltas and the scene report (one ok / FAIL
line a scene, then the exit code). No scene and no judging lives here: those stay in each check script.
python -m checks.check_scene   (self-check, no host: actions, aim angles, move dirs, lane picks, lane geometry, start positions,
HP deltas, the runner's host calls, the report lines and exit codes, the command line, the battle div)"""
import argparse, math, sys, time
import numpy as np
from checks import super_audit as SA

TILE = SA.TILE
PLAYERS = 10                  # Showdown slots; a check battle fills all of them
# NbeAction (move_dir, fire, aim_deg, super_dist): move_dir -1 stands still; fire 0 nothing, 1 the main attack, 2 the super,
# 3 the gadget, 4 the hypercharge (5, the main attack held: Nori's rod cast, nori_check)
STAND = -1
NONE, ATTACK, SUPER, GADGET, HYPER = 0, 1, 2, 3, 4
IDLE = (STAND, NONE, 0.0, 0.0)   # stand still, fire nothing
SETTLE = 10                   # ticks stepped after a reset before a scene starts (the spawn settles)
PLACE_STEPS = 3               # 2-tick steps after a teleport (the host applies it in the next tick, the positions settle)
TEAMS_OF_TWO = [1, 2, 3, 4, 5] * 2   # div team_groups: players i and i + 5 on one team (0+5, 1+6, ...)


def aim_of(dx, dy):
    """the aim (degrees) of direction (dx, dy)"""
    return float(np.degrees(np.arctan2(dy, dx)))


def dir_of(dx, dy):
    """move_dir 0..15 (22.5 degree steps, x right, y down) of a vector"""
    return int(round(math.degrees(math.atan2(dy, dx)) / 22.5)) % 16


DIRS = {d: dir_of(*d) for d in ((1, 0), (0, 1), (-1, 0), (0, -1))}   # unit step -> move_dir: 0, 4, 8, 12


def act(fire, aim, dist=0.0, move=STAND):
    """one player's action: fire (ATTACK, SUPER, ...) aimed at aim degrees, dist the super's / throw's share of its range"""
    return (move, fire, aim, dist)


def parser(doc, check_help="self-check of the judging (no host)", host_help="extra game host arguments", add=None):
    """the check scripts' command line: --check, (add(ap)'s own options), --seed, --host-args"""
    ap = argparse.ArgumentParser(description=doc.split("\n")[0])
    ap.add_argument("--check", action="store_true", help=check_help)
    if add: add(ap)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--host-args", default="", help=host_help)
    return ap


def args(doc):
    """the parsed command line of a script with no options of its own: --check (no host), --seed, --host-args"""
    return parser(doc).parse_args()


def boot(tag, host_args):
    """start one game host and wait until it is ready -> (instance, seconds it took)"""
    from nbpc.instance import Instance
    inst = Instance(0, tag=tag, extra_args=host_args.split()); t0 = time.time(); inst.start(); inst.wait_ready()
    return inst, time.time() - t0


def div(names):
    """a battle's diversity on super_audit.MAP with these brawlers in slots 0..9"""
    from nbpc import diversity as D
    return D.make_div(location=SA.MAP, chr=names)


def reset(inst, seed, dv, gas=0):
    """a new battle with div dv (no native AI, no observation, storm on only with gas=1)"""
    inst.reset(seed, gas=gas, flags=0, native_mask=0, obs_mask=0, div=dv)


def battle(inst, seed, dv, cls=None, gas=0):
    """reset, a runner of class cls (Scene) on it, SETTLE ticks -> the runner"""
    reset(inst, seed, dv, gas); R = (cls or Scene)(inst); R.step(ticks=SETTLE)
    return R


def new_battle(inst, seed, names, teams=True, **extra):
    """reset a battle (storm off) with the brawlers `names` (teams of two unless teams is False; extra: more div keys,
    after team_groups) -> the div (a later battle may change it and reuse it with reset)"""
    dv = div(names)
    if teams: dv["team_groups"] = TEAMS_OF_TWO
    dv.update(extra)
    reset(inst, seed, dv)
    return dv


class Scene:
    """one battle's runner: step with every player idle but the ones acts names, native AI off, the state flag on"""
    def __init__(self, inst):
        from nbpc import proto as P
        self.inst, self.P = inst, P
        self.idle = {i: IDLE for i in range(PLAYERS)}

    def step(self, acts=None, ticks=2, map_=False):
        P = self.P; a = dict(self.idle); a.update(acts or {})
        return self.inst.step(actions=a, ticks=ticks, flags=P.F_STATE | (P.F_MAP if map_ else 0), native_mask=0, **self.step_args())

    def step_args(self):
        """extra keyword arguments of every host step (none here; charge_check adds its forced storm ring)"""
        return {}

    def teleport(self, pos):
        """teleport (and heal) players {i: (x, y)}, every AI off and spawn protection off for all (applied in the next tick)"""
        self.inst.setup(positions={i: (int(x), int(y)) for i, (x, y) in pos.items()}, ai_off=list(range(PLAYERS)), unprotect=list(range(PLAYERS)))

    def place(self, pos):
        """teleport players, then PLACE_STEPS steps of 2 ticks -> the last response"""
        self.teleport(pos)
        for _ in range(PLACE_STEPS): r = self.step(ticks=2)   # ticks named: a runner may step 1 tick by default (gray_check)
        return r

    def fill_super(self, s=0, **kw):
        """fill player s's super (kw: more setup, e.g. hyper_fill), one tick -> the response"""
        self.inst.setup(super_fill=[s], **kw)
        return self.step(ticks=1)

    def cast(self, s, aim, sd):
        """fill player s's super, one tick, then fire it at aim with super_dist sd (one tick) -> that response"""
        self.fill_super(s)
        return self.step({s: act(SUPER, aim, sd)}, 1)

    def tiles(self):
        """the live map's tile ids (H, W)"""
        r = self.step(map_=True); return self.inst.map_tiles().reshape(r.map_h, r.map_w)


def home(spots, n=PLAYERS):
    """{i: (x, y)}: every player on its own find_spots spot"""
    return {i: spots[i][:2] for i in range(n)}


def swap_home(spots, k):
    """every player at its own spot, player 0 and player k swapped (player 0 on spot k)"""
    h = home(spots); h[0], h[k] = h[k], h[0]
    return h


def lane(spots):
    """(spot index, direction) of the first spot with a clear corridor both ways along one direction"""
    for k, (_, _, dirs) in enumerate(spots):
        for d in dirs:
            if (-d[0], -d[1]) in dirs: return k, d
    raise RuntimeError("no spot with a corridor both ways")


class Lane:
    """a straight lane of tiles from tile (x0, y0) along the unit step (dx, dy)"""
    def __init__(self, x0, y0, dx, dy):
        self.x0, self.y0, self.dx, self.dy = x0, y0, dx, dy
        self.md = DIRS[(dx, dy)]                      # its move_dir
        self.aim = aim_of(dx, dy)

    def at(self, k):
        """lane tile k's centre (k may be fractional)"""
        return ((self.x0 + 0.5 + k * self.dx) * TILE, (self.y0 + 0.5 + k * self.dy) * TILE)

    def along(self, p):
        """a player's progress along the lane from tile 0's centre (u)"""
        return (p.x - (self.x0 + 0.5) * TILE) * self.dx + (p.y - (self.y0 + 0.5) * TILE) * self.dy


def deltas(hp0, tr):
    """[(tick, HP change)] of a watch [(tick, hp)] that started at hp0, non-zero changes only"""
    out, h = [], hp0
    for t, hp in tr:
        if hp != h: out.append((t, hp - h)); h = hp
    return out


def scene_line(k, v):
    """a scene's report line: ok or FAIL with its problems"""
    return ("FAIL " if v else "ok   ") + k + ("" if not v else ": " + "; ".join(v))


def report(fails, tag=None, line=scene_line):
    """print one line a scene (line(name, problems)), then '<tag>: n of m scenes ok' (no tag: none); exit 1 when one failed"""
    bad = 0
    for k, v in fails.items():
        print(line(k, v)); bad += bool(v)
    if tag: print("%s: %d of %d scenes ok" % (tag, len(fails) - bad, len(fails)))
    sys.exit(1 if bad else 0)


def _check():
    import io, contextlib
    assert IDLE == (-1, 0, 0.0, 0.0) and act(SUPER, 90.0, 0.5) == (-1, 2, 90.0, 0.5) and act(ATTACK, 0.0) == (-1, 1, 0.0, 0.0)
    assert aim_of(1, 0) == 0.0 and aim_of(0, 1) == 90.0 and aim_of(-1, 0) == 180.0 and aim_of(0, -1) == -90.0
    assert DIRS == {(1, 0): 0, (0, 1): 4, (-1, 0): 8, (0, -1): 12} and dir_of(1, 1) == 2
    assert all(DIRS[d] == int(round(aim_of(*d) / 22.5)) % 16 for d in DIRS)   # the 16 move_dirs agree with the aim
    sp = [(0, 0, [(1, 0), (0, 1)]), (0, 0, [(0, 1), (-1, 0), (0, -1)])]
    assert lane(sp) == (1, (0, 1))
    try: lane(sp[:1]); raise AssertionError("a lane with no corridor both ways")
    except RuntimeError: pass
    assert home([(1.0, 2.0, []), (3.0, 4.0, [])], 2) == {0: (1.0, 2.0), 1: (3.0, 4.0)}
    spots = [(i * 10.0, i * 20.0, []) for i in range(PLAYERS)]
    h = swap_home(spots, 3)
    assert h[0] == (30.0, 60.0) and h[3] == (0.0, 0.0) and h[5] == (50.0, 100.0) and len(h) == PLAYERS
    assert deltas(100, [(1, 100), (2, 90), (3, 90), (4, 95)]) == [(2, -10), (4, 5)] and deltas(5, []) == []
    L = Lane(2, 3, 0, -1)
    assert L.md == 12 and L.aim == -90.0 and L.at(0) == (750.0, 1050.0) and L.at(1.5) == (750.0, 600.0)

    class P: x, y = 750.0, 450.0
    assert L.along(P) == 600.0

    log = []                     # the runner's host calls, on a fake instance

    class Inst:
        def setup(self, **kw): log.append(("setup", kw))
        def step(self, **kw): log.append(("step", kw)); return len(log)
        def reset(self, seed, **kw): log.append(("reset", seed, kw))

    R = Scene.__new__(Scene); R.inst, R.idle = Inst(), {i: IDLE for i in range(PLAYERS)}
    R.P = type("P", (), {"F_STATE": 1, "F_MAP": 4})
    every = list(range(PLAYERS))
    assert R.place({2: (10.6, 20.2)}) == 4 and log[0] == ("setup", dict(positions={2: (10, 20)}, ai_off=every, unprotect=every))
    assert [e[1]["ticks"] for e in log[1:]] == [2, 2, 2] and log[1][1]["actions"] == R.idle and log[1][1]["native_mask"] == 0
    assert all(e[1]["flags"] == 1 for e in log[1:])
    log.clear(); R.step({3: act(ATTACK, 45.0)}, 1)
    assert log[0][1]["actions"][3] == (-1, 1, 45.0, 0.0) and log[0][1]["actions"][4] == IDLE and log[0][1]["ticks"] == 1
    log.clear(); R.step(map_=True); assert log[0][1]["flags"] == 5 and list(log[0][1]) == ["actions", "ticks", "flags", "native_mask"]
    log.clear(); R.fill_super(hyper_fill=[]); assert log[0] == ("setup", {"super_fill": [0], "hyper_fill": []}) and log[1][1]["ticks"] == 1
    log.clear(); R.cast(4, 30.0, 0.5)
    assert [e[0] for e in log] == ["setup", "step", "step"] and log[0][1] == {"super_fill": [4]}
    assert log[1][1]["ticks"] == 1 and log[2][1]["ticks"] == 1 and log[2][1]["actions"][4] == (-1, 2, 30.0, 0.5)
    log.clear(); reset(Inst(), 5, {"x": 1}, gas=1)
    assert log == [("reset", 5, dict(gas=1, flags=0, native_mask=0, obs_mask=0, div={"x": 1}))]

    assert scene_line("a", []) == "ok   a" and scene_line("b", ["x", "y"]) == "FAIL b: x; y"
    for fails, tag, code, out in (({"a": [], "b": ["x"]}, "t", 1, "ok   a\nFAIL b: x\nt: 1 of 2 scenes ok\n"),
                                  ({"a": []}, "t", 0, "ok   a\nt: 1 of 1 scenes ok\n"), ({"a": []}, None, 0, "ok   a\n")):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try: report(fails, tag)
            except SystemExit as e: got = e.code
        assert got == code and buf.getvalue() == out, (got, buf.getvalue())
    ap = parser("first line\nmore", add=lambda a: a.add_argument("--only"))
    a = ap.parse_args(["--seed", "3", "--only", "x"])
    assert ap.description == "first line" and a.seed == 3 and a.only == "x" and not a.check and a.host_args == ""
    assert [x.dest for x in ap._actions][1:] == ["check", "only", "seed", "host_args"]
    argv = sys.argv; sys.argv = ["x", "--check", "--host-args", "a b"]
    try: a = args("doc")
    finally: sys.argv = argv
    assert a.check and a.seed == 0 and a.host_args == "a b"
    try:
        log.clear(); dv = new_battle(Inst(), 7, [SA.FILLER] * PLAYERS, hyper=[0])
        assert list(dv)[-2:] == ["team_groups", "hyper"] and log[0][:2] == ("reset", 7) and log[0][2]["div"] is dv
        assert log[0][2]["gas"] == 0 and log[0][2]["native_mask"] == 0 and dv["team_groups"] == TEAMS_OF_TWO
        assert "team_groups" not in new_battle(Inst(), 7, [SA.FILLER] * PLAYERS, teams=False)
    except (OSError, KeyError, StopIteration):
        print("check_scene: no game tables, the battle div is not checked")
    print("check_scene ok: actions, aim angles, move dirs, lane picks, lane geometry, start positions, HP deltas, "
          "runner step / teleport / place / fill / cast, reset, report lines and exit codes, command line, battle div")


if __name__ == "__main__":
    _check()
