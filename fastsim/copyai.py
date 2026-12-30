"""The game's own AI as a network, learned from the exam: opponents for practice that fight as the exam's do.

    python -m fastsim.copyai --ckpt $SIM_WORK/fast/f1/last.pt --battles 30 --n 2     # records exam battles (fastsim.tape), then learns; needs the host
    python -m fastsim.copyai [--tapes DIR] [--name copy]                                # learns from the tapes that are there -> $SIM_WORK/fast/copy.pt, no game
    python -m fastsim.copyai --play $SIM_WORK/fast/f1/last.pt [--name copy]              # places CKPT's Piper against nine copies
    python -m fastsim.train --foes $SIM_WORK/fast/copy.pt --p-foes .5 ...                # practice: the copy plays some of the older selves' seats
    python -m fastsim.judge --fields usual,copy --copy $SIM_WORK/fast/copy.pt A.pt B.pt  # and a field of the judge
    python -m fastsim.copyai --check                                                     # self-check, no game
Every 4 ticks (a decision of practice) each of the nine AI players of a battle gives a sample: the observation a fastsim player in his seat would
have (fs_obs1 on the host's state: no delay, everybody's brawler known), and what he did in the 4 ticks after it in the policy's own actions:
one of 17 moves (where he got to), attack or super when he fired one, and the target that comes nearest to where he aimed. Every battle also counts
flipped left to right, top to bottom and both. The network is fastsim.net.Net, so it can sit in any seat a policy can; inputs that are always 0 on the
tapes (the last orders, gears, delay) get no weight, so it plays the same where they are not.
Two things are not copied, because the copy was a worse opponent with them (notes/ideas.md). It does not know how it walks now (WALK): with that it
guesses his moves better, but mostly goes on as before and is easy to hit. And it aims as fastsim does, with a lead, where the AI shoots at the place one
stands in, give or take half a tile: the network's offset does not know the target, so it learned to miss the wrong way.
A sample's move does not count while a dash, a push or a stun moved him, its fire not when fastsim's policy could not have fired (nobody in view and
reach: the mask of net.py). Every fifth battle is held out: what the copy gets right there is printed beside guesses that take no learning."""
import argparse, json, os
import numpy as np
import torch
from fastsim import tape as T

DT = 4                      # ticks of a decision, as practice (train --ticks)
NEAR = np.radians(22)       # an entity whose led shot goes this near to where he aimed is his target. The offset reaches 16 degrees either way: the last 6 are lost, but a direction would forget whom he meant
WEIGH = torch.tensor([1., 2., 5.])      # move, fire, target while learning: he fires in one decision of 20 only
WALK = slice(12, 14)        # self columns: his own speed
STOP, FAST = .25, 1.6       # share of his own speed under which he stands, over which something else moved him


def label(L, p, i, x0, x1, speed, moved, shots):
    """what player i did: from x0 to x1 in DT ticks (moved: by something else), shots [(fire, angle, distance)] -> move (-1 = does not count), fire, target, offset"""
    d = x1 - x0; n = np.hypot(*d) / DT; mv = -1 if moved or n > FAST * speed else 0 if n < STOP * speed else 1 + int(np.round(np.arctan2(d[1], d[0]) / (np.pi / 8))) % 16
    if not shots: return mv, 0, 0, 4
    f, a, dist = max(shots); ang, far = np.zeros(1, np.float32), np.zeros(1, np.float32); best = None; ent = L.NTGT - L.S["NDIR"]; turn = lambda b: (a - b + np.pi) % (2 * np.pi) - np.pi
    for k in range(ent):
        L.fs_aim(p, i, np.array([0, 1, k, 4], np.int32), ang, far)
        if far[0] < 1e8 and abs(turn(ang[0])) < NEAR: e = abs(far[0] * np.exp(1j * ang[0]) - dist * np.exp(1j * a)); best = min(best or (e, k), (e, k))
    if best: k = best[1]; L.fs_aim(p, i, np.array([0, 1, k, 4], np.int32), ang, far); b = ang[0]
    else: k = ent + int(np.round(a / (np.pi / 8))) % 16; b = (k - ent) * np.pi / 8
    return mv, f, k, int(np.clip(np.round(np.degrees(turn(b)) / 4), -4, 4)) + 4


def samples(L, path, flips=4, phases=1):
    """a tape -> observations (n, NPUB) as half floats, actions (n, 4), of the nine AI players; the battle as it was and flipped left to right, top to bottom and both, begun on `phases` different ticks"""
    import fastsim as F
    tape = T.Tape(path); L.fs_ticks(DT); names, rows = F.rows(); speed = [rows[names.index(b)][0] / 19.2 for b in tape.meta["tag"]["chr"]]; o = np.zeros(L.NOBS, np.float32); X, Y = [], []; side = np.array([tape.meta["W"], tape.meta["H"]]) * 300.0; f = np.ascontiguousarray
    R = [tape.resp(t) for t in range(tape.n)]; at = np.array([[(p.x, p.y, p.alive) for p in r.pl[:10]] for r in R], float); off = np.array([[p.leaping or r.st_left[i] > 0 for i, p in enumerate(r.pl[:10])] for r in R])
    for ph in range(phases):
        tape = T.Tape(path); v = T.view(L, tape, DT, gears=False); W = np.zeros((flips, L.WORLD), np.uint8)
        for t in range(ph * DT // phases, tape.n - DT, DT):
            v.at(t); S = T.shots(tape, t, DT); who = [i for i in range(1, 10) if v.raw[0][i, 1] and at[t + DT, i, 2]]
            for k in range(flips):
                m = np.array([k & 1, k >> 1]); s_ = 1 - 2 * m; p = W[k].ctypes.data
                def turn(a, c, d=None):      # the columns c, c + 1 are a place, d, d + 1 a speed
                    a = a.copy(); a[:, c:c + 2] = m * side + s_ * a[:, c:c + 2]
                    if d: a[:, d:d + 2] *= s_
                    return f(a, np.float32).reshape(-1)
                P, pj, bx, cu, U, A, I = v.raw; H = tape.meta["H"]; g = f(v.tiles.reshape(H, -1)[::s_[1], ::s_[0]]).reshape(-1)
                L.fs_fill(p, v.map, R[t].tick - tape.meta["start"] + 1, v.ring, g, f(v.seat.reshape(-1)), turn(P, 2, 4), len(pj), turn(pj, 1, 3), len(U), turn(U, 2), len(A), turn(A, 2), len(I), turn(I, 2), len(bx), turn(bx, 0), len(cu), turn(cu, 0))
                for i in who:
                    L.fs_obs1(p, i, o); X.append(o[:L.NPUB].astype(np.float16)); Y.append(label(L, p, i, s_ * at[t, i, :2], s_ * at[t + DT, i, :2], speed[i], off[t:t + DT + 1, i].any(), [(q, float(np.arctan2(s_[1] * np.sin(a), s_[0] * np.cos(a))), d) for q, a, d in S.get(i, [])]))
    return np.stack(X), np.array(Y, np.int64)


def losses(lg, ready, y):
    """-log-prob of move, fire and target of each action, and which of them count"""
    lp = [torch.log_softmax(l.float(), -1) for l in lg]; r = torch.arange(len(y)); f = y[:, 1]; k = (f - 1).clamp(0, 2); can = torch.cat([torch.ones(len(y), 1, dtype=torch.bool), ready], 1)[r, f]; aim = can & (f > 0)
    seen = lp[2][r, k, y[:, 2]] > -1e3      # a target that the network could have picked
    return torch.stack([-lp[0][r, y[:, 0].clamp_min(0)], -lp[1][r, f], -lp[2][r, k, y[:, 2]]], 1), torch.stack([y[:, 0] >= 0, can, aim & seen], 1)


def run(net, x):
    h, ready, *r = net.body(x); return net.heads(h, ready, *r)[0], ready


def learn(X, Y, V, Z, epochs=5, lr=1e-3, mb=1024, seed=0, say=print, hide=1.0):
    """a network that does what the samples (X, Y) did; V, Z: the held-out ones, whose best epoch is kept"""
    import fastsim as F
    from fastsim.net import NFIRE, NMOVE, NOFF, Net
    torch.manual_seed(seed); net = Net(F.lib().S); used = (X != 0).any(0); m = net.nray; g0 = len(used) - net.nmove
    with torch.no_grad(): net.me[0].weight[:, ~torch.from_numpy(used[:m])] = 0; net.go[0].weight[:, ~torch.from_numpy(used[g0:])] = 0
    opt = torch.optim.Adam(net.parameters(), lr); X, V = torch.from_numpy(X), torch.from_numpy(V); Y, Z = torch.from_numpy(Y), torch.from_numpy(Z); V = V.clone(); V[torch.rand(len(V)) < hide, WALK] = 0; best = None; n = 0; N = epochs * (len(X) // mb)
    for e in range(epochs):
        net.train(); tot = 0
        for j in torch.randperm(len(X)).split(mb):
            if len(j) < mb // 2: continue
            for q in opt.param_groups: q["lr"] = lr * min(1, (n + 1) / 100) * (.05 + .95 * (1 + np.cos(np.pi * n / N)) / 2)
            x = X[j]; x[torch.rand(len(x)) < hide, WALK] = 0; lg, ready = run(net, x); l, ok = losses(lg, ready, Y[j]); loss = (l * ok * WEIGH).sum() / len(j); opt.zero_grad(set_to_none=True); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); tot += loss.item(); n += 1
        s = score(net, V, Z); v = s["loss"]; say("epoch %d: learned %.3f, held out %.3f" % (e + 1, tot * mb / len(X), v))
        if best is None or v < best[0]: best = (v, {k: w.clone() for k, w in net.state_dict().items()})
    net.load_state_dict(best[1]); from_ = NMOVE + NFIRE
    with torch.no_grad(): net.pi.weight[from_:from_ + NOFF] = 0; net.pi.bias[from_:from_ + NOFF] = -20; net.pi.bias[from_ + 4] = 20      # the offset (9 steps) is always the middle one
    return net


@torch.no_grad()
def score(net, V, Z):
    """the held-out samples: how often the likeliest choice is the one he made, and the mean loss"""
    out = [run(net, V[k:k + 4096]) for k in range(0, len(V), 4096)]; lg = [torch.cat([o[0][i] for o in out]) for i in range(4)]; ready = torch.cat([o[1] for o in out]); l, ok = losses(lg, ready, Z); y = Z; m = ok[:, 0]; r = torch.arange(len(y))
    p = torch.softmax(lg[1].float(), 1); f = y[:, 1] > 0; top = lg[0].argmax(1); turn = lambda a, b: ((a - b + 8) % 16 - 8).abs(); near = lambda t: ((t == y[:, 0]) | ((t > 0) & (y[:, 0] > 0) & (turn(t, y[:, 0]) < 2)))[m].float().mean().item(); same = lambda t: (t == y[:, 0])[m].float().mean().item()
    vx, vy = V[:, 12].float(), V[:, 13].float(); on = torch.where(torch.hypot(vx, vy) < .2, 0, 1 + torch.round(torch.atan2(vy, vx) / (np.pi / 8)).long() % 16); common = torch.full_like(top, int(torch.bincount(y[m, 0]).argmax()))      # self 12, 13: her speed / 40
    a = ok[:, 2]; t = lg[2][r, (y[:, 1] - 1).clamp(0, 2)].argmax(1); can = ready[:, 0]; hit = (y[:, 1] == 1)[can].float(); pa = p[can, 1]; base = hit.mean().clamp(1e-6, 1 - 1e-6); ce = lambda q: float(-(hit * torch.log(q.clamp_min(1e-9)) + (1 - hit) * torch.log((1 - q).clamp_min(1e-9))).mean())
    return dict(loss=float((l * ok).sum() / len(y)), samples=len(y), move=same(top), move_near=near(top), goes_on=same(on), goes_on_near=near(on), commonest=same(common), commonest_near=near(common), move_loss=float(l[m, 0].mean()), attacks=int(hit.sum()), attack_share=float(base), attack_share_copy=float(pa.mean()), attack_loss=ce(pa), attack_loss_flat=ce(base.expand_as(pa)), target=(t == y[:, 2])[a].float().mean().item() if a.any() else 0.0, target_nearest=(y[:, 2] == 0)[a].float().mean().item() if a.any() else 0.0, fired_masked=float((f & ~ok[:, 1]).sum() / f.sum().clamp_min(1)))


def report(s):
    return "\n".join(["held out: %(samples)d decisions, %(attacks)d attacks" % s, "  move        the copy %.1f %% (%.1f %% within 22.5 degrees); going on as before %.1f (%.1f); always the commonest %.1f (%.1f)" % tuple(100 * s[k] for k in ("move", "move_near", "goes_on", "goes_on_near", "commonest", "commonest_near")),
                      "  attack      of the decisions where one could: he %.1f %%, the copy %.1f %%; surprise per decision %.3f, %.3f if every one were as likely" % (100 * s["attack_share"], 100 * s["attack_share_copy"], s["attack_loss"], s["attack_loss_flat"]),
                      "  target      the copy %.1f %%, always the nearest enemy %.1f %%; fired where fastsim's policy could not: %.1f %% (not learned)" % tuple(100 * s[k] for k in ("target", "target_nearest", "fired_masked"))])


def play(ckpt, path, n=1024, say=print):
    """CKPT's Piper against nine copies, beside the scripted opponents of practice"""
    import fastsim as F
    from fastsim.net import load
    from fastsim.train import evaluate
    net, ck = load(ckpt); ref, rk = load(path); F.lib().fs_ticks(ck["ticks"]); me = F.rows()[0].index("Sniper"); out = {}
    for f in ("usual", "copy"): torch.manual_seed(0); out[f] = evaluate(net, torch.device("cpu"), me, n, field=f, ref=ref, ref_ticks=rk["ticks"]); say(f, json.dumps(out[f]), flush=True)
    return out


def main():
    ap = argparse.ArgumentParser(); A = ap.add_argument
    A("--ckpt", default="", help="play exam battles with this policy as Piper first and write them down"); A("--battles", type=int, default=30); A("--first", type=int, default=1000, help="number of the first battle to record (the exam's own are 0 to 299)"); A("--n", type=int, default=2, help="hosts at once"); A("--tapes", default=""); A("--name", default="copy"); A("--epochs", type=int, default=5); A("--flips", type=int, default=4, help="1: the battles only as they were, 4: also mirrored"); A("--phases", type=int, default=1, help="up to 4: the 4 ticks of a decision begin on this many different ticks"); A("--lr", type=float, default=1e-3); A("--play", default="", help="this policy's Piper against nine copies; learns nothing"); A("--n-play", type=int, default=1024); A("--hide", type=float, default=1.0, help="share of the samples that do not say how he walks (WALK)"); A("--threads", type=int, default=1, help="of torch: more are slower for a network this small when the PC does something else too"); A("--check", action="store_true"); a = ap.parse_args()
    if a.check: return check()
    torch.set_num_threads(a.threads)
    import fastsim as F
    from fastsim.net import save
    from fastsim.train import work
    p = work(a.name + ".pt")
    if a.play: return play(a.play, p, a.n_play)
    d = T.record(a); L = F.lib(); A_ = []
    for q in T.paths(d):
        c = os.path.join(d, os.path.basename(q)[:-4] + ".%d%d.copy" % (a.flips, a.phases))      # the samples of a tape are kept beside it
        if not os.path.exists(c) or os.path.getmtime(c) < os.path.getmtime(q):
            x, y = samples(L, q, a.flips, a.phases)
            with open(c, "wb") as f: np.savez_compressed(f, x=x, y=y)
        z = np.load(c); A_.append((z["x"], z["y"]))
    assert len(A_) >= 5, "5 tapes at least: every fifth is held out"
    held = [k % 5 == 4 for k in range(len(A_))]; cat = lambda h, j: np.concatenate([x[j] for x, q in zip(A_, held) if q == h]); print("%d battles, %d decisions; %d battles held out" % (len(A_), sum(len(x[1]) for x in A_), sum(held)))
    net = learn(cat(False, 0), cat(False, 1), cat(True, 0), cat(True, 1), a.epochs, a.lr, hide=a.hide); s = score(net, torch.from_numpy(cat(True, 0)), torch.from_numpy(cat(True, 1))); print(report(s)); save(net, p, ticks=DT, dec=0, score=s, tapes=len(A_)); print("saved", p)


def check():
    """labels on a made-up scene, then a made-up AI that walks to the nearest enemy and shoots him is learned and sits in a battle"""
    import fastsim as F
    from fastsim import train as Tr
    from fastsim.__main__ import toy
    from fastsim.net import act
    torch.set_num_threads(1); L = F.lib(False); c = np.zeros((60, 60), np.uint8); c[0] = c[-1] = 3; c[:, 0] = c[:, -1] = 3; f = lambda a: np.ascontiguousarray(a, np.float32); F.load(L, toy(), [("m", 60, 60, c.reshape(-1), f(np.arange(10) % 5 * 2000 + 5000), f(np.arange(10) // 5 * 2500 + 7500), f([]), f([]))]); L.fs_ticks(DT); z = np.zeros(9, np.float32); o = np.zeros(L.NOBS, np.float32); w = np.zeros(L.WORLD, np.uint8); p = w.ctypes.data
    P = np.zeros((10, 16), np.float32); P[:2, :9] = [(0, 1, 9000, 9000, 0, 0, 5600, 5600, 3), (0, 1, 10500, 9000, 0, 30, 5600, 5600, 3)]      # one who walks down, 1500 units to the right
    L.fs_fill(p, 0, 10, 0, c.reshape(-1), F.seats(10, known=1).reshape(-1), P.reshape(-1), 0, z, 0, z, 0, z, 0, z, 0, z, 0, z); L.fs_obs1(p, 0, o); at = np.array([9000., 9000.]); go = lambda dx, dy, moved=False, s=(): label(L, p, 0, at, at + (dx, dy), 37.5, moved, list(s)); a_, d_ = np.zeros(1, np.float32), np.zeros(1, np.float32)
    assert go(150, 0)[0] == 1 and go(0, 150)[0] == 5 and go(-100, -100)[0] == 11 and go(10, 0)[0] == 0 and go(600, 0)[0] == -1 and go(150, 0, True)[0] == -1
    for aim in (0., .1, -.08): y = go(0, 0, s=[(1, aim, 1500.)]); L.fs_aim(p, 0, np.array(y, np.int32), a_, d_); assert y[1:3] == (1, 0) and abs(a_[0] - aim) < np.radians(2.1), (y, a_)      # straight at him, no lead
    y = go(0, 0, s=[(1, 2., 900.), (2, 2., 900.)]); L.fs_aim(p, 0, np.array(y, np.int32), a_, d_); assert y[1] == 2 and y[2] >= L.NTGT - 16 and abs(a_[0] - 2) < np.radians(2.1)                 # at nobody: a direction, the super before the attack
    F.maps, F.rows, F.lib = lambda: [("m",)], lambda: (("x",), toy()["br"]), lambda: L; g = np.random.default_rng(0); v = F.Vec(48, lambda r, e: (0, np.zeros(10, int), F.seats(10, loc=1, known=1)), seed=1, threads=1); X, Y, E0 = [], [], L.S["NME"]
    def rule(o):
        """the made-up AI: observations -> what it does"""
        e = o[:, E0:E0 + L.S["FE"]]; see = (e[:, 1] > .5) & (e[:, 5] > .1); y = np.zeros((len(o), 4), np.int64); y[:, 3] = 4; y[see, 0] = 1 + np.round(np.arctan2(e[see, 7], e[see, 6]) / (np.pi / 8)).astype(int) % 16; y[:, 1] = see & (o[:, 3] > .5) & (e[:, 14] > .5) & (e[:, 5] < .6); return y
    for k in range(60):
        y = rule(v.obs); live = v.obs[:, 0] > 0; X.append(v.obs[live, :L.NPUB].astype(np.float16)); Y.append(y[live]); q = y.astype(np.int32); r = g.random(480) < .3; q[r, 0] = g.integers(0, 17, r.sum()); _, _, over = v.step(q); v.obs[np.repeat(np.array([not v.info(e)[i, 1] for e in range(48) for i in range(10)]), 1)] = 0; [v.reset(int(e)) for e in over]
    X, Y = np.concatenate(X), np.concatenate(Y); X[:, 41:44] = 0; h = len(X) * 4 // 5; net = learn(X[:h], Y[:h], X[h:], Y[h:], 5, 3e-3, 512, say=lambda *_: None); s = score(net, torch.from_numpy(X[h:]), torch.from_numpy(Y[h:])); report(s)
    assert s["move_near"] > .8 > s["goes_on_near"] and s["attack_loss"] < .6 * s["attack_loss_flat"] and s["target"] > .9, s
    still = (X != 0).any(0)[:net.nray]; assert not still[41:44].any() and not net.me[0].weight[:, 41:44].detach().any()      # self 41-43, the last order: as on a tape, always 0
    e = Tr.evaluate(net, torch.device("cpu"), 0, 8, field="copy", ref=net); assert 1 <= e["rank"] <= 10; print("copyai ok: moves, targets and offsets of what was done; a made-up AI learned (%.0f %% of its moves) and played against" % (100 * s["move_near"]))


if __name__ == "__main__": main()
