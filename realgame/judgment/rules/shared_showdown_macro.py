"""Shared topic showdown_macro (bsrl dev/docs/judgment/shared/showdown_macro.md): the Showdown game plan every brawler
follows: gas and regen, rotation exits, the sandwich, boxes and cubes, cube standing, game phase, third party, chasing,
the endgame, duo teamplay. Every brawler plays these (shared layer). "Players left" = teams left x team size; a "hit"
= my hp dropped within the last second (Mem.hit_t). Fire "hold all" = Dec fire (NONE, ..): it takes the fire channel so
no later rule uses the super / gadget either (core has no helper for it)."""
import math
import numpy as np
from realgame import obs_v5 as O
from realgame import planner as PL
from realgame.judgment import core as C
from realgame.judgment.core import quiet, rule, go, go_to, stay, hold, fire, sup, aim_at, Dec, NONE


# ------------------------------------------------------------------ helpers
def _mv(pk):
    return None if pk is None else ("to", float(pk[0]), float(pk[1]))


def _hold_all(why, **kw):
    return quiet(why, **kw)


def _hit(w, s=1.0):
    return w.mem.t - w.mem.hit_t <= s


def _players(w):
    return w.left * w.team


def _start(w):
    return w.left >= O.LEFT0.get(w.team, 10) - 1e-3


def _dxy(w, a, b):
    return float(math.hypot(*(w.xy[a] - w.xy[b])))


def _others_near(w, k, d):
    return [int(j) for j in w.foes if j != k and _dxy(w, j, k) <= d]


def _nb(m):
    """(G, G) count of the 8 neighbours where mask m is True (outside the grid counts as True)"""
    p = np.ones((m.shape[0] + 2, m.shape[1] + 2), bool); p[1:-1, 1:-1] = m; G = m.shape[0]
    return sum(p[1 + dr:1 + dr + G, 1 + dc:1 + dc + G].astype(int) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc)


def _wall_beside(w):
    return _nb(C._BLOCK[w.g]) > 0


def _gd(w):
    return w.dist_to(w.poison)


def _name(w, k):
    return w.ename(k) or "enemy"


def _in_tool_range(w, k):
    return w.d[k] <= w.rng and (w.los(k) or w.thrower)


# ------------------------------------------------------------------ gas, rotation, position
@rule("sd_gas_regen_blocked")
def sd_gas_regen_blocked(w, P):
    # hp < 0.6 and the gas under me or within 1 tile -> leave it first (no regen in the gas)
    if w.hp >= P.frac("sd_gas_regen_blocked", "0.6") or w.gas_d > P.v("sd_gas_regen_blocked", "1"): return None
    ok = w.walk & np.isfinite(w.steps) & (_gd(w) >= 2.0)        # 2 tiles clear of the gas: out of it, not on its rim
    return go_to(w.reach_pick(ok) if ok.any() else None, "hp %.0f%% in the gas: no regen here, leaving" % (100 * w.hp))


@rule("sd_rotate_no_trap")
def sd_rotate_no_trap(w, P):
    # gas within rotate's 5 + 2 tiles and I stand in a choke (<= 2 wide) or a pocket (>= 6 of 8 blocked) -> rotate now
    if w.gas_d > P.v("sd_rotate_no_trap", "5") + P.v("sd_rotate_no_trap", "2", 2): return None
    r, c = PL._C, PL._C; blk = _nb(~w.walk)
    def run(dr, dc):
        n = 0
        while n < 3 and 0 <= r + dr * (n + 1) < w.g.shape[0] and 0 <= c + dc * (n + 1) < w.g.shape[1] and w.walk[r + dr * (n + 1), c + dc * (n + 1)]: n += 1
        return n
    width = 1 + min(run(0, 1) + run(0, -1), run(1, 0) + run(-1, 0))
    pocket = blk[r, c] >= P.v("sd_rotate_no_trap", "6") * 8.0 / P.v("sd_rotate_no_trap", "8")
    if not (pocket or width <= P.v("sd_rotate_no_trap", "2", 0)): return None
    gd = _gd(w); p = np.full((gd.shape[0] + 2, gd.shape[1] + 2), -np.inf); p[1:-1, 1:-1] = np.where(w.walk, gd, -np.inf); G = gd.shape[0]
    exits = sum((p[1 + dr:1 + dr + G, 1 + dc:1 + dc + G] > gd).astype(int) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc)
    ok = w._ok() & (gd >= w.gas_d + 1.0) & (exits >= P.v("sd_rotate_no_trap", "2", 1)) & (blk < 6)
    return go_to(w.reach_pick(ok) if ok.any() else None, "gas %.0f tiles, I stand in a %s: rotating early" % (w.gas_d, "pocket" if pocket else "choke"))


@rule("sd_gas_edge_hold")
def sd_gas_edge_hold(w, P):
    # rotate / hold picks a tile, no fight: in the 5-7 tile band from the gas prefer a bush, else a tile by a wall
    if len(w.foes) or len(w.boxes) or len(w.cubes_at) or not w.poison.any(): return None
    lo = P.v("sd_gas_edge_hold", "5"); hi = lo + 2.0                # the rule's "5-7" band: 2 tiles wide
    if w.gas_d > hi + 2.0: return None                              # gas not near yet: rotate / farm decide
    gd = _gd(w); bush = w.bush; good = w._ok() & (gd >= lo) & (gd <= hi) & (w.steps <= 8) & (bush | _wall_beside(w))
    if not good.any(): return None
    if good[PL._C, PL._C] and (bush[PL._C, PL._C] or not (good & bush).any()): return stay("holding my spot %.0f tiles off the gas" % w.gas_d)
    pk = w.tile_pick(good, w.steps - 3.0 * bush)
    return go_to(pk, "gas %.0f tiles: holding the %s by the edge" % (w.gas_d, "bush" if w.on_bush(*pk) else "wall"))


@rule("sd_avoid_sandwich")
def sd_avoid_sandwich(w, P):
    # 2+ enemies on opposite sides (bearing difference > 120 deg), each within its reach + 3 -> slide out sideways
    F = [int(k) for k in w.foes if w.d[k] <= w.reach[k] + P.v("sd_avoid_sandwich", "3")]
    if len(F) < P.v("sd_avoid_sandwich", "2"): return None
    lim = math.radians(P.v("sd_avoid_sandwich", "120")); pair = None
    for i, a in enumerate(F):
        for b in F[i + 1:]:
            da = math.atan2(w.xy[a, 1], w.xy[a, 0]) - math.atan2(w.xy[b, 1], w.xy[b, 0])
            if abs((da + math.pi) % (2 * math.pi) - math.pi) > lim: pair = (a, b); break
        if pair: break
    if pair is None: return None
    a, b = pair; u = w.xy[b] - w.xy[a]; u = u / max(np.hypot(*u), 1e-6); n = (-u[1], u[0])
    off = np.abs((w.ox - w.xy[a, 0]) * n[0] + (w.oy - w.xy[a, 1]) * n[1])   # distance from the line between them
    ok = w._ok() & (w.steps >= 1) & (w.steps <= 5)
    if not ok.any(): return None
    cov = (w.bush | _wall_beside(w)).astype(float)
    return go_to(w.tile_pick(ok, -off + 0.3 * w.steps - 2.0 * cov), "%s and %s on both sides: sliding out of the crossfire" % (_name(w, a), _name(w, b)))


# ------------------------------------------------------------------ regen
@rule("sd_regen_hold_fire")
def sd_regen_hold_fire(w, P):
    # hp < 0.8, nobody within its reach + 2, gas >= 5 tiles -> no shots, bush / behind a wall until hp >= 0.9
    st = w.mem.state; on = st.get("sd_regen_hold_fire", False)
    on = (w.hp < P.frac("sd_regen_hold_fire", "0.8")) or (on and w.hp < P.frac("sd_regen_hold_fire", "0.9"))
    near = [k for k in w.foes if w.d[k] <= w.reach[k] + P.v("sd_regen_hold_fire", "2")]
    if not on or near or w.gas_d < P.v("sd_regen_hold_fire", "5"):
        st["sd_regen_hold_fire"] = False; return None
    st["sd_regen_hold_fire"] = True
    mv = ("stay",) if w.inbush else _mv(w.bush_near(5) or (w.cover() if len(w.foes) else None))
    return hold("hp %.0f%%, nobody near: holding fire to regen" % (100 * w.hp), move=mv)


# ------------------------------------------------------------------ boxes and cubes
@rule("sd_box_break_gate")
def sd_box_break_gate(w, P):
    # a box in view, no enemy within 6 tiles: break it only if it breaks before the nearest enemy can reach me
    if not len(w.boxes) or not len(w.foes) or w.within(P.v("sd_box_break_gate", "6")): return None
    k = w.nearest(); b = int(min(w.boxes, key=lambda j: w.d[j]))
    dps = max(w.wp["dmg"], 1.0) * (1.0 + 0.1 * w.cubes) / max(w.wp["reload"], 0.1)   # one bar per reload, +10 % a cube
    t_break = P.v("sd_box_break_gate", "4300") / dps
    t_enemy = max(w.d[k] - w.reach[k], 0.0) / max(w.speed(k), 2.5)                # 2.5 tiles / s: a usual move speed
    if t_break < t_enemy: return None
    alt = [int(j) for j in w.boxes if j != b and _dxy(w, j, k) > _dxy(w, b, k) + 3.0]
    pk = tuple(w.xy[min(alt, key=lambda j: w.d[j])]) if alt else w.flee([k], 2.0, 6.0)
    return go_to(pk, "box %.0f tiles: %.0f s to break, %s there in %.0f s: leaving it" % (w.d[b], t_break, _name(w, k), t_enemy))


@rule("sd_box_cover")
def sd_box_cover(w, P):
    # an enemy shoots at me, an unbroken box within 2 tiles, the enemy not piercing / splash -> box between us
    if not (_hit(w) or len(w.shots)) or not len(w.boxes) or not len(w.foes): return None
    bx = [int(j) for j in w.boxes if w.d[j] <= P.v("sd_box_cover", "2")]
    sh = [int(k) for k in w.foes if w.d[k] <= w.reach[k] and not w.thrown[k] and w.ename(k) not in ("Tara", "Sandy", "Penny")]
    if not bx or not sh: return None
    k = min(sh, key=lambda j: w.d[j]); b = min(bx, key=lambda j: w.d[j])
    u = w.xy[b] - w.xy[k]; u = u / max(np.hypot(*u), 1e-6); t = w.xy[b] + 1.2 * u   # 1.2 tiles behind the box
    if math.hypot(*t) < 0.5: return stay("behind the box from %s" % _name(w, k))
    return go(t[0], t[1], "%s %.0f tiles: using the box as cover" % (_name(w, k), w.d[k]))


@rule("sd_box_ambush")
def sd_box_ambush(w, P):
    # hidden, an enemy breaking a box within my range + 2, hp >= 0.6, ammo full -> hold fire until the box breaks
    if not len(w.boxes) or not len(w.foes): return None
    if not (w.inbush or all(w.wall[k] for k in w.foes)): return None
    if w.hp < P.frac("sd_box_ambush", "0.6") or w.bars < w.max_bars - 1e-3: return None
    for k in w.foes:                                                 # breaking = within 1.5 tiles of a box (proxy)
        if w.d[k] <= w.rng + P.v("sd_box_ambush", "2") and any(_dxy(w, k, b) <= 1.5 for b in w.boxes):
            return hold("%s breaking a box %.0f tiles away: waiting for the cube" % (_name(w, k), w.d[k]), move=("stay",))
    return None


@rule("sd_spawn_no_brawl")
def sd_spawn_no_brawl(w, P):
    # early game, an enemy within 6 tiles nearer the box I head to -> take another box away from it, fight only a finish / attacker
    if not len(w.boxes) or not (_start(w) or w.t < P.v("sd_spawn_no_brawl", "30")): return None
    b = int(min(w.boxes, key=lambda j: w.d[j]))
    ks = [int(k) for k in w.within(P.v("sd_spawn_no_brawl", "6")) if _dxy(w, k, b) < w.d[b]]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j])
    alt = [int(j) for j in w.boxes if j != b and _dxy(w, j, k) > w.d[j]]
    pk = tuple(w.xy[min(alt, key=lambda j: w.d[j])]) if alt else w.flee([k], 2.0, 6.0)
    why = "spawn: %s %.0f tiles by the box, taking another" % (_name(w, k), w.d[k])
    if w.finish(k) or _hit(w): return go_to(pk, why)
    return None if pk is None else hold(why, move=_mv(pk))


@rule("sd_cube_after_fight")
def sd_cube_after_fight(w, P):
    # cubes on the ground and (hp < 0.5 or an enemy within its reach + 2 of them) -> cover and regen first
    if not len(w.cubes_at): return None
    m = P.v("sd_cube_after_fight", "2")
    cov = [int(k) for k in w.foes if any(_dxy(w, k, c) <= w.reach[k] + m for c in w.cubes_at)]
    if w.hp >= P.frac("sd_cube_after_fight", "0.5") and not cov: return None
    th = cov or list(w.foes)
    pk = (w.cover(th) or w.bush_near(5, away=th) or w.flee(th)) if th else w.bush_near(5)
    why = "cubes %.0f tiles, %s: healing first" % (min(w.d[c] for c in w.cubes_at), ("%s covers them" % _name(w, cov[0])) if cov else "hp %.0f%%" % (100 * w.hp))
    return go_to(pk, why) or stay(why)


# ------------------------------------------------------------------ standing, phase, super charge
@rule("sd_cube_standing")
def sd_cube_standing(w, P):
    # (a) a cube leader (>= my cubes + 3, or R 1.0-1.5) not fighting anyone else -> stay out of its reach + 2
    for k in sorted(w.foes, key=lambda j: w.d[j]):
        if w.finish(k) or _others_near(w, k, 4.0): continue           # 4 tiles: two enemies trading (third party gate)
        big = w.ecubes[k] >= w.cubes + P.v("sd_cube_standing", "3") or P.v("sd_cube_standing", "1.0") <= w.R[k] < PL.OUT_R
        if big and w.d[k] <= w.reach[k] + P.v("sd_cube_standing", "2", 1):
            r = w.reach[k] + P.v("sd_cube_standing", "2", 1)
            return go_to(w.band(k, r, r + 1.0) or w.flee([int(k)]), "%s stronger (R %.1f): letting the others take it" % (_name(w, k), w.R[k]))
    # (b) mid game, my cubes <= the median of the known enemy counts - 2 -> only finishes and third-party cleanups
    known = [int(k) for k in w.foes if w.e[k, O.CUB + 1] > 0.5]
    k = w.target
    if known and not len(w.boxes) and k is not None and w.cubes <= np.median(w.ecubes[known]) - P.v("sd_cube_standing", "2", 0):
        if not (w.finish(k) or _others_near(w, k, 4.0) or _hit(w)):
            return hold("%.0f cubes vs ~%.0f around: playing safe" % (w.cubes, np.median(w.ecubes[known])))
    return None


@rule("sd_phase_tempo")
def sd_phase_tempo(w, P):
    k = w.target
    if k is None or w.finish(k) or _hit(w): return None
    # late (<= 4 left): engage only with R < 0.8 or as third party
    if w.left <= P.v("sd_phase_tempo", "4"):
        if w.R[k] < P.v("sd_phase_tempo", "0.8") or _others_near(w, k, 4.0): return None
        mv = _mv(w.cover([k])) if w.d[k] <= w.reach[k] + 1.0 else ("stay",)
        return hold("%.0f left, %s even or stronger: no fight" % (w.left, _name(w, k)), move=mv)
    # early (boxes in view, >= 8 players): farm, no risky fight (R >= 1: planner AGG_R)
    if len(w.boxes) and _players(w) >= P.v("sd_phase_tempo", "8") and w.R[k] >= PL.AGG_R:
        bx = [int(j) for j in w.boxes if _dxy(w, j, k) >= w.d[j]]
        if bx: return hold("early: farming, not fighting %s" % _name(w, k), move=_mv(tuple(w.xy[min(bx, key=lambda j: w.d[j])])))
    return None


@rule("sd_harass_for_super")
def sd_harass_for_super(w, P):
    # mid game, super not ready, one enemy at 0.9-1.0 x my range, hp >= 0.7 -> poke it from max range
    if len(w.boxes) or w.sup or len(w.foes) != 1 or w.hp < P.frac("sd_harass_for_super", "0.7"): return None
    k = int(w.foes[0]); lo = P.v("sd_harass_for_super", "0.9") * w.rng
    if not (lo <= w.d[k] <= w.rng) or not (w.los(k) or w.thrower): return None   # 1.0 x range: the band's far end
    return fire(k, "%s %.0f tiles: poking for super charge" % (_name(w, k), w.d[k]), move=_mv(w.band(k, lo, w.rng)) or ("stay",))


# ------------------------------------------------------------------ third party, chasing, bushes
@rule("sd_third_party_gate")
def sd_third_party_gate(w, P):
    # two enemies within 4 tiles of each other: wait outside both reaches; commit on one < 40 %, an exit and no third enemy
    F = list(w.foes); pair = None
    for i, a in enumerate(F):
        for b in F[i + 1:]:
            if _dxy(w, a, b) <= P.v("sd_third_party_gate", "4"): pair = (int(a), int(b)); break
        if pair: break
    if pair is None: return None
    a, b = pair; weak = a if w.ehp[a] <= w.ehp[b] else b
    if w.ehp[weak] < P.frac("sd_third_party_gate", "40") and len(F) == 2 and w.flee([a, b]) is not None:
        return aim_at(weak, "two fighting %.0f tiles away, %s at %.0f%%: cleaning up" % (w.d[weak], _name(w, weak), 100 * w.ehp[weak]))
    da = np.hypot(w.ox - w.xy[a, 0], w.oy - w.xy[a, 1]); db = np.hypot(w.ox - w.xy[b, 0], w.oy - w.xy[b, 1])
    ok = w._ok() & (da > w.reach[a] + 0.5) & (db > w.reach[b] + 0.5) & (w.steps <= 8)   # 0.5 tile: just outside
    if not ok.any(): return None
    cen = 0.5 * (w.xy[a] + w.xy[b]); dc = np.hypot(w.ox - cen[0], w.oy - cen[1])
    pk = w.tile_pick(ok, 0.2 * w.steps + dc - 1.0 * (w.bush | _wall_beside(w)))
    return hold("two fighting %.0f tiles away: waiting outside both reaches" % w.d[weak], move=_mv(pk))


@rule("sd_no_chase")
def sd_no_chase(w, P):
    # chasing a fleeing enemy that enters a bush / stays as far for 1.5 s / another enemy shows -> let it go (not with the gas behind it)
    k = w.target; st = w.mem.state
    if k is None or w.finish(k) or w.speed(k) < 0.5 or float(np.dot(w.vel[k], w.xy[k])) <= 0:
        st.pop("sd_no_chase", None); return None
    u = w.xy[k] / max(w.d[k], 1e-6)
    if w.in_gas(*(w.xy[k] + 2.0 * u)): return None                   # the gas 2 tiles behind it: pin it
    s = st.get("sd_no_chase")
    if s is None or w.d[k] < s[0] - 0.3: s = st["sd_no_chase"] = (float(w.d[k]), w.t)
    why = ("%s into the bush" % _name(w, k)) if w.on_bush(*w.xy[k]) else ("another enemy shows" if len(w.foes) >= 2 else
          ("%s not closing for %.1f s" % (_name(w, k), w.t - s[1])) if w.t - s[1] >= P.v("sd_no_chase", "1.5") else None)
    if why is None: return None
    return go_to(w.cover([k]) or w.bush_near(4), "%s: letting it go" % why) or stay("%s: letting it go" % why)


@rule("sd_bush_hold_angle")
def sd_bush_hold_angle(w, P):
    # hiding in a bush in mid game: leave it when an enemy shoots into it (the angle pick is left to hide / rotate)
    if not w.inbush or len(w.boxes) or not _hit(w): return None
    if len(w.foes): pk = w.bush_near(6, away=list(w.foes)) or w.cover() or w.flee(list(w.foes))
    else:
        ok = w.bush & w._ok() & (w.steps >= 3) & (w.steps <= 8)
        pk = w.reach_pick(ok) if ok.any() else None
    return go_to(pk, "shot in my bush: moving to another spot")


# ------------------------------------------------------------------ endgame
@rule("sd_endgame_late")
def sd_endgame_late(w, P):
    # 3-4 teams left: hold cover; fire only at a finish, an attacker, or one that cannot hit back while someone else is on it
    if not (P.v("sd_endgame_late", "3") <= w.left <= 4.0): return None   # the rule's 3-4
    k = w.target
    if k is None: return None
    pressed = _others_near(w, k, 4.0) or any(_dxy(w, m, k) <= 6.0 for m in w.mates)   # 4 / 6 tiles: someone else on it
    if w.finish(k) or (_hit(w, 1.5) and w.d[k] <= w.reach[k] + 1.0) or (w.known[k] and w.d[k] > w.erng[k] and w.in_range(k) and pressed): return None
    return hold("%.0f left: holding cover, letting the others trade" % w.left, move=_mv(w.cover([k])) or ("stay",))


@rule("sd_endgame_final")
def sd_endgame_final(w, P):
    # 2 left: R < 1 engage with full ammo; R >= 1 hold cover and make it cross open ground to me
    if abs(w.left - P.v("sd_endgame_final", "2")) > 0.5: return None
    k = w.target
    if k is None: return None
    if w.R[k] < P.v("sd_endgame_final", "1") and w.bars >= w.max_bars - 1e-3:
        return aim_at(k, "last 2, %s weaker: engaging" % _name(w, k))
    if w.R[k] >= P.v("sd_endgame_final", "1", 1) and not _in_tool_range(w, k):
        return hold("last 2, %s stronger: making it come to me" % _name(w, k), move=_mv(w.cover([k])) or ("stay",))
    return None


@rule("sd_placement_goal")
def sd_placement_goal(w, P):
    # solo, 5 players left: stay alive until 4 (top 5 keeps the streak); no fight that is not a finish or self-defence
    if w.team != 1 or not (P.v("sd_placement_goal", "4", 1) < _players(w) <= P.v("sd_placement_goal", "5", 0)): return None
    k = w.target
    if k is None or w.finish(k) or _hit(w): return None
    mv = _mv(w.cover([k])) if w.d[k] <= w.reach[k] + 1.0 else ("stay",)
    return hold("%.0f left, kill not needed: staying alive for top 4" % _players(w), move=mv)


@rule("sd_gadget_cube_gate")
def sd_gadget_cube_gate(w, P):
    # early game, gadget ready, < 3 cubes (the enemy < 3 when known) -> keep the gadget (not below 40 % hp)
    k = w.target
    if not w.gad or k is None or not (len(w.boxes) or _start(w)) or w.cubes >= P.v("sd_gadget_cube_gate", "3", 0): return None
    if w.e[k, O.CUB + 1] > 0.5 and w.ecubes[k] >= P.v("sd_gadget_cube_gate", "3", 1): return None
    if w.hp < P.frac("sd_gadget_cube_gate", "40"): return None
    if w.d[k] > w.rng * (1.0 if len(w.foes) >= 2 else 0.7): return None   # base_gadget's range: it would not fire anyway
    why = "%.0f cubes: keeping the gadget" % w.cubes
    if w.sup and w.d[k] <= max(w.srng, 0.75 * w.rng) and (w.los(k) or w.thrower): return sup(k, why)
    if w.bars >= 1 and _in_tool_range(w, k): return fire(k, why)
    return _hold_all(why)


@rule("sd_endgame_focus_cant_hit_back")
def sd_endgame_focus_cant_hit_back(w, P):
    # 3-5 teams left: an enemy in my range that cannot hit me back while someone else pressures it -> shoot it first
    if not (P.v("sd_endgame_focus_cant_hit_back", "3") <= w.left <= 5.0): return None   # the rule's 3-5
    c = [int(k) for k in w.foes if w.known[k] and _in_tool_range(w, k) and w.d[k] > w.erng[k]
         and (_others_near(w, k, 4.0) or any(_dxy(w, m, k) <= 6.0 for m in w.mates))]
    if not c: return None
    k = min(c, key=lambda j: w.ehp[j])
    return aim_at(k, "%s cannot reach me: shooting it first" % _name(w, k))


@rule("sd_endgame_conserve")
def sd_endgame_conserve(w, P):
    # endgame crowd (4-6 left), two enemies fighting, my super / gadget up -> poke from range with ammo to spare, keep the tools
    if not (P.v("sd_endgame_conserve", "4") <= w.left <= 6.0) or len(w.boxes) or not (w.sup or w.gad): return None   # 6: sd_phase_tempo's mid
    k = w.target
    if k is None or w.finish(k) or not any(_others_near(w, j, 4.0) for j in w.foes): return None
    mv = _mv(w.band(k, 0.9 * w.rng, w.rng, los=not w.thrower))      # max range: 0.9-1.0 x range
    why = "teamers fighting: poking, tools kept for the kill"
    if w.bars >= 2 and _in_tool_range(w, k): return fire(k, why, move=mv)   # 2 bars: one spare
    return _hold_all(why, move=mv)


# ------------------------------------------------------------------ duo / trio
@rule("duo_bait_ambush")
def duo_bait_ambush(w, P):
    # a mate within 4 tiles, an enemy approaching, a bush beside us: the one with less hp waits in the bush
    if w.team < 2 or not len(w.foes): return None
    ms = w.mates_near(P.v("duo_bait_ambush", "4"))
    if not ms: return None
    m = max(ms, key=lambda j: w.ehp[j]); k = w.nearest()
    if w.hp >= w.ehp[m] or w.d[k] <= w.rng: return None               # I bait (more hp) or it is in range: fight
    pk = None if w.inbush else w.bush_near(3)                         # 3 steps: "beside us"
    if not w.inbush and pk is None: return None
    return hold("mate baiting, me in the bush: waiting for %s" % _name(w, k), move=("stay",) if w.inbush else _mv(pk))


@rule("duo_deny_drop")
def duo_deny_drop(w, P):
    # hp < 0.15, an enemy within its reach, no mate within 8, gas within 4 -> die by the gas edge
    if w.team < 2 or w.hp >= P.frac("duo_deny_drop", "0.15") or w.gas_d > P.v("duo_deny_drop", "4"): return None
    if w.mates_near(P.v("duo_deny_drop", "8")): return None
    ks = [int(k) for k in w.foes if w.d[k] <= w.reach[k]]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j]); dk = np.hypot(w.ox - w.xy[k, 0], w.oy - w.xy[k, 1])
    ok = w.walk & np.isfinite(w.steps) & (_gd(w) <= 1.5) & (w.steps <= 6)
    return go_to(w.reach_pick(ok, -dk + 0.1 * w.steps) if ok.any() else None, "doomed at %.0f%%: dying by the gas" % (100 * w.hp))


SKIPPED = {
    "sd_no_teaming": "policy guard: the sim has no emotes and no rule holds fire for a friendly-looking player",
    "sd_kill_value": "a reward term for the engage score; the rule gives no threshold to act on",
    "sd_bush_check_safe": "gates check_bush, which the rule player's base does not have",
    "sd_map_type": "needs NEW:map_type (map-wide bush / wall share; the grid is a 25-tile window)",
    "duo_mate_down_survive": "needs NEW:mate_respawning (a mate out of view looks the same as a knocked-out one)",
    "sd_endgame_flee_with_heal": "needs the star power kind (Invisiheal) and a walk into the gas, which the player's A* never paths",
    "sd_modifier_robo_boss": "needs NEW:modifier (no mode flag in the observation)",
    "sd_modifier_energy_drink": "needs NEW:modifier (no mode flag in the observation)",
}

_POISON_W = dict(poison=[(-12, -12, -1, 12)])                        # gas from 1 tile W of me to the grid's edge
CHECKS = [
    dict(rule="sd_gas_regen_blocked", me="Piper", scene=dict(hp=0.4, grid=_POISON_W), expect="move"),
    dict(rule="sd_gas_regen_blocked", me="Piper", scene=dict(hp=0.9, grid=_POISON_W), expect="none"),
    dict(rule="sd_rotate_no_trap", me="Piper", scene=dict(grid=dict(poison=[(-12, -12, -4, 12)], wall=[(-3, -1, 3, -1), (-3, 1, 3, 1)])), expect="move"),
    dict(rule="sd_rotate_no_trap", me="Piper", scene=dict(grid=dict(poison=[(-12, -12, -4, 12)])), expect="none"),
    dict(rule="sd_gas_edge_hold", me="Piper", scene=dict(grid=dict(poison=[(-12, -12, -7, 12)], bush=[(-1, 3, 0, 4)])), expect="move"),
    dict(rule="sd_gas_edge_hold", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Colt")], grid=dict(poison=[(-12, -12, -7, 12)])), expect="none"),
    dict(rule="sd_avoid_sandwich", me="Piper", scene=dict(foes=[((5, 0), 1.0, "Colt"), ((-5, 1), 1.0, "Shelly")]), expect="move"),
    dict(rule="sd_avoid_sandwich", me="Piper", scene=dict(foes=[((5, 0), 1.0, "Colt"), ((5, 3), 1.0, "Shelly")]), expect="none"),
    dict(rule="sd_regen_hold_fire", me="Piper", scene=dict(hp=0.5, grid=dict(bush=[(2, 0, 3, 1)])), expect="hold"),
    dict(rule="sd_regen_hold_fire", me="Piper", scene=dict(hp=0.5, foes=[((5, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="sd_box_break_gate", me="Piper", scene=dict(boxes=[(2, 0)], foes=[((8, 3), 1.0, "Colt")]), expect="move"),
    dict(rule="sd_box_break_gate", me="Piper", scene=dict(boxes=[(2, 0)]), expect="none"),
    dict(rule="sd_box_cover", me="Piper", scene=dict(hp=0.6, boxes=[(1, 0)], foes=[((6, 0), 1.0, "Colt")]), mem={"hit_t": 0.0}, expect="move"),
    dict(rule="sd_box_cover", me="Piper", scene=dict(hp=0.6, boxes=[(1, 0)], foes=[((6, 0), 1.0, "Penny")]), expect="none"),
    dict(rule="sd_box_ambush", me="Piper", scene=dict(inbush=True, boxes=[(7, 0)], foes=[((6, 0), 1.0, "Colt")]), expect="hold"),
    dict(rule="sd_spawn_no_brawl", me="Piper", scene=dict(boxes=[(4, 0), (-5, 0)], foes=[((5, 1), 1.0, "Colt")]), expect="move"),
    dict(rule="sd_spawn_no_brawl", me="Piper", scene=dict(boxes=[(4, 0), (-5, 0)], foes=[((-8, 1), 1.0, "Colt")]), expect="none"),
    dict(rule="sd_cube_after_fight", me="Piper", scene=dict(cubes=[(3, 0)], foes=[((8, 0), 1.0, "Colt")]), expect="move"),
    dict(rule="sd_cube_after_fight", me="Piper", scene=dict(cubes=[(3, 0)]), expect="none"),
    dict(rule="sd_cube_standing", me="Colt", scene=dict(hp=0.8, foes=[((6, 0), 1.0, "Colt")]), steps=12, expect="move"),
    dict(rule="sd_phase_tempo", me="Piper", scene=dict(left=3, foes=[((7, 0), 1.0, "Colt")]), expect="hold"),
    dict(rule="sd_phase_tempo", me="Piper", scene=dict(left=7, foes=[((7, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="sd_harass_for_super", me="Colt", scene=dict(foes=[((8.5, 0), 1.0, "Piper")]), expect="fire"),
    dict(rule="sd_harass_for_super", me="Colt", scene=dict(foes=[((8.5, 0), 1.0, "Piper")], sup=True), expect="none"),
    dict(rule="sd_third_party_gate", me="Piper", scene=dict(foes=[((7, 0), 0.3, "Colt"), ((8, 2), 0.8, "Shelly")]), expect="target"),
    dict(rule="sd_third_party_gate", me="Piper", scene=dict(foes=[((7, 0), 0.9, "Colt"), ((8, 2), 0.8, "Shelly")]), expect="hold"),
    dict(rule="sd_no_chase", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Colt")], vel={0: (3, 0)}, grid=dict(bush=[(5, -1, 7, 1)])), expect="move"),
    dict(rule="sd_no_chase", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Colt")], vel={0: (-3, 0)}), expect="none"),
    dict(rule="sd_bush_hold_angle", me="Piper", scene=dict(inbush=True, hp=0.7, foes=[((7, 0), 1.0, "Colt")],
         grid=dict(bush=[(-1, -1, 1, 1), (-6, 2, -4, 4)])), mem={"hit_t": 0.0}, expect="move"),
    dict(rule="sd_endgame_late", me="Piper", scene=dict(left=3, foes=[((7, 0), 1.0, "Colt")]), expect="hold"),
    dict(rule="sd_endgame_late", me="Piper", scene=dict(left=3, foes=[((7, 0), 0.2, "Colt")]), expect="none"),
    dict(rule="sd_endgame_final", me="Piper", scene=dict(left=2, hp=0.6, foes=[((11, 0), 1.0, "Colt")]), expect="hold"),
    dict(rule="sd_endgame_final", me="Piper", scene=dict(left=2, foes=[((7, 0), 0.4, "Colt")]), expect="target"),
    dict(rule="sd_placement_goal", me="Piper", scene=dict(left=5, foes=[((7, 0), 1.0, "Colt")]), expect="hold"),
    dict(rule="sd_placement_goal", me="Piper", scene=dict(left=7, foes=[((7, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="sd_gadget_cube_gate", me="Piper", scene=dict(gadget=True, foes=[((3, 0), 1.0, "Colt")]), expect="fire"),
    dict(rule="sd_gadget_cube_gate", me="Piper", scene=dict(gadget=True, mycubes=5, foes=[((3, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="sd_endgame_focus_cant_hit_back", me="Piper", scene=dict(left=4, foes=[((9, 0), 0.8, "Shelly"), ((10, 2), 1.0, "Colt")]), expect="target"),
    dict(rule="sd_endgame_conserve", me="Piper", scene=dict(left=5, sup=True, foes=[((8, 0), 0.8, "Colt"), ((9, 2), 0.9, "Shelly")]), expect="fire"),
    dict(rule="duo_bait_ambush", me="Piper", scene=dict(team=2, hp=0.6, mates=[((-1, 0), 1.0, None)], foes=[((11, 0), 1.0, "Colt")],
         grid=dict(bush=[(1, 1, 2, 2)])), expect="hold"),
    dict(rule="duo_bait_ambush", me="Piper", scene=dict(team=2, mates=[((-1, 0), 0.5, None)], foes=[((11, 0), 1.0, "Colt")],
         grid=dict(bush=[(1, 1, 2, 2)])), expect="none"),
    dict(rule="duo_deny_drop", me="Piper", scene=dict(team=2, hp=0.1, foes=[((4, 0), 1.0, "Colt")], grid=dict(poison=[(-12, -12, -4, 12)])), expect="move"),
]
