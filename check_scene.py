"""Shared pieces of the one-boot live checks of brawler supers (charge_check, bolt_check, ash_check, chester_check,
clancy_check, rail_check, berry_check): the host boot, a battle's reset, the scene runner (every player idle and every native
AI off unless a scene says otherwise; step, place, fire a super, read the live map), the aim angle of a direction, the lane
picks on super_audit.find_spots spots and the scene report (one ok / FAIL line a scene, then the exit code). No scene and no
judging lives here: those stay in each check script.
python -m check_scene   (self-check, no host: aim angles, lane picks, lane geometry, the report lines and exit codes)"""
import argparse, sys, time
import numpy as np
import super_audit as SA

TILE = SA.TILE
PLAYERS = 10                  # Showdown slots; a check battle fills all of them
IDLE = (-1, 0, 0.0, 0.0)      # (move_dir, fire, aim, super_dist): stand still, fire nothing
SETTLE = 10                   # ticks stepped after a reset before a scene starts (the spawn settles)
PLACE_STEPS = 3               # 2-tick steps after a setup that moves players (the host applies it, the positions settle)
FIRE_ATTACK, FIRE_SUPER = 1, 2   # the fire field of an action: main attack / super
DIRS = {(1, 0): 0, (0, 1): 4, (-1, 0): 8, (0, -1): 12}   # unit step -> move_dir (16 directions, pi / 8 each)


def aim_of(dx, dy):
    """the aim (degrees) of direction (dx, dy)"""
    return float(np.degrees(np.arctan2(dy, dx)))


def parser(doc, check_help="self-check of the judging (no host)", host_help="extra game host arguments", add=None):
    """the check scripts' command line: --check, (add(ap)'s own options), --seed, --host-args"""
    ap = argparse.ArgumentParser(description=doc.split("\n")[0])
    ap.add_argument("--check", action="store_true", help=check_help)
    if add: add(ap)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--host-args", default="", help=host_help)
    return ap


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
    """a new battle (no native AI, no observation, storm on only with gas=1)"""
    inst.reset(seed, gas=gas, flags=0, native_mask=0, obs_mask=0, div=dv)


def battle(inst, seed, dv, cls=None, gas=0):
    """reset, a runner of class cls (Scene) on it, SETTLE ticks -> the runner"""
    reset(inst, seed, dv, gas); R = (cls or Scene)(inst); R.step(ticks=SETTLE)
    return R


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

    def place(self, pos):
        """move players {i: (x, y)} (AI off, spawn protection off for all), then PLACE_STEPS steps -> the last response"""
        self.inst.setup(positions={i: (int(x), int(y)) for i, (x, y) in pos.items()}, ai_off=list(range(PLAYERS)), unprotect=list(range(PLAYERS)))
        for _ in range(PLACE_STEPS): r = self.step()
        return r

    def cast(self, s, aim, sd):
        """fill player s's super, one tick, then fire it at aim with super_dist sd (one tick) -> that response"""
        self.inst.setup(super_fill=[s]); self.step(ticks=1)
        return self.step({s: (-1, FIRE_SUPER, aim, sd)}, 1)

    def tiles(self):
        """the live map's tile ids (H, W)"""
        r = self.step(map_=True); return self.inst.map_tiles().reshape(r.map_h, r.map_w)


def home(spots, n=PLAYERS):
    """{i: (x, y)}: every player on its own find_spots spot"""
    return {i: spots[i][:2] for i in range(n)}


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
    assert aim_of(1, 0) == 0.0 and aim_of(0, 1) == 90.0 and aim_of(-1, 0) == 180.0 and aim_of(0, -1) == -90.0
    assert all(DIRS[d] == int(round(aim_of(*d) / 22.5)) % 16 for d in DIRS)   # the 16 move_dirs agree with the aim
    sp = [(0, 0, [(1, 0), (0, 1)]), (0, 0, [(0, 1), (-1, 0), (0, -1)])]
    assert lane(sp) == (1, (0, 1))
    try: lane(sp[:1]); raise AssertionError("a lane with no corridor both ways")
    except RuntimeError: pass
    assert home([(1.0, 2.0, []), (3.0, 4.0, [])], 2) == {0: (1.0, 2.0), 1: (3.0, 4.0)}
    L = Lane(2, 3, 0, -1)
    assert L.md == 12 and L.aim == -90.0 and L.at(0) == (750.0, 1050.0) and L.at(1.5) == (750.0, 600.0)

    class P: x, y = 750.0, 450.0
    assert L.along(P) == 600.0
    assert scene_line("a", []) == "ok   a" and scene_line("b", ["x", "y"]) == "FAIL b: x; y"
    for fails, tag, code, out in (({"a": [], "b": ["x"]}, "t", 1, "ok   a\nFAIL b: x\nt: 1 of 2 scenes ok\n"),
                                  ({"a": []}, None, 0, "ok   a\n")):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try: report(fails, tag)
            except SystemExit as e: got = e.code
        assert got == code and buf.getvalue() == out, (got, buf.getvalue())
    ap = parser("first line\nmore", add=lambda a: a.add_argument("--only"))
    a = ap.parse_args(["--seed", "3", "--only", "x"])
    assert ap.description == "first line" and a.seed == 3 and a.only == "x" and not a.check and a.host_args == ""
    assert [x.dest for x in ap._actions][1:] == ["check", "only", "seed", "host_args"]
    print("check_scene ok: aim angles, move dirs, lane picks, lane geometry, report lines and exit codes, command line")


if __name__ == "__main__":
    _check()
