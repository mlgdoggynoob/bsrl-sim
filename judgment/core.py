"""What the rule modules (judgment/rules/*.py) build on: the world view W, the decision Dec, the rule registry, the agent
memory Mem. rule_player.RulePlayer runs them; its docstring is the spec of how a decision turns into an action.

A rule = a function f(w, P) -> Dec | None registered with @rule("<rule id>"): w = W (one agent's observation rows +
memory), P = judgment.params.Params (its numbers: P.v(rule id, "the number as written")). It returns None when its
`when` does not hold, else a Dec with up to three channels:
    target  an enemy row (int): the enemy the default fire and band aim at from now on (a target-pick rule)
    move    ("to", dx, dy) tiles from me (x right, y down) | ("stay",)
    fire    "hold" (no main attack this decision) | "keep" (no super / gadget / hypercharge this decision) | (kind, aim, dist) with kind ATTACK / SUPER / GADGET / HYPER, aim = an
            enemy row (int, aimed with lead) | (dx, dy) tiles | None (the current target), dist = share of the range for
            a thrown / jump super (None: the aim point's distance)
The player walks the rules by priority (P0 first), and at one priority brawler rules before class rules before shared
rules before the base behaviours (decision Q6: the brawler rule wins); each channel takes the first rule that sets it,
later rules only fill the channels still open. A rule that sets nothing (Dec(why) alone) only records that it held
(the census counts it) and blocks nothing.
Registration: @rule(id) reads priority / scope / file from judgment/rules.csv (the docs' index), so the code names only
the id; `owner` = the brawler (live name) or shared file it came from, checked against rules.csv. Scopes: "showdown"
(solo / duo / trio here), "duo/trio" (team size > 1), "3v3" (never in the sim's Showdown), "all".
Perception: the observation (obs_v5) has positions, hp, velocity, identity (brawler stats, class; per-battle noise),
walls between, cubes, area effects, summons, projectiles, gas / bush / walls on the grid, own super / gadget /
hypercharge readiness, teams left. It has no enemy ammo, enemy super readiness, status effects or match clock beyond
what Mem counts: a rule needing those is skipped (rule_player.coverage lists it as NEW perception)."""
import collections, functools, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import obs_v5 as O, planner as PL

NONE, ATTACK, SUPER, GADGET, HYPER = 0, 1, 2, 3, 4
JUKE_HIGH = 2.0                # "juking" / "enemy.juke high": >= 2 direction flips in the last ~3 s (Mem.juke)
DT = 0.1                       # s per decision (env ticks = 2 of the host's 20 per s)
TICKS_S = 20.0                 # host ticks per s: obs velocities (ent VEL, self 6-7) are tiles per tick (obs_v5 ObsV5.build)
_BLOCK = np.isin(np.arange(len(O.SEG) + 1), [O.SEG.index(c) for c in ("indestructible", "destructible_wall", "fragile_wall", "destructible")])


# ------------------------------------------------------------------ names
@functools.lru_cache(None)
def live_names():
    """{codename: live name} (behavior_spec.SPEC), and the reverse"""
    import behavior_spec as BS
    fw = {c: b.name for c, b in BS.SPEC.items()}
    return fw, {v: k for k, v in fw.items()}


def live(code):
    return live_names()[0].get(code, code)


def code(name):
    return live_names()[1].get(name, name)


# ------------------------------------------------------------------ decisions
class Dec:
    __slots__ = ("why", "move", "fire", "target", "rule")

    def __init__(self, why="", move=None, fire=None, target=None):
        self.why, self.move, self.fire, self.target, self.rule = why, move, fire, target, None

    def __repr__(self):
        return "Dec(%s: move=%s fire=%s target=%s %r)" % (self.rule, self.move, self.fire, self.target, self.why)


def go(dx, dy, why, **kw):
    """move to (dx, dy) tiles from me (None when the target is None: the rule does not fire)"""
    return Dec(why, move=("to", float(dx), float(dy)), **kw)


def go_to(xy, why, **kw):
    return None if xy is None else go(xy[0], xy[1], why, **kw)


def stay(why, **kw):
    return Dec(why, move=("stay",), **kw)


def hold(why, **kw):
    """no main attack this decision (supers / gadgets still go through other rules' fire only if this one sets none)"""
    return Dec(why, fire="hold", **kw)


def keep(why, **kw):
    """keep the super, gadget and hypercharge this decision (the main attack still goes through other rules)"""
    return Dec(why, fire="keep", **kw)


def quiet(why, **kw):
    """no fire at all this decision (takes the fire channel with kind NONE)"""
    return Dec(why, fire=(NONE, None, None), **kw)


def fire(aim, why, kind=ATTACK, dist=None, **kw):
    return Dec(why, fire=(kind, aim, dist), **kw)


def sup(aim, why, dist=None, **kw):
    return Dec(why, fire=(SUPER, aim, dist), **kw)


def gadget(aim, why, **kw):
    return Dec(why, fire=(GADGET, aim, None), **kw)


def hyper(why, **kw):
    return Dec(why, fire=(HYPER, None, None), **kw)


def aim_at(k, why, **kw):
    """a target pick: enemy row k is the target from now on"""
    return Dec(why, target=int(k), **kw)


# ------------------------------------------------------------------ registry
Rule = collections.namedtuple("Rule", "id pri layer owner scope fn order")
RULES = []
LAYER = {"brawler": 0, "class": 1, "shared": 2, "base": 3}


@functools.lru_cache(None)
def index():
    import csv
    return {r["id"]: r for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rules.csv"), encoding="utf-8"))}


def rule(rid, pri=None, layer=None, owner=None, scope=None):
    """register f(w, P) as rule rid; priority / scope / file from rules.csv unless given (base behaviours: not in it).
    layer: brawler (only plays when owner = my live name), class (shared rules for some classes: f tests w.cls itself),
    shared, base"""
    def deco(fn):
        r = index().get(rid)
        if r is None and layer != "base": raise KeyError("rule %s is not in judgment/rules.csv" % rid)
        p = int((pri or r["pri"]).lstrip("P")) if not isinstance(pri, int) else pri
        ly = layer or ("brawler" if r["layer"] == "brawler" else "shared")
        ow = owner or (r["file"] if r else "base")
        if r is not None and owner is not None and owner != r["file"]: raise ValueError("%s belongs to %s, not %s" % (rid, r["file"], owner))
        if any(x.id == rid for x in RULES): raise ValueError("rule %s registered twice" % rid)
        RULES.append(Rule(rid, p, ly, ow, (scope or (r["scope"] if r else "all")).lower(), fn, len(RULES)))
        fn.rule_id = rid
        return fn
    return deco


def ordered():
    return sorted(RULES, key=lambda r: (r.pri, LAYER[r.layer], r.order))


def in_scope(scope, team):
    s = scope.replace(" ", "")
    if "3v3" in s and not any(x in s for x in ("all", "showdown", "duo", "trio", "solo")): return False
    if s.startswith("duo/trio") or s in ("duo", "trio", "duo,trio", "team"): return team > 1
    if s.startswith("solo"): return team == 1
    return True


# ------------------------------------------------------------------ memory
class Mem:
    """one agent's memory across decisions: time, enemy tracks (velocity sign changes = juke), remembered enemies,
    rule timers and counters, the last uses of each fire kind"""
    def __init__(self):
        self.n = 0; self.t = 0.0; self.tracks = []; self.seen = []; self.timers = {}; self.count = collections.Counter()
        self.last_fire = {}; self.state = {}; self.last_rule = None; self.prev_hp = None; self.hit_t = -99.0; self.prev_sup = False

    def since(self, key):
        """s since mark(key) (inf: never)"""
        return self.t - self.timers[key] if key in self.timers else math.inf

    def mark(self, key):
        self.timers[key] = self.t

    def update(self, w):
        self.n += 1; self.t = self.n * DT
        if self.prev_hp is not None and w.hp < self.prev_hp - 0.02: self.hit_t = self.t
        self.prev_hp = w.hp
        # enemy tracks: match each seen foe to the nearest track (<= 2 tiles after its move), count direction flips
        new = []
        for k in w.foes:
            x, y = w.xy[k]; vx, vy = w.vel[k]; best = None
            for tr in self.tracks:
                d = math.hypot(tr["x"] + tr["vx"] * DT - x, tr["y"] + tr["vy"] * DT - y)
                if d < 2.0 and (best is None or d < best[0]): best = (d, tr)
            tr = best[1] if best else dict(flips=0.0, vx=vx, vy=vy, t0=self.t)
            if best:
                self.tracks.remove(tr)
                if tr["vx"] * vx + tr["vy"] * vy < 0 and math.hypot(vx, vy) > 0.5: tr["flips"] += 1.0
                tr["flips"] *= 0.97                               # ~3 s memory
            tr.update(x=x, y=y, vx=vx, vy=vy, k=int(k), t=self.t, name=w.ename(k), hp=float(w.ehp[k]), bush=w.on_bush(x, y))
            new.append(tr)
        self.tracks = new
        # remembered enemies (last seen spot, age): kept 8 s, in world-relative offsets shifted by my own move
        mv = w.myvel * DT
        for s in self.seen: s["x"] -= mv[0]; s["y"] -= mv[1]
        self.seen = [s for s in self.seen if self.t - s["t"] < 8.0 and not any(math.hypot(tr["x"] - s["x"], tr["y"] - s["y"]) < 2 for tr in new)]
        for tr in new: self.seen.append(dict(x=tr["x"], y=tr["y"], t=self.t, name=tr["name"], bush=tr["bush"]))
        self.prev_sup = w.sup

    def juke(self, k):
        """direction flips of enemy row k over the last ~3 s (0 when untracked)"""
        for tr in self.tracks:
            if tr["k"] == k: return tr["flips"]
        return 0.0

    def remembered(self, max_age=4.0, bush=None):
        """remembered enemies no longer seen: [{x, y, t, name, bush}] younger than max_age s"""
        return [s for s in self.seen if 0 < self.t - s["t"] <= max_age and (bush is None or s["bush"] == bush)]


# ------------------------------------------------------------------ the world
@functools.lru_cache(None)
def weapon(name):
    import roles
    try: return roles.weapon(name)
    except Exception: return dict(dmg=0.0, range=6.0, reload=1.5, gap=0.5, ammo=3, pct=None)


class W(PL.View):
    """planner.View (the observation read for rules: foes, mates, boxes, cubes_at, xy, d, ehp, known, erng, esup,
    thrown, melee, edash, ecls, wall, reach, R (strength ratio), poison / bush / edge masks, walk, steps, dist_to,
    tile_pick, reach_pick, finish, engage_ok, diver, close_fighter, dive) + what the judgment rules read:
      me / live / cls       my codename, live name, class ("damage_dealer", "tank", ... obs_v5.CLASSES)
      wp, bars, max_bars    my weapon (roles.weapon: dmg, range, reload, ammo), ammo bars now / max
      sup, gad, hyp         super / gadget / hypercharge ready;  team (1 solo, 2 duo, 3 trio), left (teams left)
      vel[k], speed(k)      enemy velocity (tiles / s);  juke(k) direction flips in ~3 s (Mem)
      ename(k), eclass(k)   an enemy's live name / class (None unknown);  los(k) = no wall between us
      shots, areas, summons enemy projectile / area-effect / summon rows;  gas_d tiles to the nearest gas tile
      t, mem                seconds since the agent's first decision, its Mem
    Geometry (tiles from me; picks = (dx, dy) or None): flee(threats, lo, hi), band(k, lo, hi), cover(ks, max_steps),
    bush_near(max_steps, away=None), toward(k, d), blocked(ax, ay, bx, by), on_bush(x, y), in_gas(x, y)."""

    def __init__(self, self8, ent, grid, cond, sub=(0.5, 0.5), mem=None, noisy=True):
        super().__init__(self8, ent, grid, cond, sub, noisy=noisy)
        self.mem = mem or Mem()
        st = np.asarray(cond, np.float32)[:13]
        self.me = PL._me_name(st.tobytes()); self.live = live(self.me)
        cc = np.asarray(cond)[O.COND_CLS]; self.cls = O.CLASSES[int(np.argmax(cc))] if cc.max() > 0.5 else None
        self.wp = weapon(self.me); self.max_bars = self.wp["ammo"]; self.bars = self.ammo * self.max_bars
        self.gad, self.hyp = bool(self8[3] > 0.5), bool(self8[4] > 0.5)
        self.myvel = np.asarray(self8[6:8], np.float64) * TICKS_S if len(self8) > 7 else np.zeros(2)   # tiles / s
        self.vel = self.e[:, O.VEL:O.VEL + 2] * TICKS_S
        cls = 1 + np.argmax(self.e[:, 1:1 + len(O.ENT)], 1); on = self.e[:, 0] > 0.5
        rows = lambda k: np.flatnonzero(on & (cls == 1 + O.ENT.index(k)))
        self.shots, self.areas, self.summons = rows("enemy_projectile"), rows("enemy_area_effect"), rows("enemy_summon")
        self.mshots = rows("teammate_projectile")
        self.rad = self.e[:, O.RAD] * 10.0                      # area radius, tiles
        self.harms = self.e[:, O.RAD + 1] > 0.5
        self.t = self.mem.t
        self.left = float(round(self.left))                     # the HUD count (cond / 10 carries float32 noise)
        self.msummons = rows("teammate_summon")                 # in solo these are mine
        self.gas_d = float(self.dist_to(self.poison)[PL._C, PL._C]) if self.poison.any() else math.inf
        self._names = {}
        self.loadout = None                                     # {"gadget": name, "star": name} when the runner knows it

    def gadget_is(self, *names):
        """my gadget is one of these (live card names, case-insensitive substring); False when the loadout is unknown"""
        g = (self.loadout or {}).get("gadget") or ""
        return bool(g) and any(n.lower() in g.lower() for n in names)

    def star_is(self, *names):
        s = (self.loadout or {}).get("star") or ""
        return bool(s) and any(n.lower() in s.lower() for n in names)

    # -- enemies
    def ename(self, k):
        if not self.known[k]: return None
        if k not in self._names: self._names[k] = live(PL._name(self.e[k]))
        return self._names[k]

    def eclass(self, k):
        return O.CLASSES[self.ecls[k]] if self.ecls[k] >= 0 else None

    def speed(self, k):
        return float(math.hypot(*self.vel[k]))

    def juke(self, k):
        return self.mem.juke(k)

    def p_hit(self, k):
        """a rough chance my next main attack hits enemy row k: 1 up close, down with distance over my range, its speed
        and its jukes (a stand-in for the docs' p(hit); melee / thrown alike)"""
        f = 1.0 - 0.45 * max(self.d[k] / max(self.rng, 1.0) - 0.3, 0.0) - 0.04 * self.speed(k) - 0.1 * self.juke(k)
        return float(np.clip(f, 0.05, 1.0))

    def los(self, k):
        return not bool(self.wall[k])

    def nearest(self, rows=None):
        rows = self.foes if rows is None else rows
        return int(min(rows, key=lambda k: self.d[k])) if len(rows) else None

    def within(self, d, rows=None):
        rows = self.foes if rows is None else rows
        return [int(k) for k in rows if self.d[k] <= d]

    def in_range(self, k, margin=0.0):
        return self.d[k] <= self.rng + margin

    @property
    def ranged(self):
        return self.cls in ("damage_dealer", "marksman", "artillery", "controller", "support") and self.rng >= 5.5

    @property
    def close(self):
        return self.cls in ("tank", "assassin") or self.rng < 5.5

    # -- terrain
    def _cell(self, x, y):
        """grid (row, col) of a point (dx, dy) tiles from me"""
        return int(math.floor(PL._C + 0.5 + y + self.sub[1] - 0.5)), int(math.floor(PL._C + 0.5 + x + self.sub[0] - 0.5))

    def on_bush(self, x, y):
        r, c = self._cell(x, y); G = self.g.shape[0]
        return bool(0 <= r < G and 0 <= c < G and self.bush[r, c])

    def in_gas(self, x, y):
        r, c = self._cell(x, y); G = self.g.shape[0]
        return bool(0 <= r < G and 0 <= c < G and self.poison[r, c])

    def blocked(self, ax, ay, bx, by):
        """a wall tile on the straight line between two points (tiles from me)"""
        n = max(int(math.hypot(bx - ax, by - ay) * 2) + 1, 2); G = self.g.shape[0]
        for f in np.linspace(0, 1, n)[1:-1]:
            r, c = self._cell(ax + (bx - ax) * f, ay + (by - ay) * f)
            if 0 <= r < G and 0 <= c < G and _BLOCK[self.g[r, c]]: return True
        return False

    def _ok(self):
        """walkable reachable tiles that are not gas"""
        return self.walk & np.isfinite(self.steps)

    def flee(self, threats, lo=1.0, hi=6.0):
        """a reachable tile lo..hi steps away that maximises the smallest distance to the threats (enemy rows or (x, y)
        points), gas tiles and tiles next to gas left out"""
        pts = [tuple(self.xy[t]) if isinstance(t, (int, np.integer)) else tuple(t) for t in threats]
        if not pts: return None
        st = self.steps; ok = self._ok() & (st >= lo) & (st <= hi) & (self.dist_to(self.poison) >= 1.5)
        if not ok.any(): return None
        dm = np.min([np.hypot(self.ox - x, self.oy - y) for x, y in pts], 0)
        return self.tile_pick(ok, -dm + 0.05 * st)

    def band(self, k, lo, hi, los=False):
        """the nearest reachable tile whose distance to enemy row k (or a point) is in lo..hi (los: no wall to it)"""
        x, y = (self.xy[k] if isinstance(k, (int, np.integer)) else k)
        dk = np.hypot(self.ox - x, self.oy - y); ok = self._ok() & (dk >= lo) & (dk <= hi) & (self.dist_to(self.poison) >= 1.0)
        if los and ok.any():
            ok2 = ok.copy()
            for r, c in zip(*np.nonzero(ok)):
                if self.blocked(self.ox[r, c], self.oy[r, c], x, y): ok2[r, c] = False
            if ok2.any(): ok = ok2
        if not ok.any(): return None
        mid = 0.5 * (lo + hi)
        return self.tile_pick(ok, self.steps + 0.3 * np.abs(dk - mid))

    def cover(self, ks=None, max_steps=4):
        """the nearest reachable tile <= max_steps away with a wall between it and every enemy in ks (default all seen)"""
        ks = self.foes if ks is None else ks
        pts = [tuple(self.xy[k]) if isinstance(k, (int, np.integer)) else tuple(k) for k in ks]
        if not pts: return None
        ok = self._ok() & (self.steps <= max_steps) & (self.dist_to(self.poison) >= 1.0)
        best = None
        for r, c in sorted(zip(*np.nonzero(ok)), key=lambda rc: self.steps[rc]):
            x, y = self.ox[r, c], self.oy[r, c]
            if all(self.blocked(x, y, px, py) for px, py in pts): return float(x), float(y)
        return best

    def bush_near(self, max_steps=5, away=None):
        """the nearest reachable bush tile <= max_steps away (away = threat rows / points: only bushes farther from the
        nearest threat than I am)"""
        ok = self.bush & self._ok() & (self.steps <= max_steps) & (self.dist_to(self.poison) >= 1.0)
        if away:
            pts = [tuple(self.xy[t]) if isinstance(t, (int, np.integer)) else tuple(t) for t in away]
            dm = np.min([np.hypot(self.ox - x, self.oy - y) for x, y in pts], 0); now = min(math.hypot(x, y) for x, y in pts)
            ok &= dm > now
        return self.reach_pick(ok) if ok.any() else None

    def toward(self, k, d):
        """a reachable tile about d tiles from enemy row k on my side (d <= 0: its own tile)"""
        return self.band(k, max(d - 0.75, 0.0), d + 0.75)

    def away(self, k, d):
        """a reachable tile about d tiles farther from enemy row k than I am now"""
        x, y = self.xy[k]; now = math.hypot(x, y)
        st = self.steps; dk = np.hypot(self.ox - x, self.oy - y)
        ok = self._ok() & (st >= 1) & (st <= d + 2.0) & (dk >= now + 0.75 * d) & (self.dist_to(self.poison) >= 1.5)
        return self.tile_pick(ok, st - 0.1 * dk) if ok.any() else self.flee([int(k)], 1.0, max(d + 1.0, 2.0))

    def mates_near(self, d):
        return [int(m) for m in self.mates if self.d[m] <= d]

    def centre(self, rows):
        if not len(rows): return None
        return float(np.mean(self.xy[list(rows), 0])), float(np.mean(self.xy[list(rows), 1]))
