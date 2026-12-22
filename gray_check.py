"""Live check of Gray's Dimensional Doors (DoorMan, bsrl-sim #113; engine/native/loader/superfix_moves.c portal_tick).
One boot, two battles on super_audit.MAP (storm off, every native AI off, teams of two: 0+5, 1+6, ...): Gray (player 0),
his teammate (5) and a Shelly enemy (1), on a spot with a clear corridor both ways along one direction:
  1. the cast drops two doors (Portal items, type 49, owned by him), one at his feet and one about DOOR_D ahead, and moves
     him to the far door at once; his teammate standing at his feet is not moved (fandom: "upon creating the teleporters,
     Gray instantly teleports to the other teleporter"; 28/02/23 "no longer teleports his allies instantly");
  2. first use: the teammate, put on the near door 1 s after the cast, goes through only FIRST ticks after the cast (the
     cast is a use: the 1 s the door stays on, the 3 s cooldown, then 1 s standing: "allies must wait 5 seconds");
  3. open window: Gray, put on the near door 10 ticks after the teammate's pass, goes through at once (an active door
     stays on for 1 s after a use);
  4. cooldown: the teammate, put on the near door 30 ticks after its pass, goes through only OPEN + COOL + STAND ticks
     after that pass (the door turns off 1 s after the use, 3 s cooldown, 1 s standing);
  5. an enemy standing on a door for STAND ticks turns it on (it is not moved); the teammate then goes through at once;
  6. a second battle with his star power New Perspective (DoorMan_unique_2, portal_healing, starfx.c starfx_portal; text
     TID_SPEC_ABI_DOORMAN_2_DESC "When Gray or his Allies use Doors, they recover <VALUE1>% of their max hit points"):
     hurt by a point-blank shell, his cast heals him by Value1 % of his max hp; his hurt teammate's pass heals it the same.
The door times are fandom's (1 s standing, 1 s on after a use, 3 s cooldown, 5 s first use), no game table has them:
STAND / OPEN / COOL are the host's [?] numbers (superfix_moves.c PORTAL_*).
python -m gray_check            python -m gray_check --check   (no host: the judging rules)"""
import numpy as np
import super_audit as SA
import check_scene as CS

TILE = SA.TILE
PORTAL = 49           # Portal's item type (ItemData +0x54 == 0x31)
DOOR_D = 2000         # the far door this far ahead (DoorManUlti CastingRange 20 x 100: the doors go to max range)
TRIG = 300            # Portal TriggerRangeSubTiles 3 x 100 (+ the character's radius)
STAND, OPEN, COOL = 20, 20, 60   # [?] fandom only: 1 s standing, 1 s on after a use, 3 s cooldown (superfix_moves.c PORTAL_*)
FIRST = OPEN + COOL + STAND      # the first use after the cast (fandom: "allies must wait 5 seconds")
TOLT = 4              # ticks of slack on a pass time (placements land inside the next tick)
NOW = 3               # "at once": a pass within this many ticks of stepping on
JUMP = 1000           # a move this long between two ticks is a pass through the doors
TOL = 0.1             # a heal within 10 % of its number (regeneration)
HEAL_CARD = "DoorMan_unique_2"   # New Perspective: Value1 20 (% of max hp, read from cards.csv at run time)
NAMES = ["DoorMan", "ShotgunGirl"] + [SA.FILLER] * 8
MATE, ENEMY = 5, 1
SEED = 93700500       # the first battle's seed (+ --seed); scene 6's battle SEED + 1
HALF = 1200           # his start this far back from the lane spot (find_spots' corridor runs 2400 u each way)
CAST_WATCH = 20       # ticks watched after the cast
SHELL_TICKS = 10      # 6: ticks after the shell at Gray before the cast
MATE_SIDE = 150       # 1: the teammate this far beside Gray, at his feet
ENEMY_SIDE = 450      # 6: the enemy this far beside his start, off the near door (300 u + radius)
LEAD = 6              # a placement planned at least this many ticks ahead
WAIT = 30             # ticks watched past an expected pass
OFF = 700             # 2-3: off the door: this far behind his start
ON_AT = 20            # 2: the teammate on the near door 1 s after the cast
GRAY_ON, MATE_ON = 10, 30   # 3-4: ticks after the teammate's pass Gray (inside the open second) and then it step on
MATE_LEAD = 26        # 4: the teammate's placement this far ahead (after Gray's)
GRAY_SIDE = 300       # 3: Gray off the door also this far across the lane (not on the teammate)
ENEMY_ON, MATE_AFTER = 10, 10   # 5: the enemy on the door 10 ticks after the cooldown, the teammate 10 after its STAND
SHELL_AT = 11         # 6: ticks after the teammate steps on the door before the shell at it
PASS_WAIT = 20        # 6: ticks past its first use watched for the teammate's pass


lane = CS.lane   # (spot index, direction) of the first spot with a clear corridor both ways along one direction


def pass_tick(tr, i, dest, t0=None):
    """the first tick (at or after t0) at which player i arrived at the door dest from JUMP+ u away (the sample before);
    None: never"""
    for (ta, pa), (tb, pb) in zip(tr, tr[1:]):
        if (t0 is None or tb >= t0) and np.hypot(pb[i][0] - pa[i][0], pb[i][1] - pa[i][1]) > JUMP \
                and np.hypot(pb[i][0] - dest[0], pb[i][1] - dest[1]) <= TRIG + 100: return tb
    return None


def judge_cast(doors, gray, mate0, mate1):
    """scene 1: the two new doors [(x, y)] (near first), Gray's spot after the cast, the teammate's before / after"""
    if len(doors) != 2: return [f"{len(doors)} new doors (want 2): the cast did not happen"]
    bad = []
    far = doors[1]; d = np.hypot(far[0] - doors[0][0], far[1] - doors[0][1])
    if d < DOOR_D - 2 * TRIG: bad.append(f"the doors are {d:.0f} u apart (want ~{DOOR_D})")
    g = np.hypot(gray[0] - far[0], gray[1] - far[1])
    if g > TRIG: bad.append(f"Gray is {g:.0f} u from the far door after the cast (want at it)")
    m = np.hypot(mate1[0] - mate0[0], mate1[1] - mate0[1])
    if m > 200: bad.append(f"the teammate at his feet moved {m:.0f} u at the cast (want not moved)")
    return bad


def judge_at(what, t, want, tol=TOLT):
    """a pass at tick t (None: never) counted from the scene's own zero, want ticks (+- tol)"""
    if t is None: return [f"{what}: no pass seen (want at +{want})"]
    return [] if abs(t - want) <= tol else [f"{what}: passed at +{t} (want +{want})"]


def judge_enemy(moved, t):
    """scene 5: whether the enemy on the door was moved, when the teammate passed after stepping on (None: never)"""
    bad = ["the enemy went through the door"] if moved else []
    return bad + judge_at("teammate after the enemy turned the door on", t, 0, NOW)


def judge_heal(rise, missing, mx, pct):
    """scene 6: the HP rise at the pass, the HP missing before it, max hp, the card's percent"""
    if missing < 200: return [f"only {missing} HP missing: the scene is void"]
    exp = min(mx * pct // 100, missing)
    return [] if abs(rise - exp) <= TOL * exp else [f"HP rise {rise} (want {exp}: {pct} % of {mx}, capped at the {missing} missing)"]


def heal_pct():
    """New Perspective's Value1 (% of max hp) from cards.csv"""
    from nbpc import diversity as D
    return int(next(r for r in D._rows("cards.csv") if r["Name"] == HEAL_CARD)["Value"])


class Run(CS.Scene):
    """check_scene.Scene stepping one tick at a time by default, the last tick kept (self.tick), placements on the way"""
    def step(self, acts=None, ticks=1):
        r = super().step(acts, ticks); self.tick = int(r.tick)
        return r

    def put(self, pos):
        """move a few players inside the scene (applied in the next tick)"""
        self.inst.setup(positions={i: (int(x), int(y)) for i, (x, y) in pos.items()})

    def sample(self, r):
        return int(r.tick), {i: (int(r.pl[i].x), int(r.pl[i].y), int(r.pl[i].hp)) for i in range(10)}

    def _due(self, todo):
        """make the placements due by the next tick (todo: sorted [(tick, {player: (x, y)})], consumed)"""
        while todo and todo[0][0] <= self.tick + 1: self.put(todo.pop(0)[1])

    def watch(self, n, acts=None, at=None):
        """n ticks one by one -> [(tick, {i: (x, y, hp)})]; at: {tick: {player: (x, y)}} placements on the way (one due
        already is made in the next tick)"""
        tr, todo = [], sorted((at or {}).items())
        for k in range(n):
            self._due(todo)
            r = self.step(acts if k == 0 else None); tr.append(self.sample(r))
        return tr

    def until(self, i, dest, t0, n, at=None):
        """watch (as watch) up to n ticks, 2 ticks past player i's pass to dest at or after tick t0"""
        tr, todo = [], sorted((at or {}).items())
        for k in range(n):
            self._due(todo)
            tr.append(self.sample(self.step()))
            p = pass_tick(tr[-4:], i, dest, t0)
            if p is not None and tr[-1][0] >= p + 2: break
        return tr

    def doors(self, owner=0):
        """[(id, x, y)] of the Portal items of `owner`"""
        st = SA.parse_state(self.inst.state_bytes())
        return [] if st is None else [(int(x[0]), int(x[3]), int(x[4])) for x in st["it"] if int(x[6]) == PORTAL and int(x[2]) == owner]


class Lane:
    """Gray's start A HALF u back from the lane spot (the corridor runs 2400 u each way); at(d, s): d along the lane, s across"""
    def __init__(self, spots):
        k, (dx, dy) = lane(spots)
        self.home = CS.swap_home(spots, k)
        cx, cy = spots[k][:2]; self.ax, self.ay = cx - dx * HALF, cy - dy * HALF
        self.dx, self.dy = dx, dy
        self.fwd = float(np.degrees(np.arctan2(dy, dx)))

    def at(self, d, s=0):
        return (self.ax + self.dx * d - self.dy * s, self.ay + self.dy * d + self.dx * s)


def cast(R, L, scene, hurt=None):
    """place the scene (hurt: {player: shooter} point-blank shells first), fill, cast -> (cast tick, doors near / far,
    trace from the tick before the cast)"""
    r = R.place(scene); before = {d[0] for d in R.doors()}
    for who, by in (hurt or {}).items():
        aim = float(np.degrees(np.arctan2(scene[who][1] - scene[by][1], scene[who][0] - scene[by][0])))
        R.step({by: CS.act(CS.ATTACK, aim, 1.0)}); R.watch(SHELL_TICKS)
    R.fill_super()
    tr = [R.sample(R.step())]; tr += R.watch(CAST_WATCH, {0: CS.act(CS.SUPER, L.fwd, 1.0)})
    new = [d for d in R.doors() if d[0] not in before]
    tc = next((t for t, s in tr if np.hypot(s[0][0] - L.ax, s[0][1] - L.ay) > JUMP), None)
    near = sorted(new, key=lambda d: np.hypot(d[1] - L.ax, d[2] - L.ay))
    return tc, [(x, y) for _, x, y in near], tr


def first_use(R, L, near, far, zc, now):
    """scene 2: the teammate off the door, then on it 1 s after the cast (tick zc) -> (problems, its pass tick, trace)"""
    ton = max(zc + ON_AT, now + LEAD)
    tr2 = R.until(MATE, far, ton, zc + FIRST + WAIT - now, {now + 1: {MATE: L.at(-OFF)}, ton: {MATE: near}})
    t1 = pass_tick(tr2, MATE, far, ton)
    print(f"gray_check: first use: teammate on the near door at +{ton - zc}, passed at +{t1 - zc if t1 else None}", flush=True)
    return judge_at("teammate's first pass", t1 - zc if t1 else None, FIRST), t1, tr2


def window_cooldown(R, L, near, far, t1, now):
    """scenes 3-4: Gray on the near door inside the open second after the teammate's pass at t1, the teammate on it after
    -> (scene 3's problems, scene 4's, the teammate's pass tick, trace)"""
    tgo, tmo = max(t1 + GRAY_ON, now + LEAD), max(t1 + MATE_ON, now + MATE_LEAD)
    tr3 = R.until(MATE, far, tmo, tmo + OPEN + COOL + STAND + WAIT - now,
                  {now + 1: {0: L.at(-OFF, GRAY_SIDE)}, tgo: {0: near}, tmo: {MATE: near}})
    tg = pass_tick(tr3, 0, far, tgo); t2 = pass_tick(tr3, MATE, far, tmo)
    print(f"gray_check: Gray on the near door at +{tgo - t1} after the teammate's pass: passed at +{tg - t1 if tg else None}; "
          f"teammate on it at +{tmo - t1}: passed at +{t2 - t1 if t2 else None}", flush=True)
    return (judge_at("Gray in the window", tg - tgo if tg else None, 0, NOW),
            judge_at("teammate after the cooldown", t2 - t1 if t2 else None, OPEN + COOL + STAND), t2, tr3)


def enemy_on(R, near, far, t2, now):
    """scene 5: an enemy on the door (after the teammate's pass at t2 and the cooldown) turns it on"""
    te = max(t2 + OPEN + COOL + ENEMY_ON, now + 1); tm = te + STAND + MATE_AFTER
    tr4 = R.until(MATE, far, tm, tm + WAIT - now, {te: {ENEMY: near}, tm: {MATE: near}})
    em = pass_tick(tr4, ENEMY, far) is not None
    t3 = pass_tick(tr4, MATE, far, tm)
    print(f"gray_check: enemy on the near door at +{te - t2} after the teammate's pass (moved: {em}), teammate on it "
          f"{tm - te} ticks later: passed {t3 - tm if t3 else None} ticks after stepping on", flush=True)
    return judge_enemy(em, t3 - tm if t3 else None)


def doors_scenes(R, L, fails):
    """scenes 1-5: one cast, the doors' uses (into fails)"""
    scene = {**L.home, 0: L.at(0), MATE: L.at(0, MATE_SIDE)}
    tc, doors, tr = cast(R, L, scene)
    tc0 = tr[1][0]   # the tick the cast was sent
    g = tr[-1][1][0]; m0 = tr[0][1][MATE]; m1 = tr[-1][1][MATE]
    print(f"gray_check: cast: new doors {doors}; Gray {int(L.ax)},{int(L.ay)} -> {g[:2]} (moved at tick "
          f"{tc - tc0 if tc else None} after the press); teammate {m0[:2]} -> {m1[:2]}", flush=True)
    fails["cast: Gray moved to the far door, the teammate at his feet not"] = judge_cast(doors, g[:2], m0[:2], m1[:2])
    if len(doors) != 2: return
    near, far = doors
    zc = tc if tc else tr[-1][0]   # the cast's own tick (when Gray did not move: the end of the trace)
    fails["first use: the teammate waits FIRST ticks after the cast"], t1, tr2 = first_use(R, L, near, far, zc, tr[-1][0])
    if not t1: return
    w, c, t2, tr3 = window_cooldown(R, L, near, far, t1, tr2[-1][0])
    fails["open window: Gray goes through at once inside 1 s of a pass"] = w
    fails["cooldown: the next pass 1 s + 3 s + 1 s after a use"] = c
    if t2:
        fails["an enemy turns a door on (not moved); the teammate then goes at once"] = enemy_on(R, near, far, t2, tr3[-1][0])


def new_perspective(R, L, pct, fails):
    """scene 6 (its own battle): the cast heals the hurt Gray, a pass heals his hurt teammate (into fails)"""
    scene = {**L.home, 0: L.at(0), ENEMY: L.at(0, ENEMY_SIDE)}   # off the near door (300 u + radius)
    tc, doors, tr = cast(R, L, scene, hurt={0: ENEMY})
    hp = [s[0][2] for _, s in tr]; mx = int(R.step().pl[0].max_hp)
    rise = max([hp[j + 1] - hp[j] for j in range(len(hp) - 1)] or [0])
    print(f"gray_check: New Perspective: Gray HP {hp[0]}/{mx} before the cast, moved at {tc}, biggest HP rise {rise} "
          f"(card {pct} %), after {hp[-1]}", flush=True)
    fails["New Perspective: the cast heals Gray"] = judge_heal(rise, mx - hp[0], mx, pct) if tc else ["Gray did not move at the cast: void"]
    if len(doors) != 2: return
    near, far = doors
    aim = float(np.degrees(np.arctan2(near[1] - scene[ENEMY][1], near[0] - scene[ENEMY][0])))
    tr5 = [R.sample(R.step())]; R.put({MATE: near}); tp0 = R.tick + 1
    tr5 += R.watch(SHELL_AT); tr5 += R.watch(1, {ENEMY: CS.act(CS.ATTACK, aim, 1.0)}); tr5 += R.until(MATE, far, tp0, FIRST + PASS_WAIT)
    tp = pass_tick(tr5, MATE, far, tp0); mxm = int(R.step().pl[MATE].max_hp)
    hb = next((s[MATE][2] for t, s in reversed(tr5) if tp and t < tp), tr5[-1][1][MATE][2])
    ha = next((s[MATE][2] for t, s in tr5 if tp and t >= tp), hb)
    print(f"gray_check: New Perspective: teammate HP {hb}/{mxm} before its pass ({tp - tp0 if tp else None} ticks after "
          f"stepping on), {ha} after", flush=True)
    fails["New Perspective: a pass heals the teammate"] = judge_heal(ha - hb, mxm - hb, mxm, pct) if tp else ["the teammate never passed: void"]


def main():
    a = CS.args(__doc__)
    if a.check: return _check()
    spots = SA.find_spots(SA.MAP)
    inst, secs = CS.boot("gray", a.host_args)
    print("gray_check: host ready in %.0f s" % secs, flush=True)
    fails = {}
    try:
        L = Lane(spots)
        div = CS.new_battle(inst, SEED + a.seed, NAMES)   # 1-5: one battle, one cast
        R = Run(inst); R.step(ticks=10); R.place(L.home)
        doors_scenes(R, L, fails)

        # 6. New Perspective (second battle): the cast heals Gray, a pass heals his teammate
        from gear_check import card_id
        pct = heal_pct(); div["star"] = {0: card_id(HEAL_CARD)}
        CS.reset(inst, SEED + 1 + a.seed, div)
        R = Run(inst); R.step(ticks=10); R.place(L.home)
        new_perspective(R, L, pct, fails)
    finally:
        inst.close()
    CS.report(fails, "gray_check")


def _check():
    tr = [(10, {0: (0, 0)}), (11, {0: (50, 0)}), (12, {0: (2050, 0)}), (13, {0: (2050, 0)})]
    assert pass_tick(tr, 0, (2000, 0)) == 12 and pass_tick(tr, 0, (2000, 0), 13) is None and pass_tick(tr, 0, (0, 0)) is None
    d = [(0, 0), (2000, 0)]
    assert judge_cast(d, (1990, 40), (0, 150), (0, 150)) == [] and len(judge_cast(d, (0, 0), (0, 150), (0, 150))) == 1
    assert len(judge_cast(d, (2000, 0), (0, 150), (2000, 0))) == 1 and judge_cast([d[0]], (0, 0), (0, 0), (0, 0))
    assert len(judge_cast([(0, 0), (500, 0)], (500, 0), (0, 0), (0, 0))) == 1
    assert judge_at("x", FIRST + 2, FIRST) == [] and len(judge_at("x", 20, FIRST)) == 1 and judge_at("x", None, FIRST)
    assert judge_enemy(False, 1) == [] and len(judge_enemy(True, 1)) == 1 and len(judge_enemy(False, STAND)) == 1
    assert judge_heal(1360, 3000, 6800, 20) == [] and judge_heal(500, 500, 6800, 20) == [] and len(judge_heal(0, 3000, 6800, 20)) == 1
    assert judge_heal(0, 100, 6800, 20) and len(judge_heal(2000, 3000, 6800, 20)) == 1
    try: assert heal_pct() == 20
    except (OSError, KeyError, StopIteration): print("gray_check: no game tables, the heal percent is not checked")
    assert DOOR_D <= 3600 and FIRST == 100 and NOW < STAND
    sp = [(0, 0, [(1, 0), (0, 1)]), (0, 0, [(0, 1), (-1, 0), (0, -1)])]
    assert lane(sp) == (1, (0, 1))
    print("gray_check ok: judging (cast move, first use, window, cooldown, enemy, heal), pass detection")


if __name__ == "__main__":
    main()
