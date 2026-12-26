"""A fastsim policy in the real game: the ladder's field battles (python -m ladder: battle k = map k mod 25, nine random
brawlers played by the game's own AI, the player under test on Piper), scored as ladder.py scores them.

    python -m fastsim.host --ckpt $SIM_WORK/fast/f1/last.pt --episodes 300 --n 4 [--also noloc:100,delay1:100]
The host's state fills a fastsim World, so the same C code computes the observation and the aim. Only what the camera and
the bush rule allow is used. Clean reading (no vision noise). --also plays the first battles again on the same hosts with one
thing changed: delayD holds every action back D decisions, noloc blanks the inputs that need Piper's place on the map
(position, distances to the gas edge)."""
import argparse, collections, json, multiprocessing as mp, os, time
import numpy as np

LOC_COLS = list(range(14, 22))   # self columns: gas margin, in gas, map x / y, 4 edge distances


def split(a):
    """snap2 dump -> characters, projectiles, items"""
    k = 8 + a[3] * 8; c = a[k:k + a[4] * 23].reshape(-1, 23); k += a[4] * 23; j = a[k:k + a[5] * 18].reshape(-1, 18); k += a[5] * 18
    return c, j, a[k:k + a[6] * 12].reshape(-1, 12)


def play(a, ks, conn, w):
    try:
        import torch, env_v5 as E, fastsim as F, ladder as LA
        from fastsim.net import Net, act
        from nbpc.maenv import MAEnv
        torch.set_num_threads(1); torch.manual_seed(100 + w); L = F.lib(); names = F.rows()[0]; ix = {n: i for i, n in enumerate(names)}; locs = E.locations(); mi = {m[0]: i for i, m in enumerate(F.maps())}
        thrown = F.rows()[1][:, 12] > .5; ck = torch.load(a.ckpt, map_location="cpu"); net = Net(L.sizes, ck["d"]); net.load_state_dict(ck["net"]); L.fs_ticks(ck["ticks"]); roster = E.heroes(); queue = list(ks)
        def cfg(v, k): c = LA.battle_cfg(a.suite, k, "Sniper", locs, roster); c["tag"]["v"] = v; return c
        env = MAEnv(1, lambda r, i: cfg(*queue.pop(0)) if queue else None, ticks=ck["ticks"], fair=True, max_ticks=4000, seed=w, tag="fh%d_%d" % (os.getpid(), w), want_state=True)
        W = np.zeros(L.WORLD, np.uint8); cur = None; prev = {}; o = np.zeros(L.NOBS, np.float32); hold = collections.deque(); n_ep = 0; an, di = np.zeros(1, np.float32), np.zeros(1, np.float32)
        try:
            while True:
                _, ids, _ = env.poll(min_ready=1, max_wait=.003)
                for r in env.episodes[n_ep:]: conn.send(r)
                n_ep = len(env.episodes); s = env.I[0]
                if s.state == "idle": break
                if not len(ids): continue
                r = s.inst.resp; st = s.inst.state_i32[:r.state_ints].copy(); c, j, it = split(st); ch = s.cfg["tag"]["chr"]
                if s.battle != cur: cur = s.battle; W[:] = 0; prev = {}; hold.clear()
                P = np.zeros((10, 12), np.float32)
                for i in range(10):
                    p = r.pl[i]; q = prev.get(i, (p.x, p.y)); P[i] = (ix[ch[i]], p.alive and p.hp > 0 and not p.eliminated, p.x, p.y, (p.x - q[0]) / ck["ticks"], (p.y - q[1]) / ck["ticks"], p.hp, p.max_hp, p.ammo / 1000, p.super_max > 0 and p.super_charge >= p.super_max, p.cubes_total, 0); prev[i] = (p.x, p.y)
                pj = np.array([(q[2], q[3], q[4], q[3] - q[6], q[4] - q[7], thrown[int(P[q[2], 0])]) for q in j if 0 <= q[2] < 10 and 0 < abs(int(q[3]) - int(q[6])) + abs(int(q[4]) - int(q[7])) < 2000], np.float32).reshape(-1, 6)
                bx = c[(c[:, 1] == 16000120) & (c[:, 6] > 0)][:, [3, 4, 6]].astype(np.float32); cu = it[it[:, 1] == 18000009][:, 3:5].astype(np.float32); t = r.tick - s.start_tick
                L.fs_fill(W.ctypes.data, mi[s.cfg["tag"]["loc"]], t + 1, max(0, (r.tick - 440) // 100), P, len(pj), np.ascontiguousarray(pj), len(bx), np.ascontiguousarray(bx), len(cu), np.ascontiguousarray(cu)); L.fs_obs1(W.ctypes.data, 0, o)
                v = s.cfg["tag"]["v"]
                if v == "noloc": o[LOC_COLS] = 0
                x = act(net, torch.as_tensor(o[None]), a.greedy)[0].numpy()[0].astype(np.int32); L.fs_aim(W.ctypes.data, 0, x, an, di); d = float(min(di[0], 2600))
                hold.append((int(x[0]), int(x[1]), int(round(np.degrees(an[0]))) % 360, int(np.clip(d / 2600 * 8 - .5, 0, 7)))); A = hold.popleft() if len(hold) > (int(v[5:]) if v.startswith("delay") else 0) else (0, 0, 0, 0)
                env.send(ids, np.array([A], np.int64))
        finally: env.close()
        conn.send(None)
    except Exception:
        import traceback; conn.send({"error": traceback.format_exc()})


def main():
    ap = argparse.ArgumentParser(); A = ap.add_argument
    A("--ckpt", required=True); A("--episodes", type=int, default=100); A("--n", type=int, default=4); A("--suite", default="field"); A("--also", default=""); A("--greedy", type=int, default=0); A("--name", default=""); a = ap.parse_args()
    import env_v5 as E, ladder as LA
    out = os.path.join(E.WORK, "ladder", "%s_Sniper" % a.suite); os.makedirs(out, exist_ok=True); nm = a.name or "fast_" + os.path.basename(os.path.dirname(os.path.abspath(a.ckpt)))
    var = {"": a.episodes, **{x.split(":")[0]: int(x.split(":")[1]) for x in a.also.split(",") if x}}; name = lambda v: nm + ("_" + v if v else ""); path = {v: os.path.join(out, name(v) + ".jsonl") for v in var}
    todo = [(v, k) for v, n in var.items() for k in range(n) if k not in LA.read(path[v])]; ctx = mp.get_context("spawn"); left = []; ps = []
    for w in range(min(a.n, len(todo))): c, d = ctx.Pipe(); p = ctx.Process(target=play, args=(a, todo[w::a.n], d, w), daemon=True); p.start(); d.close(); left.append(c); ps.append(p)
    t0 = time.time(); k = 0
    while left:
        for c in mp.connection.wait(left):
            r = c.recv()
            if r is None: left.remove(c); continue
            if "error" in r: [p.terminate() for p in ps]; raise RuntimeError(r["error"])
            if r["player"]: continue
            with open(path[r["tag"]["v"]], "a") as f: f.write(json.dumps(r) + "\n")
            k += 1
            if k % 50 == 0: print(nm, k, "%.0f s" % (time.time() - t0), flush=True)
    LA.report(out, [n for n in ("native", "rules") if os.path.exists(os.path.join(out, n + ".jsonl"))] + [name(v) for v in var])


if __name__ == "__main__": main()
