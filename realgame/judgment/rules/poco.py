"""Poco judgment rules (bsrl dev/docs/judgment/brawlers/Poco.md, section Rules). Poco: 7-tile 65-degree note cone that
also heals mates, Encore super (9.33 tiles, through walls, heals mates and self); gadgets Tuning Fork / Protective
Tunes, star powers Da Capo / Screeching Solo."""
import math
from realgame.judgment.core import rule, go_to, stay, fire, sup, gadget, Dec

REACH = 9.33         # Encore reach, tiles (brawlers_info 597 px) where a rule needs it without writing the number


def _missing(w, m):
    return 1.0 - float(w.ehp[m])


def _gap(w, a, b):
    return float(math.hypot(*(w.xy[a] - w.xy[b])))


# P0 -------------------------------------------------------------------------------------------------------------
@rule("poco_encore_no_die_holding")
def poco_encore_no_die_holding(w, P):
    # super ready, my hp < 0.35, a mate within 9.33 -> Encore over the mate now (heals both)
    if not w.sup or w.hp >= P.v("poco_encore_no_die_holding", "0.35"): return None
    ms = w.mates_near(P.v("poco_encore_no_die_holding", "9.33"))
    if not ms: return None
    m = min(ms, key=lambda j: w.ehp[j])
    return sup((float(w.xy[m, 0]), float(w.xy[m, 1])), "dying with Encore ready: firing it over my mate")


# P1 -------------------------------------------------------------------------------------------------------------
@rule("poco_encore_at_half")
def poco_encore_at_half(w, P):
    # super ready; a mate within 9.33 below 0.5 with an enemy within 8 of it, or two mates below 0.8 -> Encore over it
    if not w.sup: return None
    ms = w.mates_near(P.v("poco_encore_at_half", "9.33"))
    low = [m for m in ms if w.ehp[m] < P.v("poco_encore_at_half", "0.5")
           and any(_gap(w, m, k) <= P.v("poco_encore_at_half", "8") for k in w.foes)]
    hurt = [m for m in ms if w.ehp[m] < P.v("poco_encore_at_half", "0.8")]
    if low: m = min(low, key=lambda j: w.ehp[j])
    elif len(hurt) >= 2: m = min(hurt, key=lambda j: w.ehp[j])    # "two mates"
    else: return None
    return sup((float(w.xy[m, 0]), float(w.xy[m, 1])), "mate %.0f tiles at %.0f %%: Encore" % (w.d[m], 100 * w.ehp[m]))


@rule("poco_tuning_fork_close")
def poco_tuning_fork_close(w, P):
    # Tuning Fork ready, an enemy within 9, missing hp of me + mates within 3.33 >= 0.6 of a bar, mates close -> gadget,
    # stay within 3.33 of them
    if not (w.gad and w.gadget_is("Tuning Fork")) or not w.within(P.v("poco_tuning_fork_close", "9")): return None
    ms = w.mates_near(P.v("poco_tuning_fork_close", "3.33"))
    if not ms: return None
    miss = (1.0 - w.hp) + sum(_missing(w, m) for m in ms)
    if miss < P.v("poco_tuning_fork_close", "0.6"): return None
    c = w.centre(ms); r = P.v("poco_tuning_fork_close", "3.33", 1)
    pk = w.band(c, 0.0, r - 0.5) if math.hypot(*c) > r - 0.5 else None
    return gadget(None, "mates beside me hurt: Tuning Fork", move=("stay",) if pk is None else ("to", pk[0], pk[1]))


# P2 -------------------------------------------------------------------------------------------------------------
@rule("poco_super_kill_threshold")
def poco_super_kill_threshold(w, P):
    # Screeching Solo, super ready, an enemy within 7 at or below 6080 hp -> three main attacks, then the super
    if not (w.sup and w.star_is("Screeching Solo")): return None
    ks = [k for k in w.within(P.v("poco_super_kill_threshold", "7")) if w.hit_points(k) <= P.v("poco_super_kill_threshold", "6080")]
    if not ks: return None
    k = min(ks, key=lambda j: w.ehp[j]); st = w.mem.state.setdefault("poco_super_kill_threshold", [0, -9.0])
    if w.mem.t - st[1] > 3.0: st[0] = 0                             # a new try after 3 s without one (not in the rule)
    st[1] = w.mem.t
    if st[0] < 3 and w.bars >= 1:                                   # "three main attacks"
        st[0] += 1; return fire(int(k), "under the threshold: shot %d of 3" % st[0])
    return sup(int(k), "under the threshold: Screeching Solo super")


@rule("poco_solo_screeching_finish")
def poco_solo_screeching_finish(w, P):
    # solo, super ready, Screeching Solo, an enemy within 9.33 below 0.25 (walls ignored) -> Encore at it
    if w.team != 1 or not (w.sup and w.star_is("Screeching Solo")): return None
    ks = [k for k in w.within(P.v("poco_solo_screeching_finish", "9.33")) if w.ehp[k] < P.v("poco_solo_screeching_finish", "0.25")]
    if not ks: return None
    k = min(ks, key=lambda j: w.ehp[j])
    return sup(int(k), "%s at %.0f %%: Encore finish" % (w.ename(k) or "enemy", 100 * w.ehp[k]))


# P3 -------------------------------------------------------------------------------------------------------------
@rule("poco_stay_in_heal_reach")
def poco_stay_in_heal_reach(w, P):
    # a living mate farther than 9.33 in a fight -> step back toward the group until every mate is in Encore reach
    if not len(w.foes) or not len(w.mates): return None
    r = P.v("poco_stay_in_heal_reach", "9.33")
    far = [m for m in w.mates if w.d[m] > r]
    if not far: return None
    m = max(far, key=lambda j: w.d[j])
    return go_to(w.band((float(w.xy[m, 0]), float(w.xy[m, 1])), 0.0, r - 1.5), "mate %.0f tiles off: back into Encore reach" % w.d[m])


@rule("poco_no_heal_dead_push")
def poco_no_heal_dead_push(w, P):
    # super ready, mates hurt, but no mate has a shot on an enemy within 8 -> keep the Encore, stay in cover with the mates
    if not (w.sup and len(w.mates) and len(w.foes)): return None
    r = P.v("poco_no_heal_dead_push", "8")
    if any(_gap(w, m, k) <= r for m in w.mates for k in w.foes): return None
    if not any(w.ehp[m] < 1.0 - 1e-3 for m in w.mates): return None   # no heal wanted
    pk = w.cover(None, 4)
    mv = ("stay",) if pk is None else ("to", pk[0], pk[1])
    k = w.target
    if k is not None and w.bars >= 1 and w.in_range(k) and w.los(k):
        return fire(int(k), "nobody shoots back: Encore kept, chipping from cover", move=mv)   # the attack keeps the super channel
    return Dec("nobody shoots back: Encore kept for the next fight", move=mv)


@rule("poco_shoot_enemy_first")
def poco_shoot_enemy_first(w, P):
    # an enemy within 7 in los and no mate below 0.8 within 7 -> shoot it; a hurt mate and the enemy <= 30 deg apart
    # -> aim at the bisector (65-degree cone hits both)
    ks = [k for k in w.within(P.v("poco_shoot_enemy_first", "7")) if w.los(k)]
    if not ks or w.bars < 1: return None
    k = w.target if w.target in ks else min(ks, key=lambda j: w.d[j])
    hurt = [m for m in w.mates_near(P.v("poco_shoot_enemy_first", "7", 1)) if w.ehp[m] < P.v("poco_shoot_enemy_first", "0.8")]
    if not hurt: return fire(int(k), "mates healthy: chipping %s to charge Encore" % (w.ename(k) or "the enemy"))
    half = 0.5 * P.v("poco_shoot_enemy_first", "65")
    ak = math.atan2(w.xy[k, 1], w.xy[k, 0])
    for m in sorted(hurt, key=lambda j: w.ehp[j]):
        if w.d[m] > P.v("poco_shoot_enemy_first", "7", 2) or w.ehp[m] >= P.v("poco_shoot_enemy_first", "0.8", 1): continue
        am = math.atan2(w.xy[m, 1], w.xy[m, 0]); da = (am - ak + math.pi) % (2 * math.pi) - math.pi
        if abs(math.degrees(da)) <= min(30.0, 2 * half - 5.0):      # 30 deg (not in numbers.csv), inside the cone
            a = ak + 0.5 * da; r = min(w.d[k], w.rng)
            return fire((r * math.cos(a), r * math.sin(a)), "mate and %s in one cone: heal and hit" % (w.ename(k) or "enemy"))
    return None


@rule("poco_forays")
def poco_forays(w, P):
    # ammo 3, an enemy within 8, hp > 0.5 -> step out to 6-7 tiles, fire all 3, then back to cover / the mate until 2+ bars
    st = w.mem.state.get("poco_forays")
    k = w.nearest()
    if st == "back":
        if w.bars >= P.v("poco_forays", "2") - 1e-3 or k is None: w.mem.state["poco_forays"] = None; return None
        pk = w.cover([k], 4) or (w.band(w.centre(list(w.mates)), 0.0, 2.0) if len(w.mates) else w.flee([k], 1.0, 4.0))
        return go_to(pk, "volley spent: back to cover until 2 bars")
    if k is None or w.hp <= P.v("poco_forays", "0.5") or w.d[k] > P.v("poco_forays", "8"): return None
    if st == "out":
        if w.bars < 1 - 1e-3: w.mem.state["poco_forays"] = "back"; return go_to(w.cover([k], 4) or w.flee([k], 1.0, 4.0), "volley spent: back to cover")
    elif w.bars < P.v("poco_forays", "3") - 1e-3: return None
    w.mem.state["poco_forays"] = "out"
    pk = w.band(k, P.v("poco_forays", "6"), 7.0, los=True)           # 6-7 tiles ("7" = my range, not in numbers.csv)
    mv = None if pk is None else ("to", pk[0], pk[1])
    if w.in_range(k) and w.los(k) and w.bars >= 1:
        return fire(int(k), "forays: dumping the volley on %s" % (w.ename(k) or "the enemy"), move=mv)
    return Dec("forays: stepping out to 6-7 tiles", move=mv)


@rule("poco_edge_kite")
def poco_edge_kite(w, P):
    # an enemy with range <= 5.5 (or a KNOWN tank / assassin) within 7.5 -> hold 6-7 tiles from it, backing off
    ks = [k for k in w.within(P.v("poco_edge_kite", "7.5"))
          if w.known[k] and (w.erng[k] <= P.v("poco_edge_kite", "5.5") or w.eclass(k) in ("tank", "assassin"))]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j]); lo = P.v("poco_edge_kite", "6")
    if lo <= w.d[k] <= 7.0: return stay("%s %.1f tiles: at my range edge" % (w.ename(k), w.d[k]))
    return go_to(w.band(k, lo, 7.0), "%s %.0f tiles: kiting at the edge of my range" % (w.ename(k), w.d[k]))   # 7 = my range


@rule("poco_corner_curve")
def poco_corner_curve(w, P):
    # an enemy seen behind a wall, or remembered < 3 s, within 7 -> step 2-3 tiles back, curve the cone's edge past the corner
    r = P.v("poco_corner_curve", "7")
    pts = [(float(w.xy[k, 0]), float(w.xy[k, 1]), w.ename(k)) for k in w.foes if not w.los(k) and w.d[k] <= r]
    if not pts:
        pts = [(s["x"], s["y"], s["name"]) for s in w.mem.remembered(max_age=P.v("poco_corner_curve", "3"))
               if math.hypot(s["x"], s["y"]) <= r and w.blocked(0, 0, s["x"], s["y"])]
    if not pts or w.bars < 1: return None
    x, y, n = min(pts, key=lambda p: math.hypot(p[0], p[1])); d = math.hypot(x, y); a = math.atan2(y, x)
    for off in (0.45, -0.45):                                       # ~26 deg: the cone's outer edge (half of 65 deg, minus a margin)
        ex, ey = d * math.cos(a + off), d * math.sin(a + off)
        if not w.blocked(0, 0, ex, ey):
            back = P.v("poco_corner_curve", "2")
            pk = w.flee([(x, y)], back, back + 1.0) if d < r - 1.0 else None
            return fire((x, y), "%s behind the corner: curving notes round it" % (n or "enemy"),
                        move=None if pk is None else ("to", pk[0], pk[1]))
    return None


# P4 -------------------------------------------------------------------------------------------------------------
@rule("poco_duo_role_by_partner")
def poco_duo_role_by_partner(w, P):
    # duo / trio, mate's range known: >= 7 -> take the front 1-2 tiles ahead of it; else hold 2-4 tiles behind it
    ms = [m for m in w.mates if w.known[m]]
    k = w.nearest()
    if not ms or k is None: return None
    m = min(ms, key=lambda j: w.d[j]); mx, my = w.xy[m]
    ex, ey = w.xy[k] - w.xy[m]; de = max(math.hypot(ex, ey), 1e-3); ux, uy = ex / de, ey / de
    if w.erng[m] >= P.v("poco_duo_role_by_partner", "7"):
        lo, hi, why = P.v("poco_duo_role_by_partner", "1"), 2.0, "long-range partner: I take the front"   # 1-2 ("2" not in numbers.csv)
        s = 0.5 * (lo + hi)
    else:
        lo, hi, why = P.v("poco_duo_role_by_partner", "2"), 4.0, "holding behind my partner"            # 2-4 ("4" not in numbers.csv)
        s = -0.5 * (lo + hi)
    tx, ty = mx + ux * s, my + uy * s
    if math.hypot(tx, ty) < 0.75: return stay(why)
    return go_to(w.band((tx, ty), 0.0, 1.0), why)


@rule("poco_heal_not_beside")
def poco_heal_not_beside(w, P):
    # a mate under fire, 2+ enemies or a thrower in play -> stand 2+ tiles from it, still inside Encore reach
    if len(w.foes) < P.v("poco_heal_not_beside", "2") and not any(w.thrown[k] for k in w.foes): return None
    lo = P.v("poco_heal_not_beside", "2", 1)                          # the do's "2+ tiles" (the when's "2" is the count)
    for m in sorted(w.mates, key=lambda j: w.d[j]):
        if w.d[m] >= lo: continue
        if not any(_gap(w, m, k) <= (w.erng[k] if w.known[k] else 7.0) for k in w.foes): continue   # under fire: in an enemy's range
        mx, my = float(w.xy[m, 0]), float(w.xy[m, 1])
        return go_to(w.band((mx, my), lo, lo + 1.5), "area attacks in play: not standing beside my mate")


@rule("poco_push_timing")
def poco_push_timing(w, P):
    # man advantage, just outside enemy range, in reach of a mate -> push; Encore on the lowest ally, no overheal
    k = w.nearest()
    if k is None or not len(w.mates) or len(w.mates) + 1 <= len(w.foes): return None
    if not w.mates_near(REACH): return None
    er = w.erng[k] if w.known[k] else w.rng
    low = min(w.mates, key=lambda j: w.ehp[j])
    if w.sup and w.d[low] <= REACH and _missing(w, low) * (w.emax[low] if w.known[low] else w.maxhp) >= 0.5 * P.v("poco_push_timing", "4200"):
        return sup((float(w.xy[low, 0]), float(w.xy[low, 1])), "man advantage: Encore on the lowest ally")   # half the heal used at least
    if not (er < w.d[k] <= er + 2.0): return None                     # just outside its range (2 tiles, not in the rule)
    return go_to(w.toward(k, min(w.rng, er + 0.5)), "man advantage: starting the push")


SKIPPED = {
    "poco_carrier_first": "3v3 only (gem / ball carrier)",
    "poco_tunes_vs_pull": "3v3 only; needs enemy super casts",
    "poco_tune_second_cc": "needs mate status effects (stun / root / hypnotize): not observable",
    "poco_da_capo_downtime": "needs enemy respawn (3v3 downtime): not in Showdown",
}

CHECKS = [
    dict(rule="poco_encore_no_die_holding", me="Poco", scene=dict(hp=0.3, sup=True, mates=[((4, 0), 1.0, "Colt")], team=2), expect="fire"),
    dict(rule="poco_encore_no_die_holding", me="Poco", scene=dict(hp=0.6, sup=True, mates=[((4, 0), 1.0, "Colt")], team=2), expect="none"),
    dict(rule="poco_encore_at_half", me="Poco", scene=dict(sup=True, mates=[((6, 0), 0.45, "Colt")], foes=[((10, 2), 1.0, "Bull")], team=2), expect="fire"),
    dict(rule="poco_encore_at_half", me="Poco", scene=dict(sup=True, mates=[((6, 0), 0.45, "Colt")], team=2), expect="none"),
    dict(rule="poco_tuning_fork_close", me="Poco", scene=dict(gadget=True, hp=0.5, mates=[((1, 1), 0.4, "Colt")], foes=[((6, 0), 1.0, "Bull")], team=2),
         expect="none"),   # loadout unknown in scenes
    dict(rule="poco_super_kill_threshold", me="Poco", scene=dict(sup=True, foes=[((5, 0), 0.3, "Colt")]), expect="none"),
    dict(rule="poco_solo_screeching_finish", me="Poco", scene=dict(sup=True, foes=[((8, 0), 0.2, "Colt", True)]), expect="none"),
    dict(rule="poco_stay_in_heal_reach", me="Poco", scene=dict(mates=[((-11, 0), 1.0, "Colt")], foes=[((5, 0), 1.0, "Bull")], team=2), expect="move"),
    dict(rule="poco_stay_in_heal_reach", me="Poco", scene=dict(mates=[((-5, 0), 1.0, "Colt")], foes=[((5, 0), 1.0, "Bull")], team=2), expect="none"),
    dict(rule="poco_no_heal_dead_push", me="Poco", scene=dict(sup=True, mates=[((-3, 0), 0.6, "Colt")], foes=[((6, 0), 1.0, "Bull")], team=2,
                                                            grid=dict(wall=[(1, -2, 1, 2)])), expect="move"),
    dict(rule="poco_no_heal_dead_push", me="Poco", scene=dict(sup=True, mates=[((3, 0), 0.6, "Colt")], foes=[((6, 0), 1.0, "Bull")], team=2), expect="none"),
    dict(rule="poco_shoot_enemy_first", me="Poco", scene=dict(foes=[((5, 0), 1.0, "Colt")]), expect="fire"),
    dict(rule="poco_shoot_enemy_first", me="Poco", scene=dict(foes=[((5, 0), 1.0, "Bull")], mates=[((4, 1.5), 0.5, "Colt")], team=2), expect="fire"),
    dict(rule="poco_shoot_enemy_first", me="Poco", scene=dict(foes=[((5, 0), 1.0, "Bull")], mates=[((-4, 0), 0.5, "Colt")], team=2), expect="none"),
    dict(rule="poco_forays", me="Poco", scene=dict(foes=[((7.5, 0), 1.0, "Colt")]), expect="move"),
    dict(rule="poco_forays", me="Poco", scene=dict(foes=[((6.5, 0), 1.0, "Colt")]), expect="fire"),
    dict(rule="poco_forays", me="Poco", scene=dict(foes=[((6.5, 0), 1.0, "Colt")], hp=0.4), expect="none"),
    dict(rule="poco_edge_kite", me="Poco", scene=dict(foes=[((4, 0), 1.0, "Bull")]), expect="move"),
    dict(rule="poco_edge_kite", me="Poco", scene=dict(foes=[((4, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="poco_corner_curve", me="Poco", scene=dict(foes=[((5, 1), 1.0, "Colt", True)], grid=dict(wall=[(3, 0, 3, 2)])), expect="fire"),
    dict(rule="poco_corner_curve", me="Poco", scene=dict(foes=[((5, 1), 1.0, "Colt")]), expect="none"),
    dict(rule="poco_duo_role_by_partner", me="Poco", scene=dict(mates=[((-2, 0), 1.0, "Piper")], foes=[((9, 0), 1.0, "Bull")], team=2), expect="move"),
    dict(rule="poco_duo_role_by_partner", me="Poco", scene=dict(mates=[((-2, 0), 1.0, "Piper")], team=2), expect="none"),
    dict(rule="poco_heal_not_beside", me="Poco", scene=dict(mates=[((1, 0), 0.7, "Colt")], foes=[((5, 0), 1.0, "Bull"), ((5, 3), 1.0, "Shelly")], team=2), expect="move"),
    dict(rule="poco_heal_not_beside", me="Poco", scene=dict(mates=[((1, 0), 0.7, "Colt")], foes=[((5, 0), 1.0, "Bull")], team=2), expect="none"),
    dict(rule="poco_push_timing", me="Poco", scene=dict(mates=[((-1, 1), 1.0, "Colt")], foes=[((6.5, 0), 1.0, "Bull")], team=2), expect="move"),
    dict(rule="poco_push_timing", me="Poco", scene=dict(mates=[((-1, 1), 1.0, "Colt")], foes=[((6.5, 0), 1.0, "Bull"), ((6, 3), 1.0, "Bull")], team=2), expect="none"),
]
