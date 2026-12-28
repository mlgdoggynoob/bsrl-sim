"""Score what a vision system says about the test battles against the game's state.

    python -m state_vision.score                                     # self-check
    python -m state_vision.score DATA/test --ckpt RUN/last.pt --out PRED      # run the state network -> PRED/<battle>.npz
    python -m state_vision.score DATA/test --pred A B [--thr .3]     # table: one column per prediction folder

A prediction file: rows (m, 9) = class (data.CLASSES), dx, dy world units from my brawler, vx, vy tiles / s, HP fraction,
radius tiles, score, frame; done (n,) bool = frames it read. Only objects inside the policy's view count (view()); a found object = same class, within
MATCH units, one to one, nearest first. A shot reported where one has just ended (its hit is still drawn) is neither right
nor wrong. Frames before the WARM-th of a clip are left out (trackers start cold),
and so are the WARM frames after the recorder set a brawler down elsewhere (data.py SCENE; no battle has such jumps)."""
import argparse, os
import numpy as np
from state_vision.data import C, CLASSES, K, TICK_S, TILE, names, read

MATCH, WARM, NEW = 300.0, 6, 2   # units; frames; a shot is new in its first NEW frames on screen
VIEW_X, VIEW_UP, VIEW_DOWN, SLOPE = 3850.0, 3090.0, 2330.0, -0.138   # the policy's view window around my brawler


def view(dx, dy, cx):
    """in the policy's view; cx = camera x - my x"""
    return (np.abs(dx - cx) < VIEW_X + SLOPE * dy) & (dy > -VIEW_UP) & (dy < VIEW_DOWN)


def pairs(a, b):
    """one-to-one nearest pairs of points closer than MATCH -> [(i, j)]"""
    if not len(a) or not len(b): return []
    d = np.hypot(a[:, None, 0] - b[None, :, 0], a[:, None, 1] - b[None, :, 1]); out = []
    for q in np.argsort(d, axis=None):
        i, j = np.unravel_index(q, d.shape)
        if d[i, j] >= MATCH: break
        out.append((i, j)); d[i], d[:, j] = np.inf, np.inf
    return out


def ended(z, i, me, back=3):
    """places (n, 2) relative to me of the shots that ended in the last frames and may still be drawn"""
    from state2 import parse
    st, so = z["st"], z["st_off"]; p = [parse(st[so[j]:so[j + 1]].tobytes())["proj"] for j in range(max(0, i - back), i + 1) if z["clip"][j] == z["clip"][i]]
    p = np.concatenate(p); return p[p[:, 12] != 0][:, 3:5] - me[:2]


def moved(z):
    """(n,) bool: a character was set down elsewhere (over 2 tiles in one tick) in the last WARM frames"""
    from state2 import parse
    st, so = z["st"], z["st_off"]; out = np.zeros(len(so) - 1, bool); last = {}
    for i in range(len(out)):
        at = {int(r[0]): (r[3], r[4]) for r in parse(st[so[i]:so[i + 1]].tobytes())["chars"]}
        if i and z["clip"][i] == z["clip"][i - 1] and any(j in last and np.hypot(x - last[j][0], y - last[j][1]) > 2 * TILE for j, (x, y) in at.items()): out[i:i + WARM] = True
        last = at
    return out


def score(truth, pred, thr):
    """-> {class: dict(n, hit, extra, err (list, tiles), vel, vel0 (new objects), known0, hp, rad)}"""
    res = {c: dict(n=0, hit=0, extra=0, err=[], vel=[], new=0, new_hit=0, vel0=[], hp=[], rad=[]) for c in CLASSES}
    for b in truth:
        z = dict(np.load(b + ".npz")); f = os.path.join(pred, os.path.basename(b) + ".npz")
        if not os.path.exists(f): continue
        p = np.load(f); rows, done = p["rows"], p["done"]; rows = rows[rows[:, 7] >= thr[rows[:, 0].astype(int)]]; clip = z["clip"]; seen = {}; jump = moved(z) if "st" in z else np.zeros(len(clip), bool)
        for i in range(len(clip)):
            o = z["obj"][z["obj_off"][i]:z["obj_off"][i + 1]]; start = np.searchsorted(clip, clip[i])
            for j in o[:, C["id"]]: seen.setdefault((clip[i], j), i)
            if i - start < WARM or jump[i] or not done[i] or not np.isfinite(z["me"][i, 0]): continue
            me = z["me"][i]; cx = z["cam"][i, 0] - me[0]; q = rows[rows[:, 8] == i]
            t = np.c_[o[:, C["gx"]] - me[0], o[:, C["gy"]] - me[1]]
            tv, qv = view(t[:, 0], t[:, 1], cx), view(q[:, 1], q[:, 2], cx)
            shot = np.isin(q[:, 0], (K["enemy_shot"], K["mate_shot"]))
            if shot.any() and "st" in z:
                e = ended(z, i, me); near = (np.hypot(q[:, None, 1] - e[None, :, 0], q[:, None, 2] - e[None, :, 1]) < 1.5 * MATCH).any(1); qv = qv & ~(shot & near)
            for k, c in enumerate(CLASSES):
                if c == "me": continue
                ti, qi = np.flatnonzero(o[:, 0] == k), np.flatnonzero(q[:, 0] == k); r = res[c]; ps = pairs(t[ti], q[qi, 1:3])
                got = {a: d for a, d in ps}; r["extra"] += int(sum(qv[qi[j]] for j in range(len(qi)) if j not in got.values()))
                for a, x in enumerate(ti):
                    if not tv[x]: continue   # an object at the rim still explains a detection
                    first = seen[(clip[i], o[x, C["id"]])]; new = first > start and i - first < NEW; r["n"] += 1; r["new"] += new
                    if a not in got: continue
                    y = q[qi[got[a]]]; r["hit"] += 1; r["new_hit"] += new; r["err"].append(np.hypot(*(y[1:3] - t[x])) / TILE)
                    if np.isfinite(o[x, C["vx"]]):
                        e = np.hypot(y[3] - o[x, C["vx"]], y[4] - o[x, C["vy"]]); r["vel"].append(e)
                        if new: r["vel0"].append(e)
                    r["hp"].append(abs(y[5] - o[x, C["hp"]])); r["rad"].append(abs(y[6] - o[x, C["radius"]]))
    return res


def table(res, title):
    md = lambda v: f"{np.median(v):6.2f}{np.mean(v):6.2f}" if len(v) else "     -     -"
    print(f"\n{title}\n{'class':13}{'n':>7}{'missed%':>9}{'false%':>8}  place med mean  vel med mean  new n missed%  vel med mean  hp err  rad err")
    for c, r in res.items():
        if r["n"]: print(f"{c:13}{r['n']:7d}{100 * (1 - r['hit'] / r['n']):9.1f}{100 * r['extra'] / max(1, r['extra'] + r['hit']):8.1f}  {md(r['err'])}  {md(r['vel'])}  "
                         f"{r['new']:5d} {100 * (1 - r['new_hit'] / max(1, r['new'])):6.1f}  {md(r['vel0'])}  {np.mean(r['hp'] or [0]):6.3f}  {np.mean(r['rad'] or [0]):6.2f}")


def rows_of(d, i):
    """net.decode rows of frame i -> prediction rows (thresholded later)"""
    m = d[d[:, 0] == K["me"]]; at = m[m[:, 1].argmax(), 4:6] if len(m) else np.zeros(2); d = d[d[:, 0] != K["me"]]
    return np.c_[d[:, 0], d[:, 4:6] - at, d[:, 6:9], d[:, 9], d[:, 1], np.full(len(d), i)]


def predict(fs, ckpt, out, thr=.1, every=1):
    import torch
    from concurrent.futures import ThreadPoolExecutor
    from state_vision.net import PAD, build, decode, split
    dev = "cuda" if torch.cuda.is_available() else "cpu"; os.makedirs(out, exist_ok=True)
    n = build(); n.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True)["ema"]); n.to(dev).eval()
    with ThreadPoolExecutor(8) as ex, torch.no_grad(), torch.autocast(dev, torch.bfloat16):
        for b in fs:
            z = dict(np.load(b + ".npz")); N = len(z["tick"]); clip = z["clip"]; rows = [np.zeros((0, 9))]; done = np.zeros(N, bool); f = {k: ex.submit(read, b, z, k) for k in range(N)}
            for i in range(2, N, every):
                if clip[i] != clip[i - 2]: continue
                x = torch.as_tensor(np.concatenate([f[i - k].result() for k in range(3)], 2)).to(dev).permute(2, 0, 1)[None].float() / 255
                o = split(n(torch.nn.functional.pad(x, (0, 0, PAD, PAD), value=114 / 255), torch.full((1, 2), TICK_S, device=dev)))
                h = o["heat"][0].float(); h = torch.where(torch.nn.functional.max_pool2d(h[None], 3, 1, 1)[0] == h, h, -99.0)
                rows.append(rows_of(decode(h.cpu().numpy(), o["reg"][0].float().cpu().numpy(), thr), i)); done[i] = True
            np.savez(os.path.join(out, os.path.basename(b) + ".npz"), rows=np.concatenate(rows), done=done)


def check():
    import tempfile
    d = tempfile.mkdtemp(); t = os.path.join(d, "b"); n = 10; o = np.zeros((n, 12)); o[:, 0] = K["enemy_shot"]; o[:, C["gx"]] = 1000 + 150 * np.arange(n); o[:, C["vx"]] = 10; o[:, C["id"]] = 5
    np.savez(t + ".npz", clip=np.zeros(n), obj=o, obj_off=np.arange(n + 1), me=np.tile([0.0, 0, 1, 3], (n, 1)), cam=np.zeros((n, 2)))
    p = np.zeros((n, 9)); p[:, 0] = K["enemy_shot"]; p[:, 1] = o[:, C["gx"]] + 30; p[:, 3] = 9; p[:, 7] = 1; p[:, 8] = np.arange(n); p[7, 1] += 900
    os.makedirs(d + "/p"); np.savez(d + "/p/b.npz", rows=p, done=np.ones(n, bool)); r = score([t], d + "/p", np.zeros(11))["enemy_shot"]
    assert (r["n"], r["hit"], r["extra"], r["new"]) == (4, 3, 1, 0) and np.allclose(r["err"], .1) and np.allclose(r["vel"], 1)
    print("score OK")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("data", nargs="?"); ap.add_argument("--ckpt"); ap.add_argument("--out"); ap.add_argument("--pred", nargs="*"); ap.add_argument("--every", type=int, default=1)
    ap.add_argument("--thr", type=float, nargs="*", default=[.3], help="one, or one per class"); a = ap.parse_args()
    if not a.data: check()
    elif a.ckpt: predict(names(a.data), a.ckpt, a.out, every=a.every)
    else:
        t = np.array(a.thr if len(a.thr) > 1 else a.thr * len(CLASSES))
        for p in a.pred: table(score(names(a.data), p, t), p)
