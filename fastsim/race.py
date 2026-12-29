"""Which way of practicing makes her better? Every way goes on from the same policy for the same time, then plays the same battles.

    python -m fastsim.race --init $SIM_WORK/fast/piper_fast/last.pt --minutes 10 [--only plain,late,teach] [--seeds 2] [--auto 1]
A way is a set of fastsim.train flags (WAYS). Its score is the place and the share of wins over --battles battles with the bot's delay, once with
nothing misread and once with BrawlNet's recorded errors. The error bars are for the battles alone; how much two runs of the same way differ shows
with --seeds 2 or more. The runs are $SIM_WORK/fast/race_<way>_<seed>/ and one finished under the same rules of practice (fastsim.RULES) is not trained again. Writes $SIM_WORK/fast/race.md."""
import argparse, json, os
import torch
from fastsim import train as T

WAYS = dict(
    plain=[],                                                     # as practice runs without any of them
    eyes=["--eyes", "1"],                                         # BrawlNet's recorded errors in practice
    late=["--p-late", ".3"],                                      # more endgames
    hard=["--hard", "1", "--hard-win", ".3"],                     # a handicap that grows with her wins
    mirror=["--mirror", ".5"],                                    # flipped maps
    weak=["--weak-maps", ".5"],                                   # more of the maps she loses on
    teach=["--teach", ".01"],                                     # lessons from tried-out actions
    league=["--p-bots", ".4", "--p-old", ".6"],                   # more battles against her older selves
    ten=["--ticks", "2", "--gamma", ".9985"],                     # ten decisions a second in place of five
    piper=["--main-share", "1"],                                  # every learner is Piper
    all=["--p-late", ".2", "--hard", "1", "--mirror", ".5", "--weak-maps", ".3", "--teach", ".01"],
)


def table(rows):
    """rows: (way, seed, {"delay" / "eyes": evaluate()}, battles) -> markdown, the best place first"""
    f = lambda z, n: "%.2f ± %.2f | %.1f %% ± %.1f" % (z["rank"], 1.96 * 2.6 / n ** .5, 100 * z["win"], 196 * (z["win"] * (1 - z["win"]) / n) ** .5)
    return "\n".join(["| way | seed | place | wins | place, misreading | wins, misreading |", "|---|---|---|---|---|---|"] + ["| %s | %d | %s | %s |" % (w, s, f(r["delay"], n), f(r["eyes"], n)) for w, s, r, n in sorted(rows, key=lambda q: q[2]["delay"]["rank"])])


def main():
    ap = argparse.ArgumentParser(); A = ap.add_argument
    A("--init", default="", help="the policy they all go on from"); A("--minutes", type=float, default=10); A("--decisions", type=float, default=0, help="million decisions each in place of --minutes"); A("--only", default=""); A("--seeds", type=int, default=1); A("--battles", type=int, default=4096); A("--auto", type=int, default=1); A("--check", action="store_true"); a, more = ap.parse_known_args()
    if a.check: return check()
    if not a.init: ap.error("--init is needed")
    import fastsim as F
    from fastsim.net import load
    ways = [w for w in a.only.split(",") if w] or list(WAYS); me = F.rows()[0].index("Sniper"); dev = torch.device("cuda" if torch.cuda.is_available() else "cpu"); rows = []
    def rate(p):
        net, ck = load(p); net.to(dev); F.lib().fs_ticks(ck["ticks"]); torch.manual_seed(0); return dict(delay=T.evaluate(net, dev, me, a.battles), eyes=T.evaluate(net, dev, me, a.battles, eyes=1.0))
    r = rate(a.init); rows.append(("(before)", 0, r, a.battles)); print("before", json.dumps(r), flush=True)
    for s in range(a.seeds):
        for w in ways:
            run = "race_%s_%d" % (w, s); p = T.work(run, "last.pt")
            done = T.work(run, "done")
            if not (os.path.exists(done) and open(done).read() == str(F.RULES)):
                T.train(T.args(["--run", run, "--init", a.init, "--seed", str(s), "--auto", str(a.auto), "--minutes", str(a.minutes), "--decisions", str(a.decisions), "--lr", "4e-4", "--eval-min", "1e9", "--final", "0", *WAYS[w], *more]))
                with open(done, "w") as f: f.write(str(F.RULES))
                if torch.cuda.is_available(): torch.cuda.empty_cache()
            rows.append((w, s, rate(p), a.battles)); print(w, s, json.dumps(rows[-1][2]), flush=True)
            with open(T.work("race.md"), "w") as f: f.write(table(rows) + "\n")
    print(table(rows))


def check():
    for w, x in WAYS.items(): b = T.args(["--run", "x", *x]); assert b.run == "x" and (w == "plain") == (vars(b) == vars(T.args(["--run", "x"]))), w
    z = lambda r, w: dict(delay=dict(rank=r, win=w), eyes=dict(rank=r + .2, win=w)); t = table([("a", 0, z(3.5, .2), 100), ("b", 0, z(3.1, .3), 100)]).split("\n"); assert [q.split(" | ")[0] for q in t[2:]] == ["| b", "| a"], t
    print("race ok: %d ways" % len(WAYS))


if __name__ == "__main__": main()
