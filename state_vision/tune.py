"""Score thresholds from held-out training battles, and which training run to keep (the test battles are never touched here).

    python -m state_vision.tune                          # self-check
    python -m state_vision.tune RUN [--pred DIR]         # RUN/last.pt on the battles of RUN/split.json -> RUN/pred (or: take DIR,
                                                         # score.py's format), RUN/thr.txt, RUN/held.json and a table
    python -m state_vision.tune --compare A B C D [--out FILE]      # folders of runs, in this order -> the kept one's name

Threshold of a class: the one of GRID with the highest F1 = 2 hit / (2 hit + missed + false), so a missed object weighs as much as a false
one; .3 for a class with fewer than FEW objects or none found, and for `me` (its best cell is taken).
compare: a run replaces the best one before it if, for enemy shots, missed or false falls by GAIN points or more and nothing else gets
worse, in the classes with MANY objects: missed or false by more than PT points and beyond chance; an error by more than REL and FLOOR, only
those the network is trained on (place, velocity; HP of characters and boxes; radius of things on the ground). Its export (net.py --bench)
must not be over LIMIT_MS on a GPU. Chance: the range that holds 95 % of 2,000 redraws of the battles; when it holds 0, it can be chance."""
import argparse, json, os
import numpy as np
from state_vision import score as SC
from state_vision.data import CLASSES, K, TICK_S, read
from state_vision.labels import OWN, SIG
from state_vision.net import GROUP, LIMIT_MS, PAD, restore, rows, split, units

GRID, FEW, WARM = np.arange(.1, .76, .05).round(2), 50, 2   # training clips have 6 frames: all that have two before them count
GAIN, PT, REL, MANY = 2.0, 1.0, 1.05, 200
FLOOR = dict(place=.01, vel=.1, hp=.005, rad=.02)   # tiles, tiles/s, share of full HP, tiles: 5 % of a box's velocity error is nothing
TRAINED = dict(place=(0, 1, 2), vel=(0, 1, 2), hp=(0,), rad=(2,))   # the GROUPs of classes train.py's targets() gives this output to
RULER = {"ruler": "repaired"} if hasattr(SC, "RULERS") else {}   # the repaired labels where score.py knows them, for every run alike


def predict(bases, ckpt, out, thr=.1, batch=8):
    """a checkpoint with any heads -> out/<battle>.npz: rows, done, uv and, with signal heads, sig (a row's) and own (a frame's)"""
    import torch
    from concurrent.futures import ThreadPoolExecutor
    dev = "cuda" if torch.cuda.is_available() else "cpu"; os.makedirs(out, exist_ok=True); net = restore(ckpt).to(dev).eval()
    with ThreadPoolExecutor(8) as ex, torch.no_grad(), torch.autocast(dev, torch.bfloat16, enabled=dev == "cuda"):
        for b in bases:
            with np.load(b + ".npz") as q: z = {k: q[k] for k in ("off", "clip")}
            c = z["clip"]; N = len(c); at = [i for i in range(2, N) if c[i] == c[i - 2]]; done = np.zeros(N, bool); done[at] = True; own = np.full((N, len(OWN)), np.nan)
            r, uv, sig = [np.zeros((0, 9))], [np.zeros((0, 2))], [np.zeros((0, len(SIG)))]
            for k in range(0, len(at), batch):
                p = at[k:k + batch]; j = sorted({i - d for i in p for d in range(3)}); f = dict(zip(j, ex.map(lambda i: read(b, z, i), j)))
                x = torch.as_tensor(np.stack([np.concatenate([f[i - d] for d in range(3)], 2) for i in p])).to(dev).permute(0, 3, 1, 2).float() / 255
                o = split(net(torch.nn.functional.pad(x, (0, 0, PAD, PAD), value=114 / 255), torch.full((len(p), 2), TICK_S, device=dev)))
                if "own" in o: own[p] = units(OWN, o["own"].float(), o["known"][len(SIG):]).cpu().numpy()
                for n, i in enumerate(p):
                    d = rows(o, thr, n); r.append(SC.rows_of(d[:, :10], i)); d = d[d[:, 0] != K["me"]]; uv.append(d[:, 2:4]); sig.append(d[:, 10:] if "sig" in o else sig[0])
            np.savez(os.path.join(out, os.path.basename(b) + ".npz"), rows=np.concatenate(r), done=done, uv=np.concatenate(uv), **(dict(sig=np.concatenate(sig), own=own) if "own" in o else {}))


def _score(a):
    SC.WARM = WARM; return SC.score(*a, **RULER)


def pick(bases, pred, jobs=None):
    """-> a threshold per class; the F1 of every class (rows) at every threshold of GRID"""
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(jobs) as ex: res = list(ex.map(_score, [(bases, pred, np.full(len(CLASSES), t)) for t in GRID]))
    f1 = np.array([[2 * r[c]["hit"] / max(1, r[c]["hit"] + r[c]["n"] + r[c]["extra"]) for r in res] for c in CLASSES])
    return np.where([res[0][c]["n"] >= FEW and f.any() for c, f in zip(CLASSES, f1)], GRID[f1.argmax(1)], .3), f1


def numbers(res):
    """score()'s result -> {class: dict(n, missed, false (percent), place, vel, hp, rad)}"""
    mean = lambda v, f=np.mean: float(f(v)) if len(v) else np.nan   # nothing found: no error to compare
    return {c: dict(n=r["n"], missed=100 * (1 - r["hit"] / r["n"]), false=100 * r["extra"] / max(1, r["extra"] + r["hit"]), place=mean(r["err"]), vel=mean(r["vel"], np.median), hp=mean(r["hp"]), rad=mean(r["rad"]))
            for c, r in res.items() if r["n"]}


def tune(run, pred=None):
    with open(os.path.join(run, "split.json")) as f: s = json.load(f)
    bases = [os.path.join(s["data"], b) for b in s["val"]]
    if not pred: pred = os.path.join(run, "pred"); predict(bases, os.path.join(run, "last.pt"), pred)
    thr, _ = pick(bases, pred); res = _score((bases, pred, thr)); SC.table(res, f"{run} on {len(bases)} held-out training battles, thresholds " + " ".join(f"{c} {t:g}" for c, t in zip(CLASSES, thr)))
    each = [_score(([b], pred, thr)) for b in bases]
    with open(os.path.join(run, "held.json"), "w") as f: json.dump({"val": s["val"], "thr": thr.tolist(), "classes": numbers(res), "battles": {c: [[r[c]["n"], r[c]["hit"], r[c]["extra"]] for r in each] for c in CLASSES}}, f)
    with open(os.path.join(run, "thr.txt"), "w") as f: print(*thr, file=f)


def verdict(old, new, ms=None):
    """held.json of two runs, the new one's bench -> (reasons for it, reasons against)"""
    a, b = old["classes"], new["classes"]; e = "enemy_shot"; good, bad = [], []
    for k in ("missed", "false"):
        if a[e][k] - b[e][k] >= GAIN: good.append(f"enemy shots {k} {a[e][k]:.1f} -> {b[e][k]:.1f} %")
    for c in a:
        if c not in b: bad.append(f"{c} is gone"); continue
        if a[c]["n"] < MANY: continue
        for i, k in enumerate(("missed", "false")):
            if b[c][k] - a[c][k] > PT and chance(old, new, i, c)[0] > 0: bad.append(f"{c} {k} {a[c][k]:.1f} -> {b[c][k]:.1f} %")
        for k in FLOOR:
            if GROUP[K[c]] in TRAINED[k] and b[c][k] > max(REL * a[c][k], a[c][k] + FLOOR[k]) + 1e-9: bad.append(f"{c} {k} error {a[c][k]:.3f} -> {b[c][k]:.3f}")
    if ms and ms["provider"] != "CPUExecutionProvider" and ms["p50"] > LIMIT_MS: bad.append(f"{ms['p50']:.1f} ms, over {LIMIT_MS:g}")
    return good, bad


def chance(old, new, k, c="enemy_shot", n=2000):
    """95 % range of new - old for missed (k 0) or false (1) of a class, over redraws of the battles"""
    x, y = np.array(old["battles"][c], float), np.array(new["battles"][c], float); i = np.random.default_rng(0).integers(len(x), size=(n, len(x)))
    f = lambda s: 100 * (1 - s[..., 1] / np.maximum(1, s[..., 0])) if k == 0 else 100 * s[..., 2] / np.maximum(1, s[..., 1] + s[..., 2])
    return np.percentile(f(y[i].sum(1)) - f(x[i].sum(1)), (2.5, 97.5))


def compare(runs, out=None):
    load = lambda r, n: json.load(open(os.path.join(r, n))) if os.path.exists(os.path.join(r, n)) else None
    h = {r: load(r, "held.json") for r in runs}; ms = {r: load(r, "net.onnx.json") for r in runs}; best = runs[0]
    if any(v["val"] != h[best]["val"] for v in h.values()): raise SystemExit("these runs were not held out on the same battles")
    print(f"{'enemy shots':24}{'n':>7}{'missed%':>9}{'false%':>8}{'place':>7}{'vel':>7}    ms (GPU)")
    for r in runs:
        e = h[r]["classes"]["enemy_shot"]; m = ms[r]; print(f"{r:24}{e['n']:7d}{e['missed']:9.1f}{e['false']:8.1f}{e['place']:7.3f}{e['vel']:7.2f}    " + (f"{m['p50']:.1f}" if m and m["provider"] != "CPUExecutionProvider" else "not measured"))
    for r in runs[1:]:
        good, bad = verdict(h[best], h[r], ms[r]); keep = bool(good) and not bad; d = [chance(h[best], h[r], k) for k in (0, 1)]
        print(f"\n{r} against {best}: {'KEPT' if keep else 'not kept'}; missed {d[0][0]:+.1f} to {d[0][1]:+.1f}, false {d[1][0]:+.1f} to {d[1][1]:+.1f} points\n  better: {'; '.join(good) or 'nothing by enough'}\n  worse:  {'; '.join(bad) or 'nothing'}")
        if keep: best = r
    print(f"\nkeep {best}")
    if out:
        with open(out, "w") as f: print(os.path.basename(os.path.normpath(best)), file=f)
    return best


def check():
    import tempfile
    from state_vision.data import C
    d = tempfile.mkdtemp(); n = 60; bases = []; g = np.random.default_rng(0); os.makedirs(d + "/pred")
    for b in range(2):   # enemy shots reported at .55 (true) and .35 (wrong, one frame in two), cubes at .25 (true) and .12 (wrong)
        bases.append(f"{d}/b{b}"); o = np.zeros((2 * n, 12)); o[::2, 0], o[1::2, 0] = K["enemy_shot"], K["cube"]; o[:, C["gx"]] = 1000; o[1::2, C["gx"]] = -1000; o[:, C["id"]] = np.tile([5, 6], n)
        np.savez(bases[-1] + ".npz", clip=np.arange(n) // 6, obj=o, obj_off=np.arange(n + 1) * 2, me=np.tile([0.0, 0, 1, 3], (n, 1)), cam=np.zeros((n, 2)))
        r = [(K[c], x, 0, 0, 0, 0, 0, s, i) for i in range(n) for c, x, s, k in (("enemy_shot", 1000 + 60, .55, 1), ("enemy_shot", 2500, .35, i % 2), ("cube", -1000, .25, 1), ("cube", -2500, .12, 1)) if k]
        np.savez(f"{d}/pred/b{b}.npz", rows=np.array(r, float), done=np.arange(n) % 6 > 1)
    thr, f1 = pick(bases, d + "/pred", 2); assert thr[K["enemy_shot"]] == .4 and thr[K["cube"]] == .15 and thr[K["enemy"]] == .3, thr
    assert abs(f1[K["enemy_shot"], 0] - 2 / 2.5) < 1e-9 and f1[K["enemy_shot"], -1] == 0   # one wrong for two right; none left
    r = _score((bases, d + "/pred", thr)); assert np.allclose([*numbers(r)["enemy_shot"].values()], [80, 0, 0, .2, 0, 0, 0]), numbers(r)   # 4 of 6 frames of each clip
    e = lambda missed, false, place=.1, n=900, vel=2, rad=0: dict(n=n, missed=missed, false=false, place=place, vel=vel, hp=0, rad=rad)
    count = lambda n, missed, false: [n, n * (1 - missed / 100), n * (1 - missed / 100) * false / (100 - false)]   # a battle with these percentages
    held = lambda *a, box=e(5, 5), by=None: dict(val=["x", "y"], thr=[], classes=dict(enemy_shot=e(*a), box=box), battles=dict(
        enemy_shot=[count(n, *a[:2]) for n in (1000, 500)], box=[count(500, m, box["false"]) for m in by or [box["missed"]] * 2]))
    runs = dict(A=held(46, 25), B=held(43, 25.5), C=held(41.5, 24), D=held(38, 26.6), E=held(30, 20, .12), F=held(30, 20, box=e(7, 5)), K=held(46, 25, box=e(5, 5, n=50)), G=held(30, 20, box=e(9, 5, n=50)), H=held(20, 10),
                I=held(30, 20, box=e(5, 5, rad=2)), J=held(30, 20, box=e(7, 5), by=(12, 2)), L=held(30, 20, box=e(5, 5, .109)), M=held(30, 20, box=e(5, 5, vel=2.2)))
    for k, v in runs.items():
        os.makedirs(f"{d}/{k}"); json.dump(v, open(f"{d}/{k}/held.json", "w")); json.dump({"p50": 9.0 if k == "H" else 6.0, "provider": "CUDAExecutionProvider"}, open(f"{d}/{k}/net.onnx.json", "w"))
    # I: only an output that is not trained got worse. J: boxes missed 5 -> 7 %, but one battle got worse and one better. L: place 9 % worse, but by less than FLOOR. M: velocity 10 % worse
    best = lambda s: compare([f"{d}/{k}" for k in s], d + "/keep.txt")[-1]
    assert [best(s) for s in ("AB", "ABC", "ABD", "AE", "AF", "KG", "AI", "AJ", "AL", "AM", "AH")] == ["B", "B", "B", "A", "A", "G", "I", "J", "L", "A", "A"] and open(d + "/keep.txt").read() == "A\n"
    assert np.allclose(chance(runs["A"], runs["B"], 0), -3) and (chance(runs["A"], runs["A"], 1) == 0).all()
    print("tune OK")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("run", nargs="?"); ap.add_argument("--pred"); ap.add_argument("--compare", nargs="+"); ap.add_argument("--out"); a = ap.parse_args()
    if a.compare: compare(a.compare, a.out)
    elif a.run: tune(a.run, a.pred)
    else: check()
