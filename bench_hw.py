"""Hardware benchmark for this PC: what the trainer's GPU math settings and instance count do here, and the
train_fast flags that come out of it (README "Hardware"; SETUP.md "An NVIDIA RTX PC").

    python -m bench_hw                         # system, GPU parts, then a host sweep (boots instances: minutes)
    python -m bench_hw --hosts 0               # GPU parts only
    python -m bench_hw --hosts 8,12,14,16 --seconds 90 --json work/bench_hw.json
    python -m bench_hw --check                 # self-check: CPU, tiny sizes, no host

1. System: CPU threads, RAM (WSL2 gets half the PC's RAM unless .wslconfig says otherwise), GPU, torch / CUDA build and
   whether the torch build has kernels for this GPU (an RTX 50 card, sm_120, needs a CUDA 12.8+ build).
2. Actor (main process, once per poll): fast_act.StackedActor on B decisions of G nets (learner + league slots): ms per
   call and decisions per second it can serve.
3. Update (one PPO minibatch, --chunks x --seq rows, forward + backward of Policy.seq): ms per minibatch with fp32,
   --tf32 1, --amp 1 (bf16 autocast) and both, each with and without --cudnn-bench 1; the loss and the gradient
   norm next to fp32's (relative difference). bf16 / TF32 change the math (not bit-equal): use them only where the
   difference is small and the time saved matters (the update is a small share of a run's wall time when the hosts
   are the limit: compare with progress.jsonl's update_s / collect times).
4. Hosts: for each N in --hosts, N instances in --workers-style processes (N / 2, as train_fast) play 10-player Showdown
   battles with random actions; after --warm s, --seconds s of: instance steps per second, agent decisions per second,
   memory per instance (RSS of the host processes) and the lowest MemAvailable. The fastest N whose memory fits with
   --headroom-gb to spare is the suggested --n. Each N boots its instances (60-90 s).
Last: a train_fast command line with the suggested --n / --workers / --update-threads and the GPU flags that were
faster here. The numbers are this PC's; the policy and the trainer's own loop add their cost on top (train_fast's
progress.jsonl wall_dps is the end-to-end figure)."""
import argparse, json, os, platform, sys, threading, time
import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))


def parse(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--hosts", default="", help="instance counts to sweep, e.g. 8,12,16 ('' = from the CPU count; 0 = no host sweep)")
    ap.add_argument("--seconds", type=float, default=60.0, help="measured seconds per instance count")
    ap.add_argument("--warm", type=float, default=20.0, help="seconds after the boot before measuring")
    ap.add_argument("--headroom-gb", type=float, default=4.0, help="RAM to keep free (trainer, buffer, evals)")
    ap.add_argument("--chunks", type=int, default=512); ap.add_argument("--seq", type=int, default=8)
    ap.add_argument("--iters", type=int, default=30, help="timed calls per GPU measurement")
    ap.add_argument("--loc", default="Survival604")
    ap.add_argument("--json", default="")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    if a.check:
        a.hosts, a.chunks, a.seq, a.iters = "0", 6, 4, 2
    return a


def default_hosts(threads):
    """sweep points from the CPU thread count: every instance is one busy process (qemu + the host)"""
    pts = sorted({max(2, threads // 4), max(2, threads // 2), max(2, 3 * threads // 4), max(2, threads - 2), threads})
    return pts


# ------------------------------------------------------------------------------------------------ 1 system
def meminfo():
    out = {}
    try:
        for l in open("/proc/meminfo"):
            k, v = l.split(":"); out[k] = int(v.split()[0]) // 1024   # MB
    except Exception:
        pass
    return out


def system():
    m = meminfo(); wsl = "microsoft" in platform.release().lower()
    info = {"python": platform.python_version(), "threads": os.cpu_count(), "ram_mb": m.get("MemTotal"), "avail_mb": m.get("MemAvailable"),
            "wsl": wsl, "torch": torch.__version__, "cuda_build": torch.version.cuda, "gpu": None}
    if torch.cuda.is_available():
        cap = torch.cuda.get_device_capability(0); arch = "sm_%d%d" % cap; archs = torch.cuda.get_arch_list()
        p = torch.cuda.get_device_properties(0)
        info.update(gpu=torch.cuda.get_device_name(0), capability=arch, vram_mb=p.total_memory // (1 << 20), arch_list=archs,
                    kernels_for_gpu=arch in archs or any(x.startswith("compute_") and int(x[8:]) <= cap[0] * 10 + cap[1] for x in archs),
                    bf16=torch.cuda.is_bf16_supported())
    print("== system")
    print("  python %s, %s CPU threads, RAM %s MB (%s available)%s" % (info["python"], info["threads"], info["ram_mb"], info["avail_mb"],
          ", WSL2" if wsl else ""))
    if wsl and info["ram_mb"] and info["ram_mb"] < 20000:
        print("  WSL2 sees %d MB: by default it gets half the PC's RAM. More for the hosts: .wslconfig memory=26GB (SETUP.md)" % info["ram_mb"])
    print("  torch %s (CUDA build %s)" % (info["torch"], info["cuda_build"]))
    if info["gpu"]:
        print("  GPU %s, %s, %d MB, bf16 %s" % (info["gpu"], info["capability"], info["vram_mb"], info["bf16"]))
        if not info["kernels_for_gpu"]:
            print("  WARNING: this torch build has no kernels for %s (it has %s): install a build for this GPU (SETUP.md)"
                  % (info["capability"], ", ".join(info["arch_list"])))
    else:
        print("  no CUDA GPU: the GPU parts run on the CPU (plumbing only)")
    return info


# ------------------------------------------------------------------------------------------------ 2 actor
def sync(dev):
    if dev.type == "cuda": torch.cuda.synchronize()


def timeit(fn, iters, dev, warm=3):
    for _ in range(warm): fn()
    sync(dev); t = time.perf_counter()
    for _ in range(iters): fn()
    sync(dev)
    return (time.perf_counter() - t) / iters * 1e3


def actor_bench(dev, iters, sizes):
    import fast_act as FA
    from model import Policy
    rng = np.random.default_rng(0); torch.manual_seed(0)
    nets = [Policy().to(dev).eval() for _ in range(3)]; actor = FA.StackedActor(dev); out = []
    print("== actor (StackedActor, main process)")
    for B, G in sizes:
        s, ent, grid, h, pv = FA._rand_batch(B, rng); gi = rng.choice(G, B)
        ms = timeit(lambda: actor(nets, gi, s, ent, grid, h, pv), iters, dev)
        out.append({"B": B, "G": G, "ms": round(ms, 3), "decisions_per_s": round(B / ms * 1e3)})
        print("  B %4d G %d: %7.2f ms per call  (%d decisions/s)" % (B, G, ms, B / ms * 1e3))
    return out


# ------------------------------------------------------------------------------------------------ 3 update
MATH = (("fp32", 0, 0), ("tf32", 1, 0), ("bf16", 0, 1), ("tf32+bf16", 1, 1))


def update_bench(dev, chunks, seq, iters):
    """one minibatch forward + backward (a PPO-like loss on Policy.seq) per math setting -> rows"""
    import fast_act as FA
    from model import Policy, HID, dist_logp_ent
    import trainer_common as TC
    from types import SimpleNamespace as NS
    rng = np.random.default_rng(1); torch.manual_seed(1); N = chunks
    s, ent, grid, h, pv = FA._rand_batch(N * seq, rng)
    T = lambda x, dt=torch.float32: torch.as_tensor(x, device=dev).to(dt).view(N, seq, *x.shape[1:])
    S, ENT, GR, PV = T(s), T(ent), T(grid, torch.uint8), T(pv); H0 = torch.as_tensor(h[:N], device=dev)
    act = torch.stack([torch.as_tensor(rng.integers(0, k, N * seq), device=dev) for k in (17, 2, 360, 8)], 1)
    ret = torch.as_tensor(rng.normal(size=N * seq).astype(np.float32), device=dev)
    net = Policy().to(dev)
    with torch.no_grad():
        for p in net.parameters(): p.add_(torch.randn_like(p) * 0.01)   # every branch live (fresh Policy zero-inits some)
    w0 = {k: v.clone() for k, v in net.state_dict().items()}
    old = (torch.backends.cuda.matmul.allow_tf32, torch.backends.cudnn.allow_tf32, torch.backends.cudnn.benchmark)

    def step(a):
        with TC.autocast(a, dev):
            lg, v = net.seq(S, ENT, GR, H0, PV)
            lg = [x.float() for x in lg]; v = v.float()
            lp, en, _ = dist_logp_ent(lg, act)
            loss = -lp.mean() - 0.001 * en.mean() + 0.5 * ((v - ret) ** 2).mean()
        net.zero_grad(set_to_none=True); loss.backward()
        gn = torch.sqrt(sum((p.grad.float() ** 2).sum() for p in net.parameters() if p.grad is not None))
        return float(loss.detach()), float(gn)

    rows = []; base = None
    print("== update (one minibatch: %d chunks x %d steps = %d rows, forward + backward)" % (N, seq, N * seq))
    for name, tf32, amp in MATH:
        for bench in (0, 1):
            if dev.type != "cuda" and (tf32 or amp or bench):
                continue
            if amp and not torch.cuda.is_bf16_supported():
                continue
            net.load_state_dict(w0)
            a = NS(tf32=tf32, amp=amp, cudnn_bench=bench)
            torch.backends.cuda.matmul.allow_tf32 = bool(tf32); torch.backends.cudnn.allow_tf32 = True if tf32 else old[1]
            torch.backends.cudnn.benchmark = bool(bench)
            loss, gn = step(a)
            ms = timeit(lambda: step(a), iters, dev)
            r = {"math": name, "cudnn_bench": bench, "ms": round(ms, 2), "loss": loss, "grad_norm": gn}
            if base is None:
                base = r
            r["loss_rel"] = abs(loss - base["loss"]) / max(1e-12, abs(base["loss"]))
            r["grad_rel"] = abs(gn - base["grad_norm"]) / max(1e-12, abs(base["grad_norm"]))
            rows.append(r)
            print("  %-10s cudnn.benchmark %d: %8.2f ms  loss rel diff %.1e  grad norm rel diff %.1e"
                  % (name, bench, ms, r["loss_rel"], r["grad_rel"]))
    torch.backends.cuda.matmul.allow_tf32, torch.backends.cudnn.allow_tf32, torch.backends.cudnn.benchmark = old
    return rows


# ------------------------------------------------------------------------------------------------ 4 hosts
def _rss_tree_mb(pid):
    """RSS (MB) of pid's descendants (the host / qemu processes the instances spawned)"""
    kids, tot = {}, 0
    for d in os.listdir("/proc"):
        if not d.isdigit(): continue
        try:
            st = open("/proc/%s/stat" % d).read(); pp = int(st.rsplit(")", 1)[1].split()[1]); kids.setdefault(pp, []).append(int(d))
        except Exception:
            pass
    todo = list(kids.get(pid, []))
    while todo:
        p = todo.pop(); todo += kids.get(p, [])
        try:
            for l in open("/proc/%d/status" % p):
                if l.startswith("VmRSS:"): tot += int(l.split()[1]) // 1024
        except Exception:
            pass
    return tot


def _host_worker(w, n, a, q, stop):
    """n instances, poll -> observation build -> random actions -> send, counts to q until stop is set"""
    import env_v5 as E, fast_obs as FO
    from nbpc import diversity as D
    rng = np.random.default_rng(100 + w)

    def battle_fn(r, i):
        tag = {"loc": a.loc, "chr": ["Sniper"] * 10, "team_size": 1, "groups": [0] * 10}
        return {"div": D.make_div(location=a.loc, chr=tag["chr"]), "tag": {**tag, "kind": "bench"}, "end": "agents",
                "ctl": list(range(10)), "seed": int(rng.integers(10_000_000, 2 ** 31 - 1))}
    env = E.Env(n, battle_fn, ticks=2, fair=True, max_ticks=4000, verbose=False, seed=w, tag="bench%d_%d" % (os.getpid(), w))
    ob = FO.FastObsV5(seed=w); steps = dec = 0; t_last = time.time()
    try:
        while not stop.is_set():
            obs, ids, tr = env.poll(min_ready=1, max_wait=0.004)
            if len(ids):
                ob.build(obs["vec"], obs["grid"], env.last_meta, ids, who=env.last_who)
                acts = np.stack([rng.integers(0, 17, len(ids)), np.zeros(len(ids), int), rng.integers(0, 360, len(ids)),
                                 np.zeros(len(ids), int)], 1)
                steps += len(np.unique(np.asarray(ids) >> 4)); dec += len(ids)
                env.send(ids, acts)
            else:
                env.send([], [])
            if time.time() - t_last > 1.0:
                q.put((w, steps, dec)); steps = dec = 0; t_last = time.time()
    finally:
        q.put((w, steps, dec)); env.close()


def host_point(n, a):
    import multiprocessing as mp
    ctx = mp.get_context("fork"); q = ctx.Queue(); stop = ctx.Event()
    W = max(1, (n + 1) // 2); cut = np.linspace(0, n, W + 1).astype(int)
    procs = [ctx.Process(target=_host_worker, args=(w, int(cut[w + 1] - cut[w]), a, q, stop), daemon=True) for w in range(W) if cut[w + 1] > cut[w]]
    t0 = time.time(); [p.start() for p in procs]
    first = None; got = 0
    while first is None and time.time() - t0 < 600:   # boot: until every worker reports a step
        try:
            w, st_, dc = q.get(timeout=5); got |= 1 << w
            if bin(got).count("1") == len(procs): first = time.time()
        except Exception:
            if not any(p.is_alive() for p in procs): break
    boot = (first or time.time()) - t0
    if first is None:
        stop.set(); [p.join(5) for p in procs]
        return {"n": n, "error": "instances did not start in 10 min"}
    time.sleep(a.warm)
    while not q.empty(): q.get()
    steps = dec = 0; t1 = time.time(); low = meminfo().get("MemAvailable", 0); rss = 0
    while time.time() - t1 < a.seconds:
        try:
            _, st_, dc = q.get(timeout=2); steps += st_; dec += dc
        except Exception:
            pass
        low = min(low, meminfo().get("MemAvailable", low)); rss = max(rss, _rss_tree_mb(os.getpid()))
    el = time.time() - t1; stop.set(); [p.join(30) for p in procs]
    return {"n": n, "workers": len(procs), "boot_s": round(boot, 1), "inst_steps_per_s": round(steps / el, 1),
            "decisions_per_s": round(dec / el, 1), "rss_mb": rss, "rss_per_inst_mb": round(rss / n), "min_avail_mb": low}


def host_sweep(a, pts):
    import env_v5  # noqa: F401  (fails early without `source env.sh`)
    rows = []
    print("== hosts (random actions, 10-player Showdown, workers = N / 2)")
    for n in pts:
        r = host_point(n, a); rows.append(r)
        if "error" in r:
            print("  N %2d: %s" % (n, r["error"])); continue
        print("  N %2d: %6.1f instance steps/s  %7.1f decisions/s  %5d MB per instance  lowest MemAvailable %d MB  (boot %.0f s)"
              % (n, r["inst_steps_per_s"], r["decisions_per_s"], r["rss_per_inst_mb"], r["min_avail_mb"], r["boot_s"]))
    return rows


# ------------------------------------------------------------------------------------------------ advice
def advise(info, upd, hosts, a):
    flags = []
    ok = [r for r in hosts if "error" not in r]
    total = info.get("ram_mb") or 0
    if ok:
        per = max(r["rss_per_inst_mb"] for r in ok) or 1
        fit = int(max(0, total - a.headroom_gb * 1024) // per)
        cand = [r for r in ok if r["n"] <= fit] or ok[:1]
        best = max(cand, key=lambda r: r["inst_steps_per_s"])
        flags += ["--n %d" % best["n"], "--workers %d" % best["workers"]]
        print("== suggestion\n  --n %d: the most instance steps/s that fits %d MB RAM with %.0f GB to spare (~%d MB per instance, room for %d)"
              % (best["n"], total, a.headroom_gb, per, fit))
    else:
        print("== suggestion")
    thr = info.get("threads") or 4
    flags.append("--update-threads %d" % max(1, thr // 2))
    print("  --update-threads %d: the update runs while the hosts wait (one per physical core)" % max(1, thr // 2))
    gpu = [r for r in upd if r["math"] != "fp32" or r["cudnn_bench"]]
    if gpu and upd:
        base = upd[0]["ms"]
        good = [r for r in gpu if r["ms"] < 0.85 * base and r["loss_rel"] < 1e-2 and r["grad_rel"] < 5e-2]
        if good:
            b = min(good, key=lambda r: r["ms"])
            if "tf32" in b["math"]: flags.append("--tf32 1")
            if "bf16" in b["math"]: flags.append("--amp 1")
            if b["cudnn_bench"]: flags.append("--cudnn-bench 1")
            print("  %s%s: update minibatch %.1f -> %.1f ms (loss %.1e, grad norm %.1e relative to fp32)"
                  % (b["math"], " + cudnn.benchmark" if b["cudnn_bench"] else "", base, b["ms"], b["loss_rel"], b["grad_rel"]))
        else:
            print("  GPU math: fp32 (no setting was >15 % faster with a small difference)")
    cmd = "python -m train_fast --run RUN " + " ".join(flags)
    print("  " + cmd)
    return {"flags": flags, "command": cmd}


def main(argv=None):
    a = parse(argv)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    res = {"system": system()}
    sizes = ((8, 1), (16, 3)) if a.check else ((32, 1), (96, 3), (192, 3), (384, 3))
    res["actor"] = actor_bench(dev, a.iters, sizes)
    res["update"] = update_bench(dev, a.chunks, a.seq, a.iters)
    pts = [] if a.hosts == "0" else ([int(x) for x in a.hosts.split(",") if x] if a.hosts else default_hosts(res["system"]["threads"] or 4))
    res["hosts"] = host_sweep(a, pts) if pts else []
    res["advice"] = advise(res["system"], res["update"], res["hosts"], a)
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        json.dump(res, open(a.json, "w"), indent=1); print("results:", a.json)
    if a.check:
        assert res["actor"] and all(r["ms"] > 0 for r in res["actor"]) and res["update"][0]["math"] == "fp32"
        assert res["update"][0]["loss_rel"] == 0 and "--update-threads" in res["advice"]["command"]
        assert default_hosts(16) == [4, 8, 12, 14, 16] and default_hosts(4) == [2, 3, 4]
        fake = {"ram_mb": 26000, "threads": 16}
        hs = [{"n": 8, "workers": 4, "inst_steps_per_s": 80, "rss_per_inst_mb": 1500},
              {"n": 16, "workers": 8, "inst_steps_per_s": 120, "rss_per_inst_mb": 1500},
              {"n": 14, "workers": 7, "inst_steps_per_s": 110, "rss_per_inst_mb": 1500}]
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            adv = advise(fake, [], hs, a)
        assert adv["flags"][:2] == ["--n 14", "--workers 7"], adv   # 16 x 1.5 GB does not fit 26 GB with 4 GB spare
        print("bench_hw ok")
    return res


if __name__ == "__main__":
    main()
