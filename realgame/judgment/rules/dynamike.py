"""Dynamike's judgment rules (bsrl dev/docs/judgment/brawlers/Dynamike.md, section Rules): Satchel combos, barrel use
and holds, stick leads, kiting tanks, wall pockets."""
import math
import numpy as np
from realgame.judgment.core import rule, go, go_to, stay, hold, fire, sup, gadget, hyper, Dec, JUKE_HIGH, SUPER, GADGET

FUSE = 0.9                     # s from throw to blast, about (sticks' flight + fuse); a lead, not a rule number
BREAKERS = ("Brock", "Hank", "Squeak", "Jacky")


def _lo(w, kind):
    """my loadout card name (W.loadout; mem.state["loadout"] stands in for it in the self-checks)"""
    return ((w.loadout or w.mem.state.get("loadout") or {}).get(kind) or "").lower()


def _closing(w, k, v=0.5):
    """enemy row k moves toward me faster than v tiles / s"""
    return float(-(w.vel[k] @ w.xy[k]) / max(w.d[k], 1e-6)) > v


def _ago(w, kind):
    return w.mem.t - w.mem.last_fire.get(kind, -99.0)


def _satchel(w):
    return "satchel" in _lo(w, "gadget")


def _pocket(w, ks, lo, hi):
    """the nearest reachable tile lo..hi steps away with a wall between it and every enemy in ks"""
    pts = [tuple(w.xy[k]) for k in ks]
    ok = w._ok() & (w.steps >= lo) & (w.steps <= hi) & (w.dist_to(w.poison) >= 1.0)
    for r, c in sorted(zip(*np.nonzero(ok)), key=lambda rc: w.steps[rc]):
        x, y = w.ox[r, c], w.oy[r, c]
        if all(w.blocked(x, y, px, py) for px, py in pts): return float(x), float(y)
    return None


def _ahead(w, k, t, side=0.0):
    """enemy row k's spot t s ahead on its path, shifted `side` tiles to its left"""
    x, y = w.xy[k]; vx, vy = w.vel[k]; s = math.hypot(vx, vy)
    if s < 1e-6: return float(x), float(y)
    return float(x + vx * t - vy / s * side), float(y + vy * t + vx / s * side)


def _gas_d(w, k):
    """tiles from enemy row k to the nearest gas tile"""
    r, c = w._cell(*w.xy[k]); G = w.g.shape[0]
    return float(w.dist_to(w.poison)[min(max(r, 0), G - 1), min(max(c, 0), G - 1)]) if w.poison.any() else math.inf


@rule("dyna_satchel_diver")
def dyna_satchel_diver(w, P):
    # Satchel ready, a known assassin within 3 tiles moving at me -> gadget, armed stick at its feet, back off 4+ tiles to cover
    if not _satchel(w): return None
    ks = [int(k) for k in w.foes if w.eclass(k) == "assassin" and w.d[k] <= P.v("dyna_satchel_diver", "3")]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j]); far = P.v("dyna_satchel_diver", "4")
    pk = w.cover([k], int(far) + 2) or w.flee([k], far, far + 2)
    if w.gad and _closing(w, k): return gadget(k, "%s %.0f tiles: Satchel" % (w.ename(k), w.d[k]))
    if _ago(w, GADGET) < 1.5 and w.bars >= 1 - 1e-3:                       # 1.5 s: the armed throw follows at once
        d = fire(tuple(map(float, w.xy[k])), "Satchel stick at %s's feet, backing off" % w.ename(k))
        if pk: d.move = ("to",) + pk
        return d
    return None


@rule("dyna_tank_closing_leave")
def dyna_tank_closing_leave(w, P):
    # a tank within 4 tiles closing in the open, Satchel not armed -> leave for the nearest wall pocket now
    ks = [int(k) for k in w.foes if w.eclass(k) == "tank" and w.d[k] <= P.v("dyna_tank_closing_leave", "4") and w.los(k) and _closing(w, k)]
    if not ks or _ago(w, GADGET) < 1.5: return None
    k = min(ks, key=lambda j: w.d[j])
    return go_to(_pocket(w, [k], 1, 8) or w.flee([k], 2, 6), "%s %.0f tiles closing in the open: leaving for the wall" % (w.ename(k), w.d[k]))


@rule("dyna_lurk_assassin")
def dyna_lurk_assassin(w, P):
    # a known assassin within 9 tiles, I am hidden, Satchel not ready or it is > 3 tiles away -> hold fire, slip away on cover
    ks = [int(k) for k in w.foes if w.eclass(k) == "assassin" and w.d[k] <= P.v("dyna_lurk_assassin", "9")]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j])
    if not (w.inbush or w.wall[k]): return None
    if w.gad and _satchel(w) and w.d[k] <= P.v("dyna_lurk_assassin", "3"): return None
    pk = w.cover([k], 5) or w.bush_near(5, away=[k])
    d = hold("%s %.0f tiles, I'm hidden: lurking, not throwing" % (w.ename(k), w.d[k]))
    d.move = ("to",) + tuple(map(float, pk)) if pk else ("stay",)
    return d


@rule("dyna_jump_keep_ammo")
def dyna_jump_keep_ammo(w, P):
    # Dyna-Jump, <= 1 bar, an enemy in sight within 7.3 tiles or one within 4 -> keep the bar for a hit or the escape
    if "dyna-jump" not in _lo(w, "star").replace(" ", "-") or w.bars > P.v("dyna_jump_keep_ammo", "1") + 1e-3: return None
    near = [int(k) for k in w.foes if (w.los(k) and w.d[k] <= P.v("dyna_jump_keep_ammo", "7.3")) or w.d[k] <= P.v("dyna_jump_keep_ammo", "4")]
    k = w.target
    if not near or (k is not None and w.p_hit(k) >= 0.6): return None    # 0.6: a likely hit is the hit the bar is for
    return hold("one bar left, enemy near: not spending it")


@rule("dyna_satchel_barrel")
def dyna_satchel_barrel(w, P):
    # Satchel thrown < 1.5 s ago, the enemy stopped (stunned), super ready, within 7.3 tiles -> barrel at once
    if not (w.sup and _satchel(w)) or _ago(w, GADGET) >= P.v("dyna_satchel_barrel", "1.5"): return None
    ks = [int(k) for k in w.foes if w.d[k] <= P.v("dyna_satchel_barrel", "7.3") and w.speed(k) <= P.v("dyna_satchel_barrel", "0") + 0.3]   # 0.3 tiles/s: still
    return sup(min(ks, key=lambda j: w.d[j]), "stunned enemy: barrel now") if ks else None


@rule("dyna_barrel_chain")
def dyna_barrel_chain(w, P):
    # my barrel just hit 2+ (super back at once), they are within 7.3 tiles -> second barrel (hypercharge first if ready)
    if not w.sup or _ago(w, SUPER) > 2.0: return None                      # 2 s: "just hit"
    ks = [int(k) for k in w.foes if w.d[k] <= P.v("dyna_barrel_chain", "7.3")]
    if len(ks) < P.v("dyna_barrel_chain", "2"): return None
    if w.hyp: return hyper("barrel hit two: hypercharge for the second")
    x, y = np.mean(w.xy[ks], 0)
    return sup((float(x), float(y)), "barrel hit two, super back: second barrel on them")


@rule("dyna_barrel_break_cover")
def dyna_barrel_break_cover(w, P):
    # super ready, an enemy < 60 % behind a wall within 7.3 tiles, the wall is not my cover -> barrel through it
    if not w.sup: return None
    for k in w.foes:
        if not w.wall[k] or w.ehp[k] >= P.frac("dyna_barrel_break_cover", "60") or w.d[k] > P.v("dyna_barrel_break_cover", "7.3"): continue
        if _my_cover(w, k): continue
        return sup(int(k), "%s at %.0f %% behind cover: barrel through it" % (w.ename(k) or "enemy", 100 * w.ehp[k]))
    return None


def _my_cover(w, k):
    """the wall toward enemy row k also covers me from a known marksman / thrower in about that direction (35 degrees)"""
    a = math.atan2(w.xy[k, 1], w.xy[k, 0])
    for j in w.foes:
        if j == k or not w.wall[j] or w.eclass(j) not in ("marksman", "artillery"): continue
        b = math.atan2(w.xy[j, 1], w.xy[j, 0])
        if abs((a - b + math.pi) % (2 * math.pi) - math.pi) < math.radians(35): return True
    return False


@rule("dyna_hold_barrel")
def dyna_hold_barrel(w, P):
    # super ready, one enemy >= 60 %, moving, not near gas (3 tiles) -> keep the barrel, throw sticks
    if not w.sup or len(w.foes) != 1: return None
    k = int(w.foes[0])
    if w.ehp[k] < P.frac("dyna_hold_barrel", "60") or w.speed(k) < 0.5 or _gas_d(w, k) <= P.v("dyna_hold_barrel", "3"): return None
    d = fire(k, "%s at %.0f %%, moving: holding the barrel" % (w.ename(k) or "enemy", 100 * w.ehp[k]))
    return d if w.d[k] <= w.rng else Dec(d.why, move=("to",) + tuple(map(float, w.band(k, 0.75 * w.rng, 0.95 * w.rng) or (0.0, 0.0))))


@rule("dyna_knockback_follow")
def dyna_knockback_follow(w, P):
    # my barrel just knocked an enemy away (vel away from the blast), >= 1 bar -> next stick where it lands
    if _ago(w, SUPER) > 1.0 or w.bars < P.v("dyna_knockback_follow", "1") - 1e-3: return None   # 1.0 s: "just hit"
    ks = [int(k) for k in w.foes if float(w.vel[k] @ w.xy[k]) / max(w.d[k], 1e-6) > 1.0 and w.d[k] <= w.rng + 2]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j]); x, y = w.xy[k]; vx, vy = w.vel[k]; s = max(math.hypot(vx, vy), 1e-6)
    return fire((float(x + 2 * vx / s), float(y + 2 * vy / s)), "%s knocked back: stick where it lands" % (w.ename(k) or "enemy"))   # 2 tiles: the docs' guess


@rule("dyna_tank_kite")
def dyna_tank_kite(w, P):
    # a tank walking at me in the open, outside its reach + 1 -> back off at 5-7 tiles, sticks ahead of its path; barrel at 3
    ks = [int(k) for k in w.foes if w.eclass(k) == "tank" and w.los(k) and _closing(w, k)]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j])
    if w.sup and w.d[k] <= P.v("dyna_tank_kite", "3"): return sup(k, "%s at 3 tiles: barrel knockback" % w.ename(k))
    if w.d[k] <= w.erng[k] + P.v("dyna_tank_kite", "1"): return None   # reach = its attack range (the charge is the barrel case)
    lo = P.v("dyna_tank_kite", "5"); pk = w.band(k, lo, lo + 2.0)          # 5-7 tiles
    f = (1, _ahead(w, k, FUSE), None) if w.d[k] <= w.rng else None
    return Dec("%s %.0f tiles coming: sticks ahead while backing" % (w.ename(k), w.d[k]),
               move=("to",) + tuple(map(float, pk)) if pk else None, fire=f)


@rule("dyna_wall_cover_check")
def dyna_wall_cover_check(w, P):
    # super ready, the wall the barrel would break is my cover from a known marksman / thrower -> keep it, throw sticks
    k = w.target
    if not w.sup or k is None or not w.wall[k] or not _my_cover(w, k): return None
    return fire(k, "wall at my back covers me from a sniper: sticks, not the barrel")


@rule("dyna_wallbreaker_relocate")
def dyna_wallbreaker_relocate(w, P):
    # a wall-breaker within 7 tiles, my wall the only cover (no second pocket within 2 tiles) -> move to the next pocket
    ks = [int(k) for k in w.foes if w.ename(k) in BREAKERS and w.d[k] <= P.v("dyna_wallbreaker_relocate", "7") and w.wall[k]]
    if not ks: return None
    k = ks[0]
    if _pocket(w, [k], 1, P.v("dyna_wallbreaker_relocate", "2")): return None
    return go_to(_pocket(w, [k], 3, 9), "%s on my wall: moving to the next pocket" % w.ename(k))


@rule("dyna_bush_satchel")
def dyna_bush_satchel(w, P):
    # in a bush, Satchel ready, a non-assassin within 4 tiles, >= 2 bars -> Satchel ambush
    if not (w.inbush and w.gad and _satchel(w)) or w.bars < P.v("dyna_bush_satchel", "2") - 1e-3: return None
    ks = [int(k) for k in w.foes if w.d[k] <= P.v("dyna_bush_satchel", "4") and w.eclass(k) != "assassin"]
    return gadget(ks[0], "%s walking past my bush: Satchel ambush" % (w.ename(ks[0]) or "enemy")) if ks else None


@rule("dyna_bracket_throw")
def dyna_bracket_throw(w, P):
    # one moving target in range -> first pair one fuse ahead on its path, the next farther along
    ks = [int(k) for k in w.foes if w.d[k] <= w.rng]
    if len(ks) != 1 or w.bars < 1 - 1e-3 or w.speed(ks[0]) <= P.v("dyna_bracket_throw", "0") + 0.5: return None   # 0.5 tiles/s: moving
    k = ks[0]; st = w.mem.state.setdefault("dyna_bracket_throw", {"n": 0}); st["n"] += 1
    t = FUSE * (1.0 if st["n"] % 2 else 1.7)                               # 1.7: the second pair farther along
    return fire(_ahead(w, k, t), "%s moving: pair %s on its path" % (w.ename(k) or "enemy", "ahead" if st["n"] % 2 else "farther"))


@rule("dyna_dodge_read")
def dyna_dodge_read(w, P):
    # the enemy juked since my last stick, >= 1 bar -> aim ahead of the side it dodged to
    k = w.target
    if k is None or w.d[k] > w.rng or w.bars < P.v("dyna_dodge_read", "1") - 1e-3 or w.juke(k) < JUKE_HIGH: return None
    x, y = _ahead(w, k, FUSE); vx, vy = w.vel[k]; s = max(math.hypot(vx, vy), 1e-6)
    return fire((x + vx / s, y + vy / s), "%s dodging: stick 1 tile past its dodge" % (w.ename(k) or "enemy"))   # 1 tile: the docs' guess


SKIPPED = {
    "dyna_open_map_pocket": "needs the map name (NEW:map_name); a local wall count would also pull him off rotations",
}

_L = {"state": {"loadout": {"gadget": "Satchel Charge"}}}
CHECKS = [
    dict(rule="dyna_satchel_diver", me="Dynamike", scene=dict(gadget=True, foes=[((2, 0), 1.0, "Mortis")], vel={0: (-3, 0)}), mem=_L, expect="fire"),
    dict(rule="dyna_satchel_diver", me="Dynamike", scene=dict(gadget=True, foes=[((2, 0), 1.0, "Colt")], vel={0: (-3, 0)}), mem=_L, expect="none"),
    dict(rule="dyna_tank_closing_leave", me="Dynamike", scene=dict(foes=[((3, 0), 1.0, "Bull")], vel={0: (-3, 0)}, grid=dict(wall=[(-3, -2, -3, 2)])), expect="move"),
    dict(rule="dyna_lurk_assassin", me="Dynamike", scene=dict(inbush=True, foes=[((7, 0), 1.0, "Edgar")]), expect="hold"),
    dict(rule="dyna_lurk_assassin", me="Dynamike", scene=dict(foes=[((7, 0), 1.0, "Edgar")]), expect="none"),
    dict(rule="dyna_jump_keep_ammo", me="Dynamike", scene=dict(ammo=0.3, foes=[((7, 0), 1.0, "Colt")], vel={0: (0, 4)}),
         mem={"state": {"loadout": {"star": "Dyna-Jump"}}}, expect="hold"),
    dict(rule="dyna_satchel_barrel", me="Dynamike", scene=dict(sup=True, foes=[((5, 0), 1.0, "Colt")], vel={0: (0, 0)}),
         mem={"state": {"loadout": {"gadget": "Satchel Charge"}}, "last_fire": {3: 0.0}}, expect="fire"),
    dict(rule="dyna_satchel_barrel", me="Dynamike", scene=dict(sup=True, foes=[((5, 0), 1.0, "Colt")], vel={0: (0, 0)}), mem=_L, expect="none"),
    dict(rule="dyna_barrel_chain", me="Dynamike", scene=dict(sup=True, foes=[((5, 0), 0.6, "Colt"), ((5, 1), 0.6, "Shelly")]),
         mem={"last_fire": {2: 0.0}}, expect="fire"),
    dict(rule="dyna_barrel_break_cover", me="Dynamike", scene=dict(sup=True, foes=[((0, -6), 0.4, "Colt", True)]), expect="fire"),
    dict(rule="dyna_barrel_break_cover", me="Dynamike", scene=dict(sup=True, foes=[((0, -6), 0.4, "Colt", True), ((1, -7), 1.0, "Piper", True)]), expect="none"),
    dict(rule="dyna_hold_barrel", me="Dynamike", scene=dict(sup=True, foes=[((6, 0), 0.9, "Edgar")], vel={0: (0, 3)}), expect="fire"),
    dict(rule="dyna_knockback_follow", me="Dynamike", scene=dict(foes=[((5, 0), 0.6, "Colt")], vel={0: (4, 0)}), mem={"last_fire": {2: 0.0}}, expect="fire"),
    dict(rule="dyna_tank_kite", me="Dynamike", scene=dict(foes=[((7, 0), 1.0, "Bull")], vel={0: (-3, 0)}), expect="move"),
    dict(rule="dyna_tank_kite", me="Dynamike", scene=dict(sup=True, foes=[((2.5, 0), 1.0, "Bull")], vel={0: (-3, 0)}), expect="fire"),
    dict(rule="dyna_wall_cover_check", me="Dynamike", scene=dict(sup=True, foes=[((0, -6), 0.9, "Colt", True), ((1, -7), 1.0, "Piper", True)]), expect="fire"),
    dict(rule="dyna_wallbreaker_relocate", me="Dynamike", scene=dict(foes=[((5, 0), 1.0, "Brock", True)], grid=dict(wall=[(-5, 3, -5, 7)])), expect="move"),
    dict(rule="dyna_bush_satchel", me="Dynamike", scene=dict(inbush=True, gadget=True, foes=[((3, 0), 1.0, "Poco")]), mem=_L, expect="fire"),
    dict(rule="dyna_bracket_throw", me="Dynamike", scene=dict(foes=[((6, 0), 1.0, "Shelly")], vel={0: (0, 3)}), expect="fire"),
    dict(rule="dyna_bracket_throw", me="Dynamike", scene=dict(foes=[((6, 0), 1.0, "Shelly"), ((5, 2), 1.0, "Colt")], vel={0: (0, 3)}), expect="none"),
    dict(rule="dyna_dodge_read", me="Dynamike", scene=dict(foes=[((6, 0), 1.0, "Piper")], vel={0: (0, 3)}),
         mem={"tracks": [dict(x=6.0, y=-0.3, vx=0.0, vy=-3.0, flips=3.0, k=0, t=0.0, name="Piper", hp=1.0, bush=False)]}, expect="fire"),
]
