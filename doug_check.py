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
import argparse, sys, time
import numpy as np
import super_audit as SA

TILE = SA.TILE
RING_DMG = 2400       # ReviverDamageArea Damage 1200 x2 power level
RING_HEAL = 1200      # its CustomValue 50 % of RING_DMG
IMPACT_HEAL = 660     # PainterAreaExplosion: CustomValue 50 % of the impact's 1320 (PainterWeapon Damage 660 x2)
REVIVE_TICKS = 20     # env.c REVIVE_TICKS (a guess of the host: "after a short delay")
WINDOW = 40           # ReviverUltiProjectile CustomUniquePropertyValue (ticks)
TOL = 0.2             # an HP change within 20 % of its number (regeneration, a pellet more or less)
RING_D = 600          # scenes 1-2: the target this far from Doug (ReviverDamageArea Radius 1000)
LOB_D = 1900          # scene 3: PainterWeapon CastingRange 19 x 100 (the lob lands at full range)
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


def lane(spots):
    """(spot index, direction) of the first spot with a clear corridor both ways along one direction"""
    for k, (_, _, dirs) in enumerate(spots):
        for d in dirs:
            if (-d[0], -d[1]) in dirs: return k, d
    raise RuntimeError("no spot with a corridor both ways")


def near(v, want): return abs(v - want) <= TOL * want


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


class Run:
    def __init__(self, inst):
        from nbpc import proto as P
        self.inst, self.P = inst, P
        self.idle = {i: (-1, 0, 0.0, 0.0) for i in range(10)}

    def step(self, acts=None, ticks=2):
        a = dict(self.idle); a.update(acts or {})
        return self.inst.step(actions=a, ticks=ticks, flags=self.P.F_STATE, native_mask=0)

    def place(self, pos):
        self.inst.setup(positions={i: (int(x), int(y)) for i, (x, y) in pos.items()}, ai_off=list(range(10)), unprotect=list(range(10)))
        for _ in range(3): r = self.step()
        return r

    def hurt(self, i, shooters, aim, below, r):
        """shooters (index -> aim) attack player i until its HP is below `below` (at most 3 volleys) -> last response"""
        for _ in range(3):
            if r.pl[i].hp < below: break
            self.step({s: (-1, 1, aim[s], 1.0) for s in shooters}, 1)
            for _ in range(6): r = self.step()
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
            r = self.step({s: (-1, 1, aim[s], 1.0) for s in shooters} if out is None and r is not None and r.tick >= f0 + fire_at else None)
            k += 2; p = r.pl[i]
            down = (not p.alive) or p.eliminated or p.reserved[3] > 0 or p.hp <= 0
            if out is None and down: out = (int(r.tick), *(last or (p.x, p.y)))
            elif out is not None and not down and back is None: back = (int(r.tick), int(p.hp), int(p.max_hp), int(p.x), int(p.y))
            if not down: last = (int(p.x), int(p.y))
            if back: break
        return r, out, back


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="self-check of the judging (no host)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--host-args", default="", help="extra game host arguments")
    a = ap.parse_args()
    if a.check: return _check()
    from nbpc import diversity as D
    from nbpc.instance import Instance
    spots = SA.find_spots(SA.MAP)
    inst = Instance(0, tag="doug", extra_args=a.host_args.split()); t0 = time.time(); inst.start(); inst.wait_ready()
    print("doug_check: host ready in %.0f s" % (time.time() - t0), flush=True)
    fails = {}
    try:
        div = D.make_div(location=SA.MAP, chr=NAMES); div["team_groups"] = [1, 2, 3, 4, 5] * 2
        inst.reset(93600300 + a.seed, gas=0, flags=0, native_mask=0, obs_mask=0, div=div)
        R = Run(inst); R.step(ticks=10)
        k, (dx, dy) = lane(spots); px, py = -dy, dx   # px, py: across the corridor
        home = {i: spots[i][:2] for i in range(10)}; home[0], home[k] = home[k], home[0]
        cx, cy = spots[k][:2]; ax, ay = cx - dx * 1200, cy - dy * 1200   # Doug's spot A (the corridor runs 2400 u each way)
        fwd = float(np.degrees(np.arctan2(dy, dx))); back_ = (fwd + 180) % 360
        side_aim = {+1: (float(np.degrees(np.arctan2(-py, -px)))), -1: float(np.degrees(np.arctan2(py, px)))}
        at = lambda d, s=0: (ax + dx * d + px * s, ay + dy * d + py * s)
        R.place(home)

        # 1. the ring heals a hurt teammate (and charges Doug's super)
        r = R.place({0: at(0), MATE: at(-RING_D), SH1: at(-RING_D - SHOT_D)})
        r = R.hurt(MATE, [SH1], {SH1: fwd}, r.pl[MATE].max_hp - RING_HEAL - 400, r)
        hurt = r.pl[MATE].max_hp - r.pl[MATE].hp > RING_HEAL; hp1, c1 = int(r.pl[MATE].hp), int(r.pl[0].super_charge)
        R.place({SH1: home[SH1]})
        R.step({0: (-1, 1, fwd, 0.0)}, 1)
        r, tr = R.watch(MATE, 20)
        gain = [b - a_ for (_, a_, _), (_, b, _) in zip([(0, hp1, c1)] + tr, tr) if b > a_]; dc = int(tr[-1][2]) - c1
        print(f"doug_check: hurt teammate in the ring (HP {hp1} of {r.pl[MATE].max_hp}): HP gains {gain}, Doug's charge {c1} -> {tr[-1][2]}", flush=True)
        fails["ring heals a teammate, the heal charges the super"] = judge_heal(gain, hurt, dc, RING_HEAL)
        R.place({MATE: home[MATE]})

        # 2. the ring hurts an enemy once
        r = R.place({0: at(0), ENEMY: at(RING_D)}); hp2 = int(r.pl[ENEMY].hp)
        for _ in range(10): r = R.step()   # the ammo comes back (the first attack used one of three)
        c2 = int(r.pl[0].super_charge)
        R.step({0: (-1, 1, fwd, 0.0)}, 1)
        r, tr = R.watch(ENEMY, 20)
        loss = [a_ - b for (_, a_, _), (_, b, _) in zip([(0, hp2, 0)] + tr, tr) if b < a_]
        print(f"doug_check: enemy in the ring: HP losses {loss}, Doug's charge {c2} -> {tr[-1][2]} (not judged)", flush=True)
        fails["ring hurts an enemy once"] = judge_dmg(loss)
        R.place({ENEMY: home[ENEMY]})

        # 3. Berry's impact heals her hurt teammate (before the puddle's first tick, ~30 ticks after the fire)
        bx, by = at(-400); tx, ty = bx + dx * LOB_D, by + dy * LOB_D
        r = R.place({1: (bx, by), BMATE: (tx, ty), SH3: (tx + dx * SHOT_D, ty + dy * SHOT_D), 0: home[0]})
        r = R.hurt(BMATE, [SH3], {SH3: back_}, r.pl[BMATE].max_hp - IMPACT_HEAL - 400, r)
        hurt = r.pl[BMATE].max_hp - r.pl[BMATE].hp > IMPACT_HEAL; hp3 = int(r.pl[BMATE].hp)
        R.place({SH3: home[SH3]})
        R.step({1: (-1, 1, fwd, 0.0)}, 1)
        r, tr = R.watch(BMATE, 26)
        gain = [b - a_ for (_, a_, _), (_, b, _) in zip([(0, hp3, 0)] + tr, tr) if b > a_]
        print(f"doug_check: Berry's hurt teammate at the landing point (HP {hp3}): HP gains before the puddle {gain}", flush=True)
        fails["Berry's impact heals a teammate"] = judge_heal(gain, hurt, None, IMPACT_HEAL)
        R.place({1: home[1], BMATE: home[BMATE]})

        # 4. the hot dog on a teammate past an enemy beside its path; the teammate killed in the window comes back
        def dog_scene(target, sh, fire_at, extra=None):
            tx_, ty_ = at(DOG_D)
            pos = {0: at(0), target: (tx_, ty_), sh[0]: at(DOG_D, SHOT_D), sh[1]: at(DOG_D, -SHOT_D)}; pos.update(extra or {})
            r = R.place(pos); aim = {sh[0]: side_aim[+1], sh[1]: side_aim[-1]}
            r = R.hurt(target, sh, aim, LOW, r)
            inst.setup(super_fill=[0]); R.step(ticks=1); f = R.step().tick
            R.step({0: (-1, 2, fwd, DOG_D / 2800.0)}, 1)
            r, out, back = R.life(target, sh, aim, fire_at, f)
            print(f"doug_check: target {target} (fire at +{fire_at}): down {out and (out[0] - f, out[1], out[2])}, "
                  f"up {back and (back[0] - f, back[1], back[2], back[3], back[4])}", flush=True)
            return out, back
        out, back = dog_scene(MATE, SH4, KILL_AT, {ENEMY: at(700, SIDE)})
        fails["hot dog on a teammate: revived in the window"] = judge_life(out, back, True)
        R.place({ENEMY: home[ENEMY], MATE: home[MATE], SH4[0]: home[SH4[0]], SH4[1]: home[SH4[1]]})

        # 5. the hot dog on an enemy (Doug's teammate shoots it): no revive
        out, back = dog_scene(VICTIM, SH5, KILL_AT)
        fails["hot dog on an enemy: no revive"] = judge_life(out, back, False)

        # 6. the hot dog on a teammate killed after the window: no revive
        R.place({SH5[1]: home[SH5[1]]})
        out, back = dog_scene(MATE, SH6, LATE_AT)
        fails["hot dog window over: no revive"] = judge_life(out, back, False)
    finally:
        inst.close()
    bad = 0
    for k_, v in fails.items():
        print(("FAIL " if v else "ok   ") + k_ + ("" if not v else ": " + "; ".join(v))); bad += bool(v)
    print("doug_check: %d of %d scenes ok" % (len(fails) - bad, len(fails)))
    sys.exit(1 if bad else 0)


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
    assert DOG_D + SHOT_D < SA.CORR * TILE and 1200 + DOG_D <= 2 * SA.CORR * TILE and KILL_AT + 10 < WINDOW < LATE_AT - 10
    print("doug_check ok: judging (heal, ring damage, revive / none), lane pick, scene distances")


if __name__ == "__main__":
    main()
