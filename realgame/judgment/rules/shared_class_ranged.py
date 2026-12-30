"""Shared class rules for the ranged classes (docs judgment/shared/class_ranged.md): S = marksmen (class marksman), T =
artillery / throwers (class artillery or a lobbed main attack), R = ranged damage dealers (class damage_dealer, not
lobbing, range >= 7.5 tiles). Every rule tests the class itself; numbers come from P (the rule text's own numbers)."""
import functools, math
import numpy as np
from realgame.judgment.core import rule, go, go_to, stay, hold, fire, sup, Dec, aim_at, JUKE_HIGH, ATTACK, SUPER
from realgame.judgment import core as C


# ------------------------------------------------------------------ helpers
def _S(w): return w.cls == "marksman"
def _T(w): return w.cls == "artillery" or w.thrower
def _R(w): return w.cls == "damage_dealer" and not w.thrower and w.rng >= 7.5   # "range >= ~7.5 tiles" (scope)
def _STR(w): return _S(w) or _T(w) or _R(w)


def _diver(w, k):
    """the docs' diver: the planner's diver (melee, <= 5.5 tiles or a dash super) or class tank / assassin"""
    return bool(w.diver(k) or w.eclass(k) in ("assassin", "tank"))


def _dreach(w, k):
    """dive reach: the planner's (range, dash super) or, for a tank / assassin, its super range too (Mortis, Edgar jumps)"""
    if not w.known[k]: return float(w.reach[k])
    return max(w.dive(k), float(w.reach[k])) if w.eclass(k) in ("assassin", "tank") else w.dive(k)


def _closing(w, k):
    """tiles / s enemy row k moves toward me (negative: away)"""
    d = max(float(w.d[k]), 1e-3)
    return -float(w.vel[k][0] * w.xy[k][0] + w.vel[k][1] * w.xy[k][1]) / d


def _shoot_ok(w, k):
    return k is not None and w.bars >= 1 - 1e-3 and w.d[k] <= w.rng and (w.los(k) or w.thrower)


@functools.lru_cache(None)
def _facts(me):
    from realgame import roles
    try: return roles.facts(me)
    except Exception: return {}


def _tiles(w, test, max_steps=6):
    """the nearest reachable non-gas tile <= max_steps away for which test(x, y) holds -> (dx, dy) | None"""
    ok = w.walk & np.isfinite(w.steps) & (w.steps <= max_steps) & (w.dist_to(w.poison) >= 1.0)
    for r, c in sorted(zip(*np.nonzero(ok)), key=lambda rc: w.steps[rc]):
        x, y = float(w.ox[r, c]), float(w.oy[r, c])
        if test(x, y): return x, y
    return None


def _stand_ok(w, P, k):
    """ranged_stand_vs_spent_diver's when (also lifts ranged_dive_backoff for that diver)"""
    if w.d[k] > P.v("ranged_stand_vs_spent_diver", "4") or w.bars < P.v("ranged_stand_vs_spent_diver", "2") - 1e-3: return False
    if not (w.ehp[k] < P.v("ranged_stand_vs_spent_diver", "0.4")): return False   # super-spent branch: no enemy super perception
    return not any(j != k and w.d[j] <= P.v("ranged_stand_vs_spent_diver", "6") for j in w.foes)


# ------------------------------------------------------------------ P0
@rule("ranged_dive_backoff")
def ranged_dive_backoff(w, P):
    # S / T; a diver within its dive reach + 3, not a finish -> back off to >= reach + 2, toward a mate when one is in view
    if not (_S(w) or _T(w)): return None
    ks = [int(k) for k in w.foes if _diver(w, k) and w.d[k] <= _dreach(w, k) + P.v("ranged_dive_backoff", "3")
          and not w.finish(k) and not _stand_ok(w, P, k)]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j] - _dreach(w, j))
    want = _dreach(w, k) + P.v("ranged_dive_backoff", "2")
    who = w.ename(k) or "diver"
    if len(w.mates):
        m = w.nearest(w.mates); mx, my = w.xy[m]; kx, ky = w.xy[k]
        if math.hypot(mx - kx, my - ky) > w.d[k]:                    # the mate is on my far side: run to it
            pk = w.band(int(m), 0.0, 2.0)
            if pk is not None: return go_to(pk, "%s %.0f tiles: backing up early toward my mate" % (who, w.d[k]))
    pk = w.flee(ks, 1.0, max(2.0, want - w.d[k] + 1.0))   # a jumper ignores walls: flee picks by straight distance
    return go_to(pk, "%s %.0f tiles: backing up early before the dive" % (who, w.d[k]))


@rule("sd_wall_escape_third_party")
def sd_wall_escape_third_party(w, P):
    # 2+ enemies within their reach of me (or a new one shows while I trade), hp < 0.7 -> break line of sight behind a wall
    if w.hp >= P.v("sd_wall_escape_third_party", "0.7"): return None
    near = [int(k) for k in w.foes if w.d[k] <= w.reach[k]]
    st = w.mem.state.setdefault("sd_wall_escape_third_party", {})
    n_prev = st.get("n", len(w.foes)); st["n"] = len(w.foes)
    trading = w.mem.t - max(w.mem.last_fire.values(), default=-99.0) < 2.0     # fired within ~2 s: trading (no number in the text)
    if len(near) < P.v("sd_wall_escape_third_party", "2") and not (trading and len(w.foes) > n_prev and len(w.foes) >= 2): return None
    ks = near if len(near) >= 2 else [int(k) for k in w.foes]
    pk = w.cover(ks, 4) or w.flee(ks, 1.0, 5.0)
    return go_to(pk, "%d enemies on me at %.0f %%: breaking line of sight" % (len(ks), 100 * w.hp))


@rule("ranged_lowhp_to_mate")
def ranged_lowhp_to_mate(w, P):
    # low_hp case (planner's threshold) with a mate in view -> retreat toward the mate so a chaser runs into it
    if not (_STR(w) and len(w.mates) and len(w.foes)) or w.hp >= 0.35: return None   # planner low_hp: hp < 0.35
    m = w.nearest(w.mates); k = w.nearest()
    if w.d[k] > 1.2 * w.reach[k] + 2: return None                                   # nobody chasing (planner: 1.2 x reach)
    return go_to(w.band(int(m), 0.0, 2.0), "hp %.0f %%, %s chasing: retreating to my mate" % (100 * w.hp, w.ename(k) or "enemy"))


# ------------------------------------------------------------------ P1
@rule("ranged_hold_dive_ammo")
def ranged_hold_dive_ammo(w, P):
    # S/T/R; a diver within 10 tiles; target no finish -> keep 2 bars vs an assassin, 1 bar vs other divers
    if not (_S(w) or _T(w) or _R(w)): return None
    ks = [int(k) for k in w.foes if _diver(w, k) and w.d[k] <= P.v("ranged_hold_dive_ammo", "10")]
    t = w.target
    if not ks or (t is not None and w.finish(t)): return None
    ass = any(w.eclass(k) == "assassin" for k in ks)
    keep = P.v("ranged_hold_dive_ammo", "2") if ass else P.v("ranged_hold_dive_ammo", "1")
    if w.bars - 1.0 >= keep - 1e-3: return None                                    # a spare bar: chip
    k = min(ks, key=lambda j: w.d[j])
    return hold("%s %.0f tiles: keeping %d bar%s for the dive" % (w.ename(k) or "diver", w.d[k], keep, "s" if keep > 1 else ""))


_CC = ("Gale", "Gene", "Tara", "Lou", "Spike", "Charlie", "Bo", "Shelly", "Emz", "Frank", "Otis")   # super knocks back / pulls / stuns / slows (stand-in for NEW:own_cc_kind)


@rule("ranged_cc_on_commit")
def ranged_cc_on_commit(w, P):
    # my super (or a knockback gadget) is crowd control; a diver closing inside its dive reach -> fire it now
    cc_sup = w.sup and (w.live in _CC or _facts(w.me).get("spull"))
    cc_gad = w.gad and w.gadget_is("Auto Aimer", "Slow", "Stun", "Knockback")
    if not _STR(w) or not (cc_sup or cc_gad): return None
    ks = [int(k) for k in w.foes if _diver(w, k) and w.d[k] <= _dreach(w, k) and _closing(w, k) > 0.5]   # 0.5 tiles/s: moving in
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j]); why = "%s committing from %.0f tiles: crowd control now" % (w.ename(k) or "diver", w.d[k])
    if cc_sup and w.d[k] <= max(w.srng, 2.0): return sup(k, why)
    if cc_gad: return Dec(why, fire=(C.GADGET, k, None))
    return None


# ------------------------------------------------------------------ P2
@rule("ranged_stand_vs_spent_diver")
def ranged_stand_vs_spent_diver(w, P):
    # one diver within 4 tiles, >= 2 bars, it below 40 %, no 2nd enemy within 6 -> stand and fire everything at it
    if not _STR(w): return None
    ks = [int(k) for k in w.foes if _diver(w, k) and _stand_ok(w, P, k)]
    if not ks: return None
    k = ks[0]; why = "%s %.0f tiles at %.0f %%: standing to fight" % (w.ename(k) or "diver", w.d[k], 100 * w.ehp[k])
    return Dec(why, move=("stay",), target=k, fire=(ATTACK, k, None) if _shoot_ok(w, k) else None)


def _area_super(w):
    f = _facts(w.me)
    if not f: return None
    if f.get("slob") and not f.get("ssum") and f.get("sdmg", 0) > 0: return "area"
    if f.get("sbul", 0) >= 3 or w.live in ("Colt", "Rico", "Bea", "Belle", "Mandy", "Piper", "Pierce", "Brock"): return "line"
    return None


@rule("ranged_group_super")
def ranged_group_super(w, P):
    # area / piercing super; 2+ enemies inside its area or line -> super now
    kind = _area_super(w)
    if not (w.sup and kind and _STR(w)) or len(w.foes) < P.v("ranged_group_super", "2"): return None
    rr = w.srng if w.srng > 0 else w.rng
    for k in w.foes:
        if w.d[k] > rr or not (w.los(k) or kind == "area"): continue
        x, y = w.xy[k]
        if kind == "area": n = sum(1 for j in w.foes if math.hypot(w.xy[j][0] - x, w.xy[j][1] - y) <= 2.0)   # ~2 tiles blast radius
        else:
            ux, uy = x / max(w.d[k], 1e-3), y / max(w.d[k], 1e-3)
            n = sum(1 for j in w.foes if 0 < w.xy[j][0] * ux + w.xy[j][1] * uy <= rr and abs(w.xy[j][0] * uy - w.xy[j][1] * ux) <= 1.0)  # 1 tile line width
        if n >= P.v("ranged_group_super", "2"): return sup(int(k), "%d enemies in the %s %.0f tiles off: super" % (n, kind, w.d[k]))
    return None


# ------------------------------------------------------------------ P3
@rule("sniper_band")
def sniper_band(w, P):
    # S; target in range -> hold 0.8-1.0 x range (Piper 8.5-10); approaching -> fire at medium range now
    k = w.target
    if not _S(w) or k is None or w.d[k] > w.rng: return None
    if _closing(w, k) > 1.0 and _shoot_ok(w, k):                                     # > 1 tile/s toward me: approaching
        return fire(k, "%s %.0f tiles closing: shooting now, not waiting at max" % (w.ename(k) or "enemy", w.d[k]))
    lo = P.v("sniper_band", "8.5") if w.live == "Piper" else P.v("sniper_band", "0.8") * w.rng
    hi = w.rng                                                                       # band top 1.0 x range
    if lo <= w.d[k] <= hi: return stay("in the sniper band %.0f tiles" % w.d[k])
    return go_to(w.band(k, lo, hi, los=True), "holding %.1f-%.1f tiles from %s" % (lo, hi, w.ename(k) or "the target"))


@rule("sniper_lane")
def sniper_lane(w, P):
    # S / R; flanked from a second angle (2 enemies in LOS > 60 deg apart) -> a new lane: LOS to the target, a wall to the flanker
    k = w.target
    if not (_S(w) or _R(w)) or k is None or not w.los(k): return None
    a0 = math.atan2(w.xy[k][1], w.xy[k][0])
    fl = [int(j) for j in w.foes if j != k and w.los(j) and w.d[j] <= w.reach[j] + 2
          and abs((math.atan2(w.xy[j][1], w.xy[j][0]) - a0 + math.pi) % (2 * math.pi) - math.pi) > math.radians(60)]
    if not fl: return None
    j = fl[0]; (kx, ky), (jx, jy) = w.xy[k], w.xy[j]
    pk = _tiles(w, lambda x, y: not w.blocked(x, y, kx, ky) and w.blocked(x, y, jx, jy)
                and math.hypot(kx - x, ky - y) <= w.rng, P.v("sniper_lane", "2") + 3)   # wall within 2 tiles of the new spot, walk <= 5
    return go_to(pk, "flanked by %s: moving to a new lane" % (w.ename(j) or "enemy"))


@rule("ranged_peek_rhythm")
def ranged_peek_rhythm(w, P):
    # S/T/R with cover within 2 tiles, enemy in range -> step out, 1-2 shots, step back to reload
    k = w.target
    if not (_S(w) or _T(w) or _R(w)) or k is None or w.d[k] > w.rng + 1: return None
    cv = w.cover([k], P.v("ranged_peek_rhythm", "2"))
    if cv is None: return None
    if w.los(k) and (w.bars < P.v("ranged_peek_rhythm", "1") - 1e-3 or w.bars <= w.max_bars - 2 + 1e-3):   # 2 shots fired (top of "1-2")
        return go_to(cv, "shots out: back behind cover to reload")
    if not w.los(k) and w.bars >= w.max_bars - 1e-3:
        return go_to(w.band(k, 0.7 * w.rng, w.rng, los=True), "reloaded: peeking out")   # 0.7 x range: inside the shot
    return None


@rule("ranged_tank_chip")
def ranged_tank_chip(w, P):
    # a tank approaching, beyond its range + 1, within my range -> fire on cooldown while backpedalling to 0.9 x range
    if not _STR(w): return None
    ks = [int(k) for k in w.foes if w.eclass(k) == "tank" and _closing(w, k) > 0.3   # 0.3 tiles/s: approaching
          and w.erng[k] + P.v("ranged_tank_chip", "1") < w.d[k] <= w.rng]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j]); keep = P.v("ranged_tank_chip", "0.9") * w.rng
    mv = w.band(k, keep, w.rng) if w.d[k] < keep else None
    why = "%s %.0f tiles at %.0f %%: chipping while backing off" % (w.ename(k) or "tank", w.d[k], 100 * w.ehp[k])
    return Dec(why, move=("to",) + tuple(mv) if mv else None, fire=(ATTACK, k, None) if _shoot_ok(w, k) else None, target=k)


@rule("sniper_vs_thrower_wall")
def sniper_vs_thrower_wall(w, P):
    # S / R; a known thrower within its range + 1 behind a wall -> an angle with LOS from >= 0.8 x range, else leave its range
    if not (_S(w) or _R(w)): return None
    ks = [int(k) for k in w.foes if w.known[k] and (w.thrown[k] or w.eclass(k) == "artillery") and not w.los(k)
          and w.d[k] <= w.erng[k] + P.v("sniper_vs_thrower_wall", "1")]
    if not ks: return None
    k = ks[0]; kx, ky = w.xy[k]; lo = P.v("sniper_vs_thrower_wall", "0.8") * w.rng
    pk = _tiles(w, lambda x, y: lo <= math.hypot(kx - x, ky - y) <= w.rng and not w.blocked(x, y, kx, ky), 5)
    if pk is not None: return go_to(pk, "%s behind a wall: moving for an angle" % (w.ename(k) or "thrower"))
    return go_to(w.flee([k], 1.0, 5.0), "%s behind a wall: leaving its range" % (w.ename(k) or "thrower"))


@rule("thrower_wall_pocket")
def thrower_wall_pocket(w, P):
    # T; an enemy in or near my range -> stand at 0.7-1.0 x range with a wall between, move along it
    k = w.target
    if not _T(w) or k is None or w.d[k] > w.rng + 2: return None                   # "near": 2 tiles past my range
    lo = P.v("thrower_wall_pocket", "0.7") * w.rng; kx, ky = w.xy[k]
    if lo <= w.d[k] <= w.rng and not w.los(k): return stay("lobbing from behind the wall")
    pk = _tiles(w, lambda x, y: lo <= math.hypot(kx - x, ky - y) <= w.rng and w.blocked(x, y, kx, ky), 6)
    return go_to(pk, "%s %.0f tiles: to the wall pocket" % (w.ename(k) or "enemy", w.d[k]))


@rule("thrower_open_retreat")
def thrower_open_retreat(w, P):
    # T; an S / R enemy in LOS with no wall between, or a diver within its reach + 2 -> to the nearest wall pocket
    if not _T(w): return None
    ks = [int(k) for k in w.foes if (w.los(k) and (w.eclass(k) == "marksman" or (w.eclass(k) == "damage_dealer" and w.erng[k] >= 7.5)))
          or (_diver(w, k) and w.d[k] <= _dreach(w, k) + P.v("thrower_open_retreat", "2"))]
    if not ks: return None
    return go_to(w.cover(ks, 5), "%s in the open: back to a wall pocket" % (w.ename(ks[0]) or "enemy"))


@rule("thrower_lead_zone")
def thrower_lead_zone(w, P):
    # T; a moving target entering range + 1 -> throw first at its predicted spot even if a miss
    k = w.target
    if not _T(w) or k is None or w.bars < 1 - 1e-3 or w.speed(k) < 0.5: return None   # 0.5 tiles/s: moving
    if not (w.rng < w.d[k] <= w.rng + P.v("thrower_lead_zone", "1")): return None
    tf = w.d[k] / 8.0 + 0.3                                                           # ~8 tiles/s lob flight + fuse (no number in text)
    x, y = w.xy[k] + w.vel[k] * tf; dd = math.hypot(x, y)
    if dd > w.rng: x, y = x * w.rng / dd, y * w.rng / dd
    return fire((float(x), float(y)), "%s entering range: lobbing ahead on its path" % (w.ename(k) or "enemy"), dist=1.0)


@rule("ranged_target_pick")
def ranged_target_pick(w, P):
    # S/R/T, several enemies -> finish; overextended (no ally within 5); LOS + low juke; out-ranges me; closest
    if not (_S(w) or _T(w) or _R(w)) or len(w.foes) < 2: return None
    ks = [int(k) for k in w.foes if not ((_S(w) or _R(w)) and (w.thrown[k] and not w.los(k)))]
    if not ks: return None
    inr = [k for k in ks if w.d[k] <= w.rng and (w.los(k) or w.thrower)]
    fin = [k for k in inr if w.finish(k)]
    if fin: return aim_at(min(fin, key=lambda j: w.ehp[j]), "finishing in range")
    r5 = P.v("ranged_target_pick", "5")
    ovx = [k for k in inr if not any(j != k and math.hypot(*(w.xy[j] - w.xy[k])) <= r5 for j in w.foes)]
    if ovx: return aim_at(min(ovx, key=lambda j: w.d[j]), "%s alone: shooting the overextended one" % (w.ename(ovx[0]) or "enemy"))
    lj = [k for k in inr if w.los(k) and w.juke(k) < JUKE_HIGH]
    if lj: return aim_at(min(lj, key=lambda j: w.ehp[j]), "steady target in LOS")
    out = [k for k in ks if w.known[k] and w.erng[k] > w.rng]
    if out: return aim_at(min(out, key=lambda j: w.d[j]), "%s out-ranges me" % (w.ename(out[0]) or "enemy"))
    return aim_at(min(ks, key=lambda j: w.d[j]), "closest enemy")


@rule("sniper_pressure_zone")
def sniper_pressure_zone(w, P):
    # S, target in range, >= 2 bars -> hold the band; don't chase a retreating non-finish out of it
    k = w.target
    if not _S(w) or k is None or w.d[k] > w.rng or w.bars < P.v("sniper_pressure_zone", "2") - 1e-3: return None
    if w.finish(k) or _closing(w, k) > -1.0: return None                             # retreating > 1 tile/s
    return stay("%s backing off at %.0f tiles: holding the pressure zone" % (w.ename(k) or "enemy", w.d[k]))


@rule("sniper_bush_pressure")
def sniper_bush_pressure(w, P):
    # S; a bush within 2 tiles of my lane, target in range -> shoot from the bush
    k = w.target
    if not _S(w) or w.inbush or k is None or w.d[k] > w.rng: return None
    pk = w.bush_near(P.v("sniper_bush_pressure", "2"))
    if pk is None or math.hypot(w.xy[k][0] - pk[0], w.xy[k][1] - pk[1]) > w.rng: return None
    return go_to(pk, "bush beside my lane: shooting from the bush")


@rule("sniper_max_range_bonus")
def sniper_max_range_bonus(w, P):
    # Brock / Piper; target in range but short of max -> back to max range (Brock splash, Piper damage)
    k = w.target
    if w.live not in ("Brock", "Piper") or k is None or w.d[k] > w.rng or _closing(w, k) > 1.0: return None
    if w.d[k] >= w.rng - 1.0: return None                                            # within 1 tile of max: there
    return go_to(w.band(k, w.rng - 1.0, w.rng, los=True), "%s: backing to max range for the bonus" % w.live)


# ------------------------------------------------------------------ P4
def _built(w):
    blk = C._BLOCK[w.g] | w.bush
    return float(blk.mean())                                                         # the 25 x 25 grid in view


@rule("ranged_map_type")
def ranged_map_type(w, P):
    # open (< 15 % wall + bush): S/R fight at R < 1.0 from the max band, T plays back; closed (> 35 %): S/R farther, T to pockets
    k = w.target
    if k is None or not (_S(w) or _T(w) or _R(w)): return None
    sh = _built(w)
    if sh < P.frac("ranged_map_type", "15"):
        if _T(w) or w.R[k] < P.v("ranged_map_type", "1.0"):
            if 0.9 * w.rng <= w.d[k] <= w.rng: return None                           # max band: 0.9-1.0 x range
            return go_to(w.band(k, 0.9 * w.rng, w.rng, los=not w.thrower), "open map: fighting from max range")
    elif sh > P.frac("ranged_map_type", "35"):
        if _T(w): return go_to(w.cover([k], 4), "closed map: to a wall pocket") if w.los(k) else None
        if w.d[k] < 0.9 * w.rng: return go_to(w.band(k, 0.9 * w.rng, w.rng), "closed map: staying farther")
    return None


@rule("sd_ranged_third_party")
def sd_ranged_third_party(w, P):
    # two enemies trading, I am S/R/T -> hit the weaker from my band; leave if one turns on me above 50 %
    if not (_S(w) or _T(w) or _R(w)) or len(w.foes) < 2: return None
    pair = None
    for a in w.foes:
        for b in w.foes:
            if a < b and math.hypot(*(w.xy[a] - w.xy[b])) <= max(w.reach[a], w.reach[b]): pair = (int(a), int(b)); break
        if pair: break
    if pair is None: return None
    for k in pair:
        if _closing(w, k) > 1.0 and w.ehp[k] > P.frac("sd_ranged_third_party", "50"):
            return go_to(w.flee(list(pair), 1.0, 5.0), "%s turned on me: leaving the fight" % (w.ename(k) or "enemy"))
    k = min(pair, key=lambda j: w.ehp[j]); lo = P.v("sd_ranged_third_party", "0.8") * w.rng
    mv = None if lo <= w.d[k] <= w.rng else w.band(k, lo, w.rng, los=not w.thrower)
    return Dec("two fighting: hitting the weak one from the band", target=k, move=("to",) + tuple(mv) if mv else None)


@rule("sd_thrower_hold")
def sd_thrower_hold(w, P):
    # solo; T (or S); no finish in range -> hold a wall pocket, don't roam
    if w.team != 1 or not (_T(w) or _S(w)) or not len(w.foes): return None
    if any(w.finish(k) for k in w.foes): return None
    if all(not w.los(k) for k in w.foes): return stay("solo: holding the wall pocket")
    return go_to(w.cover(None, 5), "solo: to a wall pocket")


@rule("duo_ranged_cover")
def duo_ranged_cover(w, P):
    # team > 1, S/T/R, mate in view -> 2-4 tiles behind the mate, on the far side from the enemies
    if w.team <= P.v("duo_ranged_cover", "1") or not (_S(w) or _T(w) or _R(w)) or not len(w.mates) or not len(w.foes): return None
    m = w.nearest(w.mates); cx, cy = w.centre(w.foes); mx, my = w.xy[m]
    dx, dy = mx - cx, my - cy; n = max(math.hypot(dx, dy), 1e-3)
    lo, hi = P.v("duo_ranged_cover", "2"), 4.0                                        # "2-4 tiles"
    px, py = mx + dx / n * 0.5 * (lo + hi), my + dy / n * 0.5 * (lo + hi)
    if math.hypot(px, py) <= 1.0: return stay("covering from behind my mate")
    return go_to(w.band((px, py), 0.0, 1.0), "covering %.0f tiles behind my mate" % (0.5 * (lo + hi)))


# ------------------------------------------------------------------ P5
@rule("ranged_bush_check")
def ranged_bush_check(w, P):
    # S/T/R; a remembered enemy in a bush in range, or an unchecked bush within 3 tiles -> shoot it first
    if not (_S(w) or _T(w) or _R(w)) or w.bars < 1 - 1e-3: return None
    rem = [s for s in w.mem.remembered(bush=True) if math.hypot(s["x"], s["y"]) <= w.rng]
    if rem:
        s = rem[0]; w.mem.mark("ranged_bush_check")
        return fire((s["x"], s["y"]), "%s in the bush: checking it" % (s["name"] or "enemy"))
    if len(w.foes) or w.mem.since("ranged_bush_check") < 3.0: return None             # checked within 3 s (no number in text)
    pk = w.tile_pick(w.bush & (w.td <= P.v("ranged_bush_check", "3")), w.td)
    if pk is None: return None
    w.mem.mark("ranged_bush_check")
    return fire(pk, "bush %.0f tiles off: checking it before passing" % math.hypot(*pk))


@rule("sd_ranged_early_edges")
def sd_ranged_early_edges(w, P):
    # many teams left (>= 6), S/T -> farm boxes no enemy is nearer to; skip contested ones
    if not (_S(w) or _T(w)) or w.left < P.v("sd_ranged_early_edges", "6") or not len(w.boxes): return None
    free = [int(b) for b in w.boxes if not any(math.hypot(*(w.xy[k] - w.xy[b])) < w.d[b] for k in w.foes)]
    if not free:
        return Dec("early: every box contested, skipping") if len(w.foes) else None
    b = min(free, key=lambda j: w.d[j])
    return go_to(tuple(w.xy[b]), "early: box %.0f tiles off, nobody nearer" % w.d[b])


SKIPPED = {
    "thrower_keep_own_wall": "needs whether my super breaks walls and where the blast lands vs my cover (no wall-break fact)",
    "team3_ranged_angle": "3v3 only",
    "control_hold_zone": "needs NEW:choke / objective positions",
    "sniper_block_retreat": "needs escape-choke detection (NEW:choke)",
}

_W = [(2, -3, 2, -1)]
CHECKS = [
    dict(rule="ranged_dive_backoff", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Mortis")]), expect="move"),
    dict(rule="ranged_dive_backoff", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Mortis")]), expect="none"),
    dict(rule="sd_wall_escape_third_party", me="Colt", scene=dict(foes=[((5, 0), 1.0, "Shelly"), ((0, -5), 1.0, "Shelly")], hp=0.5), expect="move"),
    dict(rule="sd_wall_escape_third_party", me="Colt", scene=dict(foes=[((5, 0), 1.0, "Shelly"), ((0, -5), 1.0, "Shelly")], hp=0.9), expect="none"),
    dict(rule="ranged_lowhp_to_mate", me="Piper", scene=dict(foes=[((4, 0), 1.0, "Shelly")], mates=[((-4, 0), 1.0, None)], team=2, hp=0.3), expect="move"),
    dict(rule="ranged_hold_dive_ammo", me="Piper", scene=dict(foes=[((8, 0), 1.0, "Mortis")], ammo=0.5), expect="hold"),
    dict(rule="ranged_hold_dive_ammo", me="Piper", scene=dict(foes=[((8, 0), 1.0, "Bull")], ammo=1.0), expect="none"),
    dict(rule="ranged_cc_on_commit", me="Spike", scene=dict(foes=[((3, 0), 1.0, "Bull")], vel={0: (-3, 0)}, sup=True), expect="fire"),
    dict(rule="ranged_cc_on_commit", me="Spike", scene=dict(foes=[((3, 0), 1.0, "Bull")], vel={0: (3, 0)}, sup=True), expect="none"),
    dict(rule="ranged_stand_vs_spent_diver", me="Piper", scene=dict(foes=[((3, 0), 0.35, "Edgar")]), expect="move"),
    dict(rule="ranged_group_super", me="Dynamike", scene=dict(foes=[((5, 0), 1.0, "Colt"), ((5, 1.5), 1.0, "Shelly")], sup=True), expect="fire"),
    dict(rule="ranged_group_super", me="Dynamike", scene=dict(foes=[((5, 0), 1.0, "Colt")], sup=True), expect="none"),
    dict(rule="sniper_band", me="Piper", scene=dict(foes=[((5, 0), 1.0, "Colt")]), expect="move"),
    dict(rule="sniper_band", me="Piper", scene=dict(foes=[((7, 0), 1.0, "Colt")], vel={0: (-3, 0)}), expect="fire"),
    dict(rule="sniper_lane", me="Piper", scene=dict(foes=[((7, 0), 1.0, "Colt"), ((0, 7), 1.0, "Shelly")], grid=dict(wall=[(-4, 2, -2, 3)])), expect="move"),
    dict(rule="ranged_peek_rhythm", me="Colt", scene=dict(foes=[((7, 0), 1.0, "Piper")], ammo=0.3, grid=dict(wall=_W)), expect="move"),
    dict(rule="ranged_tank_chip", me="Colt", scene=dict(foes=[((7, 0), 1.0, "Bull")], vel={0: (-2, 0)}), expect="fire"),
    dict(rule="ranged_tank_chip", me="Colt", scene=dict(foes=[((7, 0), 1.0, "Bull")], vel={0: (2, 0)}), expect="none"),
    dict(rule="sniper_vs_thrower_wall", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Barley", True)], grid=dict(wall=[(3, -1, 3, 1)])), expect="move"),
    dict(rule="thrower_wall_pocket", me="Dynamike", scene=dict(foes=[((6, 0), 1.0, "Colt", True)], grid=dict(wall=[(3, -1, 3, 1)])), expect="move"),
    dict(rule="thrower_open_retreat", me="Barley", scene=dict(foes=[((8, 0), 1.0, "Piper")], grid=dict(wall=[(-2, -1, -2, 1)])), expect="move"),
    dict(rule="thrower_open_retreat", me="Colt", scene=dict(foes=[((8, 0), 1.0, "Piper")], grid=dict(wall=[(-2, -1, -2, 1)])), expect="none"),
    dict(rule="thrower_lead_zone", me="Dynamike", scene=dict(foes=[((8, 0), 1.0, "Colt")], vel={0: (-2, 0)}), expect="fire"),
    dict(rule="ranged_target_pick", me="Piper", scene=dict(foes=[((8, 0), 1.0, "Colt"), ((-6, -6), 1.0, "Shelly"), ((-6, -5), 1.0, "Bull")]), expect="target"),
    dict(rule="ranged_target_pick", me="Piper", scene=dict(foes=[((8, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="sniper_pressure_zone", me="Piper", scene=dict(foes=[((9, 0), 1.0, "Colt")], vel={0: (3, 0)}), expect="move"),
    dict(rule="sniper_bush_pressure", me="Piper", scene=dict(foes=[((8, 0), 1.0, "Colt")], grid=dict(bush=[(1, 0, 2, 1)])), expect="move"),
    dict(rule="sniper_bush_pressure", me="Piper", scene=dict(foes=[((8, 0), 1.0, "Colt")], inbush=True, grid=dict(bush=[(1, 0, 2, 1)])), expect="none"),
    dict(rule="sniper_max_range_bonus", me="Brock", scene=dict(foes=[((5, 0), 1.0, "Colt")]), expect="move"),
    dict(rule="ranged_map_type", me="Piper", scene=dict(foes=[((5, 0), 0.3, "Colt")]), expect="move"),
    dict(rule="sd_ranged_third_party", me="Piper", scene=dict(foes=[((8, 0), 0.4, "Shelly"), ((9, 1), 0.9, "Bull")]), expect="target"),
    dict(rule="sd_thrower_hold", me="Barley", scene=dict(foes=[((8, 0), 1.0, "Colt")], grid=dict(wall=[(-2, -1, -2, 1)])), expect="move"),
    dict(rule="duo_ranged_cover", me="Piper", scene=dict(foes=[((8, 0), 1.0, "Bull")], mates=[((2, 0), 1.0, None)], team=2), expect="move"),
    dict(rule="ranged_bush_check", me="Colt", scene=dict(grid=dict(bush=[(2, 0, 3, 1)])), expect="fire"),
    dict(rule="ranged_bush_check", me="Colt", scene=dict(grid=dict(bush=[(2, 0, 3, 1)])), mem={"timers": {"ranged_bush_check": 1.0}}, expect="none"),
    dict(rule="sd_ranged_early_edges", me="Piper", scene=dict(boxes=[(4, 0)], left=10), expect="move"),
    dict(rule="sd_ranged_early_edges", me="Piper", scene=dict(boxes=[(4, 0)], left=3), expect="none"),
]
