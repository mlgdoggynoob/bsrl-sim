"""fastsim: a fast copy of Solo Showdown's core rules for practice (fastsim.c), next to the real game as the judge.

    v = Vec(256, seed=0); obs = v.obs                      # (envs * 10, NOBS); v.step(act) -> term, done; v.battles resets
    python -m fastsim            # self-check (compiles; no game files) + speed when the game tables are there
    python -m fastsim.train      # PPO in it; python -m fastsim.host: the policy in the real game

The C file is compiled on first use into $SIM_WORK (gcc / clang with OpenMP). Brawlers are rows of numbers read from the
game's tables (rows()), maps come from maps.csv (maps()). The constants measured on recordings of the real host
(16 battles of random actions, 24 of the native AI): move speed = Speed / 19.2 units a tick, volley angle = Spread x 0.375
degrees, reload = RechargeTime / 48 ticks, super charge = damage x UltiChargeMul / 800,000, damage and HP x 2 (power 11),
boxes 8,500 HP and 17-20 a battle, regen 13 % every 20 ticks after 60 quiet ticks, gas 20 % a second."""
import ctypes as C, functools, os, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
NP, NBR, MAXBOX = 10, 24, 48
TERMS = ("dealt", "taken", "healed", "box", "cubes", "kills", "place", "win")
f32p, i32p, u8p = (np.ctypeslib.ndpointer(t, flags="C") for t in (np.float32, np.int32, np.uint8))


def tables(L, b, ms):
    """load brawler rows and maps into the library"""
    b = np.ascontiguousarray(b, np.float32); L.fs_brawlers(b, len(b)); L.fs_maps(len(ms))
    for k, (_, W, H, c, sx, sy, bx, by) in enumerate(ms): L.fs_map(k, W, H, c, len(sx), sx, sy, len(bx), bx, by)


@functools.lru_cache(None)
def lib(game=True):
    """the compiled library with the game's brawlers and maps (game=False: none loaded, for the self-check)"""
    src = os.path.join(HERE, "fastsim.c"); work = os.path.expanduser(os.environ.get("SIM_WORK", "~/nb68/rl")); os.makedirs(work, exist_ok=True)
    so = os.path.join(work, "fastsim_%d.so" % int(os.path.getmtime(src)))
    if not os.path.exists(so):
        tmp = "%s.%d" % (so, os.getpid())
        subprocess.run([os.environ.get("CC", "gcc"), "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", "-o", tmp, src, "-lm"], check=True); os.replace(tmp, so)
    L = C.CDLL(so); v = C.c_void_p; i = C.c_int; f = C.c_float; u = C.c_uint32
    for n, a in dict(fs_sizes=[i32p], fs_brawlers=[f32p, i], fs_maps=[i], fs_map=[i, i, i, u8p, i, f32p, f32p, i, f32p, f32p], fs_config=[f, f, i, f, f, i, i],
                     fs_step=[v, i, i32p, f32p, u8p, u8p, f32p, i], fs_reset_obs=[v, i, i32p, f32p, u, f32p], fs_ticks=[i], fs_info=[v, i32p], fs_obs1=[v, i, f32p],
                     fs_fill=[v, i, i, i, f32p, i, f32p, i, f32p, i, f32p], fs_aim=[v, i, i32p, f32p, f32p]).items(): getattr(L, n).argtypes = a
    s = np.zeros(16, np.int32); L.fs_sizes(s); L.NOBS, L.WORLD, L.NTGT, L.NTERM = (int(x) for x in s[:4]); L.sizes = s.copy()
    if game: tables(L, rows()[1], maps())
    return L


@functools.lru_cache(None)
def rows():
    """(names, (n, NBR) float32) in fastsim.c's BR order, all playable brawlers"""
    import env_v5 as E, obs_v5 as O
    from nbpc import diversity as D
    sk, _ = O._tables(); T = D.table("characters.csv", live=False); num = lambda r, k: float(r.get(k) or 0); out = []
    for n in E.heroes():
        c = T[n][1]; w = sk.get(c.get("WeaponSkill"), {}); u = sk.get(c.get("UltimateSkill"), {}); p, q = O.skill_projectile(w), O.skill_projectile(u)
        ms = max(num(w, "MsBetweenAttacks"), 50); waves = max(1, round((num(w, "ActiveTime") - 50) / ms)); nb = max(1, num(w, "NumBulletsInOneAttack")); ub = u.get("BehaviorType")
        st = 0 if ub == "Attack" and num(u, "Damage") > 0 else 1 if ub == "Charge" else 2; rng = max(num(w, "CastingRange") * 100, 500)
        out.append((num(c, "Speed") / 19.2, num(c, "Hitpoints") * 2, num(w, "Damage") * 2, nb, num(w, "Spread") * .375, min(rng, 3400), min(max(num(p, "Speed"), 800), 6000) / 20,
                    num(p, "Radius") or 40, max(num(w, "RechargeTime"), 500) / 48, min(waves, 12), max(1, round(ms / 50)), max(2, num(w, "Cooldown") / 50), p.get("Indirect") == "true", not p,
                    num(p, "DamagePercentStart"), num(p, "DamagePercentEnd"), num(c, "CollisionRadius") or 120, num(c, "UltiChargeMul") / 800000, st,
                    min(max(num(u, "CastingRange") * 100, 600), 3400), num(u, "Damage") * 2, min(max(1, num(u, "NumBulletsInOneAttack")), 9), min(max(num(q, "Speed"), 1500), 6000) / 20, 400))
    return tuple(E.heroes()), np.array(out, np.float32)


@functools.lru_cache(None)
def maps():
    """[(location, W, H, class bits, spawn x, y, box x, y)] of the shipped Solo Showdown maps"""
    import env_v5 as E
    from nbpc import diversity as D
    T = {r["TileCode"]: r for _, (_, r) in D.table("tiles.csv").items()}; out = []
    bits = lambda ch: 0 if ch.isdigit() else (T.get(ch, {}).get("BlocksProjectiles") == "true") | (T.get(ch, {}).get("BlocksMovement") == "true") << 1 | (ch in "FR") << 2
    for l in E.locations():
        _, rs = D.map_reference(l); H, W = len(rs), len(rs[0]); c = np.array([bits(ch) for r in rs for ch in r], np.uint8)
        at = lambda d: np.array([((x + .5) * 300, (y + .5) * 300) for y, r in enumerate(rs) for x, ch in enumerate(r) if ch == d], np.float32).reshape(-1, 2)
        s, b = at("1"), at("4")[:MAXBOX]; f = lambda a: np.ascontiguousarray(a, np.float32)
        out.append((l, W, H, c, f(s[:, 0]), f(s[:, 1]), f(b[:, 0]), f(b[:, 1])))
    return out


class Vec:
    """n battles of 10 seats. setup(rng, env) -> (map index, 10 brawler rows, (10, 4) bot rows: on, lead skill, aim noise, aggression)."""
    def __init__(self, n, setup, seed=0, threads=0):
        self.L = lib(); self.n, self.setup, self.rng, self.th = n, setup, np.random.default_rng(seed), threads or os.cpu_count()
        self.w = np.zeros((n, self.L.WORLD), np.uint8); self.obs = np.zeros((n * NP, self.L.NOBS), np.float32)
        self.term = np.zeros((n * NP, self.L.NTERM), np.float32); self.done = np.zeros(n * NP, np.uint8); self.over = np.zeros(n, np.uint8); self.cfg = [None] * n
        for e in range(n): self.reset(e)

    def ptr(self, e): return self.w[e].ctypes.data

    def reset(self, e):
        m, br, bot = self.cfg[e] = self.setup(self.rng, e)
        self.L.fs_reset_obs(self.ptr(e), m, np.ascontiguousarray(br, np.int32), np.ascontiguousarray(bot, np.float32), int(self.rng.integers(1, 2 ** 31)), self.obs[e * NP:(e + 1) * NP])

    def step(self, act):
        """act (n * 10, 4) int32: move, fire, target, offset -> (terms, done, envs over); over battles are not reset here"""
        self.L.fs_step(self.w.ctypes.data, self.n, np.ascontiguousarray(act, np.int32), self.term, self.done, self.over, self.obs, self.th)
        return self.term, self.done, np.flatnonzero(self.over)

    def info(self, e):
        """(10, 8): brawler row, alive, rank, hp, cubes, x, y, bot + 2 x died in the gas"""
        o = np.zeros((NP, 8), np.int32); self.L.fs_info(self.ptr(e), o); return o


def bots(k, rng):
    """k rows of scripted opponents: skill varies from clumsy to led, steady shots"""
    return np.stack([np.ones(k), rng.uniform(0, 1, k), rng.uniform(.02, .25, k), rng.uniform(.3, 1, k)], 1).astype(np.float32)
