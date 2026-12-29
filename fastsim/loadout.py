"""What should Piper carry, and on which maps does she lose? Battles in the fast copy with everything she can pick drawn at random.

    python -m fastsim.loadout CKPT [--battles 20000] [--brawler Sniper]
Prints the place and the share of wins for every gadget, star power, gear and map, each averaged over all the rest, with 95 % error bars
(the policy still has to be able to use what it is given: since practice deals Piper only fastsim.PIPER, compare those with care). Star powers only for a brawler whose own are built in (Piper)."""
import argparse, collections
import numpy as np, torch

GEARS = ("speed in bushes", "healing", "damage", "shield", "reload", "gadget", "super")      # bits of the seat's gears, fastsim.c GR_*
STARS = ("none", "Ambush", "Snappy Sniping")


def tables(X, rank):
    """X: {what: value per battle} -> {what: [(value, battles, place, its error, wins, their error)] best first}"""
    out = {}
    for k, v in X.items():
        r = [(u, len(z), z.mean(), 1.96 * z.std() / len(z) ** .5, (z < 1.5).mean(), 1.96 * ((z < 1.5).mean() * (1 - (z < 1.5).mean()) / len(z)) ** .5) for u in sorted(set(v.tolist())) for z in [rank[v == u]] if len(z) > 1]; out[k] = sorted(r, key=lambda q: q[2])
    return out


def play(net, dev, me, n, seed=0, chunk=2048):
    import fastsim as F
    from fastsim.net import act
    nm, nb = len(F.maps()), len(F.rows()[0]); X = collections.defaultdict(list); R = []; net.floor = 0.0
    for c in range(0, n, chunk):
        m = min(chunk, n - c)
        def s(rng, e):
            g = np.random.default_rng([seed, c + e]); br = g.integers(0, nb, 10); br[0] = me; b = F.bots(10, g); ga, st, pr = int(g.integers(0, 3)), int(g.integers(0, 3)), int(F.PAIRS[g.integers(0, len(F.PAIRS))]); b[0] = F.seats(1, loc=1, stars=st, gadget=ga, gears=pr, hyper=F.PIPER["hyper"], **F.vision(1, g))[0]; mp = (c + e) % nm
            for k, v in (("gadget", ga), ("star power", st), ("gears", pr), ("map", mp)): X[k].append(v)
            return mp, br, b
        v = F.Vec(m, s, seed=seed); live = np.ones(m, bool); a = np.zeros((m * 10, 4), np.int32); rk = np.zeros(m)
        while live.any():
            (x, _, _), _ = act(net, torch.as_tensor(v.obs[::10], device=dev)); a[::10] = x.cpu().numpy(); t, d, _ = v.step(a); e = live & d[::10].astype(bool); rk[e] = 10 - t[::10][e, 6] * 9; live &= ~e; v.over[:] = 0
        R += rk.tolist(); print(len(R), "battles", flush=True)
    return {k: np.array(v) for k, v in X.items()}, np.array(R)


def main():
    ap = argparse.ArgumentParser(); A = ap.add_argument; A("ckpt", nargs="?"); A("--battles", type=int, default=20000); A("--brawler", default="Sniper"); A("--check", action="store_true"); a = ap.parse_args()
    if a.check or not a.ckpt: return check()
    import fastsim as F
    from fastsim.net import load
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu"); net, ck = load(a.ckpt); F.lib().fs_ticks(ck["ticks"]); torch.manual_seed(0); X, r = play(net.to(dev), dev, F.rows()[0].index(a.brawler), a.battles)
    for i, g in enumerate(GEARS[:6]): X["with the gear: " + g] = X["gears"] >> i & 1
    name = {"gears": lambda u: " + ".join(g for i, g in enumerate(GEARS) if u >> i & 1), "star power": lambda u: STARS[u] if a.brawler == "Sniper" else str(u), "map": lambda u: F.maps()[u][0]}
    for k, rows in tables(X, r).items():
        print("\n%s" % k); [print("  %-34s %5d battles  place %.2f ± %.2f  wins %4.1f %% ± %.1f" % (name.get(k, lambda u: {0: "no", 1: "yes"}.get(u, u) if k.startswith("with") else str(u))(u), n, p, pe, 100 * w, 100 * we)) for u, n, p, pe, w, we in rows]


def check():
    g = np.random.default_rng(0); x = g.integers(0, 2, 4000); r = np.clip(np.round(g.normal(4 - x, 2)), 1, 10); t = tables({"a": x, "b": g.integers(0, 2, 4000)}, r); assert t["a"][0][0] == 1 and abs(t["a"][1][2] - t["a"][0][2] - .9) < .25 and abs(t["b"][0][2] - t["b"][1][2]) < .25
    print("loadout ok")


if __name__ == "__main__": main()
