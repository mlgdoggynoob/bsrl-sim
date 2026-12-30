"""Colt judgment rules (bsrl dev/docs/judgment/brawlers/Colt.md, section Rules). Six-bullet volley 9 tiles, Bullet Storm
11 tiles (breaks walls). Super / gadget gates that keep the super take the fire channel with the base attack (or no
fire) so the base super / gadget does not go: core has no "no super" fire value."""
import math
import numpy as np
from realgame.judgment.core import keep, rule, Dec, go, go_to, stay, hold, fire, sup, gadget, JUKE_HIGH, ATTACK, NONE
from realgame import obs_v5 as O
from realgame import planner as PL

CC = ("Shelly", "Gale", "Gene", "Frank")
SNIPERS = ("Piper", "Angelo", "Maisie")
_DESTR = [O.SEG.index(c) for c in ("destructible_wall", "fragile_wall", "destructible")]


def _kit(w, kind, name):
    """my gadget / star is `name` (w.loadout, or a check's mem state "loadout"); False when unknown"""
    lo = w.loadout or w.mem.state.get("loadout") or {}
    return name.lower() in str(lo.get(kind) or "").lower()


def _keep(w, why):
    """keep the super / gadget (core.keep); the main attack still plays"""
    return keep(why)


def _mv(p):
    return None if p is None else ("to", float(p[0]), float(p[1]))


def _destructible(w, k):
    """a destructible wall tile on the line to enemy row k (and no indestructible one)"""
    x, y = w.xy[k]; n = max(int(math.hypot(x, y) * 2) + 1, 2); G = w.g.shape[0]; hit = False
    for f in np.linspace(0, 1, n)[1:-1]:
        r, c = w._cell(x * f, y * f)
        if 0 <= r < G and 0 <= c < G:
            if w.g[r, c] in _DESTR: hit = True
            elif w.g[r, c] == O.SEG.index("indestructible"): return False
    return hit


def _in_line(w, ks, rng, deg=8.0):
    """two of the rows in one line from me within rng (angle <= deg: the volley / storm width at that range)"""
    ks = [k for k in ks if w.d[k] <= rng]
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            a, b = w.xy[ks[i]], w.xy[ks[j]]
            if abs(math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], a @ b))) <= deg: return ks[i] if w.d[ks[i]] > w.d[ks[j]] else ks[j]
    return None


def _purpose(w, P):
    """colt_super_purpose's test -> (enemy row, reason) or None"""
    for k in sorted(w.within(P.v("colt_super_purpose", "11")), key=lambda j: w.d[j]):
        if w.wall[k] or w.on_bush(*w.xy[k]): return int(k), "%s %s %.0f tiles" % (w.ename(k) or "enemy", "behind a wall" if w.wall[k] else "in a bush", w.d[k])
    if len(w.foes) >= P.v("colt_super_purpose", "2"):
        k = _in_line(w, list(w.foes), w.srng)
        if k is not None: return int(k), "two enemies in one line"
    k = w.target
    if k is not None and w.ehp[k] < PL.FINISH and w.d[k] <= w.srng: return int(k), "finish %s" % (w.ename(k) or "enemy")
    return None


# super ready, KNOWN knockback / pull / stun enemy within its reach -> no storm from inside it: step back, volleys
@rule("colt_no_storm_vs_cc")
def colt_no_storm_vs_cc(w, P):
    if not w.sup: return None
    ks = [k for k in w.foes if w.ename(k) in CC and w.d[k] <= w.reach[k]]
    if not ks: return None
    k = w.nearest(ks)
    d = _keep(w, "%s %.0f tiles, its reach: no storm" % (w.ename(k), w.d[k]))
    d.move = _mv(w.band(k, w.reach[k] + 0.5, w.reach[k] + 2.0, los=True))
    return d


# super ready, a destructible wall to an enemy, a close-range mate on the approach within 6 -> keep the storm
@rule("colt_wall_break_mate")
def colt_wall_break_mate(w, P):
    if not w.sup: return None
    for k in w.foes:
        if not _destructible(w, k): continue
        for m in w.mates:
            if w.known[m] and w.erng[m] <= 5.5 and math.hypot(*(w.xy[m] - w.xy[k])) <= P.v("colt_wall_break_mate", "6"):   # close range: <= 5.5 tiles
                return _keep(w, "my mate is going through that wall: keeping the storm")
    return None


# Silver Bullet ready, target only through a destructible wall within 10 -> hold it until 3 bars, then fire through
@rule("colt_silver_hold")
def colt_silver_hold(w, P):
    if not w.gad or not _kit(w, "gadget", "Silver Bullet"): return None
    ks = [k for k in w.within(P.v("colt_silver_hold", "10")) if _destructible(w, k)]
    if not ks: return None
    k = w.nearest(ks)
    if w.bars >= P.v("colt_silver_hold", "3", 1) - 1e-3: return gadget(int(k), "Silver Bullet through the wall at %s" % (w.ename(k) or "enemy"))
    return _keep(w, "%.1f bars: holding Silver Bullet" % w.bars)


# enemy thrower behind a destructible wall within 10, Silver Bullet (or the super) -> break the wall
@rule("colt_thrower_silver")
def colt_thrower_silver(w, P):
    ks = [k for k in w.within(P.v("colt_thrower_silver", "10")) if w.known[k] and w.thrown[k] and _destructible(w, k)]
    if not ks: return None
    k = w.nearest(ks)
    if w.gad and _kit(w, "gadget", "Silver Bullet"): return gadget(int(k), "Silver Bullet: open %s's wall" % w.ename(k))
    if w.sup and w.d[k] <= w.srng: return sup(int(k), "storm through %s's wall" % w.ename(k))
    return None


# Silver Bullet ready: a single cover tile in my lane or two enemies in a line -> through it; not plain damage in the open
@rule("colt_silver_terrain")
def colt_silver_terrain(w, P):
    if not w.gad or not _kit(w, "gadget", "Silver Bullet"): return None
    for k in w.foes:
        if w.d[k] <= w.rng and (w.wall[k] or w.on_bush(*w.xy[k])): return gadget(int(k), "Silver Bullet through the cover")
    k = _in_line(w, list(w.foes), w.rng)
    if k is not None: return gadget(int(k), "Silver Bullet through two in a line")
    return _keep(w, "no cover to open: keeping Silver Bullet") if len(w.foes) else None


# Speedloader ready, about to commit (finish / engage), ammo <= 1 -> Speedloader right before the burst
@rule("colt_speedloader_burst")
def colt_speedloader_burst(w, P):
    k = w.target
    if k is None or not w.gad or not _kit(w, "gadget", "Speedloader") or w.bars > P.v("colt_speedloader_burst", "1") + 1e-3: return None
    if not (w.finish(k) or w.engage_ok(k, True)) or w.d[k] > w.rng: return None
    return gadget(int(k), "Speedloader before the burst on %s" % (w.ename(k) or "enemy"))


# super ready, enemy within 9, >= 1 bar -> one volley first, then Bullet Storm along the dodge line
@rule("colt_attack_then_storm")
def colt_attack_then_storm(w, P):
    k = w.target
    if not w.sup or k is None or w.d[k] > P.v("colt_attack_then_storm", "9") or _purpose(w, P) is None: return None
    if w.t - w.mem.last_fire.get(ATTACK, -math.inf) < 1.5:               # the opening volley went out (1.5 s: its flight)
        return sup(int(k), "storm after the volley")
    if w.bars >= P.v("colt_attack_then_storm", "1") and w.los(k): return fire(int(k), "a volley first to force the dodge")
    return None


# super ready -> storm only for a wall / bush target within 11, 2+ in a line, a finish; otherwise keep it
@rule("colt_super_purpose")
def colt_super_purpose(w, P):
    if not w.sup or not len(w.foes): return None
    p = _purpose(w, P)
    if p: return sup(p[0], "Bullet Storm: " + p[1])
    return _keep(w, "no reason for the storm: keeping it")


# target beyond 6 tiles, juking, not a finish -> hold fire (one bar at full ammo is fine)
@rule("colt_hold_on_juker")
def colt_hold_on_juker(w, P):
    k = w.target
    if k is None or w.d[k] <= P.v("colt_hold_on_juker", "6") or w.juke(k) < JUKE_HIGH or w.finish(k): return None
    if w.bars >= w.max_bars - 1e-3: return None   # full ammo: one bar allowed (the base attack fires it)
    return hold("%s juking %.0f tiles: holding the volley" % (w.ename(k) or "enemy", w.d[k]))


# no finish, ammo <= 2 bars, target hp > 0.5, low hit chance (juke high / beyond 8) -> keep the bar, reposition
@rule("colt_bar_budget")
def colt_bar_budget(w, P):
    k = w.target
    if k is None or w.finish(k) or w.bars > P.v("colt_bar_budget", "2") + 1e-3 or w.ehp[k] <= P.v("colt_bar_budget", "0.5"): return None
    if not (w.juke(k) >= JUKE_HIGH or w.d[k] > P.v("colt_bar_budget", "8")): return None
    return Dec("%.1f bars, low hit chance on %s: saving the bar" % (w.bars, w.ename(k) or "enemy"),
               move=_mv(w.cover([k], 3) or w.band(k, 0.75 * w.rng, 0.9 * w.rng)), fire="hold")


# about to fire at a non-finish -> at most 2 bars in a row, keep the last; reposition
@rule("colt_two_bar_cap")
def colt_two_bar_cap(w, P):
    k = w.target
    if k is None or w.finish(k) or w.d[k] > w.rng or w.bars >= P.v("colt_two_bar_cap", "2") - 1e-3: return None   # 3 bars: 2 out, the last stays
    return Dec("2 volleys out: keeping the last bar, moving", move=_mv(w.band(k, 0.75 * w.rng, 0.95 * w.rng)), fire="hold")


# firing a volley at an enemy within 9 -> fire and keep moving sideways the same way as the target
@rule("colt_track_strafe")
def colt_track_strafe(w, P):
    k = w.target
    if k is None or w.d[k] > P.v("colt_track_strafe", "9") or w.bars < 1 or not w.los(k): return None
    x, y = w.xy[k]; n = max(w.d[k], 1e-6); px, py = -y / n, x / n
    if float(w.vel[k] @ np.array([px, py])) < 0: px, py = -px, -py               # strafe with the target
    for s in (1, -1):
        tx, ty = 2.0 * s * px, 2.0 * s * py                                           # 2 tiles to the side
        if not w.blocked(0, 0, tx, ty) and not w.in_gas(tx, ty):
            return fire(int(k), "volley while strafing with %s" % (w.ename(k) or "enemy"), move=("to", tx, ty))
    return None


# enemy assassin / dasher within 10 -> no open lane: wall / mate, hold until it commits, fire when it runs at me
@rule("colt_no_lane_vs_mobile")
def colt_no_lane_vs_mobile(w, P):
    ks = [k for k in w.within(P.v("colt_no_lane_vs_mobile", "10")) if w.eclass(k) == "assassin" or (w.known[k] and w.edash[k])]
    if not ks: return None
    k = w.nearest(ks)
    v = -float(w.vel[k] @ w.xy[k]) / max(w.d[k], 1e-6)
    if v > 1.5 or w.d[k] <= 4.0: return None                 # it commits (runs at me > 1.5 tiles / s) or is close: fire
    p = w.cover([k], 3) or (tuple(w.xy[w.nearest(w.mates)]) if len(w.mates) else None)
    return Dec("%s %.0f tiles: off the open lane, volley held" % (w.ename(k) or "assassin", w.d[k]), move=_mv(p), fire="hold")


# enemy Piper / Angelo / Maisie in view, my hp <= 5600 -> no open trade: fight from cover, break its line
@rule("colt_vs_sniper_hp")
def colt_vs_sniper_hp(w, P):
    ks = [k for k in w.foes if w.ename(k) in SNIPERS and w.los(k)]
    if not ks or w.hp * PL.POWER * w.maxhp > P.v("colt_vs_sniper_hp", "5600"): return None
    k = w.nearest(ks)
    return go_to(w.cover([k], 4), "%s in view: out of its lane" % w.ename(k))


# enemy tank within 9 -> walk back along the lane firing
@rule("colt_kite_tanks")
def colt_kite_tanks(w, P):
    ks = [k for k in w.within(P.v("colt_kite_tanks", "9")) if w.eclass(k) == "tank"]
    if not ks: return None
    k = w.nearest(ks)
    f = (ATTACK, int(k), None) if w.bars >= 1 and w.los(k) and w.d[k] <= w.rng else None
    return Dec("kiting %s %.0f tiles" % (w.ename(k) or "tank", w.d[k]), move=_mv(w.flee([k], 1, 3)), fire=f)


# showdown: enemy within 9 pinned between the gas and me -> keep firing, don't walk in
@rule("colt_gas_suppress")
def colt_gas_suppress(w, P):
    for k in w.within(P.v("colt_gas_suppress", "9")):
        x, y = w.xy[k]; n = max(w.d[k], 1e-6)
        if w.in_gas(x + 1.5 * x / n, y + 1.5 * y / n) and not w.in_gas(0, 0):   # gas 1.5 tiles behind it
            f = (ATTACK, int(k), None) if w.bars >= 1 and w.los(k) and w.d[k] <= w.rng else None
            return stay("%s pinned at the gas: holding it there" % (w.ename(k) or "enemy"), fire=f, target=int(k))
    return None


# solo: no enemy on me, a bush with a 7-tile lane -> sit in it, pick at 7-9 tiles, move on after 2 volleys
@rule("colt_solo_grass_pick")
def colt_solo_grass_pick(w, P):
    if w.team != 1: return None
    st = w.mem.state.setdefault("colt_solo_grass_pick", {"n": 0, "t": -9.0})
    if any(w.d[k] < P.v("colt_solo_grass_pick", "7", 1) for k in w.foes): return None   # an enemy on me
    if w.inbush:
        lf = w.mem.last_fire.get(ATTACK, -math.inf)
        if lf > st["t"]: st["n"] += 1; st["t"] = lf
        if st["n"] >= P.v("colt_solo_grass_pick", "2"): return None                     # revealed: move on
        k = w.target
        if k is not None and w.d[k] <= w.rng and w.los(k): return stay("picking from the bush", fire=(ATTACK, int(k), None))
        return stay("waiting in the bush")
    st["n"] = 0
    if len(w.foes): return None
    L = P.v("colt_solo_grass_pick", "7")
    ok = w.bush & w._ok() & (w.steps <= 5)
    for r, c in sorted(zip(*np.nonzero(ok)), key=lambda rc: w.steps[rc]):
        bx, by = w.ox[r, c], w.oy[r, c]
        if any(not w.blocked(bx, by, bx + L * math.cos(a), by + L * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)):
            return go(float(bx), float(by), "a bush with a long lane")
    return None


SKIPPED = {
    "colt_heist_safe": "3v3 only (Heist)",
    "colt_lead_by_speed": "aim lead mechanics: the player already leads by velocity x flight time; no speed-class table in obs",
    "colt_clancy_stage3": "needs enemy Clancy stage",
    "colt_build_by_mode": "build choice before the match",
}

_L = lambda g: {"state": {"loadout": {"gadget": g}}}
_JK = {"tracks": [dict(x=8.0, y=0.0, vx=1.0, vy=0.0, flips=3.0, t0=0.0, k=0, t=0.0, name="Mortis", hp=1.0, bush=False)]}
CHECKS = [
    dict(rule="colt_no_storm_vs_cc", me="Colt", scene=dict(foes=[((5, 0), 1.0, "Shelly")], sup=True), expect="fire"),
    dict(rule="colt_no_storm_vs_cc", me="Colt", scene=dict(foes=[((5, 0), 1.0, "Piper")], sup=True), expect="none"),
    dict(rule="colt_wall_break_mate", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Piper")], mates=[((3, 1), 1.0, "Bull")], sup=True,
         grid=dict(destructible_wall=[(4, -1, 4, 1)])), expect="fire"),
    dict(rule="colt_silver_hold", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Piper")], gadget=True, ammo=0.5,
         grid=dict(destructible_wall=[(3, -1, 3, 1)])), mem=_L("Silver Bullet"), expect="fire"),
    dict(rule="colt_thrower_silver", me="Colt", scene=dict(foes=[((7, 0), 1.0, "Dynamike", True)], sup=True,
         grid=dict(destructible_wall=[(4, -1, 4, 1)])), expect="fire"),
    dict(rule="colt_thrower_silver", me="Colt", scene=dict(foes=[((7, 0), 1.0, "Dynamike", True)], sup=True,
         grid=dict(wall=[(4, -1, 4, 1)])), expect="none"),
    dict(rule="colt_silver_terrain", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Piper", True)], gadget=True), mem=_L("Silver Bullet"), expect="fire"),
    dict(rule="colt_speedloader_burst", me="Colt", scene=dict(foes=[((6, 0), 0.1, "Piper")], gadget=True, ammo=0.33), mem=_L("Speedloader"), expect="fire"),
    dict(rule="colt_speedloader_burst", me="Colt", scene=dict(foes=[((6, 0), 0.1, "Piper")], gadget=True, ammo=1.0), mem=_L("Speedloader"), expect="none"),
    dict(rule="colt_attack_then_storm", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Piper"), ((8, 0.3), 1.0, "Brock")], sup=True), expect="fire"),
    dict(rule="colt_attack_then_storm", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Piper")], sup=True), expect="none"),
    dict(rule="colt_super_purpose", me="Colt", scene=dict(foes=[((8, 0), 1.0, "Tara", True)], sup=True), expect="fire"),
    dict(rule="colt_super_purpose", me="Colt", scene=dict(foes=[((8, 0), 1.0, "Tara")], sup=True), expect="fire"),
    dict(rule="colt_hold_on_juker", me="Colt", scene=dict(foes=[((8, 0), 1.0, "Mortis")], ammo=0.5), mem=_JK, expect="hold"),
    dict(rule="colt_hold_on_juker", me="Colt", scene=dict(foes=[((4, 0), 1.0, "Mortis")], ammo=0.5), expect="none"),
    dict(rule="colt_bar_budget", me="Colt", scene=dict(foes=[((8.5, 0), 1.0, "Piper")], ammo=0.5), expect="hold"),
    dict(rule="colt_bar_budget", me="Colt", scene=dict(foes=[((5, 0), 1.0, "Piper")], ammo=0.5), expect="none"),
    dict(rule="colt_two_bar_cap", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Piper")], ammo=0.5), expect="hold"),
    dict(rule="colt_two_bar_cap", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Piper")], ammo=1.0), expect="none"),
    dict(rule="colt_track_strafe", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Piper")], vel={0: (0, 2)}), expect="move"),
    dict(rule="colt_no_lane_vs_mobile", me="Colt", scene=dict(foes=[((8, 0), 1.0, "Edgar")]), expect="hold"),
    dict(rule="colt_no_lane_vs_mobile", me="Colt", scene=dict(foes=[((8, 0), 1.0, "Edgar")], vel={0: (-4, 0)}), expect="none"),
    dict(rule="colt_vs_sniper_hp", me="Colt", scene=dict(foes=[((9, 0), 1.0, "Piper")], hp=0.6, grid=dict(wall=[(2, -3, 2, -1)])), expect="move"),
    dict(rule="colt_kite_tanks", me="Colt", scene=dict(foes=[((5, 0), 1.0, "Bull")]), expect="move"),
    dict(rule="colt_gas_suppress", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Piper")], grid=dict(poison=[(7, -3, 9, 3)])), expect="move"),
    dict(rule="colt_solo_grass_pick", me="Colt", scene=dict(inbush=True), expect="move"),
    dict(rule="colt_solo_grass_pick", me="Colt", scene=dict(grid=dict(bush=[(2, -1, 3, 1)])), expect="move"),
]
