"""Bull's judgment rules (bsrl dev/docs/judgment/brawlers/Bull.md, section Rules). Gadget / star power kind: read from
w.loadout (or w.mem.state["loadout"] where the runner put it there); unknown -> the kind-specific rules do not play."""
import math
import numpy as np
from realgame.judgment.core import keep, rule, go, go_to, stay, hold, fire, sup, gadget, hyper, aim_at, Dec, NONE, SUPER, GADGET, _BLOCK

ME = "Bull"
SQUISHY = ("marksman", "artillery", "support", "assassin")


def _lo(w):
    """the loadout from Mem when the runner left it there (checks do); then w.gadget_is / w.star_is read it"""
    if w.loadout is None and isinstance(w.mem.state.get("loadout"), dict): w.loadout = w.mem.state["loadout"]
    return w


def _is(w, k, *names):
    return w.ename(k) in names


def _toward_me(w, k, v=0.5):
    """enemy row k walks toward me (velocity component toward me > v tiles / s)"""
    d = max(float(w.d[k]), 1e-6)
    return float(-(w.vel[k, 0] * w.xy[k, 0] + w.vel[k, 1] * w.xy[k, 1]) / d) > v


def _keep_super(w, k, why):
    """keep the super / gadget (core.keep); the main attack still plays"""
    return keep(why)


def _ago(w, kind):
    t = w.mem.last_fire.get(kind)
    return math.inf if t is None else w.t - t


def _solid_at(w, x, y):
    r, c = w._cell(x, y); G = w.g.shape[0]
    return not (0 <= r < G and 0 <= c < G) or bool(_BLOCK[w.g[r, c]]) or bool(w.edge[r, c])


# -- P0
@rule("bull_escape_charge")
def bull_escape_charge(w, P):
    # hp < 0.35, an enemy within its range + 1, super ready, no finish in reach -> charge away toward a bush, >= 3 from gas
    if not w.sup or w.hp >= P.v("bull_escape_charge", "0.35") or not len(w.foes): return None
    if any(w.finish(k) for k in w.foes): return None
    near = [int(k) for k in w.foes if w.d[k] <= (w.erng[k] if w.known[k] else w.rng) + P.v("bull_escape_charge", "1")]
    if not near: return None
    gas_ok = w.dist_to(w.poison) >= P.v("bull_escape_charge", "3")
    dm = np.min([np.hypot(w.ox - w.xy[k, 0], w.oy - w.xy[k, 1]) for k in near], 0)
    now = min(w.d[k] for k in near)
    ok = w.walk & gas_ok & (w.td <= w.srng) & (w.td >= 3.0) & (dm > now + 2.0)     # 3 / 2 tiles: a real move away
    pk = w.tile_pick(ok & w.bush, -dm) if (ok & w.bush).any() else w.tile_pick(ok, -dm)
    if pk is None: return None
    return sup(pk, "hp %.0f%%, %s %.0f tiles: charging away" % (100 * w.hp, w.ename(near[0]) or "enemy", now), dist=1.0)


# -- P1
@rule("bull_stomper_surrounded")
def bull_stomper_surrounded(w, P):
    # 2+ enemies within 3 tiles, Stomper ready -> gadget (slow all), then fire at the lowest
    if not w.gad or not _lo(w).gadget_is("Stomper"): return None
    near = w.within(P.v("bull_stomper_surrounded", "3"))
    if len(near) < P.v("bull_stomper_surrounded", "2"): return None
    k = min(near, key=lambda j: w.ehp[j])
    return gadget(k, "%d enemies within 3 tiles: Stomper" % len(near), target=k)


@rule("bull_super_wall_shield")
def bull_super_wall_shield(w, P):
    # hp low, an enemy behind a wall that blocks its line to me, super ready -> super through the wall at it
    if not w.sup or w.hp >= 0.4: return None                                     # "low": the class retreat cutoff 0.4
    ks = [int(k) for k in w.foes if w.wall[k] and w.d[k] <= w.srng]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j])
    return sup(k, "hp %.0f%%, %s behind a wall: charging through it" % (100 * w.hp, w.ename(k) or "enemy"))


# -- P2 (veto / combo rules first: at one priority the earlier registered rule takes the channel)
@rule("bull_hyper_dive")
def bull_hyper_dive(w, P):
    # hyper + super ready, 1-3 enemies within 11 tiles, one below 0.6 -> hypercharge + super at the weakest
    combo = w.mem.since("bull_hyper_dive") < 1.0                                  # the super follows the hyper (1 s)
    if not w.sup or not (w.hyp or combo): return None
    ks = w.within(P.v("bull_hyper_dive", "11"))
    if not (P.v("bull_hyper_dive", "1") <= len(ks) <= 3): return None
    k = min(ks, key=lambda j: w.ehp[j])
    if w.ehp[k] >= P.v("bull_hyper_dive", "0.6"): return None
    if w.hyp:
        w.mem.mark("bull_hyper_dive"); return hyper("hypercharge: diving %s at %.0f%%" % (w.ename(k) or "enemy", 100 * w.ehp[k]), target=k)
    return sup(k, "hyper super through them at %s" % (w.ename(k) or "the weakest"), target=k)


@rule("bull_hyper_vs_damage_dealer")
def bull_hyper_vs_damage_dealer(w, P):
    # hyper + super ready, a known damage dealer within 11 tiles that outguns me at range -> hypercharge + super at it
    combo = w.mem.since("bull_hyper_vs_damage_dealer") < 1.0
    if not w.sup or not (w.hyp or combo): return None
    ks = [int(k) for k in w.within(P.v("bull_hyper_vs_damage_dealer", "11")) if w.known[k] and w.eclass(k) == "damage_dealer"
          and w.erng[k] > w.rng + 1.5]                                           # outguns me: 1.5+ tiles more range
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j])
    if w.hyp:
        w.mem.mark("bull_hyper_vs_damage_dealer"); return hyper("hypercharge on %s" % (w.ename(k) or "enemy"), target=k)
    return sup(k, "hyper super at %s" % (w.ename(k) or "enemy"), target=k)


@rule("bull_stomper_delay_fire")
def bull_stomper_delay_fire(w, P):
    # just used super + Stomper on a target within 2.67 tiles, my hp > 0.4 -> wait 0.3 s before the first volley
    if not _lo(w).gadget_is("Stomper") or _ago(w, SUPER) > 2.5: return None      # 2.5 s: the charge + the stomp
    if _ago(w, GADGET) >= P.v("bull_stomper_delay_fire", "0.3"): return None
    k = w.nearest()
    if k is None or w.d[k] > P.v("bull_stomper_delay_fire", "2.67") or w.hp <= P.v("bull_stomper_delay_fire", "0.4"): return None
    return hold("Stomper knockback: waiting 0.3 s for the volley")


@rule("bull_stomper_stun")
def bull_stomper_stun(w, P):
    # charge ended within the last 1 s, an enemy within 2.67, Stomper ready, the kill is likely -> gadget, then shells
    if not w.gad or not _lo(w).gadget_is("Stomper"): return None
    if _ago(w, SUPER) > P.v("bull_stomper_stun", "1") + 1.0: return None          # + 1 s: the charge's own run time
    k = w.nearest()
    if k is None or w.d[k] > P.v("bull_stomper_stun", "2.67"): return None
    if not (w.ehp[k] < P.v("bull_stomper_stun", "0.6") or w.hyp): return None
    if any(j != k and math.hypot(*(w.xy[j] - w.xy[k])) <= P.v("bull_stomper_stun", "5") for j in w.foes): return None
    return gadget(k, "charge landed on %s: Stomper" % (w.ename(k) or "enemy"), target=k)


@rule("bull_charge_landing_check")
def bull_charge_landing_check(w, P):
    # about to super at a target: skip if another enemy within 5 tiles of the landing and the target is not < 0.25, unless hyper
    k = w.target
    if not w.sup or w.hyp or k is None or w.d[k] > w.srng: return None
    if w.ehp[k] < P.v("bull_charge_landing_check", "0.25"): return None
    if not any(j != k and math.hypot(*(w.xy[j] - w.xy[k])) <= P.v("bull_charge_landing_check", "5") for j in w.foes): return None
    return _keep_super(w, k, "second enemy near %s's tile: no charge" % (w.ename(k) or "the target"))


@rule("bull_charge_through_cover")
def bull_charge_through_cover(w, P):
    # super ready, enemy 5.3-11 tiles behind a wall / bush, low or squishy -> super at its predicted tile
    if not w.sup: return None
    for k in sorted(w.foes, key=lambda j: w.d[j]):
        if not (P.v("bull_charge_through_cover", "5.3") <= w.d[k] <= w.srng): continue
        if not (w.wall[k] or w.on_bush(*w.xy[k])): continue
        if not (w.ehp[k] < P.v("bull_charge_through_cover", "0.5") or (w.known[k] and (w.eclass(k) in SQUISHY or w.erng[k] <= 5.5))): continue
        t = P.v("bull_charge_through_cover", "0.5", 1)
        x, y = w.xy[k] + w.vel[k] * t
        return sup((float(x), float(y)), "charging %s through cover" % (w.ename(k) or "enemy"), target=int(k))
    return None


@rule("bull_edge_stop_charge")
def bull_edge_stop_charge(w, P):
    # super ready, an enemy within 11 tiles with an unbreakable wall / the map edge right behind it -> charge so it stops there
    if not w.sup: return None
    for k in sorted(w.foes, key=lambda j: w.d[j]):
        if w.d[k] > P.v("bull_edge_stop_charge", "11") or w.d[k] < 1.0: continue
        ux, uy = w.xy[k] / w.d[k]; x, y = w.xy[k]
        if any(_solid_at(w, x + ux * s, y + uy * s) for s in (1.0, 1.5)):        # 1-1.5 tiles behind it: Bull stops beside it
            return sup(int(k), "%s backed by a wall: charge stops on it" % (w.ename(k) or "enemy"), target=int(k))
    return None


@rule("bull_low_hp_brawl")
def bull_low_hp_brawl(w, P):
    # hp 0.25-0.4, one weaker enemy within 3, nobody else within 6, not a burst damage dealer -> stay and fight point-blank
    if not (P.v("bull_low_hp_brawl", "0.25") <= w.hp <= 0.4): return None       # 0.4: the class retreat cutoff
    near = w.within(P.v("bull_low_hp_brawl", "3"))
    if len(near) != 1 or len(w.within(P.v("bull_low_hp_brawl", "6"))) > 1: return None
    k = near[0]
    if w.R[k] >= 1.0 or (w.known[k] and w.eclass(k) == "damage_dealer"): return None
    return go_to(w.toward(k, 0.8), "hp %.0f%% but %s is weaker: brawling" % (100 * w.hp, w.ename(k) or "enemy"), target=k)


@rule("bull_hold_vs_assassin")
def bull_hold_vs_assassin(w, P):
    # a known assassin within 5 tiles, my hp > 0.3, no second enemy within 6 -> stand and shoot, no retreat
    if w.hp <= P.v("bull_hold_vs_assassin", "0.3"): return None
    ks = [k for k in w.within(P.v("bull_hold_vs_assassin", "5")) if w.known[k] and w.eclass(k) == "assassin"]
    if not ks or len(w.within(P.v("bull_hold_vs_assassin", "6"))) > 1: return None
    k = ks[0]
    if w.d[k] <= w.rng and w.bars >= 1 and w.los(k):
        return fire(k, "%s diving me: standing and shooting" % (w.ename(k) or "assassin"), move=("stay",), target=k)
    return stay("%s diving me: holding my ground" % (w.ename(k) or "assassin"), target=k)


# -- P3
@rule("bull_bush_trigger")
def bull_bush_trigger(w, P):
    # in a bush, an enemy (not Shelly / Gale / long range) walking toward me, ammo >= 2 -> hold until 2.5 tiles, then all shells
    if not w.inbush or w.bars < P.v("bull_bush_trigger", "2"): return None
    k = w.nearest()
    if k is None or _is(w, k, "Shelly", "Gale") or (w.known[k] and w.erng[k] >= 8.0) or not _toward_me(w, k): return None   # 8: long range
    if w.d[k] > P.v("bull_bush_trigger", "2.5"):
        return hold("in the bush, %s %.1f tiles: waiting" % (w.ename(k) or "enemy", w.d[k]), move=("stay",))
    return fire(k, "%s in the trigger zone: all shells" % (w.ename(k) or "enemy"), target=k)


@rule("bull_avoid_knockback")
def bull_avoid_knockback(w, P):
    # a known Shelly / Gale / Chester within 6 tiles above 0.3, super not ready -> hold cover 6+ tiles away
    if w.sup: return None
    ks = [k for k in w.within(P.v("bull_avoid_knockback", "6")) if _is(w, k, "Shelly", "Gale", "Chester") and w.ehp[k] > P.v("bull_avoid_knockback", "0.3")]
    if not ks: return None
    k = ks[0]; lo = P.v("bull_avoid_knockback", "6", 1)
    pk = w.cover([k], 4)
    if pk is None or math.hypot(pk[0] - w.xy[k, 0], pk[1] - w.xy[k, 1]) < lo: pk = w.band(k, lo, lo + 1.5)
    return go_to(pk, "%s can knock me back: holding 6+ tiles" % w.ename(k))


@rule("bull_tbone_poke")
def bull_tbone_poke(w, P):
    # T-Bone ready, an enemy 3-6 tiles, my hp < 0.7 or it < 0.3; not while a low-hp star is on and I win up close -> gadget
    if not w.gad or not _lo(w).gadget_is("T-Bone"): return None
    ks = [k for k in w.foes if P.v("bull_tbone_poke", "3") <= w.d[k] <= 6.0]   # 6: the T-Bone throw reach
    if not ks: return None
    k = min(ks, key=lambda j: w.ehp[j])
    if not (w.hp < P.v("bull_tbone_poke", "0.7") or w.ehp[k] < P.v("bull_tbone_poke", "0.3")): return None
    if w.star_is("Tough Guy", "Berserker") and w.hp < P.frac("bull_tbone_poke", "40") and w.R[k] < 1.0: return None
    return gadget(k, "T-Bone at %s (heal + chip)" % (w.ename(k) or "enemy"))


@rule("bull_vs_stu_no_super")
def bull_vs_stu_no_super(w, P):
    # enemy Stu, my super ready (his ammo unknown: assume he has some) -> no super at him; another target if there is one
    k = w.target
    if not w.sup or k is None or not _is(w, k, "Stu"): return None
    other = [j for j in w.foes if j != k and w.d[j] <= w.srng and not _is(w, j, "Stu")]
    if other: return aim_at(min(other, key=lambda j: w.d[j]), "Stu dodges the charge: switching target")
    return _keep_super(w, k, "Stu dodges the charge: shotgun only")


@rule("bull_poke_outer_cone")
def bull_poke_outer_cone(w, P):
    # enemy 3-5.3 tiles, ammo 3, a poke (not a kill) -> aim 10-15 degrees off its centre
    k = w.target
    if k is None or not (P.v("bull_poke_outer_cone", "3") <= w.d[k] <= w.rng) or not w.los(k): return None
    if w.bars < P.v("bull_poke_outer_cone", "3", 1) - 1e-3 or w.finish(k) or w.R[k] < 1.0: return None   # R < 1: I want the kill
    a = math.atan2(w.xy[k, 1], w.xy[k, 0]) + math.radians(P.v("bull_poke_outer_cone", "10"))
    return fire((float(w.d[k] * math.cos(a)), float(w.d[k] * math.sin(a))), "poking %s with the cone edge" % (w.ename(k) or "enemy"))


@rule("bull_wall_peek_chip")
def bull_wall_peek_chip(w, P):
    # super not ready, an enemy within 5.3 across a wall, hp > 0.5 -> step out, one volley, back behind the wall
    if w.sup or w.hp <= P.v("bull_wall_peek_chip", "0.5"): return None
    k = w.target
    if k is None or w.d[k] > P.v("bull_wall_peek_chip", "5.3"): return None
    if w.wall[k]:
        if w.bars < 1: return None
        return go_to(w.band(k, 1.0, w.rng, los=True), "peeking round the wall at %s" % (w.ename(k) or "enemy"))
    if _ago(w, 1) < 0.6:                                                          # just fired (0.6 s): back behind the wall
        return go_to(w.cover([k], 3), "volley in: back behind the wall")
    return None


@rule("bull_vs_sniper_ambush_only")
def bull_vs_sniper_ambush_only(w, P):
    # a known sniper 6+ tiles away with an open lane -> no walk across the open; stay in cover
    ks = [int(k) for k in w.foes if w.known[k] and (w.eclass(k) == "marksman" or w.erng[k] >= 9.0)
          and w.d[k] >= P.v("bull_vs_sniper_ambush_only", "6") and w.los(k) and not w.on_bush(*w.xy[k])]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j])
    pk = w.cover([k], 4)
    return go_to(pk, "%s covers the open lane: staying in cover" % (w.ename(k) or "sniper")) if pk else stay("%s covers the open: not crossing" % (w.ename(k) or "sniper"))


SKIPPED = {
    "bull_3v3_hold_super": "3v3 only (Bounty / Heist)",
    "bull_bb_break_cover": "3v3 only (Brawl Ball)",
    "bull_super_chain": "needs the super's outcome (kill / wall stop), not in the obs",
    "bull_vs_rosa_shield": "needs NEW:enemy_super_active (Rosa's shield)",
    "bull_stomper_conserve": "needs NEW:own_gadget_charges",
}

_ST = {"loadout": {"gadget": "Stomper"}}
_TB = {"loadout": {"gadget": "T-Bone"}}
CHECKS = [
    dict(rule="bull_escape_charge", me=ME, scene=dict(foes=[((2, 0), 1.0, "Colt")], hp=0.2, sup=True), expect="fire"),
    dict(rule="bull_escape_charge", me=ME, scene=dict(foes=[((2, 0), 1.0, "Colt")], hp=0.6, sup=True), expect="none"),
    dict(rule="bull_stomper_surrounded", me=ME, scene=dict(foes=[((2, 0), 1.0, "Colt"), ((0, 2), 0.5, "Piper")], gadget=True), mem={"state": _ST}, expect="fire"),
    dict(rule="bull_stomper_surrounded", me=ME, scene=dict(foes=[((2, 0), 1.0, "Colt")], gadget=True), mem={"state": _ST}, expect="none"),
    dict(rule="bull_super_wall_shield", me=ME, scene=dict(foes=[((5, 0), 1.0, "Colt", True)], hp=0.3, sup=True), expect="fire"),
    dict(rule="bull_hyper_dive", me=ME, scene=dict(foes=[((8, 0), 0.4, "Colt")], sup=True, hyper=True), expect="fire"),
    dict(rule="bull_hyper_dive", me=ME, scene=dict(foes=[((8, 0), 0.9, "Colt")], sup=True, hyper=True), expect="none"),
    dict(rule="bull_hyper_vs_damage_dealer", me=ME, scene=dict(foes=[((8, 0), 1.0, "Colt")], sup=True, hyper=True), expect="fire"),
    dict(rule="bull_stomper_delay_fire", me=ME, scene=dict(foes=[((2, 0), 0.8, "Colt")]), mem={"state": _ST, "last_fire": {2: -1.0, 3: 0.0}}, expect="hold"),
    dict(rule="bull_stomper_stun", me=ME, scene=dict(foes=[((2, 0), 0.5, "Colt")], gadget=True), mem={"state": _ST, "last_fire": {2: -0.5}}, expect="fire"),
    dict(rule="bull_stomper_stun", me=ME, scene=dict(foes=[((2, 0), 0.5, "Colt"), ((4, 0), 0.5, "Piper")], gadget=True), mem={"state": _ST, "last_fire": {2: -0.5}}, expect="none"),
    dict(rule="bull_charge_landing_check", me=ME, scene=dict(foes=[((4, 0), 0.8, "Colt"), ((6, 1), 1.0, "Piper")], sup=True), expect="fire"),
    dict(rule="bull_charge_landing_check", me=ME, scene=dict(foes=[((4, 0), 0.8, "Colt")], sup=True), expect="none"),
    dict(rule="bull_charge_through_cover", me=ME, scene=dict(foes=[((8, 0), 0.4, "Colt", True)], sup=True), expect="fire"),
    dict(rule="bull_charge_through_cover", me=ME, scene=dict(foes=[((8, 0), 0.4, "Colt")], sup=True), expect="none"),
    dict(rule="bull_edge_stop_charge", me=ME, scene=dict(foes=[((6, 0), 1.0, "Colt")], sup=True, grid=dict(wall=[(7, -1, 8, 1)])), expect="fire"),
    dict(rule="bull_edge_stop_charge", me=ME, scene=dict(foes=[((6, 0), 1.0, "Colt")], sup=True), expect="none"),
    dict(rule="bull_low_hp_brawl", me=ME, scene=dict(foes=[((2, 0), 0.2, "Piper")], hp=0.3), expect="move"),
    dict(rule="bull_hold_vs_assassin", me=ME, scene=dict(foes=[((3, 0), 1.0, "Mortis")], hp=0.6), expect="fire"),
    dict(rule="bull_hold_vs_assassin", me=ME, scene=dict(foes=[((3, 0), 1.0, "Mortis"), ((5, 2), 1.0, "Colt")], hp=0.6), expect="none"),
    dict(rule="bull_bush_trigger", me=ME, scene=dict(foes=[((5, 0), 1.0, "Mortis")], vel={0: (-2.0, 0.0)}, inbush=True), expect="hold"),
    dict(rule="bull_bush_trigger", me=ME, scene=dict(foes=[((2, 0), 1.0, "Mortis")], vel={0: (-2.0, 0.0)}, inbush=True), expect="fire"),
    dict(rule="bull_bush_trigger", me=ME, scene=dict(foes=[((5, 0), 1.0, "Shelly")], vel={0: (-2.0, 0.0)}, inbush=True), expect="none"),
    dict(rule="bull_avoid_knockback", me=ME, scene=dict(foes=[((4, 0), 1.0, "Shelly")]), expect="move"),
    dict(rule="bull_tbone_poke", me=ME, scene=dict(foes=[((4, 0), 1.0, "Colt")], hp=0.5, gadget=True), mem={"state": _TB}, expect="fire"),
    dict(rule="bull_tbone_poke", me=ME, scene=dict(foes=[((4, 0), 1.0, "Colt")], hp=0.5, gadget=True), expect="none"),
    dict(rule="bull_vs_stu_no_super", me=ME, scene=dict(foes=[((4, 0), 1.0, "Stu")], sup=True), expect="fire"),
    dict(rule="bull_poke_outer_cone", me=ME, scene=dict(foes=[((4, 0), 1.0, "Frank")]), expect="fire"),
    dict(rule="bull_wall_peek_chip", me=ME, scene=dict(foes=[((4, 0), 1.0, "Colt", True)], grid=dict(wall=[(2, -1, 2, 1)])), expect="move"),
    dict(rule="bull_vs_sniper_ambush_only", me=ME, scene=dict(foes=[((9, 0), 1.0, "Piper")]), expect="move"),
    dict(rule="bull_vs_sniper_ambush_only", me=ME, scene=dict(foes=[((4, 0), 1.0, "Piper")]), expect="none"),
]
