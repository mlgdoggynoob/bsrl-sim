"""How good is she really? Finished checkpoints against easy and hard opponents, the same battles for each.

    python -m fastsim.judge --ref $SIM_WORK/fast/piper_fast/last.pt $SIM_WORK/fast/race_*/last.pt      # every way of a race, nothing is trained
    python -m fastsim.judge --check                                                                     # self-check, no game
Kinds of opponents (fastsim.train.evaluate; --fields, the first three by default), the bot's delay, nothing misread:
  usual   scripted, from clumsy to good, as practice deals them
  best    scripted, all at their best (fastsim.tough)
  self    nine random brawlers played by the policy --ref. An even match is place 5.5 and 10 % wins; Piper is a weak brawler here, so she starts behind
  copy    nine random brawlers played by a copy of the game's own AI (fastsim.copyai), without delay; needs --copy and "copy" in --fields
  styles  self, each of the nine with a random style of play (--ref: a policy that practiced with --styles; any other plays the same with every style)
  held    self, each with a style from the corner that practice never deals (fastsim.held)
  fixed   scripted ones that all strafe, each to one side only: opponents with a habit
The table is sorted by the place against the last of the fields (self): the wins against the usual ones can rise while she gets no better at good players. cubes = power
cubes she holds 30 s into a battle against the usual ones. --shot-lag 2 lets every shot leave as late as the live bot's; --lat LO,HI
sets the ticks from frame to action (what the live bot measured in place of 1 to 5); --style gives her a style (careful, reckless, ... or five
numbers, fastsim.style) in place of the normal weights. --numbers current gives everyone the newest game's numbers. Below the table, for each policy and field: damage taken, seconds alive and the share of her attacks that hit, early and
late in her fights. Writes $SIM_WORK/fast/judge.md."""
import argparse, json, os
import torch


def table(rows, n):
    """rows: (name, {field: evaluate()}) -> markdown, the best place against the hardest field first"""
    from fastsim.race import COLUMNS, cell
    c = list(rows[0][1]); name = dict(COLUMNS, usual=", usual", styles=", styles", held=", styles never practiced", fixed=", one-sided")
    return "\n".join(["| policy | " + " | ".join("place%s | wins%s" % (name[k], name[k]) for k in c) + " | cubes |", "|---" + "|---|---" * len(c) + "|---|"] + ["| %s | %s | %.2f |" % (w, " | ".join(cell(r[k], n) for k in c), r[c[0]]["cubes30"]) for w, r in sorted(rows, key=lambda q: q[1][c[-1]]["rank"])])


def main():
    import fastsim as F
    ap = argparse.ArgumentParser(); A = ap.add_argument
    A("ckpt", nargs="*"); A("--ref", default="", help="the policy of the field self (default: the first CKPT)"); A("--battles", type=int, default=2048); A("--fields", default="usual,best,self"); A("--copy", default="", help="the network of the field copy (fastsim.copyai)"); A("--shot-lag", type=int, default=0); A("--ease", type=float, default=-1, help="the share of an enemy's walk that her aim does not lead by (default: what the checkpoint practiced with)"); A("--see-shots", type=int, default=0, help="1: she notices the attacks of scripted opponents"); A("--react", type=float, default=0, help="also decide between decisions when the danger grows by more than this (.1)"); A("--numbers", default="build"); A("--lat", type=F.lat_range, default=F.LAT, metavar="LO,HI", help="the bot's delay: ticks from frame to action, drawn per battle between these two (default 1,5)"); A("--seed", type=int, default=9); A("--style", default="normal"); A("--check", action="store_true"); a = ap.parse_args()
    if a.check or not a.ckpt: return check()
    from fastsim import train as T
    from fastsim.net import load, load_all
    F.use_numbers(a.numbers); dev = torch.device("cuda" if torch.cuda.is_available() else "cpu"); me = F.rows()[0].index("Sniper"); (ref, rk), *nets = load_all([a.ref or a.ckpt[0]] + a.ckpt, dev); ref2, rk2 = load(a.copy) if a.copy else (None, None); rows = []
    if ref2: ref2.to(dev)
    assert ref2 or "copy" not in a.fields.split(","), "the field copy needs --copy"
    for p, (net, ck) in zip(a.ckpt, nets):
        F.lib().fs_ticks(ck["ticks"]); F.lib().fs_shots(a.see_shots); q = os.path.abspath(p); name = os.path.basename(os.path.dirname(q)) + ("" if q.endswith("last.pt") else "/" + os.path.basename(q)); r = {}
        for f in a.fields.split(","): torch.manual_seed(0); r[f] = T.evaluate(net, dev, me, a.battles, seed=a.seed, field=f, ref=ref2 if f == "copy" else ref, ref_ticks=(rk2 if f == "copy" else rk)["ticks"], shot_lag=a.shot_lag, lat=a.lat, style=F.style(a.style), ease=ck.get("args", {}).get("ease", 0) if a.ease < 0 else a.ease, react=a.react)
        rows.append((name, r)); print(name, json.dumps(r), flush=True)
        with open(T.work("judge.md"), "w") as f: f.write(table(rows, a.battles) + "\n")
    print(table(rows, a.battles)); print("\n".join("%s, %s: %.1f taken in %.0f s alive, hits %s of %s shots" % (w, f, z["taken"], z["secs"], " ".join("%.1f %%" % (100 * h) for h in z["hit"]), z["shots"]) for w, r in rows for f, z in r.items()))


def check():
    z = lambda r, c: dict(rank=r, win=.1, cubes30=c); t = table([("a", dict(usual=z(3, 1), self=z(7, 1))), ("b", dict(usual=z(4, 2), self=z(6, 2)))], 100).split("\n")
    assert [q.split(" | ")[0] for q in t[2:]] == ["| b", "| a"] and len({q.count("|") for q in t}) == 1 and t[2].endswith("| 2.00 |"), t; print("judge ok")


if __name__ == "__main__": main()
