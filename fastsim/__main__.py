"""python -m fastsim: self-check on a made-up map and made-up kits, then the speed on the game's when its tables are there"""
import time
import numpy as np
import fastsim as F
from fastsim.kits import COLS


def tab(kind, *rows):
    """rows given as dicts of named columns -> a table (indices not named are -1)"""
    neg = {"PJ", "PJ2", "AR", "AR2", "ITEM", "UNIT", "SELFST", "HITST", "STE", "STS", "A1", "A2", "CHAIN", "BULLET", "TRAIL", "AURA", "DEATH", "PET", "SK", "GD1", "GD2", "ULT", "WPN", "OWPN", "OULT"}
    return np.array([[r.get(c, -1 if c in neg else 0) for c in COLS[kind]] for r in rows], np.float32).reshape(-1, len(COLS[kind]))


def toy():
    """one brawler: a sniper with a jump that leaves two bombs, a slowing puddle gadget"""
    pj = dict(SPD=200, RAD=100, DS=20, DE=100, C1=.85, CHDIST=1000, SC0=1, SC1=1, A2P=1)
    return dict(br=tab("br", dict(SPEED=720, HP=5600, CRAD=120, SCH=93 / 8e5, SCHU=90 / 8e5, OCH=35 / 8e5, WPN=0, ULT=1, OWPN=0, OULT=1, GD1=0, SPB=20, DMB=5, SHB=5, D0=1, D1=.9, D3=1, D6=.6, D7=.56, D10=.87, D14=1)),
                sk=tab("sk", dict(KIND=0, DMG=3600, NB=1, RANGE=3000, WAVES=1, WGAP=2, CD=10, RELOAD=48, AMMO=3, PJ=0, MOVE=1), dict(KIND=1, DMG=1800, NB=1, RANGE=2600, WAVES=1, WGAP=1, CD=1, RELOAD=10, AMMO=3, ITEM=0, NITEM=2, RITEM=200, CHSPD=75, CHTYPE=6)),
                pj=tab("pj", pj), ar=tab("ar", dict(TYPE=1, RAD=600, T=14, PUSH=70, BREAK=1, TICK=2), dict(TYPE=3, RAD=600, T=40, STE=0, TICK=2)), st=tab("st", dict(DUR=20, SLOWP=50, CHG=100)), un=tab("un"), it=tab("it", dict(TRIG=0, AR=0, ARM=16, LIFE=6)), gd=tab("gd", dict(KIND=4, CD=360, AR=1)))


def check():
    L = F.lib(False); W = H = 60; c = np.zeros((H, W), np.uint8); c[30, 20:40] = 3 | 8; c[34:36, 28:33] = 4      # a wall across the middle, a bush under it
    at = np.array([((5 + 5 * i + .5) * 300, 10.5 * 300) for i in range(10)], np.float32); f = lambda a: np.ascontiguousarray(a, np.float32); S = L.S
    F.load(L, toy(), [("m", W, H, c.reshape(-1), f(at[:, 0]), f(at[:, 1]), f([9000]), f([15000]))]); L.fs_ticks(4)
    w = np.zeros(L.WORLD, np.uint8); P = w.ctypes.data; o = np.zeros(L.NOBS, np.float32); a, d = np.zeros(1, np.float32), np.zeros(1, np.float32); z = np.zeros(9, np.float32); E0 = S["NME"]

    def fill(t, xy, tiles=None, **seat):
        w[:] = 0 if t < 0 else w; t = abs(t); pl = np.zeros((10, 16), np.float32)
        for i in range(10): pl[i, :9] = (0, i < len(xy), *(xy[i] if i < len(xy) else (0, 0)), 0, 0, 5600, 5600, 3)
        L.fs_fill(P, 0, t, 0, c.reshape(-1) if tiles is None else tiles, F.seats(10, **{**dict(known=1), **seat}).reshape(-1), pl.reshape(-1), 0, z, 0, z, 0, z, 0, z, 0, z, 0, z); L.fs_obs1(P, 0, o); return o[E0:E0 + S["FE"]].copy()
    e = fill(-10, [(3000, 6000), (4500, 6000)]); assert e[0] == 1 and e[1] == 1 and abs(e[3] - .5) < 1e-5 and e[13] == 1            # seen, 1500 units right, clear line
    A = lambda *x: (L.fs_aim(P, 0, np.array(x, np.int32), a, d), float(np.degrees(a[0])), float(d[0]))[1:]
    assert np.allclose(A(0, 1, 0, 4), (0, 1500), atol=1) and abs(A(0, 1, 0, 6)[0] - 8) < 1e-3                                         # two offset steps = 8 degrees
    k = S["KE"] + S["KU"] + S["KB"]; assert abs(A(0, 1, k + 4, 4)[0] - 90) < 1e-3 and A(0, 1, k + 4, 4)[1] > 1e8                       # a fixed direction, at full range
    e = fill(14, [(3000, 6000), (9000, 6000)]); assert e[0] == 1 and e[1] == 1 and abs(e[3] - .5) < 1e-5                             # off camera: remembered where last seen
    e = fill(300, [(3000, 6000), (9000, 6000)]); assert e[0] == 0                                                                    # forgotten after 10 s
    e = fill(-400, [(9150, 8400), (9150, 9600)]); assert e[1] == 1 and e[13] == 0                                                    # the wall between
    b = c.reshape(-1).copy(); b[30 * W + 28:30 * W + 33] = 0; assert fill(404, [(9150, 8400), (9150, 9600)], b)[13] == 1               # ... until it breaks
    assert fill(-700, [(9150, 11700), (9150, 10350)])[0] == 0 and fill(704, [(9150, 11100), (9150, 10350)])[1] == 1                  # in the bush: hidden past 900 units, seen closer
    n = [fill(20 * i if i > 1 else -20, [(3000, 6000), (4500, 6000)], eyes=3, known=0) for i in range(1, 301)]; h = np.array([x[1] for x in n]); x = np.array([x[3] for x in n if x[1]]) * 3000
    assert .84 < h.mean() < .95 and 50 < x.std() < 76 and not any(y[22] or y[23:].any() for y in n)                                    # BrawlNet's recorded errors, three times over: misses, places off, brawler unknown
    fill(-10, [(3000, 6000), (4500, 6000)], latency=5); L.fs_last(P, 0, 1, 0); fill(14, [(3000, 6000), (4500, 6000)], latency=5); q = S["NPUB"] - S["NMV"] * S["FM"] - S["NORD"]
    assert abs(o[q + 6] * 300 - 4 * 720 / 19.2) < .1 and o[q + 7] == 0                                                              # one order on its way: four ticks of it are walked before a new one arrives
    m = lambda k: o[S["NPUB"] - (S["NMV"] - k) * S["FM"]:][:S["FM"]]; assert m(1)[5] < m(0)[5] < m(9)[5] and m(1)[2] == 1               # a step right leads to the enemy, the way is free
    pj = np.array([[1, 4500, 6000, -200, 0, 0, 3600, 10, 0]], np.float32); pl = np.zeros((10, 16), np.float32); pl[:2, :9] = [(0, 1, 3000, 6000, 0, 0, 5600, 5600, 3), (0, 1, 4500, 6000, 0, 0, 5600, 5600, 3)]
    w[:] = 0; L.fs_fill(P, 0, 10, 0, c.reshape(-1), F.seats(10, known=1).reshape(-1), pl.reshape(-1), 1, pj.reshape(-1), 0, z, 0, z, 0, z, 0, z, 0, z); L.fs_obs1(P, 0, o); assert m(0)[0] == 1 and m(1)[0] == 1 and m(5)[0] < .95       # a shot comes straight at her: standing still is hit, a step aside is not
    x = np.concatenate([F.bots(10, np.random.default_rng(i)) for i in range(200)]); c = lambda k: x[:, F.SEAT.index(k)]; assert not any(c(k).any() for k in ("gadget", "stars", "gears", "hyper"))      # opponents have no builds ...
    assert all(abs(c(k).mean() - 1) < .02 and m * .9 < np.abs(c(k) - 1).max() <= m + 1e-6 for k, m in F.STRENGTH.items())                                     # ... but are a little stronger or weaker
    # rules, on the made-up kit
    g = lambda i: (lambda q: (L.fs_get(P, i, q), q)[1])(np.zeros(16, np.float32)); new = lambda: (L.fs_reset(P, 0, np.zeros(10, np.int32), F.seats(10, gadget=1).reshape(-1), 3), [L.fs_put(P, i, 600 + 900 * i, 17500, 9e5, 0, 0, 0) for i in range(10)])
    def shot(dist, y=6000): new(); L.fs_put(P, 0, 3000, y, 5600, 3, 0, 0); L.fs_put(P, 1, 3000 + dist, y, 9e5, 0, 0, 0); L.fs_do(P, 0, 0, 1, 0, 1e9); L.fs_run(P, 20); return 9e5 - g(1)[2]
    assert abs(shot(2900) - 3600) < 60 and 700 < shot(400) < 1100 and shot(3400) == 0 and g(0)[3] < 2.5                                # damage grows with distance, range ends, a bar is spent
    new(); L.fs_put(P, 0, 9150, 8900, 5600, 3, 1, 0); L.fs_put(P, 1, 9250, 8600, 9e5, 0, 0, 0); L.fs_do(P, 0, 0, 2, np.pi / 2, 1e9); L.fs_run(P, 10); assert g(0)[12] == 1                                # a jump: in the air
    L.fs_run(P, 14); assert 9e5 - g(1)[2] == 3600; L.fs_run(P, 14); assert np.hypot(g(1)[0] - 9250, g(1)[1] - 8600) > 200 and g(0)[12] == 0 and g(0)[1] > 11300   # two bombs hurt and push, she landed across the wall
    L.fs_put(P, 0, 9150, 8700, 5600, 3, 0, 0); L.fs_put(P, 1, 9150, 9700, 9e5, 0, 0, 0); L.fs_do(P, 0, 0, 1, np.pi / 2, 1e9); L.fs_run(P, 12); assert g(1)[2] < 9e5                                          # the wall they broke lets a shot through
    new(); L.fs_put(P, 0, 3000, 6000, 5600, 3, 0, 0); L.fs_put(P, 1, 3300, 6000, 9e5, 0, 0, 0); L.fs_do(P, 0, 0, 3, 0, 0); L.fs_do(P, 1, 5, 0, 0, 0); L.fs_run(P, 2); y0 = g(1)[1]; L.fs_run(P, 10); assert abs((g(1)[1] - y0) / 10 - 720 / 19.2 / 2) < .5 and g(1)[7] == 1   # the slowing puddle: half speed
    def odd(**s): L.fs_reset(P, 0, np.zeros(10, np.int32), F.seats(10, **s).reshape(-1), 3); [L.fs_put(P, i, 600 + 900 * i, 17500, 9e5, 0, 0, 0) for i in range(10)]; L.fs_put(P, 0, 3000, 6000, 5600, 0, 0, 0); L.fs_put(P, 1, 5000, 6000, 9e5, 0, 0, 0)
    def pace(**s): odd(**s); L.fs_do(P, 1, 5, 0, 0, 0); L.fs_run(P, 10); y0 = g(1)[1]; L.fs_run(P, 10); return abs(g(1)[1] - y0), g(0)[3]
    v0, r0 = pace(); v1, r1 = pace(spdx=1.1, relx=1.2); assert abs(v1 / v0 - 1.1) < .01 and abs(r1 / r0 - 1.2) < .02                  # a seat's own speed and reload
    def hit(n): h = g(1)[2]; L.fs_put(P, 0, 3000, 6000, 5600, 3, 0, 0); L.fs_do(P, 0, 0, 1, 0, 1e9); L.fs_run(P, 20); return h - g(1)[2]
    odd(gears=F.GEARS["shield"]); L.fs_put(P, 1, 5000, 6000, 1e4, 0, 0, 0); d = hit(0); z = hit(0); full = lambda t: (L.fs_put(P, 1, 5000, 6000, 1e9, 0, 0, 0), L.fs_run(P, t)); full(150); x = hit(0); full(230); y = hit(0); assert abs(z - d - 900) < 60 and abs(x - z) < 60 and abs(y - d) < 60, (d, z, x, y)      # the shield takes 900, and is back after 10 s at full HP
    def late(lag, lat=0, act=(3, 1, S["KE"] + S["KU"] + S["KB"], 4)):      # ticks until her shot is in the air, with a finger that is `lag` ticks behind
        L.fs_reset(P, 0, np.zeros(10, np.int32), F.seats(10, shotlag=lag, latency=lat).reshape(-1), 3); [L.fs_put(P, i, 600 + 900 * i, 17500, 9e5, 0, 0, 0) for i in range(10)]; L.fs_put(P, 0, 3000, 6000, 5600, 3, 0, 0); L.fs_ticks(1); t = np.zeros((10, L.NTERM), np.float32); dn = np.zeros(10, np.uint8); a_ = np.zeros((10, 4), np.int32); a_[0] = act; ov = np.zeros(1, np.uint8); ob = np.zeros((10, L.NOBS), np.float32); y = None
        for k in range(12):
            L.fs_step(P, 1, a_, t, dn, ov, ob, 1); a_[0] = -1; q = g(0); y = k if y is None and q[1] != 6000 else y
            if q[3] < 2.99: L.fs_ticks(4); return k - y, q[1] - 6000
    assert [late(n)[0] for n in (0, 1, 2)] == [0, 1, 2] and [late(n, 3)[0] for n in (0, 1, 2)] == [0, 1, 2], [late(n) for n in (0, 1, 2)]      # the move comes first, the shot `lag` ticks after it; with no new order (move -1) she walks on
    assert late(2)[1] > 3 * 720 / 19.2 * .3 and F.seats(3, **F.tough(3, np.random.default_rng(0)))[:, F.SEAT.index("lead")].min() == 1
    # styles: what the seat row says stands in the player's own row of the observation, the normal style leaves zeros there; the corner that practice leaves out
    y = F.style("reckless"); L.fs_reset_obs(P, 0, np.zeros(10, np.int32), F.seats(10, **y).reshape(-1), 3, X := np.zeros((10, L.NOBS), np.float32)); Z = X.copy(); L.fs_reset_obs(P, 0, np.zeros(10, np.int32), F.seats(10).reshape(-1), 3, Z)
    assert (X[:, F.STYLE] == F.STYLES["reckless"]).all() and not Z[:, F.STYLE].any() and (np.delete(X, np.r_[F.STYLE], 1) == np.delete(Z, np.r_[F.STYLE], 1)).all() and list(F.style("1,0,0,0,-.5").values()) == [1, 0, 0, 0, -.5]
    r = np.random.default_rng(2); a_, b_ = F.styles(500, r), F.styles(500, r, True); assert not F.held(a_).any() and F.held(b_).all() and F.held(np.array(F.STYLES["greedy"])) and (F.style_pay(np.zeros(5)) == 1).all() and np.allclose(F.style_pay(np.array(F.STYLES["careful"])), (1 / 3, 3, 3, 1, 1, 1 / 3, 3, 3))
    # habits: an enemy who steps aside to the same side whenever she shoots, then one who shoots at her as she walks; the rest of the observation is what it was without them
    def duel(on, side=5, lead=None, n=72):
        F.habits(on); w = np.zeros(L.WORLD, np.uint8); P = w.ctypes.data; o = np.zeros((10, L.NOBS), np.float32); t, dn, ov = np.zeros((10, L.NTERM), np.float32), np.zeros(10, np.uint8), np.zeros(1, np.uint8); L.fs_reset(P, 0, np.zeros(10, np.int32), F.seats(10, known=1).reshape(-1), 3); [L.fs_put(P, i, 600 + 900 * i, 17500, 9e5, 0, 0, 0) for i in range(10)]
        L.fs_put(P, 0, 3000, 6000, 9e5, 3, 0, 0); L.fs_put(P, 1, 5400, 6000, 9e5, 3, 0, 0); q = np.zeros(16, np.float32); a_ = np.zeros((10, 4), np.int32); a_[:, 3] = 4; k0 = S["KE"] + S["KU"] + S["KB"]
        for k in range(n):
            c = k % 12; step = 0 if not side else side if c < 4 else (side + 7) % 16 + 1 if c < 8 else 0; a_[:2] = 0, 0, k0, 4
            if lead is None: a_[0, 1] = c == 0; a_[1, 0] = step
            else:
                a_[0, 0] = step
                if c == 2: L.fs_get(P, 0, q); L.fs_do(P, 1, 0, 1, float(np.arctan2(q[1] + lead * (1 if side < 9 else -1) * 13 * 37.5 - 6000, q[0] - 5400)), 1e9)
            L.fs_step(P, 1, a_, t, dn, ov, o, 1)
        x = o[0].copy(); m = S["NPUB"]; r = [int(z) for z in (lambda q: (L.fs_tally(P, 0, q), q)[1])(np.zeros(8, np.int32))]; F.habits(0); return (x[m:m + 12], np.delete(x, np.s_[m:m + S["KE"] * 12]), r) if on else (None, x, r)
    (h, x, r), (_, x0, r0) = duel(1), duel(0); assert (x == x0).all() and r == r0 and sum(r[:4]) == 6, (r, r0)      # six shots, all meant for him; the same battle and observation without habits
    assert .6 < h[0] <= .67 and h[1] > .25 and h[2] > .35 and abs(h[5]) < .1 and h[3] > .3 and h[9] == h[11] == 0 and duel(1, 13)[0][2] < -.35, h      # six shots seen, he steps aside, always to the same side, and keeps the course he took
    h, g_, s_ = duel(1, 5, 1.0)[0], duel(1, 5, 0.0)[0], duel(1, 0, 0.0)[0]; assert h[11] > .15 > 0 > g_[11] and s_[10] < -.3 and s_[11] == 0 and all(.3 < x[9] < .45 and x[0] == 0 for x in (h, g_, s_)), (h, g_, s_)      # one who leads his shots, one who aims at where she is; shots that all come straight at her
    import torch; from fastsim.net import Net, upgrade      # a policy from before goes on as it was when its rows grow
    torch.manual_seed(0); n0 = Net(L.S, 64, 32); F.habits(1); n1 = Net(L.S, 64, 32); m = S["NPUB"]; o1 = torch.rand(6, L.NOBS); F.habits(0); n1.load_state_dict(upgrade(n0.state_dict(), n1)); o0 = torch.cat([o1[:, :m], o1[:, m + S["KE"] * 12:]], 1); (l0, v0, _), (l1, v1, _) = n0(o0), n1(o1); assert all(torch.allclose(p, q, atol=1e-5) for p, q in zip((*l0, v0), (*l1, v1)))
    # whole battles
    F.maps = lambda: [("m",)]; F.rows = lambda: (("x",), toy()["br"]); lib0, F.lib = F.lib, lambda: L; v = F.Vec(8, lambda r, e: (0, np.zeros(10, int), F.bots(10, r)), threads=2); T = np.zeros((80, 8)); act = np.zeros((80, 4), np.int32); live = np.ones(8, bool); n = 0
    while live.any() and n < 1100: t, _, _ = v.step(act); T += t * np.repeat(live, 10)[:, None]; live &= v.over == 0; n += 1
    assert not live.any()
    for e in range(8): i = v.info(e); assert (i[:, 2] >= 1).all() and i[:, 2].min() <= 2 and len(set(i[:, 2])) >= 8, i[:, 2]
    assert abs(T[:, 6].mean() - .5) < .03 and T[:, 0].sum() <= T[:, 1].sum() + 1e-3                                                  # places average out; what is dealt is taken (the gas adds to it)
    v = F.Vec(4, lambda r, e: (0, np.zeros(10, int), F.seats(10, **F.loadout(10, r), **F.vision(10, r), loc=1)), threads=1); r = np.random.default_rng(1)
    for _ in range(300): v.step(np.stack([r.integers(0, 17, 40), r.integers(0, 5, 40), r.integers(0, L.NTGT, 40), r.integers(0, 9, 40)], 1))
    assert np.isfinite(v.obs).all() and np.abs(v.obs).max() < 40
    # a World written out and filled in again is the same one; --lat sets the delay, and without it everything is drawn as before
    def dump(p): b = [np.zeros(s, np.float32) for s in ((10, 16), (200, 10), (24, 7), (72, 5), (64, 5), (48, 3), (64, 2))]; c, n = np.zeros(4096, np.uint8), np.zeros(8, np.int32); L.fs_dump(p, *(x.reshape(-1) for x in b), c, n); return [x[:k] for x, k in zip(b, (10, *n))], c, n
    v = F.Vec(1, lambda r, e: (0, np.zeros(10, int), F.bots(10, r)), threads=1)
    for _ in range(60): v.step(np.zeros((10, 4), np.int32))
    (pl, pj, un, ar, it, bx, cu), c, n = dump(v.ptr(0)); w2 = np.zeros(L.WORLD, np.uint8); f = lambda x, k: np.ascontiguousarray(x[:, :k]).reshape(-1) if len(x) else np.zeros(k, np.float32)
    L.fs_fill(w2.ctypes.data, 0, int(n[6]), int(n[7]), c, F.seats(10).reshape(-1), pl.reshape(-1), len(pj), f(pj, 9), len(un), f(un, 6), len(ar), f(ar, 4), len(it), f(it, 4), len(bx), f(bx, 3), len(cu), f(cu, 2)); z, c2, n2 = dump(w2.ctypes.data)
    assert n[6] == 240 and len(bx) and (n == n2).all() and (c == c2).all() and np.allclose(z[0], pl) and np.allclose(z[5], bx) and np.allclose(z[1][:, :7], pj[:, :7])
    d = lambda **k: F.vision(4000, np.random.default_rng(3), **k); a, b = d(), d(lat=(2.5, 3.5)); assert 1 <= a["latency"].min() < 1.1 and 4.9 < a["latency"].max() <= 5 and 2.5 <= b["latency"].min() and b["latency"].max() <= 3.5 and (a["known"] == b["known"]).all() and (a["lat_jitter"] == b["lat_jitter"]).all()
    assert F.lat_range("2.5,3.5") == (2.5, 3.5) and F.lat_range("3") == (3, 3) and F.lat_range("") == F.LAT == (1, 5)
    for bad in ("4,2", "1,2,3", "-1,2", "3,9"):
        try: F.lat_range(bad); raise SystemExit("--lat %s was taken" % bad)
        except ValueError: pass
    # practice: openings that stop early, and opponents paid for beating her
    from fastsim import train as T_
    def group(*flags): a = T_.args(["--run", "x", "--threads", "1", "--brawler", "x", *flags]); q = T_.Group(a, 0, 16, 1, __import__("torch").device("cpu")); q.full[:] = (0, 0, 0, 4); return q
    q = group("--p-open", "1", "--open-secs", "3"); n = 0
    for _ in range(40):
        q.step()
        if q.left: s, o = q.left; n += len({int(x) // 10 for x in s}); assert o.shape == (len(s), L.NOBS) and o[:, 0].min() > 0 and q.start[s].all()
    assert n >= 16 and not q.hist                                                                                                      # all of them stopped after 3 s, still alive, and none counts as a result
    q = group("--styles", "1", "--p-late", ".5"); st = np.zeros(0)
    for _ in range(400):
        term, dn = q.step(); i = np.flatnonzero(~dn)[0]; c = np.stack([x[2][:, 21:26] for x in q.v.cfg]).reshape(-1, 5); assert np.allclose(q.pays, q.wt * F.style_pay(c)) and np.allclose(q.pay[i], (term[i] * q.pays[i]).sum(), atol=1e-4); st = np.r_[st, c[~q.bot].any(1)]
    assert .15 < st.mean() < .35 and not F.held(c).any()      # everyone is "Piper" here: a quarter of them
    q = group("--spoil", "x", "--p-bots", "1"); seen = 0
    for _ in range(600):
        term, dn = q.step(); end = term[::10, 6] < .99; seen += float(q.extra.max() > 1); assert (q.old.reshape(-1, 10)[:, 0] | ~q.up.reshape(-1, 10)[:, 0]).all() and not q.old.reshape(-1, 10)[:, 1:].any()
    assert seen > 0 and q.hist; F.lib = lib0
    print("fastsim ok: aim, camera, bush, memory, walls and breaking them, the bot's eyes, jump, bombs, slow, late shots, a battle written out and read again, the bot's delay, battles to the last player, openings, styles, habits, opponents paid for beating her")


def speed(s=3.0):
    nb, nm = len(F.rows()[0]), len(F.maps()); g = np.random.default_rng(0); t = time.time(); n = 0; F.lib().fs_ticks(4)
    v = F.Vec(512, lambda g, e: (int(g.integers(nm)), g.integers(0, nb, 10), F.seats(10, **F.loadout(10, g), **F.vision(10, g), loc=1))); t = time.time()
    while time.time() - t < s:
        _, _, o = v.step(np.stack([g.integers(0, 17, 5120), g.integers(0, 5, 5120), g.integers(0, v.L.NTGT, 5120), g.integers(0, 9, 5120)], 1).astype(np.int32)); [v.reset(int(e)) for e in o]; n += 5120
    print("%d decisions a second with observations (%d threads, random actions)" % (n / (time.time() - t), v.th))


if __name__ == "__main__":
    r, m = F.rows, F.maps; check(); F.rows, F.maps = r, m
    try: F.lib.cache_clear(); speed()
    except (OSError, ImportError) as e: print("speed skipped: no game tables (%s)" % type(e).__name__)
