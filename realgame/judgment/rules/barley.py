"""Barley's judgment rules (bsrl dev/docs/judgment/brawlers/Barley.md, section Rules): puddle leads, feet shots on slow
targets, retreat puddles, Last Call spread, hypercharged bush burns, the two gadgets."""
import math
import numpy as np
from realgame.judgment.core import rule, go, go_to, fire, sup, gadget, hyper, Dec, ATTACK

FUSE, PUDDLE_R = 0.8, 1.0      # s bottle flight, tiles puddle radius (about): the lead, not rule numbers


def _lo(w, kind):
    """my loadout card name (W.loadout; mem.state["loadout"] stands in for it in the self-checks)"""
    return ((w.loadout or w.mem.state.get("loadout") or {}).get(kind) or "").lower()


def _closing(w, k, v=0.5):
    return float(-(w.vel[k] @ w.xy[k]) / max(w.d[k], 1e-6)) > v


def _leaving(w, k, v=0.5):
    return float(w.vel[k] @ w.xy[k]) / max(w.d[k], 1e-6) > v


def _dd(w, a, b):
    return float(math.hypot(*(w.xy[a] - w.xy[b])))


def _pt(p):
    return float(p[0]), float(p[1])


@rule("barley_syrup_super_diver")
def barley_syrup_super_diver(w, P):
    # a diver within 3 tiles moving at me, Syrup ready -> syrup at my feet, then Last Call at its feet, then back away
    if "syrup" not in _lo(w, "gadget"): return None
    ks = [int(k) for k in w.foes if (w.diver(k) or w.eclass(k) == "assassin") and w.d[k] <= P.v("barley_syrup_super_diver", "3")]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j]); pk = w.cover([k], 5) or w.flee([k], 2, 6)
    if w.gad and _closing(w, k): return gadget((0.0, 0.0), "%s on me: syrup puddle" % (w.ename(k) or "diver"))
    d = sup(_pt(w.xy[k]), "Last Call at %s's feet" % (w.ename(k) or "the diver")) if w.sup else Dec("backing away from the diver")
    if pk: d.move = ("to",) + _pt(pk)
    return d


@rule("barley_super_spread")
def barley_super_spread(w, P):
    # super ready and a finisher case (a finishable target or 2+ in reach) -> close: tight carpet; far / escaping: max range
    if not w.sup: return None
    ks = [int(k) for k in w.foes if w.d[k] <= w.srng]
    if not ks: return None
    k = w.target if w.target in ks else min(ks, key=lambda j: w.ehp[j])
    if not (w.finish(k) or len(ks) >= 2): return None
    if w.d[k] <= P.v("barley_super_spread", "5") and not _leaving(w, k):
        return sup(k, "Last Call close on %s: tight carpet" % (w.ename(k) or "enemy"))
    x, y = w.xy[k]
    return sup((float(x), float(y)), "Last Call at max range: covering the exits", dist=1.0)


@rule("barley_hyper_bush")
def barley_hyper_bush(w, P):
    # hyper + super ready, 1+ enemies remembered in a bush within 9 tiles, or 2+ grouped -> hypercharge, then super over it
    st = w.mem.state.setdefault("barley_hyper_bush", {})
    rem = [s for s in w.mem.remembered(bush=True) if math.hypot(s["x"], s["y"]) <= P.v("barley_hyper_bush", "9")]
    grp = [int(k) for k in w.foes if w.d[k] <= w.srng and sum(1 for j in w.foes if _dd(w, k, j) <= 2.0) >= P.v("barley_hyper_bush", "2")]   # 2 tiles: grouped
    if len(rem) >= P.v("barley_hyper_bush", "1"): pt = (rem[0]["x"], rem[0]["y"])
    elif grp: pt = _pt(np.mean(w.xy[grp], 0))
    else: return None
    if w.hyp and w.sup:
        st["t"] = w.t; return hyper("enemies hidden in the bush: hyper brews to burn it")
    if w.sup and w.t - st.get("t", -99) < 2.0 and math.hypot(*pt) <= w.srng + 1:   # 2 s: the hypercharge window just opened
        return sup(_pt(pt), "hyper Last Call over the bush")
    return None


@rule("barley_retreat_puddle")
def barley_retreat_puddle(w, P):
    # an enemy (not a sniper) chasing within its reach + 3 -> back away, bottles between us on its path
    ks = [int(k) for k in w.foes if w.eclass(k) != "marksman" and _closing(w, k) and w.d[k] <= w.reach[k] + P.v("barley_retreat_puddle", "3")]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j]); pk = w.flee([k], 2, 5)
    x, y = w.xy[k] + w.vel[k] * FUSE
    f = (ATTACK, (float(0.6 * x), float(0.6 * y)), None) if w.bars >= 1 - 1e-3 and w.d[k] <= w.rng + 1 else None   # 0.6: between us, nearer it
    return Dec("%s chasing: puddles behind me" % (w.ename(k) or "enemy"), move=("to",) + _pt(pk) if pk else None, fire=f)


@rule("barley_feet_on_slow")
def barley_feet_on_slow(w, P):
    # target nearly still, or a slow tank (Frank), in range -> bottle at its feet
    k = w.target
    if k is None or w.d[k] > w.rng: return None
    if w.speed(k) > P.v("barley_feet_on_slow", "0") + 0.3 and w.ename(k) != "Frank": return None   # 0.3 tiles/s: still
    return fire(_pt(w.xy[k]), "%s slow: bottle at its feet" % (w.ename(k) or "enemy"))


@rule("barley_spread_puddles_escape")
def barley_spread_puddles_escape(w, P):
    # 1+ enemies retreating, >= 1 bar -> alternate puddles across both sides of its way out
    k = w.target
    if k is None or len(w.foes) < P.v("barley_spread_puddles_escape", "1") or w.bars < P.v("barley_spread_puddles_escape", "1", 1) - 1e-3: return None
    if w.d[k] > w.rng or not _leaving(w, k): return None
    st = w.mem.state.setdefault("barley_spread_puddles_escape", {"n": 0}); st["n"] += 1
    vx, vy = w.vel[k]; s = max(math.hypot(vx, vy), 1e-6); side = 1.5 if st["n"] % 2 else -1.5   # 1.5 tiles: each exit
    x, y = w.xy[k] + w.vel[k] * FUSE
    return fire((float(x - vy / s * side), float(y + vx / s * side)), "%s escaping: puddle on the %s exit" % (w.ename(k) or "enemy", "left" if side > 0 else "right"))


@rule("barley_path_puddle")
def barley_path_puddle(w, P):
    # target moving within range -> one fuse + puddle radius ahead on its path
    k = w.target
    if k is None or w.d[k] > w.rng or w.speed(k) < 0.5: return None
    vx, vy = w.vel[k]; s = math.hypot(vx, vy); x, y = w.xy[k]
    return fire((float(x + vx * FUSE + vx / s * PUDDLE_R), float(y + vy * FUSE + vy / s * PUDDLE_R)), "%s running: puddle ahead of it" % (w.ename(k) or "enemy"))


@rule("barley_herbal_tonic_for_mates")
def barley_herbal_tonic_for_mates(w, P):
    # Herbal Tonic ready, a low mate in my reach that no enemy reaches -> tonic on it
    if not (w.gad and "tonic" in _lo(w, "gadget")): return None
    for m in sorted(w.mates, key=lambda j: w.ehp[j]):
        if w.ehp[m] >= 0.5 or w.d[m] > w.rng: continue                    # 0.5: "mate.hp low"
        if any(_dd(w, m, f) <= w.reach[f] for f in w.foes): continue
        return gadget(_pt(w.xy[m]), "mate at %.0f %%: Herbal Tonic on it" % (100 * w.ehp[m]))
    return None


@rule("barley_wall_forward_with_push")
def barley_wall_forward_with_push(w, P):
    # 1+ mates pushing ahead of me -> move to a wall farther forward that keeps the enemy in attack range
    k = w.target
    if k is None or len(w.mates) < P.v("barley_wall_forward_with_push", "1"): return None
    if not any(_dd(w, m, k) < w.d[k] - 2.0 for m in w.mates): return None   # 2 tiles: the mates are ahead of me
    x, y = w.xy[k]; dk = np.hypot(w.ox - x, w.oy - y)
    ok = w._ok() & (dk >= 0.6 * w.rng) & (dk <= w.rng) & (dk < w.d[k] - 1.0) & (w.steps <= 6)
    for r, c in sorted(zip(*np.nonzero(ok)), key=lambda rc: w.steps[rc]):
        if w.blocked(w.ox[r, c], w.oy[r, c], x, y):
            return go(w.ox[r, c], w.oy[r, c], "push on: moving up behind the next wall")
    return None


SKIPPED = {
    "barley_sandy_storm": "area rows carry no owner: a Sandy storm cannot be told from other areas",
    "barley_objective_carpet": "3v3 only",
}

_M = [((5, 0), 1.0, "Bull")]
CHECKS = [
    dict(rule="barley_syrup_super_diver", me="Barley", scene=dict(gadget=True, sup=True, foes=[((2, 0), 1.0, "Edgar")], vel={0: (-3, 0)}),
         mem={"state": {"loadout": {"gadget": "Sticky Syrup Mixer"}}}, expect="fire"),
    dict(rule="barley_syrup_super_diver", me="Barley", scene=dict(gadget=True, foes=[((2, 0), 1.0, "Edgar")], vel={0: (-3, 0)}), expect="none"),
    dict(rule="barley_super_spread", me="Barley", scene=dict(sup=True, foes=[((8, 0), 0.6, "Colt"), ((8, 2), 0.6, "Shelly")]), expect="fire"),
    dict(rule="barley_super_spread", me="Barley", scene=dict(sup=True, foes=[((6, 0), 0.9, "Colt")]), expect="none"),
    dict(rule="barley_hyper_bush", me="Barley", scene=dict(sup=True, hyper=True),
         mem={"seen": [dict(x=6.0, y=0.0, t=0.0, name="Colt", bush=True)]}, expect="fire"),
    dict(rule="barley_retreat_puddle", me="Barley", scene=dict(foes=[((5, 0), 1.0, "Bull")], vel={0: (-3, 0)}), expect="move"),
    dict(rule="barley_retreat_puddle", me="Barley", scene=dict(foes=[((5, 0), 1.0, "Piper")], vel={0: (-3, 0)}), expect="none"),
    dict(rule="barley_feet_on_slow", me="Barley", scene=dict(foes=[((6, 0), 1.0, "Frank")]), expect="fire"),
    dict(rule="barley_spread_puddles_escape", me="Barley", scene=dict(foes=[((6, 0), 0.7, "Colt")], vel={0: (3, 0)}), expect="fire"),
    dict(rule="barley_path_puddle", me="Barley", scene=dict(foes=[((6, 0), 1.0, "Colt")], vel={0: (0, -3)}), expect="fire"),
    dict(rule="barley_path_puddle", me="Barley", scene=dict(foes=[((6, 0), 1.0, "Colt")], vel={0: (0, 0)}), expect="none"),
    dict(rule="barley_herbal_tonic_for_mates", me="Barley", scene=dict(gadget=True, team=2, mates=[((-3, 0), 0.3, "Colt")], foes=[((9, 0), 1.0, "Shelly")]),
         mem={"state": {"loadout": {"gadget": "Herbal Tonic"}}}, expect="fire"),
    dict(rule="barley_wall_forward_with_push", me="Barley", scene=dict(team=2, mates=_M, foes=[((9, 0), 1.0, "Colt")], grid=dict(wall=[(5, -3, 5, -1)])), expect="move"),
]
