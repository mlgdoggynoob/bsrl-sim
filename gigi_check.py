"""Live check of Gigi (Daredevil, bsrl-sim #113; engine/native/loader/superfix_moves.c blink_start). One boot, one battle on
super_audit.MAP (storm off, every native AI off, teams of two: 0+5, 1+6, ...): Gigi (player 0, with her hypercharge
card), her teammate (5), two Shelly enemies (1 near her arrival spot, 2 behind her start) and a Piper (3), on a spot with a
clear corridor both ways along one direction:
  1. Shadow Puppet (DaredevilUlti, Blink): she blinks BLINK_D u ahead after the 0.8 s charge-up; her arrival does no damage
     (the enter area DaredevilUltiNoDamageEnter is an Effect area);
  2. the recast (DaredevilUltiReturn, BlinkReturn) inside the window takes her back to the start, and the area she leaves
     (DaredevilUltiDamage, a Damage area) hits the enemy near the arrival spot once for SUPER_DMG; not her teammate there,
     not the enemy at the start (texts TID_DAREDEVIL_ULTI_DESC: "deals damage when she leaves"); her super is spent;
  3. a recast after the window (component Brawler_Daredevil Values 60 ticks) does nothing: she stays, no one is hit, and
     the super is spent (the window ran out);
  4. hypercharged (Pas de Deux, TID_DAREDEVIL_OVERCHARGE_DESC): the arrival hits (DaredevilOverchargedUltiDamage enter) and
     the return hits again where she leaves (the same area as the return's leave area); the enemy at the start never;
  5. the spin (DaredevilWeapon, ActivationSelfStatusEffects DaredevilWeaponSpeedup, 35 %): she walks faster while spinning;
  6. a second battle with her star power A Helping Hand (Daredevil_unique_2, heal_on_blink, starfx.c starfx_blink; text
     TID_DAREDEVIL_SP_2_DESC "heals for <VALUE1> after charging up"): hurt by two point-blank Shelly shots, her blink heals
     her by Value1 at power 11 (1200 -> 2400, desc_values.lvl) at once, capped at her max hp.
Measured, not judged (open, bsrl-sim #113): the trait (DaredevilSuperChargeArea, ChargeSuperFromProjectiles, 720 u, her
CharacterData AreaEffect) should charge her super (CustomValue 240 of 4000) for each enemy shot that passes inside it; a
Piper bullet 300 u beside her gives nothing here (no host code spawns a brawler's own AreaEffect).
python -m gigi_check            python -m gigi_check --check   (no host: the judging rules)"""
import argparse, sys, time
import numpy as np
import super_audit as SA
import desc_values as DV

TILE = SA.TILE
SUPER_DMG = 2600      # DaredevilUlti / DaredevilUltiReturn Damage 1300 x2 power level
WINDOW = 60           # component Brawler_Daredevil Values 60 (ticks: the 3 s return window)
TOL = 0.2             # an HP change within 20 % of its number (regeneration, a pellet more or less)
BLINK_D = 1800        # the blink this far ahead of her start (CastingRange 22 -> 2200)
NEAR = 400            # the enemy / teammate this far from the arrival spot, the rear enemy from the start (Radius 700)
RETURN_AT = 20        # ticks after the arrival she recasts (1 s, inside the window)
LATE_AT = WINDOW + 20  # scene 3: ticks after the arrival she recasts
SHOT_D = 2400         # scene 5: the Piper this far ahead of her
SHOT_SIDE = 300       # scene 5: its bullet passes this far beside her (trait area 720; her hit radius ~ 100)
SPEEDUP = 1.35        # status DaredevilWeaponSpeedup SpeedBoostPercent 35
HEAL_CARD = "Daredevil_unique_2"   # A Helping Hand: Value1 1200, at power 11 2400 (the heal is read from cards.csv at run time)
NAMES = ["Daredevil", SA.FILLER, SA.FILLER, "Sniper"] + [SA.FILLER] * 6
MATE, EFAR, EBACK, PIPER = 5, 1, 2, 3


def lane(spots):
    """(spot index, direction) of the first spot with a clear corridor both ways along one direction"""
    for k, (_, _, dirs) in enumerate(spots):
        for d in dirs:
            if (-d[0], -d[1]) in dirs: return k, d
    raise RuntimeError("no spot with a corridor both ways")


def dir_of(dx, dy):
    """move_dir 0..15 (22.5 degree steps, x right, y down) of a unit corridor vector (status_check.dir_of)"""
    return int(round(np.degrees(np.arctan2(dy, dx)) / 22.5)) % 16


def near(v, want): return abs(v - want) <= TOL * want


def losses(hp0, trace):
    """HP losses in a trace of HP readings that starts after hp0"""
    out, prev = [], hp0
    for h in trace:
        if h < prev: out.append(int(prev - h))
        prev = h
    return out


def judge_blink(moved, lost):
    """scene 1: how far she moved at the blink, {who: [HP losses after the arrival]}"""
    if moved < BLINK_D - 400: return [f"she moved {moved:.0f} u (want ~{BLINK_D}): the blink did not happen"]
    return [f"{who} lost {v} on her arrival" for who, v in lost.items() if v]


def judge_return(back, lost, charge, want_hit=True):
    """scenes 2-3: how far from her start she is after the recast (None: she never blinked), {who: [HP losses]}, her super
    charge at the end (spent: 0); the enemy near the arrival spot ('arrival enemy') is hit once for SUPER_DMG when
    want_hit, every other one never"""
    if back is None: return ["the blink did not happen: the scene is void"]
    bad = [] if charge == 0 else [f"her super is not spent (charge {charge})"]
    if want_hit and back > 400: bad.append(f"she is {back:.0f} u from her start after the recast (want back)")
    if not want_hit and back < BLINK_D - 400: bad.append(f"she went back after the window ({back:.0f} u from her start)")
    for who, v in lost.items():
        if who == "arrival enemy" and want_hit:
            if not (len(v) == 1 and near(v[0], SUPER_DMG)): bad.append(f"{who}: HP losses {v} (want one of about {SUPER_DMG})")
        elif v: bad.append(f"{who} lost {v}")
    return bad


def judge_hyper(moved, arrive, ret, rear):
    """scene 4: blink distance, the arrival enemy's losses at the arrival / at the return, the rear enemy's losses"""
    if moved < BLINK_D - 400: return [f"she moved {moved:.0f} u: the blink did not happen"]
    bad = []
    for when, v in (("arrival", arrive), ("return", ret)):
        if not (len(v) == 1 and v[0] >= (1 - TOL) * SUPER_DMG): bad.append(f"{when}: HP losses {v} (want one of {SUPER_DMG}+)")
    if rear: bad.append(f"the enemy at the start lost {rear}")
    return bad


def judge_trait(gain, hit, full=False):
    """scene 5: her super charge change, her HP loss, whether the charge was full before the shot"""
    if full: return ["her super was full before the shot: the scene is void"]
    if hit: return [f"the bullet hit her ({hit}): the scene is void"]
    return [] if gain > 0 else [f"the passing bullet did not charge her super (change {gain})"]


def judge_spin(ratio):
    return [] if ratio >= 1 + (SPEEDUP - 1) / 2 else [f"spinning walk / plain walk = {ratio:.2f} (want ~{SPEEDUP})"]


def judge_heal(jump, missing, want):
    """scene 6: her biggest HP rise at the blink, the HP she was missing before it, the card's heal"""
    if missing < 200: return [f"she was missing only {missing} HP: the scene is void"]
    exp = min(want, missing)
    return [] if abs(jump - exp) <= TOL * exp else [f"HP rise at the blink {jump} (want {exp}: {want} capped at the {missing} missing)"]


def heal_value():
    """A Helping Hand's heal at the sim's power level, from cards.csv (desc_values.star_value: Value1 at power 11)"""
    from nbpc import diversity as D
    return int(DV.star_value(next(r for r in D._rows("cards.csv") if r["Name"] == HEAL_CARD), 1)[0])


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

    def watch(self, n, who, acts=None):
        """n ticks -> [(tick, x, y of Gigi, {i: hp}, her super charge)]"""
        tr = []; k = 0
        while k < n:
            r = self.step(acts if k == 0 else None); k += 2
            tr.append((int(r.tick), int(r.pl[0].x), int(r.pl[0].y), {i: int(r.pl[i].hp) if r.pl[i].alive else 0 for i in who},
                       int(r.pl[0].super_charge)))
        return r, tr

    def walk(self, d, steps, fire, aim):
        r = self.step(); x0, y0, t0 = r.pl[0].x, r.pl[0].y, r.tick
        for _ in range(steps): r = self.step({0: (d, fire, aim, 0.0)})
        return float(np.hypot(r.pl[0].x - x0, r.pl[0].y - y0)) * 20.0 / max(1, r.tick - t0)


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
    inst = Instance(0, tag="gigi", extra_args=a.host_args.split()); t0 = time.time(); inst.start(); inst.wait_ready()
    print("gigi_check: host ready in %.0f s" % (time.time() - t0), flush=True)
    fails = {}
    try:
        div = D.make_div(location=SA.MAP, chr=NAMES); div["team_groups"] = [1, 2, 3, 4, 5] * 2; div["hyper"] = [0]
        inst.reset(93600400 + a.seed, gas=0, flags=0, native_mask=0, obs_mask=0, div=div)
        R = Run(inst); R.step(ticks=10)
        k, (dx, dy) = lane(spots)
        home = {i: spots[i][:2] for i in range(10)}; home[0], home[k] = home[k], home[0]
        cx, cy = spots[k][:2]; ax, ay = cx - dx * 1200, cy - dy * 1200   # her start A (the corridor runs 2400 u each way)
        fwd = float(np.degrees(np.arctan2(dy, dx)))
        at = lambda d, s=0: (ax + dx * d - dy * s, ay + dy * d + dx * s)
        sd = SA.super_dist(SA.expected("Daredevil"), BLINK_D)
        who = {"arrival enemy": EFAR, "teammate at the arrival": MATE, "enemy at the start": EBACK}
        scene = {0: at(0), EFAR: at(BLINK_D + NEAR), MATE: at(BLINK_D - NEAR), EBACK: at(-NEAR)}
        R.place(home)

        def blink(hyper=False):
            """place the scene, fill, blink -> (hp0, trace up to RETURN_AT ticks after the arrival, arrival index or None)"""
            r = R.place(scene); hp0 = {i: int(r.pl[i].hp) for i in who.values()}
            inst.setup(super_fill=[0], hyper_fill=[0] if hyper else []); R.step(ticks=1)
            if hyper: R.step({0: (-1, 4, fwd, 0.0)}, 1)
            r, tr = R.watch(40, who.values(), {0: (-1, 2, fwd, sd)})
            k_ = next((j for j, s in enumerate(tr) if np.hypot(s[1] - ax, s[2] - ay) > 1000), None)
            print(f"gigi_check: blink{' (hypercharged)' if hyper else ''}: charge {int(r.pl[0].super_charge)}/{int(r.pl[0].super_max)}, "
                  f"moved at tick +{tr[k_][0] - tr[0][0] if k_ is not None else None} to "
                  f"{tr[k_ if k_ is not None else -1][1:3]} (start {int(ax)},{int(ay)})", flush=True)
            if k_ is not None:   # watch on to RETURN_AT ticks after the arrival
                left = RETURN_AT - (tr[-1][0] - tr[k_][0])
                if left > 0: tr += R.watch(left, who.values())[1]
            return hp0, tr, k_

        def moved(tr, k_): return float(np.hypot(tr[k_][1] - ax, tr[k_][2] - ay)) if k_ is not None else 0.0

        def recast(hp, wait=0):
            """(wait ticks, then) the recast -> (HP of each just before it, trace)"""
            if wait: hp = dict(R.watch(wait, who.values())[1][-1][3])
            r, tr = R.watch(40, who.values(), {0: (-1, 2, fwd, 0.0)})
            return hp, tr

        # 1-2. blink (no hit on arrival), recast inside the window (back to the start, hit where she leaves)
        hp0, tr, k_ = blink()
        lost = {n: losses(tr[k_ - 1][3][i] if k_ else hp0[i], [s[3][i] for s in tr[k_:]]) if k_ is not None else [] for n, i in who.items()}
        fails["blink: no damage on arrival"] = judge_blink(moved(tr, k_), lost)
        hp1, tr2 = recast(dict(tr[-1][3]))
        back = float(np.hypot(tr2[-1][1] - ax, tr2[-1][2] - ay)) if k_ is not None else None
        lost2 = {n: losses(hp1[i], [s[3][i] for s in tr2]) for n, i in who.items()}
        print(f"gigi_check: arrival losses {lost}; recast at +{RETURN_AT} (charge {tr[-1][4]}): {back} u from the start, "
              f"losses {lost2}, charge after {tr2[-1][4]}", flush=True)
        fails["recast in the window: back, hit where she leaves, super spent"] = judge_return(back, lost2, tr2[-1][4])

        # 3. recast after the window
        hp0, tr, k_ = blink()
        hp1, tr3 = recast(dict(tr[-1][3]), LATE_AT - RETURN_AT)
        back = float(np.hypot(tr3[-1][1] - ax, tr3[-1][2] - ay)) if k_ is not None else None
        lost3 = {n: losses(hp1[i], [s[3][i] for s in tr3]) for n, i in who.items()}
        print(f"gigi_check: recast at +{LATE_AT}: {back} u from the start, losses {lost3}, charge {tr3[-1][4]}", flush=True)
        fails["recast after the window: nothing, super spent"] = judge_return(back, lost3, tr3[-1][4], want_hit=False)

        # 4. hypercharged: hit on arrival and on return
        hp0, tr, k_ = blink(hyper=True)
        arr = losses(hp0[EFAR], [s[3][EFAR] for s in tr]); hp1, tr4 = recast(dict(tr[-1][3]))
        ret = losses(hp1[EFAR], [s[3][EFAR] for s in tr4])
        rear = losses(hp0[EBACK], [s[3][EBACK] for s in tr + tr4])
        print(f"gigi_check: hypercharged: arrival enemy losses {arr} on arrival, {ret} on return; enemy at the start {rear}; "
              f"mate {losses(hp0[MATE], [s[3][MATE] for s in tr + tr4])}", flush=True)
        fails["hypercharged: hit on arrival and on return"] = judge_hyper(moved(tr, k_), arr, ret, rear)

        # the trait (not judged: open): a Piper bullet passing her should charge her super
        sx, sy = at(SHOT_D)
        r = R.place({**home, 0: at(0), PIPER: (sx, sy)})
        for _ in range(10): r = R.step()
        c0, h0 = int(r.pl[0].super_charge), int(r.pl[0].hp)
        aim = float(np.degrees(np.arctan2(ay - dx * SHOT_SIDE - sy, ax - dy * SHOT_SIDE - sx)))   # at a point SHOT_SIDE beside her...
        aim = float(np.degrees(np.arctan2((ay + dx * SHOT_SIDE) - sy, (ax - dy * SHOT_SIDE) - sx)))
        R.step({PIPER: (-1, 1, aim, 1.0)}, 1); shots = set()
        for _ in range(20):
            r = R.step(); st = SA.parse_state(inst.state_bytes())
            shots |= set() if st is None else {int(p[0]) for p in st["pj"] if int(p[2]) == PIPER}
        gain, hit = int(r.pl[0].super_charge) - c0, h0 - int(r.pl[0].hp)
        print(f"gigi_check: Piper bullet {SHOT_SIDE} u beside her: super charge {c0} -> {int(r.pl[0].super_charge)} "
              f"of {int(r.pl[0].super_max)}, HP loss {hit}, Piper projectiles seen {len(shots)}: "
              f"{'; '.join(judge_trait(gain, hit, c0 >= int(r.pl[0].super_max))) or 'charged'} (open, not judged)", flush=True)

        # 5. the spin's speed-up (back along the corridor, then forward spinning)
        R.place({**home, 0: at(0)}); d = dir_of(dx, dy)
        plain = R.walk(d, 6, 0, fwd)
        R.place({**home, 0: at(0)})
        spin = R.walk(d, 6, 1, fwd)
        print(f"gigi_check: walk {plain:.0f} u/s, spinning {spin:.0f} u/s", flush=True)
        fails["spin: faster walk"] = judge_spin(spin / max(1.0, plain))

        # 6. A Helping Hand (second battle): the blink heals her
        from gear_check import card_id
        want = heal_value(); div["star"] = {0: card_id(HEAL_CARD)}
        inst.reset(93600401 + a.seed, gas=0, flags=0, native_mask=0, obs_mask=0, div=div)
        R = Run(inst); R.step(ticks=10); R.place(home)
        R.place({**home, 0: at(0), EFAR: at(250)})
        back = (fwd + 360.0) % 360.0 - 180.0   # the aim from ahead of her back at her, in -180..180
        for _ in range(10): r = R.step()
        hp_shot = [int(r.pl[0].hp)]
        for _ in range(2):   # two point-blank shells at her (5 x 600); she is not moved after them (a placement may heal)
            R.step({EFAR: (-1, 1, back, 1.0)}, 1)
            for _ in range(8): r = R.step()
            hp_shot.append(int(r.pl[0].hp))
        print(f"gigi_check: A Helping Hand: her HP before / after each shell {hp_shot}", flush=True)
        hb, mx = int(r.pl[0].hp), int(r.pl[0].max_hp)
        inst.setup(super_fill=[0]); R.step(ticks=1)
        r, tr = R.watch(40, [0], {0: (-1, 2, fwd, sd)})
        hs = [hb] + [s[3][0] for s in tr]
        k_ = next((j for j, s in enumerate(tr) if np.hypot(s[1] - ax, s[2] - ay) > 1000), None)
        jump = max([hs[j + 1] - hs[j] for j in range(len(hs) - 1)] or [0])
        print(f"gigi_check: A Helping Hand: HP {hb}/{mx} before the blink, moved at tick +{tr[k_][0] - tr[0][0] if k_ is not None else None}, "
              f"biggest HP rise {jump} (card {want}), HP after {hs[-1]}", flush=True)
        fails["A Helping Hand: the blink heals her"] = (judge_heal(jump, mx - hb, want) if k_ is not None
                                                         else ["the blink did not happen: the scene is void"])
    finally:
        inst.close()
    bad = 0
    for k_, v in fails.items():
        print(("FAIL " if v else "ok   ") + k_ + ("" if not v else ": " + "; ".join(v))); bad += bool(v)
    print("gigi_check: %d of %d scenes ok" % (len(fails) - bad, len(fails)))
    sys.exit(1 if bad else 0)


def _check():
    assert losses(100, [100, 90, 95, 80]) == [10, 15] and losses(5, []) == []
    assert judge_blink(1790, {"a": [], "b": []}) == [] and len(judge_blink(1790, {"a": [2600], "b": []})) == 1
    assert len(judge_blink(200, {"a": []})) == 1
    ok = {"arrival enemy": [2600], "teammate at the arrival": [], "enemy at the start": []}
    assert judge_return(30, ok, 0) == [] and len(judge_return(1700, ok, 0)) == 1 and judge_return(None, ok, 0)
    assert len(judge_return(30, ok, 4000)) == 1 and len(judge_return(30, {**ok, "arrival enemy": []}, 0)) == 1
    assert len(judge_return(30, {**ok, "enemy at the start": [2600]}, 0)) == 1 and len(judge_return(30, {**ok, "arrival enemy": [2600, 2600]}, 0)) == 1
    none = {n: [] for n in ok}
    assert judge_return(1800, none, 0, False) == [] and len(judge_return(40, none, 0, False)) == 1
    assert len(judge_return(1800, ok, 0, False)) == 1 and len(judge_return(1800, none, 4000, False)) == 1
    assert judge_hyper(1800, [2600], [3000], []) == [] and len(judge_hyper(1800, [2600], [], [])) == 1
    assert len(judge_hyper(1800, [2600], [2600], [10])) == 1 and len(judge_hyper(100, [2600], [2600], [])) == 1
    assert judge_trait(240, 0) == [] and len(judge_trait(0, 0)) == 1 and len(judge_trait(240, 500)) == 1 and judge_trait(0, 0, True)
    assert judge_spin(1.33) == [] and len(judge_spin(1.0)) == 1
    assert judge_heal(2400, 6000, 2400) == [] and judge_heal(1000, 1000, 2400) == [] and len(judge_heal(0, 6000, 2400)) == 1
    assert judge_heal(0, 100, 2400) and len(judge_heal(2400, 1000, 2400)) == 1
    try: assert heal_value() == 2400   # Value1 1200 at power 11
    except (OSError, KeyError, StopIteration): print("gigi_check: no game tables, the heal value is not checked")
    assert BLINK_D + NEAR < 3600 and NEAR < 1200 and RETURN_AT < WINDOW < LATE_AT and SHOT_D <= 3600
    sp = [(0, 0, [(1, 0), (0, 1)]), (0, 0, [(0, 1), (-1, 0), (0, -1)])]
    assert lane(sp) == (1, (0, 1)) and dir_of(1, 0) == 0 and dir_of(0, 1) == 4
    print("gigi_check ok: judging (arrival, return, window, hypercharge, trait, spin, blink heal), lane pick, scene distances")


if __name__ == "__main__":
    main()
