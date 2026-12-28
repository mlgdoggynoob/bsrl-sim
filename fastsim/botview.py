"""What the live bot's adapter would hand its fast-sim policy at one moment of a host battle, so the bot's own code (brain/fast_policy.py)
takes the exam: python -m fastsim.host --mode link --onnx OUT.onnx --bot ../bsrl

Every battle's sight errors are those of --mode bot (F.vision: place jitter, missed enemies and shots, unknown brawlers) plus what
only the adapter has: 7 % of the tiles read wrong, poison painted over tiles, HP as a share, no super charge below full, no box HP, a new track number
each time an enemy was out of sight, shooters linked only when seen, cubes of others unread for the first look.

PixelSide (--mode pixels_*) is the whole bot instead: the game draws every tick and the bot's own Brain (vision, adapter, policy) plays from
the picture. Only the HUD's text (cubes, players left) comes from the state, and nobody's brawler is known (brain_name_tags off)."""
import functools, sys, numpy as np

WRONG = .07


class BotSide:
    def __init__(self, onnx, repo, S, clock, names=True):
        if repo not in sys.path: sys.path.insert(0, repo)
        from bsrl.brain import fast_policy as P, spec as B
        self.B, self.P, self.S, self.clock = B, P, S, clock; self.pol = P.load_policy(onnx, threads=1); self.pol.clock = clock; self.rng = np.random.default_rng([5, int(S.rng.integers(1 << 30))]); c = lambda n: float(S.seat[0, S.F.SEAT.index(n)])
        self.jit, self.miss, self.pmiss = c("jitter"), c("miss"), c("shot_miss"); self.known = (self.rng.random(10) < c("known")) & names; self.known[0] = True
        self.tid = {}; self.seen = {}; self.next = 1000; self.pt = {}; self.wrong = None; self.moved = 0; self.pol.reset(); self.pol.t0 = clock(); self.where = []

    def arrays(self, tick):
        """-> the adapter's output dict"""
        B, S, g = self.B, self.S, self.rng; P, pj, bx, cu, U, A, I = S.raw; x, y = P[0, 2:4].astype(float); W, H = S.F.maps()[S.map][1], len(S.tiles) // S.F.maps()[S.map][1]; T = S.tiles.reshape(H, W); ring = S.ring; R = 3000.0; e = np.zeros((B.N_ENT, B.F_ENT), np.float32); tid = np.full(B.N_ENT, -1); link = np.full(B.N_ENT, -1); cam = min(max(x, 3000), W * 300 - 3000)
        view = lambda X, Y: abs(X - cam) < 3850 - .138 * (Y - y) and -3090 < Y - y < 2330; n = lambda: g.normal() * self.jit; tile = lambda X, Y: int(T[min(max(int(Y // 300), 0), H - 1), min(max(int(X // 300), 0), W - 1)])
        def put(k0, K, rows):
            for a, (d, cls, X, Y, vx, vy, hp, rad, t, l, br, cub) in enumerate(sorted(rows, key=lambda q: q[0])[:K]):
                q = e[k0 + a]; q[0] = 1; q[1 + B.ENT.index(cls)] = 1; q[B.XY:B.XY + 2] = (X - x) / R, (Y - y) / R; q[B.VEL:B.VEL + 2] = vx / 300, vy / 300; q[B.HP] = hp; q[B.RAD] = rad / R; q[B.RAD + 1] = cls == "enemy_area_effect"; tid[k0 + a] = t; link[k0 + a] = l
                if br is not None: q[B.ID0] = br + 1; q[B.ID_KNOWN] = 1
                if cub is not None: q[B.CUB:B.CUB + 2] = cub / 10, 1
        E = []
        for j in range(1, 10):
            p = P[j]; X, Y = float(p[2]), float(p[3])
            if not p[1] or not view(X, Y) or (tile(X, Y) & 4 and np.hypot(X - x, Y - y) > 900 and p[11] == 0) or g.random() < self.miss: continue
            if tick - self.seen.get(j, -99) > S.dt * 1.5: self.tid[j] = self.next; self.next += 1
            fresh = self.seen.get(j) is None; self.seen[j] = tick; E.append((np.hypot(X - x, Y - y), "enemy", X + n(), Y + n(), p[4], p[5], float(np.clip(p[6] / p[7] + g.normal() * .02, .02, 1)), 0, self.tid[j], -1, int(p[0]) if self.known[j] else None, None if fresh else int(p[10])))
        for q in U:
            if q[0] > 0 and view(q[2], q[3]) and g.random() > .15: E.append((np.hypot(q[2] - x, q[3] - y), "enemy_summon", q[2], q[3], 0, 0, q[4] / q[5], 0, 1, -1, None, None))
        put(0, B.EN_K, E); J = []
        for i, q in enumerate(pj):
            if q[0] == 0 or not view(q[1], q[2]) or g.random() < self.pmiss: continue
            o = int(q[0]); l = self.tid.get(o, -1) if self.seen.get(o) == tick else -1; key = (o, int(q[5]), int(round((q[3] ** 2 + q[4] ** 2) ** .5)), int(np.degrees(np.arctan2(q[4], q[3])))); t = self.pt.get(key)
            if t is None or tick - t[1] > S.dt * 1.5: t = [self.next, tick]; self.next += 1
            t[1] = tick; self.pt[key] = t; J.append((np.hypot(q[1] - x, q[2] - y), "enemy_projectile", q[1] + n() / 2, q[2] + n() / 2, q[3], q[4], 0, 0, t[0], l, int(P[o, 0]) if l >= 0 and self.known[o] else None, None))
        put(B.EN_K, B.PJ_K, J); put(B.EN_K + B.PJ_K, B.BX_K, [(np.hypot(q[0] - x, q[1] - y), "power_box", q[0], q[1], 0, 0, 0, 0, 1, -1, None, None) for q in bx if view(q[0], q[1]) and g.random() > .03])
        rad = S.F.kit_tables()["ar"]; rc = [i for i, c in enumerate(__import__("fastsim.kits", fromlist=["COLS"]).COLS["ar"]) if c == "RAD"][0]; it = [(np.hypot(q[0] - x, q[1] - y), "power_cube", q[0], q[1], 0, 0, 0, 0, 1, -1, None, None) for q in cu if view(q[0], q[1]) and g.random() > .15]
        it += [(np.hypot(q[2] - x, q[3] - y), "enemy_area_effect", q[2], q[3], 0, 0, 0, float(rad[1][int(q[1])][rc]), 1, -1, None, None) for q in A if q[0] > 0 and view(q[2], q[3]) and g.random() > .3]; put(B.EN_K + B.PJ_K + B.BX_K, B.IT_K, it)
        # tiles as seg classes; the wrong ones stay wrong while they are on screen
        if self.wrong is None: z = g.random(T.shape) < WRONG; self.wrong = np.where(z, g.integers(0, 7, T.shape), -1)
        live = np.select([T & 4 > 0, (T & 1 > 0) & (T & 8 > 0), T & 1 > 0, T & 2 > 0], [B.SEG.index(n) for n in ("bush", "destructible_wall", "indestructible", "water")], 0); live = np.where(self.wrong >= 0, self.wrong, live); ys, xs = np.mgrid[0:H, 0:W]; live = np.where(np.minimum(np.minimum(xs, ys), np.minimum(W - 1 - xs, H - 1 - ys)) < ring, B.SEG.index("poison"), live)
        xn, yn = np.clip(x + g.normal() * 15, 0, W * 300 - 1), np.clip(y + g.normal() * 15, 0, H * 300 - 1); tx, ty = int(xn // 300), int(yn // 300); G = np.pad(live, 12, constant_values=B.SEG.index("out_of_bounds"))[ty:ty + 25, tx:tx + 25].astype(np.uint8); cy, cx = (np.mgrid[-12:13, -12:13] + np.array([ty, tx])[:, None, None]) * 300 + 150; ry = cy - y; G[~((np.abs(cx - cam) < 3850 - .138 * ry) & (ry > -3090) & (ry < 2330))] = B.UNKNOWN; G[g.random(G.shape) < .05] = B.UNKNOWN
        p = P[0]; mv = self.pol.mv; sp = self.pol.heroes[next(iter(self.pol.trained))]["speed"]; a = (mv - 1) * np.pi / 8; s = np.array([[np.clip(p[6] / p[7] + g.normal() * .02, .02, 1), min(p[8] / 3, 1), p[9] >= 1, p[12] > 0, p[13] > 0, tile(x, y) & 4 > 0, sp * np.cos(a) if mv else 0, sp * np.sin(a) if mv else 0]], np.float32)
        return dict(self=s, ent=e[None], grid=G[None], battle=True, tid=tid, players=[], link=link, frac=(xn / 300 % 1, yn / 300 % 1))

    def act(self, tick):
        P = self.S.raw[0]; hero = self.pol.heroes[next(iter(self.pol.trained))]; a, _ = self.pol.step(self.arrays(tick), self.pol.cond(hero, 1, int(P[0, 10]), int(P[:, 1].sum()))); w = self.pol.world; self.where.append(2 if w.k is None else int(w.k == self.S.map and np.hypot(*(w.xy - P[0, 2:4])) < 60)); return a


class _Hud:
    """the numbers brain.hud reads off the screen's text, from the state"""
    left, cubes = 10, 0
    def submit(self, *a, **k): pass
    def reset(self, **k): pass
    def track_cubes(self, tid): return None
    def values(self): return 1, self.cubes, self.left


@functools.lru_cache(None)
def brain(mode, onnx, eyes, repo):
    """the bot's Brain with the eyes of a mode: pixels_state = the state network on every tick, pixels_looks = det + seg with brain_looks,
    pixels_today = det + seg once a decision; eyes = STATE,DET,SEG files"""
    if repo not in sys.path: sys.path.insert(0, repo)
    from bsrl.brain import fast_policy, player, vision, vision_state
    st, det, seg = eyes.split(","); wc = type("Wc", (), {"overlay": None})(); v = vision_state.StateVision(path=st, det_path=det) if mode == "pixels_state" else vision.Vision(det, seg)
    b = player.Brain(None, wc, vision=v, policy=fast_policy.load_policy(onnx, threads=1), send=lambda *e: None, looks=mode != "pixels_today"); b.hud = _Hud(); b.next_t = float("inf")
    b._start_match = b._end_match = lambda *a: None   # no rows in the bot's match log
    return b


class PixelSide:
    def __init__(self, mode, onnx, eyes, repo, S, clock):
        b = self.b = brain(mode, onnx, eyes, repo); p = self.pol = b.policy; self.S, self.clock = S, clock; self.name = next(iter(p.trained)); self.hero = p.hero(self.name); start = clock()
        def reset(): type(p).reset(p); p.t0 = start   # the exam has no countdown
        p.reset, p.clock = reset, clock; reset(); b.was, b.bat_t, b.seen_t, b.act, b.ad = False, -1e9, None, np.zeros(4, int), b._adapter(); self.where = []; self.blind = 0
        if hasattr(b.vision, "old"): b.vision.old = []

    def see(self, frame, decide):
        """a drawn frame (720, 1280, 3) RGB -> the action on a decision, else None"""
        b = self.b; b.wc.frame_seen_at = self.clock() + 1e-6
        if not decide:
            if b.looks and b.was: b._look(frame, self.hero)
            return None
        P = self.S.raw[0]; b.hud.cubes, b.hud.left = int(P[0, 10]), int(P[:, 1].sum()); bat, _, _ = b._decide(frame, self.hero, self.name, self.clock()); self.blind += not bat
        w = self.pol.world; self.where.append(2 if w.k is None else int(w.k == self.S.map and np.hypot(*(w.xy - P[0, 2:4])) < 150)); return b.act if bat else np.zeros(4, int)
