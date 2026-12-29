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
