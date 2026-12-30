"""Live check of Nani's Peep (Controller, bsrl-sim #113; engine/native/loader/hyper.c on_travel's guided steer, env.c
guided_flying / env_steer_dir, starfx.c shield_while_ulti). One boot, two battles on super_audit.MAP (storm off, every native
AI off), Nani (player 0) in the open band along the map's top edge (tile row 2, no wall on it), Shelly targets:
  1. straight: Peep launched east with no joystick keeps his heading;
  2. steered: the same launch with the joystick south-east turns him to that heading (TID_CONTROLLER_ULTI_DESC "can steer
     him remotely"), not before SteerIgnoreTicks and by at most SteerStrength degrees a tick (projectiles_logic
     ControllerUltiProjectile), while Nani, sending that joystick, stands (her super's skill has no CanMoveAtSameTime);
     once Peep is gone the same joystick walks her;
  3. a Shelly's point-blank shell hurts Nani as much while Peep flies as before (no star power);
  4. a Shelly off the straight line, on the steered path: the straight Peep leaves her untouched;
  5. the steered Peep hits her (explodes on contact: ControllerUlti Damage 1800 x2 power level);
  6. a second battle with her star power Tempered Steel (Controller_unique_2, shield_while_ulti, Value 80; text
     TID_SPEC_ABI_CONTROLLER_2_DESC "Nani takes <VALUE1>% less damage while her Super is active"): the shell takes Value %
     less while Peep flies, the full damage before.
python -m checks.nani_check            python -m checks.nani_check --check   (no host: the judging rules)"""
import numpy as np
from checks import super_audit as SA
from checks import check_scene as CS

TILE = SA.TILE
NAMES = ["Controller", "ShotgunGirl"] + [SA.FILLER] * 8
TARGET = 1            # the Shelly of scenes 3-6
SEED = 93800000       # the first battle's seed (+ --seed); scene 6's battle SEED + 1
START = (3.5 * TILE, 2.5 * TILE)   # Nani: tile (3, 2) of the open band along the top edge (rows 0-5, row 2 has no wall)
SHOOTER_D = 300       # 3 and 6: the Shelly this far west of Nani (point-blank: every pellet hits)
FAR_Y = 2400          # the idle fillers stand on find_spots spots below this (out of Peep's band)
AIM = 0.0             # Peep goes east along row 2
JOY = 2               # move_dir 2 = 45 degrees south-east (22.5 degree steps, y down)
WANT = 45.0           # the heading the joystick asks for
TOL_H = 5.0           # degrees of slack on a heading (positions are whole units)
STRAIGHT_H = 3.0      # a straight Peep stays within this of the aim
TURN_SLACK = 2.0      # degrees a tick over SteerStrength (rounding of whole-unit positions)
IGNORE_SLACK = 2      # ticks: the turn starts no earlier than SteerIgnoreTicks less this (the launch lands inside a step)
STAND_R = 60          # Nani moves less than this while Peep flies
WALK_MIN = 300        # and more than this in WALK ticks once he is gone
WALK = 20
WATCH = 220           # ticks a Peep is followed at most (SteerLifeTime 200 and slack)
SIDE_MIN = 450        # the scene 4/5 target stands this far off the straight line (Peep radius 150 + hers 120, with room)
MIN_HIT = 3000        # Peep's 3600 at power 11, less a tick or two of regeneration
TOL_R = 0.1           # a damage ratio within this of its number
SHELL_WATCH = 10      # ticks after a shell


def table(csv, name):
    """one row of a game table by Name"""
    from nbpc import diversity as D
    return next(r for r in D._rows(csv) if r.get("Name") == name)


def peep_numbers():
    """(SteerStrength degrees a tick, SteerIgnoreTicks) of ControllerUltiProjectile"""
    r = table("projectiles_logic.csv", "ControllerUltiProjectile")
    return int(r["SteerStrength"]), int(r["SteerIgnoreTicks"])


def headings(path):
    """[degrees] of each tick's move along a path [(x, y)] (one point a tick)"""
    return [float(np.degrees(np.arctan2(b[1] - a[1], b[0] - a[0]))) for a, b in zip(path, path[1:])]


def judge_straight(hs):
    """1: Peep's headings a tick (launched at AIM, no joystick) -> [problems]"""
    if len(hs) < 8: return [f"Peep flew {len(hs)} ticks (want >= 8)"]
    off = max(abs(h - AIM) for h in hs)
    return [f"heading strayed {off:.1f} degrees from the aim (no joystick)"] if off > STRAIGHT_H else []


def judge_steer(hs, str_, ignore, stood, walked):
    """2: Peep's headings a tick from his launch (joystick JOY), SteerStrength, SteerIgnoreTicks, how far Nani moved while he
    flew and in WALK ticks after -> [problems]"""
    bad = []
    if len(hs) < ignore + 12: return [f"Peep flew {len(hs)} ticks (want >= {ignore + 12})"]
    first = next((t for t, h in enumerate(hs) if abs(h - AIM) > STRAIGHT_H), None)
    if first is None: bad.append("Peep never turned")
    elif first < ignore - IGNORE_SLACK: bad.append(f"the turn started {first} ticks after the launch (SteerIgnoreTicks {ignore})")
    fast = max(abs(b - a) for a, b in zip(hs, hs[1:]))
    if fast > str_ + TURN_SLACK: bad.append(f"turned {fast:.1f} degrees in a tick (SteerStrength {str_})")
    if abs(hs[-1] - WANT) > TOL_H: bad.append(f"ended at heading {hs[-1]:.1f} (the joystick asks {WANT:.0f})")
    if stood >= STAND_R: bad.append(f"Nani moved {stood:.0f} u while Peep flew (she stands)")
    if walked <= WALK_MIN: bad.append(f"Nani moved {walked:.0f} u in {WALK} ticks after Peep (the joystick walks her again)")
    return bad


def judge_target(loss, side, hit):
    """4 (hit False) / 5 (hit True): the target's HP loss, her distance off the straight line -> [problems]"""
    bad = [] if side >= SIDE_MIN else [f"the target stood {side:.0f} u off the line (want >= {SIDE_MIN}): void"]
    if hit and loss < MIN_HIT: bad.append(f"the steered Peep took {loss} HP (want >= {MIN_HIT})")
    if not hit and loss > 0: bad.append(f"the straight Peep took {loss} HP (it flies past)")
    return bad


def judge_shield(base, flying, pct):
    """3 (pct 0) / 6: Nani's HP loss from one shell before Peep and while he flies, the card's percent -> [problems]"""
    if base <= 0: return ["the shell before Peep did nothing: void"]
    r, want = flying / base, (100 - pct) / 100
    return [] if abs(r - want) <= TOL_R else [f"the shell took {flying} while Peep flew, {base} before (ratio {r:.2f}, want {want:.2f})"]


def shield_pct():
    """Tempered Steel's Value (% less damage) from cards.csv"""
    return int(table("cards.csv", "Controller_unique_2")["Value"])


class Run(CS.Scene):
    def peep(self, joy, watch=WATCH, target=None):
        """cast Nani's super east, then send joystick joy (-1 none) a tick at a time until Peep is gone or finished (his
        object can stay a few ticks after) -> (Peep's path, Nani's path while he flew, {target: lowest HP} when a target is
        given)"""
        self.cast(0, AIM, 1.0)
        path, me, low = [], [], {}
        for _ in range(watch):
            r = self.step({0: CS.act(CS.NONE, AIM, 0, joy)}, 1)
            st = SA.parse_state(self.inst.state_bytes())
            pj = [p for p in st["pj"] if int(p[2]) == 0]
            me.append((r.pl[0].x, r.pl[0].y))
            if target is not None: low[target] = min(low.get(target, 1 << 30), r.pl[target].hp)
            if not pj:
                if path: break
                continue
            xy = (int(pj[0][3]), int(pj[0][4]))
            if int(pj[0][12]) or (path and xy == path[-1]):   # finished (proj +0x90), or still: the flight is over
                me.pop(); break
            path.append(xy)
        for _ in range(8):   # the explosion's area lands a tick or two after Peep is gone
            r = self.step(ticks=1)
            if target is not None: low[target] = min(low[target], r.pl[target].hp)
        return path, me, low

    def walk(self, joy, ticks):
        """Nani walks with joystick joy for ticks -> how far she went"""
        r = self.step(ticks=1); x0, y0 = r.pl[0].x, r.pl[0].y
        for _ in range(ticks): r = self.step({0: CS.act(CS.NONE, AIM, 0, joy)}, 1)
        return float(np.hypot(r.pl[0].x - x0, r.pl[0].y - y0))

    def shell(self, s, v):
        """player s fires one shell at player v -> v's HP loss (lowest HP over SHELL_WATCH ticks)"""
        r = self.step(ticks=1); hp0 = r.pl[v].hp
        aim = CS.aim_of(r.pl[v].x - r.pl[s].x, r.pl[v].y - r.pl[s].y)
        r = self.step({s: CS.act(CS.ATTACK, aim)}, 1); low = r.pl[v].hp
        for _ in range(SHELL_WATCH): r = self.step(ticks=1); low = min(low, r.pl[v].hp)
        return hp0 - low


def home(spots):
    """Nani at START, every other player on a find_spots spot below FAR_Y (out of Peep's band)"""
    far = [s for s in spots if s[1] > FAR_Y]
    if not far: raise RuntimeError(f"no spot below y {FAR_Y}")
    # more players than such spots: the rest 2 tiles along a spot's clear corridor
    at = [s[:2] for s in far] + [(x + 2 * TILE * d[0][0], y + 2 * TILE * d[0][1]) for x, y, d in far]
    if len(at) < CS.PLAYERS - 1: raise RuntimeError(f"only {len(far)} spots below y {FAR_Y}")
    pos = {i + 1: at[i] for i in range(CS.PLAYERS - 1)}; pos[0] = START
    return pos


def flight(R, pos, joy, name, str_, ignore):
    """1 / 2: Peep's flight with joystick joy -> (problems, his path)"""
    R.place(pos)
    path, me, _ = R.peep(joy)
    hs = headings(path)
    stood = max(float(np.hypot(x - START[0], y - START[1])) for x, y in me)
    print(f"nani_check: {name}: Peep {len(path)} ticks, {path[:1]} -> {path[-1:]}, headings "
          f"{[round(h) for h in hs[::3]]}, Nani moved {stood:.0f} u", flush=True)
    if joy < 0: return judge_straight(hs), path
    walked = R.walk(joy, WALK)
    print(f"nani_check: {name}: after Peep the joystick walks Nani {walked:.0f} u in {WALK} ticks", flush=True)
    return judge_steer(hs, str_, ignore, stood, walked), path


def target_spot(path):
    """a point of the steered path SIDE_MIN or more off the straight line (y of the start), a few ticks before its end"""
    far = [p for p in path[:-3] if abs(p[1] - START[1]) >= SIDE_MIN]
    return far[0] if far else path[-4]


def strike(R, pos, joy, spot, name):
    """4 / 5: the target at spot, Peep with joystick joy -> [problems]"""
    p = dict(pos); p[TARGET] = spot
    r = R.place(p); hp0 = r.pl[TARGET].hp
    path, _, low = R.peep(joy, target=TARGET)
    loss = hp0 - low[TARGET]; side = abs(spot[1] - START[1])
    print(f"nani_check: {name}: target at {spot} ({side:.0f} u off the line), HP {hp0} -> {low[TARGET]} (lowest), Peep "
          f"{len(path)} ticks, ended {path[-1:]}", flush=True)
    return judge_target(loss, side, joy >= 0)


def shield(R, pos, pct, name):
    """3 / 6: a shell before Peep, then one while he flies (no joystick) -> [problems]"""
    p = dict(pos); p[TARGET] = (START[0] - SHOOTER_D, START[1])
    R.place(p); R.step(ticks=10)
    base = R.shell(TARGET, 0)
    R.place(p); R.cast(0, AIM, 1.0)
    for _ in range(3): R.step(ticks=1)
    st = SA.parse_state(R.inst.state_bytes()); flying_now = any(int(q[2]) == 0 for q in st["pj"])
    flying = R.shell(TARGET, 0)
    for _ in range(WATCH):   # Peep flies on to the map's edge: the next scene starts without him
        if not any(int(q[2]) == 0 for q in SA.parse_state(R.inst.state_bytes())["pj"]): break
        R.step(ticks=2)
    print(f"nani_check: {name}: shell before Peep {base}, while he flies {flying} (Peep in flight at the shot: "
          f"{flying_now}), card {pct} %", flush=True)
    bad = judge_shield(base, flying, pct)
    return bad if flying_now else bad + ["Peep was not in flight at the shot: void"]


def main():
    a = CS.parser(__doc__).parse_args()
    if a.check: return _check()
    spots = SA.find_spots(SA.MAP); pos = home(spots); str_, ignore = peep_numbers(); pct = shield_pct()
    inst, secs = CS.boot("nani", a.host_args)
    print("nani_check: host ready in %.0f s" % secs, flush=True)
    fails = {}
    try:
        dv = CS.div(NAMES)
        R = CS.battle(inst, SEED + a.seed, dv, Run)
        fails["no joystick: Peep flies straight"], _ = flight(R, pos, CS.STAND, "straight", str_, ignore)
        fails["joystick: Peep turns to it, Nani stands"], path = flight(R, pos, JOY, "steered", str_, ignore)
        spot = target_spot(path) if len(path) > 4 else (START[0] + 2000, START[1] + SIDE_MIN)
        fails["no star power: full damage while Peep flies"] = shield(R, pos, 0, "no card")   # before Peep's knockback hits her
        fails["target off the line: the straight Peep misses"] = strike(R, pos, CS.STAND, spot, "straight past a target")
        fails["target off the line: the steered Peep hits"] = strike(R, pos, JOY, spot, "steered into a target")
        from checks.gear_check import card_id
        dv = dict(dv); dv["star"] = {0: card_id("Controller_unique_2")}
        R = CS.battle(inst, SEED + 1 + a.seed, dv, Run)
        fails["Tempered Steel: less damage while Peep flies"] = shield(R, pos, pct, "Tempered Steel")
    finally:
        inst.close()
    CS.report(fails, "nani_check")


def _check():
    st = [0.0] * 30
    assert judge_straight(st) == [] and len(judge_straight([0.0, 5.0] * 6)) == 1 and len(judge_straight([0.0])) == 1
    turn = [0.0] * 10 + [7.0 * k for k in range(1, 7)] + [45.0] * 8
    assert judge_steer(turn, 7, 10, 10.0, 600.0) == []
    assert len(judge_steer(st, 7, 10, 10.0, 600.0)) == 2                   # never turned, wrong end heading
    assert len(judge_steer([0.0, 45.0] + [45.0] * 22, 7, 10, 10.0, 600.0)) == 2   # too early, too fast
    assert len(judge_steer(turn, 7, 10, 700.0, 0.0)) == 2                 # Nani walked, then did not
    assert judge_target(3600, 600, True) == [] and judge_target(0, 600, False) == []
    assert len(judge_target(0, 600, True)) == 1 and len(judge_target(3600, 600, False)) == 1 and len(judge_target(0, 100, False)) == 1
    assert judge_shield(1000, 1000, 0) == [] and judge_shield(1000, 200, 80) == [] and len(judge_shield(1000, 1000, 80)) == 1
    assert len(judge_shield(0, 0, 80)) == 1
    hs = headings([(0, 0), (125, 0), (125 + 88, 88)])
    assert abs(hs[0]) < 1e-9 and abs(hs[1] - 45) < 1
    assert int(START[1] // TILE) == 2 and SIDE_MIN > 150 + 120
    print("nani_check ok: judging (straight, steer, target, shield), headings")


if __name__ == "__main__":
    main()
