"""A fastsim checkpoint -> the file the BSRL bot plays (its brain/fast_policy.py), and the rows its test replays.

    python -m fastsim.export CKPT OUT.onnx [--name run/uN] [--wait 3] [--shot-lag 1]     # drop OUT.onnx into the bot's models/policy/
    python -m fastsim.export --bench A.onnx B.onnx                        # ms a decision costs this PC's processor, by threads, with and without trying moves out first
    python -m fastsim.export --check                                      # made-up kit: the graph = torch, and FIXTURE rows
    python -m fastsim.export --fixture tests/assets/fast_obs.json.gz      # rewrite the bot's made-up observation rows
OUT.onnx: input o (1, 941: what the policy sees, without the truth that the value function read in training), outputs move, fire, target (attack / super / gadget x 29), offset logits. Its metadata `spec` (JSON) holds what the
bot needs of the game's numbers: kind "fastsim", ticks a decision, wait (the ticks from frame to action it plans for),
brawlers (ROW columns each), heroes {item name: name, display, row, speed (tiles / tick)}, trained, loadout, gadget, maps (name, W, H, tile bits
in base64). A policy that reads the enemies' habits (fastsim.habits) has KE x FH
more inputs behind those and `habits` = FH in its spec: a bot that does not make them sees another n_obs and refuses the file. --style careful (fastsim.style) writes the style into the
graph, for a policy that practiced with --styles: the bot keeps sending zeros there. It is made from the game's files: keep it out of git."""
import argparse, base64, gzip, json, os, tempfile
import numpy as np
import torch
import fastsim as F
from fastsim.kits import COLS
from fastsim.net import Net, load

SEAT = F.PIPER; LOADOUT = dict(ambush=SEAT["stars"] & 1, snappy=SEAT["stars"] >> 1 & 1, hyper=SEAT["hyper"], **{g: int(SEAT["gears"] & F.GEARS[g] > 0) for g in ("damage", "bush", "shield")})


def brawler_rows(T):
    """traits (20), hp, reload, bars, damage a bar, cooldown, shot speed, share of the damage up close, its shots: thrown, radius, damage of one, walk (units a tick): one row a brawler"""
    c = lambda t, k: COLS[t].index(k); out = []
    for b in T["br"]:
        s = T["sk"][int(b[c("br", "WPN")])]; g = lambda k: float(s[c("sk", k)]); p = T["pj"][int(g("PJ"))] if g("PJ") >= 0 else None; q = lambda k: float(p[c("pj", k)])
        out.append([float(v) for v in b[c("br", "D0"):c("br", "D0") + 20]] + [float(b[c("br", "HP")]), g("RELOAD"), g("AMMO"), g("DMG") * g("NB") * g("WAVES"), g("CD"), q("SPD") if p is not None else 400.0, q("DS") / 100 if p is not None and q("DE") > 0 else 1.0, float(p is not None and q("LOB") > .5), q("RAD") if p is not None else 100.0, g("DMG"), float(b[c("br", "SPEED")]) / 19.2])
    return out


def spec(T, maps, hero, ticks, wait, lag=0, ease=0):
    c = COLS["gd"].index; g = int(T["br"][hero][COLS["br"].index("GD%d" % SEAT["gadget"])]) if SEAT["gadget"] else -1; gd = T["gd"][g] if g >= 0 else np.zeros(len(COLS["gd"]))
    return dict(**({"shot_lag": lag} if lag else {}), **({"ease": ease} if ease else {}), **({"habits": F.lib(False).S["FH"]} if F.HABITS[0] else {}), kind="fastsim", n_obs=F.lib(False).NPUB, ticks=ticks, wait=wait, brawlers=[[round(v, 6) for v in r] for r in brawler_rows(T)], hero=hero, loadout=LOADOUT, gadget_kind=float(gd[c("KIND")]),
                gadget_reach=float(gd[c("B")]) if gd[c("KIND")] == 5 and gd[c("C")] > .5 else 0.0, maps=[dict(name=m[0], W=int(m[1]), H=int(m[2]), bits=base64.b64encode(np.asarray(m[3], np.uint8).tobytes()).decode()) for m in maps])


class _Graph(torch.nn.Module):
    def __init__(self, net, style=None):
        super().__init__(); self.net = net; self.style = None
        if style is not None and np.any(style): self.style = torch.zeros(1, net.S["NPUB"]); self.style[0, F.STYLE] = torch.as_tensor(style, dtype=torch.float32)
    def forward(self, o):
        if self.style is not None: o = o + self.style
        (mv, fi, tg, of), v, _ = self.net(o); return mv, fi, tg, of


@torch.no_grad()
def export(net, out, sp, style=None):
    """net -> out with the spec inside, checked row by row against torch"""
    import onnx, onnxruntime as ort
    assert net.rnn is None, "the bot keeps no memory state for a GRU policy yet"
    net = net.eval(); net.floor = 0.0; g = _Graph(net, style); torch.onnx.export(g, torch.rand(1, sp["n_obs"]), out, input_names=["o"], output_names=["move", "fire", "target", "offset"], opset_version=17, dynamo=False, dynamic_axes={"o": {0: "b"}})
    m = onnx.load(out); m.metadata_props.add(key="spec", value=json.dumps(sp)); onnx.save(m, out); s = ort.InferenceSession(out, providers=["CPUExecutionProvider"]); r = torch.Generator().manual_seed(1)
    for k in range(32):
        o = (torch.rand(1, sp["n_obs"], generator=r) * 1.4 - .2).round(decimals=2 if k % 2 else 0)
        for a, b in zip(g(o), s.run(None, {"o": o.numpy()})): assert np.allclose(a.numpy(), b, atol=2e-3, rtol=1e-4), "graph and torch differ"


def replay(L, T, maps, hero=0, battles=6, steps=12, seed=0, wait=3, lags=(), eases={}):
    """random scenes through fastsim.c's own fs_fill / fs_obs1 / fs_aim -> what the bot's View.see() gets and must answer:
    [{map, lag (ticks a shot leaves after the move of its order; only in the last battles, one for each of lags), ease (eases[battle]: the share of a walk not led by), calls: [{me, enemies, ..., tick, ring, alive, act, obs, aim}]}]"""
    g = np.random.default_rng(seed); nb = len(T["br"]); dt = 4; L.fs_ticks(dt); c = lambda t, k: COLS[t].index(k); f = lambda a, w: np.ascontiguousarray(np.asarray(a, np.float32).reshape(-1, w)).reshape(-1); B = brawler_rows(T); out = []; npj, nun, nar, nit = (len(T[k]) for k in ("pj", "un", "ar", "it"))
    for b in range(battles):
        mi = b % len(maps); _, W, H, tiles, *_ = maps[mi]; free = np.argwhere((np.asarray(tiles).reshape(H, W) & 3) == 0); w = np.zeros(L.WORLD, np.uint8); P = w.ctypes.data; tick = int(g.integers(1, 900)); br = g.integers(0, nb, 10); br[0] = hero; knows = 1 if b % 3 else 0; lag = lags[b - battles + len(lags)] if b >= battles - len(lags) else 0
        y0, x0 = free[g.integers(len(free))]; at = np.array([(x0 + .5, y0 + .5)] * 10) * 300 + g.uniform(-2500, 2500, (10, 2)) * (np.arange(10) > 0)[:, None]; at = np.clip(at, 200, [W * 300 - 200, H * 300 - 200]); vel = g.uniform(-40, 40, (10, 2)); cub = g.integers(0, 6, 10); mhp = np.array([B[k][20] for k in br]) + 400 * cub; hp = mhp.copy(); ammo = np.full(10, 3.0)
        u = g.uniform(-2000, 2000, (3, 2)) + at[0]; seat = F.seats(10, loc=1, known=knows, latency=wait); seat[0] = F.seats(1, loc=1, known=knows, latency=wait, shotlag=lag, ease=eases.get(b, 0), **SEAT)[0]; calls = []; rev = np.full(10, -1); pu = np.zeros((24, 2))
        for t in range(steps):
            tick += dt; at = np.clip(at + vel * dt, 100, [W * 300 - 100, H * 300 - 100]); hit = g.random(10) < .2; hp = np.clip(hp - hit * 700, 200, mhp); shot = (g.random(10) < .25) & (ammo >= 1); ammo = np.minimum(3, ammo + .1) - shot; ring = max(0, tick - 240) // 100; alive = np.ones(10, bool)
            rd = g.random(3) < .5; pl = np.zeros((10, 16), np.float32); pl[:, :11] = np.c_[br, alive, at, vel, hp, mhp, ammo, np.full(10, .4 if g.random() < .5 else 1), cub]; pl[0, 12:15] = rd; pl[0, 13] *= SEAT["hyper"]      # the button may be lit, a policy without one ignores it
            pj = [(g.integers(0, 10), *(at[0] + g.uniform(-1800, 1800, 2)), *g.uniform(-200, 200, 2), g.integers(npj), 900, 5 + 3 * k, 0) for k in range(6)]; u = u + g.uniform(-50, 50, u.shape); un = [(1 + k, k % nun, *u[k], 2000, 4000) for k in range(3)] if nun else []
            ar = [(g.integers(0, 10), g.integers(nar), *(at[0] + g.uniform(-1500, 1500, 2))) for _ in range(3)]; it = [(3, g.integers(nit), *(at[0] + g.uniform(-1500, 1500, 2)))] if nit else []; bx = [(*(at[0] + g.uniform(-2500, 2500, 2)), 4250) for _ in range(3)]; cu = [tuple(at[0] + g.uniform(-2500, 2500, 2)) for _ in range(2)]
            L.fs_fill(P, mi, tick, ring, tiles, seat.reshape(-1), pl.reshape(-1), len(pj), f(pj, 9), len(un), f(un, 6) if un else np.zeros(6, np.float32), len(ar), f(ar, 4), len(it), f(it, 4) if it else np.zeros(4, np.float32), len(bx), f(bx, 3), len(cu), f(cu, 2)); o = np.zeros(L.NOBS, np.float32); L.fs_obs1(P, 0, o)
            # the same moment as the bot would get it: only what is on camera and not hidden
            x, y = at[0]; cam = min(max(x, 3000), W * 300 - 3000); view = lambda q: abs(q[0] - cam) < 3850 - .138 * (q[1] - y) and -3090 < q[1] - y < 2330; bush = lambda q: 0 <= q[0] < W * 300 and 0 <= q[1] < H * 300 and tiles[int(q[1] // 300) * W + int(q[0] // 300)] & 4
            if t: rev[shot] = tick + 20
            en = {}
            for j in range(1, 10):
                if view(at[j]) and not (bush(at[j]) and np.hypot(*(at[j] - at[0])) > 900 and tick >= rev[j]): en[str(j)] = dict(br=int(br[j]) if knows else None, x=float(at[j, 0]), y=float(at[j, 1]), vx=float(vel[j, 0]), vy=float(vel[j, 1]), hp=float(hp[j] / mhp[j]), cubes=int(cub[j]), shot=bool(shot[j] and t))
            S = [[X, Y, vx, vy, str(own)] for own, X, Y, vx, vy, *_ in pj if own != 0 and view((X, Y))]; U = []
            for k, (own, row, X, Y, h, m) in enumerate(un):
                vx, vy = ((X - pu[k, 0]) / dt if abs(X - pu[k, 0]) < 400 else 0, (Y - pu[k, 1]) / dt if abs(Y - pu[k, 1]) < 400 else 0); pu[k] = X, Y
                if view((X, Y)): U.append([X, Y, vx, vy, h / m])
            A = [[X, Y, float(T["ar"][row][c("ar", "RAD")])] for own, row, X, Y in ar if own != 0 and view((X, Y))]
            A += [[X, Y, float(T["ar"][int(T["it"][row][c("it", "AR")])][c("ar", "RAD")]) if T["it"][row][c("it", "AR")] >= 0 else 500] for _, row, X, Y in it if view((X, Y))]
            na = [int(g.integers(0, 17)), int(g.integers(0, 5)), int(g.integers(0, L.NTGT)), int(g.integers(0, 9))]; an, di = np.zeros(1, np.float32), np.zeros(1, np.float32); L.fs_aim(P, 0, np.array(na, np.int32), an, di); me = dict(x=float(x), y=float(y), vx=float(vel[0, 0]), vy=float(vel[0, 1]), hp=float(hp[0] / mhp[0]), ammo=float(ammo[0]), sup=float(pl[0, 9]), cubes=int(cub[0]), gadget=bool(rd[0]), hyper=bool(rd[1]), hyper_on=bool(rd[2]))
            calls.append(json.loads(json.dumps(dict(me=me, enemies=en, summons=U, shots=S, areas=A, boxes=[[*q[:2], q[2] / 8500] for q in bx if view(q)], cubes=[q for q in cu if view(q)], tick=tick, ring=ring, alive=10, act=na, obs=[round(float(v), 5) for v in o[:L.NPUB]], aim=[float(an[0]), float(di[0])]), default=float))); L.fs_last(P, 0, na[0], na[1])
        out.append(dict(map=mi, **({"lag": lag} if lag else {}), **({"ease": eases[b]} if b in eases else {}), calls=calls))
    return out


def toy_maps():
    """two made-up maps"""
    g = np.random.default_rng(4); at = np.zeros(1, np.float32) + 3000; return [("made up %d" % k, 60, 60, np.where(g.random(3600) < .25, g.choice([3 | 8, 3, 2, 4], 3600), 0).astype(np.uint8), at, at, at, at) for k in range(2)]


def tables_():
    """made-up kits and maps"""
    from fastsim.__main__ import tab, toy
    T = toy(); T["un"] = tab("un", dict(SPD=0, HP=3000), dict(SPD=30, HP=2000)); T["pj"] = np.concatenate([T["pj"], tab("pj", dict(SPD=120, RAD=0, LOB=1, DS=100, DE=100))]); T["gd"] = tab("gd", dict(KIND=5, B=2100, C=1, PJ=0, CD=360)); return T, toy_maps()


def fixture():
    L = F.lib(False); T, m = tables_(); F.load(L, T, m)
    return dict(spec=dict(spec(T, m, 0, 4, 3), heroes={"made up": dict(name="Made", display="MADE UP", row=0, speed=.125)}, trained=["made up"], ckpt="fixture"), battles=replay(L, T, m, battles=9, lags=(2, 1, 0), eases={8: .5}))


def tryout_files(out, T, maps, target="here", lag=0):
    """OUT.tryout.npz (kit tables, maps, sizes) + OUT.tryout.dll / .so: the bot plays its actions out with them before it takes one"""
    from fastsim.tryout import WEIGHTS
    on = F.HABITS[0]; F.habits(0); stem = out[:-5] + ".tryout"; L = F.lib(False); s = np.zeros(40, np.int32); L.fs_sizes(s); so = stem + (".dll" if "windows" in target or (target == "here" and os.name == "nt") else ".so"); F.build_tryout(so, "" if target == "here" else target)
    np.savez_compressed(stem + ".npz", sizes=s, names=np.array(F.SIZES), weights=np.array([WEIGHTS[k] for k in F.TERMS], np.float32), seat=F.seats(1, loc=1, known=1, shotlag=lag, **SEAT)[0], latency=F.SEAT.index("latency"), shot_lag=F.SEAT.index("shotlag"), cols=json.dumps(COLS), errors=np.zeros((6, 4), np.float32), **{"t_" + k: np.asarray(T[k], np.float32) for k in F.TABLES}, maps=np.array([(m[1], m[2]) for m in maps]), **{"m_%d" % i: np.asarray(m[3], np.uint8) for i, m in enumerate(maps)}); F.habits(on); return so


def bench(paths, n=1500, asks=150):
    """ms of a file's own run on one row, and of trying moves out first on 4 threads (fastsim.tryout; the game's tables needed), which costs the same for every
    size of the network. The bot has 10 ms for a decision and adds about 2 of its own for the inputs"""
    import time, onnxruntime as ort
    r = np.random.default_rng(0); q = lambda t: "%.2f / %.2f" % tuple(np.percentile(t, (50, 95))); rows = []
    for p in paths:
        m = onnx_size(p); o = (r.random((64, m[1])) * 1.4 - .2).astype(np.float32).round(1); row = []
        for th in (1, 2, 4):
            so = ort.SessionOptions(); so.intra_op_num_threads = th; s = ort.InferenceSession(p, so, providers=["CPUExecutionProvider"]); t = []
            for k in range(n + 100): a = time.perf_counter(); s.run(None, {"o": o[k % 64][None]}); t.append(1000 * (time.perf_counter() - a))
            row.append(q(t[100:]))
        rows.append((os.path.basename(p), "%.2f M" % (m[0] / 1e6), *row))
    print("| file | parameters | " + " | ".join("1 thread|2 threads|4 threads".split("|")) + " |\n|" + "---|" * 5); [print("| " + " | ".join(x) + " |") for x in rows]; print("ms, median / 95 %")
    try: L = F.lib(); T = F.kit_tables()
    except (OSError, ImportError) as e: return print("trying out skipped: no game tables (%s)" % type(e).__name__)
    from fastsim.tryout import Tryout
    s = ort.InferenceSession(paths[0], providers=["CPUExecutionProvider"]); L.fs_ticks(4); me = T["br"][0].index("Sniper"); nb, nm = len(T["br"][0]), len(F.maps()); t = Tryout(L); ms = []; see = [L.S["NME"], L.S["NME"] + L.S["KE"] * L.S["FE"] + L.S["KU"] * L.S["FU"]]
    v = F.Vec(16, lambda g, e: (int(g.integers(nm)), np.r_[me, g.integers(0, nb, 9)], np.concatenate([F.seats(1, loc=1, **F.PIPER, **F.vision(1, g)), F.bots(9, g)]))); act = np.zeros((160, 4), np.int32)
    for _ in range(4000):
        lg = [s.run(None, {"o": v.obs[k:k + 1, :L.NPUB]}) for k in range(0, 160, 10)]; act[::10, 0] = [x[0].argmax() for x in lg]; _, d, _ = v.step(act)
        for e in range(16):
            if d[e * 10] or v.over[e]: v.reset(e)
            elif v.obs[e * 10, see].max() > .5 and r.random() < .2: a = time.perf_counter(); t.pick(v.ptr(e), 0, lg[e], r); ms.append(1000 * (time.perf_counter() - a))
        if len(ms) >= asks: break
    print("trying moves out first adds %s ms (4 threads, %d moments with an enemy or a shot in sight)" % (q(ms), len(ms)))


def onnx_size(p):
    """(parameters, inputs) of an exported file"""
    import onnx
    g = onnx.load(p).graph; return sum(int(np.prod(t.dims)) for t in g.initializer), g.input[0].type.tensor_type.shape.dim[1].dim_value


def check():
    fx = fixture(); assert len(fx["battles"]) == 9 and all(len(c["obs"]) == fx["spec"]["n_obs"] for b in fx["battles"] for c in b["calls"])
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "t.onnx"); n = []
        for deep in (1, 0): net = Net(F.lib(False).S, 64, 32, deep=deep); export(net, p, fx["spec"]); n.append(onnx_size(p)); assert n[-1][1] == fx["spec"]["n_obs"]
        assert n[0][0] > n[1][0]
        net.me[0].weight.data[:, F.STYLE] = 1; o = torch.rand(4, net.S["NPUB"]); o[:, F.STYLE] = 0; x = o.clone(); careful = F.STYLES["careful"]; x[:, F.STYLE] = torch.tensor(careful).float(); assert all(torch.equal(p, q) for p, q in zip(_Graph(net, careful)(o), _Graph(net)(x))) and not torch.equal(_Graph(net)(o)[0], _Graph(net)(x)[0]); export(net, os.path.join(d, "s.onnx"), fx["spec"], careful)      # a style in the graph = the style in the observation
        F.habits(1); S = F.lib(False).S; sp = spec(*tables_(), 0, 4, 3); assert sp["habits"] == S["FH"] and sp["n_obs"] == fx["spec"]["n_obs"] + S["KE"] * S["FH"] and "habits" not in fx["spec"]; export(Net(S, 64, 32), os.path.join(d, "h.onnx"), sp); F.habits(0)      # with habits the file asks for more inputs: a bot without them refuses it
    print("export ok: the graph answers like torch; %d made-up observation rows" % sum(len(b["calls"]) for b in fx["battles"]))


def main():
    ap = argparse.ArgumentParser(); A = ap.add_argument; A("ckpt", nargs="?"); A("out", nargs="?"); A("--name", default=""); A("--style", default="normal", help="play with this style in place of the normal weights: careful, reckless, ... (fastsim.STYLES) or five numbers"); A("--wait", type=float, default=None, help="ticks from frame to action that the bot plans for until it has measured them (default: the middle of the --lat the checkpoint practiced with, 3)"); A("--shot-lag", type=int, default=-1, help="ticks a shot leaves after the move of its order in the live bot, planned for in the aim (default: what the checkpoint practiced with)"); A("--ease", type=float, default=-1, help="the share of an enemy's walk that the aim does not lead by: .5 = half the lead (default: what the checkpoint practiced with)"); A("--fixture", default=""); A("--tryout", default="", help="also write what the bot's brain/tryout.py needs beside OUT.onnx: here = for this machine, or a zig target such as x86_64-windows-gnu"); A("--bench", nargs="+", metavar="ONNX", help="time these files on the processor"); A("--check", action="store_true"); A("--ref", default="", help="also write observation rows on the game's own kits and maps"); a = ap.parse_args()
    if a.check: return check()
    if a.bench: return bench(a.bench)
    if a.fixture:
        with gzip.GzipFile(a.fixture, "wb", mtime=0) as f: f.write(json.dumps(fixture(), separators=(",", ":")).encode())
        return print("wrote", a.fixture, os.path.getsize(a.fixture), "bytes")
    assert a.ckpt and a.out and a.out.endswith(".onnx"), "usage: python -m fastsim.export CKPT OUT.onnx"
    from realgame.env_v5 import hero_table
    net, ck = load(a.ckpt); o = ck.get("args", {}); lag = o.get("shot_lag", 0) if a.shot_lag < 0 else a.shot_lag; F.use_numbers(o.get("numbers", "build")); L = F.lib(); K = F.kit_tables(); T = {k: v[1] for k, v in K.items()}; names = K["br"][0]; main_ = ck["args"]["brawler"] if "args" in ck else "Sniper"; h = hero_table(); st = np.array(list(F.style(a.style).values()), float); assert not st.any() or ck.get("styles"), "this policy never practiced styles"; ix = {n: i for i, n in enumerate(names)}
    heroes = {k: dict(name=v["name"], display=v["display"], row=ix[v["name"]], speed=v["speed"] if o.get("numbers", "build") == "build" else float(T["br"][ix[v["name"]]][COLS["br"].index("SPEED")]) / 6000) for k, v in h.items() if v["name"] in ix}
    sp = dict(spec(T, F.maps(), ix[main_], ck["ticks"], max(1, round(sum(o.get("lat") or F.LAT) / 2)) if a.wait is None else a.wait, lag, o.get("ease", 0) if a.ease < 0 else a.ease), heroes=heroes, trained=[k for k, v in heroes.items() if v["name"] == main_], ckpt=a.name or "%s/u%s" % (os.path.basename(os.path.dirname(os.path.abspath(a.ckpt))), ck.get("upd", 0))); export(net, a.out, sp, st)
    if a.tryout: print("wrote", tryout_files(a.out, T, F.maps(), a.tryout, lag))
    if a.ref:
        with gzip.GzipFile(a.ref, "wb", mtime=0) as f: f.write(json.dumps(dict(spec=sp, battles=replay(L, T, F.maps(), ix[main_], battles=25)), separators=(",", ":")).encode())
    print("wrote %s (%.1f MB): %s, plays %s, %d brawlers, %d maps" % (a.out, os.path.getsize(a.out) / 1e6, sp["ckpt"], ", ".join(sp["trained"]), len(heroes), len(sp["maps"])))


if __name__ == "__main__": main()
