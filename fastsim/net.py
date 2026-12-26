"""The fastsim policy: encoders for me + rays + the tiles around me, enemies, summons, shots, ground areas, boxes, cubes ->
trunk (+ optional GRU) -> move | fire | target | aim offset, value. The target is picked by pointing at an entity or one of 16
fixed directions; the offset (9 steps of 4 degrees) shifts the shot off the computed lead."""
import torch, torch.nn as nn, torch.nn.functional as F

NMOVE, NFIRE, NOFF = 17, 5, 9
READY = (3, 5, 7, 8)      # self columns that open attack, super, gadget, hypercharge


def mlp(i, h, o): return nn.Sequential(nn.Linear(i, h), nn.LayerNorm(h), nn.ReLU(), nn.Linear(h, o), nn.ReLU())


class Net(nn.Module):
    def __init__(self, S, d=256, e=64, gru=0):
        super().__init__()
        self.S = S = {k: int(v) for k, v in S.items()}; self.cfg = dict(d=d, e=e, gru=gru); self.nray = S["NME"] - 242; g = e // 2
        self.me = mlp(self.nray, d, d // 2); self.tiles = nn.Sequential(nn.Linear(242, g * 2), nn.ReLU()); self.en = mlp(S["FE"], e * 2, e); self.un = mlp(S["FU"], g, g); self.pj = mlp(S["FP"], g, g); self.ar = mlp(S["FA"], g, g); self.bx = mlp(S["FB"], g, g); self.cu = mlp(S["FC"], g, g)
        self.trunk = mlp(d // 2 + g * 2 + e * 2 + g * 5, d, d); self.rnn = nn.GRU(d, gru) if gru else None; t = d + gru
        self.pi = nn.Linear(t, NMOVE + NFIRE + NOFF + S["NDIR"]); self.q = nn.Linear(t, e); self.k_en, self.k_un, self.k_bx = nn.Linear(e, e), nn.Linear(g, e), nn.Linear(g, e); self.val = nn.Sequential(nn.Linear(t, d // 2), nn.ReLU(), nn.Linear(d // 2, 1))
        for l in (self.pi, self.q): nn.init.orthogonal_(l.weight, .01); nn.init.zeros_(l.bias)

    def body(self, o):
        S = self.S; B = len(o); o = o.float(); cut = torch.split(o, [self.nray, 242, S["KE"] * S["FE"], S["KU"] * S["FU"], S["KP"] * S["FP"], S["KA"] * S["FA"], S["KB"] * S["FB"], S["KC"] * S["FC"]], 1)
        E, U, P, A, X, C = (c.view(B, S["K" + k], -1) for c, k in zip(cut[2:], "EUPABC")); pool = lambda f, r: f(r) * (r[..., :1] > .5)
        e, u, p, a, x, c = pool(self.en, E), pool(self.un, U), pool(self.pj, P), pool(self.ar, A), pool(self.bx, X), pool(self.cu, C)
        h = self.trunk(torch.cat([self.me(cut[0]), self.tiles(cut[1]), e.amax(1), e.sum(1) / 3, u.amax(1), p.amax(1), a.amax(1), x.amax(1), c.amax(1)], 1))
        ready = cut[0][:, list(READY)] > .5; keys = torch.cat([self.k_en(e), self.k_un(u), self.k_bx(x)], 1); here = torch.cat([E[..., 0], U[..., 0], X[..., 0]], 1) > .5; return h, ready, keys, here

    def heads(self, h, ready, keys, here):
        S = self.S; mv, fi, of, dr = torch.split(self.pi(h), [NMOVE, NFIRE, NOFF, S["NDIR"]], 1); t = (keys * self.q(h)[:, None]).sum(-1) / 8
        fi = fi.masked_fill(torch.cat([torch.zeros_like(ready[:, :1]), ~ready], 1), -1e4); return (mv, fi, torch.cat([t.masked_fill(~here, -1e4), dr - 1.5], 1), of), self.val(h)[:, 0]

    def forward(self, o, h=None):
        """o (B, NOBS), h (1, B, gru) -> logits, value, next h (one step)"""
        z, *r = self.body(o)
        if self.rnn is not None: y, h = self.rnn(z[None], h); z = torch.cat([z, y[0]], 1)
        lg, v = self.heads(z, *r); return lg, v, h

    def seq(self, o, h, start):
        """o (T, B, NOBS), h (1, B, gru) at step 0, start (T, B): a battle began at this step -> logits, value over T * B rows"""
        T, B = o.shape[:2]; z, *r = self.body(o.flatten(0, 1))
        if self.rnn is not None:
            z = z.view(T, B, -1); ys = []; cuts = [0] + [t for t in range(1, T) if bool(start[t].any())] + [T]
            for a, b in zip(cuts, cuts[1:]): h = h * (~start[a])[None, :, None]; y, h = self.rnn(z[a:b], h); ys.append(y)
            z = torch.cat([z, torch.cat(ys)], -1).flatten(0, 1)
        return self.heads(z, *r)


def logp_ent(lg, a):
    """log-prob and entropy; target and offset count only when the row fires an aimed shot"""
    lp, en = [], []
    for k, l in enumerate(lg):
        l = F.log_softmax(l.float(), 1); lp.append(l.gather(1, a[:, k:k + 1])[:, 0]); en.append(-(l.exp() * l.clamp_min(-50)).sum(1))
    f = ((a[:, 1] > 0) & (a[:, 1] < 4)).float(); pf = F.softmax(lg[1].float(), 1)[:, 1:4].sum(1)
    return lp[0] + lp[1] + f * (lp[2] + lp[3]), en[0] + en[1] + pf * (en[2] + en[3])


@torch.no_grad()
def act(net, o, h=None, greedy=False):
    """-> (actions (B, 4), their log-prob, value), next h"""
    lg, v, h = net(o, h); a = torch.stack([(l if greedy else l.float() - torch.log(-torch.log(torch.rand_like(l, dtype=torch.float32).clamp(1e-9, 1 - 1e-7)))).argmax(1) for l in lg], 1)
    return (a, logp_ent(lg, a)[0], v.float()), h


def save(net, path, **kw): torch.save({"net": {k.replace("_orig_mod.", ""): v for k, v in net.state_dict().items()}, "S": net.S, "cfg": net.cfg, **kw}, path)


def load(path, dev="cpu"):
    """a checkpoint -> (net, dict)"""
    ck = torch.load(path, map_location=dev, weights_only=False); net = Net(ck["S"], **ck["cfg"]).to(dev); net.load_state_dict(ck["net"]); return net, ck
