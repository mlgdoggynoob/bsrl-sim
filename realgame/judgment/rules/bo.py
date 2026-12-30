"""Bo judgment rules (bsrl dev/docs/judgment/brawlers/Bo.md, section Rules). Bo: 3-arrow volley (8.67 tiles), mine-field
super (thrown, 8.67 tiles); gadgets Super Totem / Tripwire, star powers Circling Eagle / Snare a Bear."""
import math
from realgame.judgment.core import rule, go_to, stay, hold, fire, sup, gadget, Dec

MOVING = 0.5         # tiles / s: "moving" / "retreating"
MOBILE = ("Mortis", "Kenji", "Leon", "Max")


def _away_from_me(w, k):
    """speed of enemy row k away from me (tiles / s, > 0 = retreating)"""
    d = max(w.d[k], 1e-3)
    return float((w.vel[k, 0] * w.xy[k, 0] + w.vel[k, 1] * w.xy[k, 1]) / d)


# P2 -------------------------------------------------------------------------------------------------------------
# (bo_mine_must_route, bo_snare_volley, bo_hyper_second_route, bo_no_mine_in_spawn: SKIPPED)


# P3 -------------------------------------------------------------------------------------------------------------
@rule("bo_close_on_marksman")
def bo_close_on_marksman(w, P):
    # a lone enemy marksman, a wall to approach behind -> close in and fight (marksmen lose up close)
    if len(w.foes) != 1: return None
    k = int(w.foes[0])
    if w.eclass(k) != "marksman" or w.los(k) or w.d[k] <= 0.6 * w.rng: return None   # 0.6 x range: already close
    return go_to(w.toward(k, 0.5 * w.rng), "%s alone behind cover: closing in" % (w.ename(k) or "marksman"))   # half range (no number in the rule)


@rule("bo_vs_outrange")
def bo_vs_outrange(w, P):
    # Piper / Barley out-ranging me with los -> cover, mine their approach; Max within 8 -> stand still, no chase
    for k in sorted(w.foes, key=lambda j: w.d[j]):
        n = w.ename(k)
        if n == "Max" and w.d[k] <= P.v("bo_vs_outrange", "8"):
            if w.sup and w.d[k] <= w.srng: return sup(int(k), "Max %.0f tiles: mines on her path, standing still" % w.d[k], move=("stay",))
            return stay("Max %.0f tiles: standing still, not chasing" % w.d[k])
        if n in ("Piper", "Barley") and w.los(k) and w.erng[k] > w.rng:
            pk = w.cover([int(k)], 4)
            if w.sup and w.d[k] <= w.srng:
                return sup(int(k), "%s out-ranges me: mining its spot" % n, move=None if pk is None else ("to", pk[0], pk[1]))
            return go_to(pk, "%s out-ranges me in the open: to cover" % n)


@rule("bo_avoid_mobile_brawlers")
def bo_avoid_mobile_brawlers(w, P):
    # Mortis / Kenji / Leon / Max in view -> keep distance, arrows not mines (they trigger and leave), no chase
    ks = [int(k) for k in w.foes if w.ename(k) in MOBILE]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j])
    pk = w.band(k, 0.8 * w.rng, w.rng) if w.d[k] < 0.8 * w.rng or w.d[k] > w.rng else None   # range edge (no number in the rule)
    mv = ("stay",) if pk is None else ("to", pk[0], pk[1])
    if w.bars >= 1 and w.in_range(k): return fire(k, "%s: arrows, no mines, keeping distance" % w.ename(k), move=mv)
    return Dec("%s: keeping distance, no mine-and-chase" % w.ename(k), move=mv)


@rule("bo_no_dry_chase")
def bo_no_dry_chase(w, P):
    # ammo < 1, the target retreating or mobile -> stop, hold the band until a bar is back
    k = w.target
    if k is None or w.bars >= P.v("bo_no_dry_chase", "1"): return None
    if _away_from_me(w, k) > MOVING or w.edash[k] or w.ename(k) in MOBILE:
        return stay("empty, %s running: not chasing" % (w.ename(k) or "enemy"))


@rule("bo_fan_or_line")
def bo_fan_or_line(w, P):
    # firing: one target within 6 -> strafe sideways (tight line); 2+ in range -> stand still (fan)
    k = w.target
    if k is None or w.bars < 1 or not w.in_range(k): return None
    inr = [j for j in w.foes if w.in_range(j)]
    if len(inr) >= P.v("bo_fan_or_line", "2"): return stay("%d enemies in range: standing still for the fan" % len(inr))
    if w.d[k] > P.v("bo_fan_or_line", "6"): return None
    side = 1.0 if int(w.mem.t / 1.0) % 2 == 0 else -1.0                              # switch sides every ~1 s
    ux, uy = w.xy[k] / max(w.d[k], 1e-3)
    return go_to((side * -uy * 1.5, side * ux * 1.5), "%s alone %.0f tiles: strafing for a tight volley" % (w.ename(k) or "enemy", w.d[k]))


@rule("bo_lead_and_edge")
def bo_lead_and_edge(w, P):
    # target > 6 and moving -> aim at its predicted spot (the player leads a row aim); within 1 tile of a wall edge
    # -> blast the edge beside it
    k = w.target
    if k is None or w.bars < 1 or not w.in_range(k) or not w.los(k): return None
    x, y = w.xy[k]
    if w.d[k] > P.v("bo_lead_and_edge", "6") and w.speed(k) > MOVING:
        return fire(int(k), "%s moving at %.0f tiles: leading the arrows" % (w.ename(k) or "enemy", w.d[k]))
    e = P.v("bo_lead_and_edge", "1")
    for dx, dy in ((e, 0), (-e, 0), (0, e), (0, -e)):
        if w.blocked(x, y, x + dx, y + dy) or _wall_at(w, x + dx, y + dy):
            return fire((float(x + 0.5 * dx), float(y + 0.5 * dy)), "%s at a wall edge: arrows on the edge" % (w.ename(k) or "enemy"))


def _wall_at(w, x, y):
    r, c = w._cell(x, y); G = w.g.shape[0]
    return bool(0 <= r < G and 0 <= c < G and not w.walk[r, c] and not w.poison[r, c])


# P4 -------------------------------------------------------------------------------------------------------------
@rule("bo_mine_bush_flush")
def bo_mine_bush_flush(w, P):
    # super ready, an enemy remembered in a bush within 8.67, no enemy seen -> mines into the bush
    if not w.sup or len(w.foes): return None
    rem = [s for s in w.mem.remembered(bush=True) if math.hypot(s["x"], s["y"]) <= P.v("bo_mine_bush_flush", "8.67")]
    if not rem: return None
    s = min(rem, key=lambda s: math.hypot(s["x"], s["y"]))
    return sup((s["x"], s["y"]), "%s hid in a bush: mines in" % (s["name"] or "enemy"))


@rule("bo_totem_fight_spot")
def bo_totem_fight_spot(w, P):
    # Super Totem ready, mates within 4, an enemy within 12 -> totem at the team's spot (behind cover when there is one)
    if not (w.gad and w.gadget_is("Super Totem")): return None
    ms = w.mates_near(P.v("bo_totem_fight_spot", "4"))
    if not ms or not w.within(P.v("bo_totem_fight_spot", "12")): return None
    cx, cy = w.centre(ms + [])
    pk = w.cover(None, 3)
    return gadget((cx * 0.5, cy * 0.5), "fight coming: totem by the team", move=None if pk is None else ("to", pk[0], pk[1]))


# P5 -------------------------------------------------------------------------------------------------------------
@rule("bo_scout_cover_shot")
def bo_scout_cover_shot(w, P):
    # about to walk into a bush (no enemy seen, a bush next to me), ammo >= 2 -> one arrow into it first;
    # Circling Eagle: no shot within 5 tiles
    if len(w.foes) or w.inbush or w.bars < P.v("bo_scout_cover_shot", "2") - 1e-3: return None
    if w.mem.since("bo_scout_cover_shot") < 4.0: return None                          # one test per bush walk (~4 s)
    pk = w.bush_near(3)
    if pk is None: return None
    if w.star_is("Circling Eagle") and math.hypot(*pk) <= P.v("bo_scout_cover_shot", "5"): return None
    w.mem.mark("bo_scout_cover_shot")
    return fire(pk, "testing the bush before walking in")


SKIPPED = {
    "bo_mine_must_route": "needs chokes / objectives and own mine positions (NEW:choke, NEW:own_mines)",
    "bo_snare_volley": "needs enemy status (stunned by my mine): not observable",
    "bo_hyper_second_route": "needs own mine positions (NEW:own_mines) and chokes",
    "bo_no_mine_in_spawn": "needs enemy spawn / respawn points: none in Showdown, not observable",
    "bo_stand_on_mines_vs_assassin": "needs own mine positions (NEW:own_oil)",
    "bo_farm_super_early": "3v3 only",
    "bo_eagle_reachable_bush": "needs which bush a mate needs vision of: not observable",
    "bo_totem_in_mate_area": "needs the own Totem's position (own summons are not in the obs)",
    "bo_manual_aim_side": "aim mechanics (manual aim, strafe side): the action cannot express them",
}

CHECKS = [
    dict(rule="bo_fan_or_line", me="Bo", scene=dict(foes=[((5, 0), 1.0, "Colt")]), expect="move"),
    dict(rule="bo_fan_or_line", me="Bo", scene=dict(foes=[((5, 0), 1.0, "Colt"), ((6, 3), 1.0, "Shelly")]), expect="move"),
    dict(rule="bo_fan_or_line", me="Bo", scene=dict(foes=[((7.5, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="bo_lead_and_edge", me="Bo", scene=dict(foes=[((8, 0), 1.0, "Piper")], vel={0: (0, 3)}), expect="fire"),
    dict(rule="bo_lead_and_edge", me="Bo", scene=dict(foes=[((5, 0), 1.0, "Colt")], grid=dict(wall=[(6, -2, 7, 2)])), expect="fire"),
    dict(rule="bo_lead_and_edge", me="Bo", scene=dict(foes=[((5, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="bo_no_dry_chase", me="Bo", scene=dict(foes=[((6, 0), 1.0, "Max")], vel={0: (3, 0)}, ammo=0.1), expect="move"),
    dict(rule="bo_no_dry_chase", me="Bo", scene=dict(foes=[((6, 0), 1.0, "Max")], vel={0: (3, 0)}, ammo=1.0), expect="none"),
    dict(rule="bo_mine_bush_flush", me="Bo", scene=dict(sup=True, grid=dict(bush=[(-7, -1, -5, 1)])), steps=2,
         mem={"seen": [dict(x=-6.0, y=0.0, t=0.0, name="Shelly", bush=True)]}, expect="fire"),
    dict(rule="bo_mine_bush_flush", me="Bo", scene=dict(sup=True, foes=[((3, 3), 1.0, "Colt")], grid=dict(bush=[(-7, -1, -5, 1)])), steps=2,
         mem={"seen": [dict(x=-6.0, y=0.0, t=0.0, name="Shelly", bush=True)]}, expect="none"),
    dict(rule="bo_totem_fight_spot", me="Bo", scene=dict(foes=[((9, 0), 1.0, "Colt")], mates=[((1, 1), 1.0, "Shelly")], team=2, gadget=True),
         expect="none"),   # loadout unknown in scenes
    dict(rule="bo_scout_cover_shot", me="Bo", scene=dict(grid=dict(bush=[(2, -1, 3, 1)])), expect="fire"),
    dict(rule="bo_scout_cover_shot", me="Bo", scene=dict(grid=dict(bush=[(2, -1, 3, 1)])), mem={"timers": {"bo_scout_cover_shot": 1.0}}, expect="none"),
    dict(rule="bo_vs_outrange", me="Bo", scene=dict(foes=[((9.5, 0), 1.0, "Piper")], grid=dict(wall=[(0, 2, 2, 3)])), expect="move"),
    dict(rule="bo_vs_outrange", me="Bo", scene=dict(foes=[((6, 0), 1.0, "Max")]), expect="move"),
    dict(rule="bo_vs_outrange", me="Bo", scene=dict(foes=[((6, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="bo_avoid_mobile_brawlers", me="Bo", scene=dict(foes=[((4, 0), 1.0, "Mortis")]), expect="fire"),
    dict(rule="bo_avoid_mobile_brawlers", me="Bo", scene=dict(foes=[((4, 0), 1.0, "Bull")]), expect="none"),
    dict(rule="bo_close_on_marksman", me="Bo", scene=dict(foes=[((8, 0), 1.0, "Piper", True)], grid=dict(wall=[(4, -1, 4, 1)])), expect="move"),
    dict(rule="bo_close_on_marksman", me="Bo", scene=dict(foes=[((8, 0), 1.0, "Piper")]), expect="none"),
]
