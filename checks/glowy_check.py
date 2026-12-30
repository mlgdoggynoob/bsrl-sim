"""Live check of Glowy's glowbeam tethers (Mender, bsrl-sim #113; engine/native/loader/superfix_status.c mender_tick,
superfix_mender_hit). One boot, one battle on super_audit.MAP (storm off, every native AI off, teams of two: 0+5, 1+6, ...),
Glowy (player 0), Shelly targets, Glowy at a spot whose lane is clear of walls and of the PayloadTrack (its trains stop shots):
  1. the beam on an enemy 600 u ahead: the hit (HIT), then the enemy tether's TETHER_DMG every EVERY ticks;
  2. the enemy taken out of range (> 2500 u) for SHORT ticks and back: the tether still holds and hurts again;
  3. out of range for LONG ticks (> the tether status's 30): it breaks, nothing more once the enemy is back;
  4. a new tether, then both moved to a spot with a wall between them (out of sight) for LONG ticks: it breaks the same way;
  5. the beam on a hurt teammate: no damage, the ally tether heals TETHER_HEAL every EVERY ticks and charges Glowy's super
     (characters.csv ChargeUltiFromHealing 100).
python -m checks.glowy_check            python -m checks.glowy_check --check   (no host: the judging rules, the wall-pair finder)"""
import numpy as np
from checks import super_audit as SA
from checks import check_scene as CS
from checks.doug_check import Run

TILE = SA.TILE
HIT = 560            # MenderWeapon Damage 280 x2 power level (env.c's root)
TETHER_DMG = 220     # Brawler_Mender Values[1] 110 x2 power level
TETHER_HEAL = 180    # Values[0] 90 x P11_SCALE 2
EVERY = 4            # Values[2]: ticks between two tether ticks
TOL = 0.2            # an HP change within 20 % of its number
D_HIT = 600          # the target this far ahead (CastingRange 22 -> 2200)
SHORT, LONG = 12, 44 # ticks out of range / sight: under and over the tether statuses' DurationTicks 30
WATCH = 40           # ticks watched while a tether works
GAP = 4              # scene 4: tiles between Glowy and the enemy (1200 u, in range), a wall between them
NAMES = ["Mender"] + [SA.FILLER] * 9
MATE, EN, SH = 5, 2, 3   # Glowy's teammate, the enemy, the Shelly that hurts the teammate (an enemy of it)
SEED = 93600500      # the battle's seed (+ --seed)
AWAY_MIN = 3000      # the far spot at least this far from Glowy (the tether holds to 2500 u)
BACK_WATCH = 24      # scenes 2-4: ticks watched after the enemy is back
MADE_WATCH = 12      # scene 4: ticks watched while the new tether is made
RELOAD_STEPS = 10    # steps for the beam's ammo to come back
SHOT_D = 300         # scene 5: the Shelly this far past the teammate
HURT = 3000          # scene 5: the teammate hurt to this much below its max HP


def near(v, want): return abs(v - want) <= TOL * want


deltas = CS.deltas   # [(tick, HP change)] of a watch [(tick, hp)] that started at hp0, non-zero changes only


def judge_dot(ch, n, hit):
    """HP changes of a tethered enemy over n ticks (hit: the beam's hit is in them)"""
    loss = [-d for _, d in ch if d < 0]
    bad = []
    if hit and not (loss and (near(loss[0], HIT) or near(loss[0], HIT + TETHER_DMG))):
        bad.append(f"first loss {loss[:1]} (want the hit, about {HIT})")
    ticks = [d for d in (loss[1:] if hit else loss) if near(d, TETHER_DMG)]
    if len(ticks) < n // EVERY - 2: bad.append(f"{len(ticks)} tether ticks of about {TETHER_DMG} in {n} ticks (want ~{n // EVERY}; losses {loss})")
    big = [d for d in (loss[1:] if hit else loss) if not near(d, TETHER_DMG)]
    if big: bad.append(f"other losses {big}")
    return bad


def judge_none(ch, after):
    """no HP loss later than tick `after` (regeneration may add)"""
    late = [(t, d) for t, d in ch if d < 0 and t > after]
    return [f"HP losses after the tether should have ended: {late}"] if late else []


def judge_heal(ch, n, dc):
    """HP changes of the hurt teammate over n ticks and Glowy's super charge change"""
    bad = []
    if any(d < 0 for _, d in ch): bad.append(f"the teammate lost HP: {[d for _, d in ch if d < 0]}")
    ticks = [d for _, d in ch if near(d, TETHER_HEAL)]
    if len(ticks) < n // EVERY - 2: bad.append(f"{len(ticks)} heals of about {TETHER_HEAL} in {n} ticks (gains {[d for _, d in ch if d > 0]})")
    if dc <= 0: bad.append(f"the heals did not charge Glowy's super (change {dc})")
    return bad


def lane(spots):
    """(spot index, direction) with a clear corridor and no PayloadTrack up to 2 tiles past D_HIT"""
    for k, dirs in sorted(SA.track_spots(spots, D_HIT).items()):
        return k, dirs[0]
    raise RuntimeError("no spot with a lane clear of the track")


def wall_pair(location=SA.MAP, gap=GAP):
    """((gx, gy), (ex, ey)) world centres of two open tiles gap tiles apart on a row or column with a projectile-blocking tile
    on the line between them; both 3x3 neighbourhoods free of anything solid and of the PayloadTrack"""
    from nbpc import diversity as D
    ids, rows = D.map_reference(location); H, W = len(rows), len(rows[0])
    tab = D.table("tiles.csv")
    shot = {i for _, (i, r) in tab.items() if r.get("BlocksProjectiles") == "true"}
    move = {i for _, (i, r) in tab.items() if r.get("BlocksMovement") == "true"}
    a = np.asarray(ids).reshape(H, W); raw = np.array([list(r) for r in rows])
    wall = np.isin(a, list(shot)); solid = wall | np.isin(a, list(move)) | np.char.isdigit(raw) | SA._track_map(location)
    return _wall_pair(wall, solid, gap)


def _wall_pair(wall, solid, gap):
    H, W = wall.shape
    def free(x, y): return 1 <= x < W - 1 and 1 <= y < H - 1 and not solid[y - 1:y + 2, x - 1:x + 2].any()
    for y in range(H):
        for x in range(W):
            if not free(x, y): continue
            for dx, dy in ((1, 0), (0, 1)):
                ex, ey = x + dx * gap, y + dy * gap
                if free(ex, ey) and any(wall[y + dy * k, x + dx * k] for k in range(2, gap - 1)):
                    return ((x + 0.5) * TILE, (y + 0.5) * TILE), ((ex + 0.5) * TILE, (ey + 0.5) * TILE)
    raise RuntimeError("no wall pair")


class Scene:
    """Glowy (player 0) at the lane spot, the beam fwd along the lane (at(d): d ahead), `away` a spot far out of range"""
    def __init__(self, R, spots):
        self.R = R
        k, (dx, dy) = lane(spots)
        self.home = home = CS.swap_home(spots, k)
        self.gx, self.gy = gx, gy = spots[k][:2]; self.dx, self.dy = dx, dy
        self.fwd = CS.aim_of(dx, dy); self.back = (self.fwd + 180) % 360
        far = max((i for i in range(1, 10) if i not in (EN, MATE, SH)), key=lambda i: np.hypot(home[i][0] - gx, home[i][1] - gy))
        self.away = home[far]   # a spot far out of range (> 2500 u) for the enemy
        assert np.hypot(self.away[0] - gx, self.away[1] - gy) > AWAY_MIN, self.away

    def at(self, d): return (self.gx + self.dx * d, self.gy + self.dy * d)

    def watch(self, i, n):
        """n ticks one by one -> (last response, [(tick, hp of player i)])"""
        tr = []; r = None
        for _ in range(n):
            r = self.R.step(ticks=1); tr.append((int(r.tick), int(r.pl[i].hp) if r.pl[i].alive else 0))
        return r, tr

    def shoot(self, i, d):
        """Glowy at her spot, player i d ahead, the ammo back, one beam at it -> i's HP before the beam"""
        R = self.R
        r = R.place({0: self.at(0), i: self.at(d)})
        for _ in range(RELOAD_STEPS): r = R.step()   # the ammo comes back
        hp0 = int(r.pl[i].hp)
        R.step({0: CS.act(CS.ATTACK, self.fwd, 1.0)}, 1)
        return hp0

    def away_and_back(self, n):
        """the enemy out of range for n ticks, back D_HIT ahead -> (the tick it was back, its HP changes over BACK_WATCH ticks)"""
        self.R.place({EN: self.away}); self.watch(EN, n)
        r = self.R.place({EN: self.at(D_HIT)}); hp0 = int(r.pl[EN].hp); f = int(r.tick)
        r, tr = self.watch(EN, BACK_WATCH)
        return f, deltas(hp0, tr)


def tether_hit(S):
    """scene 1: the hit and the enemy tether"""
    hp0 = S.shoot(EN, D_HIT); r, tr = S.watch(EN, WATCH); ch = deltas(hp0, tr)
    print(f"glowy_check: enemy {D_HIT} u ahead: HP changes {ch}", flush=True)
    return judge_dot(ch, WATCH, True)


def tether_holds(S):
    """scene 2: out of range for SHORT ticks, back: the tether holds"""
    f, ch = S.away_and_back(SHORT)
    print(f"glowy_check: back after {SHORT} ticks out of range: HP changes {ch}", flush=True)
    return judge_dot(ch, BACK_WATCH, False)


def tether_breaks(S):
    """scene 3: out of range for LONG ticks: it breaks"""
    f, ch = S.away_and_back(LONG)
    print(f"glowy_check: back after {LONG} ticks out of range: HP changes {ch}", flush=True)
    return judge_none(ch, f)


def tether_wall(S, gw, ew):
    """scene 4: a new tether, then a wall between them (Glowy at gw, the enemy at ew) for LONG ticks: it breaks"""
    R = S.R
    hp0 = S.shoot(EN, D_HIT); r, tr = S.watch(EN, MADE_WATCH); ch = deltas(hp0, tr)
    made = judge_dot(ch, MADE_WATCH, True)
    r = R.place({0: gw, EN: ew}); hp0 = int(r.pl[EN].hp); f = int(r.tick); r, tr = S.watch(EN, LONG); ch2 = deltas(hp0, tr)
    r = R.place({0: S.at(0), EN: S.at(D_HIT)}); hp1 = int(r.pl[EN].hp); f2 = int(r.tick); r, tr = S.watch(EN, BACK_WATCH); ch3 = deltas(hp1, tr)
    print(f"glowy_check: wall between them ({gw} / {ew}): tether made {ch}, behind the wall {ch2}, back in sight {ch3}", flush=True)
    bad = ([f"no tether to start from: {made}"] if made else []) + judge_none(ch2, f + 2) + judge_none(ch3, f2)
    R.place({EN: S.home[EN]})
    return bad


def tether_heal(S):
    """scene 5: the beam on a hurt teammate: no damage, heals, charges the super"""
    R = S.R
    r = R.place({0: S.at(0), MATE: S.at(D_HIT), SH: S.at(D_HIT + SHOT_D)})
    r = R.hurt(MATE, [SH], {SH: S.back}, r.pl[MATE].max_hp - HURT, r)
    R.place({SH: S.home[SH]})
    for _ in range(4): r = R.step()
    hp0, c0 = int(r.pl[MATE].hp), int(r.pl[0].super_charge)
    R.step({0: CS.act(CS.ATTACK, S.fwd, 1.0)}, 1)
    r, tr = S.watch(MATE, WATCH); ch = deltas(hp0, tr); dc = int(r.pl[0].super_charge) - c0
    print(f"glowy_check: hurt teammate {D_HIT} u ahead (HP {hp0}): HP changes {ch}, Glowy's charge {c0} -> {int(r.pl[0].super_charge)}", flush=True)
    return judge_heal(ch, WATCH, dc)


def main():
    a = CS.args(__doc__)
    if a.check: return _check()
    spots = SA.find_spots(SA.MAP); (gw, ew) = wall_pair()
    inst, secs = CS.boot("glowy", a.host_args)
    print("glowy_check: host ready in %.0f s" % secs, flush=True)
    fails = {}
    try:
        CS.new_battle(inst, SEED + a.seed, NAMES)
        R = Run(inst); R.step(ticks=10)
        S = Scene(R, spots)
        R.place(S.home)
        fails["beam on an enemy: hit, then the tether's damage"] = tether_hit(S)
        fails["out of range briefly: the tether holds"] = tether_holds(S)
        fails["out of range for long: the tether breaks"] = tether_breaks(S)
        fails["out of sight for long: the tether breaks"] = tether_wall(S, gw, ew)
        fails["beam on a teammate: no damage, the tether heals and charges"] = tether_heal(S)
    finally:
        inst.close()
    CS.report(fails, "glowy_check")


def _check():
    assert deltas(100, [(1, 100), (2, 90), (3, 90), (4, 95)]) == [(2, -10), (4, 5)]
    dot = [(1, -HIT)] + [(1 + EVERY * i, -TETHER_DMG) for i in range(1, 10)]
    assert judge_dot(dot, WATCH, True) == [] and judge_dot(dot[1:], WATCH, False) == []
    assert judge_dot([(1, -HIT - TETHER_DMG)] + dot[2:], WATCH, True) == []           # the hit and the first tether tick in one tick
    assert len(judge_dot([(1, -HIT)], WATCH, True)) == 1                              # the hit only: no tether
    assert len(judge_dot(dot[1:], WATCH, True)) >= 1 and judge_dot(dot + [(30, -1000)], WATCH, True)
    assert judge_none([(5, -220), (12, 1014)], 6) == [] and judge_none([(8, -220)], 6)
    heal = [(EVERY * i, TETHER_HEAL) for i in range(10)]
    assert judge_heal(heal, WATCH, 50) == [] and len(judge_heal(heal, WATCH, 0)) == 1
    assert len(judge_heal([(1, -HIT)] + heal, WATCH, 5)) == 1 and len(judge_heal([(20, 1014)], WATCH, 5)) == 1
    w = np.zeros((7, 9), bool); w[3, 5] = True
    assert _wall_pair(w, w.copy(), 4) == ((5.5 * TILE, 1.5 * TILE), (5.5 * TILE, 5.5 * TILE))   # the first (row-major) pair
    try: _wall_pair(np.zeros((7, 9), bool), np.zeros((7, 9), bool), 4); assert False   # no wall: none
    except RuntimeError: pass
    assert SHORT < 30 < LONG and D_HIT + 2 * TILE < SA.CORR * TILE and HIT == 2 * 280 and TETHER_DMG == 2 * 110 and TETHER_HEAL == 2 * 90
    print("glowy_check ok: judging (hit + tether ticks, none, heals), wall-pair finder, scene numbers")


if __name__ == "__main__":
    main()
