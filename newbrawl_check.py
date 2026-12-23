"""Live check of Cosmo (Attractor) and Vince (Stacker), the brawlers `python -m v70_port` adds (bsrl-sim #31; host code
engine/native/loader/newbrawl.c). One boot, one battle on super_audit.MAP (storm off, every native AI off, teams of two:
0+5, 1+6, ...): Cosmo player 0 with Piper as his teammate 5, Vince player 1, Shelly targets (player 9 the enemy).
Cosmo:
  1. orbit: his attack puts 3 orbiters around its carrier (>= 4 of his projectiles in flight), and they hit an enemy at
     FAR harder than one at NEAR (damage 25 % -> 100 % over their life);
  2. magnet: a teammate's shot aimed MISS_DEG beside the enemy misses; his super hits it (Damage 500, x2 power level);
     the same teammate shot then homes onto it and hits.
Vince:
  3. a caterpillar (StackerPet) of his appears within the spawn area (2400 u) within PET_WAIT ticks, never more than 5;
  4. his main attack: Damage 1100 (x2) on the enemy;
  5. his super with 0 moths: Damage 400 (x2) on the enemy;
  6. that super marked the enemy: his next main attack deals 50 % more;
  7. walking over a caterpillar takes it (it is gone), and his super then deals 400 + 20 per moth (x2);
  8. at 5 moths his super fires 3 projectiles (StackerUltiLevel1).
Not checked live: the 50 % moth loss at a knock-out, the stage 2-4 extras (reload, bounce, slow), a teammate's own shot.
Needs the ported tables: without them it says so and exits 2.
python -m newbrawl_check            python -m newbrawl_check --check   (no host: the judging rules and the table numbers)"""
import sys
import numpy as np
import super_audit as SA
import check_scene as CS

TILE = SA.TILE
TOL = 3
NAMES = ["Attractor", "Stacker"] + [SA.FILLER] * 3 + ["Sniper"] + [SA.FILLER] * 4
COSMO, VINCE, MATE, ENEMY = 0, 1, 5, 9
SEED = 93710000
NEAR, FAR = 600, 2100      # 1: the enemy this far along the lane (FAR inside the 2700 u attack range)
ORBIT_STEPS = 25           # 1: steps (2 ticks) watched after a shot: past the orbiters' 31-tick life
MAG_T = 1500               # 2: the enemy this far along the lane from the spot, Cosmo MAG_BACK behind the spot, the teammate on it
MAG_BACK = 900
MISS_DEG = 25.0            # 2: the teammate's aim off the enemy: closest pass 1500 sin 25 = 634 u, inside the magnet's 1200
SHOT_STEPS = 20            # 2, 4-8: steps watched after a shot
PET_WAIT = 160             # 3: ticks for the first caterpillar (PetSpawnMaxTicks 140 + slack)
PET_AREA = 2400            # 3: StackerAmmoSpawnArea Radius
V_T = 1500                 # 4-8: the enemy this far along the lane from Vince
MOTHS_STAGE2 = 5           # 8: SuperPowerThreshold1


def table():
    """the numbers the checks expect, x2 power level, from the ported rows (None without them)"""
    from nbpc import diversity as D
    import desc_values as DV
    ch = D.table("characters.csv")
    if "Attractor" not in ch or "Stacker" not in ch: return None
    T = DV._t(); sk = T["skill"]
    return {"orbiter": 2 * 1000, "magnet": 2 * int(sk["AttractorUlti"]["Damage"]), "shot": 2 * int(sk["StackerWeapon"]["Damage"]),
            "super0": 2 * int(sk["StackerUlti"]["Damage"]), "per_moth": 2 * 20, "debuff_pct": 50,
            "pet": ch["StackerPet"][0], "stage2_n": int(sk["StackerUltiLevel1"]["NumBulletsInOneAttack"]),
            "cosmo_srange": int(sk["AttractorUlti"]["CastingRange"]) * 100, "vince_srange": int(sk["StackerUlti"]["CastingRange"]) * 100}


# ------------------------------------------------------------------ judging
def judge_orbit(nproj, near, far, ex):
    """nproj: Cosmo's projectiles in flight just after the shot; near / far: the HP losses of each hit"""
    bad = [] if nproj >= 4 else ["%d projectiles in flight (want the carrier + 3 orbiters)" % nproj]
    if not far: bad.append("nothing hit the far enemy")
    if not near: bad.append("nothing hit the near enemy")
    if near and far and max(near) >= max(far): bad.append("near hit %d not below the far hit %d" % (max(near), max(far)))
    if any(x > ex["orbiter"] + TOL for x in near + far): bad.append("a hit above the orbiter's %d" % ex["orbiter"])
    return bad


def judge_magnet(control, mag, homed, ex):
    bad = [] if control == 0 else ["the teammate's off-aim shot hit without a magnet (%d)" % control]
    if abs(mag - ex["magnet"]) > TOL: bad.append("the magnet shot took %d (want %d)" % (mag, ex["magnet"]))
    if homed <= 0: bad.append("the teammate's shot did not home onto the marked enemy")
    return bad


def judge_loss(loss, want, what):
    return [] if abs(loss - want) <= TOL else ["%s took %d (want %d)" % (what, loss, want)]


def super_want(ex, moths):
    return ex["super0"] + ex["per_moth"] * moths


# ------------------------------------------------------------------ live
class Run(CS.Scene):
    def watch(self, n, acts=None):
        """n steps -> (last response, {player: [HP losses, one per hit]})"""
        hits, last = {}, None
        for _ in range(n):
            r = self.step(acts)
            if last is not None:
                for i in range(10):
                    d = int(last.pl[i].hp) - int(r.pl[i].hp)
                    if d > 0: hits.setdefault(i, []).append(d)
            last = r
        return last, hits

    def state(self):
        return SA.parse_state(self.inst.state_bytes())


def lost(hits, i): return sum(hits.get(i, []))


def own_proj(st, i): return 0 if st is None else int(sum(1 for p in st["pj"] if int(p[2]) == i))


def pets(st, ex, i): return [] if st is None else [p for p in st["ch"] if int(p[1]) == ex["pet"] and int(p[2]) == i and int(p[6]) > 0]


def cosmo(R, L, ex):
    out = {}
    near, far, nproj = [], [], 0
    for d, acc in ((NEAR, near), (FAR, far)):
        R.place({**L["home"], COSMO: L.at(0), ENEMY: L.at(d)})
        R.step({COSMO: CS.act(CS.ATTACK, L.aim)}, 1); st = R.state(); nproj = max(nproj, own_proj(st, COSMO))
        _, hits = R.watch(ORBIT_STEPS); acc += hits.get(ENEMY, [])
        print("newbrawl_check: Cosmo orbit at %d u: hits %s, his projectiles in flight %d" % (d, hits.get(ENEMY, []), own_proj(st, COSMO)), flush=True)
    out["Cosmo: 3 orbiters, harder far than near"] = judge_orbit(nproj, near, far, ex)
    # 2. magnet
    off = L.aim + MISS_DEG
    pos = {**L["home"], COSMO: L.at(-MAG_BACK), MATE: L.at(0), ENEMY: L.at(MAG_T)}
    R.place(pos); R.step({MATE: CS.act(CS.ATTACK, off)}, 1); _, h0 = R.watch(SHOT_STEPS)
    R.place(pos); R.fill_super(COSMO)
    R.step({COSMO: CS.act(CS.SUPER, L.aim, min(1.0, (MAG_T + MAG_BACK) / ex["cosmo_srange"]))}, 1); _, h1 = R.watch(8)
    R.step({MATE: CS.act(CS.ATTACK, off)}, 1); _, h2 = R.watch(SHOT_STEPS)
    print("newbrawl_check: magnet: control %s, super %s, homed %s" % (h0.get(ENEMY), h1.get(ENEMY), h2.get(ENEMY)), flush=True)
    out["Cosmo: the magnet makes a teammate's shot home in"] = judge_magnet(lost(h0, ENEMY), lost(h1, ENEMY), lost(h2, ENEMY), ex)
    return out


def vince(R, L, ex):
    out = {}; home = {**L["home"], VINCE: L.at(0), ENEMY: L.at(V_T)}
    # 3. a caterpillar appears
    R.place(home); seen, most, t0 = None, 0, None
    for _ in range(PET_WAIT // 2):
        r = R.step(); t0 = t0 or int(r.tick); ps = pets(R.state(), ex, VINCE); most = max(most, len(ps))
        if ps and seen is None: seen = (int(r.tick) - t0, ps[0])
    bad = [] if seen else ["no caterpillar in %d ticks" % PET_WAIT]
    if seen:
        dv = float(np.hypot(seen[1][3] - r.pl[VINCE].x, seen[1][4] - r.pl[VINCE].y))
        if dv > PET_AREA + 300: bad.append("caterpillar %.0f u from him (want <= %d)" % (dv, PET_AREA))
    if most > 5: bad.append("%d caterpillars at once (max 5)" % most)
    print("newbrawl_check: Vince caterpillar after %s ticks, most at once %d" % (seen and seen[0], most), flush=True)
    out["Vince: caterpillars spawn near him"] = bad
    # 4-6. shot, super with 0 moths, debuffed shot
    R.place(home); R.step({VINCE: CS.act(CS.ATTACK, L.aim)}, 1); _, h = R.watch(SHOT_STEPS)
    out["Vince: main attack damage"] = judge_loss(lost(h, ENEMY), ex["shot"], "the shot")
    sd = min(1.0, V_T / ex["vince_srange"])
    R.place(home); R.fill_super(VINCE); R.step({VINCE: CS.act(CS.SUPER, L.aim, sd)}, 1); _, h = R.watch(SHOT_STEPS)
    out["Vince: super with 0 moths"] = judge_loss(lost(h, ENEMY), super_want(ex, 0), "the super")
    R.step({VINCE: CS.act(CS.ATTACK, L.aim)}, 1); _, h = R.watch(SHOT_STEPS)
    out["Vince: the super's mark: +50 % main attack"] = judge_loss(lost(h, ENEMY), ex["shot"] * (100 + ex["debuff_pct"]) // 100, "the marked shot")
    # 7-8. collect by walking over, then the super
    moths = 0; stage2 = None
    for want in (1, MOTHS_STAGE2):
        while moths < want:
            ps = []
            for _ in range(PET_WAIT // 2):
                ps = pets(R.state(), ex, VINCE)
                if ps: break
                R.step()
            if not ps: break
            p = ps[0]; R.place({VINCE: (int(p[3]), int(p[4]))}); st = R.state()
            if any(int(q[0]) == int(p[0]) for q in pets(st, ex, VINCE)): break   # not taken
            moths += 1
        R.place(home); R.fill_super(VINCE); R.step({VINCE: CS.act(CS.SUPER, L.aim, sd)}, 1); n_sup = own_proj(R.state(), VINCE)
        _, h = R.watch(SHOT_STEPS)
        print("newbrawl_check: Vince at %d moths: super projectiles %d, enemy lost %s" % (moths, n_sup, h.get(ENEMY)), flush=True)
        if want == 1:
            bad = [] if moths == 1 else ["walking over a caterpillar did not take it"]
            out["Vince: a caterpillar walked over, its moth in the super"] = bad + judge_loss(lost(h, ENEMY), super_want(ex, moths), "the super")
        else:
            stage2 = (moths, n_sup)
    bad = [] if stage2 and stage2[0] >= MOTHS_STAGE2 else ["only %s moths taken" % (stage2 and stage2[0])]
    if stage2 and stage2[1] != ex["stage2_n"]: bad.append("%d super projectiles at %d moths (want %d)" % (stage2[1], stage2[0], ex["stage2_n"]))
    out["Vince: 5 moths, the super fires 3"] = bad
    return out


def main():
    a = CS.args(__doc__)
    if a.check: return _check()
    ex = table()
    if ex is None: print("newbrawl_check: Cosmo / Vince are not in the tables: run python -m v70_port first"); sys.exit(2)
    spots = SA.find_spots(SA.MAP); k, (dx, dy) = CS.lane(spots); sx, sy, _ = spots[k]
    L = {"home": CS.swap_home(spots, k)}
    class Ln(dict):
        aim = CS.aim_of(dx, dy)
        def at(self, d): return (sx + dx * d, sy + dy * d)
    L = Ln(L)
    print("newbrawl_check: expected (x2 power level): %s" % ex, flush=True)
    inst, secs = CS.boot("newbrawl", a.host_args)
    print("newbrawl_check: host ready in %.0f s" % secs, flush=True)
    fails = {}
    try:
        CS.new_battle(inst, SEED + a.seed, NAMES)
        R = Run(inst); R.step(ticks=10)
        fails.update(cosmo(R, L, ex))
        fails.update(vince(R, L, ex))
    finally:
        inst.close()
    CS.report(fails, "newbrawl_check")


def _check():
    ex = {"orbiter": 2000, "magnet": 1000, "shot": 2200, "super0": 800, "per_moth": 40, "debuff_pct": 50, "pet": 16000437,
          "stage2_n": 3, "cosmo_srange": 2800, "vince_srange": 2700}
    t = table()
    if t is not None:   # the ported rows (v70 tables: AttractorUlti 500, StackerWeapon 1100, StackerUlti 400, Level1 3 bullets)
        assert {k: t[k] for k in ("magnet", "shot", "super0", "stage2_n", "cosmo_srange", "vince_srange")} == \
            {k: ex[k] for k in ("magnet", "shot", "super0", "stage2_n", "cosmo_srange", "vince_srange")}, t
    else: print("newbrawl_check: ported rows not in the tables: table numbers not checked")
    assert judge_orbit(4, [900], [2000], ex) == [] and len(judge_orbit(1, [2000], [900], ex)) == 2
    assert judge_orbit(4, [], [2000], ex) == ["nothing hit the near enemy"] and len(judge_orbit(4, [900], [2600], ex)) == 1
    assert judge_magnet(0, 1000, 1500, ex) == [] and len(judge_magnet(1500, 0, 0, ex)) == 3
    assert super_want(ex, 0) == 800 and super_want(ex, 1) == 840 and super_want(ex, 5) == 1000
    assert judge_loss(3300, ex["shot"] * 150 // 100, "x") == [] and judge_loss(2200, 3300, "x")
    # scene geometry inside the find_spots corridor (CORR tiles both ways) and the ranges
    assert FAR < SA.CORR * TILE and MAG_T < SA.CORR * TILE and MAG_BACK < SA.CORR * TILE and V_T < SA.CORR * TILE
    assert MAG_T + MAG_BACK <= ex["cosmo_srange"] and V_T <= ex["vince_srange"] and FAR <= 2700
    assert np.sin(np.radians(MISS_DEG)) * MAG_T < 1200 - 300   # the miss passes well inside the magnet's radius
    assert np.sin(np.radians(MISS_DEG)) * MAG_T > 450          # ... and well outside a hit (radii ~120 + ~100)
    print("newbrawl_check ok: judging (orbit, magnet, losses, super per moth), scene distances%s" % ("" if t is None else ", table numbers"))


if __name__ == "__main__":
    main()
