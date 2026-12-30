"""Emz judgment rules (bsrl dev/docs/judgment/brawlers/Emz.md, section Rules). Emz: 6.67-tile spray, a slowing cloud super;
gadgets Friendzoner (push) / Acid Spray, star powers Bad Karma / Hype."""
import math
from realgame.judgment.core import rule, go_to, stay, hold, fire, sup, gadget, hyper, aim_at, Dec, ATTACK

STILL = 0.5          # tiles / s: "stays put" / "moving least" (a tracked row reads ~1 tile / s at walking pace)


def _toward_me(w, k):
    """speed of enemy row k toward me (tiles / s, > 0 = approaching)"""
    d = max(w.d[k], 1e-3)
    return float(-(w.vel[k, 0] * w.xy[k, 0] + w.vel[k, 1] * w.xy[k, 1]) / d)


def _hyper_then_super(w):
    """the super that follows a hypercharge this rule set started (one decision later)"""
    st = w.mem.state.get("emz_hyper_then_super")
    return st is not None and w.mem.t - st <= 1.0 and w.sup


# P1 -------------------------------------------------------------------------------------------------------------
@rule("emz_friendzoner_escape_check")
def emz_friendzoner_escape_check(w, P):
    # Friendzoner ready, an enemy within 2.67, the push gives it a way out (wall cuts the push short, or a non-diver
    # pushed onto open ground just runs) -> no gadget, spray it
    if not (w.gad and w.gadget_is("Friendzoner")): return None
    k = w.nearest()
    if k is None or w.d[k] > P.v("emz_friendzoner_escape_check", "2.67"): return None
    ux, uy = w.xy[k] / max(w.d[k], 1e-3); x, y = w.xy[k]
    ex, ey = x + 3.0 * ux, y + 3.0 * uy                   # push end ~3 tiles past it (not in the rule text)
    if w.in_gas(ex, ey): return None                      # pushed into the gas: the push is good
    if w.blocked(x, y, ex, ey) or not w.diver(k):
        return fire(k, "push would let %s out: spraying instead" % (w.ename(k) or "it"))


@rule("emz_friendzoner_hold")
def emz_friendzoner_hold(w, P):
    # Friendzoner ready, an assassin / diver (not a tank) within 2.67 -> push it away, spray after
    if not (w.gad and w.gadget_is("Friendzoner")): return None
    for k in sorted(w.foes, key=lambda j: w.d[j]):
        if w.d[k] > P.v("emz_friendzoner_hold", "2.67"): break
        if w.eclass(k) == "tank": continue
        if w.eclass(k) == "assassin" or w.diver(k):
            return gadget(int(k), "%s on me: Friendzoner, then spray" % (w.ename(k) or "diver"))


@rule("emz_hype_two")
def emz_hype_two(w, P):
    # Hype, super ready, 2+ enemies within 4, hp < 70 % -> cloud to heal off them, stay
    if not (w.sup and w.star_is("Hype")) or w.hp >= P.frac("emz_hype_two", "70"): return None
    near = w.within(P.v("emz_hype_two", "4"))
    if len(near) < P.v("emz_hype_two", "2"): return None
    return sup(w.nearest(near), "%d enemies on me at %.0f %%: Hype cloud" % (len(near), 100 * w.hp), move=("stay",))


@rule("emz_vs_lily_hyper")
def emz_vs_lily_hyper(w, P):
    # a KNOWN Lily within 8 -> no open trade, max range behind cover; within 2.67: Friendzoner, else super
    ks = [k for k in w.within(P.v("emz_vs_lily_hyper", "8")) if w.ename(k) == "Lily"]
    if not ks: return None
    k = ks[0]
    if w.d[k] <= P.v("emz_vs_lily_hyper", "2.67"):
        if w.gad and w.gadget_is("Friendzoner"): return gadget(k, "Lily on me: Friendzoner", move=None)
        if w.sup: return sup(k, "Lily on me: cloud, then back to cover")
    pk = w.cover([k], 4) if w.los(k) else None
    return go_to(pk or w.band(k, w.rng - 0.5, w.rng), "Lily %.0f tiles: max range behind cover" % w.d[k])


# P2 -------------------------------------------------------------------------------------------------------------
@rule("emz_hyper_reset")
def emz_hyper_reset(w, P):
    # hyper + super ready; an enemy within 2 or 2+ within 4 -> hypercharge, then the super pushes them to the cloud edge
    k = w.nearest()
    if k is None: return None
    if _hyper_then_super(w): return sup(k, "Overhyped Haze: super after the hypercharge")
    if not (w.hyp and w.sup): return None
    if w.d[k] <= P.v("emz_hyper_reset", "2") or len(w.within(P.v("emz_hyper_reset", "4"))) >= P.v("emz_hyper_reset", "2", 1):
        w.mem.state["emz_hyper_then_super"] = w.mem.t
        return hyper("%s %.1f tiles: hypercharge + super to reset range" % (w.ename(k) or "enemy", w.d[k]))


@rule("emz_vs_tank_cloud")
def emz_vs_tank_cloud(w, P):
    # a KNOWN tank within 4 charging me, super / hyper ready, no assassin near -> cloud (+ hyper), stay in it spraying
    if not (w.sup or w.hyp): return None
    if any(w.eclass(j) == "assassin" and w.d[j] <= w.rng for j in w.foes): return None
    ks = [k for k in w.within(P.v("emz_vs_tank_cloud", "4")) if w.eclass(k) == "tank" and _toward_me(w, k) > STILL]
    if not ks: return None
    k = ks[0]
    if w.hyp and w.sup:
        w.mem.state["emz_hyper_then_super"] = w.mem.t
        return hyper("%s diving: hypercharge, cloud next" % (w.ename(k) or "tank"), move=("stay",))
    if w.sup: return sup(k, "%s diving: cloud, spraying it inside" % (w.ename(k) or "tank"), move=("stay",))


@rule("emz_cloud_hold_or_slow")
def emz_cloud_hold_or_slow(w, P):
    # super ready; an enemy within 4 that stays put, or one < 50 % within 4 with a mate within 5 of it -> cloud, kite 3-5
    if not w.sup: return None
    for k in sorted(w.foes, key=lambda j: w.d[j]):
        still = w.d[k] <= P.v("emz_cloud_hold_or_slow", "4") and w.speed(k) < STILL
        mate = (w.d[k] <= P.v("emz_cloud_hold_or_slow", "4", 1) and w.ehp[k] < P.frac("emz_cloud_hold_or_slow", "50") and
                any(math.hypot(*(w.xy[m] - w.xy[k])) <= 5.0 for m in w.mates))   # 5 tiles (not in numbers.csv)
        if still or mate:
            pk = w.band(k, P.v("emz_cloud_hold_or_slow", "3"), 5.0)                # 3-5 band ("5" not in numbers.csv)
            return sup(int(k), "%s %s: cloud and kite at 3-5" % (w.ename(k) or "enemy", "standing still" if still else "low, mate near"),
                       move=None if pk is None else ("to", pk[0], pk[1]))


# P3 -------------------------------------------------------------------------------------------------------------
@rule("emz_super_bush_reveal")
def emz_super_bush_reveal(w, P):
    # super ready, an enemy remembered in a bush within 9, none closer in sight -> super onto the bush before the push
    if not w.sup: return None
    rem = [s for s in w.mem.remembered(bush=True) if math.hypot(s["x"], s["y"]) <= P.v("emz_super_bush_reveal", "9")]
    if not rem: return None
    s = min(rem, key=lambda s: math.hypot(s["x"], s["y"])); ds = math.hypot(s["x"], s["y"])
    if any(w.d[k] < ds for k in w.foes): return None
    return sup((s["x"], s["y"]), "%s hid in a bush %.0f tiles off: cloud reveals it" % (s["name"] or "enemy", ds))


@rule("emz_spray_backpedal")
def emz_spray_backpedal(w, P):
    # an enemy within 6.67 walking at me, ammo >= 1 -> spray, step back through the cloud; stop backing at 6 tiles
    if w.bars < P.v("emz_spray_backpedal", "1") - 1e-3: return None
    ks = [k for k in w.within(P.v("emz_spray_backpedal", "6.67")) if _toward_me(w, k) > STILL and w.los(k)]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j])
    pk = w.flee([k], 1.0, 3.0) if w.d[k] < P.v("emz_spray_backpedal", "6") else None
    return fire(k, "%s walking in %.0f tiles: spray, step back" % (w.ename(k) or "enemy", w.d[k]),
                move=None if pk is None else ("to", pk[0], pk[1]))


@rule("emz_keep_bar_far")
def emz_keep_bar_far(w, P):
    # the only target > 5.5 tiles off, no enemy closer -> spend at most ammo - 1 bars on it
    k = w.target
    if k is None or w.nearest() != k or w.d[k] <= P.v("emz_keep_bar_far", "5.5"): return None
    if w.bars >= 1 + P.v("emz_keep_bar_far", "1"): return None          # a bar to spend beyond the reserve
    return hold("%s %.0f tiles off: keeping one bar for a close approach" % (w.ename(k) or "enemy", w.d[k]))


@rule("emz_sticky_target")
def emz_sticky_target(w, P):
    # 2+ enemies in range -> target the one moving least (Bad Karma: keep spraying the last one while it stays in range)
    inr = [int(k) for k in w.foes if w.in_range(k) and (w.los(k) or w.thrower)]
    if len(inr) < P.v("emz_sticky_target", "2"): return None
    last = w.mem.state.get("emz_sticky_target")
    if last is not None and w.star_is("Bad Karma"):
        k = min(inr, key=lambda j: math.hypot(*(w.xy[j] - last)))
        if math.hypot(*(w.xy[k] - last)) < 1.5:                         # same enemy (moved < 1.5 tiles)
            w.mem.state["emz_sticky_target"] = w.xy[k].copy()
            return aim_at(k, "Bad Karma: keep spraying %s" % (w.ename(k) or "the same enemy"))
    k = min(inr, key=lambda j: w.speed(j))
    w.mem.state["emz_sticky_target"] = w.xy[k].copy()
    return aim_at(k, "%s moves least: it stays in the spray" % (w.ename(k) or "enemy"))


@rule("emz_acid_over_wall")
def emz_acid_over_wall(w, P):
    # Acid Spray ready, any enemy within 6.67 (not a dive assassin 1v1) -> gadget on cooldown, through a wall at a
    # camper (no los, standing still) when there is one
    if not (w.gad and w.gadget_is("Acid Spray")): return None
    ks = w.within(P.v("emz_acid_over_wall", "6.67"))
    if not ks: return None
    if len(w.foes) == 1 and w.eclass(ks[0]) == "assassin": return None
    camp = [k for k in ks if not w.los(k) and w.speed(k) <= P.v("emz_acid_over_wall", "0") + STILL]
    k = camp[0] if camp else min(ks, key=lambda j: w.d[j])
    return gadget(k, "Acid Spray%s at %s" % (" through the wall" if camp else "", w.ename(k) or "enemy"))


@rule("emz_vs_outrange")
def emz_vs_outrange(w, P):
    # a KNOWN Piper / Barley / Larry & Lawrie outside 6.67 -> no open trade: another target, or close from cover
    r = P.v("emz_vs_outrange", "6.67")
    ks = [k for k in w.foes if w.ename(k) in ("Piper", "Barley", "Larry & Lawrie") and w.d[k] > r]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j])
    other = [j for j in w.within(P.v("emz_vs_outrange", "6.67", 1)) if j not in ks]
    if other: return aim_at(min(other, key=lambda j: w.d[j]), "%s out-ranges me: taking another target" % w.ename(k))
    if w.los(k):
        pk = w.cover([k], 4)
        return go_to(pk, "%s %.0f tiles in the open: to cover" % (w.ename(k), w.d[k])) if pk else stay("%s out-ranges me: no open trade" % w.ename(k))
    return go_to(w.band(k, r - 1.0, r), "%s behind the wall: closing from cover" % w.ename(k))


# P5 -------------------------------------------------------------------------------------------------------------
@rule("emz_trio_box_break")
def emz_trio_box_break(w, P):
    # duo / trio, a power box within 6, no enemy within 8, ammo >= 2 -> spray it open
    if w.team < 2 or w.bars < P.v("emz_trio_box_break", "2") - 1e-3: return None
    if w.within(P.v("emz_trio_box_break", "8")): return None
    bx = [b for b in w.boxes if w.d[b] <= P.v("emz_trio_box_break", "6")]
    if not bx: return None
    b = min(bx, key=lambda j: w.d[j]); x, y = w.xy[b]
    pk = w.band((x, y), 0.0, w.rng - 0.5) if w.d[b] > w.rng - 0.5 else None
    return fire((float(x), float(y)), "box %.0f tiles, nobody near: spraying it open" % w.d[b],
                move=None if pk is None else ("to", pk[0], pk[1]))


SKIPPED = {
    "emz_gem_mine_cover": "3v3 only (Gem Grab / Hot Zone)",
    "emz_zone_vs_support_tank": "3v3 only (Hot Zone)",
    "emz_hyper_double_super": "needs hyper-active state and the Buffie (NEW:own_buffie); the sim has neither",
    "emz_finx_zone": "needs the area effect's owner / kind (Finx zone) and mate zones: obs areas are anonymous",
}

CHECKS = [
    dict(rule="emz_spray_backpedal", me="Emz", scene=dict(foes=[((4, 0), 1.0, "Bull")], vel={0: (-2.5, 0)}), expect="move"),
    dict(rule="emz_spray_backpedal", me="Emz", scene=dict(foes=[((4, 0), 1.0, "Bull")], vel={0: (2.5, 0)}), expect="none"),
    dict(rule="emz_keep_bar_far", me="Emz", scene=dict(foes=[((6, 0), 1.0, "Colt")], ammo=0.5), expect="hold"),
    dict(rule="emz_keep_bar_far", me="Emz", scene=dict(foes=[((6, 0), 1.0, "Colt")], ammo=1.0), expect="none"),
    dict(rule="emz_sticky_target", me="Emz", scene=dict(foes=[((4, 0), 1.0, "Colt"), ((5, 2), 1.0, "Poco")], vel={0: (0, 3)}), expect="target"),
    dict(rule="emz_sticky_target", me="Emz", scene=dict(foes=[((4, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="emz_cloud_hold_or_slow", me="Emz", scene=dict(foes=[((3, 0), 1.0, "Rosa")], vel={0: (0, 0)}, sup=True), expect="fire"),
    dict(rule="emz_cloud_hold_or_slow", me="Emz", scene=dict(foes=[((3, 0), 0.4, "Rosa")], mates=[((4, 2), 1.0, "Colt")], team=2, sup=True), expect="fire"),
    dict(rule="emz_cloud_hold_or_slow", me="Emz", scene=dict(foes=[((3, 0), 1.0, "Rosa")], vel={0: (0, 2.5)}, sup=True), expect="none"),
    dict(rule="emz_friendzoner_hold", me="Emz", scene=dict(foes=[((2, 0), 1.0, "Edgar")], gadget=True), expect="none"),   # loadout unknown in scenes
    dict(rule="emz_friendzoner_escape_check", me="Emz", scene=dict(foes=[((2, 0), 1.0, "Colt")], gadget=True), expect="none"),
    dict(rule="emz_acid_over_wall", me="Emz", scene=dict(foes=[((5, 0), 1.0, "Barley", True)], gadget=True), expect="none"),
    dict(rule="emz_hype_two", me="Emz", scene=dict(foes=[((2, 0), 1.0, "Bull"), ((3, 1), 1.0, "Shelly")], hp=0.5, sup=True), expect="none"),
    dict(rule="emz_hyper_reset", me="Emz", scene=dict(foes=[((1.5, 0), 1.0, "Edgar")], sup=True, hyper=True), expect="fire"),
    dict(rule="emz_hyper_reset", me="Emz", scene=dict(foes=[((1.5, 0), 1.0, "Edgar")], sup=True), expect="none"),
    dict(rule="emz_vs_outrange", me="Emz", scene=dict(foes=[((9, 0), 1.0, "Piper")], grid=dict(wall=[(0, 2, 2, 3)])), expect="move"),
    dict(rule="emz_vs_outrange", me="Emz", scene=dict(foes=[((9, 0), 1.0, "Piper"), ((4, 2), 1.0, "Bull")]), expect="target"),
    dict(rule="emz_vs_outrange", me="Emz", scene=dict(foes=[((5, 0), 1.0, "Piper")]), expect="none"),
    dict(rule="emz_super_bush_reveal", me="Emz", scene=dict(sup=True, grid=dict(bush=[(5, -1, 7, 1)])), steps=2,
         mem={"seen": [dict(x=6.0, y=0.0, t=0.0, name="Colt", bush=True)]}, expect="fire"),
    dict(rule="emz_super_bush_reveal", me="Emz", scene=dict(sup=False, grid=dict(bush=[(5, -1, 7, 1)])), steps=2,
         mem={"seen": [dict(x=6.0, y=0.0, t=0.0, name="Colt", bush=True)]}, expect="none"),
    dict(rule="emz_trio_box_break", me="Emz", scene=dict(boxes=[(-4, 0)], mates=[((1, 1), 1.0, "Colt")], team=2), expect="fire"),
    dict(rule="emz_trio_box_break", me="Emz", scene=dict(boxes=[(-4, 0)], foes=[((5, 0), 1.0, "Colt")], team=2), expect="none"),
    dict(rule="emz_vs_tank_cloud", me="Emz", scene=dict(foes=[((3, 0), 1.0, "Hank")], vel={0: (-2.5, 0)}, sup=True), expect="fire"),
    dict(rule="emz_vs_tank_cloud", me="Emz", scene=dict(foes=[((3, 0), 1.0, "Hank")], vel={0: (2.5, 0)}, sup=True), expect="none"),
    dict(rule="emz_vs_lily_hyper", me="Emz", scene=dict(foes=[((6, 0), 1.0, "Lily")], grid=dict(wall=[(0, 2, 2, 3)])), expect="move"),
    dict(rule="emz_vs_lily_hyper", me="Emz", scene=dict(foes=[((2, 0), 1.0, "Lily")], sup=True), expect="fire"),
]
