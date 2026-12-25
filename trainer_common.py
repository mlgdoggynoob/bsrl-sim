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
* HidStore: train_fast's main-process GRU state per agent id, one array with a row per live id (an unknown id reads
  zeros), same values as the dict of rows it replaces.
The update helpers import train_ppo's loss / target helpers when called (train_ppo imports this module).
"""
import argparse, json, os
import numpy as np
import torch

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
    pfr = lambda p: pf.get(os.path.basename(p), [5.5, 0])[0]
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
        e = pf.setdefault(tg["snap"], [5.5, 0]); e[0] += 0.02 * (E.rank10(r["rank"], E.tag_n(tg)) - e[0]); e[1] += 1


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
