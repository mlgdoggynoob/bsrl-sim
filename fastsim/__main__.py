"""python -m fastsim: self-check on a made-up map, then the speed on the game's maps when its tables are there"""
import os, time
import numpy as np
import fastsim as F


def check():
    L = F.lib(False); W = H = 60; c = np.zeros((H, W), np.uint8); c[30, 20:40] = 3; c[34:36, 28:33] = 4      # a wall across the middle, a bush under it
    at = np.array([((5 + 5 * i + .5) * 300, 10.5 * 300) for i in range(10)], np.float32); f = lambda a: np.ascontiguousarray(a, np.float32)
    row = np.array([37.5, 5600, 3600, 1, 0, 3000, 200, 100, 48, 1, 2, 10, 0, 0, 20, 100, 120, 93 / 8e5, 1, 2600, 1800, 1, 75, 400], np.float32)
    F.tables(L, row[None], [("m", W, H, c.reshape(-1), f(at[:, 0]), f(at[:, 1]), f([9000]), f([15000]))]); L.fs_ticks(2)
    w = np.zeros((1, L.WORLD), np.uint8); P = w[0].ctypes.data; o = np.zeros(L.NOBS, np.float32); a, d = np.zeros(1, np.float32), np.zeros(1, np.float32)

    def fill(t, xy, hp=None, br=None):
        pl = np.zeros((10, 12), np.float32)
        for i in range(10): pl[i] = (0, i < len(xy), *(xy[i] if i < len(xy) else (0, 0)), 0, 0, 5600, 5600, 3, 0, 0, 0)
        L.fs_fill(P, 0, t, 0, pl, 0, np.zeros((1, 6), np.float32), 0, np.zeros((1, 3), np.float32), 0, np.zeros((1, 2), np.float32)); L.fs_obs1(P, 0, o); return o[L.sizes[4]:L.sizes[4] + L.sizes[6]].copy()
    e = fill(10, [(3000, 6000), (4500, 6000)]); assert e[0] == 1 and e[1] == 1 and abs(e[3] - .5) < 1e-5 and e[13] == 1            # seen, 1500 units right, clear line
    L.fs_aim(P, 0, np.array([0, 1, 0, 4], np.int32), a, d); assert abs(a[0]) < 1e-4 and abs(d[0] - 1500) < 1
    L.fs_aim(P, 0, np.array([0, 1, 0, 6], np.int32), a, d); assert abs(np.degrees(a[0]) - 8) < 1e-3                                 # two offset steps = 8 degrees
    e = fill(12, [(3000, 6000), (9000, 6000)]); assert e[0] == 1 and e[1] == 0 and abs(e[3] - .5) < 1e-5 and abs(e[2] - .01) < 1e-6  # off camera: remembered where last seen, 2 ticks old
    e = fill(300, [(3000, 6000), (9000, 6000)]); assert e[0] == 0                                                                    # forgotten
    e = fill(400, [(9150, 8400), (9150, 9600)]); assert e[1] == 1 and e[13] == 0                                                     # the wall between
    assert fill(700, [(9150, 11700), (9150, 10350)])[0] == 0 and fill(702, [(9150, 11100), (9150, 10350)])[1] == 1                   # in the bush: hidden past 900 units, seen closer
    F.maps = lambda: [("m",)]; F.rows = lambda: (("x",), row[None])
    lib0, F.lib = F.lib, lambda: L; rng = np.random.default_rng(0)
    v = F.Vec(8, lambda g, e: (0, np.zeros(10, int), F.bots(10, g)), threads=2); T = np.zeros((80, 8)); act = np.zeros((80, 4), np.int32); live = np.ones(8, bool); n = 0
    while live.any() and n < 2100:
        t, _, _ = v.step(act); T += t * np.repeat(live, 10)[:, None]; live &= v.over == 0; n += 1
    assert not live.any()
    for e in range(8): i = v.info(e); assert sorted(i[:, 2])[:1] == [1] and len(set(i[:, 2])) >= 9 and T[e * 10:e * 10 + 10, 7].sum() <= 1, i[:, 2]
    assert abs(T[:, 6].mean() - .5) < .01 and T[:, 0].sum() <= T[:, 1].sum() + 1e-3                                                  # places average out; what is dealt is taken (the gas adds to it)
    z = np.isfinite(v.obs).all(); assert z; print("fastsim ok: aim, camera, bush, memory, walls, battles to the last player"); F.lib = lib0


def speed(s=3.0):
    nb, nm = len(F.rows()[0]), len(F.maps()); v = F.Vec(512, lambda g, e: (int(g.integers(nm)), g.integers(0, nb, 10), np.zeros((10, 4)))); g = np.random.default_rng(0); t = time.time(); n = 0
    while time.time() - t < s:
        _, _, o = v.step(np.stack([g.integers(0, 17, 5120), g.integers(0, 3, 5120), g.integers(0, v.L.NTGT, 5120), g.integers(0, 9, 5120)], 1).astype(np.int32)); [v.reset(int(e)) for e in o]; n += 5120
    print("%d decisions a second with observations (%d threads, random actions)" % (n / (time.time() - t), v.th))


if __name__ == "__main__":
    import importlib; r, m = F.rows, F.maps; check(); F.rows, F.maps = r, m
    try: F.lib.cache_clear(); speed()
    except (OSError, ImportError) as e: print("speed skipped: no game tables (%s)" % type(e).__name__)
