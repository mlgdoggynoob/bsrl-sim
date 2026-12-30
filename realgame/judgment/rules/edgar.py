"""Edgar's judgment rules (bsrl dev/docs/judgment/brawlers/Edgar.md, section Rules). Gadget / star power kind: read from
w.loadout (or w.mem.state["loadout"] where the runner put it there); unknown -> the kind-specific rules do not play.
Enemy super readiness is not observable: rules that respect an enemy super assume it may be ready."""
import math
import numpy as np
from realgame.judgment.core import keep, rule, go, go_to, stay, hold, fire, sup, gadget, hyper, aim_at, Dec, NONE, _BLOCK

ME = "Edgar"
COUNTERS = ("R-T", "Gus", "Bull", "El Primo", "Lou", "Gale", "Amber", "Vince", "Maisie", "Chester", "Cordelius", "Otis")


def _lo(w):
    """the loadout from Mem when the runner left it there (checks do); then w.gadget_is / w.star_is read it"""
    if w.loadout is None and isinstance(w.mem.state.get("loadout"), dict): w.loadout = w.mem.state["loadout"]
    return w


def _named(w, d, names):
    return sorted([k for k in w.within(d) if w.ename(k) in names], key=lambda j: w.d[j])


def _toward_me(w, k, v=0.5):
    d = max(float(w.d[k]), 1e-6)
    return float(-(w.vel[k, 0] * w.xy[k, 0] + w.vel[k, 1] * w.xy[k, 1]) / d) > v


def _apart(w, a, b):
    return float(math.hypot(*(w.xy[a] - w.xy[b])))


def _keep_super(w, k, why, move=None):
    """fill the fire channel so no later rule supers: the punch when it lands, else no fire this decision"""
    return keep(why, move=move)


def _gate(w, P, k):
    """edgar_vault_gate's test: k within super range, not in a group, and low / a thrower or marksman"""
    if w.d[k] > P.v("edgar_vault_gate", "6.67"): return False
    if any(j != k and _apart(w, j, k) <= P.v("edgar_vault_gate", "4") for j in w.foes): return False
    return bool(w.ehp[k] < P.v("edgar_vault_gate", "0.5") or (w.known[k] and (w.thrown[k] or w.eclass(k) in ("marksman", "artillery"))))


# -- P1
@rule("edgar_letsfly_escape")
def edgar_letsfly_escape(w, P):
    # hp < 0.35, an enemy within 4, Let's Fly ready, a wall within 6.67 away from them and nearer than every enemy -> gadget at it
    if not w.gad or w.hp >= P.v("edgar_letsfly_escape", "0.35") or not _lo(w).gadget_is("Let's Fly", "Lets Fly"): return None
    near = w.within(P.v("edgar_letsfly_escape", "4"))
    if not near: return None
    dmin = min(w.d[k] for k in w.foes)
    cx, cy = w.centre(near)
    ok = _BLOCK[w.g] & (w.td <= P.v("edgar_letsfly_escape", "6.67")) & (w.td < dmin - 0.5) & (w.ox * cx + w.oy * cy < 0)   # 0.5: clearly nearer
    pk = w.tile_pick(ok, w.td)
    if pk is None: return None
    return gadget(pk, "hp %.0f%%, enemy %.0f tiles: Let's Fly to the wall" % (100 * w.hp, dmin))


# -- P2 (combo / veto rules first: at one priority the earlier registered rule takes the channel)
@rule("edgar_third_party_jump")
def edgar_third_party_jump(w, P):
    # two enemies (or an enemy and my mate) fighting, the weaker below 0.5 within 6.67, super ready -> Vault onto it
    if not w.sup: return None
    best = None
    for k in w.foes:
        fighting = any(j != k and _apart(w, j, k) <= 7.0 for j in list(w.foes) + list(w.mates))   # 7: within each other's guns
        if fighting and w.ehp[k] < P.v("edgar_third_party_jump", "0.5") and (best is None or w.ehp[k] < w.ehp[best]): best = int(k)
    if best is None: return None
    k = best
    if w.d[k] <= P.v("edgar_third_party_jump", "6.67"):
        return sup(k, "third party: Vault onto %s at %.0f%%" % (w.ename(k) or "enemy", 100 * w.ehp[k]), target=k)
    if w.d[k] <= 10.0:                                                            # 10: close enough to sneak in
        lo = P.v("edgar_third_party_jump", "6")
        return go_to(w.cover([k], 4) or w.band(k, lo - 1.0, lo), "creeping to 6 tiles of the fight", target=k)
    return None


@rule("edgar_hard_landing_finish")
def edgar_hard_landing_finish(w, P):
    # Hard Landing, super ready, an enemy within 6.67 with hp points <= the landing (2680 direct) -> Vault right on it
    if not w.sup or not _lo(w).star_is("Hard Landing"): return None
    ks = [k for k in w.within(P.v("edgar_hard_landing_finish", "6.67")) if w.hit_points(k) <= P.v("edgar_hard_landing_finish", "2680")]
    if not ks: return None
    k = min(ks, key=lambda j: w.hit_points(j))
    return sup(k, "Hard Landing kills %s: Vault on it" % (w.ename(k) or "enemy"), target=k)


@rule("edgar_letsfly_super_chain")
def edgar_letsfly_super_chain(w, P):
    # Let's Fly + super ready, the target passes the vault gate, a wall / brawler in reach on its side -> gadget toward it
    if not (w.gad and w.sup) or not _lo(w).gadget_is("Let's Fly", "Lets Fly"): return None
    k = w.target
    if k is None or w.d[k] < 2.0 or not _gate(w, P, k): return None               # 2: already on it, just punch
    return gadget(k, "Let's Fly toward %s, Vault on landing" % (w.ename(k) or "enemy"))


@rule("edgar_vault_gate")
def edgar_vault_gate(w, P):
    # super ready, an enemy within 6.67 -> Vault only on a lone target that is low / a thrower / a marksman; else hold it
    if not w.sup: return None
    ks = w.within(P.v("edgar_vault_gate", "6.67"))
    if not ks: return None
    ok = [k for k in ks if _gate(w, P, k)]
    if ok:
        k = min(ok, key=lambda j: w.ehp[j])
        return sup(k, "Vault onto %s (%.0f%%, alone)" % (w.ename(k) or "enemy", 100 * w.ehp[k]), target=k)
    k = w.target if w.target is not None else w.nearest()
    return _keep_super(w, k, "%s %.0f tiles at %.0f%%, not busy: holding the jump" % (w.ename(k) or "enemy", w.d[k], 100 * w.ehp[k]))


@rule("edgar_hardcore_entry")
def edgar_hardcore_entry(w, P):
    # Hardcore ready, an enemy within 8, I step toward it into the fight -> Hardcore as I enter, not earlier
    if not w.gad or not _lo(w).gadget_is("Hardcore"): return None
    k = w.nearest()
    if k is None or w.d[k] > P.v("edgar_hardcore_entry", "8") or w.d[k] > w.rng + 1.0: return None   # rng + 1: entering punch range
    if float(w.myvel @ w.xy[k]) <= 0 and not _toward_me(w, k): return None        # closing on each other
    return gadget(k, "entering on %s: Hardcore shield" % (w.ename(k) or "enemy"))


# -- P3
@rule("edgar_wait_shelly_super")
def edgar_wait_shelly_super(w, P):
    # a known Shelly / Buster within 8, her super maybe ready -> no Vault on her; stay beyond 7.67 + 1 in cover
    ks = _named(w, P.v("edgar_wait_shelly_super", "8"), ("Shelly", "Buster"))
    if not ks: return None
    k = ks[0]; lo = P.v("edgar_wait_shelly_super", "7.67") + P.v("edgar_wait_shelly_super", "1")
    pk = w.cover([k], 4)
    if pk is None or math.hypot(pk[0] - w.xy[k, 0], pk[1] - w.xy[k, 1]) < lo: pk = w.band(k, lo, lo + 1.5)
    mv = None if pk is None else ("to", float(pk[0]), float(pk[1]))
    if not w.sup: return go_to(pk, "%s may have her super: staying out of it" % w.ename(k))
    return _keep_super(w, k, "%s may have her super: no Vault on her" % w.ename(k), move=mv)


@rule("edgar_mirror_backpedal")
def edgar_mirror_backpedal(w, P):
    # a known enemy Edgar within 3 moving toward me -> back off punching; at hp < 0.5 keep my Vault
    ks = [k for k in _named(w, P.v("edgar_mirror_backpedal", "3"), ("Edgar",)) if _toward_me(w, k)]
    if not ks: return None
    k = ks[0]; mv = w.away(k, 1.5)
    mvd = None if mv is None else ("to", float(mv[0]), float(mv[1]))
    if w.bars >= 1 and w.d[k] <= w.rng and w.los(k): return fire(k, "mirror Edgar: punching backward", move=mvd, target=k)
    if w.sup and w.hp < P.v("edgar_mirror_backpedal", "0.5"): return _keep_super(w, k, "mirror Edgar: keeping my Vault", move=mvd)
    return Dec("mirror Edgar: backing off", move=mvd, target=k) if mvd else None


@rule("edgar_counter_avoid")
def edgar_counter_avoid(w, P):
    # a known counter above 0.5 within 8 -> no Vault on it, keep 7+ and cover; a finish (< 0.25) or the gate opens it
    ks = [k for k in _named(w, P.v("edgar_counter_avoid", "8"), COUNTERS) if w.ehp[k] > P.v("edgar_counter_avoid", "0.5")]
    if not ks: return None
    k = ks[0]
    if w.ehp[k] < P.v("edgar_counter_avoid", "0.25") or (w.sup and _gate(w, P, k)): return None
    lo = P.v("edgar_counter_avoid", "7")
    pk = w.cover([k], 4)
    if pk is None or math.hypot(pk[0] - w.xy[k, 0], pk[1] - w.xy[k, 1]) < lo: pk = w.band(k, lo, lo + 1.5)
    mv = None if pk is None else ("to", float(pk[0]), float(pk[1]))
    if not w.sup: return go_to(pk, "%s counters me: keeping 7+ tiles" % w.ename(k))
    return _keep_super(w, k, "%s counters me: no Vault" % w.ename(k), move=mv)


@rule("edgar_charge_on_tank")
def edgar_charge_on_tank(w, P):
    # super not ready, a known Frank / Meg within 2, hp >= 0.5, nobody else within 6 -> keep punching it for the super
    if w.sup or w.hp < P.v("edgar_charge_on_tank", "0.5"): return None
    ks = _named(w, P.v("edgar_charge_on_tank", "2"), ("Frank", "Meg"))
    if not ks or len(w.within(P.v("edgar_charge_on_tank", "6"))) > 1: return None
    k = ks[0]; mv = w.toward(k, 0.8)
    mvd = None if mv is None else ("to", float(mv[0]), float(mv[1]))
    if w.bars >= 1 and w.d[k] <= w.rng and w.los(k): return fire(k, "punching %s to charge the super" % w.ename(k), move=mvd, target=k)
    return Dec("sticking to %s for the super" % w.ename(k), move=mvd, target=k) if mvd else None


@rule("edgar_hardcore_vs_edgar")
def edgar_hardcore_vs_edgar(w, P):
    # a known enemy Edgar within 6, Hardcore ready, both below 0.4 -> Hardcore now
    if not w.gad or not _lo(w).gadget_is("Hardcore") or w.hp >= P.v("edgar_hardcore_vs_edgar", "0.4"): return None
    ks = [k for k in _named(w, P.v("edgar_hardcore_vs_edgar", "6"), ("Edgar",)) if w.ehp[k] < P.v("edgar_hardcore_vs_edgar", "0.4", 1)]
    if not ks: return None
    return gadget(ks[0], "mirror Edgar, both low: Hardcore")


@rule("edgar_chase_reverse")
def edgar_chase_reverse(w, P):
    # an enemy within 4 chasing me (walking at me), I am moving away from it -> turn round and punch it
    ks = [k for k in w.within(P.v("edgar_chase_reverse", "4")) if _toward_me(w, k) and float(w.myvel @ w.xy[k]) < 0]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j]); mv = w.toward(k, 0.8)
    mvd = None if mv is None else ("to", float(mv[0]), float(mv[1]))
    if w.bars >= 1 and w.d[k] <= w.rng and w.los(k): return fire(k, "%s chasing: turning on it" % (w.ename(k) or "enemy"), move=mvd, target=k)
    return Dec("%s chasing: turning round" % (w.ename(k) or "enemy"), move=mvd, target=k) if mvd else None


# -- P4
@rule("edgar_side_draw")
def edgar_side_draw(w, P):
    # team mode, a mate fighting, no target passes the gate, no bush entry near the target -> 4-6 tiles to the side of the mate's line
    if not len(w.mates) or not len(w.foes): return None
    if w.sup and any(_gate(w, P, k) for k in w.foes): return None
    m = w.nearest(w.mates)
    k = min(w.foes, key=lambda j: _apart(w, j, m))
    if _apart(w, k, m) > 9.0: return None                                         # 9: the mate is in a fight
    kx, ky = w.xy[k]
    if (w.bush & (np.hypot(w.ox - kx, w.oy - ky) <= P.v("edgar_side_draw", "6.67"))).any(): return None
    lx, ly = w.xy[m] - w.xy[k]; n = max(math.hypot(lx, ly), 1e-6)
    side = np.array([-ly, lx]) / n                                                # perpendicular to the mate's line of fire
    if float(side @ (-w.xy[k])) < 0: side = -side                                 # my side of that line
    dist = P.v("edgar_side_draw", "4") + 1.0                                      # 4-6 tiles: the middle
    px, py = w.xy[k] + side * dist
    return go_to(w.band((float(px), float(py)), 0.0, 1.5), "beside my mate's line of fire, waiting for the super")


# -- P5
@rule("edgar_lurk_for_jump")
def edgar_lurk_for_jump(w, P):
    # super not ready, no enemy within 8, a bush within 6 -> hide in it and let the super fill (boxes only with no enemy seen)
    if w.sup or not len(w.foes) or w.within(P.v("edgar_lurk_for_jump", "8")): return None
    if w.inbush: return stay("lurking in the bush for the super")
    return go_to(w.bush_near(int(P.v("edgar_lurk_for_jump", "6"))), "to a bush: waiting for the super")


SKIPPED = {
    "edgar_showdown_camp_centre": "needs the map centre (not in the 25x25 local grid)",
    "edgar_letsfly_opening": "3v3 only (match start in Brawl Ball / Heist / Gem Grab)",
    "edgar_vault_dodge": "needs NEW:enemy_super_used (which shot is a big shot / a super)",
    "edgar_slowed_group_jump": "needs NEW:status (a mate's slow / stun landed)",
    "edgar_shelly_zone_hardcore": "needs NEW:enemy_zone_active and NEW:enemy_super_ready",
    "edgar_aim_past_summon": "pure aim: the player always aims at the brawler row, never a summon",
}

_LF = {"loadout": {"gadget": "Let's Fly"}}
_HC = {"loadout": {"gadget": "Hardcore"}}
CHECKS = [
    dict(rule="edgar_letsfly_escape", me=ME, scene=dict(foes=[((3, 0), 1.0, "Bull")], hp=0.2, gadget=True, grid=dict(wall=[(-2, -1, -2, 1)])), mem={"state": _LF}, expect="fire"),
    dict(rule="edgar_letsfly_escape", me=ME, scene=dict(foes=[((3, 0), 1.0, "Bull")], hp=0.2, gadget=True, grid=dict(wall=[(5, -1, 5, 1)])), mem={"state": _LF}, expect="none"),
    dict(rule="edgar_third_party_jump", me=ME, scene=dict(foes=[((5, 0), 0.3, "Colt"), ((8, 2), 1.0, "Shelly")], sup=True), expect="fire"),
    dict(rule="edgar_third_party_jump", me=ME, scene=dict(foes=[((5, 0), 0.3, "Colt")], sup=True), expect="none"),
    dict(rule="edgar_hard_landing_finish", me=ME, scene=dict(foes=[((5, 0), 0.3, "Piper")], sup=True), mem={"state": {"loadout": {"star": "Hard Landing"}}}, expect="fire"),
    dict(rule="edgar_letsfly_super_chain", me=ME, scene=dict(foes=[((5, 0), 0.3, "Piper")], sup=True, gadget=True), mem={"state": _LF}, expect="fire"),
    dict(rule="edgar_vault_gate", me=ME, scene=dict(foes=[((5, 0), 0.3, "Colt")], sup=True), expect="fire"),
    dict(rule="edgar_vault_gate", me=ME, scene=dict(foes=[((5, 0), 0.9, "Colt")], sup=True), expect="fire"),   # holds: the veto fills fire
    dict(rule="edgar_vault_gate", me=ME, scene=dict(foes=[((9, 0), 0.3, "Colt")], sup=True), expect="none"),
    dict(rule="edgar_hardcore_entry", me=ME, scene=dict(foes=[((2.5, 0), 1.0, "Colt")], vel={0: (-2.0, 0.0)}, gadget=True), mem={"state": _HC}, expect="fire"),
    dict(rule="edgar_hardcore_entry", me=ME, scene=dict(foes=[((7, 0), 1.0, "Colt")], gadget=True), mem={"state": _HC}, expect="none"),
    dict(rule="edgar_wait_shelly_super", me=ME, scene=dict(foes=[((6, 0), 1.0, "Shelly")]), expect="move"),
    dict(rule="edgar_mirror_backpedal", me=ME, scene=dict(foes=[((2, 0), 1.0, "Edgar")], vel={0: (-2.0, 0.0)}), expect="move"),
    dict(rule="edgar_mirror_backpedal", me=ME, scene=dict(foes=[((2, 0), 1.0, "Edgar")]), expect="none"),
    dict(rule="edgar_counter_avoid", me=ME, scene=dict(foes=[((5, 0), 1.0, "Bull")]), expect="move"),
    dict(rule="edgar_counter_avoid", me=ME, scene=dict(foes=[((5, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="edgar_charge_on_tank", me=ME, scene=dict(foes=[((1.5, 0), 1.0, "Frank")]), expect="fire"),
    dict(rule="edgar_hardcore_vs_edgar", me=ME, scene=dict(foes=[((3, 0), 0.3, "Edgar")], hp=0.3, gadget=True), mem={"state": _HC}, expect="fire"),
    dict(rule="edgar_chase_reverse", me=ME, scene=dict(foes=[((-1.5, 0), 1.0, "Colt")], vel={0: (2.0, 0.0)}), expect="none"),   # positive needs my own velocity: scene() cannot set it
    dict(rule="edgar_lurk_for_jump", me=ME, scene=dict(foes=[((11, 0), 1.0, "Colt")], grid=dict(bush=[(-3, -1, -2, 1)])), expect="move"),
    dict(rule="edgar_lurk_for_jump", me=ME, scene=dict(grid=dict(bush=[(-3, -1, -2, 1)])), expect="none"),
    dict(rule="edgar_side_draw", me=ME, scene=dict(foes=[((6, 0), 1.0, "Colt")], mates=[((0, 5), 1.0, "Piper")], team=2), expect="move"),
]
