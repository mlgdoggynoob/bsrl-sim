"""PPO in fastsim: Piper (and the rest of the roster) against scripted opponents, herself and older versions of herself.

    python -m fastsim.train --run f1 --minutes 30 [--auto 1]     # --auto 1: the speed settings python -m fastsim.tune saved for this PC
    python -m fastsim.train --run f1 --minutes 4320 --resume 1    # carry a stopped run on from its last.pt
Outputs $SIM_WORK/fast/RUN/: log.jsonl, last.pt (every --save-min), snapshots (the league).

Seats: --p-bots of the battles hold 1-3 learners and scripted opponents, the rest ten policies, --p-old of whose seats an older
snapshot plays. Learners' orders arrive 1-5 ticks late (--lat 2.5,3.5: another range) in --p-delay of the seats (some brawlers are unknown there too), and in
--p-noloc they do not know their place on the map. Nothing is misread unless --eyes 1 adds BrawlNet's recorded errors.
Builds: Piper always carries fastsim.PIPER. Nobody else has a star power, a gear, a gadget or a hypercharge; their damage, HP, speed and reload are off by up to
fastsim.STRENGTH instead (--strength), so she cannot lean on exact numbers. The exam gives everyone a real build and is the judge.
Five things may make practice count more, all off by default (python -m fastsim.race tries them against each other): --mirror flips the maps, --weak-maps deals the maps
she wins least on more often, --p-late of the battles start from a saved endgame (four players left at
most) in place of the countdown, --hard gives the scripted opponents more damage and HP until she wins --hard-win of her battles
with them, and the value function always sees the truth about everyone (net.py).
A second list (race --set more; notes/ideas.md says what each did): --p-best and --spoil / --foes make the opponents harder, --p-open stops battles after the opening so
that it is practiced more often, --shot-lag lets shots leave as late as the live bot's, --numbers takes the newest game's numbers, --ema saves the average of the
weights, --top-adv learns from the most surprising decisions only.
--styles gives that share of the learners who are not Piper a style, drawn per battle (fastsim.STYLE): five numbers that say how much damage dealt, damage taken, cubes, kills and
place count in its reward, and that it reads in its own row. One network so plays the careful and the reckless; Piper gets a style a quarter as often and the
normal weights otherwise. One corner of the styles is never dealt (fastsim.held).
--habits 1 lets her read what each enemy did so far in the battle (fastsim.habits; the network grows, the bot needs the same inputs), --p-fixed gives scripted opponents a habit
worth reading: they strafe to one side only.
--teach adds lessons: in that share of the decisions --teach-k actions of the policy are each played out in copies of the battle
(fastsim.tryout, with the true state), and the policy is pulled to the ones that went well: what trying out finds at play time
becomes what she does without it.
Speed: two groups of battles take turns (one is stepped by the CPU threads while the policy runs the other), observations go
through pinned memory, the rollout stays on the GPU as half floats, the update runs in bf16 (--amp), fused Adam, --compile. --graph 1
records the policy step, the advantages and the gradient step as CUDA graphs, each then started by one call: this small network
otherwise waits on Python to start its operations one by one. Not with --gru."""
import argparse, collections, concurrent.futures as cf, json, os, subprocess, time
import numpy as np, torch
import fastsim as F
from fastsim.net import Net, act, draw, logp_ent, logp_many, save, load, unstyled, upgrade

W = dict(dealt=.12, taken=-.12, healed=.12, box=.01, cubes=.15, kills=.6, place=3., win=3.)   # symmetric trade: an even one is worth 0
SPEED = ("envs", "steps", "mb", "epochs", "threads", "amp", "compile", "graph", "d", "e")               # what tune.py may set


def work(*p): return os.path.join(os.path.expanduser(os.environ.get("SIM_WORK", "work")), "fast", *p)


def setup_fn(a, main, n):
    nm, nb = len(F.maps()), len(F.rows()[0])
    def f(rng, e):
        """env e of n: the first --p-bots share holds scripted opponents (1-3 learners), the rest ten policies"""
        br = rng.integers(0, nb, 10); k = int(rng.integers(1, 4)) if e < n * a.p_bots else 10
        if a.spoil: k += 1      # seat 0 is Piper as the checkpoint plays her, the learners sit behind her
        s = F.seats(10); m = rng.random(k) < a.main_share * (not a.spoil); m[0] = True; br[:k][m] = main
        c = F.vision(k, rng, a.delay, a.eyes, a.lat); see = rng.random(k) < a.p_delay
        for q, v in c.items(): v = np.broadcast_to(v, k); s[:k, F.SEAT.index(q)] = np.where(see, v, float(q == "known"))
        me = br[:k] == main      # her own build is always the same; everyone else is a little stronger or weaker than the tables say
        for q, v in F.strength(k, rng, a.strength).items(): s[:k, F.SEAT.index(q)] = np.where(me, 1, v)
        for q in ("gadget", "stars", "gears", "hyper"): s[:k, F.SEAT.index(q)] = me * F.PIPER[q]
        s[:k, F.SEAT.index("loc")] = rng.random(k) >= a.p_noloc
        if a.styles:
            for q, v in F.style_cols(F.styles(k, rng) * (rng.random(k) < np.where(me, a.styles / 4, a.styles))[:, None]).items(): s[:k, F.SEAT.index(q)] = v
        if a.shot_lag: s[:k, F.SEAT.index("shotlag")] = np.where(see, a.shot_lag, 0)
        if a.ease: s[:k, F.SEAT.index("ease")] = a.ease
        if k < 10:
            s[k:] = F.bots(10 - k, rng, a.bot_level)
            if a.p_best: b = rng.random(10 - k) < a.p_best; s[k:][b] = F.seats(int(b.sum()), **F.tough(int(b.sum()), rng))
            for q, v in F.strength(10 - k, rng, a.strength).items(): s[k:, F.SEAT.index(q)] = v * (1 + a.now_hard * rng.random(10 - k)) if q in ("dmgx", "hpx") else v
            if a.p_fixed: s[k:, F.SEAT.index("fixed")] = rng.random(10 - k) < a.p_fixed
        return int(rng.choice(nm, p=a.now_maps)) + nm * (int(rng.integers(1, 4)) if rng.random() < a.mirror else 0), br, s
    return f


def evaluate(net, dev, main, n=512, seed=9, delay=1.0, eyes=0.0, greedy=False, loc=1, field="usual", ref=None, ref_ticks=4, shot_lag=0, lat=F.LAT, style=None, ease=0.0, react=0.0):
    """main vs nine others, fixed battles -> mean rank, win share, kills, cubes held 30 s in. field: usual = scripted opponents from clumsy to good, as
    practice deals them; best = the scripted ones at their best (F.tough); self = nine random brawlers played by the policy ref with the bot's delay;
    copy = the same with ref a network of fastsim.copyai: like the game's own AI it sees without delay and knows everyone;
    styles / held = the same, each with a random style from what practice deals / from the corner it leaves out; fixed = usual, all of them strafing, each to one side only. style: hers (fastsim.style).
    hit = the share of her attacks aimed at an enemy that hit one, over her 1st to 3rd, 4th to 6th, 7th to 12th and later attacks at the same enemy; shots = how many there were; taken and secs: damage (thousands), seconds alive.
    lat: the bot's delay, least and most ticks from frame to action (delay 0: none). ease: the share of an enemy's walk that her aim does not lead by. react: she also decides
    half way to the next decision when the danger on the way she walks has grown by more than this since the last one (0: never)"""
    nm, nb = len(F.maps()), len(F.rows()[0]); L = F.lib(); slow = L.fs_every(); dt = slow // 2 if react else slow; L.fs_ticks(dt); way = L.S["NPUB"] - L.S["NMV"] * L.S["FM"] - L.S.get("FH", 0) * L.S["KE"]
    def s(rng, e):
        g = np.random.default_rng([seed, e]); br = g.integers(0, nb, 10); br[0] = main; b = F.bots(10, g)
        if field == "best": b = F.seats(10, **F.tough(10, g))
        if field == "fixed": b[:, F.SEAT.index("strafe")] = g.uniform(.5, 1, 10); b[:, F.SEAT.index("fixed")] = 1
        b[0] = F.seats(1, loc=loc, shotlag=shot_lag, ease=ease, **F.PIPER, **(style or {}), **(F.vision(1, g, delay, eyes, lat) if delay or eyes else dict(known=1)))[0]
        if field in ("self", "styles", "held"): b[1:] = F.seats(9, loc=1, shotlag=shot_lag, **F.vision(9, g, lat=lat), **F.strength(9, g), **(F.style_cols(F.styles(9, g, field == "held")) if field != "self" else {}))
        if field == "copy": b[1:] = F.seats(9, loc=1, known=1, **F.strength(9, g))
        return e % nm, br, b
    v = F.Vec(n, s, seed=seed); live = np.ones(n, bool); T = np.zeros((n, 8)); secs = np.zeros(n); a = np.zeros((n * 10, 4), np.int32); h = None; keep, net.floor = net.floor, 0.0; k = 0; early = None; near, mv = np.zeros(n), np.zeros(n, int); foes = np.arange(n * 10) % 10 > 0
    while live.any():
        ask = np.flatnonzero(live & (v.obs[np.arange(n) * 10, way + mv * L.S["FM"]] > near + react)) if react and k % 2 else None      # the first number of a move's row: how near a shot will pass
        if ask is None: (x, _, _), h = act(net, torch.as_tensor(v.obs[::10], device=dev), h, greedy); a[::10] = x.cpu().numpy()
        else:
            a[::10, 0] = -1
            if len(ask): a[ask * 10] = act(net, torch.as_tensor(v.obs[ask * 10], device=dev), None, greedy)[0][0].cpu().numpy()
        if react: got = a[::10, 0] >= 0; mv[got] = a[::10, 0][got]; near[got] = v.obs[np.arange(n) * 10, way + mv * L.S["FM"]][got]
        if field in ("self", "copy", "styles", "held"):      # the others decide at their own pace: in between they go on as they were
            a[foes, 0] = -1
            if k % max(1, ref_ticks // dt) == 0: ix = np.flatnonzero(foes & np.repeat(live, 10)); a[ix] = np.concatenate([act(ref, torch.as_tensor(v.obs[j], device=dev))[0][0].cpu().numpy() for j in np.array_split(ix, len(ix) // 16384 + 1)])
        t, d, _ = v.step(a); T += t[::10] * live[:, None]; secs += live * dt / 20; live &= ~d[::10].astype(bool); v.over[:] = 0; k += 1
        if k * dt == 600: early = T[:, 4].copy()
    L.fs_ticks(slow); net.floor = keep; early = T[:, 4] if early is None else early
    tl = np.zeros((n, 8), np.int32); [L.fs_tally(v.ptr(e), 0, tl[e:e + 1]) for e in range(n)]; shot, hit = tl.sum(0).reshape(2, 4)
    r = 10 - T[:, 6] * 9; gas = np.mean([v.info(e)[0, 7] >> 1 for e in range(n)]); return dict(gas=round(float(gas), 3), rank=round(float(r.mean()), 2), win=round(float((r < 1.5).mean()), 3), kills=round(float(T[:, 5].mean()), 2), dealt=round(float(T[:, 0].mean()), 1), cubes30=round(float(early.mean()), 2), taken=round(float(T[:, 1].mean()), 1), secs=round(float(secs.mean()), 1), hit=[round(float(x), 3) for x in hit / np.maximum(shot, 1)], shots=[int(x) for x in shot])


class Group:
    """half of the battles: stepped by the CPU while the policy runs the other half"""
    def __init__(self, a, main, n, seed, dev):
        self.a, self.n, self.S = a, n, n * 10; pin = dev.type == "cuda"; N = F.lib().NOBS; self.pin = torch.zeros((self.S, N), dtype=torch.float32, pin_memory=pin); self.v = F.Vec(n, setup_fn(a, main, n), seed=seed, threads=a.threads, obs=self.pin.numpy()); self.rng = np.random.default_rng(seed + 7)
        self.bot = np.stack([c[2][:, 0] for c in self.v.cfg]).reshape(-1) > .5; self.old = np.stack([self.draw(e) for e in range(n)]).reshape(-1) & ~self.bot; self.up = ~self.bot; self.full = np.zeros((self.S, 4), np.int32); self.hist = []; self.ask = None; self.lessons = []; self.wt = np.array([W[k] for k in F.TERMS], np.float32); self.fut = None; self.start = np.ones(self.S, bool)
        self.nb = int(np.ceil(n * a.p_bots)) if a.p_late else 0; self.bank = [[], []]; self.fresh = np.ones(n, bool); self.many = np.ones(n, bool); self.short = self.rng.random(n) < a.p_open if a.p_open else np.zeros(n, bool); self.left = None      # saved endgames of battles with scripted opponents / of ten policies; the battle began at the countdown; more than LATE players were left; the battle ends after its opening; what the learners saw when it did
        if a.styles: self.pays = np.ones((self.S, len(self.wt)), np.float32); [self.restyle(e) for e in range(n)]

    def restyle(self, e): self.pays[e * 10:e * 10 + 10] = self.wt * F.style_pay(self.v.cfg[e][2][:, 21:26])

    def draw(self, e):
        if self.a.spoil: return np.arange(10) == 0
        return (self.rng.random(10) < self.a.p_old) & (e >= self.n * self.a.p_bots) & (np.arange(10) > 0)

    def step(self):
        """advance every battle one decision, deal new battles -> per seat reward terms and done"""
        if self.ask is not None:      # lessons: (seats, their observations, K actions each) scored before the battles move on
            s, o, x = self.ask; self.ask = None; z = np.zeros(x.shape[:2], np.float32); a = self.a; self.v.L.fs_lessons(self.v.w.ctypes.data, len(s), s, x.shape[1], np.ascontiguousarray(x), a.teach_reps, a.teach_steps, 2, 0, self.wt, z, self.v.th); self.lessons.append((o, x, z))
        term, done, _ = self.v.step(self.full); term = term.copy(); dn = done.astype(bool); self.up &= ~dn; nb = int(self.n * self.a.p_bots); self.start = np.zeros(self.S, bool)
        for s in np.flatnonzero(dn[::10][:nb] & self.fresh[:nb] & ~self.short[:nb]): self.hist.append((10 - term[s * 10, 6] * 9, term[s * 10, 7], self.v.cfg[s][0] % len(F.maps())))
        if self.a.styles: self.pay = (term * self.pays).sum(1)      # each by its own style, before new battles are dealt
        live = (self.up & ~self.old).reshape(-1, 10).any(1); self.left = None
        if self.a.spoil:      # paid for what she loses; the battle is over when she is
            h = term[::10]; end = dn[::10]; self.extra = np.repeat(W["dealt"] * h[:, 1] + end * W["place"] * (1 - h[:, 6]), 10).astype(np.float32); live &= ~end
        if self.a.p_open:
            cut = self.short & self.fresh & live & (self.v.over == 0) & (self.v.w[:, 4:8].copy().view(np.int32)[:, 0] >= self.a.open_secs * 20)      # World.tick
            if cut.any(): s = np.flatnonzero(np.repeat(cut, 10) & self.up & ~self.old); self.left = s, self.v.obs[s].copy(); live &= ~cut      # not the end of the battle: the value function says what was still to come
        if self.a.p_late: self.keep(live)
        for e in np.flatnonzero(~live | (self.v.over > 0)):
            sl = slice(e * 10, e * 10 + 10); self.start[sl] = True; dn[sl] = True; self.fresh[e] = self.many[e] = True; self.short[e] = bool(self.a.p_open) and self.rng.random() < self.a.p_open
            if self.a.p_late and self.rng.random() < self.a.p_late and self.late(e, sl):
                if self.a.styles: self.restyle(e)
                continue
            self.v.reset(int(e)); self.bot[sl] = self.v.cfg[e][2][:, 0] > .5; self.old[sl] = self.draw(e) & ~self.bot[sl]; self.up[sl] = ~self.bot[sl]
            if self.a.styles: self.restyle(e)
        return term, dn

    LATE, KEEP = 4, 256
    def keep(self, live):
        """save the battles that just came down to LATE players with a learner among them"""
        few = self.v.w[:, 8:12].copy().view(np.int32)[:, 0] <= self.LATE      # World.nalive
        for e in np.flatnonzero(few & self.many & self.fresh & live & (self.v.over == 0)):
            sl = slice(e * 10, e * 10 + 10); b = self.bank[int(e >= self.nb)]; x = (self.v.w[e].copy(), self.v.cfg[e], self.bot[sl].copy(), self.up[sl].copy())
            if len(b) < self.KEEP: b.append(x)
            else: b[int(self.rng.integers(self.KEEP))] = x
        self.many &= ~few

    def late(self, e, sl):
        """battle e goes on from a saved endgame, with other dice"""
        b = self.bank[int(e >= self.nb)]
        if not b: return False
        w, cfg, bot, up = b[int(self.rng.integers(len(b)))]; v = self.v; v.w[e] = w; v.w[e, 28:32] = np.array([self.rng.integers(1, 2 ** 31)], np.uint32).view(np.uint8); v.cfg[e] = cfg; v.over[e] = 0      # World.rng
        self.bot[sl] = bot; self.up[sl] = up; self.old[sl] = self.draw(e) & up; self.fresh[e] = self.many[e] = False
        if not (up & ~self.old[sl]).any(): self.old[sl] = False
        for i in np.flatnonzero(up): v.L.fs_obs1(v.ptr(e), int(i), v.obs[e * 10 + i])
        return True


def args(argv=None):
    ap = argparse.ArgumentParser(); A = ap.add_argument
    A("--run", required=True); A("--minutes", type=float, default=30); A("--envs", type=int, default=512); A("--steps", type=int, default=24); A("--epochs", type=int, default=2); A("--mb", type=int, default=2048); A("--threads", type=int, default=0)
    A("--lr", type=float, default=1.2e-3); A("--lr-end", type=float, default=2e-4); A("--gamma", type=float, default=.997); A("--lam", type=float, default=.97); A("--clip", type=float, default=.2); A("--ent", type=float, default=.008); A("--ent-end", type=float, default=.002); A("--super-floor", type=float, default=.01, help="least chance per decision of the super when it is ready, in training only"); A("--kl-target", type=float, default=.01, help="scale the learning rate so an update moves the policy by about this much, whatever --envs and --mb (0: off)"); A("--kl-stop", type=float, default=.03, help="end the update's epochs early past this KL")
    A("--brawler", default="Sniper"); A("--main-share", type=float, default=.5); A("--p-bots", type=float, default=.7); A("--p-old", type=float, default=.3); A("--bot-level", type=float, default=1.0)
    A("--delay", type=float, default=1.0, help="scale of the 1-5 ticks from frame to action"); A("--p-delay", type=float, default=.8); A("--lat", type=F.lat_range, default=F.LAT, metavar="LO,HI", help="ticks from frame to action, drawn per battle between these two (default 1,5; the bot's dev/tools/match_card.py says what live matches measured)"); A("--eyes", type=float, default=0.0, help="1: BrawlNet's recorded errors, 0: nothing is misread"); A("--teach", type=float, default=0.0, help="share of the decisions that become lessons"); A("--teach-k", type=int, default=16); A("--teach-reps", type=int, default=8); A("--teach-steps", type=int, default=10); A("--teach-temp", type=float, default=.02, help="how much better (in reward) an action must do to count e times as much"); A("--teach-w", type=float, default=.3); A("--teach-mb", type=int, default=512); A("--p-late", type=float, default=0.0, help="share of new battles that start from a saved endgame"); A("--hard", type=float, default=0.0, help="most extra damage and HP of the scripted opponents (.5 = up to 50 %%)"); A("--hard-win", type=float, default=.3, help="--hard: the share of wins it holds her at"); A("--mirror", type=float, default=0.0, help="share of battles on a map flipped left to right, top to bottom or both"); A("--weak-maps", type=float, default=0.0, help="0-1: how much more often she practices on the maps she wins least on"); A("--p-noloc", type=float, default=.15); A("--p-best", type=float, default=0.0, help="share of the scripted opponents that play at their best (fastsim.tough)"); A("--foes", default="", help="checkpoints, comma separated, that play some of the older selves' seats (--p-foes): a spoiler of --spoil"); A("--p-foes", type=float, default=.5); A("--spoil", default="", help="train opponents of this checkpoint: it plays Piper, the learners are paid for beating her"); A("--spoil-own", type=float, default=.3, help="--spoil: how much their own reward counts beside it"); A("--ease", type=float, default=0, help="the share of an enemy's walk that the computed aim does not lead by (.5: half the lead). Goes into the checkpoint, the scores and the export"); A("--see-shots", type=int, default=0, help="1: she notices when scripted opponents attack, as she does in the exam and live (fs_shots in fastsim.c)"); A("--shot-lag", type=int, default=0, help="ticks a shot leaves after the move of the same order, in the seats with delay (the live bot: 2, with brain_hold_aim 1)"); A("--p-open", type=float, default=0.0, help="share of battles that stop after --open-secs, so that openings are practiced more often"); A("--open-secs", type=float, default=30); A("--ema", type=float, default=0.0, help="save the average of the weights over updates in place of the last ones (.99 = about the last 100 updates)"); A("--top-adv", type=float, default=1.0, help="learn from this share of the decisions only: the ones that went most differently than expected"); A("--numbers", default="build", choices=["build", "current"], help="whose numbers the brawlers have (fastsim.numbers)")
    A("--styles", type=float, default=0.0, help="share of the learners other than Piper that get a random style: other reward weights, which the network reads (Piper: a quarter of it)"); A("--habits", type=int, default=0, help="1: she reads what each enemy did so far in this battle. The network gets more inputs, which the bot must make too"); A("--p-fixed", type=float, default=0.0, help="share of the scripted opponents that strafe to one side only")
    A("--strength", type=float, default=1.0, help="scale of the others' random damage, HP, speed and reload (fastsim.STRENGTH), which stands for their builds")
    A("--snap-min", type=float, default=3); A("--save-min", type=float, default=2); A("--eval-min", type=float, default=2); A("--init", default="", help="start from this checkpoint's weights"); A("--resume", type=int, default=0)
    A("--d", type=int, default=256, help="width of the network's trunk (race --set size compares); a resumed run keeps its own size"); A("--e", type=int, default=64); A("--deep", type=int, default=0, help="residual blocks behind the trunk"); A("--gru", type=int, default=0); A("--seed", type=int, default=0); A("--ticks", type=int, default=4, help="game ticks per decision: 4 learns to move faster than 2"); A("--amp", type=int, default=-1); A("--compile", type=int, default=0); A("--graph", type=int, default=0, help="1: CUDA graphs (fastest on a card; no --gru)"); A("--auto", type=int, default=0)
    A("--decisions", type=float, default=0, help="million decisions in place of --minutes: runs compare fairly whatever else the PC does"); A("--final", type=int, default=1, help="0: no battles at the end (race.py plays its own)"); A("--updates", type=int, default=0, help="stop after this many updates"); A("--secs", type=float, default=0, help="stop this long after the first update (tune.py)"); a = ap.parse_args(argv); a.now_hard, a.now_maps = 0.0, None
    if a.auto:
        p = work("tuned.json"); t = json.load(open(p)) if os.path.exists(p) else {}; print("speed settings from tune.py:", t.get("set") or "none saved, using the defaults")
        for k, v in (t.get("set") or {}).items(): setattr(a, k, v)
    return a


def graphed(f):
    """record what f() starts on the card -> (replay, f's outputs: the same tensors, refilled by each replay)"""
    s = torch.cuda.Stream()
    with torch.cuda.stream(s): [f() for _ in range(3)]      # allocations and one-time choices happen outside the graph, on its stream
    torch.cuda.synchronize(); g = torch.cuda.CUDAGraph()
    with torch.cuda.graph(g, stream=s): r = f()
    return g.replay, r


def note_start(out, a, u):
    """a line in the run's runs.jsonl for every start: when, from which commit (+ = with local edits), at which update and with which flags (config.json only has the last start's)"""
    def git(*c):
        try: return subprocess.run(["git", "-C", F.HERE, *c], capture_output=True, text=True, timeout=10).stdout.strip()
        except (OSError, subprocess.SubprocessError): return ""
    usual = vars(args(["--run", a.run])); now = {k: v for k, v in vars(a).items() if k != "now_maps" and usual.get(k) != v}
    row = dict(at=time.strftime("%Y-%m-%d %H:%M:%S"), commit=git("rev-parse", "--short", "HEAD") + ("+" if git("status", "--porcelain", "-uno") else ""), rules=F.RULES, update=u, flags=now)
    with open(os.path.join(out, "runs.jsonl"), "a") as f: f.write(json.dumps(row) + "\n")


def train(a, quiet=False):
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu"); cuda = dev.type == "cuda"; amp = cuda if a.amp < 0 else bool(a.amp); torch.manual_seed(a.seed); torch.set_float32_matmul_precision("high")
    if cuda: torch.backends.cudnn.benchmark = True
    F.use_numbers(a.numbers); F.habits(a.habits); L = F.lib(); L.fs_ticks(a.ticks); L.fs_shots(a.see_shots); mainb = F.rows()[0].index(a.brawler); out = work(a.run); os.makedirs(out, exist_ok=True); N = L.NOBS; last = os.path.join(out, "last.pt"); T = a.steps
    t_prev = dec = u = 0; snaps = []; ck = torch.load(last, map_location=dev, weights_only=False) if a.resume and os.path.exists(last) else None
    if ck: a.d, a.e, a.gru, a.deep = (ck["cfg"].get(k, 0) for k in ("d", "e", "gru", "deep"))      # a run keeps the size it began with
    styled = False
    def weights(p):
        """a checkpoint's weights for this run: with --styles, one that never practiced them plays the same whatever the style"""
        k = torch.load(p, map_location=dev, weights_only=False); return k, unstyled(k) if a.styles else k["net"]
    net_ = lambda: Net(L.S, a.d, a.e, a.gru, a.deep); net = net_().to(dev)
    if ck: net.load_state_dict(upgrade(unstyled(dict(ck, net=ck.get("raw") or ck["net"])) if a.styles else ck.get("raw") or ck["net"], net)); t_prev, dec, u = ck.get("secs", 0), ck["dec"], ck.get("upd", 0); snaps = [os.path.join(out, f) for f in sorted(os.listdir(out)) if f.startswith("s")]
    elif a.init: k, sd = weights(a.init); net.load_state_dict(upgrade(sd, net)); snaps.append(a.init); styled = bool(k.get("styles"))
    mark = dict(styles=1) if a.styles or styled or (ck and ck.get("styles")) else {}      # what is saved has practiced styles (net.unstyled)
    if a.styles and not (a.init or ck): net.load_state_dict(unstyled(dict(net=net.state_dict())))
    avg = net_().to(dev) if a.ema else None      # --ema: what is saved, shown and joins the league
    if avg: avg.load_state_dict(upgrade(ck["net"], avg) if ck else net.state_dict()); [p.requires_grad_(False) for p in avg.parameters()]
    best = avg or net; foes = [f for f in a.foes.split(",") if f]
    if a.spoil: a.p_bots = 1.0; assert not (a.teach or a.p_late or a.foes), "--spoil runs without --teach, --p-late and --foes"
    assert not (a.gru and a.top_adv < 1), "--top-adv does not run with --gru"
    graph = bool(a.graph) and cuda; assert not (a.gru and (graph or a.teach)), "--graph 1 and --teach do not run with --gru"
    opt = torch.optim.Adam(net.parameters(), a.lr, eps=1e-5, fused=cuda)
    net.floor = a.super_floor
    if ck: a.now_hard = min(ck["args"].get("now_hard", 0.0), a.hard)
    if ck and "opt" in ck and all(torch.equal(torch.tensor(v.shape), torch.tensor(net.state_dict()[k].shape)) for k, v in ck["net"].items() if k in net.state_dict()) and len(ck["net"]) == len(net.state_dict()): opt.load_state_dict(ck["opt"])      # a run from before a change of the inputs starts with fresh steps
    for q in opt.param_groups: q["lr"] = torch.tensor(a.lr, device=dev) if graph else a.lr; q["capturable"] = graph
    old = net_().to(dev); old.load_state_dict(net.state_dict())
    if a.spoil: old.load_state_dict(upgrade(weights(a.spoil)[1], old))
    json.dump({k: v for k, v in vars(a).items() if k != "now_maps"}, open(os.path.join(out, "config.json"), "w")); note_start(out, a, u); fwd = torch.compile(net) if a.compile else net
    n = a.envs // 2; G = [Group(a, mainb, n, a.seed + 1 + 100 * u + g, dev) for g in range(2)]; S = n * 10; pool = cf.ThreadPoolExecutor(1); w = np.array([W[k] for k in F.TERMS], np.float32); ob = torch.float16 if cuda else torch.float32
    zeros = lambda t, *s, ty=torch.float32: torch.zeros((2, t, S) + s, dtype=ty, device=dev)      # group, step, seat
    X = dict(O=zeros(T, N, ty=ob), A=zeros(T, 4, ty=torch.long), LP=zeros(T), V=zeros(T + 1), R=zeros(T), D=zeros(T), ADV=zeros(T), RET=zeros(T), OK=zeros(T, ty=torch.bool), ST=zeros(T, ty=torch.bool)); B = [{k: x[g] for k, x in X.items()} for g in range(2)]
    H = [[torch.zeros((1, S, max(a.gru, 1)), device=dev) for _ in range(2)] for _ in range(2)]; H0 = [None, None]; hist = collections.deque(maxlen=20000 if a.weak_maps else 3000); log = open(os.path.join(out, "log.jsonl"), "a"); t0 = time.time(); tsnap = tl = tsave = t0; dec0 = dec; rng = np.random.default_rng(a.seed + 2 + u); up = lambda x: torch.as_tensor(x).to(dev, non_blocking=True); ac = lambda: torch.autocast(dev.type, torch.bfloat16, enabled=amp, cache_enabled=not graph); u0 = u
    hp = torch.tensor([0., 1., a.ent], device=dev)      # advantage mean and deviation, entropy weight of this update
    def gae():
        g_ = torch.zeros((2, S), device=dev)
        for t in range(T - 1, -1, -1): nd = 1 - X["D"][:, t]; dl = X["R"][:, t] + a.gamma * X["V"][:, t + 1] * nd - X["V"][:, t]; g_ = (dl + a.gamma * a.lam * nd * g_) * X["OK"][:, t]; X["ADV"][:, t] = g_
        X["RET"].copy_(X["ADV"] + X["V"][:, :T])
    def grad(lg, vv, ba, l0, adv, ret):
        """one gradient step -> value loss, entropy, KL"""
        lp, en = logp_ent(lg, ba); vv = vv.float(); r = (lp - l0).exp(); adv = (adv - hp[0]) / hp[1]; pl = -torch.min(r * adv, r.clamp(1 - a.clip, 1 + a.clip) * adv).mean(); vl = .5 * (vv - ret).pow(2).mean(); loss = pl + .5 * vl - hp[2] * en.mean()
        opt.zero_grad(set_to_none=True); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), .5); opt.step(); return torch.stack([vl.detach(), en.mean().detach(), ((r - 1) - (lp - l0)).mean().detach()])
    def learn(j):
        O, *z = (X[k].flatten(0, 2)[j] for k in ("O", "A", "LP", "ADV", "RET"))
        with ac(): lg, vv, _ = fwd(O)
        return grad(lg, vv, *z)
    if graph:
        nb = int(np.ceil(n * a.p_bots)); M, Mo = 3 * nb + 10 * (n - nb), n if a.spoil else 9 * (n - nb) if a.p_old > 0 else 0      # the most learners and older selves a group can hold: a graph's sizes are fixed, spare places read and write row S
        go, gi, gj, jb = torch.zeros((S + 1, N), dtype=ob, device=dev), torch.full((M,), S, device=dev), torch.full((Mo,), S, device=dev), torch.zeros(a.mb, dtype=torch.long, device=dev)
        def policy():
            row = lambda z, ix: torch.zeros((S + 1,) + z.shape[1:], dtype=z.dtype, device=dev).index_copy_(0, ix, z)[:S]
            with ac():
                (x, lp, val), _ = act(net, go[gi]); y = act(old, go[gj])[0][0] if Mo else x[:0]
            return row(torch.cat([x, y]), torch.cat([gi, gj])).int(), row(lp, gi), row(val, gi)
        run_pi, out_pi = graphed(policy); run_gae, _ = graphed(gae)
        ws = [p.detach().clone() for p in net.parameters()]; os_ = {p: {k: v.clone() for k, v in s.items()} for p, s in opt.state.items()}
        run_mb, out_mb = graphed(lambda: learn(jb))
        with torch.no_grad():      # recording took real gradient steps on empty data: put the weights and Adam's memory back, in place (the graph holds their addresses)
            for p, w0 in zip(net.parameters(), ws): p.copy_(w0)
            for p, s in opt.state.items():
                for k, v in s.items(): v.copy_(os_[p][k]) if p in os_ else v.zero_()
        def step_pi(q, m):
            """the graph on group q's observations for the seats m (its older selves beside them) -> actions, log-prob, value of every seat"""
            pad = lambda s, k: torch.from_numpy(np.concatenate([np.flatnonzero(s), np.full(k - s.sum(), S)])); go[:S].copy_(q.pin.to(dev, non_blocking=True)); gi.copy_(pad(m, M))
            if Mo: gj.copy_(pad(q.up & q.old, Mo))
            run_pi(); return out_pi
    def infer(g, q, t):
        """the policy (and the league seat's older self) picks group g's actions for step t; its battles then step on the CPU"""
        m = q.up & ~q.old; b = B[g]
        if a.teach:
            v_ = q.v.obs; s = np.flatnonzero(m); s = s[~v_[s, F.STYLE].any(1)] if a.styles else s; k = min(len(s), int(np.ceil(a.teach * len(s)))); s = s[(v_[s, S0["NME"] + 1] > .5) | (v_[s, SHOT] > .5)]; s = rng.choice(s, min(len(s), k), replace=False)      # where an enemy or a shot is in sight: elsewhere the actions hardly differ
            if len(s):
                o = q.pin[torch.from_numpy(s)].to(dev)
                with torch.no_grad(), ac(): lg = net(o)[0]
                q.ask = (s.astype(np.int32), o.to(ob).cpu(), draw(lg, a.teach_k).cpu().numpy().astype(np.int32))
        if graph:
            x, lp, val = step_pi(q, m); b["O"][t].copy_(go[:S]); b["A"][t].copy_(x); b["LP"][t].copy_(lp); b["V"][t].copy_(val); b["OK"][t] = up(m); q.full = x.cpu().numpy(); return
        o = b["O"][t]; o.copy_(q.pin.to(dev, non_blocking=True)); ix = up(np.flatnonzero(m)); io = np.flatnonzero(q.up & q.old)      # act on the rounded numbers the update will read: rounding can open or shut "an enemy is in reach", and the action then has another chance
        if a.gru: st = up(q.start); H[g][0] = H[g][0] * (~st)[None, :, None]; H[g][1] = H[g][1] * (~st)[None, :, None]; b["ST"][t] = st
        with ac():
            (x, lp, val), h = act(net, o[ix], H[g][0][:, ix] if a.gru else None)
            if len(io): jo = up(io); (y, _, _), h2 = act(old, o[jo], H[g][1][:, jo] if a.gru else None)
        if a.gru:
            H[g][0][:, ix] = h.float()
            if len(io): H[g][1][:, jo] = h2.float()
        for k, z in (("A", x), ("LP", lp), ("V", val)): b[k][t].index_copy_(0, ix, z.to(b[k].dtype))
        b["OK"][t] = up(m); full = torch.zeros((S, 4), dtype=torch.long, device=dev); full.index_copy_(0, ix, x)
        if len(io): full.index_copy_(0, jo, y)
        q.full = full.to("cpu").numpy().astype(np.int32)
    lrk = ck.get("lrk", 1.0) if ck else 1.0; S0 = L.S; gain = 0.0; SHOT = S0["NME"] + S0["KE"] * S0["FE"] + S0["KU"] * S0["FU"]
    state = lambda: dict(**mark, **({"raw": {k: v.clone() for k, v in net.state_dict().items()}} if avg else {}), lrk=lrk, ticks=a.ticks, dec=dec, upd=u, secs=t_prev + time.time() - t0, args=vars(a))
    while True:
        el = t_prev + time.time() - t0; fr = min(1, dec / 1e6 / a.decisions if a.decisions else el / 60 / a.minutes)
        if fr >= 1 or (a.updates and u - u0 >= a.updates) or (a.secs and u - u0 > 2 and time.time() - t0 > a.secs): break
        if quiet and u == u0 + 1: t0, dec0 = time.time(), dec      # the first update warms up
        if a.gru: H0 = [H[g][0].clone() for g in range(2)]
        for b in B: b["R"].zero_(); b["D"].zero_()
        def done_step(g, t):
            term, dn = G[g].fut.result(); G[g].fut = None; r = term @ w
            if a.styles: r = G[g].pay
            if a.spoil: r = a.spoil_own * r + G[g].extra
            B[g]["R"][t] = up(r); B[g]["D"][t] = up(dn.astype(np.float32))
            if G[g].left:      # an opening that stopped there: what the value function still expected
                s, o = G[g].left
                with torch.no_grad(), ac(): B[g]["R"][t].index_add_(0, up(s), a.gamma * net(up(o))[1].float())
        for t in range(T):
            for g, q in enumerate(G):
                if q.fut is not None: done_step(g, t - 1)
                infer(g, q, t); q.fut = pool.submit(q.step)
        for g, q in enumerate(G): done_step(g, T - 1)
        with torch.no_grad(), ac():
            for g, q in enumerate(G):
                if graph: B[g]["V"][T].copy_(step_pi(q, q.up & ~q.old)[2]); continue
                m = up(q.up & ~q.old); o = q.pin.to(dev, non_blocking=True); z = [net(o[k:k + 16384], H[g][0][:, k:k + 16384] if a.gru else None)[1].float() for k in range(0, S, 16384)]; B[g]["V"][T] = torch.cat(z) * m
        run_gae() if graph else gae()
        ok = X["OK"].flatten(); c = lambda k: torch.cat([b[k] for b in B], 1); nk = int(ok.sum()); dec += nk; ent = a.ent + (a.ent_end - a.ent) * fr
        lr = lrk * (a.lr + (a.lr_end - a.lr) * fr)
        for q in opt.param_groups:
            if graph: q["lr"].fill_(lr)
            else: q["lr"] = lr
        st = []; stop = False; g2 = X["ADV"].flatten()[ok]
        if a.top_adv < 1: far = (X["ADV"].flatten() - g2.mean()).abs(); ok = ok & (far >= torch.quantile(far[ok][torch.randperm(nk, device=dev)[:1 << 20]], 1 - a.top_adv)); nk = int(ok.sum()); g2 = X["ADV"].flatten()[ok]      # quantile takes 16 M numbers at most
        hp.copy_(torch.stack([g2.mean(), g2.std() + 1e-6, torch.tensor(ent, device=dev)]))
        if a.gru: bl, bg, br, mk = c("LP"), c("ADV"), c("RET"), c("OK")
        for ep in range(a.epochs):
            if stop: break
            i0 = len(st)
            if a.gru: parts = torch.randperm(2 * S, device=dev).split(max(64, a.mb // T))
            else: parts = torch.nonzero(ok)[:, 0][torch.randperm(nk, device=dev)]; parts = (parts if nk >= a.mb or not graph else parts.repeat(a.mb // nk + 1)[:a.mb]).split(a.mb)
            for j in parts:
                if not a.gru and len(j) < (a.mb if graph else a.mb // 2) and len(parts) > 1: continue
                if a.gru:
                    O = torch.cat([B[0]["O"][:, j[j < S]], B[1]["O"][:, j[j >= S] - S]], 1); j = torch.cat([j[j < S], j[j >= S]]); sel = mk[:, j].reshape(-1); h0 = torch.cat(H0, 1)[:, j]; sta = c("ST")[:, j]; f = lambda z: z[:, j].flatten(0, 1)[sel]
                    with ac(): lg, vv = net.seq(O, h0, sta)
                    st.append(grad([l[sel] for l in lg], vv[sel], f(c("A")), f(bl), f(bg), f(br)))
                elif graph: jb.copy_(j); run_mb(); st.append(out_mb.clone())
                else: st.append(learn(j))
            kl = float(torch.stack(st)[i0:, 2].mean()); stop = kl > a.kl_stop
        if a.teach and any(q.lessons for q in G):
            L_ = [x for q in G for x in q.lessons]; O, x, z = torch.cat([l[0] for l in L_]).to(dev), up(np.concatenate([l[1] for l in L_])).long(), up(np.concatenate([l[2] for l in L_])); tl_ = []
            for q in G: q.lessons = []
            for j in torch.randperm(len(O), device=dev).split(a.teach_mb):
                if len(j) < a.teach_mb // 2 and len(tl_): continue
                with ac(): lg, _, _ = net(O[j])
                loss = a.teach_w * -(torch.softmax(z[j] / a.teach_temp, 1) * logp_many(lg, x[j])).sum(1).mean(); opt.zero_grad(set_to_none=True); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), .5); opt.step(); tl_.append(loss.detach())
            gain = float((torch.softmax(z / a.teach_temp, 1) * z).sum(1).mean() - z.mean())      # reward a lesson's pick has over the policy's average action
        if a.kl_target: lrk = float(np.clip(lrk * (1.15 if kl < a.kl_target / 1.5 else 1 / 1.3 if kl > a.kl_target * 1.5 else 1), .1, 2))
        if avg: k_ = min(a.ema, (1 + u - u0) / (10 + u - u0)) if not ck else a.ema; torch._foreach_lerp_(list(avg.parameters()), list(net.parameters()), 1 - k_)
        u += 1; now = time.time(); el = t_prev + now - t0
        for q in G: hist.extend(q.hist); q.hist = []
        if a.hard and len(hist) >= 300: r_ = list(hist)[-1000:]; a.now_hard = float(np.clip(a.now_hard + (.004 if np.mean([x[0] < 1.5 for x in r_]) > a.hard_win else -.004), 0, a.hard))
        if a.weak_maps and len(hist) >= 3000 and u % 10 == 0:
            z = np.array(hist); n_ = np.bincount(z[:, 2].astype(int), minlength=len(F.maps())); win = (np.bincount(z[:, 2].astype(int), z[:, 0] < 1.5, len(n_)) + 20 * (z[:, 0] < 1.5).mean()) / (n_ + 20); p_ = (1 - win) ** 4; a.now_maps = (1 - a.weak_maps) / len(p_) + a.weak_maps * p_ / p_.sum()      # a map's own share of wins, pulled to the mean of all by 20 battles
        if now - tsnap > a.snap_min * 60: tsnap = now; p = os.path.join(out, "s%07d.pt" % u); save(best, p, ticks=a.ticks, dec=dec, **mark); snaps.append(p)
        if (snaps or foes) and u % 10 == 0 and not a.spoil: k = len(snaps); lo = max(0, k - 12) if rng.random() < .7 else 0; old.load_state_dict(upgrade(weights(foes[int(rng.integers(len(foes)))] if foes and (not snaps or rng.random() < a.p_foes) else snaps[int(rng.integers(lo, k))])[1], old))
        if now - tsave > a.save_min * 60: tsave = now; save(best, last + ".tmp", opt=opt.state_dict(), **state()); os.replace(last + ".tmp", last)
        if not quiet and (now - tl > a.eval_min * 60 or u == u0 + 1):
            tl = now; h = np.array(hist)[-3000:] if hist else np.zeros((1, 3)); s = torch.stack(st).mean(0).tolist(); row = dict(**({"hard": round(a.now_hard, 2)} if a.hard else {}), min=round(el / 60, 1), upd=u, dec=dec, dps=int((dec - dec0) / (now - t0)), train_rank=round(float(h[:, 0].mean()), 2), train_win=round(float((h[:, 0] < 1.5).mean()), 3), lr=round(lr, 6), **({"gain": round(gain, 3)} if a.teach else {}), vl=round(s[0], 3), ent=round(s[1], 2), kl=round(s[2], 4), **({} if a.spoil else {"ev_" + k: z for k, z in evaluate(best, dev, mainb, 256, lat=a.lat, ease=a.ease).items()}))
            print(json.dumps(row), flush=True); log.write(json.dumps(row) + "\n"); log.flush()
    sp = (dec - dec0) / (time.time() - t0); pool.shutdown()
    if quiet: return sp
    save(best, last, opt=opt.state_dict(), **{k: v for k, v in state().items() if k != "lrk"}); net = best
    if a.final and not a.spoil: print("done", dec, json.dumps(evaluate(net, dev, mainb, 1024, lat=a.lat, ease=a.ease)), "eyes", json.dumps(evaluate(net, dev, mainb, 1024, eyes=1.0, lat=a.lat, ease=a.ease)), "clean", json.dumps(evaluate(net, dev, mainb, 1024, delay=0)), "noloc", json.dumps(evaluate(net, dev, mainb, 512, loc=0, lat=a.lat, ease=a.ease)))
    return sp


if __name__ == "__main__": train(args())
