"""Rosa's judgment rules (bsrl dev/docs/judgment/brawlers/Rosa.md, section Rules). Gadget / star power kind: read from
w.loadout (or w.mem.state["loadout"] where the runner put it there); unknown -> the kind-specific rules do not play."""
import math
import numpy as np
from realgame.judgment.core import keep, rule, go, go_to, stay, hold, fire, sup, gadget, hyper, aim_at, Dec, NONE, ATTACK, SUPER

ME = "Rosa"
CONTROL = ("Emz", "Gale", "Frank", "Amber", "Meeple", "Penny", "Griff", "Lou")
BUSH_BREAKERS = ("Colt", "Brock", "Amber", "Griff", "Frank")


def _lo(w):
    """the loadout from Mem when the runner left it there (checks do); then w.gadget_is / w.star_is read it"""
    if w.loadout is None and isinstance(w.mem.state.get("loadout"), dict): w.loadout = w.mem.state["loadout"]
    return w


def _named(w, d, names):
    """known enemies of these live names within d tiles, nearest first"""
    return sorted([k for k in w.within(d) if w.ename(k) in names], key=lambda j: w.d[j])


def _toward_me(w, k, v=0.5):
    d = max(float(w.d[k]), 1e-6)
    return float(-(w.vel[k, 0] * w.xy[k, 0] + w.vel[k, 1] * w.xy[k, 1]) / d) > v


def _ago(w, kind):
    t = w.mem.last_fire.get(kind)
    return math.inf if t is None else w.t - t


def _mate_near(w, k, d=4.0):
    """a mate within d tiles of enemy row k (2v1)"""
    return any(math.hypot(*(w.xy[m] - w.xy[k])) <= d for m in w.mates)


def _keep_away(w, k, lo, why):
    """cover from enemy row k, a bush farther from it, else a tile lo+ tiles from it"""
    pk = w.cover([k], 4) or w.bush_near(4, away=[k]) or w.band(k, lo, lo + 1.5)
    return go_to(pk, why)


# -- P1
@rule("rosa_bush_heal")
def rosa_bush_heal(w, P):
    # Plant Life, hp < 0.6, no enemy within 5, a bush within 4 -> sit in it until hp >= 0.9 or an enemy within 4
    if not _lo(w).star_is("Plant Life"): return None
    healing = w.mem.state.get("rosa_bush_heal")
    if w.within(P.v("rosa_bush_heal", "4", 1)) or (healing and w.hp >= P.v("rosa_bush_heal", "0.9")):
        w.mem.state["rosa_bush_heal"] = False; return None
    if not healing and (w.hp >= P.v("rosa_bush_heal", "0.6") or w.within(P.v("rosa_bush_heal", "5"))): return None
    if w.inbush:
        w.mem.state["rosa_bush_heal"] = True; return stay("Plant Life: healing in the bush (%.0f%%)" % (100 * w.hp))
    pk = w.bush_near(int(P.v("rosa_bush_heal", "4")))
    if pk is None: return None
    w.mem.state["rosa_bush_heal"] = True
    return go_to(pk, "Plant Life: to the bush to heal")


# -- P2
@rule("rosa_hyper_group")
def rosa_hyper_group(w, P):
    # hyper + super ready, 2+ enemies within 4.33 -> hypercharge + super, punch the slowed ones
    combo = w.mem.since("rosa_hyper_group") < 1.0                                # the super follows the hyper (1 s)
    if not w.sup or not (w.hyp or combo): return None
    near = w.within(P.v("rosa_hyper_group", "4.33"))
    if len(near) < P.v("rosa_hyper_group", "2"): return None
    if w.hyp:
        w.mem.mark("rosa_hyper_group"); return hyper("%d enemies close: hypercharge" % len(near))
    return sup(None, "hyper shield among %d enemies" % len(near))


@rule("rosa_shield_not_into_retreat")
def rosa_shield_not_into_retreat(w, P):
    # super ready, the enemy has open room behind it (no wall within 3 behind) and is not coming at me -> hold the super
    k = w.target
    if not w.sup or k is None or w.d[k] > w.rng + 1.0 or w.d[k] < 0.5: return None   # only near a trade (range + 1)
    if _toward_me(w, k) or w.t - w.mem.hit_t < 0.5: return None                  # it commits / my hp drops (hit 0.5 s ago)
    ux, uy = w.xy[k] / w.d[k]; x, y = w.xy[k]
    if w.blocked(x, y, x + ux * (P.v("rosa_shield_not_into_retreat", "3") + 0.5), y + uy * (P.v("rosa_shield_not_into_retreat", "3") + 0.5)): return None
    return keep("%s can back off: shield kept" % (w.ename(k) or "enemy"))


@rule("rosa_shield_on_contact")
def rosa_shield_on_contact(w, P):
    # super ready, an enemy within 4 tiles (range + 0.33), about to trade, my hp >= 0.4 -> shield now
    if not w.sup or w.hp < P.v("rosa_shield_on_contact", "0.4"): return None
    k = w.nearest()
    if k is None or w.d[k] > min(P.v("rosa_shield_on_contact", "4"), w.rng + P.v("rosa_shield_on_contact", "0.33")): return None
    return sup(None, "%s at %.1f tiles: shield on contact" % (w.ename(k) or "enemy", w.d[k]))


@rule("rosa_shield_dump")
def rosa_shield_dump(w, P):
    # shield active (< 4 s since my super) -> stay in, punch the nearest every chance, no retreat
    if _ago(w, SUPER) >= P.v("rosa_shield_dump", "4"): return None
    k = w.nearest()
    if k is None: return None
    mv = w.toward(k, 0.8) or (0.0, 0.0)
    if w.bars >= 1 and w.d[k] <= w.rng and w.los(k):
        return fire(k, "shield up: punching %s" % (w.ename(k) or "enemy"), move=("to", float(mv[0]), float(mv[1])), target=k)
    return go_to(mv, "shield up: closing on %s" % (w.ename(k) or "enemy"), target=k)


@rule("rosa_follow_punch_chain")
def rosa_follow_punch_chain(w, P):
    # an enemy within punch reach (2 tiles) during my attack -> step with it so the next punch lands
    k = w.target
    if k is None or w.d[k] > P.v("rosa_follow_punch_chain", "2") or _ago(w, ATTACK) > 0.6: return None   # 0.6 s: mid-volley
    x, y = w.xy[k] + w.vel[k] * 0.3                                              # 0.3 s: one punch later
    return go(x, y, "punch chain: stepping with %s" % (w.ename(k) or "enemy"))


# -- P3
@rule("rosa_grow_light_cover")
def rosa_grow_light_cover(w, P):
    # Grow Light ready, no bush within 3 tiles, no known bush-breaker seen (or I heal with Plant Life) -> 3x3 bush on me
    if not w.gad or not _lo(w).gadget_is("Grow Light") or not len(w.foes): return None
    if (w.bush & (w.td <= P.v("rosa_grow_light_cover", "3"))).any(): return None
    breaker = any(w.ename(k) in BUSH_BREAKERS for k in w.foes)
    if breaker and not (w.star_is("Plant Life") and w.hp < 0.6):                 # 0.6: rosa_bush_heal's heal cutoff
        return None
    return gadget((0.0, 0.0), "no bush near: Grow Light on me")


@rule("rosa_unfriendly_scout")
def rosa_unfriendly_scout(w, P):
    # Unfriendly Bushes ready, an enemy last seen entering a bush within 6 tiles -> gadget, then close in on it
    if not w.gad or not _lo(w).gadget_is("Unfriendly Bushes"): return None
    seen = [s for s in w.mem.remembered(bush=True) if math.hypot(s["x"], s["y"]) <= P.v("rosa_unfriendly_scout", "6")]
    if not seen: return None
    s = min(seen, key=lambda s: math.hypot(s["x"], s["y"]))
    return gadget((s["x"], s["y"]), "%s hid in a bush: Unfriendly Bushes" % (s["name"] or "an enemy"), move=("to", float(s["x"]), float(s["y"])))


@rule("rosa_vs_elprimo_band")
def rosa_vs_elprimo_band(w, P):
    # a known El Primo within 5 -> hold 3.1-3.6 tiles (outside his 3, inside my 3.67), punch, back off as he steps in
    ks = _named(w, P.v("rosa_vs_elprimo_band", "5"), ("El Primo",))
    if not ks: return None
    k = ks[0]
    return go_to(w.band(k, P.v("rosa_vs_elprimo_band", "3.1"), 3.6), "El Primo: holding 3.1-3.6 tiles", target=k)   # 3.6: inside my 3.67


@rule("rosa_edgar_gap")
def rosa_edgar_gap(w, P):
    # a known Edgar within 5 -> keep 3+ tiles while ammo < 3; meet his jump with the shield and point-blank punches
    ks = _named(w, P.v("rosa_edgar_gap", "5"), ("Edgar",))
    if not ks: return None
    k = ks[0]
    if w.d[k] <= 2.0 and w.sup: return sup(None, "Edgar landed: shield up", target=k)   # 2: point-blank, he has jumped in
    if w.bars < P.v("rosa_edgar_gap", "3", 1) - 1e-3:
        lo = P.v("rosa_edgar_gap", "3")
        return go_to(w.band(k, lo, lo + 1.0), "Edgar near, %.1f bars: keeping 3+ tiles" % w.bars)
    return None


@rule("rosa_mirror_backpedal")
def rosa_mirror_backpedal(w, P):
    # a known Rosa within 4 -> back away while punching (her shield is not observable: punch on)
    ks = _named(w, P.v("rosa_mirror_backpedal", "4"), ("Rosa",))
    if not ks: return None
    k = ks[0]; mv = w.away(k, 1.5)
    if mv is None: return None
    if w.bars >= 1 and w.d[k] <= w.rng and w.los(k):
        return fire(k, "mirror Rosa: backpedal punching", move=("to", float(mv[0]), float(mv[1])), target=k)
    return go_to(mv, "mirror Rosa: backing away", target=k)


@rule("rosa_avoid_control")
def rosa_avoid_control(w, P):
    # a known control brawler within 7 above 0.4, no mate near it -> keep cover / bushes between us
    ks = [k for k in _named(w, P.v("rosa_avoid_control", "7"), CONTROL)
          if w.ehp[k] > P.v("rosa_avoid_control", "0.4") and not _mate_near(w, k)]
    if not ks: return None
    k = ks[0]
    return _keep_away(w, k, 5.0, "%s controls me: keeping cover between us" % w.ename(k))   # 5: past its slow / pull


@rule("rosa_avoid_bull_frank")
def rosa_avoid_bull_frank(w, P):
    # a known Bull / Frank within 7, my hp > 0.4, no mate within 4 of it, it not below 0.4 -> no tank trade, keep cover
    if w.hp <= P.v("rosa_avoid_bull_frank", "0.4"): return None
    ks = [k for k in _named(w, P.v("rosa_avoid_bull_frank", "7"), ("Bull", "Frank"))
          if not _mate_near(w, k, P.v("rosa_avoid_bull_frank", "4")) and w.ehp[k] >= P.v("rosa_avoid_bull_frank", "0.4", 1)]
    if not ks: return None
    k = ks[0]
    return _keep_away(w, k, 6.0, "%s wins the tank trade: keeping cover" % w.ename(k))   # 6: past its shotgun / swing


@rule("rosa_hold_tank_from_bush")
def rosa_hold_tank_from_bush(w, P):
    # a known tank other than Frank / Bull within 6 and I am in / next to a bush -> fight from the bush, no chase
    ks = [k for k in w.within(P.v("rosa_hold_tank_from_bush", "6")) if w.known[k] and w.eclass(k) == "tank" and w.ename(k) not in ("Bull", "Frank")]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j])
    if w.inbush: return stay("%s: fighting from my bush" % (w.ename(k) or "tank"), target=k)
    pk = w.bush_near(1)
    return go_to(pk, "%s: into the bush beside me" % (w.ename(k) or "tank"), target=k)


@rule("rosa_vs_light_control")
def rosa_vs_light_control(w, P):
    # a known Squeak within 7 -> keep cover between us; engage only when it is low or 2v1
    ks = [k for k in _named(w, P.v("rosa_vs_light_control", "7"), ("Squeak",)) if w.ehp[k] >= 0.4 and not _mate_near(w, k)]   # 0.4: "low"
    if not ks: return None
    return _keep_away(w, ks[0], 5.0, "Squeak's stickies: keeping cover")          # 5: past the sticky's spread


@rule("rosa_vs_teamplay_aggro")
def rosa_vs_teamplay_aggro(w, P):
    # duo / trio: a known Shade / Bibi / Mortis within 8 -> stay within 4 tiles of a mate
    ks = _named(w, P.v("rosa_vs_teamplay_aggro", "8"), ("Shade", "Bibi", "Mortis"))
    if not ks or not len(w.mates): return None
    m = w.nearest(w.mates); lim = P.v("rosa_vs_teamplay_aggro", "4")
    if w.d[m] <= lim: return None
    return go_to(w.band(m, 0.0, lim - 1.0), "%s hunts lone tanks: back to my mate" % w.ename(ks[0]))


# -- P4
@rule("rosa_stay_in_bush_field")
def rosa_stay_in_bush_field(w, P):
    # no enemy within 7, bush within 8 -> wait in the largest bush cluster; leave it only to hit an enemy in range
    if w.within(P.v("rosa_stay_in_bush_field", "7")): return None
    ok = w.bush & w._ok() & (w.steps <= P.v("rosa_stay_in_bush_field", "8"))
    if not ok.any(): return None
    b = w.bush.astype(np.float32); p = np.pad(b, 2); G = b.shape[0]
    dens = sum(p[2 + dy:2 + dy + G, 2 + dx:2 + dx + G] for dy in range(-2, 3) for dx in range(-2, 3))   # bush tiles in 5x5
    r, c = w._cell(0, 0)
    if w.inbush and 0 <= r < G and 0 <= c < G and dens[r, c] >= dens[ok].max() - 2: return stay("in the bush field: waiting")   # 2: close enough
    return go_to(w.tile_pick(ok, -dens + 0.1 * w.steps), "to the biggest bush cluster")


SKIPPED = {
    "rosa_ball_shield": "3v3 only (Brawl Ball)",
    "rosa_bush_approach": "3v3 only (objective approach)",
    "rosa_hunt_gem_assassin": "3v3 only (Gem Grab)",
    "rosa_chase_bush_leave": "needs objective positions (mates at the objective) the sim lacks",
    "rosa_grow_light_path": "needs which bush areas enemies can reach (bush region planning), not in W",
}

_GL = {"loadout": {"gadget": "Grow Light"}}
_PLANT = {"loadout": {"star": "Plant Life"}}
CHECKS = [
    dict(rule="rosa_bush_heal", me=ME, scene=dict(hp=0.4, grid=dict(bush=[(2, -1, 3, 1)])), mem={"state": dict(_PLANT)}, expect="move"),
    dict(rule="rosa_bush_heal", me=ME, scene=dict(hp=0.4, foes=[((3, 0), 1.0, "Colt")], grid=dict(bush=[(2, -1, 3, 1)])), mem={"state": dict(_PLANT)}, expect="none"),
    dict(rule="rosa_hyper_group", me=ME, scene=dict(foes=[((2, 0), 1.0, "Colt"), ((0, 3), 1.0, "Piper")], sup=True, hyper=True), expect="fire"),
    dict(rule="rosa_hyper_group", me=ME, scene=dict(foes=[((2, 0), 1.0, "Colt")], sup=True, hyper=True), expect="none"),
    dict(rule="rosa_shield_not_into_retreat", me=ME, scene=dict(foes=[((3, 0), 1.0, "Colt")], sup=True), expect="fire"),
    dict(rule="rosa_shield_not_into_retreat", me=ME, scene=dict(foes=[((3, 0), 1.0, "Colt")], vel={0: (-2.0, 0.0)}, sup=True), expect="none"),
    dict(rule="rosa_shield_on_contact", me=ME, scene=dict(foes=[((3, 0), 1.0, "Colt")], sup=True), expect="fire"),
    dict(rule="rosa_shield_on_contact", me=ME, scene=dict(foes=[((3, 0), 1.0, "Colt")], sup=True, hp=0.3), expect="none"),
    dict(rule="rosa_shield_dump", me=ME, scene=dict(foes=[((2, 0), 1.0, "Colt")]), mem={"last_fire": {2: -1.0}}, expect="fire"),
    dict(rule="rosa_shield_dump", me=ME, scene=dict(foes=[((2, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="rosa_follow_punch_chain", me=ME, scene=dict(foes=[((1.5, 0), 1.0, "Colt")], vel={0: (2.0, 0.0)}), mem={"last_fire": {1: 0.0}}, expect="move"),
    dict(rule="rosa_grow_light_cover", me=ME, scene=dict(foes=[((6, 0), 1.0, "Piper")], gadget=True), mem={"state": _GL}, expect="fire"),
    dict(rule="rosa_grow_light_cover", me=ME, scene=dict(foes=[((6, 0), 1.0, "Brock")], gadget=True), mem={"state": _GL}, expect="none"),
    dict(rule="rosa_unfriendly_scout", me=ME, scene=dict(gadget=True),
         mem={"state": {"loadout": {"gadget": "Unfriendly Bushes"}}, "seen": [dict(x=4.0, y=0.0, t=0.0, name="Colt", bush=True)]}, expect="fire"),
    dict(rule="rosa_vs_elprimo_band", me=ME, scene=dict(foes=[((2, 0), 1.0, "El Primo")]), expect="move"),
    dict(rule="rosa_edgar_gap", me=ME, scene=dict(foes=[((2.5, 0), 1.0, "Edgar")], ammo=0.3), expect="move"),
    dict(rule="rosa_edgar_gap", me=ME, scene=dict(foes=[((4, 0), 1.0, "Edgar")]), expect="none"),
    dict(rule="rosa_mirror_backpedal", me=ME, scene=dict(foes=[((3, 0), 1.0, "Rosa")]), expect="move"),
    dict(rule="rosa_avoid_control", me=ME, scene=dict(foes=[((5, 0), 1.0, "Gale")]), expect="move"),
    dict(rule="rosa_avoid_control", me=ME, scene=dict(foes=[((5, 0), 0.3, "Gale")]), expect="none"),
    dict(rule="rosa_avoid_bull_frank", me=ME, scene=dict(foes=[((5, 0), 1.0, "Bull")]), expect="move"),
    dict(rule="rosa_hold_tank_from_bush", me=ME, scene=dict(foes=[((4, 0), 1.0, "El Primo")], inbush=True, grid=dict(bush=[(-1, -1, 1, 1)])), expect="move"),
    dict(rule="rosa_vs_light_control", me=ME, scene=dict(foes=[((5, 0), 1.0, "Squeak")]), expect="move"),
    dict(rule="rosa_vs_teamplay_aggro", me=ME, scene=dict(foes=[((6, 0), 1.0, "Mortis")], mates=[((-7, 0), 1.0, "Colt")], team=2), expect="move"),
    dict(rule="rosa_vs_teamplay_aggro", me=ME, scene=dict(foes=[((6, 0), 1.0, "Mortis")], mates=[((-2, 0), 1.0, "Colt")], team=2), expect="none"),
    dict(rule="rosa_stay_in_bush_field", me=ME, scene=dict(grid=dict(bush=[(3, -2, 6, 2)])), expect="move"),
]
