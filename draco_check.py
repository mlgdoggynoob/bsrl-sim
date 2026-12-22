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
import numpy as np
import super_audit as SA
import check_scene as CS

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
SEED = 93600000      # the battle's seed (+ --seed)
FLY_TICKS, FLY_MIN = 4, 300   # the test stab flies if it travels FLY_MIN u in FLY_TICKS ticks (some spots stop it at its spawn)
RELOAD_STEPS = 10    # steps for a stab's ammo to come back
LANCE_WATCH = 5      # 2-3: steps watched after a stab
FLAME_WATCH = 6      # 5: steps watched after a flame volley
CAST_STEPS = 8       # 4: steps after the cast (CastingTime 500 ms) before the shot
END_WAIT = 40        # 6: ticks past the expected dismount watched before giving up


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


class Run(CS.Scene):
    """check_scene.Scene with Draco's shot, cast and lance test"""
    def shot(self, s, aim, victim, watch=7):
        """player s attacks (aim degrees) -> (victim's HP loss, Draco's super gain), read at once from each response"""
        r = self.step(); h0, c0 = r.pl[victim].hp, r.pl[0].super_charge
        self.step({s: CS.act(CS.ATTACK, aim)}, 1); low = h0
        for _ in range(watch): r = self.step(); low = min(low, r.pl[victim].hp)
        return h0 - low, r.pl[0].super_charge - c0

    def cast(self):
        """fill Draco's super and cast it (aimed nowhere in particular) -> the tick of the cast"""
        self.fill_super()
        return self.step({0: CS.act(CS.SUPER, 0.0, 0.5)}, 1).tick

    def flies(self, aim):
        """does a stab of Draco's travel (> FLY_MIN u in FLY_TICKS ticks)?"""
        self.step(); self.step({0: CS.act(CS.ATTACK, aim)}, 1); xy = []
        for _ in range(FLY_TICKS):
            self.step(ticks=1); st = SA.parse_state(self.inst.state_bytes())
            xy += [(int(p[3]), int(p[4])) for p in (st["pj"] if st else []) if int(p[2]) == 0]
        return len(xy) > 1 and float(np.hypot(xy[-1][0] - xy[0][0], xy[-1][1] - xy[0][1])) > FLY_MIN

    def dismount(self, t_cast, until):
        """ticks from t_cast to the step his ammo is the lance's again (None: not before tick `until`)"""
        r = self.step()
        while r.tick < until:
            if r.pl[0].ammo <= DRAGON_AMMO: return r.tick - t_cast
            r = self.step()
        return None


class Spot:
    """his spot: the first where a stab flies (spot k's player goes to spot 0); the lance along dirs[0], the shooter along
    dirs[1] (at(d, u, v): d along (u, v) from his spot)"""
    def __init__(self, R, spots, home):
        R.place(home)
        for k, (x, y, dirs) in enumerate(spots):
            if len(dirs) < 2: continue
            pos = dict(home); pos[0], pos[k] = home[k], home[0]; R.place(pos)
            aim = float(np.degrees(np.arctan2(dirs[0][1], dirs[0][0])))
            if R.flies(aim): break
        else:
            raise RuntimeError("no spot where Draco's lance flies")
        self.k, self.x, self.y, self.dirs, self.home, self.aim = k, x, y, dirs, pos, aim
        (self.dx, self.dy), (self.ex, self.ey) = dirs[0], dirs[1]
        self.back = float(np.degrees(np.arctan2(-self.ey, -self.ex)))   # the shooter's aim at Draco

    def at(self, d, u=None, v=None):
        return (self.x + (self.dx if u is None else u) * d, self.y + (self.dy if v is None else v) * d)

    def shooter(self): return self.at(SHOOT_D, self.ex, self.ey)


def charge(R, S, T):
    """scene 1: a Shelly shot charges his super -> (problems, the HP it took)"""
    r = R.place({0: (S.x, S.y), SHOOTER: S.shooter()}); max_hp, sc_max = r.pl[0].max_hp, r.pl[0].super_max
    loss_plain, gain = R.shot(SHOOTER, S.back, 0)
    print(f"draco_check: Shelly's shot took {loss_plain} of his {max_hp} HP, super +{gain} of {sc_max}", flush=True)
    bad = judge_charge(gain, loss_plain, max_hp, sc_max, T["charge_from_dmg"])
    R.place({SHOOTER: S.home[SHOOTER]})
    return bad, loss_plain


def lance(R, S, j, d, key, want):
    """scenes 2-3: a stab at target j d ahead"""
    R.place({0: (S.x, S.y), j: S.at(d)}); loss, _ = R.shot(0, S.aim, j, watch=LANCE_WATCH)
    print(f"draco_check: {key} at {d} u: the target lost {loss} (want {want})", flush=True)
    bad = judge_hit(loss, want, key); R.place({j: S.home[j]})
    for _ in range(RELOAD_STEPS): R.step()
    return bad


def mounted(R, S, T, loss_plain):
    """scene 4: mounted, the same shot takes less -> (problems, the cast tick)"""
    R.place({0: (S.x, S.y)}); t_m = R.cast()
    for _ in range(CAST_STEPS): R.step()   # CastingTime 500 ms
    R.place({0: (S.x, S.y), SHOOTER: S.shooter()})
    loss_m, gain_m = R.shot(SHOOTER, S.back, 0)
    print(f"draco_check: mounted the shot took {loss_m} (unmounted {loss_plain}), super +{gain_m}", flush=True)
    bad = judge_shield(loss_m, loss_plain, T["shield"])
    R.place({SHOOTER: S.home[SHOOTER]})
    return bad, t_m


def flames(R, S, T):
    """scene 5: flame volleys at a near and a far target"""
    bad = []
    for j, d in zip(T_FL, FLAME_D):
        R.place({0: (S.x, S.y), j: S.at(d)}); loss, _ = R.shot(0, S.aim, j, watch=FLAME_WATCH)
        print(f"draco_check: a flame volley at {d} u: the target lost {loss} (want {T['flames']} x {T['flame']})", flush=True)
        bad += judge_hit(loss, T["flames"] * T["flame"], f"flames at {d} u"); R.place({j: S.home[j]})
    return bad


def mount_time(R, T, t_m):
    """scene 6: the mount's time from the cast at t_m, and a recast"""
    end1 = R.dismount(t_m, t_m + T["mount_ticks"] + END_WAIT)
    t2 = R.cast()
    while R.step().tick < t2 + RECAST_AT: pass
    t3 = R.cast(); recast = t3 - t2
    end2 = R.dismount(t3, t3 + T["mount_ticks"] + END_WAIT)
    print(f"draco_check: dismount {end1} ticks after the cast; recast {recast} ticks in, dismount {end2} ticks after it "
          f"(want {T['mount_ticks']})", flush=True)
    return judge_mount(end1, end2, recast, T["mount_ticks"])


def main():
    a = CS.args(__doc__)
    if a.check: return _check()
    spots = SA.find_spots(SA.MAP); T = tables()
    print("draco_check: tables %s" % T, flush=True)
    inst, secs = CS.boot("draco", a.host_args)
    print("draco_check: host ready in %.0f s" % secs, flush=True)
    fails = {}
    try:
        CS.new_battle(inst, SEED + a.seed, NAMES, teams=False)
        R = Run(inst); R.step(ticks=10)
        S = Spot(R, spots, {i: spots[i][:2] for i in range(10)})
        for _ in range(RELOAD_STEPS * 4): R.step()   # the lance reloads (the test stab)
        print("draco_check: Draco on spot %d (%d, %d), lance along %s, shooter along %s" % (S.k, S.x, S.y, S.dirs[0], S.dirs[1]), flush=True)
        fails["charge from damage taken"], loss_plain = charge(R, S, T)
        for j, d, key, want in ((T_NEAR, NEAR_D, "lance near", T["lance"]), (T_TIP, TIP_D, "lance tip", T["lance"] * T["tip_pct"] // 100)):
            fails[key] = lance(R, S, j, d, key, want)
        fails["mounted damage reduction"], t_m = mounted(R, S, T, loss_plain)
        fails["flame volley damage"] = flames(R, S, T)
        fails["mount time and recast"] = mount_time(R, T, t_m)
    finally:
        inst.close()
    CS.report(fails, "draco_check")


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
