"""The fastsim policy: encoders for me + rays, enemies, shots, boxes, cubes -> trunk -> move | fire | target | aim offset.
The target is picked by pointing at an entity; the offset (9 steps of 4 degrees) shifts the shot off the computed lead."""
import torch, torch.nn as nn, torch.nn.functional as F

NMOVE, NFIRE, NOFF = 17, 3, 9


class Net(nn.Module):
    def __init__(self, sizes, d=256, e=64):
        super().__init__()
        _, _, self.nt, _, self.ns, self.ke, self.fe, self.kp, self.fp, self.kb, self.fb, self.kc, self.fc = (int(x) for x in sizes[:13])
        mlp = lambda i, h, o: nn.Sequential(nn.Linear(i, h), nn.ReLU(), nn.Linear(h, o), nn.ReLU())
        self.me = mlp(self.ns, d, d // 2); self.en = mlp(self.fe, e, e); self.pj = mlp(self.fp, e // 2, e // 2); self.bx = mlp(self.fb, e // 2, e // 2); self.cu = mlp(self.fc, e // 2, e // 2)
        self.trunk = mlp(d // 2 + e * 2 + e // 2 * 3, d, d); self.pi = nn.Linear(d, NMOVE + NFIRE + NOFF); self.q = nn.Linear(d, e); self.ke_, self.kb_ = nn.Linear(e, e), nn.Linear(e // 2, e)
        self.val = nn.Sequential(nn.Linear(d, d // 2), nn.ReLU(), nn.Linear(d // 2, 1))
        for l in (self.pi, self.q): nn.init.orthogonal_(l.weight, .01); nn.init.zeros_(l.bias)

    def forward(self, o):
        """o (B, NOBS) -> (move, fire, target, offset logits), value"""
        B = len(o); cut = torch.split(o, [self.ns, self.ke * self.fe, self.kp * self.fp, self.kb * self.fb, self.kc * self.fc], 1); me = cut[0]
        E, P, X, U = (c.view(B, k, -1) for c, k in zip(cut[1:], (self.ke, self.kp, self.kb, self.kc)))
        pool = lambda f, r: f(r) * (r[..., :1] > .5)
        e, p, x, u = pool(self.en, E), pool(self.pj, P), pool(self.bx, X), pool(self.cu, U)
        h = self.trunk(torch.cat([self.me(me), e.amax(1), e.sum(1) / 3, p.amax(1), x.amax(1), u.amax(1)], 1)); mv, fi, of = torch.split(self.pi(h), [NMOVE, NFIRE, NOFF], 1)
        t = torch.cat([(self.ke_(e) * self.q(h)[:, None]).sum(-1), (self.kb_(x) * self.q(h)[:, None]).sum(-1)], 1) / 8
        here = torch.cat([E[..., 0] > .5, X[..., 0] > .5], 1); any_ = here.any(1, keepdim=True)
        fi = fi.masked_fill(torch.stack([torch.zeros_like(any_[:, 0]), (me[:, 3] < .5) | ~any_[:, 0], me[:, 5] < .5], 1), -1e9)
        return (mv, fi, t.masked_fill(~here & any_, -1e9), of), self.val(h)[:, 0]


def logp_ent(lg, a):
    """log-prob and entropy; target and offset count only when the row fires"""
    lp, en = [], []
    for l, k in zip(lg, range(4)):
        l = F.log_softmax(l, 1); lp.append(l.gather(1, a[:, k:k + 1])[:, 0]); en.append(-(l.exp() * l.clamp_min(-50)).sum(1))
    f = (a[:, 1] > 0).float(); pf = 1 - F.softmax(lg[1], 1)[:, 0]
    return lp[0] + lp[1] + f * (lp[2] + lp[3]), en[0] + en[1] + pf * (en[2] + en[3])


@torch.no_grad()
def act(net, o, greedy=False):
    lg, v = net(o); a = torch.stack([(l if greedy else l - torch.log(-torch.log(torch.rand_like(l).clamp(1e-9, 1 - 1e-7)))).argmax(1) for l in lg], 1)
    return a, logp_ent(lg, a)[0], v
