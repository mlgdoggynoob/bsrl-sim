"""Live check of Meeple's super zone (Critical Success, MeepleCheatArea 44, bsrl-sim #113): its wall pierce is libg's own (scenes
1-5), Rule Bending is engine/native/loader/superfix_status.c cheat_zone + starfx.c starfx_area_reload and Do Not Pass Go is
starfx.c starfx_pierce_bonus (env.c's damage root). One boot, two battles on super_audit.MAP (storm off, every native
AI off, teams of two: 0+5, 1+6, ...). Meeple and the enemy stand on two open tiles GAP tiles apart with a projectile-blocking
tile between them (glowy_check.wall_pair); the zone is cast just behind Meeple, so the enemy is outside it.
Battle 1 (Meeple player 0, Shelly targets):
  1. no super: Meeple's shot at the enemy behind the wall does nothing (the wall stops it);
  2. Meeple in her zone: the same shot goes through the wall and hits (SHOT);
  3. her teammate (Shelly) in the zone: its shot goes through the wall too;
  4. an enemy in the zone: its shot at Meeple's teammate behind the wall is still stopped (team projectiles only);
  5. after the zone's 10 s: Meeple's shot is stopped again.
Battle 2 (Meeple player 0 with Do Not Pass Go, a second Meeple as her teammate, player 5, with Rule Bending):
  6. Do Not Pass Go in the open (a find_spots corridor, no wall): SHOT, no bonus;
  7. Do Not Pass Go through the wall in the teammate's zone: SHOT + BONUS;
  8. Rule Bending: player 0 refills ammo RELOAD_PCT % faster inside the teammate's zone than outside it.
python -m checks.meeple_check            python -m checks.meeple_check --check   (no host: the judging rules, the scene numbers)"""
import numpy as np
from checks import super_audit as SA
from checks import check_scene as CS
from checks.glowy_check import wall_pair

TILE = SA.TILE
SHOT = 2520          # MeepleWeapon Damage 1260 x2 power level (env.c's root)
BONUS = 600          # Meeple_unique (environment_pierce_damage) Value 300 at power 11 (libg 0x90eb00: 300 + 10 x 30)
RELOAD_PCT = 20      # Meeple_unique_2 (super_area_recharge_buff) Value 20: "increases allies reload speed ... by 20%"
TOL = 0.15           # a damage within 15 % of its number
GAP = 4              # tiles between Meeple and the enemy (1200 u, in MeepleWeapon's 2300 range), a wall between them
ZONE_LIFE = 200      # MeepleSuperArea TimeMs 10000 = 200 ticks
CAST_BACK = 0.1      # the zone is thrown this share of the super's 1500 u range behind Meeple (150 u)
LAND = 24            # ticks for the lobbed super to land and its zone to start
WATCH = 20           # ticks watched after a shot (1200 u at 3000 u/s = 8 ticks)
RELOAD_STEPS = 18    # 2-tick steps for an ammo bar to come back (MeepleWeapon RechargeTime 1700 ms = 34 ticks)
EMPTY_SHOTS = 3      # MaxCharge 3: shots that empty Meeple's ammo
REFILL = 24          # ticks of ammo refill measured (under one 34-tick bar)
SEED = 93600700      # the battles' seed (+ --seed)
EN, MATE, FOE = 2, 5, 1   # the enemy target, Meeple's teammate, an enemy that shoots from inside the zone
NAMES1 = ["Meeple"] + [SA.FILLER] * 9
NAMES2 = ["Meeple"] + [SA.FILLER] * 4 + ["Meeple"] + [SA.FILLER] * 4


def near(v, want, tol=TOL): return abs(v - want) <= tol * want


def judge_blocked(loss):
    """the target's HP loss after a shot that the wall should stop"""
    return [f"the target lost {loss} HP (want 0: the wall stops the shot)"] if loss else []


def judge_hit(loss, want=SHOT):
    """the target's HP loss after a shot that should hit for `want`"""
    return [] if near(loss, want) else [f"the target lost {loss} HP (want about {want})"]


def judge_any(loss):
    """the target's HP loss after a shot that should hit (any damage)"""
    return [] if loss > 0 else ["the target lost no HP (want a hit through the wall)"]


def judge_reload(out, inside):
    """ammo gained over REFILL ticks outside and inside the zone: inside about (100 + RELOAD_PCT) / 100 times outside"""
    if out <= 0: return [f"no ammo refill outside the zone ({out})"]
    ratio = inside / out; want = (100 + RELOAD_PCT) / 100
    return [] if abs(ratio - want) <= 0.07 else [f"refill inside / outside = {inside} / {out} = {ratio:.2f} (want about {want:.2f})"]


class Scene:
    """the wall pair: Meeple's tile gw, the enemy's ew, d the unit step from gw towards ew"""
    def __init__(self, R, spots, gw, ew):
        self.R, self.gw, self.ew = R, gw, ew
        self.home = CS.home(spots)
        d = np.array(ew) - np.array(gw); self.d = d / np.linalg.norm(d)
        self.fwd = CS.aim_of(*self.d); self.back = (self.fwd + 180) % 360
        self.side = (-self.d[1], self.d[0])

    def at(self, k, s=0.0):
        """a point k tiles from gw towards ew and s tiles to the side"""
        return (self.gw[0] + TILE * (k * self.d[0] + s * self.side[0]), self.gw[1] + TILE * (k * self.d[1] + s * self.side[1]))

    def settle(self, n=RELOAD_STEPS):
        r = None
        for _ in range(n): r = self.R.step()
        return r

    def shot(self, shooter, target, spos, tpos, aim=None):
        """shooter at spos, target at tpos (everyone else home), the ammo back, one main attack at the target -> HP loss"""
        R = self.R; pos = dict(self.home); pos.update({shooter: spos, target: tpos})
        R.place(pos); r = self.settle()
        hp0 = int(r.pl[target].hp)
        if aim is None: aim = CS.aim_of(tpos[0] - spos[0], tpos[1] - spos[1])
        R.step({shooter: CS.act(CS.ATTACK, aim, 1.0)}, 1)
        for _ in range(WATCH // 2): r = R.step()
        return hp0 - (int(r.pl[target].hp) if r.pl[target].alive else 0)

    def zone(self, caster=0):
        """caster at gw throws the super CAST_BACK behind itself, LAND ticks -> the tick it was thrown"""
        R = self.R; pos = dict(self.home); pos[caster] = self.gw
        r = R.place(pos); t = int(r.tick)
        R.cast(caster, self.back, CAST_BACK)
        R.step(ticks=LAND)
        return t

    def refill(self, i, pos):
        """player i at pos, its ammo emptied into the open (sideways), then REFILL ticks -> ammo gained"""
        R = self.R; p = dict(self.home); p.update(pos); R.place(p); self.settle()
        aim = CS.aim_of(*self.side)
        for _ in range(EMPTY_SHOTS):
            R.step({i: CS.act(CS.ATTACK, aim, 1.0)}, 1); R.step(ticks=10)   # MeepleWeapon Cooldown 500 ms = 10 ticks
        r = R.step(ticks=1); a0 = int(r.pl[i].ammo)
        r = R.step(ticks=REFILL); return int(r.pl[i].ammo) - a0, a0


def battle1(R, S, fails):
    loss = S.shot(0, EN, S.gw, S.ew)
    print(f"meeple_check: no super, wall between: enemy lost {loss}", flush=True)
    fails["no super: the wall stops Meeple's shot"] = judge_blocked(loss)
    t0 = S.zone(0)
    loss = S.shot(0, EN, S.gw, S.ew)
    print(f"meeple_check: Meeple in her zone, wall between: enemy lost {loss}", flush=True)
    fails["Meeple in her zone: her shot goes through the wall"] = judge_hit(loss)
    loss = S.shot(MATE, EN, S.gw, S.ew)
    print(f"meeple_check: teammate in the zone, wall between: enemy lost {loss}", flush=True)
    fails["her teammate in the zone: its shot goes through the wall"] = judge_any(loss)
    loss = S.shot(FOE, MATE, S.gw, S.ew)
    print(f"meeple_check: enemy in the zone, wall between: Meeple's teammate lost {loss}", flush=True)
    fails["an enemy in the zone: its shot is still stopped"] = judge_blocked(loss)
    r = R.step(ticks=1)
    left = t0 + ZONE_LIFE + LAND + 10 - int(r.tick)
    if left > 0: R.step(ticks=left)
    loss = S.shot(0, EN, S.gw, S.ew)
    print(f"meeple_check: zone over, wall between: enemy lost {loss}", flush=True)
    fails["after the zone's 10 s: the wall stops her shot again"] = judge_blocked(loss)


def open_lane(spots):
    """(spot index, its (x, y), direction) of a spot whose corridor is clear of walls and of the PayloadTrack past GAP tiles"""
    for k, dirs in sorted(SA.track_spots(spots, GAP * TILE).items()):
        return k, spots[k][:2], dirs[0]
    raise RuntimeError("no open lane")


def battle2(R, S, fails, lane):
    k, (x, y), (dx, dy) = lane   # player 0's home is spot k (Scene.home swapped)
    loss = S.shot(0, EN, (x, y), (x + dx * GAP * TILE, y + dy * GAP * TILE))
    print(f"meeple_check: Do Not Pass Go in the open: enemy lost {loss}", flush=True)
    fails["Do Not Pass Go in the open: no bonus"] = judge_hit(loss)
    out, a0 = S.refill(0, {0: S.at(0, 0), MATE: S.home[MATE]})
    S.zone(MATE)
    loss = S.shot(0, EN, S.gw, S.ew)
    print(f"meeple_check: Do Not Pass Go through the wall in the teammate's zone: enemy lost {loss}", flush=True)
    fails["Do Not Pass Go through the wall: +bonus"] = judge_hit(loss, SHOT + BONUS)
    inside, a1 = S.refill(0, {0: S.gw, MATE: S.at(-1, 1)})
    print(f"meeple_check: Rule Bending: ammo refill in {REFILL} ticks outside {out} (from {a0}), inside {inside} (from {a1})", flush=True)
    fails["Rule Bending: faster reload in the zone"] = judge_reload(out, inside)


def main():
    a = CS.args(__doc__)
    if a.check: return _check()
    from checks.gear_check import card_id
    spots = SA.find_spots(SA.MAP); gw, ew = wall_pair(gap=GAP)
    inst, secs = CS.boot("meeple", a.host_args)
    print("meeple_check: host ready in %.0f s (wall pair %s / %s)" % (secs, gw, ew), flush=True)
    fails = {}
    try:
        CS.new_battle(inst, SEED + a.seed, NAMES1)
        R = CS.Scene(inst); R.step(ticks=CS.SETTLE); S = Scene(R, spots, gw, ew); R.place(S.home)
        battle1(R, S, fails)
        CS.new_battle(inst, SEED + 1 + a.seed, NAMES2, star={0: card_id("Meeple_unique"), MATE: card_id("Meeple_unique_2")})
        lane = open_lane(spots)
        R = CS.Scene(inst); R.step(ticks=CS.SETTLE); S = Scene(R, spots, gw, ew); S.home = CS.swap_home(spots, lane[0]); R.place(S.home)
        battle2(R, S, fails, lane)
    finally:
        inst.close()
    CS.report(fails, "meeple_check")


def _check():
    assert judge_blocked(0) == [] and judge_blocked(300)
    assert judge_hit(SHOT) == [] and judge_hit(int(SHOT * 1.1)) == [] and judge_hit(0) and judge_hit(SHOT + BONUS)
    assert judge_hit(SHOT + BONUS, SHOT + BONUS) == [] and judge_hit(SHOT, SHOT + BONUS)
    assert judge_any(1) == [] and judge_any(0)
    assert judge_reload(500, 600) == [] and judge_reload(500, 500) and judge_reload(0, 600) and judge_reload(500, 750)
    assert SHOT == 2 * 1260 and BONUS == 300 + 10 * 30 and ZONE_LIFE == 10000 // 50 and GAP * TILE < 2300
    assert CAST_BACK * 1500 + GAP * TILE > 1000 + TILE   # the enemy stands outside the zone (radius 1000)
    assert REFILL < 34 and EN % 5 != 0 and FOE % 5 != 0 and MATE % 5 == 0 and NAMES2[MATE] == "Meeple" and len(NAMES1) == 10
    print("meeple_check ok: judging (blocked, hit, any, reload ratio), scene numbers")


if __name__ == "__main__":
    main()
