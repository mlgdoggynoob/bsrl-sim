"""A fastsim policy in the real game: the ladder's fixed battles (python -m realgame.ladder: battle k = map k mod 25, nine random
brawlers played by the game's own AI, the player under test on Piper), scored as ladder.py scores them.

    python -m fastsim.host --ckpt $SIM_WORK/fast/f1/last.pt --episodes 300 --n 4 [--also bot:150,clean:100]
    python -m fastsim.host --mode pixels --also pixels_try,link --want 60 --onnx P.onnx --eyes BrawlNet.onnx --bot ../bsrl    # the drawn exam
    python -m fastsim.host --check                                                                                                 # self-check, no game
The host's state fills a fastsim World, so the same C code finds what the camera and the bush rule show, makes the tracks and
computes the observation and the aim. --mode sets what stands between the game and the policy, --also plays the first battles
again with another mode on the same hosts:
  clean   exact positions, no delay, everyone's brawler known, her place on the map known
  bot     the live bot's hands: 1-5 ticks of delay, brawlers known 3 times in 4, place known; nothing is misread
  eyes    bot, and BrawlNet's recorded errors (ERR in fastsim.c)
  *_try   any of them, and she tries her actions out before she takes one (fastsim.tryout)
  noloc   bot, and her place on the map is not known
  delay2 / delay4 / ...   clean with that many ticks of delay
  link    the live bot's own code plays the exported file (--onnx, --bot) from the state written down as BrawlNet's output (fastsim.botview)
  link_id0    link with nobody's brawler known (the bot's brain_name_tags setting off, its default)
  link_eyes   link with BrawlNet's recorded errors
              every link and pixels row carries "card", the bot's own report card of the battle (brain.card), to lay beside live matches
  pixels  the game is drawn and the bot plays from the picture (--onnx, --bot, --eyes BrawlNet's file). Needs the renderer
  native  the game's own AI plays her: the row to beat (saved as native.jsonl)
The other nine carry a gadget, a star power, two gears and a hypercharge as live players do (--plain 1: nobody does, the first tables). Practice deals
them none of that (fastsim.train), so these battles show whether she copes with real builds. She carries fastsim.PIPER; --build regen adds her
hypercharge, bush / shield change her second gear too, old is the gadget, hypercharge and shield gear of the tables before that. Each build's rows are in a folder of their own.
The drawn game crashes on gadgets with a countdown over the head and on two star powers, so pixels* plays the brawler's other card in their
place (drawable(); 40 of battles 0-99 have one, the rest are the same battles as undrawn). --drawn 1 gives the other modes those kits too.
--suite hard: the nine others are the game's AI with player-like habits (engine/native/loader/botfx.c, --profile: human = dodging, retreating, bush memory,
finishing the weak, shots that lead; hard adds 15 % damage and HP and a faster plan; brutal 40 %). Its rows are in a folder of their own.
--shot-lag N: a shot leaves N ticks after the move of the same order, and her aim plans for it (the live bot: 2, with brain_hold_aim 1). 0 = as the exam always
was: one tick, not planned for.
--tape DIR writes every tick of the battles down (fastsim.tape), --first K plays battles K, K + 1, ... in place of 0, 1, ...
--lat LO,HI: every mode with the bot's delay draws it between these two in place of 1 to 5 ticks; the rows get names of their own (_latLO-HI).
--surprise 1: link* rows also say where the game's own battles went another way than the fast copy (the bot's brain/surprise.py): a list of what the copy gets wrong.
--ease X: her aim leads by 1 - X of an enemy's walk. --style careful / reckless / five numbers: the style she plays with (fastsim.style), for a policy that practiced with --styles (link* and pixels* play --onnx: export that with --style).
--want N in place of --episodes: battles 0, 1, 2, ... until every mode has N of them, the same ones. One whose host dies three times goes
into crashed.json (by host build) and is left out for every mode, now and in later runs; --vs adds rows of earlier runs to the table."""
import argparse, functools, hashlib, itertools, json, multiprocessing as mp, os, time
import numpy as np


def split(a):
    """snap2 dump -> characters, projectiles, items"""
    k = 8 + a[3] * 8; c = a[k:k + a[4] * 23].reshape(-1, 23); k += a[4] * 23; j = a[k:k + a[5] * 18].reshape(-1, 18); k += a[5] * 18
    return c, j, a[k:k + a[6] * 12].reshape(-1, 12)


@functools.lru_cache(None)
def ids():
    """data id -> fastsim row for projectiles, summons, areas and items; tiles.csv row + 1 -> tile bits; thrown per projectile row"""
    import fastsim as F
    from nbpc import diversity as D
    K = F.kit_tables(); ix = {k: {n: i for i, n in enumerate(K[k][0])} for k in K}; rows = lambda f: [r for r in D._rows(f, live=False) if r[next(iter(r))]]
    pj = {}; by_logic = {}
    for n, i in ix["pj"].items(): by_logic.setdefault(n, i)
    sk = rows("projectiles_skin.csv")
    for r in sk:
        if r["Name"] in ix["pj"]: by_logic.setdefault(r.get("LogicProjectile") or r["Name"], ix["pj"][r["Name"]])
    for k, r in enumerate(sk): pj[k] = ix["pj"].get(r["Name"], by_logic.get(r.get("LogicProjectile"), -1))
    un = {k: ix["un"][r["Name"]] for k, r in enumerate(rows("characters.csv")) if r["Name"] in ix["un"]}
    ar = {k: ix["ar"].get(r["Name"], ix["ar"].get(r.get("Logic"), -1)) for k, r in enumerate(rows("area_effects_skin.csv"))}
    it = {}; items = rows("items.csv")
    for k, r in enumerate(items): it[k] = ix["it"].get(r["Name"], ix["it"].get(r.get(list(r)[1]) or "", -1))
    y = lambda r, k: r.get(k) == "true"; tb = np.zeros(256, np.uint8); tb[0] = 3
    for n, (i, r) in D.table("tiles.csv").items():
        if i % 1000000 < 255: tb[i % 1000000 + 1] = y(r, "BlocksProjectiles") | y(r, "BlocksMovement") << 1 | y(r, "IsForest") << 2 | y(r, "IsDestructible") << 3
    return pj, un, ar, it, tb


def modes(name, rng, lat=None):
    """the seat columns of a mode for one battle; lat: least and most ticks of the bot's delay (None: practice's 1-5)"""
    import fastsim as F
    name = name.removesuffix("_try")
    if name.startswith("delay"): return dict(loc=1, known=1, latency=int(name[5:]))
    if name == "clean": return dict(loc=1, known=1)
    if name.startswith(("link", "pixels")): name = "bot"
    v = {k: (x[0] if np.ndim(x) else x) for k, x in F.vision(1, rng, eyes=float(name == "eyes"), lat=lat or F.LAT).items()}; return dict(v, loc=float(name != "noloc"))


class State:
    """one battle: host responses -> the World of the player under test"""
    def __init__(self, L, cfg, mode, k, ticks, lag=0, lat=None, style=None, ease=0.0):
        import fastsim as F
        self.F, self.L, self.dt, self.k, self.key, self.look = F, L, ticks, k, (mode, k), 2; self.W = np.zeros(L.WORLD, np.uint8); self.p = self.W.ctypes.data; self.prev = {}; names = F.rows()[0]; ix = {n: i for i, n in enumerate(names)}; self.map = [m[0] for m in F.maps()].index(cfg["tag"]["loc"]); self.tiles = F.maps()[self.map][3].copy()
        self.br = [ix[c] for c in cfg["tag"]["chr"]]; rng = np.random.default_rng([77, k]); self.seat = F.seats(10); m = modes(mode, rng, lat); self.think = mode.endswith("_try"); self.lat = m.get("latency", 0); self.latn = m.get("lat_jitter", 0); self.rng = rng
        for c, x in m.items(): self.seat[0, F.SEAT.index(c)] = x
        self.seat[0, F.SEAT.index("shotlag")] = lag; self.seat[0, F.SEAT.index("ease")] = ease
        for c, x in (style or {}).items(): self.seat[0, F.SEAT.index(c)] = x
        for c, x in cfg["tag"].get("kit", {}).items(): self.seat[0, F.SEAT.index(c)] = x

    def ids(self): return ids()
    def left(self, q): return 10      # ticks a shot has to go, as far as she can know (0: leave it out)

    def fill(self, r, st, start, grid=None, step=0):
        from realgame.env_v5 import gadget_ready, hyper_ready
        c, j, it = split(st); pji, uni, ari, iti, tb = self.ids(); P = np.zeros((10, 16), np.float32); W = self.F.maps()[self.map][1]; H = len(self.tiles) // W
        for i in range(10):
            p = r.pl[i]; q = self.prev.get(i, (p.x, p.y)); far = abs(p.x - q[0]) + abs(p.y - q[1]) > 1200
            P[i] = (self.br[i], p.alive and p.hp > 0 and not p.eliminated, p.x, p.y, 0 if far else (p.x - q[0]) / (step or self.dt), 0 if far else (p.y - q[1]) / (step or self.dt), p.hp, p.max_hp, p.ammo / 1000, min(1, p.super_charge / p.super_max) if p.super_max > 0 else 0, p.cubes_total, 0, gadget_ready(r, i), hyper_ready(r, i), getattr(r, "hyp_left")[i] > 0, 0); self.prev[i] = (p.x, p.y)
        thr = self.F.kit_tables()["pj"][1]; wpn = self.F.kit_tables()["br"][1]; sk = self.F.kit_tables()["sk"][1]; J = []; JD = []
        for q in j:
            vx, vy = int(q[3]) - int(q[6]), int(q[4]) - int(q[7])
            if not 0 <= q[2] < 10 or not 0 < abs(vx) + abs(vy) < 2000 or not self.left(q): continue
            row = pji.get(int(q[1]) % 1000000, -1); row = row if row >= 0 else max(0, int(sk[int(wpn[self.br[q[2]]][6])][13])); J.append((q[2], q[3], q[4], vx, vy, row, q[9], self.left(q), 0)); JD.append(q)
        pj = np.array(J, np.float32).reshape(-1, 9); BD = c[(c[:, 1] == 16000120) & (c[:, 6] > 0)]; bx = BD[:, [3, 4, 6]].astype(np.float32); cu = it[it[:, 1] == 18000009][:, 3:5].astype(np.float32)
        UD = [q for q in c if q[1] // 1000000 == 16 and int(q[1]) % 1000000 in uni and q[6] > 0 and 0 <= q[2] < 10]; U = np.array([(q[2], uni[int(q[1]) % 1000000], q[3], q[4], q[6], max(q[7], 1)) for q in UD], np.float32).reshape(-1, 6)
        AD = [q for q in it if q[1] // 1000000 == 17 and ari.get(int(q[1]) % 1000000, -1) >= 0]; A = np.array([(q[2] if 0 <= q[2] < 10 else -1, ari[int(q[1]) % 1000000], q[3], q[4]) for q in AD], np.float32).reshape(-1, 4)
        I = np.array([(q[2] if 0 <= q[2] < 10 else -1, iti[int(q[1]) % 1000000], q[3], q[4]) for q in it if q[1] // 1000000 == 18 and iti.get(int(q[1]) % 1000000, -1) >= 0], np.float32).reshape(-1, 4)
        if grid is not None:   # the live tiles around her: broken walls and bushes
            x0, y0 = int(P[0, 2] // 300) - 12, int(P[0, 3] // 300) - 12; g = tb[grid[0].astype(int)]; ys, xs = np.mgrid[0:25, 0:25]; ok = (xs + x0 >= 0) & (xs + x0 < W) & (ys + y0 >= 0) & (ys + y0 < H) & (grid[0] > 0); self.tiles[((ys + y0) * W + xs + x0)[ok]] = g[ok]
        self.src = r, JD, BD[:, 7], UD, AD, [q for q in it if q[1] // 1000000 == 18]      # the dump's own rows behind raw (their numbers, for botview)
        self.raw, self.ring = (P, pj, bx, cu, U, A, I), max(0, (r.tick - 440) // 100); f = np.ascontiguousarray; self.L.fs_fill(self.p, self.map, r.tick - start + 1, max(0, (r.tick - 440) // 100), self.tiles, f(self.seat.reshape(-1)), P.reshape(-1), len(pj), f(pj).reshape(-1), len(U), f(U).reshape(-1), len(A), f(A).reshape(-1), len(I), f(I).reshape(-1), len(bx), f(bx).reshape(-1), len(cu), f(cu).reshape(-1))


UNDRAWN = ("SpawnerDude_unique", "KickerDude_unique_2")      # star powers the drawn game crashes on in its first tick


def drawable(div, chrs):
    """a battle's setup -> the same, the cards the drawn game crashes on swapped for the brawler's other one (none left: no card): gadgets with a
    countdown over the head (state_vision.data.gadget_cards) and UNDRAWN. Likely the client gives their players a second bar that the
    simulation does not send (engine/native/loader/bar_fix.c), so it misreads the first snapshot. A battle without such a card stays as it was, so rows played before the swap count on"""
    from realgame import env_v5 as E
    from nbpc import diversity as D
    from state_vision.data import gadget_cards
    row = [r["Name"] for r in D._rows("cards.csv", live=False) if r["Name"]]; star = {b: [c for c in cs if row[c % 1000000] not in UNDRAWN] for b, cs in E.star_cards().items()}
    swap = lambda c, b, ok: c if not c or c in ok.get(b, []) else (ok.get(b) or [0])[0]
    return {**div, "gadget": [swap(c, b, gadget_cards()) for c, b in zip(div["gadget"], chrs)], "star": [swap(c, b, star) for c, b in zip(div["star"], chrs)]}


GEAR = dict(bush=("ForestSpeed", 1), regen=("HealthRegen", 2), damage=("LowHealthDamage", 4), shield=("ConsumableShield", 8))      # name in the game's table, bit of the seat's gears
BUILDS = {"piper": (0, 0, "damage", "regen"), "regen": (0, 1, "damage", "regen"), "bush": (0, 1, "damage", "bush"), "shield": (0, 1, "damage", "shield"), "old": (1, 1, "damage", "shield")}      # her gadget (0: none), hypercharge and gears, Snappy Sniping with each; "piper" = fastsim.PIPER


def kit(cfg, k, plain, drawn=False, build="piper"):
    """every player with a gadget, a star power, two gears and a hypercharge; Piper's own = build"""
    if plain: return cfg
    from realgame import env_v5 as E
    rng = np.random.default_rng([99, k]); cfg = E.with_hyper(E.with_gears(E.with_star_powers(E.with_gadgets(cfg, rng), rng), rng)); d = cfg["div"]; ge = {g["name"]: g["id"] for g in E.gear_rows()}
    ga, hy, *gs = BUILDS[build]; d["gadget"][0] = E.gadget_cards()["Sniper"][0] if ga else 0; d["star"][0] = E.star_cards(False)["Sniper"][1]; d["gear"][0] = [ge[GEAR[g][0]] for g in gs]; d["hyper"] = d["hyper"][not hy:]
    return {**cfg, "div": drawable(d, cfg["tag"]["chr"]) if drawn else d, "tag": {**cfg["tag"], "kit": dict(gadget=ga, stars=2, gears=sum(GEAR[g][1] for g in gs), hyper=hy)}}


def play(a, ks, conn, w):
    try:
        import torch, fastsim as F; from realgame import env_v5 as E, ladder as LA
        from fastsim.net import load, act
        from fastsim.botview import LOOK, BotSide, PixelSide
        from nbpc.maenv import MAEnv
        from nbpc import proto as P
        from fastsim.tryout import Tryout
        torch.set_num_threads(1); torch.manual_seed(100 + w); dice = np.random.default_rng(w); locs = E.locations(); net, ck = load(a.ckpt) if a.ckpt else (None, onnx_spec(a.onnx)); L = F.lib(); think = Tryout(L, threads=2); dt = ck["ticks"]; L.fs_ticks(dt); roster = E.heroes(); queue = list(ks); tries = {}
        def cfg(v, k): c = kit(LA.battle_cfg(a.suite, k, "Sniper", locs, roster, native=v == "native"), k, a.plain, a.drawn or v.startswith("pixels"), a.build); c["tag"]["v"] = v; return c
        class Env(MAEnv):
            def _restart(self, i, why):
                """the host died in a battle: no rank, play it again. Here and not from env.episodes: one that dies before its first tick has no row there, and the queue must be filled before the next reset"""
                if self.I[i].state != "boot":
                    t = self.I[i].cfg["tag"]; v, k = t["v"], t["k"]; tries[v, k] = tries.get((v, k), 0) + 1
                    if tries[v, k] < 3: queue.append((v, k))
                    else: print("battle %d of %s crashed 3 times: left out" % (k, v), flush=True); conn.send(dict(crash=(v, k)))
                return super()._restart(i, why)
            def _flags(self): return super()._flags() | (P.F_REC | P.F_MAP if a.tape else 0)
        # the host steps 1 tick when a delay has to be placed inside a decision, else a whole decision
        env = Env(1, lambda r, i: cfg(*queue.pop(0)) if queue else None, ticks=1, fair=True, max_ticks=4000, seed=w, tag="fh%d_%d" % (os.getpid(), w), want_state=True, inst_env=E.profile_env(E.native_profiles(a.profile if a.suite == "hard" else "")), **(dict(pixels=True, frame_stack=1, obs_size=(1600, 720)) if any(v.startswith("pixels") for v, _ in ks) else {}))
        cur = None; S = None; o = np.zeros(L.NOBS, np.float32); n_ep = 0; tape = __import__("fastsim.tape", fromlist=["Writer"]).Writer(a.tape) if a.tape else None; an, di = np.zeros(1, np.float32), np.zeros(1, np.float32); q = []; late = []; mv = 0; h = None; seen = []; bot = cur_bot = None; stuck = 0
        try:
            while True:
                try: obs, idn, _ = env.poll(min_ready=1, max_wait=.003); stuck = 0
                except RuntimeError as e:   # a drawn host that crashes again while it boots needs more than poll's 120 s
                    stuck += 1
                    if "no instance progressed" not in str(e) or stuck > 4: raise
                    continue
                for r in env.episodes[n_ep:]:
                    if r["restart"]: continue
                    if cur_bot and not r["player"] and (r["tag"]["v"], r["tag"]["k"]) == cur_bot.key: r["card"] = {**(cur_bot.row(r["rank"]) or {}), "lat": round(float(cur_bot.S.lat), 2)}      # lat: the delay it really had
                    conn.send(r)
                n_ep = len(env.episodes); s = env.I[0]
                if s.state == "idle":
                    if cur_bot: conn.send(dict(place=np.bincount(cur_bot.where, minlength=3)[[1, 0, 2]]))
                    break
                if not len(idn): continue
                r = s.inst.resp
                if tape: tape.add(s)
                if s.cfg["tag"]["v"] == "native": env.send(idn, np.zeros((len(idn), 4), np.int64)); continue
                if s.battle != cur: cur = s.battle; S = State(L, s.cfg, s.cfg["tag"]["v"], s.cfg["tag"]["k"], dt, a.shot_lag, a.lat, F.style(a.style), a.ease); q = []; late = []; mv = 0; n = 0; h = None; bot = None
                if s.cfg["tag"]["v"].startswith("pixels"):
                    if n % dt == 0: S.fill(r, s.inst.state_i32[:r.state_ints], s.start_tick, obs["grid"][0])
                    if bot is None:
                        if cur_bot: conn.send(dict(place=np.bincount(cur_bot.where, minlength=3)[[1, 0, 2]]))
                        bot = cur_bot = PixelSide(a.onnx, a.eyes, a.bot, S, lambda: n * .05, S.think); bot.key = S.key
                    x = bot.see(np.ascontiguousarray(s.stack[:, 160:1440]), n % dt == 0)
                    if x is not None: q.append((n + int(round(S.lat + S.rng.uniform(-1, 1) * S.latn)), *(int(v) for v in x)))
                elif s.cfg["tag"]["v"].startswith("link"):
                    if n % LOOK == 0: S.fill(r, s.inst.state_i32[:r.state_ints], s.start_tick, obs["grid"][0], LOOK)
                    if bot is None:
                        if cur_bot: conn.send(dict(place=np.bincount(cur_bot.where, minlength=3)[[1, 0, 2]]))
                        bot = cur_bot = BotSide(a.onnx, a.bot, S, names="id0" not in s.cfg["tag"]["v"], eyes="eyes" in s.cfg["tag"]["v"], think=S.think, surprise=bool(a.surprise)); bot.pol.view.wait = float(max(1, round(S.lat))); bot.pol.view.shot_lag = a.shot_lag; bot.key = S.key      # what the bot's delay meter finds
                    if n % LOOK == 0: bot.look(n)
                    if n % dt == 0: x = bot.act(n); q.append((n + int(round(S.lat + S.rng.uniform(-1, 1) * S.latn)), *(int(v) for v in x)))
                elif n % dt == 0:
                    S.fill(r, s.inst.state_i32[:r.state_ints], s.start_tick, obs["grid"][0]); L.fs_obs1(S.p, 0, o); seen.append(o.copy()) if a.dump else None; (x, _, _), h = act(net, torch.as_tensor(o[None]), h, a.greedy); x = x.numpy()[0].astype(np.int32)
                    if S.think:
                        with torch.no_grad(): lg = [l.numpy()[0] for l in net(torch.as_tensor(o[None]))[0]]
                        L.fs_pend(S.p, 0, mv, len(q) + len(late), np.array([(z[0] - n + 1, z[1], z[2], np.radians(z[3]), (z[4] + .5) / 8 * 2600) for z in q + [(t, -1, *f) for t, f in late]] or [(0,) * 5], np.float32).reshape(-1)); x = think.pick(S.p, 0, lg, dice)
                    L.fs_aim(S.p, 0, x, an, di); L.fs_last(S.p, 0, int(x[0]), int(x[1]))
                    d = float(min(di[0], 2600)); q.append((n + int(round(S.lat + S.rng.uniform(-1, 1) * S.latn)), int(x[0]), int(x[1]), int(round(np.degrees(an[0]))) % 360, int(np.clip(d / 2600 * 8 - .5, 0, 7))))
                f = (0, 0, 0)
                if q and q[0][0] <= n: _, mv, *f = q.pop(0)
                if a.shot_lag > 1 and 0 < f[0] < 3: late.append((n + a.shot_lag - 1, f)); f = (0, 0, 0)      # the host itself takes one tick
                if late and late[0][0] <= n and not f[0]: f = late.pop(0)[1]
                n += 1; env.send(idn, np.array([(mv, *f)], np.int64))
            if tape: tape.save()
        finally: env.close()
        if a.dump: np.save("%s.%d.npy" % (a.dump, w), np.stack(seen))
        conn.send(None)
    except Exception:
        import traceback; conn.send({"error": traceback.format_exc()})


def onnx_spec(path):
    """what an exported policy says of itself (fastsim.export)"""
    import onnxruntime as ort
    return json.loads(ort.InferenceSession(path, providers=["CPUExecutionProvider"]).get_modelmeta().custom_metadata_map["spec"])


def run(a, todo, path, nm):
    """plays the battles todo [(mode, k)] on a.n hosts, a row each -> the ones given up after three crashes"""
    ctx = mp.get_context("spawn"); left = []; ps = []; crashed = []
    for w in range(min(a.n, len(todo))): c, d = ctx.Pipe(); p = ctx.Process(target=play, args=(a, todo[w::a.n], d, w), daemon=True); p.start(); d.close(); left.append(c); ps.append(p)
    t0 = time.time(); k = 0; place = np.zeros(3, int)
    while left:
        for c in mp.connection.wait(left):
            r = c.recv()
            if r is None: left.remove(c); continue
            if "error" in r: [p.terminate() for p in ps]; raise RuntimeError(r["error"])
            if "place" in r: place += r["place"]; continue
            if "crash" in r: crashed.append(r["crash"]); continue
            if r["player"]: continue
            with open(path[r["tag"]["v"]], "a") as f: f.write(json.dumps(r) + "\n")
            k += 1
            if k % 25 == 0: print(nm, k, "%.0f s" % (time.time() - t0), flush=True)
    if place.any(): print("decisions with the place right / wrong / unknown: %d / %d / %d" % tuple(place))
    return crashed


def collect(want, modes, bad, have, play_):
    """plays on until every mode has a row of the same `want` battles -> their numbers. A battle that a mode's host dies in goes into bad
    ({k: mode}) and is left out for all of them; have(mode) = the battles with a row, play_([(mode, k)]) -> [(mode, k)] given up"""
    while True:
        ks = list(itertools.islice((k for k in itertools.count() if k not in bad), want)); got = {v: have(v) for v in modes}; todo = [(v, k) for k in ks for v in modes if k not in got[v]]
        if not todo: return ks
        lost = play_(todo); bad.update({k: v for v, k in lost}); new = {v: have(v) for v in modes}
        assert lost or any(k in new[v] for v, k in todo), "no battle finished and none was given up"


def exam(a, var, path, out, nm):
    """--want: the same battles for every mode and, over the stored list of battles that crash this host build, for every later run"""
    from realgame import ladder as LA
    with open(os.environ["NBHOST_BIN"], "rb") as f: host = hashlib.sha1(f.read()).hexdigest()[:12] + "_drawn" * a.drawn
    lst = os.path.join(out, "crashed.json"); has = json.load(open(lst)) if os.path.exists(lst) else {}; bad = {int(k): v for k, v in has.get(host, {}).items()}

    def play_(todo):
        lost = run(a, todo, path, nm)
        if lost:
            with open(lst, "w") as f: json.dump({**has, host: {**bad, **{k: v for v, k in lost}}}, f)
        return lost
    ks = collect(a.want, list(var), bad, lambda v: LA.read(path[v]), play_); names = [n for n in a.vs.split(",") if n] + [os.path.basename(path[v])[:-6] for v in var]; rows = {n: LA.read(os.path.join(out, n + ".jsonl")) for n in names}
    ks = [k for k in ks if all(k in rows[n] for n in names)]; t = LA.table(names, {n: {k: rows[n][k] for k in ks} for n in names})
    with open(os.path.join(out, "table_%s.md" % nm), "w") as f: f.write(t + "\n")
    print("%d battles that all %d have; left out because the host crashed: %s\n%s" % (len(ks), len(names), sorted(bad) or "none", t), flush=True)


def lat_arg(s):
    from fastsim import lat_range
    return lat_range(s) if s else None


def main():
    ap = argparse.ArgumentParser(); A = ap.add_argument
    A("--ckpt", default="", help="the checkpoint; link*, pixels* and native do without: they play --onnx"); A("--episodes", type=int, default=100); A("--n", type=int, default=4); A("--suite", default="field", choices=["field", "hard"]); A("--profile", default="hard", choices=["none", "human", "hard", "brutal"], help="--suite hard: how good the game's AI is"); A("--shot-lag", type=int, default=0); A("--ease", type=float, default=-1, help="the share of an enemy's walk that her aim does not lead by, .5 = half the lead (default: what the checkpoint practiced with). link* and pixels* read it from --onnx"); A("--lat", type=lat_arg, default=None, metavar="LO,HI", help="the bot's delay: ticks from frame to action, drawn per battle between these two (default 1,5; what live matches measured: the bot's dev/tools/match_card.py)"); A("--style", default="normal"); A("--mode", default="bot"); A("--also", default=""); A("--greedy", type=int, default=0); A("--dump", default="", help="save the observations to DUMP.k.npy (compare)"); A("--name", default=""); A("--tape", default="", help="write every tick of the battles into this folder (fastsim.tape)"); A("--first", type=int, default=0, help="the first battle of --episodes and --also"); A("--plain", type=int, default=0); A("--build", default="piper", choices=list(BUILDS), help="what Piper carries (BUILDS)"); A("--onnx", default="", help="link: the exported policy"); A("--eyes", default="", help="pixels: BrawlNet's file"); A("--surprise", type=int, default=0, help="link: 1 = the bot's surprise meter runs too: where the game does something else than the fast copy says (in the row's card; the bot's dev/tools/match_card.py --exam ROWS --surprise 20 reads it). Needs the .tryout files beside --onnx"); A("--bot", default=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "bsrl"), help="link: the bot's repo")
    A("--want", type=int, default=0, help="play on until every mode has this many battles, the same ones, none of which crashed (in place of --episodes and the numbers in --also)"); A("--drawn", type=int, default=0, help="1: every mode plays the kits of the drawn exam (rows saved as *_drawn; --want with a pixels mode sets it)"); A("--vs", default="", help="--want: rows saved earlier to compare with, names without .jsonl, the first is the reference"); A("--check", action="store_true"); a = ap.parse_args()
    if a.check: return check()
    from realgame import env_v5 as E, ladder as LA
    out = os.path.join(E.WORK, "ladder", "%s_Sniper%s" % (a.suite if a.suite == "field" else "hard." + a.profile, "" if a.plain else "_kits" if a.build == "old" else "_" + a.build)); os.makedirs(out, exist_ok=True); nm = a.name or ("fast_" + os.path.basename(os.path.dirname(os.path.abspath(a.ckpt))) if a.ckpt else os.path.splitext(os.path.basename(a.onnx))[0])
    var = {a.mode: a.want or a.episodes, **{x.split(":")[0]: a.want or int(x.split(":")[1]) for x in a.also.split(",") if x}}; pix = [v.startswith("pixels") for v in var]; eyes = lambda v: v.startswith(("link", "pixels"))
    if not a.ckpt and not (a.onnx and all(eyes(v) or v == "native" for v in var)): ap.error("--ckpt is needed (only link*, pixels* and native play without, and need --onnx)")
    given = a.ease
    if given < 0: import torch; a.ease = torch.load(a.ckpt, map_location="cpu", weights_only=False).get("args", {}).get("ease", 0) if a.ckpt else 0
    a.drawn = int(a.drawn or bool(a.want and any(pix))); name = lambda v: ("native" if v == "native" else nm + "_" + v + "_lag%d" % a.shot_lag * (a.shot_lag > 0) + ("_lat%g-%g" % a.lat if a.lat else "") + ("_" + a.style.replace(",", "_")) * (a.style != "normal") + "_ease%g" % given * (given >= 0)) + "_drawn" * (a.drawn and not v.startswith("pixels")); path = {v: os.path.join(out, name(v) + ".jsonl") for v in var}
    if a.want: return exam(a, var, path, out, nm)
    run(a, sorted(((v, k) for v, n in var.items() for k in range(a.first, a.first + n) if k not in LA.read(path[v])), key=lambda x: x[1]), path, nm)
    LA.report(out, [n for n in ("native", "rules") if n not in var and not a.drawn and os.path.exists(os.path.join(out, n + ".jsonl"))] + [name(v) for v in var])


def check():
    """the battles of --want and the kits of a drawn battle, without the game"""
    from realgame import env_v5 as E, ladder as LA
    dead = {("a", 2), ("b", 4), ("b", 6)}; rows = {"a": {0}, "b": set()}; calls = []; bad = {1: "a"}
    def play_(todo):
        calls.append(todo); lost = [x for x in todo if x in dead]
        for v, k in set(todo) - dead: rows[v].add(k)
        return lost
    ks = collect(4, ["a", "b"], bad, lambda v: set(rows[v]), play_); assert ks == [0, 3, 5, 7] and bad == {1: "a", 2: "a", 4: "b", 6: "b"}, (ks, bad)   # one dead battle in the second round too
    assert calls[0] == [("b", 0), ("a", 2), ("b", 2), ("a", 3), ("b", 3), ("a", 4), ("b", 4)] and all(set(ks) <= rows[v] for v in rows)
    n = len(calls); assert collect(3, ["a", "b"], bad, lambda v: rows[v], play_) == [0, 3, 5] and len(calls) == n                                     # nothing left to play
    try: collect(9, ["a"], {}, lambda v: set(), lambda todo: []); raise SystemExit("a run that gets nowhere must stop")
    except AssertionError: pass
    locs, roster, cards = E.locations(), E.heroes(), E.gadget_cards(); diff = []
    for k in range(100):
        a, b = (kit(LA.battle_cfg("field", k, "Sniper", locs, roster), k, 0, d) for d in (False, True)); g, h = [[c["div"].pop(x) for x in ("gadget", "star")] for c in (a, b)]; assert a == b
        assert all(y in cards[c] for y, c in zip(h[0], a["tag"]["chr"]) if y); diff.append(g != h); assert drawable(dict(gadget=h[0], star=h[1]), a["tag"]["chr"]) == dict(gadget=h[0], star=h[1]) and [x[0] for x in g] == [x[0] for x in h]
    assert sum(diff) == 40 and sum(diff[:60]) == 27, diff          # 27 of the first 60: as many as crashed when they were drawn
    print("host ok: --want keeps the battles of all modes the same, %d of 100 battles have a card that is not drawn" % sum(diff))


def compare(ckpt, dump, n=50, maps=25, eyes=1):
    """observations of the same policy here and there (maps = battles dumped, at most 25; eyes=0 for --mode clean): the columns whose mean or spread differ most (python -c "import fastsim.host as H; H.compare(ckpt, dump)")"""
    import glob, torch, fastsim as F
    from fastsim.net import load, act
    net, ck = load(ckpt); L = F.lib(); L.fs_ticks(ck["ticks"]); X = np.concatenate([np.load(p) for p in glob.glob(dump + ".*.npy")]); Y = []; nb = len(F.rows()[0]); pip = F.rows()[0].index("Sniper")
    def s(g, e): br = g.integers(0, nb, 10); br[0] = pip; b = F.bots(10, g); b[0] = F.seats(1, loc=1, **F.PIPER, **(F.vision(1, g) if eyes else dict(known=1)))[0]; return e % maps, br, b
    v = F.Vec(n, s, seed=3); live = np.ones(n, bool); a = np.zeros((n * 10, 4), np.int32)
    while live.any(): o = v.obs[::10].copy(); Y.append(o[live]); (x, _, _), _ = act(net, torch.as_tensor(o)); a[::10] = x.numpy(); _, d, _ = v.step(a); live &= ~d[::10].astype(bool); v.over[:] = 0
    Y = np.concatenate(Y); S = L.S; names = ["self%d" % i for i in range(S["FS"])] + ["ray%d.%s" % (i // 4, "wmbg"[i % 4]) for i in range(S["NME"] - S["FS"] - 242)] + ["tile%d" % i for i in range(242)]
    for k in "EUPABC": names += ["%s%d.%d" % (k, i, j) for i in range(S["K" + k]) for j in range(S["F" + k])]
    mx, my, sd = X.mean(0), Y.mean(0), np.maximum(X.std(0), Y.std(0)) + .02; z = (mx - my) / sd; print(len(X), "game rows,", len(Y), "fast rows")
    for q, w in ((X, "game"), (Y, "fast")): print(w, "share of rows with attack, super, gadget, hypercharge ready and last picked:", [(round(float((q[:, c] > .5).mean()), 3), round(float((np.round(q[:, 43] * 4) == k).mean()), 4)) for k, c in ((1, 3), (2, 5), (3, 7), (4, 8))])
    for i in np.argsort(-np.abs(z))[:45]: print("%-9s game %.3f +- %.3f   fast %.3f +- %.3f" % (names[i], mx[i], X[:, i].std(), my[i], Y[:, i].std()))


if __name__ == "__main__": main()
