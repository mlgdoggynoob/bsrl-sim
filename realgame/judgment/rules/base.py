"""Base behaviours: what the player does where no judgment rule sets a channel. Close to the bsrl fallback player today
(tactics.py / combat.py): target = the lowest hp enemy in range, else the nearest; attack it in range; super when it is
in super range (decision Q1 keeps today's behaviour for brawlers without a super gate); gadget at 0.7 x range (1 x with
two enemies); hypercharge with a super; ranged brawlers keep 0.75-0.95 x range from the target, close ones walk in;
gas escape and rotation, box / cube farming and exploring from the sim planner (planner.RulePlanner's gas, rotate, farm,
explore). Fixed numbers: these are not judgment rules and are not tuned."""
import math
from realgame.judgment.core import rule, go, go_to, stay, fire, sup, gadget, hyper, aim_at, Dec, ATTACK
from realgame import planner as PL

_PL = PL.RulePlanner()


def _pick(pk, why=None):
    return None if pk is None else go(pk["dx"], pk["dy"], why or pk["reason"])


@rule("base_gas", pri=0, layer="base")
def base_gas(w, P):
    return _pick(_PL._gas(w))


@rule("base_rotate", pri=4, layer="base")
def base_rotate(w, P):
    return _pick(_PL._rotate(w)) if w.team == 1 or w.left != 2 else None


def default_target(w):
    """the bot's target pick: the lowest hp enemy in range, else the nearest (None: no enemy seen)"""
    if not len(w.foes): return None
    inr = [int(k) for k in w.foes if w.d[k] <= w.rng]
    return min(inr, key=lambda j: w.ehp[j]) if inr else w.nearest()


@rule("base_hyper", pri=9, layer="base")
def base_hyper(w, P):
    k = w.target
    if w.hyp and w.sup and k is not None and w.d[k] <= max(w.srng, w.rng): return hyper("hypercharge with the super")


@rule("base_super", pri=9, layer="base")
def base_super(w, P):
    k = w.target
    if w.sup and k is not None and w.d[k] <= max(w.srng, 0.75 * w.rng) and (w.los(k) or w.thrower):
        return sup(k, "super on the target %.0f tiles" % w.d[k])


@rule("base_gadget", pri=9, layer="base")
def base_gadget(w, P):
    k = w.nearest()
    if w.gad and k is not None and w.d[k] <= w.rng * (1.0 if len(w.foes) >= 2 else 0.7):
        return gadget(k, "gadget, enemy %.0f tiles" % w.d[k])


@rule("base_attack", pri=9, layer="base")
def base_attack(w, P):
    k = w.target
    if k is not None and w.bars >= 1 and w.d[k] <= w.rng and (w.los(k) or w.thrower):
        return fire(k, "attack the target %.0f tiles" % w.d[k])


@rule("base_move", pri=9, layer="base")
def base_move(w, P):
    k = w.target
    if k is not None:
        if w.close: return go_to(w.toward(k, 0.8), "closing on the target")
        if w.d[k] < 0.75 * w.rng or w.d[k] > 0.95 * w.rng:
            return go_to(w.band(k, 0.75 * w.rng, 0.95 * w.rng, los=not w.thrower), "keeping 0.75-0.95 x range")
        return stay("in my band")
    for f in (_PL._farm, _PL._explore):
        pk = f(w)
        if pk is not None and pk["kind"] != "none": return _pick(pk)
    return stay("nothing to do")
