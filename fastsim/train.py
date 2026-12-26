"""PPO in fastsim: Piper (and the rest of the roster) against scripted opponents, herself and older versions of herself.

    python -m fastsim.train --run f1 --minutes 30 [--envs 512] [--resume CKPT]     # CPU or GPU
Outputs $SIM_WORK/fast/RUN/: log.jsonl, last.pt, league snapshots."""
import argparse, collections, json, os, time
import numpy as np, torch
import fastsim as F
from fastsim.net import Net, act, logp_ent

W = dict(dealt=.12, taken=-.12, healed=.12, box=.01, cubes=.15, kills=.6, place=3., win=3.)   # symmetric trade: an even one is worth 0


def setup_fn(a, main):
    nm, nb = len(F.maps()), len(F.rows()[0])
    def f(rng, e):
        """a share of battles against scripted opponents (1-3 learners), the rest ten policies"""
        br = rng.integers(0, nb, 10); bot = np.zeros((10, 4), np.float32); k = int(rng.integers(1, 4)) if e < a.envs * a.p_bots else 10
        if k < 10: bot[k:] = F.bots(10 - k, rng)
        m = rng.random(k) < a.main_share; m[0] = True; br[:k][m] = main
        return int(rng.integers(nm)), br, bot
    return f


def evaluate(net, dev, main, n=512, seed=9, greedy=False):
    """main vs 9 scripted opponents, fixed battles -> mean rank, win share, kills"""
    nm, nb = len(F.maps()), len(F.rows()[0]); R = []
    def s(rng, e):
        g = np.random.default_rng([seed, e]); br = g.integers(0, nb, 10); br[0] = main; b = F.bots(10, g); b[0] = 0; return e % nm, br, b
    v = F.Vec(n, s, seed=seed); live = np.ones(n, bool); T = np.zeros((n, 8)); a = np.zeros((n * 10, 4), np.int32)
    while live.any():
        o = torch.as_tensor(v.obs[::10], device=dev); a[::10] = act(net, o, greedy)[0].cpu().numpy(); t, d, _ = v.step(a); T += t[::10] * live[:, None]; live &= ~d[::10].astype(bool); v.over[:] = 0
    r = 10 - T[:, 6] * 9; gas = np.mean([v.info(e)[0, 7] >> 1 for e in range(n)]); return dict(gas=round(float(gas), 3), rank=round(float(r.mean()), 2), win=round(float((r < 1.5).mean()), 3), kills=round(float(T[:, 5].mean()), 2), dealt=round(float(T[:, 0].mean()), 1))


def main():
    ap = argparse.ArgumentParser(); A = ap.add_argument
    A("--run", required=True); A("--minutes", type=float, default=30); A("--envs", type=int, default=512); A("--steps", type=int, default=32); A("--epochs", type=int, default=2); A("--mb", type=int, default=8192)
    A("--lr", type=float, default=5e-4); A("--gamma", type=float, default=.997); A("--lam", type=float, default=.97); A("--clip", type=float, default=.2); A("--ent", type=float, default=.01); A("--ent-end", type=float, default=.002)
    A("--brawler", default="Sniper"); A("--main-share", type=float, default=.5); A("--p-bots", type=float, default=.5); A("--p-old", type=float, default=.3, help="share of the seats in ten-policy battles played by an older snapshot")
    A("--snap-min", type=float, default=3, help="minutes between snapshots"); A("--resume", default=""); A("--d", type=int, default=256); A("--seed", type=int, default=0); A("--ticks", type=int, default=4, help="game ticks per decision: 4 learns to move faster, 2 = the live bot's rate"); a = ap.parse_args()
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu"); torch.manual_seed(a.seed); L = F.lib(); L.fs_ticks(a.ticks); mainb = F.rows()[0].index(a.brawler)
    out = os.path.join(os.environ.get("SIM_WORK", "work"), "fast", a.run); os.makedirs(out, exist_ok=True); json.dump(vars(a), open(os.path.join(out, "config.json"), "w"))
    net = Net(L.sizes, a.d).to(dev); opt = torch.optim.Adam(net.parameters(), a.lr, eps=1e-5); old = Net(L.sizes, a.d).to(dev); snaps = []
    if a.resume: ck = torch.load(a.resume, map_location=dev); net.load_state_dict(ck["net"]); snaps.append(a.resume); opt.load_state_dict(ck["opt"]) if "opt" in ck else None
    old.load_state_dict(net.state_dict()); v = F.Vec(a.envs, setup_fn(a, mainb), seed=a.seed + 1); S = a.envs * 10; T = a.steps; rng = np.random.default_rng(a.seed + 2)
    w = np.array([W[k] for k in F.TERMS], np.float32); bot = np.stack([c[2][:, 0] for c in v.cfg]).reshape(-1) > .5
    draw_old = lambda e: (rng.random(10) < a.p_old) & (e >= a.envs * a.p_bots) & (np.arange(10) > 0)
    isold = np.stack([draw_old(e) for e in range(a.envs)]).reshape(-1); up = ~bot      # up: a policy seat still alive
    N = L.NOBS; O = np.zeros((T, S, N), np.float32); AC = np.zeros((T, S, 4), np.int64); LP, V, RW, D = (np.zeros((T, S), np.float32) for _ in range(4)); OK = np.zeros((T, S), bool)
    t0 = time.time(); tsnap = t0; dec = 0; u = 0; hist = collections.deque(maxlen=2000); full = np.zeros((S, 4), np.int32); tl = t0; log = open(os.path.join(out, "log.jsonl"), "a")
    while True:
        fr = min(1, (time.time() - t0) / 60 / a.minutes)
        if fr >= 1: break
        for t in range(T):
            m = up & ~isold; ix = np.flatnonzero(m); io = np.flatnonzero(up & isold); O[t] = v.obs; full[:] = 0
            x, lp, val = act(net, torch.as_tensor(v.obs[ix], device=dev)); full[ix] = x.cpu().numpy(); LP[t, ix] = lp.cpu().numpy(); V[t, ix] = val.cpu().numpy(); AC[t] = full; OK[t] = m
            if len(io): full[io] = act(old, torch.as_tensor(v.obs[io], device=dev))[0].cpu().numpy()
            term, done, over = v.step(full); RW[t] = term @ w; D[t] = done; dn = done.astype(bool); up &= ~dn
            for s_ in np.flatnonzero(dn[::10] & (np.arange(a.envs) < a.envs * a.p_bots)): hist.append((10 - term[s_ * 10, 6] * 9, term[s_ * 10, 7]))
            U = (up & ~isold).reshape(-1, 10).any(1)
            for e in np.flatnonzero(~U | (v.over > 0)):
                v.reset(e); v.over[e] = 0; sl = slice(e * 10, e * 10 + 10); bot[sl] = v.cfg[e][2][:, 0] > .5; isold[sl] = draw_old(e) & ~bot[sl]; up[sl] = ~bot[sl]
        with torch.no_grad(): last = net(torch.as_tensor(v.obs, device=dev))[1].cpu().numpy() if True else 0
        adv = np.zeros((T, S), np.float32); g = np.zeros(S, np.float32); nv = last * (up & ~isold)
        for t in range(T - 1, -1, -1):
            nd = 1 - D[t]; dl = RW[t] + a.gamma * nv * nd - V[t]; g = dl + a.gamma * a.lam * nd * g; g = g * OK[t]; adv[t] = g; nv = V[t]
        ix = np.flatnonzero(OK.reshape(-1)); dec += len(ix); f = lambda z: torch.as_tensor(z.reshape((T * S,) + z.shape[2:])[ix], device=dev)
        bo, ba, bl, bv, bg = f(O), f(AC), f(LP), f(V), f(adv); br = bg + bv; bg = (bg - bg.mean()) / (bg.std() + 1e-6); ent = a.ent + (a.ent_end - a.ent) * fr
        for q in opt.param_groups: q["lr"] = a.lr * (1 - .8 * fr)
        st = []
        for _ in range(a.epochs):
            for j in torch.randperm(len(ix), device=dev).split(a.mb):
                lg, vv = net(bo[j]); lp, en = logp_ent(lg, ba[j]); r = (lp - bl[j]).exp(); pl = -torch.min(r * bg[j], r.clamp(1 - a.clip, 1 + a.clip) * bg[j]).mean(); vl = .5 * (vv - br[j]).pow(2).mean()
                loss = pl + .5 * vl - ent * en.mean(); opt.zero_grad(set_to_none=True); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), .5); opt.step(); st.append((vl.item(), en.mean().item(), ((r - 1) - r.log()).mean().item()))
        u += 1; now = time.time()
        if now - tsnap > a.snap_min * 60: tsnap = now; p = os.path.join(out, "s%05d.pt" % u); torch.save({"net": net.state_dict(), "ticks": a.ticks, "d": a.d}, p); snaps.append(p)
        if snaps and u % 10 == 0: old.load_state_dict(torch.load(snaps[int(rng.integers(max(0, len(snaps) - 12), len(snaps)))], map_location=dev)["net"])
        if now - tl > 60 or u == 1:
            tl = now; h = np.array(hist) if hist else np.zeros((1, 2)); s = np.mean(st, 0); row = dict(min=round((now - t0) / 60, 1), upd=u, dec=dec, dps=int(dec / (now - t0)), train_rank=round(float(h[:, 0].mean()), 2), train_win=round(float((h[:, 0] < 1.5).mean()), 3), vl=round(float(s[0]), 3), ent=round(float(s[1]), 2), kl=round(float(s[2]), 4), **{"ev_" + k: z for k, z in evaluate(net, dev, mainb, 256).items()})
            print(json.dumps(row), flush=True); log.write(json.dumps(row) + "\n"); log.flush(); torch.save({"net": net.state_dict(), "ticks": a.ticks, "d": a.d, "dec": dec}, os.path.join(out, "last.pt"))
    torch.save({"net": net.state_dict(), "opt": opt.state_dict(), "ticks": a.ticks, "d": a.d, "dec": dec}, os.path.join(out, "last.pt")); print("done", dec, json.dumps(evaluate(net, dev, mainb, 1024)))


if __name__ == "__main__": main()
