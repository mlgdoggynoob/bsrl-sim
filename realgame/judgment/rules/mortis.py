"""Mortis judgment rules (bsrl dev/docs/judgment/brawlers/Mortis.md, section Rules). Mortis's attack is a 2.67-tile dash
(w.rng), the super a 10-tile bat swarm. Super / gadget gates that keep the super take the fire channel with the base
attack (or no fire) so the base super does not go: core has no "no super" fire value."""
import math
from realgame.judgment.core import keep, rule, Dec, go_to, fire, sup, gadget, aim_at, ATTACK, NONE
from realgame import planner as PL

COUNTERS = ("Ash", "Bull", "El Primo", "Gale", "Janet", "Tara", "Gene", "Spike", "Chester", "Crow")


def _kit(w, kind, name):
    """my gadget / star is `name` (w.loadout, or a check's mem state "loadout"); False when unknown"""
    lo = w.loadout or w.mem.state.get("loadout") or {}
    return name.lower() in str(lo.get(kind) or "").lower()


def _keep(w, why):
    """keep the super / gadget (core.keep); the main attack still plays"""
    return keep(why)


def _seg_d(px, py, ux, uy, L):
    """distance of point (px, py) to the segment from me along unit (ux, uy), length L"""
    t = max(0.0, min(L, px * ux + py * uy))
    return math.hypot(px - ux * t, py - uy * t)


def _lane(w, rows, L, width):
    """a straight unblocked dash direction (ux, uy) whose L-tile path passes within width of every row, or None"""
    for k in rows:
        x, y = w.xy[k]; n = math.hypot(x, y)
        if n < 1e-6: continue
        ux, uy = x / n, y / n
        if all(_seg_d(*w.xy[j], ux, uy, L) <= width for j in rows) and not w.blocked(0, 0, ux * L, uy * L): return ux, uy
    return None


# self.ammo < 2 bars, enemy > 0.3 within 6, the next dash would not kill -> hold the last bar, walk to cover
@rule("mortis_keep_exit_dash")
def mortis_keep_exit_dash(w, P):
    ks = [k for k in w.within(P.v("mortis_keep_exit_dash", "6")) if w.ehp[k] > P.v("mortis_keep_exit_dash", "0.3")
          and w.hit_points(k) > P.v("mortis_keep_exit_dash", "1000") * PL.POWER]   # dash damage x power (sim power 11 = x2)
    if not ks: return None
    lim = P.v("mortis_keep_exit_dash", "2")
    # a KNOWN ranged (>= 6 tiles) or faster chaser near: keep 2 bars (hold below 3)
    if any(w.known[k] and (w.erng[k] >= P.v("mortis_keep_exit_dash", "6", 1) or w.edash[k]) for k in ks):
        lim = P.v("mortis_keep_exit_dash", "2", 1) + 1
    if w.bars >= lim: return None
    mv = w.cover(ks) or w.flee(ks, 1, 4)
    return Dec("%.1f bars, %s %.0f tiles: keeping the exit dash" % (w.bars, w.ename(ks[0]) or "enemy", w.d[ks[0]]),
               move=None if mv is None else ("to",) + tuple(map(float, mv)), fire="hold")


# 2+ enemies within 2.67 (or one at <= 0.5), Combo Spinner, super, ammo 3, hp >= 0.5 -> spin, super at the group, dash
@rule("mortis_group_combo")
def mortis_group_combo(w, P):
    st = w.mem.state.setdefault("mortis_group_combo", {})
    near = w.within(P.v("mortis_group_combo", "2.67"))
    if st.get("t") is not None and w.t - st["t"] < 1.5 and w.sup and near:   # step 2 within 1.5 s of the spin
        return sup(w.centre(near), "combo: bats at the group")
    two = len(near) >= P.v("mortis_group_combo", "2") or any(w.d[k] <= P.v("mortis_group_combo", "0.5") for k in w.foes)
    if not (two and w.gad and w.sup and _kit(w, "gadget", "Combo Spinner") and w.bars >= P.v("mortis_group_combo", "3") - 1e-3
            and w.hp >= P.v("mortis_group_combo", "0.5", 1)): return None
    st["t"] = w.t
    return gadget(w.nearest(near) if near else w.nearest(), "combo: spin into %d enemies" % len(near))


# Creature of the Night, hp < 0.35, no clear dash lane away -> gadget straight away from the threat (5 tiles)
@rule("mortis_bat_form_out")
def mortis_bat_form_out(w, P):
    k = w.nearest()
    if k is None or not w.gad or w.hp >= P.v("mortis_bat_form_out", "0.35") or not _kit(w, "gadget", "Creature of the Night"): return None
    x, y = w.xy[k]; n = max(math.hypot(x, y), 1e-6); ux, uy = -x / n, -y / n
    L = P.v("mortis_bat_form_out", "2.67")
    if not (w.blocked(0, 0, ux * L, uy * L) or w.in_gas(ux * L, uy * L)): return None   # a clear dash lane away
    D = P.v("mortis_bat_form_out", "5")
    return gadget((ux * D, uy * D), "hp %.0f%%, no dash lane: bat form out" % (100 * w.hp))


# two enemies within 4.67 and a straight lane whose 2.67-tile path passes within 0.5 of both -> dash along it
@rule("mortis_dash_pierce_two")
def mortis_dash_pierce_two(w, P):
    ks = w.within(P.v("mortis_dash_pierce_two", "4.67"))
    if len(ks) < 2 or w.bars < 1: return None
    L = P.v("mortis_dash_pierce_two", "2.67"); wd = P.v("mortis_dash_pierce_two", "0.5")
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            u = _lane(w, [ks[i], ks[j]], L, wd)
            if u: return fire((u[0] * L, u[1] * L), "dash through two enemies")
    return None


# in a bush, full ammo, no attack for 4.5 s (2.5 with Coiled Snake), enemy within 4.5 -> spring with the long dash
@rule("mortis_long_dash_spring")
def mortis_long_dash_spring(w, P):
    k = w.nearest()
    if k is None or not w.inbush or w.bars < w.max_bars - 1e-3 or w.d[k] > P.v("mortis_long_dash_spring", "4.5", 1): return None
    wait = P.v("mortis_long_dash_spring", "2.5") if _kit(w, "star", "Coiled Snake") else P.v("mortis_long_dash_spring", "4.5")
    if w.t - w.mem.last_fire.get(ATTACK, -math.inf) < wait: return None
    return fire(k, "long dash from the bush at %s %.1f tiles" % (w.ename(k) or "enemy", w.d[k]), target=int(k))


# super ready, enemy within 10 -> bats only for low hp + likely hit, a finish, or 2+ in the lane; never the full-hp opener
@rule("mortis_bats_hold")
def mortis_bats_hold(w, P):
    ks = w.within(P.v("mortis_bats_hold", "10"))
    if not w.sup or not ks: return None
    k = w.target if w.target in ks else w.nearest(ks)
    likely = w.speed(k) < 1.5 or w.d[k] <= P.v("mortis_bats_hold", "6")      # 1.5 tiles / s: "slow / busy"
    if w.hp < P.v("mortis_bats_hold", "0.5") and likely: return sup(k, "low hp, likely hit: bats to heal")
    if w.ehp[k] < PL.FINISH: return sup(k, "bats finish %s" % (w.ename(k) or "enemy"))
    x, y = w.xy[k]; n = max(math.hypot(x, y), 1e-6)
    if sum(_seg_d(*w.xy[j], x / n, y / n, w.srng) <= 2.67 / 2 for j in ks) >= 2:   # 2.67-wide lane: half width each side
        return sup(k, "bats through 2 enemies in the lane")
    return _keep(w, "%s %.0f tiles: holding the bats" % (w.ename(k) or "enemy", w.d[k]))


# 9 tiles, at or below one super (1800), behind a wall or fleeing -> bats at it
@rule("mortis_super_snipe")
def mortis_super_snipe(w, P):
    if not w.sup: return None
    for k in sorted(w.within(P.v("mortis_super_snipe", "9")), key=lambda j: w.d[j]):
        flee = float(w.vel[k] @ w.xy[k]) / max(w.d[k], 1e-6) > 1.0   # moving away > 1 tile / s
        if w.hit_points(k) <= P.v("mortis_super_snipe", "1800") and (w.wall[k] or flee):
            return sup(int(k), "bats snipe %s %.0f tiles (%s)" % (w.ename(k) or "enemy", w.d[k], "wall" if w.wall[k] else "fleeing"))
    return None


# KNOWN counter brawler above 0.4 within its range + 2 -> no dash at it, out of its range in cover; a finish opens it
@rule("mortis_counter_avoid")
def mortis_counter_avoid(w, P):
    ks = [k for k in w.foes if w.ename(k) in COUNTERS and w.ehp[k] > P.v("mortis_counter_avoid", "0.4")
          and w.d[k] <= w.erng[k] + P.v("mortis_counter_avoid", "2")]
    if not ks or any(w.finish(k) for k in ks): return None
    k = w.nearest(ks)
    mv = w.cover(ks) or w.band(k, w.erng[k] + 2.0, w.erng[k] + 3.5)
    return Dec("%s %.0f tiles: a counter, staying out" % (w.ename(k), w.d[k]),
               move=None if mv is None else ("to",) + tuple(map(float, mv)), fire="hold")


# two+ enemies visible and ammo >= 2 bars -> target the squishier brawler first
@rule("mortis_low_dps_target")
def mortis_low_dps_target(w, P):
    ks = [int(k) for k in w.foes if w.known[k]]
    if len(w.foes) < 2 or len(ks) < 2 or w.bars < P.v("mortis_low_dps_target", "2") - 1e-3: return None
    k = min(ks, key=lambda j: w.hit_points(j))
    return aim_at(k, "squishiest first: %s" % w.ename(k))


# breaking a power box, no enemy in view -> unload on the box; stop at 1 bar
@rule("mortis_box_wall_dash")
def mortis_box_wall_dash(w, P):
    if len(w.foes) or not len(w.boxes): return None
    b = min(w.boxes, key=lambda j: w.d[j])
    if w.d[b] > w.rng + 0.5: return None
    if w.bars <= P.v("mortis_box_wall_dash", "1") + 1e-3: return Dec("box: keeping the last bar", fire="hold")
    return fire(tuple(map(float, w.xy[b])), "dashing the box")


# duo / trio: target in dash range with a defender within 4 of it, or no mate within 4 of me -> no dash, hold a band
@rule("mortis_check_defenders_before_dash")
def mortis_check_defenders_before_dash(w, P):
    k = w.target
    if k is None or w.d[k] > w.rng or w.finish(k): return None
    dfd = any(j != k and math.hypot(*(w.xy[j] - w.xy[k])) <= P.v("mortis_check_defenders_before_dash", "4") for j in w.foes)
    alone = not w.mates_near(P.v("mortis_check_defenders_before_dash", "4", 1))
    if not (dfd or alone): return None
    mv = w.band(k, w.rng + 1.0, w.rng + 2.5)
    return Dec("%s: holding for my mate" % ("defender near the target" if dfd else "no mate near"),
               move=None if mv is None else ("to",) + tuple(map(float, mv)), fire="hold")


SKIPPED = {
    "mortis_dive_reloading": "needs enemy ammo (has just fired its ammo)",
    "mortis_bush_preaim": "aim hold without firing: the action cannot express it",
    "mortis_wait_enemy_stop_spent": "needs enemy super / gadget used",
    "mortis_wall_dash_clearance": "pure aim mechanics around a corner",
    "mortis_throw_wait": "needs the enemy's throw cycle (shot timing) beyond the projectile rows",
    "mortis_counter_frank_bibi": "needs enemy attack readiness (next attack not ready)",
    "mortis_edgar_kit_dash_out": "acts on enemy super used / not ready",
    "mortis_bait_rico": "acts on enemy gadget / super spent",
}

_K = {"loadout": {"gadget": "Combo Spinner"}}
CHECKS = [
    dict(rule="mortis_keep_exit_dash", me="Mortis", scene=dict(foes=[((3, 0), 1.0, "Bull")], ammo=0.5), expect="hold"),
    dict(rule="mortis_keep_exit_dash", me="Mortis", scene=dict(foes=[((3, 0), 1.0, "Bull")], ammo=1.0), expect="none"),
    dict(rule="mortis_group_combo", me="Mortis", scene=dict(foes=[((1, 0), 1.0, "Bull"), ((0, 1.5), 1.0, "Colt")], sup=True,
         gadget=True), mem={"state": _K}, expect="fire"),
    dict(rule="mortis_group_combo", me="Mortis", scene=dict(foes=[((1, 0), 1.0, "Bull"), ((0, 1.5), 1.0, "Colt")], sup=True,
         gadget=True), expect="none"),
    dict(rule="mortis_bat_form_out", me="Mortis", scene=dict(foes=[((2, 0), 1.0, "Bull")], hp=0.2, gadget=True,
         grid=dict(wall=[(-2, -2, -1, 2)])), mem={"state": {"loadout": {"gadget": "Creature of the Night"}}}, expect="fire"),
    dict(rule="mortis_bat_form_out", me="Mortis", scene=dict(foes=[((2, 0), 1.0, "Bull")], hp=0.2, gadget=True),
         mem={"state": {"loadout": {"gadget": "Creature of the Night"}}}, expect="none"),
    dict(rule="mortis_dash_pierce_two", me="Mortis", scene=dict(foes=[((1, 0), 1.0, "Colt"), ((2.5, 0.2), 1.0, "Piper")]), expect="fire"),
    dict(rule="mortis_dash_pierce_two", me="Mortis", scene=dict(foes=[((2, 0), 1.0, "Colt"), ((0, 2), 1.0, "Piper")]), expect="none"),
    dict(rule="mortis_long_dash_spring", me="Mortis", scene=dict(foes=[((4, 0), 1.0, "Colt")], inbush=True), expect="fire"),
    dict(rule="mortis_bats_hold", me="Mortis", scene=dict(foes=[((8, 0), 1.0, "Colt")], sup=True), expect="fire"),
    dict(rule="mortis_bats_hold", me="Mortis", scene=dict(foes=[((8, 0), 0.1, "Colt")], sup=True), expect="fire"),
    dict(rule="mortis_super_snipe", me="Mortis", scene=dict(foes=[((6, 0), 0.2, "Colt", True)], sup=True), expect="fire"),
    dict(rule="mortis_super_snipe", me="Mortis", scene=dict(foes=[((6, 0), 1.0, "Colt", True)], sup=True), expect="none"),
    dict(rule="mortis_counter_avoid", me="Mortis", scene=dict(foes=[((4, 0), 1.0, "Bull")]), expect="hold"),
    dict(rule="mortis_counter_avoid", me="Mortis", scene=dict(foes=[((4, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="mortis_low_dps_target", me="Mortis", scene=dict(foes=[((2, 0), 1.0, "Chester"), ((5, 0), 1.0, "Barley")]), expect="target"),
    dict(rule="mortis_box_wall_dash", me="Mortis", scene=dict(boxes=[(2, 0)]), expect="fire"),
    dict(rule="mortis_box_wall_dash", me="Mortis", scene=dict(boxes=[(2, 0)], ammo=0.3), expect="hold"),
    dict(rule="mortis_check_defenders_before_dash", me="Mortis", scene=dict(foes=[((2, 0), 1.0, "Colt")], team=2), expect="hold"),
    dict(rule="mortis_check_defenders_before_dash", me="Mortis", scene=dict(foes=[((2, 0), 1.0, "Colt")],
         mates=[((-1, 0), 1.0, "Bull")], team=2), expect="none"),
]
