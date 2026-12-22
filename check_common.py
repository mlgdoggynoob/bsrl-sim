"""Shared pieces of the scripted live checks doug_check, fury_check, glowy_check, gigi_check, damian_check, draco_check and
gray_check: the command line, the host boot, a battle's reset on super_audit.MAP, the scripted player `Run` (every player
idle unless told, native AI off, the state read every step), the corridor pick, the start positions and the scene report.
python -m check_common   (no host: the assert self-check)"""
import argparse, math, sys, time
import super_audit as SA

# NbeAction (move_dir, fire, aim_deg, super_dist): move_dir -1 stands still; fire 0 nothing, 1 the main attack, 2 the super,
# 3 the gadget, 4 the hypercharge
STAND = -1
NONE, ATTACK, SUPER, GADGET, HYPER = 0, 1, 2, 3, 4
IDLE = (STAND, NONE, 0.0, 0.0)
TEAMS_OF_TWO = [1, 2, 3, 4, 5] * 2   # div team_groups: players i and i + 5 on one team (0+5, 1+6, ...)
PLACE_STEPS = 3      # steps after a teleport before the scene goes on (the placement lands in the next tick)


def args(doc):
    """the scripts' command line: --check (no host), --seed, --host-args"""
    ap = argparse.ArgumentParser(description=doc.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="self-check of the judging (no host)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--host-args", default="", help="extra game host arguments")
    return ap.parse_args()


def boot(tag, host_args):
    """start a game host and wait for it -> the instance (prints '<tag>_check: host ready in N s')"""
    from nbpc.instance import Instance
    inst = Instance(0, tag=tag, extra_args=host_args.split()); t0 = time.time(); inst.start(); inst.wait_ready()
    print("%s_check: host ready in %.0f s" % (tag, time.time() - t0), flush=True)
    return inst


def battle(inst, seed, names, teams=True, **extra):
    """reset a battle on super_audit.MAP (storm off, every native AI off) with the brawlers `names` (teams of two unless
    teams is False; extra: more div keys, after team_groups) -> the div (a later battle may change and reuse it)"""
    from nbpc import diversity as D
    div = D.make_div(location=SA.MAP, chr=names)
    if teams: div["team_groups"] = TEAMS_OF_TWO
    div.update(extra)
    inst.reset(seed, gas=0, flags=0, native_mask=0, obs_mask=0, div=div)
    return div


def reset(inst, seed, div):
    """a further battle with the div of `battle` (changed by the caller)"""
    inst.reset(seed, gas=0, flags=0, native_mask=0, obs_mask=0, div=div)


def lane(spots):
    """(spot index, direction) of the first spot with a clear corridor both ways along one direction"""
    for k, (_, _, dirs) in enumerate(spots):
        for d in dirs:
            if (-d[0], -d[1]) in dirs: return k, d
    raise RuntimeError("no spot with a corridor both ways")


def swap_home(spots, k):
    """every player at its own spot, player 0 and player k swapped (player 0 on spot k)"""
    home = {i: spots[i][:2] for i in range(10)}; home[0], home[k] = home[k], home[0]
    return home


def deltas(hp0, tr):
    """[(tick, HP change)] of a watch [(tick, hp)] that started at hp0, non-zero changes only"""
    out, h = [], hp0
    for t, hp in tr:
        if hp != h: out.append((t, hp - h)); h = hp
    return out


def dir_of(dx, dy):
    """move_dir 0..15 (22.5 degree steps, x right, y down) of a vector"""
    return int(round(math.degrees(math.atan2(dy, dx)) / 22.5)) % 16


def act(fire, aim, dist=0.0, move=STAND):
    """one player's action: fire (ATTACK, SUPER, ...) aimed at aim degrees, dist the super's / throw's share of its range"""
    return (move, fire, aim, dist)


class Run:
    """a scripted battle: every player idle unless told, native AI off, every response with the state (F_STATE)"""
    def __init__(self, inst):
        from nbpc import proto as P
        self.inst, self.P = inst, P
        self.idle = {i: IDLE for i in range(10)}

    def step(self, acts=None, ticks=2):
        a = dict(self.idle); a.update(acts or {})
        return self.inst.step(actions=a, ticks=ticks, flags=self.P.F_STATE, native_mask=0)

    def teleport(self, pos):
        """teleport (and heal) players {i: (x, y)}, their AI off and unprotected (applied in the next tick)"""
        self.inst.setup(positions={i: (int(x), int(y)) for i, (x, y) in pos.items()}, ai_off=list(range(10)), unprotect=list(range(10)))

    def place(self, pos):
        """teleport players, PLACE_STEPS steps of 2 ticks -> the last response"""
        self.teleport(pos)
        for _ in range(PLACE_STEPS): r = self.step(ticks=2)
        return r

    def fill_super(self, **kw):
        """fill player 0's super (kw: more setup, e.g. hyper_fill), one tick -> the response"""
        self.inst.setup(super_fill=[0], **kw)
        return self.step(ticks=1)


def report(name, fails):
    """print one line per scene ({scene: [problems]}) and the count, exit 1 if any failed"""
    bad = 0
    for k, v in fails.items():
        print(("FAIL " if v else "ok   ") + k + ("" if not v else ": " + "; ".join(v))); bad += bool(v)
    print("%s: %d of %d scenes ok" % (name, len(fails) - bad, len(fails)))
    sys.exit(1 if bad else 0)


def _check():
    sp = [(0, 0, [(1, 0), (0, 1)]), (0, 0, [(0, 1), (-1, 0), (0, -1)])]
    assert lane(sp) == (1, (0, 1))
    try: lane(sp[:1]); assert False
    except RuntimeError: pass
    spots = [(i * 10.0, i * 20.0, []) for i in range(10)]
    h = swap_home(spots, 3)
    assert h[0] == (30.0, 60.0) and h[3] == (0.0, 0.0) and h[5] == (50.0, 100.0) and len(h) == 10
    assert deltas(100, [(1, 100), (2, 90), (3, 90), (4, 95)]) == [(2, -10), (4, 5)] and deltas(5, []) == []
    assert [dir_of(*v) for v in ((1, 0), (0, 1), (-1, 0), (0, -1), (1, 1))] == [0, 4, 8, 12, 2]
    assert act(SUPER, 90.0, 0.5) == (-1, 2, 90.0, 0.5) and act(ATTACK, 0.0) == (-1, 1, 0.0, 0.0) and IDLE == (-1, 0, 0.0, 0.0)
    log = []

    class Inst:
        def setup(self, **kw): log.append(("setup", kw))
        def step(self, **kw): log.append(("step", kw)); return len(log)
        def reset(self, seed, **kw): log.append(("reset", seed, kw))

    R = Run.__new__(Run); R.inst, R.idle = Inst(), {i: IDLE for i in range(10)}
    R.P = type("P", (), {"F_STATE": 1})
    assert R.place({2: (10.6, 20.2)}) == 4 and log[0] == ("setup", dict(positions={2: (10, 20)}, ai_off=list(range(10)), unprotect=list(range(10))))
    assert [e[1]["ticks"] for e in log[1:]] == [2, 2, 2] and log[1][1]["actions"] == R.idle and log[1][1]["native_mask"] == 0
    log.clear(); R.step({3: act(ATTACK, 45.0)}, 1)
    assert log[0][1]["actions"][3] == (-1, 1, 45.0, 0.0) and log[0][1]["actions"][4] == IDLE and log[0][1]["ticks"] == 1
    log.clear(); R.fill_super(hyper_fill=[]); assert log[0] == ("setup", {"super_fill": [0], "hyper_fill": []}) and log[1][1]["ticks"] == 1
    try:
        from nbpc import diversity as D
        log.clear(); div = battle(Inst(), 7, [SA.FILLER] * 10, hyper=[0])
        assert list(div)[-2:] == ["team_groups", "hyper"] and log[0][:2] == ("reset", 7) and log[0][2]["div"] is div
        assert log[0][2]["gas"] == 0 and log[0][2]["native_mask"] == 0 and div["team_groups"] == TEAMS_OF_TWO
        assert "team_groups" not in battle(Inst(), 7, [SA.FILLER] * 10, teams=False)
    except (OSError, KeyError, StopIteration):
        print("check_common: no game tables, the battle div is not checked")
    print("check_common ok: lane pick, start positions, HP deltas, move dirs, actions, Run step / place / fill, battle div")


if __name__ == "__main__":
    _check()
