"""Shelly judgment rules (bsrl dev/docs/judgment/brawlers/Shelly.md, section Rules). Shotgun 7.67 tiles, Super Shell
7.67 tiles (knockback, breaks walls). Super gates that keep the super take the fire channel with the base attack (or no
fire) so the base super does not go: core has no "no super" fire value."""
import math
from realgame.judgment.core import keep, rule, Dec, go_to, stay, fire, sup, gadget, ATTACK, SUPER, GADGET, NONE
from realgame import planner as PL

TANKS = ("Bull", "El Primo", "Darryl", "Rosa", "Jacky")
BURST_TANKS = ("Bull", "El Primo", "Rosa", "Leon", "Griff")
BURSTERS = ("Bull", "Darryl", "Nani", "Griff", "Spike")


def _kit(w, kind, name):
    """my gadget / star is `name` (w.loadout, or a check's mem state "loadout"); False when unknown"""
    lo = w.loadout or w.mem.state.get("loadout") or {}
    return name.lower() in str(lo.get(kind) or "").lower()


def _kit_known(w, kind):
    lo = w.loadout or w.mem.state.get("loadout") or {}
    return bool(lo.get(kind))


def _keep(w, why):
    """keep the super (core.keep); the main attack still plays"""
    return keep(why)


def _mv(p):
    return None if p is None else ("to", float(p[0]), float(p[1]))


def _closing(w, k):
    """tiles / s enemy row k moves toward me"""
    return -float(w.vel[k] @ w.xy[k]) / max(w.d[k], 1e-6)


# Band-Aid (or unknown), KNOWN one-shot burster within its range, hp < 0.6 -> retreat before the 40 % heal point
@rule("shelly_burst_respect")
def shelly_burst_respect(w, P):
    if _kit_known(w, "star") and not _kit(w, "star", "Band-Aid"): return None
    ks = [k for k in w.foes if w.ename(k) in BURSTERS and w.d[k] <= w.erng[k]]
    if not ks or w.hp >= P.v("shelly_burst_respect", "0.6"): return None
    return go_to(w.cover(ks) or w.flee(ks, 2, 6), "hp %.0f%%, %s in range: backing off" % (100 * w.hp, w.ename(ks[0])))


# ammo < 1 bar and no super, enemy within 4 above 0.25 -> retreat to cover / bush until >= 2 bars
@rule("shelly_empty_retreat")
def shelly_empty_retreat(w, P):
    st = w.mem.state.setdefault("shelly_empty_retreat", {})
    ks = [k for k in w.within(P.v("shelly_empty_retreat", "4")) if w.ehp[k] > P.v("shelly_empty_retreat", "0.25")]
    on = w.bars < P.v("shelly_empty_retreat", "1") or (st.get("on") and w.bars < P.v("shelly_empty_retreat", "2"))
    if w.sup or not ks or not on: st["on"] = False; return None
    st["on"] = True
    p = w.cover(ks) or w.bush_near(5, away=ks) or w.flee(ks, 2, 6)
    return go_to(p, "%.1f bars, %s %.0f tiles: reloading in cover" % (w.bars, w.ename(ks[0]) or "enemy", w.d[ks[0]]))


# super ready, KNOWN tank / charger within 3 moving at me -> super it as it arrives; never at 5+ tiles
@rule("shelly_tank_commit_super")
def shelly_tank_commit_super(w, P):
    if not w.sup: return None
    ks = [k for k in w.foes if w.ename(k) in TANKS]
    for k in sorted(ks, key=lambda j: w.d[j]):
        if w.d[k] <= P.v("shelly_tank_commit_super", "3") and _closing(w, k) > 0.5 and w.los(k):   # 0.5 tiles / s: coming in
            return sup(int(k), "%s arriving %.1f tiles: knockback" % (w.ename(k), w.d[k]))
    k = w.target
    if k is not None and k in ks and w.d[k] >= P.v("shelly_tank_commit_super", "5"):
        return _keep(w, "%s %.0f tiles: saving the super for its arrival" % (w.ename(k), w.d[k]))
    return None


# KNOWN Frank / Meg starting its wind-up: needs enemy casting (skipped)

# super ready, 2 enemies within 4 inside one cone -> super both
@rule("shelly_pair_super")
def shelly_pair_super(w, P):
    ks = w.within(P.v("shelly_pair_super", "4"))
    if not w.sup or len(ks) < P.v("shelly_pair_super", "2"): return None
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            a, b = w.xy[ks[i]], w.xy[ks[j]]
            ang = abs(math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], a @ b)))
            if ang <= 30 and w.los(ks[i]) and w.los(ks[j]):   # Super Shell cone ~ 30 deg wide at the pair
                return sup(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), "super through two enemies")
    return None


# super fired in the last 2 s and the enemy survived -> chase and shoot it; Clay Pigeons past 7.67
@rule("shelly_chain_after_super")
def shelly_chain_after_super(w, P):
    if w.t - w.mem.last_fire.get(SUPER, -math.inf) > P.v("shelly_chain_after_super", "2"): return None
    k = w.target
    if k is None: return None
    if w.d[k] > P.v("shelly_chain_after_super", "7.67") and w.gad and _kit(w, "gadget", "Clay Pigeons"):
        return gadget(k, "Clay Pigeons on the slowed %s" % (w.ename(k) or "enemy"), move=_mv(w.toward(k, 3)))
    f = (ATTACK, int(k), None) if w.d[k] <= w.rng and w.los(k) else None
    return Dec("chasing the shelled %s" % (w.ename(k) or "enemy"), move=_mv(w.toward(k, 1.5)), fire=f)


# Fast Forward ready, in a bush / behind cover, target within 3.33, clean dash line -> dash at it, then 3 shells
@rule("shelly_dash_spring")
def shelly_dash_spring(w, P):
    k = w.target
    if k is None or not w.gad or not _kit(w, "gadget", "Fast Forward") or w.d[k] > P.v("shelly_dash_spring", "3.33"): return None
    if not (w.inbush or any(w.wall[j] for j in w.foes if j != k)) or w.blocked(0, 0, *w.xy[k]): return None
    return gadget(int(k), "Fast Forward into %s %.1f tiles" % (w.ename(k) or "enemy", w.d[k]))


# solo: super ready, KNOWN thrower / sniper behind a wall within 6, hp >= 0.6 -> super the wall, close in
@rule("shelly_wall_break_super")
def shelly_wall_break_super(w, P):
    if not w.sup or w.hp < P.v("shelly_wall_break_super", "0.6"): return None
    for k in sorted(w.within(P.v("shelly_wall_break_super", "6")), key=lambda j: w.d[j]):
        if w.known[k] and w.wall[k] and (w.thrown[k] or w.erng[k] >= 9.0):   # sniper: range >= 9 tiles (the docs' list)
            return sup(int(k), "breaking %s's wall" % w.ename(k), move=_mv(w.toward(k, 2)))
    return None


# super ready, enemy wall protects an at-risk mate -> no super through that wall
@rule("shelly_no_super_through_mate_wall")
def shelly_no_super_through_mate_wall(w, P):
    k = w.target
    if not w.sup or k is None or not w.wall[k]: return None
    for m in w.mates:
        risk = w.ehp[m] < P.v("shelly_no_super_through_mate_wall", "0.5") or math.hypot(*(w.xy[m] - w.xy[k])) <= P.v("shelly_no_super_through_mate_wall", "6")
        if risk and w.blocked(*w.xy[m], *w.xy[k]): return _keep(w, "that wall covers my mate: no super through it")
    return None


# Clay Pigeons ready, enemy in view at 7.67-10, ammo >= 1 -> pop it, shoot from range
@rule("shelly_clay_long")
def shelly_clay_long(w, P):
    if not w.gad or not _kit(w, "gadget", "Clay Pigeons") or w.bars < P.v("shelly_clay_long", "1"): return None
    ks = [k for k in w.foes if P.v("shelly_clay_long", "7.67") <= w.d[k] <= P.v("shelly_clay_long", "10") and w.los(k)]
    if not ks: return None
    k = w.nearest(ks)
    return gadget(k, "Clay Pigeons for %s %.1f tiles" % (w.ename(k) or "enemy", w.d[k]), move=("stay",), target=int(k))


# Clay Pigeons window (5 s), super ready, enemy within 7.67 in view -> super inside the window
@rule("shelly_super_in_pigeon_window")
def shelly_super_in_pigeon_window(w, P):
    if not w.sup or not _kit(w, "gadget", "Clay Pigeons"): return None
    if w.t - w.mem.last_fire.get(GADGET, -math.inf) > P.v("shelly_super_in_pigeon_window", "5"): return None
    ks = [k for k in w.within(P.v("shelly_super_in_pigeon_window", "7.67")) if w.los(k)]
    if not ks: return None
    k = w.target if w.target in ks else w.nearest(ks)
    return sup(int(k), "super inside the pigeon window", target=int(k))


# no super, KNOWN burst tank / Leon / Griff within 5 above 0.4 -> don't engage, keep my range and chip
@rule("shelly_no_tank_without_super")
def shelly_no_tank_without_super(w, P):
    if w.sup: return None
    ks = [k for k in w.within(P.v("shelly_no_tank_without_super", "5")) if w.ename(k) in BURST_TANKS
          and w.ehp[k] > P.v("shelly_no_tank_without_super", "0.4")]
    if not ks: return None
    k = w.nearest(ks)
    p = w.band(k, P.v("shelly_no_tank_without_super", "5"), w.rng) or w.bush_near(5, away=ks)
    return go_to(p, "no super vs %s %.1f tiles: keeping range" % (w.ename(k), w.d[k]))


# in a bush / unseen, nearest enemy beyond 5, not a finish (< 20 %) -> hold fire
@rule("shelly_hold_far_shots")
def shelly_hold_far_shots(w, P):
    k = w.nearest()
    if k is None or not w.inbush or w.d[k] <= P.v("shelly_hold_far_shots", "5") or w.ehp[k] < P.frac("shelly_hold_far_shots", "20"): return None
    return Dec("in the bush, %s %.0f tiles: holding" % (w.ename(k) or "enemy", w.d[k]), fire="hold")


# KNOWN enemy with range >= 9 beyond my range -> no straight approach: bush-to-bush / walls toward it
@rule("shelly_sniper_stalk")
def shelly_sniper_stalk(w, P):
    ks = [k for k in w.foes if w.known[k] and w.erng[k] >= P.v("shelly_sniper_stalk", "9") and w.d[k] > w.rng]
    if not ks: return None
    k = w.nearest(ks); x, y = w.xy[k]
    dk = (w.ox - x) ** 2 + (w.oy - y) ** 2
    ok = w.bush & w._ok() & (w.steps <= 6) & (dk < w.d[k] ** 2 - 1.0)    # a bush 6 steps away, closer to it
    p = w.tile_pick(ok, w.steps) if ok.any() else w.cover([k], 4)
    if p is None: return stay("%s %.0f tiles: no covered approach, waiting" % (w.ename(k), w.d[k])) if w.inbush else None
    return go_to(p, "stalking %s through cover" % w.ename(k))


# duo / trio: enemy backing away beyond my reach, mate > 6 tiles away -> stop the chase, back to the mate
@rule("shelly_chase_limit_return")
def shelly_chase_limit_return(w, P):
    k = w.target
    if k is None or not len(w.mates) or w.d[k] <= w.rng or _closing(w, k) > -0.5: return None   # backing away > 0.5 tiles / s
    m = w.nearest(w.mates)
    if w.d[m] <= P.v("shelly_chase_limit_return", "6"): return None
    return go_to(tuple(w.xy[m]), "not chasing past my mate")


SKIPPED = {
    "shelly_interrupt_super": "needs enemy casting (wind-up animation)",
    "shelly_lowdps_close": "acts on enemy escape not ready (NEW:enemy_escape_ready)",
}

_L = lambda g: {"state": {"loadout": {"gadget": g}}}
CHECKS = [
    dict(rule="shelly_burst_respect", me="Shelly", scene=dict(foes=[((4, 0), 1.0, "Bull")], hp=0.4), expect="move"),
    dict(rule="shelly_burst_respect", me="Shelly", scene=dict(foes=[((4, 0), 1.0, "Bull")], hp=0.9), expect="none"),
    dict(rule="shelly_empty_retreat", me="Shelly", scene=dict(foes=[((3, 0), 1.0, "Colt")], ammo=0.2), expect="move"),
    dict(rule="shelly_empty_retreat", me="Shelly", scene=dict(foes=[((3, 0), 1.0, "Colt")], ammo=1.0), expect="none"),
    dict(rule="shelly_tank_commit_super", me="Shelly", scene=dict(foes=[((2.5, 0), 1.0, "Bull")], vel={0: (-3, 0)}, sup=True), expect="fire"),
    dict(rule="shelly_tank_commit_super", me="Shelly", scene=dict(foes=[((6, 0), 1.0, "Bull")], sup=True), expect="fire"),
    dict(rule="shelly_tank_commit_super", me="Shelly", scene=dict(foes=[((4, 0), 1.0, "Colt")], sup=True), expect="none"),
    dict(rule="shelly_pair_super", me="Shelly", scene=dict(foes=[((3, 0), 1.0, "Colt"), ((3, 0.8), 1.0, "Piper")], sup=True), expect="fire"),
    dict(rule="shelly_pair_super", me="Shelly", scene=dict(foes=[((3, 0), 1.0, "Colt"), ((-3, 0), 1.0, "Piper")], sup=True), expect="none"),
    dict(rule="shelly_chain_after_super", me="Shelly", scene=dict(foes=[((4, 0), 0.5, "Colt")]), mem={"last_fire": {2: 0.0}}, expect="move"),
    dict(rule="shelly_dash_spring", me="Shelly", scene=dict(foes=[((3, 0), 1.0, "Colt")], inbush=True, gadget=True), mem=_L("Fast Forward"), expect="fire"),
    dict(rule="shelly_wall_break_super", me="Shelly", scene=dict(foes=[((5, 0), 1.0, "Dynamike", True)], sup=True), expect="fire"),
    dict(rule="shelly_wall_break_super", me="Shelly", scene=dict(foes=[((5, 0), 1.0, "Dynamike", True)], sup=True, hp=0.3), expect="none"),
    dict(rule="shelly_no_super_through_mate_wall", me="Shelly", scene=dict(foes=[((5, 0), 1.0, "Colt", True)], mates=[((7, 3), 0.3, "Bull")],
         sup=True, team=2, grid=dict(wall=[(6, 0, 6, 3), (3, -1, 3, 1)])), expect="fire"),
    dict(rule="shelly_clay_long", me="Shelly", scene=dict(foes=[((9, 0), 1.0, "Colt")], gadget=True), mem=_L("Clay Pigeons"), expect="fire"),
    dict(rule="shelly_clay_long", me="Shelly", scene=dict(foes=[((5, 0), 1.0, "Colt")], gadget=True), mem=_L("Clay Pigeons"), expect="none"),
    dict(rule="shelly_super_in_pigeon_window", me="Shelly", scene=dict(foes=[((6, 0), 1.0, "Colt")], sup=True),
         mem={"state": {"loadout": {"gadget": "Clay Pigeons"}}, "last_fire": {3: 0.0}}, expect="fire"),
    dict(rule="shelly_no_tank_without_super", me="Shelly", scene=dict(foes=[((3, 0), 1.0, "Bull")]), expect="move"),
    dict(rule="shelly_no_tank_without_super", me="Shelly", scene=dict(foes=[((3, 0), 1.0, "Bull")], sup=True), expect="none"),
    dict(rule="shelly_hold_far_shots", me="Shelly", scene=dict(foes=[((7, 0), 1.0, "Colt")], inbush=True), expect="hold"),
    dict(rule="shelly_hold_far_shots", me="Shelly", scene=dict(foes=[((3, 0), 1.0, "Colt")], inbush=True), expect="none"),
    dict(rule="shelly_sniper_stalk", me="Shelly", scene=dict(foes=[((11, 0), 1.0, "Piper")], grid=dict(bush=[(3, -1, 4, 1)])), expect="move"),
    dict(rule="shelly_chase_limit_return", me="Shelly", scene=dict(foes=[((9, 0), 1.0, "Colt")], vel={0: (3, 0)},
         mates=[((-8, 0), 1.0, "Bull")], team=2), expect="move"),
]
