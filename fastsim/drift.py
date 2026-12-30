"""Check fastsim against the real game's code second by second: where do the two go apart, and by how much?

    python -m fastsim.drift --ckpt $SIM_WORK/fast/f1/last.pt --battles 30 --n 2      # records exam battles (fastsim.tape), then compares; needs the host
    python -m fastsim.drift [--tapes DIR] [--gears 0]                                   # compares again with the tapes that are there, no game
    python -m fastsim.drift --check                                                     # self-check, no game
Once a second the host's state is copied into a fastsim World (everything true, nothing hidden, the gears that fastsim knows) and both go on
for a second. Everyone does the same in both: walks where he walked in the host (at fastsim's speed) and fires what he fired there, at the
same tick, same place, same distance. What cannot be the same is kept apart: summons, areas and traps act by their own rules (rows "rest"), shots that
were in the air when the second began are only known by place, speed and damage (rows "air"), a burst or a poison that was running then is not carried over
(so "attack" counts from the first attack of the second on). A second table takes the same 1.5 seconds from every single attack and super on, long
enough for the shot to arrive.
Rows: brawler (ALL = everyone) x quantity, sorted by the difference in units of its kind (UNIT); n = how many seconds or attacks it comes from, z = the
difference over its standard error (they come from few battles: under 3 may be noise and is only in the file). Writes $SIM_WORK/fast/drift_<name>.json. A diagnostic: it changes nothing.
  walked       units walked; off = distance between the two at the end. Not those who dashed, jumped, were pushed or stunned in either
  attack       damage to brawlers by one who attacks (super: by one whose super was among it), box = to boxes
  refused      share of the host's attacks that fastsim would not start (no ammo, still busy, stunned)
  heal, gas    HP gained by one nobody hurt; HP lost by one in the gas whom nobody hurt
  reload       ammo gained by one who did not fire; charge: super gained by one who attacked, per 1000 damage he dealt to brawlers
  cubes        cubes picked up; shots / summons / areas (that last) / traps: his own that are there at the end"""
import argparse, json, os
import numpy as np
from fastsim import tape as T

UNIT = dict(walked=300, off=300, attack=1000, super=1000, box=1000, air=1000, rest=1000, refused=1, heal=1000, gas=1000, reload=1, charge=.3, cubes=1, shots=3, summons=1, areas=1, traps=1)      # one tile, 1000 HP, one bar, ...: what counts as a difference of size 1
SEC, ARRIVE = 20, 30
FAST = 1.7                       # more than this times his own speed is no walk
HOST = ("x", "y", "hp", "mhp", "alive", "ammo", "sup", "cubes", "dealt", "taken", "gas", "box", "leap", "speed", "shield", "stun", "flags", "gearshield", "ingas")


def read(tape, L, gears=True):
    """-> the host's numbers (tick, player, HOST), a World per tick as it was, orders [tick] = [(player, fire, angle, distance)] that left between tick - 1 and tick, own shots / summons / areas / traps (tick, player, 4)"""
    v = T.view(L, tape, 1, gears); H = np.zeros((tape.n, 10, len(HOST)), np.float32); W = np.zeros((tape.n, L.WORLD), np.uint8); own = np.zeros((tape.n, 10, 4), np.int32); orders = [[] for _ in range(tape.n)]
    for t in range(tape.n):
        r = v.at(t); W[t] = v.W; q = [p for p in r.pl[:10]]
        H[t] = [(p.x, p.y, p.hp, p.max_hp, p.alive and p.hp > 0 and not p.eliminated, p.ammo / 1000, min(1, p.super_charge / max(p.super_max, 1)), p.cubes_total, p.damage_dealt + p.bomb_damage, p.damage_taken, p.gas_damage, p.box_damage, p.leaping, r.st_speed[i], r.st_shield[i], r.st_left[i], r.st_flags[i], r.gear_shield[i], p.in_gas) for i, p in enumerate(q)]
        for k, (x, c) in enumerate(((v.raw[1], 0), (v.raw[4], 0), (v.raw[5], 0), (v.raw[6], 0))): own[t, :, k] = np.bincount(x[x[:, c] >= 0, c].astype(int), minlength=10)
        if t: orders[t] = [(i, *x) for i, z in T.shots(tape, t - 1, 1).items() for x in z]
    return H, W, orders, own


def lasting(x, t, f):
    """how many ticks from t on f(x) stays as it is"""
    k = np.flatnonzero(f(x[t:]) != f(x[t])); return int(k[0]) if len(k) else len(x) - t


def hold(L, w, H, t):
    """the statuses that run at tick t, for as long as they did in the host"""
    c = {k: i for i, k in enumerate(HOST)}
    for i in np.flatnonzero(H[t, :, c["alive"]]):
        h = H[:, i]; q = h[t]; out = np.flatnonzero(h[:t + 1, c["ingas"]] < .5); gas = t - out[-1] if len(out) else t + 1
        L.fs_hold(w, int(i), np.array([q[c["stun"]], q[c["speed"]] or 100, lasting(h[:, c["speed"]], t, lambda x: x), q[c["shield"]], lasting(h[:, c["shield"]], t, lambda x: x), lasting(h[:, c["flags"]], t, lambda x: x.astype(int) & 2) if int(q[c["flags"]]) & 2 else 0, q[c["gearshield"]], gas], np.float32))


class Walk:
    """the host's steps as orders of 16 directions: what a direction misses is made up for by the next ones, so the way is the same"""
    def __init__(self): self.e = np.zeros((10, 2)); a = np.arange(16) * np.pi / 8; self.D = np.stack([np.cos(a), np.sin(a)], 1)
    def __call__(self, i, d):
        n = np.hypot(*d)
        if n < 4: return 0
        u = self.e[i] + d / n; k = int((self.D @ u).argmax()); self.e[i] = u - self.D[k]; return k + 1


def go_on(L, w, H, orders, t0, n):
    """n ticks from World w (tick t0) with everyone's orders of the host -> fs_tell after every tick (n + 1, 10, 13), own shots / summons / areas / traps at the end (10, 4), attacks refused (player, fire)"""
    walk = Walk(); S = np.zeros((n + 1, 10, 13), np.float32); z = np.zeros(16, np.float32); y = np.zeros(13, np.float32); no = []
    def tell(k):
        for i in range(10): L.fs_tell(w, i, y); S[k, i] = y
    tell(0); X = H[:, :, :2]
    for k in range(1, n + 1):
        t = t0 + k; d = X[t] - X[t - 1]; mv = [walk(i, d[i]) if H[t, i, 4] and not H[t, i, 12] else 0 for i in range(10)]; fire = {i: x for i, *x in orders[t]}
        for i in range(10):
            if not S[k - 1, i, 3]: continue
            f, a, dist = fire.get(i, (0, 0, 0)); L.fs_do(w, i, mv[i], f, a, dist)
            if f: L.fs_tell(w, i, y); (y[5] > .5 if f == 2 else y[4] > S[k - 1, i, 4] - .5) and no.append((i, f))
        L.fs_run(w, 1); tell(k)
    end = np.zeros((10, 4), np.int32)
    for i in range(10): L.fs_get(w, i, z); end[i] = z[10], z[8], z[9], S[n, i, 12]
    return S, end, no


def second(L, W, H, orders, own, br, speed, t0, n, only=-1):
    """one second (or the n ticks from an attack of player `only`) in both -> [(quantity, brawler, host, fastsim)]"""
    c = {k: i for i, k in enumerate(HOST)}; w = W[t0].copy(); p = w.ctypes.data; hold(L, p, H, t0); S, end, no = go_on(L, p, H, orders, t0, n); h = H[t0:t0 + n + 1]; out = []; fires = {}
    for k in range(1, n + 1):
        for i, f, *_ in orders[t0 + k]: fires.setdefault(i, []).append((k, f))
    for i in np.flatnonzero(h[0, :, c["alive"]] > .5):
        if only >= 0 and i != only: continue
        b = br[i]; q = h[:, i]; s = S[:, i]; add = lambda k, x, y: out.append((k, b, float(x), float(y))); f = fires.get(i, []); k0 = f[0][0] if f else 1; dealt = q[k0:, c["dealt"]].sum(), s[-1, 7] - s[k0 - 1, 7]; here = q[-1, c["alive"]] > .5 and s[-1, 3] > .5
        kind = ("super" if any(x == 2 for _, x in f) else "attack") if f else "air" if own[t0, i, 0] else "rest"; add(kind, *dealt)
        if f: add("box", q[k0:, c["box"]].sum(), s[-1, 10] - s[k0 - 1, 10]); [add("refused", 0, (i, x) in no) for _, x in f]
        if here:
            st = np.hypot(*np.diff(q[:, :2], axis=0).T); sf = np.hypot(*np.diff(s[:, :2], axis=0).T); ok = st.max() < FAST * speed[i] and not q[:, c["leap"]].any() and not q[:, c["stun"]].any() and not s[:, 11].any() and sf.max() < FAST * speed[i]
            if ok: add("walked", st.sum(), sf.sum()); add("off", 0, np.hypot(*(q[-1, :2] - s[-1, :2])))
            gain = lambda x, cu: (x[1] - x[0]) - 400 * cu; calm = q[:, c["taken"]][1:].sum() == 0 and s[-1, 8] == s[0, 8]
            if calm: add("heal", gain(q[[0, -1], c["hp"]], q[-1, c["cubes"]] - q[0, c["cubes"]]), gain(s[[0, -1], 2], s[-1, 6] - s[0, 6]))
            if q[1:, c["gas"]].sum() == q[1:, c["taken"]].sum() and q[:, c["ingas"]].all(): add("gas", q[1:, c["gas"]].sum(), s[-1, 8] - s[0, 8])
            if not f: add("reload", q[-1, c["ammo"]] - q[0, c["ammo"]], s[-1, 4] - s[0, 4])
            elif kind == "attack" and dealt[0] > 0 and dealt[1] > 0 and max(q[-1, c["sup"]], s[-1, 5]) < 1: add("charge", *(1000 * (a[-1] - a[0]) / d for a, d in ((q[:, c["sup"]], q[1:, c["dealt"]].sum()), (s[:, 5], s[-1, 7] - s[0, 7]))))
            add("cubes", q[-1, c["cubes"]] - q[0, c["cubes"]], s[-1, 6] - s[0, 6]); [add(k, own[t0 + n, i, j], end[i, j]) for j, k in enumerate(("shots", "summons", "areas", "traps"))]
    return out


def table(rows, least=10):
    """[(quantity, brawler, host, fastsim)] -> [{what, who, n, host, fast, diff, size, z}], the largest differences (in UNIT) first"""
    g = {}
    for k, b, x, y in rows: g.setdefault((k, b), []).append((x, y)); g.setdefault((k, "ALL"), []).append((x, y))
    out = []
    for (k, b), v in g.items():
        v = np.array(v); d = v[:, 1] - v[:, 0]; m = float(d.mean())
        if len(v) >= least: out.append(dict(what=k, who=b, n=len(v), host=round(float(v[:, 0].mean()), 3), fast=round(float(v[:, 1].mean()), 3), diff=round(m, 3), size=round(abs(m) / UNIT[k], 3), z=round(m / max(float(d.std(ddof=1)) / len(v) ** .5, 1e-9), 1) if d.std() > 0 else 0.0))
    return sorted(out, key=lambda r: -r["size"])


def text(t, show, nice=lambda n: n):
    f = lambda x: "%.0f" % x if abs(x) >= 20 else "%.2f" % x
    return "\n".join(["%-9s %-26s %6s %9s %9s %9s %6s %6s" % ("what", "who", "n", "host", "fastsim", "diff", "size", "z")] + ["%-9s %-26s %6d %9s %9s %9s %6.2f %6.1f" % (r["what"], nice(r["who"]), r["n"], f(r["host"]), f(r["fast"]), f(r["diff"]), r["size"], r["z"]) for r in t[:show]])


def compare(L, tapes, gears=True, say=print):
    """tapes -> rows of the seconds, rows of the single attacks"""
    import fastsim as F
    names, rows = F.rows(); every = L.fs_every(); L.fs_ticks(1); A, B = [], []
    for p in tapes:
        tape = T.Tape(p); H, W, orders, own = read(tape, L, gears); br = tape.meta["tag"]["chr"]; speed = [rows[names.index(b)][0] / 19.2 for b in br]
        for t in range(0, tape.n - SEC, SEC): A += second(L, W, H, orders, own, br, speed, t, SEC)
        for t in range(1, tape.n - ARRIVE):
            for i in {o[0] for o in orders[t]}: B += second(L, W, H, orders, own, br, speed, t - 1, ARRIVE, i)
        say("%s: %d s, %d attacks" % (os.path.basename(p), tape.n // 20, sum(map(len, orders))))
    L.fs_ticks(every); return A, B


def main():
    ap = argparse.ArgumentParser(); A = ap.add_argument
    A("--ckpt", default="", help="play exam battles with this policy as Piper first and write them down"); A("--battles", type=int, default=30); A("--first", type=int, default=1000, help="number of the first battle to record (the exam's own are 0 to 299)"); A("--n", type=int, default=2, help="hosts at once"); A("--tapes", default=""); A("--gears", type=int, default=1, help="0: nobody has a gear in fastsim, as in practice"); A("--name", default="now"); A("--show", type=int, default=40); A("--least", type=int, default=10, help="leave out rows of fewer seconds or attacks"); A("--check", action="store_true"); a = ap.parse_args()
    if a.check: return check()
    import fastsim as F
    from nbpc import diversity as D
    d = T.record(a); shown = {r["Name"]: "%s (%s)" % (r["Name"], r["ItemName"]) for r in D._rows("characters.csv", live=False) if r.get("ItemName")}; nice = lambda n: shown.get(n, n)      # the game's own name of a brawler and the players'
    X, Y = compare(F.lib(), T.paths(d), bool(a.gears)); r = dict(tapes=len(T.paths(d)), seconds=table(X, a.least), attacks=table([x for x in Y if x[0] in ("attack", "super", "box", "off", "walked", "summons", "areas", "traps", "shots", "refused")], a.least)); p = os.path.join(os.path.dirname(d), "drift_%s.json" % a.name)
    with open(p, "w") as f: json.dump(r, f, indent=0)
    for k, w in (("seconds", "a second in both"), ("attacks", "1.5 s from an attack or super in both")): print("\n%s, everyone together:\n%s\n\nby brawler, z 3 or more:\n%s" % (w, text([q for q in r[k] if q["who"] == "ALL"], 99), text([q for q in r[k] if q["who"] != "ALL" and abs(q["z"]) >= 3], a.show, nice)))
    print("\nall rows:", p)


def check():
    """a made-up battle that fastsim plays itself stands for the host: no difference then; with weaker shots, slower legs or longer reloads in fastsim the right row comes out on top"""
    import fastsim as F
    from fastsim.__main__ import toy
    L = F.lib(False); c = np.zeros((60, 60), np.uint8); c[0] = c[-1] = 3; c[:, 0] = c[:, -1] = 3; f = lambda a: np.ascontiguousarray(a, np.float32); K = toy(); m = [("m", 60, 60, c.reshape(-1), f(np.arange(10) * 900 + 3000), f([9000] * 10), f([]), f([]))]; F.load(L, K, m); L.fs_ticks(1); g = np.random.default_rng(0); at = HOST.index; n = 400
    w = np.zeros(L.WORLD, np.uint8); p = w.ctypes.data; L.fs_reset(p, 0, np.zeros(10, np.int32), F.seats(10).reshape(-1), 3); H, W, orders, own = np.zeros((n, 10, len(HOST)), np.float32), np.zeros((n, L.WORLD), np.uint8), [[] for _ in range(n)], np.zeros((n, 10, 4), np.int32); y, z, was = np.zeros(13, np.float32), np.zeros(16, np.float32), np.zeros((10, 2)); mv = np.zeros(10, int)
    for i in range(10): L.fs_put(p, i, 3000 + 1200 * (i % 5), 6000 + 1500 * (i // 5), 90000, 3, 0, 0)
    for t in range(n):
        for i in range(10) if t else ():
            if g.random() < .08: mv[i] = g.integers(0, 17)
            L.fs_get(p, i, z); fire = int(g.random() < .03 and z[3] >= 1); a, d = float(g.uniform(-3, 3)), 3000.0
            if fire: j = (i + 1) % 10; L.fs_get(p, j, y2 := np.zeros(16, np.float32)); a = float(np.arctan2(y2[1] - z[1], y2[0] - z[0])); before = z[3]
            L.fs_do(p, i, int(mv[i]), fire, a, d)
            if fire: L.fs_get(p, i, z); z[3] < before - .5 and orders[t].append((i, 1, a, d))
        if t: L.fs_run(p, 1)
        W[t] = w
        for i in range(10): L.fs_tell(p, i, y); L.fs_get(p, i, z); H[t, i] = (y[0], y[1], y[2], 90000, y[3], y[4], y[5], y[6], y[7] - was[i, 0], y[8] - was[i, 1], 0, 0, 0, 100, 0, 0, 0, 0, 0); was[i] = y[7:9]; own[t, i, :3] = z[[10, 8, 9]]
    def rows(): A = []; [A.extend(second(L, W, H, orders, own, ["x"] * 10, [37.5] * 10, t, SEC)) for t in range(0, n - SEC, SEC)]; return {r["what"]: r for r in table(A)}, table(A)
    r, _ = rows(); assert r["attack"]["n"] > 30 and r["attack"]["host"] > 300 and all(q["size"] < .03 for k, q in r.items()), r      # the same rules: the same battle, the walk in 16 directions included
    half = {k: v.copy() for k, v in K.items()}; half["sk"][0, 1] /= 2; F.load(L, half, m); r, t = rows(); assert t[0]["what"] == "attack" and abs(r["attack"]["fast"] / r["attack"]["host"] - .5) < .1 and r["walked"]["size"] < .03, t[:3]      # COLS["sk"][1] is DMG
    slow = {k: v.copy() for k, v in K.items()}; slow["br"][0, 0] *= .8; F.load(L, slow, m); r, _ = rows(); assert abs(r["walked"]["fast"] / r["walked"]["host"] - .8) < .02 and r["off"]["fast"] > 60, r
    late = {k: v.copy() for k, v in K.items()}; late["sk"][0, 11] *= 2; F.load(L, late, m); r, _ = rows(); assert r["reload"]["fast"] < .7 * r["reload"]["host"], r["reload"]      # RELOAD
    print("drift ok: nothing apart when the rules are the same, half damage, slow legs and slow reloads are found")


if __name__ == "__main__": main()
