"""Train the state network on the battles of data.py.

    python -m state_vision.train --check                     # self-check of the targets and the loss (CPU)
    python -m state_vision.train DATA/train --out RUN --base det_v8.pt --steps 6000
    python -m state_vision.train DATA/train --out RUN --steps 6000          # goes on from RUN/last.pt if it is there
    python -m state_vision.train DATA/train --speed 60 [--loader blocks]    # images / s of a loader, no training

Samples: a frame + two earlier ones of its clip, 50 or 100 ms apart. The newest VAL battles are kept for a loss check (RUN/split.json).
Runs on any torch device (CUDA, ROCm = torch's "cuda"); bfloat16 autocast unless --no-amp.
Options, all off by default (launch_vision.sh has the runs of the vision plan):
  --labels new       the repaired labels of labels.py: the drawn place is the thing to find, the logic place the answer; no heat
                     loss around IGNORE rows; BAD_ values and NaN are left out
  --fine 1           shots on a 4 px grid as well (net.py); the coarse shot heat is still trained, as help for the shared layers
  --crowd W          a frame with crowded enemy shots gets W more weight in the draw, one with a fast enemy shot W more
  --signals 1        the outputs for labels.py SIG and OWN, with NaN = no loss; none for labels.py UNSEEN (the network then says NaN)
  --motion 1         net.py's own path for movement
  --me W             my own brawler's place and velocity count W times in the loss: every other place is measured from it
  --from CKPT        start from a checkpoint's averaged weights; heads that it lacks start fresh
  --only-signals 1   train the signal heads alone: every other output stays bit for bit what --from gives
  --without A,B      leave out every battle in which one of these brawlers (names of characters.csv) plays, or that has one of these map
                     looks (names of location_themes.csv, ScrapyardShowdown ...); the last VAL of those become a second loss check, VAL-WITHOUT
  --looks P          that share of the samples is repainted in a made-up map look (looks.py); the loss checks stay as drawn
  --loader blocks    pack.py: for a data set bigger than the memory"""
import argparse, json, os, time
import numpy as np
from state_vision import labels as LB
from state_vision.data import C, K, TICK_S, TILE, W, H, names, read, tile_map, to_ground
from state_vision.net import BINARY, FINE, GH, GROUP, GW, NC, NR, NT, PAD, SCALE, SHOTS, ST, build, cell_px, fill, heads, split, _params

FAST = 12.0                              # tiles / s, --crowd: the fastest 14 % of the enemy shots (6 rendered battles)
SIG = np.where(GROUP == 1, .7, 1.0)      # heat spot size in cells
WR = np.array([1, 1, .5, .5, .2, .2, 2, .5], np.float32)   # loss weight per regression channel (cells, tiles / s, fraction, shots / tiles)


def targets(o, me, fine=False, own=1.0):
    """obj rows of a frame -> heat (NC, GH, GW), reg (24, GH, GW), mask (24, ...): the 3 x 3 cells around each object, its own cell last
    heat 1 = here, -1 = no loss (around IGNORE rows). Rows may have the two more columns of labels.py.
    fine: the shots alone, on the 4 px grid -> heat (2, ...), reg (8, ...), mask. own: the mask of my own place and velocity"""
    st, gh, gw = (FINE, GH * ST // FINE, GW * ST // FINE) if fine else (ST, GH, GW); flag = o[:, LB.L["flag"]].astype(int) if o.shape[1] > len(C) else np.zeros(len(o), int)
    if fine: k = np.isin(o[:, 0], SHOTS); o, flag = o[k], flag[k]
    heat = np.zeros((len(SHOTS) if fine else NC, gh, gw), np.float32); reg = np.zeros((1 if fine else 3, NR, gh, gw), np.float32); m = np.zeros_like(reg)
    cu, cv = o[:, C["u"]] / st, (o[:, C["v"]] + PAD) / st; iu, iv = np.floor(cu).astype(int), np.floor(cv).astype(int)
    row = o[:, 0].astype(int) - (SHOTS[0] if fine else 0); skip = (flag & LB.IGNORE) > 0
    ok = (iu >= 0) & (iu < gw) & (iv >= 0) & (iv < gh) & ~skip
    for ring in (1, 0):
        for j in np.flatnonzero(ok):
            k = int(o[j, 0]); g = 0 if fine else GROUP[k]; r = o[j]; sig = 1.0 if fine else SIG[k]
            if ring:
                x0, x1, y0, y1 = max(0, iu[j] - 3), min(gw, iu[j] + 4), max(0, iv[j] - 3), min(gh, iv[j] + 4); y, x = np.mgrid[y0:y1, x0:x1]
                s = heat[row[j], y0:y1, x0:x1]; np.maximum(s, np.exp(-((x - iu[j]) ** 2 + (y - iv[j]) ** 2) / (2 * sig ** 2)), out=s)
            gu, gv = r[C["gu"]] / st, (r[C["gv"]] + PAD) / st; mv = np.isfinite(r[C["vx"]]) and not flag[j] & LB.BAD_VEL; at = not flag[j] & LB.BAD_PLACE
            for dy in range(-ring, ring + 1):
                for dx in range(-ring, ring + 1):
                    x, y = iu[j] + dx, iv[j] + dy
                    if not (0 <= x < gw and 0 <= y < gh): continue
                    ex = me[3] if k == 0 else r[C["radius"]]
                    reg[g, :, y, x] = (cu[j] - x - .5, cv[j] - y - .5, gu - x - .5, gv - y - .5, r[C["vx"]] if mv else 0, r[C["vy"]] if mv else 0, r[C["hp"]], ex)
                    w = own if k == 0 else 1; m[g, :, y, x] = (1, 1, at * w, at * w, mv * w, mv * w, GROUP[k] == 0 and not flag[j] & LB.BAD_HP, k == 0 or GROUP[k] == 2)
    n = 2 * ST // st   # 16 px to each side
    for j in np.flatnonzero(skip): heat[row[j], max(0, iv[j] - n):max(0, iv[j] + n + 1), max(0, iu[j] - n):max(0, iu[j] + n + 1)] = -1
    for j in np.flatnonzero(ok): heat[row[j], iv[j], iu[j]] = 1
    return heat, reg.reshape(-1, gh, gw), m.reshape(-1, gh, gw)


_scale = lambda names: np.array([SCALE.get(n, 1) for n in names], np.float32)


def signal_targets(o, sig):
    """rows of labels.py and their signals -> (len(SIG), GH, GW) in the network's scale, NaN = no loss; 3 x 3 cells as in targets"""
    out = np.full((len(LB.SIG), GH, GW), np.nan, np.float32); iu, iv = np.floor(o[:, C["u"]] / ST).astype(int), np.floor((o[:, C["v"]] + PAD) / ST).astype(int); sig = sig / _scale(LB.SIG)
    js = np.flatnonzero((iu >= 0) & (iu < GW) & (iv >= 0) & (iv < GH) & ((o[:, LB.L["flag"]].astype(int) & LB.IGNORE) == 0))
    for ring in (1, 0):
        for j in js:
            q = out[:, max(0, iv[j] - ring):iv[j] + ring + 1, max(0, iu[j] - ring):iu[j] + ring + 1]; k = np.isfinite(sig[j]); q[k] = sig[j][k][:, None, None]
    return out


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
    """torch dataset over stored battles; new, crowd, fine, signals, looks: the options of the same name"""

    def __init__(self, bases, train=True, new=False, crowd=0.0, fine=False, signals=False, looks=0.0, own=1.0):
        self.fine, self.looks, self.lb, self.own = fine, looks if train else 0, [], own
        self.b, self.z, self.idx, w = bases, [], [], []; self.train, self.cg = train, cell_ground()
        for n, b in enumerate(bases):
            with np.load(b + ".npz") as z: z = {k: z[k] for k in ("off", "tick", "clip", "cam", "tile_i", "gas", "obj", "obj_off", "me", "tiles")}
            if new or signals:
                q = LB.load(b)
                if q is None: raise SystemExit(f"{LB.path(b)} is missing: python -m state_vision.labels {os.path.dirname(b)}")
                q["obj"] = q["obj"].astype(np.float32)   # 1,986 battles: 0.4 GB and as much again for the signals
                if new: z["obj"], z["obj_off"] = q["obj"], q["obj_off"]
                self.lb.append(LB.seen(q) if signals else None)   # without the columns that the pictures do not show
            self.z.append(z); c = z["clip"]; i = np.arange(2, len(c)); i = i[(c[i] == c[i - 2]) & (z["tick"][i] - z["tick"][i - 2] == 2)]
            self.idx += [(n, int(j)) for j in i]
            w += [1 + (z["obj"][z["obj_off"][j]:z["obj_off"][j + 1], 0] == K["enemy_shot"]).any() + (crowd * hard(z["obj"][z["obj_off"][j]:z["obj_off"][j + 1]]) if crowd else 0) for j in i]
        self.w = np.array(w, float)

    def known(self):
        """(len(SIG) + len(OWN),) bool: the signals that the labels show with more than one value"""
        k = lambda a: np.array([len(np.unique(v[np.isfinite(v)])) > 1 for v in a.T]); return np.r_[k(np.concatenate([q["sig"] for q in self.lb])), k(np.concatenate([q["own"] for q in self.lb]))]

    def __len__(self): return len(self.idx)

    def __getitem__(self, q): return self.make(*self.idx[q], np.random.default_rng() if self.train else np.random.default_rng(q))

    def make(self, n, i, rng, get=None):
        """the sample of battle n, frame i; get(j) = a frame's JPEG bytes if they are in memory"""
        import cv2
        cv2.setNumThreads(0); z = self.z[n]; frame = lambda j: cv2.imdecode(np.frombuffer(get(j), np.uint8), cv2.IMREAD_COLOR)[..., ::-1] if get else read(self.b[n], z, j)
        far = [(a, b) for a in (1, 2) for b in (1, 2) if i - a - b >= 0 and z["clip"][i - a - b] == z["clip"][i]]
        a, b = far[rng.integers(len(far))]; fs = [frame(j) for j in (i, i - a, i - a - b)]
        o = z["obj"][z["obj_off"][i]:z["obj_off"][i + 1]]
        if self.looks and rng.random() < self.looks: from state_vision.looks import repaint; fs = repaint(fs, z, (i, i - a, i - a - b), o, rng)
        if self.train: fs = augment(fs, rng)
        heat, reg, m = targets(o, z["me"][i], own=self.own); tile, ph = tile_targets(z, i, self.cg)
        out = np.concatenate(fs, 2).transpose(2, 0, 1), np.array([a, b], np.float32) * TICK_S, heat, np.nan_to_num(reg), m * np.isfinite(reg), tile, ph; ex = {}
        if self.fine: h, r, m = targets(o, z["me"][i], True); ex.update(shot_heat=h, shot_reg=np.where(m > 0, r, np.nan))
        if self.lb and self.lb[n]:
            q = self.lb[n]; k = slice(q["obj_off"][i], q["obj_off"][i + 1]); ex.update(sig=signal_targets(q["obj"][k], q["sig"][k]), own=(q["own"][i] / _scale(LB.OWN)).astype(np.float32))
        return out + (ex,) if ex else out


def hard(o):
    """0, 1 or 2: enemy shots close to each other (1 tile, or the same or next 8 px cell) + a fast one"""
    o = o[(o[:, 0] == K["enemy_shot"]) & ((o[:, LB.L["flag"]].astype(int) & LB.IGNORE) == 0 if o.shape[1] > len(C) else True)]
    if not len(o): return 0
    far = lambda a: np.abs(a[:, None] - a[None]) + 1e9 * np.eye(len(a)); g, c = o[:, [C["gx"], C["gy"]]], np.floor(np.c_[o[:, C["u"]], o[:, C["v"]] + PAD] / ST)
    near = (np.hypot(far(g[:, 0]), far(g[:, 1])) < TILE) | (np.maximum(far(c[:, 0]), far(c[:, 1])) <= 1)
    return int(near.any()) + int((np.hypot(o[:, C["vx"]], o[:, C["vy"]]) > FAST).any())


def signal_loss(raw, y, names, least):
    """mean over the signals of each one's own mean where it is known (y not NaN; at least `least` cells, so that one row does not count like many)"""
    import torch
    import torch.nn.functional as F
    ok = torch.isfinite(y); y = torch.nan_to_num(y); raw = raw.float(); b = torch.tensor([n in BINARY for n in names], device=raw.device).reshape((1, -1) + (1,) * (raw.dim() - 2)); d = [0, *range(2, raw.dim())]
    e = torch.where(b, F.binary_cross_entropy_with_logits(raw, y, reduction="none"), F.smooth_l1_loss(raw, y, reduction="none", beta=.2)) * ok
    return (e.sum(d) / ok.sum(d).clamp(min=least)).mean()


PARTS = ("heat", "reg", "tile", "phase", "shot_heat", "shot_reg", "sig", "own")


def loss(o, gap, heat, reg, m, tile, ph, ex=None):
    """-> sum, its parts: PARTS, those of heads that are not there left out"""
    if ex is not None:
        o = split(o); l, p = loss({k: o[k] for k in PARTS[:4]}, gap, heat, reg, m, tile, ph)
        if "shot_heat" in ex: lh, lr = spots(o["shot_heat"].float(), ex["shot_heat"]), places(o["shot_reg"].float(), ex["shot_reg"].nan_to_num(), ex["shot_reg"].isfinite()); l, p = l + lh + lr, (*p, lh, lr)
        if "sig" in ex: a, b = signal_loss(o["sig"], ex["sig"], LB.SIG, 36), signal_loss(o["own"], ex["own"], LB.OWN, 4); l, p = l + a + b, (*p, a, b)   # 36 cells = 4 objects
        return l, p
    import torch.nn.functional as F
    o = {k: v.float() for k, v in split(o).items()}; lh, lr = spots(o["heat"], heat), places(o["reg"], reg, m)
    lt = F.cross_entropy(o["tile"], tile); lf = F.mse_loss(o["phase"], ph)
    return lh + lr + lt + lf, (lh, lr, lt, lf)


def spots(h, heat):
    """focal loss of heat logits; none where heat < 0"""
    import torch
    import torch.nn.functional as F
    p = torch.sigmoid(h); pos = heat == 1; lp, ln = F.logsigmoid(h), F.logsigmoid(-h); n = pos.sum().clamp(min=1)
    return -(torch.where(pos, (1 - p) ** 2 * lp, (1 - heat) ** 4 * p ** 2 * ln) * (heat >= 0)).sum() / n


def places(o, reg, m):
    """smooth L1 of the regression channels; on the fine grid a pixel of place costs what it costs on the coarse one"""
    import torch
    import torch.nn.functional as F
    w = torch.as_tensor(WR, device=m.device); w = w.repeat(3) if m.shape[1] > NR else w * torch.where(torch.arange(NR, device=w.device) < 4, FINE / ST, 1.0); w = w[None, :, None, None]
    return (F.smooth_l1_loss(o, reg, reduction="none", beta=.2) * m * w).sum() / m[:, ::NR].sum().clamp(min=1)


def parts_of(a):
    """-> training battles, held-out battles, the last left-out ones (--without)"""
    fs = [f for f in names(a.data) if not f.endswith(".lbl")]; out = []
    if a.without:
        bad = set(a.without.split(",")); who = {}; by_look = any(n.endswith("Showdown") for n in bad)
        if by_look: from state_vision.looks import look_of
        for f in fs:
            with np.load(f + ".npz") as z: who[f] = set(str(z["info"][2]).split()) | ({look_of(z["info"])} if by_look else set())
        if bad - set().union(*who.values()): raise SystemExit(f"--without: {sorted(bad - set().union(*who.values()))} are in no battle of {a.data}")
        out = [f for f in fs if who[f] & bad]; fs = [f for f in fs if not who[f] & bad]; print(f"without {a.without}: {len(out)} battles left out", flush=True)
    return fs[:-a.val], fs[-a.val:], out[-a.val:]


def speed(a):
    """images / s of the loader alone, from the disk and not from the page cache"""
    tr = parts_of(a)[0]; ds = frames(a, tr)
    for b in tr:
        with open(b + ".jpgs", "rb") as f: os.posix_fadvise(f.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
    size = sum(os.path.getsize(b + ".jpgs") for b in tr) / 1e9; it = iter(loader(a, ds, 10 ** 6)); t = time.time(); next(it); t0 = time.time(); n = 0
    while time.time() - t0 < a.speed: next(it); n += a.batch
    print(f"loader {a.loader}: {n / (time.time() - t0):.0f} images/s over {time.time() - t0:.0f} s (first batch after {t0 - t:.1f} s; {a.workers} workers, {len(tr)} battles, {size:.1f} GB)", flush=True)


def frames(a, bases, train=True): return Frames(bases, train, a.labels == "new", a.crowd if train else 0, a.fine, a.signals, a.looks, a.me)


def loader(a, ds, steps, seed=0, pin=False):
    from torch.utils.data import DataLoader, WeightedRandomSampler
    kw = dict(batch_size=a.batch, num_workers=a.workers, pin_memory=pin, drop_last=True, persistent_workers=True, prefetch_factor=a.prefetch)
    if a.loader == "blocks": from state_vision.pack import Blocks; return DataLoader(Blocks(ds, seed), **kw)
    return DataLoader(ds, sampler=WeightedRandomSampler(ds.w, steps * a.batch), **kw)


def run(a):
    import torch
    from torch.utils.data import DataLoader
    dev = "cuda" if torch.cuda.is_available() else "cpu"; os.makedirs(a.out, exist_ok=True); last = os.path.join(a.out, "last.pt")
    first = torch.load(a.start, map_location="cpu", weights_only=True)["ema"] if a.start and not os.path.exists(last) else None
    if a.only_signals: a.signals = 1
    if first or os.path.exists(last):   # the heads of the weights stay
        for k, v in heads(first or torch.load(last, map_location="cpu", weights_only=True)["net"]).items(): setattr(a, k, int(v or getattr(a, k)))
    if a.only_signals and not first and not os.path.exists(last): raise SystemExit("--only-signals needs --from CKPT")
    tr, va, out = parts_of(a); ds, dv = frames(a, tr), frames(a, va, False); print(len(tr), "battles", len(ds), "samples; val", len(dv), flush=True)
    with open(os.path.join(a.out, "split.json"), "w") as f: json.dump({"data": os.path.abspath(a.data), "val": [os.path.basename(b) for b in va], "without": [os.path.basename(b) for b in out]}, f)
    net = build(a.base, a.fine, a.signals, a.motion)
    if first: fill(net, first); print("weights of", a.start, flush=True)
    if a.signals: k = ds.known(); net.s.known[:] = torch.tensor(k); print("signals without labels:", " ".join(n for n, q in zip((*LB.SIG, *("own " + n for n in LB.OWN)), k) if not q) or "none", flush=True)
    net = net.to(dev, memory_format=torch.channels_last); ema = {k: v.detach().clone().float() for k, v in net.state_dict().items()}
    old = [p for n, p in net.named_parameters() if n.startswith("b.")]; new = [p for n, p in net.named_parameters() if not n.startswith("b.")]
    if a.only_signals:
        for n, p in net.named_parameters(): p.requires_grad_(n.startswith("s."))
        old, new = [], [p for p in net.parameters() if p.requires_grad]
    opt = torch.optim.AdamW([{"params": old, "lr": a.lr / 3}, {"params": new, "lr": a.lr}], weight_decay=1e-2); step = 0; base = [g["lr"] for g in opt.param_groups]
    if os.path.exists(last):
        s = torch.load(last, map_location=dev, weights_only=True); net.load_state_dict(s["net"]); ema = s["ema"]; opt.load_state_dict(s["opt"]); step = s["step"]; print("from step", step, flush=True)
    dl = loader(a, ds, max(1, a.steps - step), step, dev == "cuda")
    held = {n: DataLoader(d, sampler=np.random.default_rng(0).permutation(len(d))[:a.batch * 20].tolist(), batch_size=a.batch, num_workers=min(2, a.workers), pin_memory=dev == "cuda", drop_last=True)
            for n, d in (("VAL", dv), ("VAL-WITHOUT", frames(a, out, False) if out else ())) if len(d)}
    named = a.fine or a.signals or a.without   # else the log lines are the four parts without names

    def mode():
        net.train()
        if a.only_signals: net.eval(); net.s.train()   # batch norm of the rest stays as it is
    mode()
    amp = lambda: torch.autocast(dev, torch.bfloat16, enabled=not a.no_amp)

    def put(b):
        b = [{k: v.to(dev, non_blocking=True) for k, v in t.items()} if isinstance(t, dict) else torch.as_tensor(t).to(dev, non_blocking=True) for t in b]; x = torch.nn.functional.pad(b[0].float() / 255, (0, 0, PAD, PAD), value=114 / 255)
        return [x.to(memory_format=torch.channels_last)] + b[1:]

    def show(r):
        on = ["all"] + [k for k in PARTS if not (k.startswith("shot") and not a.fine or k in ("sig", "own") and not a.signals)]
        return " ".join((f"{k} {v:.3f}" for k, v in zip(on, r)) if named else (f"{v:.3f}" for v in r))

    def save(): torch.save({"net": net.state_dict(), "ema": ema, "opt": opt.state_dict(), "step": step}, last + ".tmp"); os.replace(last + ".tmp", last)
    t0, s0, tot = time.time(), step, []; stop = t0 + a.hours * 3600
    for b in dl:
        f = float(min(1, (step + 1) / 300) * (.02 + .98 * .5 * (1 + np.cos(np.pi * min(1, step / a.steps)))))
        for g, l in zip(opt.param_groups, base): g["lr"] = l * f
        x, *y = put(b)
        with amp(): o = net(x, y[0])
        l, parts = loss(o, *y); l = parts[-2] + parts[-1] if a.only_signals else l; opt.zero_grad(set_to_none=True); l.backward(); torch.nn.utils.clip_grad_norm_(old + new, 10.0); opt.step(); step += 1
        d = min(.999, step / (step + 200))
        with torch.no_grad():
            for k, v in net.state_dict().items():
                if v.dtype.is_floating_point: ema[k].lerp_(v.float(), 1 - d)
                else: ema[k] = v.clone()
        tot.append(torch.stack([l.detach(), *[p.detach() for p in parts]]))
        if step % a.log == 0:
            r = torch.stack(tot).mean(0).tolist(); tot = []; print(f"step {step} loss " + show(r) + f" | {(step - s0) * a.batch / (time.time() - t0):.0f} img/s", flush=True)
            if not np.isfinite(r[0]): raise SystemExit("loss is not finite")
        if step % a.every == 0 or step >= a.steps or time.time() > stop:
            keep = {k: v.clone() for k, v in net.state_dict().items()}; net.load_state_dict(ema); net.eval()
            for name, vl in held.items():
                r = []
                with torch.no_grad():
                    for b in vl:
                        x, *y = put(b)
                        with amp(): o = net(x, y[0])
                        l, parts = loss(o, *y); r.append(torch.stack([l, *parts]))
                if r: print(f"{name} step {step} " + show(torch.stack(r).mean(0).tolist()), flush=True)
            net.load_state_dict(keep); mode(); save()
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
    q = o.copy(); q[1, 0] = K["me"]; _, r1, m1 = targets(q, (0, 0, 1, 3)); _, r4, m4 = targets(q, (0, 0, 1, 3), own=4.0)   # --me: my place alone, not how many cells count
    assert (r1 == r4).all() and (m4[:, 51, 100] == [1, 1, 4, 4, 0, 0, 1, 1] + [0] * 16).all() and (m4[::8] == m1[::8]).all()
    # repaired labels: drawn place apart from the logic place, an IGNORE row, broken velocity / HP / place
    n = np.zeros((5, len(LB.LCOLS)), np.float32); n[0, :12] = o[0]; n[0, 1:3] = 804, 380; n[0, LB.L["flag"]] = LB.BAD_HP | LB.BAD_PLACE; n[1, :12] = o[1]; n[1, 5] = 7; n[1, LB.L["flag"]] = LB.BAD_VEL
    n[2, :12] = (K["enemy_shot"], 820, 400, 0, 0, 3, 4, 0, 0, 3, 820, 400); n[2, LB.L["flag"]] = LB.IGNORE; n[3, :12] = (K["enemy_shot"], 805, 401, 150, 0, 13, 0, 0, 0, 4, 809, 401); n[4, :12] = (K["mate_shot"], 100, 100, 0, 0, 1, 1, 0, 0, 5, 100, 100)
    h, r, m = targets(n, (0, 0, 1, 3)); assert h[2, 48, 100] == 1 and r[3, 48, 100] == 3 and m[:8, 48, 100].tolist() == [1, 1, 0, 0, 1, 1, 0, 0]
    assert h[7, 51, 102] == -1 and h[7, 51, 100] == 1 and h[7, 51, 104] == -1 and h[7, 51, 105] == 0 and h[8].min() == 0 and h[2].min() == 0   # the shot beside the ignored one is still to be found
    fh, fr, fm = targets(n, (0, 0, 1, 3), True); assert (fh[0] == 1).sum() == 2 and (h[7] == 1).sum() == 1 and fh[0, 102, 200] == fh[0, 102, 201] == 1 and fh[1, 27, 25] == 1   # one 8 px cell, two 4 px cells
    assert fr[:, 102, 201].tolist() == [-.25, -.25, .75, -.25, 13, 0, 0, 0] and fm[:, 102, 200].tolist() == [1, 1, 1, 1, 0, 0, 0, 0] and fh[0, 102, 205] == -1
    sg = np.full((5, len(LB.SIG)), np.nan, np.float32); sg[0, :7] = (6000, 9000, .4, .6, -.8, 1, 0); sg[1:, LB.S["damage"]] = (900, 800, 700, 600); sg[4, LB.S["lob"]] = 1; ow = np.full(len(LB.OWN), np.nan, np.float32); ow[0], ow[5] = .5, 4
    t = signal_targets(n, sg); assert t[1, 48, 100] == 3 and np.isnan(t[LB.S["damage"], 48, 100]) and np.isnan(t[LB.S["damage"], 51, 102]) and t[LB.S["damage"], 13, 13] == np.float32(.6) and np.isfinite(t).sum() < 9 * 20
    # maps that say exactly this cost nothing, and decode gives the rows back; the ignored shot may be there or not
    out = {k: v.copy() for k, v in split(np.zeros((1, sum(OUT.values()), GH, GW), np.float32)).items()}; out["tile"][0, 0] = 20; on = lambda x: np.where(x == 1, 9, -9).astype(np.float32); one = lambda v: torch.tensor(v)[None]
    out.update(heat=on(h)[None], reg=r[None], shot_heat=on(fh)[None], shot_reg=fr[None], sig=np.nan_to_num(t)[None], own=np.nan_to_num(ow / _scale(LB.OWN))[None], known=np.ones(len(LB.SIG) + len(LB.OWN), bool))
    for k in np.flatnonzero([q in BINARY for q in LB.SIG]): out["sig"][0, k] = np.where(t[k] > .5, 9, -9)
    y = [*map(one, (np.zeros(2), h, r, m, tile, np.zeros((4, GH, GW), np.float32))), dict(shot_heat=one(fh), shot_reg=one(np.where(fm > 0, fr, np.nan)), sig=one(t), own=one((ow / _scale(LB.OWN)).astype(np.float32)))]
    f = lambda: loss({k: torch.tensor(v) for k, v in out.items()}, *y); l, q = f(); assert l < .01 and len(q) == len(PARTS), q
    out["heat"][0, 7, 51, 102] = 9; assert f()[0] == l; out["heat"][0, 8, 51, 102] = 9; assert f()[0] > l + 1; out["heat"][0, 8, 51, 102] = -9
    out["own"][0, 0] += 1; out["own"][0, 6] += 1; assert abs(f()[1][-1].item() - .9 / 4 / len(LB.OWN)) < 1e-6; out["own"][0, 0] -= 1   # .9 = smooth L1 of 1; a signal without a label costs nothing
    from state_vision.net import rows
    d = rows({k: torch.tensor(v) for k, v in out.items()}); assert np.allclose(d[:, :4], [[2, 1 / (1 + np.exp(-9)), 804, 380], [7, d[0, 1], 800.5, 400], [7, d[0, 1], 805, 401], [8, d[0, 1], 100, 100]])
    assert np.allclose(d[0, 10:17], (6000, 9000, .4, .6, -.8, 1, 0), atol=1e-3) and abs(d[3, 10 + LB.S["damage"]] - 600) < .1
    assert hard(n) == 2 and hard(n[1:2]) == 0 and hard(n[2:4]) == 1 and hard(o) == 0 and hard(n[[0, 4]]) == 0
    print("train OK")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("data", nargs="?"); ap.add_argument("--out", default="run"); ap.add_argument("--base"); ap.add_argument("--steps", type=int, default=6000)
    ap.add_argument("--batch", type=int, default=16); ap.add_argument("--lr", type=float, default=1e-3); ap.add_argument("--workers", type=int, default=12); ap.add_argument("--val", type=int, default=6, help="battles")
    ap.add_argument("--every", type=int, default=1000); ap.add_argument("--hours", type=float, default=99.0); ap.add_argument("--log", type=int, default=100, help="steps between log lines")
    ap.add_argument("--labels", choices=("old", "new"), default="old"); ap.add_argument("--fine", type=int, default=0); ap.add_argument("--crowd", type=float, default=0.0); ap.add_argument("--signals", type=int, default=0)
    ap.add_argument("--motion", type=int, default=0); ap.add_argument("--me", type=float, default=1.0)
    ap.add_argument("--from", dest="start"); ap.add_argument("--only-signals", type=int, default=0); ap.add_argument("--without"); ap.add_argument("--loader", choices=("random", "blocks"), default="random")
    ap.add_argument("--looks", type=float, default=0.0, help="share of the samples repainted in a made-up map look")
    ap.add_argument("--prefetch", type=int, default=4, help="batches ready per worker"); ap.add_argument("--speed", type=float, default=0.0, help="seconds")
    ap.add_argument("--no-amp", action="store_true"); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    check() if a.check else speed(a) if a.speed else run(a)
