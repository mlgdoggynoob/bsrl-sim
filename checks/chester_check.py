"""Live check of Chester's super (Jester, bsrl-sim #113; superfix_cc.c jester_*) and his bells. One boot, one battle on
super_audit.MAP (storm off, every native AI off), Chester (player 0) against Shelly targets:
  1. the bell sequence: BELL_SHOTS main attacks into an open corridor, SHOT_GAP ticks apart (ammo never runs out), each
     leaves 1, 2, 3, then 4 bells (JesterProjectile*), repeating (AttackPattern 14);
  2. Candy Popper breaks walls: he fires his super at a destructible wall tile (charge_check.find_landing) until a fire
     is the Popper (at most WALL_TRIES; the first super is libg's own random pick at spawn); that one opens the tile, with
     its JesterUltiExplosion area;
  3. the roll: he fires his super again and again (each time on a new spot, a fresh target TARGET_D ahead that first shoots
     him once, so a heal shows) until every one of the five candies has come (at most MAX_FIRES; stopped early when the
     first SAME_STOP fires are all one kind: no roll). Each fire is named by what it leaves (`kind_of`): the Popper's or the
     Jawbreaker's projectile, Salmiakki's poison projectiles, the Pop Rocks area, or nothing and a heal (Strong Mint). Judged:
     every fire named, never the same kind twice in a row, all five seen;
  4. each kind's effect at its first fire: Popper: the target loses HP and is knocked back (>= PUSH_MIN); Jawbreaker: the
     target is hit and stunned (moves < STUN_MOVE and fires nothing for STUN_T ticks from the hit while it tries to walk
     away and shoot), then walks again; Salmiakki: the target keeps losing HP after the hit (>= 2 later drops, the poison's
     1 s ticks); Pop Rocks: the area is at Chester, the target walking through it loses HP and is slower than its own walk
     before the battle's scenes (< SLOW_SHARE); Strong Mint: Chester gains >= MINT_MIN HP (or the HP he was missing).
     Not judged: Pop Rocks' damage over time (the host's Dot areas hit once, at their spawn: area apply 0xb29494 runs once).
python -m checks.chester_check            python -m checks.chester_check --check   (no host: the judging rules)"""
import sys
import numpy as np
from checks import super_audit as SA
from checks import charge_check as CC
from checks import check_scene as CS

TILE = SA.TILE
NAMES = ["Jester"] + [SA.FILLER] * 9
KINDS = ("popper", "jawbreaker", "salmiakki", "pop_rocks", "mint")
TARGET_D = 600       # the target stands this far ahead (inside Pop Rocks' 1100 u, Salmiakki's 1700 u reach)
AIM_SD = 0.42        # super_dist of the roll fires: Popper lands 800 u out (its 800 u blast covers the target), Salmiakki's
                     # aim point 714 u and the Jawbreaker's 1092 u are past the target
WATCH = 60           # ticks watched after a fire (3 s: the Popper's lob ~1 s, the poison's first ticks, the Mint's heal)
MAX_FIRES = 24       # the roll scene gives up after this many fires
SAME_STOP = 6        # ... or after this many fires of one kind in a row from the start (no roll at all)
PUSH_MIN = 200       # u the Popper's blast moves its target at least (PushbackStrength 150)
STUN_T = 16          # ticks from the Jawbreaker's hit the target must stand (StunLengthMS 1000 = 20 ticks; 2-tick steps)
STUN_MOVE = 120      # u a stunned target may still move (status_check's rule)
SLOW_SHARE = 0.8     # Pop Rocks: the target's walk in the area at most this share of its free walk (Speed - 350 absolute)
MINT_MIN = 1000      # HP the Strong Mint heals at least in HEAL_T (Damage 2400 over ~3 s; capped by what Chester misses)
HEAL_T = 40          # ticks after the fire a heal counts (2 s: the regen after 3 s without damage must not pass for a Mint)
WALL_TRIES = 20      # scene 2 fires at the wall until the Popper comes (no repeat: 4 % of runs miss it in 12 fires, 0.4 % in 20)
WALL_BACK = 3        # scene 2: Chester stands this many tiles behind the landing tile (the wall is one past it)
WALL_WATCH = 25      # ... 2-tick steps watched after each fire (the Popper's lob ~1 s, its explosion)
NAME_AT = 5          # scene 3: a fire is named by its objects from this tick on (2 steps after the fire)
POP_IN = 1000        # ... u from Chester a target counts as inside Pop Rocks' area (1100 u)
AFTER_STUN = 8       # ... ticks after the stun's STUN_T before the target's walk counts
TPS = 20.0           # ticks a second (a tick is 50 ms)
BELL_SHOTS = 8       # scene 1: two rounds of the 1-2-3-4 sequence
SHOT_GAP = 40        # ticks between two main attacks (2 s: one bar back per 1.9 s reload, so ammo never runs out)
BELL_WATCH = 12      # ticks a shot's bells are counted after the fire (the bells fly 15 ticks to the 2500 u range)


def kind_of(names, healed):
    """names: data names of the objects (projectiles, areas) Chester's fire left; healed: Chester's HP rose -> kind or None"""
    k = set()
    for n in names:
        if "UltiProjectileExploding" in n or "UltiExplosion" in n: k.add("popper")
        elif "UltiProjectileStunning" in n: k.add("jawbreaker")
        elif "UltiProjectilePoisoning" in n: k.add("salmiakki")
        elif "UltiDamageArea" in n: k.add("pop_rocks")
    if not k: return "mint" if healed else None
    return k.pop() if len(k) == 1 else None


def judge_roll(seq):
    """seq: the kinds of the roll scene's fires in order -> [problems]"""
    bad = []
    if None in seq: bad.append("%d fires left nothing to name them by" % seq.count(None))
    rep = [i for i in range(1, len(seq)) if seq[i] is not None and seq[i] == seq[i - 1]]
    if rep: bad.append("the same kind twice in a row at fires %s" % rep)
    miss = [k for k in KINDS if k not in seq]
    if miss: bad.append("never rolled: %s" % ", ".join(miss))
    return bad


def judge_bells(counts):
    """counts: bells each main attack left, in order -> [problems] (1, 2, 3, 4 repeating, from any start)"""
    want = [[(k + j) % 4 + 1 for j in range(len(counts))] for k in range(4)]
    return [] if counts in want else ["bells per shot %s (want 1, 2, 3, 4 repeating)" % counts]


def judge_wall(before, after, blocks, names):
    bad = []
    if not any("UltiExplosion" in n for n in names): bad.append("no Candy Popper explosion (objects %s)" % sorted(names))
    if before not in blocks: bad.append("the wall tile was open before the super (%d)" % before)
    if after in blocks: bad.append("the wall tile still blocks after the explosion (%d)" % after)
    return bad


def judge_effect(kind, m):
    """the measurements of a kind's first fire -> [problems]. m: loss (target HP lost), push (u the target moved, idle),
    hits ([tick of each target HP drop, from the fire]), stun_moved / stun_fired (in STUN_T ticks from the first hit),
    after_moved (u walked after the stun), area_d (u from Chester to the Pop Rocks area), v / v0 (target speed in the area /
    free), heal / missing (Chester's HP gain / what he missed at the fire)"""
    bad = []
    if kind == "popper":
        if m["loss"] <= 0: bad.append("the target lost no HP")
        if m["push"] < PUSH_MIN: bad.append("the target moved %.0f u (want a knockback >= %d)" % (m["push"], PUSH_MIN))
    elif kind == "jawbreaker":
        if not m["hits"]: bad.append("the Jawbreaker did not hit the target")
        else:
            if m["stun_moved"] > STUN_MOVE: bad.append("the target moved %.0f u while stunned" % m["stun_moved"])
            if m["stun_fired"]: bad.append("the stunned target fired %d projectiles" % m["stun_fired"])
            if m["after_moved"] < 3 * STUN_MOVE: bad.append("the target did not walk again after the stun (%.0f u)" % m["after_moved"])
    elif kind == "salmiakki":
        if not m["hits"]: bad.append("the spray did not hit the target")
        elif len([t for t in m["hits"] if t >= m["hits"][0] + 10]) < 2:
            bad.append("no poison: HP drops at ticks %s (want >= 2 after the hit)" % m["hits"])
    elif kind == "pop_rocks":
        if m["area_d"] is None or m["area_d"] > 300: bad.append("the area is not at Chester (%s u away)" % m["area_d"])
        if m["loss"] <= 0: bad.append("the target in the area lost no HP")
        if not m["v0"] or m["v"] > SLOW_SHARE * m["v0"]: bad.append("the target walked %.0f u/s in the area (free %.0f)" % (m["v"], m["v0"] or 0))
    elif kind == "mint":
        want = min(MINT_MIN, 0.8 * m["missing"])
        if m["missing"] <= 0: bad.append("Chester was not hurt before the Mint: nothing to heal")
        elif m["heal"] < want: bad.append("Chester healed %d HP (want >= %.0f; missed %d)" % (m["heal"], want, m["missing"]))
    return bad


class Run(CS.Scene):
    def objects(self, owner=0):
        """{object id: (data name, x, y)} of the owner's projectiles and items (areas)"""
        st = SA.parse_state(self.inst.state_bytes()); out = {}
        if st is None: return out
        for k in ("pj", "it"):
            for x in st[k]:
                if int(x[2]) == owner: out[int(x[0])] = (SA.data_name(int(x[1])), int(x[3]), int(x[4]))
        return out

    def bells(self, aim):
        """one main attack of Chester at aim, then SHOT_GAP ticks -> how many bells (new JesterProjectile*) it left"""
        seen = set(self.objects(0)); new = set()
        self.step({0: CS.act(CS.ATTACK, aim, 1.0)}, 1); n = 1
        while n < SHOT_GAP:
            self.step(); n += 2
            if n <= BELL_WATCH: new |= {i for i, v in self.objects(0).items() if i not in seen and v[0].startswith("JesterProjectile")}
        return len(new)

    def walk_speed(self, i, d, steps=8):
        r = self.step(); x0, y0, t0 = r.pl[i].x, r.pl[i].y, r.tick
        for _ in range(steps): r = self.step({i: (d, 0, 0.0, 0.0)})
        return float(np.hypot(r.pl[i].x - x0, r.pl[i].y - y0)) * TPS / max(1, r.tick - t0)


def dir_of(dx, dy): return int(round(np.degrees(np.arctan2(dy, dx)) / 22.5)) % 16


class _Roll:
    """one fire of the roll scene: Chester (player 0) on spot k, target k TARGET_D ahead; the target's track, Chester's best HP,
    the objects the fire left and the measurements judge_effect takes"""
    def __init__(self, spots, k, dirs, v0):
        self.k = k; self.sx, self.sy, _ = spots[k]; dx, dy = dirs[k]
        self.tx, self.ty = self.sx + dx * TARGET_D, self.sy + dy * TARGET_D
        self.aim = CS.aim_of(dx, dy); self.back = dir_of(dx, dy); self.toward = (self.back + 8) % 16
        self.v0 = v0

    def fire(self, R, spots):
        """everyone else at home (no leftovers); the target shoots Chester once (a Mint heal must show), then his super -> the
        fire's response"""
        k = self.k; pos = CS.home(spots); pos[0], pos[k] = (self.sx, self.sy), (self.tx, self.ty)
        R.place(pos)
        R.step({k: (-1, 1, (self.aim + 180) % 360, 0.0)}, 1)
        for _ in range(6): r = R.step()
        self.hp0, self.hpt0 = int(r.pl[0].hp), int(r.pl[k].hp); missing = int(r.pl[0].max_hp) - self.hp0
        self.before = R.objects(0); self.tproj0 = set(R.objects(k))
        r = R.cast(0, self.aim, AIM_SD); self.smax = int(r.pl[0].super_max)
        self.m = {"loss": 0, "push": 0.0, "hits": [], "stun_moved": 0.0, "stun_fired": 0, "after_moved": 0.0, "area_d": None,
                  "v": 0.0, "v0": self.v0, "heal": 0, "missing": missing, "spent": False}
        return r

    def watch(self, R, r):
        """from the fire on (the Jawbreaker hits within 4 ticks), every step until WATCH ticks: the target's HP and position,
        Chester's HP and charge, his new objects; the target walks away shooting once stunned, or through Pop Rocks"""
        k, m = self.k, self.m
        n, hp, self.track, self.best, self.kind, self.names = 1, self.hpt0, [], self.hp0, None, set()
        self.stun_from = None; self.fired = set()
        while True:
            h = int(r.pl[k].hp)
            if h < hp: m["hits"].append(n)
            hp = h; m["spent"] |= int(r.pl[0].super_charge) < self.smax
            if n <= HEAL_T: self.best = max(self.best, int(r.pl[0].hp))
            self.track.append((n, float(r.pl[k].x), float(r.pl[k].y)))
            new = {i: v for i, v in R.objects(0).items() if i not in self.before}; self.names |= {v[0] for v in new.values()}
            if n >= NAME_AT and self.kind is None and self.names:   # named by its objects 2 steps after the fire
                self.kind = kind_of(self.names, False)
                area = [v for v in new.values() if "UltiDamageArea" in v[0]]
                if area: m["area_d"] = float(np.hypot(area[0][1] - self.sx, area[0][2] - self.sy))
            if self.kind == "jawbreaker" and m["hits"]:
                if self.stun_from is None: self.stun_from = (n, float(r.pl[k].x), float(r.pl[k].y))   # from the hit's step on
                if n - self.stun_from[0] <= STUN_T:
                    m["stun_moved"] = max(m["stun_moved"], float(np.hypot(r.pl[k].x - self.stun_from[1], r.pl[k].y - self.stun_from[2])))
                    self.fired |= {i for i in R.objects(k) if i not in self.tproj0}
            if n >= WATCH: break
            act = {}
            if self.kind == "jawbreaker" and m["hits"]: act = {k: (self.back, 1, self.aim, 0.0)}   # walk away, shooting away
            if self.kind == "pop_rocks": act = {k: (self.toward, 0, 0.0, 0.0)}                     # walk through the area
            r = R.step(act); n += 2
        self.hp_end = hp

    def measures(self):
        """the measurements from the watched track -> (kind, m, the objects' names)"""
        m, kind, track = self.m, self.kind, self.track
        m["loss"] = max(0, self.hpt0 - self.hp_end) if m["hits"] else 0
        m["push"] = max([float(np.hypot(x - self.tx, y - self.ty)) for _, x, y in track] or [0.0]) if kind == "popper" else 0.0
        m["stun_fired"] = len(self.fired)
        if kind == "jawbreaker" and self.stun_from:
            late = [(x, y) for t, x, y in track if t >= self.stun_from[0] + STUN_T + AFTER_STUN]
            if late: m["after_moved"] = float(np.hypot(late[-1][0] - late[0][0], late[-1][1] - late[0][1]))
        if kind == "pop_rocks":
            inside = [(t, x, y) for t, x, y in track if np.hypot(x - self.sx, y - self.sy) < POP_IN]
            if len(inside) >= 2:
                (t0, x0, y0), (t1, x1, y1) = inside[0], inside[-1]
                m["v"] = float(np.hypot(x1 - x0, y1 - y0)) * TPS / max(1, t1 - t0)
        m["heal"] = self.best - self.hp0
        if kind is None: kind = kind_of(self.names, m["heal"] > 0 and m["spent"])
        return kind, m, sorted(self.names)


def roll_fire(R, k, spots, dirs, v0):
    """one fire of the roll scene on spot k: Chester there, target k TARGET_D ahead -> (kind, measurements, object names)"""
    f = _Roll(spots, k, dirs, v0); f.watch(R, f.fire(R, spots))
    return f.measures()


def bell_scene(R, spots, k1, dirs):
    """1. the bells: Chester on spot k1, its target moved to spot 0 -> [problems]"""
    bx, by, _ = spots[k1]; bdx, bdy = dirs[k1]
    pos = CS.home(spots); pos[0], pos[k1] = (bx, by), spots[0][:2]; R.place(pos)
    counts = [R.bells(CS.aim_of(bdx, bdy)) for _ in range(BELL_SHOTS)]
    print(f"chester_check: bells per main attack {counts}", flush=True)
    bad = judge_bells(counts)
    R.place(CS.home(spots))
    return bad


def wall_scene(R, land, blocks, jrange):
    """2. Candy Popper on a destructible wall, fired until the roll gives it -> [problems]"""
    inst = R.inst
    x, y, dx, dy = land; wx, wy = x + dx, y + dy; cx, cy = CC.centre(x - WALL_BACK * dx, y - WALL_BACK * dy); ax, ay = CC.centre(wx, wy)
    R.place({0: (cx, cy)}); before = int(R.tiles()[wy, wx]); wall_seq = []
    for _ in range(WALL_TRIES):
        objs0 = R.objects(0)
        R.cast(0, CS.aim_of(ax - cx, ay - cy), min(1.0, np.hypot(ax - cx, ay - cy) / jrange))
        names = set()
        for _ in range(WALL_WATCH): R.step(); names |= {v[0] for i, v in R.objects(0).items() if i not in objs0}
        wall_seq.append(kind_of(names, False) or "?")
        if "popper" in wall_seq: break
        R.place({0: (cx, cy)})
    after = int(R.tiles()[wy, wx])
    print(f"chester_check: supers at the wall tile ({wx},{wy}) {wall_seq}: tile {before} -> {after}, objects {sorted(names)}", flush=True)
    return judge_wall(before, after, blocks, names)


def roll_scene(R, spots, use, dirs, v0, fails):
    """3. + 4. the roll and each kind's effect at its first fire (into fails)"""
    seq, first = [], {}
    for j in range(MAX_FIRES):
        k = use[j % len(use)]
        kind, m, nm = roll_fire(R, k, spots, dirs, v0); seq.append(kind)
        print(f"chester_check: fire {j + 1} (spot {k}): {kind}  objects {nm}  target -{m['loss']} hits {m['hits'][:6]} "
              f"push {m['push']:.0f} stun {m['stun_moved']:.0f}/{m['stun_fired']} after {m['after_moved']:.0f} "
              f"area {m['area_d']} v {m['v']:.0f}/{v0:.0f} heal {m['heal']}/{m['missing']} spent {m['spent']}", flush=True)
        if kind and kind not in first: first[kind] = m
        if all(q in first for q in KINDS): break
        if j + 1 == SAME_STOP and len(set(seq)) == 1: break
    print(f"chester_check: roll {seq}", flush=True)
    fails["the super rolls a new kind each fire"] = judge_roll(seq)
    for q in KINDS:
        fails[f"{q}: its effect"] = judge_effect(q, first[q]) if q in first else ["never rolled"]


def main():
    a = CS.parser(__doc__).parse_args()
    if a.check: return _check()
    from nbpc import diversity as D
    spots = SA.find_spots(SA.MAP); land = CC.find_landing(CC.grid())
    if not land: sys.exit(f"{SA.MAP}: no destructible wall with an open landing tile")
    ok_dirs = SA.track_spots(spots, TARGET_D)
    use = [k for k in range(1, len(spots)) if k in ok_dirs]
    if len(use) < 3: sys.exit(f"{SA.MAP}: only {len(use)} spots with a clear line")
    dirs = {k: ok_dirs[k][0] for k in use}
    blocks = {i for _, (i, r) in D.table("tiles.csv").items() if r.get("BlocksMovement") == "true"}
    jrange = SA.expected("Jester")["range"]
    inst, secs = CS.boot("chester", a.host_args)
    print("chester_check: host ready in %.0f s" % secs, flush=True)
    fails = {}
    try:
        R = CS.battle(inst, 93800000 + a.seed, CS.div(NAMES), Run)
        R.place(CS.home(spots))
        k0 = use[0]; v0 = R.walk_speed(k0, dir_of(*dirs[k0]))   # a target's free walk (before any super)
        R.place({k0: spots[k0][:2]})
        fails["main attack: 1, 2, 3, 4 bells"] = bell_scene(R, spots, use[0], dirs)
        fails["Candy Popper breaks a wall"] = wall_scene(R, land, blocks, jrange)
        roll_scene(R, spots, use, dirs, v0, fails)
    finally:
        inst.close()
    CS.report(fails, "chester_check")


def _check():
    assert kind_of({"JesterUltiProjectileExploding", "JesterUltiExplosion"}, False) == "popper"
    assert kind_of({"JesterUltiProjectileStunning"}, True) == "jawbreaker"
    assert kind_of({"JesterUltiProjectilePoisoning"}, False) == "salmiakki"
    assert kind_of({"JesterUltiDamageArea"}, False) == "pop_rocks"
    assert kind_of(set(), True) == "mint" and kind_of(set(), False) is None
    assert kind_of({"JesterUltiDamageArea", "JesterUltiProjectileStunning"}, False) is None
    assert judge_bells([1, 2, 3, 4, 1, 2, 3, 4]) == [] and judge_bells([3, 4, 1, 2, 3]) == []
    assert len(judge_bells([1, 1, 1, 1])) == 1 and len(judge_bells([1, 2, 4, 3])) == 1
    assert judge_roll(["popper", "mint", "jawbreaker", "salmiakki", "pop_rocks"]) == []
    assert len(judge_roll(["popper"] * 6)) == 2 and len(judge_roll(["popper", None, "mint"])) == 2
    m0 = {"loss": 0, "push": 0.0, "hits": [], "stun_moved": 0.0, "stun_fired": 0, "after_moved": 0.0, "area_d": None, "v": 0.0,
          "v0": 700.0, "heal": 0, "missing": 0, "spent": True}
    assert judge_effect("popper", dict(m0, loss=3000, push=600.0)) == [] and len(judge_effect("popper", m0)) == 2
    assert judge_effect("jawbreaker", dict(m0, hits=[8], stun_moved=20.0, after_moved=500.0)) == []
    assert len(judge_effect("jawbreaker", dict(m0, hits=[8], stun_moved=400.0, stun_fired=2, after_moved=0.0))) == 3
    assert judge_effect("salmiakki", dict(m0, hits=[8, 26, 46])) == [] and len(judge_effect("salmiakki", dict(m0, hits=[8, 10]))) == 1
    assert judge_effect("pop_rocks", dict(m0, area_d=40.0, loss=600, v=370.0)) == []
    assert len(judge_effect("pop_rocks", dict(m0, area_d=1500.0, v=700.0))) == 3
    assert judge_effect("mint", dict(m0, heal=2400, missing=3000)) == [] and judge_effect("mint", dict(m0, heal=400, missing=450)) == []
    assert len(judge_effect("mint", dict(m0, heal=100, missing=3000))) == 1 and len(judge_effect("mint", m0)) == 1
    assert TARGET_D < 1100 - 300 and AIM_SD * 1700 > TARGET_D and AIM_SD * 1900 - TARGET_D < 800
    print("chester_check ok: kinds, bells, roll, wall and effect judging, scene distances")


if __name__ == "__main__":
    main()
