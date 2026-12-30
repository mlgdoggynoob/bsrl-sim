"""Shared class rules for supports and controllers (docs judgment/shared/class_support_controller.md). Each rule tests
my class (w.cls support / controller) or my super's kind: heal / summon facts from the game tables (roles.facts: sheal,
shealx, ssum, spull), the rest from short live-name lists marked as stand-ins (the sim has no own-super-kind input).
A super cannot be held by a decision: "hold the super" is played as a main-attack poke (it takes the fire channel)."""
import functools, math
import numpy as np
from realgame.judgment.core import rule, go, go_to, stay, hold, fire, sup, hyper, gadget, aim_at, Dec, ATTACK, SUPER
from realgame.judgment import core as C
from realgame import obs_v5 as O


# ------------------------------------------------------------------ helpers
@functools.lru_cache(None)
def _facts(me):
    from realgame import roles
    try: return roles.facts(me)
    except Exception: return {}


def _sc(w): return w.cls in ("support", "controller")
def _heal_sup(w): f = _facts(w.me); return bool(f.get("sheal") or f.get("shealx") == "area")   # Poco, Byron, Berry
def _heal_summon(w): return _facts(w.me).get("shealx") == "summon"                             # Pam's turret
def _summon(w): return bool(_facts(w.me).get("ssum"))


_HEAL_ATK = ("Byron", "Berry")                               # main attack heals mates (stand-in list)
_SHIELD = ("Gus",)                                           # shield super (stand-in list)
_SPEED = ("Max",)                                            # speed-buff super
_KNOCK = ("Gale", "Shelly", "Frank")                         # knockback / stun super
_PULL = ("Gene", "Tara")
_CC = _KNOCK + _PULL + ("Lou", "Spike", "Charlie", "Bo", "Emz", "Otis")   # crowd-control super (stand-in for NEW:own_cc_kind)
_DENY = ("Emz", "Jessie")                                    # area-denial enemies (cluster deny)
_SPAWNER = ("Nita", "Tara", "Eve", "Gene", "Gray", "Jessie", "Penny", "Mr. P")
_FEED = {"Pam": ("Colette", "8-Bit", "Jessie", "Lou"), "Poco": ("Emz", "Jessie"), "Surge": ()}   # SpenLC counters; Surge: throwers


def _cc(w): return w.live in _CC or bool(_facts(w.me).get("spull"))
def _pull(w): return w.live in _PULL or bool(_facts(w.me).get("spull"))


def _mover(w, k):
    """a mobile enemy: melee, short range or a dash / jump super, or class assassin"""
    return bool(w.diver(k) or w.eclass(k) == "assassin")


def _closing(w, k):
    d = max(float(w.d[k]), 1e-3)
    return -float(w.vel[k][0] * w.xy[k][0] + w.vel[k][1] * w.xy[k][1]) / d


def _dist(w, a, b):
    return float(math.hypot(*(w.xy[a] - w.xy[b])))


def _threatened(w, m):
    """enemies within their reach of row m"""
    return [int(k) for k in w.foes if _dist(w, k, m) <= w.reach[k]]


def _shoot_ok(w, k):
    return k is not None and w.bars >= 1 - 1e-3 and w.d[k] <= w.rng and (w.los(k) or w.thrower)


def _keep_super(w, why):
    """'hold the super': poke the target with the main attack (takes the fire channel), else only record"""
    k = w.target
    return fire(k, why + " (poking)") if _shoot_ok(w, k) else Dec(why)


def _tsum(w):
    """own / mate summon rows (obs class teammate_summon)"""
    e = w.e; on = e[:, 0] > 0.5; cls = 1 + np.argmax(e[:, 1:1 + len(O.ENT)], 1)
    return np.flatnonzero(on & (cls == 1 + O.ENT.index("teammate_summon")))


def _station(w):
    """my summon's (dx, dy, hp): the nearest teammate_summon row, else where my summon rule threw it (Mem, shifted by my
    moves, kept 20 s: no summon hp then, 1.0)"""
    rows = _tsum(w)
    if len(rows):
        k = int(min(rows, key=lambda j: w.d[j])); return float(w.xy[k][0]), float(w.xy[k][1]), float(w.ehp[k])
    st = w.mem.state.get("summon")
    if not st or w.t - st["t"] > 20.0: return None                                  # 20 s: a summon's usual life (stand-in)
    dt = w.t - st["tu"]; st["x"] -= w.myvel[0] * dt; st["y"] -= w.myvel[1] * dt; st["tu"] = w.t
    return st["x"], st["y"], 1.0


def _threw(w, x, y):
    w.mem.state["summon"] = dict(x=float(x), y=float(y), t=w.t, tu=w.t)


def _tiles(w, test, max_steps=6):
    ok = w.walk & np.isfinite(w.steps) & (w.steps <= max_steps) & (w.dist_to(w.poison) >= 1.0)
    for r, c in sorted(zip(*np.nonzero(ok)), key=lambda rc: w.steps[rc]):
        x, y = float(w.ox[r, c]), float(w.oy[r, c])
        if test(x, y): return x, y
    return None


def _pts(w, lo, hi):
    """tile centres lo..hi tiles from me (any walkable or not: a throw target)"""
    m = (w.td >= lo) & (w.td <= hi)
    return [(float(w.ox[r, c]), float(w.oy[r, c])) for r, c in sorted(zip(*np.nonzero(m)), key=lambda rc: w.td[rc])]


# ------------------------------------------------------------------ P1
@rule("support_heal_early")
def support_heal_early(w, P):
    # team > 1, heal super / heal attack ready, a mate in heal reach below 70 % with an enemy within its reach -> heal now
    if w.team <= P.v("support_heal_early", "1"): return None
    hs, ha = w.sup and _heal_sup(w), w.live in _HEAL_ATK and w.bars >= 1 - 1e-3
    if not (hs or ha): return None
    cut = P.frac("support_heal_early", "70")
    ms = [int(m) for m in w.mates if w.ehp[m] < cut and _threatened(w, m)]
    for m in sorted(ms, key=lambda j: w.ehp[j]):
        why = "mate %.0f tiles at %.0f %% under fire: healing now" % (w.d[m], 100 * w.ehp[m])
        if hs and w.d[m] <= max(w.srng, 3.0): return sup(m, why)                     # 3 tiles: around-me heals (srange 0)
        if ha and w.d[m] <= w.rng: return fire(m, why)
    return None


@rule("support_save_heal_super")
def support_save_heal_super(w, P):
    # area-heal super ready: 2+ hurt mates in range (or me low) -> super now; one mate hurt >= 50 %, safe -> hold it
    if w.team <= 1 or not (w.sup and _heal_sup(w)): return None
    rr = max(w.srng, 3.0)
    hurt = [int(m) for m in w.mates if w.ehp[m] < 0.95 and w.d[m] <= rr]            # < 95 %: hurt (no number in text)
    if len(hurt) >= P.v("support_save_heal_super", "2") or (w.hp < 0.35 and len(w.foes)):   # planner low_hp: 0.35
        pts = hurt or []
        aim = w.centre(pts) if pts else (0.0, 0.0)
        return sup(aim, "%d hurt in range: healing now" % max(len(hurt), 1))
    if len(hurt) == 1 and w.ehp[hurt[0]] >= P.frac("support_save_heal_super", "50") and not _threatened(w, hurt[0]):
        return _keep_super(w, "one mate at %.0f %% and safe: saving the heal for two" % (100 * w.ehp[hurt[0]]))
    return None


@rule("support_no_overheal")
def support_no_overheal(w, P):
    # plain heal super ready, everyone in its radius >= 90 % -> hold; hypercharge ready and a push starting -> hypercharge
    if not (w.sup and _heal_sup(w)): return None
    rr = max(w.srng, 3.0); cut = P.frac("support_no_overheal", "90")
    if w.hp < cut or any(w.ehp[m] < cut for m in w.mates if w.d[m] <= rr): return None
    k = w.target
    if w.hyp and k is not None and w.d[k] <= w.rng: return hyper("team full, push on: hypercharged heal for shields")
    return _keep_super(w, "team full: holding the heal")


@rule("support_heal_or_finish")
def support_heal_or_finish(w, P):
    # attack / super heals and damages: enemy < 30 % in super range -> super it; no enemy within 1.2 x range -> heal a mate
    if w.live not in _HEAL_ATK: return None
    fin = [int(k) for k in w.foes if w.ehp[k] < P.frac("support_heal_or_finish", "30") and w.d[k] <= max(w.srng, 1.0)]
    if w.sup and fin: return sup(fin[0], "%s at %.0f %%: finishing with the super" % (w.ename(fin[0]) or "enemy", 100 * w.ehp[fin[0]]))
    if any(w.d[k] <= P.v("support_heal_or_finish", "1.2") * w.rng for k in w.foes): return None   # poke (base)
    hurt = [int(m) for m in w.mates if w.ehp[m] < 0.95 and w.d[m] <= w.rng]
    if not hurt or w.bars < 1 - 1e-3: return None
    m = min(hurt, key=lambda j: w.d[j])
    return fire(m, "no enemy near: healing the closest mate %.0f tiles" % w.d[m])


@rule("support_shield_timing")
def support_shield_timing(w, P):
    # shield super: a mate in range with an enemy within 3 tiles, or 2+ enemies within reach of me -> shield then
    if not (w.sup and w.live in _SHIELD): return None
    ms = [int(m) for m in w.mates if w.d[m] <= max(w.srng, 1.0) and w.ehp[m] < 1.0
          and any(_dist(w, k, m) <= P.v("support_shield_timing", "3") for k in w.foes)]
    if ms:
        m = min(ms, key=lambda j: w.ehp[j]); return sup(m, "enemy on my mate %.0f tiles off: shielding now" % w.d[m])
    if len([k for k in w.foes if w.d[k] <= w.reach[k]]) >= P.v("support_shield_timing", "2"): return sup((0.0, 0.0), "two on me: shielding myself")
    return None


@rule("support_heal_station_behind_wall")
def support_heal_station_behind_wall(w, P):
    # heal-summon super ready, me or a mate < 70 %, no station alive -> throw it 2-4 tiles behind with a wall to the enemy
    if not (w.sup and _heal_summon(w)) or _station(w) is not None: return None
    cut = P.frac("support_heal_station_behind_wall", "70")
    if not (w.hp < cut or any(w.ehp[m] < cut for m in w.mates)): return None
    k = w.nearest(); lo, hi = P.v("support_heal_station_behind_wall", "2"), min(4.0, max(w.srng, 2.0))   # "2-4 tiles"
    if k is None: x, y = 0.0, 0.0
    else:
        kx, ky = w.xy[k]
        cand = [p for p in _pts(w, lo, hi) if math.hypot(kx - p[0], ky - p[1]) > w.d[k]]
        walled = [p for p in cand if w.blocked(p[0], p[1], kx, ky)]
        if not walled and not cand: return None
        x, y = (walled or cand)[0]
    _threw(w, x, y)
    return sup((x, y), "heal station %.0f tiles behind%s" % (math.hypot(x, y), " the wall" if k is not None and w.blocked(x, y, *w.xy[k]) else ""))


@rule("controller_save_interrupt_for_dive")
def controller_save_interrupt_for_dive(w, P):
    # crowd-control super / gadget; a diver within 10 tiles -> hold it, fire it once the diver is within 3 tiles
    if not ((w.sup and _cc(w)) or w.gad): return None
    ks = [int(k) for k in w.foes if _mover(w, k) and w.d[k] <= P.v("controller_save_interrupt_for_dive", "10")]
    if not ks or not _sc(w): return None
    k = min(ks, key=lambda j: w.d[j]); who = w.ename(k) or "diver"
    if w.d[k] <= P.v("controller_save_interrupt_for_dive", "3"):
        if w.sup and _cc(w) and w.d[k] <= max(w.srng, 2.0): return sup(k, "%s on me: crowd control now" % who)
        if w.gad: return gadget(k, "%s on me: gadget now" % who)
        return None
    return _keep_super(w, "%s %.0f tiles: holding the crowd control for the dive" % (who, w.d[k]))


@rule("controller_peel_mate")
def controller_peel_mate(w, P):
    # control super / gadget ready, an enemy within 2.5 tiles of a mate and in my super range -> hit it, then focus it
    if not ((w.sup and _cc(w)) or w.gad) or not _sc(w): return None
    for m in w.mates:
        for k in w.foes:
            if _dist(w, k, m) <= P.v("controller_peel_mate", "2.5"):
                why = "%s on my mate: knocking it off" % (w.ename(k) or "enemy")
                if w.sup and _cc(w) and w.d[k] <= max(w.srng, 2.0): return sup(int(k), why, target=int(k))
                if w.gad and w.d[k] <= w.rng: return gadget(int(k), why, target=int(k))
    return None


# ------------------------------------------------------------------ P2
@rule("support_speed_buff_fight")
def support_speed_buff_fight(w, P):
    # speed-buff super; a fight on with a mate in the buff radius, or retreating low with mates -> buff
    if not (w.sup and w.live in _SPEED) or w.team <= 1 or not len(w.mates): return None
    near = w.mates_near(5.0)                                                         # ~5 tiles buff radius (no number in text)
    k = w.target
    if near and k is not None and w.d[k] <= w.rng: return sup(k, "fight on, mate beside me: speed boost")
    if near and w.hp < 0.35 and len(w.foes): return sup(None, "retreating low with my mate: speed boost")   # planner low_hp
    return None


@rule("controller_knockback_target")
def controller_knockback_target(w, P):
    # knockback super, an enemy within 4 tiles with a wall within 2 tiles behind it (or gas ~3 behind) -> super; then all bars
    st = w.mem.state.get("controller_knockback_target")
    if st and w.t - st["t"] < 1.25 and st["k"] in w.foes:                            # stun 1.25 s [confirmed: #96 Gale]
        return aim_at(st["k"], "stunned on the wall: every bar at it")
    if not (w.sup and w.live in _KNOCK): return None
    for k in w.foes:
        if w.d[k] > P.v("controller_knockback_target", "4") or not w.los(k): continue
        x, y = w.xy[k]; ux, uy = x / max(w.d[k], 1e-3), y / max(w.d[k], 1e-3)
        b = P.v("controller_knockback_target", "2") + 0.5                             # + half a tile: the wall tile itself
        wall = w.blocked(x, y, x + ux * b, y + uy * b)
        gas = w.in_gas(x + ux * 3, y + uy * 3)                                        # "gas within 3 tiles behind"
        if wall or gas:
            w.mem.state["controller_knockback_target"] = dict(t=w.t, k=int(k))
            return sup(int(k), "%s %.0f tiles, %s behind: knockback" % (w.ename(k) or "enemy", w.d[k], "wall" if wall else "gas"), target=int(k))
    return None


@rule("controller_pull_needs_team")
def controller_pull_needs_team(w, P):
    # pull super, a target 3-<super range> tiles off moving in, a mate within 3 tiles -> pull it (low hp first)
    if not (w.sup and _pull(w)) or w.team <= 1: return None
    if not any(w.d[m] <= P.v("controller_pull_needs_team", "3", 2) for m in w.mates): return None
    ks = [int(k) for k in w.foes if P.v("controller_pull_needs_team", "3") <= w.d[k] <= max(w.srng, 3.0) and w.los(k)
          and _closing(w, k) > 0.3]                                                  # "moved toward me": > 0.3 tiles/s
    if not ks: return None
    k = min(ks, key=lambda j: w.ehp[j])
    return sup(k, "%s %.0f tiles moving in, mate beside me: pull" % (w.ename(k) or "enemy", w.d[k]), target=k)


@rule("controller_follow_up_cc")
def controller_follow_up_cc(w, P):
    # an enemy I just crowd-controlled (my CC super < 1.25 s ago) in range -> target it with every bar
    if not _cc(w) or w.t - w.mem.last_fire.get(SUPER, -99.0) > 1.25: return None     # ~1.25 s stun / slow window
    ks = [int(k) for k in w.foes if w.d[k] <= w.rng]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j]); why = "%s controlled %.0f tiles: all in" % (w.ename(k) or "enemy", w.d[k])
    return Dec(why, target=k, fire=(ATTACK, k, None) if _shoot_ok(w, k) else None)


@rule("controller_super_needs_reason")
def controller_super_needs_reason(w, P):
    # a controller's control / zone super charged and no rule above used it -> hold it (no fire because it is ready)
    if w.cls != "controller" or not w.sup or _summon(w): return None                # summons: their own deploy rules (P3 / P4)
    return _keep_super(w, "super charged, no reason yet: holding")


# ------------------------------------------------------------------ P3
@rule("support_backline_band")
def support_backline_band(w, P):
    # team > 1, a mate ahead of me toward the nearest enemy -> 2-4 tiles behind it on its line, 1-2 tiles off it, in range
    if w.team <= P.v("support_backline_band", "1") or not _sc(w) or not len(w.mates) or not len(w.foes): return None
    k = w.nearest(); m = min(w.mates, key=lambda j: _dist(w, j, k))
    if _dist(w, m, k) >= w.d[k]: return None                                         # the mate is not ahead
    (mx, my), (kx, ky) = w.xy[m], w.xy[k]; dx, dy = mx - kx, my - ky; n = max(math.hypot(dx, dy), 1e-3); ux, uy = dx / n, dy / n
    back = 0.5 * (P.v("support_backline_band", "2") + 4.0); side = 0.5 * (P.v("support_backline_band", "1", 1) + 2.0)   # "2-4", "1-2"
    px, py = mx + ux * back - uy * side, my + uy * back + ux * side
    dk = math.hypot(px - kx, py - ky)
    if dk > w.rng: px, py = kx + (px - kx) * 0.95 * w.rng / dk, ky + (py - ky) * 0.95 * w.rng / dk   # keep the enemy in range
    if math.hypot(px, py) <= 1.0: return stay("holding behind my mate, off its line")
    return go_to(w.band((px, py), 0.0, 1.0), "holding %.0f tiles behind my mate, off its line" % back)


@rule("support_stay_near_peel")
def support_stay_near_peel(w, P):
    # team > 1, support; nearest mate farther than 5 and an enemy (or remembered) within 8 -> back to the mate
    if w.team <= P.v("support_stay_near_peel", "1") or w.cls != "support" or not len(w.mates): return None
    m = w.nearest(w.mates)
    if w.d[m] <= P.v("support_stay_near_peel", "5"): return None
    r8 = P.v("support_stay_near_peel", "8")
    if not (any(w.d[k] <= r8 for k in w.foes) or any(math.hypot(s["x"], s["y"]) <= r8 for s in w.mem.remembered())): return None
    return go_to(w.band(int(m), 0.0, 2.0), "alone with an enemy near: back to my mate %.0f tiles" % w.d[m])


@rule("support_fight_in_heal_zone")
def support_fight_in_heal_zone(w, P):
    # own heal zone alive, hp < 90 % (or low) -> trade from inside its radius (3.33 tiles for Pam)
    if not _heal_summon(w) or w.hp >= P.frac("support_fight_in_heal_zone", "90"): return None
    s = _station(w)
    if s is None: return None
    x, y, _ = s; r = P.v("support_fight_in_heal_zone", "3.33")
    if math.hypot(x, y) <= r - 0.5: return None                                      # inside (half a tile margin)
    return go_to(w.band((x, y), 0.0, r - 0.5), "hp %.0f %%: fighting inside my heal zone" % (100 * w.hp))


@rule("support_duo_bodyguard")
def support_duo_bodyguard(w, P):
    # duo / trio: a mate < 40 % with an enemy within 1.5 x my range of it -> step between, heal summon if ready
    if w.team <= 1 or not _sc(w): return None
    for m in w.mates:
        if w.ehp[m] >= P.frac("support_duo_bodyguard", "40"): continue
        ks = [int(k) for k in w.foes if _dist(w, k, m) <= P.v("support_duo_bodyguard", "1.5") * w.rng]
        if not ks: continue
        k = min(ks, key=lambda j: _dist(w, j, m)); (mx, my), (kx, ky) = w.xy[m], w.xy[k]
        px, py = mx + 0.35 * (kx - mx), my + 0.35 * (ky - my)                       # a third of the way to the enemy: between
        mv = w.band((px, py), 0.0, 1.0)
        fr = (SUPER, (float(mx), float(my)), None) if w.sup and _heal_summon(w) and w.d[m] <= max(w.srng, 2.0) else None
        if fr: _threw(w, mx, my)
        return Dec("mate at %.0f %%: covering%s" % (100 * w.ehp[m], " and turret" if fr else ""),
                   move=("to",) + tuple(mv) if mv else None, fire=fr)
    return None


@rule("controller_turret_on_route")
def controller_turret_on_route(w, P):
    # attack-turret super, no own turret, an enemy within 12 tiles -> throw it behind a wall on the enemy's route
    if not (w.sup and _summon(w)) or _heal_summon(w) or _station(w) is not None: return None
    ks = [int(k) for k in w.foes if w.d[k] <= P.v("controller_turret_on_route", "12")]
    if not ks: return None
    k = min(ks, key=lambda j: w.d[j]); kx, ky = w.xy[k]
    for x, y in _pts(w, 1.0, max(w.srng, 2.0)):
        dk = math.hypot(kx - x, ky - y)
        if 3.0 <= dk < w.d[k] and w.blocked(x, y, kx, ky):                          # >= 3 tiles off it (no number in text)
            _threw(w, x, y); return sup((x, y), "turret behind the wall on %s's path" % (w.ename(k) or "the enemy's"))
    return None


@rule("controller_keep_reserve_ammo")
def controller_keep_reserve_ammo(w, P):
    # a mobile enemy within 10 tiles (or a bush check with one remembered within 8) -> keep 1 bar: fire only > 1.9 bars or a finish
    if not _sc(w): return None
    mob = [int(k) for k in w.foes if _mover(w, k) and w.d[k] <= P.v("controller_keep_reserve_ammo", "10")]
    rem = [s for s in w.mem.remembered(bush=True) if math.hypot(s["x"], s["y"]) <= P.v("controller_keep_reserve_ammo", "8")]
    if not (mob or rem): return None
    t = w.target
    if (t is not None and w.finish(t)) or w.bars > P.v("controller_keep_reserve_ammo", "1.9"): return None
    return hold("%s near: keeping %d shot" % ((w.ename(mob[0]) if mob else None) or "mobile enemy", P.v("controller_keep_reserve_ammo", "1")))


@rule("class_vs_enemy_support")
def class_vs_enemy_support(w, P):
    # a known enemy support alone (no other enemy within 5) -> target it; with mates -> target their damage dealer
    if not _sc(w): return None
    for k in w.foes:
        if w.eclass(k) != "support": continue
        r5 = P.v("class_vs_enemy_support", "5")
        others = [int(j) for j in w.foes if j != k and _dist(w, j, k) <= r5]
        if not others: return aim_at(int(k), "%s alone %.0f tiles: punishing the isolated support" % (w.ename(k) or "support", w.d[k]))
        dd = [j for j in others if w.eclass(j) in ("damage_dealer", "marksman", "artillery")]
        if dd: return aim_at(min(dd, key=lambda j: w.d[j]), "support with a mate: bursting its damage dealer")
    return None


@rule("support_dont_feed_super")
def support_dont_feed_super(w, P):
    # damage-charged super (Pam, Poco, Surge), a counter of mine in view, my super not up -> no poke trades, use cover
    if w.live not in _FEED or w.sup: return None
    ctr = [int(k) for k in w.foes if w.ename(k) in _FEED[w.live] or (w.live == "Surge" and w.eclass(k) == "artillery")]
    ctr = [k for k in ctr if w.d[k] <= w.reach[k] + 1]                               # within its reach + 1 tile
    if not ctr: return None
    k = ctr[0]; pk = w.cover([k], 4)
    return Dec("%s %.0f tiles: not feeding its super" % (w.ename(k), w.d[k]), move=("to",) + tuple(pk) if pk else None, fire="hold")


@rule("support_vs_cluster_deny")
def support_vs_cluster_deny(w, P):
    # healer / buff support, an Emz / Jessie type enemy in view -> spread 2+ tiles from the mate I heal
    if w.cls != "support" or w.team <= 1 or not len(w.mates): return None
    if not any(w.ename(k) in _DENY for k in w.foes): return None
    m = w.nearest(w.mates); r = P.v("support_vs_cluster_deny", "2")
    if w.d[m] >= r: return None
    mx, my = w.xy[m]
    pk = _tiles(w, lambda x, y: math.hypot(mx - x, my - y) >= r + 0.5 and math.hypot(x, y) <= 3.0, 4)   # just past 2 tiles, a short step
    return go_to(pk, "area denial in view: not stacking on my mate")


@rule("controller_vs_spawn_counters")
def controller_vs_spawn_counters(w, P):
    # spawner / controller, a thrower (wall-breaker) counter in view within its reach + 2 -> spawns and me behind walls, no push
    if w.live not in _SPAWNER: return None
    ks = [int(k) for k in w.foes if w.eclass(k) == "artillery" and w.d[k] <= w.reach[k] + 2]   # + 2 tiles (no number in text)
    if not ks: return None
    k = ks[0]
    if not w.los(k): return stay("%s near: holding behind the wall" % (w.ename(k) or "thrower"))
    return go_to(w.cover([k], 4), "%s near: pets and me behind the wall, no push" % (w.ename(k) or "thrower"))


# ------------------------------------------------------------------ P4
@rule("summon_deploy_and_keep")
def summon_deploy_and_keep(w, P):
    # summon super; enemy seen / remembered within 12, no summon alive -> place it (heal behind, attack ahead); alive -> keep it
    if not (w.sup and _summon(w)): return None
    s = _station(w); r = P.v("summon_deploy_and_keep", "12")
    if s is not None:
        if s[2] < 0.3: return None                                                   # recast below 30 % [#96 Jessie]
        return _keep_super(w, "summon alive at %.0f %%: keeping the super" % (100 * s[2]))
    ks = [int(k) for k in w.foes if w.d[k] <= r]
    rem = [(s_["x"], s_["y"]) for s_ in w.mem.remembered() if math.hypot(s_["x"], s_["y"]) <= r]
    if not ks and not rem: return None
    ex, ey = tuple(w.xy[min(ks, key=lambda j: w.d[j])]) if ks else rem[0]
    n = max(math.hypot(ex, ey), 1e-3); far = max(min(w.srng, 3.0), 1.0)
    sgn = -1.0 if _heal_summon(w) else 1.0                                           # heal: behind me; attack: ahead
    x, y = sgn * ex / n * far, sgn * ey / n * far
    _threw(w, x, y)
    return sup((x, y), "enemy %.0f tiles off, no fight yet: %s first" % (n, "heal station" if sgn < 0 else "turret"))


@rule("support_solo_play_safe")
def support_solo_play_safe(w, P):
    # solo, support -> engage only at R < 0.5 or a finish; prefer bushes; heal summon for myself < 70 % with nobody within 6
    if w.team != 1 or w.cls != "support": return None
    if w.sup and _heal_summon(w) and w.hp < 0.7 and not any(w.d[k] <= 6.0 for k in w.foes) and _station(w) is None:   # 70 %, 6 tiles
        _threw(w, 0.0, 0.0); return sup((0.0, 0.0), "solo at %.0f %%: heal station for myself" % (100 * w.hp))
    k = w.target
    if k is None or w.finish(k) or w.R[k] < P.v("support_solo_play_safe", "0.5"): return None
    if w.d[k] < w.reach[k]: return None                                              # already in its reach: fight / flee rules
    if w.inbush: return stay("solo support: waiting in the bush")
    pk = w.bush_near(5, away=[k])
    if pk is not None: return go_to(pk, "solo support: no even fight, to a bush")
    return go_to(w.band(k, w.reach[k] + 1.0, w.reach[k] + 3.0), "solo support: keeping out of %s's reach" % (w.ename(k) or "its"))


SKIPPED = {
    "support_cleanse_vs_control": "needs NEW:status (a mate stunned / slowed / pulled)",
    "controller_zone_choke": "needs NEW:choke / objective positions",
}

_WL = dict(wall=[(-2, -1, -2, 1)])
_WC = dict(wall=[(1, 1, 1, 3)])          # a wall SE: cover 2 steps S
CHECKS = [
    dict(rule="support_heal_early", me="Poco", scene=dict(mates=[((4, 0), 0.6, None)], foes=[((8, 0), 1.0, "Shelly")], team=2, sup=True), expect="fire"),
    dict(rule="support_heal_early", me="Poco", scene=dict(mates=[((4, 0), 0.9, None)], foes=[((8, 0), 1.0, "Shelly")], team=2, sup=True), expect="none"),
    dict(rule="support_save_heal_super", me="Poco", scene=dict(mates=[((3, 0), 0.7, None), ((-3, 0), 0.6, None)], team=3, sup=True), expect="fire"),
    dict(rule="support_save_heal_super", me="Poco", scene=dict(mates=[((3, 0), 0.75, None)], team=2, sup=True), expect="held"),
    dict(rule="support_no_overheal", me="Poco", scene=dict(sup=True), expect="held"),
    dict(rule="support_no_overheal", me="Poco", scene=dict(foes=[((6, 0), 1.0, "Colt")], sup=True, hyper=True), expect="fire"),
    dict(rule="support_heal_or_finish", me="Byron", scene=dict(foes=[((6, 0), 0.2, "Colt")], sup=True), expect="fire"),
    dict(rule="support_heal_or_finish", me="Byron", scene=dict(mates=[((5, 0), 0.5, None)], team=2), expect="fire"),
    dict(rule="support_shield_timing", me="Gus", scene=dict(mates=[((4, 0), 0.6, None)], foes=[((5, 1), 1.0, "Edgar")], team=2, sup=True), expect="fire"),
    dict(rule="support_heal_station_behind_wall", me="Pam", scene=dict(foes=[((8, 0), 1.0, "Colt")], hp=0.5, sup=True, grid=_WL), expect="fire"),
    dict(rule="support_heal_station_behind_wall", me="Pam", scene=dict(foes=[((8, 0), 1.0, "Colt")], hp=0.9, sup=True, grid=_WL), expect="none"),
    dict(rule="controller_save_interrupt_for_dive", me="Gale", scene=dict(foes=[((2, 0), 1.0, "Mortis")], sup=True), expect="fire"),
    dict(rule="controller_peel_mate", me="Gale", scene=dict(mates=[((3, 0), 1.0, None)], foes=[((4, 1), 1.0, "Edgar")], team=2, sup=True), expect="fire"),
    dict(rule="support_speed_buff_fight", me="Max", scene=dict(mates=[((2, 0), 1.0, None)], foes=[((6, 0), 1.0, "Colt")], team=2, sup=True), expect="fire"),
    dict(rule="controller_knockback_target", me="Gale", scene=dict(foes=[((3, 0), 1.0, "Colt")], sup=True, grid=dict(wall=[(5, -1, 5, 1)])), expect="fire"),
    dict(rule="controller_knockback_target", me="Gale", scene=dict(foes=[((3, 0), 1.0, "Colt")], sup=True), expect="none"),
    dict(rule="controller_pull_needs_team", me="Gene", scene=dict(mates=[((1, 1), 1.0, None)], foes=[((6, 0), 0.5, "Piper")], vel={0: (-1, 0)}, team=2, sup=True), expect="fire"),
    dict(rule="controller_follow_up_cc", me="Gale", scene=dict(foes=[((5, 0), 1.0, "Colt")]), mem={"last_fire": {SUPER: 0.0}}, expect="fire"),
    dict(rule="controller_super_needs_reason", me="Gale", scene=dict(foes=[((6, 0), 1.0, "Colt")], sup=True), expect="fire"),
    dict(rule="controller_super_needs_reason", me="Jessie", scene=dict(foes=[((6, 0), 1.0, "Colt")], sup=True), expect="none"),
    dict(rule="support_backline_band", me="Poco", scene=dict(mates=[((3, 0), 1.0, None)], foes=[((8, 0), 1.0, "Bull")], team=2), expect="move"),
    dict(rule="support_stay_near_peel", me="Poco", scene=dict(mates=[((-7, 0), 1.0, None)], foes=[((6, 0), 1.0, "Colt")], team=2), expect="move"),
    dict(rule="support_stay_near_peel", me="Poco", scene=dict(mates=[((-3, 0), 1.0, None)], foes=[((6, 0), 1.0, "Colt")], team=2), expect="none"),
    dict(rule="support_fight_in_heal_zone", me="Pam", scene=dict(foes=[((8, 0), 1.0, "Colt")], hp=0.6),
         mem={"state": {"summon": dict(x=-5.0, y=0.0, t=0.0, tu=0.0)}}, expect="move"),
    dict(rule="support_duo_bodyguard", me="Poco", scene=dict(mates=[((3, 0), 0.3, None)], foes=[((7, 0), 1.0, "Bull")], team=2), expect="move"),
    dict(rule="controller_turret_on_route", me="Jessie", scene=dict(foes=[((9, 0), 1.0, "Colt", True)], sup=True, grid=dict(wall=[(4, -1, 4, 1)])), expect="fire"),
    dict(rule="controller_keep_reserve_ammo", me="Gale", scene=dict(foes=[((8, 0), 1.0, "Mortis")], ammo=0.5), expect="hold"),
    dict(rule="controller_keep_reserve_ammo", me="Gale", scene=dict(foes=[((8, 0), 1.0, "Mortis")], ammo=1.0), expect="none"),
    dict(rule="class_vs_enemy_support", me="Gale", scene=dict(foes=[((6, 0), 1.0, "Poco"), ((-8, 0), 1.0, "Colt")]), expect="target"),
    dict(rule="support_dont_feed_super", me="Pam", scene=dict(foes=[((7, 0), 1.0, "Jessie")], grid=_WC), expect="move"),
    dict(rule="support_vs_cluster_deny", me="Poco", scene=dict(mates=[((1, 0), 1.0, None)], foes=[((7, 0), 1.0, "Emz")], team=2), expect="move"),
    dict(rule="controller_vs_spawn_counters", me="Nita", scene=dict(foes=[((6, 0), 1.0, "Barley")], grid=_WC), expect="move"),
    dict(rule="summon_deploy_and_keep", me="Jessie", scene=dict(foes=[((10, 0), 1.0, "Colt")], sup=True), expect="fire"),
    dict(rule="support_solo_play_safe", me="Poco", scene=dict(foes=[((9, 0), 1.0, "Shelly")]), expect="move"),
]
