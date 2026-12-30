"""Live check of seven brawlers' star powers and Stu's dash (engine/native/loader/starfx.c, env.c native_charge_start,
superfix.c superfix_storm_area). One boot, two battles on gear_check.MAP (Survival642: a bush row and open rows; storm off,
every native AI off, everyone not in a scene parked on the map's bottom rows), Shelly targets and shooters:
  1. Gaso-Heal (Roller_unique_2, heal_on_charge 8: "Using his Nitro Boost Super restores <VALUE1> of Stu's health"): a
     wounded Stu with the card gains Value1 % of his max HP when he dashes (8 % x 7000 = 560, the official notes' 560); a
     Stu without it gains nothing;
  2. Stu's dash does not knock back the enemy it passes (game8: "can't knockback enemies anymore"; the table's
     ChargePushback 100 is not applied);
  3. Photosynthesis (Wally_unique_2, bush_shield 30 / 60: "partially protecting itself from all attacks while inside a
     bush"): a Shelly's point-blank shell costs Sprout (100 - Value1) % of what it costs a Sprout without the card in a
     bush, the same within Value2 ticks after leaving it, and the full damage long after;
  4. Love Is Blind (Puppeteer_unique, reload_debuff 30 / 60: "reduces reload speed of affected Brawlers by 30% for 3
     seconds"): a Shelly cursed by a Willow with the card regains ammo at (100 - Value1) % of the rate of a Shelly cursed by
     a Willow without it;
  5. Spooky Speedster (Ghost_unique, StatusEffect GhostDeadCenterReward: SpeedBoostPercent 15, 20 ticks): after a
     dead-centre hit Shade walks (1 + 15 %) x as far as before;
  6. Thunderstruck (Fury_unique_1, StatusEffect FurySlowdown: SpeedReducePercent 20, 20 ticks): a Shelly hit by Ziggy's
     storm walks (1 - 20 %) x as far as before.
And two probe lines (not judged), for star powers whose trigger the sim lacks: Sam's second super, the recall of his
Knuckle Busters that Hearty Recovery (WeaponThrower_unique) needs (superfix_cc.c leaves his skill change a no-op), and
Starr Nova's attacks after her super, the transformed sword that Power Level: Maximum (MagicalGirl_unique_1) stacks on.
python -m checks.sp6_check            python -m checks.sp6_check --check   (no host: the judging rules, the card numbers)"""
import numpy as np
from checks import super_audit as SA
from checks import check_scene as CS

TILE = SA.TILE
SG = SA.FILLER         # ShotgunGirl: shooters and targets
NAMES1 = ["Roller", "Roller", "Wally", "Wally", SG, SG, "WeaponThrower", SG, SG, SG]
STAR1 = {0: "Roller_unique_2", 2: "Wally_unique_2"}
NAMES2 = ["Puppeteer", "Puppeteer", "Fury", "Ghost", "MagicalGirl", SG, SG, SG, SG, SG]
STAR2 = {0: "Puppeteer_unique", 2: "Fury_unique_1", 3: "Ghost_unique"}
SEED = 95600000
RUN = 2100             # an open run's left tile centre is this far west of its right end (8 tiles)
TOL_R = 0.05           # a damage ratio within this of its number (a hit rounds to whole HP)
TOL_W = 0.07           # a walk ratio (the walk quantises to tick ends, as gear_check's SPEED_TOL)
TOL_A = 0.08           # an ammo-rate ratio
TOL_H = 0.02           # of max HP: a heal
PUSH_MAX = 150         # u an enemy may move while Stu dashes through it (no knockback)
WALK = 10              # ticks of each walk
AMMO_WATCH = 40        # ticks of ammo regained after the curse lands


def table(csv, name):
    from nbpc import diversity as D
    return next(r for r in D._rows(csv) if r.get("Name") == name)


def card_values(name):
    r = table("cards.csv", name); return tuple(int(r.get(c) or 0) for c in ("Value", "Value2", "Value3"))


def status(name, col):
    return int(table("status_effects_logic.csv", name).get(col) or 0)


def numbers():
    """the cards' numbers from the game tables"""
    return dict(gaso=card_values("Roller_unique_2")[0], bush=card_values("Wally_unique_2")[:2],
                curse=card_values("Puppeteer_unique")[:2], dc=status("GhostDeadCenterReward", "SpeedBoostPercent"),
                slow=status("FurySlowdown", "SpeedReducePercent"))


def judge_heal(gain, mx, pct):
    """1: Stu's HP gain at the dash, his max HP, the card's percent (0: no card) -> [problems]"""
    want = mx * pct / 100
    return [] if abs(gain - want) <= TOL_H * mx else [f"gained {gain} HP at the dash (want {want:.0f}: {pct} % of {mx})"]


def judge_push(moved, stu_moved):
    """2: how far the target moved, how far Stu dashed -> [problems]"""
    if stu_moved < 600: return [f"Stu moved {stu_moved:.0f} u (no dash through the target): void"]
    return [] if moved <= PUSH_MAX else [f"the target was pushed {moved:.0f} u (want <= {PUSH_MAX}: no knockback)"]


def judge_ratio(got, base, want, tol, what):
    """got / base within tol of want -> [problems]"""
    if base <= 0: return [f"{what}: base {base}: void"]
    r = got / base
    return [] if abs(r - want) <= tol else [f"{what}: {got} vs {base} (ratio {r:.3f}, want {want:.3f})"]


class Run(CS.Scene):
    def __init__(self, inst, park):
        super().__init__(inst); self.park_xy = park

    def put(self, pos):
        """the players of pos where pos says, everyone else parked -> the response after the settle steps"""
        allp = dict(pos); free = [xy for xy in self.park_xy]
        for i in range(CS.PLAYERS):
            if i not in allp: allp[i] = free.pop(0)
        return self.place(allp)

    def shell(self, s, v, watch=10):
        """player s fires one shell at player v -> v's HP loss (lowest HP over watch ticks)"""
        r = self.step(ticks=1); hp0 = r.pl[v].hp
        aim = CS.aim_of(r.pl[v].x - r.pl[s].x, r.pl[v].y - r.pl[s].y)
        r = self.step({s: CS.act(CS.ATTACK, aim)}, 1); low = r.pl[v].hp
        for _ in range(watch): r = self.step(ticks=1); low = min(low, r.pl[v].hp)
        return hp0 - low

    def walk(self, p, d, ticks=WALK):
        """player p walks along move_dir d for ticks -> how far"""
        r = self.step(ticks=1); x0, y0 = r.pl[p].x, r.pl[p].y
        for _ in range(ticks): r = self.step({p: CS.act(CS.NONE, 0, 0, d)}, 1)
        self.step(ticks=2)
        return float(np.hypot(r.pl[p].x - x0, r.pl[p].y - y0))

    def until_hit(self, v, ticks):
        """step one tick at a time until player v loses HP (at most ticks) -> (ticks stepped, HP lost) or (None, 0)"""
        hp0 = self.step(ticks=1).pl[v].hp
        for t in range(ticks):
            r = self.step(ticks=1)
            if r.pl[v].hp < hp0: return t + 1, hp0 - r.pl[v].hp
        return None, 0


def left(o): return (o[0] - RUN, o[1])


def scene_gaso(R, o, N):
    out = []
    for s, pct in ((0, N["gaso"]), (1, 0)):
        p = left(o); R.put({s: p, 4: (p[0], p[1] - TILE)})
        lost = R.shell(4, s)
        r = R.step(ticks=1); hp0, mx = r.pl[s].hp, r.pl[s].max_hp
        R.cast(s, 0.0, 1.0); hi = hp0
        for _ in range(8): hi = max(hi, R.step(ticks=1).pl[s].hp)
        print(f"sp6_check: Gaso-Heal: Stu {s} ({'card' if pct else 'no card'}) shot for {lost}, HP {hp0} -> {hi} of {mx} at the dash", flush=True)
        out += judge_heal(hi - hp0, mx, pct) if lost > 0 else [f"Stu {s} was not hurt first: void"]
    return out


def scene_push(R, o):
    p = left(o); t = (p[0] + 600, p[1]); R.put({1: p, 5: t})
    r = R.step(ticks=1); x5, y5 = r.pl[5].x, r.pl[5].y
    R.cast(1, 0.0, 1.0); moved = 0.0; sx = r.pl[1].x
    for _ in range(30):
        r = R.step(ticks=1); moved = max(moved, float(np.hypot(r.pl[5].x - x5, r.pl[5].y - y5)))
    print(f"sp6_check: Stu's dash: Stu {sx:.0f} -> {r.pl[1].x:.0f}, the Shelly in his path moved {moved:.0f} u", flush=True)
    return judge_push(moved, r.pl[1].x - sx)


def scene_bush(R, bush, o, N):
    pct, keep = N["bush"]; want = 1 - pct / 100; sh = lambda p: (p[0], p[1] - TILE)
    R.put({2: bush, 4: sh(bush)}); R.step(ticks=10); in_bush = R.shell(4, 2)
    q = left(o); R.put({2: q, 4: sh(q)}); after = R.shell(4, 2)        # within Value2 ticks of the bush
    R.step(ticks=keep + 20); late = R.shell(4, 2)                      # long after
    R.put({3: bush, 4: sh(bush)}); R.step(ticks=10); plain = R.shell(4, 3)
    print(f"sp6_check: Photosynthesis: shell in a bush {in_bush}, just after {after}, long after {late}; no card in a bush {plain}", flush=True)
    return (judge_ratio(in_bush, plain, want, TOL_R, "in a bush") + judge_ratio(after, plain, want, TOL_R, "just after the bush")
            + judge_ratio(late, plain, 1.0, TOL_R, "long after the bush"))


def scene_curse(R, oa, ob, N):
    a, b = left(oa), left(ob)
    R.put({0: a, 5: oa, 1: b, 6: ob})
    for _ in range(3):   # both Shellies spend their ammo the same ticks
        R.step({5: CS.act(CS.ATTACK, -90.0), 6: CS.act(CS.ATTACK, -90.0)}, 1); R.step(ticks=9)
    R.step({0: CS.act(CS.ATTACK, 0.0), 1: CS.act(CS.ATTACK, 0.0)}, 1)
    t, lost = R.until_hit(5, 40)
    r = R.step(ticks=1); a5, a6 = r.pl[5].ammo, r.pl[6].ammo; hit6 = r.pl[6].hp < r.pl[6].max_hp
    for _ in range(AMMO_WATCH // 2): r = R.step(ticks=2)
    g5, g6 = r.pl[5].ammo - a5, r.pl[6].ammo - a6
    print(f"sp6_check: Love Is Blind: curse landed after {t} ticks ({lost} HP); ammo regained in {AMMO_WATCH} ticks: card {g5}, no card {g6} "
          f"(the other Shelly cursed too: {hit6})", flush=True)
    if t is None or not hit6: return ["a curse missed: void"]
    return judge_ratio(g5, g6, 1 - N["curse"][0] / 100, TOL_A, "ammo rate")


def scene_dc(R, o, N):
    p = left(o); R.put({3: p}); base = R.walk(3, 0)
    R.put({3: p, 8: (p[0] + 200, p[1])})
    R.step({3: CS.act(CS.ATTACK, 0.0)}, 1); t, lost = R.until_hit(8, 20)
    R.teleport({8: R.park_xy[-1]}); fast = R.walk(3, 0)
    print(f"sp6_check: Spooky Speedster: walk before {base:.0f} u, after a hit of {lost} HP (tick {t}) {fast:.0f} u", flush=True)
    if t is None: return ["Shade's hit missed: void"]
    return judge_ratio(fast, base, 1 + N["dc"] / 100, TOL_W, "walk after the dead-centre hit")


def probe_mount(R, o):
    p = left(o); R.put({4: p}); R.cast(4, 0.0, 0.3); R.step(ticks=16)
    r = R.step(ticks=1); s = (r.pl[4].x, r.pl[4].y); losses = []
    for k in range(5):
        R.teleport({9: (s[0] + 250, s[1])}); R.step(ticks=3)
        R.step({4: CS.act(CS.ATTACK, 0.0)}, 1); t, lost = R.until_hit(9, 14); losses.append(lost)
        R.step(ticks=12)
    print(f"sp6_check: probe: Starr Nova's attacks every 30 ticks after her super, at a Shelly 250 u away: {losses}", flush=True)


def scene_storm(R, o, N):
    p = left(o); t0 = (p[0] + 900, p[1]); R.put({2: p, 7: t0}); base = R.walk(7, 0)
    R.put({2: p, 7: t0}); R.cast(2, 0.0, 1.0)
    t, lost = R.until_hit(7, 60); slow = R.walk(7, 0)
    print(f"sp6_check: Thunderstruck: walk before {base:.0f} u, after the storm's hit of {lost} HP (tick {t}) {slow:.0f} u", flush=True)
    for _ in range(100): R.step(ticks=4)   # the storm flies on and ends
    if t is None: return ["the storm missed: void"]
    return judge_ratio(slow, base, 1 - N["slow"] / 100, TOL_W, "walk after the storm's hit")


def probe_recall(R, o):
    p = left(o); R.put({6: p}); R.cast(6, 0.0, 1.0); R.step(ticks=30)
    n1 = len([q for q in SA.parse_state(R.inst.state_bytes())["pj"] if int(q[2]) == 6])
    R.cast(6, 0.0, 1.0); seen = 0
    for _ in range(20):
        R.step(ticks=1); seen = max(seen, len([q for q in SA.parse_state(R.inst.state_bytes())["pj"] if int(q[2]) == 6]))
    print(f"sp6_check: probe: Sam's projectiles after his super {n1}, after a second super (the recall) at most {seen}", flush=True)


def main():
    a = CS.parser(__doc__).parse_args()
    if a.check: return _check()
    from checks import gear_check as G
    from nbpc import diversity as D
    N = numbers(); bush, opens = G.layout(G.MAP)
    park = [(o[0] - 300 * k, o[1]) for o in opens[12:15] for k in range(7)]
    inst, secs = CS.boot("sp6", a.host_args)
    print("sp6_check: host ready in %.0f s" % secs, flush=True)
    fails = {}
    try:
        dv = D.make_div(location=G.MAP, chr=NAMES1); dv["star"] = {s: G.card_id(n) for s, n in STAR1.items()}
        CS.reset(inst, SEED + a.seed, dv); R = Run(inst, park); R.step(ticks=CS.SETTLE)
        fails["Gaso-Heal: Value1 % of max HP at the dash"] = scene_gaso(R, opens[3], N)
        fails["Stu's dash: no knockback"] = scene_push(R, opens[1])
        fails["Photosynthesis: less damage in and just after a bush"] = scene_bush(R, bush, opens[4], N)
        probe_recall(R, opens[6])
        dv = D.make_div(location=G.MAP, chr=NAMES2); dv["star"] = {s: G.card_id(n) for s, n in STAR2.items()}
        CS.reset(inst, SEED + 1 + a.seed, dv); R = Run(inst, park); R.step(ticks=CS.SETTLE)
        fails["Love Is Blind: cursed Shelly reloads slower"] = scene_curse(R, opens[7], opens[8], N)
        fails["Spooky Speedster: faster after a dead-centre hit"] = scene_dc(R, opens[5], N)
        probe_mount(R, opens[9])
        fails["Thunderstruck: the storm slows"] = scene_storm(R, opens[0], N)
    finally:
        inst.close()
    CS.report(fails, "sp6_check")


def _check():
    assert judge_heal(560, 7000, 8) == [] and len(judge_heal(0, 7000, 8)) == 1 and judge_heal(0, 7000, 0) == [] and len(judge_heal(560, 7000, 0)) == 1
    assert judge_push(0, 2000) == [] and len(judge_push(600, 2000)) == 1 and len(judge_push(0, 100)) == 1
    assert judge_ratio(700, 1000, 0.7, TOL_R, "x") == [] and len(judge_ratio(1000, 1000, 0.7, TOL_R, "x")) == 1 and len(judge_ratio(1, 0, 1, 1, "x")) == 1
    try:
        N = numbers()
    except (OSError, StopIteration, KeyError):
        print("sp6_check ok: judging (no game data: card numbers skipped)"); return
    assert N == dict(gaso=8, bush=(30, 60), curse=(30, 60), dc=15, slow=20), N
    print("sp6_check ok: judging, card numbers", N)


if __name__ == "__main__":
    main()
