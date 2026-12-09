"""Shared scaffolding of the one-boot host checks (berry_check, gray_check, status_check, ...): the command line, the boot,
the verdict, a base `Run` (a battle stepped with every player idle unless told and every native AI off) and the helpers
several checks use alike. Each check keeps its scenes and judging rules; this holds only what they had word for word.
  args(doc)            --check / --seed / --host-args parser (the check adds its own options, then parse_args())
  boot(name, tag, ..)  start one host, print "<name>: host ready in N s"
  verdict(name, fails) print "ok   scene" / "FAIL scene: why" per scene and "<name>: K of N scenes ok" -> exit code
  Run                  __init__ / step / place / tiles; a check subclasses it for its own helpers
  lane(spots), dir_of(dx, dy), ratio_ok(got, base, want, tol), desc_mismatches(type, skip)
python -m check_kit     (self-check, no host)"""
import argparse, math, time


def args(doc, check_help="self-check of the judging (no host)"):
    """the parser every one-boot check starts from: its first docstring line, --check, --seed, --host-args"""
    ap = argparse.ArgumentParser(description=doc.split("\n")[0])
    ap.add_argument("--check", action="store_true", help=check_help)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--host-args", default="", help="extra game host arguments")
    return ap


def boot(name, tag, host_args, note=""):
    """start one host (instance 0, tag, the extra host arguments as one string) -> the ready Instance; prints the boot time
    and note"""
    from nbpc.instance import Instance
    inst = Instance(0, tag=tag, extra_args=host_args.split()); t0 = time.time(); inst.start(); inst.wait_ready()
    print("%s: host ready in %.0f s%s" % (name, time.time() - t0, note), flush=True)
    return inst


def verdict(name, fails):
    """fails: {scene: [problems]} -> prints one line per scene and the count; -> exit code (1 if a scene failed)"""
    bad = 0
    for k, v in fails.items():
        print(("FAIL " if v else "ok   ") + k + ("" if not v else ": " + "; ".join(v))); bad += bool(v)
    print("%s: %d of %d scenes ok" % (name, len(fails) - bad, len(fails)))
    return 1 if bad else 0


class Run:
    """one battle stepped by the check: acts {player: (move_dir, fire, aim, strength)}, the rest idle, no native AI"""
    def __init__(self, inst):
        from nbpc import proto as P
        self.inst, self.P = inst, P
        self.idle = {i: (-1, 0, 0.0, 0.0) for i in range(10)}

    def step(self, acts=None, ticks=2, map_=False):
        P = self.P; a = dict(self.idle); a.update(acts or {})
        return self.inst.step(actions=a, ticks=ticks, flags=P.F_STATE | (P.F_MAP if map_ else 0), native_mask=0)

    def place(self, pos):
        """teleport (and heal) players {i: (x, y)}, AI off and spawn protection off for all, then 3 steps of 2 ticks -> last
        response"""
        self.inst.setup(positions={i: (int(x), int(y)) for i, (x, y) in pos.items()}, ai_off=list(range(10)), unprotect=list(range(10)))
        for _ in range(3): r = self.step(ticks=2)
        return r

    def tiles(self):
        """the live map tiles (map_h x map_w)"""
        r = self.step(map_=True); return self.inst.map_tiles().reshape(r.map_h, r.map_w)


def lane(spots):
    """(spot index, direction) of the first spot with a clear corridor both ways along one direction"""
    for k, (_, _, dirs) in enumerate(spots):
        for d in dirs:
            if (-d[0], -d[1]) in dirs: return k, d
    raise RuntimeError("no spot with a corridor both ways")


def dir_of(dx, dy):
    """move_dir 0..15 (22.5 degree steps, x right, y down) of a unit vector"""
    return int(round(math.degrees(math.atan2(dy, dx)) / 22.5)) % 16


def ratio_ok(got, base, want, tol):
    """got / base within tol (relative) of want -> (ok, text)"""
    q = got / base if base else float("nan")
    return bool(base > 0 and abs(q - want) <= tol * want), "%.0f / %.0f = %.3f (want %.3f)" % (got, base, q, want)


def desc_mismatches(type, skip):
    """the cards of a type ("gadget", "star") desc_audit flags against the game's own description, minus the card names in
    skip -> ["brawler card (kind): flags"]; None: no game data"""
    try:
        import desc_audit
        rows = desc_audit.flagged(type=type)
    except (OSError, KeyError, StopIteration):
        return None
    return ["%s %s (%s): %s" % (r["brawler"], r["card"], r["kind"], ", ".join(r["flags"])) for r in rows if r["card"] not in skip]


def _check():
    import contextlib, io
    sp = [(0, 0, [(1, 0), (0, 1)]), (0, 0, [(0, 1), (-1, 0), (0, -1)])]
    assert lane(sp) == (1, (0, 1))
    try: lane(sp[:1]); raise AssertionError("lane: no corridor both ways must raise")
    except RuntimeError: pass
    assert [dir_of(*d) for d in ((1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (1, -1))] == [0, 4, 8, 12, 2, 14]
    assert ratio_ok(1150.0, 1000.0, 1.15, 0.05)[0] and not ratio_ok(1000.0, 1000.0, 1.15, 0.05)[0]
    assert not ratio_ok(3.0, 0.0, 1.0, 0.05)[0] and ratio_ok(3.0, 2.0, 1.5, 0.01)[1] == "3 / 2 = 1.500 (want 1.500)"
    out = io.StringIO()
    with contextlib.redirect_stdout(out): code = verdict("x_check", {"a": [], "b": ["one", "two"]})
    assert code == 1 and out.getvalue() == "ok   a\nFAIL b: one; two\nx_check: 1 of 2 scenes ok\n", out.getvalue()
    with contextlib.redirect_stdout(io.StringIO()): assert verdict("x_check", {"a": []}) == 0
    a = args("Doc line.\nmore").parse_args(["--seed", "3", "--host-args", "--x 1"])
    assert (a.check, a.seed, a.host_args) == (False, 3, "--x 1")

    class Inst:   # a host stand-in: records what Run sends
        def __init__(self): self.calls = []
        def step(self, **kw): self.calls.append(("step", kw)); return "r%d" % len(self.calls)
        def setup(self, **kw): self.calls.append(("setup", kw))
    try:
        from nbpc import proto as P
    except ImportError:
        print("check_kit ok: lane, dir_of, ratio_ok, verdict, args (Run skipped: no nbpc)"); return
    R = Run(Inst()); R.step({3: (4, 1, 90.0, 1.0)}, 1)
    kw = R.inst.calls[-1][1]
    assert kw["ticks"] == 1 and kw["flags"] == P.F_STATE and kw["native_mask"] == 0 and kw["actions"][3] == (4, 1, 90.0, 1.0)
    assert kw["actions"][0] == (-1, 0, 0.0, 0.0) and R.idle[3] == (-1, 0, 0.0, 0.0)
    R.step(map_=True); assert R.inst.calls[-1][1]["flags"] == P.F_STATE | P.F_MAP
    R.inst.calls = []; assert R.place({1: (10.6, 20.2)}) == "r4"
    assert R.inst.calls[0] == ("setup", dict(positions={1: (10, 20)}, ai_off=list(range(10)), unprotect=list(range(10))))
    assert [c[1]["ticks"] for c in R.inst.calls[1:]] == [2, 2, 2]
    print("check_kit ok: lane, dir_of, ratio_ok, verdict, args, Run (step, place)")


if __name__ == "__main__":
    _check()
