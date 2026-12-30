"""The live bot's own code in the exam (the bsrl repo beside this one): python -m fastsim.host --mode link --onnx OUT.onnx --bot ../bsrl

    python -m fastsim.botview --onnx OUT.onnx --bot ../bsrl --battles 20 [--surprise 1]      # the same in battles of the fast copy: seconds each, no host

BotSide (--mode link*): every second tick the host's state is written down as BrawlNet would say it (a vision_state.State: rows of class, score, place
from the camera's anchor, speed, HP, radius; the tiles around her) with the buttons as brain.screen says them, and the bot's FastPolicy (tracks,
place on the map, observation, policy) plays from that. So its way from BrawlNet's output to an action is tested without drawing a frame.
Nothing is misread, or with link_eyes as often as BrawlNet's recorded errors say (fastsim.ERR).
Both fill in the bot's report card of the battle (brain.card), which the exam's rows carry as "card": the bot's dev/tools/match_card.py lays live matches beside them.
PixelSide (--mode pixels*): the whole bot. The game draws every tick and the bot's Brain (BrawlNet, buttons, tracks, policy) plays from the
picture. Only the number of players left comes from the state, and nobody's brawler is known (brain_name_tags off).
FastBattle: a battle of the fast copy in the place of the host's (looks every 4th tick). Scripted opponents, exact numbers, no builds: what the bot's surprise meter
(brain.surprise, its OUT.tryout files beside OUT.onnx) has nothing to say about. --wrong "Shelly:speed:1.3" (or damage) changes one brawler's number in the battles, not in the
bot's files, and puts him on a third of the seats: the meter has to find him."""
import argparse, functools, json, sys, time, numpy as np

LOOK = 2                # ticks between two looks of BotSide: the bot looks up to 30 times a second
SEES = 1.0              # ticks the velocities that BotSide writes down run behind the game, for the bot's delay meter (BrawlNet's: brain.delay.SEES)


def bot(repo):
    if repo not in sys.path: sys.path.insert(0, repo)


@functools.lru_cache(None)
def tryout(onnx, repo):
    bot(repo)
    from bsrl.brain.tryout import Tryout
    t = Tryout.beside(onnx); assert t, "no .tryout files beside " + onnx; return t


class BotSide:
    def __init__(self, onnx, repo, S, names=True, eyes=0, think=False, surprise=False):
        bot(repo)
        from bsrl.brain import card as K, delay as D, fast_policy as P, spec as B, vision_state as V
        self.B, self.V, self.S, self.eyes = B, V, S, eyes; p = self.pol = P.load_policy(onnx, threads=1); self.rng = g = np.random.default_rng([5, S.k]); known = float(S.seat[0, S.F.SEAT.index("known")]); self.card, self.delay = K.Card(p), D.Delay(p.spec["wait"], p.view.rows[p.view.hero, P.O.STEP], SEES); self.known = (g.random(10) < known) & names
        p.live.who = lambda k: int(S.raw[0][self.of[k], 0]) if self.known[self.of.get(k, 0)] else None; p.live.held = lambda k: int(S.raw[0][self.of[k], 10]) if k in self.of else None; self.of, self.never, self.old, self.seen = {}, {}, {}, np.zeros(10, np.int32); self.where = []
        if think: p.tryout = tryout(onnx, repo)
        self.odd = None
        if surprise:
            from bsrl.brain.surprise import Surprise
            self.odd = Surprise(p, tryout(onnx, repo), int(S.seat[0, S.F.SEAT.index("shotlag")]))

    def missed(self, kind, ident):
        if not self.eyes: return False
        e = self.S.F.ERR[kind]; k = kind, ident
        if k not in self.never: self.never[k] = self.rng.random() < e[0]
        return self.never[k] or self.rng.random() < e[1]

    def state(self, tick):
        S, V, g = self.S, self.V, self.rng; P, pj, bx, cu, U, A, I = S.raw; x, y = P[0, 2:4].astype(float); ms = S.F.maps()[S.map]; W, H = ms[1], ms[2]; cam = min(max(x, 3000), W * 300 - 3000); at = np.array([cam, y - 400]); T = S.tiles.reshape(H, W); C = {n: i for i, n in enumerate(V.CLASSES)}; S.L.fs_sees(S.p, 0, self.seen); rows, who = [], []
        view = lambda X, Y: abs(X - cam) < 3850 - .138 * (Y - y) and -3090 < Y - y < 2330; n = lambda k, c: g.normal() * S.F.ERR[k][c] if self.eyes else 0.0
        def put(cls, X, Y, vx, vy, hp, rad, kind=None, j=-1): k = kind is not None; rows.append([C[cls], .9, X - at[0] + (n(kind, 2) if k else 0), Y - at[1] + (n(kind, 2) if k else 0), (vx + (n(kind, 3) if k else 0)) / 15, (vy + (n(kind, 3) if k else 0)) / 15, hp, rad]); who.append(j)      # units a tick -> tiles / s
        put("me", x, y, P[0, 4], P[0, 5], P[0, 6] / P[0, 7], P[0, 8])
        for j in np.flatnonzero(self.seen):
            if not self.missed(0, j): put("enemy", *P[j, 2:6], P[j, 6] / P[j, 7], 0, 0, j)
        new = {}
        for q, d in zip(U, S.src[3]):
            ox, oy = self.old.get(int(d[0]), q[2:4]); new[int(d[0])] = q[2], q[3]
            if q[0] > 0 and view(q[2], q[3]) and not self.missed(1, int(d[0])): put("enemy_summon", q[2], q[3], (q[2] - ox) / S.look, (q[3] - oy) / S.look, q[4] / q[5], 0, 1)
        self.old = new
        for q, d in zip(pj, S.src[1]):
            if q[0] > 0 and view(q[1], q[2]) and not self.missed(2, int(d[0])): put("enemy_shot", *q[1:5], 0, 0, 2)
            if self.eyes and q[0] > 0 and view(q[1], q[2]) and g.random() < S.F.GHOST: a, b = g.uniform(0, 2 * np.pi, 2); r = g.uniform(300, 1800); put("enemy_shot", q[1] + r * np.cos(a), q[2] + r * np.sin(a), 150 * np.cos(b), 150 * np.sin(b), 0, 0)
        ar, it = S.F.kit_tables()["ar"][1], S.F.kit_tables()["it"][1]; from_ = lambda q, R: q[0] != 0 and view(q[2], q[3]) and R >= 50
        for q, d in zip(A, S.src[4]):
            R = ar[int(q[1])][COL("ar", "RAD")]
            if from_(q, R) and not self.missed(3, int(d[0])): put("enemy_area", q[2], q[3], 0, 0, 0, R / 300, 3)
        for k, q in enumerate(I):
            i = int(it[int(q[1])][COL("it", "AR")]); R = ar[i][COL("ar", "RAD")] if i >= 0 else 500
            if from_(q, R) and not self.missed(3, (int(q[2]), int(q[3]))): put("enemy_area", q[2], q[3], 0, 0, 0, R / 300, 3)
        for q in bx:
            if view(q[0], q[1]) and not self.missed(4, (int(q[0]), int(q[1]))): put("box", q[0], q[1], 0, 0, min(q[2] / 8500, 1), 0, 4)
        for q in cu:
            if view(q[0], q[1]) and not self.missed(5, (int(q[0]), int(q[1]))): put("cube", q[0], q[1], 0, 0, 0, 0, 5)
        # the tiles around her as classes
        B = self.B; ix = B.SEG.index; live = np.select([T & 4 > 0, (T & 1 > 0) & (T & 8 > 0), T & 1 > 0, T & 2 > 0], [ix(n_) for n_ in ("bush", "destructible_wall", "indestructible", "water")], ix("floor")); ys, xs = np.mgrid[0:H, 0:W]; live = np.where(np.minimum(np.minimum(xs, ys), np.minimum(W - 1 - xs, H - 1 - ys)) < S.ring, ix("poison"), live)
        tx, ty = int(x // 300), int(y // 300); grid = np.pad(live, 12, constant_values=ix("out_of_bounds"))[ty:ty + 25, tx:tx + 25].astype(np.uint8); cy, cx = (np.mgrid[-12:13, -12:13] + np.array([ty, tx])[:, None, None]) * 300 + 150; ry = cy - y; grid[~((np.abs(cx - cam) < 3850 - .138 * ry) & (ry > -3090) & (ry < 2330))] = B.UNKNOWN
        self.who = who; return V.State(np.array(rows, float), (grid, -at % 300), None, True)

    def look(self, tick):
        self.pol.look(self.state(tick), tick * .05)
        if not self.pol.live.miss: self.delay.saw(tick * .05, *self.pol.live.v)
        for k, j in zip(self.pol.live.ids.tolist(), self.who):
            if k >= 0: self.of[k] = j

    def hud(self):
        p = self.S.raw[0][0]; return dict(battle=True, super=float(min(p[9], 1)), hyper=p[13] > 0, hyper_on=p[14] > 0, gadget=p[12] > 0, stun=False, silence=False, at={}, ammo=float(p[8]))

    def act(self, tick):
        """after look() of the same tick"""
        P = self.S.raw[0]
        if self.pol.live.t0 is None: self.pol.live.t0 = 0.0       # the exam has no countdown
        cubes, left = int(P[0, 10]), int(P[:, 1].sum()); a, _ = self.pol.step(self.hud(), cubes, left); self.delay.update(tick * .05); self.delay.order(tick * .05, int(a[0]), tick * .05); self.card.step(cubes, left); self.odd and self.odd.step(); w = self.pol.world; self.where.append(2 if w.k is None else int(w.k == self.S.map and np.hypot(*(w.xy - P[0, 2:4])) < 60)); return a

    def row(self, rank=None):
        """the bot's own report card of the battle, as in its match log (brain.card), with her true place; said = the one the bot would have written down"""
        r = self.card.row(self.delay, place=rank); r = r and {**r, "said": self.card.place()[0]}; return {**r, "surprise": self.odd.row()} if self.odd and r else r


@functools.lru_cache(None)
def COL(t, c):
    from fastsim.kits import COLS
    return COLS[t].index(c)


class _Hud:
    """the numbers brain.hud reads off the screen's text: the players left come from the state, my cubes from the bot's own digits"""
    left = 10
    def submit(self, *a, **k): pass
    def reset(self, **k): pass
    def track_cubes(self, tid): return None
    def values(self): return 1, None, self.left


@functools.lru_cache(None)
def brain(onnx, eyes, repo, think):
    """the bot's Brain on BrawlNet (eyes: its file)"""
    bot(repo)
    from bsrl.brain import fast_policy, player, vision_state
    wc = type("Wc", (), {"overlay": None})(); v = vision_state.StateVision(path=eyes); p = fast_policy.load_policy(onnx, threads=1)
    if think:
        from bsrl.brain.tryout import Tryout
        p.tryout = Tryout.beside(onnx)
    b = player.Brain(None, wc, vision=v, policy=p, send=lambda *e: None); b.hud = _Hud(); b.next_t = float("inf")
    b._start_match = b._end_match = lambda *a: None   # no rows in the bot's match log
    return b


class PixelSide:
    def __init__(self, onnx, eyes, repo, S, clock, think=False):
        b = self.b = brain(onnx, eyes, repo, think); self.pol = b.policy; self.S, self.clock = S, clock; self.name = next(iter(self.pol.trained)); self.hero = self.pol.hero(self.name); self.fresh = True
        b.clock = clock; b.was, b.bat_t, b.seen_t, b.act, b.match, b.delay = False, -1e9, None, np.zeros(4, int), None, None; b.screen.reset(); self.where = []; self.blind = 0
        if hasattr(b.vision, "old"): b.vision.old = []

    def see(self, frame, decide):
        """a drawn frame (720, 1280, 3) RGB -> the action on a decision, else None"""
        b = self.b; b.wc.frame_seen_at = self.clock() + 1e-6
        if not decide:
            if b.was: b._look(frame)
            return None
        P = self.S.raw[0]; b.hud.left = int(P[:, 1].sum())
        if self.fresh: b._new_battle(self.hero, self.name, self.clock()); b.match, b.bat_t = dict(battle_s=0.0, ms=[], hud=None, gadget=0), self.clock(); b.live.t0, self.fresh = self.clock(), False       # the exam has no countdown
        bat, _, _ = b._decide(frame, self.hero, self.name, self.clock()); self.blind += not bat
        w = self.pol.world; self.where.append(2 if w.k is None else int(w.k == self.S.map and np.hypot(*(w.xy - P[0, 2:4])) < 150)); return b.act if bat else np.zeros(4, int)

    def row(self, rank=None): r = self.b.card.row(self.b.delay, place=rank); return r and {**r, "said": self.b.card.place()[0]}


class FastBattle:
    """battle k of the fast copy as BotSide wants a host's state (fastsim.host.State)"""
    def __init__(self, k, seed=0, delay=(1.0, 5.0), lag=0, known=1.0, level=1.0, of=None, look=4):
        """of: a brawler that three of the nine play; look: ticks between two looks, 2 or 4 (the scripted opponents decide as often)"""
        import fastsim as F
        L = self.L = F.lib(); self.F, self.k, self.dt, self.map = F, k, 4, k % len(F.maps()); self.look = look; L.fs_ticks(look); g = self.rng = np.random.default_rng([seed, k]); me = F.rows()[0].index("Sniper"); br = g.integers(0, len(F.rows()[0]), 10); br[0] = me
        if of is not None: br[1:4] = of
        self.lat, self.latn = g.uniform(*delay), g.uniform(0, 1); b = F.bots(10, g, level)
        for c in F.STRENGTH: b[:, F.SEAT.index(c)] = 1
        b[0] = F.seats(1, loc=1, known=known, shotlag=lag, **F.PIPER)[0]; self.seat, self.lag, self.W = b, lag, np.zeros(L.WORLD, np.uint8); self.p = self.W.ctypes.data; self.given, self.mv = [], 0
        L.fs_reset_obs(self.p, self.map, np.ascontiguousarray(br, np.int32), np.ascontiguousarray(b, np.float32), int(g.integers(1, 2 ** 31)), np.zeros(10 * L.NOBS, np.float32)); self.term, self.done, self.over = np.zeros((10, L.NTERM), np.float32), np.zeros(10, np.uint8), np.zeros(1, np.uint8); self.sum = np.zeros(L.NTERM); self.tiles = F.maps()[self.map][3].copy(); self.fill()

    def fill(self):
        b = [np.zeros(s, np.float32) for s in ((10, 16), (200, 10), (24, 7), (72, 5), (64, 5), (48, 3), (64, 2))]; n = np.zeros(8, np.int32); self.L.fs_dump(self.p, *(x.reshape(-1) for x in b), self.tiles, n); P, pj, U, A, I, bx, cu = b; pj, U, A, I, bx, cu = (x[:k] for x, k in zip((pj, U, A, I, bx, cu), n)); self.tick, self.ring = int(n[6]), int(n[7])
        self.raw = P, pj[:, :9], bx, cu, U[:, :6], A[:, :4], I[:, :4]; ids = lambda x: x[:, -1:]; self.src = None, ids(pj), None, ids(U), ids(A), None

    def order(self, x):
        """the bot's action (move, fire, degrees, distance bucket) reaches the battle `lat` ticks later, its shot `lag` after that"""
        due = self.tick + 1 + int(round(self.lat + self.rng.uniform(-1, 1) * self.latn)); self.given.append((max([due] + [q[0] + 1 for q in self.given[-1:]]), int(x[0]), int(x[1]), np.radians(float(x[2])), (float(x[3]) + .5) / 8 * 2600))

    def step(self):
        """on to the next look -> is it over for her"""
        t, L = self.tick, self.L; self.mv = next((q[1] for q in reversed(self.given) if q[0] <= t), self.mv); on = [(q[0] - t, *q[1:]) for q in self.given if q[0] > t] + [(q[0] + self.lag - t, -1, *q[2:]) for q in self.given if q[0] <= t < q[0] + self.lag and 0 < q[2] < 3]; self.given = [q for q in self.given if q[0] + self.lag > t]
        L.fs_pend(self.p, 0, self.mv, len(on), np.array(on or [(0,) * 5], np.float32).reshape(-1)); L.fs_step(self.p, 1, np.full(40, -1, np.int32), self.term.reshape(-1), self.done, self.over, np.zeros(10 * L.NOBS, np.float32), 1); self.sum += self.term[0]; self.fill(); return bool(self.done[0] or self.over[0])


def battle(onnx, repo, S, **kw):
    """the bot plays S to its end -> the exam's kind of row"""
    b = BotSide(onnx, repo, S, **kw); b.pol.view.wait = float(max(1, round(S.lat))); b.pol.view.shot_lag = S.lag; over = False
    while not over:
        b.look(S.tick)
        if S.tick % S.dt == 0: S.order(b.act(S.tick))
        over = S.step()
    t = dict(zip(S.F.TERMS, S.sum.tolist())); rank = round(10 - t["place"] * 9); return dict(rank=rank, win=int(t["win"] > 0), ticks=S.tick, terms=t, tag=dict(k=S.k, v="fast"), card={**(b.row(rank) or {}), "lat": round(float(S.lat), 2)})


def wrong(text):
    """NAME:speed|damage:FACTOR -> his row; the number changes in the battles of the fast copy from now on"""
    import fastsim as F
    name, what, x = text.split(":"); K = F.kit_tables(); br = K["br"][0].index(name); i = 0 if what == "speed" else 1; k, row, col = (("br", br, COL("br", "SPEED")), ("sk", int(K["br"][1][br][COL("br", "WPN")]), COL("sk", "DMG")))[i]; t = np.array(K[k][1], np.float32); t[row, col] *= float(x); F.lib().fs_table(F.TABLES.index(k), t.reshape(-1), len(t)); return br


def main():
    import os, fastsim as F
    ap = argparse.ArgumentParser(); A = ap.add_argument; A("--onnx", required=True); A("--bot", default=os.path.join(os.path.dirname(F.HERE), "..", "bsrl")); A("--battles", type=int, default=20); A("--first", type=int, default=0); A("--lat", type=F.lat_range, default=F.LAT); A("--shot-lag", type=int, default=0); A("--known", type=float, default=1.0); A("--eyes", type=int, default=0); A("--try", dest="think", type=int, default=0); A("--look", type=int, default=4, choices=[2, 4], help="ticks between two looks; the delay meter needs 2"); A("--surprise", type=int, default=0); A("--wrong", default=""); A("--out", default="", help="write the rows here (for the bot's dev/tools/match_card.py --exam)"); a = ap.parse_args()
    of = wrong(a.wrong) if a.wrong else None; rows = []; t = time.time()
    for k in range(a.first, a.first + a.battles): rows.append(battle(a.onnx, a.bot, FastBattle(k, delay=a.lat, lag=a.shot_lag, known=a.known, of=of, look=a.look), eyes=a.eyes, think=bool(a.think), surprise=bool(a.surprise)))
    print("%d battles in %.0f s: place %.2f, wins %.1f %%" % (len(rows), time.time() - t, np.mean([r["rank"] for r in rows]), 100 * np.mean([r["win"] for r in rows])))
    if a.out:
        with open(a.out, "w") as f: f.writelines(json.dumps(r) + "\n" for r in rows)


if __name__ == "__main__": main()
