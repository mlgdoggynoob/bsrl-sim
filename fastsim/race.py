"""Which way of practicing makes her better? Every way goes on from the same policy for the same time, then plays the same battles.

    python -m fastsim.race --init $SIM_WORK/fast/piper_fast/last.pt --minutes 10 [--only plain,late,teach] [--seeds 2] [--auto 1]
    python -m fastsim.race --init CKPT --set more --tough 1 --minutes 10        # the second list of ways, scored against hard opponents too
    python -m fastsim.race --set size --minutes 120 --tough 1 --ref CKPT        # network sizes, each from zero for the same wall time
A way is a set of fastsim.train flags (WAYS; MORE is the second list, --set all both). Its score is the place and the share of wins over --battles battles with the bot's delay, once with
nothing misread and once with BrawlNet's recorded errors. The error bars are for the battles alone; how much two runs of the same way differ shows
with --seeds 2 or more. --tough 1 adds two scores and sorts by the second: against the scripted opponents at their best, and against nine
players run by the policy everyone started from (--ref: another one). A policy can climb on easy opponents without getting better at
those; python -m fastsim.judge gives the same scores to runs that are finished.
--set size (SIZES) starts from nothing, not from --init: width 256 and 512, and with --only d256,d512,d256deep one more. A larger network gets fewer decisions in the
same time, which is the point: the wall time is what a long run has. These runs are $SIM_WORK/fast/size_<way>_<minutes>m_<seed>/; one that was stopped goes on when called again. The runs are $SIM_WORK/fast/race_<way>_<seed>/ and one finished under the same rules of practice (fastsim.RULES) is not trained again. Writes $SIM_WORK/fast/race.md."""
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
MORE = dict(
    selfplay=["--p-bots", ".2", "--p-old", ".2"],                 # four battles in five against herself, her older selves in a fifth of those seats
    best=["--p-best", "1"],                                       # every scripted opponent at its best
    spoiler=["--foes", "SPOILER"],                                # opponents trained to beat her, for half as long before this way starts, join the older selves
    open=["--p-open", ".6"],                                      # openings: most battles stop after 30 s
    ema=["--ema", ".99"],                                         # the average of the last weights
    top=["--top-adv", ".25"],                                     # learn from the quarter of the decisions that surprised most
    explore=["--ent", ".03", "--ent-end", ".01"],                 # more random tries
    lag=["--shot-lag", "2"],                                      # shots leave as late as the live bot's
    current=["--numbers", "current"],                             # the newest game's numbers (python -m fastsim.numbers FILE first)
    styles=["--p-bots", ".3", "--p-old", ".2", "--styles", ".7"], # against herself, where most opponents have a style of their own, from careful to reckless
    habits=["--habits", "1", "--p-fixed", ".7"],                  # she reads what each enemy did so far; most scripted opponents have a side they strafe to
    ease=["--ease", ".5"],                                        # her aim leads by half an enemy's walk: he turns before the shot arrives
    seen=["--see-shots", "1"],                                    # she notices the attacks of scripted opponents too
    tough=["--p-bots", ".3", "--p-old", ".3", "--p-best", ".5", "--p-open", ".3", "--ema", ".99", "--shot-lag", "2"],
)
SIZES = dict(d256=["--d", "256"], d512=["--d", "512"], d256deep=["--d", "256", "--deep", "2"])      # the last only when --only names it
COLUMNS = dict(delay="", eyes=", misreading", best=", best scripted", self=", nine of herself", copy=", copies of the game's AI")


def cell(z, n): return "%.2f ± %.2f | %.1f %% ± %.1f" % (z["rank"], 1.96 * 2.6 / n ** .5, 100 * z["win"], 196 * (z["win"] * (1 - z["win"]) / n) ** .5)


def table(rows):
    """rows: (way, seed, {"delay" / "eyes" / "best" / "self": evaluate()}, battles) -> markdown, the best place first (against herself when that was played)"""
    c = [k for k in COLUMNS if all(k in r for _, _, r, _ in rows)]; by = "self" if "self" in c else "delay"
    return "\n".join(["| way | seed | " + " | ".join("place%s | wins%s" % (COLUMNS[k], COLUMNS[k]) for k in c) + " |", "|---|---" + "|---|---" * len(c) + "|"] + ["| %s | %d | %s |" % (w, s, " | ".join(cell(r[k], n) for k in c)) for w, s, r, n in sorted(rows, key=lambda q: q[2][by]["rank"])])


def main():
    ap = argparse.ArgumentParser(); A = ap.add_argument
    A("--init", default="", help="the policy they all go on from"); A("--minutes", type=float, default=10); A("--decisions", type=float, default=0, help="million decisions each in place of --minutes"); A("--only", default=""); A("--seeds", type=int, default=1); A("--battles", type=int, default=4096); A("--auto", type=int, default=1); A("--set", default="first", choices=["first", "more", "all", "size"], help="which list of ways runs without --only"); A("--tough", type=int, default=0, help="1: also score against hard opponents, and sort by that"); A("--ref", default="", help="--tough: the policy that plays the nine others (default: --init; --set size: the first size)"); A("--check", action="store_true"); a, more = ap.parse_known_args()
    if a.check: return check()
    zero = a.set == "size"
    if zero: a.init = ""
    elif not a.init: ap.error("--init is needed")
    import fastsim as F
    from fastsim.net import load_all
    every = SIZES if zero else {**WAYS, **MORE}; ways = [w for w in a.only.split(",") if w] or list(dict(first=WAYS, more=MORE, all=every, size=("d256", "d512"))[a.set]); me = F.rows()[0].index("Sniper"); dev = torch.device("cuda" if torch.cuda.is_available() else "cpu"); rows = []
    ref = a.ref or a.init; lat = T.args(["--run", "x", *more]).lat      # --lat LO,HI among the flags for training: the battles that score have that delay too
    def rate(p):
        F.use_numbers("build"); (net, ck), *foe = load_all([p] + [ref or p] * a.tough, dev); F.lib().fs_ticks(ck["ticks"]); F.lib().fs_shots(0); ease = ck.get("args", {}).get("ease", 0); torch.manual_seed(0); r = dict(delay=T.evaluate(net, dev, me, a.battles, lat=lat, ease=ease), eyes=T.evaluate(net, dev, me, a.battles, eyes=1.0, lat=lat, ease=ease))
        if foe: r.update(best=T.evaluate(net, dev, me, a.battles, field="best", lat=lat, ease=ease), self=T.evaluate(net, dev, me, a.battles, field="self", ref=foe[0][0], ref_ticks=foe[0][1]["ticks"], lat=lat, ease=ease))
        return r
    if not zero: r = rate(a.init); rows.append(("(before)", 0, r, a.battles)); print("before", json.dumps(r), flush=True)
    for s in range(a.seeds):
        for w in ways:
            run = "size_%s_%s_%d" % (w, "%gM" % a.decisions if a.decisions else "%gm" % a.minutes, s) if zero else "race_%s_%d" % (w, s); p = T.work(run, "last.pt")
            done = T.work(run, "done")
            if not (os.path.exists(done) and open(done).read() == str(F.RULES)):
                go = lambda name, part, flags: T.train(T.args(["--run", name, *(["--resume", "1"] if zero else ["--init", a.init, "--lr", "4e-4"]), "--seed", str(s), "--auto", str(a.auto), "--minutes", str(a.minutes * part), "--decisions", str(a.decisions * part), "--eval-min", "1e9", "--final", "0", *flags, *more]))
                flags = every[w]
                if "SPOILER" in flags: foe = "race_spoil_%d" % s; go(foe, .5, ["--spoil", a.init]); flags = [T.work(foe, "last.pt") if x == "SPOILER" else x for x in flags]
                go(run, 1, flags)
                with open(done, "w") as f: f.write(str(F.RULES))
                if torch.cuda.is_available(): torch.cuda.empty_cache()
            ref = ref or p      # sizes without --ref: the first one plays the nine others
            rows.append((w, s, rate(p), a.battles)); print(w, s, json.dumps(rows[-1][2]), flush=True)
            with open(T.work("size.md" if zero else "race.md"), "w") as f: f.write(table(rows) + "\n")
    print(table(rows))


def check():
    assert not set(WAYS) & set(MORE); size = [T.args(["--run", "x", *x]) for x in SIZES.values()]; assert [(b.d, b.deep) for b in size] == [(256, 0), (512, 0), (256, 2)] and vars(size[0]) == vars(T.args(["--run", "x"]))
    for w, x in {**WAYS, **MORE}.items(): b = T.args(["--run", "x", *x]); assert b.run == "x" and (w == "plain") == (vars(b) == vars(T.args(["--run", "x"]))), w
    z = lambda r, w: dict(delay=dict(rank=r, win=w), eyes=dict(rank=r + .2, win=w)); t = table([("a", 0, z(3.5, .2), 100), ("b", 0, z(3.1, .3), 100)]).split("\n"); assert [q.split(" | ")[0] for q in t[2:]] == ["| b", "| a"], t
    hard = [(w, s, {**r, "best": dict(rank=5, win=.1), "self": dict(rank=9 - r["delay"]["rank"], win=0)}, n) for w, s, r, n in [("a", 0, z(3.5, .2), 100), ("b", 0, z(3.1, .3), 100)]]; t = table(hard).split("\n")
    assert [q.split(" | ")[0] for q in t[2:]] == ["| a", "| b"] and len({q.count("|") for q in t}) == 1, t      # sorted by the hardest score
    print("race ok: %d ways, %d more" % (len(WAYS), len(MORE)))


if __name__ == "__main__": main()
