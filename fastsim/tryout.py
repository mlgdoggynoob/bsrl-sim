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


if __name__ == "__main__": check()
