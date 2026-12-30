"""Think before acting: the policy proposes actions, each is played out in copies of the battle as she knows it, the best is taken.

    t = Tryout(L); a = t.pick(world, seat, logits, rng)      # logits: the policy's four outputs for one row, numpy
fs_try (fastsim.c) copies the World, removes what she cannot know (enemies unseen for 5 s, shots off camera; the others stand where she
last saw them), applies the action with her own delay and lets everyone go on scripted for STEPS decisions. An action's score is the
mean training reward of its copies + BETA x its log-probability. Half a millisecond on four cores. In the fast copy it took policy k4
from 17 to 32 % wins (192 battles)."""
import numpy as np
from fastsim import TERMS

NAIM = 3
WEIGHTS = dict(dealt=.12, taken=-.12, healed=.12, box=.01, cubes=.15, kills=.6, place=3., win=3.)


def logsoft(x): x = np.asarray(x, np.float64); x = x - x.max(-1, keepdims=True); return x - np.log(np.exp(x).sum(-1, keepdims=True))


def propose(lg, k, rng):
    """k actions (move, fire, target, offset) drawn from the policy's logits for one row, doubles removed -> (n, 4) int32, their log-probability"""
    mv, fi, tg, of = (logsoft(np.asarray(l).reshape(np.shape(l)[-2:] if i == 2 else -1)) for i, l in enumerate(lg)); g = lambda l, *n: (l + rng.gumbel(size=(k,) + l.shape[-1:])).argmax(-1)
    f, m, o = g(fi), g(mv), g(of); q = np.clip(f - 1, 0, NAIM - 1); t = g(tg[q]); aim = (f > 0) & (f <= NAIM); t, o = np.where(aim, t, 0), np.where(aim, o, 4)
    a, ix = np.unique(np.stack([m, f, t, o], 1).astype(np.int32), axis=0, return_index=True); lp = mv[m] + fi[f] + aim * (tg[q, t] + of[o]); return np.ascontiguousarray(a), lp[ix]


class Tryout:
    def __init__(self, L, k=24, reps=16, steps=10, own=2, beta=.02, honest=1, threads=4):
        self.L, self.k, self.reps, self.steps, self.own, self.beta, self.honest, self.threads = L, k, reps, steps, own, beta, honest, threads; self.wt = np.array([WEIGHTS[n] for n in TERMS], np.float32)

    def scores(self, world, i, a):
        s = np.zeros(len(a), np.float32); self.L.fs_try(world, i, len(a), a, self.reps, self.steps, self.own, self.honest, self.wt, s, self.threads); return s

    def pick(self, world, i, lg, rng):
        a, lp = propose(lg, self.k, rng)
        return a[0] if len(a) == 1 else a[int((self.scores(world, i, a) + self.beta * lp).argmax())]


class NetTryout:
    """the same with the policy playing on in the copies instead of the scripted player: her, and with everyone=1 the others too (they know who
    everyone is and see without delay). Many rows a decision, so for a graphics card: 24 x 16 copies x 10 decisions are about 4,000 to 12,000 rows"""
    def __init__(self, L, net, dev="cpu", k=24, reps=16, steps=10, beta=.02, honest=1, everyone=1, threads=4):
        self.L, self.net, self.dev, self.k, self.reps, self.steps, self.beta, self.honest, self.everyone, self.threads = L, net, dev, k, reps, steps, beta, honest, everyone, threads; self.wt = np.array([WEIGHTS[n] for n in TERMS], np.float32)

    def scores(self, asks):
        """asks: [(world, seat, actions)] -> their scores, one array each; all asks are played out together"""
        import torch
        from fastsim.net import act
        L, r = self.L, self.reps; n = [len(a) * r for _, _, a in asks]; at = np.r_[0, np.cumsum(n)]; N = at[-1]; w, o = np.empty((N, L.WORLD), np.uint8), np.zeros((N * 10, L.NOBS), np.float32); me = np.repeat([i for _, i, _ in asks], n) + np.arange(N) * 10
        for (p, i, a), k in zip(asks, at): L.fs_copies(p, i, len(a), np.ascontiguousarray(a, np.int32), r, self.honest, self.everyone, w[k:], o[k * 10:], self.threads)
        t, d, over = np.zeros((N * 10, L.NTERM), np.float32), np.zeros(N * 10, np.uint8), np.zeros(N, np.uint8); live = np.ones(N, bool); s = np.zeros(N); x = np.zeros((N * 10, 4), np.int32)
        for q in range(self.steps):
            ask = np.repeat(live, 10) & (o[:, 0] > 0)      # the living that the network plays (the scripted have no observation)
            if q == 0: ask[me] = False; x[me, 0] = -1      # her order is given
            ix = np.flatnonzero(ask)
            if len(ix): x[ix] = act(self.net, torch.from_numpy(o[ix]).to(self.dev))[0][0].cpu().numpy()
            L.fs_step(w.ctypes.data, N, x, t, d, over, o, self.threads); s += (t[me] @ self.wt) * live; live &= ~(d[me] > 0) & (over == 0)
        left = np.array([L.fs_alive(w.ctypes.data + e * L.WORLD) for e in range(N)]); s += live * self.wt[6] * (10 - (1 + left) / 2) / 9      # still alive: the middle of the places left
        s = s.astype(np.float32); return [s[a:b].reshape(-1, r).mean(1) for a, b in zip(at, at[1:])]

    def picks(self, asks, rng):
        """asks: [(world, seat, logits)] -> an action each"""
        a = [propose(lg, self.k, rng) for _, _, lg in asks]; s = self.scores([(p, i, x) for (p, i, _), (x, _) in zip(asks, a)]); return [x[int((z + self.beta * lp).argmax())] for (x, lp), z in zip(a, s)]

    def pick(self, world, i, lg, rng): return self.picks([(world, i, lg)], rng)[0]


def compare(ckpt, field="self", asks=200, k=8, reps=16, truth=64, dev="cpu", seed=5, threads=4, say=print):
    """how good are the picks? Moments with something to decide are taken from battles of CKPT (Piper in seat 0; field: judge.py). K proposed actions each are
    played on in plain copies of the battle itself, everyone by who really plays them: the value of an action. A way to pick is worth the value of what it
    picks minus the mean of the K, and `most` is what the best of the K would give -> {way: (gain, +-95 %)}, in the units of the reward"""
    import torch, fastsim as F
    from fastsim.net import load, act
    net, _ = load(ckpt, dev); L = F.lib(); L.fs_ticks(4); S = L.S; g = np.random.default_rng(seed); me = F.rows()[0].index("Sniper"); nm, nb = len(F.maps()), len(F.rows()[0]); n = max(asks // 8, 1); own = [S["NME"], S["NME"] + S["KE"] * S["FE"] + S["KU"] * S["FU"]]; torch.manual_seed(seed)
    def setup(rng, e):
        r = np.random.default_rng([seed, e]); br = r.integers(0, nb, 10); br[0] = me; b = F.seats(10, **F.tough(10, r)) if field == "best" else F.bots(10, r); b[0] = F.seats(1, loc=1, **F.PIPER, **F.vision(1, r))[0]
        if field == "self": b[1:] = F.seats(9, loc=1, **F.vision(9, r), **F.strength(9, r))
        return e % nm, br, b
    v = F.Vec(n, setup, seed=seed); ways = {"scripted copies": Tryout(L, k=k, reps=reps, threads=threads), "network plays her": NetTryout(L, net, dev, k=k, reps=reps, everyone=0, threads=threads), "network plays everyone": NetTryout(L, net, dev, k=k, reps=reps, threads=threads)}; real = NetTryout(L, net, dev, k=k, reps=truth, honest=-1, threads=threads); got = {w: [] for w in ways}; got["most"] = []; got["the policy's likeliest"] = []; live = np.ones(n, bool); a = np.zeros((n * 10, 4), np.int32)
    while live.any() and len(got["most"]) < asks:
        ix = np.flatnonzero(np.repeat(live, 10)) if field == "self" else np.flatnonzero(live) * 10; lg = act(net, torch.from_numpy(v.obs[ix]).to(dev))[0]; a[ix] = lg[0].cpu().numpy()
        for e in np.flatnonzero(live):
            if v.obs[e * 10, own].max() < .5 or g.random() > .06: continue      # an enemy or a shot in view; few a battle, so they are not all from one fight
            with torch.no_grad(): lg = [l.cpu().numpy() for l in net(torch.from_numpy(v.obs[e * 10:e * 10 + 1]).to(dev))[0]]
            x, lp = propose(lg, k, g)
            if len(x) < 2: continue
            z = real.scores([(v.ptr(e), 0, x)])[0]; z -= z.mean(); got["most"].append(z.max()); got["the policy's likeliest"].append(z[lp.argmax()])
            for w, t in ways.items(): q = t.scores(v.ptr(e), 0, x) if type(t) is Tryout else t.scores([(v.ptr(e), 0, x)])[0]; got[w].append(z[int((q + t.beta * lp).argmax())])
            if len(got["most"]) % 20 == 0: print(len(got["most"]), {w: round(float(np.mean(q)), 4) for w, q in got.items()}, flush=True)
        _, d, _ = v.step(a); live &= ~d[::10].astype(bool); v.over[:] = 0
    out = {w: (float(np.mean(z)), float(1.96 * np.std(z) / len(z) ** .5)) for w, z in got.items()}
    say("%s, %s opponents: %d moments, %d actions each" % (ckpt, field, len(got["most"]), k)); [say("  %-24s %+.4f +- %.4f" % (w, *q)) for w, q in out.items()]; return out


def check():
    """a battle filled in from outside (fs_fill: the bot, the exam) is played out as one of its own: shots that pass, that hit, burning ground, healing, the last duel"""
    import fastsim as F
    L = F.lib(); L.fs_ticks(4); T = F.kit_tables(); from_ = F.rows()[0].index; col = lambda t, c: __import__("fastsim.kits", fromlist=["COLS"]).COLS[t].index(c); f = lambda a, n: np.asarray(a, np.float32).reshape(-1) if len(a) else np.zeros(n, np.float32)
    k = 0; W, H = F.maps()[k][1:3]; clear = np.zeros(W * H, np.uint8); mx, my = W * 150, H * 150; seat = F.seats(10, loc=1, known=1); me = from_("Sniper"); wt = np.array([WEIGHTS[n] for n in TERMS], np.float32)
    def score(foes=(), shots=(), areas=(), hp=5600.0, since=-1000, act=(0, 0, 0, 0), steps=4, left=10):
        w = np.zeros(L.WORLD, np.uint8); p = w.ctypes.data; pl = np.zeros((10, 16), np.float32); pl[0, :11] = me, 1, mx, my, 0, 0, hp, 5600, 3, 0, 0
        for j in range(1, 10): pl[j, 0] = from_("Shelly" if "Shelly" in F.rows()[0] else F.rows()[0][0])
        for j, (br, x, y, h) in enumerate(foes, 1): pl[j, :11] = br, 1, mx + x, my + y, 0, 0, h, 8000, 3, 0, 0
        L.fs_fill(p, k, 100, 0, clear, seat.reshape(-1), pl.reshape(-1), len(shots), f(shots, 9), 0, f([], 6), len(areas), f(areas, 4), 0, f([], 4), 0, f([], 3), 0, f([], 2)); L.fs_left(p, left); L.fs_since(p, 0, since, since)
        s = np.zeros(1, np.float32); L.fs_try_aimed(p, 0, 1, np.array(act, np.float32), 16, steps, steps, 0, wt, s); return float(s[0])
    calm = score(); br = T["br"][1]; sk = T["sk"][1]; hit = 0
    for name in F.rows()[0]:
        b = from_(name); pj = int(sk[int(br[b][col("br", "WPN")])][col("sk", "PJ")])
        if pj < 0 or T["pj"][1][pj][col("pj", "LOB")] > .5: continue
        shot = lambda off: [(1, mx + 700, my + off, -150, 0, pj, 1000, 10, 0)]; far = [(b, 0, 3500, 8000)]; base = score(far); assert abs(score(far, shot(1500)) - base) < .03, name; hit += score(far, shot(0)) < base - .05
    assert hit > 50, hit      # nearly every kind of straight shot hurts one who stands still
    ar = T["ar"][1]; burn = int(np.flatnonzero((ar[:, col("ar", "TYPE")] == 2) & (ar[:, col("ar", "DMG")] > 300) & (ar[:, col("ar", "RAD")] > 300))[0]); assert score(areas=[(9, burn, mx, my)], steps=10) < calm - .05
    assert score(hp=2000, steps=8) > score(hp=2000, since=99, steps=8) + .05      # she heals only when nothing happened for 3 s
    b = from_("Sniper"); aim = (0, 1, 0, 900); assert score([(b, 900, 0, 300)], act=aim, left=2) > score([(b, 900, 0, 300)], act=(0, 0, 0, 0), left=2) + .1      # the last duel is worth winning
    print("tryout ok: %d kinds of shot hit, none that passes does" % hit)


def main():
    import argparse
    ap = argparse.ArgumentParser(); A = ap.add_argument; A("--compare", default="", help="CKPT: what the picks of the try-out are worth, scripted copies against copies played by the network"); A("--field", default="self", choices=("usual", "best", "self")); A("--asks", type=int, default=200); A("--k", type=int, default=8); A("--reps", type=int, default=16); A("--truth", type=int, default=64); A("--device", default="cpu"); A("--threads", type=int, default=4); a = ap.parse_args()
    compare(a.compare, a.field, a.asks, a.k, a.reps, a.truth, a.device, threads=a.threads) if a.compare else check()


if __name__ == "__main__": main()
