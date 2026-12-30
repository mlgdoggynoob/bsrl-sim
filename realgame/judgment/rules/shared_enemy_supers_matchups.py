"""Shared topic enemy_supers_matchups (bsrl dev/docs/judgment/shared/enemy_supers_matchups.md): playing around enemy
supers / dashes / zones / summons and the class matchups. Enemy super readiness is not observable: defensive rules
assume it may be ready; rules that act after an enemy used it are skipped. Numbers from P.v(rule id, "as written");
literals are marked as not in the rule text."""
import functools, math
import numpy as np
from realgame import obs_v5 as O
from realgame.judgment.core import rule, go, go_to, stay, hold, fire, sup, aim_at, Dec, weapon, code, _BLOCK

# my super knocks back, stuns, slows or pulls (live names; from the #96 attack / super research)
CC_SUPER = {"Shelly", "Gale", "Gene", "Tara", "Frank", "Bo", "Buzz", "Jacky", "Lou", "Spike", "Emz", "Charlie", "Grom"}
KNOCKBACK = {"Shelly", "Gale", "Bull", "Grom", "Bibi"}         # assassin_deny / class_engage: "knockback" enemies
GROUND = {"Bull", "Darryl", "Fang"}                              # divers that stay on the ground (no wall jump)


@functools.lru_cache(None)
def _cls_of(name):
    """the class of a live brawler name (None unknown)"""
    try:
        c = O.brawler_class(code(name))
    except Exception:
        return None
    return O.CLASSES[int(np.argmax(c))] if c.max() > 0.5 else None


def _closing(w, k, v=0.5):
    d = max(w.d[k], 1e-6)
    return float(-(w.vel[k, 0] * w.xy[k, 0] + w.vel[k, 1] * w.xy[k, 1]) / d) > v


def _free(w, x, y):
    r, c = w._cell(x, y); G = w.g.shape[0]
    return 0 <= r < G and 0 <= c < G and bool(w._ok()[r, c]) and not w.blocked(0.0, 0.0, x, y)


def _side(w, nx, ny, dist, pref=1.0):
    """a step of `dist` tiles along +-(nx, ny) (pref side first) to a free tile, the one farther from walls on a tie"""
    dw = w.dist_to(_BLOCK[w.g]); out = []
    for s in (pref, -pref):
        x, y = s * nx * dist, s * ny * dist
        if _free(w, x, y): out.append((x, y))
    if not out: return None
    if len(out) == 2 and dw[w._cell(*out[1])] > dw[w._cell(*out[0])] + 1.0: return out[1]
    return out[0]


def _assassin(w, k):
    return bool(w.known[k] and (w.eclass(k) == "assassin" or w.diver(k)))


def _hittable(w, k):
    return w.d[k] <= w.rng and (w.los(k) or w.thrower)


# ------------------------------------------------------------------ divers
@rule("anti_dive_hold_interrupt")
def anti_dive_hold_interrupt(w, P):
    # my super interrupts, a diver within its dive reach + 3, no finish -> keep it; fire it within 3 tiles
    R = "anti_dive_hold_interrupt"
    if not w.sup or w.live not in CC_SUPER: return None
    dv = [int(k) for k in w.foes if (w.known[k] and w.eclass(k) in ("tank", "assassin"))
          or (not w.known[k] and _closing(w, k, 4.0))]                    # inferred diver: closing > 4 tiles / s (dash_sidestep)
    dv = [k for k in dv if w.d[k] <= (w.dive(k) if w.known[k] else 7.0) + P.v(R, "3")]   # unknown reach 7 (not in the text)
    t = w.target
    if not dv or (t is not None and w.finish(t)): return None
    k = min(dv, key=lambda k: w.d[k])
    if w.d[k] <= P.v(R, "3"): return sup(k, "%s within %.0f tiles: interrupt now" % (w.ename(k) or "diver", w.d[k]))
    why = "%s %.0f tiles: saving my super for its landing" % (w.ename(k) or "diver", w.d[k])
    if t is not None and w.bars >= 1 - 1e-3 and _hittable(w, t): return fire(t, why)   # the attack takes the fire channel: no chip super
    return Dec(why)


@rule("dive_back_off_early")
def dive_back_off_early(w, P):
    # a known diver, me inside its reach + 1, not killable in one ammo dump -> a band past reach + 1 (ground divers: a wall)
    R = "dive_back_off_early"
    reach = {"Edgar": "6.67", "Darryl": "7", "El Primo": "9", "Fang": "10"}
    for k in sorted(w.foes, key=lambda k: w.d[k]):
        if not (w.known[k] and (w.diver(k) or w.eclass(k) in ("tank", "assassin"))): continue
        nm = w.ename(k)
        r = P.v(R, reach[nm]) if nm in reach else (11.0 if nm == "Bull" else w.dive(k))   # Bull 11: not in numbers.csv
        if w.d[k] > r + P.v(R, "1", 0) or w.hit_points(k) <= w.bars * w.wp["dmg"]: continue
        lo = r + P.v(R, "1", 1)
        pk = w.band(k, lo, lo + 2.0)                                     # a 2-tile band (not in the rule text)
        if pk is None and nm in GROUND: pk = w.cover([k], 4)
        return go_to(pk, "%s %.0f tiles, reach %.1f: backing past it" % (nm or "diver", w.d[k], r))
    return None


@rule("dash_sidestep")
def dash_sidestep(w, P):
    # an enemy faster than 4 tiles / s toward me, its line within 1.5 tiles of me -> step perpendicular to its velocity
    R = "dash_sidestep"
    for k in w.foes:
        vx, vy = w.vel[k]; sp = math.hypot(vx, vy); x, y = w.xy[k]
        if sp <= P.v(R, "4") or vx * -x + vy * -y <= 0: continue
        if abs(x * vy - y * vx) / sp > P.v(R, "1.5"): continue
        nx, ny = -vy / sp, vx / sp
        pref = 1.0 if (-x * nx - y * ny) >= 0 else -1.0                   # the side of its line I am on
        return go_to(_side(w, nx, ny, 2.0, pref), "fast charge from %s on my line: stepping out" % (w.ename(k) or "an enemy"))
    return None


@rule("group_vs_assassin")
def group_vs_assassin(w, P):
    # a known assassin near, a mate alive -> stay within 4 tiles of the nearest mate
    R = "group_vs_assassin"
    if not len(w.mates) or not any(w.known[k] and w.eclass(k) == "assassin" and w.d[k] <= 10.0 for k in w.foes): return None   # near: 10 tiles (not in the text)
    m = w.nearest(w.mates)
    if w.d[m] <= P.v(R, "4"): return None
    return go_to(w.band((float(w.xy[m, 0]), float(w.xy[m, 1])), 0.0, P.v(R, "4")), "assassin near, mate %.0f tiles: closing up" % w.d[m])


@rule("anti_assassin_keep_ammo")
def anti_assassin_keep_ammo(w, P):
    # a known assassin within 8 tiles or seen < 3 s ago, no kill now -> never fire the last 2 bars
    R = "anti_assassin_keep_ammo"
    seen = [int(k) for k in w.foes if _assassin(w, k) and w.d[k] <= P.v(R, "8")]
    gone = [s for s in w.mem.remembered(P.v(R, "3")) if s["name"] and _cls_of(s["name"]) == "assassin"]
    if not (seen or gone): return None
    t = w.target
    if t is not None and w.finish(t): return None
    if w.bars - 1 >= P.v(R, "2", 0) - 1e-3: return None
    nm = w.ename(seen[0]) if seen else gone[0]["name"]
    return hold("%s around: keeping %d bars" % (nm or "assassin", P.v(R, "2", 1)))


@rule("bush_assassin_buffer")
def bush_assassin_buffer(w, P):
    # a known short-range enemy (range <= 3) lost in a bush <= 8 s ago near my way -> shoot the bush or keep reach + 1
    R = "bush_assassin_buffer"
    for s in w.mem.remembered(P.v(R, "8"), bush=True):
        if not s["name"]: continue
        er = weapon(code(s["name"]))["range"]
        if er > P.v(R, "3"): continue
        ds = math.hypot(s["x"], s["y"]); buf = er + P.v(R, "1")
        if ds > buf + 1.0: continue                                       # near my way: within 1 tile past the buffer (not in the text)
        if w.bars >= 1 - 1e-3 and ds <= w.rng and (w.thrower or not w.blocked(0.0, 0.0, s["x"], s["y"])):
            return fire((s["x"], s["y"]), "%s lost in the bush %.0f tiles: shooting it" % (s["name"], ds))
        return go_to(w.flee([(s["x"], s["y"])], 1, 3), "%s lost in the bush %.0f tiles: keeping off" % (s["name"], ds))
    return None


# ------------------------------------------------------------------ specific supers
@rule("shelly_outside_comfort")
def shelly_outside_comfort(w, P):
    # known Shelly (or a shotgun: >= 3 pellets) with the super maybe up -> past 7.67 if my range allows, else >= 4 behind a wall
    R = "shelly_outside_comfort"; far = P.v(R, "7.67")
    for k in sorted(w.foes, key=lambda k: w.d[k]):
        if not w.known[k]: continue
        shot = w.e[k, O.ID0 + 5] * 10 >= P.v(R, "3") - 1e-3 and w.e[k, O.ID0 + 4] > 0 and w.erng[k] <= 8.0 and w.eclass(k) == "damage_dealer"
        if not (w.ename(k) == "Shelly" or shot) or w.d[k] > far + 2.0: continue   # only near her band (2 tiles: not in the text)
        if w.rng >= far:
            if w.d[k] >= far: return None
            return go_to(w.band(k, far, min(w.rng, far + 1.5), los=not w.thrower), "%s %.0f tiles, super maybe up: past %.1f" % (w.ename(k), w.d[k], far))
        if w.d[k] < P.v(R, "4") or w.los(k):
            return go_to(w.cover([k], 4), "%s %.0f tiles: a wall between us" % (w.ename(k), w.d[k]))
        return None
    return None


@rule("frank_windup_dodge")
def frank_windup_dodge(w, P):
    # known Frank within 7.5 stopped (wind-up) or me in his 65 deg cone -> sidestep out, or back past 7 tiles
    R = "frank_windup_dodge"
    for k in w.foes:
        if w.ename(k) != "Frank" or w.d[k] > P.v(R, "7.5"): continue
        x, y = w.xy[k]; vx, vy = w.vel[k]; sp = math.hypot(vx, vy)
        stopped = sp < 0.5                                                # "stops": under 0.5 tiles / s (not in the text)
        cone = sp >= 0.5 and math.degrees(math.acos(np.clip((vx * -x + vy * -y) / (sp * w.d[k]), -1, 1))) <= P.v(R, "65") / 2
        if not (stopped or cone): continue
        ux, uy = -x / w.d[k], -y / w.d[k]
        pk = _side(w, -uy, ux, 2.5) or w.band(k, P.v(R, "7"), P.v(R, "7") + 1.5)   # 2.5-tile sidestep, 1.5-tile band (not in the text)
        return go_to(pk, "Frank %.0f tiles %s: out of the cone" % (w.d[k], "winding up" if stopped else "facing me"))
    return None


@rule("tank_kite_open")
def tank_kite_open(w, P):
    # a known tank in my range, my range >= 1.5 x its range -> back away into the open while it closes; no poke otherwise
    R = "tank_kite_open"
    for k in sorted(w.foes, key=lambda k: w.d[k]):
        if not (w.known[k] and w.eclass(k) == "tank") or not w.in_range(k) or w.rng < P.v(R, "1.5") * w.erng[k]: continue
        if _closing(w, k): return go_to(w.flee([int(k)], 1, 3), "%s closing: backing into the open, shooting" % (w.ename(k) or "tank"))
        if k == w.target and not w.finish(k) and w.hit_points(k) > w.bars * w.wp["dmg"]:
            return hold("%s not approaching: no poke" % (w.ename(k) or "tank"))
        return None
    return None


@rule("control_deny_lines")
def control_deny_lines(w, P):
    # Gene (7.67), Tara (pull 4), Gale (10) within reach + 1 -> Gene: a wall between; Tara: >= 4 from mates; Gale: off walls behind me
    R = "control_deny_lines"
    for k in sorted(w.foes, key=lambda k: w.d[k]):
        nm = w.ename(k)
        if nm not in ("Gene", "Tara", "Gale"): continue
        reach = {"Gene": P.v(R, "7.67"), "Tara": max(float(w.esup[k]), P.v(R, "4", 0)), "Gale": P.v(R, "10")}[nm]
        if w.d[k] > reach + P.v(R, "1"): continue
        if nm == "Gene":
            if not w.los(k): return None
            return go_to(w.cover([k], 4), "Gene %.0f tiles: a wall against the pull" % w.d[k])
        if nm == "Tara":
            near = [m for m in w.mates if w.d[m] < P.v(R, "4", 1)]
            if not near: return None
            return go_to(w.flee([(float(w.xy[m, 0]), float(w.xy[m, 1])) for m in near], 1, 3), "Tara near: spreading from my mate")
        ux, uy = -w.xy[k] / max(w.d[k], 1e-6); b = P.v(R, "2")          # Gale: behind = away from her
        if not (w.blocked(0.0, 0.0, ux * b, uy * b) or not _free(w, ux * b, uy * b) or not _free(w, ux * b / 2, uy * b / 2)): return None
        pk = _side(w, -uy, ux, 2.0)
        return go_to(pk, "Gale %.0f tiles: off the wall behind me" % w.d[k])
    return None


@rule("area_zone_exit")
def area_zone_exit(w, P):
    # in / next to an enemy ground zone -> leave by the shortest exit
    zs = [int(a) for a in w.areas if w.d[a] <= w.rad[a] + 1.0]            # next to = within 1 tile of its edge (not in the text)
    if not zs: return None
    a = min(zs, key=lambda a: w.d[a]); c = (float(w.xy[a, 0]), float(w.xy[a, 1])); r = float(w.rad[a])
    return go_to(w.band(c, r + 1.0, r + 3.0), "in an enemy zone (r %.1f): leaving it" % r)


@rule("invisible_enemy_alert")
def invisible_enemy_alert(w, P):
    # a tracked enemy vanished outside a bush / a Leon unseen < 6 s -> to the mate, keep 2 bars, 4+ tiles from bushes
    R = "invisible_enemy_alert"; st = w.mem.state.setdefault(R, {"prev": [], "dead": []})
    cur = [(float(w.xy[k, 0]), float(w.xy[k, 1]), float(w.ehp[k])) for k in w.foes]
    for x, y, h in st["prev"]:                                            # a low enemy that vanished: a kill, not invisibility
        if h < 0.2 and not any(math.hypot(x - a, y - b) < 2.0 for a, b, _ in cur): st["dead"].append((x, y, w.t))
    st["prev"] = cur; st["dead"] = [d for d in st["dead"] if w.t - d[2] < 6.0]
    win = P.v(R, "6", 0)
    rem = [s for s in w.mem.remembered(win) if (not s["bush"] and math.hypot(s["x"], s["y"]) <= 9.0) or s["name"] == "Leon"]   # 9: inside the view
    rem = [s for s in rem if not any(math.hypot(s["x"] - x, s["y"] - y) < 2.0 for x, y, _ in st["dead"])]
    if not rem: return None
    s = max(rem, key=lambda s: s["t"]); t = w.target
    keep = w.bars - 1 < P.v(R, "2") - 1e-3 and not (t is not None and w.in_range(t))
    if len(w.mates):
        m = w.nearest(w.mates); pk = w.band((float(w.xy[m, 0]), float(w.xy[m, 1])), 0.0, 2.5) if w.d[m] > 2.5 else None
    else:
        ok = w._ok() & (w.steps >= 1) & (w.steps <= 4) & (w.dist_to(w.bush) >= P.v(R, "4"))
        pk = w.tile_pick(ok, -np.hypot(w.ox - s["x"], w.oy - s["y"]) + 0.05 * w.steps) if ok.any() else None
    if pk is None and not keep: return None
    return Dec("%s vanished %.0f tiles off: careful for %.0f s" % (s["name"] or "an enemy", math.hypot(s["x"], s["y"]), win),
               move=("to", pk[0], pk[1]) if pk else None, fire="hold" if keep else None)


@rule("summon_kill_or_owner")
def summon_kill_or_owner(w, P):
    # an enemy summon in my range -> the owner if hittable, else destroy the summon
    ss = [int(s) for s in w.summons if w.d[s] <= w.rng]
    if not ss: return None
    s = min(ss, key=lambda s: w.d[s])
    own = [int(k) for k in w.foes if _hittable(w, k)]
    if own:
        k = min(own, key=lambda k: math.hypot(*(w.xy[k] - w.xy[s])))
        return aim_at(k, "summon out, %s hittable: shooting the owner" % (w.ename(k) or "owner"))
    if w.bars >= 1 - 1e-3 and (w.thrower or not w.blocked(0.0, 0.0, *w.xy[s])):
        return fire(s, "summon %.0f tiles, owner out of range: destroying it" % w.d[s])   # its hp is not observable: no 2-dump test
    return None


# ------------------------------------------------------------------ class matchups
@rule("class_band_shift")
def class_band_shift(w, P):
    # the nearest threat's class -> tank: my range band; assassin: grouped; marksman: walls; thrower: open; support: go if isolated
    ks = [int(k) for k in w.foes if w.eclass(k) is not None]
    if not ks: return None
    k = min(ks, key=lambda k: w.d[k]); ec = w.eclass(k); nm = w.ename(k) or ec
    if ec == "tank" and w.ranged and not (0.8 * w.rng <= w.d[k] <= w.rng):   # my range band: 0.8-1 x range (not in the text)
        return go_to(w.band(k, 0.8 * w.rng, w.rng, los=not w.thrower), "tank %s: holding my range band" % nm)
    if ec == "assassin" and len(w.mates):
        m = w.nearest(w.mates)
        if w.d[m] > 3.0: return go_to(w.band((float(w.xy[m, 0]), float(w.xy[m, 1])), 0.0, 3.0), "assassin %s: grouping" % nm)   # 3 tiles (not in the text)
    if ec == "marksman" and w.los(k) and (w.close or w.d[k] > w.rng):
        return go_to(w.cover([k], 3), "marksman %s: wall to wall" % nm)
    if ec == "artillery":
        dw = w.dist_to(_BLOCK[w.g])
        if dw[w._cell(0, 0)] < 2.0:                                         # in a walled pocket (not in the text)
            ok = w._ok() & (w.steps <= 3) & (dw > dw[w._cell(0, 0)])
            if ok.any(): return go_to(w.tile_pick(ok, -dw + 0.1 * w.steps), "thrower %s: into the open" % nm)
    if ec == "support" and not any(j != k and math.hypot(*(w.xy[j] - w.xy[k])) <= 5.0 for j in w.foes):   # isolated: none within 5 tiles
        return go_to(w.toward(k, 0.8 * w.rng if w.ranged else 0.8), "support %s isolated: going for it" % nm, target=k)
    return None


@rule("class_engage_shift")
def class_engage_shift(w, P):
    # favourable matchup -> engage at R < 0.9; unfavourable -> only at R < 0.5 or a finish (0.9 / 0.5: not in numbers.csv)
    k = w.target
    if k is None or w.cls is None or w.eclass(k) is None or w.d[k] > 12: return None
    me, ec, nm = w.cls, w.eclass(k), w.ename(k)
    iso = not any(j != k and math.hypot(*(w.xy[j] - w.xy[k])) <= 5.0 for j in w.foes)
    fav = ((me in ("assassin", "tank") and ec in ("artillery", "marksman")) or (me == "marksman" and ec == "tank" and w.los(k))
           or (ec == "support" and iso))
    unf = ((me == "marksman" and ec == "assassin") or (me == "assassin" and nm in KNOCKBACK) or (me == "artillery" and ec == "assassin"))
    if fav and w.R[k] < 0.9:
        pk = w.toward(k, 0.8) if w.close else w.band(k, 0.75 * w.rng, 0.95 * w.rng, los=not w.thrower)
        return Dec("good matchup on %s at x%.2f: engaging" % (nm or ec, w.R[k]), target=k, move=("to", pk[0], pk[1]) if pk else None)
    if unf and w.R[k] >= 0.5 and not w.finish(k):
        if w.d[k] > w.rng: return stay("bad matchup on %s at x%.2f: not engaging" % (nm or ec, w.R[k]))
        return go_to(w.flee([k], 1, 3), "bad matchup on %s at x%.2f: backing off" % (nm or ec, w.R[k]))
    return None


SKIPPED = {
    "punish_spent_engage": "acts after an enemy used its super (NEW:enemy_super_used)",
    "bait_super_then_punish": "the loop ends when the enemy fires its super (NEW:enemy_super_used)",
    "hyper_respect": "needs the enemy hypercharge flame (NEW:enemy_hyper_active)",
    "marksman_punish_reload": "acts on the enemy's spent shots (NEW:enemy_ammo / shot origin)",
    "thrower_flank_rush": "close-in timing keys on the thrower's reload / spent ammo (NEW:enemy_ammo)",
    "assassin_deny_super": "needs the enemy's super to be known not ready (NEW:enemy_super_est)",
    "counter_table": "per-brawler counter data for a reliable enemy.id (names off by default); a table, not a behaviour",
    "spawner_counter_hint": "counter-pick hint (which brawlers counter spawners); the in-match part is summon_kill_or_owner",
}

CHECKS = [
    dict(rule="anti_dive_hold_interrupt", me="Shelly", scene=dict(foes=[((2.5, 0), 1.0, "Edgar")], sup=True), expect="fire"),
    dict(rule="anti_dive_hold_interrupt", me="Shelly", scene=dict(foes=[((7, 0), 1.0, "Edgar")], sup=True), expect="fire"),
    dict(rule="anti_dive_hold_interrupt", me="Shelly", scene=dict(foes=[((11, 0), 1.0, "Edgar")], sup=True), expect="none"),
    dict(rule="dive_back_off_early", me="Piper", scene=dict(foes=[((5, 0), 1.0, "Darryl")]), expect="move"),
    dict(rule="dive_back_off_early", me="Piper", scene=dict(foes=[((9, 0), 1.0, "Darryl")]), expect="none"),
    dict(rule="dash_sidestep", me="Colt", scene=dict(foes=[((5, 0), 1.0, "Bull")], vel={0: (-6, 0)}), expect="move"),
    dict(rule="dash_sidestep", me="Colt", scene=dict(foes=[((5, 0), 1.0, "Bull")], vel={0: (0, 6)}), expect="none"),
    dict(rule="group_vs_assassin", me="Colt", scene=dict(team=2, mates=[((8, 0), 1.0, "Poco")], foes=[((5, 5), 1.0, "Edgar")]), expect="move"),
    dict(rule="group_vs_assassin", me="Colt", scene=dict(team=2, mates=[((2, 0), 1.0, "Poco")], foes=[((5, 5), 1.0, "Edgar")]), expect="none"),
    dict(rule="anti_assassin_keep_ammo", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Edgar")], ammo=0.6), expect="hold"),
    dict(rule="anti_assassin_keep_ammo", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Edgar")]), expect="none"),
    dict(rule="anti_assassin_keep_ammo", me="Piper", scene=dict(ammo=0.6),
         mem={"seen": [dict(x=4.0, y=0.0, t=0.0, name="Mortis", bush=False)]}, expect="hold"),
    dict(rule="bush_assassin_buffer", me="Shelly", scene=dict(),
         mem={"seen": [dict(x=2.5, y=0.0, t=0.0, name="Mortis", bush=True)]}, expect="fire"),
    dict(rule="bush_assassin_buffer", me="Shelly", scene=dict(),
         mem={"seen": [dict(x=2.5, y=0.0, t=0.0, name="Piper", bush=True)]}, expect="none"),
    dict(rule="shelly_outside_comfort", me="Piper", scene=dict(foes=[((5, 0), 1.0, "Shelly")]), expect="move"),
    dict(rule="shelly_outside_comfort", me="Edgar", scene=dict(foes=[((5, 0), 1.0, "Shelly")], grid=dict(wall=[(-1, 0, -1, 0)])), expect="move"),
    dict(rule="shelly_outside_comfort", me="Piper", scene=dict(foes=[((5, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="frank_windup_dodge", me="Colt", scene=dict(foes=[((4, 0), 1.0, "Frank")], vel={0: (0.1, 0)}), expect="move"),
    dict(rule="frank_windup_dodge", me="Colt", scene=dict(foes=[((4, 0), 1.0, "Frank")], vel={0: (0, 3)}), expect="none"),
    dict(rule="tank_kite_open", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Bull")], vel={0: (-3, 0)}), expect="move"),
    dict(rule="tank_kite_open", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Bull")]), expect="hold"),
    dict(rule="control_deny_lines", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Gene")], grid=dict(wall=[(-1, 0, -1, 0)])), expect="move"),
    dict(rule="control_deny_lines", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Gale")], grid=dict(wall=[(-2, -1, -2, 1)])), expect="move"),
    dict(rule="control_deny_lines", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Gale")]), expect="none"),
    dict(rule="control_deny_lines", me="Piper", scene=dict(team=2, mates=[((2, 0), 1.0, "Poco")], foes=[((6, 0), 1.0, "Tara")]), expect="move"),
    dict(rule="area_zone_exit", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="invisible_enemy_alert", me="Colt", scene=dict(),
         mem={"seen": [dict(x=3.0, y=0.0, t=0.0, name="Leon", bush=False)]}, expect="move"),
    dict(rule="invisible_enemy_alert", me="Colt", scene=dict(), expect="none"),
    dict(rule="summon_kill_or_owner", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="class_band_shift", me="Piper", scene=dict(foes=[((4, 0), 1.0, "Bull")]), expect="move"),
    dict(rule="class_band_shift", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Poco")]), expect="move"),
    dict(rule="class_band_shift", me="Colt", scene=dict(foes=[((6, 0), 1.0, "Colt")]), expect="none"),
    dict(rule="class_engage_shift", me="Edgar", scene=dict(foes=[((6, 0), 0.5, "Piper")]), expect="target"),
    dict(rule="class_engage_shift", me="Piper", scene=dict(foes=[((6, 0), 1.0, "Edgar")]), expect="move"),
]
