"""Byron's judgment rules (bsrl dev/docs/judgment/brawlers/Byron.md, section Rules): dart band, mate heals, vial
finishes / heals, the two gadgets and Injection / Malaise star powers."""
import math
from realgame.judgment.core import rule, go, go_to, stay, hold, fire, sup, gadget, aim_at, Dec, GADGET

HEALERS = ("Poco", "Pam", "Byron", "Berry", "Sam", "Kit")
VIAL_R = 2.67                  # vial burst radius, tiles (Byron.md identity; not in numbers.csv for these rules)


def _lo(w, kind):
    """my loadout card name (W.loadout; mem.state["loadout"] stands in for it in the self-checks)"""
    return ((w.loadout or w.mem.state.get("loadout") or {}).get(kind) or "").lower()


def _seg_d(p, a, b):
    """distance of point p from segment a-b"""
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    t = 0.0 if L < 1e-9 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)


def _dd(w, a, b):
    return float(math.hypot(*(w.xy[a] - w.xy[b])))


def _clear(w, m, skip=()):
    """my dart line to row m: no wall, no enemy / other mate within 0.8 tile of it (0.8: a body's half width + margin)"""
    if w.wall[m]: return False
    return not any(_seg_d(w.xy[j], (0, 0), w.xy[m]) < 0.8 for j in list(w.foes) + list(w.mates) if j != m and j not in skip and w.d[j] < w.d[m])


@rule("byron_dart_band")
def byron_dart_band(w, P):
    # an enemy within 11 tiles -> hold 8-10 tiles from it (outside its attack range), keep darting the same one
    k = w.target
    if k is None or w.d[k] > P.v("byron_dart_band", "11"): return None
    st = w.mem.state.setdefault("byron_dart_band", {})
    j = next((int(f) for f in w.foes if w.ename(f) and w.ename(f) == st.get("name") and w.d[f] <= w.rng), None)
    if j is not None and w.mem.since("byron_dart_band") < 3.0: k = j      # 3 s: the poison stack still ticks
    lo = P.v("byron_dart_band", "8"); hi = max(w.rng, lo)                  # 10 = my dart range
    if w.known[k]: lo = min(max(lo, w.erng[k] + 0.5), hi - 0.5)
    pk = None if lo <= w.d[k] <= hi else w.band(k, lo, hi, los=True)
    st["name"] = w.ename(k); w.mem.mark("byron_dart_band")
    why = "%s %.0f tiles: darting from the edge" % (w.ename(k) or "enemy", w.d[k])
    f = (1, k, None) if w.d[k] <= w.rng and w.los(k) else None
    return Dec(why, move=("to",) + tuple(map(float, pk)) if pk else ("stay",), fire=f, target=int(k))


@rule("byron_heal_closest")
def byron_heal_closest(w, P):
    # a mate below 0.85 on a clear line within 10 tiles, no enemy within 1.2 x my range of it -> dart the closest one
    lim = P.v("byron_heal_closest", "1.2") * w.rng
    ms = [int(m) for m in w.mates if w.ehp[m] < P.v("byron_heal_closest", "0.85") and w.d[m] <= P.v("byron_heal_closest", "10")
          and _clear(w, m) and not any(_dd(w, m, f) <= lim for f in w.foes)]
    if not ms: return None
    m = min(ms, key=lambda j: w.d[j])
    return fire(m, "no enemy near: darting the mate %.0f tiles away" % w.d[m])


@rule("byron_heal_diver_in")
def byron_heal_diver_in(w, P):
    # a mate fighting an enemy within 3 tiles of it -> stay 7-10 tiles behind it; dart the mate below 0.7, else its enemy
    for m in w.mates:
        fs = [int(f) for f in w.foes if _dd(w, m, f) <= P.v("byron_heal_diver_in", "3")]
        if not fs: continue
        f = min(fs, key=lambda j: _dd(w, m, j)); m = int(m)
        lo, hi = P.v("byron_heal_diver_in", "7"), max(w.rng, P.v("byron_heal_diver_in", "7"))
        pk = None if lo <= w.d[m] <= hi else w.band(m, lo, hi)
        mv = ("to",) + tuple(map(float, pk)) if pk else ("stay",)
        if w.ehp[m] < P.v("byron_heal_diver_in", "0.7") and w.d[m] <= w.rng and not w.wall[m]:
            return Dec("mate at %.0f %% fighting: healing it from range" % (100 * w.ehp[m]), move=mv, fire=(1, m, None))
        f_ = (1, f, None) if w.d[f] <= w.rng and w.los(f) else None
        return Dec("mate fighting %s: darting its enemy" % (w.ename(f) or "an enemy"), move=mv, fire=f_)
    return None


@rule("byron_vial_finish")
def byron_vial_finish(w, P):
    # super ready, an enemy within 7.33 tiles (walls ignored) below 0.3 hp, or 2+ enemies within 2.67 tiles of one point
    if not w.sup: return None
    r = P.v("byron_vial_finish", "7.33")
    ks = [int(k) for k in w.foes if w.d[k] <= r]
    for k in sorted(ks, key=lambda j: w.ehp[j]):
        if w.ehp[k] < 0.3: return sup(k, "%s at %.0f %%: vial finish" % (w.ename(k) or "enemy", 100 * w.ehp[k]))   # 0.3: the rule's hp cut
        if sum(1 for j in ks if _dd(w, k, j) <= VIAL_R) >= 2:
            return sup(k, "two enemies in one vial: lobbing it")
    return None


@rule("byron_vial_far_mate")
def byron_vial_far_mate(w, P):
    # super ready, a mate below 0.45 within 7.33 tiles a dart cannot reach -> vial on it (cover an enemy within 2.67 of it)
    if not w.sup: return None
    for m in sorted(w.mates, key=lambda j: w.ehp[j]):
        if w.ehp[m] >= P.v("byron_vial_far_mate", "0.45") or w.d[m] > P.v("byron_vial_far_mate", "7.33") or _clear(w, m): continue
        x, y = w.xy[m]
        fs = [f for f in w.foes if _dd(w, m, f) <= P.v("byron_vial_far_mate", "2.67")]
        if fs:
            fx, fy = w.xy[min(fs, key=lambda j: _dd(w, m, j))]; x, y = 0.5 * (x + fx), 0.5 * (y + fy)
        return sup((float(x), float(y)), "mate behind cover at %.0f %%: vial over it" % (100 * w.ehp[m]))
    return None


@rule("byron_self_heal_gadget")
def byron_self_heal_gadget(w, P):
    # Shot In The Arm ready, hp < 0.6 and hit in the last ~1 s, or hp < 0.4 -> gadget and back off to cover
    if not (w.gad and "shot in the arm" in _lo(w, "gadget")): return None
    hit = w.mem.t - w.mem.hit_t <= P.v("byron_self_heal_gadget", "1")
    if not ((w.hp < P.v("byron_self_heal_gadget", "0.6") and hit) or w.hp < P.v("byron_self_heal_gadget", "0.4")): return None
    pk = w.cover(None, 4) if len(w.foes) else None
    d = gadget(None, "hp %.0f %% under fire: Shot In The Arm" % (100 * w.hp))
    if pk: d.move = ("to", float(pk[0]), float(pk[1]))
    return d


@rule("byron_booster_close_defence")
def byron_booster_close_defence(w, P):
    # Booster Shots ready, an enemy within 3 tiles -> gadget, all darts at it, then vial at my own feet
    if "booster" not in _lo(w, "gadget"): return None
    k = w.nearest()
    if k is None or w.d[k] > P.v("byron_booster_close_defence", "3"): return None
    if w.gad: return gadget(k, "%s on me: Booster Shots" % (w.ename(k) or "enemy"))
    if w.mem.t - w.mem.last_fire.get(GADGET, -99) > 4.0: return None       # 4 s: the boosted volley is over
    if w.bars >= 1 - 1e-3: return fire(k, "boosted darts at %s" % (w.ename(k) or "enemy"))
    if w.sup: return sup((0.0, 0.0), "vial at my feet: heals me, hurts it")
    return None


@rule("byron_injection_line")
def byron_injection_line(w, P):
    # Injection, pierce due (3.5 s since the last), a mate below 0.85 and an enemy on one line within 10 tiles -> fire along it
    if "injection" not in _lo(w, "star") or w.bars < 1 - 1e-3: return None
    if w.mem.since("byron_injection_line") < P.v("byron_injection_line", "3.5"): return None
    R = P.v("byron_injection_line", "10")
    for m in w.mates:
        if w.ehp[m] >= P.v("byron_injection_line", "0.85") or w.d[m] > R or w.wall[m]: continue
        for f in w.foes:
            if w.d[f] > R or w.wall[f]: continue
            near, far = (m, f) if w.d[m] < w.d[f] else (f, m)
            if _seg_d(w.xy[near], (0, 0), w.xy[far]) < 0.8:
                w.mem.mark("byron_injection_line")
                return fire(int(far), "pierce dart: mate and %s in one line" % (w.ename(f) or "enemy"))
    return None


@rule("byron_malaise_healer")
def byron_malaise_healer(w, P):
    # Malaise, super ready, a known healer / self-healer within 7.33 tiles -> vial on it
    if not w.sup or "malaise" not in _lo(w, "star"): return None
    ks = [int(k) for k in w.foes if w.ename(k) in HEALERS and w.d[k] <= P.v("byron_malaise_healer", "7.33")]
    return sup(ks[0], "enemy %s near: Malaise vial" % w.ename(ks[0])) if ks else None


@rule("byron_crowd_line_heal")
def byron_crowd_line_heal(w, P):
    # a healthy mate (> 0.7) in front of an injured one on my dart line -> move to a clear line, else hold the dart
    for m in w.mates:
        if w.ehp[m] >= 0.85 or w.d[m] > w.rng or w.wall[m]: continue      # 0.85: byron_heal_closest's injured cut
        fr = [int(j) for j in w.mates if j != m and w.ehp[j] > P.v("byron_crowd_line_heal", "0.7") and w.d[j] < w.d[m]
              and _seg_d(w.xy[j], (0, 0), w.xy[m]) < 0.8]
        if not fr: continue
        mx, my = w.xy[m]; ux, uy = -my / max(w.d[m], 1e-6), mx / max(w.d[m], 1e-6)
        for s in (2.0, -2.0, 3.0, -3.0):                                   # sidesteps, tiles
            p = (ux * s, uy * s)
            if not w.blocked(p[0], p[1], mx, my) and all(_seg_d(w.xy[j], p, (mx, my)) >= 0.8 for j in fr):
                return go(p[0], p[1], "mate in front of the injured one: stepping to a clear line")
        return hold("no clear line to the injured mate: holding the dart")
    return None


@rule("byron_heal_or_shoot")
def byron_heal_or_shoot(w, P):
    # a mate losing hp across two checks to an enemy in my reach -> shoot that enemy
    st = w.mem.state.setdefault("byron_heal_or_shoot", {})
    if not len(w.mates): st["hist"] = []; return None
    m = int(min(w.mates, key=lambda j: w.ehp[j])); h = st.setdefault("hist", [])
    h.append(float(w.ehp[m])); del h[:-3]
    if len(h) < 3 or not (h[2] < h[1] - 1e-3 and h[1] < h[0] - 1e-3): return None
    fs = [int(f) for f in w.foes if w.d[f] <= w.rng and w.los(f) and _dd(w, m, f) <= max(w.erng[f], 3.0)]   # 3: unknown reach
    if not fs: return None
    f = min(fs, key=lambda j: _dd(w, m, j))
    return fire(f, "mate dropping faster than I heal: shooting %s" % (w.ename(f) or "its attacker"), target=f)


@rule("byron_super_both_sides")
def byron_super_both_sides(w, P):
    # super ready, a hurt mate fighting an enemy, one point puts both in the vial -> vial between them
    if not w.sup: return None
    for m in w.mates:
        if w.ehp[m] >= 0.99: continue                                      # a full mate gains nothing
        for f in w.foes:
            if _dd(w, m, f) > 2 * VIAL_R * 0.9: continue                   # 0.9: both well inside the burst
            x, y = 0.5 * (w.xy[m] + w.xy[f])
            if math.hypot(x, y) <= w.srng:
                return sup((float(x), float(y)), "vial between the mate and %s: heal and hit" % (w.ename(f) or "enemy"))
    return None


SKIPPED = {
    "byron_vial_with_mate_play": "needs a mate's super / ambush moment (NEW:mate_ability_used), not observed",
}

_M = [((-4, 0), 0.6, "Bull")]
CHECKS = [
    dict(rule="byron_dart_band", me="Byron", scene=dict(foes=[((6, 0), 1.0, "Colt")]), expect="move"),
    dict(rule="byron_dart_band", me="Byron", scene=dict(foes=[((14, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="byron_heal_closest", me="Byron", scene=dict(mates=_M, team=2), expect="fire"),
    dict(rule="byron_heal_closest", me="Byron", scene=dict(mates=_M, foes=[((-6, 0), 1.0, "Colt")], team=2), expect="none"),
    dict(rule="byron_heal_diver_in", me="Byron", scene=dict(mates=[((-4, 0), 0.5, "Edgar")], foes=[((-6, 0), 1.0, "Piper")], team=2), expect="fire"),
    dict(rule="byron_vial_finish", me="Byron", scene=dict(foes=[((5, 0), 0.2, "Mortis", True)], sup=True), expect="fire"),
    dict(rule="byron_vial_finish", me="Byron", scene=dict(foes=[((5, 0), 0.9, "Mortis")], sup=True), expect="none"),
    dict(rule="byron_vial_far_mate", me="Byron", scene=dict(mates=[((-5, 0), 0.4, "Bull", True)], team=2, sup=True), expect="fire"),
    dict(rule="byron_self_heal_gadget", me="Byron", scene=dict(hp=0.3, gadget=True, foes=[((6, 0), 1.0, "Colt")]),
         mem={"state": {"loadout": {"gadget": "Shot In The Arm"}}}, expect="fire"),
    dict(rule="byron_self_heal_gadget", me="Byron", scene=dict(hp=0.3, gadget=True), expect="none"),
    dict(rule="byron_booster_close_defence", me="Byron", scene=dict(gadget=True, foes=[((2, 0), 1.0, "Mortis")]),
         mem={"state": {"loadout": {"gadget": "Booster Shots"}}}, expect="fire"),
    dict(rule="byron_injection_line", me="Byron", scene=dict(mates=[((3, 0), 0.5, "Bull")], foes=[((7, 0), 1.0, "Colt")], team=2),
         mem={"state": {"loadout": {"star": "Injection"}}}, expect="fire"),
    dict(rule="byron_malaise_healer", me="Byron", scene=dict(foes=[((6, 0), 1.0, "Poco")], sup=True),
         mem={"state": {"loadout": {"star": "Malaise"}}}, expect="fire"),
    dict(rule="byron_malaise_healer", me="Byron", scene=dict(foes=[((6, 0), 1.0, "Colt")], sup=True),
         mem={"state": {"loadout": {"star": "Malaise"}}}, expect="none"),
    dict(rule="byron_crowd_line_heal", me="Byron", scene=dict(mates=[((3, 0), 1.0, "Bull"), ((6, 0), 0.4, "Colt")], team=2), expect="move"),
    dict(rule="byron_heal_or_shoot", me="Byron", scene=dict(mates=[((-4, 0), 0.5, "Bull")], foes=[((-6, 0), 1.0, "Shelly")], team=2),
         mem={"state": {"byron_heal_or_shoot": {"hist": [0.9, 0.7]}}}, expect="fire"),
    dict(rule="byron_heal_or_shoot", me="Byron", scene=dict(mates=[((-4, 0), 0.5, "Bull")], foes=[((-6, 0), 1.0, "Shelly")], team=2), expect="none"),
    dict(rule="byron_super_both_sides", me="Byron", scene=dict(mates=[((4, 0), 0.6, "Bull")], foes=[((6, 1), 1.0, "Shelly")], team=2, sup=True), expect="fire"),
]
