"""Do the trainer's CUDA graphs (fastsim.train --graph 1) compute what the plain code does?

    python -m fastsim.graph_check       # a card and the game tables; about 40 s
Every replay of two short runs (plain, and with the options that change practice) is preceded by the plain function on the same state, and the two results compared: the policy step by its
values and by the log-probs of the actions it drew, the advantages, and the weights after a gradient step. Then the rollout as the
update reads it: every stored action must get the log-prob it was drawn with, or an update starts from a wrong ratio and KL."""
import shutil, torch
from fastsim import train as T


def main():
    if not torch.cuda.is_available(): print("graph_check skipped: no card"); return
    plain, worst, kept = T.graphed, {}, {}
    def note(k, x, y): worst[k] = max(worst.get(k, 0.), float((x - y).abs().max()))
    def graphed(f):
        replay, out = plain(f); v = dict(zip(f.__code__.co_freevars, (c.cell_contents for c in f.__closure__ or ())))
        def policy():
            net, go, gi = v["net"], v["go"], v["gi"]; kept["net"] = net; S = len(go) - 1; ix = gi[gi < S]; replay(); x, lp, val = out
            with torch.no_grad(), torch.autocast("cuda", torch.bfloat16): lg, w, _ = net(go[ix])
            note("value", w.float(), val[ix]); note("log-prob", T.logp_ent(lg, x[ix].long())[0], lp[ix])
        def gae():
            X = v["X"]; f(); a = X["ADV"].clone(); replay(); note("advantage", a, X["ADV"]); ok = X["OK"].flatten(); O, A, LP = (X[k].flatten(0, 2)[ok] for k in ("O", "A", "LP"))
            with torch.no_grad(), torch.autocast("cuda", torch.bfloat16):
                for o, x, lp in zip(O.split(16384), A.split(16384), LP.split(16384)): note("stored log-prob", T.logp_ent(kept["net"](o)[0], x)[0], lp)
        def step():
            L = dict(zip(v["learn"].__code__.co_freevars, (c.cell_contents for c in v["learn"].__closure__))); G = dict(zip(L["grad"].__code__.co_freevars, (c.cell_contents for c in L["grad"].__closure__)))
            ts = list(G["net"].parameters()); ts += [t for p in ts for t in G["opt"].state[p].values()]; was = [t.detach().clone() for t in ts]; f(); a = [t.detach().clone() for t in ts]
            with torch.no_grad(): [t.copy_(w) for t, w in zip(ts, was)]
            replay(); n = len(list(G["net"].parameters())); d = lambda x, y: float(torch.cat([(p - q).detach().flatten().float() for p, q in zip(x[:n], y[:n])]).norm())
            worst["gradient step"] = max(worst.get("gradient step", 0.), d(a, ts) / d(a, was))      # difference as a share of the step
        return {"policy": policy, "gae": gae}.get(f.__name__, step), out
    T.graphed = graphed
    try: [T.train(T.args(("--run _graph --minutes 1000 --snap-min 1e9 --save-min 1e9 --envs 256 --mb 2048 --updates 6 --graph 1 " + more).split()), quiet=True) for more in ("", "--teach .02 --p-late .3 --hard .5 --mirror .5 --weak-maps .5")]
    finally: T.graphed = plain; shutil.rmtree(T.work("_graph"), ignore_errors=True)
    print({k: round(x, 5) for k, x in worst.items()}); assert len(worst) == 5 and worst["advantage"] < 1e-3 and worst["value"] < .05 and worst["log-prob"] < .1 and worst["stored log-prob"] < .1 and worst["gradient step"] < .05, worst
    print("graph_check ok")


if __name__ == "__main__": main()
