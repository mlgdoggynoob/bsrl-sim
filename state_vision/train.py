"""Train the state network on the battles of data.py.

    python -m state_vision.train --check                     # self-check of the targets and the loss (CPU)
    python -m state_vision.train DATA/train --out RUN --base det_v8.pt --steps 6000
    python -m state_vision.train DATA/train --out RUN --steps 6000          # goes on from RUN/last.pt if it is there

Samples: a frame + two earlier ones of its clip, 50 or 100 ms apart. The newest VAL battles are kept for a loss check.
Runs on any torch device (CUDA, ROCm = torch's "cuda"); bfloat16 autocast unless --no-amp."""
import argparse, os, time
import numpy as np
from state_vision.data import C, K, TICK_S, TILE, W, H, names, read, tile_map, to_ground
from state_vision.net import GH, GROUP, GW, NC, NR, NT, PAD, ST, build, cell_px, split, _params

SIG = np.where(GROUP == 1, .7, 1.0)      # heat spot size in cells
WR = np.array([1, 1, .5, .5, .2, .2, 2, .5], np.float32)   # loss weight per regression channel (cells, tiles / s, fraction, shots / tiles)


def targets(o, me):
    """obj rows of a frame -> heat (NC, GH, GW), reg (24, GH, GW), mask (24, ...): the 3 x 3 cells around each object, its own cell last"""
    heat = np.zeros((NC, GH, GW), np.float32); reg = np.zeros((3, NR, GH, GW), np.float32); m = np.zeros_like(reg)
    cu, cv = o[:, C["u"]] / ST, (o[:, C["v"]] + PAD) / ST; iu, iv = np.floor(cu).astype(int), np.floor(cv).astype(int)
    ok = (iu >= 0) & (iu < GW) & (iv >= 0) & (iv < GH)
    for ring in (1, 0):
        for j in np.flatnonzero(ok):
            k = int(o[j, 0]); g = GROUP[k]; r = o[j]
            if ring:
                x0, x1, y0, y1 = max(0, iu[j] - 3), min(GW, iu[j] + 4), max(0, iv[j] - 3), min(GH, iv[j] + 4); y, x = np.mgrid[y0:y1, x0:x1]
                s = heat[k, y0:y1, x0:x1]; np.maximum(s, np.exp(-((x - iu[j]) ** 2 + (y - iv[j]) ** 2) / (2 * SIG[k] ** 2)), out=s)
            gu, gv = r[C["gu"]] / ST, (r[C["gv"]] + PAD) / ST; mv = np.isfinite(r[C["vx"]])
            for dy in range(-ring, ring + 1):
                for dx in range(-ring, ring + 1):
                    x, y = iu[j] + dx, iv[j] + dy
                    if not (0 <= x < GW and 0 <= y < GH): continue
                    ex = me[3] if k == 0 else r[C["radius"]]
                    reg[g, :, y, x] = (cu[j] - x - .5, cv[j] - y - .5, gu - x - .5, gv - y - .5, r[C["vx"]] if mv else 0, r[C["vy"]] if mv else 0, r[C["hp"]], ex)
                    m[g, :, y, x] = (1, 1, 1, 1, mv, mv, g == 0, k == 0 or g == 2)
    for j in np.flatnonzero(ok): heat[int(o[j, 0]), iv[j], iu[j]] = 1
    return heat, reg.reshape(-1, GH, GW), m.reshape(-1, GH, GW)


def cell_ground():
    u, v = cell_px(); return to_ground(u, v, (0.0, 0.0), _params())


def tile_targets(z, i, cg):
    """-> tile (GH, GW) SEG ids of the ground under each cell, phase (4, GH, GW)"""
    t = tile_map(z, i); x, y = cg[0] + z["cam"][i, 0], cg[1] + z["cam"][i, 1]; tx, ty = np.floor(x / TILE).astype(int), np.floor(y / TILE).astype(int)
    ok = (tx >= 0) & (tx < t.shape[1]) & (ty >= 0) & (ty < t.shape[0]); a = 2 * np.pi / TILE
    return np.where(ok, t[np.clip(ty, 0, t.shape[0] - 1), np.clip(tx, 0, t.shape[1] - 1)], 16).astype(np.int64), \
        np.stack([np.sin(x * a), np.cos(x * a), np.sin(y * a), np.cos(y * a)]).astype(np.float32)


def augment(fs, rng):
    import cv2
    if rng.random() < .8:   # brightness, contrast, gamma: one table for all three frames
        x = np.arange(256) / 255.0; x = np.clip((x ** rng.uniform(.75, 1.35) - .5) * rng.uniform(.8, 1.2) + .5 + rng.uniform(-.08, .08), 0, 1)
        lut = np.stack([np.clip(x * rng.uniform(.93, 1.07), 0, 1) for _ in range(3)], 1); fs = [cv2.LUT(f, (lut * 255).astype(np.uint8)[None]) for f in fs]
    p = rng.random()
    if p < .3:   # a smaller stream
        s = rng.uniform(.5, .9); fs = [cv2.resize(cv2.resize(f, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), (W, H)) for f in fs]
    elif p < .4: fs = [cv2.GaussianBlur(f, (0, 0), rng.uniform(.5, 1.1)) for f in fs]
    return fs


class Frames:
    """torch dataset over stored battles"""

    def __init__(self, bases, train=True):
        self.b, self.z, self.idx, w = bases, [], [], []; self.train, self.cg = train, cell_ground()
        for n, b in enumerate(bases):
            with np.load(b + ".npz") as z: z = {k: z[k] for k in ("off", "tick", "clip", "cam", "tile_i", "gas", "obj", "obj_off", "me", "tiles")}
            self.z.append(z); c = z["clip"]; i = np.arange(2, len(c)); i = i[(c[i] == c[i - 2]) & (z["tick"][i] - z["tick"][i - 2] == 2)]
            self.idx += [(n, int(j)) for j in i]
            w += [1 + (z["obj"][z["obj_off"][j]:z["obj_off"][j + 1], 0] == K["enemy_shot"]).any() for j in i]
        self.w = np.array(w, float)

    def __len__(self): return len(self.idx)

    def __getitem__(self, q):
        import cv2
        cv2.setNumThreads(0); n, i = self.idx[q]; z = self.z[n]; rng = np.random.default_rng() if self.train else np.random.default_rng(q)
        far = [(a, b) for a in (1, 2) for b in (1, 2) if i - a - b >= 0 and z["clip"][i - a - b] == z["clip"][i]]
        a, b = far[rng.integers(len(far))]; fs = [read(self.b[n], z, j) for j in (i, i - a, i - a - b)]
        if self.train: fs = augment(fs, rng)
        heat, reg, m = targets(z["obj"][z["obj_off"][i]:z["obj_off"][i + 1]], z["me"][i]); tile, ph = tile_targets(z, i, self.cg)
        return np.concatenate(fs, 2).transpose(2, 0, 1), np.array([a, b], np.float32) * TICK_S, heat, np.nan_to_num(reg), m * np.isfinite(reg), tile, ph


def loss(o, gap, heat, reg, m, tile, ph):
    import torch
    import torch.nn.functional as F
    o = {k: v.float() for k, v in split(o).items()}; p = torch.sigmoid(o["heat"]); pos = heat == 1
    lp, ln = F.logsigmoid(o["heat"]), F.logsigmoid(-o["heat"]); n = pos.sum().clamp(min=1)
    lh = -(torch.where(pos, (1 - p) ** 2 * lp, (1 - heat) ** 4 * p ** 2 * ln)).sum() / n
    w = torch.as_tensor(WR, device=m.device).repeat(3)[None, :, None, None]
    lr = (F.smooth_l1_loss(o["reg"], reg, reduction="none", beta=.2) * m * w).sum() / m[:, ::NR].sum().clamp(min=1)
    lt = F.cross_entropy(o["tile"], tile); lf = F.mse_loss(o["phase"], ph)
    return lh + lr + lt + lf, (lh, lr, lt, lf)


def run(a):
    import torch
    from torch.utils.data import DataLoader, WeightedRandomSampler
    dev = "cuda" if torch.cuda.is_available() else "cpu"; os.makedirs(a.out, exist_ok=True); last = os.path.join(a.out, "last.pt")
    fs = names(a.data); va, tr = fs[-a.val:], fs[:-a.val]; ds, dv = Frames(tr), Frames(va, False); print(len(tr), "battles", len(ds), "samples; val", len(dv), flush=True)
    net = build(a.base).to(dev, memory_format=torch.channels_last); ema = {k: v.detach().clone().float() for k, v in net.state_dict().items()}
    old = [p for n, p in net.named_parameters() if n.startswith("b.")]; new = [p for n, p in net.named_parameters() if not n.startswith("b.")]
    opt = torch.optim.AdamW([{"params": old, "lr": a.lr / 3}, {"params": new, "lr": a.lr}], weight_decay=1e-2); step = 0; base = [g["lr"] for g in opt.param_groups]
    if os.path.exists(last):
        s = torch.load(last, map_location=dev, weights_only=True); net.load_state_dict(s["net"]); ema = s["ema"]; opt.load_state_dict(s["opt"]); step = s["step"]; print("from step", step, flush=True)
    kw = dict(batch_size=a.batch, num_workers=a.workers, pin_memory=dev == "cuda", drop_last=True, persistent_workers=True, prefetch_factor=4)
    dl = DataLoader(ds, sampler=WeightedRandomSampler(ds.w, max(1, a.steps - step) * a.batch), **kw)
    vl = DataLoader(dv, sampler=np.random.default_rng(0).permutation(len(dv))[:a.batch * 20].tolist(), **{**kw, "num_workers": 2})
    amp = lambda: torch.autocast(dev, torch.bfloat16, enabled=not a.no_amp)

    def put(b):
        b = [torch.as_tensor(t).to(dev, non_blocking=True) for t in b]; x = torch.nn.functional.pad(b[0].float() / 255, (0, 0, PAD, PAD), value=114 / 255)
        return [x.to(memory_format=torch.channels_last)] + b[1:]

    def save(): torch.save({"net": net.state_dict(), "ema": ema, "opt": opt.state_dict(), "step": step}, last + ".tmp"); os.replace(last + ".tmp", last)
    t0, s0, tot = time.time(), step, []; stop = t0 + a.hours * 3600
    for b in dl:
        f = float(min(1, (step + 1) / 300) * (.02 + .98 * .5 * (1 + np.cos(np.pi * min(1, step / a.steps)))))
        for g, l in zip(opt.param_groups, base): g["lr"] = l * f
        x, *y = put(b)
        with amp(): o = net(x, y[0])
        l, parts = loss(o, *y); opt.zero_grad(set_to_none=True); l.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 10.0); opt.step(); step += 1
        d = min(.999, step / (step + 200))
        with torch.no_grad():
            for k, v in net.state_dict().items():
                if v.dtype.is_floating_point: ema[k].lerp_(v.float(), 1 - d)
                else: ema[k] = v.clone()
        tot.append(torch.stack([l.detach(), *[p.detach() for p in parts]]))
        if step % 100 == 0:
            r = torch.stack(tot).mean(0).tolist(); tot = []; print(f"step {step} loss " + " ".join(f"{v:.3f}" for v in r) + f" | {(step - s0) * a.batch / (time.time() - t0):.0f} img/s", flush=True)
            if not np.isfinite(r[0]): raise SystemExit("loss is not finite")
        if step % a.every == 0 or step >= a.steps or time.time() > stop:
            keep = {k: v.clone() for k, v in net.state_dict().items()}; net.load_state_dict(ema); net.eval(); r = []
            with torch.no_grad():
                for b in vl:
                    x, *y = put(b)
                    with amp(): o = net(x, y[0])
                    l, parts = loss(o, *y); r.append(torch.stack([l, *parts]))
            print(f"VAL step {step} " + " ".join(f"{v:.3f}" for v in torch.stack(r).mean(0).tolist()), flush=True); net.load_state_dict(keep); net.train(); save()
            if step >= a.steps or time.time() > stop: break


def check():
    import torch
    o = np.zeros((2, 12), np.float32); o[0] = (K["enemy"], 804, 404, 0, 0, 1, -2, .5, 0, 1, 804, 404); o[1] = (K["enemy_shot"], 800.5, 400, 0, 0, np.nan, 0, 0, 0, 2, 800.5, 440)
    h, r, m = targets(o, (0, 0, 1, 3)); assert h[2, 51, 100] == 1 and h[7, 51, 100] == 1 and (h == 1).sum() == 2
    assert tuple(r[:2, 51, 100]) == (0, 0) and tuple(r[4:7, 51, 100]) == (1, -2, .5) and m[12, 51, 100] == 0 and m[8, 51, 100] == 1 and r[11, 51, 100] == 5 - .5
    from state_vision.net import OUT, decode
    out = np.zeros((1, sum(OUT.values()), GH, GW), np.float32); out[0, :NC] = np.where(h == 1, 9, -9); out[0, NC:NC + 24] = r; tile = np.zeros((GH, GW), np.int64); out[0, NC + 24] = 20
    y = [torch.tensor(v)[None] for v in (np.zeros(2), h, r, m, tile, np.zeros((4, GH, GW), np.float32))]; l, _ = loss(torch.tensor(out), *y); assert l < .01, l   # perfect maps cost nothing
    d = decode(out[0, :NC], r); assert np.allclose(d[:, 2:4], [[804, 404], [800.5, 400]]) and np.allclose(d[0, 6:9], (1, -2, .5))
    print("train OK")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("data", nargs="?"); ap.add_argument("--out", default="run"); ap.add_argument("--base"); ap.add_argument("--steps", type=int, default=6000)
    ap.add_argument("--batch", type=int, default=16); ap.add_argument("--lr", type=float, default=1e-3); ap.add_argument("--workers", type=int, default=12); ap.add_argument("--val", type=int, default=6, help="battles")
    ap.add_argument("--every", type=int, default=1000); ap.add_argument("--hours", type=float, default=99.0); ap.add_argument("--no-amp", action="store_true"); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    check() if a.check else run(a)
