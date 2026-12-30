"""Rating ladder: the same fixed battles for every player, so two of them are compared battle by battle, with error bars.

    python -m realgame.ladder --players native,rules --suite field --episodes 300 --n 4
    python -m realgame.ladder --report $SIM_WORK/ladder/field_Sniper                          # the table again from the saved rows
    python -m realgame.ladder --check                                                          # self-check (no host)

Player 0 is the player under test, players 1-9 the native AI. Players here: "native" (the game's own AI) and "rules"
(rule_player.py). A fastsim policy plays the same battles through fastsim.host, which uses battle_cfg, read, table and report.

Suites (battle k is the same for every player: map, brawlers and seed come from k alone):
  field   what a real match looks like: battle k plays map k mod 25, opponents = nine random brawlers of the roster.
  hard    field, against natives with --profile (default hard: human-like skills + 15 % damage and hp) that lead shots.

Output: OUT/<player>.jsonl (one episode row per battle; a rerun plays only the missing battles) and OUT/table.md: rank,
win, top 3, kills, damage dealt / taken, hit rate, storm deaths with 95 % intervals, and each player's paired rank / win
difference to the first player (bootstrap over battles). Size: a rank's sd is about 2.9, so +-0.33 needs 300 battles and
+-0.2 about 800; a win rate near 12 % has +-3.7 points at 300.
"""
import argparse, json, multiprocessing as mp, os, sys, time
import numpy as np

SUITES = ("field", "hard")
PLAYERS = ("native", "rules")
FIELD_SEED0 = 5_000_000                      # below env_v5.make_battle_fn's 10,000,000: random battles never repeat these
LEAD = 0.7                                   # suite hard: the natives' shot lead (as the bot profiles' own)
BOOT = 2000                                  # bootstrap resamples of a paired difference


# ------------------------------------------------------------------------------------------------ battles
def battle(k, brawler, locs, roster):
    """(seed, location, 10 brawlers) of battle k: a function of its arguments only"""
    rng = np.random.default_rng([FIELD_SEED0, k])
    return FIELD_SEED0 + k, locs[k % len(locs)], [brawler] + [str(x) for x in rng.choice(roster, 9)]


def battle_cfg(suite, k, brawler, locs, roster, native=False):
    """MAEnv cfg of battle k: player 0 under test (native: its own AI plays), the rest native AI"""
    from realgame import env_v5 as E, obs_v5 as O
    from nbpc import diversity as D
    assert suite in SUITES, suite
    sd, loc, ch = battle(k, brawler, locs, roster)
    tag = {"loc": loc, "chr": ch, "team_size": 1, "groups": [0] * 10, "intent": "none",
           "sliders": [float(v) for v in O.preset_vec("balanced")], "k": k}
    cfg = {"div": D.make_div(location=loc, chr=ch), "tag": tag, "seed": sd, "ctl": [0], "end": "player0"}
    if native: cfg["native_ctl"] = True
    return E.with_native_lead(cfg, LEAD) if suite == "hard" else cfg


# ------------------------------------------------------------------------------------------------ play
def play(player, a, ks, n, conn, w):
    """worker w: battles ks of one player on n instances -> conn: each finished battle's episode row, None at the end"""
    try:
        from realgame import env_v5 as E, obs_v5 as O
        locs = E.locations(); roster = E.heroes(); queue = list(ks); native = player == "native"
        rp = None
        if not native:
            from realgame import rule_player as RP
            rp = RP.RulePlayer()
        bf = lambda rng, i: battle_cfg(a.suite, queue.pop(0), a.brawler, locs, roster, native) if queue else None
        E.Env.slider_scale = 0.0; E.Env.record = False
        prof = E.native_profiles(a.profile if a.suite == "hard" else "")
        env = E.Env(n, bf, ticks=2, fair=True, max_ticks=a.max_ticks, verbose=False, seed=w, tag="lad%d_%d" % (os.getpid(), w), inst_env=E.profile_env(prof))
        ob = O.ObsV5(noise={0: None, 1: O.NOISE, 2: O.NOISE_2M}[a.noise], seed=a.seed + 1000 * w); n_ep = 0
        try:
            while True:
                obs, ids, _ = env.poll(min_ready=1, max_wait=0.003)
                for r in env.episodes[n_ep:]:
                    if rp is not None: rp.reset()
                    if r["player"] == 0: conn.send(r)
                n_ep = len(env.episodes)
                if all(s.state == "idle" for s in env.I): break
                if not len(ids): continue
                if native: env.send(ids, np.zeros((len(ids), 4), np.int64)); continue    # its AI acts: the actions are not sent
                o = ob.build(obs["vec"], obs["grid"], env.last_meta, ids, who=env.last_who, cmd=env.cmd_vel(ids) if a.cmd_vel else None)
                env.send(ids, rp.act_batch(o, E.policy_s(env, ids, o), ids, env.last_meta))
        finally: env.close()
        conn.send(None)
    except Exception:
        import traceback
        conn.send({"error": traceback.format_exc()})


def read(path):
    """{battle k: episode row} of a rows file"""
    if not os.path.exists(path): return {}
    with open(path) as f: return {r["tag"]["k"]: r for r in map(json.loads, f)}


def run_player(player, a, out):
    """the battles of one player that OUT/<player>.jsonl does not have yet, over --procs processes"""
    path = os.path.join(out, player + ".jsonl"); have = read(path); todo = [k for k in range(a.first, a.first + a.episodes) if k not in have]
    if not todo: print("%s: all %d battles are there" % (player, a.episodes), flush=True); return
    np_ = min(a.procs or (a.n + 1) // 2, a.n, len(todo)); cut = np.linspace(0, a.n, np_ + 1).round().astype(int)
    ctx = mp.get_context("spawn"); conns, procs = [], []          # spawn: no state from this process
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
                if done % 25 == 0: print("%s: %d / %d battles, %.0f s" % (player, done, len(todo), time.time() - t0), flush=True)
    [p.join(30) for p in procs]
    print("%s: %d battles in %.0f s" % (player, done, time.time() - t0), flush=True)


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
    a, b = battle(7, "Sniper", locs, roster), battle(7, "Sniper", locs, roster)
    assert a == b and a[1] == "M7" and a[2][0] == "Sniper" and len(a[2]) == 10 and a[0] < 10_000_000      # same battle for every player
    assert battle(8, "Sniper", locs, roster)[2] != a[2] and {battle(k, "X", locs, roster)[1] for k in range(25)} == set(locs)
    row = lambda k, rk: {"rank": rk, "truncated": False, "terms": dict(kills=1, dealt=2.0, taken=1.0, cubes=0, hits=1, shots=4), "storm_death": 0, "ticks": 600, "tag": {"k": k}}
    A = {k: row(k, 1 + k % 3) for k in range(60)}; B = {k: row(k, 2 + k % 3) for k in range(60)}
    s = stats(list(A.values())); assert s["rank"] == 2.0 and s["win"] == 0.333 and s["hit"] == 0.25 and s["secs"] == 30.0, s
    d = paired(B, A, lambda r: r["rank"]); assert d == (1.0, 1.0, 1.0, 60)                                # paired: the battles' own spread cancels
    assert paired(A, {}, lambda r: 0) is None and "+1.00 [+1.00, +1.00]" in table(["a", "b"], {"a": A, "b": B})
    print("ladder ok: battles fixed by k, paired differences, table")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--players", default="native,rules", help="comma list of native, rules; the first is the reference")
    ap.add_argument("--suite", default="field", choices=SUITES); ap.add_argument("--episodes", type=int, default=300)
    ap.add_argument("--brawler", default="Sniper", help="player 0's brawler (characters.csv name; Sniper = Piper)")
    ap.add_argument("--profile", default="hard", help="suite hard: the native bot profile (botfx.c)")
    ap.add_argument("--n", type=int, default=4, help="game host instances"); ap.add_argument("--procs", type=int, default=0, help="processes (0 = one per 2 instances)")
    ap.add_argument("--noise", type=int, default=1, help="obs_v5 vision noise: 0 = clean, 1 = NOISE, 2 = NOISE_2M (two-model vision)")
    ap.add_argument("--cmd-vel", type=int, default=0, help="own velocity = the commanded move, as live")
    ap.add_argument("--max-ticks", type=int, default=4000); ap.add_argument("--seed", type=int, default=0, help="noise seed")
    ap.add_argument("--out", default="", help="folder (default $SIM_WORK/ladder/<suite>_<brawler>)")
    ap.add_argument("--first", type=int, default=0, help="the first battle's index k")
    ap.add_argument("--report", default="", help="print the table of a folder and stop"); ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check: return _check()
    if a.report: return report(a.report)
    from realgame import env_v5 as E
    players = [p for p in a.players.split(",") if p]; bad = [p for p in players if p not in PLAYERS]
    if bad: ap.error("unknown player %s (one of %s; a fastsim checkpoint plays through python -m fastsim.host)" % (bad, ", ".join(PLAYERS)))
    out = a.out or os.path.join(E.WORK, "ladder", "%s_%s" % (a.suite, a.brawler)); os.makedirs(out, exist_ok=True)
    for p in players: run_player(p, a, out)
    report(out, players)


if __name__ == "__main__":
    sys.exit(main())
