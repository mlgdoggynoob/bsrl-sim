"""Belle's judgment rules (bsrl dev/docs/judgment/brawlers/Belle.md, section Rules): when and whom to mark (Spotter),
keeping a live mark, hypercharged marks, Nest Egg / Reverse Polarity, snipers, falling back to a mate. The mark is not
observed: mem.state["belle_mark"] keeps the name of the enemy my rules last marked (gone when it is out of view 4 s)."""
import math
from realgame.judgment.core import rule, go, go_to, stay, hold, fire, sup, gadget, hyper, aim_at, Dec, JUKE_HIGH, ATTACK, GADGET

ORDER = ("tank", "assassin", "damage_dealer", "marksman", "controller", "support", "artillery")   # the docs' mark order
SNIPERS = ("Mandy", "Nani")


def _lo(w, kind):
    """my loadout card name (W.loadout; mem.state["loadout"] stands in for it in the self-checks)"""
    return ((w.loadout or w.mem.state.get("loadout") or {}).get(kind) or "").lower()


def _closing(w, k, v=0.5):
    return float(-(w.vel[k] @ w.xy[k]) / max(w.d[k], 1e-6)) > v


def _leaving(w, k, v=0.5):
    return float(w.vel[k] @ w.xy[k]) / max(w.d[k], 1e-6) > v


def _dd(w, a, b):
    return float(math.hypot(*(w.xy[a] - w.xy[b])))


def _marked(w):
    """the visible enemy row carrying my mark, or None"""
    m = w.mem.state.get("belle_mark")
    if not m: return None
    for k in w.foes:
        if w.ename(k) and w.ename(k) == m["name"]: m["seen"] = w.t; return int(k)
    if w.t - m.get("seen", m["t"]) > 4.0: w.mem.state.pop("belle_mark", None)   # 4 s out of view: treat it as gone
    return None


def _mark(w, k, why):
    w.mem.state["belle_mark"] = dict(name=w.ename(k) or "?", t=w.t, seen=w.t)
    return sup(int(k), why, target=int(k))


def _diving(w, P):
    """a diver / assassin within 6 tiles moving at me, or one within 3"""
    for k in sorted(w.foes, key=lambda j: w.d[j]):
        if not (w.diver(k) or w.eclass(k) == "assassin"): continue
        if (w.d[k] <= P.v("belle_mark_diver", "6") and _closing(w, k)) or w.d[k] <= P.v("belle_mark_diver", "3"): return int(k)
    return None


@rule("belle_fall_back_to_mate")
def belle_fall_back_to_mate(w, P):
    # an assassin or 2+ enemies closing, a mate within 4 tiles -> back off behind the mate, keep bolting; mark only a commit
    cl = [int(k) for k in w.foes if _closing(w, k)]
    ass = [k for k in cl if w.eclass(k) == "assassin"]
    if not (ass or len(cl) >= 2): return None
    ms = w.mates_near(P.v("belle_fall_back_to_mate", "4"))
    if not ms: return None
    k = min(ass or cl, key=lambda j: w.d[j]); m = min(ms, key=lambda j: w.d[j])
    v = w.xy[m] - w.xy[k]; v = v / max(math.hypot(*v), 1e-6)
    x, y = w.xy[m] + 1.5 * v                                               # 1.5 tiles behind the mate
    d = go(x, y, "%s rushing: falling back behind my mate" % (w.ename(k) or "enemy"))
    if w.sup and k in ass and w.d[k] <= 3.0:                               # 3 tiles: it committed (belle_mark_diver's 3)
        s = _mark(w, k, "%s committed: marking it from behind my mate" % (w.ename(k) or "enemy")); s.move = d.move
        return s
    if w.d[k] <= w.rng and w.los(k) and w.bars >= 1 - 1e-3: d.fire = (ATTACK, k, None)
    return d


@rule("belle_mark_diver")
def belle_mark_diver(w, P):
    # super ready, a diver within 6 tiles moving at me or within 3 -> mark it, shoot it while backing off
    if not w.sup: return None
    k = _diving(w, P)
    if k is None: return None
    d = _mark(w, k, "%s %.0f tiles diving: marking it" % (w.ename(k) or "diver", w.d[k]))
    pk = w.flee([k], 2, 5)
    if pk: d.move = ("to", float(pk[0]), float(pk[1]))
    return d


@rule("belle_hyper_mark")
def belle_hyper_mark(w, P):
    # hyper + super ready, the target juking or 10.67-12.67 tiles away -> hypercharge, then the homing mark
    k = w.target
    if k is None or not w.sup: return None
    r = P.v("belle_hyper_mark", "10.67"); far = r < w.d[k] <= r + P.v("belle_hyper_mark", "2")
    st = w.mem.state.setdefault("belle_hyper_mark", {})
    if w.hyp and (far or w.juke(k) >= JUKE_HIGH):
        st["t"] = w.t; return hyper("%s %s: homing mark" % (w.ename(k) or "enemy", "juking" if not far else "%.0f tiles" % w.d[k]))
    if not w.hyp and w.t - st.get("t", -99) < 2.0 and w.d[k] <= r + 2.0:   # 2 s: the hypercharge window; +2 tiles reach
        return _mark(w, k, "hypercharged mark on %s" % (w.ename(k) or "enemy"))
    return None


@rule("belle_aim_not_home")
def belle_aim_not_home(w, P):
    # hyper + super ready -> hypercharge, aim the super at the chosen target as a normal shot (the homing only corrects)
    k = w.target
    if k is None or not (w.hyp and w.sup) or w.d[k] > w.srng: return None
    w.mem.state.setdefault("belle_hyper_mark", {})["t"] = w.t                # belle_hyper_mark lands the mark next
    return hyper("hyper Spotter: aiming at %s, homing only fixes a miss" % (w.ename(k) or "the target"))


@rule("belle_mark_team_in_range")
def belle_mark_team_in_range(w, P):
    # super ready, the target leaving -> mark it only if a mate can shoot it straight after, else keep the mark
    k = w.target
    if k is None or not w.sup or not _leaving(w, k) or w.d[k] > w.srng: return None
    if any(_dd(w, m, k) <= (w.erng[m] if w.known[m] else 6.0) for m in w.mates):   # 6 tiles: an unknown mate's reach
        return _mark(w, k, "%s leaving, mate in reach: mark" % (w.ename(k) or "enemy"))
    return fire(k, "%s leaving, no mate can follow up: keeping the mark" % (w.ename(k) or "enemy")) if w.d[k] <= w.rng and w.los(k) else None


@rule("belle_mark_priority_order")
def belle_mark_priority_order(w, P):
    # super ready, no live mark, 2+ enemies within 10.67 tiles -> mark by the class order (a diver on me / mates' kill first)
    if not w.sup or _marked(w) is not None: return None
    ks = [int(k) for k in w.foes if w.d[k] <= P.v("belle_mark_priority_order", "10.67") and w.los(k)]
    if len(ks) < 2: return None
    dv = [k for k in ks if w.diver(k) and w.d[k] <= 4.0 and _closing(w, k)]   # 4 tiles: diving me
    kl = [k for k in ks if any(_dd(w, m, k) <= 4.0 for m in w.mates) and w.ehp[k] < 0.5]   # mates killing it
    if dv or kl: k = min(dv or kl, key=lambda j: w.d[j])
    else: k = min(ks, key=lambda j: (ORDER.index(w.eclass(j)) if w.eclass(j) in ORDER else len(ORDER), w.d[j]))
    return _mark(w, k, "marking %s first (%s)" % (w.ename(k) or "enemy", w.eclass(k) or "unknown"))


@rule("belle_mark_then_shoot")
def belle_mark_then_shoot(w, P):
    # super ready, no live mark, a target within 10.67 tiles above 50 % (or one a mate attacks) -> mark first, then bolts
    k = w.target
    if k is None or not w.sup or _marked(w) is not None or w.d[k] > P.v("belle_mark_then_shoot", "10.67") or not w.los(k): return None
    if w.ehp[k] <= P.frac("belle_mark_then_shoot", "50") and not any(_dd(w, m, k) <= 4.0 for m in w.mates): return None   # 4: a mate on it
    return _mark(w, k, "%s %.0f tiles: mark, then bolts" % (w.ename(k) or "enemy", w.d[k]))


@rule("belle_vs_piper")
def belle_vs_piper(w, P):
    # enemy Piper in view: never in her open lane at 8-10 tiles -> cover / bush, or mark her for the team
    ks = [int(k) for k in w.foes if w.ename(k) == "Piper" and w.los(k) and P.v("belle_vs_piper", "8") - 1.0 <= w.d[k] <= 11.0]   # 1 tile margin; 11 = 10 + 1
    if not ks: return None
    k = ks[0]
    pk = w.cover([k], 5) or w.bush_near(5)
    if pk: return go(pk[0], pk[1], "Piper in my lane: off it, behind cover")
    return _mark(w, k, "Piper in my lane, no cover: marking her") if w.sup and _marked(w) is None else go_to(w.flee([k], 2, 5), "Piper in my lane: leaving it")


@rule("belle_vs_snipers_mandy_nani")
def belle_vs_snipers_mandy_nani(w, P):
    # Mandy / Nani / any sniper in view on an open lane -> no open trade: mark it (no live mark) or break line of sight
    ks = [int(k) for k in w.foes if (w.ename(k) in SNIPERS or w.eclass(k) == "marksman") and w.los(k) and w.d[k] <= w.srng]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j]); pk = w.cover([k], 5)
    if w.sup and _marked(w) is None:
        d = _mark(w, k, "%s in the lane: marked, then behind the wall" % (w.ename(k) or "sniper"))
        if pk: d.move = ("to", float(pk[0]), float(pk[1]))
        return d
    return go_to(pk, "%s in the lane: breaking line of sight" % (w.ename(k) or "sniper"))


@rule("belle_keep_mark")
def belle_keep_mark(w, P):
    # super ready, my mark on a visible enemy above 25 %, no diver threat -> keep the super, bolt the marked one
    if not w.sup: return None
    k = _marked(w)
    if k is None or w.ehp[k] <= P.frac("belle_keep_mark", "25") or _diving(w, P) is not None: return None
    d = aim_at(k, "%s still marked at %.0f %%: saving the super" % (w.ename(k), 100 * w.ehp[k]))
    if w.d[k] <= w.rng and w.los(k): d.fire = (ATTACK, k, None)
    return d


@rule("belle_polarity_wall")
def belle_polarity_wall(w, P):
    # Reverse Polarity ready, an enemy behind a wall in range -> gadget, then the banked bolt
    if "polarity" not in _lo(w, "gadget"): return None
    ks = [int(k) for k in w.foes if w.wall[k] and w.d[k] <= w.rng]
    if not ks: return None
    k = min(ks, key=lambda j: w.ehp[j])
    if w.gad: return gadget(k, "%s behind the wall: Reverse Polarity" % (w.ename(k) or "enemy"))
    if w.mem.t - w.mem.last_fire.get(GADGET, -99) < 3.0 and w.bars >= 1 - 1e-3:   # 3 s: the gadget's bounce window
        return fire(k, "banking the bolt onto %s" % (w.ename(k) or "enemy"), target=k)
    return None


@rule("belle_feedback_duel")
def belle_feedback_duel(w, P):
    # Positive Feedback, one ranged enemy (no diver) trading, my last shot < 3 s ago -> keep trading at max range
    if "positive feedback" not in _lo(w, "star") or len(w.foes) != 1: return None
    k = int(w.foes[0])
    if w.diver(k) or w.d[k] > w.rng + 1 or not w.los(k): return None
    if w.mem.t - w.mem.last_fire.get(ATTACK, -99) >= P.v("belle_feedback_duel", "3"): return None
    pk = None if 0.85 * w.rng <= w.d[k] <= w.rng else w.band(k, 0.85 * w.rng, w.rng, los=True)   # 0.85-1 x range: max range
    return Dec("1v1 with %s, shield up: keep trading" % (w.ename(k) or "enemy"),
               move=("to", float(pk[0]), float(pk[1])) if pk else ("stay",), fire=(ATTACK, k, None))


@rule("belle_bounce_cluster")
def belle_bounce_cluster(w, P):
    # 2+ enemies close together, line of sight to the nearest -> bolt the nearest so the bounce reaches the rest
    for k in sorted(w.foes, key=lambda j: w.d[j]):
        if w.d[k] > w.rng or not w.los(k): continue
        if 1 + sum(1 for j in w.foes if j != k and _dd(w, k, j) <= 3.0) >= P.v("belle_bounce_cluster", "2"):   # 3 tiles: the bounce
            return fire(int(k), "grouped enemies: bolt bounces between them", target=int(k))
    return None


@rule("belle_nest_egg_on_path")
def belle_nest_egg_on_path(w, P):
    # Nest Egg ready, an enemy coming at me along one path -> trap on that path between us
    if not (w.gad and "nest egg" in _lo(w, "gadget")): return None
    ks = [int(k) for k in w.foes if _closing(w, k, 1.0) and w.d[k] <= w.rng]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j]); x, y = 0.5 * w.xy[k]                 # halfway: where it walks into the egg
    return gadget((float(x), float(y)), "%s coming: Nest Egg on its path" % (w.ename(k) or "enemy"))


@rule("belle_nest_paths")
def belle_nest_paths(w, P):
    # Nest Egg ready, no enemy within 6 tiles, the path from a remembered enemy toward me -> egg 4 tiles out on it
    if not (w.gad and "nest egg" in _lo(w, "gadget")) or w.within(P.v("belle_nest_paths", "6")): return None
    rem = w.mem.remembered(8.0)
    if not rem: return None
    s = min(rem, key=lambda r: math.hypot(r["x"], r["y"])); n = max(math.hypot(s["x"], s["y"]), 1e-6)
    f = min(P.v("belle_nest_paths", "4"), n) / n
    return gadget((s["x"] * f, s["y"] * f), "laying Nest Egg on the path from %s" % (s["name"] or "the enemy"))


SKIPPED = {
    "belle_grounded_window": "needs enemy ammo (full ammo: NEW:enemy_ammo)",
    "belle_scatter_group": "3v3 only",
    "belle_nest_lane_entrance": "needs the team lane's entrance (NEW:choke), not in the observation",
    "belle_nest_after_wipe": "needs kills / the survivors' retreat path; teams left alone does not show a wipe",
    "belle_hold_mid_lane": "3v3 only",
    "belle_polarity_ko_bounty": "3v3 only",
}

_NE = {"state": {"loadout": {"gadget": "Nest Egg"}}}
CHECKS = [
    dict(rule="belle_fall_back_to_mate", me="Belle", scene=dict(team=2, mates=[((-3, 0), 1.0, "Bull")], foes=[((6, 0), 1.0, "Edgar")], vel={0: (-3, 0)}), expect="move"),
    dict(rule="belle_fall_back_to_mate", me="Belle", scene=dict(team=2, foes=[((6, 0), 1.0, "Edgar")], vel={0: (-3, 0)}), expect="none"),
    dict(rule="belle_mark_diver", me="Belle", scene=dict(sup=True, foes=[((4, 0), 1.0, "Edgar")], vel={0: (-3, 0)}), expect="fire"),
    dict(rule="belle_mark_diver", me="Belle", scene=dict(sup=True, foes=[((5, 0), 1.0, "Edgar")], vel={0: (3, 0)}), expect="none"),
    dict(rule="belle_hyper_mark", me="Belle", scene=dict(sup=True, hyper=True, foes=[((11.5, 0), 1.0, "Colt")]), expect="fire"),
    dict(rule="belle_aim_not_home", me="Belle", scene=dict(sup=True, hyper=True, foes=[((8, 0), 1.0, "Colt")]), expect="fire"),
    dict(rule="belle_mark_team_in_range", me="Belle", scene=dict(sup=True, team=2, mates=[((6, 2), 1.0, "Colt")], foes=[((8, 0), 1.0, "Shelly")], vel={0: (3, 0)}), expect="fire"),
    dict(rule="belle_mark_priority_order", me="Belle", scene=dict(sup=True, foes=[((8, 0), 1.0, "Colt"), ((7, 3), 1.0, "Bull")]), expect="target"),
    dict(rule="belle_mark_priority_order", me="Belle", scene=dict(sup=True, foes=[((8, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="belle_mark_then_shoot", me="Belle", scene=dict(sup=True, foes=[((9, 0), 1.0, "Bull")]), expect="fire"),
    dict(rule="belle_mark_then_shoot", me="Belle", scene=dict(sup=True, foes=[((9, 0), 1.0, "Bull")]),
         mem={"state": {"belle_mark": {"name": "Bull", "t": 0.0}}}, expect="none"),
    dict(rule="belle_vs_piper", me="Belle", scene=dict(foes=[((9, 0), 1.0, "Piper")], grid=dict(wall=[(1, -1, 1, 1)])), expect="move"),
    dict(rule="belle_vs_snipers_mandy_nani", me="Belle", scene=dict(sup=True, foes=[((9, 0), 1.0, "Nani")]), expect="fire"),
    dict(rule="belle_keep_mark", me="Belle", scene=dict(sup=True, foes=[((8, 0), 0.6, "Colt")]),
         mem={"state": {"belle_mark": {"name": "Colt", "t": 0.0}}}, expect="target"),
    dict(rule="belle_keep_mark", me="Belle", scene=dict(sup=True, foes=[((8, 0), 0.2, "Colt")]),
         mem={"state": {"belle_mark": {"name": "Colt", "t": 0.0}}}, expect="none"),
    dict(rule="belle_polarity_wall", me="Belle", scene=dict(gadget=True, foes=[((7, 0), 1.0, "Barley", True)]),
         mem={"state": {"loadout": {"gadget": "Reverse Polarity"}}}, expect="fire"),
    dict(rule="belle_feedback_duel", me="Belle", scene=dict(foes=[((9, 0), 1.0, "Colt")]),
         mem={"state": {"loadout": {"star": "Positive Feedback"}}, "last_fire": {1: 0.0}}, expect="fire"),
    dict(rule="belle_bounce_cluster", me="Belle", scene=dict(team=2, foes=[((8, 0), 1.0, "Colt"), ((9, 2), 1.0, "Shelly")]), expect="fire"),
    dict(rule="belle_nest_egg_on_path", me="Belle", scene=dict(gadget=True, foes=[((6, 0), 1.0, "Bull")], vel={0: (-3, 0)}), mem=_NE, expect="fire"),
    dict(rule="belle_nest_paths", me="Belle", scene=dict(gadget=True),
         mem={"state": {"loadout": {"gadget": "Nest Egg"}}, "seen": [dict(x=9.0, y=0.0, t=0.0, name="Colt", bush=False)]}, expect="fire"),
]
