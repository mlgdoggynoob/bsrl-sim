"""train_ppo.py with the collection split over processes: same PPO + BC, KL anchor, PFSP league, evals and output
files; checkpoints load both ways (--resume a train_ppo checkpoint here and the other way round).

    python -m train_fast --run fast_t --smoke [train_ppo flags]     # outputs $SIM_WORK/runs/fast_t/

What changes (HISTORY 69):
* --workers processes (forked before CUDA starts, no torch use) each own a slice of the instances: MAEnv poll / send,
  the observation (fast_obs.FastObsV5: ObsV5.build with its per-agent loops vectorised, same observations for the
  same RNG state), priv, cond, the battle setup (battle_fn) and, on the worker with instance 0, the replay recorder.
  Rows go to the main process through shared memory (one block per worker), actions come back through a pipe.
* The main process only acts and trains: whatever workers are ready is batched into ONE forward
  (fast_act.StackedActor: stacked weights cached between polls, hand-written batched forward, one upload / download).
  While it acts on one batch the other workers' instances keep stepping.
* --overlap-update (default OFF, a behaviour change): the PPO update runs in a thread while the next rollout is
  collected; that rollout's rows are acted by a frozen copy (anet) with the weights from before the update until the
  thread ends, then with the new ones (data at most one update stale; each row's logp / value come from the weights
  that acted on it, so the PPO ratio covers it). The update trains on copies of the rollout's rows (update_tensors):
  until issue #82 they shared memory with the buffer on CPU runs, so the next rollout overwrote logp / grid under the
  thread (r50: kl_bc 3.1, clipfrac 0.93 in 4 updates). Not yet re-run on a host since that fix: compare kl_bc /
  clipfrac with a flag-off run before a long run. Evals and checkpoints are only started between updates in this mode.
Statistically the same algorithm, not bit-identical: every worker has its own battle / noise RNG streams, the rows
of one forward come from whichever instances were ready, and actions are sampled by Gumbel-max (fast_act.sample).
Non-acting heads (--vlive, --aux-w, --int-adv's intent value): as train_ppo (its helpers: targets / readouts in prepare(), losses in train()); the
aux labels (env_v5.Env.aux_now) are computed in the workers next to priv and reach the main process in a second shared
memory block; the replay readout (train_ppo.aux_readout of the recorded row) goes back with the actions.
Intents (--intent-scale > 0, --p-plan, --eval-plan: train_ppo's flags): env_v5.Env.intents (and the rule planner) runs in
the workers (train_ppo.policy_s, after the observation build), so the block reaches the main process inside s and both
trainers share one implementation; the planner's reasons go into the worker's replay frames.
Gadgets (--gadgets 1, train_ppo's flag): the workers' battle_fn adds the loadouts (env_v5.with_gadgets) and their
observation build gets env_v5.Env.gadget (self 3).
Star powers (--star-powers 1, train_ppo's flag): the workers' battle_fn adds env_v5.with_star_powers (not observed).
Gears (--gears 1, train_ppo's flag): the workers' battle_fn adds env_v5.with_gears (not observed).
Imitation rows (--imit-data / --imit-updates / --imit-w / --imit-chunks / --imit-burn, train_ppo's flags and helpers, all off):
the pretraining runs in the main process after the BC phase (resumed runs: before the first rollout); --imit-w adds the term
to every minibatch (in the update thread with --overlap-update, which is then the only user of the imitation rng).
Hypercharge (--hyper 1, train_ppo's flag): the same with env_v5.with_hyper and env_v5.Env.hyper (self 4).
Hard scenarios (--eval-scenarios): every worker records its scenario episodes (scenarios.Recorder) and sends their
index entries; the main process writes replays/scn/index.json and, at the eval's end, scenarios.jsonl.
Curriculum (--curriculum STEP, default 0 = off; notes/curriculum.md): every training battle is a curriculum.py duel of the
current step (or a replayed earlier one, --curr-plr weights), kind "curr" (BC: "bc", player 0's native AI labels);
step 8 plays the usual battles below (Showdown vs natives / league, every map unless --loc; natives led at a fraction
from the step's "lead"; tag "cstep") plus the replays. The instances boot the step's arena (none: the shipped game),
native profile (--native-profile is replaced by the step's) and reward overrides
(curriculum.DUEL_REWARD: place / win 0; --reward-w on top), evals unchanged
(the first location, plain instances). After each update the step's gate is checked on its last --curr-gate-n
episodes (progress.jsonl curr_*); a passed step moves on in place or, when the next step boots other instances, the
run saves ckpt_last.pt (with the curriculum state "curr") and exits 3: launch_curriculum.sh relaunches with --resume.
A passed last step (8) keeps training (logged once). A step with "intents" sets --intent-scale 0
to curriculum.INTENT_SCALE. A resumed checkpoint's step wins over --curriculum.
Code both trainers run the same way (flags, run folder / resume / checkpoints / league / files, transitions and episode
rows, update loop, progress / eval rows, eval battle cfg, battle_fn's additions) is in trainer_common.py; the main process
keeps the GRU state per agent in a trainer_common.HidStore.
Code: worker side = Battles (a worker's battle_fn: eval / curriculum / map / teams / league / native battles), worker_env,
worker_rows (a poll's rows into shared memory), worker (the loop); main side = Learner: __init__ (run folder, resume,
curriculum, league draw, start_workers, learner, files), collect (receive / transitions / act / reply / take_episodes /
eval_tick / coll_stats), update (prepare / train / compact / finish_update: end_bc, league, curriculum_gate, log_row),
start_eval / finish_eval, save, run (boot, loop, shutdown; returns 3 for a curriculum relaunch).
progress.jsonl: all train_ppo fields; t_poll_build_act_rest = [main waiting for workers, build per worker (mean),
act, rest] (workers run in parallel, so they no longer add up to the collect time) + "t_fast" (more timers) and
"wall_dps" (learner decisions per wall second incl. the update).
"""
import argparse, json, mmap, os, signal, subprocess, sys, threading, time, traceback
import multiprocessing as mp
from multiprocessing.connection import wait as mp_wait
import numpy as np
import torch
import trainer_common as TC
from trainer_common import UPD_KEYS, HidStore

HERE = os.path.dirname(os.path.abspath(__file__))


def parse(argv=None):
    """train_ppo's flags (same names / defaults) + the new ones at the end"""
    ap = argparse.ArgumentParser()
    TC.base_flags(ap)                                # --run .. --slider-scale (trainer_common)
    from train_ppo import slider_flags, head_flags, scenario_flags, intent_flags, imit_flags
    slider_flags(ap); head_flags(ap); scenario_flags(ap); intent_flags(ap)   # sliders; --vlive / --aux-w; --eval-scenarios; --intent-scale
    imit_flags(ap)                                   # --imit-data / --imit-updates / --imit-w / --imit-chunks / --imit-burn
    ap.add_argument("--reward-w", default="", help='JSON overrides of maenv.REWARD_W, e.g. {"taken": -0.25, "dealt": 0.3, "shots": -0.03} (HISTORY 77)')
    ap.add_argument("--noise", type=int, default=1, help="ObsV5 vision noise + latency (2: NOISE_2M, BSRL two-model vision)")
    TC.episode_flags(ap)                             # --eval-min, --eval-episodes, --max-ticks, --seed
    ap.add_argument("--min-ready", type=int, default=0, help="instances per worker poll (0 = all of the worker's)")
    ap.add_argument("--max-wait", type=float, default=0.004, help="a worker poll waits this long after its first ready instance")
    TC.league_flags(ap)                              # --resume, --smoke, --sp, --league-*, --base, --evalb-episodes
    ap.add_argument("--eval-n", type=int, default=99, help="instances that play the evals (the rest keep training)")
    TC.pfsp_flags(ap)                                # --opp-slots, --opp-hold, --pfsp-p
    # new
    ap.add_argument("--workers", type=int, default=0, help="collection processes (0 = one per 2 instances)")
    ap.add_argument("--overlap-update", type=int, default=0, help="1 = train while collecting the next rollout (data up to one update stale; "
                    "r50 broke with it before the issue #82 fix, not re-verified since: compare kl_bc / clipfrac with a flag-off run first)")
    ap.add_argument("--smoke-n", type=int, default=2, help="instances for --smoke")
    # BSRL P6 (sim_plan; all off by default = s4 unchanged)
    ap.add_argument("--cmd-vel", type=int, default=0, help="1 = own velocity in the obs = commanded move x speed, as live (A2)")
    ap.add_argument("--cube-shaping", type=float, default=0.0, help="K: cube reward = K x (gamma x held_after - held_before) (B3)")
    ap.add_argument("--roster", default="", help="training battles' brawlers: '' = --brawler only, 'all' = env_v5.heroes(), or codes a,b,c (A3)")
    ap.add_argument("--opp-roster", default="", help="'' = off; 'all' = env_v5.heroes() or names a,b,c: in training battles every player "
                    "the learner does not play (native AI, league snapshots) gets a random brawler of it, the learner keeps --brawler")
    ap.add_argument("--main-share", type=float, default=1.0, help="P < 1 (needs --opp-roster): in BC and self-play battles a learner's seat plays --brawler "
                    "with chance P (one seat always), else a random --opp-roster brawler that is trained too: the league's snapshots then know "
                    "how to play the brawlers they are given. 1 = every learner seat on --brawler, snapshots on brawlers they never trained")
    ap.add_argument("--update-threads", type=int, default=0, help="torch threads for the PPO update when it does not overlap the "
                    "collection (the hosts wait then); 0 = unchanged (OMP_NUM_THREADS). 4 cores: 4")
    ap.add_argument("--eval-loc", default="", help="'' = the evals play the first location (as before); 'all' = eval seed k plays map (k - 1) mod the number of maps")
    ap.add_argument("--gamma-end", type=float, default=0.0, help="> 0: the discount goes from --gamma to this over --gamma-updates PPO updates (linear in the horizon 1 / (1 - gamma)); 0 = --gamma throughout")
    ap.add_argument("--gamma-updates", type=int, default=200, help="PPO updates of the --gamma-end ramp")
    ap.add_argument("--eval-opp-roster", type=int, default=0, help="1 = the eval battles vs native (eval / evalp) give players 1-9 "
                    "random --opp-roster brawlers, drawn from the battle's seed (the same draw for every checkpoint)")
    TC.native_flags(ap)                              # --native-profile, --native-lead
    # BSRL v2 Stage 2 (trio generalist; HISTORY 82)
    ap.add_argument("--p-team", type=float, default=0.0, help="share of training battles played in teams (rest solo)")
    ap.add_argument("--team-size", type=int, default=3, help="team size of team battles: 2, 3, or 0 = random 2-3")
    ap.add_argument("--eval-team", type=int, default=1, help="team size of the eval battles (1 = solo, as before)")
    ap.add_argument("--gen", type=int, default=0, help="1 = instances boot generated layouts (env_v5.use_genmaps), played with --p-gen")
    ap.add_argument("--p-gen", type=float, default=0.5)
    TC.card_flags(ap, ("star-powers", "gears", "gadgets", "hyper"))
    TC.gpu_flags(ap)                                 # --tf32, --cudnn-bench, --amp (all off: fp32 as before)
    ap.add_argument("--curriculum", type=int, default=0, help="STEP > 0: curriculum.py duels from this step (a resumed checkpoint's step wins); "
                    "a step change that needs new instances saves and exits 3 (launch_curriculum.sh)")
    ap.add_argument("--curr-plr", type=int, default=0, help="1 = earlier steps replay by their gap to the gate (PLR); 0 = uniform")
    ap.add_argument("--curr-gate-n", type=int, default=200, help="episodes of the current step per gate check")
    ap.add_argument("--curr-gate-off", type=int, default=0, help="1 = a step passes after --curr-gate-n episodes whatever the scores (plumbing tests)")
    a = ap.parse_args(argv)
    TC.smoke(a, a.smoke_n)
    TC.live_env(a)                                   # --live-numbers 1: NB_LIVE_NUMBERS=1 (live_numbers.py)
    a.workers = max(1, min(a.n, a.workers or (a.n + 1) // 2)); a.gamma0 = a.gamma
    if a.main_share < 1 and not a.opp_roster: ap.error("--main-share needs --opp-roster")
    if a.gamma_end and a.cube_shaping: ap.error("--gamma-end with --cube-shaping: the workers' shaping keeps the start discount")
    return a


def to_dev(x, dev, dt=torch.float32):
    """numpy -> tensor on dev that never shares memory with x. torch.as_tensor(x).to(dt) alone shares it on the CPU when
    x already has dtype dt (buffer logp / val float32, grid uint8): compact() and the next rollout then rewrite the rows
    the update trains on (issue #82: --overlap-update on a CPU run, kl_bc 3.1 and clipfrac 0.93 in 4 updates)"""
    return torch.as_tensor(x).to(device=dev, dtype=dt, copy=True)


def update_tensors(buf, n, dev):
    """the update's buffer rows 0..n-1 as tensors (UPD_KEYS), copies: logp / val are the acting weights' at collection
    (the PPO ratio's denominator), so they must stay the rollout's while compact() and the next collect reuse the rows"""
    return {k: to_dev(getattr(buf, k)[:n], dev, dt) for k, dt in UPD_KEYS}


def _check_update_copy():
    """issue #82: the update's tensors keep the rollout's rows (logp of the weights that acted, grid, ...) after compact()
    and the next rollout's rows overwrite the buffer, as with --overlap-update while the thread trains"""
    from train_ppo import Buffer
    buf = Buffer(64); n = 40; r = np.arange(n)
    buf.add(**{k: np.broadcast_to((r + 1).reshape((n,) + (1,) * len(sh)), (n,) + sh).astype(dt) for k, (sh, dt) in Buffer.F.items()})
    want = {k: getattr(buf, k)[:n].copy() for k, _ in UPD_KEYS}
    g = update_tensors(buf, n, torch.device("cpu"))
    for k, dt in UPD_KEYS:
        assert g[k].dtype == dt and not np.shares_memory(g[k].numpy(), getattr(buf, k)), k
    buf.compact([n - 3, n - 1])                     # prepare(); compact(): the pending rows move to the front
    nb = 30; buf.add(**{k: np.full((nb,) + sh, 99).astype(dt) for k, (sh, dt) in Buffer.F.items()})   # next rollout
    for k, _ in UPD_KEYS:
        assert np.array_equal(g[k].numpy(), want[k].astype(g[k].numpy().dtype)), k
    assert float(g["logp"][0]) == 1.0 and float(buf.logp[0]) == n - 2   # the ratio's row 0 is still the row that was trained
    print("update copy ok")


EVAL_STALL_S = 90 * 60   # an eval (8 + 8 battles on one plain instance: ~30-60 min) still open after this is reported as stalled


def eval_workers(a, pr, cut):
    """workers that get eval items: those holding an eval instance (the last --eval-n) that plays plain natives. A worker
    without one never plays its share (--native-profile none,human,hard,brutal on 2 workers: worker 1 has hard / brutal only),
    so the eval would never finish and block every later one (r54, 2026-11-29)."""
    import env_v5 as E
    return [w for w in range(len(cut) - 1) if any(i >= a.n - a.eval_n and E.plain_inst(pr, i) for i in range(cut[w], cut[w + 1]))]


def _check_eval_workers():
    from types import SimpleNamespace as NS
    import env_v5 as E
    pr = E.native_profiles("none,human,hard,brutal"); cut = np.linspace(0, 4, 3).round().astype(int)
    assert eval_workers(NS(n=4, eval_n=99), pr, cut) == [0]                       # worker 1 (hard, brutal) gets nothing
    assert eval_workers(NS(n=4, eval_n=99), None, cut) == [0, 1]                  # plain natives: every worker
    assert eval_workers(NS(n=4, eval_n=1), pr, cut) == []                         # the last instance is brutal: none (startup refuses)
    print("eval workers ok")


def _check_eval_clock():
    from train_ppo import eval_t_last, eval_age
    run = os.path.join(os.sep, "w", "runs", "r1")
    assert eval_t_last(None, None, run, 1000.0) == 1000.0                                          # fresh run: clock starts now
    assert eval_t_last(run + "/ckpt_last.pt", {"eval_age_s": 600.0}, run, 1000.0) == 400.0         # restart: keeps its age
    assert eval_t_last(run + "/ckpt_last.pt", {}, run, 1000.0) == 0.0                              # older checkpoint: eval first
    assert eval_t_last(run + "/ckpt_last.pt", {"eval_age_s": None}, run, 1000.0) == 0.0            # saved mid-eval: redo it
    assert eval_t_last("/w/runs/r0/ckpt_u0100.pt", {"eval_age_s": 600.0}, run, 1000.0) == 0.0      # another run's checkpoint
    assert eval_age({"active": False, "t_last": 400.0}, 1000.0) == 600.0 and eval_age({"active": True, "t_last": 0.0}, 9.0) is None
    print("eval clock ok")


def _check_diet():
    """--main-share, --eval-loc, --gamma-end: off = nothing drawn, nothing changed"""
    from types import SimpleNamespace as NS
    B = Battles.__new__(Battles); B.rng_o = np.random.default_rng(3); st0 = B.rng_o.bit_generator.state
    B.a = NS(main_share=1.0); assert B.mains([1, 4]) == {1, 4} and B.rng_o.bit_generator.state == st0
    B.a = NS(main_share=0.3); m = [B.mains(range(10)) for _ in range(400)]
    assert all(m) and 2.7 < np.mean([len(x) for x in m]) < 3.4                    # 10 x 0.3, never none
    class D:
        make_div = staticmethod(lambda location=None, chr=None: {"location": location, "chr": chr})
    B.D, B.E, B.oroster, B.elocs = D, NS(tag_n=lambda t: 10), [], ["A", "B", "C"]
    tag = {"loc": "A", "chr": ["Sniper"] * 10}; cfg = {"div": {"location": "A", "chr": tag["chr"]}, "tag": tag}; got = []
    B.a = NS(eval_loc="", eval_team=1, brawler="Sniper", native_lead=0, gadgets=0, star_powers=0, gears=0, hyper=0, eval_sliders="")
    for el in ("", "all"):
        B.a.eval_loc = el; B.evq = [(sd, "eval", None) for sd in (1, 2, 4)]
        got.append([(c["div"]["location"], c["tag"]["loc"]) for c in (B.eval_cfg(cfg, tag) for _ in range(3))])
    assert got == [[("A", "A")] * 3, [("A", "A"), ("B", "B"), ("A", "A")]] and tag["loc"] == "A", got
    a = parse(["--run", "t", "--gamma-end", "0.998", "--gamma-updates", "100", "--bc-updates", "20"])
    g = [TC.gamma_at(a, u) for u in (0, 20, 70, 120, 999)]
    assert abs(g[0] - 0.995) < 1e-9 and abs(g[1] - 0.995) < 1e-9
    assert abs(1 / (1 - g[2]) - 350) < 1e-6 and abs(g[3] - 0.998) < 1e-9 and g[3] == g[4]      # 200 -> 500 decisions
    assert TC.gamma_at(parse(["--run", "t"]), 500) == 0.995
    a.resume = "/w/runs/base/ckpt_last.pt"; a.gamma_from = TC.gamma_from(a, {"update": 5000}, "/w/runs/t")         # another run's checkpoint: ramp from its update
    assert a.gamma_from == 5000 and abs(TC.gamma_at(a, 5000) - 0.995) < 1e-9 and abs(TC.gamma_at(a, 5100) - 0.998) < 1e-9
    a.resume = "/w/runs/t/ckpt_last.pt"; assert TC.gamma_from(a, {"update": 5050, "args": {"gamma_from": 5000}}, "/w/runs/t") == 5000   # a restart goes on
    print("training diet ok")


# ------------------------------------------------------------------------------------------------ worker process
WORKER_SEED = 1000      # per-worker seed stride: worker w's battle / noise / MAEnv streams start at --seed + 1000 w
RNG_OPP, RNG_CURR = 11, 13   # rng_o = default_rng(--seed + 11 + 1000 w): --opp-roster's draws; rng_c (+ 13): the curriculum's
EP_KEEP, EP_DROP = 4096, 2048   # a worker's episode list: past EP_KEEP rows the oldest EP_DROP (sent already) go


class Battles:
    """worker w's battle_fn (instances lo..hi-1, local index li = global lo + li): train_ppo's battle_cfg with the eval
    queue evq and the main process's control state st, + rosters / generated maps / teams / --opp-roster / curriculum.
    Draws: rng_b (map, roster, teams, seed, league / native split, in that order), rng_o (--opp-roster), rng_c
    (curriculum), MAEnv's rng (battle_extras)."""

    def __init__(self, a, w, lo, hi, loc, st, evq):
        from nbpc import diversity as D
        import env_v5 as E, scenarios as SC
        self.D, self.E, self.SC, self.a, self.lo, self.st, self.evq = D, E, SC, a, lo, st, evq
        self.rng_b = np.random.default_rng(a.seed + TC.RNG_BATTLE + WORKER_SEED * w)
        self.kmix = [int(x) for x in a.kmix.split(",")]; self.M = a.opp_slots
        self.roster = E.heroes() if a.roster == "all" else [x for x in a.roster.split(",") if x]
        self.oroster = E.heroes() if a.opp_roster == "all" else [x for x in a.opp_roster.split(",") if x]
        self.rng_o = np.random.default_rng(a.seed + RNG_OPP + WORKER_SEED * w)   # --opp-roster's draws (rng_b's stay the same)
        self.locs = E.locations() if loc == "all" else [loc]; self.elocs = E.locations()   # --eval-loc all
        self.gen = E.use_genmaps(hi - lo) if a.gen else {}   # before WEnv: these instances boot generated layouts
        self.CU = None
        if a.curriculum:                                # every instance boots the step's arena (location GEN_BASE plays it)
            import curriculum as CU, arena
            self.CU = CU; ar = CU.STEPS[st["cstep"]]["arena"]; self.gen = {}
            E.use_genmaps(hi - lo, dirs=[arena.game_dir(ar)] if ar else [])   # none: the shipped game
            self.rng_c = np.random.default_rng(a.seed + RNG_CURR + WORKER_SEED * w)   # the curriculum's draws
        self.trio = E.trio_locations(self.locs)
        self.profiles = E.native_profiles(a.native_profile)   # --native-profile: global instance lo + i (evals: plain ones only)

    def opp_mix(self, cfg, learner, rng):
        """--opp-roster: every player not in learner gets a random oroster brawler (div chr and tag chr)"""
        E, oroster = self.E, self.oroster
        ch = [self.a.brawler if p in learner else str(oroster[int(rng.integers(len(oroster)))]) for p in range(E.tag_n(cfg["tag"]))]
        div = dict(cfg["div"]); div["chr"] = self.D.make_div(chr=ch)["chr"]
        return {**cfg, "div": div, "tag": {**cfg["tag"], "chr": ch}}

    def mains(self, seats):
        """the learner's seats that play --brawler: all of them, or with --main-share P each with chance P and at least one (rng_o)"""
        P = self.a.main_share
        if P >= 1: return set(seats)
        seats = list(seats); u = self.rng_o.random(len(seats))
        return {p for p, x in zip(seats, u) if x < P} | {seats[int(u.argmin())]}

    def teams(self, cfg, tag, size):
        """team battle: duo = random groups of 2 (+ the rest alone) in the 10-player battle; trio = the real Trio Showdown as
        env_v5.make_battle_fn: 12 players, 4 x 3, a trio location on the battle's map (brawlers added to 12)"""
        E, rng_b, trio = self.E, self.rng_b, self.trio
        if size == 3 and (not trio or tag["loc"] == E.GEN_BASE or tag["loc"] not in self.locs): size = 2   # no trio location for this map
        n = E.battle_n(size); div = dict(cfg["div"])
        if size == 3:
            chr_ = list(tag["chr"]) + [str(rng_b.choice(self.roster)) if self.roster else self.a.brawler for _ in range(n - len(tag["chr"]))]
            div = self.D.make_div(location=E.trio_for(tag["loc"], trio, rng_b), chr=chr_); tag = {**tag, "chr": chr_}
            g = [p // 3 + 1 for p in range(n)]
        else:
            g = [0] * n
            for k, p in enumerate(rng_b.permutation(n)[:n // size * size]): g[int(p)] = k // size + 1
        div["team_groups"] = g
        return {**cfg, "div": div, "tag": {**tag, "team_size": size, "groups": g, "n": n}}

    def units(self, g):
        """players grouped by team (a solo player = its own unit), shuffled"""
        u = {}
        for p in range(len(g)): u.setdefault(g[p] or 100 + p, []).append(p)
        return [u[k] for k in self.rng_b.permutation(sorted(u))]

    def __call__(self, rng, i):                         # --gadgets: MAEnv's rng, so rng_b's draws stay the same
        a, st = self.a, self.st
        cfg = self.battle_cfg(rng, i)
        if a.curriculum and "cstep" not in cfg["tag"] and not str(cfg["tag"].get("kind", "")).startswith("eval"):   # step 8's Showdown battle
            cfg = self.E.with_native_lead({**cfg, "tag": {**cfg["tag"], "cstep": st["cstep"]}}, float(self.rng_c.choice(self.CU.STEPS[st["cstep"]]["lead"])))
        return TC.battle_extras(a, cfg, rng)

    def battle_cfg(self, rng, i):
        """train_ppo.battle_cfg for local instance i: an eval item, a curriculum duel, else a training battle"""
        a, E, rng_b = self.a, self.E, self.rng_b
        li, i = i, self.lo + i; bc = self.st["bc"]
        tag, cfg = TC.base_battle(a, self.locs[0])
        if self.evq and not bc and i >= a.n - a.eval_n and E.plain_inst(self.profiles, i):   # evals stay on --brawler / the first location (comparable numbers)
            return self.eval_cfg(cfg, tag)
        if a.curriculum:
            c_ = self.CU.battle(self.st["cstep"], self.st["cplr"], self.rng_c, bc=bc)
            if c_ is not None: return c_            # None: step 8, the usual battle below
        if self.roster or len(self.locs) > 1 or self.gen: cfg = self.train_map(li, cfg, tag); tag = cfg["tag"]
        if a.p_team and rng_b.random() < a.p_team:
            cfg = self.teams(cfg, tag, a.team_size or int(rng_b.integers(2, 4))); tag = cfg["tag"]
        sd = TC.battle_seed(rng_b); n = E.tag_n(tag)
        if bc:
            if a.main_share < 1: cfg = self.opp_mix(cfg, self.mains(range(n)), self.rng_o); tag = cfg["tag"]
            return {**cfg, "seed": sd, "ctl": list(range(n)), "native_ctl": True, "tag": {**tag, "kind": "bc"}}
        if rng_b.random() < a.sp: return self.league_cfg(cfg, tag, sd, n)
        return self.native_cfg(cfg, tag, sd, n)

    def eval_cfg(self, cfg, tag):
        """the next eval item's battle (hard scenario: its own map / brawlers / teams)"""
        a = self.a
        sd, kd, pre = self.evq.pop(0); b = kd == "evalb"
        if kd == "evalscn": return self.SC.battle_cfg(pre)
        if a.eval_loc == "all":                     # map by seed: the same battle for every checkpoint
            lc = self.elocs[(sd - 1) % len(self.elocs)]; tag = {**tag, "loc": lc}; cfg = {**cfg, "div": self.D.make_div(location=lc, chr=tag["chr"]), "tag": tag}
        if a.eval_team > 1: cfg = self.teams(cfg, tag, a.eval_team); tag = cfg["tag"]
        if self.oroster and a.eval_opp_roster and not b: cfg = self.opp_mix(cfg, {0}, np.random.default_rng(sd)); tag = cfg["tag"]
        return TC.eval_battle(a, cfg, tag, sd, kd, pre, self.E.tag_n(tag))

    def train_map(self, li, cfg, tag):
        """A3: a random map (a generated layout on its instances with --p-gen) and random brawlers per training battle"""
        a, E, rng_b, locs, gen, roster = self.a, self.E, self.rng_b, self.locs, self.gen, self.roster
        g = gen.get(li) if li in gen and rng_b.random() < a.p_gen else None
        lc = E.GEN_BASE if g else locs[int(rng_b.integers(len(locs)))]
        if not g and li in gen and lc == E.GEN_BASE: lc = locs[(locs.index(lc) + 1) % len(locs)]   # shipped map not on this instance
        tag = {**tag, "loc": os.path.basename(os.path.dirname(g)) if g else lc,
               "chr": [str(x) for x in rng_b.choice(roster, 10)] if roster else tag["chr"]}
        return {**cfg, "div": self.D.make_div(location=lc, chr=tag["chr"]), "tag": tag}

    def league_cfg(self, cfg, tag, sd, n):
        """self-play: a league slot (drawn first), then the players it plays (teams: whole units, the learner at least one)"""
        rng_b = self.rng_b
        k = int(rng_b.integers(self.M))
        if any(tag["groups"]):                   # teams: a league snapshot plays whole units, the learner at least one
            us = self.units(tag["groups"]); opp = sorted(p for u in us[:int(rng_b.integers(0, len(us)))] for p in u)
        else:
            opp = sorted(rng_b.choice(n, int(rng_b.integers(0, 8)), replace=False).tolist())   # 0-7 players on the snapshot
        if self.oroster: cfg = self.opp_mix(cfg, self.mains(sorted(set(range(n)) - set(opp))), self.rng_o); tag = cfg["tag"]
        return {**cfg, "seed": sd, "ctl": list(range(n)), "tag": {**tag, "kind": "sp", "opp": opp, "slot": k, "snap": self.st["lname"][k]}}

    def native_cfg(self, cfg, tag, sd, n):
        """k learners (--kmix) vs the native AI (teams: k whole units, teamwork with itself)"""
        rng_b = self.rng_b
        k = int(rng_b.choice(self.kmix))
        if any(tag["groups"]):                       # vs native: the learner plays k whole units (teamwork with itself)
            us = self.units(tag["groups"]); ctl = sorted(p for u in us[:max(1, min(k, len(us) - 1))] for p in u)
        else:
            ctl = sorted(rng_b.choice(n, k, replace=False).tolist())
        if self.oroster: cfg = self.opp_mix(cfg, set(ctl), self.rng_o); tag = cfg["tag"]
        return {**cfg, "seed": sd, "ctl": ctl, "tag": {**tag, "kind": "k%d" % k}}


def worker_env(a, w, lo, hi, st, bat):
    """worker w's instances: env_v5.Env (battle ids unique over the workers) with the flags' class attributes"""
    import env_v5 as E
    from train_ppo import set_intents
    NW = a.workers

    class WEnv(E.Env):
        def _reset(self, i):                        # battle ids unique over the workers (agent id = battle << 4 | player)
            super()._reset(i)
            if self.I[i].state == "resetting": self.I[i].battle = self.battles * NW + w

    E.Env.slider_scale = a.slider_scale; E.Env.record = st["record"]
    rw = {**((bat.CU.STEPS[st["cstep"]].get("reward") or {}) if a.curriculum else {}), **(json.loads(a.reward_w) if a.reward_w else {})}   # --reward-w wins
    E.Env.cube_k, E.Env.cube_gamma = a.cube_shaping, a.gamma
    E.Env.slider_sample, E.Env.slider_norm = a.slider_sample, E.slider_norm(a.slider_norm); set_intents(a)
    profiles = bat.profiles
    return WEnv(hi - lo, bat, ticks=2, fair=True, max_ticks=a.max_ticks, verbose=True, seed=a.seed + WORKER_SEED * w, tag="pf%d_%d" % (os.getpid(), w),
                inst_env=(lambda li, f=E.profile_env(profiles): f(lo + li)) if profiles else None, reward_w=rw or None)


def worker_rows(a, env, ob, obs, ids, X, XA, rec, msg):
    """a poll's B agents: observation build, s | ent | grid | priv rows into X (shared memory), their net group
    (learner / eval copy / base / league slot), BC flag, respawn state (+ --aux-w: aux label rows in XA, the recorded row)
    -> the observation dict"""
    import fast_obs as FO
    from train_ppo import policy_s
    from fast_act import _OFF
    B = len(ids)
    o = ob.build(obs["vec"], obs["grid"], env.last_meta, ids, cmd=env.cmd_vel(ids) if a.cmd_vel else None, who=env.last_who,
                 gadget=env.gadget(ids) if a.gadgets else None, hyper=env.hyper(ids) if a.hyper else None)
    X[:B, :_OFF[1]] = policy_s(env, ids, o); X[:B, _OFF[1]:_OFF[2]] = o["ent"].reshape(B, -1)   # s = self | cond | intent
    X[:B, _OFF[2]:_OFF[3]] = o["grid"].reshape(B, -1); X[:B, _OFF[3]:_OFF[4]] = FO.priv_fast(env, ids)
    kind = [t["kind"] for t in env.last_tags]; isev = np.char.startswith(np.array(kind), "eval")
    opp = np.array([int(x) & 15 in t.get("opp", ()) for x, t in zip(ids, env.last_tags)], bool)
    sl = np.array([t.get("slot", 0) for t in env.last_tags])
    grp = np.where(~isev & ~opp, 0, np.where(isev & ~opp, 1, np.where(isev & opp, 2, 3 + sl)))   # learner / eval copy / base / league slot
    msg.update(ids=ids, grp=grp.astype(np.int8), isbc=np.array([k == "bc" for k in kind]), dead=env.dead(ids))
    if XA is not None: XA[:B] = env.aux_now(ids); msg["rec"] = rec.row(env, ids) if rec is not None else None
    return o


def worker(w, lo, hi, a, loc, out, conn, shm, init, ashm=None):
    """instances lo..hi-1 of the run (local index i = global lo + i). Loop: poll -> build -> rows into shm -> message ->
    wait for actions (+ control state) -> send. Never touches torch / CUDA."""
    signal.signal(signal.SIGTERM, signal.SIG_IGN); signal.signal(signal.SIGINT, signal.SIG_IGN)   # the main process stops us
    try:
        import env_v5 as E, obs_v5 as O, fast_obs as FO, scenarios as SC
        from train_ppo import Recorder, TR_X
        from fast_act import OBS_W
        st = dict(init); evq = []
        bat = Battles(a, w, lo, hi, loc, st, evq)
        env = worker_env(a, w, lo, hi, st, bat)
        ob = FO.FastObsV5(noise={1: O.NOISE, 2: O.NOISE_2M}.get(a.noise) if a.noise else None, seed=a.seed + WORKER_SEED * w)
        rec = Recorder(out) if lo == 0 else None
        srec = SC.Recorder(out) if a.eval_scenarios else None   # every scenario episode of this worker's instances
        X = np.frombuffer(shm, np.float32).reshape(-1, OBS_W); n_ep = 0; tw = np.zeros(4)   # poll / build / wait for main / messages
        XA = np.frombuffer(ashm, np.float32).reshape(-1, E.AUX_W) if a.aux_w else None     # --aux-w: aux label rows
        while True:
            t0 = time.perf_counter()
            obs, ids, tr = env.poll(min_ready=min(a.min_ready or (hi - lo), hi - lo), max_wait=a.max_wait)
            t1 = time.perf_counter(); B = len(ids); msg = {"B": B}
            if B: o = worker_rows(a, env, ob, obs, ids, X, XA, rec, msg)
            tw[0] += t1 - t0; tw[1] += time.perf_counter() - t1
            msg["tr"] = [(aid, rew, done, t.get("_act"), {k: t[k] for k in TR_X if k in t}) for (aid, rew, done, t, rank) in tr]
            msg["dropped"] = env.dropped; env.dropped = []
            msg["eps"] = env.episodes[n_ep:]; n_ep = len(env.episodes)
            if srec is not None: msg["scn_rep"] = [srec.finish(r) for r in msg["eps"] if r.get("scn")]   # the main writes the index
            msg["busy"] = len(evq) + sum(s.state != "idle" and (s.cfg or {}).get("tag", {}).get("kind", "").startswith("eval") for s in env.I)
            msg.update(ack=st["ver"], restarts=env.stats["restarts"], tw=tw.tolist())
            if len(env.episodes) > EP_KEEP: del env.episodes[:EP_DROP]; n_ep = len(env.episodes)   # sent already; the main keeps them
            t2 = time.perf_counter(); conn.send(msg); rep = conn.recv(); tw[2] += time.perf_counter() - t2; tw[3] += 1
            if rep is None: break
            A, ctl, xr = rep
            if ctl:                                     # the main's control state changed (+ eval items, rec_want)
                evq.extend(ctl.pop("eval", [])); st.update(ctl)
                env.record = st["record"]
                if rec is not None and st.pop("rec_want", False): rec.want = True
            if rec is not None and B: rec.frame(env, ids, o, A, st["upd"], x=xr)
            if srec is not None and B: srec.frame(env, ids, o, A)
            env.send(ids if B else [], A if B else [])   # also steps ready instances whose agents had no observation
        env.close()
    except EOFError:
        try: env.close()
        except Exception: pass
    except Exception:
        try: conn.send({"error": traceback.format_exc()})
        except Exception: pass
        try: env.close()
        except Exception: pass


def shutdown(conns, procs, waiting, timeout=120):
    """every worker gets None as the reply to its next (or current) message, closes its instances and exits"""
    for w in list(waiting):
        try: conns[w].send(None)
        except Exception: pass
    t_end = time.time() + timeout; left = {w for w, p in enumerate(procs) if p.is_alive()}
    while left and time.time() < t_end:
        for c in mp_wait([conns[w] for w in left], timeout=0.5):
            w = conns.index(c)
            try: c.recv(); c.send(None)
            except Exception: left.discard(w)
        left = {w for w in left if procs[w].is_alive()}
    for w in left:
        print("worker %d did not stop: killed (its game instances may be left running)" % w, flush=True); procs[w].kill()


# ------------------------------------------------------------------------------------------------ main process
POLL_TIMEOUT = 1.0      # s the main process waits for any worker message before it checks SIGTERM / the update thread again


class Learner:
    """the main process: __init__ sets up what the workers need and forks them (no CUDA yet), then the learner, league
    nets, actor and files; run() boots, loops collect -> update (in a thread with --overlap-update) and stops the
    workers. Control state (ctl) reaches each worker with its next reply when it changed (push)."""

    def __init__(self, a):
        self.a = a
        torch.manual_seed(a.seed); np.random.seed(a.seed)
        from nbpc.maenv import REWARD_W
        import env_v5 as E, obs_v5 as O
        self.E, self.O = E, O
        self.loc = a.loc or E.locations()[0]
        self.out = TC.run_dir(a, self.loc, {**REWARD_W, **(json.loads(a.reward_w) if a.reward_w else {})}, trainer="train_fast")
        # ---- what the workers need before they boot (no CUDA yet: they are forked)
        ck = torch.load(a.resume, map_location="cpu", weights_only=False) if a.resume else None
        self.upd, self.agent_steps = (ck["update"], ck["agent_steps"]) if ck else (0, 0)
        self.cur = self._curriculum(ck)
        self.rng_b = np.random.default_rng(a.seed + TC.RNG_BATTLE)
        self.M = M = a.opp_slots; self.league = TC.League(self.out, a, self.rng_b)
        self.lpath = [self.league.pick() for _ in range(M)] if self.league.pool else [None] * M
        self.lname = [os.path.basename(p) if p else None for p in self.lpath]
        self.pr = E.native_profiles(a.native_profile)
        if self.pr and not any(E.plain_inst(self.pr, i) for i in range(max(0, a.n - a.eval_n), a.n)):
            raise SystemExit("--native-profile: no eval instance plays plain natives (put none in the list or lower --eval-n)")
        self.NWk = a.workers; self.cut = np.linspace(0, a.n, self.NWk + 1).round().astype(int)
        if not eval_workers(a, self.pr, self.cut): raise SystemExit("no worker has a plain eval instance: evals could never finish")
        self.start_workers()
        # ---- GPU side (after the fork)
        self._learner(ck)
        self._league_nets()
        from fast_act import StackedActor
        self.anet = self.frozen(self.net.state_dict()) if a.overlap_update else self.net     # the weights that act
        self.actor = StackedActor(self.dev)
        self.ctl = self.ctl_state(); self.sent = [0] * self.NWk; self.extra = [dict() for _ in range(self.NWk)]
        self.ack, self.busy, self.restarts = [0] * self.NWk, [0] * self.NWk, [0] * self.NWk; self.tw = np.zeros((self.NWk, 4))
        from train_ppo import eval_t_last
        self.ev = {"active": False, "t_last": eval_t_last(a.resume, ck, self.out, time.time())}; a.gamma_from = TC.gamma_from(a, ck, self.out)   # a restart keeps its eval clock
        self.episodes = []; self.waiting = set()          # workers whose message has no reply yet
        self._collect_state()
        self.t0 = time.time(); self.n_ep = 0; self.ep_rows = []; self.stop = {"now": False}
        signal.signal(signal.SIGTERM, lambda *_: self.stop.__setitem__("now", True))
        self.th = {"t": None, "res": None}; self.t_wall = [time.time(), self.agent_steps]

    # ---------------------------------------------------------------- setup
    def _curriculum(self, ck):
        """--curriculum: the step (a resumed checkpoint's wins) decides the instances' arena, native profile, intents, maps"""
        a = self.a
        if not a.curriculum: return None
        import curriculum as CU, arena
        self.CU = CU
        cur = CU.Curriculum(a.curriculum, (ck or {}).get("curr"), plr=bool(a.curr_plr), gate_n=a.curr_gate_n, gate_off=bool(a.curr_gate_off))
        if not CU.built(cur.step): raise SystemExit("curriculum step %d is not built yet (curriculum.py STEPS)" % cur.step)
        a.native_profile = CU.STEPS[cur.step]["profile"]; ar = CU.STEPS[cur.step]["arena"]
        if CU.STEPS[cur.step].get("intents") and not a.intent_scale: a.intent_scale = CU.INTENT_SCALE   # workers' set_intents reads it
        if CU.STEPS[cur.step].get("showdown") and not a.loc: self.loc = "all"   # step 8: every map (evals stay on the first)
        if ar and not os.path.isdir(arena.game_dir(ar)): arena.build([ar])
        print("[curr] step %d: %s" % (cur.step, CU.STEPS[cur.step]), flush=True)
        return cur

    def cst(self):
        """the curriculum part of the control state"""
        return {"cstep": self.cur.step, "cplr": self.cur.replay_w()} if self.cur else {"cstep": 0, "cplr": {}}

    def ctl_state(self):
        return {"bc": self.bc(), "lname": list(self.lname), "upd": self.upd, "record": self.a.bc_updates > 0, "ver": 0, **self.cst()}

    def bc(self):
        return self.upd < self.a.bc_updates

    def start_workers(self):
        """fork the workers: worker w plays instances cut[w]..cut[w + 1]-1; its rows come back in its shared memory block"""
        a, E = self.a, self.E
        from fast_act import OBS_W
        ctx = mp.get_context("fork"); self.procs, self.conns, self.shms, self.ashms = [], [], [], []
        init = self.ctl_state(); cut = self.cut
        for w in range(self.NWk):
            shm = mmap.mmap(-1, max(1, (cut[w + 1] - cut[w]) * E.MAXN) * OBS_W * 4)     # anonymous shared: up to 12 agents per instance (trio)
            ashm = mmap.mmap(-1, max(1, (cut[w + 1] - cut[w]) * E.MAXN) * E.AUX_W * 4) if a.aux_w else None   # aux labels, same rows
            pc, cc = ctx.Pipe()
            p = ctx.Process(target=worker, args=(w, int(cut[w]), int(cut[w + 1]), a, self.loc, self.out, cc, shm, init, ashm), daemon=True)
            p.start(); cc.close(); self.procs.append(p); self.conns.append(pc); self.shms.append(np.frombuffer(shm, np.float32).reshape(-1, OBS_W))
            self.ashms.append(np.frombuffer(ashm, np.float32).reshape(-1, E.AUX_W) if ashm is not None else None)

    def _learner(self, ck):
        """the learner and its optimizers (+ the --resume checkpoint), the hero table, the imitation rows"""
        a, E, O = self.a, self.E, self.O
        from model import Policy
        from train_ppo import split_params, set_aim_lead, imit_open
        import scenarios as SC
        self.dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")   # CPU: plumbing checks (--smoke) only
        gm = TC.apply_gpu_flags(a, self.dev)
        if gm: print(gm, flush=True)
        self.net = Policy().to(self.dev); self.ref = self.bnet = self.enet = None; self.main_p, self.x_p = split_params(self.net)   # x_p: the heads that never act (own Adam)
        self.opt = torch.optim.Adam(self.main_p, lr=a.bc_lr, eps=1e-5); self.opt_x = torch.optim.Adam(self.x_p, lr=a.bc_lr, eps=1e-5)
        if ck: self.ref, self.bnet = TC.restore(ck, a, self.net, self.opt, self.opt_x, self.frozen)
        elif not self.bc(): self.bnet = self.frozen(self.net.state_dict())   # fresh with --bc-updates 0: evalb plays the start weights
        set_aim_lead(a, self.net, self.ref)
        heroes = sorted(set(E.heroes()) | {a.brawler} | (set(SC.roster()) if self.cur else set()))
        print("hero table rows: %d" % self.net.add_heroes([O.brawler_stats(c) for c in heroes]), flush=True)
        self.ds_i, self.imit_batch = imit_open(a)        # --imit-*: own rng; the update thread (overlap) is the only one sampling during PPO
        if a.imit_updates and not self.bc(): self.imit_pre()   # no BC phase (resumed): before the first collect

    def frozen(self, sd):
        return TC.frozen(sd, self.dev)

    def imit_pre(self):
        from train_ppo import imit_pretrain
        imit_pretrain(self.a, self.net, self.opt, self.main_p, self.imit_batch, self.dev)

    def _league_nets(self):
        self.lnets = [self.frozen(self.net.state_dict()) for _ in range(self.M)]
        for k in range(self.M):
            if self.lpath[k]: self.lnets[k].load_state_dict(torch.load(self.lpath[k], map_location=self.dev), strict=False)

    def load_slot(self, k):
        p = self.league.pick(); self.lnets[k].load_state_dict(torch.load(p, map_location=self.dev), strict=False); self.lname[k] = os.path.basename(p)

    def _collect_state(self):
        """the buffer, the rows waiting for their transitions, the GRU state per agent, the run's files"""
        import scenarios as SC
        from model import HID
        from train_ppo import Buffer
        a = self.a
        self.buf = Buffer(a.rollout + TC.BUF_SLACK)
        self.pending, self.traj, self.final, self.hid = {}, {}, set(), HidStore(HID)   # hid: GRU state per agent id (trainer_common.HidStore)
        self.logs = TC.Logs(self.out, a)
        self.sidx = SC.ScnIndex(self.out) if a.eval_scenarios else None    # replays/scn/index.json (the workers write the replays)

    def T(self, x, dt=torch.float32):
        return to_dev(x, self.dev, dt)   # always a copy (issue #82)

    def push(self, **kw):
        self.ctl.update(kw); self.ctl["ver"] += 1

    # ---------------------------------------------------------------- checkpoints / evals
    def save(self, path):
        from train_ppo import eval_age
        TC.checkpoint(path, self.net, self.opt, self.opt_x, self.ref, self.upd, self.agent_steps, self.a, self.loc, eval_age(self.ev, time.time()),
                      curr=self.cur.state() if self.cur else None)

    def start_eval(self):
        """a frozen eval copy; the items go round-robin to the workers holding a plain eval instance; ckpt_u<update>.pt"""
        from train_ppo import eval_items, scenario_items
        a, ev = self.a, self.ev
        self.enet = self.frozen(self.anet.state_dict())
        items = eval_items(a) + scenario_items(a, ev.get("n", 0), self.upd); ev.update(n=ev.get("n", 0) + 1, t_scn=None)
        cap = eval_workers(a, self.pr, self.cut)
        for j, it in enumerate(items): self.extra[cap[j % len(cap)]].setdefault("eval", []).append(it)
        self.push(); ev.update(active=True, warned=False, update=self.upd, steps=self.agent_steps, t0=time.time(), n0=len(self.episodes), ver=self.ctl["ver"])
        self.save(os.path.join(self.out, "ckpt_u%04d.pt" % self.upd))

    def finish_eval(self):
        """the eval's row once every worker acknowledged its items and none has an eval battle left; scorecard.py after it"""
        from train_ppo import scenario_eval
        ev, lg = self.ev, self.logs
        if any(k < ev["ver"] for k in self.ack) or any(self.busy): return
        sm = TC.eval_row(ev, self.t0, self.episodes[ev["n0"]:])
        lg.evf.write(json.dumps(sm) + "\n"); lg.evf.flush(); print("[eval]", json.dumps(sm), flush=True); lg.evepf.flush()
        if lg.scf: scenario_eval(self.episodes[ev["n0"]:], ev, sm["minutes"], lg.scf, lg.scef)
        ev.update(active=False, t_last=time.time())
        lg.epf.flush()   # scorecard.py (CPU, own process: the loop never waits) -> RUN/scorecard.json + one line in the log
        subprocess.Popen([sys.executable, os.path.join(HERE, "scorecard.py"), self.out], stdin=subprocess.DEVNULL)

    def eval_tick(self):
        """after a batch: finish the running eval (loud once when it stalls), or start one every --eval-min minutes (not
        with --overlap-update: finish_update starts those between updates)"""
        a, ev = self.a, self.ev
        if ev["active"]:
            self.finish_eval()
            if ev["active"] and not ev.get("warned") and time.time() - ev["t0"] > EVAL_STALL_S:   # loud, once per eval (watchdog greps it)
                print("[eval] STALLED: eval of update %d running %.0f min" % (ev["update"], (time.time() - ev["t0"]) / 60), flush=True); ev["warned"] = True
        elif not a.overlap_update and not self.bc() and time.time() - ev["t_last"] > a.eval_min * 60: self.start_eval()

    # ---------------------------------------------------------------- collect
    def collect(self):
        """batches from the workers until the buffer holds --rollout rows -> the rollout's timers (None: stopped)"""
        a = self.a
        self.dec_t, self.dec_n = time.time(), 0; tm = np.zeros(4); tw0 = self.tw.copy(); self.n_call = self.n_rows = 0   # main: wait / - / act / rest
        while self.buf.n < a.rollout and not self.stop["now"]:
            if self.th["t"] is not None and not self.th["t"].is_alive(): self.join_update()
            tq = time.perf_counter(); rd = mp_wait(self.conns, timeout=POLL_TIMEOUT); tm[0] += time.perf_counter() - tq
            if not rd: continue
            msgs = self.receive(rd)
            for w, m_ in msgs: self.transitions(m_)
            acts_by, xr_by = self.act(msgs, tm)
            self.reply(msgs, acts_by, xr_by)
            self.take_episodes(msgs)
            self.eval_tick()
        if self.stop["now"]: return None
        return self.coll_stats(tm, tw0)

    def receive(self, rd):
        """the ready workers' messages -> [(w, msg)]; their ack / busy / restarts / timers"""
        msgs = []
        for c in rd:
            w = self.conns.index(c); m_ = c.recv()
            if "error" in m_: raise RuntimeError("worker %d failed:\n%s" % (w, m_["error"]))
            msgs.append((w, m_)); self.waiting.add(w); self.ack[w], self.busy[w], self.restarts[w] = m_["ack"], m_["busy"], m_["restarts"]; self.tw[w] = m_["tw"]
        return msgs

    def transitions(self, m_):
        for (aid, rew, done, lab, tx_) in m_["tr"]: TC.take_transition(self.buf, self.pending, self.traj, self.final, self.hid, aid, rew, done, lab, tx_)
        for aid in m_["dropped"]: self.pending.pop(aid, None); self.hid.pop(aid, None)

    def act(self, msgs, tm):
        """ONE forward over every row of the batch (fast_act.StackedActor); the learner's rows of this phase into the
        buffer -> ({worker: its actions}, {worker: the aux readout of its recorded row})"""
        a, O, buf = self.a, self.O, self.buf
        from fast_act import _OFF
        from train_ppo import aux_readout
        NS = O.N_S; T = self.T
        live = [(w, m_) for w, m_ in msgs if m_["B"]]; acts_by = {}; xr_by = {}
        if not live: return acts_by, xr_by
        ids = np.concatenate([m_["ids"] for _, m_ in live]); grp = np.concatenate([m_["grp"] for _, m_ in live]).astype(np.int64)
        isbc = np.concatenate([m_["isbc"] for _, m_ in live]); dead = np.concatenate([m_["dead"] for _, m_ in live])
        X = np.concatenate([self.shms[w][:m_["B"]] for w, m_ in live]); B = len(ids)
        XA = np.concatenate([self.ashms[w][:m_["B"]] for w, m_ in live]) if a.aux_w else None
        h = self.hid.get(ids)
        tq = time.perf_counter()
        A, lp, v, h2 = self.actor.act_block([self.anet, self.enet, self.bnet] + self.lnets, grp, X, h)
        tm[2] += time.perf_counter() - tq; self.n_call += 1; self.n_rows += B
        self.hid.put(ids, h2)
        m = (grp == 0) & (isbc == self.bc())          # BC battles still running after the switch are not collected
        if m.any():
            Xm = X[m]
            rows = buf.add(s=Xm[:, :NS], ent=Xm[:, _OFF[1]:_OFF[2]].reshape(-1, O.N_ENT, O.F_ENT), grid=Xm[:, _OFF[2]:_OFF[3]].reshape(-1, O.G, O.G),
                           h=h[m], priv=Xm[:, _OFF[3]:_OFF[4]], act=A[m], logp=lp[m], val=v[m], bc=isbc[m], dead=dead[m],
                           **(self.E.aux_split(XA[m]) if XA is not None else {}))
            for aid, j in zip(ids[m], rows): self.pending[int(aid)] = int(j)
            self.agent_steps += int(m.sum()); self.dec_n += int(m.sum())
        off = 0
        for w, m_ in live:
            acts_by[w] = A[off:off + m_["B"]]
            if m_.get("rec") is not None:            # --aux-w: the aux heads' readout of the row the worker records
                q = off + m_["rec"]; xq = X[q:q + 1]
                xr_by[w] = aux_readout(self.anet, T(xq[:, :NS]), T(xq[:, _OFF[1]:_OFF[2]].reshape(1, O.N_ENT, O.F_ENT)),
                                       T(xq[:, _OFF[2]:_OFF[3]].reshape(1, O.G, O.G), torch.uint8), T(h[q:q + 1]))
            off += m_["B"]
        return acts_by, xr_by

    def reply(self, msgs, acts_by, xr_by):
        """each worker's actions, + the control state (and its own extras) when it changed since its last reply"""
        ctl = self.ctl
        for w, m_ in msgs:
            c_ = None
            if self.sent[w] != ctl["ver"]:
                c_ = {k: v_ for k, v_ in ctl.items()}; c_.update(self.extra[w]); self.extra[w] = {}; self.sent[w] = ctl["ver"]
            self.conns[w].send((acts_by.get(w), c_, xr_by.get(w))); self.waiting.discard(w)

    def take_episodes(self, msgs):
        """the workers' finished episodes: curriculum gate rows, PFSP, episodes.jsonl / eval_episodes.jsonl, scenario index"""
        cur = self.cur
        for w, m_ in msgs:
            self.episodes.extend(m_["eps"])
            if m_.get("scn_rep"): self.sidx.add(m_["scn_rep"]); self.ev["t_scn"] = time.time()
        for r in self.episodes[self.n_ep:]:
            if cur and "cstep" in r["tag"]: cur.add(r)
            TC.log_episode(r, self.league.pf, self.lname, self.ep_rows, self.logs)   # evalscn rows: scenarios.jsonl at the eval's end
        self.n_ep = len(self.episodes)

    def coll_stats(self, tm, tw0):
        """the rollout's numbers for the progress row: decisions per second, [main waiting, worker build (mean), act, rest]
        and t_fast (per-call / per-worker timers)"""
        collect_s = time.time() - self.dec_t; dps = self.dec_n / max(1e-9, collect_s); n_call = self.n_call
        dw = (self.tw - tw0); tm[1] = dw[:, 1].mean(); tm[3] = max(0.0, collect_s - tm[0] - tm[2])
        return {"dps": dps, "tm": [round(float(x), 1) for x in tm],
                "tf": {"collect_s": round(collect_s, 2), "calls": n_call, "rows_per_call": round(self.n_rows / max(1, n_call), 1),
                       "act_ms": round(tm[2] / max(1, n_call) * 1e3, 2), "w_poll": round(float(dw[:, 0].mean()), 2),
                       "w_build": round(float(dw[:, 1].mean()), 2), "w_wait_main": round(float(dw[:, 2].mean()), 2), "workers": self.NWk,
                       "w_msgs": int(dw[:, 3].sum()), "w_poll_ms": round(float(dw[:, 0].sum() / max(1, dw[:, 3].sum()) * 1e3), 2)}}

    # ---------------------------------------------------------------- update
    def prepare(self):
        """GAE + the update's tensors, all copies (update_tensors, T): compact() runs next and, with --overlap-update, the
        next rollout refills the buffer while a thread trains on this"""
        from train_ppo import expl_var
        a, buf, T = self.a, self.buf, self.T
        a.gamma = TC.gamma_at(a, self.upd)               # --gamma-end: this update's discount
        is_bc = self.bc(); n = buf.n
        adv, ret, C, nrow = TC.rollout_chunks(a, buf, self.traj, self.pending, self.final, is_bc, self.dev)
        g = update_tensors(buf, n, self.dev)
        rows = C[C >= 0].cpu().numpy()
        expl = expl_var(ret[rows], buf.val[rows])
        acts = buf.act[rows].copy()
        beta = TC.kl_beta(a, self.upd, self.ref)
        X, xrow = TC.update_targets(a, self.net, g, buf, self.traj, self.pending, self.final, n, rows, is_bc, T)   # the heads that never act
        return {"is_bc": is_bc, "C": C, "nrow": nrow, "g": g, "ADV": T(adv), "RET": T(ret), "LIVE": T(~buf.dead[:n], torch.float32),
                "expl": expl, "acts": acts, "beta": beta, "X": X, "xrow": xrow}

    def train(self, P_):
        """train_ppo's update loop (trainer_common.ppo_epochs)"""
        a = self.a
        tu = time.time(); is_bc, C, g, ADV, RET, LIVE, beta, X = P_["is_bc"], P_["C"], P_["g"], P_["ADV"], P_["RET"], P_["LIVE"], P_["beta"], P_["X"]
        nt0 = torch.get_num_threads()
        if a.update_threads and not a.overlap_update: torch.set_num_threads(a.update_threads)   # the hosts wait meanwhile: their cores are free
        stats, xs = TC.ppo_epochs(a, self.net, self.ref, self.opt, self.opt_x, self.main_p, self.x_p, self.dev, is_bc, C, g, ADV, RET, LIVE, beta, X, self.imit_batch)
        P_["xrow"].update(xs)
        P_["stats"] = stats; P_["update_s"] = time.time() - tu
        torch.set_num_threads(nt0)
        return P_

    def compact(self):
        self.pending = TC.compact(self.buf, self.pending); self.traj = {}; self.final = set()

    def finish_update(self, P_, coll):
        """after an update: BC switch, league, slot reloads, acting weights, curriculum gate, control state, log row
        (train_ppo's order), ckpt_last.pt, the overlap mode's eval"""
        a, ev = self.a, self.ev
        self.upd += 1; is_bc = P_["is_bc"]
        if is_bc and not self.bc(): self.end_bc()
        if not self.bc(): self.league.after_update(self.upd, self.net, self.lname, self.load_slot)
        if self.anet is not self.net: self.anet.load_state_dict(self.net.state_dict())
        cs = self.curriculum_gate()
        self.extra[0]["rec_want"] = True   # rec_want: the worker with instance 0 records
        self.push(bc=self.bc(), lname=list(self.lname), upd=self.upd, **({} if self.stop.get("relaunch") else self.cst()))
        self.log_row(P_, coll, cs)
        if self.upd % TC.CKPT_EVERY == 0: self.save(os.path.join(self.out, "ckpt_last.pt"))
        if a.overlap_update and not self.bc() and not ev["active"] and time.time() - ev["t_last"] > a.eval_min * 60: self.start_eval()

    def end_bc(self):
        """BC done: freeze the anchor (after the imitation pretraining), stop recording labels, PPO starts with an eval"""
        if self.a.imit_updates: self.imit_pre()          # the anchor is the policy after the imitation pretraining
        self.ref = self.frozen(self.net.state_dict()); self.bnet = self.ref if self.bnet is None else self.bnet
        self.push(record=False); self.save(os.path.join(self.out, "bc.pt"))
        if self.anet is not self.net: self.anet.load_state_dict(self.net.state_dict())
        self.start_eval()

    def curriculum_gate(self):
        """--curriculum: the step's gate numbers so far (None without); a passed step moves on, or stops the run for a
        relaunch (exit 3) when the next step boots other instances, or trains on when there is no next step"""
        cur, stop = self.cur, self.stop
        cs = (cur.stats(cur.step) or {}) if cur else None   # --curriculum: the gate numbers of the step played so far
        if cur and cur.passed() and not self.CU.built(cur.step + 1):   # nothing to move on to: keep training this step
            if not stop.get("capped"): print("[curr] step %d passed %s; step %d not built: training on" % (cur.step, json.dumps(cs), cur.step + 1), flush=True)
            stop["capped"] = True
        elif cur and cur.passed():
            old = cur.step; relaunch = cur.promote()
            print("[curr] step %d passed %s -> step %d%s" % (old, json.dumps(cs), cur.step, " (new instances: exit 3)" if relaunch else ""), flush=True)
            if relaunch: stop.update(now=True, relaunch=True)   # the workers keep the old step until they stop
        return cs

    def log_row(self, P_, coll, cs):
        """the progress.jsonl row: train_ppo's fields, the collection timers, wall_dps, curr_* (--curriculum)"""
        cur = self.cur
        recent = self.ep_rows[-TC.RECENT_EPISODES:]; self.ep_rows = recent
        now = time.time(); wall = (self.agent_steps - self.t_wall[1]) / max(1e-9, now - self.t_wall[0]); self.t_wall[:] = [now, self.agent_steps]
        head = {"update": self.upd, "phase": "bc" if P_["is_bc"] else "ppo", "agent_steps": self.agent_steps, "minutes": round((now - self.t0) / 60, 2),
                "decisions_per_s": round(coll["dps"], 1), "update_s": round(P_["update_s"], 2), "rows": P_["nrow"],
                "t_poll_build_act_rest": coll["tm"], "t_fast": coll["tf"], "wall_dps": round(wall, 1)}
        curr = dict(curr_step=cur.step, curr_n=cs.get("n", 0), curr_survived=cs.get("survived"), curr_e_hit_rate=cs.get("e_hit_rate"), curr_follow=cs.get("follow"),
                    curr_storm_death=cs.get("storm_death"), curr_rank=cs.get("rank"),
                    curr_replay={str(k): (cur.stats(k) or {}).get("survived") for k in cur.replay_w()}) if cur else None
        row = TC.progress_row(head, P_["stats"], P_["beta"], P_["expl"], len(self.episodes), sum(self.restarts), recent, P_["acts"], self.league.pool, self.league.pf,
                              self.a, P_["xrow"], curr)
        TC.write_row(self.logs.prf, row)

    def join_update(self):
        th = self.th
        if th["t"] is None: return
        th["t"].join(); P_, coll = th["res"]; th["t"] = None
        if "exc" in P_: raise RuntimeError("update thread failed:\n" + P_["exc"])
        self.finish_update(P_, coll)

    def run_train(self, P_, coll):
        try: self.train(P_)
        except Exception: P_["exc"] = traceback.format_exc()
        self.th["res"] = (P_, coll)

    def update(self, coll):
        """the previous overlap update first, then GAE / tensors, compaction, and the update (a thread with --overlap-update)"""
        self.join_update()                               # overlap: the previous update must be done before the next
        self.logs.epf.flush(); P_ = self.prepare(); self.compact()
        if self.a.overlap_update:
            self.th["t"] = threading.Thread(target=self.run_train, args=(P_, coll), daemon=True); self.th["t"].start()
        else:
            self.finish_update(self.train(P_), coll)

    # ---------------------------------------------------------------- loop
    def run(self):
        """boot, loop, final save, stop the workers -> 3 when the curriculum needs a relaunch, else None"""
        a = self.a
        while not mp_wait(self.conns, timeout=POLL_TIMEOUT) and not self.stop["now"]: pass   # boot: --hours and the first rollout start after it (as train_ppo)
        self.t0 = time.time(); self.t_wall[0] = self.t0; print("[train_fast] %d workers, first instances ready" % self.NWk, flush=True)
        t_end = self.t0 + a.hours * 3600; smoke_end = self.upd + TC.SMOKE_UPDATES
        try:
            while time.time() < t_end and not self.stop["now"] and not (a.smoke and self.upd >= smoke_end):
                coll = self.collect()
                if coll is None: break
                self.update(coll)
            self.join_update()
        finally:
            try:
                try: self.join_update()
                except Exception: traceback.print_exc()
                self.save(os.path.join(self.out, "ckpt_last.pt"))
                shutdown(self.conns, self.procs, self.waiting)
                if self.stop.get("relaunch"): print("[curr] saved %s: relaunch with --resume (exit 3)" % os.path.join(self.out, "ckpt_last.pt"), flush=True)
                elif a.smoke and sys.exc_info()[0] is None:
                    assert self.upd >= smoke_end and os.path.getsize(os.path.join(self.out, "progress.jsonl")) > 0
                    print("smoke ok: %d updates, %d steps, replays %s" % (self.upd, self.agent_steps, sorted(os.listdir(os.path.join(self.out, "replays")))))
            finally: self.logs.close()   # Learner is in reference cycles (threads, battle_fn): its files would close only at a GC
        return 3 if self.stop.get("relaunch") else None


def main(argv=None):
    return Learner(parse(argv)).run()


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]: _check_eval_workers(); _check_eval_clock(); _check_update_copy(); _check_diet(); sys.exit(0)   # no-battle self-checks
    sys.exit(main())
