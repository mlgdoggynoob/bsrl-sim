"""What train_ppo.py (one process) and train_fast.py (collection in worker processes) run the same way. Each trainer
calls these at the place its own copy used to be, so both keep their behaviour (flag order, RNG draw order, log field
order); what differs between them stays in the trainer.

    python -m trainer_common          # self-check (no game, CPU)

* Flags (same names, defaults and help in both): base_flags (--run .. --slider-scale), gpu_flags (--tf32, --cudnn-bench,
  --amp: CUDA math, off by default; apply_gpu_flags sets them, autocast is the update's bf16 context), episode_flags (--eval-min,
  --eval-episodes, --max-ticks, --seed), league_flags (--resume .. --evalb-episodes), pfsp_flags (--opp-slots,
  --opp-hold, --pfsp-p), native_flags (--native-profile, --native-lead), card_flags (--gadgets / --star-powers /
  --gears / --hyper, in the order the caller gives: --help lists flags in the order they are added); smoke (--smoke's
  overrides). The flags only one trainer has, and the ones whose help differs (--noise, --min-ready, --max-wait,
  --eval-n), stay in the trainers.
* Battles: base_battle (the plain 10-player Showdown cfg of --brawler), eval_battle (an eval item's cfg),
  battle_extras (battle_fn's additions after battle_cfg: native lead, gadgets, star powers, gears, hypercharge, in that
  draw order on MAEnv's rng). The training draws (self-play / vs native) differ: train_fast draws the league slot
  before the opponents and adds rosters / teams / curriculum, so each trainer keeps its own battle_cfg.
* Update: UPD_KEYS (the update's buffer columns), rollout_chunks (GAE + the --seq chunks of the phase's
  trajectories), update_targets (targets / readouts of the heads that never act), kl_beta, ppo_epochs (the BC / PPO
  minibatch loop, train_ppo's loss helpers), frozen (a no-grad copy of a state dict).
* Log: progress_row (one progress.jsonl row after the trainer's leading fields), write_row, eval_row (one
  evals.jsonl row), pfsp_add (an episode's PFSP score).
* Run: run_dir (the run folder, config.json, the dashboard page), restore (a --resume checkpoint into the learner, its
  optimizers, the KL anchor and the evalb base), checkpoint (ckpt_*.pt / bc.pt), League (league/u*.pt + pfsp.json: the
  PFSP slot draw and the snapshot / eviction / slot reload after an update), open_logs (the run's .jsonl files).
* Collect: take_transition (a finished step into its buffer row), compact (the rows still waiting move to the front),
  log_episode (an episode row into PFSP and episodes.jsonl / eval_episodes.jsonl), battle_seed.
* HidStore: train_fast's main-process GRU state per agent id, one array with a row per live id (an unknown id reads
  zeros), same values as the dict of rows it replaces.
The update helpers import train_ppo's loss / target helpers when called (train_ppo imports this module).
"""
import argparse, glob, json, os, shutil
import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
SMOKE_UPDATES = 3            # --smoke: updates after the start (or the resumed update) before the run stops
CKPT_EVERY = 5               # ckpt_last.pt every this many updates (and when the run stops)
RECENT_EPISODES = 400        # training episode rows the progress row's means cover (and all the trainer keeps)
BUF_SLACK = 8192             # buffer rows past --rollout: the last poll's rows + the rows still waiting for their transition
RNG_BATTLE = 7               # rng_b = default_rng(--seed + 7): the trainer's battle / league draws (train_fast: + 1000 x worker)
SEED_LO, SEED_HI = 10_000_000, 2 ** 31 - 1   # training battle seeds: far above the eval seeds 1..--eval-episodes
PFSP_PRIOR = 5.5             # a new snapshot's mean rank (10-player scale): equal to the learner
PFSP_RATE = 0.02             # running-mean step of a snapshot's rank

# ------------------------------------------------------------------------------------------------ flags
CARD_HELP = {
    "gadgets": "1 = players carry a gadget, the policy sees it ready (self 3) and may use it (obs v5.7, issue #3; needs a host that activates its kind)",
    "star-powers": "1 = players carry a star power card this build runs (libg reads it: star_audit.LIVE, or the host re-implements it: star_check.LIVE; issues #20, #47; not in the observation)",
    "gears": "1 = players carry two gears of their brawler whose effect gear_check confirmed (gear_check.LIVE; issue #51; not in the observation)",
    "hyper": "1 = players carry their hypercharge card, the policy sees it ready (self 4) and may activate it (obs v5.8, issue #4; needs a host with hyper.c)",
}


def gpu_flags(ap):
    """--tf32, --cudnn-bench, --amp: CUDA math settings, all off by default (= fp32 as before). Measure them on the PC
    first: python -m bench_hw (README "Hardware")"""
    ap.add_argument("--tf32", type=int, default=0, help="1 = TF32 tensor cores for float32 matmuls (Linear layers; cuDNN's "
                    "convolutions / RNNs already use TF32 by PyTorch default): faster on RTX 30+ GPUs, ~1e-3 relative error per matmul")
    ap.add_argument("--cudnn-bench", type=int, default=0, help="1 = torch.backends.cudnn.benchmark: cuDNN picks the fastest "
                    "convolution per input shape (the update's minibatches have one shape; the actor's batches vary)")
    ap.add_argument("--amp", type=int, default=0, help="1 = the BC / PPO update's forward and loss under bf16 autocast (GPU "
                    "with bf16: RTX 30+); weights, Adam and the acting forward stay float32")


def apply_gpu_flags(a, dev):
    """the --tf32 / --cudnn-bench settings for this process (the update and the actor); -> a one-line summary or ''"""
    if dev.type != "cuda":
        return ""
    on = []
    if getattr(a, "tf32", 0):
        torch.backends.cuda.matmul.allow_tf32 = True; torch.backends.cudnn.allow_tf32 = True; on.append("tf32")
    if getattr(a, "cudnn_bench", 0):
        torch.backends.cudnn.benchmark = True; on.append("cudnn.benchmark")
    if getattr(a, "amp", 0):
        on.append("bf16 autocast (update)")
    return ("GPU math: " + ", ".join(on)) if on else ""


def autocast(a, dev):
    """the update's autocast context: bf16 with --amp 1 on a CUDA device, else a no-op"""
    import contextlib
    if getattr(a, "amp", 0) and dev.type == "cuda":
        return torch.autocast("cuda", dtype=torch.bfloat16)
    return contextlib.nullcontext()


def base_flags(ap):
    """--run .. --slider-scale: run, schedule, PPO / BC / KL anchor, battle mix, brawler, location, sliders"""
    ap.add_argument("--run", required=True); ap.add_argument("--hours", type=float, default=3.0); ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--rollout", type=int, default=32768); ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--seq", type=int, default=8); ap.add_argument("--chunks", type=int, default=512, help="chunks per minibatch")
    ap.add_argument("--lr", type=float, default=1e-4); ap.add_argument("--bc-lr", type=float, default=5e-4)
    ap.add_argument("--bc-updates", type=int, default=40); ap.add_argument("--gamma", type=float, default=0.995)
    ap.add_argument("--lam", type=float, default=0.95); ap.add_argument("--clip", type=float, default=0.15)
    ap.add_argument("--ent", type=float, default=0.001); ap.add_argument("--kl-beta", type=float, default=0.5)
    ap.add_argument("--kl-updates", type=int, default=60); ap.add_argument("--kl-floor", type=float, default=0.02)
    ap.add_argument("--kmix", default="1,2,3,4,5"); ap.add_argument("--brawler", default="Sniper", help="Sniper = Piper")
    ap.add_argument("--loc", default=None, help="Showdown location (default: the first of env_v5.locations())")
    ap.add_argument("--slider-scale", type=float, default=0.0, help="weight of the slider rewards (stage 1: off)")


def episode_flags(ap):
    """--eval-min, --eval-episodes, --max-ticks, --seed"""
    ap.add_argument("--eval-min", type=float, default=30.0); ap.add_argument("--eval-episodes", type=int, default=200)
    ap.add_argument("--max-ticks", type=int, default=4000); ap.add_argument("--seed", type=int, default=0)


def league_flags(ap):
    """--resume, --smoke, --sp, --league-every, --league-size, --base, --evalb-episodes"""
    ap.add_argument("--resume", default=None); ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--sp", type=float, default=0.8, help="share of PPO battles that are self-play (rest: vs native AI)")
    ap.add_argument("--league-every", type=int, default=20); ap.add_argument("--league-size", type=int, default=16)
    ap.add_argument("--base", default=None, help="checkpoint of the evalb opponent (default: --resume)")
    ap.add_argument("--evalb-episodes", type=int, default=200)


def pfsp_flags(ap):
    """--opp-slots, --opp-hold, --pfsp-p"""
    ap.add_argument("--opp-slots", type=int, default=3); ap.add_argument("--opp-hold", type=int, default=2)
    ap.add_argument("--pfsp-p", type=float, default=2.0)


def native_flags(ap):
    """--native-profile, --native-lead, --live-numbers"""
    ap.add_argument("--native-profile", default="", help="harder native bots (botfx.c): training instance i boots with NB_BOT_PROFILE = "
                    "LIST[i %% len], e.g. none,human,hard; evals go only to the none instances. Default: plain natives everywhere")
    ap.add_argument("--native-lead", type=float, default=0, help="FRAC > 0: the native players of training battles lead their shots at FRAC (not evals)")
    ap.add_argument("--live-numbers", type=int, default=0, help="1 = the balance changes newer than the build (live_numbers.py: "
                    "NB_LIVE_NUMBERS=1 for the hosts and the Python table readers; the observation is unchanged). Default 0: the build's numbers")


def live_env(a):
    """--live-numbers 1: NB_LIVE_NUMBERS=1 in this process's environment (the hosts it boots inherit it); 0 leaves it unset"""
    if getattr(a, "live_numbers", 0): os.environ["NB_LIVE_NUMBERS"] = "1"


def card_flags(ap, order):
    """--gadgets / --star-powers / --gears / --hyper (CARD_HELP names, default 0 = off) in this order"""
    for k in order: ap.add_argument("--" + k, type=int, default=0, help=CARD_HELP[k])


def smoke(a, n):
    """--smoke: n instances, tiny rollouts / evals, 0.2 h, one scenario seed"""
    if a.smoke: a.n, a.rollout, a.chunks, a.bc_updates, a.eval_episodes, a.evalb_episodes, a.hours, a.scenario_seeds = n, 2048, 64, 1, 4, 4, 0.2, 1


# ------------------------------------------------------------------------------------------------ run
def run_dir(a, loc, reward_w, **extra):
    """$SIM_WORK/runs/--run (made): config.json (the flags, loc, reward_w, extra) and the dashboard page (viz.html)"""
    import env_v5 as E
    out = os.path.join(E.WORK, "runs", a.run); os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "config.json"), "w") as f: json.dump({**vars(a), "loc": loc, "reward_w": reward_w, **extra}, f, indent=1)
    shutil.copy(os.path.join(HERE, "viz.html"), os.path.join(out, "index.html"))
    return out


def restore(ck, a, net, opt, opt_x, frozen):
    """a --resume checkpoint ck into net and both optimizers (older inputs zero-padded) -> (KL anchor or None, evalb base:
    --base's weights, else the checkpoint's)"""
    import obs_v5 as O
    from train_ppo import load_opt
    net.load_state_dict(ck["model"], strict=False)
    if ck.get("obs_version") != O.OBS_VERSION:   # older inputs: the new columns load zero-padded (model.load_state_dict), same actions
        print("checkpoint obs %s, this code %s: new input columns zero-padded" % (ck.get("obs_version", "< v5.4"), O.OBS_VERSION), flush=True)
    load_opt(opt, ck["opt"], net=net); load_opt(opt_x, ck.get("opt_x"), "optimizer state of the non-acting heads", net=net)
    ref = frozen(ck["ref"]) if ck.get("ref") else None
    bnet = frozen(torch.load(a.base, map_location="cpu", weights_only=False)["model"] if a.base else ck["model"])
    return ref, bnet


def checkpoint(path, net, opt, opt_x, ref, upd, agent_steps, a, loc, eval_age_s, **extra):
    """ckpt_*.pt / bc.pt: weights, both optimizers, the KL anchor, counters, flags, obs version, extra (train_fast: the
    curriculum state), the eval clock's age (train_ppo.eval_age)"""
    import obs_v5 as O
    torch.save({"model": net.state_dict(), "opt": opt.state_dict(), "opt_x": opt_x.state_dict(), "ref": ref.state_dict() if ref else None, "update": upd,
                "agent_steps": agent_steps, "args": vars(a), "loc": loc, "obs_version": O.OBS_VERSION, **extra, "eval_age_s": eval_age_s}, path)


class League:
    """league/u*.pt (a learner snapshot every --league-every PPO updates, at most --league-size) and league/pfsp.json
    (file name -> [mean rank of its players against the learner, rows]). pick draws a snapshot on rng (rng_b) with weight
    ((10 - rank) / 9) ** --pfsp-p; after_update saves / evicts and reloads the opponent slots"""

    def __init__(self, out, a, rng):
        self.dir = os.path.join(out, "league"); os.makedirs(self.dir, exist_ok=True); self.a, self.rng = a, rng
        self.pool = sorted(glob.glob(os.path.join(self.dir, "u*.pt"))); self.pf_path = os.path.join(self.dir, "pfsp.json")
        self.pf = json.load(open(self.pf_path)) if os.path.exists(self.pf_path) else {}

    def rank(self, p):
        return self.pf.get(os.path.basename(p), [PFSP_PRIOR, 0])[0]

    def pick(self):
        w = np.array([((10 - self.rank(p)) / 9) ** self.a.pfsp_p for p in self.pool])   # 10-player ranks: 1 -> weight 1, 10 -> 0
        return self.pool[int(self.rng.choice(len(self.pool), p=w / w.sum()))]

    def after_update(self, upd, net, lname, load_slot):
        """a PPO update done: a snapshot now and then (the one the learner beats most easily evicted when full), then the
        empty slots or one slot every --opp-hold updates reloaded (load_slot(k)), pfsp.json written"""
        a, pool, pf = self.a, self.pool, self.pf
        if not pool or upd % a.league_every == 0:
            if len(pool) >= max(2, a.league_size):
                old = pool.pop(int(np.argmax([self.rank(p) for p in pool]))); os.remove(old); pf.pop(os.path.basename(old), None)
            pool.append(os.path.join(self.dir, "u%05d.pt" % upd)); torch.save(net.state_dict(), pool[-1])
        for k in [k for k in range(a.opp_slots) if lname[k] is None] or ([upd // a.opp_hold % a.opp_slots] if upd % a.opp_hold == 0 else []):
            load_slot(k)
        with open(self.pf_path, "w") as f: json.dump(pf, f)


class Logs:
    """the run's append-only files: episodes.jsonl (training rows), evals.jsonl, eval_episodes.jsonl (the policy's eval
    rows: scorecard.py), progress.jsonl, and with --eval-scenarios scenarios.jsonl / scenario_episodes.jsonl (else None)"""

    def __init__(self, out, a):
        op = lambda name: open(os.path.join(out, name), "a")
        self.epf, self.evf, self.evepf, self.prf = op("episodes.jsonl"), op("evals.jsonl"), op("eval_episodes.jsonl"), op("progress.jsonl")
        self.scf = op("scenarios.jsonl") if a.eval_scenarios else None
        self.scef = op("scenario_episodes.jsonl") if a.eval_scenarios else None

    def close(self):
        """at the run's end (what is still buffered gets written)"""
        for f in (self.epf, self.evf, self.evepf, self.prf, self.scf, self.scef):
            if f is not None: f.close()


# ------------------------------------------------------------------------------------------------ collect
def battle_seed(rng):
    """a training battle's seed (rng_b)"""
    return int(rng.integers(SEED_LO, SEED_HI))


def take_transition(buf, pending, traj, final, hid, aid, rew, done, lab, tx):
    """agent aid's step finished (reward, done, BC label lab = terms "_act", tx = its terms): its pending row gets them
    and joins the trajectory; a BC row without a label (recording went off) is not trained on. done: its GRU state goes"""
    j = pending.pop(aid, None)
    if done: hid.pop(aid, None)
    if j is None: return
    buf.rew[j] = rew; buf.done[j] = done; buf.complete[j] = True
    buf.rew_int[j] = tx.get("i_rew", 0.0)
    if buf.bc[j] and lab is not None: buf.act[j] = lab
    elif buf.bc[j]: return
    traj.setdefault(aid, []).append(j)
    buf.te[j] = tx.get("te", 0.0)
    if done: final.add(aid)


def compact(buf, pending):
    """after an update: the rows still waiting for their transition move to the front -> pending with their new rows"""
    keep = sorted(set(pending.values())); buf.compact(keep); remap = {j: i for i, j in enumerate(keep)}
    return {aid: remap[j] for aid, j in pending.items()}


def log_episode(r, pf, lname, ep_rows, logs, on_scn=None):
    """an episode row: its PFSP score, then a learner's training row -> ep_rows + episodes.jsonl, a hard scenario's ->
    on_scn(r), the policy's (player 0) other eval rows -> eval_episodes.jsonl"""
    pfsp_add(pf, r, lname); kd = r["tag"]["kind"]
    if not kd.startswith("eval") and r["player"] not in r["tag"].get("opp", ()):
        ep_rows.append(r); logs.epf.write(json.dumps(r) + "\n")
    elif kd == "evalscn":
        if on_scn: on_scn(r)
    elif kd.startswith("eval") and r["player"] == 0: logs.evepf.write(json.dumps(r) + "\n")


# ------------------------------------------------------------------------------------------------ battles
def base_battle(a, loc):
    """(tag, cfg) of a plain battle: 10 x --brawler solo at loc, ends when the agents are done"""
    from nbpc import diversity as D
    tag = {"loc": loc, "chr": [a.brawler] * 10, "team_size": 1, "groups": [0] * 10}
    return tag, {"div": D.make_div(location=loc, chr=tag["chr"]), "tag": tag, "end": "agents"}


def eval_battle(a, cfg, tag, sd, kd, pre, n):
    """an eval item's cfg (not evalscn): seed sd; player 0 on the eval copy, the other n - 1 native (evalb: on the base)"""
    from train_ppo import eval_intent, eval_tag
    b = kd == "evalb"
    return {**cfg, "seed": sd, "ctl": list(range(n)) if b else [0], "end": "player0",
            "tag": {**tag, "kind": kd, "opp": list(range(1, n)) if b else [], "intent": eval_intent(kd), **eval_tag(a, pre)}}   # free play (evalp_plan: planner)


def battle_extras(a, cfg, rng):
    """battle_fn after battle_cfg (rng = MAEnv's, so the trainer's own draws stay the same): --native-lead on training
    battles, then --gadgets, --star-powers, --gears (draws in that order), --hyper (no draw); hard scenarios as set up"""
    import env_v5 as E
    if a.native_lead > 0 and "scenario" not in cfg and not str(cfg["tag"].get("kind", "")).startswith("eval"): cfg = E.with_native_lead(cfg, a.native_lead)
    cfg = E.with_gadgets(cfg, rng) if a.gadgets and "scenario" not in cfg else cfg   # scenarios: as set up
    cfg = E.with_star_powers(cfg, rng) if a.star_powers and "scenario" not in cfg else cfg   # after the gadgets' draws
    cfg = E.with_gears(cfg, rng) if a.gears and "scenario" not in cfg else cfg             # after the star powers' draws
    return E.with_hyper(cfg) if a.hyper and "scenario" not in cfg else cfg         # --hyper: no draw


# ------------------------------------------------------------------------------------------------ update
UPD_KEYS = (("s", torch.float32), ("ent", torch.float32), ("grid", torch.uint8), ("h", torch.float32), ("priv", torch.float32),
            ("act", torch.long), ("logp", torch.float32), ("val", torch.float32))   # buffer column -> the update's dtype


def frozen(sd, dev):
    """a Policy on dev with the weights sd, eval mode, no gradients (eval copy, KL anchor, base, league slots)"""
    from model import Policy
    m = Policy().to(dev).eval(); m.load_state_dict(sd, strict=False); [p.requires_grad_(False) for p in m.parameters()]
    return m


def rollout_chunks(a, buf, traj, pending, final, is_bc, dev):
    """GAE of the rollout (bootstrap: the pending row) and the --seq chunks of the trajectories of this phase (BC or
    PPO rows) -> (adv, ret, C (N, seq) rows on dev, -1 = padding, trained row count)"""
    from train_ppo import gae, ext_rew, chunks
    n = buf.n
    adv, ret = gae(traj, pending, final, ext_rew(a, buf, n), buf.val[:n], a.gamma, a.lam, buf.done[:n])   # bootstrap: the pending row
    use = [r for r in traj.values() if bool(buf.bc[r[0]]) == is_bc]
    C = torch.as_tensor(chunks(use, a.seq), device=dev)
    return adv, ret, C, int((C >= 0).sum())


def update_targets(a, net, g, buf, traj, pending, final, n, rows, is_bc, T):
    """the heads that never act: their targets (X: RETL / the aux labels / ADVI, RETI) and readouts (xrow), train_ppo's
    helpers; xrow["extra_s"] = their time when any is on"""
    import time
    from train_ppo import live_targets, aux_targets, intent_targets
    X = {}; xrow = {}; tx = time.time()
    if a.vlive:
        _, retl, xrow["expl_var_live"] = live_targets(a, net, g, buf, traj, pending, final, n, rows); X["RETL"] = T(retl)
    if a.aux_w: X.update(aux_targets(a, net, g, buf, traj, final, n, rows, xrow, T))
    if a.int_adv and not is_bc:
        advi, reti, sti = intent_targets(a, net, g, buf, traj, pending, final, n, rows); X.update(ADVI=T(advi), RETI=T(reti)); xrow.update(sti)
    if X: xrow["extra_s"] = round(time.time() - tx, 2)
    return X, xrow


def kl_beta(a, upd, ref):
    """the KL anchor's weight at update upd: --kl-beta decaying to --kl-floor over --kl-updates PPO updates; 0 without anchor"""
    pu = upd - a.bc_updates
    return 0.0 if ref is None else max(a.kl_floor, a.kl_beta * (1 - pu / max(1, a.kl_updates)))


def gamma_at(a, upd):
    """the discount at update upd: --gamma, or with --gamma-end a ramp over --gamma-updates PPO updates from gamma_from on,
    linear in the horizon 1 / (1 - gamma) (0.995 = 20 s at 10 decisions a second, 0.998 = 50 s)"""
    g0, g1 = getattr(a, "gamma0", a.gamma), getattr(a, "gamma_end", 0.0)
    if not g1: return g0
    f = min(1.0, max(0.0, (upd - getattr(a, "gamma_from", a.bc_updates)) / max(1, a.gamma_updates))); h0, h1 = 1 / (1 - g0), 1 / (1 - g1)
    return 1 - 1 / (h0 + f * (h1 - h0))


def gamma_from(a, ck, out):
    """the update the --gamma-end ramp starts at: the end of BC; resumed from another run: that checkpoint's update; a
    restart of this run (its own checkpoint, as eval_t_last): where the ramp started before"""
    if not ck: return a.bc_updates
    own = os.path.realpath(os.path.dirname(os.path.abspath(a.resume))) == os.path.realpath(out)
    return (ck.get("args") or {}).get("gamma_from", a.bc_updates) if own else max(a.bc_updates, ck["update"])


def ppo_epochs(a, net, ref, opt, opt_x, main_p, x_p, dev, is_bc, C, g, ADV, RET, LIVE, beta, X, imit_batch):
    """the update: lr (--bc-lr / --lr) on both optimizers, then --epochs passes over the chunks C in minibatches of
    --chunks (torch.randperm: the global torch RNG). BC: NLL of the labels + 0.5 x value loss; PPO: clipped surrogate -
    entropy + beta x KL to ref + 0.5 x value loss (+ --aim-focus); + the non-acting heads' losses when X has targets, +
    --imit-w x the imitation NLL (PPO). Grad clip 0.5 per optimizer; opt_x steps only with X.
    --amp 1: each minibatch's forward and loss under bf16 autocast (_minibatch).
    -> (per-minibatch [loss_pi, vloss, entropy, kl, clipfrac], {extra stat: mean over the minibatches, rounded})"""
    for pg_ in opt.param_groups + opt_x.param_groups: pg_["lr"] = a.bc_lr if is_bc else a.lr
    stats = []; xst = []; mb = min(a.chunks, len(C))
    for _ in range(a.epochs if mb else 0):
        perm = torch.randperm(len(C), device=dev)
        for s0 in range(0, len(C) - mb + 1, mb):
            c = C[perm[s0:s0 + mb]]; mk = (c >= 0).flatten(); r = c.clamp(min=0); rf = r.flatten()[mk]
            loss, st, extra = _minibatch(a, net, ref, dev, is_bc, g, ADV, RET, LIVE, beta, X, imit_batch, r, rf, mk)
            xst.extend(extra)
            opt.zero_grad(set_to_none=True); opt_x.zero_grad(set_to_none=True); loss.backward()
            torch.nn.utils.clip_grad_norm_(main_p, 0.5); opt.step()
            if X: torch.nn.utils.clip_grad_norm_(x_p, 0.5); opt_x.step()
            stats.append(st)
    return stats, {k: round(float(np.mean([d[k] for d in xst if k in d])), 5) for k in sorted({k for d in xst for k in d})}


def _minibatch(a, net, ref, dev, is_bc, g, ADV, RET, LIVE, beta, X, imit_batch, r, rf, mk):
    """one minibatch's loss (under --amp's bf16 autocast; the loss itself comes back float32), its stats row and the
    extra stat dicts -> (loss, st, [dict])"""
    from model import dist_logp_ent, masked_kl
    from train_ppo import wmean, kl_mean, aim_focus_loss, head_loss, imit_nll
    xst = []
    with autocast(a, dev):
        lg, v, *xc = net.seq(g["s"][r], g["ent"][r], g["grid"][r], g["h"][r[:, 0]], g["priv"][r], feats=bool(X))
        if getattr(a, "amp", 0):                      # the losses in float32 (log-probs, ratios, KL)
            lg = [x.float() for x in lg]; v = v.float(); xc = [x.float() for x in xc]
        lg = [x[mk] for x in lg]; v = v[mk]
        lp, ent, _ = dist_logp_ent(lg, g["act"][rf]); vl = 0.5 * ((v - RET[rf]) ** 2).mean()
        lv = LIVE[rf]; lm = lambda x: wmean(x, lv)
        if is_bc:
            loss = -lm(lp) + 0.5 * vl; st = [-lm(lp).item(), vl.item(), ent.mean().item(), 0.0, 0.0]
        else:
            ratio = (lp - g["logp"][rf]).exp(); ad = ADV[rf]; ad = (ad - ad.mean()) / (ad.std() + 1e-8)
            if "ADVI" in X: ad = ad + a.int_adv * X["ADVI"][rf]   # --int-adv: the intent stream on top
            pg = lm(torch.max(-ad * ratio, -ad * ratio.clamp(1 - a.clip, 1 + a.clip)))
            kl = torch.zeros((), device=dev)
            if beta > 0:
                with torch.no_grad(): lr_, _ = ref.seq(g["s"][r], g["ent"][r], g["grid"][r], g["h"][r[:, 0]])
                kl = kl_mean(masked_kl([x[mk] for x in lr_], lg), g["s"][rf], a)
            loss = pg - a.ent * lm(ent) + beta * kl + 0.5 * vl
            st = [pg.item(), vl.item(), ent.mean().item(), kl.item(), ((ratio - 1).abs() > a.clip).float().mean().item()]
            if a.aim_focus:
                af, afs = aim_focus_loss(net, lg, g["ent"][r].flatten(0, 1)[mk], g["s"][r].flatten(0, 1)[mk], g["act"][rf], lv)
                loss = loss + a.aim_focus * af; xst.append(afs)
        if X: hl, hs = head_loss(net, xc[0][mk], rf, X, a); loss = loss + hl; xst.append(hs)
        if a.imit_w and not is_bc:           # --imit-w: the BC loss on the imitation rows next to the PPO loss
            il, ist = imit_nll(net, imit_batch(), dev); loss = loss + a.imit_w * il; xst.append(ist)
    return loss.float(), st, xst


# ------------------------------------------------------------------------------------------------ log
def progress_row(head, stats, beta, expl, n_episodes, restarts, recent, acts, pool, pf, a, xrow, extra=None):
    """one progress.jsonl row: head (the trainer's leading fields: update .. timers, in order), the update's mean loss
    stats, the recent training episodes' numbers (recent = the last 400 rows), the trained rows' action histograms
    (acts), PFSP scores, intent fields (--intent-scale), extra (e.g. the curriculum's), then xrow"""
    from nbpc.maenv import TERMS
    import obs_v5 as O
    from train_ppo import intent_stats
    pfr = lambda p: pf.get(os.path.basename(p), [PFSP_PRIOR, 0])[0]
    s = np.mean(stats, 0) if stats else np.zeros(5); fired = acts[acts[:, 1] > 0]
    ok = [r for r in recent if r["rank"] is not None and not r["truncated"]]
    mean = lambda xs: round(float(np.mean(xs)), 4) if len(xs) else None
    row = {**head,
           "loss_pi": round(float(s[0]), 5), "vloss": round(float(s[1]), 4), "entropy": round(float(s[2]), 4),
           "kl_bc": round(float(s[3]), 5), "clipfrac": round(float(s[4]), 4), "beta": round(beta, 4), "expl_var": round(expl, 4),
           "episodes": n_episodes, "restarts": restarts,
           "rank": mean([r["rank"] for r in ok]), "win": mean([r["win"] for r in ok]), "ret": mean([r["ret"] for r in recent]),
           "ticks": mean([r["ticks"] for r in ok]), "storm_death": mean([r["storm_death"] for r in ok]),
           "hit_rate": round(sum(r["terms"]["hits"] for r in recent) / max(1.0, sum(r["terms"]["shots"] for r in recent)), 4),
           "attack_frac": mean([r["attack_steps"] / max(1, r["steps"]) for r in recent]),
           "move_hist": np.bincount(acts[:, 0], minlength=17)[:17].tolist(), "fire_hist": np.bincount(acts[:, 1], minlength=len(O.FIRE))[:len(O.FIRE)].tolist(),
           "aim_hist": np.bincount(fired[:, 2] // 15, minlength=24)[:24].tolist()}
    for k in sorted({r["tag"]["kind"] for r in ok}): row["rank_" + k] = mean([r["rank"] for r in ok if r["tag"]["kind"] == k])
    nat = [r for r in ok if r["tag"]["kind"][0] == "k"]   # vs the native AI only: "rank" / "win" mix in self-play, where they stay near 5.5 / 0.1 however good the policy is
    row["rank_native"], row["win_native"], row["n_native"] = mean([r["rank"] for r in nat]), mean([r["win"] for r in nat]), len(nat)
    row["pfsp"] = {os.path.basename(p)[:-3]: [round(pfr(p), 2), pf.get(os.path.basename(p), [0, 0])[1]] for p in pool}
    for k in TERMS: row["t_" + k] = mean([r["terms"][k] for r in recent])
    if a.intent_scale: row.update(intent_stats(recent))
    if extra: row.update(extra)
    row.update({k: (round(v, 4) if isinstance(v, float) else v) for k, v in xrow.items()})
    return row


def write_row(f, row):
    """a progress row -> f (flushed) and stdout without the histograms / pfsp"""
    f.write(json.dumps(row) + "\n"); f.flush()
    print(json.dumps({k: v for k, v in row.items() if not k.endswith("_hist") and k != "pfsp"}), flush=True)


def eval_row(ev, t0, rows):
    """one evals.jsonl row from the episode rows since the eval started (player 0, one per seed): eval vs native, b_*
    vs the base, per preset, planner"""
    import time
    from train_ppo import eval_summary, eval_presets, eval_plan
    by = lambda kd: list({r["seed"]: r for r in rows if r["tag"]["kind"] == kd and r["player"] == 0}.values())
    return {"update": ev["update"], "agent_steps": ev["steps"], "minutes": round((time.time() - t0) / 60, 1),
            "eval_s": round(time.time() - ev["t0"], 1), **eval_summary(by("eval")),
            **{"b_" + k: v for k, v in eval_summary(by("evalb")).items() if k in ("episodes", "rank", "ci95", "win", "top3")},
            **eval_presets(rows), **eval_plan(rows)}


def pfsp_add(pf, r, lname):
    """PFSP score of a self-play episode row of a league player: only battles whose snapshot stayed loaded to the end"""
    import env_v5 as E
    tg = r["tag"]
    if (tg["kind"] == "sp" and r["player"] in tg["opp"] and tg.get("snap") and tg["snap"] == lname[tg["slot"]]
            and r["rank"] is not None and not r["truncated"]):
        e = pf.setdefault(tg["snap"], [PFSP_PRIOR, 0]); e[0] += PFSP_RATE * (E.rank10(r["rank"], E.tag_n(tg)) - e[0]); e[1] += 1


# ------------------------------------------------------------------------------------------------ GRU state store
class HidStore:
    """GRU state per agent id: row slot[aid] of H (float32); row 0 stays zero and is what an unknown id reads. get / put
    take an int array of ids (one batch: each id once); pop frees an id's row (its later get reads zeros)"""

    def __init__(self, width, cap=1024):
        self.H = np.zeros((cap, width), np.float32); self.slot = {}; self.free = list(range(cap - 1, 0, -1))

    def get(self, ids):
        """(len(ids), width) copy: the stored rows, zeros for ids without one"""
        sl = self.slot
        return self.H[[sl.get(x, 0) for x in ids.tolist()]]

    def put(self, ids, h):
        """store row k of h as the state of ids[k]"""
        sl = self.slot; idx = []
        for x in ids.tolist():
            j = sl.get(x)
            if j is None:
                if not self.free: self._grow()
                j = sl[x] = self.free.pop()
            idx.append(j)
        self.H[idx] = h

    def pop(self, aid, default=None):
        j = self.slot.pop(aid, None)
        if j is not None: self.free.append(j)

    def __len__(self): return len(self.slot)

    def __contains__(self, aid): return aid in self.slot

    def _grow(self):
        cap = len(self.H); self.H = np.concatenate([self.H, np.zeros_like(self.H)]); self.free = list(range(2 * cap - 1, cap - 1, -1))


# ------------------------------------------------------------------------------------------------ self-check
def _check():
    from types import SimpleNamespace as NS
    # flags: defaults, the card order, --smoke
    ap = argparse.ArgumentParser(); base_flags(ap); episode_flags(ap); league_flags(ap); pfsp_flags(ap); native_flags(ap)
    card_flags(ap, ("hyper", "gadgets", "star-powers", "gears"))
    assert [x.dest for x in ap._actions][-4:] == ["hyper", "gadgets", "star_powers", "gears"]
    gp = argparse.ArgumentParser(); gpu_flags(gp); ga = gp.parse_args([])                 # GPU math flags: off by default
    assert (ga.tf32, ga.cudnn_bench, ga.amp) == (0, 0, 0) and apply_gpu_flags(ga, torch.device("cpu")) == ""
    ga.amp = 1; assert isinstance(autocast(ga, torch.device("cpu")), type(__import__("contextlib").nullcontext()))   # CPU: no autocast
    a = ap.parse_args(["--run", "t"])
    assert (a.n, a.rollout, a.epochs, a.seq, a.chunks, a.lr, a.bc_lr, a.gamma, a.clip, a.seed, a.opp_slots, a.sp) == (12, 32768, 3, 8, 512, 1e-4, 5e-4, 0.995, 0.15, 0, 3, 0.8)
    assert a.gadgets == a.star_powers == a.gears == a.hyper == 0 and a.native_lead == 0 and a.native_profile == "" and a.resume is None
    assert a.live_numbers == 0; old = os.environ.pop("NB_LIVE_NUMBERS", None); live_env(a); assert "NB_LIVE_NUMBERS" not in os.environ
    live_env(NS(live_numbers=1)); assert os.environ.pop("NB_LIVE_NUMBERS") == "1"
    if old is not None: os.environ["NB_LIVE_NUMBERS"] = old
    a.scenario_seeds = 3; smoke(a, 5); assert a.n == 12 and a.scenario_seeds == 3                      # off: unchanged
    a.smoke = True; smoke(a, 5); assert (a.n, a.rollout, a.chunks, a.bc_updates, a.eval_episodes, a.hours, a.scenario_seeds) == (5, 2048, 64, 1, 4, 0.2, 1)
    # battles: flags off = the cfg as given; an eval item's cfg
    A = NS(native_lead=0, gadgets=0, star_powers=0, gears=0, hyper=0, brawler="Sniper", eval_sliders="")
    cfg = {"tag": {"kind": "k1"}, "seed": 3}; assert battle_extras(A, cfg, None) is cfg
    tag = {"loc": "L", "chr": ["Sniper"] * 10}; c = eval_battle(A, {"div": 0, "tag": tag}, tag, 7, "evalb", None, 10)
    assert c["seed"] == 7 and c["ctl"] == list(range(10)) and c["tag"]["opp"] == list(range(1, 10)) and c["tag"]["intent"] == "none" and c["end"] == "player0"
    c = eval_battle(A, {"div": 0, "tag": tag}, tag, 7, "evalp_plan", None, 12); assert c["ctl"] == [0] and c["tag"]["opp"] == [] and c["tag"]["intent"] == "plan"
    # update: BC and PPO steps on a tiny synthetic batch move the weights; the stats rows; kl_beta
    from model import Policy
    from train_ppo import Buffer, split_params
    import obs_v5 as O
    torch.manual_seed(0); rng = np.random.default_rng(0); dev = torch.device("cpu")
    net = Policy(); ref = frozen(net.state_dict(), dev); main_p, x_p = split_params(net)
    opt = torch.optim.Adam(main_p, lr=1.0, eps=1e-5); opt_x = torch.optim.Adam(x_p, lr=1.0, eps=1e-5)
    n = 24; buf = Buffer(n); buf.n = n; buf.rew[:] = rng.normal(size=n); buf.val[:] = rng.normal(size=n); buf.done[11] = buf.done[23] = True
    buf.s[:] = rng.normal(size=buf.s.shape) * 0.1; buf.logp[:] = -3.0; buf.act[:, 0] = rng.integers(0, 17, n)
    traj = {1: list(range(12)), 2: list(range(12, 24))}; final = {1, 2}
    Aup = NS(gamma=0.99, lam=0.95, seq=4, int_adv=0, chunks=2, epochs=2, bc_lr=1e-3, lr=1e-4, clip=0.15, ent=0.001, aim_focus=0, imit_w=0,
             kl_free=0, kl_floor=0.02, kl_beta=0.5, kl_updates=60, bc_updates=2, vlive=0, aux_w=0)
    adv, ret, C, nrow = rollout_chunks(Aup, buf, traj, {}, final, False, dev); assert C.shape == (6, 4) and nrow == 24
    T = lambda x, dt=torch.float32: torch.as_tensor(x, device=dev).to(dt)
    g = {k: T(getattr(buf, k)[:n], dt) for k, dt in UPD_KEYS}
    assert update_targets(Aup, net, g, buf, traj, {}, final, n, np.arange(n), False, T) == ({}, {})   # heads off
    assert kl_beta(Aup, 2, None) == 0.0 and kl_beta(Aup, 2, ref) == 0.5 and kl_beta(Aup, 1000, ref) == 0.02
    w0 = [p.detach().clone() for p in main_p]
    for is_bc in (True, False):
        stats, xs = ppo_epochs(Aup, net, ref, opt, opt_x, main_p, x_p, dev, is_bc, C, g, T(adv), T(ret), T(~buf.dead[:n], torch.float32), 0.5, {}, None)
        assert len(stats) == 6 and len(stats[0]) == 5 and xs == {} and opt.param_groups[0]["lr"] == (1e-3 if is_bc else 1e-4)
        assert (stats[0][3] == 0.0) == is_bc                                    # KL only in PPO
    assert any(not torch.equal(p, q) for p, q in zip(main_p, w0))
    # log: field order (head first, extra before xrow), PFSP score
    ep = {"rank": 3, "truncated": False, "win": 0, "ret": 1.0, "ticks": 10, "storm_death": 0, "attack_steps": 2, "steps": 4,
          "terms": {k: 1.0 for k in __import__("nbpc.maenv", fromlist=["TERMS"]).TERMS}, "tag": {"kind": "k1"}}
    acts = np.zeros((4, 4), np.int64); acts[:2, 1] = 1; acts[:, 2] = 30
    row = progress_row({"update": 1, "phase": "ppo"}, [[1.0, 2, 3, 4, 5]], 0.5, 0.25, 9, 0, [ep], acts, ["/x/u00001.pt"], {}, NS(intent_scale=0),
                       {"extra_s": 0.123456}, {"curr_step": 2})
    ks = list(row); assert ks[:3] == ["update", "phase", "loss_pi"] and ks[-2:] == ["curr_step", "extra_s"] and row["extra_s"] == 0.1235
    assert row["rank"] == 3 and row["rank_k1"] == 3 and row["pfsp"] == {"u00001": [5.5, 0]} and row["aim_hist"][2] == 2 and row["move_hist"][0] == 4
    assert len(row["fire_hist"]) == len(O.FIRE)
    pf = {}; sp = {"rank": 1, "truncated": False, "player": 4, "tag": {"kind": "sp", "opp": [4], "slot": 1, "snap": "u1.pt", "n": 10}}
    pfsp_add(pf, sp, [None, "u1.pt"]); pfsp_add(pf, sp, [None, "u2.pt"])          # the second: the slot holds another snapshot now
    assert pf["u1.pt"][1] == 1 and abs(pf["u1.pt"][0] - (5.5 + 0.02 * (1 - 5.5))) < 1e-12
    # collect bookkeeping: a transition fills its row, a BC row without a label is dropped, compact moves the waiting rows
    b2 = Buffer(8); b2.n = 6; b2.bc[2] = True; pend = {10: 0, 11: 2, 12: 5}; tj, fin, hd = {}, set(), {10: 1, 11: 2}
    take_transition(b2, pend, tj, fin, hd, 10, 0.5, True, None, {"i_rew": 0.1, "te": 2.0})
    take_transition(b2, pend, tj, fin, hd, 11, 0.25, False, None, {})                 # BC row, no label
    take_transition(b2, pend, tj, fin, hd, 13, 1.0, True, None, {})                   # no pending row
    assert tj == {10: [0]} and fin == {10} and hd == {11: 2} and b2.complete[0] and float(b2.rew_int[0]) == np.float32(0.1) and b2.te[0] == 2.0
    assert pend == {12: 5} and b2.complete[2] and compact(b2, pend) == {12: 0} and b2.n == 1
    # League: pick weights, snapshot / eviction / slot reload, pfsp.json; log_episode routing; checkpoint key order
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        lg = League(td, NS(pfsp_p=2.0, league_every=2, league_size=2, opp_slots=2, opp_hold=1), np.random.default_rng(1))
        assert lg.pool == [] and lg.pf == {} and lg.rank("/x/u1.pt") == 5.5
        loaded = []; lname = [None, None]
        def ld(k): p = lg.pick(); loaded.append((k, os.path.basename(p))); lname[k] = os.path.basename(p)
        for u in (1, 2, 3, 4): lg.after_update(u, net, lname, ld)
        assert [os.path.basename(p) for p in lg.pool] == ["u00002.pt", "u00004.pt"] and loaded[:2] == [(0, "u00001.pt"), (1, "u00001.pt")]
        assert [k for k, _ in loaded] == [0, 1, 0, 1, 0] and json.load(open(lg.pf_path)) == {}
        lg.pf.update({"u00002.pt": [1.0, 3], "u00004.pt": [10.0, 3]})   # rank 1: weight 1; rank 10 (beaten every time): 0
        assert {os.path.basename(lg.pick()) for _ in range(50)} == {"u00002.pt"}
        logs = Logs(td, NS(eval_scenarios=0)); rows = []; scn = []
        tr = {"player": 1, "tag": {"kind": "k1"}}; op = {"player": 1, "tag": {"kind": "sp", "opp": [1]}, "rank": None}
        for r in (tr, op, {"player": 0, "tag": {"kind": "evalscn"}}, {"player": 0, "tag": {"kind": "evalb", "opp": []}}, {"player": 1, "tag": {"kind": "eval"}}):
            log_episode(r, {}, [None], rows, logs, scn.append)
        logs.close(); assert rows == [tr] and len(scn) == 1 and len(open(os.path.join(td, "eval_episodes.jsonl")).readlines()) == 1
        checkpoint(os.path.join(td, "c.pt"), net, opt, opt_x, None, 3, 7, NS(x=1), "L", 1.5, curr=None)
        ck = torch.load(os.path.join(td, "c.pt"), weights_only=False)
        assert list(ck) == ["model", "opt", "opt_x", "ref", "update", "agent_steps", "args", "loc", "obs_version", "curr", "eval_age_s"] and ck["update"] == 3
    # HidStore = the dict of rows it replaces (zeros for unknown ids, pop, growth past the capacity)
    hs = HidStore(3, cap=4); d = {}; z = np.zeros(3, np.float32)
    for t in range(200):
        ids = rng.choice(40, int(rng.integers(1, 12)), replace=False).astype(np.int64)
        want = np.stack([d.get(int(x), z) for x in ids]); assert np.array_equal(hs.get(ids), want)
        h2 = rng.normal(size=(len(ids), 3)).astype(np.float32); hs.put(ids, h2)
        for x, hh in zip(ids, h2): d[int(x)] = hh
        for x in rng.choice(40, 3).tolist(): hs.pop(x, None); d.pop(x, None)
        assert len(hs) == len(d) and all(x in hs for x in d)
    assert len(hs.H) > 4 and not hs.H[0].any()
    print("trainer_common ok")


if __name__ == "__main__":
    _check()
