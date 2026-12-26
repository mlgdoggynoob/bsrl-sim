"""Rating ladder: the same fixed battles for every player, so two checkpoints (or a checkpoint and the native AI / the rule
player) are compared battle by battle, with error bars.

    python -m ladder --players native,rules,runs/r60/ckpt_u0500.pt --suite field --episodes 300 --n 4
    python -m ladder --players A.pt,B.pt --suite field --vs B.pt --episodes 300      # head to head: 9 copies of B
    python -m ladder --report $SIM_WORK/ladder/field_Sniper                          # the table again from the saved rows
    python -m ladder --players rules --record DIR --first 1000 --episodes 3000        # its play as imitation rows (below)
    python -m ladder --check                                                          # self-check (no host)

Player 0 is the player under test, players 1-9 the native AI (or --vs CKPT). Players: "native" (the game's own AI),
"rules" (rule_player.py), "fresh" (an untrained policy) or a checkpoint path (sampled actions, as in training).

Suites (battle k is the same for every player: map, brawlers and seed come from k alone):
  mirror  the trainer's in-run eval: the first map, ten --brawler, seeds 1..N. Comparable with the r51 / r52 tables (#48).
  field   what a real match looks like: battle k plays map k mod 25, opponents = nine random brawlers of the roster.
  hard    field, against natives with --profile (default hard: human-like skills + 15 % damage and hp) that lead shots.
A policy trained on mirror battles can look strong there and weak on field: read both before exporting one.

--record DIR: player 0's rows of every battle placed --record-rank or better, as imitation.py shards for the trainers'
--imit-data (the policy's inputs as built here, so with --noise / --cmd-vel as in training). Meant for a teacher that
rates above the native AI the BC phase copies (the rule player places better but hits less, notes/piper_plan.md). Take
battles past the rated ones (--first) and a folder of their own: they never enter a ladder table.

Output: OUT/<player>.jsonl (one episode row per battle; a rerun plays only the missing battles) and OUT/table.md: rank,
win, top 3, kills, damage dealt / taken, hit rate, storm deaths with 95 % intervals, and each player's paired rank / win
difference to the first player (bootstrap over battles). Size: a rank's sd is about 2.9, so +-0.33 needs 300 battles and
+-0.2 about 800; a win rate near 12 % has +-3.7 points at 300.
"""
import argparse, json, multiprocessing as mp, os, sys, time
import numpy as np

SUITES = ("mirror", "field", "hard")
MIRROR_SEED0, FIELD_SEED0 = 1, 5_000_000     # below train_*'s 10,000,000: training never plays these battles
LEAD = 0.7                                   # suite hard: the natives' shot lead (as the bot profiles' own)
REC_EPS = 50                                 # battles per shard of --record
BOOT = 2000                                  # bootstrap resamples of a paired difference


# ------------------------------------------------------------------------------------------------ battles
def battle(suite, k, brawler, locs, roster):
    """(seed, location, 10 brawlers) of battle k: a function of its arguments only"""
    if suite == "mirror": return MIRROR_SEED0 + k, locs[0], [brawler] * 10
    rng = np.random.default_rng([FIELD_SEED0, k])
    return FIELD_SEED0 + k, locs[k % len(locs)], [brawler] + [str(x) for x in rng.choice(roster, 9)]


def battle_cfg(suite, k, brawler, locs, roster, native=False, vs=False):
    """MAEnv cfg of battle k: player 0 under test (native: its own AI plays), the rest native AI or, with vs, policies"""
    import env_v5 as E, obs_v5 as O
    from nbpc import diversity as D
    sd, loc, ch = battle(suite, k, brawler, locs, roster)
    tag = {"loc": loc, "chr": ch, "team_size": 1, "groups": [0] * 10, "kind": "eval", "opp": list(range(1, 10)) if vs else [],
           "intent": "none", "sliders": [float(v) for v in O.preset_vec("balanced")], "k": k}
    cfg = {"div": D.make_div(location=loc, chr=ch), "tag": tag, "seed": sd, "ctl": list(range(10)) if vs else [0], "end": "player0"}
    if native: cfg["native_ctl"] = True
    return E.with_native_lead(cfg, LEAD) if suite == "hard" else cfg


# ------------------------------------------------------------------------------------------------ play
def load(path):
    """a checkpoint's Policy on the CPU ('fresh': untrained), every brawler's stats in its hero table"""
    import torch, env_v5 as E, obs_v5 as O
    from model import Policy
    torch.manual_seed(0); net = Policy().eval()
    if path != "fresh": net.load_state_dict(torch.load(path, map_location="cpu", weights_only=False)["model"], strict=False)
    net.add_heroes([O.brawler_stats(c) for c in sorted(E.heroes())])
    return net


def play(player, a, ks, n, conn, w):
    """worker w: battles ks of one player on n instances -> conn: each finished battle's episode row, None at the end"""
    try:
        import torch
        torch.set_num_threads(1)
        import env_v5 as E, obs_v5 as O, fast_obs as FO
        from fast_act import StackedActor, _OFF
        from model import HID
        from train_ppo import policy_s, priv
        from trainer_common import HidStore
        locs = E.locations(); roster = E.heroes(); queue = list(ks); native = player == "native"
        rp = None
        if player == "rules":
            import rule_player as RP
            rp = RP.RulePlayer()
        nets = [] if native or rp else [load(player)]
        if a.vs: nets = (nets or [load("fresh")]) + [load(a.vs)]    # players 1-9
        torch.manual_seed(a.seed + 1000 * w)
        bf = lambda rng, i: battle_cfg(a.suite, queue.pop(0), a.brawler, locs, roster, native, bool(a.vs)) if queue else None
        E.Env.slider_scale = 0.0; E.Env.record = False
        prof = E.native_profiles(a.profile if a.suite == "hard" else "")
        env = E.Env(n, bf, ticks=2, fair=True, max_ticks=a.max_ticks, verbose=False, seed=w, tag="lad%d_%d" % (os.getpid(), w), inst_env=E.profile_env(prof))
        rec = Recorder(a.record, w, a.record_rank) if a.record else None
        ob = FO.FastObsV5(noise={0: None, 1: O.NOISE, 2: O.NOISE_2M}[a.noise], seed=a.seed + 1000 * w)
        actor = StackedActor(torch.device("cpu")) if nets else None; hid = HidStore(HID); n_ep = 0
        try:
            while True:
                obs, ids, tr = env.poll(min_ready=1, max_wait=0.003)
                for aid, _, done, _, rank in tr:
                    if done: hid.pop(aid, None)
                    if done and rec: rec.end(int(aid), rank)
                for r in env.episodes[n_ep:]:
                    if rp is not None: rp.reset()
                    if r["player"] == 0: conn.send(r)
                n_ep = len(env.episodes)
                if all(s.state == "idle" for s in env.I): break
                if not len(ids): continue
                if native: env.send(ids, np.zeros((len(ids), 4), np.int64)); continue    # its AI acts: the actions are not sent
                o = ob.build(obs["vec"], obs["grid"], env.last_meta, ids, who=env.last_who, cmd=env.cmd_vel(ids) if a.cmd_vel else None)
                s = policy_s(env, ids, o); A = np.zeros((len(ids), 4), np.int64)
                if actor is not None:
                    me = np.array([int(x) & 15 == 0 for x in ids]); X = np.zeros((len(ids), _OFF[4]), np.float32)
                    X[:, :_OFF[1]] = s; X[:, _OFF[1]:_OFF[2]] = o["ent"].reshape(len(ids), -1)
                    X[:, _OFF[2]:_OFF[3]] = o["grid"].reshape(len(ids), -1); X[:, _OFF[3]:_OFF[4]] = priv(env, ids)
                    A, _, _, h = actor.act_block(nets, np.where(me, 0, len(nets) - 1), X, hid.get(ids)); hid.put(ids, h)
                if rp is not None:
                    m = np.flatnonzero([int(x) & 15 == 0 for x in ids])
                    if len(m): A[m] = rp.act_batch({q: o[q][m] for q in ("self", "ent", "grid")}, s[m], [ids[j] for j in m], env.last_meta[m])
                if rec:
                    for j in np.flatnonzero([int(x) & 15 == 0 for x in ids]): rec.add(int(ids[j]), s[j], o["ent"][j], o["grid"][j], A[j])
                env.send(ids, A)
            if rec: rec.flush()
        finally: env.close()
        conn.send(None)
    except Exception:
        import traceback
        conn.send({"error": traceback.format_exc()})


class Recorder:
    """player 0's rows per battle -> imitation shards DIR/w<worker>_<k>.npz of REC_EPS battles; only places <= top are kept"""
    def __init__(self, out, w, top): self.out, self.w, self.top, self.live, self.eps, self.k = out, w, top, {}, [], 0

    def add(self, aid, s, ent, grid, act):
        self.live.setdefault(aid, []).append((s.astype(np.float16), ent.astype(np.float16), grid.astype(np.uint8), act.astype(np.int16)))

    def end(self, aid, rank):
        rows = self.live.pop(aid, None)
        if rows and rank is not None and rank <= self.top: self.eps.append(rows)
        if len(self.eps) >= REC_EPS: self.flush()

    def flush(self):
        import imitation as IM
        if not self.eps: return
        col = [np.stack([x[c] for e in self.eps for x in e]) for c in range(4)]; ep = np.repeat(np.arange(len(self.eps)), [len(e) for e in self.eps])
        while os.path.exists(p := os.path.join(self.out, "w%d_%04d.npz" % (self.w, self.k))): self.k += 1     # a second recording adds shards
        IM.write_shard(p, *col, np.ones(len(ep), np.float32), ep, source="ladder"); self.eps = []


def name_of(player):
    """a player's file name: native / rules / fresh, or run_u0500 for runs/run/ckpt_u0500.pt"""
    if player in ("native", "rules", "fresh"): return player
    p = os.path.abspath(player); b = os.path.splitext(os.path.basename(p))[0]
    return "%s_%s" % (os.path.basename(os.path.dirname(p)), b[5:] if b.startswith("ckpt_") else b)


def read(path):
    """{battle k: episode row} of a rows file"""
    if not os.path.exists(path): return {}
    with open(path) as f: return {r["tag"]["k"]: r for r in map(json.loads, f)}


def run_player(player, a, out):
    """the battles of one player that OUT/<player>.jsonl does not have yet, over --procs processes"""
    path = os.path.join(out, name_of(player) + ".jsonl"); have = read(path); todo = [k for k in range(a.first, a.first + a.episodes) if k not in have]
    if not todo: print("%s: all %d battles are there" % (name_of(player), a.episodes), flush=True); return
    np_ = min(a.procs or (a.n + 1) // 2, a.n, len(todo)); cut = np.linspace(0, a.n, np_ + 1).round().astype(int)
    ctx = mp.get_context("spawn"); conns, procs = [], []          # spawn: no torch state from this process
    for w in range(np_):
        c, d = ctx.Pipe(); p = ctx.Process(target=play, args=(player, a, todo[w::np_], int(cut[w + 1] - cut[w]), d, w), daemon=True)
        p.start(); d.close(); conns.append(c); procs.append(p)
    t0 = time.time(); left = list(conns); done = 0
    with open(path, "a") as f:
        while left:
            for c in mp.connection.wait(left):
                try: r = c.recv()
                except EOFError: r = {"error": "a worker died"}
                if r is None: left.remove(c); continue
                if "error" in r: [p.terminate() for p in procs]; raise RuntimeError(r["error"])
                f.write(json.dumps(r) + "\n"); f.flush(); done += 1
                if done % 25 == 0: print("%s: %d / %d battles, %.0f s" % (name_of(player), done, len(todo), time.time() - t0), flush=True)
    [p.join(30) for p in procs]
    print("%s: %d battles in %.0f s" % (name_of(player), done, time.time() - t0), flush=True)


# ------------------------------------------------------------------------------------------------ table
def stats(rows):
    """an episode list's numbers: mean and half 95 % interval of rank / win / top 3, means of the rest. A battle cut at
    --max-ticks counts with its tie rank (players still alive share it) and is no win"""
    ok = [r for r in rows if r["rank"] is not None]; n = len(ok)
    if not n: return {"n": 0}
    rk = np.array([r["rank"] for r in ok], float); win = np.array([r["rank"] == 1 for r in ok], float); top = (rk <= 3).astype(float)
    ci = lambda x: round(float(1.96 * x.std(ddof=1) / np.sqrt(n)), 3) if n > 1 else None
    t = lambda k: round(float(np.mean([r["terms"][k] for r in ok])), 2)
    return {"n": n, "cut": sum(bool(r["truncated"]) for r in ok), "rank": round(float(rk.mean()), 2), "rank_ci": ci(rk), "win": round(float(win.mean()), 3), "win_ci": ci(win),
            "top3": round(float(top.mean()), 3), "kills": t("kills"), "dealt": t("dealt"), "taken": t("taken"), "cubes": t("cubes"),
            "hit": round(sum(r["terms"]["hits"] for r in ok) / max(1.0, sum(r["terms"]["shots"] for r in ok)), 3),
            "storm": round(float(np.mean([r["storm_death"] for r in ok])), 3), "secs": round(float(np.mean([r["ticks"] for r in ok])) / 20, 1)}


def paired(A, B, f, seed=0):
    """mean of f(A[k]) - f(B[k]) over the battles both played, and its bootstrap 95 % interval -> (d, lo, hi, n)"""
    ks = sorted(k for k in A if k in B and A[k]["rank"] is not None and B[k]["rank"] is not None)
    if len(ks) < 2: return None
    d = np.array([f(A[k]) - f(B[k]) for k in ks], float)
    m = d[np.random.default_rng(seed).integers(0, len(d), (BOOT, len(d)))].mean(1)
    return float(d.mean()), float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975)), len(d)


def table(names, rows):
    """the markdown table of {name: {k: row}}, players in order; differences against the first"""
    pc = lambda x: "%.0f %%" % (100 * x)
    L = ["| player | battles | rank (95 %%) | win | top 3 | kills | dealt | taken | hits / shot | storm deaths | seconds alive | rank vs %s | win vs %s |" % (names[0], names[0]),
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, nm in enumerate(names):
        s = stats(list(rows[nm].values()))
        if not s["n"]: L.append("| %s | 0 |%s" % (nm, " |" * 11)); continue
        dr = paired(rows[nm], rows[names[0]], lambda r: r["rank"]) if i else None; dw = paired(rows[nm], rows[names[0]], lambda r: 100.0 * (r["rank"] == 1)) if i else None
        L.append("| %s | %d | %.2f ± %.2f | %s ± %.0f | %s | %.2f | %.1f | %.1f | %.2f | %s | %.0f | %s | %s |" % (
            nm, s["n"], s["rank"], s["rank_ci"] or 0, pc(s["win"]), 100 * (s["win_ci"] or 0), pc(s["top3"]), s["kills"], s["dealt"], s["taken"], s["hit"], pc(s["storm"]), s["secs"],
            "%+.2f [%+.2f, %+.2f]" % dr[:3] if dr else "", "%+.0f [%+.0f, %+.0f]" % dw[:3] if dw else ""))
    return "\n".join(L)


def report(out, names=None):
    names = names or sorted(os.path.splitext(f)[0] for f in os.listdir(out) if f.endswith(".jsonl"))
    t = table(names, {nm: read(os.path.join(out, nm + ".jsonl")) for nm in names})
    with open(os.path.join(out, "table.md"), "w") as f: f.write(t + "\n")
    print(t, flush=True)


# ------------------------------------------------------------------------------------------------ self-check
def _check():
    locs = ["M%d" % i for i in range(25)]; roster = ["B%d" % i for i in range(40)]
    assert battle("mirror", 0, "Sniper", locs, roster) == (1, "M0", ["Sniper"] * 10)
    a, b = battle("field", 7, "Sniper", locs, roster), battle("field", 7, "Sniper", locs, roster)
    assert a == b and a[1] == "M7" and a[2][0] == "Sniper" and len(a[2]) == 10 and a[0] < 10_000_000      # same battle for every player, no training seed
    assert battle("hard", 7, "Sniper", locs, roster) == a and battle("field", 8, "Sniper", locs, roster)[2] != a[2]
    assert {battle("field", k, "X", locs, roster)[1] for k in range(25)} == set(locs)
    row = lambda k, rk: {"rank": rk, "truncated": False, "terms": dict(kills=1, dealt=2.0, taken=1.0, cubes=0, hits=1, shots=4), "storm_death": 0, "ticks": 600, "tag": {"k": k}}
    A = {k: row(k, 1 + k % 3) for k in range(60)}; B = {k: row(k, 2 + k % 3) for k in range(60)}
    s = stats(list(A.values())); assert s["rank"] == 2.0 and s["win"] == 0.333 and s["hit"] == 0.25 and s["secs"] == 30.0, s
    d = paired(B, A, lambda r: r["rank"]); assert d == (1.0, 1.0, 1.0, 60)                                # paired: the battles' own spread cancels
    assert paired(A, {}, lambda r: 0) is None and "+1.00 [+1.00, +1.00]" in table(["a", "b"], {"a": A, "b": B})
    assert name_of("/w/runs/r51/ckpt_u1883.pt") == "r51_u1883" and name_of("/w/runs/r51/bc.pt") == "r51_bc" and name_of("rules") == "rules"
    import tempfile, obs_v5 as O, imitation as IM                       # --record: kept places only, the rows come back, shards add up
    with tempfile.TemporaryDirectory() as td:
        def rows(R, aid, n):
            for j in range(n): R.add(aid, np.full(O.N_S, j, np.float32), np.zeros((O.N_ENT, O.F_ENT), np.float32), np.zeros((O.G, O.G), np.uint8), np.array([j % 17, 0, 9, 0]))
        for _ in range(2):
            R = Recorder(td, 0, 5); rows(R, 16, 3); rows(R, 32, 4); rows(R, 48, 5); rows(R, 64, 2)
            R.end(16, 1); R.end(32, 9); R.end(48, 5); R.end(64, None); R.flush(); R.flush()
        ds = IM.load(td); assert len(os.listdir(td)) == 2 and ds.eps.tolist() == [[0, 3], [3, 8], [8, 11], [11, 16]] and ds.a["s"][7, 0] == 4 and ds.a["act"][7].tolist() == [4, 0, 9, 0]
    print("ladder ok: battles fixed by k, paired differences, table, recorder")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--players", default="native,rules", help="comma list: native, rules, fresh or checkpoint paths; the first is the reference")
    ap.add_argument("--suite", default="field", choices=SUITES); ap.add_argument("--episodes", type=int, default=300)
    ap.add_argument("--brawler", default="Sniper", help="player 0's brawler (characters.csv name; Sniper = Piper)")
    ap.add_argument("--vs", default="", help="CKPT: players 1-9 are copies of it instead of the native AI")
    ap.add_argument("--profile", default="hard", help="suite hard: the native bot profile (botfx.c)")
    ap.add_argument("--n", type=int, default=4, help="game host instances"); ap.add_argument("--procs", type=int, default=0, help="processes (0 = one per 2 instances)")
    ap.add_argument("--noise", type=int, default=1, help="vision noise as train_fast --noise (0 = clean, 2 = two-model vision)")
    ap.add_argument("--cmd-vel", type=int, default=0, help="own velocity = the commanded move, as live and as train_fast --cmd-vel")
    ap.add_argument("--max-ticks", type=int, default=4000); ap.add_argument("--seed", type=int, default=0, help="noise / action sampling seed")
    ap.add_argument("--out", default="", help="folder (default $SIM_WORK/ladder/<suite>_<brawler>[_vs_<ckpt>])")
    ap.add_argument("--first", type=int, default=0, help="the first battle's index k (--record: past the rated battles)")
    ap.add_argument("--record", default="", help="folder: save player 0's rows as imitation shards (--imit-data); the episode rows go to DIR/rows")
    ap.add_argument("--record-rank", type=int, default=5, help="--record keeps battles placed this or better")
    ap.add_argument("--report", default="", help="print the table of a folder and stop"); ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check: return _check()
    if a.report: return report(a.report)
    import env_v5 as E
    if a.record:
        os.makedirs(a.record, exist_ok=True); a.out = a.out or os.path.join(a.record, "rows")
        if len([p for p in a.players.split(",") if p]) != 1 or a.players == "native": ap.error("--record takes one player, not native (its actions are not sent)")
    out = a.out or os.path.join(E.WORK, "ladder", "%s_%s%s" % (a.suite, a.brawler, "_vs_" + name_of(a.vs) if a.vs else "")); os.makedirs(out, exist_ok=True)
    players = [p for p in a.players.split(",") if p]
    for p in players: run_player(p, a, out)
    report(out, [name_of(p) for p in players])


if __name__ == "__main__":
    sys.exit(main())
