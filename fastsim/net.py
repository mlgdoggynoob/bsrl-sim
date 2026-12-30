"""The fastsim policy: encoders for me + rays + the tiles around me, enemies, summons, shots, ground areas, boxes, cubes, the orders
on their way -> trunk (+ optional GRU) -> move | fire | target | aim offset, value. A move is scored by the trunk and by what it leads
to (its row of the observation: how near a shot will pass, how far the way is free, bush, gas, the nearest enemy). The value function also
reads the truth about everyone (the end of a training observation); the policy never does, so an export has no such input. The target is picked by pointing at an entity or one of 16
fixed directions, scored separately for the attack, the super and the gadget (Piper shoots at a target and jumps away from it);
the offset (9 steps of 4 degrees) shifts the shot off the computed lead.
Size: d = the trunk's width, e = an entity's, deep = residual blocks behind the trunk (0: none). With habits (S["FH"] > 0, fastsim.habits) an enemy's row goes on
with what he did so far in this battle."""
import math
import torch, torch.nn as nn, torch.nn.functional as F
import fastsim as F_

NMOVE, NFIRE, NOFF = 17, 5, 9
NAIM = 3                   # fire 1-3 (attack, super, gadget) pick a target
READY = (3, 5, 7, 8)      # self columns that open attack, super, gadget, hypercharge
REACH = 53                 # self column: her range / 3000


def mlp(i, h, o): return nn.Sequential(nn.Linear(i, h), nn.LayerNorm(h), nn.ReLU(), nn.Linear(h, o), nn.ReLU())


class Net(nn.Module):
    def __init__(self, S, d=256, e=64, gru=0, deep=0):
        super().__init__(); self.floor = 0.0      # training only: least chance of the super when it is ready, so it is tried in every direction
        self.register_buffer("ready", torch.tensor(READY), persistent=False)      # on the card: a CUDA graph cannot copy an index from the CPU
        self.S = S = {k: int(v) for k, v in S.items()}; self.npriv = S["NOBS"] - S["NPUB"]; self.nmove = S["NORD"] + S["NMV"] * S["FM"]; self.cfg = dict(d=d, e=e, gru=gru, **({"deep": deep} if deep else {})); self.nray = S["NME"] - 242; g = e // 2; self.fh = S.get("FH", 0)
        self.me = mlp(self.nray, d, d // 2); self.tiles = nn.Sequential(nn.Linear(242, g * 2), nn.ReLU()); self.en = mlp(S["FE"] + self.fh, e * 2, e); self.un = mlp(S["FU"], g, g); self.pj = mlp(S["FP"], g, g); self.ar = mlp(S["FA"], g, g); self.bx = mlp(S["FB"], g, g); self.cu = mlp(S["FC"], g, g)
        self.trunk = mlp(d // 2 + g * 2 + e * 2 + g * 5 + g, d, d); self.go = nn.Sequential(nn.Linear(self.nmove, g), nn.ReLU()); self.rnn = nn.GRU(d, gru) if gru else None; t = d + gru
        self.pi = nn.Linear(t, NMOVE + NFIRE + NOFF + S["NDIR"] * NAIM); self.q = nn.Linear(t, e * NAIM); self.k_en, self.k_un, self.k_bx = nn.Linear(e, e), nn.Linear(g, e), nn.Linear(g, e); self.truth = mlp(self.npriv, d // 2, d // 2); self.val = nn.Sequential(nn.Linear(t + d // 2, d // 2), nn.ReLU(), nn.Linear(d // 2, 1))
        self.mv_f, self.mv_c, self.mv_o = nn.Linear(S["FM"], g), nn.Linear(t, g), nn.Linear(g, 1)      # a move's own score
        self.deep = nn.ModuleList(nn.Sequential(nn.LayerNorm(d), nn.Linear(d, d), nn.ReLU(), nn.Linear(d, d)) for _ in range(deep))
        for l in (self.pi, self.q, self.mv_o): nn.init.orthogonal_(l.weight, .01); nn.init.zeros_(l.bias)
        for b in self.deep: nn.init.zeros_(b[3].weight); nn.init.zeros_(b[3].bias)      # starts as the net without them

    def body(self, o):
        S = self.S; B = len(o); o = o.float(); cut = torch.split(o, [self.nray, 242, S["KE"] * S["FE"], S["KU"] * S["FU"], S["KP"] * S["FP"], S["KA"] * S["FA"], S["KB"] * S["FB"], S["KC"] * S["FC"], self.nmove, *([S["KE"] * self.fh] if self.fh else []), o.shape[1] - S["NPUB"]], 1)
        E, U, P, A, X, C = (c.view(B, S["K" + k], -1) for c, k in zip(cut[2:], "EUPABC")); E = torch.cat([E, cut[9].view(B, S["KE"], self.fh)], 2) if self.fh else E; pool = lambda f, r: f(r) * (r[..., :1] > .5)
        e, u, p, a, x, c = pool(self.en, E), pool(self.un, U), pool(self.pj, P), pool(self.ar, A), pool(self.bx, X), pool(self.cu, C)
        h = self.trunk(torch.cat([self.me(cut[0]), self.tiles(cut[1]), e.amax(1), e.sum(1) / 3, u.amax(1), p.amax(1), a.amax(1), x.amax(1), c.amax(1), self.go(cut[8])], 1))
        for b in self.deep: h = h + b(h)
        ready = cut[0][:, self.ready] > .5; rng = cut[0][:, REACH:REACH + 1] + .05      # an attack needs an enemy (seen or remembered), summon or box in reach: else every bar went into empty ground
        ready = torch.cat([ready[:, :1] & (((E[..., 0] > .5) & (E[..., 14] > .5)).any(1) | ((U[..., 0] > .5) & (U[..., 3] < rng)).any(1) | ((X[..., 0] > .5) & (X[..., 3] < rng)).any(1))[:, None], ready[:, 1:]], 1); way = cut[8][:, S["NORD"]:].view(B, S["NMV"], S["FM"]); more = (way, self.truth(cut[-1]) if cut[-1].shape[1] else None); keys = torch.cat([self.k_en(e), self.k_un(u), self.k_bx(x)], 1); here = torch.cat([E[..., 0], U[..., 0], X[..., 0]], 1) > .5; return h, ready, keys, here, more

    def heads(self, h, ready, keys, here, more):
        S = self.S; mv, fi, of, dr = torch.split(self.pi(h), [NMOVE, NFIRE, NOFF, S["NDIR"] * NAIM], 1); way, truth = more; mv = mv + self.mv_o(F.relu(self.mv_f(way.to(h.dtype)) + self.mv_c(h)[:, None]))[..., 0]; q = self.q(h).view(len(h), NAIM, -1); t = q @ keys.transpose(1, 2).to(q.dtype) / 8
        fi = fi.masked_fill(torch.cat([torch.zeros_like(ready[:, :1]), ~ready], 1), -1e4)
        if self.floor > 0: l = F.log_softmax(fi.float(), 1); up = torch.where(ready[:, 1], math.log(self.floor), -1e4)[:, None]; fi = torch.cat([l[:, :2] + math.log(1 - self.floor), torch.logaddexp(l[:, 2:3] + math.log(1 - self.floor), up.to(l.dtype)), l[:, 3:] + math.log(1 - self.floor)], 1)
        return (mv, fi, torch.cat([t.masked_fill(~here[:, None], -1e4), dr.view(len(h), NAIM, -1) - 1.5], 2), of), self.val(torch.cat([h, truth.to(h.dtype)], 1))[:, 0] if truth is not None else h[:, 0] * 0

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
    """log-prob and entropy; target (of the fire picked) and offset count only when the row fires an aimed shot"""
    mv, fi, tg, of = (F.log_softmax(l.float(), -1) for l in lg); r = torch.arange(len(a), device=a.device); k = (a[:, 1] - 1).clamp(0, NAIM - 1); f = ((a[:, 1] > 0) & (a[:, 1] <= NAIM)).float(); h = lambda l: -(l.exp() * l.clamp_min(-50)).sum(-1)
    lp = mv[r, a[:, 0]] + fi[r, a[:, 1]] + f * (tg[r, k, a[:, 2]] + of[r, a[:, 3]]); pf = fi.exp()[:, 1:NAIM + 1]
    return lp, h(mv) + h(fi) + (pf * h(tg)).sum(1) + pf.sum(1) * h(of)


def logp_many(lg, a):
    """log-prob of several actions of every row: a (B, K, 4) -> (B, K)"""
    mv, fi, tg, of = (F.log_softmax(l.float(), -1) for l in lg); B, K = a.shape[:2]; k = (a[..., 1] - 1).clamp(0, NAIM - 1); f = ((a[..., 1] > 0) & (a[..., 1] <= NAIM)).float(); t = tg[torch.arange(B, device=a.device)[:, None], k].gather(2, a[..., 2:3])[..., 0]
    return mv.gather(1, a[..., 0]) + fi.gather(1, a[..., 1]) + f * (t + of.gather(1, a[..., 3]))


@torch.no_grad()
def draw(lg, K):
    """K actions of every row drawn from the logits -> (B, K, 4)"""
    mv, fi, tg, of = (l.float() for l in lg); B = len(mv); g = lambda l: (l - torch.log(-torch.log(torch.rand_like(l).clamp(1e-9, 1 - 1e-7)))).argmax(-1); many = lambda l: g(l[:, None].expand(-1, K, -1)); f = many(fi); t = g(tg[torch.arange(B, device=mv.device)[:, None], (f - 1).clamp(0, NAIM - 1)])
    return torch.stack([many(mv), f, t, many(of)], 2)


@torch.no_grad()
def act(net, o, h=None, greedy=False):
    """-> (actions (B, 4), their log-prob, value), next h"""
    (mv, fi, tg, of), v, h = net(o, h); pick = lambda l: (l if greedy else l.float() - torch.log(-torch.log(torch.rand_like(l, dtype=torch.float32).clamp(1e-9, 1 - 1e-7)))).argmax(1)
    f = pick(fi); t = tg[torch.arange(len(f), device=f.device), (f - 1).clamp(0, NAIM - 1)]; a = torch.stack([pick(mv), f, pick(t), pick(of)], 1)
    return (a, logp_ent((mv, fi, tg, of), a)[0], v.float()), h


def save(net, path, **kw): torch.save({"net": {k.replace("_orig_mod.", ""): v for k, v in net.state_dict().items()}, "S": net.S, "cfg": net.cfg, **kw}, path)


def upgrade(sd, net):
    """weights of an earlier layout -> this one: new inputs and outputs start at zero, so the policy plays as before (all shots shared one
    target score once: the super then starts with no preferred target)"""
    assert sd["en.0.weight"].shape[1] <= net.en[0].in_features, "this checkpoint reads the enemies' habits: --habits 1"
    new = net.state_dict(); sd = dict(sd); n = net.S["NDIR"]; e = net.k_en.out_features; o = NMOVE + NFIRE + NOFF + n
    if sd["q.weight"].shape != net.q.weight.shape:
        for k in ("weight", "bias"): sd["q." + k] = torch.cat([sd["q." + k]] * NAIM); p = sd["pi." + k]; sd["pi." + k] = torch.cat([p[:-n]] + [p[-n:]] * NAIM); sd["q." + k][e:2 * e] = 0; sd["pi." + k][o:o + n] = 0
    if sd["trunk.0.weight"].shape[0] != net.cfg["d"]: raise ValueError("a policy of width %d does not fit into one of width %d" % (sd["trunk.0.weight"].shape[0], net.cfg["d"]))
    if "mv_o.weight" not in sd: new["mv_o.weight"] = torch.zeros_like(new["mv_o.weight"])
    out = {}
    for k, v in new.items():
        w = sd.get(k)
        if w is None or w.shape == v.shape: out[k] = v if w is None else w; continue
        z = torch.zeros_like(v); z[tuple(slice(0, min(a, b)) for a, b in zip(w.shape, v.shape))] = w[tuple(slice(0, min(a, b)) for a, b in zip(w.shape, v.shape))]; out[k] = z
    return out


def unstyled(ck):
    """a checkpoint's weights; one that never practiced styles has never seen their columns move, and its weights there are what chance gave them: 0, so that a style changes nothing"""
    if ck.get("styles"): return ck["net"]
    w = ck["net"]["me.0.weight"].clone(); w[:, F_.STYLE] = 0; return {**ck["net"], "me.0.weight": w}


def load(path, dev="cpu", S=None):
    """a checkpoint -> (net, dict); S: the sizes of this build's observation, for a checkpoint older than them. One that reads the enemies' habits switches them on;
    one that does not is widened when they are on already, and plays as before"""
    ck = torch.load(path, map_location=dev, weights_only=False)
    if ck["S"].get("FH") and not F_.HABITS[0]: F_.habits(1)
    if "NPUB" not in ck["S"] or F_.HABITS[0]: S = S or F_.lib().S
    net = Net(S or ck["S"], **ck["cfg"]).to(dev); net.load_state_dict(upgrade(unstyled(ck), net)); return net, ck


def load_all(paths, dev="cpu"):
    """checkpoints that play in the same battles -> [(net, dict)]: the habits are on if one of them reads them, off otherwise"""
    F_.habits(any(torch.load(p, map_location="cpu", weights_only=False)["S"].get("FH") for p in paths)); return [load(p, dev) for p in paths]
