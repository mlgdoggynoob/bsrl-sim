"""Live check of Berry's ice cream (Painter, bsrl-sim #113; env.c zones). One boot, one battle on super_audit.MAP (storm off,
every native AI off, teams of two: 0+5, 1+6, ...), Berry (player 0) against Shelly targets, on a spot with a clear corridor both
ways (the puddle point P, Berry LOB_D behind it: a lobbed attack lands at full range):
  1. an enemy at P: Berry's attack hits it on impact (PainterAreaExplosion), then its puddle (PainterAreaEffect, HotAndDot)
     hurts it again once a second (ZONE_DMG each: 100 % of the attack's Damage, x2 power level), and each of those hits
     charges Berry's super as much as the impact did;
  2. the same enemy put back at P after the puddle's 6 s (TimeMs 5999): it loses nothing;
  3. a hurt teammate at P (shot by an enemy first): the puddle heals it once a second (ZONE_HEAL each: 50 % of ZONE_DMG) and
     never hurts it (the impact's own heal is printed, not judged: doug_check judges it);
  4. Berry's super through an enemy: its trail of puddles hurts it at most once a second (the attack's puddles and the
     trail's share one owner limit, SameAreaEffectCanNotDamageMs 1000), and those hits do not charge her super (a super's
     area is not taken for an attack's puddle).
python -m checks.berry_check            python -m checks.berry_check --check   (no host: the judging rules)"""
from checks import super_audit as SA
from checks import check_scene as CS

TILE = SA.TILE
LOB_D = 1900          # PainterWeapon CastingRange 19 x 100: the lob lands here
ZONE_DMG = 1320       # PainterAreaEffect Damage 100 % (DamageScaleType 4) of PainterWeapon Damage 660, x2 power level (env.c zone_add)
ZONE_HEAL = 660       # CustomValue 50 % of ZONE_DMG
FIRST_PUDDLE = 30     # ticks after the fire: the lob lands at ~19, the puddle's first tick comes a second later (DelayFirstTick)
TOL = 0.2             # a puddle hit / heal within 20 % of its number (a step can hold a few HP of regeneration)
GAP = 16              # puddle hits come 20 ticks apart (1 s); two hits closer than this are two zones acting at once
WATCH = 70            # ticks watched after a lob (flight ~18 ticks, then 2-3 puddle ticks)
AFTER = 150           # ticks after the fire the enemy goes back to P (the puddle lives ~120 ticks after the landing)
TRAIL_W = 60          # ticks watched after the dash's end in scene 4
DASH_D = 2500         # PainterUlti CastingRange 25 (AlwaysCastAtMaxRange)
NAMES = ["Painter"] + [SA.FILLER] * 9
MATE, ENEMY, SHOOTER = 5, 9, 6   # teams of two: 5 is Berry's teammate; 9 and 6 are enemies
DASH_HIT = 600        # scene 4: the enemy stands this far ahead of Berry on the dash's path
TEAMS = [1, 2, 3, 4, 5] * 2   # team groups of players 0..9: teams of two (0+5, 1+6, ...)
SHOOT_D = 300         # scene 3: the shooter this far past P (a filler Shelly's shot at 700 u hurt nobody, at 300 u 3000)


lane = CS.lane   # (spot index, direction): the first spot with a clear corridor both ways along one direction


def changes(track):
    """[(tick, hp, charge)] -> [(tick, hp change, charge change)] of the steps where the HP changed"""
    return [(t1, h1 - h0, c1 - c0) for (t0, h0, c0), (t1, h1, c1) in zip(track, track[1:]) if h1 != h0]


def near(v, want): return abs(v - want) <= TOL * want


def judge_enemy(ch):
    """scene 1: [(tick, hp change, Berry's charge change)] of the enemy at P after the fire -> [problems]"""
    bad = []; loss = [(t, -d, c) for t, d, c in ch if d < 0]
    if not loss: return ["the enemy at the landing point lost no HP"]
    if loss[0][1] < ZONE_DMG / 2: bad.append(f"the impact took {loss[0][1]} (want about {ZONE_DMG})")
    dot = loss[1:]
    if len(dot) < 2: bad.append(f"{len(dot)} puddle hits after the impact (want >= 2): {dot}")
    odd = [d for _, d, _ in dot if not near(d, ZONE_DMG)]
    if odd: bad.append(f"puddle hits {odd} (want {ZONE_DMG} each)")
    if any(b[0] - a[0] < GAP for a, b in zip(loss[1:], loss[2:])): bad.append(f"puddle hits closer than {GAP} ticks: {[t for t, _, _ in dot]}")
    odd = [c for _, _, c in dot if not near(c, loss[0][2])]   # the attack's charge: UltiChargeMul 75 % of 660 = 495
    if dot and odd: bad.append(f"the puddle's hits charged Berry's super {odd} (want the impact's {loss[0][2]} each)")
    return bad


def judge_gone(loss):
    """scene 2: HP the enemy lost back at P after the puddle's life -> [problems]"""
    return [f"the enemy lost {loss} HP at P after the puddle was over"] if loss > 0 else []


def judge_mate(ch, hurt):
    """scene 3: [(ticks after the fire, hp change, _)] of the teammate at P; hurt: it was down by 3 * ZONE_HEAL at the fire.
    Judged: >= 2 puddle heals of ZONE_HEAL (from FIRST_PUDDLE on, GAP apart) and no HP lost; the impact's own heal (a
    HealAndDamage area's, env.c area_heal) is only printed here (doug_check judges it)"""
    if not hurt: return [f"the teammate was not hurt by {3 * ZONE_HEAL}+ before the lob: the scene is void"]
    bad = []; gain = [(t, d) for t, d, _ in ch if d > 0]; loss = [d for _, d, _ in ch if d < 0]
    if loss: bad.append(f"the teammate lost HP in Berry's puddle: {loss}")
    heals = [(t, d) for t, d in gain if t >= FIRST_PUDDLE and near(d, ZONE_HEAL)]
    if len(heals) < 2: bad.append(f"{len(heals)} puddle heals of about {ZONE_HEAL} (want >= 2); HP gains {gain}")
    if any(b[0] - a[0] < GAP for a, b in zip(heals, heals[1:])): bad.append(f"puddle heals closer than {GAP} ticks: {heals}")
    return bad


def judge_trail(ch, contact):
    """scene 4: [(tick, hp change, Berry's charge change)] of the enemy on the dash's path after the dash; contact: it was hit
    by the dash"""
    bad = [] if contact else ["the dash did not hit the enemy on its path"]
    loss = [(t, -d, c) for t, d, c in ch if d < 0]
    if not loss: return bad + ["the enemy in the trail lost no HP after the dash"]
    odd = [d for _, d, _ in loss if not near(d, ZONE_DMG)]
    if odd: bad.append(f"trail hits {odd} (want {ZONE_DMG} each)")
    if any(b[0] - a[0] < GAP for a, b in zip(loss, loss[1:])): bad.append(f"trail hits closer than {GAP} ticks: {[t for t, _, _ in loss]}")
    if any(c > 0 for _, _, c in loss): bad.append(f"trail hits charged Berry's super: {[c for _, _, c in loss]}")
    return bad


class Run(CS.Scene):
    def watch(self, i, n, acts=None, r=None):
        """n ticks of steps -> (last response, [(tick, player i's hp, Berry's super charge)]); each read at once (a response is a
        view of the host's buffer)"""
        tr = [] if r is None else [(r.tick, r.pl[i].hp, r.pl[0].super_charge)]; k = 0
        while k < n:
            r = self.step(acts); k += 2
            tr.append((r.tick, r.pl[i].hp if r.pl[i].alive else 0, r.pl[0].super_charge))
        return r, tr


class Spot:
    """the puddle point P (spot k's centre), the corridor's direction, Berry's spot LOB_D behind P, the aim"""
    def __init__(self, spots, k, d):
        self.dx, self.dy = d; self.px, self.py = spots[k][:2]
        self.bx, self.by = self.px - self.dx * LOB_D, self.py - self.dy * LOB_D; self.aim = CS.aim_of(self.dx, self.dy)


def enemy(R, P, home):
    """1. an enemy at P: impact, then the puddle once a second (and Berry's super charge from each puddle hit) -> (problems,
    the fire's tick, the last response)"""
    r = R.place({0: (P.bx, P.by), ENEMY: (P.px, P.py)}); f0 = r.tick
    R.step({0: CS.act(CS.ATTACK, P.aim)}, 1)
    r, tr = R.watch(ENEMY, WATCH, r=r); ch = changes(tr)
    print(f"berry_check: enemy at the landing point: HP changes {[(t - f0, d) for t, d, _ in ch]}, Berry's charge "
          f"{[(t - f0, c) for t, _, c in ch]}", flush=True)
    bad = judge_enemy(ch)
    R.place({ENEMY: home[ENEMY]})
    return bad, f0, r


def gone(R, P, home, f0, r):
    """2. back at P after the puddle's life (AFTER ticks from the fire at f0) -> [problems]"""
    while r.tick < f0 + AFTER: r = R.step()
    r = R.place({ENEMY: (P.px, P.py)}); hp0 = r.pl[ENEMY].hp
    r, tr = R.watch(ENEMY, 30, r=r); lost = hp0 - min(h for _, h, _ in tr)
    print(f"berry_check: enemy back at P {r.tick - f0} ticks after the fire: lost {lost}", flush=True)
    bad = judge_gone(lost)
    R.place({ENEMY: home[ENEMY]})
    return bad


def mate(R, P, home):
    """3. a hurt teammate at P: healed once a second, never hurt -> [problems]"""
    r = R.place({0: (P.bx, P.by), MATE: (P.px, P.py), SHOOTER: (P.px + P.dx * SHOOT_D, P.py + P.dy * SHOOT_D)})
    for _ in range(2):   # a shot or two (a setup would heal the teammate); the shooter stays: only the teammate is judged
        if r.pl[MATE].hp < r.pl[MATE].max_hp: break
        R.step({SHOOTER: (-1, 1, (P.aim + 180) % 360, 1.0)}, 1)
        for _ in range(3): r = R.step()
    hurt = r.pl[MATE].max_hp - r.pl[MATE].hp >= 3 * ZONE_HEAL; f1 = r.tick; hp1 = r.pl[MATE].hp
    R.step({0: CS.act(CS.ATTACK, P.aim)}, 1)
    r, tr = R.watch(MATE, WATCH, r=r); ch = [(t - f1, d, c) for t, d, c in changes(tr)]
    imp = [d for t, d, _ in ch if 0 < d and t < FIRST_PUDDLE]
    print(f"berry_check: hurt teammate at P (HP {hp1} of {r.pl[MATE].max_hp}): HP changes {[(t, d) for t, d, _ in ch]} "
          f"(the impact's own heal: {imp or 'none'}, not judged)", flush=True)
    bad = judge_mate(ch, hurt)
    R.place({MATE: home[MATE]})
    while r.tick < f1 + AFTER: r = R.step()
    return bad


def trail(R, P):
    """4. the super through an enemy DASH_HIT ahead: the trail hurts it at most once a second -> [problems]"""
    r = R.place({0: (P.bx, P.by), ENEMY: (P.bx + P.dx * DASH_HIT, P.by + P.dy * DASH_HIT)}); hpe = r.pl[ENEMY].hp
    R.cast(0, P.aim, 1.0)
    for _ in range(9): r = R.step()   # 2500 u at 3000 u/s ~ 17 ticks
    contact = r.pl[ENEMY].hp < hpe; f2 = r.tick
    r, tr = R.watch(ENEMY, TRAIL_W, r=r); ch = changes(tr)
    print(f"berry_check: enemy in the trail: dash took {hpe - tr[0][1]}, then HP changes {[(t - f2, d) for t, d, _ in ch]}", flush=True)
    return judge_trail(ch, contact)


def main():
    a = CS.parser(__doc__).parse_args()
    if a.check: return _check()
    spots = SA.find_spots(SA.MAP)
    inst, secs = CS.boot("berry", a.host_args)
    print("berry_check: host ready in %.0f s" % secs, flush=True)
    fails = {}
    try:
        dv = CS.div(NAMES); dv["team_groups"] = TEAMS
        R = CS.battle(inst, 93600200 + a.seed, dv, Run)
        k, d = lane(spots)
        home = CS.home(spots); home[0], home[k] = home[k], home[0]
        P = Spot(spots, k, d)
        R.place(home)
        fails["attack puddle hurts an enemy once a second"], f0, r = enemy(R, P, home)
        fails["puddle over after its 6 s"] = gone(R, P, home, f0, r)
        fails["attack puddle heals a teammate, never hurts it"] = mate(R, P, home)
        fails["trail hurts at most once a second"] = trail(R, P)
    finally:
        inst.close()
    CS.report(fails, "berry_check")


def _check():
    tr = [(0, 7200, 0), (2, 7200, 0), (20, 5880, 300), (40, 4560, 250), (60, 3240, 250)]
    assert changes(tr) == [(20, -1320, 300), (40, -1320, -50), (60, -1320, 0)]
    good = [(20, -1320, 495), (40, -1320, 495), (60, -1300, 480)]
    assert judge_enemy(good) == []
    assert len(judge_enemy([good[0], (40, -1320, 1320), (60, -1320, 1320)])) == 1   # charged as a super's hit, not the attack's
    assert judge_enemy([]) and len(judge_enemy(good[:1])) == 1                    # an inert puddle: impact only
    assert len(judge_enemy([good[0], (40, -2640, 495), (60, -1320, 495)])) == 1   # two zones at once
    assert len(judge_enemy([good[0], (40, -1320, 495), (44, -1320, 495)])) == 1   # too close
    assert len(judge_enemy([good[0], (40, -1320, 0), (60, -1320, 0)])) == 1       # no super charge
    assert judge_gone(0) == [] and judge_gone(10)
    heal = [(19, 660, 0), (41, 660, 0), (55, 1014, 0), (61, 650, 0)]
    assert judge_mate(heal, True) == [] and judge_mate(heal[1:], True) == [] and judge_mate(heal, False)
    assert len(judge_mate(heal[:2], True)) == 1                                       # the impact's heal is not a puddle heal
    assert len(judge_mate([(41, 660, 0), (45, 660, 0)], True)) == 1                   # two zones at once
    assert len(judge_mate(heal + [(70, -1320, 0)], True)) == 1
    assert judge_trail([(20, -1320, 0), (40, -1320, 0)], True) == [] and len(judge_trail([], True)) == 1
    assert len(judge_trail([(20, -1320, 495), (40, -1320, 0)], True)) == 1
    assert len(judge_trail([(20, -1320, 0), (24, -1320, 0)], False)) == 2
    sp = [(0, 0, [(1, 0), (0, 1)]), (0, 0, [(0, 1), (-1, 0), (0, -1)])]
    assert lane(sp) == (1, (0, 1))
    assert LOB_D < SA.CORR * TILE and DASH_D - LOB_D < SA.CORR * TILE and SHOOT_D < SA.CORR * TILE
    print("berry_check ok: judging (enemy, puddle over, teammate, trail), lane pick, scene distances")


if __name__ == "__main__":
    main()
