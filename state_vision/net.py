"""The state network: the last 3 frames -> what is where on the ground, in one pass.

    python -m state_vision.net                                  # self-check (CPU)
    python -m state_vision.net CKPT --export OUT.onnx [--fp16] [--thr ...]  # uint8 frames in, dense maps out

Backbone and neck of a YOLO26s detector (layers 0..16, stride 8), its first convolution widened to 9 channels (newest frame
first; the detector's weights on the newest, zeros on the others), one small head. GRID cells of 8 x 8 px, channels OUT:
  heat (11)  logit per data.CLASSES at the cell of the drawn point
  reg (3 groups x 8)  per GROUP of classes: du, dv from the cell centre to the drawn point | du, dv to its place on the
              ground (cells) | velocity vx, vy (tiles / s) | HP fraction | ammo (group 0, `me`) or radius (group 2, tiles)
  tile (18)  obs_v5.SEG class of the ground under the cell | phase (4) sin, cos of 2 pi x / tile, 2 pi y / tile there
`gap` (B, 2): seconds from the newest frame to the one before, and from that one to the oldest.
decode() turns one frame's maps into rows; it needs numpy only."""
import argparse
import numpy as np
from state_vision.data import CLASSES, H, W, to_ground

ST, GH, GW, PAD = 8, 92, 160, 8            # stride, grid, grey rows above and below 720 (as det_v8)
GROUP = np.array([0, 0, 0, 0, 0, 0, 2, 1, 1, 2, 2])   # characters + boxes | shots | things on the ground
NC, NR, NT = len(CLASSES), 8, 18
OUT = {"heat": NC, "reg": 3 * NR, "tile": NT, "phase": 4}
ROW = ("cls", "score", "u", "v", "x", "y", "vx", "vy", "hp", "extra")   # x, y world units from the camera anchor


def build(base=None):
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
            for p in self.parameters(): p.requires_grad_(True)   # a loaded detector comes frozen

        def forward(self, x, gap):
            """x (B, 9, 736, 1280) in 0..1, gap (B, 2) -> (B, sum(OUT), GH, GW)"""
            y = []
            for l in self.b:
                x = l(x if l.f == -1 else [x if j == -1 else y[j] for j in l.f]); y.append(x)
            g = (gap * 10)[:, :, None, None].expand(-1, -1, GH, GW)
            return self.o(self.t(torch.cat([x, self.p2(y[2]), g.to(x.dtype)], 1)))
    return StateNet()


def split(o, axis=1):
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


def decode(heat, reg, thr=.3):
    """one frame: heat (NC, GH, GW) logits with only the 3 x 3 peaks kept (export) or raw, reg (24, GH, GW) -> rows ROW"""
    thr = np.broadcast_to(np.asarray(thr, np.float32), NC); lt = np.log(thr / (1 - thr))
    c, y, x = np.nonzero(heat > lt[:, None, None])
    if len(c):   # 3 x 3 peaks
        h = np.pad(heat, ((0, 0), (1, 1), (1, 1)), constant_values=-99.)
        near = np.stack([h[c, y + 1 + a, x + 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)]).max(0)
        k = heat[c, y, x] >= near; c, y, x = c[k], y[k], x[k]
    s = heat[c, y, x].astype(np.float64); r = reg.reshape(3, NR, GH, GW)[GROUP[c], :, y, x].astype(np.float64)
    u, v = (x + .5) * ST, (y + .5) * ST - PAD
    gx, gy = to_ground(u + r[:, 2] * ST, v + r[:, 3] * ST, (0.0, 0.0), _params())
    return np.stack([c, 1 / (1 + np.exp(-s)), u + r[:, 0] * ST, v + r[:, 1] * ST, gx, gy, r[:, 4], r[:, 5], np.clip(r[:, 6], 0, 1), r[:, 7]], 1)


def exporter(net):
    """the net as the bot runs it: frames (3, 720, 1280, 3) uint8 RGB newest first, gap (2,) seconds -> heat, reg, tile ids, phase"""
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
            return o["heat"][0].float(), o["reg"][0].float(), o["tile"][0].argmax(0).to(torch.uint8), o["phase"][0].float()
    return E()


def export(net, path, fp16=False, thr=(.3,)):
    """thr: one score threshold, or one per class; it and the camera go into the metadata, so the bot needs no copy of them"""
    import json, torch
    e = exporter(net); dev = "cuda" if fp16 and torch.cuda.is_available() else "cpu"
    e = (e.half() if fp16 else e).to(dev)
    torch.onnx.export(e, (torch.zeros(3, H, W, 3, dtype=torch.uint8, device=dev), torch.full((2,), .05, device=dev)), path, opset_version=17,
                      input_names=["frames", "gap"], output_names=["heat", "reg", "tile", "phase"], dynamo=False)
    import onnx
    m = onnx.load(path); onnx.helper.set_model_props(m, {"classes": ",".join(CLASSES), "input": "3x720x1280x3 uint8 RGB newest first",
        "thr": json.dumps(np.broadcast_to(np.asarray(thr, float), NC).tolist()), "proj": json.dumps({k: float(_params()[k]) for k in ("u0", "v0", "Fx", "Fy", "D", "th", "ox", "oy")})}); onnx.save(m, path)


def check():
    import torch
    n = build(); o = n(torch.zeros(1, 9, 736, 1280), torch.full((1, 2), .05)); assert o.shape == (1, sum(OUT.values()), GH, GW)
    heat = np.full((NC, GH, GW), -9.0); reg = np.zeros((24, GH, GW)); heat[7, 40, 100] = 2; heat[7, 40, 101] = 1
    reg[8:16, 40, 100] = [.25, 0, .5, 1, 3, -4, 0, 0]
    r = decode(heat, reg); assert len(r) == 1 and tuple(r[0, 2:4]) == (100.75 * 8, 40.5 * 8 - 8) and tuple(r[0, 6:8]) == (3, -4)
    g = to_ground(101 * 8, 41.5 * 8 - 8, (0, 0), _params()); assert np.allclose(r[0, 4:6], g)
    n.eval(); x = torch.randint(0, 255, (3, H, W, 3), dtype=torch.uint8); gap = torch.full((2,), .05)
    with torch.no_grad():
        full = torch.full((1, 9, 736, 1280), 114 / 255); full[0, :, 8:-8] = x.permute(0, 3, 1, 2).reshape(9, H, W) / 255
        a = split(n(full, gap[None])); b = exporter(n)(x, gap)
    assert (a["reg"][0] - b[1]).abs().max() < 1e-3 and (a["tile"][0].argmax(0) == b[2]).float().mean() > .999
    print("net OK:", sum(p.numel() for p in n.parameters()), "parameters")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("ckpt", nargs="?"); ap.add_argument("--export"); ap.add_argument("--fp16", action="store_true"); ap.add_argument("--thr", type=float, nargs="*", default=[.3]); a = ap.parse_args()
    if a.export:
        import torch
        n = build(); n.load_state_dict(torch.load(a.ckpt, map_location="cpu", weights_only=True)["ema"]); export(n, a.export, a.fp16, a.thr)
    else: check()
