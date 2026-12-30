"""Shared topic fight_fundamentals (bsrl dev/docs/judgment/shared/fight_fundamentals.md): brawler-independent fighting
judgment for every brawler: ammo reserve, resets, second angles, regen, target choice, bush checks, engagers, aim
timing. Numbers come from P.v(rule id, "number as written"); literals are marked as not in the rule text."""
import math
import numpy as np
from realgame.judgment.core import rule, go, go_to, stay, hold, fire, gadget, hyper, aim_at, Dec, JUKE_HIGH, ATTACK, _BLOCK


def _erange(w, k):
    """enemy row k's attack range in tiles (unknown: mine, as the rules say)"""
    return float(w.erng[k]) if w.known[k] else w.rng


def _closing(w, k, v=0.5):
    """enemy row k moves toward me faster than v tiles / s"""
    d = max(w.d[k], 1e-6)
    return float(-(w.vel[k, 0] * w.xy[k, 0] + w.vel[k, 1] * w.xy[k, 1]) / d) > v


def _incoming(w, s, r=1.5):
    """an enemy projectile row heading at me (its line passes within r tiles; r not in the rule text)"""
    x, y = w.xy[s]; vx, vy = w.vel[s]; sp = math.hypot(vx, vy)
    if sp < 0.5 or vx * -x + vy * -y <= 0: return False
    return abs(x * vy - y * vx) / sp <= r


def _hittable(w, k):
    return w.d[k] <= w.rng and (w.los(k) or w.thrower)


def _free(w, x, y):
    """(x, y) tiles from me is a reachable, walkable, non-gas tile with no wall on the straight line to it"""
    r, c = w._cell(x, y); G = w.g.shape[0]
    return 0 <= r < G and 0 <= c < G and bool(w._ok()[r, c]) and not w.blocked(0.0, 0.0, x, y)


def _perp(w, ux, uy, dist, key):
    """a sidestep of `dist` tiles perpendicular to the unit line (ux, uy); keeps the side it took last time (state key),
    switches when that side is blocked"""
    nx, ny = -uy, ux; st = w.mem.state.setdefault(key, {"side": 1.0})
    for s in (st["side"], -st["side"]):
        x, y = s * nx * dist, s * ny * dist
        if _free(w, x, y): st["side"] = s; return x, y
    return None


def _reasons(w, k, P):
    """fund_engage_two_reasons' observable reasons to commit on enemy row k (its ammo is not observable)"""
    R = "fund_engage_two_reasons"
    return (int(len(w.mates) + 1 > len(w.foes)) + int(w.sup or w.gad or w.hyp)
            + int(w.cover([int(k)], P.v(R, "2")) is not None) + int(w.hp >= P.v(R, "0.7")))



# ------------------------------------------------------------------ ammo
@rule("fund_reserve_bar")
def fund_reserve_bar(w, P):
    # firing would leave < 1 bar, no finish, no diver within 2 tiles -> keep the last bar unless p(hit) >= 0.7
    R = "fund_reserve_bar"; k = w.target
    if k is None or w.bars < 1 - 1e-3 or not _hittable(w, k) or w.finish(k): return None
    if w.bars - 1 >= P.v(R, "1") or w.hit_points(k) <= w.wp["dmg"]: return None
    if any(w.diver(j) and w.d[j] <= P.v(R, "2") for j in w.foes): return None
    if w.p_hit(k) >= P.v(R, "0.7"): return None
    return hold("last bar, %s %.0f tiles at %.0f %%: keeping one shot" % (w.ename(k) or "enemy", w.d[k], 100 * w.ehp[k]))


@rule("fund_no_dump")
def fund_no_dump(w, P):
    # target beyond 0.9 x range or juking, no finish -> at most 2 shots then reposition; endgame: fire at p(hit) >= 0.5
    R = "fund_no_dump"; st = w.mem.state.setdefault(R, {"n": 0, "lf": None})
    lf = w.mem.last_fire.get(ATTACK)
    if lf is not None and lf != st["lf"]: st["lf"] = lf; st["n"] += 1
    k = w.target
    if k is None: st["n"] = 0; return None
    if w.finish(k): return None
    if 0 < round(w.left) <= P.v(R, "2", 0) and w.p_hit(k) < P.v(R, "0.5"):
        return hold("endgame, p(hit) %.2f: keeping ammo for the gas move" % w.p_hit(k))
    if not (w.d[k] > P.v(R, "0.9") * w.rng or w.juke(k) >= JUKE_HIGH): st["n"] = 0; st.pop("until", None); return None
    if st["n"] < P.v(R, "2", 1): return None
    st.setdefault("until", w.t + 1.0)        # 1 s to reposition (not in the rule text)
    if w.t >= st["until"]: st["n"] = 0; st.pop("until"); return None
    pk = w.band(k, 0.6 * w.rng, 0.85 * w.rng, los=not w.thrower) or w.cover([k], 3)   # a closer band or cover (not in the rule text)
    return hold("%s at %.0f tiles dodging: two shots, then a reset" % (w.ename(k) or "enemy", w.d[k]),
                move=("to", pk[0], pk[1]) if pk else ("stay",))


# ------------------------------------------------------------------ position
@rule("fund_break_second_angle")
def fund_break_second_angle(w, P):
    # two or more enemies with los, each within its range + 1 -> the nearest cell where at most one has los
    R = "fund_break_second_angle"
    ks = [int(k) for k in w.foes if w.los(k) and w.d[k] <= _erange(w, k) + P.v(R, "1")]
    if len(ks) < 2: return None
    best = None
    for j in ks:                              # j may keep its line; every other one is broken
        pk = w.cover([k for k in ks if k != j], 4)   # a short move: no long walk over open ground (not in the rule text)
        if pk is not None and (best is None or math.hypot(*pk) < math.hypot(*best)): best = pk
    return go_to(best, "seen from %d sides: breaking the second line" % len(ks))


@rule("fund_reset")
def fund_reset(w, P):
    # low and seen, or empty with a closer, or outnumbered -> cover within 4 tiles (never 1.5 x range in the open)
    R = "fund_reset"
    low = w.hp < P.v(R, "0.4") and any(w.los(k) for k in w.foes)
    empty = w.bars < P.v(R, "1") and any(w.d[k] <= _erange(w, k) + P.v(R, "2") and _closing(w, k) for k in w.foes)
    outn = len(w.foes) > len(w.mates) + 1
    if not (low or empty or outn): return None
    why = "hp %.0f %%" % (100 * w.hp) if low else ("empty and an enemy closing" if empty else "%d enemies vs %d of us" % (len(w.foes), len(w.mates) + 1))
    return go_to(w.cover(None, P.v(R, "4")), "%s: resetting behind cover" % why)


@rule("fund_regen_window")
def fund_regen_window(w, P):
    # no enemy within its range + 2, hp < 0.8 -> no shooting, hold cover / a bush until hp >= 0.9
    R = "fund_regen_window"; st = w.mem.state.setdefault(R, {"on": False})
    if any(w.d[k] <= _erange(w, k) + P.v(R, "2") for k in w.foes) or w.hp >= P.v(R, "0.9"): st["on"] = False; return None
    if not (st["on"] or w.hp < P.v(R, "0.8")): return None
    st["on"] = True
    pk = w.cover(None, 4) if len(w.foes) else (None if w.inbush else w.bush_near(4))   # 4 steps as fund_reset (not in the text)
    return hold("hp %.0f %%, nobody near: holding for regen" % (100 * w.hp), move=("to", pk[0], pk[1]) if pk else ("stay",))


@rule("fund_engage_two_reasons")
def fund_engage_two_reasons(w, P):
    # about to push an enemy above 25 % -> only with two reasons (outnumber, a tool up, cover behind, hp >= 0.7)
    R = "fund_engage_two_reasons"; k = w.target
    if k is None or w.ehp[k] <= P.frac(R, "25") or w.d[k] <= w.rng or w.d[k] > 12: return None   # a push = closing past my range
    n = _reasons(w, k, P)
    if n >= 2: return None
    return stay("%d reason(s) to push %s at %.0f %%: holding" % (n, w.ename(k) or "the enemy", 100 * w.ehp[k]))


@rule("fund_leave_after_kill")
def fund_leave_after_kill(w, P):
    # a kill just happened near me -> a cube within 2 tiles only if no other enemy within 6, then back to cover
    R = "fund_leave_after_kill"; st = w.mem.state.setdefault(R, {})
    k = w.target; last = st.get("last")
    if last is not None and not any(math.hypot(w.xy[j, 0] - last[0], w.xy[j, 1] - last[1]) < 1.5 for j in w.foes):
        st["kill_t"] = w.t                    # the low target in my range vanished: a kill (1.5 tiles, 20 %, 3 s: not in the text)
    st["last"] = (float(w.xy[k, 0]), float(w.xy[k, 1])) if k is not None and w.ehp[k] < 0.2 and w.d[k] <= w.rng else None
    if w.t - st.get("kill_t", -99.0) > 3.0: return None
    near = [int(c) for c in w.cubes_at if w.d[c] <= P.v(R, "2")]
    if near and not any(w.d[j] <= P.v(R, "6") for j in w.foes):
        c = min(near, key=lambda c: w.d[c])
        return go(w.xy[c, 0], w.xy[c, 1], "kill done: taking the cube, then leaving")
    if len(w.foes): return go_to(w.cover(None, 4), "kill done: back to cover")
    return None


# ------------------------------------------------------------------ targets
@rule("fund_target_threat_first")
def fund_target_threat_first(w, P):
    # two or more hittable, none below 25 % -> the one that can kill me soonest, then lowest hp, then closest
    R = "fund_target_threat_first"
    hit = [int(k) for k in w.foes if _hittable(w, k)]
    if len(hit) < 2 or any(w.ehp[k] < P.frac(R, "25") for k in hit): return None
    k = min(hit, key=lambda k: (0 if w.known[k] and w.d[k] <= w.erng[k] else 1, w.hit_points(k), w.d[k]))
    return aim_at(k, "%s %.0f tiles can hit me: the threat first" % (w.ename(k) or "enemy", w.d[k]))


@rule("fund_focus_and_pinch")
def fund_focus_and_pinch(w, P):
    # a mate fights an enemy I can hit -> its target, from >= 2 tiles off the mate and >= 45 deg off its line
    R = "fund_focus_and_pinch"
    best = None
    for m in w.mates:
        for k in w.foes:
            dm = math.hypot(*(w.xy[k] - w.xy[m]))
            if dm <= 7.0 and _hittable(w, k) and (best is None or dm < best[0]): best = (dm, int(m), int(k))   # 7: "fights" (not in the text)
    if best is None: return None
    _, m, k = best; kx, ky = w.xy[k]; mx, my = w.xy[m]
    am = math.atan2(my - ky, mx - kx); r = min(0.85 * w.rng, max(w.d[k], 2.0)); lo, gap = math.radians(P.v(R, "45")), P.v(R, "2")
    def ok(x, y):
        a = abs((math.atan2(y - ky, x - kx) - am + math.pi) % (2 * math.pi) - math.pi)
        return a >= lo and math.hypot(x - mx, y - my) >= gap
    if ok(0.0, 0.0): return aim_at(k, "mate on %s: same target, from the side" % (w.ename(k) or "the enemy"))
    pts = [(kx + r * math.cos(a), ky + r * math.sin(a)) for a in np.linspace(-math.pi, math.pi, 24, endpoint=False)]
    pts = [p for p in pts if ok(*p)]
    if not pts: return aim_at(k, "mate on %s: same target" % (w.ename(k) or "the enemy"))
    x, y = min(pts, key=lambda p: math.hypot(*p))
    return go(x, y, "mate on %s: same target, from the side" % (w.ename(k) or "the enemy"), target=k)


@rule("fund_charge_on_easy")
def fund_charge_on_easy(w, P):
    # super not ready, two hittable, one p(hit) >= 1.5 x the other, no finish -> charge on the easy one
    R = "fund_charge_on_easy"
    if w.sup: return None
    hit = [int(k) for k in w.foes if _hittable(w, k)]
    if len(hit) < 2 or any(w.finish(k) for k in hit): return None
    ph = {k: w.p_hit(k) for k in hit}; e = max(hit, key=ph.get); o = min(hit, key=ph.get)
    if ph[e] < P.v(R, "1.5") * ph[o]: return None
    return aim_at(e, "super charging: shooting the easy %s" % (w.ename(e) or "target"))


# ------------------------------------------------------------------ aim
@rule("fund_still_aim")
def fund_still_aim(w, P):
    # one precision projectile, target beyond 0.7 x range, nothing incoming, no other enemy with los -> stand for the shot
    R = "fund_still_aim"; k = w.target
    if k is None or w.thrower or w.c[7] > 0.5 or w.c[5] * 10 > 1.5: return None   # cond 5 = bullets / 10, 7 = melee
    if not w.los(k) or w.bars < 1 - 1e-3 or not (P.v(R, "0.7") * w.rng < w.d[k] <= w.rng): return None
    if any(_incoming(w, s) for s in w.shots) or any(w.los(j) for j in w.foes if j != k): return None
    return stay("no shot incoming: steady for the long shot")


@rule("fund_quickfire_close")
def fund_quickfire_close(w, P):
    # enemy within 0.35 x range, a diver within 2 tiles, < 15 % within 0.5 x range, or juking -> quick-fire (no lead)
    R = "fund_quickfire_close"; k = w.target
    if k is None or w.bars < 1 - 1e-3 or not _hittable(w, k): return None
    q = (w.d[k] <= P.v(R, "0.35") * w.rng or any(w.diver(j) and w.d[j] <= P.v(R, "2") for j in w.foes)
         or (w.ehp[k] < P.frac(R, "15") and w.d[k] <= P.v(R, "0.5") * w.rng) or w.juke(k) >= JUKE_HIGH)
    if not q: return None
    return fire((float(w.xy[k, 0]), float(w.xy[k, 1])), "%s %.1f tiles: quick-fire" % (w.ename(k) or "enemy", w.d[k]))


@rule("fund_aim_exit")
def fund_aim_exit(w, P):
    # an enemy went behind a wall (not a bush) < 2 s ago, within range -> pre-aim its exit, don't fire into the wall
    R = "fund_aim_exit"; k = w.target
    if w.thrower: return None
    behind = k is not None and not w.los(k) and w.d[k] <= w.rng and not w.on_bush(*w.xy[k])
    lost = k is None and any(math.hypot(s["x"], s["y"]) <= w.rng and not w.on_bush(s["x"], s["y"])
                             for s in w.mem.remembered(P.v(R, "2"), bush=False))
    if not (behind or lost): return None
    return hold("enemy behind the wall: aiming its exit", move=("stay",) if w.ranged else None)


@rule("fund_aim_after_direction_change")
def fund_aim_after_direction_change(w, P):
    # the enemy just changed direction (< 0.3 s) -> fire now; a juker otherwise waits for its next change
    R = "fund_aim_after_direction_change"; st = w.mem.state.setdefault(R, {}); k = w.target
    if k is None or w.c[7] > 0.5: return None
    tr = next((t for t in w.mem.tracks if t["k"] == k), None)
    if tr is not None:
        prev = st.get("f")
        if prev is not None and prev[0] == k and tr["flips"] > prev[1] * 0.97 + 0.5: st["t"] = w.t   # a flip this decision
        st["f"] = (int(k), tr["flips"])
    if w.bars < 1 - 1e-3 or not _hittable(w, k): return None
    if w.t - st.get("t", -99.0) < P.v(R, "0.3"): return fire(k, "%s just turned: firing" % (w.ename(k) or "enemy"))
    if w.juke(k) >= JUKE_HIGH and not w.finish(k) and w.bars < w.max_bars - 1e-3:
        return hold("%s juking: waiting for its next turn" % (w.ename(k) or "enemy"))
    return None


@rule("fund_miss_reset")
def fund_miss_reset(w, P):
    # my last 2 shots missed the same enemy (its hp did not drop) -> pause 0.5 s, then a new tempo
    R = "fund_miss_reset"; st = w.mem.state.setdefault(R, {"miss": 0, "shot": None, "lf": None}); k = w.target
    if k is None: st.update(miss=0, shot=None); st.pop("until", None); return None
    lf = w.mem.last_fire.get(ATTACK)
    if lf is not None and lf != st["lf"]: st["lf"] = lf; st["shot"] = (w.t, int(k), float(w.ehp[k]))
    sh = st["shot"]
    if sh is not None and w.t - sh[0] >= 0.8:       # 0.8 s: flight + hit read (not in the rule text)
        if sh[1] == k: st["miss"] = st["miss"] + 1 if w.ehp[k] >= sh[2] - 0.01 else 0
        st["shot"] = None
    if st["miss"] < P.v(R, "2"): return None
    st.setdefault("until", w.t + P.v(R, "0.5"))
    if w.t >= st["until"]: st["miss"] = 0; st.pop("until"); return None
    return hold("%d misses on %s: pausing to re-read" % (st["miss"], w.ename(k) or "the enemy"))


@rule("fund_extended_shot")
def fund_extended_shot(w, P):
    # a 1v1 with an enemy of similar range, I just fired -> back up 1 tile out of its reply
    R = "fund_extended_shot"
    if len(w.foes) != 1: return None
    k = int(w.foes[0]); lf = w.mem.last_fire.get(ATTACK)
    if not w.known[k] or abs(w.erng[k] - w.rng) > 1.5 or lf is None or w.t - lf > 0.3: return None   # similar = 1.5 tiles, just = 0.3 s (not in the text)
    if w.d[k] > w.erng[k] + 1.0: return None
    return go_to(w.away(k, P.v(R, "1")), "just fired: backing out of %s's reply" % (w.ename(k) or "its"))


# ------------------------------------------------------------------ bushes, engagers
@rule("fund_bush_check")
def fund_bush_check(w, P):
    # a bush near my way, not checked in 8 s -> full ammo: shoot it; low / short / alone vs 2: go around it
    R = "fund_bush_check"
    if w.inbush or any(w.d[k] <= w.rng for k in w.foes) or w.mem.since(R) < P.v(R, "8"): return None
    near = w.bush & (w.td <= w.rng)
    if not near.any(): return None
    low = w.hp < P.v(R, "0.5") or w.bars < P.v(R, "2", 1) or (len(w.foes) >= P.v(R, "2", 2) and not len(w.mates))
    if low:
        close = w.bush & (w.td <= P.v(R, "2", 0))
        if not close.any(): return None
        j = np.unravel_index(int(np.argmin(np.where(close, w.td, np.inf))), close.shape)
        return go_to(w.flee([(float(w.ox[j]), float(w.oy[j]))], 1, 3), "bush %.0f tiles unchecked, low: going around" % w.td[j])
    if w.bars < w.max_bars - 1e-3: return None
    for j in sorted(zip(*np.nonzero(near)), key=lambda rc: w.td[rc]):
        x, y = float(w.ox[j]), float(w.oy[j])
        if w.thrower or not w.blocked(0.0, 0.0, x, y):
            w.mem.mark(R)
            return fire((x, y), "bush %.0f tiles unchecked: shooting it first" % w.td[j])
    return None


@rule("fund_hidden_hold")
def fund_hidden_hold(w, P):
    # in a bush, full ammo, an enemy approaching -> hold fire until it is within 0.7 x range; let a stronger one pass
    R = "fund_hidden_hold"; k = w.target
    if not w.inbush or k is None or w.bars < w.max_bars - 1e-3 or w.d[k] <= P.v(R, "0.7") * w.rng: return None
    if _closing(w, k): return hold("in the bush, %s %.0f tiles: waiting for the full volley" % (w.ename(k) or "enemy", w.d[k]), move=("stay",))
    if w.R[k] > 1.0: return hold("in the bush: letting the stronger %s pass" % (w.ename(k) or "enemy"), move=("stay",))
    return None


@rule("fund_vs_engager")
def fund_vs_engager(w, P):
    # a known tank / assassin within its super reach + 2 -> wall within 1 tile, keep 2 bars; a thrower within range + 1 -> open ground
    R = "fund_vs_engager"
    wallm = _BLOCK[w.g]; dw = w.dist_to(wallm)
    eng = thr = None
    for k in sorted(w.foes, key=lambda k: w.d[k]):
        if not w.known[k]: continue
        if eng is None and w.eclass(k) in ("tank", "assassin") and w.d[k] <= max(w.esup[k], w.erng[k]) + P.v(R, "2", 0): eng = int(k)
        if thr is None and w.thrown[k] and w.d[k] <= w.erng[k] + P.v(R, "1", 0): thr = int(k)
    if eng is not None:
        k = w.target; keep = w.bars - 1 < P.v(R, "2", 1) - 1e-3 and not (k is not None and w.finish(k))
        mv = None
        if dw[w._cell(0, 0)] > P.v(R, "1", 1):
            ok = w._ok() & (dw <= P.v(R, "1", 1)) & (w.steps <= 4)    # 4 steps (not in the rule text)
            pk = w.tile_pick(ok, w.steps) if ok.any() else None
            mv = ("to", pk[0], pk[1]) if pk else None
        if mv is None and not keep: return None
        return Dec("%s %.0f tiles, engage unused: wall-side, ammo kept" % (w.ename(eng) or "engager", w.d[eng]), move=mv, fire="hold" if keep else None)
    if thr is not None and dw[w._cell(0, 0)] < 2.0:                  # in a walled pocket: < 2 tiles to a wall (not in the text)
        ok = w._ok() & (w.steps <= 3) & (dw > dw[w._cell(0, 0)])
        pk = w.tile_pick(ok, -dw + 0.1 * w.steps) if ok.any() else None
        return go_to(pk, "thrower %s near: out of the pocket into the open" % (w.ename(thr) or ""))
    return None


# ------------------------------------------------------------------ super, gadget, hypercharge
@rule("fund_super_no_poke")
def fund_super_no_poke(w, P):
    # attack super ready, no save / self-defence, my ammo alone kills the target -> finish with ammo, keep the super
    k = w.target
    if not (w.sup and w.satk) or k is None or w.bars < 1 - 1e-3 or not _hittable(w, k): return None
    if w.hp < 0.4 or any(w.ehp[m] < 0.4 for m in w.mates): return None   # self-defence / a mate save: 40 % as tactics.py (not in the text)
    if w.hit_points(k) > math.floor(w.bars + 1e-3) * w.wp["dmg"]: return None
    return fire(k, "%s at %.0f %%, ammo kills: saving the super" % (w.ename(k) or "enemy", 100 * w.ehp[k]))


@rule("fund_gadget_purpose")
def fund_gadget_purpose(w, P):
    # gadget ready -> only to escape (hp < 0.4, threat in reach) or to secure a kill
    R = "fund_gadget_purpose"
    if not w.gad: return None
    thr = [int(k) for k in w.foes if w.d[k] <= w.reach[k]]
    if w.hp < P.v(R, "0.4") and thr:
        k = min(thr, key=lambda k: w.d[k])
        return gadget((-float(w.xy[k, 0]), -float(w.xy[k, 1])), "hp %.0f %%, %s in reach: gadget to escape" % (100 * w.hp, w.ename(k) or "enemy"))
    k = w.target
    if k is not None and w.finish(k) and (w.los(k) or w.thrower):
        return gadget(k, "gadget to secure %s" % (w.ename(k) or "the kill"))
    return None


@rule("fund_hyper_on_commit")
def fund_hyper_on_commit(w, P):
    # hyper ready and a commit with two reasons or a super finish -> hypercharge first; not with an escape super
    k = w.target
    if not (w.hyp and w.sup and w.satk) or k is None or w.d[k] > max(w.srng, w.rng): return None
    if not (w.finish(k) or w.ehp[k] < 0.4 or _reasons(w, k, P) >= 2): return None   # super finish: <= 40 % as tactics.py (not in the text)
    return hyper("committing on %s: hypercharge first" % (w.ename(k) or "the enemy"))


# ------------------------------------------------------------------ dodging
@rule("fund_dodge_perpendicular")
def fund_dodge_perpendicular(w, P):
    # one known shooter with a straight line to me (I am in its range) -> strafe perpendicular, never toward / away
    sh = [int(k) for k in w.foes if w.known[k] and w.los(k) and not w.melee[k] and not w.thrown[k] and w.d[k] <= w.erng[k]]
    if len(sh) != 1: return None
    k = sh[0]; st = w.mem.state.setdefault("fund_dodge_perpendicular", {"side": 1.0, "t": w.t})
    if w.t - st["t"] > 1.5: st["side"] = -st["side"]; st["t"] = w.t    # a side switch every 1.5 s (fund_dodge_rhythm's 1-2 s)
    ux, uy = w.xy[k] / max(w.d[k], 1e-6)
    pk = _perp(w, ux, uy, 2.0, "fund_dodge_perpendicular")
    return go_to(pk, "%s %.0f tiles: strafing across its line" % (w.ename(k) or "shooter", w.d[k]))


SKIPPED = {
    "fund_count_enemy_shots": "perception rule: needs NEW:shot_origin / NEW:enemy_ammo",
    "fund_punish_empty": "acts on enemy ammo (NEW:enemy_ammo) or a missed enemy shot, not observable",
    "fund_bait_peek": "needs the enemy's ammo / shot origin to time the peek (NEW:enemy_ammo, NEW:shot_origin)",
    "fund_dodge_rhythm": "dodge timing by enemy aim style and own move history (NEW:enemy_aim_style, NEW:own_move_history)",
    "fund_dodge_before_shot": "needs the enemy's fire timing / aim style (NEW:enemy_aim_style)",
    "fund_memorize_rhythm": "per-enemy dodge-pattern aim: aim mechanics the decision cannot express",
    "fund_safe_side": "a hold-position scorer (edge, L-wall bush, map centre) the W helpers do not have",
}

CHECKS = [
    dict(rule="fund_reserve_bar", me="Shelly", scene=dict(foes=[((7, 0), 0.8, "Colt")], vel={0: (0, 3)}, ammo=0.5), expect="hold"),
    dict(rule="fund_reserve_bar", me="Shelly", scene=dict(foes=[((3, 0), 0.8, "Colt")], ammo=0.5), expect="none"),
    dict(rule="fund_no_dump", me="Shelly", scene=dict(foes=[((7.2, 0), 0.9, "Colt")]),
         mem={"state": {"fund_no_dump": {"n": 2, "lf": None}}}, expect="hold"),
    dict(rule="fund_no_dump", me="Shelly", scene=dict(foes=[((7.6, 0), 0.9, "Colt")], vel={0: (0, 6)}, left=2), expect="hold"),
    dict(rule="fund_no_dump", me="Shelly", scene=dict(foes=[((4, 0), 0.9, "Colt")], left=5), expect="none"),
    dict(rule="fund_break_second_angle", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Colt"), ((0, 6), 1.0, "Colt")],
         grid=dict(wall=[(2, -1, 2, 1)])), expect="move"),
    dict(rule="fund_break_second_angle", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="fund_reset", me="Shelly", scene=dict(foes=[((4, 0), 1.0, "Shelly")], hp=0.3, grid=dict(wall=[(-1, 0, -1, 0)])), expect="move"),
    dict(rule="fund_reset", me="Shelly", scene=dict(foes=[((4, 0), 1.0, "Shelly")], hp=0.9), expect="none"),
    dict(rule="fund_regen_window", me="Colt", scene=dict(hp=0.5, grid=dict(bush=[(2, -1, 3, 1)])), expect="hold"),
    dict(rule="fund_regen_window", me="Colt", scene=dict(hp=0.5, foes=[((5, 0), 1.0, "Shelly")]), expect="none"),
    dict(rule="fund_engage_two_reasons", me="Shelly", scene=dict(foes=[((10, 0), 0.8, "Colt")], hp=0.5), expect="move"),
    dict(rule="fund_engage_two_reasons", me="Shelly", scene=dict(foes=[((10, 0), 0.8, "Colt")], sup=True), expect="none"),
    dict(rule="fund_leave_after_kill", me="Shelly", scene=dict(cubes=[(1, 1)]), mem={"state": {"fund_leave_after_kill": {"kill_t": 0.0}}}, expect="move"),
    dict(rule="fund_leave_after_kill", me="Shelly", scene=dict(cubes=[(1, 1)]), expect="none"),
    dict(rule="fund_target_threat_first", me="Shelly", scene=dict(foes=[((1.5, 0), 1.0, "Edgar"), ((6, 0), 0.5, "Piper")]), expect="target"),
    dict(rule="fund_target_threat_first", me="Shelly", scene=dict(foes=[((1.5, 0), 1.0, "Edgar"), ((6, 0), 0.2, "Piper")]), expect="none"),
    dict(rule="fund_focus_and_pinch", me="Colt", scene=dict(team=2, mates=[((3, 0), 1.0, "Shelly")], foes=[((6, 0), 1.0, "Colt")]), expect="move"),
    dict(rule="fund_focus_and_pinch", me="Colt", scene=dict(team=1, foes=[((6, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="fund_charge_on_easy", me="Shelly", scene=dict(foes=[((2, 0), 0.9, "Frank"), ((7, 0), 0.6, "Colt")], vel={1: (0, 5)}), expect="target"),
    dict(rule="fund_still_aim", me="Piper", scene=dict(foes=[((9, 0), 1.0, "Colt")]), expect="move"),
    dict(rule="fund_still_aim", me="Piper", scene=dict(foes=[((9, 0), 1.0, "Colt"), ((0, 5), 1.0, "Colt")]), expect="none"),
    dict(rule="fund_quickfire_close", me="Shelly", scene=dict(foes=[((1.5, 0), 1.0, "Mortis")]), expect="fire"),
    dict(rule="fund_quickfire_close", me="Colt", scene=dict(foes=[((7, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="fund_aim_exit", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Colt", True)]), expect="hold"),
    dict(rule="fund_aim_after_direction_change", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Colt")]),
         mem={"state": {"fund_aim_after_direction_change": {"t": 0.05}}}, expect="fire"),
    dict(rule="fund_aim_after_direction_change", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="fund_miss_reset", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Colt")]),
         mem={"state": {"fund_miss_reset": {"miss": 2, "shot": None, "lf": None}}}, expect="hold"),
    dict(rule="fund_extended_shot", me="Colt", scene=dict(foes=[((7, 0), 1.0, "Colt")]), mem={"last_fire": {1: 0.05}}, expect="move"),
    dict(rule="fund_extended_shot", me="Colt", scene=dict(foes=[((7, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="fund_bush_check", me="Shelly", scene=dict(grid=dict(bush=[(3, -1, 4, 1)])), expect="fire"),
    dict(rule="fund_bush_check", me="Shelly", scene=dict(hp=0.3, grid=dict(bush=[(1, -1, 2, 1)])), expect="move"),
    dict(rule="fund_bush_check", me="Shelly", scene=dict(grid=dict(bush=[(3, -1, 4, 1)])), mem={"timers": {"fund_bush_check": 2}}, expect="none"),
    dict(rule="fund_hidden_hold", me="Shelly", scene=dict(foes=[((7, 0), 1.0, "Colt")], vel={0: (-2, 0)}, inbush=True), expect="hold"),
    dict(rule="fund_hidden_hold", me="Shelly", scene=dict(foes=[((7, 0), 1.0, "Colt")], vel={0: (-2, 0)}), expect="none"),
    dict(rule="fund_vs_engager", me="Colt", scene=dict(foes=[((5, 0), 1.0, "Edgar")], grid=dict(wall=[(-1, 2, 1, 2)])), expect="move"),
    dict(rule="fund_vs_engager", me="Colt", scene=dict(foes=[((5, 0), 1.0, "Edgar")], ammo=0.6), expect="hold"),
    dict(rule="fund_vs_engager", me="Colt", scene=dict(foes=[((5, 0), 1.0, "Barley")], grid=dict(wall=[(-1, 1, 1, 1)])), expect="move"),
    dict(rule="fund_super_no_poke", me="Colt", scene=dict(foes=[((5, 0), 0.1, "Shelly")], sup=True), expect="fire"),
    dict(rule="fund_super_no_poke", me="Colt", scene=dict(foes=[((5, 0), 1.0, "Shelly")], sup=True), expect="none"),
    dict(rule="fund_gadget_purpose", me="Shelly", scene=dict(foes=[((2, 0), 1.0, "Shelly")], hp=0.3, gadget=True), expect="fire"),
    dict(rule="fund_gadget_purpose", me="Shelly", scene=dict(foes=[((2, 0), 1.0, "Shelly")], gadget=True), expect="none"),
    dict(rule="fund_hyper_on_commit", me="Colt", scene=dict(foes=[((3, 0), 0.1, "Shelly")], sup=True, hyper=True), expect="fire"),
    dict(rule="fund_dodge_perpendicular", me="Shelly", scene=dict(foes=[((7, 0), 1.0, "Colt")]), expect="move"),
    dict(rule="fund_dodge_perpendicular", me="Shelly", scene=dict(foes=[((7, 0), 1.0, "Colt"), ((0, 7), 1.0, "Colt")]), expect="none"),
]
