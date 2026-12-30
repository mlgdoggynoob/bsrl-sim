"""Live check of Cosmo's and Vince's star powers, gadgets and hypercharges (bsrl-sim #31; host code
engine/native/loader/newbrawl.c, rows `python -m realgame.v70_port`). One boot, three battles on super_audit.MAP (storm off, every
native AI off, teams of two: 0+5, 1+6, ...): Cosmo player 0, Vince player 1, the scene lane of newbrawl_check (`lane`,
`park`). Battle 1 has no star powers (the controls), battle 2 Precession / Bug Bandage with Planetary Pushback / Hot Coffee,
battle 3 Ammo Attractor / Come to Papa with Telescope Trap / Metamothosis and both hypercharges; Clancy (player 9) has his
dash gadget there.
  1. Precession: an orbiter sweeps PREC_PCT % more angle round its carrier in the same ticks than without the card;
  2. Come to Papa: Vince standing still takes more caterpillars in PAPA_WAIT ticks than without it (they crawl to him);
  3. Planetary Pushback: an enemy at the landing point is pushed away from it;
  4. Hot Coffee: thrown at a caterpillar, it takes it (the host log) and damages an enemy standing there;
  5. Ammo Attractor: his super's hit on an enemy gives his empty clip about 2 bars in one step;
  6. Bug Bandage: a caterpillar walked over heals the damaged Vince about 1200 (600 at power 11);
  7. Metamothosis: every caterpillar within 2000 becomes 2 moths (the host log);
  8. Telescope Trap: Clancy inside it cannot dash (his gadget moves him < STILL), and dashes once it is over;
  9. Cosmic Capture: the hypercharged super's hit roots the enemy, who then walks (< STILL in ROOT_STEPS steps);
 10. Bug Swarm: the hypercharged super releases 6 hypercharged caterpillars (the host log), and a hit deals the max-power
     damage, 400 + 20 x 99 (x2 power level, + the hypercharge's 5 %).
Needs the ported tables (exit 2 without them).
python -m checks.newbrawl_kit_check            python -m checks.newbrawl_kit_check --check   (no host: the judging rules)"""
import re, sys
import numpy as np
from checks import super_audit as SA
from checks import check_scene as CS
from checks import newbrawl_check as N

COSMO, VINCE, ENEMY, CLANCY = 0, 1, 8, 9
NAMES = ["Attractor", "Stacker"] + [SA.FILLER] * 7 + ["Crab"]
SEED = 93720000
PREC_PCT = 25              # 1: traits AttractorOrbitSpeedStarPower Value
PREC_TOL = 0.10            # 1: relative: the sweep is read off 2-tick positions
SWEEP_TICKS = 8            # 1: ticks of the orbit measured (inside the 31-tick life, no target on the lane)
PAPA_WAIT = 400            # 2: ticks he stands still (a caterpillar 2400 u away crawls in at 11 u a tick: 218 ticks)
PUSH_T = 1200              # 3: the enemy this far along the lane, the gadget aimed there
PUSH_MIN = 100             # 3: u the push must move the enemy away
COFFEE_RANGE = 2800        # 4: StackerGrenadeGadgetSkill CastingRange 28
PUSH_RANGE = 2200          # 3, 8: AttractorGadgetPushback / Grounded CastingRange 22
AMMO_JUMP = 1800           # 5: ammo (1000 a bar) the hit's step must add (2 bars, less a bar's rounding)
HEAL_WANT = 1200           # 6: Stacker_unique_2 Value 600 at power 11
HEAL_TOL = 0.05
STILL = 60                 # 8, 9: u a rooted / grounded brawler may still move (the step's settling)
ROOT_STEPS = 15            # 9: steps (2 ticks) watched after the hit: inside the root's 40 ticks
SWARM_PETS = 6             # 10: OverchargedPetSpawnCount
SWARM_HIT = 2 * (400 + 20 * 99) * 105 // 100   # 10: one max-power super projectile, x2 power level, + the hypercharge's
#                                                 OverchargeDamagePercent 5
DMG_TOL = 0.05
CARDS = {"prec": "Attractor_unique_1", "ammo": "Attractor_unique_2", "papa": "Stacker_unique_1", "bandage": "Stacker_unique_2",
         "push": "Attractor_gadget_1", "trap": "Attractor_gadget_2", "coffee": "Stacker_gadget_1", "meta": "Stacker_gadget_2",
         "dash": "Crab_gadget_2"}


# ------------------------------------------------------------------ judging (no host)
def sweep(cx, cy, ox, oy):
    """degrees an orbiter swept round its carrier over paired position lists (unwrapped, absolute)"""
    a = np.unwrap(np.arctan2(np.asarray(oy, float) - np.asarray(cy, float), np.asarray(ox, float) - np.asarray(cx, float)))
    return float(abs(np.degrees(a[-1] - a[0]))) if len(a) > 1 else 0.0


def judge_prec(base, star):
    if base <= 0: return ["no orbit sweep without the card: the scene is void"]
    r = star / base
    return [] if abs(r / (1 + PREC_PCT / 100) - 1) <= PREC_TOL else ["sweep ratio %.2f (want %.2f)" % (r, 1 + PREC_PCT / 100)]


def judge_papa(base, star):
    return [] if star >= 1 and star > base else ["%d caterpillars came to him with the card, %d without (want more with)" % (star, base)]


def judge_heal(h):
    if h is None: return ["no caterpillar walked over: the scene is void"]
    return [] if abs(h / HEAL_WANT - 1) <= HEAL_TOL else ["healed %d (want %d)" % (h, HEAL_WANT)]


def judge_hit(loss, want, what):
    if not loss: return ["%s hit nothing" % what]
    return [] if abs(loss / want - 1) <= DMG_TOL else ["%s took %d (want %d)" % (what, loss, want)]


# ------------------------------------------------------------------ live helpers
def say(*x): print("newbrawl_kit_check:", *x, flush=True)


def card_ids():
    from checks.gear_check import card_id
    return {k: card_id(v) for k, v in CARDS.items()}


def pets(R):
    """Vince's caterpillars lying now, from this battle's host log lines: {id: (x, y)} (spawn spots: Come to Papa moves them)"""
    return N.pets_of(log_since(R, R.mark))


def battle(inst, seed, cards, star=None, gadget=None, hyper=None):
    extra = {}
    if star: extra["star"] = [cards[star.get(i)] if star.get(i) else 0 for i in range(CS.PLAYERS)]
    if gadget: extra["gadget"] = [cards[gadget.get(i)] if gadget.get(i) else 0 for i in range(CS.PLAYERS)]
    if hyper: extra["hyper"] = list(hyper)
    CS.new_battle(inst, seed, NAMES, **extra)
    R = N.Run(inst); R.mark = log_len(R); R.step(ticks=CS.SETTLE)
    return R


def log_since(R, mark):
    with open(R.inst.log_path, errors="replace") as f: return f.read()[mark:]


def log_len(R):
    with open(R.inst.log_path, errors="replace") as f: return len(f.read())


def orbit_sweep(R, L):
    """Cosmo fires along the empty lane: degrees one orbiter swept round the carrier over SWEEP_TICKS 1-tick steps"""
    R.place({**L["home"], COSMO: L.at(0)})
    R.step({COSMO: CS.act(CS.ATTACK, L.aim, 1.0)}, 1); R.step(ticks=1)
    cx, cy, ox, oy = [], [], [], []
    for _ in range(SWEEP_TICKS):
        st = R.state(); c = o = None
        for p in st["pj"]:
            if int(p[2]) != COSMO: continue
            n = SA.data_name(int(p[1]))
            if n == "AttractorCarrierProjectile": c = p
            elif n == "AttractorOrbiterProjectile": o = p
        if c is None or o is None: break
        cx.append(c[3]); cy.append(c[4]); ox.append(o[3]); oy.append(o[4])
        R.step(ticks=1)
    return sweep(cx, cy, ox, oy)


def stand_collect(R, L):
    """Vince stands on the lane spot PAPA_WAIT ticks: caterpillars taken by walking over (from the host log)"""
    R.place({**L["home"], VINCE: L.at(0)}); m = log_len(R)
    for _ in range(PAPA_WAIT // 2): R.step()
    return len(re.findall(r"Vince ch \d+: caterpillar \d+ walked over", log_since(R, m)))


def wait_pet(R, n=1, ticks=N.PET_WAIT * 2, near=None):
    """step until Vince has n caterpillars lying (host log; with near = (x, y, r): only those within r of it) -> {id: (x, y)},
    nearest to near first"""
    def got():
        ps = pets(R)
        if near: ps = {k: v for k, v in ps.items() if np.hypot(v[0] - near[0], v[1] - near[1]) <= near[2]}
        return dict(sorted(ps.items(), key=lambda kv: np.hypot(kv[1][0] - near[0], kv[1][1] - near[1]))) if near else ps
    for _ in range(ticks // 2):
        ps = got()
        if len(ps) >= n: return ps
        R.step()
    return got()


def aim_at(R, i, x, y):
    r = R.step(ticks=1); dx, dy = x - r.pl[i].x, y - r.pl[i].y
    return CS.aim_of(dx, dy), float(np.hypot(dx, dy))


# ------------------------------------------------------------------ scenes
def battle1(R, L, out, base):
    base["sweep"] = orbit_sweep(R, L); base["papa"] = stand_collect(R, L)
    say("controls: orbit sweep %.0f deg in %d ticks, %d caterpillars came to a still Vince" % (base["sweep"], SWEEP_TICKS, base["papa"]))


def hot_coffee(R, out, ps):
    pid, (px, py) = next(iter(ps.items())); R.place({ENEMY: (px, py)}); aim, d = aim_at(R, VINCE, px, py)
    m = log_len(R); R.step({VINCE: CS.act(CS.GADGET, aim, min(1.0, d / COFFEE_RANGE))}, 1); _, h = R.watch(40)
    got = re.findall(r"Hot Coffee landed at -?\d+,-?\d+, (\d+) caterpillars taken", log_since(R, m))
    say("Hot Coffee: thrown %.0f u at caterpillar %d: %s taken, enemy lost %s" % (d, pid, got, h.get(ENEMY)))
    bad = [] if got and int(got[0]) >= 1 else ["it took no caterpillar (%s)" % got]
    if not N.lost(h, ENEMY): bad.append("the enemy at the landing took no damage")
    out["Hot Coffee: takes the caterpillars it lands on, area damage"] = bad


def battle2(R, L, out, base):
    s = orbit_sweep(R, L); say("Precession: sweep %.0f deg (control %.0f)" % (s, base["sweep"]))
    out["Precession: the orbit turns 25 % faster"] = judge_prec(base["sweep"], s)
    # 3. Pushback
    R.place({**L["home"], COSMO: L.at(0), ENEMY: L.at(PUSH_T)}); x0, y0 = L.at(PUSH_T)
    R.step({COSMO: CS.act(CS.GADGET, L.aim, PUSH_T / PUSH_RANGE)}, 1); r, _ = R.watch(20)
    moved = float(np.hypot(r.pl[ENEMY].x - x0, r.pl[ENEMY].y - y0))
    say("Pushback: the enemy moved %.0f u" % moved)
    out["Planetary Pushback: pushes the enemy away"] = [] if moved >= PUSH_MIN else ["the enemy moved %.0f u (want >= %d)" % (moved, PUSH_MIN)]
    # 4. Hot Coffee at a caterpillar
    R.place({**L["home"], VINCE: L.at(0)}); ps = wait_pet(R, near=(*L.at(0), COFFEE_RANGE - 300))
    if not ps: out["Hot Coffee: takes the caterpillars it lands on, area damage"] = ["no caterpillar appeared: the scene is void"]
    else: hot_coffee(R, out, ps)
    # 6. Bug Bandage: Clancy shoots Vince once, then Vince walks onto a caterpillar
    R.place({**L["home"], VINCE: L.at(0), CLANCY: L.at(500)}); ps = wait_pet(R, near=(*L.at(0), 1500))
    R.step({CLANCY: CS.act(CS.ATTACK, L.aim + 180, 1.0)}, 1); r, _ = R.watch(6)
    hurt = (int(r.pl[VINCE].hp), int(r.pl[VINCE].max_hp) if hasattr(r.pl[VINCE], "max_hp") else -1)
    heal = None
    if ps:   # walk to the caterpillar one tick at a time: the heal is the one tick's HP jump (regen adds ~2 % a tick)
        pid, (px, py) = next(iter(ps.items())); hp = int(r.pl[VINCE].hp)
        for _ in range(240):
            r = R.step({VINCE: CS.act(CS.NONE, 0.0, 0.0, CS.dir_of(px - r.pl[VINCE].x, py - r.pl[VINCE].y))}, 1)
            now = int(r.pl[VINCE].hp); heal = max(heal or 0, now - hp); hp = now
            if pid not in pets(R):
                r = R.step(ticks=1); heal = max(heal, int(r.pl[VINCE].hp) - hp); break
        else: heal = None
    say("Bug Bandage: Vince at %s after Clancy's shot, healed %s" % (hurt, heal))
    out["Bug Bandage: a caterpillar heals 1200"] = judge_heal(heal)


def battle3(R, L, out, cards, base):
    p = stand_collect(R, L); say("Come to Papa: %d caterpillars came (control %d)" % (p, base["papa"]))
    out["Come to Papa: caterpillars crawl to him"] = judge_papa(base["papa"], p)
    # 5. Ammo Attractor: empty clip, then the super on an enemy
    R.place({**L["home"], COSMO: L.at(0), ENEMY: L.at(1500)})
    for _ in range(3): R.step({COSMO: CS.act(CS.ATTACK, L.aim + 90, 1.0)}, 1); R.step(ticks=4)
    R.fill_super(COSMO); r = R.step({COSMO: CS.act(CS.SUPER, L.aim, min(1.0, 1500 / 2800))}, 1)
    a0, jump, hit = int(r.pl[COSMO].ammo), 0, False
    for _ in range(20):
        hp = int(r.pl[ENEMY].hp); r = R.step(); a1 = int(r.pl[COSMO].ammo)
        if int(r.pl[ENEMY].hp) < hp: hit = True; jump = max(jump, a1 - a0)
        a0 = a1
    say("Ammo Attractor: super hit %s, ammo jump %d" % (hit, jump))
    out["Ammo Attractor: a super hit reloads 2 ammo"] = (["the super missed: the scene is void"] if not hit else
                                                       [] if jump >= AMMO_JUMP else ["ammo rose %d in the hit's step (want >= %d)" % (jump, AMMO_JUMP)])
    # 7. Metamothosis
    R.place({**L["home"], VINCE: L.at(0)}); ps = wait_pet(R, 2)
    m = log_len(R); m0 = N.moths_of(log_since(R, R.mark))[0]
    R.step({VINCE: CS.act(CS.GADGET, L.aim, 0.0)}, 1); R.watch(4)
    got = re.findall(r"Metamothosis, (\d+) caterpillars -> (\d+) moths", log_since(R, m))
    say("Metamothosis: %d lying, %s (moths before %d)" % (len(ps), got, m0))
    out["Metamothosis: caterpillars nearby become 2 moths each"] = (["it did not fire (%s)" % got] if not got else
        [] if int(got[0][0]) >= 1 and int(got[0][1]) == min(99, m0 + 2 * int(got[0][0])) else ["%s from %d moths (want +2 each)" % (got[0], m0)])
    # 8. Telescope Trap on Clancy, his dash inside it, then after it
    R.place({**L["home"], COSMO: L.at(0), CLANCY: L.at(PUSH_T)})
    R.step({COSMO: CS.act(CS.GADGET, L.aim, PUSH_T / PUSH_RANGE)}, 1); r, _ = R.watch(15)
    x0, y0 = r.pl[CLANCY].x, r.pl[CLANCY].y
    R.step({CLANCY: CS.act(CS.GADGET, L.aim + 90, 1.0)}, 1); r, _ = R.watch(10)
    inside = float(np.hypot(r.pl[CLANCY].x - x0, r.pl[CLANCY].y - y0))
    R.watch(70)   # the trap's 120 ticks run out
    R.place({CLANCY: L.at(PUSH_T)}); r = R.step(ticks=1); x0, y0 = r.pl[CLANCY].x, r.pl[CLANCY].y
    R.step({CLANCY: CS.act(CS.GADGET, L.aim + 90, 1.0)}, 1); r, _ = R.watch(10)
    after = float(np.hypot(r.pl[CLANCY].x - x0, r.pl[CLANCY].y - y0))
    say("Telescope Trap: Clancy's dash moved him %.0f u inside, %.0f u after" % (inside, after))
    out["Telescope Trap: no dash inside it"] = (["his dash moved him %.0f u inside the trap" % inside] if inside > STILL else
                                              [] if after > 3 * STILL else ["his dash did not move him after the trap either (%.0f u): void" % after])
    # 9. Cosmic Capture on a walking enemy
    R.place({**L["home"], COSMO: L.at(0), ENEMY: L.at(1500)}); R.fill_super(COSMO, hyper_fill=[COSMO])
    R.step({COSMO: CS.act(CS.HYPER, L.aim, 0.0)}, 1)
    walk = CS.dir_of(L.aim_dir[1], -L.aim_dir[0])
    r = R.step({COSMO: CS.act(CS.SUPER, L.aim, min(1.0, 1500 / 2800))}, 1); hit_at = None   # it stands until the hit, then walks
    for k in range(25):
        hp = int(r.pl[ENEMY].hp); r = R.step()
        if int(r.pl[ENEMY].hp) < hp: hit_at = (r.pl[ENEMY].x, r.pl[ENEMY].y); break
    moved = None
    if hit_at:
        for _ in range(ROOT_STEPS): r = R.step({ENEMY: CS.act(CS.NONE, 0.0, 0.0, walk)})
        moved = float(np.hypot(r.pl[ENEMY].x - hit_at[0], r.pl[ENEMY].y - hit_at[1]))
        R.watch(15); r = R.step(ticks=1); x1, y1 = r.pl[ENEMY].x, r.pl[ENEMY].y   # the root's 40 ticks are over: he walks again
        for _ in range(ROOT_STEPS): r = R.step({ENEMY: CS.act(CS.NONE, 0.0, 0.0, walk)})
        free = float(np.hypot(r.pl[ENEMY].x - x1, r.pl[ENEMY].y - y1))
    else: free = None
    say("Cosmic Capture: hit %s, the enemy then walked %s u, %s u once the root was over" % (hit_at is not None, moved, free))
    out["Cosmic Capture: the hypercharged super roots"] = (["the hypercharged super missed: the scene is void"] if moved is None else
        ["the enemy walked %.0f u while rooted (want <= %d)" % (moved, STILL)] if moved > STILL else
        [] if free > 3 * STILL else ["the enemy did not walk after the root either (%.0f u): void" % free])
    # 10. Bug Swarm
    R.place({**L["home"], VINCE: L.at(0), ENEMY: L.at(1500)}); R.fill_super(VINCE, hyper_fill=[VINCE])
    R.step({VINCE: CS.act(CS.HYPER, L.aim, 0.0)}, 1); m = log_len(R)
    R.step({VINCE: CS.act(CS.SUPER, L.aim, min(1.0, 1500 / 2700))}, 1); _, h = R.watch(N.SHOT_STEPS)
    sw = re.findall(r"Bug Swarm, (\d+) hypercharged caterpillars so far", log_since(R, m))
    first = h.get(ENEMY, [None])[0]
    say("Bug Swarm: %s caterpillars, the enemy's hits %s" % (sw, h.get(ENEMY)))
    bad = [] if sw and int(sw[-1]) >= SWARM_PETS else ["%s hypercharged caterpillars (want %d)" % (sw, SWARM_PETS)]
    out["Bug Swarm: 6 hypercharged caterpillars, max-power damage"] = bad + judge_hit(first, SWARM_HIT, "a hypercharged super projectile")


def main():
    a = CS.args(__doc__)
    if a.check: return _check()
    if N.table() is None: print("newbrawl_kit_check: Cosmo / Vince are not in the tables: run python -m realgame.v70_port first"); sys.exit(2)
    cards = card_ids()
    (sx, sy), (dx, dy) = N.lane(); spots = SA.find_spots(SA.MAP, n=CS.PLAYERS + 3)
    class Ln(dict):
        aim = CS.aim_of(dx, dy); aim_dir = (dx, dy)
        def at(self, d): return (sx + dx * d, sy + dy * d)
    L = Ln({"home": N.park(spots, (sx, sy), (dx, dy))})
    inst, secs = CS.boot("newbrawl_kit", a.host_args)
    say("host ready in %.0f s; cards %s" % (secs, cards))
    out, base = {}, {}
    try:
        for name, fn, kw in (("battle 1", lambda R: battle1(R, L, out, base), {}),
                             ("battle 2", lambda R: battle2(R, L, out, base), dict(star={COSMO: "prec", VINCE: "bandage"}, gadget={COSMO: "push", VINCE: "coffee"})),
                             ("battle 3", lambda R: battle3(R, L, out, cards, base), dict(star={COSMO: "ammo", VINCE: "papa"},
                                                                                 gadget={COSMO: "trap", VINCE: "meta", CLANCY: "dash"}, hyper=(COSMO, VINCE)))):
            R = battle(inst, SEED + a.seed + len(out), cards, **kw)
            try: fn(R)
            except Exception as e:   # a scene that breaks: its battle's remaining scenes are void, the next battle runs
                out["%s: crashed" % name] = ["%s: %s" % (type(e).__name__, e)]
    finally:
        inst.close()
    CS.report(out, "newbrawl_kit_check")


def _check():
    t = np.linspace(0, np.pi / 2, 9); assert abs(sweep(np.zeros(9), np.zeros(9), 300 * np.cos(t), 300 * np.sin(t)) - 90) < 1e-6
    assert abs(sweep([0, 0, 0], [0, 0, 0], [1, 0, -1], [0, 1, 0]) - 180) < 1e-6   # through the wrap
    assert judge_prec(100, 125) == [] and len(judge_prec(100, 100)) == 1 and len(judge_prec(0, 120)) == 1
    assert judge_papa(0, 2) == [] and len(judge_papa(2, 2)) == 1 and len(judge_papa(0, 0)) == 1
    assert judge_heal(1200) == [] and len(judge_heal(600)) == 1 and len(judge_heal(None)) == 1
    assert judge_hit(SWARM_HIT, SWARM_HIT, "x") == [] and len(judge_hit(2 * 400, SWARM_HIT, "x")) == 1 and len(judge_hit(None, 1, "x")) == 1
    assert SWARM_HIT == 4998 and set(CARDS) >= {"prec", "ammo", "papa", "bandage", "push", "trap", "coffee", "meta"}
    print("newbrawl_kit_check ok: judging (sweep, precession, papa, heal, hits), table numbers")


if __name__ == "__main__":
    main()
