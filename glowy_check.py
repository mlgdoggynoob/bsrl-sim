"""Live check of Glowy's glowbeam tethers (Mender, bsrl-sim #113; engine/native/loader/superfix_status.c mender_tick,
superfix_mender_hit). One boot, one battle on super_audit.MAP (storm off, every native AI off, teams of two: 0+5, 1+6, ...),
Glowy (player 0), Shelly targets, Glowy at a spot whose lane is clear of walls and of the PayloadTrack (its trains stop shots):
  1. the beam on an enemy 600 u ahead: the hit (HIT), then the enemy tether's TETHER_DMG every EVERY ticks;
  2. the enemy taken out of range (> 2500 u) for SHORT ticks and back: the tether still holds and hurts again;
  3. out of range for LONG ticks (> the tether status's 30): it breaks, nothing more once the enemy is back;
  4. a new tether, then both moved to a spot with a wall between them (out of sight) for LONG ticks: it breaks the same way;
  5. the beam on a hurt teammate: no damage, the ally tether heals TETHER_HEAL every EVERY ticks and charges Glowy's super
     (characters.csv ChargeUltiFromHealing 100).
python -m glowy_check            python -m glowy_check --check   (no host: the judging rules, the wall-pair finder)"""
import argparse, sys, time
import numpy as np
import super_audit as SA
from doug_check import Run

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


def near(v, want): return abs(v - want) <= TOL * want


def deltas(hp0, tr):
    """[(tick, HP change)] of a watch [(tick, hp)] that started at hp0, non-zero changes only"""
    out, h = [], hp0
    for t, hp in tr:
        if hp != h: out.append((t, hp - h)); h = hp
    return out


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


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="self-check of the judging (no host)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--host-args", default="", help="extra game host arguments")
    a = ap.parse_args()
    if a.check: return _check()
    from nbpc import diversity as D
    from nbpc.instance import Instance
    spots = SA.find_spots(SA.MAP); (gw, ew) = wall_pair()
    inst = Instance(0, tag="glowy", extra_args=a.host_args.split()); t0 = time.time(); inst.start(); inst.wait_ready()
    print("glowy_check: host ready in %.0f s" % (time.time() - t0), flush=True)
    fails = {}
    try:
        div = D.make_div(location=SA.MAP, chr=NAMES); div["team_groups"] = [1, 2, 3, 4, 5] * 2
        inst.reset(93600500 + a.seed, gas=0, flags=0, native_mask=0, obs_mask=0, div=div)
        R = Run(inst); R.step(ticks=10)
        k, (dx, dy) = lane(spots)
        home = {i: spots[i][:2] for i in range(10)}; home[0], home[k] = home[k], home[0]
        gx, gy = spots[k][:2]; at = lambda d: (gx + dx * d, gy + dy * d)
        fwd = float(np.degrees(np.arctan2(dy, dx))); back = (fwd + 180) % 360
        far = max((i for i in range(1, 10) if i not in (EN, MATE, SH)), key=lambda i: np.hypot(home[i][0] - gx, home[i][1] - gy))
        away = home[far]   # a spot far out of range (> 2500 u) for the enemy
        assert np.hypot(away[0] - gx, away[1] - gy) > 3000, away
        R.place(home)

        def watch(i, n):
            tr = []; r = None
            for _ in range(n):
                r = R.step(ticks=1); tr.append((int(r.tick), int(r.pl[i].hp) if r.pl[i].alive else 0))
            return r, tr

        def shoot(i, d):
            r = R.place({0: at(0), i: at(d)}); hp0 = int(r.pl[i].hp)
            for _ in range(10): r = R.step()   # the ammo comes back
            hp0 = int(r.pl[i].hp)
            R.step({0: (-1, 1, fwd, 1.0)}, 1)
            return hp0

        # 1. the hit and the enemy tether
        hp0 = shoot(EN, D_HIT); r, tr = watch(EN, WATCH); ch = deltas(hp0, tr)
        print(f"glowy_check: enemy {D_HIT} u ahead: HP changes {ch}", flush=True)
        fails["beam on an enemy: hit, then the tether's damage"] = judge_dot(ch, WATCH, True)

        # 2. out of range for SHORT ticks, back: the tether holds
        R.place({EN: away}); r, tr = watch(EN, SHORT)
        r = R.place({EN: at(D_HIT)}); hp0 = int(r.pl[EN].hp); r, tr = watch(EN, 24); ch = deltas(hp0, tr)
        print(f"glowy_check: back after {SHORT} ticks out of range: HP changes {ch}", flush=True)
        fails["out of range briefly: the tether holds"] = judge_dot(ch, 24, False)

        # 3. out of range for LONG ticks: it breaks
        R.place({EN: away}); r, tr = watch(EN, LONG)
        r = R.place({EN: at(D_HIT)}); hp0 = int(r.pl[EN].hp); f = int(r.tick); r, tr = watch(EN, 24); ch = deltas(hp0, tr)
        print(f"glowy_check: back after {LONG} ticks out of range: HP changes {ch}", flush=True)
        fails["out of range for long: the tether breaks"] = judge_none(ch, f)

        # 4. a new tether, then a wall between them for LONG ticks: it breaks
        hp0 = shoot(EN, D_HIT); r, tr = watch(EN, 12); ch = deltas(hp0, tr)
        made = judge_dot(ch, 12, True)
        r = R.place({0: gw, EN: ew}); hp0 = int(r.pl[EN].hp); f = int(r.tick); r, tr = watch(EN, LONG); ch2 = deltas(hp0, tr)
        r = R.place({0: at(0), EN: at(D_HIT)}); hp1 = int(r.pl[EN].hp); f2 = int(r.tick); r, tr = watch(EN, 24); ch3 = deltas(hp1, tr)
        print(f"glowy_check: wall between them ({gw} / {ew}): tether made {ch}, behind the wall {ch2}, back in sight {ch3}", flush=True)
        fails["out of sight for long: the tether breaks"] = ([f"no tether to start from: {made}"] if made else []) + \
            judge_none(ch2, f + 2) + judge_none(ch3, f2)
        R.place({EN: home[EN]})

        # 5. the beam on a hurt teammate: no damage, heals, charges the super
        r = R.place({0: at(0), MATE: at(D_HIT), SH: at(D_HIT + 300)})
        r = R.hurt(MATE, [SH], {SH: back}, r.pl[MATE].max_hp - 3000, r)
        R.place({SH: home[SH]})
        for _ in range(4): r = R.step()
        hp0, c0 = int(r.pl[MATE].hp), int(r.pl[0].super_charge)
        R.step({0: (-1, 1, fwd, 1.0)}, 1)
        r, tr = watch(MATE, WATCH); ch = deltas(hp0, tr); dc = int(r.pl[0].super_charge) - c0
        print(f"glowy_check: hurt teammate {D_HIT} u ahead (HP {hp0}): HP changes {ch}, Glowy's charge {c0} -> {int(r.pl[0].super_charge)}", flush=True)
        fails["beam on a teammate: no damage, the tether heals and charges"] = judge_heal(ch, WATCH, dc)
    finally:
        inst.close()
    bad = 0
    for k_, v in fails.items():
        print(("FAIL " if v else "ok   ") + k_ + ("" if not v else ": " + "; ".join(v))); bad += bool(v)
    print("glowy_check: %d of %d scenes ok" % (len(fails) - bad, len(fails)))
    sys.exit(1 if bad else 0)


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
