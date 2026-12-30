"""How close fastsim is to the real game, brawler by brawler: the scenes super_audit.py played on the host, played again here.

    python -m checks.super_audit --attack --n 2; python -m checks.super_audit --n 2      # the real game: every attack and super at a standing target (3 minutes each)
    python -m fastsim.parity [--show 40]                                   # the same distances and watch times here -> what differs
Per brawler: damage to the target, how far the shooter moved, the target was pushed or pulled, self heal, summons. A value
agrees within 20 % or a third of a tile / 150 HP. The game's scenes have one target that stands still, so spread, wall hits and
long fights are covered by the battle statistics instead (python -m fastsim.parity --battles: native bots there, scripted here)."""
import argparse, json, os
import numpy as np
import fastsim as F

WALLS = 60


def arena():
    """an open 60 x 60 map with walls around"""
    c = np.zeros((WALLS, WALLS), np.uint8); c[0] = c[-1] = 3; c[:, 0] = c[:, -1] = 3; z = np.array([(3000 + 1500 * i, 1500) for i in range(10)], np.float32); f = lambda a: np.ascontiguousarray(a, np.float32); return ("arena", WALLS, WALLS, c.reshape(-1), f(z[:, 0]), f(z[:, 1]), f(np.zeros(0)), f(np.zeros(0)))


def scene(L, br, tgt, m, fire, watch):
    """one attempt again: shooter at the middle, target d away, both standing -> measurements"""
    w = np.zeros(L.WORLD, np.uint8); P = w.ctypes.data; b = np.full(10, tgt, np.int32); b[0] = br; L.fs_reset(P, 0, b, F.seats(10, bot=0).reshape(-1), 7); g = lambda i: (lambda o: (L.fs_get(P, i, o), o)[1])(np.zeros(16, np.float32))
    for i in range(2, 10): L.fs_put(P, i, 600 + 600 * i, 17000, 1e7, 0, 0, 0)
    x, y = 9000., 9000.; a = 0.0; d = float(m["d"]); L.fs_put(P, 0, x, y, float(m["max_hp"]), 3, 1, 0); hp = float(m['thp0']) if F.kit_tables()['sk'][1][int(F.rows()[1][br][7 if fire == 2 else 6])][2] > 0 else 1e6; L.fs_put(P, 1, x + d, y, hp, 0, 0, 0); hurt0 = float(m["max_hp"] - m["hp0"])
    L.fs_do(P, 0, 0, fire, a, float(m["super_dist"]) * F.kit_tables()["sk"][1][int(F.rows()[1][br][7 if fire == 2 else 6])][6]); mv = push = pull = 0; un = 0; s = []
    for t in range(watch):
        L.fs_run(P, 1); o, q = g(0), g(1); mv = max(mv, np.hypot(o[0] - x, o[1] - y)); e = q[0] - x - d; push = max(push, abs(e)); pull = max(pull, -e); un = max(un, o[8]); s.append(hp - q[2])
    return dict(damage=max(s), move=mv, push=push, pull=pull, summon=un, first=next((t for t, v in enumerate(s) if v > 0), -1))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--show", type=int, default=200); ap.add_argument("--dir", default=os.path.expanduser(os.environ.get("SIM_WORK", "work"))); ap.add_argument("--only", default=""); a = ap.parse_args()
    L = F.lib(); T = F.kit_tables(); F.load(L, {k: t[1] for k, t in T.items()}, [arena()]); names = F.rows()[0]; tot = {}; bad = {}
    for fire, fn in ((1, "super_audit_attack.json"), (2, "super_audit.json")):
        p = os.path.join(a.dir, fn)
        if not os.path.exists(p): print("no", fn); continue
        for r in (lambda z: z if isinstance(z, list) else list(z.values()))(json.load(open(p))["brawlers"]):
            if r["name"] not in names or (a.only and r["name"] not in a.only.split(",")): continue
            at = [x for x in r["attempts"] if x["m"].get("consumed")]
            if not at: continue
            best = max(at, key=lambda x: (x["class"] == "works", x["m"].get("damage", 0))); m = best["m"]; dead = m.get("target_dead"); z = scene(L, names.index(r["name"]), 0, m, fire, int(m.get("watch_ticks", 51)) + 2); out = []
            for k, tol in (("damage", 150), ("move", 100), ("push", 100), ("pull", 100)):
                h, s = float(m.get(k) or 0), float(z[k]); h = h if k != "damage" else float(m.get("damage") or 0)
                if k in ("push", "pull") and fire == 1 and h < 100 and s < 100: continue
                ok = abs(h - s) <= max(tol, .2 * max(h, s)) or (k == "damage" and dead and s >= h * .9); tot.setdefault((fire, k), []).append(ok)
                if not ok: out.append("%s %d here %d" % (k, h, s))
            hs = len(m.get("summons") or []); ok = (hs > 0) == (z["summon"] > 0); tot.setdefault((fire, "summon"), []).append(ok)
            if not ok: out.append("summons %d here %d" % (hs, z["summon"]))
            if out: bad[(fire, r["name"])] = (r["display"], m["d"], out, best["what"][:120])
    for (f, k), v in sorted(tot.items()): print("%-6s %-7s %3d of %3d agree" % (("attack", "super")[f - 1], k, sum(v), len(v)))
    for (f, n), (disp, d, out, what) in list(bad.items())[:a.show]: print("%s %s (%s) at %d: %s   [game: %s]" % (("attack", "super")[f - 1], disp, n, d, "; ".join(out), what))


if __name__ == "__main__": main()
