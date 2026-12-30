"""An opening book: which power boxes she goes for in the first 30 seconds, from every start of every map. All maps, starts and boxes are known, so fastsim can try the routes out.

    python -m fastsim.openings --search CKPT --battles 10000                  # $SIM_WORK/fast/openings.json: per map and start the best first boxes
    python -m fastsim.openings --test CKPT --book FILE [--battles 2048] # CKPT with the book, with the nearest boxes, and by herself, the same battles
Until 30 s, and while no enemy and no shot is near, Route.act walks her to the next box of the plan, shoots it on the way and picks up what it drops; then, and whenever somebody comes near, the policy plays.
It reads her observation only (tiles, boxes, cubes, her place), so the bot could do the same from its own. A start's plan is an order of boxes; after its last one
she takes the nearest box left. The search plays every start with each option and keeps a route only where it promises a better place than she reaches by herself."""
import argparse, functools, json, os
import numpy as np
import fastsim as F

T30 = 600           # ticks: 30 s
NEAR = 3300.0       # units: an enemy seen this near ends the walk for now (Piper's range is 3,000)
DIRS = np.array([(np.cos(k * np.pi / 8), np.sin(k * np.pi / 8)) for k in range(16)])


@functools.lru_cache(None)
def field(m, tx, ty):
    """steps to tile (tx, ty) over the walkable tiles of map m (diagonals only past free corners)"""
    _, W, H, c, *_ = F.maps()[m]; free = (np.asarray(c).reshape(H, W) & 2) == 0; d = np.full((H, W), 1e6); d[ty, tx] = 0; edge = [(ty, tx)]; k = 0
    while edge:
        k += 1; nxt = []
        for y, x in edge:
            for v, u in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                q, p = y + v, x + u
                if 0 <= q < H and 0 <= p < W and free[q, p] and (not u or not v or (free[y, p] and free[q, x])) and d[q, p] > (n := d[y, x] + (1.41 if u and v else 1)) + 1e-6: d[q, p] = n; nxt.append((q, p))
        edge = nxt
    return d


def head(m, x, y, tx, ty):
    """the move (1-16) that brings her at (x, y) nearer to tile (tx, ty): towards the farthest of the next three tiles of the way that she can walk to straight"""
    d = field(m, tx, ty); H, W = d.shape; i, j = int(min(max(y // 300, 0), H - 1)), int(min(max(x // 300, 0), W - 1)); to = (j * 300 + 150, i * 300 + 150)
    for k in range(3):
        a, b = max(i - 1, 0), max(j - 1, 0); z = d[a:i + 2, b:j + 2]; q = int(z.argmin()); i, j = a + q // z.shape[1], b + q % z.shape[1]; u, v = j * 300 + 150, i * 300 + 150
        if k and any(d[int((y + (v - y) * f + r) // 300) % H, int((x + (u - x) * f + s) // 300) % W] > 1e5 for f in (.25, .5, .75) for r in (-130, 130) for s in (-130, 130)): break      # 130: about her size
        to = u, v
    return 1 + int((DIRS @ (to[0] - x, to[1] - y)).argmax())


def boxes(m):
    b = F.maps()[m]; return np.c_[b[6], b[7]]


class Route:
    """one battle: plan = numbers of boxes of the map, in order"""
    def __init__(self, m, plan=(), S=None):
        self.m, self.plan, self.S = m, list(plan), S or F.lib().S; self.at = boxes(m); self.gone = np.zeros(len(self.at), bool); self.W, self.H = np.array(F.maps()[m][1:3]) * 300
        S = self.S; self.kp = S["NME"] + S["KE"] * S["FE"] + S["KU"] * S["FU"]; self.kb = self.kp + S["KP"] * S["FP"] + S["KA"] * S["FA"]; self.kc = self.kb + S["KB"] * S["FB"]

    def act(self, o):
        """her observation -> (move, fire, target, offset), or None: the policy's turn"""
        S = self.S; x, y = (o[22] + 1) * self.W / 2, (o[23] + 1) * self.H / 2; e = o[S["NME"]:S["NME"] + S["KE"] * S["FE"]].reshape(S["KE"], -1)
        if o[16] * 3000 >= T30 or o[20] < .5 or ((e[:, 0] > .5) & (e[:, 2] < .1) & (e[:, 5] * 3000 < NEAR)).any() or o[self.kp] > .5: return None
        b = o[self.kb:self.kc].reshape(S["KB"], -1); b = b[b[:, 0] > .5]; c = o[self.kc:self.kc + S["KC"] * S["FC"]].reshape(S["KC"], -1); c = c[c[:, 0] > .5]; see = np.c_[x + b[:, 1] * 3000, y + b[:, 2] * 3000]
        d = np.hypot(*(self.at - (x, y)).T)      # a box that should be in the picture and is not was broken (the four nearest are listed)
        if len(b) < S["KB"]: self.gone |= (d < 1800) & ((np.hypot(self.at[:, None, 0] - see[None, :, 0], self.at[:, None, 1] - see[None, :, 1]) > 150).all(1) if len(b) else True)
        fire = (0, 0, 4)
        while self.plan and self.gone[self.plan[0]]: self.plan.pop(0)
        left = np.flatnonzero(~self.gone); goal = self.plan[0] if self.plan else int(left[np.argmin([field(self.m, *(self.at[k] // 300).astype(int))[int(y // 300), int(x // 300)] for k in left])]) if len(left) else None
        if len(b) and o[3] > .5:
            ok = np.flatnonzero((b[:, 5] > .5) & (b[:, 3] * 3000 < 2900))
            if len(ok): w = [(np.hypot(*(see[k] - self.at[goal])) > 150 if goal is not None else 0) + b[k, 4] for k in ok]; fire = (1, S["KE"] + S["KU"] + int(ok[int(np.argmin(w))]), 4)
        if len(c) and c[0, 3] * 3000 < 2400: t = (x + c[0, 1] * 3000, y + c[0, 2] * 3000)
        elif goal is not None: t = self.at[goal]
        else: return None
        if not len(c) and np.hypot(t[0] - x, t[1] - y) < 700: return (0, *fire)
        return (head(self.m, x, y, int(t[0] // 300), int(t[1] // 300)), *fire)


def play(net, n, setup, routes, stop=0, threads=0, seed=9, begin=None, half=None, end=None):
    """n battles, Piper in seat 0 by routes[e] (None: none) and net; stop: ticks to play (0: to the end) -> her terms' sums (n, NTERM), cubes held at 30 s, alive at 30 s. begin, half, end:
    called with the battles at the start, at 30 s and at the end"""
    import torch
    from fastsim.net import act
    v = F.Vec(n, setup, seed=seed, threads=threads); dt = F.lib().fs_every(); live = np.ones(n, bool); T = np.zeros((n, 8)); a = np.zeros((n * 10, 4), np.int32); k = 0; early = None
    if begin: begin(v)
    while live.any() and not (stop and k * dt >= stop):
        a[::10] = 0; need = live.copy()
        if k * dt < T30:
            for e in np.flatnonzero(live):
                if routes[e] is not None and (q := routes[e].act(v.obs[e * 10])) is not None: a[e * 10] = q; need[e] = False
        ix = np.flatnonzero(need)
        if len(ix) and net is not None: a[ix * 10] = act(net, torch.from_numpy(v.obs[ix * 10]))[0][0].numpy()
        t, d, _ = v.step(a); T += t[::10] * live[:, None]; live &= ~d[::10].astype(bool); v.over[:] = 0; k += 1
        if k * dt == T30:
            early = T[:, 4].copy(), live.copy()
            if half: half(v)
    if end: end(v)
    return T, *(early or (T[:, 4], live))


def deal(e, seed, m=None):
    """battle e: the usual opponents, as fastsim.train.evaluate deals them"""
    g = np.random.default_rng([seed, e]); nb = len(F.rows()[0]); br = g.integers(0, nb, 10); br[0] = F.rows()[0].index("Sniper"); b = F.bots(10, g); b[0] = F.seats(1, loc=1, **F.PIPER, **F.vision(1, g))[0]; return e % len(F.maps()) if m is None else m, br, b


OPTIONS = 5         # what a start chooses from: 0 = she plays by herself, 1-4 = walk to the nearest, second, ... box first


def starts(m): b = F.maps()[m]; return np.c_[b[4], b[5]]


def first(m, at, o):
    """the plan of option o (1-4) from place `at`: the o-th nearest box by the way she walks"""
    b = boxes(m); d = [field(m, *(q // 300).astype(int))[int(at[1] // 300), int(at[0] // 300)] for q in b]; return [int(np.argsort(d, kind="stable")[o - 1])]


def spot(v, e, m): p = v.info(e)[0, 5:7]; return int(np.hypot(*(starts(m) - p).T).argmin())


def measure(net, option, n, seed):
    """n battles of the first 30 s with this option from wherever she starts -> rows (map, start, alive, cubes, HP share, rank if dead)"""
    nm = len(F.maps()); r = [None] * n; keep = []
    T, c, l = play(net, n, lambda rng, e: deal(e, seed), r, stop=T30, seed=seed, begin=lambda v: [keep.append(spot(v, e, e % nm)) or (option and r.__setitem__(e, Route(e % nm, first(e % nm, starts(e % nm)[keep[-1]], option)))) for e in range(n)], end=lambda v: keep.append([v.info(e)[0] for e in range(n)]))
    z = np.array(keep.pop()); return np.c_[np.arange(n) % nm, keep, z[:, 1], c, z[:, 3], np.where(z[:, 1] > 0, 0, z[:, 2])]


def worth(net, n, seed):
    """what cubes and HP at 30 s are worth in places: a line through n battles that she plays herself to the end -> (at none, a cube, 1,000 HP)"""
    r = [None] * n; keep = []; T, c, l = play(net, n, lambda rng, e: deal(e, seed), r, seed=seed, half=lambda v: keep.append([v.info(e)[0, 3] for e in range(n)])); z = np.array(keep[0]) / 1000; k = l > 0
    return np.linalg.lstsq(np.c_[np.ones(k.sum()), c[k], z[k]], (10 - T[:, 6] * 9)[k], rcond=None)[0]


def search(ckpt, n, out, say=print):
    from fastsim.net import load
    net, ck = load(ckpt); F.lib().fs_ticks(ck["ticks"]); w = worth(net, 2000, 101); say("place at 30 s = %.2f %+.2f a cube %+.2f per 1,000 HP" % tuple(w), flush=True); V = np.full((OPTIONS, len(F.maps()), 16), np.nan); E = V.copy()
    for o in range(OPTIONS):
        z = np.concatenate([measure(net, o, min(2500, n - k), 200 + k) for k in range(0, n, 2500)]); p = np.where(z[:, 2] > 0, w[0] + w[1] * z[:, 3] + w[2] * z[:, 4] / 1000, z[:, 5]); say("option %d: place to expect %.2f, alive %.1f %%, cubes %.2f" % (o, p.mean(), 100 * z[:, 2].mean(), z[:, 3].mean()), flush=True)
        for m in range(V.shape[1]):
            for q in range(len(starts(m))): k = (z[:, 0] == m) & (z[:, 1] == q); V[o, m, q], E[o, m, q] = (p[k].mean(), p[k].std() / k.sum() ** .5) if k.sum() > 1 else (99, 0)
    book = {}
    for m, mp in enumerate(F.maps()):
        book[mp[0]] = [0] * len(starts(m))
        for q in range(len(starts(m))): o = int(V[:, m, q].argmin()); book[mp[0]][q] = o if o and V[0, m, q] - V[o, m, q] > (E[0, m, q] ** 2 + E[o, m, q] ** 2) ** .5 else 0      # only what is better by more than its error
    json.dump(dict(worth=list(w), options=book), open(out, "w")); f = [x for b in book.values() for x in b]; say("%d of %d starts have a route" % (sum(x > 0 for x in f), len(f))); return book


def test(ckpt, n=1024, book="", say=print):
    import torch
    from fastsim.net import load
    net, ck = load(ckpt); F.lib().fs_ticks(ck["ticks"]); nm = len(F.maps()); out = {}; B = json.load(open(book))["options"] if book else None
    for w in ("herself", "nearest") + ("book",) * bool(book):
        torch.manual_seed(0); r = [Route(e % nm) if w == "nearest" else None for e in range(n)]
        def begin(v):
            if w == "book":
                for e in range(n):
                    m = e % nm; q = spot(v, e, m); o = B[F.maps()[m][0]][q]; r[e] = Route(m, first(m, starts(m)[q], o)) if o else None
        T, c, l = play(net, n, lambda rng, e: deal(e, 9), r, begin=begin); p = 10 - T[:, 6] * 9; out[w] = p; d = p - out["herself"]; say("%-8s place %.2f +- %.2f  wins %.1f %%  cubes at 30 s %.2f  alive then %.1f %%  dealt %.1f taken %.1f  against herself %+.2f +- %.2f" % (w, p.mean(), 1.96 * p.std() / n ** .5, 100 * (p < 1.5).mean(), c.mean(), 100 * l.mean(), T[:, 0].mean(), T[:, 1].mean(), d.mean(), 1.96 * d.std() / n ** .5), flush=True)
    return out


def main():
    ap = argparse.ArgumentParser(); A = ap.add_argument; A("--search", default="", help="CKPT: who plays when no route does"); A("--test", default="", help="CKPT"); A("--book", default=""); A("--battles", type=int, default=1024, help="--test: battles; --search: battles per option, 10,000 are 40 a start"); a = ap.parse_args()
    from fastsim.train import work
    if a.search: search(a.search, a.battles, a.book or work("openings.json"))
    elif a.test: test(a.test, a.battles, a.book)
    else: check()


def check():
    """a made-up map: the way round a wall is found, a box in reach is shot, a cube is fetched, somebody near ends the walk"""
    W = H = 20; c = np.zeros((H, W), np.uint8); c[5:15, 10] = 3; F.maps = lambda: [("made up", W, H, c.reshape(-1), np.array([1500.0]), np.array([3000.0]), np.array([4650.0, 1050.0]), np.array([3150.0, 5250.0]))]; field.cache_clear()
    d = field(0, 15, 10); assert d[10, 5] > 14 and d[10, 14] == 1 and d[10, 10] == 1e6; x, y = 1650.0, 3150.0
    for k in range(200):
        if np.hypot(x - 4650, y - 3150) < 300: break
        u = DIRS[head(0, x, y, 15, 10) - 1]; free = lambda x, y: c[int(y // 300), int(x // 300)] == 0; x = x + 50 * u[0] * free(x + 50 * u[0], y); y = y + 50 * u[1] * free(x, y + 50 * u[1])      # she slides along walls
    assert k < 199 and first(0, (1650, 3150), 1) == [1] and first(0, (1650, 3150), 2) == [0]
    S = dict(NME=386, KE=6, FE=43, KU=3, FU=9, KP=8, FP=11, KA=4, FA=8, KB=4, FB=6, KC=4, FC=4); r = Route(0, [0], S); o = np.zeros(941, np.float32); o[20] = 1; o[3] = 1; o[22], o[23] = 4000 / 3000 - 1, 3150 / 3000 - 1; o[r.kb:r.kb + 6] = 1, 650 / 3000, 0, 650 / 3000, .85, 1
    assert r.act(o) == (0, 1, 9, 4); o[r.kc:r.kc + 4] = 1, 0, .3, .3; assert r.act(o)[0] == 5; o[r.kc] = 0; o[r.kb] = 0; assert r.act(o)[1] == 0 and r.gone[0] and not r.gone[1]; o[S["NME"]:S["NME"] + 6] = 1, 1, 0, .5, 0, .5; assert r.act(o) is None
    print("openings ok: ways round walls, boxes, cubes, and she takes over when somebody is near")


if __name__ == "__main__": main()
