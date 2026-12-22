"""ObsV5.build with its per-agent loops vectorised over the batch (train_fast.py workers); same observations for the
same RNG state: the noise frame is ObsV5._detect itself (every random draw, in the same order), only the velocity
matching and the latency queue differ.

    ob = FastObsV5(noise=O.NOISE, seed=0)          # drop-in for obs_v5.ObsV5
    o = ob.build(vec, grid, meta, ids, who=who, gadget=gadget, hyper=hyper)   # who / gadget / hyper as ObsV5.build's
    pv = priv_fast(env, ids)                         # == train_ppo.priv(env, ids)

* velocity matching: one (B, N_ENT, N_ENT) distance block instead of a loop over agents, computed only on the pairs
  that may match (both present, same class; inf elsewhere, as ObsV5's);
* latency queue: a ring of LAT + 1 frames per agent in preallocated arrays instead of per-agent dict copies;
* identity draws: kept per slot as obs_v5.id_arrays lays them out (no per-build stacking of the episode tuples).
Per-agent state lives in slots (one per entry of ObsV5.ep, freed with its eviction rule).

    python -m fast_obs      # self-check vs ObsV5 on synthetic batches (no game); real batches: test_fast.py
"""
import numpy as np
import obs_v5 as O
from obs_v5 import smooth_vel, N_ENT, F_ENT, XY, VEL, G, ENT, from_state2, F as FAIR


class FastObsV5(O.ObsV5):
    def __init__(self, noise=O.NOISE, seed=0, ticks=2, cap=4097 + 2048):   # ep max + one batch (slots are freed after the build)
        super().__init__(noise, seed, ticks)
        R = (noise["latency"][1] if noise else 0) + 1; self.R = R
        self.free = list(range(cap - 1, -1, -1)); self.unfree = []
        self.t = np.zeros(cap, np.int64); self.has = np.zeros(cap, bool)
        self.pon = np.zeros((cap, N_ENT), bool); self.pcls = np.zeros((cap, N_ENT), np.int64)
        self.pxy = np.zeros((cap, N_ENT, 2), np.float32); self.pn = np.zeros((cap, N_ENT, 2), np.float32)
        self.pest = np.zeros((cap, N_ENT, 2), np.float32); self.page = np.zeros((cap, N_ENT), np.int64)   # obs_v5.smooth_vel
        self.ring = {"self": np.zeros((cap, R, O.N_SELF), np.float32), "ent": np.zeros((cap, R, N_ENT, F_ENT), np.float32),
                     "grid": np.zeros((cap, R, G, G), np.uint8)}
        # the identity draws (obs_v5.id_draws) per slot, as obs_v5.id_arrays lays them out
        self.ida = {k: np.zeros(cap, np.float32) for k in _ID_F32}
        self.ida.update({k: np.zeros((cap, 16), np.float64) for k in ("uk", "uw", "uc")}, pick=np.zeros((cap, 16), np.int64))

    def _episode(self, aid):
        """ObsV5._episode (same draws, same eviction; e[9] = the identity draws) + a state slot as e[10]; evicted slots
        are freed after this build"""
        e = self.ep.get(aid)
        if e is None:
            n, r = self.noise, self.rng
            e = self.ep[aid] = [r.uniform(*n["jitter"]), r.uniform(*n["drop"]), r.uniform(*n["fp"]), r.uniform(*n["seg"]),
                                int(r.integers(n["latency"][0], n["latency"][1] + 1)), None, None, r.uniform(*n.get("bleed", (0, 0))),
                                r.uniform(*n.get("drop_cls", (0, 0))), O.id_draws(n, r), self.free.pop(), r.uniform(*n.get("vel", (0, 0)))]
            sl = e[10]; self.t[sl] = 0; self.has[sl] = False
            for k, v in O.id_arrays([e[9]]).items(): self.ida[k][sl] = v[0]
            if len(self.ep) > 4096:   # shortcut (ObsV5's): ended episodes are never reported here, so drop the oldest half
                for k in list(self.ep)[:2048]: self.unfree.append(self.ep.pop(k)[10])
        return e

    def _id_arrays(self, eps):
        """ObsV5._id_arrays read from the slot arrays"""
        sl = np.array([e[10] for e in eps], np.int64)
        return {k: v[sl] for k, v in self.ida.items()}

    def build(self, vec, grid, meta, ids, cmd=None, who=None, gadget=None, hyper=None):
        o = from_state2(vec, grid, meta, who, derived=self.noise is None or not len(ids), gadget=gadget, hyper=hyper)
        if self.noise is None or not len(ids):
            return o
        err = self._cmd(o, cmd)
        eps = [self._episode(int(a)) for a in ids]
        nse = self._detect(o, meta, who, eps)             # ObsV5's noise frame (the same draws, in order)
        ent, r, B = o["ent"], self.rng, len(ids)
        # ---- velocity (vectorised): difference of two noisy detections, 0 for one not matched to the last decision
        sl = np.array([e[10] for e in eps], np.int64)
        on, cls = ent[..., 0] > 0.5, ent[..., 1:1 + len(ENT)].argmax(-1)
        move = (ent[..., VEL:VEL + 2] - o["self"][:, None, 6:8]) * (self.ticks / 10)
        pon, pcls, pxy, pn = self.pon[sl], self.pcls[sl], self.pxy[sl], self.pn[sl]
        pair = on[:, :, None] & pon[:, None] & (cls[:, :, None] == pcls[:, None])   # (B, row, last row) may match
        if self.noise.get("crops"):   # = ObsV5.build two-model: learned motion, one-to-one matching on back-shifted rows
            vsg = np.array([e[11] for e in eps], np.float32)
            raw = (ent[..., VEL:VEL + 2] + r.normal(size=(B, N_ENT, 2)).astype(np.float32) * vsg[:, None, None] + err[:, None]) * on[..., None]
            back = ent[..., XY:XY + 2] - (raw - o["self"][:, None, 6:8]) * (self.ticks / 10)
            d = _pair_dist(pair, back, pxy)
            j = d.argmin(2); m = O.one_to_one(_at(d, j), j, self.GATE) & self.has[sl][:, None]
            pe = np.where(m[..., None], np.take_along_axis(self.pest[sl], j[..., None], 1), raw)
            v, age = smooth_vel(raw, on, pe, np.where(m, np.take_along_axis(self.page[sl], j, 1), 0))
        else:
            d = _pair_dist(pair, ent[..., XY:XY + 2] - move, pxy)
            j = d.argmin(2); m = (_at(d, j) < self.GATE) & self.has[sl][:, None]
            pj = np.take_along_axis(pn, j[..., None], 1)
            raw = ent[..., VEL:VEL + 2] + (nse - pj) * (10 / self.ticks) + err[:, None]
            v, age = smooth_vel(raw, m, np.take_along_axis(self.pest[sl], j[..., None], 1), np.take_along_axis(self.page[sl], j, 1))
        self.pon[sl], self.pcls[sl], self.pxy[sl], self.pn[sl], self.has[sl] = on, cls, ent[..., XY:XY + 2], nse, True
        self.pest[sl], self.page[sl] = v, age
        ent[..., VEL:VEL + 2] = v
        # ---- latency (ring of R frames): the policy acts on the frame of e[4] decisions ago (the first one until then)
        t = self.t[sl]; lat = np.array([e[4] for e in eps], np.int64)
        w, rd = t % self.R, np.maximum(t - lat, 0) % self.R
        for k in o:
            self.ring[k][sl, w] = o[k]; o[k] = self.ring[k][sl, rd]
        self.t[sl] = t + 1
        if self.unfree: self.free += self.unfree; self.unfree = []
        return o


_ID_F32 = ("pk_en", "pk_m", "pw", "ppj", "pk_c", "pm_c")   # the scalar identity draws (float32 per slot)


def _at(d, j):
    """d (B, N, N) at the last-axis index j (B, N): with j = d.argmin(2) this is d.min(2) without a second pass"""
    return np.take_along_axis(d, j[..., None], 2)[..., 0]


def _pair_dist(pair, a, b):
    """(B, N, N) float32 |a[:, i] - b[:, k]| where pair[:, i, k], inf elsewhere: ObsV5.build's match distance over the
    (x, y) difference (obs_v5._hypot: the same float32 ops), computed only on the pairs that may match"""
    d = np.full(pair.shape, np.inf, np.float32)
    bi, i, k = np.nonzero(pair)
    if len(bi):
        d[bi, i, k] = O._hypot(a[bi, i] - b[bi, k])
    return d


def priv_fast(env, ids):
    """train_ppo.priv vectorised over the battles of the batch: (B, PRIV) true offset (/ 6000), hp fraction, alive"""
    from model import PRIV
    import env_v5 as E
    ids = np.asarray(ids, np.int64); B = len(ids)
    if not B: return np.zeros((0, PRIV), np.float32)
    by = {s.battle: s for s in env.I}; bat = ids >> 4; ub, inv = np.unique(bat, return_inverse=True)
    tab = np.zeros((len(ub), E.MAXN, 4), np.float32)             # rows past a battle's players stay 0 (not alive)
    for u, k in enumerate(ub):
        s = by[int(k)]; pl = s.inst.resp.pl; n = E.tag_n(s.cfg.get("tag"))
        tab[u, :n] = [[pl[q].x, pl[q].y, pl[q].hp / max(1, pl[q].max_hp), bool(pl[q].alive) and not pl[q].eliminated] for q in range(n)]
    c = tab[inv]; me = c[np.arange(B), ids & 15, :2]
    c[..., :2] = (c[..., :2] - me[:, None]) / 6000.0; c[c[..., 3] < 0.5] = 0
    return c.reshape(B, PRIV)                                       # E.MAXN rows = PRIV / 4 (train_ppo.priv)


def same(a, b):
    """bit-equality of two observation dicts"""
    return all(a[k].dtype == b[k].dtype and np.array_equal(a[k], b[k]) for k in a) and a.keys() == b.keys()


def _synthetic(rng, B, n_ids=40):
    vec = np.zeros((B, 436), np.float32); grid = np.zeros((B, 6, 25, 25), np.uint8)
    vec[:, 0] = rng.random(B); vec[:, 12:14] = rng.normal(size=(B, 2))
    for k in range(FAIR.EN_K):                           # a few enemies / projectiles drifting around
        o = FAIR.EN0 + k * FAIR.EN_F; vec[:, o] = rng.random(B) < 0.5; vec[:, o + 1:o + 3] = rng.normal(size=(B, 2)) * 0.4
        vec[:, o + 3:o + 5] = rng.normal(size=(B, 2)) * 0.2; vec[:, o + 5] = rng.random(B)
    for k in range(FAIR.PJ_K):
        o = FAIR.PJ0 + k * FAIR.PJ_F; vec[:, o] = rng.random(B) < 0.3; vec[:, o + 1:o + 3] = rng.normal(size=(B, 2)) * 0.4
    for k in range(FAIR.IT_K):                           # area effects of both sides (radius / kind columns)
        o = FAIR.IT0 + k * FAIR.IT_F; vec[:, o] = rng.random(B) < 0.3; vec[:, o + 1:o + 3] = rng.normal(size=(B, 2)) * 0.4
        vec[:, o + 4] = rng.choice([-1.0, 1.0], B); vec[:, o + 5] = rng.integers(1, 1320, B)
    grid[:, 0] = rng.integers(0, 30, (B, 25, 25))
    meta = np.stack([rng.integers(300, 17000, B), rng.integers(300, 17000, B), np.full(B, 100), np.full(B, 60), np.full(B, 60)], 1).astype(np.int32)
    ids = 16 + rng.choice(n_ids, B, replace=False)
    return vec, grid, meta, ids


def _who(rng, vec):
    """a synthetic `who` for _synthetic's rows: enemy-block / projectile rows owned by random players, sides, brawlers, cubes"""
    import env_v5 as E
    B = len(vec); w = np.full((B, N_ENT, 4), -1, np.int16); nh = len(O.id_lut()[0])
    for blk, off, K, Fn in ((0, FAIR.EN0, FAIR.EN_K, FAIR.EN_F), (FAIR.EN_K, FAIR.PJ0, FAIR.PJ_K, FAIR.PJ_F)):
        on = vec[:, off:off + K * Fn].reshape(B, K, Fn)[..., 0] > 0.5
        q = rng.integers(0, E.MAXN, (B, K)); w[:, blk:blk + K] = np.stack([q, (q * 7 + 3) % nh, q % 3 if blk else q % 2, (q * 5) % 13], -1)
        w[:, blk:blk + K][~on] = -1
    return w


def _check(steps=300):
    rng = np.random.default_rng(1)
    for nz in (O.NOISE, O.NOISE_2M):                     # the default noise and the two-model one (v5.12)
      a, b = O.ObsV5(noise=nz, seed=5), FastObsV5(noise=nz, seed=5)
      base = _synthetic(rng, 30); bw = _who(rng, base[0]); n_id = n_gad = n_cub = 0
      for t in range(steps):                                 # the same agents drift; random subsets per poll; new agents now and then
          vec, grid, meta, ids = base
          vec = vec + rng.normal(size=vec.shape).astype(np.float32) * 0.01 * (vec != 0)
          pick = rng.random(len(ids)) < 0.7
          ids2 = ids[pick] + 16 * (t // 50)                # every 50 polls a fresh set of agent ids
          x = (vec[pick], grid[pick], meta[pick], ids2)
          cmd = rng.normal(size=(int(pick.sum()), 2)).astype(np.float32) * 0.12 if t % 2 else None   # A2 path every other poll
          w = bw[pick] if t % 3 else None                  # identities given on 2 of 3 polls
          gd = (rng.random(len(ids2)) < 0.5).astype(np.float32) if t % 4 else None   # gadget ready (self 3, v5.7) on 3 of 4
          hy = (rng.random(len(ids2)) < 0.5).astype(np.float32) if t % 3 else None   # hypercharge ready (self 4, v5.8) on 2 of 3
          oa, ob = (m.build(*[y.copy() for y in x], cmd=cmd, who=w, gadget=gd, hyper=hy) for m in (a, b))
          assert same(oa, ob), t
          n_id += int(oa["ent"][..., O.ID_KNOWN].sum()); n_gad += int(oa["self"][:, 3].sum()); n_cub += int(oa["ent"][..., O.CUB + 1].sum())
      assert n_id > 1000 and n_gad > 100 and n_cub > 300, (n_id, n_gad, n_cub)   # identity path ran (known rows, wrong picks, links), self 3 set, cubes read
    # eviction path: > 4096 agents
    a, b = O.ObsV5(seed=6), FastObsV5(seed=6)
    for t in range(250):
        vec, grid, meta, _ = _synthetic(rng, 40)
        ids = np.arange(40) + 16 + 40 * (t // 2) * 16 if t % 3 else np.arange(40) * 16 + 16   # the first set keeps coming back
        w = _who(rng, vec)
        assert same(a.build(vec.copy(), grid.copy(), meta.copy(), ids, who=w), b.build(vec, grid, meta, ids, who=w)), t
    assert len(a.ep) == len(b.ep) and list(a.ep) == list(b.ep)
    # A2: no noise, no latency; we stand still, the commanded move says 0.12 tiles / tick right -> self = cmd and a still
    # enemy reads -(true own - cmd) = +0.12 x (as the agent: matched position difference + commanded own velocity)
    quiet = {k: (0.0, 0.0) for k in O.NOISE}; quiet["latency"] = (0, 0)
    vec, grid, meta, ids = _synthetic(np.random.default_rng(3), 4); vec[:, 12:14] = 0
    for k in range(FAIR.EN_K): vec[:, FAIR.EN0 + k * FAIR.EN_F + 3:FAIR.EN0 + k * FAIR.EN_F + 5] = 0
    cmd = np.tile(np.float32([0.12, 0.0]), (4, 1))
    quiet2 = dict(quiet, crops=True, vel=(0.0, 0.0))     # two-model: the same reading, on first sight already
    for ob in (O.ObsV5(noise=quiet, seed=1), FastObsV5(noise=quiet, seed=1), O.ObsV5(noise=quiet2, seed=1), FastObsV5(noise=quiet2, seed=1)):
        ob.build(vec.copy(), grid.copy(), meta.copy(), ids, cmd=cmd); o = ob.build(vec.copy(), grid.copy(), meta.copy(), ids, cmd=cmd)
        on = o["ent"][:, :FAIR.EN_K, 0] > 0.5
        assert np.allclose(o["self"][:, 6:8], cmd) and on.any()
        assert np.allclose(o["ent"][:, :FAIR.EN_K][on][:, O.VEL:O.VEL + 2], [0.12, 0.0], atol=1e-6), o["ent"][:, :FAIR.EN_K][on][:, O.VEL:O.VEL + 2]
    print("fast_obs ok: synthetic batches bit-equal to ObsV5 (%d polls + eviction), A2 commanded velocity" % steps)


if __name__ == "__main__":
    _check()
