"""Live check of Nori's Fishing Fury and his super's jump (KatanaKid, bsrl-sim #113; engine/native/loader/superfix_moves.c
nori_*, env.c charge_contact_tick). One boot, one battle on super_audit.MAP (storm off, every native AI off, teams of two:
0+5, 1+6, ...): Nori (player 0), his teammate (5) and Shelly enemies (1, 2):
  1. tap: the slash hits an enemy SLASH_D ahead (KatanaKidWeaponSlash, 1100 x2 power level);
  2. tap: an enemy FAR_D ahead (beyond the slash's 3.7 tiles) is untouched and Nori stays: a tap never casts;
  3. held (NbeAction.fire 5) at charge PULL_SHARE: the rod's projectile reaches an enemy FAR_D ahead and pulls him through it
     (TID_KATANA_KID_WEAPON_DESC "pull himself to a wall or Brawler - dashing through Brawlers and dealing damage"): he ends
     past the enemy, the enemy loses HP (KatanaKidWeaponRanged Damage 720 x2, once), his teammate on the way loses none; the pull
     starts no sooner than the charge's share of NORI_CHARGE ticks after the press;
  4. held at charge SHORT_SHARE (a cast of 800 + 1600 x share u, short of FAR_D): nothing is hooked, he stays;
  5. held at charge WALL_SHARE (not full) at a wall: he is pulled to the wall and stops in front of it;
  6. held at full charge at the same wall: he jumps over it ("At max charge, he will jump over walls!") onto open ground;
  7. super: an enemy on the jump's path is untouched (he is in the air: the live super hits only at the burst,
     TID_KATANA_KID_ULTI_DESC "dives into water then emerges, dealing area damage after a short delay"); an enemy at the
     landing loses HP (KatanaKidUltiDamage 1250 x2).
The charge time (NORI_CHARGE), the pull speed and how far past a brawler / a wall he goes are host guesses ([?] in
superfix_moves.c NORI_*); the ranges and damages are the game tables'.
python -m checks.nori_check            python -m checks.nori_check --check   (no host: the judging rules, the wall finder)"""
import numpy as np
from checks import super_audit as SA
from checks import check_scene as CS

TILE = SA.TILE
HOLD = 5              # NbeAction.fire 5: the main attack held (env.c -> superfix_nori_cast); super_dist = the charge share
CR, MCR = 800, 2400   # KatanaKidWeaponRanged CastingRange 8 / MaxCastingRange 24 (x100 u): the cast's length by charge
NORI_CHARGE = 20      # [?] ticks to a full charge (superfix_moves.c NORI_CHARGE)
SLASH_D = 600         # 1: the enemy 2 tiles ahead (the slash reaches 11 / 3 = 3.7 tiles)
FAR_D = 1500          # 2-4: the enemy 5 tiles ahead
PULL_SHARE = 0.6      # 3: a cast of 1760 u
SHORT_SHARE = 0.2     # 4: a cast of 1120 u
WALL_SHARE = 0.9      # 5: a cast of 2240 u, not the full charge
MATE_D = 700          # 3: the teammate on the path
MIN_SLASH = 1500      # 1: at least this lost (2200 less regeneration)
MIN_PULL = 1000       # 3: at least this lost (1440)
MAX_PULL = 2000       # 3: at most this lost (one hit of 1440, not the projectile's and the pull's both)
MIN_BURST = 1800      # 7: at least this lost (2500)
STILL = 60            # u: "stays" (no pull)
PAST = 100            # 3: he ends at least this far past the enemy
WALL_NEAR = 450       # 5: he ends within this of the wall's face (a pull back to open ground, his radius)
WATCH = 40            # ticks watched after a press (charge <= 20, flight <= 12, pull <= 10)
JUMP_WATCH = 60       # 6: ticks watched (charge 20, flight 10, a jump of up to 2950 u at 200 u a tick)
SUPER_PATH, SUPER_LAND = 600, 1500   # 7: the enemy on the path, the landing (KatanaKidUlti CastingRange 20 x100 = 2000)
SUPER_WATCH = 50      # 7: ticks watched (jump, 800 ms warning, burst)
WALL_RUN = (3, 7)     # 5-6: open tiles before the wall (the start tile included): the wall face 750 .. 1950 u away
WALL_W = (1, 2)       # 5-6: the wall's thickness in tiles (a full charge lands within 900 u past it)
NAMES = ["KatanaKid"] + [SA.FILLER] * 9
ENEMY, ENEMY2, MATE = 1, 2, 5
SEED = 93800700


def cast_len(share):
    """the cast's length (u) at charge share (0, 1]"""
    return CR + (MCR - CR) * share


# ------------------------------------------------------------------ map
def grid(location=SA.MAP):
    """(H, W) array of 'o' open (spawn digits too), 'x' blocks movement and projectiles (a wall), 'w' blocks movement only
    (water: the rod flies over it)"""
    from nbpc import diversity as D
    ids, rows = D.map_reference(location); H, W = len(rows), len(rows[0])
    t = D.table("tiles.csv").items()
    mv = {i for _, (i, r) in t if r.get("BlocksMovement") == "true"}
    pj = {i for _, (i, r) in t if r.get("BlocksProjectiles") == "true"}
    ids = np.asarray(ids).reshape(H, W); g = np.full((H, W), "o")
    g[np.isin(ids, list(mv))] = "w"; g[np.isin(ids, list(mv & pj))] = "x"
    g[np.char.isdigit(np.array([list(r) for r in rows]))] = "o"
    return g


def find_wall(g, avoid=(), margin=2, keep=3):
    """(x, y, dx, dy, m, w): open start tile, open tiles 1..m-1 ahead with open tiles beside them, wall tiles ('x') m..m+w-1,
    open tiles m+w and m+w+1; m in WALL_RUN, w in WALL_W, `margin` tiles inside the map; no avoid tile (x, y) within `keep`
    tiles of the run -> the first such, None: none"""
    H, W = g.shape
    for y in range(margin, H - margin):
        for x in range(margin, W - margin):
            for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                for m in range(WALL_RUN[0], WALL_RUN[1] + 1):
                    for w in range(WALL_W[0], WALL_W[1] + 1):
                        n = m + w + 2; ex, ey = x + (n - 1) * dx, y + (n - 1) * dy
                        if not (margin <= ex < W - margin and margin <= ey < H - margin): continue
                        cells = [g[y + k * dy, x + k * dx] for k in range(n)]
                        if cells[:m] != ["o"] * m or cells[m:m + w] != ["x"] * w or cells[m + w:] != ["o"] * 2: continue
                        if any(g[y + k * dy + dx, x + k * dx + dy] != "o" or g[y + k * dy - dx, x + k * dx - dy] != "o" for k in range(1, m)): continue
                        if any(abs(ax - (x + k * dx)) <= keep and abs(ay - (y + k * dy)) <= keep for ax, ay in avoid for k in range(n)): continue
                        return x, y, dx, dy, m, w
    return None


# ------------------------------------------------------------------ judging
def judge_slash(loss):
    return [] if loss >= MIN_SLASH else [f"the enemy lost {loss} HP (want >= {MIN_SLASH})"]


def judge_still(loss, moved, what):
    """2 and 4: no HP lost, Nori did not move"""
    bad = []
    if loss > 0: bad.append(f"the enemy lost {loss} HP ({what} hooks nothing)")
    if moved > STILL: bad.append(f"Nori moved {moved:.0f} u ({what} pulls nothing)")
    return bad


def judge_pull(end_along, enemy_along, loss, mate_loss, delay, share):
    """3: Nori's progress along the lane at the end, the enemy's, the enemy's / the teammate's HP loss, ticks from the press
    to his first move"""
    bad = []
    if end_along < enemy_along + PAST: bad.append(f"Nori ended at {end_along:.0f} u, not past the enemy at {enemy_along:.0f} u")
    if loss < MIN_PULL: bad.append(f"the enemy lost {loss} HP (want >= {MIN_PULL})")
    elif loss > MAX_PULL: bad.append(f"the enemy lost {loss} HP (want one hit, <= {MAX_PULL})")
    if mate_loss > 0: bad.append(f"the teammate lost {mate_loss} HP")
    if delay is None: bad.append("Nori never moved")
    elif delay < int(NORI_CHARGE * share): bad.append(f"the pull started {delay} ticks after the press (the charge is {NORI_CHARGE * share:.0f})")
    return bad


def judge_wall(end_along, face, moved):
    """5: Nori's progress at the end, the wall face's (u from his start)"""
    bad = []
    if end_along > face: bad.append(f"Nori ended at {end_along:.0f} u, in or past the wall at {face:.0f} u")
    elif end_along < face - WALL_NEAR: bad.append(f"Nori ended at {end_along:.0f} u, short of the wall at {face:.0f} u (moved {moved:.0f} u)")
    return bad


def judge_jump(end_along, far, open_end):
    """6: Nori's progress at the end, the wall's far side (u from his start), whether he stands on open ground"""
    bad = []
    if end_along < far: bad.append(f"Nori ended at {end_along:.0f} u, not past the wall's far side at {far:.0f} u")
    if not open_end: bad.append("Nori ended on a blocked tile")
    return bad


def judge_super(path_loss, land_loss):
    bad = []
    if path_loss > 0: bad.append(f"the enemy on the jump's path lost {path_loss} HP (the super hits only at the burst)")
    if land_loss < MIN_BURST: bad.append(f"the enemy at the landing lost {land_loss} HP (want >= {MIN_BURST})")
    return bad


# ------------------------------------------------------------------ scenes
class Run(CS.Scene):
    def watch(self, acts, n, who=(0,)):
        """one tick with acts, then n - 1 more -> ({player: lowest HP}, [(tick, {player: (x, y)})] of who)"""
        low, tr = {}, []
        for k in range(n):
            r = self.step(acts if k == 0 else None, 1)
            for i in range(CS.PLAYERS): low[i] = min(low.get(i, 1 << 30), r.pl[i].hp)
            tr.append((k, {i: (r.pl[i].x, r.pl[i].y) for i in who}))
        return r, low, tr


def first_move(tr, x0, y0):
    """the first watch step at which player 0 is more than STILL from (x0, y0), None: never"""
    for k, p in tr:
        if np.hypot(p[0][0] - x0, p[0][1] - y0) > STILL: return k
    return None


def brawler_scenes(R, spots, fails):
    k, (dx, dy) = CS.lane(spots)
    sx, sy, _ = spots[k]; aim = CS.aim_of(dx, dy); home = CS.swap_home(spots, k)
    along = lambda x, y: (x - sx) * dx + (y - sy) * dy

    def put(enemy_d, mate=False):
        pos = dict(home); pos[0] = (sx, sy); pos[ENEMY] = (sx + dx * enemy_d, sy + dy * enemy_d)
        if mate: pos[MATE] = (sx + dx * MATE_D, sy + dy * MATE_D)
        r = R.place(pos); return r, r.pl[ENEMY].hp, r.pl[MATE].hp

    r, hp0, _ = put(SLASH_D); r, low, _ = R.watch({0: CS.act(CS.ATTACK, aim)}, 10)
    print(f"nori_check: tap at {SLASH_D} u: enemy HP {hp0} -> {low[ENEMY]}", flush=True)
    fails["tap: the slash hits 2 tiles ahead"] = judge_slash(hp0 - low[ENEMY])

    r, hp0, _ = put(FAR_D); r, low, tr = R.watch({0: CS.act(CS.ATTACK, aim)}, WATCH)
    moved = float(np.hypot(r.pl[0].x - sx, r.pl[0].y - sy))
    print(f"nori_check: tap at {FAR_D} u: enemy HP {hp0} -> {low[ENEMY]}, Nori moved {moved:.0f} u", flush=True)
    fails["tap: nothing at 5 tiles (a tap never casts)"] = judge_still(hp0 - low[ENEMY], moved, "a tap")

    r, hp0, mhp0 = put(FAR_D, mate=True); R.step(ticks=CS.SETTLE)   # the cooldown and the slash are over
    r, low, tr = R.watch({0: CS.act(HOLD, aim, PULL_SHARE)}, WATCH)
    end = along(r.pl[0].x, r.pl[0].y); delay = first_move(tr, sx, sy)
    print(f"nori_check: held {PULL_SHARE} ({cast_len(PULL_SHARE):.0f} u) at {FAR_D} u: Nori 0 -> {end:.0f} u (first move {delay} ticks "
          f"after the press), enemy HP {hp0} -> {low[ENEMY]}, teammate HP {mhp0} -> {low[MATE]}", flush=True)
    fails["held: pulled through a brawler 5 tiles ahead"] = judge_pull(end, FAR_D, hp0 - low[ENEMY], mhp0 - low[MATE], delay, PULL_SHARE)

    r, hp0, _ = put(FAR_D); R.step(ticks=CS.SETTLE)
    r, low, tr = R.watch({0: CS.act(HOLD, aim, SHORT_SHARE)}, WATCH)
    moved = float(np.hypot(r.pl[0].x - sx, r.pl[0].y - sy))
    print(f"nori_check: held {SHORT_SHARE} ({cast_len(SHORT_SHARE):.0f} u) at {FAR_D} u: enemy HP {hp0} -> {low[ENEMY]}, Nori moved {moved:.0f} u", flush=True)
    fails["held: a short charge falls short"] = judge_still(hp0 - low[ENEMY], moved, f"a {cast_len(SHORT_SHARE):.0f} u cast")

    # 7. the super: one enemy on the path, one at the landing
    pos = dict(home); pos[0] = (sx, sy); pos[ENEMY] = (sx + dx * SUPER_PATH, sy + dy * SUPER_PATH)
    pos[ENEMY2] = (sx + dx * SUPER_LAND, sy + dy * SUPER_LAND); r = R.place(pos); h1, h2 = r.pl[ENEMY].hp, r.pl[ENEMY2].hp
    R.fill_super(0); r, low, _ = R.watch({0: CS.act(CS.SUPER, aim, SUPER_LAND / 2000.0)}, SUPER_WATCH)
    print(f"nori_check: super to {SUPER_LAND} u: path enemy HP {h1} -> {low[ENEMY]}, landing enemy HP {h2} -> {low[ENEMY2]}, "
          f"Nori at {along(r.pl[0].x, r.pl[0].y):.0f} u", flush=True)
    fails["super: no hit on the path, the burst at the landing"] = judge_super(h1 - low[ENEMY], h2 - low[ENEMY2])


def wall_scenes(R, spots, fails):
    g = grid(); home = CS.home(spots)
    w = find_wall(g, avoid=[(int(x // TILE), int(y // TILE)) for i, (x, y) in home.items() if i])
    if not w:
        fails["held: wall scenes"] = ["no wall with open ground on both sides on the map"]; return
    x, y, dx, dy, m, wt = w
    sx, sy = (x + 0.5) * TILE, (y + 0.5) * TILE; aim = CS.aim_of(dx, dy)
    face, far = (m - 0.5) * TILE, (m + wt - 0.5) * TILE
    along = lambda px, py: (px - sx) * dx + (py - sy) * dy
    for share, name in ((WALL_SHARE, "held: pulled to a wall"), (1.0, "held, full charge: jumps over the wall")):
        pos = dict(home); pos[0] = (sx, sy); R.place(pos); R.step(ticks=CS.SETTLE)
        r, _, _ = R.watch({0: CS.act(HOLD, aim, share)}, WATCH if share < 1 else JUMP_WATCH)
        end = along(r.pl[0].x, r.pl[0].y); moved = float(np.hypot(r.pl[0].x - sx, r.pl[0].y - sy))
        tx, ty = int(r.pl[0].x // TILE), int(r.pl[0].y // TILE)
        open_end = 0 <= ty < g.shape[0] and 0 <= tx < g.shape[1] and g[ty, tx] == "o"
        print(f"nori_check: {name}: tile ({x},{y}) dir ({dx},{dy}), wall {face:.0f}..{far:.0f} u, charge {share} ({cast_len(share):.0f} u): "
              f"Nori ended at {end:.0f} u", flush=True)
        fails[name] = judge_wall(end, face, moved) if share < 1 else judge_jump(end, far, open_end)


def main():
    a = CS.args(__doc__)
    if a.check: return _check()
    spots = SA.find_spots(SA.MAP)
    inst, secs = CS.boot("nori", a.host_args)
    print("nori_check: host ready in %.0f s" % secs, flush=True)
    fails = {}
    try:
        CS.new_battle(inst, SEED + a.seed, NAMES)
        R = Run(inst); R.step(ticks=CS.SETTLE)
        brawler_scenes(R, spots, fails)
        wall_scenes(R, spots, fails)
    finally:
        inst.close()
    CS.report(fails, "nori_check")


def _check():
    assert cast_len(1) == MCR and cast_len(PULL_SHARE) > FAR_D + 150 and cast_len(SHORT_SHARE) < FAR_D - 300
    assert cast_len(WALL_SHARE) >= (WALL_RUN[1] - 0.5) * TILE and SLASH_D < 1100 < FAR_D and MATE_D < FAR_D
    assert judge_slash(2200) == [] and len(judge_slash(100)) == 1
    assert judge_still(0, 10.0, "x") == [] and len(judge_still(500, 900.0, "x")) == 2
    assert judge_pull(1800.0, 1500, 1440, 0, 13, 0.6) == []
    assert len(judge_pull(0.0, 1500, 0, 0, None, 0.6)) == 3 and len(judge_pull(1800.0, 1500, 1440, 300, 2, 0.6)) == 2
    assert len(judge_pull(1800.0, 1500, 2880, 0, 13, 0.6)) == 1
    assert judge_wall(1100.0, 1350, 1100.0) == [] and len(judge_wall(1500.0, 1350, 0.0)) == 1 and len(judge_wall(0.0, 1350, 0.0)) == 1
    assert judge_jump(1800.0, 1650, True) == [] and len(judge_jump(1200.0, 1650, False)) == 2
    assert judge_super(0, 2400) == [] and len(judge_super(2500, 0)) == 2
    g = np.full((12, 16), "o"); g[0, :] = g[-1, :] = g[:, 0] = g[:, -1] = "x"
    g[2:10, 8] = "x"; g[5, 2:6] = "w"
    assert find_wall(g, margin=1) == (1, 2, 1, 0, 7, 1), find_wall(g, margin=1)   # seven open tiles, the wall at x 8
    assert find_wall(g, avoid=[(3, 2)], margin=1, keep=0) == (4, 2, 1, 0, 4, 1)    # starts past an avoided tile
    g2 = g.copy(); g2[:, 8] = "w"; g2[0, :] = g2[-1, :] = g2[:, 0] = g2[:, -1] = "w"
    assert find_wall(g2, margin=1) is None                                          # water is no wall for the rod
    try:
        gm = grid(); assert set(np.unique(gm)) <= {"o", "x", "w"} and find_wall(gm) is not None
    except (OSError, KeyError, StopIteration):
        print("nori_check: no game tables, the map grid and its wall are not checked")
    print("nori_check ok: judging (slash, no cast, pull, short cast, wall pull, wall jump, super), cast lengths, wall finder")


if __name__ == "__main__":
    main()
