"""Shared class file class_close (bsrl dev/docs/judgment/shared/class_close.md): tanks, assassins and short-range damage
dealers (Shelly): closing distance, dive vs wait, super to engage vs escape, target pick, backing off, bush ambush,
cubes, gas, team role. Every rule tests the class itself: _mine (w.close or Shelly), assassin, tank. Fire "hold all" =
Dec fire (NONE, ..): it takes the fire channel so no later rule uses the super / gadget (core has no helper for it);
the docs' "hold the super" / "super held" use it."""
import math
import numpy as np
from realgame import obs_v5 as O
from realgame.judgment.core import quiet, rule, go, go_to, stay, hold, fire, sup, aim_at, Dec, NONE

KNOCK = ("Shelly", "Frank", "Bibi", "Gale", "Lou")                   # close_respect_counter: knockback / stun / slow supers
ANTI_TANK = ("Nita", "Griff", "Gale", "Shelly", "Emz", "Frank", "El Primo", "Cordelius", "Surge")
VICTIMS = ("Barley", "Dynamike", "Tick", "Sprout", "Squeak", "Grom", "Berry", "Larry & Lawrie", "Mr. P", "Meeple", "Ruffs", "Mandy")


def _mine(w):
    return w.close or w.live == "Shelly"


def _mv(pk):
    return None if pk is None else ("to", float(pk[0]), float(pk[1]))


def _hold_all(why, **kw):
    return quiet(why, **kw)


def _dxy(w, a, b):
    return float(math.hypot(*(w.xy[a] - w.xy[b])))


def _others_near(w, k, d):
    return [int(j) for j in w.foes if j != k and _dxy(w, j, k) <= d]


def _name(w, k):
    return w.ename(k) or "enemy"


def _dash(w):
    return bool(w.c[10] > 0.5)                                        # cond 10: my super is a charge / dash / jump


def _hidden_from(w, ks):
    return w.inbush or all(w.wall[k] for k in ks)


# ------------------------------------------------------------------ resets and escapes
@rule("close_reset_outnumbered")
def close_reset_outnumbered(w, P):
    # >= 2 enemies within 5 tiles and no mate within 4, no finish (< 25 %) in reach -> back to cover / bush
    if not _mine(w): return None
    near = w.within(P.v("close_reset_outnumbered", "5"))
    if len(near) < P.v("close_reset_outnumbered", "2") or len(w.mates_near(P.v("close_reset_outnumbered", "4"))) > P.v("close_reset_outnumbered", "0"): return None
    if any(w.ehp[k] < P.frac("close_reset_outnumbered", "25") and w.in_range(k) for k in w.foes): return None
    pk = w.cover(near) or w.bush_near(5, away=near) or w.flee(near)
    return go_to(pk, "%d enemies within %.0f tiles, alone: resetting" % (len(near), max(w.d[k] for k in near)))


@rule("close_super_escape")
def close_super_escape(w, P):
    # hp < 0.35, an enemy within its reach + 1, my super a dash / jump (or a knockback), no finish in super range -> super out
    if not _mine(w) or not w.sup or w.hp >= P.frac("close_super_escape", "0.35"): return None
    th = [int(k) for k in w.foes if w.d[k] <= w.reach[k] + P.v("close_super_escape", "1")]
    if not th or any(w.ehp[k] < 0.25 and w.d[k] <= w.srng for k in w.foes): return None   # 0.25: the planner's finish
    if _dash(w):
        pk = w.flee(th, 2.0, max(w.srng, 2.0))
        return None if pk is None else sup(pk, "hp %.0f%%, %d enemies close: super away (escape)" % (100 * w.hp, len(th)))
    if w.live in ("Shelly", "Frank", "Bibi"):
        k = min(th, key=lambda j: w.d[j])
        if w.d[k] <= 3.0: return sup(k, "hp %.0f%%: knocking %s back" % (100 * w.hp, _name(w, k)), move=_mv(w.flee(th)))   # 3 tiles: the chaser
    return None


# ------------------------------------------------------------------ engage gates
@rule("close_engage_gate")
def close_engage_gate(w, P):
    # about to start a fight: engage only with >= 2 of: target < 0.4, a mate within 4 of it, my super, cover within 3 of me
    k = w.target
    if not _mine(w) or k is None or w.finish(k) or w.d[k] <= w.rng or w.d[k] > 12.0: return None   # 12: the engage reach
    n = int(w.ehp[k] < P.frac("close_engage_gate", "0.4")) + int(any(_dxy(w, m, k) <= P.v("close_engage_gate", "4") for m in w.mates)) \
        + int(w.sup) + int(w.bush_near(3) is not None or w.cover([k], 3) is not None)   # 3 tiles: the retreat path
    if n >= P.v("close_engage_gate", "2"): return None
    return go_to(w.cover([k]), "%s %.0f tiles: %d of 4 met, holding cover" % (_name(w, k), w.d[k], n)) or stay("%s %.0f tiles: %d of 4 met, waiting" % (_name(w, k), w.d[k], n))


@rule("close_respect_counter")
def close_respect_counter(w, P):
    if not _mine(w): return None
    # a KNOWN knockback / stun super within its super range + 1 (assumed ready), no finish -> hold at its super range + 1
    m = P.v("close_respect_counter", "1")
    for k in sorted(w.foes, key=lambda j: w.d[j]):
        if w.ename(k) in KNOCK and not w.finish(k) and w.d[k] <= w.esup[k] + m:
            r = w.esup[k] + m
            return go_to(w.band(k, r, r + 0.5), "%s %.0f tiles with super: baiting it" % (_name(w, k), w.d[k]))
    # short-range DD / assassin, super not ready, a KNOWN tank > 50 % within 6 tiles -> no point-blank trade
    if w.cls in ("assassin", "damage_dealer") and not w.sup:
        for k in w.foes:
            if w.known[k] and w.eclass(k) == "tank" and w.ehp[k] > 0.5 and w.d[k] <= 6.0 and w.d[k] <= w.erng[k] + 1.0:
                r = w.erng[k] + 1.0                                     # 0.5 / 6 tiles / its range + 1: the rule's "also" line
                return go_to(w.band(k, r, r + 1.0), "%s %.0f tiles, no super: no point-blank trade" % (_name(w, k), w.d[k]))
    return None


@rule("tank_avoid_antitank")
def tank_avoid_antitank(w, P):
    # I am a tank, a listed anti-tank within 8 tiles -> not into it in the open; another target, or wait at a wall / bush
    if w.cls != "tank": return None
    anti = [int(k) for k in w.foes if w.ename(k) in ANTI_TANK and w.d[k] <= P.v("tank_avoid_antitank", "8")]
    if not anti: return None
    other = [int(k) for k in w.foes if k not in anti]
    if other:
        k = min(other, key=lambda j: w.d[j])
        return None if k == w.target else aim_at(k, "%s near: taking %s instead" % (_name(w, anti[0]), _name(w, k)))
    why = "%s %.0f tiles: not charging into it" % (_name(w, anti[0]), w.d[anti[0]])
    mv = ("stay",) if _hidden_from(w, anti) else (_mv(w.cover(anti) or w.bush_near(4)) or ("stay",))
    return _hold_all(why, move=mv) if w.sup else Dec(why, move=mv)


@rule("tank_engage_with_followup")
def tank_engage_with_followup(w, P):
    # team mode, my engage super ready, a target in super range not below 25 %: super only with a mate within 5 of it
    k = w.target
    if w.team < 2 or w.cls != "tank" or not w.sup or k is None or w.d[k] > w.srng or w.ehp[k] < P.frac("tank_engage_with_followup", "25"): return None
    if any(_dxy(w, m, k) <= P.v("tank_engage_with_followup", "5") for m in w.mates): return None
    why = "%s %.0f tiles, no mate near it: holding the super" % (_name(w, k), w.d[k])
    return fire(k, why) if w.bars >= 1 and w.d[k] <= w.rng and (w.los(k) or w.thrower) else _hold_all(why)


# ------------------------------------------------------------------ assassins
@rule("assassin_target_pick")
def assassin_target_pick(w, P):
    # assassin: among enemies within super range + 2 rank hp < 0.4, thrower / marksman, isolated, closest; never a healthy tank / DD
    if w.cls != "assassin": return None
    c = [int(k) for k in w.foes if w.d[k] <= w.srng + P.v("assassin_target_pick", "2")]
    if not c: return None
    iso = lambda k: not _others_near(w, k, P.v("assassin_target_pick", "4"))
    def bad(k): return w.eclass(k) in ("tank", "damage_dealer") and w.ehp[k] > 0.6   # 0.6: the rule's "never" line
    keep = [k for k in c if not bad(k) or (len(c) == 1 and iso(k))]
    if not keep: return None
    rank = lambda k: (0 if w.ehp[k] < P.frac("assassin_target_pick", "0.4") else 1 if (w.eclass(k) in ("artillery", "marksman") or w.thrown[k])
                      else 2 if iso(k) else 3, w.d[k])
    k = min(keep, key=rank)
    return None if k == w.target else aim_at(k, "%s %.0f tiles at %.0f%%: diving it" % (_name(w, k), w.d[k], 100 * w.ehp[k]))


@rule("assassin_victim_class")
def assassin_victim_class(w, P):
    # assassin: a KNOWN thrower / low-mobility squishy, isolated, no tank beside it -> rank it first
    if w.cls != "assassin": return None
    c = [int(k) for k in w.foes if w.d[k] <= w.srng + 2.0 and (w.ename(k) in VICTIMS or w.eclass(k) == "artillery")   # + 2: target_pick's reach
         and not _others_near(w, k, 4.0)]                              # 4 tiles: isolated (target_pick), so no tank beside it
    if not c: return None
    k = min(c, key=lambda j: w.d[j])
    return None if k == w.target else aim_at(k, "%s %.0f tiles, alone: diving it" % (_name(w, k), w.d[k]))


@rule("assassin_isolated_only")
def assassin_isolated_only(w, P):
    # assassin's dive target has another enemy within 4 tiles, not a finish (< 25 %) -> no dive, wait in cover
    k = w.target
    if w.cls != "assassin" or k is None or w.ehp[k] < P.frac("assassin_isolated_only", "25"): return None
    o = _others_near(w, k, P.v("assassin_isolated_only", "4"))
    if not o: return None
    why = "%s with %s %.0f tiles from it: waiting for it to split" % (_name(w, k), _name(w, o[0]), _dxy(w, k, o[0]))
    mv = ("stay",) if _hidden_from(w, [k] + o) else (_mv(w.cover([k] + o)) or ("stay",))
    return _hold_all(why, move=mv) if w.d[k] > w.rng else Dec(why, move=mv)


@rule("assassin_hit_and_leave")
def assassin_hit_and_leave(w, P):
    # assassin, burst spent (ammo < 1 bar, super used), another enemy within 6 tiles -> leave to a bush / cover
    if w.cls != "assassin" or w.bars >= P.v("assassin_hit_and_leave", "1") or w.sup: return None
    near = w.within(P.v("assassin_hit_and_leave", "6"))
    if not near: return None
    return go_to(w.bush_near(6, away=near) or w.cover(near) or w.flee(near), "burst spent, %s %.0f tiles: back to cover" % (_name(w, near[0]), w.d[near[0]]))


@rule("assassin_wait_opening")
def assassin_wait_opening(w, P):
    # assassin, a target in super range healthy (> 0.6), no mate near it (its ammo unknown: assumed full) -> wait in cover
    k = w.target
    if w.cls != "assassin" or k is None or w.d[k] > w.srng or w.d[k] <= w.rng or w.ehp[k] <= P.frac("assassin_wait_opening", "0.6"): return None
    if any(_dxy(w, m, k) <= 4.0 for m in w.mates): return None          # 4 tiles: a mate near it (isolated_only's distance)
    why = "%s %.0f tiles at %.0f%%: waiting for an opening" % (_name(w, k), w.d[k], 100 * w.ehp[k])
    mv = ("stay",) if _hidden_from(w, [k]) else (_mv(w.bush_near(4) or w.cover([k], 4)) or ("stay",))
    return _hold_all(why, move=mv) if w.sup else hold(why, move=mv)


@rule("assassin_flank")
def assassin_flank(w, P):
    # team mode, assassin, mates engaging an enemy from the front -> come in from the side behind it
    if w.team < 2 or w.cls != "assassin" or not len(w.mates) or not len(w.foes): return None
    pairs = [(int(m), int(k)) for m in w.mates for k in w.foes if _dxy(w, m, k) <= 9.0]   # 9 tiles: a mate in a fight
    if not pairs: return None
    m, k = min(pairs, key=lambda p: _dxy(w, *p))
    u = w.xy[k] - w.xy[m]; u = u / max(np.hypot(*u), 1e-6); t = w.xy[k] + u * min(w.rng, 3.0)   # 3 tiles behind it at most
    if math.hypot(*(t - (0, 0))) < 1.0 or w.d[k] <= w.rng: return None
    return go(t[0], t[1], "mate on %s: flanking behind it" % _name(w, k))


# ------------------------------------------------------------------ approach, hold, chase
@rule("close_approach_cover")
def close_approach_cover(w, P):
    # a target out-ranges me and I am outside my range -> approach over bush / behind-wall tiles, super held
    k = w.target
    if not _mine(w) or k is None or not w.known[k] or w.erng[k] <= w.rng or w.d[k] <= w.rng: return None
    dk = np.hypot(w.ox - w.xy[k, 0], w.oy - w.xy[k, 1])
    ok = w._ok() & (w.steps >= 1) & (w.steps <= 4) & (dk < w.d[k] - 0.5)
    hid = w.bush.copy()
    for r, c in zip(*np.nonzero(ok & ~hid)): hid[r, c] = w.blocked(w.ox[r, c], w.oy[r, c], *w.xy[k])
    ok &= hid
    if not ok.any(): return None
    why = "%s %.0f tiles outranges me: approaching through cover" % (_name(w, k), w.d[k])
    pk = w.tile_pick(ok, w.steps + 0.5 * dk)
    return _hold_all(why, move=_mv(pk)) if w.sup else go_to(pk, why)


@rule("close_corner_hold")
def close_corner_hold(w, P):
    # behind a wall corner / in a bush, the nearest enemy just outside my range + 1 -> hold
    k = w.nearest()
    if not _mine(w) or k is None or not (w.inbush or w.wall[k]) or not (w.rng < w.d[k] <= w.rng + P.v("close_corner_hold", "1")): return None
    return hold("%s %.0f tiles at the corner: holding" % (_name(w, k), w.d[k]), move=("stay",))


@rule("close_hold_point_blank")
def close_hold_point_blank(w, P):
    # a close-range class (range <= 4 tiles), the nearest enemy in range -> stay within 0.5-1 x range, fire point-blank
    k = w.nearest()
    if not _mine(w) or w.rng > P.v("close_hold_point_blank", "4") or k is None or w.d[k] > w.rng: return None
    lo = P.v("close_hold_point_blank", "0.5") * w.rng                  # up to 1 x range: in range already
    mv = ("stay",) if w.d[k] >= lo else _mv(w.band(k, lo, w.rng))
    why = "%s %.0f tiles: staying on top of it" % (_name(w, k), w.d[k])
    return fire(k, why, move=mv) if w.bars >= 1 and (w.los(k) or w.thrower) else Dec(why, move=mv)


@rule("close_no_chase")
def close_no_chase(w, P):
    # a target retreating: > 4 tiles beyond my range for > 2 s, or toward another enemy's reach, not a finish in my dash -> stop
    k = w.target; st = w.mem.state
    if not _mine(w) or k is None or w.speed(k) < 0.5 or float(np.dot(w.vel[k], w.xy[k])) <= 0:
        st.pop("close_no_chase", None); return None
    if w.ehp[k] < 0.25 and w.d[k] <= max(w.rng, w.srng if (_dash(w) and w.sup) else 0.0): return None   # 0.25: a finish
    far = w.d[k] > w.rng + P.v("close_no_chase", "4")
    t0 = st.setdefault("close_no_chase", w.t) if far else st.pop("close_no_chase", None)
    j = [int(o) for o in w.foes if o != k and _dxy(w, o, k) <= w.reach[o]]
    if not j and not (far and t0 is not None and w.t - t0 >= P.v("close_no_chase", "2")): return None
    why = ("%s retreating toward %s" % (_name(w, k), _name(w, j[0]))) if j else ("%s running %.0f tiles" % (_name(w, k), w.d[k]))
    return go_to(w.bush_near(4) or w.cover([k]), why + ": not chasing") or stay(why + ": not chasing")


# ------------------------------------------------------------------ bushes, boxes, cubes, gas
@rule("close_bush_ambush_box")
def close_bush_ambush_box(w, P):
    # showdown, no enemy in view, a box with a bush within 3 tiles of it, hp >= 0.5 -> hide in that bush
    if not _mine(w) or len(w.foes) or not len(w.boxes) or w.hp < P.frac("close_bush_ambush_box", "0.5"): return None
    r = P.v("close_bush_ambush_box", "3"); ok = np.zeros_like(w.bush)
    for b in w.boxes: ok |= np.hypot(w.ox - w.xy[b, 0], w.oy - w.xy[b, 1]) <= r
    ok &= w.bush & w._ok()
    if not ok.any(): return None
    from realgame.planner import _C
    if ok[_C, _C]: return stay("in the bush by the box: waiting for someone to open it")
    return go_to(w.reach_pick(ok), "bush by the box: waiting for someone to open it")


@rule("close_bush_wary")
def close_bush_wary(w, P):
    # close-range, my path crosses a bush within 2 tiles not checked in the last 8 s -> shoot into it first
    if not _mine(w) or w.inbush or w.bars < 1 or w.mem.since("close_bush_wary") < P.v("close_bush_wary", "8"): return None
    v = w.myvel if np.hypot(*w.myvel) > 0.3 else (w.xy[w.target] if w.target is not None else
         (w.xy[min(w.boxes, key=lambda j: w.d[j])] if len(w.boxes) else None))   # heading: my velocity, else target / box
    if v is None: return None
    v = np.asarray(v, float) / max(np.hypot(*v), 1e-6)
    ok = w.bush & (w.td <= P.v("close_bush_wary", "2")) & ((w.ox * v[0] + w.oy * v[1]) > 0.3 * w.td)
    if not ok.any(): return None
    pk = w.tile_pick(ok, w.td)
    if math.hypot(*pk) > w.rng: return None
    w.mem.mark("close_bush_wary")
    return fire(pk, "unchecked bush %.0f tiles ahead: checking before walking in" % math.hypot(*pk))


@rule("close_cube_lead")
def close_cube_lead(w, P):
    # showdown, hp >= 0.6: cubes >= enemy's + 2 (unknown: >= 3 early) -> hunt it; a deficit of >= 2 -> avoid it
    if not _mine(w) or not len(w.foes) or w.hp < P.frac("close_cube_lead", "0.6"): return None
    k = w.nearest(); known = w.e[k, O.CUB + 1] > 0.5
    early = len(w.boxes) > 0 or w.left >= O.LEFT0.get(w.team, 10) - 1e-3
    if (known and w.cubes >= w.ecubes[k] + P.v("close_cube_lead", "2", 0)) or (not known and early and w.cubes >= P.v("close_cube_lead", "3")):
        return aim_at(k, "%.0f cubes vs %s: hunting" % (w.cubes, ("%.0f" % w.ecubes[k]) if known else "?"), move=_mv(w.toward(k, 0.8)))
    if known and w.ecubes[k] >= w.cubes + P.v("close_cube_lead", "2", 1):
        return hold("%.0f cubes vs %.0f: avoiding %s" % (w.cubes, w.ecubes[k], _name(w, k)), move=_mv(w.flee([k])))
    return None


@rule("close_third_party_close")
def close_third_party_close(w, P):
    # showdown, two enemies fighting (within 4 tiles of each other), one < 0.4 -> to my dash range of the weaker, then engage
    if not _mine(w): return None
    weak = [int(k) for k in w.foes if w.ehp[k] < P.frac("close_third_party_close", "0.4") and _others_near(w, k, 4.0)]   # 4: the fight test
    if not weak: return None
    k = min(weak, key=lambda j: w.ehp[j]); r = max(w.rng, w.srng if (_dash(w) and w.sup) else 0.0)
    mv = None if w.d[k] <= r else _mv(w.band(k, 0.8 * r, r))          # 0.8-1 x reach: under it, not further in
    return aim_at(k, "two fighting, %s at %.0f%%: closing in" % (_name(w, k), 100 * w.ehp[k]), move=mv)


@rule("close_gas_cutoff")
def close_gas_cutoff(w, P):
    # showdown, the gas closing, enemies on the gas side of me -> hold a bush on the inner side across their path
    if not _mine(w) or not w.poison.any() or w.gas_d > 8.0 or not len(w.foes): return None   # 8 tiles: rotate's case
    gd = w.dist_to(w.poison)
    side = [int(k) for k in w.foes if w.d[k] > w.rng and float(gd[w._cell(*w.xy[k])] if all(0 <= i < gd.shape[0] for i in w._cell(*w.xy[k])) else 0.0) < w.gas_d - 1.0]
    if not side: return None
    k = min(side, key=lambda j: w.d[j]); why = "gas pushing %s my way: waiting across its path" % _name(w, k)
    if w.inbush: return hold(why, move=("stay",))
    ok = w.bush & w._ok() & (gd >= w.gas_d) & (w.steps <= 5)
    return hold(why, move=_mv(w.reach_pick(ok)) if ok.any() else ("stay",))


@rule("tank_frontline")
def tank_frontline(w, P):
    # team mode, a tank, a mate within 6 tiles -> stand 1-3 tiles ahead of it toward the enemies; step between if one moves on it
    if w.team < 2 or w.cls != "tank" or not len(w.foes): return None
    ms = w.mates_near(P.v("tank_frontline", "6"))
    if not ms: return None
    m = min(ms, key=lambda j: w.d[j]); k = min(w.foes, key=lambda j: _dxy(w, j, m))
    u = w.xy[k] - w.xy[m]; dm = max(np.hypot(*u), 1e-6); u = u / dm
    on_mate = float(np.dot(w.vel[k], -u)) > 0.5                       # moving on my mate
    t = 0.5 * (w.xy[k] + w.xy[m]) if on_mate else w.xy[m] + u * min(P.v("tank_frontline", "1") + 1.0, dm)   # 2 tiles: mid of 1-3
    if math.hypot(*t) < 0.5: return stay("in front of my mate")
    return go(t[0], t[1], "mate %.0f tiles, %s %s: stepping in front" % (w.d[m], _name(w, k), "on it" if on_mate else "ahead"))


SKIPPED = {
    "close_punish_empty": "needs NEW:enemy_ammo (shots cannot be attributed to one enemy in the observation)",
    "close_punish_spent_tool": "needs NEW:enemy_super_used (acts only after the enemy used its tool)",
    "close_counter_my_counter": "needs the counter_table of enemy_supers_matchups, which is not in bsrl-sim",
}

CHECKS = [
    dict(rule="close_reset_outnumbered", me="Bull", scene=dict(foes=[((3, 0), 1.0, "Colt"), ((4, 2), 1.0, "Shelly")]), expect="move"),
    dict(rule="close_reset_outnumbered", me="Bull", scene=dict(foes=[((3, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="close_super_escape", me="Bull", scene=dict(hp=0.3, sup=True, foes=[((3, 0), 1.0, "Colt")]), expect="fire"),
    dict(rule="close_super_escape", me="Bull", scene=dict(hp=0.8, sup=True, foes=[((3, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="close_engage_gate", me="Bull", scene=dict(foes=[((9, 0), 1.0, "Piper")]), expect="move"),
    dict(rule="close_engage_gate", me="Bull", scene=dict(sup=True, foes=[((9, 0), 0.3, "Piper")]), expect="none"),
    dict(rule="close_respect_counter", me="Mortis", scene=dict(foes=[((6, 0), 1.0, "Shelly")]), expect="move"),
    dict(rule="close_respect_counter", me="Mortis", scene=dict(foes=[((6, 0), 1.0, "Piper")]), expect="none"),
    dict(rule="tank_avoid_antitank", me="Bull", scene=dict(foes=[((5, 0), 1.0, "Shelly")]), expect="move"),
    dict(rule="tank_avoid_antitank", me="Bull", scene=dict(foes=[((5, 0), 1.0, "Shelly"), ((8, 0), 1.0, "Piper")]), expect="target"),
    dict(rule="tank_engage_with_followup", me="Bull", scene=dict(team=2, sup=True, mates=[((-6, 0), 1.0, None)], foes=[((8, 0), 1.0, "Colt")]), expect="fire"),
    dict(rule="tank_engage_with_followup", me="Bull", scene=dict(team=2, sup=True, mates=[((7, 2), 1.0, None)], foes=[((8, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="assassin_target_pick", me="Mortis", scene=dict(foes=[((3, 0), 1.0, "Bull"), ((8, 3), 0.7, "Piper")]), expect="target"),
    dict(rule="assassin_victim_class", me="Mortis", scene=dict(foes=[((3, 0), 1.0, "Bull"), ((7, 4), 1.0, "Dynamike")]), expect="target"),
    dict(rule="assassin_victim_class", me="Mortis", scene=dict(foes=[((3, 0), 1.0, "Bull"), ((7, 4), 1.0, "Dynamike"), ((8, 5), 1.0, "Rosa")]), expect="none"),
    dict(rule="assassin_isolated_only", me="Mortis", scene=dict(foes=[((7, 0), 1.0, "Piper"), ((8, 1), 1.0, "Bull")]), expect="move"),
    dict(rule="assassin_hit_and_leave", me="Mortis", scene=dict(ammo=0.0, foes=[((3, 0), 1.0, "Colt")]), expect="move"),
    dict(rule="assassin_hit_and_leave", me="Mortis", scene=dict(ammo=1.0, foes=[((3, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="assassin_wait_opening", me="Mortis", scene=dict(foes=[((8, 0), 1.0, "Colt")]), expect="move"),
    dict(rule="assassin_flank", me="Mortis", scene=dict(team=2, mates=[((0, 4), 1.0, None)], foes=[((0, -4), 1.0, "Colt")]), expect="move"),
    dict(rule="close_approach_cover", me="Bull", scene=dict(foes=[((9, 0), 1.0, "Piper")], grid=dict(bush=[(2, -1, 3, 1)])), expect="move"),
    dict(rule="close_approach_cover", me="Bull", scene=dict(foes=[((9, 0), 1.0, "Rosa")], grid=dict(bush=[(2, -1, 3, 1)])), expect="none"),
    dict(rule="close_corner_hold", me="Mortis", scene=dict(inbush=True, foes=[((3.3, 0), 1.0, "Colt")]), expect="hold"),
    dict(rule="close_hold_point_blank", me="Mortis", scene=dict(foes=[((2, 0), 1.0, "Colt")]), expect="fire"),
    dict(rule="close_hold_point_blank", me="Mortis", scene=dict(foes=[((6, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="close_no_chase", me="Bull", scene=dict(foes=[((6, 0), 1.0, "Colt"), ((9, 2), 1.0, "Piper")], vel={0: (3, 0)}), expect="move"),
    dict(rule="close_bush_ambush_box", me="Bull", scene=dict(boxes=[(5, 0)], grid=dict(bush=[(5, 2, 6, 3)])), expect="move"),
    dict(rule="close_bush_ambush_box", me="Bull", scene=dict(boxes=[(5, 0)], foes=[((8, 0), 1.0, "Colt")], grid=dict(bush=[(5, 2, 6, 3)])), expect="none"),
    dict(rule="close_bush_wary", me="Bull", scene=dict(boxes=[(6, 0)], grid=dict(bush=[(2, -1, 3, 1)])), expect="fire"),
    dict(rule="close_cube_lead", me="Bull", scene=dict(mycubes=4, foes=[((8, 0), 1.0, "Piper")]), expect="target"),
    dict(rule="close_cube_lead", me="Bull", scene=dict(mycubes=1, foes=[((8, 0), 1.0, "Piper")]), expect="none"),
    dict(rule="close_third_party_close", me="Bull", scene=dict(foes=[((9, 0), 0.3, "Colt"), ((10, 2), 0.8, "Shelly")]), expect="target"),
    dict(rule="close_gas_cutoff", me="Bull", scene=dict(foes=[((-5, 4), 1.0, "Colt")], grid=dict(poison=[(-12, -12, -6, 12)], bush=[(2, 0, 3, 1)])), expect="hold"),
    dict(rule="tank_frontline", me="Bull", scene=dict(team=2, mates=[((-3, 0), 1.0, None)], foes=[((7, 0), 1.0, "Colt")]), expect="move"),
]
