"""Live check of Pierce's clip and shells (Bulletstorm, bsrl-sim #113; engine/native/loader/superfix_status.c pierce_ammo,
superfix_pierce_shell; superfix_items.c's pick-up). One boot, one battle on super_audit.MAP (storm off, every native AI off,
teams of two: 0+5, 1+6, ...), Pierce (player 0), Shelly targets, Pierce at a spot whose lane is clear of walls and of the
PayloadTrack:
  1. a hit on an enemy D_HIT ahead: HIT damage, and one shell (item BulletstormShell, his) lands near him;
  2. Pierce on the shell: it goes, he has one more ammo, and an auto shot (BulletstormOnShellPickedUpProjectile) hits the
     nearest enemy for about AUTO, not his teammate who stands nearer, and that hit drops no shell [?];
  3. two misses, then the clip's last ammo: a BulletstormLastShotProjectile, LAST damage on the enemy;
  4. the empty clip: full (3 ammo) RELOAD ticks after it ran out, and the next shot is a plain one again (HIT);
  5. a hit from 2 ammo leaves him on his last shot; picking up its shell (and any old one lying near: one ammo each)
     takes him back to the plain shot (HIT).
python -m checks.pierce_check            python -m checks.pierce_check --check   (no host: the judging rules)"""
import numpy as np
from checks import super_audit as SA
from checks import check_scene as CS

HIT = 1900            # BulletstormWeapon Damage 950 x2 power level
LAST = 3000           # BulletstormWeaponLastShot Damage 1500 x2
AUTO = 1200           # the auto shot: Brawler_Bulletstorm Values[3] 600 x2 [?] (superfix_status.c superfix_pierce_shell)
RELOAD = 60           # Values[0]: ticks at 0 ammo before the full clip
FULL = 3000           # MaxCharge 3, 1000 an ammo
TOL = 0.2             # a damage within 20 % of its number
RELOAD_TOL = 4        # ticks
D_HIT = 1200          # the enemy this far ahead (CastingRange 30 -> 3000)
D_MATE = 300          # scene 2: the teammate this far from the shell, the enemy D_HIT from Pierce
NAMES = ["Bulletstorm"] + [SA.FILLER] * 9
MATE, EN = 5, 2       # Pierce's teammate, the enemy
SEED = 93600700       # the battle's seed (+ --seed)
SHOT_GAP = 14         # ticks between two shots (MsBetweenAttacks / Cooldown 500 ms = 10 ticks)
LAND = 24             # ticks watched for a shot's hit and its shell to land
PICK = 30             # ticks watched after Pierce is put on a shell
EMPTY_WATCH = RELOAD + 30
SHELL, SHELL_SHOT, LAST_SHOT, SHOT = ("BulletstormShell", "BulletstormOnShellPickedUpProjectile", "BulletstormLastShotProjectile",
                                      "BulletstormProjectile")
SHELL_PROJ = "BulletstormShellProjectile"   # a shell on its way to the ground


def near(v, want, tol=TOL): return abs(v - want) <= tol * want


def judge_hit(loss, shells, want=HIT):
    """scene 1: the enemy's HP loss and the shells (name, x, y, distance from Pierce) that landed"""
    bad = []
    if not near(loss, want): bad.append(f"enemy lost {loss} (want about {want})")
    if len(shells) != 1: bad.append(f"{len(shells)} shells landed (want 1)")
    for s in shells:
        if not 300 <= s[3] <= 900: bad.append(f"shell {s[3]:.0f} u from Pierce (want 450..750)")
    return bad


def judge_pick(a0, a1, gone, names, loss, mate_loss):
    """scene 2: ammo before / after, the shell gone, new projectile names, enemy and teammate HP losses"""
    bad = []
    if a1 != min(a0 + 1000, FULL): bad.append(f"ammo {a0} -> {a1} (want {min(a0 + 1000, FULL)})")
    if not gone: bad.append("the shell is still there")
    if SHELL_SHOT not in names: bad.append(f"no auto shot (new projectiles {sorted(names)})")
    if not near(loss, AUTO): bad.append(f"enemy lost {loss} (want about {AUTO})")
    if mate_loss: bad.append(f"the teammate lost {mate_loss}")
    if SHELL_PROJ in names: bad.append("the auto shot's hit dropped a shell")
    return bad


def judge_last(names, loss):
    """scene 3: the projectile names of the last ammo and the enemy's HP loss"""
    bad = []
    if LAST_SHOT not in names: bad.append(f"no {LAST_SHOT} (new projectiles {sorted(names)})")
    if not near(loss, LAST): bad.append(f"enemy lost {loss} (want about {LAST})")
    return bad


def judge_reload(tr, names, loss):
    """scene 4: [(tick, ammo)] from the empty clip on, then the next shot's projectile names and enemy loss"""
    bad = []
    t0 = next((t for t, a in tr if a <= 0), None)
    t1 = next((t for t, a in tr if t0 is not None and t > t0 and a > 0), None)
    if t0 is None: bad.append("the clip never ran out")
    elif t1 is None: bad.append(f"no reload in {tr[-1][0] - t0} ticks")
    else:
        a1 = dict(tr)[t1]
        if abs(t1 - t0 - RELOAD) > RELOAD_TOL: bad.append(f"reloaded {t1 - t0} ticks after it ran out (want {RELOAD})")
        if a1 != FULL: bad.append(f"reloaded to {a1} (want {FULL})")
    if SHOT not in names or LAST_SHOT in names: bad.append(f"next shot {sorted(names)} (want {SHOT})")
    if not near(loss, HIT): bad.append(f"next shot: enemy lost {loss} (want about {HIT})")
    return bad


def judge_back(a_last, a_pick, gone, names, loss):
    """scene 5: ammo on the last shot, after the pick-up of `gone` shells (old ones lying near count), then the next shot's
    projectile names and enemy loss"""
    bad = []
    if a_last != 1000: bad.append(f"ammo {a_last} after a hit from 2 ammo (want 1000)")
    if gone < 1: bad.append("no shell picked up")
    elif a_pick != min(a_last + 1000 * gone, FULL): bad.append(f"ammo {a_pick} after picking up {gone} shells (want {min(a_last + 1000 * gone, FULL)})")
    if SHOT not in names or LAST_SHOT in names: bad.append(f"next shot {sorted(names)} (want {SHOT})")
    if not near(loss, HIT): bad.append(f"enemy lost {loss} (want about {HIT})")
    return bad


class Run(CS.Scene):
    """check_scene.Scene with Pierce's lane, objects and watches"""
    def setup(self, spots):
        k, (dx, dy) = lane(spots)
        self.home = CS.swap_home(spots, k)
        self.gx, self.gy = spots[k][:2]; self.dx, self.dy = dx, dy
        self.fwd = CS.aim_of(dx, dy); self.back = (self.fwd + 180) % 360

    t_empty = None        # scene 3: the tick the clip ran out

    def at(self, d): return (self.gx + self.dx * d, self.gy + self.dy * d)

    def objs(self):
        """{object id: (kind 'pj' / 'it', data name, owner, x, y)}"""
        st = SA.parse_state(self.inst.state_bytes()); out = {}
        if st is None: return out
        for k in ("pj", "it"):
            for x in st[k]: out[int(x[0])] = (k, SA.data_name(int(x[1])), int(x[2]), int(x[3]), int(x[4]))
        return out

    def watch(self, n, acts=None):
        """acts in the first tick, n ticks one by one -> (last response, [(tick, Pierce's ammo, {i: hp})], {new object id: row})"""
        seen = set(self.objs()); new = {}; tr = []; r = None
        for k in range(n):
            r = self.step(acts if k == 0 else None, 1)
            new.update({i: v for i, v in self.objs().items() if i not in seen and i not in new})
            tr.append((int(r.tick), int(r.pl[0].ammo), {i: int(r.pl[i].hp) if r.pl[i].alive else 0 for i in (EN, MATE)}))
        return r, tr, new

    def shoot(self, aim, n=SHOT_GAP):
        return self.watch(n, {0: CS.act(CS.ATTACK, aim, 1.0)})

    def shells(self):
        """[(id, x, y)] of Pierce's shells lying on the map"""
        return [(i, v[3], v[4]) for i, v in self.objs().items() if v[0] == "it" and v[1] == SHELL and v[2] == 0]


def lane(spots):
    """(spot index, direction) with a clear corridor and no PayloadTrack up to 2 tiles past D_HIT"""
    for k, dirs in sorted(SA.track_spots(spots, D_HIT).items()):
        return k, dirs[0]
    raise RuntimeError("no spot with a lane clear of the track")


def loss_of(hp0, tr, i=EN):
    """HP player i lost over a watch (the lowest HP seen)"""
    return hp0 - min([hp0] + [h[i] for _, _, h in tr])


def names_of(new, kind="pj"):
    return {v[1] for v in new.values() if v[0] == kind and v[2] == 0}


def hit_drops_shell(R):
    """scene 1"""
    r = R.place({0: R.at(0), EN: R.at(D_HIT)}); hp0 = int(r.pl[EN].hp); px, py = r.pl[0].x, r.pl[0].y
    r, tr, new = R.shoot(R.fwd, LAND)
    sh = [(v[1], v[3], v[4], float(np.hypot(v[3] - px, v[4] - py))) for v in new.values() if v[0] == "it" and v[1] == SHELL and v[2] == 0]
    loss = loss_of(hp0, tr)
    print(f"pierce_check: hit {D_HIT} u ahead: enemy lost {loss}, ammo {tr[0][1]} -> {tr[-1][1]}, shells {sh}", flush=True)
    return judge_hit(loss, sh)


def pick_shell(R):
    """scene 2"""
    sh = R.shells()
    if not sh: return ["no shell to pick up"]
    sid, sx, sy = sh[0]
    ex, ey = R.at(D_HIT)
    mx, my = sx + (ex - sx) * D_MATE / max(1.0, float(np.hypot(ex - sx, ey - sy))), sy + (ey - sy) * D_MATE / max(1.0, float(np.hypot(ex - sx, ey - sy)))
    r = R.step(ticks=1); a0 = int(r.pl[0].ammo)
    R.teleport({EN: (ex, ey), MATE: (mx, my)}); r = R.step(ticks=2)   # both healed first; Pierce stays out of the shell's reach
    hp0, m0 = int(r.pl[EN].hp), int(r.pl[MATE].hp)
    R.teleport({0: (sx, sy)})
    r, tr, new = R.watch(PICK)
    gone = sid not in {i for i, _, _ in R.shells()}
    loss, ml = loss_of(hp0, tr), loss_of(m0, tr, MATE)
    print(f"pierce_check: on the shell: ammo {a0} -> {tr[-1][1]}, shell gone {gone}, new {sorted(names_of(new))}, enemy lost {loss}, "
          f"teammate lost {ml}", flush=True)
    R.place({MATE: R.home[MATE]})
    return judge_pick(a0, tr[-1][1], gone, names_of(new), loss, ml)


def last_shot(R):
    """scene 3; leaves the clip empty"""
    R.place({0: R.at(0), EN: R.at(D_HIT)})
    for _ in range(2): r, tr, new = R.shoot(R.back)
    a = tr[-1][1]
    r = R.place({EN: R.at(D_HIT)}); hp0 = int(r.pl[EN].hp)
    r, tr, new = R.shoot(R.fwd, LAND)
    loss = loss_of(hp0, tr); R.t_empty = next((t for t, am, _ in tr if am <= 0), None)
    print(f"pierce_check: last ammo (ammo {a} before it): new {sorted(names_of(new))}, enemy lost {loss}, ammo after {tr[-1][1]}", flush=True)
    return judge_last(names_of(new), loss)


def reload(R):
    """scene 4: the clip scene 3 emptied, then one shot"""
    r, tr, _ = R.watch(EMPTY_WATCH)
    am = ([(R.t_empty, 0)] if R.t_empty is not None else []) + [(t, a) for t, a, _ in tr]   # from the tick it ran out
    r = R.place({EN: R.at(D_HIT)}); hp0 = int(r.pl[EN].hp)
    r, tr2, new = R.shoot(R.fwd, LAND)
    loss = loss_of(hp0, tr2)
    ch = [(t, a) for (t, a), (_, b) in zip(am[1:], am) if a != b]
    print(f"pierce_check: empty clip: ammo {am[0][1]} at tick {am[0][0]}, changes {ch}; next shot new {sorted(names_of(new))}, "
          f"enemy lost {loss}", flush=True)
    return judge_reload(am, names_of(new), loss)


def back_to_plain(R):
    """scene 5: from the 2 ammo scene 4's shot left, a hit (his last shot now) and its shell"""
    r = R.place({0: R.at(0), EN: R.at(D_HIT)}); a0 = int(r.pl[0].ammo); old = {i for i, _, _ in R.shells()}
    r, tr, new = R.shoot(R.fwd, LAND)
    a_last = tr[-1][1]
    sh = R.shells(); mine = [x for x in sh if x[0] not in old]
    if not mine: return [f"no shell from the hit (ammo {a0} -> {a_last})"]
    R.place({EN: R.home[EN]})
    R.teleport({0: mine[0][1:]}); r, tr, _ = R.watch(PICK); a_pick = tr[-1][1]
    gone = len({i for i, _, _ in sh} - {i for i, _, _ in R.shells()})
    r = R.place({0: R.at(0), EN: R.at(D_HIT)}); hp0 = int(r.pl[EN].hp)
    r, tr, new = R.shoot(R.fwd, LAND)
    loss = loss_of(hp0, tr)
    print(f"pierce_check: a hit from {a0} ammo leaves {a_last}, its shell picked up ({gone} shells gone): {a_pick}; next shot new "
          f"{sorted(names_of(new))}, enemy lost {loss}", flush=True)
    return judge_back(a_last, a_pick, gone, names_of(new), loss)


def main():
    a = CS.args(__doc__)
    if a.check: return _check()
    spots = SA.find_spots(SA.MAP)
    inst, secs = CS.boot("pierce", a.host_args)
    print("pierce_check: host ready in %.0f s" % secs, flush=True)
    fails = {}
    try:
        CS.new_battle(inst, SEED + a.seed, NAMES)
        R = Run(inst); R.step(ticks=CS.SETTLE); R.setup(spots)
        R.place(R.home)
        fails["a hit drops one shell near him"] = hit_drops_shell(R)
        fails["a shell: one ammo and an auto shot at the nearest enemy, not the teammate"] = pick_shell(R)
        fails["the clip's last ammo is the last shot"] = last_shot(R)
        fails["an empty clip reloads in full after 60 ticks, plain shot again"] = reload(R)
        fails["a shell on the last shot takes him back to the plain shot"] = back_to_plain(R)
    finally:
        inst.close()
    CS.report(fails, "pierce_check")


def _check():
    assert judge_hit(1900, [(SHELL, 0, 0, 600.0)]) == [] and len(judge_hit(0, [])) == 2
    assert len(judge_hit(1900, [(SHELL, 0, 0, 600.0)] * 2)) == 1 and len(judge_hit(1900, [(SHELL, 0, 0, 100.0)])) == 1
    assert judge_pick(2000, 3000, True, {SHELL_SHOT}, 1200, 0) == [] and judge_pick(3000, 3000, True, {SHELL_SHOT}, 1100, 0) == []
    assert len(judge_pick(2000, 2000, False, set(), 0, 1200)) == 5 and len(judge_pick(2000, 3000, True, {SHELL_SHOT, SHELL_PROJ}, 1200, 0)) == 1
    assert judge_last({LAST_SHOT}, 3000) == [] and len(judge_last({SHOT}, 1900)) == 2
    tr = [(t, 0 if t < 160 else FULL) for t in range(100, 200)]
    assert judge_reload(tr, {SHOT}, 1900) == []
    assert len(judge_reload([(t, 0) for t in range(100, 200)], {SHOT}, 1900)) == 1
    assert len(judge_reload([(t, 0 if t < 130 else FULL) for t in range(100, 200)], {LAST_SHOT}, 3000)) == 3
    assert len(judge_reload([(t, 0 if t < 160 else 1000) for t in range(100, 200)], {SHOT}, 1900)) == 1
    assert judge_back(1000, 2000, 1, {SHOT}, 1900) == [] and judge_back(1000, 3000, 2, {SHOT}, 1900) == []
    assert len(judge_back(0, 2000, 1, {LAST_SHOT}, 3000)) == 4 and len(judge_back(1000, 1000, 0, {SHOT}, 1900)) == 1
    assert loss_of(100, [(1, 0, {EN: 90, MATE: 100}), (2, 0, {EN: 95, MATE: 100})]) == 10
    assert names_of({1: ("pj", SHOT, 0, 0, 0), 2: ("pj", SHELL_SHOT, 3, 0, 0), 3: ("it", SHELL, 0, 0, 0)}) == {SHOT}
    assert HIT == 2 * 950 and LAST == 2 * 1500 and AUTO == 2 * 600 and D_HIT + 2 * SA.TILE < SA.CORR * SA.TILE
    print("pierce_check ok: judging (hit + shell, pick-up, last shot, reload, back to the plain shot), scene numbers")


if __name__ == "__main__":
    main()
