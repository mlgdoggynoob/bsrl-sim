"""Piper (marksman) judgment rules: /home/user/bsrl/dev/docs/judgment/brawlers/Piper.md section "Rules".
Loadout: the runner's w.loadout when it knows it, else w.mem.state["loadout"] (set by CHECKS), else the recommended
build (Piper.md 13, owner 2026-12-08): Auto Aimer + Snappy Sniping. Homemade Recipe rules play only with that gadget."""
import math
from realgame.judgment.core import rule, go_to, stay, hold, fire, sup, gadget, hyper, aim_at, Dec, JUKE_HIGH

RECOMMENDED = {"gadget": "Auto Aimer", "star": "Snappy Sniping"}
ASSASSINS = ("Crow", "Edgar", "Fang")           # PLP's named assassins (Piper.md 11)
HYPER_KEY = "piper_hyper_jump"                  # combo state: hypercharge fired, the jump follows (s, rule)
HYPER_WAIT = 2.0                                # s the jump step waits after the hypercharge (not in the rule text)


def _kit(w, slot, *names):
    """my gadget / star is one of names: the runner's loadout, else a check's mem.state loadout, else the recommended"""
    lo = w.loadout or w.mem.state.get("loadout") or RECOMMENDED
    g = lo.get(slot) or ""
    return any(n.lower() in g.lower() for n in names)


def _mv(pick):
    return None if pick is None else ("to", float(pick[0]), float(pick[1]))


def _closing(w, k, v=0.5):
    """enemy row k moves toward me faster than v tiles / s (0.5: drift tolerance, not in the rule text)"""
    x, y = w.xy[k]; d = max(math.hypot(x, y), 1e-6)
    return -(w.vel[k][0] * x + w.vel[k][1] * y) / d > v


def _retreating(w, k, v=0.5):
    x, y = w.xy[k]; d = max(math.hypot(x, y), 1e-6)
    return (w.vel[k][0] * x + w.vel[k][1] * y) / d > v


def _assassin(w, k):
    return w.eclass(k) == "assassin" or w.ename(k) in ASSASSINS


def _escape(w, ks, why):
    """the escape jump: a hand-aimed super at the tile farthest from the threats (a cover tile when it is farther)"""
    pk = w.flee(ks, 3.0, max(w.srng, 4.0))
    cv = w.cover(ks, max_steps=int(max(w.srng, 4.0)))
    dm = lambda p: min(math.hypot(p[0] - w.xy[k][0], p[1] - w.xy[k][1]) for k in ks)
    if cv is not None and (pk is None or dm(cv) >= dm(pk) - 1.0): pk = cv
    if pk is None: return None
    return sup(pk, why, dist=min(math.hypot(*pk) / max(w.srng, 1.0), 1.0))


def _hyper_jump(w, rid):
    """combo step 2: the hypercharge went off < HYPER_WAIT s ago -> jump to land just short of the low enemy"""
    s = w.mem.state.get(HYPER_KEY)
    if not s or w.t - s[0] > HYPER_WAIT or s[1] != rid or not w.sup or not len(w.foes): return None
    k = min(w.foes, key=lambda j: w.ehp[j])
    if w.d[k] > w.srng + 0.5: return None
    land = max(w.d[k] - 0.5 * 3.0, 0.0)          # 3-tile burst (rule text "3", played as written: structural)
    w.mem.state.pop(HYPER_KEY, None)
    return sup(k, "hyper jump short of %s, burst + bombs reach it" % (w.ename(k) or "enemy"), dist=min(land / max(w.srng, 1.0), 1.0))


def _finish_pick(w, P):
    """piper_hyper_finish's when: one enemy below 50 % within 8.67 tiles, no second enemy within 8 tiles"""
    low = [int(k) for k in w.foes if w.ehp[k] < P.frac("piper_hyper_finish", "50") and w.d[k] <= P.v("piper_hyper_finish", "8.67")]
    if len(low) != 1: return None
    k = low[0]
    if any(j != k and w.d[j] <= P.v("piper_hyper_finish", "8") for j in w.foes): return None
    return k


# ------------------------------------------------------------------ P1
@rule("piper_keep_jump_vs_assassin")
def piper_keep_jump_vs_assassin(w, P):
    # super ready; an assassin within 4 tiles closing -> the jump is the way out, not damage (Auto Aimer first)
    if not w.sup: return None
    ks = [int(k) for k in w.foes if _assassin(w, k) and w.d[k] <= P.v("piper_keep_jump_vs_assassin", "4") and _closing(w, k)]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j])
    if w.hyp and w.ehp[k] < P.frac("piper_hyper_bombs_assassin", "0.5"): return None   # piper_hyper_bombs_assassin's case
    if w.gad and _kit(w, "gadget", "Auto Aimer"):
        return Dec("%s closing at %.0f tiles: Auto Aimer, the jump stays my out" % (w.ename(k) or "assassin", w.d[k]),
                   move=_mv(w.flee([k], 1, 6)), fire=(3, k, None))
    return _escape(w, ks, "%s on me: jumping out, not spending the super on damage" % (w.ename(k) or "assassin"))


@rule("piper_aimer_then_shot")
def piper_aimer_then_shot(w, P):
    # Auto Aimer just knocked a diver back and it is >= 4 tiles away -> keep backing off, shoot it while it is slowed
    if not _kit(w, "gadget", "Auto Aimer") or w.t - w.mem.last_fire.get(3, -99.0) > 1.5: return None   # "just": 1.5 s
    if not len(w.foes): return None
    dv = [int(k) for k in w.foes if w.diver(k)]
    k = min(dv or list(w.foes), key=lambda j: w.d[j])
    if w.d[k] < P.v("piper_aimer_then_shot", "4") or w.d[k] > w.rng or w.wall[k] or w.bars < 1: return None
    return Dec("%s knocked back to %.0f tiles: backing off, shooting it" % (w.ename(k) or "diver", w.d[k]),
               move=_mv(w.flee([k], 1, 6)), fire=(1, k, None))


# ------------------------------------------------------------------ P2
@rule("piper_hyper_finish")
def piper_hyper_finish(w, P):
    # hyper + super; one enemy below 50 % within 8.67, no second within 8 -> hypercharge, jump short of it
    d = _hyper_jump(w, "piper_hyper_finish")
    if d is not None: return d
    if not (w.hyp and w.sup): return None
    k = _finish_pick(w, P)
    if k is None: return None
    w.mem.state[HYPER_KEY] = (w.t, "piper_hyper_finish")
    return hyper("%s %.0f tiles at %.0f %%, alone: hypercharge, then the jump" % (w.ename(k) or "enemy", w.d[k], 100 * w.ehp[k]))


@rule("piper_hyper_bombs_assassin")
def piper_hyper_bombs_assassin(w, P):
    # hyper + super; an assassin within 4 tiles below 0.5 hp -> jump and bomb it to confirm, then back off
    d = _hyper_jump(w, "piper_hyper_bombs_assassin")
    if d is not None: return d
    if not (w.hyp and w.sup): return None
    ks = [int(k) for k in w.foes if _assassin(w, k) and w.d[k] <= P.v("piper_hyper_bombs_assassin", "4")
          and w.ehp[k] < P.frac("piper_hyper_bombs_assassin", "0.5")]
    if not ks: return None
    k = min(ks, key=lambda j: w.ehp[j])
    w.mem.state[HYPER_KEY] = (w.t, "piper_hyper_bombs_assassin")
    return hyper("%s low at %.0f tiles: hyper bombs confirm it" % (w.ename(k) or "assassin", w.d[k]))


@rule("piper_aimer_close_combo")
def piper_aimer_close_combo(w, P):
    # a diver / assassin within 5 tiles on me; Auto Aimer ready; my hp above 0.5 -> aimer knock, aimer again
    if not (w.gad and _kit(w, "gadget", "Auto Aimer")) or w.hp <= P.frac("piper_aimer_close_combo", "0.5"): return None
    ks = [int(k) for k in w.foes if (w.diver(k) or _assassin(w, k)) and w.d[k] <= P.v("piper_aimer_close_combo", "5")]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j])
    return gadget(k, "%s on me at %.0f tiles: Auto Aimer knock" % (w.ename(k) or "diver", w.d[k]))


@rule("piper_recipe_finish_retreat")
def piper_recipe_finish_retreat(w, P):
    # Homemade Recipe ready; an enemy running away at 9.5-11.67 tiles below 0.5 hp -> Recipe straight at it
    if not (w.gad and _kit(w, "gadget", "Homemade")): return None
    ks = [int(k) for k in w.foes if P.v("piper_recipe_finish_retreat", "9.5") <= w.d[k] <= 11.67   # 11.67: Recipe reach
          and w.ehp[k] < P.frac("piper_recipe_finish_retreat", "0.5") and _retreating(w, k)]
    if not ks: return None
    k = min(ks, key=lambda j: w.ehp[j])
    return gadget(k, "%s %.0f tiles, hurt and running: Recipe reach" % (w.ename(k) or "enemy", w.d[k]))


@rule("piper_throwers_behind_wall")
def piper_throwers_behind_wall(w, P):
    # a thrower within 10 tiles behind a wall (or its lob reaches me) -> out of its line to 8.5-10 tiles, shoot when it shows
    ks = [int(k) for k in w.foes if w.known[k] and w.thrown[k] and w.d[k] <= P.v("piper_throwers_behind_wall", "10")
          and (w.wall[k] or w.d[k] <= w.erng[k])]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j])
    pk = w.band(k, P.v("piper_throwers_behind_wall", "8.5"), P.v("piper_throwers_behind_wall", "10"))
    if not w.wall[k]: return go_to(pk, "%s lobbing at %.0f tiles: out of its line" % (w.ename(k) or "thrower", w.d[k]))
    return hold("%s behind the wall: out of its line, shoot when it shows" % (w.ename(k) or "thrower"), move=_mv(pk))


# ------------------------------------------------------------------ P3
@rule("piper_target_band")
def piper_target_band(w, P):
    # 2+ enemies in range, no finish closer than 8.5 -> target the one at 8.5-10 tiles, lowest juke
    inr = [int(k) for k in w.foes if w.d[k] <= w.rng]
    if len(inr) < P.v("piper_target_band", "2"): return None
    lo = P.v("piper_target_band", "8.5")
    if any(w.finish(k) and w.d[k] < lo for k in inr): return None
    band = [k for k in inr if w.d[k] >= P.v("piper_target_band", "8.5", 1)]
    if not band: return None
    k = min(band, key=lambda j: (w.juke(j), w.ehp[j]))
    return aim_at(k, "%s %.0f tiles (full damage) over closer ones: sniping it" % (w.ename(k) or "enemy", w.d[k]))


@rule("piper_aimer_at_five")
def piper_aimer_at_five(w, P):
    # Auto Aimer ready; nearest enemy about 5 tiles in LOS; no diver within 4 -> Auto Aimer (sure hit), not a main shot
    if not (w.gad and _kit(w, "gadget", "Auto Aimer")) or not len(w.foes): return None
    k = w.nearest()
    if abs(w.d[k] - P.v("piper_aimer_at_five", "5")) > 1.0 or w.wall[k]: return None   # "about": +-1 tile
    if any(w.diver(j) and w.d[j] < P.v("piper_aimer_at_five", "4") for j in w.foes): return None
    return gadget(k, "Auto Aimer at %.0f tiles on %s: sure hit" % (w.d[k], w.ename(k) or "enemy"))


@rule("piper_no_close_shot")
def piper_no_close_shot(w, P):
    # nearest enemy within 4 tiles, not below 20 %; gadget / super / retreat tile -> no 20 % shot: aimer or back off to 7
    if not len(w.foes): return None
    k = w.nearest()
    if w.d[k] > P.v("piper_no_close_shot", "4") or w.ehp[k] < P.frac("piper_no_close_shot", "20"): return None
    back = w.band(k, P.v("piper_no_close_shot", "7"), max(w.rng, P.v("piper_no_close_shot", "7") + 1.0))
    if back is None: back = w.flee([k], 1, 6)
    if not (w.gad or w.sup or back is not None): return None
    nm = w.ename(k) or "enemy"
    if w.gad and _kit(w, "gadget", "Auto Aimer"):
        return Dec("%s %.0f tiles: no 20 %% shot, Auto Aimer then back off" % (nm, w.d[k]), move=_mv(back), fire=(3, k, None))
    return hold("%s %.0f tiles: no 20 %% shot, backing off to range first" % (nm, w.d[k]), move=_mv(back))


@rule("piper_no_auto_super")
def piper_no_auto_super(w, P):
    # escape super (enemy within 4 tiles or a diver closing) -> aim it by hand at a tile away, never where I stand
    if not w.sup: return None
    ks = [int(k) for k in w.foes if w.d[k] <= P.v("piper_no_auto_super", "4")
          or (w.diver(k) and _closing(w, k) and w.d[k] <= w.dive(k) + 1.0)]   # diver closing: within its dive + 1 tile
    if not ks: return None
    return _escape(w, ks, "escape super aimed away from %s, not auto" % (w.ename(min(ks, key=lambda j: w.d[j])) or "the enemy"))


@rule("piper_outrange_duel")
def piper_outrange_duel(w, P):
    # a ranged enemy with range <= 9 tiles in LOS -> hold 9.3-10 tiles (outside its range); equal sniper: bush / cover only
    ks = [int(k) for k in w.foes if w.known[k] and not w.wall[k] and 5.5 < w.erng[k] and w.d[k] <= w.rng + 2.0]   # 5.5: not a diver
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j])
    if w.erng[k] <= P.v("piper_outrange_duel", "9"):
        lo = P.v("piper_outrange_duel", "9.3")
        if lo <= w.d[k] <= w.rng: return stay("%s %.1f tiles: outside its range, sniping" % (w.ename(k) or "enemy", w.d[k]))
        return go_to(w.band(k, lo, w.rng, los=True), "%s: to %.1f-%.0f tiles, outside its range" % (w.ename(k) or "enemy", lo, w.rng))
    if w.erng[k] >= w.rng - 0.5 and not w.inbush:                # equal-range sniper (0.5 tile tolerance)
        return go_to(w.bush_near(5) or w.cover([k]), "%s outranges or matches me: fighting from a bush / cover" % (w.ename(k) or "sniper"))
    return None


@rule("piper_vs_pull")
def piper_vs_pull(w, P):
    # Gene / Tara within its super range + 1 -> keep a wall between us or get beyond that range
    ks = [int(k) for k in w.foes if w.ename(k) in ("Gene", "Tara") and w.d[k] <= w.esup[k] + P.v("piper_vs_pull", "1")]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j]); nm = w.ename(k)
    if w.wall[k]: return stay("%s %.0f tiles: keeping the wall between, its super pulls me" % (nm, w.d[k]))
    rr = w.esup[k] + P.v("piper_vs_pull", "1")
    return go_to(w.cover([k]) or w.band(k, rr, rr + 2.0), "%s %.0f tiles: out of its pull line" % (nm, w.d[k]))


@rule("piper_charge_at_range")
def piper_charge_at_range(w, P):
    # super not ready; no diver within 10; an enemy at 8.5-10 tiles in LOS -> poke it to charge the super
    if w.sup or w.bars < 1: return None
    far = P.v("piper_charge_at_range", "10")
    if any(w.diver(k) and w.d[k] <= far for k in w.foes): return None
    ks = [int(k) for k in w.foes if P.v("piper_charge_at_range", "8.5") <= w.d[k] <= min(far, w.rng) and not w.wall[k]]
    if not ks: return None
    k = min(ks, key=lambda j: (w.juke(j), w.ehp[j]))
    return fire(k, "super charging: poking %s at %.1f tiles" % (w.ename(k) or "enemy", w.d[k]))


@rule("piper_hyper_stat_default")
def piper_hyper_stat_default(w, P):
    # hypercharge ready, no finishable enemy -> hypercharge for the stat boost in the fight
    if not w.hyp or _finish_pick(w, P) is not None: return None
    k = w.target
    if k is None or w.d[k] > w.rng or w.wall[k]: return None
    return hyper("fight with %s, no finish: hypercharge for the stats" % (w.ename(k) or "enemy"))


# ------------------------------------------------------------------ P5
@rule("piper_box_from_range")
def piper_box_from_range(w, P):
    # farm case; a box with no enemy within 8 tiles of it -> break it from 8.5-10 tiles, not adjacent (a box already
    # closer than 8.5 is left to the base farm: walking back out would waste time)
    if not len(w.boxes) or any(w.d[k] <= w.rng for k in w.foes): return None
    safe = [int(b) for b in w.boxes if not any(math.hypot(*(w.xy[k] - w.xy[b])) <= P.v("piper_box_from_range", "8") for k in w.foes)]
    if not safe: return None
    b = min(safe, key=lambda j: w.d[j]); lo = P.v("piper_box_from_range", "8.5")
    pt = (float(w.xy[b][0]), float(w.xy[b][1]))
    if w.d[b] < lo - 0.5: return None                     # already closer (0.5 tile tolerance): base farm walks in
    if w.d[b] <= w.rng and not w.wall[b] and w.bars >= 1:
        return Dec("box %.0f tiles: breaking it from range" % w.d[b], move=("stay",), fire=(1, pt, None))
    return go_to(w.band(b, lo, w.rng, los=True), "box %.0f tiles: to 8.5-10 tiles to break it, not adjacent" % w.d[b])


SKIPPED = {
    "piper_snappy_chain": "needs NEW:own_hit_landed (whether my last shot hit)",
    "piper_homemade_hard_target": "needs 2 misses in a row (NEW:own_hit_landed)",
    "piper_recipe_after_max_hit": "needs NEW:own_hit_landed (the max-range shot just hit)",
    "piper_read_after_miss": "needs NEW:own_hit_landed (the last shot missed)",
    "piper_super_wall_mates": "the sim's super aim never targets walls (base super needs LOS to an enemy); no wall-break model",
    "piper_hyper_knock_into_bombs": "needs my bombs on the ground (NEW:own_summon) and hypercharge-active state",
    "piper_kenji_knock": "needs enemy status (Kenji mid switch-attack)",
    "piper_snappy_spawn": "enemy summons cannot be built in synthetic scenes to check it; encode with a summon scene",
    "piper_vs_rt_hacks": "needs NEW:own_marked and enemy gadget readiness",
    "piper_brawlball_aimer": "3v3 (Brawl Ball)",
    "piper_brawlball_hyper": "3v3 (Brawl Ball)",
    "piper_super_open_map": "3v3 map names (Center Stage, Sneaky Fields)",
    "piper_heist_controller": "3v3 (Heist)",
    "piper_middle_open_lane": "laning at the start is a 3v3 notion; no lanes or map centre in the sim's Showdown",
}

_HR = {"gadget": "Homemade Recipe", "star": "Snappy Sniping"}
CHECKS = [
    dict(rule="piper_keep_jump_vs_assassin", me="Piper", scene=dict(foes=[((3, 0), 1.0, "Edgar")], vel={0: (-3, 0)}, sup=True), expect="fire"),
    dict(rule="piper_keep_jump_vs_assassin", me="Piper", scene=dict(foes=[((3, 0), 1.0, "Edgar")], vel={0: (-3, 0)}, sup=True, gadget=True), expect="fire"),
    dict(rule="piper_keep_jump_vs_assassin", me="Piper", scene=dict(foes=[((3, 0), 1.0, "Edgar")], vel={0: (3, 0)}, sup=True), expect="none"),
    dict(rule="piper_aimer_then_shot", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Fang")]), mem={"last_fire": {3: 0.0}}, expect="fire"),
    dict(rule="piper_aimer_then_shot", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Fang")]), expect="none"),
    dict(rule="piper_hyper_finish", me="Piper", scene=dict(foes=[((6, 0), 0.4, "Mortis")], sup=True, hyper=True), expect="fire"),
    dict(rule="piper_hyper_finish", me="Piper", scene=dict(foes=[((6, 0), 0.4, "Mortis")], sup=True),
         mem={"state": {HYPER_KEY: (0.0, "piper_hyper_finish")}}, expect="fire"),
    dict(rule="piper_hyper_finish", me="Piper", scene=dict(foes=[((6, 0), 0.4, "Mortis"), ((0, 5), 1.0, "Colt")], sup=True, hyper=True), expect="none"),
    dict(rule="piper_hyper_bombs_assassin", me="Piper", scene=dict(foes=[((3, 0), 0.3, "Crow")], sup=True, hyper=True), expect="fire"),
    dict(rule="piper_aimer_close_combo", me="Piper", scene=dict(foes=[((4, 0), 1.0, "Edgar")], gadget=True), expect="fire"),
    dict(rule="piper_aimer_close_combo", me="Piper", scene=dict(foes=[((4, 0), 1.0, "Edgar")], gadget=True, hp=0.3), expect="none"),
    dict(rule="piper_recipe_finish_retreat", me="Piper", scene=dict(foes=[((10, 0), 0.3, "Mortis")], vel={0: (3, 0)}, gadget=True),
         mem={"state": {"loadout": _HR}}, expect="fire"),
    dict(rule="piper_recipe_finish_retreat", me="Piper", scene=dict(foes=[((10, 0), 0.3, "Mortis")], vel={0: (3, 0)}, gadget=True), expect="none"),
    dict(rule="piper_throwers_behind_wall", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Dynamike", True)], grid=dict(wall=[(3, -2, 3, 2)])), expect="hold"),
    dict(rule="piper_target_band", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Poco"), ((0, -9), 1.0, "Colt")]), expect="target"),
    dict(rule="piper_target_band", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Poco"), ((0, -5), 1.0, "Colt")]), expect="none"),
    dict(rule="piper_aimer_at_five", me="Piper", scene=dict(foes=[((5, 0), 1.0, "Colt")], gadget=True), expect="fire"),
    dict(rule="piper_aimer_at_five", me="Piper", scene=dict(foes=[((5, 0), 1.0, "Colt"), ((0, 3), 1.0, "Bull")], gadget=True), expect="none"),
    dict(rule="piper_no_close_shot", me="Piper", scene=dict(foes=[((3, 0), 1.0, "Bull")], gadget=True), expect="fire"),
    dict(rule="piper_no_close_shot", me="Piper", scene=dict(foes=[((3, 0), 1.0, "Bull")]), expect="hold"),
    dict(rule="piper_no_close_shot", me="Piper", scene=dict(foes=[((3, 0), 0.1, "Bull")]), expect="none"),
    dict(rule="piper_no_auto_super", me="Piper", scene=dict(foes=[((3, 0), 1.0, "Bull")], sup=True), expect="fire"),
    dict(rule="piper_outrange_duel", me="Piper", scene=dict(foes=[((7, 0), 1.0, "Brock")]), expect="move"),
    dict(rule="piper_vs_pull", me="Piper", scene=dict(foes=[((5, 0), 1.0, "Gene")]), expect="move"),
    dict(rule="piper_charge_at_range", me="Piper", scene=dict(foes=[((9, 0), 1.0, "Colt")]), expect="fire"),
    dict(rule="piper_charge_at_range", me="Piper", scene=dict(foes=[((9, 0), 1.0, "Colt"), ((0, 6), 1.0, "Mortis")]), expect="none"),
    dict(rule="piper_hyper_stat_default", me="Piper", scene=dict(foes=[((7, 0), 1.0, "Colt")], sup=True, hyper=True), expect="fire"),
    dict(rule="piper_box_from_range", me="Piper", scene=dict(boxes=[(9, 0)]), expect="fire"),
    dict(rule="piper_box_from_range", me="Piper", scene=dict(boxes=[(14, 0)]), expect="move"),
    dict(rule="piper_box_from_range", me="Piper", scene=dict(boxes=[(9, 0)], foes=[((9, 4), 1.0, "Colt")]), expect="none"),
]
