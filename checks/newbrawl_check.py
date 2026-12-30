"""Live check of Cosmo (Attractor) and Vince (Stacker), the brawlers `python -m realgame.v70_port` adds (bsrl-sim #31; host code
engine/native/loader/newbrawl.c). One boot, one battle on super_audit.MAP (storm off, every native AI off, teams of two:
0+5, 1+6, ...): Cosmo player 0 with Piper as his teammate 5, Vince player 1, Shelly targets (player 9 the enemy).
Cosmo:
  1. orbit: his attack puts 3 orbiters around its carrier (>= 4 of his projectiles in flight), and they hit an enemy at
     FAR harder than one at NEAR (damage 25 % -> 100 % over their life);
  2. magnet: a teammate's shot aimed MISS_DEG beside the enemy misses; his super hits it (Damage 500, x2 power level);
     the same teammate shot then homes onto it and hits.
Vince:
  3. a caterpillar of his appears within the spawn area (2400 u) within PET_WAIT ticks, never more than 5 (newbrawl.c keeps
     them, not libg: read from its log lines);
  4. his main attack: Damage 1100 (x2) on the enemy;
  5. his super with 0 moths: Damage 400 (x2) on the enemy;
  6. that super marked the enemy: his next main attack deals 50 % more;
  7. walking over a caterpillar takes it (it is gone), and his super then deals 400 + 20 per moth (x2);
  8. at 5 moths his super fires 3 projectiles (StackerUltiLevel1).
Not checked live: the 50 % moth loss at a knock-out, the stage 2-4 extras (reload, bounce, slow), a teammate's own shot.
Needs the ported tables: without them it says so and exits 2.
python -m checks.newbrawl_check            python -m checks.newbrawl_check --check   (no host: the judging rules and the table numbers)"""
import re, sys
import numpy as np
from checks import super_audit as SA
from checks import check_scene as CS

TILE = SA.TILE
TOL = 3
NAMES = ["Attractor", "Stacker"] + [SA.FILLER] * 3 + ["Sniper"] + [SA.FILLER] * 4
COSMO, VINCE, MATE, ENEMY = 0, 1, 5, 9
SEED = 93710000
NEAR, FAR = 600, 1500      # 1: the enemy this far along the lane (FAR: the longest clear band on Survival651 at 2 tiles wide)
ORBIT_STEPS = 25           # 1: steps (2 ticks) watched after a shot: past the orbiters' 31-tick life
MAG_T = 1500               # 2: the enemy this far along the lane from the spot, Cosmo MAG_BACK behind the spot, the teammate on it
MAG_BACK = 900
BAND = 2                   # tiles clear to each side: the orbit (about 400 u by FAR) + an orbiter's 150 u radius
MISS_DEG = 25.0            # 2: the teammate's aim off the enemy: closest pass 1500 sin 25 = 634 u, inside the magnet's 1200
SHOT_STEPS = 20            # 2, 4-8: steps watched after a shot
PET_WAIT = 160             # 3: ticks for the first caterpillar (PetSpawnMaxTicks 140 + slack)
PET_AREA = 2400            # 3: StackerAmmoSpawnArea Radius
V_T = 1500                 # 4-8: the enemy this far along the lane from Vince
MOTHS_STAGE2 = 5           # 8: SuperPowerThreshold1


def table():
    """the numbers the checks expect, x2 power level, from the ported rows (None without them)"""
    from nbpc import diversity as D
    from checks import desc_values as DV
    ch = D.table("characters.csv")
    if "Attractor" not in ch or "Stacker" not in ch: return None
    T = DV._t(); sk = T["skill"]
    return {"orbiter": 2 * 1000, "magnet": 2 * int(sk["AttractorUlti"]["Damage"]), "shot": 2 * int(sk["StackerWeapon"]["Damage"]),
            "super0": 2 * int(sk["StackerUlti"]["Damage"]), "per_moth": 2 * 20, "debuff_pct": 50,
            "stage2_n": int(sk["StackerUltiLevel1"]["NumBulletsInOneAttack"]),
            "cosmo_srange": int(sk["AttractorUlti"]["CastingRange"]) * 100, "vince_srange": int(sk["StackerUlti"]["CastingRange"]) * 100}


# ------------------------------------------------------------------ judging
def judge_orbit(nproj, near, far, ex):
    """nproj: Cosmo's projectiles in flight just after the shot; near / far: the HP losses of each hit"""
    bad = [] if nproj >= 4 else ["%d projectiles in flight (want the carrier + 3 orbiters)" % nproj]
    if not far: bad.append("nothing hit the far enemy")
    if not near: bad.append("nothing hit the near enemy")
    if near and far and max(near) >= max(far): bad.append("near hit %d not below the far hit %d" % (max(near), max(far)))
    if any(x > ex["orbiter"] + TOL for x in near + far): bad.append("a hit above the orbiter's %d" % ex["orbiter"])
    return bad


def judge_magnet(control, mag, homed, ex):
    bad = [] if control == 0 else ["the teammate's off-aim shot hit without a magnet (%d)" % control]
    if abs(mag - ex["magnet"]) > TOL: bad.append("the magnet shot took %d (want %d)" % (mag, ex["magnet"]))
    if homed <= 0: bad.append("the teammate's shot did not home onto the marked enemy")
    return bad


def judge_loss(loss, want, what):
    return [] if abs(loss - want) <= TOL else ["%s took %d (want %d)" % (what, loss, want)]


def super_want(ex, moths):
    return ex["super0"] + ex["per_moth"] * moths


# ------------------------------------------------------------------ live
class Run(CS.Scene):
    hp = None
    def step(self, acts=None, ticks=2, map_=False):
        r = super().step(acts, ticks, map_); self.hp = [int(r.pl[i].hp) for i in range(10)]   # copied: the host reuses the response
        return r

    def watch(self, n, acts=None):
        """n steps -> (last response, {player: [HP losses, one per hit]}), from the HP after the step before"""
        hits, hp, r = {}, self.hp, None
        for _ in range(n):
            r = self.step(acts); now = self.hp
            if hp is not None:
                for i in range(10):
                    if hp[i] - now[i] > 0: hits.setdefault(i, []).append(hp[i] - now[i])
            hp = now
        return r, hits

    def state(self):
        return SA.parse_state(self.inst.state_bytes())


def lost(hits, i): return sum(hits.get(i, []))


def own_proj(st, i): return 0 if st is None else int(sum(1 for p in st["pj"] if int(p[2]) == i))


PET_RE = re.compile(r"\[newbrawl\] Vince ch \d+: caterpillar (\d+) (?:at (-?\d+),(-?\d+)|walked over|shot)")


MOTH_RE = re.compile(r"\[newbrawl\] Vince ch \d+: caterpillar \d+ (walked over|shot) -> (\d+) moths")


def moths_of(text):
    """(Vince's moth count, caterpillars his shots took) from the host's log text"""
    m = MOTH_RE.findall(text)
    return (int(m[-1][1]) if m else 0), sum(1 for h, _ in m if h == "shot")


def pets_of(text):
    """the caterpillars still lying in the host's log text (newbrawl.c keeps them, so the state rows do not show them):
    {id: (x, y)} in spawn order"""
    out = {}
    for m in PET_RE.finditer(text):
        if m.group(2) is not None: out[int(m.group(1))] = (int(m.group(2)), int(m.group(3)))
        else: out.pop(int(m.group(1)), None)
    return out


def log_text(inst):
    """this boot's part of the host log (the file is appended to across boots)"""
    with open(inst.log_path, errors="replace") as f: return f.read().split("[newbrawl] Cosmo / Vince hooks installed")[-1]


def cosmo(R, L, ex):
    out = {}
    near, far, nproj = [], [], 0
    for d, acc in ((NEAR, near), (FAR, far)):
        R.place({**L["home"], COSMO: L.at(0), ENEMY: L.at(d)})
        R.step({COSMO: CS.act(CS.ATTACK, L.aim, 1.0)}, 1); R.step(ticks=1); st = R.state(); nproj = max(nproj, own_proj(st, COSMO))
        _, hits = R.watch(ORBIT_STEPS); acc += hits.get(ENEMY, [])
        print("newbrawl_check: Cosmo orbit at %d u: hits %s, his projectiles in flight %d" % (d, hits.get(ENEMY, []), own_proj(st, COSMO)), flush=True)
    out["Cosmo: 3 orbiters, harder far than near"] = judge_orbit(nproj, near, far, ex)
    # 2. magnet
    off = L.aim + MISS_DEG
    pos = {**L["home"], COSMO: L.at(-MAG_BACK), MATE: L.at(0), ENEMY: L.at(MAG_T)}
    R.place(pos); R.step({MATE: CS.act(CS.ATTACK, off, 1.0)}, 1); _, h0 = R.watch(SHOT_STEPS)
    R.place(pos); R.fill_super(COSMO)
    R.step({COSMO: CS.act(CS.SUPER, L.aim, min(1.0, (MAG_T + MAG_BACK) / ex["cosmo_srange"]))}, 1); _, h1 = R.watch(8)
    R.step({MATE: CS.act(CS.ATTACK, off, 1.0)}, 1); _, h2 = R.watch(SHOT_STEPS)
    print("newbrawl_check: magnet: control %s, super %s, homed %s" % (h0.get(ENEMY), h1.get(ENEMY), h2.get(ENEMY)), flush=True)
    out["Cosmo: the magnet makes a teammate's shot home in"] = judge_magnet(lost(h0, ENEMY), lost(h1, ENEMY), lost(h2, ENEMY), ex)
    return out


def vince(R, L, ex):
    out = {}; home = {**L["home"], VINCE: L.at(0), ENEMY: L.at(V_T)}
    # 3. a caterpillar appears (one spawned after he was placed), near him, never more than 5
    R.place(home); before = set(pets_of(log_text(R.inst))); seen, most = None, 0
    for j in range(PET_WAIT // 2):
        r = R.step(); ps = pets_of(log_text(R.inst)); most = max(most, len(ps)); new = [k for k in ps if k not in before]
        if new and seen is None: seen = (2 * (j + 1), ps[new[0]])
    bad = [] if seen else ["no caterpillar in %d ticks" % PET_WAIT]
    if seen:
        dv = float(np.hypot(seen[1][0] - r.pl[VINCE].x, seen[1][1] - r.pl[VINCE].y))
        if dv > PET_AREA + 100: bad.append("caterpillar %.0f u from him (want <= %d)" % (dv, PET_AREA))
    if most > 5: bad.append("%d caterpillars at once (max 5)" % most)
    print("newbrawl_check: Vince caterpillar after %s ticks, most at once %d" % (seen and seen[0], most), flush=True)
    out["Vince: caterpillars spawn near him"] = bad
    # 4-6. shot, super with his moths so far, debuffed shot; a shot that a caterpillar on the lane took (it collects it and
    # ends) is fired again
    def shot(acts):
        for _ in range(4):
            taken = moths_of(log_text(R.inst))[1]
            R.step(acts, 1); _, h = R.watch(SHOT_STEPS)
            if moths_of(log_text(R.inst))[1] == taken: return h
            R.place(home)
        return h
    R.place(home); h = shot({VINCE: CS.act(CS.ATTACK, L.aim, 1.0)})
    out["Vince: main attack damage"] = judge_loss(lost(h, ENEMY), ex["shot"], "the shot")
    sd = min(1.0, V_T / ex["vince_srange"])
    R.place(home); R.fill_super(VINCE); m0 = moths_of(log_text(R.inst))[0]; h = shot({VINCE: CS.act(CS.SUPER, L.aim, sd)})
    out["Vince: super with his moths"] = judge_loss(lost(h, ENEMY), super_want(ex, m0), "the super (%d moths)" % m0)
    h = shot({VINCE: CS.act(CS.ATTACK, L.aim, 1.0)})
    out["Vince: the super's mark: +50 % main attack"] = judge_loss(lost(h, ENEMY), ex["shot"] * (100 + ex["debuff_pct"]) // 100, "the marked shot")
    # 7-8. collect by walking over (one more moth, then up to 5), then the super
    start = moths_of(log_text(R.inst))[0]; walked = 0; stage2 = None
    for want in (start + 1, max(start + 1, MOTHS_STAGE2)):
        while moths_of(log_text(R.inst))[0] < want:
            ps = {}
            for _ in range(PET_WAIT // 2):
                ps = pets_of(log_text(R.inst))
                if ps: break
                R.step()
            if not ps: break
            pid, (px, py) = next(iter(ps.items())); R.place({VINCE: (px, py)})
            if pid in pets_of(log_text(R.inst)): break   # not taken
            walked += 1
        R.place(home); R.fill_super(VINCE); moths = moths_of(log_text(R.inst))[0]
        R.step({VINCE: CS.act(CS.SUPER, L.aim, sd)}, 1); R.step(ticks=1); n_sup = own_proj(R.state(), VINCE)
        _, h = R.watch(SHOT_STEPS)
        void = ["a caterpillar on the lane took the super: the scene is void"] if moths_of(log_text(R.inst))[0] != moths else []
        print("newbrawl_check: Vince at %d moths: super projectiles %d, enemy lost %s" % (moths, n_sup, h.get(ENEMY)), flush=True)
        if want == start + 1 and stage2 is None and walked <= 1:
            bad = [] if walked == 1 else ["walking over a caterpillar did not take it"]
            out["Vince: a caterpillar walked over, its moth in the super"] = bad + void + judge_loss(lost(h, ENEMY), super_want(ex, moths), "the super (%d moths)" % moths)
            stage2 = False
        else:
            stage2 = (moths, n_sup)
    bad = [] + (void if stage2 else []) if stage2 and stage2[0] >= MOTHS_STAGE2 else ["only %s moths taken" % (stage2 and stage2[0])]
    if stage2 and stage2[1] != ex["stage2_n"]: bad.append("%d super projectiles at %d moths (want %d)" % (stage2[1], stage2[0], ex["stage2_n"]))
    out["Vince: 5 moths, the super fires 3"] = bad
    return out


def lane():
    """((x, y) shooter's spot, direction): the first map cell, in row-major order, with a straight band clear of walls and of
    PayloadTrack tiles (they end every projectile on this host, super_audit.TRACK_TILE) from MAG_BACK behind to 2 tiles past
    FAR ahead and BAND tiles to each side (Cosmo's orbit reaches 600 + 150 u off the line)"""
    from nbpc import diversity as D
    ids, rows = SA._map_ref(SA.MAP); H, W = len(rows), len(rows[0])
    blk = {i for _, (i, r) in D.table("tiles.csv").items() if r.get("BlocksMovement") == "true" or r.get("BlocksProjectiles") == "true"}
    b = np.isin(ids, list(blk)).reshape(H, W) | np.char.isdigit(np.array([list(r) for r in rows])) | SA._track_map(SA.MAP)
    ahead, behind = int(np.ceil(FAR / TILE)) + 2, int(np.ceil(MAG_BACK / TILE)) + 1
    for band in (BAND,):
        for cy in range(H):
            for cx in range(W):
                for d in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                    ok = True
                    for t in range(-behind, ahead + 1):
                        for o in range(-band, band + 1):
                            x, y = cx + d[0] * t + d[1] * o, cy + d[1] * t + d[0] * o
                            if not (0 <= x < W and 0 <= y < H) or b[y, x]: ok = False; break
                        if not ok: break
                    if ok: return ((cx + 0.5) * TILE, (cy + 0.5) * TILE), d
    raise RuntimeError("no clear band for the scenes on this map")


def park(spots, at, d):
    """{player: (x, y)}: everyone on a find_spots spot of their own, none within BAND + 2 tiles of the lane from at along d
    (a player on the shooter's spot stops his shots about a tile out on this host, one in the band is in the way)"""
    def near(x, y):
        rx, ry = (x - at[0]) / TILE, (y - at[1]) / TILE; t, o = rx * d[0] + ry * d[1], rx * d[1] + ry * d[0]
        return -MAG_BACK / TILE - 3 <= t <= FAR / TILE + 4 and abs(o) <= BAND + 2
    free = [s[:2] for s in spots if not near(*s[:2])]
    if len(free) < CS.PLAYERS: raise RuntimeError("not enough spots off the lane")
    return {i: free[i] for i in range(CS.PLAYERS)}


def main():
    a = CS.args(__doc__)
    if a.check: return _check()
    ex = table()
    if ex is None: print("newbrawl_check: Cosmo / Vince are not in the tables: run python -m realgame.v70_port first"); sys.exit(2)
    (sx, sy), (dx, dy) = lane(); spots = SA.find_spots(SA.MAP, n=CS.PLAYERS + 3)
    L = {"home": park(spots, (sx, sy), (dx, dy))}
    class Ln(dict):
        aim = CS.aim_of(dx, dy)
        def at(self, d): return (sx + dx * d, sy + dy * d)
    L = Ln(L)
    print("newbrawl_check: expected (x2 power level): %s" % ex, flush=True)
    inst, secs = CS.boot("newbrawl", a.host_args)
    print("newbrawl_check: host ready in %.0f s" % secs, flush=True)
    fails = {}
    try:
        CS.new_battle(inst, SEED + a.seed, NAMES)
        R = Run(inst); R.step(ticks=10)
        fails.update(cosmo(R, L, ex))
        fails.update(vince(R, L, ex))
    finally:
        inst.close()
    CS.report(fails, "newbrawl_check")


def _check():
    ex = {"orbiter": 2000, "magnet": 1000, "shot": 2200, "super0": 800, "per_moth": 40, "debuff_pct": 50,
          "stage2_n": 3, "cosmo_srange": 2800, "vince_srange": 2700}
    t = table()
    if t is not None:   # the ported rows (v70 tables: AttractorUlti 500, StackerWeapon 1100, StackerUlti 400, Level1 3 bullets)
        assert {k: t[k] for k in ("magnet", "shot", "super0", "stage2_n", "cosmo_srange", "vince_srange")} == \
            {k: ex[k] for k in ("magnet", "shot", "super0", "stage2_n", "cosmo_srange", "vince_srange")}, t
    else: print("newbrawl_check: ported rows not in the tables: table numbers not checked")
    assert judge_orbit(4, [900], [2000], ex) == [] and len(judge_orbit(1, [2000], [900], ex)) == 2
    assert judge_orbit(4, [], [2000], ex) == ["nothing hit the near enemy"] and len(judge_orbit(4, [900], [2600], ex)) == 1
    assert judge_magnet(0, 1000, 1500, ex) == [] and len(judge_magnet(1500, 0, 0, ex)) == 3
    txt = ("[newbrawl] Vince ch 7: caterpillar 1 at 10,20 (1 alive), tick 5\n[newbrawl] Vince ch 7: caterpillar 2 at -5,7 (2 alive)\n"
           "[newbrawl] Vince ch 7: caterpillar 1 walked over -> 1 moths (stage 1), tick 9\n")
    assert pets_of(txt) == {2: (-5, 7)}, pets_of(txt)
    assert super_want(ex, 0) == 800 and super_want(ex, 1) == 840 and super_want(ex, 5) == 1000
    assert judge_loss(3300, ex["shot"] * 150 // 100, "x") == [] and judge_loss(2200, 3300, "x")
    # scene geometry inside the find_spots corridor (CORR tiles both ways) and the ranges
    assert FAR < SA.CORR * TILE and MAG_T < SA.CORR * TILE and MAG_BACK < SA.CORR * TILE and V_T < SA.CORR * TILE
    assert MAG_T + MAG_BACK <= ex["cosmo_srange"] and V_T <= ex["vince_srange"] and FAR <= 2700
    assert np.sin(np.radians(MISS_DEG)) * MAG_T < 1200 - 300   # the miss passes well inside the magnet's radius
    assert np.sin(np.radians(MISS_DEG)) * MAG_T > 450          # ... and well outside a hit (radii ~120 + ~100)
    print("newbrawl_check ok: judging (orbit, magnet, losses, super per moth), scene distances%s" % ("" if t is None else ", table numbers"))


if __name__ == "__main__":
    main()
