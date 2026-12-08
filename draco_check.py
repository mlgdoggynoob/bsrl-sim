"""Live check of Draco (DragonRider, bsrl-sim #113): his lance, his charge from damage taken and his super (MountUp), all with
the numbers of the game tables (power 11: damage and HP x2). One boot, one battle on super_audit.MAP (storm off, every
native AI off), Draco (player 0) against Shelly targets, on the first spot where his lance flies (a stab there must travel;
some spots stop every projectile at its spawn):
  1. charge from damage taken: a Shelly shot on him charges his super by super_max x loss / (ChargeUltiFromDamage % x his
     max HP) (240: a full super from 2.4x max HP; env.c my_charge leaves this charge undivided by the power level);
  2. lance near (under DamageChangeStartPromille 700 of its range): the weapon's Damage;
  3. lance tip (the last 30 %): DamagePercentStart 200 % of it (env.c proj_pct: 100 % before the start promille);
  4. mounted damage reduction: the same Shelly shot takes (100 - ShieldPercent of status_effects_logic DragonRiderUltiSpeed) % of the HP it took
     unmounted (the table's 20; the 25 % of the Nov 2026 notes waits for newer game files);
  5. flames: a volley at a near and a far target deals NumBulletsInOneAttack x Damage of DragonRiderDragonWeapon (4 x 70 at
     power 1; the +45 % of the Nov 2026 notes waits as well);
  6. mount time: he dismounts (the lance's ammo back) CastingTime + CustomValue ticks after the cast, and a recast while
     mounted restarts that time.
python -m draco_check            python -m draco_check --check   (no host: the judging rules)"""
import argparse, sys, time
import numpy as np
import super_audit as SA

NAMES = ["DragonRider"] + [SA.FILLER] * 9
LVL = 2              # power 11: damage and HP x2 (env.c my_root, the characters' HP)
SHOOT_D = 250        # the Shelly shot on Draco from this far: all five pellets hit
NEAR_D = 500         # lance targets: under 70 % of the lance's 1200 u ...
TIP_D = 1300         # ... and inside its last 30 % (the flight from its first tick, env.c proj_pct: a target's centre from
                     # ~1150 u, the lance's 200 u radius reaching it past its 1200 u range: measured 1100 u 1x, 1200-1500 u 2x)
FLAME_D = (300, 900)  # flame targets (CastingRange 17 -> 1700 u)
RECAST_AT = 150      # ticks after the mount: the recast
DMG_TOL = 0.03       # a hit within 3 % of the expected damage
CHARGE_TOL = 0.08    # libg floors the charge per pellet (4 x floor(1000 x d / ...)): up to 4 of ~90 a pellet
END_TOL = 6          # dismount within this many ticks of the expected tick (2-tick steps, the cast lands a step late)
DRAGON_AMMO = 3000   # ammo above this is the dragon weapon's (MaxCharge 40 -> 40000; the lance's 3 -> 3000)
SHOOTER, T_NEAR, T_TIP, T_FL = 9, 8, 7, (6, 5)


def tables():
    """the table numbers this check uses"""
    from nbpc import diversity as D
    named = lambda f: {r[next(iter(r))]: r for r in D._rows(f) if r[next(iter(r))]}
    ch, sk, pl, se = named("characters.csv"), named("skills.csv"), named("projectiles_logic.csv"), named("status_effects_logic.csv")
    num = lambda r, k: int(r.get(k) or 0)
    w, f, u, p = sk["DragonRiderWeapon"], sk["DragonRiderDragonWeapon"], sk["DragonRiderUlti"], pl["DragonRiderProjectile"]
    return {"charge_from_dmg": num(ch["DragonRider"], "ChargeUltiFromDamage"), "lance": num(w, "Damage") * LVL,
            "lance_range": num(w, "CastingRange") * 100, "tip_pct": num(p, "DamagePercentStart"),
            "tip_from": num(p, "DamageChangeStartPromille"), "flame": num(f, "Damage") * LVL,
            "flames": num(f, "NumBulletsInOneAttack"), "shield": num(se["DragonRiderUltiSpeed"], "ShieldPercent"),
            "mount_ticks": num(u, "CastingTime") // 50 + num(u, "CustomValue")}


def near(v, want, tol):
    return abs(v - want) <= tol * max(1, abs(want))


def judge_charge(gain, loss, max_hp, sc_max, pct):
    """scene 1: Draco's super gain from a hit that took loss HP -> [problems]"""
    want = sc_max * loss * 100 / (pct * max_hp)
    if loss <= 0: return ["the shot did not hit Draco"]
    return [] if near(gain, want, CHARGE_TOL) else [f"super +{gain} from {loss} HP taken (want {want:.0f}: {pct} % of max HP {max_hp} fills it)"]


def judge_hit(loss, want, what):
    """scenes 2, 3, 5: a target's HP loss against the expected damage -> [problems]"""
    return [] if near(loss, want, DMG_TOL) else [f"{what}: the target lost {loss} (want {want})"]


def judge_shield(loss_mounted, loss_plain, pct):
    """scene 4: the HP the same shot took mounted / unmounted -> [problems]"""
    if loss_plain <= 0 or loss_mounted <= 0: return [f"a shot missed (unmounted {loss_plain}, mounted {loss_mounted})"]
    want = loss_plain * (100 - pct) / 100
    return [] if near(loss_mounted, want, DMG_TOL) else [f"mounted he took {loss_mounted} of {loss_plain} (want {want:.0f}: {pct} % less)"]


def judge_mount(end1, end2, recast, mount_ticks):
    """scene 6: ticks from the first cast to its dismount (end1), from the recast cast to its dismount (end2), the recast's
    tick after the first cast -> [problems]"""
    bad = []
    if end1 is None or abs(end1 - mount_ticks) > END_TOL: bad.append(f"the mount ended {end1} ticks after the cast (want {mount_ticks})")
    if end2 is None or abs(end2 - mount_ticks) > END_TOL:
        bad.append(f"after a recast {recast} ticks in, the mount ended {end2} ticks after the recast (want {mount_ticks})")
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

    def shot(self, s, aim, victim, watch=7):
        """player s attacks (aim degrees) -> (victim's HP loss, Draco's super gain), read at once from each response"""
        r = self.step(); h0, c0 = r.pl[victim].hp, r.pl[0].super_charge
        self.step({s: (-1, 1, aim, 0.0)}, 1); low = h0
        for _ in range(watch): r = self.step(); low = min(low, r.pl[victim].hp)
        return h0 - low, r.pl[0].super_charge - c0

    def cast(self):
        """fill Draco's super and cast it (aimed nowhere in particular) -> the tick of the cast"""
        self.inst.setup(super_fill=[0]); self.step(ticks=1)
        return self.step({0: (-1, 2, 0.0, 0.5)}, 1).tick

    def flies(self, aim):
        """does a stab of Draco's travel (> 300 u in 4 ticks)?"""
        self.step(); self.step({0: (-1, 1, aim, 0.0)}, 1); xy = []
        for _ in range(4):
            self.step(ticks=1); st = SA.parse_state(self.inst.state_bytes())
            xy += [(int(p[3]), int(p[4])) for p in (st["pj"] if st else []) if int(p[2]) == 0]
        return len(xy) > 1 and float(np.hypot(xy[-1][0] - xy[0][0], xy[-1][1] - xy[0][1])) > 300


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="self-check of the judging (no host)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--host-args", default="", help="extra game host arguments")
    a = ap.parse_args()
    if a.check: return _check()
    from nbpc import diversity as D
    from nbpc.instance import Instance
    spots = SA.find_spots(SA.MAP); T = tables()
    print("draco_check: tables %s" % T, flush=True)
    inst = Instance(0, tag="draco", extra_args=a.host_args.split()); t0 = time.time(); inst.start(); inst.wait_ready()
    print("draco_check: host ready in %.0f s" % (time.time() - t0), flush=True)
    fails = {}
    try:
        inst.reset(93600000 + a.seed, gas=0, flags=0, native_mask=0, obs_mask=0, div=D.make_div(location=SA.MAP, chr=NAMES))
        R = Run(inst); R.step(ticks=10)
        home = {i: spots[i][:2] for i in range(10)}; R.place(home)
        for k, (x, y, dirs) in enumerate(spots):   # his spot: the first where a stab flies (spot k's player goes to spot 0)
            if len(dirs) < 2: continue
            pos = dict(home); pos[0], pos[k] = home[k], home[0]; R.place(pos)
            aim = float(np.degrees(np.arctan2(dirs[0][1], dirs[0][0])))
            if R.flies(aim): break
        else:
            raise RuntimeError("no spot where Draco's lance flies")
        home = pos; (dx, dy), (ex, ey) = dirs[0], dirs[1]
        at = lambda d, u=dx, v=dy: (x + u * d, y + v * d)
        back = float(np.degrees(np.arctan2(-ey, -ex)))   # the shooter's aim at Draco
        for _ in range(40): R.step()   # the lance reloads (the test stab)
        print("draco_check: Draco on spot %d (%d, %d), lance along %s, shooter along %s" % (k, x, y, dirs[0], dirs[1]), flush=True)

        # 1. a Shelly shot charges his super
        r = R.place({0: (x, y), SHOOTER: at(SHOOT_D, ex, ey)}); max_hp, sc_max = r.pl[0].max_hp, r.pl[0].super_max
        loss_plain, gain = R.shot(SHOOTER, back, 0)
        print(f"draco_check: Shelly's shot took {loss_plain} of his {max_hp} HP, super +{gain} of {sc_max}", flush=True)
        fails["charge from damage taken"] = judge_charge(gain, loss_plain, max_hp, sc_max, T["charge_from_dmg"])
        R.place({SHOOTER: home[SHOOTER]})

        # 2, 3. the lance near and at its tip
        for j, d, key, want in ((T_NEAR, NEAR_D, "lance near", T["lance"]), (T_TIP, TIP_D, "lance tip", T["lance"] * T["tip_pct"] // 100)):
            R.place({0: (x, y), j: at(d)}); loss, _ = R.shot(0, aim, j, watch=5)
            print(f"draco_check: {key} at {d} u: the target lost {loss} (want {want})", flush=True)
            fails[key] = judge_hit(loss, want, key); R.place({j: home[j]})
            for _ in range(10): R.step()

        # 4. mounted: the same shot takes less
        R.place({0: (x, y)}); t_m = R.cast()
        for _ in range(8): R.step()   # CastingTime 500 ms
        R.place({0: (x, y), SHOOTER: at(SHOOT_D, ex, ey)})
        loss_m, gain_m = R.shot(SHOOTER, back, 0)
        print(f"draco_check: mounted the shot took {loss_m} (unmounted {loss_plain}), super +{gain_m}", flush=True)
        fails["mounted damage reduction"] = judge_shield(loss_m, loss_plain, T["shield"])
        R.place({SHOOTER: home[SHOOTER]})

        # 5. flame volleys
        bad = []
        for j, d in zip(T_FL, FLAME_D):
            R.place({0: (x, y), j: at(d)}); loss, _ = R.shot(0, aim, j, watch=6)
            print(f"draco_check: a flame volley at {d} u: the target lost {loss} (want {T['flames']} x {T['flame']})", flush=True)
            bad += judge_hit(loss, T["flames"] * T["flame"], f"flames at {d} u"); R.place({j: home[j]})
        fails["flame volley damage"] = bad

        # 6. the mount's time, and a recast
        def dismount(t_cast, until):
            r = R.step()
            while r.tick < until:
                if r.pl[0].ammo <= DRAGON_AMMO: return r.tick - t_cast
                r = R.step()
            return None
        end1 = dismount(t_m, t_m + T["mount_ticks"] + 40)
        t2 = R.cast()
        while R.step().tick < t2 + RECAST_AT: pass
        t3 = R.cast(); recast = t3 - t2
        end2 = dismount(t3, t3 + T["mount_ticks"] + 40)
        print(f"draco_check: dismount {end1} ticks after the cast; recast {recast} ticks in, dismount {end2} ticks after it "
              f"(want {T['mount_ticks']})", flush=True)
        fails["mount time and recast"] = judge_mount(end1, end2, recast, T["mount_ticks"])
    finally:
        inst.close()
    bad = 0
    for k, v in fails.items():
        print(("FAIL " if v else "ok   ") + k + ("" if not v else ": " + "; ".join(v))); bad += bool(v)
    print("draco_check: %d of %d scenes ok" % (len(fails) - bad, len(fails)))
    sys.exit(1 if bad else 0)


def _check():
    assert judge_charge(440, 3000, 11200, 4000, 240) == [] and len(judge_charge(220, 3000, 11200, 4000, 240)) == 1
    assert len(judge_charge(0, 0, 11200, 4000, 240)) == 1
    assert judge_hit(1400, 1400, "x") == [] and len(judge_hit(2800, 1400, "x")) == 1 and judge_hit(559, 560, "x") == []
    assert judge_shield(2400, 3000, 20) == [] and len(judge_shield(3000, 3000, 20)) == 1 and len(judge_shield(0, 3000, 20)) == 1
    assert judge_mount(210, 212, 152, 210) == [] and len(judge_mount(None, 60, 152, 210)) == 2
    assert len(judge_mount(210, 58, 152, 210)) == 1   # a recast that did not restart the time
    assert NEAR_D < 0.7 * 1200 - 200 and 1200 <= TIP_D <= 1400 and max(FLAME_D) < 1700
    assert TIP_D < SA.CORR * SA.TILE and SHOOT_D < SA.TILE
    print("draco_check ok: judging (charge, hits, shield, mount time), scene distances")


if __name__ == "__main__":
    main()
