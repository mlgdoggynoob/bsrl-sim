"""fastsim: a fast copy of Solo Showdown for practice (fastsim.c), next to the real game as the judge.

    v = Vec(256, setup, seed=0); obs = v.obs               # (envs * 10, NOBS); v.step(act) -> term, done, over
    python -m fastsim            # self-check (compiles) + speed when the game tables are there
    python -m fastsim.kits       # every brawler's kit read from the game's tables: what is copied, what is not
    python -m fastsim.parity     # the same scenes in the real game and here, side by side (reads what checks.super_audit recorded)
    python -m fastsim.train      # PPO in it; python -m fastsim.tune: settings for this PC; python -m fastsim.host: the policy in the real game

The C file is compiled on first use into $SIM_WORK (gcc / clang with OpenMP; on Windows zig cc with the OpenMP runtime that comes with PyTorch). Kits are rows of numbers read from the game's
tables (kits.py), maps come from maps.csv (maps()). Constants measured on recordings of the real host: move speed = Speed /
19.2 units a tick, volley angle = Spread x 0.375 degrees, reload = RechargeTime / 48 ticks, super charge = damage x
UltiChargeMul / 800,000, damage and HP x 2 (power 11), boxes 8,500 HP and 17-20 a battle, regen 13 % every 20 ticks after 60
quiet ticks, gas 20 % a second, knockback 6 x strength units over 10 ticks."""
import ctypes as C, functools, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
NP, MAXBOX = 10, 48
TERMS = ("dealt", "taken", "healed", "box", "cubes", "kills", "place", "win")
SEAT = ("bot", "lead", "noise", "aggr", "strafe", "kit", "gadget", "stars", "gears", "hyper", "eyes", "dodge", "dmgx", "hpx", "known", "latency", "lat_jitter", "loc", "spdx", "relx", "shotlag", "st_dealt", "st_taken", "st_cubes", "st_kills", "st_place", "fixed", "ease")   # fs_reset's seat row
SIZES = ("NPUB", "NOBS", "NORD", "NMV", "FM", "WORLD", "NTGT", "NTERM", "NME", "KE", "FE", "KU", "FU", "KP", "FP", "KA", "FA", "KB", "FB", "KC", "FC", "NDIR", "NSEAT", "FS")   # fs_sizes, then the table widths
# BrawlNet's errors on 6 drawn battles (notes/brawlnet.md), a row per kind (enemy, summon, shot, area, box, cube): share never seen, share missed a look, place (units, sd per axis), speed (units a tick, sd per axis); GHOST = shots that are not there per real one
ERR, GHOST = ((.005, .034, 21, 3.4), (.05, .07, 23, 3), (.058, .27, 55, 19), (.15, .12, 34, 0), (.01, .018, 17, 0), (.05, .06, 21, 0)), .23
GEARS = dict(bush=1, regen=2, damage=4, shield=8, reload=16, gadget=32, super=64)      # bits of the seat's gears (GR_* in fastsim.c). In the game only four brawlers may carry reload
PIPER = dict(gadget=0, stars=2, gears=GEARS["damage"] | GEARS["regen"], hyper=0)      # what she plays with, here, in the exam and live: no gadget or hypercharge, Snappy Sniping, damage and healing gears
STRENGTH = dict(dmgx=.2, hpx=.2, spdx=.1, relx=.2)                   # in place of everyone else's build: each number off by up to this much either way, drawn per battle. Walking gets half: the one speed gear gives 15 %, in bushes only
STYLE = slice(34, 39)                                                # self columns of the observation that hold a player's style, -1 .. 1 each: how much damage dealt, damage taken, cubes, kills and place count for it. 0: the normal weights
STYLES = dict(normal=(0,) * 5, careful=(-1, 1, 0, -1, 1), reckless=(1, -1, 0, 1, -1), greedy=(0, -1, 1, 0, 0))
STYLE_X = 3.0                                                        # a style of 1 counts three times as much, -1 a third
RULES = 2                                                            # goes up when practice changes: race.py then trains its ways again
TABLES = ("br", "sk", "pj", "ar", "st", "un", "it", "gd")
f32p, i32p, u8p = (np.ctypeslib.ndpointer(t, flags="C") for t in (np.float32, np.int32, np.uint8))


def load(L, T, ms):
    """put kit tables {name: 2D array} and maps into the library"""
    for k, n in enumerate(TABLES): b = np.ascontiguousarray(T[n], np.float32); L.fs_table(k, b.reshape(-1), len(b))
    L.fs_maps(len(ms))
    for k, (_, W, H, c, sx, sy, bx, by) in enumerate(ms): L.fs_map(k, W, H, c, len(sx), sx, sy, len(bx), bx, by)


def build_tryout(so, target=""):
    """compile fastsim.c for the bot's brain/tryout.py: no OpenMP and nothing else to install; target: a zig target (x86_64-windows-gnu from Linux)"""
    cc = [sys.executable, "-m", "ziglang", "cc", "-target", target] if target else ["zig", "cc"] if sys.platform == "win32" else [os.environ.get("CC", "gcc")]
    subprocess.run([*cc, "-O3", "-march=x86_64_v3" if len(cc) > 1 else "-march=x86-64-v3", "-ffast-math", "-Wno-unknown-pragmas", "-shared", *([] if so.endswith(".dll") else ["-fPIC"]), "-s", "-o", so, os.path.join(HERE, "fastsim.c"), *([] if so.endswith(".dll") else ["-lm"])], check=True)


def build(src, so):
    """compile fastsim.c to so (written beside it first: two processes may build at once)"""
    tmp = "%s.%d" % (so, os.getpid()); flags = ["-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared"]
    if sys.platform == "win32":      # zig has no OpenMP runtime of its own: link PyTorch's, which is in the process anyway
        d, l = tmp + ".def", tmp + ".omp.lib"; made = [d, l, tmp]
        with open(d, "w") as f: f.write("LIBRARY libiomp5md.dll\nEXPORTS\n" + "\n".join("__kmpc_" + k for k in "fork_call push_num_threads global_thread_num dispatch_init_4 dispatch_next_4 dispatch_deinit".split()))
        subprocess.run(["zig", "dlltool", "-m", "i386:x86-64", "-D", "libiomp5md.dll", "-d", d, "-l", l], check=True)
        subprocess.run(["zig", "cc", *flags, "-s", "-o", tmp, src, l], check=True)
    else: made = []; subprocess.run([os.environ.get("CC", "gcc"), *flags, "-fPIC", "-o", tmp, src, "-lm"], check=True)
    os.replace(tmp, so)
    for p in made:
        if os.path.exists(p): os.remove(p)


@functools.lru_cache(None)
def lib(game=True):
    """the compiled library with the game's kits and maps (game=False: none loaded, for the self-check)"""
    from fastsim.kits import COLS
    src = os.path.join(HERE, "fastsim.c"); work = os.path.expanduser(os.environ.get("SIM_WORK", "~/nb68/rl")); os.makedirs(work, exist_ok=True)
    so = os.path.join(work, "fastsim_%d.%s" % (int(os.path.getmtime(src)), "dll" if sys.platform == "win32" else "so"))
    if sys.platform == "win32": import torch      # loads libiomp5md.dll, which the library needs
    if not os.path.exists(so): build(src, so)
    L = C.CDLL(so); v = C.c_void_p; i = C.c_int; f = C.c_float; u = C.c_uint32
    for n, a in dict(fs_sizes=[i32p], fs_table=[i, f32p, i], fs_maps=[i], fs_map=[i, i, i, u8p, i, f32p, f32p, i, f32p, f32p], fs_config=[f, f, i, f, f, i, i], fs_ticks=[i], fs_every=[], fs_shots=[i],
                     fs_step=[v, i, i32p, f32p, u8p, u8p, f32p, i], fs_reset=[v, i, i32p, f32p, u], fs_reset_obs=[v, i, i32p, f32p, u, f32p], fs_info=[v, i32p], fs_obs1=[v, i, f32p], fs_aim=[v, i, i32p, f32p, f32p], fs_last=[v, i, i, i], fs_lessons=[v, i, i32p, i, i32p, i, i, i, i, f32p, f32p, i], fs_errors=[f32p, f], fs_sees=[v, i, i32p], fs_try_aimed=[v, i, i, f32p, i, i, i, i, f32p, f32p], fs_left=[v, i], fs_alive=[v], fs_copies=[v, i, i, i32p, i, i, i, u8p, f32p, i], fs_since=[v, i, i, i], fs_pend=[v, i, i, i, f32p], fs_try=[v, i, i, i32p, i, i, i, i, f32p, f32p, i],
                     fs_dump=[v, f32p, f32p, f32p, f32p, f32p, f32p, f32p, u8p, i32p], fs_put=[v, i, f, f, f, f, f, f], fs_do=[v, i, i, i, f, f], fs_run=[v, i], fs_get=[v, i, f32p], fs_hold=[v, i, f32p], fs_tell=[v, i, f32p],
                     fs_fill=[v, i, i, i, u8p, f32p, f32p, i, f32p, i, f32p, i, f32p, i, f32p, i, f32p, i, f32p]).items(): getattr(L, n).argtypes = a
    L.fs_habits.argtypes = [i]; L.fs_tally.argtypes = [v, i, i32p]
    L.fs_errors(np.ascontiguousarray(ERR, np.float32), GHOST); s = np.zeros(40, np.int32); L.fs_sizes(s); measure(L); LIBS.append(L)
    assert list(s[len(SIZES):len(SIZES) + len(TABLES)]) == [len(COLS[k]) for k in TABLES], "kits.COLS and the C enums differ"
    assert L.S["NSEAT"] == len(SEAT)
    if game: load(L, {k: t[1] for k, t in kit_tables().items()}, maps() + mirrored())
    return L


LIBS, HABITS = [], [0]


def measure(L):
    """the sizes the library works with now, as L.S and attributes (S["FH"]: habits per enemy, only when they are on)"""
    n = L.fs_habits(HABITS[0]); s = np.zeros(40, np.int32); L.fs_sizes(s); L.S = {k: int(x) for k, x in zip(SIZES, s)}; L.S.update({"FH": n} if n else {}); L.sizes = L.S; [setattr(L, k, L.S[k]) for k in SIZES[:8]]


def habits(on):
    """1: every observation ends (before the truth) with what the player has seen each enemy do, FH numbers per enemy row (habits() and known() in fastsim.c). Worlds and observations
    made before the switch have another size: call it first"""
    HABITS[0] = int(bool(on)); [measure(L) for L in LIBS]


def kit_tables():
    from fastsim.kits import tables
    return tables()


def use_numbers(which="build"):
    """whose numbers the kits have from now on: "build" = the game build in engine/game (as the exam's host), "current" = the newest game's
    (python -m fastsim.numbers FILE wrote them down). Brawlers of the build keep their rows, newer ones come behind them"""
    from fastsim import kits
    if which == kits.NUMBERS: return
    assert which in ("build", "current"), which
    kits.NUMBERS = which; kits.raw.cache_clear(); kits.tables.cache_clear()
    if lib.cache_info().currsize: [lib().fs_table(k, np.ascontiguousarray(t, np.float32).reshape(-1), len(t)) for k, t in enumerate(kit_tables()[n][1] for n in TABLES)]


def rows():
    """(brawler names, their rows)"""
    return kit_tables()["br"]


def map_rows(loc, rs, T):
    """one map's text rows -> (name, W, H, class bits, spawn x, y, box x, y); bits: 1 blocks shots, 2 blocks moves, 4 bush, 8 can be destroyed"""
    y = lambda r, k: r.get(k) == "true"
    bits = lambda ch: 0 if ch.isdigit() else y(T.get(ch, {}), "BlocksProjectiles") | y(T.get(ch, {}), "BlocksMovement") << 1 | (ch in "FR") << 2 | (y(T.get(ch, {}), "IsDestructible") and ch != ".") << 3
    H, W = len(rs), len(rs[0]); c = np.array([bits(ch) for r in rs for ch in r], np.uint8); at = lambda d: np.array([((x + .5) * 300, (y + .5) * 300) for y, r in enumerate(rs) for x, ch in enumerate(r) if ch == d], np.float32).reshape(-1, 2)
    s, b = at("1"), at("4")[:MAXBOX]; f = lambda a: np.ascontiguousarray(a, np.float32); return (loc, W, H, c, f(s[:, 0]), f(s[:, 1]), f(b[:, 0]), f(b[:, 1]))


@functools.lru_cache(None)
def maps():
    """the shipped Solo Showdown maps, in env_v5.locations() order"""
    from realgame import env_v5 as E
    from nbpc import diversity as D
    T = {r["TileCode"]: r for _, (_, r) in D.table("tiles.csv").items()}
    return [map_rows(l, D.map_reference(l)[1], T) for l in E.locations()]


@functools.lru_cache(None)
def mirrored():
    """every map flipped left to right, top to bottom and both, behind the shipped ones in the library: only practice plays them (train --mirror)"""
    def flip(m, h, v): n, W, H, c, sx, sy, bx, by = m; f = lambda a, on, L: np.ascontiguousarray(L * 300 - a if on else a, np.float32); return n + "|" * h + "-" * v, W, H, np.ascontiguousarray(c.reshape(H, W)[::-1 if v else 1, ::-1 if h else 1]).reshape(-1), f(sx, h, W), f(sy, v, H), f(bx, h, W), f(by, v, H)
    return [flip(m, h, v) for h, v in ((1, 0), (0, 1), (1, 1)) for m in maps()]


class Vec:
    """n battles of 10 seats. setup(rng, env) -> (map index, 10 brawler rows, (10, NSEAT) seat rows, SEAT order)."""
    def __init__(self, n, setup, seed=0, threads=0, obs=None):
        self.L = lib(); self.n, self.setup, self.rng, self.th = n, setup, np.random.default_rng(seed), threads or os.cpu_count()
        self.w = np.zeros((n, self.L.WORLD), np.uint8); self.obs = np.zeros((n * NP, self.L.NOBS), np.float32) if obs is None else obs
        self.term = np.zeros((n * NP, self.L.NTERM), np.float32); self.done = np.zeros(n * NP, np.uint8); self.over = np.zeros(n, np.uint8); self.cfg = [None] * n
        for e in range(n): self.reset(e)

    def ptr(self, e): return self.w[e].ctypes.data

    def reset(self, e):
        m, br, seat = self.cfg[e] = self.setup(self.rng, e)
        self.L.fs_reset_obs(self.ptr(e), m, np.ascontiguousarray(br, np.int32), np.ascontiguousarray(seat, np.float32), int(self.rng.integers(1, 2 ** 31)), self.obs[e * NP:(e + 1) * NP]); self.over[e] = 0

    def step(self, act):
        """act (n * 10, 4) int32: move, fire, target, offset -> (terms, done, envs over); over battles are not reset here"""
        self.L.fs_step(self.w.ctypes.data, self.n, np.ascontiguousarray(act, np.int32), self.term, self.done, self.over, self.obs, self.th)
        return self.term, self.done, np.flatnonzero(self.over)

    def info(self, e):
        """(10, 8): brawler row, alive, rank, hp, cubes, x, y, bot + 2 x died in the gas"""
        o = np.zeros((NP, 8), np.int32); self.L.fs_info(self.ptr(e), o); return o


def seats(n=NP, **kw):
    """n seat rows with the named columns set (a number or n numbers)"""
    s = np.zeros((n, len(SEAT)), np.float32)
    for k, v in kw.items(): s[:, SEAT.index(k)] = v
    return s


def bots(k, rng, level=1.0):
    """k scripted opponents, from clumsy to led, strafing, using their super; level 0-1 scales how good the best are. No star powers, gears, gadgets or hypercharges: strength()"""
    u = lambda a, b: rng.uniform(a, b, k); return seats(k, bot=1, lead=u(0, .3 + .7 * level), noise=u(.02, .25), aggr=u(.3, 1), strafe=u(0, .8 * level + .01), kit=u(0, .1 + .5 * level), dodge=np.clip(u(-.5, 1) * level, 0, 1), **strength(k, rng))


def tough(k, rng):
    """k scripted opponents at their best: full lead, hardly any noise, strafing, dodging, their super used well (notes/ideas.md)"""
    return {**dict(zip(("bot", "lead", "noise", "strafe", "dodge", "aggr", "kit"), (1, 1, .03, .8, .9, .7, .6))), **strength(k, rng)}


def held(s):
    """the corner of the styles that practice never deals (an eighth of them): greedy, cubes above all and damage taken for nothing. judge --fields held plays against it"""
    return (s[..., 2] > .3) & (s[..., 1] < -.3)


def styles(k, rng, out=False):
    """k random styles, (k, 5); out: from the corner that practice leaves out"""
    s = rng.uniform(-1, 1, (k, 5))
    while (b := held(s) != out).any(): s[b] = rng.uniform(-1, 1, (int(b.sum()), 5))
    return s


def style_cols(s): return {c: s[..., i] for i, c in enumerate(SEAT[21:26])}


def style(name):
    """a name of STYLES or five numbers "dealt,taken,cubes,kills,place" -> the seat's style columns"""
    s = np.array(STYLES[name] if name in STYLES else [float(x) for x in name.split(",")], float); assert s.shape == (5,) and np.abs(s).max() <= 1, name; return style_cols(s)


def style_pay(s):
    """what the reward terms (TERMS) of a player with style s are multiplied with: (..., 5) -> (..., 8)"""
    return STYLE_X ** np.asarray(s)[..., [0, 1, 1, 2, 2, 3, 4, 4]]


def strength(k, rng, much=1.0):
    """what stands for a build: random damage, HP, speed and reload (STRENGTH x much)"""
    return {c: 1 + much * x * rng.uniform(-1, 1, k) for c, x in STRENGTH.items()}


PAIRS = np.array([1 << i | 1 << j for i in range(6) for j in range(i)])      # two different gears of six; rng.choice per seat took a third of a reset


def loadout(k, rng, full=.7):
    """a gadget, two gears, a hypercharge (each kept with chance `full`), to try every rule in the self-check; practice deals strength()"""
    g = lambda: rng.random(k) < full; return dict(gadget=rng.integers(1, 3, k) * g(), gears=PAIRS[rng.integers(0, 15, k)] * g(), hyper=g())


LAT = 1.0, 5.0      # ticks from frame to action, drawn per battle: wide, because the live bot's delay is not measured yet


def lat_range(s):
    """"2.5,3.5" -> (2.5, 3.5): the ticks from frame to action of --lat ("" = LAT, one number = always that)"""
    v = [float(x) for x in str(s).split(",") if x] or LAT; lo, hi = v[0], v[-1]
    if len(v) > 2 or not 0 <= lo <= hi <= 8: raise ValueError("--lat LO,HI: game ticks (50 ms) from frame to action, 0 to 8, not %r" % s)      # 8: orders on their way that a World holds at 4 ticks a decision, with room
    return lo, hi


def vision(k, rng, delay=1.0, eyes=0.0, lat=LAT):
    """what stands between the game and the player, drawn per battle: lat = least and most ticks from frame to action, half the brawlers unknown at
    worst; eyes = 1: BrawlNet's recorded errors too (ERR in fastsim.c), 0: it misses nothing"""
    u = lambda a, b: rng.uniform(a, b, k); return dict(eyes=eyes, known=1 - u(0, .5), latency=u(*lat) * delay, lat_jitter=u(0, 1) * delay)
