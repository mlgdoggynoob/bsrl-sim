"""The state network: the last 3 frames -> what is where on the ground, in one pass.

    python -m state_vision.net                                  # self-check (CPU)
    python -m state_vision.net CKPT --export OUT.onnx [--fp16] [--thr ...]  # uint8 frames in, dense maps out
    python -m state_vision.net --bench A.onnx [B.onnx ...]      # ms from frames to rows of each file, against LIMIT_MS

Backbone and neck of a YOLO26s detector (layers 0..16, stride 8), its first convolution widened to 9 channels (newest frame
first; the detector's weights on the newest, zeros on the others), one small head. GRID cells of 8 x 8 px, channels OUT:
  heat (11)  logit per data.CLASSES at the cell of the drawn point
  reg (3 groups x 8)  per GROUP of classes: du, dv from the cell centre to the drawn point | du, dv to its place on the
              ground (cells) | velocity vx, vy (tiles / s) | HP fraction | ammo (group 0, `me`) or radius (group 2, tiles)
  tile (18)  obs_v5.SEG class of the ground under the cell | phase (4) sin, cos of 2 pi x / tile, 2 pi y / tile there
`gap` (B, 2): seconds from the newest frame to the one before, and from that one to the oldest.
Three more parts, all off by default (build(fine=, signals=, motion=); a checkpoint says by its keys which it has):
  fine      enemy and mate shots on a grid of FINE px cells: shot_heat (2) logits in the order SHOTS, shot_reg (8) = the shot
            channels of reg with du, dv in cells of FINE px. The coarse heat of the shots is then not used.
  signals   sig (len(SIG)) a map per signal of labels.py, read at an object's 8 px cell; own (len(OWN)) one vector per frame.
            The raw outputs are scaled (SCALE) and logits (BINARY); units() turns them into the units of labels.py.
            A signal that the training labels never showed (or only ever with one value) is NaN in decode's rows and in the export.
  motion    a small path of its own from the frame differences into the stride 8 features of the backbone, so that every later layer
            sees movement. Without it the older frames start at weight zero in the detector's first layer and are learned late.
decode() turns one frame's maps into rows; it needs numpy only."""
import argparse
import numpy as np
from state_vision.data import CLASSES, H, W, to_ground
from state_vision.labels import OWN, S, SIG

ST, GH, GW, PAD = 8, 92, 160, 8            # stride, grid, grey rows above and below 720 (as det_v8)
GROUP = np.array([0, 0, 0, 0, 0, 0, 2, 1, 1, 2, 2])   # characters + boxes | shots | things on the ground
NC, NR, NT = len(CLASSES), 8, 18
OUT = {"heat": NC, "reg": 3 * NR, "tile": NT, "phase": 4}
ROW = ("cls", "score", "u", "v", "x", "y", "vx", "vy", "hp", "extra")   # x, y world units from the camera anchor
SHOTS, FINE = (7, 8), 4                    # enemy_shot, mate_shot; px of a cell on the fine grid
HEADS = ("f.", "s.", "m.")                 # weights of the optional parts
BINARY = ("windup", "stun", "slow", "fast", "silence", "shield", "immune", "lob", "hurts", "slows", "heals", "trap", "moves", "shoots", "hyper_on", "gadget_ready")
SCALE = {"hp_abs": 3000, "hp_max": 3000, "damage": 1000, "land_dx": 3, "land_dy": 3, "left": 3, "gadget_uses": 3, "gadget_cd": 10}   # about the size of a usual value; 1 for the others
APPLIES = np.array([[c in ((0, 1, 2, 3, 4, 5) if i < 2 else (0, 1, 2) if i < S["lob"] else SHOTS if i < S["hurts"] else (9, 10) if i < S["moves"] else (3, 4))
                     for i in range(len(SIG))] for c in range(NC)])   # (class, signal): the others are NaN in decode's rows
BUTTONS = (slice(104, 184), slice(220, 320))   # the lower right of the picture (u >= 880, v >= 408) in stride 4 cells: super, gadget, hypercharge
LIMIT_MS = 8.0                             # frames to rows, median, on the owner's card (VISION_PLAN.md)


def build(base=None, fine=False, signals=False, motion=False):
    """StateNet; base = a detector .pt to start from"""
    import torch
    from torch import nn
    from ultralytics.nn.modules import Conv
    from ultralytics.nn.tasks import DetectionModel

    class StateNet(nn.Module):
        def __init__(self):
            super().__init__()
            if base:
                from ultralytics import YOLO
                det = YOLO(base).model.float()
            else: det = DetectionModel("yolo26s.yaml", ch=3, nc=29, verbose=False)
            self.b = nn.ModuleList(list(det.model)[:17]); old = self.b[0].conv
            new = nn.Conv2d(9, old.out_channels, old.kernel_size, old.stride, old.padding, bias=False)
            with torch.no_grad(): new.weight.zero_(); new.weight[:, :3] = old.weight
            self.b[0].conv = new
            self.p2 = Conv(self.b[2].cv2.conv.out_channels, 64, 3, 2)   # stride 4: small shots
            self.t = nn.Sequential(Conv(self.b[16].cv2.conv.out_channels + 64 + 2, 160, 3), Conv(160, 160, 3))
            self.o = nn.Conv2d(160, sum(OUT.values()), 1)
            with torch.no_grad(): self.o.bias.zero_(); self.o.bias[:NC] = -5.0
            c2 = self.b[2].cv2.conv.out_channels   # stride 4 features
            if fine:
                self.f = nn.ModuleDict(dict(t=Conv(160, 32, 1), p=Conv(c2, 32, 1), o=nn.Sequential(Conv(64, 48, 3), nn.Conv2d(48, len(SHOTS) + NR, 1))))
                with torch.no_grad(): self.f["o"][1].bias.zero_(); self.f["o"][1].bias[:len(SHOTS)] = -5.0
            if signals:   # its own way from stride 4, so that it can learn small marks on top of a frozen network
                self.s = nn.ModuleDict(dict(p=Conv(c2, 48, 3, 2), h=Conv(160 + 48, 96, 3), o=nn.Conv2d(96, len(SIG), 1),
                    b=nn.Sequential(Conv(c2, 32, 3, 2), Conv(32, 16, 3, 2), nn.Flatten(), nn.Linear(16 * 20 * 25, 64), nn.SiLU()),   # flat: a button has a fixed place
                    w=nn.Sequential(nn.Linear(96 + 64, 64), nn.SiLU(), nn.Linear(64, len(OWN)))))
                self.s.register_buffer("known", torch.zeros(len(SIG) + len(OWN), dtype=torch.bool))   # train.py: the signals that its labels have
            if motion:   # ends in zeros: a network that gets it later starts as it was
                self.m = nn.Sequential(Conv(9, 32, 3, 2), Conv(32, 64, 3, 2), Conv(64, 96, 3, 2), Conv(96, 96, 3), nn.Conv2d(96, self.b[4].cv2.conv.out_channels, 1))
                with torch.no_grad(): self.m[-1].weight.zero_(); self.m[-1].bias.zero_()
            for p in self.parameters(): p.requires_grad_(True)   # a loaded detector comes frozen

        def forward(self, x, gap):
            """x (B, 9, 736, 1280) in 0..1, gap (B, 2) -> (B, sum(OUT), GH, GW), or with more heads a dict of split's parts and theirs"""
            y = []; d = self.m(torch.cat([x[:, :3] - x[:, 3:6], x[:, 3:6] - x[:, 6:], x[:, :3]], 1)) if motion else None
            for i, l in enumerate(self.b):
                x = l(x if l.f == -1 else [x if j == -1 else y[j] for j in l.f])
                if motion and i == 4: x = x + d
                y.append(x)
            g = (gap * 10)[:, :, None, None].expand(-1, -1, GH, GW)
            t = self.t(torch.cat([x, self.p2(y[2]), g.to(x.dtype)], 1)); o = self.o(t)
            if not (fine or signals): return o
            o = split(o)
            if fine:
                k = self.f["o"](torch.cat([nn.functional.interpolate(self.f["t"](t), scale_factor=2), self.f["p"](y[2])], 1))
                o["shot_heat"], o["shot_reg"] = k[:, :len(SHOTS)], k[:, len(SHOTS):]
            if signals:
                h = self.s["h"](torch.cat([t, self.s["p"](y[2])], 1)); o["sig"] = self.s["o"](h)
                a = torch.softmax(2 * o["heat"][:, 0].detach().float().flatten(1), 1).to(h.dtype)   # where I stand: nearly all weight on the best cells of `me`
                o["known"] = self.s.known; o["own"] = self.s["w"](torch.cat([(h.flatten(2) * a[:, None]).sum(2), self.s["b"](y[2][:, :, BUTTONS[0], BUTTONS[1]])], 1))
            return o
    return StateNet()


def heads(sd):
    """build()'s arguments for the heads that weights have"""
    return dict(fine=any(k.startswith("f.") for k in sd), signals=any(k.startswith("s.") for k in sd), motion=any(k.startswith("m.") for k in sd))


def fill(net, sd):
    """weights into a net that may have more heads than they do; those keep their fresh start"""
    miss, extra = net.load_state_dict(sd, strict=False); miss = [k for k in miss if not k.startswith(HEADS)]
    if miss or extra: raise ValueError(f"weights do not fit: {len(miss)} missing {miss[:3]}, {len(extra)} not in this network {extra[:3]}")
    return net


def restore(path, key="ema"):
    """a checkpoint of train.py -> the network with the heads it has"""
    import torch
    sd = torch.load(path, map_location="cpu", weights_only=True)[key]; return fill(build(**heads(sd)), sd)


def split(o, axis=1):
    if isinstance(o, dict): return o
    i = np.cumsum([0] + list(OUT.values()))
    return {k: o[(slice(None),) * axis + (slice(a, b),)] for k, a, b in zip(OUT, i[:-1], i[1:])}


_GROUND = {}


def _params():
    if "P" not in _GROUND:
        import proj
        _GROUND["P"] = proj.load_params()
    return _GROUND["P"]


def cell_px():
    """pixel (stored frame, 1280 x 720) of the cell centres: u (GH, GW), v"""
    v, u = np.mgrid[:GH, :GW]
    return (u + .5) * ST, (v + .5) * ST - PAD


def units(names, raw, known):
    """raw outputs of the signal heads, columns `names` on axis 1 -> the units of labels.py, NaN where not known (len(names),)"""
    import torch
    out = []
    for i, n in enumerate(names):
        v = raw[:, i]
        if n in BINARY: v = torch.sigmoid(v)
        elif n in ("super", "hyper_charge"): v = v.clamp(0, 1)
        elif n in ("face_x", "face_y"): v = v / torch.sqrt(raw[:, names.index("face_x")] ** 2 + raw[:, names.index("face_y")] ** 2 + 1e-6)
        else: v = (v if n in ("land_dx", "land_dy") else v.clamp(min=0)) * SCALE.get(n, 1)
        out.append(v)
    return torch.where(known.reshape((1, -1) + (1,) * (raw.dim() - 2)), torch.stack(out, 1), torch.nan)


def peaks(heat, thr):
    """cells over their class's threshold that are the highest of their 3 x 3 -> class, y, x"""
    c, y, x = np.nonzero(heat > np.log(thr / (1 - thr))[:, None, None])
    if len(c):
        h = np.pad(heat, ((0, 0), (1, 1), (1, 1)), constant_values=-99.)
        near = np.stack([h[c, y + 1 + a, x + 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)]).max(0)
        k = heat[c, y, x] >= near; c, y, x = c[k], y[k], x[k]
    return c, y, x


def _rows(c, s, r, y, x, st):
    s, r = s.astype(np.float64), r.astype(np.float64); u, v = (x + .5) * st, (y + .5) * st - PAD
    gx, gy = to_ground(u + r[:, 2] * st, v + r[:, 3] * st, (0.0, 0.0), _params())
    return np.stack([c, 1 / (1 + np.exp(-s)), u + r[:, 0] * st, v + r[:, 1] * st, gx, gy, r[:, 4], r[:, 5], np.clip(r[:, 6], 0, 1), r[:, 7]], 1)


def decode(heat, reg, thr=.3, shot=None, sig=None):
    """one frame: heat (NC, GH, GW) logits with only the 3 x 3 peaks kept (export) or raw, reg (24, GH, GW) -> rows ROW
    shot = (shot_heat, shot_reg) of the fine head: the shots come from there. sig (len(SIG), GH, GW) in units: rows ROW + SIG"""
    thr = np.broadcast_to(np.asarray(thr, np.float32), NC); c, y, x = peaks(heat, thr)
    if shot is not None: k = ~np.isin(c, SHOTS); c, y, x = c[k], y[k], x[k]
    d = _rows(c, heat[c, y, x], reg.reshape(3, NR, GH, GW)[GROUP[c], :, y, x], y, x, ST)
    if shot is not None:
        n, b, a = peaks(shot[0], thr[list(SHOTS)]); k = np.array(SHOTS)[n]
        d = np.concatenate([d, _rows(k, shot[0][n, b, a], shot[1][:, b, a].T, b, a, FINE)])
        c, y, x = np.concatenate([c, k]), np.concatenate([y, b * FINE // ST]), np.concatenate([x, a * FINE // ST])
    return d if sig is None else np.concatenate([d, np.where(APPLIES[c], sig[:, y, x].T, np.nan)], 1)


def rows(o, thr=.3, i=0):
    """the network's raw output (as split gives it), frame i of the batch -> decode's rows"""
    n = {k: v[i].float().cpu().numpy() for k, v in o.items() if k not in ("sig", "own", "known")}
    return decode(n["heat"], n["reg"], thr, (n["shot_heat"], n["shot_reg"]) if "shot_heat" in n else None,
                  units(SIG, o["sig"][i:i + 1].float(), o["known"][:len(SIG)])[0].cpu().numpy() if "sig" in o else None)


def exporter(net):
    """the net as the bot runs it: frames (3, 720, 1280, 3) uint8 RGB newest first, gap (2,) seconds -> heat, reg, tile ids, phase
    [, shot_heat (2, 184, 320), shot_reg (8, 184, 320)] [, sig (len(SIG), 92, 160), own (len(OWN),), both in the units of labels.py]"""
    import torch
    from torch import nn
    from ultralytics.utils.torch_utils import fuse_conv_and_bn
    from ultralytics.nn.modules import Conv
    net = net.eval()
    for m in net.modules():
        if isinstance(m, Conv) and hasattr(m, "bn"): m.conv = fuse_conv_and_bn(m.conv, m.bn); del m.bn; m.forward = m.forward_fuse

    class E(nn.Module):
        def __init__(self): super().__init__(); self.net = net

        def forward(self, frames, gap):
            x = frames.permute(0, 3, 1, 2).to(self.net.o.weight.dtype) / 255
            x = nn.functional.pad(x, (0, 0, PAD, PAD), value=114 / 255).reshape(1, 9, H + 2 * PAD, W)
            o = split(self.net(x, gap[None].to(x.dtype)))
            r = o["heat"][0].float(), o["reg"][0].float(), o["tile"][0].argmax(0).to(torch.uint8), o["phase"][0].float()
            if "shot_heat" in o: r += o["shot_heat"][0].float(), o["shot_reg"][0].float()
            return r + (units(SIG, o["sig"].float(), o["known"][:len(SIG)])[0], units(OWN, o["own"].float(), o["known"][len(SIG):])[0]) if "sig" in o else r
    return E()


def export(net, path, fp16=False, thr=(.3,)):
    """thr: one score threshold, or one per class; it and the camera go into the metadata, so the bot needs no copy of them"""
    import json, torch
    has = heads(net.state_dict()); more = ["shot_heat", "shot_reg"] * has["fine"] + ["sig", "own"] * has["signals"]
    e = exporter(net); dev = "cuda" if fp16 and torch.cuda.is_available() else "cpu"
    e = (e.half() if fp16 else e).to(dev)
    torch.onnx.export(e, (torch.zeros(3, H, W, 3, dtype=torch.uint8, device=dev), torch.full((2,), .05, device=dev)), path, opset_version=17,
                      input_names=["frames", "gap"], output_names=["heat", "reg", "tile", "phase"] + more, dynamo=False)
    import onnx
    m = onnx.load(path); onnx.helper.set_model_props(m, {"classes": ",".join(CLASSES), "input": "3x720x1280x3 uint8 RGB newest first",
        "thr": json.dumps(np.broadcast_to(np.asarray(thr, float), NC).tolist()), "proj": json.dumps({k: float(_params()[k]) for k in ("u0", "v0", "Fx", "Fy", "D", "th", "ox", "oy")}),
        **({"shot_st": str(FINE)} if has["fine"] else {}), **({"sig": ",".join(SIG), "own": ",".join(OWN)} if has["signals"] else {})}); onnx.save(m, path)


def bench(paths, n=300, warm=30):
    """ms from three frames in memory to rows, median and 95 %, of exported files; -> all within LIMIT_MS. PATH.json keeps the numbers"""
    import json, time
    import torch, onnxruntime as ort   # torch first: its CUDA libraries serve onnxruntime too
    if hasattr(ort, "preload_dlls"): ort.preload_dlls()
    use = [p for p in ("CUDAExecutionProvider", "DmlExecutionProvider", "CPUExecutionProvider") if p in ort.get_available_providers()]; ok = True
    fs = list(np.random.default_rng(0).integers(0, 255, (3, H, W, 3), np.uint8)); gap = np.full(2, .05, np.float32)
    for p in paths:
        s = ort.InferenceSession(p, providers=use); prov = s.get_providers()[0]; m = s.get_modelmeta().custom_metadata_map; thr = np.array(json.loads(m["thr"])); t = []
        names = [o.name for o in s.get_outputs()]
        for _ in range(n + warm if prov != "CPUExecutionProvider" else 12):
            a = time.perf_counter(); o = dict(zip(names, s.run(None, {"frames": np.stack(fs), "gap": gap})))
            decode(o["heat"], o["reg"], thr, (o["shot_heat"], o["shot_reg"]) if "shot_heat" in o else None, o.get("sig")); t.append(1000 * (time.perf_counter() - a))
        t = t[warm:] if len(t) > warm else t[2:]; p50, p95 = np.percentile(t, (50, 95)); gpu = prov != "CPUExecutionProvider"; ok &= bool(p50 <= LIMIT_MS) or not gpu
        with open(p + ".json", "w") as f: json.dump({"p50": p50, "p95": p95, "provider": prov}, f)
        print(f"{p}: {p50:.2f} ms median, {p95:.2f} ms 95 % on {prov}: " + ((f"within {LIMIT_MS:g} ms" if p50 <= LIMIT_MS else f"OVER {LIMIT_MS:g} ms") if gpu else "no GPU provider here, says nothing about the limit"), flush=True)
    return ok


def check():
    import torch
    n = build(); o = n(torch.zeros(1, 9, 736, 1280), torch.full((1, 2), .05)); assert o.shape == (1, sum(OUT.values()), GH, GW)
    heat = np.full((NC, GH, GW), -9.0); reg = np.zeros((24, GH, GW)); heat[7, 40, 100] = 2; heat[7, 40, 101] = 1
    reg[8:16, 40, 100] = [.25, 0, .5, 1, 3, -4, 0, 0]
    r = decode(heat, reg); assert len(r) == 1 and tuple(r[0, 2:4]) == (100.75 * 8, 40.5 * 8 - 8) and tuple(r[0, 6:8]) == (3, -4)
    g = to_ground(101 * 8, 41.5 * 8 - 8, (0, 0), _params()); assert np.allclose(r[0, 4:6], g)
    n0 = {k: v.clone() for k, v in n.state_dict().items()}; n.eval(); x = torch.randint(0, 255, (3, H, W, 3), dtype=torch.uint8); gap = torch.full((2,), .05)
    with torch.no_grad():
        full = torch.full((1, 9, 736, 1280), 114 / 255); full[0, :, 8:-8] = x.permute(0, 3, 1, 2).reshape(9, H, W) / 255
        a = split(n(full, gap[None])); b = exporter(n)(x, gap)
    assert (a["reg"][0] - b[1]).abs().max() < 1e-3 and (a["tile"][0].argmax(0) == b[2]).float().mean() > .999
    # the fine head: two shots in one 8 px cell are two rows, each with its own place, and the coarse shot heat is not read
    sh, sr = np.full((2, 2 * GH, 2 * GW), -9.0), np.zeros((NR, 2 * GH, 2 * GW)); sh[0, 80, 200] = 2; sh[0, 80, 202] = 1; sh[1, 80, 200] = 3
    sr[:, 80, 200] = [.25, 0, .5, 1, 3, -4, 0, 0]; sg = np.zeros((len(SIG), GH, GW)); sg[S["damage"], 40, 100] = 700; sg[S["damage"], 40, 101] = 800
    r = decode(heat, reg, .3, (sh, sr), sg); assert r[:, 0].tolist() == [7, 7, 8] and tuple(r[0, 2:4]) == (200.75 * 4, 80.5 * 4 - 8) and tuple(r[0, 6:8]) == (3, -4)
    assert np.allclose(r[0, 4:6], to_ground(201 * 4, 81.5 * 4 - 8, (0, 0), _params())) and r[:, 10 + S["damage"]].tolist() == [700, 800, 700] and np.isnan(r[:, 10 + S["hp_abs"]]).all()
    # old weights fit a network with more heads, and give the same places there
    m = fill(build(fine=True, signals=True), n0).eval(); m.s.known[S["super"]] = True; size = sum(p.numel() for p in m.parameters())
    with torch.no_grad(): c = m(full, gap[None]); d = exporter(m)(x, gap)
    assert all(torch.equal(c[k], a[k]) for k in a) and heads(m.state_dict()) == dict(fine=True, signals=True, motion=False) and c["shot_heat"].shape == (1, 2, 184, 320) and [tuple(t.shape) for t in d[4:]] == [(2, 184, 320), (8, 184, 320), (len(SIG), GH, GW), (len(OWN),)]
    assert torch.isfinite(d[6]).all((1, 2)).nonzero().flatten().tolist() == [S["super"]] and torch.isnan(d[7]).all()   # an output that nothing trained says so
    u = units(SIG, torch.tensor([[1.0, 2, 1.5, 3, -4] + [0] * 8 + [-1] * 12]), torch.arange(len(SIG)) != S["heals"]).numpy()[0]; assert np.flatnonzero(np.isnan(u)).tolist() == [S["heals"]]
    assert np.allclose([u[S[k]] for k in ("hp_abs", "hp_max", "super", "face_x", "face_y", "stun", "land_dx", "damage", "left")], (3000, 6000, 1, .6, -.8, .5, -3, 0, 0), atol=1e-3)
    # the motion path: old weights give the same places until it has learned something, then only movement in it changes them
    m = fill(build(motion=True), n0).eval(); y = full.roll(9, 3); y[:, :3] = full[:, :3]; g = gap[None]
    with torch.no_grad():
        c = split(m(full, g)); assert all(torch.equal(c[k], a[k]) for k in a) and heads(m.state_dict()) == dict(fine=False, signals=False, motion=True)
        m.m[-1].weight.normal_(0, .1); assert (split(m(y, g))["reg"] - split(n(y, g))["reg"]).abs().max() > 0; k = exporter(m)(x, gap); assert len(k) == 4 and torch.isfinite(k[1]).all()
    m = fill(build(fine=True, signals=True), n0)
    try: fill(build(), m.state_dict()); raise SystemExit("weights with more heads than the network must be refused")
    except ValueError: pass
    print("net OK:", sum(v.numel() for k, v in n0.items() if v.dtype.is_floating_point and "running" not in k), "parameters,", size, "with both heads")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("ckpt", nargs="?"); ap.add_argument("--export"); ap.add_argument("--fp16", action="store_true"); ap.add_argument("--thr", nargs="*", default=[.3], help="numbers, or a file of tune.py"); ap.add_argument("--bench", nargs="+"); a = ap.parse_args()
    if a.export:
        if len(a.thr) == 1 and str(a.thr[0]).endswith(".txt"):
            with open(a.thr[0]) as f: a.thr = f.read().split()
        export(restore(a.ckpt), a.export, a.fp16, [float(t) for t in a.thr])
    elif a.bench: bench(a.bench)
    else: check()
