"""Live check of the sp1 star powers and Amber's bush burn (engine/native/loader/starfx.c, hyper.c's heal and spawn wrappers,
superfix_status.c oil_ignite). One boot, battles on super_audit.MAP (storm off, every native AI off, every brawler on its own
team), each card's carrier next to a control of the same brawler without it, on an open lane of LANE tiles; a Shelly
(super_audit.FILLER) beside the lane is the shooter whose point-blank shot measures the damage a brawler takes:
  1. Protective Pirouette (Whirlwind_unique_2, Value2 35): Carl's shot cost during his super is (100 - V2) % of the control's;
  2. Batting Stance (Baseball_unique_2, Value 20): Bibi's cost with a full Home Run bar (REST idle ticks) is (100 - V1) % of the
     control's (the bar fills 50 a tick in this build and no swing empties it: libg's spend is compiled out, so the empty-bar
     side cannot be staged);
  3. Home Run (Baseball_unique, its status BaseballStarPowerSpeedBoost SpeedBoostPercent 12): Bibi walks 1.12 x the control's
     distance with a full bar;
  4. Honeycomb (BeeSniper_unique_2, Value 30): after her shot hit a target, Bea's cost is (100 - V1) % of the control's; after
     her next shot (at nobody), equal;
  5. Positive Feedback (ElectroSniper_unique, Value 20, Value2 20 ticks): right after her bolt hit a target Belle's cost is
     (100 - V1) % of the control's; GAP ticks later, equal;
  6. Extra Toxic (Crow_unique, its status CrowCrippleSP DamageReducePercent 15): a Shelly hit by the carrier's daggers deals
     (100 - 15) % of her plain shot to a target; hit by the control's daggers, her plain shot;
  7. Malaise (SnakeOil_unique, Value 75, Value2 180 ticks): a Shelly hit by the carrier's super gets regen heals (libg's
     regen goes through the heal 0xb41554) of at most (100 - V1) % (+ HEAL_SLACK) of one hit by the control's super, over
     the REGEN window;
  8. Magnum Special (Gunslinger_unique_2, Value 3 range units = 300 u): of targets FARS tiles away (GunslingerWeapon
     CastingRange 27 = 9 tiles) the carrier's volley hits a farther one than the control's, and reaches a target NEAR tiles
     away no later;
  9. Amber's lit oil burns bushes: her flask on a bush field (status_check.bush_spot), lit by her flames, leaves fewer bush
     tiles within BURN_R tiles of it.
NB_STAR_FX=0 (--host-args no, the environment) turns starfx.c off: scenes 1-8 then fail (what the host did before).
python -m checks.sp1_check            python -m checks.sp1_check --check   (no host: the judging rules)"""
import sys
import numpy as np
from checks import super_audit as SA
from checks import charge_check as CC
from checks import check_scene as CS
from checks.bolt_check import find_lane
from checks.gear_check import ratio_ok

TILE = SA.TILE
LANE = 13              # open tiles in a row (Colt's 10-tile target)
TOL = 0.06             # a cost within 6 % of its number (pellet rounding)
SPEED_TOL = 0.06       # star_check's walk tolerance
HEAL_SLACK = 0.10      # 7: the cut heal may be this share of the control's above (100 - V1) %
REST = 80              # 2-3: idle ticks for Bibi's bar (fills 2 s after full ammo)
WALK = 20              # 3: ticks walked
GAP = 40               # 5: ticks after the hit for the second shot (past Value2 20)
SHOT_WATCH = 10        # ticks watched after a Shelly's shot
HIT_WATCH = 24         # ticks watched for a projectile hit
REGEN = (20, 170)      # 7: ticks after the super over which the regain is summed (Malaise lasts 180)
FARS = (9.5, 10.0, 10.5, 11.0, 11.5)   # 8: target distances (tiles) for the farthest hit
NEAR = 9.0             # 8: the target distance (tiles) for the first hit's tick
BURN_R = 3             # 9: tiles around the bush spot counted
SEED = 95100000
CARDS = {"Whirlwind_unique_2": (60, 35), "Baseball_unique_2": (20, 0), "Baseball_unique": (100, 0), "BeeSniper_unique_2": (30, 0),
         "ElectroSniper_unique": (20, 20), "Crow_unique": (15, 0), "SnakeOil_unique": (75, 180), "Gunslinger_unique_2": (3, 0)}
HR_SPEED_PCT = 12      # status_effects_logic BaseballStarPowerSpeedBoost SpeedBoostPercent
CRIPPLE_PCT = 15       # status_effects_logic CrowCrippleSP DamageReducePercent


def near(v, want, tol=TOL): return abs(v - want) <= tol * want


def judge_cost(got, plain, cut, what):
    """a shot's cost got against the control's plain cost with cut % off (0: equal)"""
    if got <= 0 or plain <= 0: return [f"{what}: shot missed ({got} / {plain})"]
    want = plain * (100 - cut) / 100
    return [] if near(got, want) else [f"{what}: cost {got}, control {plain} (want ~{int(want)}: {cut} % less)"]


def judge_walk(got, base, pct, what):
    ok, t = ratio_ok(got, base, 1 + pct / 100, SPEED_TOL)[:2]
    return [] if ok else [f"{what}: walked {got:.0f} vs {base:.0f} (want x {1 + pct / 100:.2f}; {t})"]


def judge_regain(cut_heals, plain_heals, cut):
    """7: the regen heals (each one, before the target is full again) of the carrier's target against the control's: the
    largest of the first against the largest of the second"""
    if not plain_heals or not cut_heals: return [f"no regen heals: carrier {cut_heals}, control {plain_heals}"]
    lim = max(plain_heals) * ((100 - cut) / 100 + HEAL_SLACK)
    return [] if max(cut_heals) <= lim else [f"heals {cut_heals} vs the control's {plain_heals} (want <= {int(lim)}: {cut} % less healing)"]


def heals(h0, tr):
    """the positive hp steps of a watch, the last one left out (it may stop at max hp)"""
    return [d for _, d in CS.deltas(h0, tr) if d > 0][:-1]


def judge_far(carrier, control):
    """8: the farthest target distance (tiles) the carrier's volley hit against the control's: at least one step farther"""
    return [] if carrier > control > 0 else [f"farthest hit {carrier} tiles, the control's {control}"]


def losses(h0, tr): return sum(-d for _, d in CS.deltas(h0, tr) if d < 0)


class Run(CC.Run):
    def setup_lane(self, L, park): self.L, self.park = L, park

    def side(self, k=0.0):
        """the tile beside lane tile k (open: find_lane asks for open tiles on both sides)"""
        x, y = self.L.at(k); return (x + self.L.dy * TILE, y - self.L.dx * TILE)

    def watch(self, i, n):
        tr = []; r = None
        for _ in range(n): r = self.step(ticks=1); tr.append((int(r.tick), int(r.pl[i].hp) if r.pl[i].alive else 0))
        return r, tr

    def ammo(self, i, need=1000):
        r = self.step(ticks=1)
        for _ in range(60):
            if r.pl[i].ammo >= need: break
            r = self.step(ticks=1)
        return r

    def fire(self, i, aim, watch_i, n=HIT_WATCH, until_hit=False):
        """player i's main attack at aim, then watch player watch_i n ticks -> (its hp loss, the tick of the first loss or None)"""
        r = self.ammo(i); h0 = int(r.pl[watch_i].hp); f = int(self.step({i: CS.act(CS.ATTACK, aim, 0.5)}, 1).tick)
        tr = []
        for _ in range(n):
            r = self.step(ticks=1); tr.append((int(r.tick), int(r.pl[watch_i].hp) if r.pl[watch_i].alive else 0))
            if until_hit and tr[-1][1] < h0: break
        d = CS.deltas(h0, tr); first = next((t - f for t, x in d if x < 0), None)
        return losses(h0, tr), first

    def shot(self, s, v):
        """Shelly s (already in place) fires at v -> the hp v lost"""
        r = self.ammo(s); P = {k: (float(r.pl[k].x), float(r.pl[k].y)) for k in (s, v)}
        aim = CS.aim_of(P[v][0] - P[s][0], P[v][1] - P[s][1]); h0 = int(r.pl[v].hp)
        self.step({s: CS.act(CS.ATTACK, aim, 0.5)}, 1); r, tr = self.watch(v, SHOT_WATCH)
        return losses(h0, tr)

    def walked(self, i, n=WALK):
        r = self.step(ticks=1); x0, y0 = float(r.pl[i].x), float(r.pl[i].y)
        for _ in range(n): r = self.step({i: (self.L.md, 0, 0.0, 0.0)}, 1)
        self.step(ticks=1); return float(np.hypot(r.pl[i].x - x0, r.pl[i].y - y0))

    def rest(self, n):
        for _ in range(n): self.step(ticks=1)


def main():
    a = CS.args(__doc__)
    if a.check: return _check()
    from checks.gear_check import card_id
    from nbpc import diversity as D
    from checks import status_check as SC
    rows = {r["Name"]: r for r in D._rows("cards.csv") if r["Name"] in CARDS}
    for n, (v1, v2) in CARDS.items():   # the numbers the judging uses are the table's
        assert int(rows[n]["Value"] or 0) == v1 and int(rows[n]["Value2"] or 0) == v2, (n, rows[n]["Value"], rows[n]["Value2"])
    g = CC.grid(); spots = SA.find_spots(SA.MAP)
    lane = find_lane(g, n=LANE, avoid=[(int(sx // TILE), int(sy // TILE)) for sx, sy, _ in spots[1:]])
    if not lane: sys.exit(f"{SA.MAP}: no open lane of {LANE} tiles")
    L = CS.Lane(*lane); park = {i: spots[i][:2] for i in range(10)}
    inst, secs = CS.boot("sp1", a.host_args)
    print("sp1_check: host ready in %.0f s, lane %s" % (secs, lane), flush=True)
    fails = {}

    def battle(k, names, star):
        dv = CS.div(names + [SA.FILLER] * (10 - len(names))); dv["star"] = {i: card_id(c) for i, c in star.items()}
        R = CS.battle(inst, SEED + a.seed + k, dv, Run); R.setup_lane(L, park); R.place(dict(park)); return R

    def at0(R, v, s=9):
        """v on lane tile 0, the shooter s beside it, the rest parked"""
        R.place({**park, v: L.at(0), s: R.side(0)})
    try:
        # 1-5: the damage-taken cards; the shooter is player 9 (a Shelly), the target of Bea's / Belle's shots player 8
        R = battle(1, ["Whirlwind", "Whirlwind", "Baseball", "Baseball", "BeeSniper", "BeeSniper", "ElectroSniper", "ElectroSniper"],
                   {0: "Whirlwind_unique_2", 2: "Baseball_unique_2", 4: "BeeSniper_unique_2", 6: "ElectroSniper_unique"})
        plain = {}
        for c in (1, 3, 5, 7): at0(R, c); plain[c] = R.shot(9, c)
        print(f"sp1_check: plain costs (controls 1 / 3 / 5 / 7): {plain}", flush=True)
        at0(R, 0); R.cast(0, L.aim, 0.0); R.rest(4); got = R.shot(9, 0)
        print(f"sp1_check: Carl in his super: cost {got}", flush=True)
        fails["Protective Pirouette: 35 % less in the super"] = judge_cost(got, plain[1], 35, "spinning")
        at0(R, 2); R.rest(REST); full = R.shot(9, 2)
        print(f"sp1_check: Bibi: cost {full} with a full bar", flush=True)
        fails["Batting Stance: 20 % less with a full bar"] = judge_cost(full, plain[3], 20, "full bar")
        R.place({**park, 4: L.at(0), 8: L.at(3), 9: R.side(0)}); hit, _ = R.fire(4, L.aim, 8, until_hit=True); ch = R.shot(9, 4)
        R.fire(4, L.aim + 180, 4, n=4); un = R.shot(9, 4)
        print(f"sp1_check: Bea: her shot took {hit}; cost {ch} charged, {un} after her next shot", flush=True)
        fails["Honeycomb: 30 % less while charged"] = ([] if hit > 0 else ["her shot missed"]) + judge_cost(ch, plain[5], 30, "charged") + \
            judge_cost(un, plain[5], 0, "after the next shot")
        R.place({**park, 6: L.at(0), 8: L.at(3), 9: R.side(0)}); R.ammo(9); hit, _ = R.fire(6, L.aim, 8, until_hit=True); fb = R.shot(9, 6)
        R.rest(GAP); late = R.shot(9, 6)
        print(f"sp1_check: Belle: her bolt took {hit}; cost {fb} right after, {late} {GAP} ticks later", flush=True)
        fails["Positive Feedback: 20 % less after a hit"] = ([] if hit > 0 else ["her bolt missed"]) + judge_cost(fb, plain[7], 20, "after the hit") + \
            judge_cost(late, plain[7], 0, f"{GAP} ticks later")

        # 3: Home Run's speed
        R = battle(2, ["Baseball", "Baseball"], {0: "Baseball_unique"})
        out = {}
        for c in (0, 1): R.place({**park, c: L.at(0)}); R.rest(REST); out[c] = R.walked(c)
        print(f"sp1_check: Bibi walks {out[0]:.0f} with a full bar, the control {out[1]:.0f}", flush=True)
        fails["Home Run: 12 % faster with a full bar"] = judge_walk(out[0], out[1], HR_SPEED_PCT, "full bar")

        # 6: Extra Toxic. Shelly 9 shoots target 8 (lane tile 0) from tile 1; Crow 0 / 1 throws at her from tile 4
        R = battle(3, ["Crow", "Crow"], {0: "Crow_unique"})
        res = {}
        for c, s in ((0, 9), (1, 7)):   # a Shelly of her own for each Crow (the status outlasts the scene)
            R.place({**park, 8: L.at(0), s: L.at(1), c: L.at(4)}); base = R.shot(s, 8)
            R.place({**park, 8: L.at(0), s: L.at(1), c: L.at(4)}); hit, _ = R.fire(c, L.aim + 180, s, until_hit=True)
            R.teleport({8: L.at(0)}); R.step(ticks=2); res[c] = (base, hit, R.shot(s, 8))
        print(f"sp1_check: Extra Toxic (plain, dagger hit, shot after): carrier {res[0]}, control {res[1]}", flush=True)
        fails["Extra Toxic: 15 % less from a poisoned Shelly"] = ([] if res[0][1] > 0 and res[1][1] > 0 else ["a dagger missed"]) + \
            judge_cost(res[0][2], res[0][0], CRIPPLE_PCT, "carrier's victim") + judge_cost(res[1][2], res[1][0], 0, "control's victim")

        # 7: Malaise: Byron 0 / 1 supers Shelly 8 / 9 four tiles away, then the Shelly's regain over REGEN
        R = battle(4, ["SnakeOil", "SnakeOil"], {0: "SnakeOil_unique"})
        reg = {}
        for c, t in ((0, 8), (1, 9)):
            r = R.place({**park, c: L.at(0), t: L.at(4)}); h0 = int(r.pl[t].hp)
            R.cast(c, L.aim, 4 * TILE / 2200); r, tr = R.watch(t, REGEN[1])
            low = min(hp for _, hp in tr[:REGEN[0]]); reg[c] = (h0 - low, heals(low, tr[REGEN[0]:]))
        print(f"sp1_check: Malaise (super damage, regen heals): carrier {reg[0]}, control {reg[1]}", flush=True)
        fails["Malaise: 75 % less healing after the super"] = ([] if reg[0][0] > 0 and reg[1][0] > 0 else ["a super missed"]) + \
            judge_regain(reg[0][1], reg[1][1], 75)

        # 8: Magnum Special
        R = battle(5, ["Gunslinger", "Gunslinger"], {0: "Gunslinger_unique_2"})
        far, first = {}, {}
        for c in (0, 1):
            dm = {}
            for k in FARS: R.place({**park, c: L.at(0), 8: L.at(k)}); dm[k], _ = R.fire(c, L.aim, 8)
            far[c] = (max([k for k in FARS if dm[k] > 0], default=0), dm)
            R.place({**park, c: L.at(0), 8: L.at(NEAR)}); _, first[c] = R.fire(c, L.aim, 8, until_hit=True)
        print(f"sp1_check: Magnum Special: farthest hit (damage by tiles) carrier {far[0]}, control {far[1]}; first hit at {NEAR} "
              f"tiles after {first[0]} / {first[1]} ticks", flush=True)
        fails["Magnum Special: farther and faster"] = judge_far(far[0][0], far[1][0]) + \
            ([] if first[0] is not None and first[1] is not None and first[0] <= first[1] else [f"first hits {first}"])

        # 9: Amber's bush burn
        sp = SC.bush_spot(SA.MAP)
        R = battle(6, ["FireDude"], {})
        (ox, oy), (bx, by) = sp; tx, ty = int(bx // TILE), int(by // TILE); d = (bx - ox) / TILE
        def bushes():
            t = R.tiles(); return int(np.isin(t[ty - BURN_R:ty + BURN_R + 1, tx - BURN_R:tx + BURN_R + 1], list(SC.BUSH_TILES)).sum())
        R.place({**park, 0: (ox, oy)}); b0 = bushes()
        R.cast(0, 0.0, d * TILE / 2200); R.rest(20)
        for _ in range(3): R.fire(0, 0.0, 0, n=6)
        R.rest(10); b1 = bushes()
        print(f"sp1_check: Amber: bush tiles within {BURN_R} of the flask {b0} -> {b1}", flush=True)
        fails["Amber: lit oil burns bushes"] = [] if b0 > 0 and b1 < b0 else [f"bush tiles {b0} -> {b1}"]
    finally:
        inst.close()
    CS.report(fails, "sp1_check")


def _check():
    assert judge_cost(650, 1000, 35, "x") == [] and len(judge_cost(1000, 1000, 35, "x")) == 1 and len(judge_cost(0, 1000, 35, "x")) == 1
    assert judge_cost(1000, 1000, 0, "x") == [] and len(judge_cost(800, 1000, 0, "x")) == 1
    assert judge_walk(1120, 1000, 12, "x") == [] and len(judge_walk(1000, 1000, 12, "x")) == 1 and judge_walk(1000, 1000, 0, "x") == []
    assert judge_regain([90, 90], [360, 360], 75) == [] and len(judge_regain([360], [360, 360], 75)) == 1 and len(judge_regain([], [360], 75)) == 1
    assert heals(100, [(1, 90), (2, 120), (3, 150), (4, 160)]) == [30, 30] and judge_far(10.5, 10.0) == [] and len(judge_far(10.0, 10.0)) == 1
    assert len(judge_far(10.0, 0)) == 1
    assert losses(100, [(1, 90), (2, 95), (3, 80)]) == 25
    assert set(CARDS) == {"Whirlwind_unique_2", "Baseball_unique_2", "Baseball_unique", "BeeSniper_unique_2", "ElectroSniper_unique",
                          "Crow_unique", "SnakeOil_unique", "Gunslinger_unique_2"}
    assert REGEN[1] <= CARDS["SnakeOil_unique"][1] and GAP > CARDS["ElectroSniper_unique"][1] and max(FARS) + 1 < LANE
    try:
        from nbpc import diversity as D
        rows = {r["Name"]: r for r in D._rows("cards.csv") if r["Name"] in CARDS}
        assert all(int(rows[n]["Value"] or 0) == v1 and int(rows[n]["Value2"] or 0) == v2 for n, (v1, v2) in CARDS.items())
        st = {r["Name"]: r for r in D._rows("status_effects_logic.csv") if r["Name"] in ("BaseballStarPowerSpeedBoost", "CrowCrippleSP")}
        assert int(st["BaseballStarPowerSpeedBoost"]["SpeedBoostPercent"]) == HR_SPEED_PCT and int(st["CrowCrippleSP"]["DamageReducePercent"]) == CRIPPLE_PCT
        tables = "the card and status numbers"
    except (OSError, KeyError, StopIteration):
        tables = "no game tables: the numbers are not checked"
    print("sp1_check ok: judging (cost, walk, regain), HP deltas, " + tables)


if __name__ == "__main__":
    main()
