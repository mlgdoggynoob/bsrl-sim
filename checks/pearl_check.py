"""Live check of Pearl's Heat (Cooker, bsrl-sim #113; engine/native/loader/superfix_status.c superfix_heat_*, starfx.c).
libg keeps her Heat bar (bar_fix.c: CharacterData UniqueProperty 17 -> bar type 6, max UniquePropertyValue1 9000), fills it
50 a tick (0xb420ac) and adds Heat x UniquePropertyValue2 (75) / max to her damage percent (0xb4b660); the host spends it:
each cookie (CookerProjectile CustomUniquePropertyValue -380) and her super (all of it, after giving its hits the same
percent). One boot, battles on super_audit.MAP (storm off, every native AI off), Pearl (player 0) on an open lane, Shelly
targets (super_audit.FILLER), a fresh one in front of her for each volley or super:
  1. full Heat (REST idle ticks): her first cookie deals W x (100 + 75) / 100 (W: CookerWeapon Damage 280 x the power level);
  2. Heat is spent: within a volley the cookies fall (the last at least FADE x W under the first), and over VOLLEYS volleys
     back to back each volley's first cookie is at least STEP x W under the one before;
  3. Heat comes back: after REST idle ticks the first cookie is at full Heat again;
  4. super at full Heat: CookerUltiExplosion Damage 1550 x the power level x (100 + 75) / 100, and her next cookie is near W
     (the bar emptied: only the Heat refilled since the cast, 50 a tick);
  5. a super right after a super: near the base damage (the same refill bound);
  6. (second battle, Heat Retention, Cooker_unique: "Super will consume 50% less Heat") a full-Heat super, then her next
     cookie is at Value1 % of the Heat (plus the refill);
  7. (third battle, Heat Shield, Cooker_unique_2: "While the Heat is over 80%, reduce damage taken by 20%") a Shelly's
     point-blank shot costs her (100 - Value2) % at full Heat of what the same shot costs once her volleys spent the Heat.
python -m checks.pearl_check            python -m checks.pearl_check --check   (no host: the judging rules, the Heat percent)"""
import sys
from checks import super_audit as SA
from checks import charge_check as CC
from checks import check_scene as CS
from checks.bolt_check import find_lane

TILE = SA.TILE
PEARL_HP1 = 4300       # characters.csv Cooker Hitpoints (max HP / this = the power level's damage scale)
W_DMG = 280            # CookerWeapon Damage (power 1)
S_DMG = 1550           # CookerUltiExplosion Damage (power 1)
HEAT_MAX = 9000        # Cooker UniquePropertyValue1 (bar_fix.c bar type 6 max)
HEAT_PCT = 75          # Cooker UniquePropertyValue2: damage % at a full bar (libg 0xb4b660)
HEAT_TICK = 50         # libg's fill per tick (0xb420ac, no card)
HEAT_SHOT = 380        # CookerProjectile CustomUniquePropertyValue -380: Heat per cookie
KEEP_CARD, SHIELD_CARD = "Cooker_unique", "Cooker_unique_2"   # Heat Retention (Value 50), Heat Shield (Value 80, Value2 20)
TOL = 0.06             # a damage within 6 % of its number (integer rounding)
FADE = 0.08            # 2: a full-Heat volley's last cookie this x W under its first (5 x 380 spent, 10 ticks refilled: 0.12)
STEP = 0.05            # 2: each back-to-back volley's first cookie this x W under the one before (6 x 380 - 24 ticks: 0.09)
VOLLEYS = 3            # 2: volleys back to back (3 ammo)
REST = 200             # 1, 3: idle ticks (an empty bar is full after 9000 / 50 = 180)
SPEND = 3              # 7: volleys at nobody that take her Heat under 80 % before the second shot (3 x 6 x 380 spent)
BURN_TICKS = 14        # 7: ticks stepped after each of them (ActiveTime 650 ms)
LANE = 6               # open tiles in a row: Pearl at 0, the target at TGT_AT
TGT_AT = 1.5           # tiles ahead of Pearl her target stands (all 6 cookies of the 40 degree fan hit it)
SHOT_AT = 1.0          # 7: the Shelly that shoots her this many tiles ahead (point blank: every pellet hits)
VOLLEY_WATCH = 16      # ticks watched after a fire (6 cookies 2 ticks apart, 4000 u/s)
SUPER_WATCH = 30       # ticks watched after a super (CastingTime 300 ms)
SHOT_WATCH = 10        # 7: ticks watched after the Shelly's shot
NAMES = ["Cooker"] + [SA.FILLER] * 9
SEED = 94100000        # the battle's seed (+ --seed)


def pct(heat):
    """libg's damage percent at this Heat (0xb4b660: 100 + Heat x 75 / max, integer)"""
    return 100 + max(0, min(HEAT_MAX, heat)) * HEAT_PCT // HEAT_MAX


def near(v, want, tol=TOL): return abs(v - want) <= tol * want


def within(v, base, lo, hi):
    """v between base at Heat lo and base at Heat hi (with TOL)"""
    return base * pct(lo) / 100 * (1 - TOL) <= v <= base * pct(hi) / 100 * (1 + TOL)


def judge_full(first, w):
    """1 / 3: the first cookie of a volley at full Heat"""
    want = w * pct(HEAT_MAX) // 100
    return [] if near(first, want) else [f"first cookie {first} (want ~{want} at full Heat, {w} with none)"]


def judge_spent(vs, w):
    """2: the cookie losses of back-to-back volleys, the first at full Heat"""
    if len(vs) < 2 or any(len(v) < 2 for v in vs): return [f"volleys missed: {vs}"]
    bad = []
    if vs[0][-1] > vs[0][0] - FADE * w: bad.append(f"first volley {vs[0]}: the last cookie not {int(FADE * w)} under the first")
    firsts = [v[0] for v in vs]
    if any(b > a - STEP * w for a, b in zip(firsts, firsts[1:])): bad.append(f"first cookies {firsts}: not {int(STEP * w)} lower each volley")
    return bad


def judge_after(cookie, w, keep, gap):
    """4 / 6: the first cookie gap ticks after a full-Heat super that left keep % of the bar"""
    lo = HEAT_MAX * keep // 100
    if cookie and within(cookie, w, lo, lo + gap * HEAT_TICK): return []
    return [f"cookie {gap} ticks after the super {cookie} (want {int(w * pct(lo) / 100)}..{int(w * pct(lo + gap * HEAT_TICK) / 100)}: "
            f"{keep} % of the Heat kept + the refill)"]


def judge_super(dmg, s):
    """4 / 6: the super at full Heat"""
    want = s * pct(HEAT_MAX) // 100
    return [] if near(dmg, want) else [f"super {dmg} at full Heat (want ~{want}, {s} with none)"]


def judge_again(dmg, s, gap):
    """5: a super gap ticks after a super (Heat: at most the refill)"""
    return [] if within(dmg, s, 0, gap * HEAT_TICK) else [f"second super {dmg} (want {s}..{int(s * pct(gap * HEAT_TICK) / 100)}: the first emptied the Heat)"]


def judge_shield(full, low, red):
    """7: the shot's cost at full Heat and under 80 % (red: the card's Value2 %)"""
    if full <= 0 or low <= 0: return [f"shots missed: {full} at full Heat, {low} under 80 %"]
    want = low * (100 - red) / 100
    return [] if near(full, want) else [f"shot cost {full} at full Heat, {low} under 80 % (want ~{int(want)}: {red} % less)"]


def cookies(h0, tr):
    """the HP losses of a watch (one per cookie hit) -> [loss, ...] in order"""
    return [-d for _, d in CS.deltas(h0, tr) if d < 0]


class Pearl(CC.Run):
    """the scenes' runner: Pearl (player 0) on lane tile 0, the Shellys parked off the lane, a fresh one per volley"""
    def setup_lane(self, L, park):
        self.L, self.park, self.next_t = L, park, 1

    def target(self):
        """the next Shelly (1..6 in turn) TGT_AT ahead of Pearl, the last one back to its spot -> its index"""
        i = self.next_t; self.next_t = self.next_t % 6 + 1
        self.place({**self.park, 0: self.L.at(0), i: self.L.at(TGT_AT)}); return i

    def watch(self, i, n):
        tr = []; r = None
        for _ in range(n): r = self.step(ticks=1); tr.append((int(r.tick), int(r.pl[i].hp) if r.pl[i].alive else 0))
        return r, tr

    def volley(self, wait_ammo=True):
        """a fresh target, her main attack once she has a bar of ammo (wait_ammo) -> (its cookie losses, the fire tick)"""
        t = self.target(); r = self.step(ticks=1)
        for _ in range(40 if wait_ammo else 0):
            if r.pl[0].ammo >= 1000: break
            r = self.step(ticks=1)
        h0 = int(r.pl[t].hp); f = int(self.step({0: CS.act(CS.ATTACK, self.L.aim, 0.5)}, 1).tick)
        r, tr = self.watch(t, VOLLEY_WATCH)
        return cookies(h0, tr), f

    def super(self):
        """a fresh target, her super (filled first) -> (the HP it lost, the cast tick)"""
        t = self.target(); r = self.step(ticks=1); h0 = int(r.pl[t].hp)
        f = int(self.cast(0, self.L.aim, 0.0).tick); r, tr = self.watch(t, SUPER_WATCH)
        return sum(cookies(h0, tr)), f

    def shot(self):
        """Shelly 7 SHOT_AT ahead fires once at Pearl -> the HP Pearl lost"""
        L = self.L; r = self.place({**self.park, 0: L.at(0), 7: L.at(SHOT_AT)})
        for _ in range(40):
            if r.pl[7].ammo >= 1000: break
            r = self.step(ticks=1)
        h0 = int(r.pl[0].hp); self.step({7: CS.act(CS.ATTACK, (L.aim + 180) % 360, 0.5)}, 1)
        r, tr = self.watch(0, SHOT_WATCH); self.place({**self.park, 0: L.at(0)})
        return sum(cookies(h0, tr))

    def burn(self, n):
        """n volleys along the lane at nobody, BURN_TICKS ticks each (her Heat spent)"""
        for _ in range(n): self.step({0: CS.act(CS.ATTACK, self.L.aim, 0.5)}, 1); self.rest(BURN_TICKS)

    def rest(self, n):
        for _ in range(n): self.step(ticks=1)


def main():
    a = CS.args(__doc__)
    if a.check: return _check()
    from checks.gear_check import card_id
    from nbpc import diversity as D
    vals = {r["Name"]: r for r in D._rows("cards.csv") if r["Name"] in (KEEP_CARD, SHIELD_CARD)}
    keep, above, red = int(vals[KEEP_CARD]["Value"]), int(vals[SHIELD_CARD]["Value"]), int(vals[SHIELD_CARD]["Value2"])
    g = CC.grid(); spots = SA.find_spots(SA.MAP)
    lane = find_lane(g, n=LANE, avoid=[(int(sx // TILE), int(sy // TILE)) for sx, sy, _ in spots[1:]])
    if not lane: sys.exit(f"{SA.MAP}: no open lane of {LANE} tiles")
    L = CS.Lane(*lane); park = {i: spots[i][:2] for i in range(1, 10)}
    inst, secs = CS.boot("pearl", a.host_args)
    print("pearl_check: host ready in %.0f s, lane %s" % (secs, lane), flush=True)
    fails = {}

    def battle(seed, star=None):
        """a new battle (Pearl with the star power card `star`) -> (runner, W, the super's base damage)"""
        dv = CS.div(NAMES)
        if star: dv["star"] = {0: card_id(star)}
        R = CS.battle(inst, seed, dv, Pearl); R.setup_lane(L, park)
        r = R.place({**park, 0: L.at(0)}); scale = r.pl[0].max_hp / PEARL_HP1
        return R, int(W_DMG * scale), int(S_DMG * scale)
    try:
        R, w, s = battle(SEED + a.seed)
        R.rest(REST); v = [R.volley()[0]]
        print(f"pearl_check: full Heat: cookies {v[0]} (W {w})", flush=True)
        fails["full Heat: first cookie x 1.75"] = judge_full(v[0][0] if v[0] else 0, w)
        for _ in range(VOLLEYS - 1): v.append(R.volley(wait_ammo=False)[0])
        print(f"pearl_check: back-to-back volleys: {v}", flush=True)
        fails["Heat is spent by the cookies"] = judge_spent(v, w)
        R.rest(REST); c, _ = R.volley()
        print(f"pearl_check: after {REST} idle ticks: cookies {c}", flush=True)
        fails["Heat comes back"] = judge_full(c[0] if c else 0, w)
        R.rest(REST); d, f0 = R.super(); c, f1 = R.volley()
        print(f"pearl_check: super at full Heat {d} (base {s}); cookies {f1 - f0} ticks after it {c}", flush=True)
        fails["super at full Heat x 1.75, then the bar empty"] = judge_super(d, s) + judge_after(c[0] if c else 0, w, 0, f1 - f0)
        d2, f2 = R.super()
        print(f"pearl_check: super {f2 - f0} ticks after a super {d2}", flush=True)
        fails["super right after a super: base"] = judge_again(d2, s, f2 - f0)

        R, w, s = battle(SEED + a.seed + 1, KEEP_CARD)
        R.rest(REST); d, f0 = R.super(); c, f1 = R.volley()
        print(f"pearl_check: Heat Retention ({keep} %): super {d}; cookies {f1 - f0} ticks after it {c}", flush=True)
        fails["Heat Retention: the super keeps half the Heat"] = judge_super(d, s) + judge_after(c[0] if c else 0, w, keep, f1 - f0)

        R, w, s = battle(SEED + a.seed + 2, SHIELD_CARD)
        R.rest(REST); full = R.shot()
        R.burn(SPEND)
        low = R.shot()
        print(f"pearl_check: Heat Shield ({above} % / {red} %): shot cost {full} at full Heat, {low} after {SPEND} volleys", flush=True)
        fails["Heat Shield: less damage taken over 80 % Heat"] = judge_shield(full, low, red)
    finally:
        inst.close()
    CS.report(fails, "pearl_check")


def _check():
    assert pct(0) == 100 and pct(HEAT_MAX) == 175 and pct(4500) == 137 and pct(-5) == 100 and pct(99999) == 175
    assert cookies(1000, [(1, 1000), (2, 900), (3, 900), (4, 750), (5, 800)]) == [100, 150]
    w, s = 560, 3100
    assert judge_full(980, w) == [] and len(judge_full(560, w)) == 1
    live = [[980, 968, 952, 940, 928, 912], [928, 918, 900, 890, 878, 862], [878, 868, 850, 840, 828, 812]]   # a host run
    assert judge_spent(live, w) == [] and len(judge_spent([[980] * 6] * 3, w)) == 2   # never spent: the old host
    assert len(judge_spent([live[0], live[0]], w)) == 1 and len(judge_spent([live[0]], w)) == 1 and len(judge_spent([live[0], []], w)) == 1
    assert judge_super(5425, s) == [] and len(judge_super(3100, s)) == 1        # the old host: no Heat term on the super
    assert judge_after(632, w, 0, 38) == [] and len(judge_after(980, w, 0, 38)) == 1 and len(judge_after(0, w, 0, 38)) == 1
    assert judge_after(800, w, 50, 38) == [] and len(judge_after(632, w, 50, 38)) == 1 and len(judge_after(980, w, 50, 38)) == 1
    assert judge_again(3300, s, 40) == [] and len(judge_again(5425, s, 40)) == 1 and len(judge_again(2000, s, 40)) == 1
    assert judge_shield(800, 1000, 20) == [] and len(judge_shield(1000, 1000, 20)) == 1 and len(judge_shield(0, 1000, 20)) == 1
    assert 5 * HEAT_SHOT - 10 * HEAT_TICK > FADE * HEAT_MAX * 100 // HEAT_PCT   # a volley spends enough to show
    assert 6 * HEAT_SHOT - 24 * HEAT_TICK > STEP * HEAT_MAX * 100 // HEAT_PCT
    assert SPEND * 6 * HEAT_SHOT - SPEND * (BURN_TICKS + 1) * HEAT_TICK > HEAT_MAX // 5 + 20 * HEAT_TICK   # under 80 % for shot 2
    assert REST * HEAT_TICK >= HEAT_MAX and TGT_AT + 1 < LANE
    print("pearl_check ok: judging (full Heat, spent, super, after a super, super again, Heat Shield), Heat percent, cookie losses")


if __name__ == "__main__":
    main()
