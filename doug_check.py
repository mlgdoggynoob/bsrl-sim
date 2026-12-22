"""Live check of Doug (Reviver, bsrl-sim #113; env.c life_mark / respawn_tick, hyper.c steer_target, env.c env_area_tick).
One boot, one battle on super_audit.MAP (storm off, every native AI off, teams of two: 0+5, 1+6, ...), Doug (player 0) and
Berry (player 1), two Shelly targets (4, 5) and Doug fillers that hurt and kill with their rings (a Shelly's aimed shot at
300 u mostly missed), on a spot with a clear corridor both ways along one direction:
  1. Snack Attack (ReviverDamageArea, HealAndDamage) on a hurt teammate within its Radius: it heals CustomValue 50 % of the
     area's Damage (RING_HEAL at power 11), and the heal charges Doug's super (characters.csv ChargeUltiFromHealing 120);
  2. the same ring on an enemy: it loses the Damage (RING_DMG) once;
  3. Berry's lob (PainterAreaExplosion, HealAndDamage) on a hurt teammate: the impact heals it (IMPACT_HEAL) before the puddle;
  4. Second Serving (ReviverUltiProjectile, UniqueProperty 14) thrown at a teammate past an enemy beside its path, the
     teammate killed inside the window: it comes back REVIVE_TICKS later where it fell, with full HP (card Reviver_ulti 100 %);
  5. the hot dog thrown at an enemy, the enemy killed inside the window: no revive (the hot dog is for allies);
  6. the hot dog on a teammate killed after the window (CustomUniquePropertyValue 40 ticks): no revive.
python -m doug_check            python -m doug_check --check   (no host: the judging rules)"""
import numpy as np
import super_audit as SA
import check_scene as CS

TILE = SA.TILE
RING_DMG = 2400       # ReviverDamageArea Damage 1200 x2 power level
RING_HEAL = 1200      # its CustomValue 50 % of RING_DMG
IMPACT_HEAL = 660     # PainterAreaExplosion: CustomValue 50 % of the impact's 1320 (PainterWeapon Damage 660 x2)
REVIVE_TICKS = 20     # env.c REVIVE_TICKS (a guess of the host: "after a short delay")
WINDOW = 40           # ReviverUltiProjectile CustomUniquePropertyValue (ticks)
TOL = 0.2             # an HP change within 20 % of its number (regeneration, a pellet more or less)
RING_D = 600          # scenes 1-2: the target this far from Doug (ReviverDamageArea Radius 1000)
LOB_D = 1900          # scene 3: PainterWeapon CastingRange 19 x 100 (the lob lands at full range)
BERRY_BACK = 400      # scene 3: Berry this far behind Doug's spot
DOG_D = 1500          # scenes 4-6: the hot dog's target this far ahead (CastingRange 28 -> 2800)
SIDE = 380            # scene 4: the enemy this far off the hot dog's path (HomeDistance 4 -> 400 u; hit radius ~345)
SHOT_D = 300          # a killer this far from its target (inside the killer's ring, Radius 1000)
LOW = 3500            # scenes 4-6: the target hurt below this first (a Shelly has 7800: one ring from each of two killers)
KILL_AT = 16          # ticks after the throw the shooters fire (the hot dog lands in ~8; the window is 40)
LATE_AT = 90          # scene 6: ticks after the throw the shooters fire (after the window)
NAMES = ["Reviver", "Painter", "Reviver", "Reviver", SA.FILLER, SA.FILLER] + ["Reviver"] * 4
MATE, BMATE = 5, 6    # Doug's and Berry's teammates
ENEMY, VICTIM = 2, 4  # scene 4's enemy beside the path, scene 5's target (enemies of Doug: teams 2+7, 3+8, 4+9)
# the killers (Dougs) of scenes 1, 3, 4, 5, 6: enemies of their targets, at most two rings each per scene
SH1, SH3, SH4, SH5, SH6 = 3, 8, (7, 9), (BMATE, 3), (2, 8)
SEED = 93600300       # the battle's seed (+ --seed)
HALF = 1200           # Doug's spot A this far back from the lane spot (find_spots' corridor runs 2400 u each way)
DOG_RANGE = 2800      # ReviverUlti CastingRange 28 x 100: the throw's super_dist is a share of it
HURT_VOLLEYS = 3      # at most this many volleys to hurt a target below a mark
HURT_SETTLE = 6       # steps after each volley (its pellets land, the HP settles)
HURT_MARGIN = 400     # a teammate hurt this much more than the heal it is to get (regeneration in between)
RELOAD_STEPS = 10     # steps for an attack's ammo to come back
RING_WATCH = 20       # scenes 1-2: ticks watched after the ring
LOB_WATCH = 26        # scene 3: ticks watched after the lob (before the puddle's first tick)


lane = CS.lane   # (spot index, direction) of the first spot with a clear corridor both ways along one direction


def near(v, want): return abs(v - want) <= TOL * want


def rises(hp0, hps):
    """the HP rises in a series of HP readings that started at hp0"""
    return [b - a for a, b in zip([hp0] + hps, hps) if b > a]


def falls(hp0, hps):
    """the HP losses in a series of HP readings that started at hp0"""
    return [a - b for a, b in zip([hp0] + hps, hps) if b < a]


def judge_heal(gain, hurt, charge, want):
    """scenes 1 and 3: [HP gains of the teammate in the watch], it was hurt by > want, Doug's charge change (None: not judged)"""
    if not hurt: return [f"the teammate was not hurt by {want}+ before the attack: the scene is void"]
    bad = [] if any(near(g, want) for g in gain) else [f"no heal of about {want} (HP gains {gain})"]
    if charge is not None and charge <= 0: bad.append(f"the heal did not charge Doug's super (charge change {charge})")
    return bad


def judge_dmg(loss):
    """scene 2: [HP losses of the enemy in the watch]"""
    hits = [d for d in loss if near(d, RING_DMG)]
    return [] if len(hits) == 1 and len(loss) == 1 else [f"HP losses {loss} (want one of about {RING_DMG})"]


def judge_life(out, back, want_revive):
    """scenes 4-6: out = (tick, x, y) it went down or None; back = (tick, hp, max_hp, x, y) it was up again or None"""
    if out is None: return ["the target was not killed: the scene is void"]
    if not want_revive:
        return [f"it came back {back[0] - out[0]} ticks after its death (a revive)"] if back and back[0] - out[0] <= REVIVE_TICKS + 10 else []
    if back is None: return ["it did not come back"]
    bad = []
    if back[0] - out[0] > REVIVE_TICKS + 6: bad.append(f"it came back {back[0] - out[0]} ticks after its death (want ~{REVIVE_TICKS})")
    if back[1] < back[2]: bad.append(f"it came back with {back[1]} of {back[2]} HP (want full)")
    if np.hypot(back[3] - out[1], back[4] - out[2]) > 200: bad.append(f"it came back {np.hypot(back[3] - out[1], back[4] - out[2]):.0f} u from where it fell")
    return bad


def volley(shooters, aim):
    """the main attack of each shooter at its aim (degrees)"""
    return {s: CS.act(CS.ATTACK, aim[s], 1.0) for s in shooters}


class Run(CS.Scene):
    """check_scene.Scene with Doug's scene steps (fury_check and glowy_check use it too)"""
    def hurt(self, i, shooters, aim, below, r):
        """shooters (index -> aim) attack player i until its HP is below `below` (at most HURT_VOLLEYS volleys) -> last response"""
        for _ in range(HURT_VOLLEYS):
            if r.pl[i].hp < below: break
            self.step(volley(shooters, aim), 1)
            for _ in range(HURT_SETTLE): r = self.step()
        return r

    def watch(self, i, n, acts=None):
        """n ticks -> (last response, [(tick, hp of player i, Doug's super charge)]), each read at once"""
        tr = []; k = 0
        while k < n:
            r = self.step(acts); k += 2
            tr.append((r.tick, r.pl[i].hp if r.pl[i].alive else 0, r.pl[0].super_charge))
        return r, tr

    def life(self, i, shooters, aim, fire_at, f0, n=140):
        """shooters fire at player i from tick f0 + fire_at until it is down; then watch -> (out, back) as judge_life takes"""
        out = back = None; r = None; last = None; k = 0
        while k < n:
            r = self.step(volley(shooters, aim) if out is None and r is not None and r.tick >= f0 + fire_at else None)
            k += 2; p = r.pl[i]
            down = (not p.alive) or p.eliminated or p.reserved[3] > 0 or p.hp <= 0
            if out is None and down: out = (int(r.tick), *(last or (p.x, p.y)))
            elif out is not None and not down and back is None: back = (int(r.tick), int(p.hp), int(p.max_hp), int(p.x), int(p.y))
            if not down: last = (int(p.x), int(p.y))
            if back: break
        return r, out, back


class Lane:
    """the scenes' corridor: Doug's spot A HALF u back from the lane spot (the corridor runs 2400 u each way), d along the lane
    and s across it (at)"""
    def __init__(self, spots):
        self.k, (dx, dy) = lane(spots); px, py = -dy, dx   # px, py: across the corridor
        self.home = CS.swap_home(spots, self.k)
        cx, cy = spots[self.k][:2]; self.ax, self.ay = cx - dx * HALF, cy - dy * HALF
        self.dx, self.dy, self.px, self.py = dx, dy, px, py
        self.fwd = float(np.degrees(np.arctan2(dy, dx))); self.back = (self.fwd + 180) % 360
        self.side_aim = {+1: (float(np.degrees(np.arctan2(-py, -px)))), -1: float(np.degrees(np.arctan2(py, px)))}

    def at(self, d, s=0):
        return (self.ax + self.dx * d + self.px * s, self.ay + self.dy * d + self.py * s)


def ring_heal(R, L):
    """scene 1: the ring heals a hurt teammate (and charges Doug's super)"""
    at, home = L.at, L.home
    r = R.place({0: at(0), MATE: at(-RING_D), SH1: at(-RING_D - SHOT_D)})
    r = R.hurt(MATE, [SH1], {SH1: L.fwd}, r.pl[MATE].max_hp - RING_HEAL - HURT_MARGIN, r)
    hurt = r.pl[MATE].max_hp - r.pl[MATE].hp > RING_HEAL; hp1, c1 = int(r.pl[MATE].hp), int(r.pl[0].super_charge)
    R.place({SH1: home[SH1]})
    R.step({0: CS.act(CS.ATTACK, L.fwd)}, 1)
    r, tr = R.watch(MATE, RING_WATCH)
    gain = rises(hp1, [hp for _, hp, _ in tr]); dc = int(tr[-1][2]) - c1
    print(f"doug_check: hurt teammate in the ring (HP {hp1} of {r.pl[MATE].max_hp}): HP gains {gain}, Doug's charge {c1} -> {tr[-1][2]}", flush=True)
    bad = judge_heal(gain, hurt, dc, RING_HEAL)
    R.place({MATE: home[MATE]})
    return bad


def ring_dmg(R, L):
    """scene 2: the ring hurts an enemy once"""
    at, home = L.at, L.home
    r = R.place({0: at(0), ENEMY: at(RING_D)}); hp2 = int(r.pl[ENEMY].hp)
    for _ in range(RELOAD_STEPS): r = R.step()   # the ammo comes back (the first attack used one of three)
    c2 = int(r.pl[0].super_charge)
    R.step({0: CS.act(CS.ATTACK, L.fwd)}, 1)
    r, tr = R.watch(ENEMY, RING_WATCH)
    loss = falls(hp2, [hp for _, hp, _ in tr])
    print(f"doug_check: enemy in the ring: HP losses {loss}, Doug's charge {c2} -> {tr[-1][2]} (not judged)", flush=True)
    bad = judge_dmg(loss)
    R.place({ENEMY: home[ENEMY]})
    return bad


def lob_heal(R, L):
    """scene 3: Berry's impact heals her hurt teammate (before the puddle's first tick, ~30 ticks after the fire)"""
    at, home, dx, dy = L.at, L.home, L.dx, L.dy
    bx, by = at(-BERRY_BACK); tx, ty = bx + dx * LOB_D, by + dy * LOB_D
    r = R.place({1: (bx, by), BMATE: (tx, ty), SH3: (tx + dx * SHOT_D, ty + dy * SHOT_D), 0: home[0]})
    r = R.hurt(BMATE, [SH3], {SH3: L.back}, r.pl[BMATE].max_hp - IMPACT_HEAL - HURT_MARGIN, r)
    hurt = r.pl[BMATE].max_hp - r.pl[BMATE].hp > IMPACT_HEAL; hp3 = int(r.pl[BMATE].hp)
    R.place({SH3: home[SH3]})
    R.step({1: CS.act(CS.ATTACK, L.fwd)}, 1)
    r, tr = R.watch(BMATE, LOB_WATCH)
    gain = rises(hp3, [hp for _, hp, _ in tr])
    print(f"doug_check: Berry's hurt teammate at the landing point (HP {hp3}): HP gains before the puddle {gain}", flush=True)
    bad = judge_heal(gain, hurt, None, IMPACT_HEAL)
    R.place({1: home[1], BMATE: home[BMATE]})
    return bad


def dog_scene(R, L, target, sh, fire_at, extra=None):
    """scenes 4-6: target DOG_D ahead (hurt below LOW by the two shooters sh beside it), the hot dog thrown at it, the
    shooters firing from fire_at ticks after the throw -> (out, back) as judge_life takes"""
    at = L.at
    tx_, ty_ = at(DOG_D)
    pos = {0: at(0), target: (tx_, ty_), sh[0]: at(DOG_D, SHOT_D), sh[1]: at(DOG_D, -SHOT_D)}; pos.update(extra or {})
    r = R.place(pos); aim = {sh[0]: L.side_aim[+1], sh[1]: L.side_aim[-1]}
    r = R.hurt(target, sh, aim, LOW, r)
    R.fill_super(); f = R.step().tick
    R.step({0: CS.act(CS.SUPER, L.fwd, DOG_D / DOG_RANGE)}, 1)
    r, out, back = R.life(target, sh, aim, fire_at, f)
    print(f"doug_check: target {target} (fire at +{fire_at}): down {out and (out[0] - f, out[1], out[2])}, "
          f"up {back and (back[0] - f, back[1], back[2], back[3], back[4])}", flush=True)
    return out, back


def main():
    a = CS.args(__doc__)
    if a.check: return _check()
    spots = SA.find_spots(SA.MAP)
    inst, secs = CS.boot("doug", a.host_args)
    print("doug_check: host ready in %.0f s" % secs, flush=True)
    fails = {}
    try:
        CS.new_battle(inst, SEED + a.seed, NAMES)
        R = Run(inst); R.step(ticks=10)
        L = Lane(spots); home = L.home
        R.place(home)
        fails["ring heals a teammate, the heal charges the super"] = ring_heal(R, L)
        fails["ring hurts an enemy once"] = ring_dmg(R, L)
        fails["Berry's impact heals a teammate"] = lob_heal(R, L)

        # 4. the hot dog on a teammate past an enemy beside its path; the teammate killed in the window comes back
        out, back = dog_scene(R, L, MATE, SH4, KILL_AT, {ENEMY: L.at(700, SIDE)})
        fails["hot dog on a teammate: revived in the window"] = judge_life(out, back, True)
        R.place({ENEMY: home[ENEMY], MATE: home[MATE], SH4[0]: home[SH4[0]], SH4[1]: home[SH4[1]]})

        # 5. the hot dog on an enemy (Doug's teammate shoots it): no revive
        out, back = dog_scene(R, L, VICTIM, SH5, KILL_AT)
        fails["hot dog on an enemy: no revive"] = judge_life(out, back, False)

        # 6. the hot dog on a teammate killed after the window: no revive
        R.place({SH5[1]: home[SH5[1]]})
        out, back = dog_scene(R, L, MATE, SH6, LATE_AT)
        fails["hot dog window over: no revive"] = judge_life(out, back, False)
    finally:
        inst.close()
    CS.report(fails, "doug_check")


def _check():
    assert judge_heal([1200], True, 300, RING_HEAL) == [] and judge_heal([3, 1190], True, 5, RING_HEAL) == []
    assert len(judge_heal([], True, 0, RING_HEAL)) == 2 and len(judge_heal([1200], False, 1, RING_HEAL)) == 1
    assert judge_heal([660], True, None, IMPACT_HEAL) == [] and judge_heal([1320], True, None, IMPACT_HEAL)
    assert judge_dmg([2400]) == [] and judge_dmg([2350]) == [] and judge_dmg([]) and judge_dmg([2400, 2400]) and judge_dmg([1200])
    out = (100, 5000, 6000)
    assert judge_life(out, (120, 7600, 7600, 5010, 6000), True) == []
    assert len(judge_life(out, (440, 7600, 7600, 9000, 6000), True)) == 2      # the 17 s team respawn at a mate
    assert len(judge_life(out, (121, 3800, 7600, 5000, 6000), True)) == 1      # not full HP
    assert judge_life(out, None, True) == ["it did not come back"] and judge_life(None, None, True)
    assert judge_life(out, None, False) == [] and judge_life(out, (440, 7600, 7600, 9000, 6000), False) == []
    assert len(judge_life(out, (120, 7600, 7600, 5000, 6000), False)) == 1
    sp = [(0, 0, [(1, 0), (0, 1)]), (0, 0, [(0, 1), (-1, 0), (0, -1)])]
    assert lane(sp) == (1, (0, 1))
    assert DOG_D + SHOT_D < SA.CORR * TILE and HALF + DOG_D <= 2 * SA.CORR * TILE and KILL_AT + 10 < WINDOW < LATE_AT - 10
    print("doug_check ok: judging (heal, ring damage, revive / none), lane pick, scene distances")


if __name__ == "__main__":
    main()
