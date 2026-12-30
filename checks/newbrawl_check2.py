"""Live check of Thunder Frogs (FrogWizard), Rey (Tracker) and Ruby (CardDealer), the brawlers `python -m realgame.v70_port` adds
(bsrl-sim #31; host code engine/native/loader/newbrawl_nov.c). One boot, one battle on super_audit.MAP (storm off, every
native AI off, teams of two: 0+5, 1+6, ...): Thunder Frogs player 0, Rey player 1 with Ruby player 6 as his teammate, a
Bull (player 9) and a Shelly (player 8) the targets. Every scene stands on one lane (check_scene.lane: a clear corridor
both ways, 2400 u), at(d, s) = d along it, s across. Damages are x2 (power level).
Thunder Frogs:
  1. a frog lands at full range (2600 u) and hurts the enemy there;
  2. the second frog, thrown 60 degrees aside, closes the triangle (him and the two frogs): the enemy on a side takes
     1500, the one inside 1050 (x2), and his two ammo bars come back; then a frog thrown again lands and hurts as in 1.
Rey:
  3. his shot after no aiming deals ~900, after half the mark (12 ticks of aim) more, after 26 ticks of aim 1800 (x2);
  4. his super: nothing for the channel's 60 ticks (his attack input does nothing meanwhile), then a homing shot on the
     enemy in sight with the full mark (1800 x2); pressed again 12 ticks in, it fires at once, with a part mark.
Ruby:
  5. her two cards: an enemy where they cross (half the range) takes both and the extra 400 (1200 x2); one a quarter out on
     the lane, between the cards, takes nothing; one there beside the lane by the cards' spread takes one card (400 x2);
  6. her super's zone: the enemy in it loses 15 % of its max HP at once, more as it stays (zone and cards); grounded, its
     charge super (back along the lane) does not move it, and after the zone it does.
Rey and Ruby:
  7. his shot through her heals her (800 x2, a Shelly hurt her first);
  8. walking the same way together, both are 10 % faster than she is alone.
Needs the ported tables: without them it says so and exits 2.
python -m checks.newbrawl_check2            python -m checks.newbrawl_check2 --check   (no host: the judging rules and the table numbers)"""
import sys
import numpy as np
from checks import super_audit as SA
from checks import check_scene as CS

TOL = 0.12                 # relative tolerance on a damage
NAMES = ["FrogWizard", "Tracker"] + [SA.FILLER] * 4 + ["CardDealer", SA.FILLER, SA.FILLER, "BullDude"]
FROGS, REY, RUBY, SHELLY, BULL = 0, 1, 6, 8, 9
SEED = 93720000
BACK = 1200                # Thunder Frogs this far back from the lane spot (his lobs pass over anything)
# Rey and Ruby shoot from the lane spot itself, ahead along a lane with no PayloadTrack tile (one ends a projectile on this
# host: super_audit's note on Bibi's ball; `lane` below)
FROG_R = 2600              # FrogWizardWeapon1 CastingRange 26: a thrown attack lands at full range (env.c fire 1)
FROG_TURN = 60.0           # 2: the second frog's aim off the lane
REY_D = 1500               # 3, 4: the enemy this far from Rey
CARD_D = 2900              # CardDealerWeapon CastingRange 29: the cards' length
CARD_W = 125               # newbrawl_nov.c's spread: promille of the length
ZONE_D = 1500              # 6: the zone this far out
DECAY = 34                 # steps (2 ticks) for a mark to go (TrackerMark 60 ticks)


def table():
    """the numbers the checks expect (x2 power level), from the ported rows (None without them)"""
    from nbpc import diversity as D
    from checks import desc_values as DV
    ch = D.table("characters.csv")
    if not all(n in ch for n in ("FrogWizard", "Tracker", "CardDealer")): return None
    T = DV._t(); sk = T["skill"]
    return {"frog": 2 * int(sk["FrogWizardWeapon1"]["Damage"]), "side": 2 * 1500, "inner": 2 * 1050,
            "rey": 2 * int(sk["TrackerWeapon"]["Damage"]), "rey_full": 2 * 1800, "card": 2 * int(sk["CardDealerWeapon"]["Damage"]),
            "sweet": 2 * 400, "pct": 15, "heal": 2 * 800, "boost": 10, "zone_sd": ZONE_D / (int(sk["CardDealerUlti"]["CastingRange"]) * 100)}


# ------------------------------------------------------------------ judging
def near(v, want, tol=TOL): return want > 0 and abs(v - want) <= tol * want


def judge_land(loss, ex):
    return [] if loss >= ex["frog"] * (1 - TOL) else ["the enemy at the landing lost %d (want about %d)" % (loss, ex["frog"])]


def judge_triangle(side, inner, ammo, ex):
    bad = []
    if not any(near(x, ex["side"]) for x in side): bad.append("side enemy's HP losses %s (want one of %d)" % (side, ex["side"]))
    if not any(near(x, ex["inner"]) for x in inner): bad.append("inner enemy's HP losses %s (want one of %d)" % (inner, ex["inner"]))
    if ammo < 2000: bad.append("ammo %d after the triangle (want 2000: the frogs came back)" % ammo)
    return bad


def judge_marks(none, half, full, ex):
    bad = []
    if not (ex["rey"] * (1 - TOL) <= none <= ex["rey"] * 1.15): bad.append("unaimed shot %d (want about %d)" % (none, ex["rey"]))
    if not near(full, ex["rey_full"]): bad.append("fully marked shot %d (want %d)" % (full, ex["rey_full"]))
    if not (none < half < full): bad.append("half-marked shot %d not between %d and %d" % (half, none, full))
    return bad


def judge_channel(early, late, ex):
    """early: the enemy's HP lost in the channel's first 50 ticks (his attack inputs included); late: after it"""
    bad = [] if early == 0 else ["the enemy lost %d during the channel" % early]
    if not near(late, ex["rey_full"]): bad.append("the super's shot took %d (want %d)" % (late, ex["rey_full"]))
    return bad


def judge_recast(ticks, loss, ex):
    bad = [] if ticks is not None and ticks <= 20 else ["no hit within 20 ticks of the second press (%s)" % ticks]
    if not (ex["rey"] * (1 - TOL) <= loss < ex["rey_full"]): bad.append("recast shot %d (want a part mark: %d..%d)" % (loss, ex["rey"], ex["rey_full"]))
    return bad


def judge_cards(cross, between, side, ex):
    bad = []
    want = 2 * ex["card"] + ex["sweet"]
    if not near(cross, want): bad.append("at the crossing the enemy lost %d (want %d: both cards and the extra)" % (cross, want))
    if between: bad.append("between the cards the enemy lost %d (want 0)" % between)
    if not near(side, ex["card"]): bad.append("beside the lane the enemy lost %d (want one card, %d)" % (side, ex["card"]))
    return bad


def judge_zone(first, total, hp_max, moved_in, moved_out, ex):
    want = hp_max * ex["pct"] // 100
    bad = [] if near(first, want) else ["first zone hit %d (want %d: %d %% of %d)" % (first, want, ex["pct"], hp_max)]
    if total < 2 * want: bad.append("the enemy lost only %d in the zone" % total)
    if moved_in > 400: bad.append("grounded, its charge moved it %.0f u" % moved_in)
    if moved_out < 1000: bad.append("after the zone its charge moved it only %.0f u (the control)" % moved_out)
    return bad


def judge_heal(hurt, healed, ex):
    if hurt <= 0: return ["the Shelly did not hurt Ruby: the scene is void"]
    return [] if healed >= min(hurt, ex["heal"]) * (1 - TOL) else ["Ruby got back %d (want %d)" % (healed, min(hurt, ex["heal"]))]


def judge_boost(alone, both, ex):
    if alone <= 0: return ["Ruby did not walk"]
    r = both / alone
    return [] if abs(r - (1 + ex["boost"] / 100)) <= 0.04 else ["together %.0f u/s, alone %.0f u/s: x%.3f (want x%.2f)" % (both, alone, r, 1 + ex["boost"] / 100)]


# ------------------------------------------------------------------ live
class Run(CS.Scene):
    def watch(self, n, who, acts=None):
        """n steps (2 ticks) with acts each step -> [(tick, {i: hp})]"""
        out = []
        for _ in range(n):
            r = self.step(acts); out.append((int(r.tick), {i: int(r.pl[i].hp) for i in who}))
        return r, out


def losses(hp0, tr, i):
    out, h = [], hp0
    for _, d in tr:
        if d[i] < h: out.append(h - d[i])
        h = d[i]
    return out


def lane(spots):
    """check_scene.lane, but with no PayloadTrack tile ahead (super_audit.track_free: a projectile ends on one on this host)"""
    for k, (x, y, dirs) in enumerate(spots):
        for d in dirs:
            if (-d[0], -d[1]) in dirs and SA.track_free(x, y, d[0], d[1]) >= SA.CORR + 1: return k, d
    return CS.lane(spots)


class Lane:
    """the lane spot k and its direction; home: every player on a spot of its own, none on the lane's (an 11th spot)"""
    def __init__(self, spots):
        k, (dx, dy) = lane(spots); rest = [p for j, p in enumerate(spots) if j != k]
        self.home = {i: (int(rest[i][0]), int(rest[i][1])) for i in range(CS.PLAYERS)}
        self.x, self.y = spots[k][:2]; self.dx, self.dy = dx, dy; self.aim = CS.aim_of(dx, dy)
        self.md = CS.dir_of(dx, dy)

    def at(self, d, s=0):
        return (self.x + self.dx * d - self.dy * s, self.y + self.dy * d + self.dx * s)


def frogs(R, L, ex):
    out = {}
    F = L.at(-BACK); land = L.at(FROG_R - BACK)
    r = R.place({**L.home, FROGS: F, BULL: land}); hp0 = int(r.pl[BULL].hp)
    R.step({FROGS: CS.act(CS.ATTACK, L.aim)}, 1); _, tr = R.watch(25, [BULL])
    lost = sum(losses(hp0, tr, BULL))
    print("newbrawl_check2: frog 1 at %d u: the enemy there lost %s" % (FROG_R, losses(hp0, tr, BULL)), flush=True)
    out["Thunder Frogs: a frog hurts the enemy where it lands"] = judge_land(lost, ex)
    # the triangle: him at F, frog 1 at `land`, frog 2 at F + FROG_R along aim + FROG_TURN
    a2 = np.radians(FROG_TURN); along2, across2 = -BACK + FROG_R * np.cos(a2), FROG_R * np.sin(a2)
    side_spot = L.at((-BACK + FROG_R - BACK) / 2)                      # the side him - frog 1, half way
    inner_spot = L.at((-BACK + (FROG_R - BACK) + along2) / 3, across2 / 3)   # the centroid
    r = R.place({**L.home, FROGS: F, BULL: side_spot, SHELLY: inner_spot})
    print("newbrawl_check2: triangle: side enemy at %d,%d (want %d,%d), inner at %d,%d (want %d,%d)" % (
        r.pl[BULL].x, r.pl[BULL].y, side_spot[0], side_spot[1], r.pl[SHELLY].x, r.pl[SHELLY].y, inner_spot[0], inner_spot[1]), flush=True)
    h0 = {BULL: int(r.pl[BULL].hp), SHELLY: int(r.pl[SHELLY].hp)}
    R.step({FROGS: CS.act(CS.ATTACK, L.aim + FROG_TURN)}, 1); r, tr = R.watch(25, [BULL, SHELLY])
    side, inner, ammo = losses(h0[BULL], tr, BULL), losses(h0[SHELLY], tr, SHELLY), int(r.pl[FROGS].ammo)
    print("newbrawl_check2: triangle: side %s, inner %s, ammo %d" % (side, inner, ammo), flush=True)
    out["Thunder Frogs: the triangle, sides harder, ammo back"] = judge_triangle(side, inner, ammo, ex)
    # 1 again: with the frogs back he throws again
    r = R.place({**L.home, FROGS: F, BULL: land}); hp0 = int(r.pl[BULL].hp)
    R.step({FROGS: CS.act(CS.ATTACK, L.aim)}, 1); r, tr = R.watch(25, [BULL])
    print("newbrawl_check2: a frog after the triangle: the enemy there lost %s, ammo %d" % (losses(hp0, tr, BULL), int(r.pl[FROGS].ammo)), flush=True)
    out["Thunder Frogs: after the triangle he throws again"] = judge_land(sum(losses(hp0, tr, BULL)), ex)
    return out


def rey(R, L, ex):
    out = {}
    pos = {**L.home, REY: L.at(0), BULL: L.at(REY_D)}
    away = CS.act(CS.NONE, L.aim + 120)
    R.idle[REY] = away   # his idle steps (placing, waiting) aim away too: the mark fills from any step's aim
    def shot(aim_steps):
        R.place(pos); R.watch(DECAY, [BULL], {REY: away})          # the old mark goes
        r = R.place(pos); hp0 = int(r.pl[BULL].hp)
        for _ in range(aim_steps): R.step({REY: CS.act(CS.NONE, L.aim)})
        R.step({REY: CS.act(CS.ATTACK, L.aim)}, 1); _, tr = R.watch(12, [BULL], {REY: away})
        return sum(losses(hp0, tr, BULL))
    none, half, full = shot(0), shot(6), shot(13)
    print("newbrawl_check2: Rey's shot after 0 / 12 / 26 ticks of aim: %d / %d / %d" % (none, half, full), flush=True)
    out["Rey: the mark fills with the aim"] = judge_marks(none, half, full, ex)
    # the super
    R.place(pos); R.watch(DECAY, [BULL], {REY: away})
    r = R.place(pos); hp0 = int(r.pl[BULL].hp); R.fill_super(REY)
    R.step({REY: CS.act(CS.SUPER, L.aim, 1.0)}, 1)
    _, tr1 = R.watch(25, [BULL], {REY: CS.act(CS.ATTACK, L.aim)})   # 50 ticks: his attacks do nothing
    _, tr2 = R.watch(20, [BULL], {REY: away})
    early, late = sum(losses(hp0, tr1, BULL)), sum(losses(tr1[-1][1][BULL], tr2, BULL))
    print("newbrawl_check2: Rey's super: during the channel %d, after %d" % (early, late), flush=True)
    out["Rey: the super channels, then a full-mark shot"] = judge_channel(early, late, ex)
    R.place(pos); R.watch(DECAY, [BULL], {REY: away})
    r = R.place(pos); hp0 = int(r.pl[BULL].hp); R.fill_super(REY)
    R.step({REY: CS.act(CS.SUPER, L.aim, 1.0)}, 1); R.watch(6, [BULL], {REY: away})
    r = R.step({REY: CS.act(CS.SUPER, L.aim, 1.0)}, 1); t0 = int(r.tick); _, tr = R.watch(15, [BULL], {REY: away})
    hit = next((t - t0 for t, d in tr if d[BULL] < hp0), None)
    print("newbrawl_check2: Rey's recast: hit %s ticks after the second press, %d" % (hit, sum(losses(hp0, tr, BULL))), flush=True)
    out["Rey: the second press fires at once"] = judge_recast(hit, sum(losses(hp0, tr, BULL)), ex)
    R.idle[REY] = CS.IDLE
    return out


def ruby(R, L, ex):
    out = {}
    w = CARD_D * CARD_W // 1000
    def cards(spot):
        r = R.place({**L.home, RUBY: L.at(0), BULL: spot}); hp0 = int(r.pl[BULL].hp)
        R.step({RUBY: CS.act(CS.ATTACK, L.aim)}, 1); _, tr = R.watch(14, [BULL])
        R.watch(10, [BULL])   # the ammo
        return sum(losses(hp0, tr, BULL))
    cross, between, side = cards(L.at(CARD_D // 2)), cards(L.at(CARD_D // 4)), cards(L.at(CARD_D // 4, -w))
    if side == 0: side = cards(L.at(CARD_D // 4, w))   # the first card's side (its sign) is the other one
    print("newbrawl_check2: Ruby's cards: at the crossing %d, between %d, beside %d" % (cross, between, side), flush=True)
    out["Ruby: both cards where they cross, one beside, none between"] = judge_cards(cross, between, side, ex)
    # the zone
    spot = L.at(ZONE_D)
    r = R.place({**L.home, RUBY: L.at(0), BULL: spot}); hp0 = int(r.pl[BULL].hp)
    R.fill_super(RUBY); R.step({RUBY: CS.act(CS.SUPER, L.aim, ex["zone_sd"])}, 1)
    _, tr = R.watch(30, [BULL])   # the lob's flight (~15 ticks) and two zone hits (21 ticks apart); still inside its 80 ticks
    ls = losses(hp0, tr, BULL); first = ls[0] if ls else 0
    R.fill_super(BULL); r0 = R.step(); x0, y0 = r0.pl[BULL].x, r0.pl[BULL].y
    R.step({BULL: CS.act(CS.SUPER, L.aim + 180, 1.0)}, 1); r, tr2 = R.watch(10, [BULL])
    moved_in = float(np.hypot(r.pl[BULL].x - x0, r.pl[BULL].y - y0))
    total = sum(ls) + sum(losses(tr[-1][1][BULL], tr2, BULL)) if tr else 0
    R.watch(20, [BULL])   # the zone ends (80 ticks) and the grounding (5 more)
    r = R.place({**L.home, BULL: spot}); x0, y0 = r.pl[BULL].x, r.pl[BULL].y   # Ruby at her home spot: off his path
    R.fill_super(BULL); R.step({BULL: CS.act(CS.SUPER, L.aim + 180, 1.0)}, 1); r, _ = R.watch(10, [BULL])
    moved_out = float(np.hypot(r.pl[BULL].x - x0, r.pl[BULL].y - y0))
    print("newbrawl_check2: Ruby's zone: losses %s (max HP %d), Bull's charge grounded %.0f u, after %.0f u" % (ls, hp0, moved_in, moved_out), flush=True)
    out["Ruby: the zone hits for a share of max HP and grounds"] = judge_zone(first, total, hp0, moved_in, moved_out, ex)
    return out


def partners(R, L, ex):
    out = {}
    # a Shelly hurts Ruby from beside the lane (her shells fly across it), then Rey, 1500 u before her, shoots through her
    spot = L.at(1500); r = R.place({**L.home, RUBY: spot, SHELLY: L.at(1500, 400), REY: L.at(0)})   # a place heals: one place
    hp0 = int(r.pl[RUBY].hp)
    R.step({SHELLY: CS.act(CS.ATTACK, L.aim - 90)}, 1); r, _ = R.watch(6, [RUBY])
    hurt = hp0 - int(r.pl[RUBY].hp); h1 = int(r.pl[RUBY].hp)
    aim = CS.aim_of(r.pl[RUBY].x - r.pl[REY].x, r.pl[RUBY].y - r.pl[REY].y)
    R.step({REY: CS.act(CS.ATTACK, aim)}, 1); r, _ = R.watch(10, [RUBY], {REY: CS.act(CS.NONE, aim + 120)})
    healed = int(r.pl[RUBY].hp) - h1
    print("newbrawl_check2: Ruby hurt %d by the Shelly, healed %d by Rey's shot" % (hurt, healed), flush=True)
    out["Rey's shot heals Ruby"] = judge_heal(hurt, healed, ex)
    def walk(who):
        r = R.place({**L.home, RUBY: L.at(-BACK), REY: L.at(-BACK, 300 if REY in who else 900)})
        x0, t0 = r.pl[RUBY].x, r.tick; y0 = r.pl[RUBY].y
        for _ in range(8): r = R.step({i: CS.act(CS.NONE, L.aim, 0.0, L.md) for i in who})
        return float(np.hypot(r.pl[RUBY].x - x0, r.pl[RUBY].y - y0)) * 20.0 / max(1, r.tick - t0)
    alone, both = walk([RUBY]), walk([RUBY, REY])
    print("newbrawl_check2: Ruby walks %.0f u/s alone, %.0f u/s with Rey" % (alone, both), flush=True)
    out["Rey and Ruby walking together: 10 % faster"] = judge_boost(alone, both, ex)
    return out


def main():
    a = CS.args(__doc__)
    if a.check: return _check()
    ex = table()
    if ex is None: print("newbrawl_check2: Thunder Frogs / Rey / Ruby are not in the tables: run python -m realgame.v70_port first"); sys.exit(2)
    L = Lane(SA.find_spots(SA.MAP, n=CS.PLAYERS + 1))
    print("newbrawl_check2: expected (x2 power level): %s" % ex, flush=True)
    inst, secs = CS.boot("newbrawl2", a.host_args)
    print("newbrawl_check2: host ready in %.0f s" % secs, flush=True)
    fails = {}
    try:
        CS.new_battle(inst, SEED + a.seed, NAMES)
        R = Run(inst); R.step(ticks=10); R.place(L.home)
        for part in (frogs, rey, partners, ruby):
            try: fails.update(part(R, L, ex))
            except Exception as e: fails[part.__name__ + ": the scene broke"] = ["%s: %s" % (type(e).__name__, e)]
    finally:
        inst.close()
    CS.report(fails, "newbrawl_check2")


def _check():
    ex = {"frog": 960, "side": 3000, "inner": 2100, "rey": 1800, "rey_full": 3600, "card": 800, "sweet": 800, "pct": 15,
          "heal": 1600, "boost": 10, "zone_sd": ZONE_D / 2700}
    t = table()
    if t is not None:
        assert {k: t[k] for k in ex} == ex, t
    else: print("newbrawl_check2: ported rows not in the tables: table numbers not checked")
    assert judge_land(960, ex) == [] and judge_land(0, ex)
    assert judge_triangle([3000], [2100], 2000, ex) == [] and len(judge_triangle([2100], [3000], 0, ex)) == 3
    assert judge_marks(1850, 2700, 3600, ex) == [] and len(judge_marks(3600, 3600, 3600, ex)) == 2
    assert judge_channel(0, 3600, ex) == [] and len(judge_channel(1800, 0, ex)) == 2
    assert judge_recast(4, 2600, ex) == [] and len(judge_recast(None, 3600, ex)) == 2
    assert judge_cards(2400, 0, 800, ex) == [] and len(judge_cards(1600, 800, 0, ex)) == 3
    assert judge_zone(1170, 3000, 7800, 0, 1500, ex) == [] and len(judge_zone(0, 0, 7800, 1500, 0, ex)) == 4
    assert judge_heal(960, 960, ex) == [] and judge_heal(0, 0, ex) and judge_heal(2000, 100, ex)
    assert judge_boost(700, 770, ex) == [] and judge_boost(700, 700, ex)
    # scene geometry inside the find_spots corridor (2400 u each way) and the ranges
    assert FROG_R - BACK < SA.CORR * SA.TILE and CARD_D // 2 < SA.CORR * SA.TILE and REY_D < SA.CORR * SA.TILE and ZONE_D < SA.CORR * SA.TILE
    w = CARD_D * CARD_W // 1000
    assert w > 120 + 120 + 60   # a quarter out the cards pass an enemy on the lane by more than both radii
    print("newbrawl_check2 ok: judging (landing, triangle, marks, channel, recast, cards, zone, heal, boost), scene distances%s"
          % ("" if t is None else ", table numbers"))


if __name__ == "__main__":
    main()
