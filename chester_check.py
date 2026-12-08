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
python -m chester_check            python -m chester_check --check   (no host: the judging rules)"""
import argparse, sys, time
import numpy as np
import super_audit as SA
import charge_check as CC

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


class Run:
    def __init__(self, inst):
        from nbpc import proto as P
        self.inst, self.P = inst, P
        self.idle = {i: (-1, 0, 0.0, 0.0) for i in range(10)}

    def step(self, acts=None, ticks=2, map_=False):
        P = self.P; a = dict(self.idle); a.update(acts or {})
        return self.inst.step(actions=a, ticks=ticks, flags=P.F_STATE | (P.F_MAP if map_ else 0), native_mask=0)

    def place(self, pos):
        self.inst.setup(positions={i: (int(x), int(y)) for i, (x, y) in pos.items()}, ai_off=list(range(10)), unprotect=list(range(10)))
        for _ in range(3): r = self.step()
        return r

    def tiles(self):
        r = self.step(map_=True); return self.inst.map_tiles().reshape(r.map_h, r.map_w)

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
        self.step({0: (-1, 1, aim, 1.0)}, 1); n = 1
        while n < SHOT_GAP:
            self.step(); n += 2
            if n <= BELL_WATCH: new |= {i for i, v in self.objects(0).items() if i not in seen and v[0].startswith("JesterProjectile")}
        return len(new)

    def walk_speed(self, i, d, steps=8):
        r = self.step(); x0, y0, t0 = r.pl[i].x, r.pl[i].y, r.tick
        for _ in range(steps): r = self.step({i: (d, 0, 0.0, 0.0)})
        return float(np.hypot(r.pl[i].x - x0, r.pl[i].y - y0)) * 20.0 / max(1, r.tick - t0)


def dir_of(dx, dy): return int(round(np.degrees(np.arctan2(dy, dx)) / 22.5)) % 16


def roll_fire(R, k, spots, dirs, v0):
    """one fire of the roll scene on spot k: Chester there, target k TARGET_D ahead -> (kind, measurements)"""
    sx, sy, _ = spots[k]; dx, dy = dirs[k]; tx, ty = sx + dx * TARGET_D, sy + dy * TARGET_D
    aim = float(np.degrees(np.arctan2(dy, dx))); back = dir_of(dx, dy); toward = (back + 8) % 16
    pos = {i: spots[i][:2] for i in range(10)}; pos[0], pos[k] = (sx, sy), (tx, ty)   # everyone else at home: no leftovers
    R.place(pos)
    R.step({k: (-1, 1, (aim + 180) % 360, 0.0)}, 1)   # the target shoots Chester once (a Mint heal must show)
    for _ in range(6): r = R.step()
    hp0, hpt0 = int(r.pl[0].hp), int(r.pl[k].hp); missing = int(r.pl[0].max_hp) - hp0
    before = R.objects(0); tproj0 = set(R.objects(k))
    R.inst.setup(super_fill=[0]); R.step(ticks=1)
    r = R.step({0: (-1, 2, aim, AIM_SD)}, 1); smax = int(r.pl[0].super_max)
    m = {"loss": 0, "push": 0.0, "hits": [], "stun_moved": 0.0, "stun_fired": 0, "after_moved": 0.0, "area_d": None, "v": 0.0,
         "v0": v0, "heal": 0, "missing": missing, "spent": False}
    n, hp, pos, best, kind, names = 1, hpt0, [], hp0, None, set()
    stun_from = None; fired = set()
    while True:   # from the fire on (the Jawbreaker hits within 4 ticks): HP, positions, objects every step
        h = int(r.pl[k].hp)
        if h < hp: m["hits"].append(n)
        hp = h; m["spent"] |= int(r.pl[0].super_charge) < smax
        if n <= HEAL_T: best = max(best, int(r.pl[0].hp))
        pos.append((n, float(r.pl[k].x), float(r.pl[k].y)))
        new = {i: v for i, v in R.objects(0).items() if i not in before}; names |= {v[0] for v in new.values()}
        if n >= 5 and kind is None and names:   # named by its objects 2 steps after the fire
            kind = kind_of(names, False)
            area = [v for v in new.values() if "UltiDamageArea" in v[0]]
            if area: m["area_d"] = float(np.hypot(area[0][1] - sx, area[0][2] - sy))
        if kind == "jawbreaker" and m["hits"]:
            if stun_from is None: stun_from = (n, float(r.pl[k].x), float(r.pl[k].y))   # from the hit's step on
            if n - stun_from[0] <= STUN_T:
                m["stun_moved"] = max(m["stun_moved"], float(np.hypot(r.pl[k].x - stun_from[1], r.pl[k].y - stun_from[2])))
                fired |= {i for i in R.objects(k) if i not in tproj0}
        if n >= WATCH: break
        act = {}
        if kind == "jawbreaker" and m["hits"]: act = {k: (back, 1, aim, 0.0)}   # walk away, shooting away from Chester
        if kind == "pop_rocks": act = {k: (toward, 0, 0.0, 0.0)}               # walk through the area
        r = R.step(act); n += 2
    m["loss"] = max(0, hpt0 - hp) if m["hits"] else 0
    m["push"] = max([float(np.hypot(x - tx, y - ty)) for _, x, y in pos] or [0.0]) if kind == "popper" else 0.0
    m["stun_fired"] = len(fired)
    if kind == "jawbreaker" and stun_from:
        late = [(x, y) for t, x, y in pos if t >= stun_from[0] + STUN_T + 8]
        if late: m["after_moved"] = float(np.hypot(late[-1][0] - late[0][0], late[-1][1] - late[0][1]))
    if kind == "pop_rocks":
        inside = [(t, x, y) for t, x, y in pos if np.hypot(x - sx, y - sy) < 1000]
        if len(inside) >= 2:
            (t0, x0, y0), (t1, x1, y1) = inside[0], inside[-1]
            m["v"] = float(np.hypot(x1 - x0, y1 - y0)) * 20.0 / max(1, t1 - t0)
    m["heal"] = best - hp0
    if kind is None: kind = kind_of(names, m["heal"] > 0 and m["spent"])
    return kind, m, sorted(names)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="self-check of the judging (no host)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--host-args", default="", help="extra game host arguments")
    a = ap.parse_args()
    if a.check: return _check()
    from nbpc import diversity as D
    from nbpc.instance import Instance
    spots = SA.find_spots(SA.MAP); land = CC.find_landing(CC.grid())
    if not land: sys.exit(f"{SA.MAP}: no destructible wall with an open landing tile")
    ok_dirs = SA.track_spots(spots, TARGET_D)
    use = [k for k in range(1, len(spots)) if k in ok_dirs]
    if len(use) < 3: sys.exit(f"{SA.MAP}: only {len(use)} spots with a clear line")
    dirs = {k: ok_dirs[k][0] for k in use}
    blocks = {i for _, (i, r) in D.table("tiles.csv").items() if r.get("BlocksMovement") == "true"}
    jrange = SA.expected("Jester")["range"]
    inst = Instance(0, tag="chester", extra_args=a.host_args.split()); t0 = time.time(); inst.start(); inst.wait_ready()
    print("chester_check: host ready in %.0f s" % (time.time() - t0), flush=True)
    fails = {}
    try:
        inst.reset(93800000 + a.seed, gas=0, flags=0, native_mask=0, obs_mask=0, div=D.make_div(location=SA.MAP, chr=NAMES))
        R = Run(inst); R.step(ticks=10)
        R.place({i: spots[i][:2] for i in range(10)})
        k0 = use[0]; v0 = R.walk_speed(k0, dir_of(*dirs[k0]))   # a target's free walk (before any super)
        R.place({k0: spots[k0][:2]})

        # 1. the bells: 1, 2, 3, 4 per shot
        k1 = use[0]; bx, by, _ = spots[k1]; bdx, bdy = dirs[k1]
        pos = {i: spots[i][:2] for i in range(10)}; pos[0], pos[k1] = (bx, by), spots[0][:2]; R.place(pos)
        counts = [R.bells(float(np.degrees(np.arctan2(bdy, bdx)))) for _ in range(BELL_SHOTS)]
        print(f"chester_check: bells per main attack {counts}", flush=True)
        fails["main attack: 1, 2, 3, 4 bells"] = judge_bells(counts)
        R.place({i: spots[i][:2] for i in range(10)})

        # 2. Candy Popper on a destructible wall (fired until the roll gives it)
        x, y, dx, dy = land; wx, wy = x + dx, y + dy; cx, cy = CC.centre(x - 3 * dx, y - 3 * dy); ax, ay = CC.centre(wx, wy)
        R.place({0: (cx, cy)}); before = int(R.tiles()[wy, wx]); wall_seq = []
        for _ in range(WALL_TRIES):
            objs0 = R.objects(0); inst.setup(super_fill=[0]); R.step(ticks=1)
            R.step({0: (-1, 2, float(np.degrees(np.arctan2(ay - cy, ax - cx))), min(1.0, np.hypot(ax - cx, ay - cy) / jrange))}, 1)
            names = set()
            for _ in range(25): R.step(); names |= {v[0] for i, v in R.objects(0).items() if i not in objs0}
            wall_seq.append(kind_of(names, False) or "?")
            if "popper" in wall_seq: break
            R.place({0: (cx, cy)})
        after = int(R.tiles()[wy, wx])
        print(f"chester_check: supers at the wall tile ({wx},{wy}) {wall_seq}: tile {before} -> {after}, objects {sorted(names)}", flush=True)
        fails["Candy Popper breaks a wall"] = judge_wall(before, after, blocks, names)

        # 3. + 4. the roll and each kind's effect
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
    finally:
        inst.close()
    bad = 0
    for k, v in fails.items():
        print(("FAIL " if v else "ok   ") + k + ("" if not v else ": " + "; ".join(v))); bad += bool(v)
    print("chester_check: %d of %d scenes ok" % (len(fails) - bad, len(fails)))
    sys.exit(1 if bad else 0)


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
