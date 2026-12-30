"""Live check of the star powers sp3 added to the host (bsrl-sim #113; engine/native/loader/starfx.c, env.c's damage root and
env_area_tick). One boot, one battle a card on super_audit.MAP (storm off, every native AI off), the carrier (player 0) and
a control of the same brawler without the card (player 1) get the same treatment; a Piper (player 9) shoots from SHOT_D
west of the victim on an open row (one bullet, the same damage at the same distance):
  1. Nigiri Nemesis (Samurai_unique_2, samurai_shield, Value 5; status SamuraiShield ShieldPercent 60): after more than
     5 s untouched a hit costs Kenji 40 % of the control's; a second hit right after it the full damage; after 5 s more 40 % again;
  2. Take Cover (FishTank_unique_2, wall_shield, Value 20): Hank with a wall tile just north of him takes 80 % of the
     control's damage at the same spot; on open ground (no wall within OPEN_R) the same as the control;
  3. Counter Crush (Driller_unique, reflect_damage_aoe, Value 30; area DrillerReflectArea Radius 1200): after Piper's hit
     on Jacky every enemy within 1200 of her (a Bull, Piper) loses 30 % of the hp she lost, her teammate nothing; the
     control's neighbours nothing;
  4. Protect (Twins_unique, transfer_damage_to_pet, Values 24 / 30): with Lawrie (his super) beside him Larry takes 70 %
     of the control's damage and Lawrie loses the other 30 %; the control's Lawrie nothing;
  5. Assist (Twins_unique_2, ammo_from_pet_damage, Values 24 / 30): while Lawrie hits a Bull beside him, Larry (ammo
     emptied first) regains 0.3 of an ammo bar more per Lawrie attack than the control;
  6. Smoke Trails (Ninja_unique, speed_invisible; status NinjaUltiSpeedBoost 30 %): Leon walks as fast as the control
     before his super, 1.3 x while it makes him invisible;
  7. Invisiheal (Ninja_unique_2, heal_invisible, Value 20): Leon, hit below half hp, regains 20 % of his max hp for each
     second invisible more than the control does in the same time;
  8. Fan Storm ammo card (Geisha_unique_2, its AreaEffect GeishaStormLoseAmmo LoseAmmo 34 %, Radius 1200): an enemy Bull at
     the storm's centre (STORM_D east of her) loses 34 % of his full ammo at the storm's start, Kaze's teammate there nothing; the control's storm
     takes no ammo.
NB_STAR_FX=0 (the host's star power effects off) shows the state before sp3: every card scene fails.
python -m checks.sp3_check            python -m checks.sp3_check --only 1,3   python -m checks.sp3_check --check   (no host: the judging rules, the map spots)"""
import numpy as np
from checks import super_audit as SA
from checks import check_scene as CS

TILE = SA.TILE
SEED = 93900000       # battle k's seed SEED + k (+ --seed)
PIPER, BULL = "Sniper", "BullDude"
SHOOTER = 9
SHOT_D = 600          # Piper this far west of her victim
OPEN_R = 3            # tiles: an open spot has no wall within this many tiles (Take Cover's [?] WALL_NEAR is 1.5)
SPOT_FAR = 1800       # the action spot this far from every parked player's spot
UNTOUCHED = 110       # ticks: more than Nigiri Nemesis's 5 s (100 ticks)
TOL = 0.05            # relative, on a damage or heal ratio (whole hp, a regeneration point)
SPEED_TOL = 0.06      # relative: the walked distance quantises to the tick ends (as star_check)
WALK = 10             # 2-tick steps of a walk
STORM_D = 600         # Kaze's storm lands this far east of her, on the enemy (inside the open spot's free box)
KAZE_RANGE = 2200     # GeishaUlti CastingRange 22 (a super_dist of 1 throws this far)
AMMO_BAR = 1000
SHIELD_PCT, WALL_PCT, REFLECT_PCT, SHARE_PCT, ASSIST_PCT, INVIS_SPEED_PCT, INVIS_HEAL_PCT, STORM_PCT = 60, 20, 30, 30, 30, 30, 20, 34
CARDS = {"Samurai_unique_2": "Samurai", "FishTank_unique_2": "FishTank", "Driller_unique": "Driller", "Twins_unique": "Twins",
         "Twins_unique_2": "Twins", "Ninja_unique": "Ninja", "Ninja_unique_2": "Ninja", "Geisha_unique_2": "Geisha"}


# ------------------------------------------------------------ the map: open spots and a spot with a wall just north
def grid(location=SA.MAP):
    """(free, wall) (H, W) bool of the location's tiles: free = a brawler and a shot pass, wall = blocks shots"""
    from nbpc import diversity as D
    ids, rows = D.map_reference(location); H, W = len(rows), len(rows[0]); T = D.table("tiles.csv")
    g = np.array(ids).reshape(H, W)
    wall = np.isin(g, [i for _, (i, r) in T.items() if r.get("BlocksProjectiles") == "true"])
    free = np.isin(g, [i for _, (i, r) in T.items() if r.get("BlocksMovement") != "true" and r.get("BlocksProjectiles") != "true"
                       and r.get("IsForest") != "true"])
    return free, wall


def centre(y, x): return ((x + 0.5) * TILE, (y + 0.5) * TILE)


def spots_of(free, wall):
    """-> (open spots, wall spots) as tile (y, x): open = no wall within OPEN_R tiles and the row free 3 tiles west (Piper);
    wall = a wall tile right north, the row and the row south free from 3 tiles west"""
    H, W = free.shape; op, ws = [], []
    for y in range(OPEN_R + 1, H - OPEN_R - 1):
        for x in range(OPEN_R + 3, W - OPEN_R - 1):
            if not free[y, x - 3:x + 1].all(): continue
            if not wall[y - OPEN_R:y + OPEN_R + 1, x - OPEN_R:x + OPEN_R + 1].any() and free[y - 2:y + 3, x - 2:x + 3].all(): op.append((y, x))
            if wall[y - 1, x] and free[y + 1, x - 3:x + 1].all() and not wall[y - 1, x - 3:x - 1].any(): ws.append((y, x))
    return op, ws


def far_spot(cands, homes, keep=()):
    """the candidate tile (y, x) farthest from every home position {i: (x, y)} not in keep"""
    def gap(t):
        cx, cy = centre(*t); return min((np.hypot(cx - hx, cy - hy) for i, (hx, hy) in homes.items() if i not in keep), default=1e9)
    best = max(cands, key=gap)
    return best, gap(best)


# ------------------------------------------------------------ judging
def ratio(got, base, want, tol=TOL):
    """[] when got / base is within tol of want, else one problem"""
    if base <= 0: return ["the control lost nothing (%s)" % base]
    r = got / base
    return [] if abs(r - want) <= tol else ["%s / %s = %.3f, want %.2f" % (got, base, r, want)]


def judge_shield(car, ctl):
    """Nigiri Nemesis: car / ctl = the three hits' losses [untouched, right after, untouched again]"""
    w = 1 - SHIELD_PCT / 100
    return ratio(car[0], ctl[0], w) + ratio(car[1], ctl[1], 1.0) + ratio(car[2], ctl[2], w)


def judge_reflect(lost, near, mate, ctl_near):
    """Counter Crush: lost = Jacky's loss, near = the enemies' losses, mate = her teammate's, ctl_near = the control's enemies'"""
    out = []
    want = lost * REFLECT_PCT / 100
    for k, n in enumerate(near):
        if abs(n - want) > TOL * want + 2: out.append("enemy %d lost %d, want %d" % (k, n, round(want)))
    if mate: out.append("her teammate lost %d" % mate)
    if any(ctl_near): out.append("the control's enemies lost %s" % (ctl_near,))
    if lost <= 0: out.append("Jacky lost nothing")
    return out


def judge_share(car, ctl, pet, ctl_pet):
    """Protect: car / ctl = Larry's losses, pet / ctl_pet = their Lawries'"""
    out = ratio(car, ctl, 1 - SHARE_PCT / 100)
    if abs(pet - ctl * SHARE_PCT / 100) > TOL * ctl + 2: out.append("Lawrie lost %d, want %d" % (pet, round(ctl * SHARE_PCT / 100)))
    if ctl_pet: out.append("the control's Lawrie lost %d" % ctl_pet)
    return out


def judge_assist(gain, ctl_gain, n):
    """Assist: ammo regained by the carrier / the control in the same watch, n = the host's Lawrie attacks counted"""
    if n < 1: return ["no Lawrie attack gave ammo (gains %d / %d)" % (gain, ctl_gain)]
    extra = gain - ctl_gain; want = n * ASSIST_PCT * AMMO_BAR // 100
    return [] if extra >= 0.8 * want - 60 and extra <= want + 100 else ["%d more ammo than the control, want %d (%d attacks)" % (extra, want, n)]


def judge_heal(gain, ctl_gain, mx, n):
    """Invisiheal: hp regained by carrier / control while invisible, mx his max hp, n the host's heals"""
    if n < 1: return ["no heal while invisible (%d / %d)" % (gain, ctl_gain)]
    want = n * mx * INVIS_HEAL_PCT / 100
    return [] if abs(gain - ctl_gain - want) <= TOL * want + 2 else ["%d more hp than the control, want %d (%d heals)" % (gain - ctl_gain, round(want), n)]


def judge_storm(drop, full, mate_drop, ctl_drop):
    """Fan Storm ammo: drop = the enemy's lowest ammo below its full ammo after the cast"""
    out = []
    want = full * STORM_PCT / 100
    if abs(drop - want) > 0.1 * want + 40: out.append("the enemy lost %d ammo of %d, want %d" % (drop, full, round(want)))
    if mate_drop > 40: out.append("her teammate lost %d ammo" % mate_drop)
    if ctl_drop > 40: out.append("the control's storm took %d ammo" % ctl_drop)
    return out


# ------------------------------------------------------------ the battles
class Run(CS.Scene):
    """one battle: names in slots (fillers after), star {slot: card}, everyone on its home spot"""
    def __init__(self, inst, seed, names, star, homes, teams=False):
        from checks.gear_check import card_id
        super().__init__(inst)
        dv = CS.div(names + [SA.FILLER] * (CS.PLAYERS - len(names)))
        if teams: dv["team_groups"] = CS.TEAMS_OF_TWO
        dv["star"] = {s: card_id(n) for s, n in star.items()}
        CS.reset(inst, seed, dv); self.homes = homes
        self.place(homes); self.step(ticks=CS.SETTLE)

    def pl(self, p):
        q = self.inst.resp.pl[p]
        return dict(hp=int(q.hp), mx=int(q.max_hp), x=float(q.x), y=float(q.y), ammo=int(q.ammo), alive=int(q.alive))

    def stat(self, p): return [int(x) for x in self.inst.resp.star_stat[p]], int(self.inst.resp.star_kind[p])

    def chars(self):
        st = SA.parse_state(self.inst.state_bytes()); return st, SA.brawler_ids(st)

    def pet(self, p):
        """(id, hp, x, y) of player p's living character that is not its brawler (Lawrie), or None"""
        st, bid = self.chars()
        for c in st["ch"]:
            if int(c[2]) == p and int(c[0]) != bid.get(p) and int(c[6]) > 0: return int(c[0]), int(c[6]), int(c[3]), int(c[4])
        return None

    def put(self, pos):
        """these players to {i: (x, y)} (a teleport heals), the others back home"""
        h = dict(self.homes); h.update(pos); self.place(h)

    def wait(self, ticks):
        for _ in range(ticks // 2): self.step()

    def shot(self, victims, watch=24):
        """Piper fires east (her full ammo first), then up to `watch` ticks -> {victim: hp lost}"""
        for _ in range(100):
            if self.pl(SHOOTER)["ammo"] >= AMMO_BAR: break
            self.step()
        hp0 = {v: self.pl(v)["hp"] for v in victims}
        self.step({SHOOTER: CS.act(CS.ATTACK, 0.0)})
        self.wait(watch)
        return {v: hp0[v] - self.pl(v)["hp"] for v in victims}

    def walked(self, p, n=WALK):
        pts = [(self.pl(p)["x"], self.pl(p)["y"])]
        for _ in range(n): self.step({p: (CS.DIRS[(1, 0)], 0, 0.0, 0.0)}); pts.append((self.pl(p)["x"], self.pl(p)["y"]))
        self.step(); return float(np.hypot(*np.diff(np.array(pts), axis=0).T).sum())


def west(xy, d=SHOT_D): return (xy[0] - d, xy[1])


def kenji(inst, seed, homes, O):
    R = Run(inst, seed, ["Samurai", "Samurai"] + [SA.FILLER] * 7 + [PIPER], {0: "Samurai_unique_2"}, homes)
    out = {}
    for v in (0, 1):
        R.put({v: O, SHOOTER: west(O)}); R.wait(UNTOUCHED)
        a = R.shot([v])[v]; b = R.shot([v])[v]; R.wait(UNTOUCHED); c = R.shot([v])[v]; out[v] = [a, b, c]
    print("   Nigiri Nemesis: carrier %s, control %s, host %s" % (out[0], out[1], R.stat(0)), flush=True)
    return judge_shield(out[0], out[1])


def hank(inst, seed, homes, O, Wl):
    R = Run(inst, seed, ["FishTank", "FishTank"] + [SA.FILLER] * 7 + [PIPER], {0: "FishTank_unique_2"}, homes)
    got = {}
    for spot in ("wall", "open"):
        xy = Wl if spot == "wall" else O
        for v in (0, 1): R.put({v: xy, SHOOTER: west(xy)}); got[spot, v] = R.shot([v])[v]
    print("   Take Cover: wall %d / %d, open %d / %d, host %s" % (got["wall", 0], got["wall", 1], got["open", 0], got["open", 1], R.stat(0)), flush=True)
    return ratio(got["wall", 0], got["wall", 1], 1 - WALL_PCT / 100) + ratio(got["open", 0], got["open", 1], 1.0)


def jacky(inst, seed, homes, O):
    # teams of two: 0 + 5, 1 + 6, the Bull 2 + 7, Piper 9 + 4
    R = Run(inst, seed, ["Driller", "Driller", BULL] + [SA.FILLER] * 6 + [PIPER], {0: "Driller_unique"}, homes, teams=True)
    res = {}
    for v, mate in ((0, 5), (1, 6)):
        R.put({v: O, 2: (O[0], O[1] + 450), mate: (O[0], O[1] - 450), SHOOTER: west(O)})
        res[v] = R.shot([v, 2, mate, SHOOTER])
    print("   Counter Crush: carrier %s, control %s, host %s" % (res[0], res[1], R.stat(0)), flush=True)
    return judge_reflect(res[0][0], [res[0][2], res[0][SHOOTER]], res[0][5], [res[1][2], res[1][SHOOTER]])


def summon(R, v, O):
    """Larry v on O casts his super a short way east; -> his Lawrie (id, hp, x, y) after it lands, or None"""
    R.put({v: O}); R.fill_super(v); R.step({v: CS.act(CS.SUPER, 0.0, 0.3)}, 1)
    for _ in range(30):
        R.step(); p = R.pet(v)
        if p: R.wait(6); return R.pet(v)
    return None


def larry_share(inst, seed, homes, O):
    res = {}
    for v in (0, 1):   # a battle each: a Lawrie left behind would fight the other Larry
        R = Run(inst, seed, ["Twins", "Twins"] + [SA.FILLER] * 7 + [PIPER], {0: "Twins_unique"}, homes)
        pet = summon(R, v, O)
        if not pet: return ["player %d's super gave no Lawrie" % v]
        R.teleport({SHOOTER: west(O)}); R.step(); R.step()
        p0 = R.pet(v); lost = R.shot([v], watch=16)[v]; p1 = R.pet(v)
        res[v] = (lost, (p0[1] - p1[1]) if p0 and p1 else -1, R.stat(v))
    print("   Protect: carrier (Larry, Lawrie, host) %s, control %s" % (res[0], res[1]), flush=True)
    return judge_share(res[0][0], res[1][0], res[0][1], res[1][1])


def larry_assist(inst, seed, homes, O):
    res = {}
    for v, enemy in ((0, 2), (1, 3)):   # a battle each (as larry_share)
        R = Run(inst, seed, ["Twins", "Twins", BULL, BULL] + [SA.FILLER] * 6, {0: "Twins_unique_2"}, homes)
        pet = summon(R, v, O)
        if not pet: return ["player %d's super gave no Lawrie" % v]
        for _ in range(3):   # his ammo out: three bundles north, away from everyone
            R.step({v: CS.act(CS.ATTACK, -90.0, 1.0)}); R.wait(8)
        a0 = R.pl(v)["ammo"]; n0 = R.stat(0)[0][2]
        R.teleport({enemy: (pet[2] + 400, pet[3])})
        R.wait(40); res[v] = (R.pl(v)["ammo"] - a0, R.stat(0)[0][2] - n0)
    print("   Assist: carrier (ammo gained, gains) %s, control %s" % (res[0], res[1]), flush=True)
    return judge_assist(res[0][0], res[1][0], res[0][1])


def leon_speed(inst, seed, homes, O):
    R = Run(inst, seed, ["Ninja", "Ninja"] + [SA.FILLER] * 8, {0: "Ninja_unique"}, homes)
    w = {}
    for v in (0, 1):
        R.put({v: O}); w[v, 0] = R.walked(v)
        R.put({v: O}); R.fill_super(v); R.step({v: CS.act(CS.SUPER, 0.0, 0.5)}, 1); R.wait(8); w[v, 1] = R.walked(v)
    print("   Smoke Trails: before %.0f / %.0f, invisible %.0f / %.0f, host %s" % (w[0, 0], w[1, 0], w[0, 1], w[1, 1], R.stat(0)), flush=True)
    return ratio(w[0, 0], w[1, 0], 1.0, SPEED_TOL) + ratio(w[0, 1], w[1, 1], 1 + INVIS_SPEED_PCT / 100, SPEED_TOL)


def leon_heal(inst, seed, homes, O):
    R = Run(inst, seed, ["Ninja", "Ninja"] + [SA.FILLER] * 7 + [PIPER], {0: "Ninja_unique_2"}, homes)
    res = {}
    for v in (0, 1):
        R.put({v: O, SHOOTER: west(O)})
        for _ in range(8):
            if R.pl(v)["hp"] * 2 < R.pl(v)["mx"]: break
            R.shot([v])
        R.teleport({SHOOTER: R.homes[SHOOTER]}); R.step()
        n0 = R.stat(0)[0][2]; R.fill_super(v); R.step({v: CS.act(CS.SUPER, 0.0, 0.5)}, 1)
        h0 = R.pl(v)["hp"]; R.wait(50); res[v] = (R.pl(v)["hp"] - h0, R.stat(0)[0][2] - n0, R.pl(v)["mx"], h0)
    print("   Invisiheal: carrier (gain, heals, max, hp) %s, control %s" % (res[0], res[1]), flush=True)
    if res[0][3] * 2 >= res[0][2] or res[1][3] * 2 >= res[1][2]: return ["not below half hp before the super: %s %s" % (res[0], res[1])]
    return judge_heal(res[0][0], res[1][0], res[0][2], res[0][1])


def kaze(inst, seed, homes, O):
    # teams of two: Kaze 0 + 5, control 1 + 6; the Bulls 2 and 3 enemies of both
    R = Run(inst, seed, ["Geisha", "Geisha", BULL, BULL] + [SA.FILLER] * 6, {0: "Geisha_unique_2"}, homes, teams=True)
    res = {}
    for v, enemy, mate in ((0, 2, 5), (1, 3, 6)):
        c = (O[0] + STORM_D, O[1])
        R.put({v: O, enemy: c, mate: (c[0], c[1] + 300)})
        f_e, f_m = R.pl(enemy)["ammo"], R.pl(mate)["ammo"]; lo_e, lo_m = f_e, f_m
        R.fill_super(v); R.step({v: CS.act(CS.SUPER, 0.0, STORM_D / KAZE_RANGE)}, 1)
        for _ in range(25):
            R.step(); lo_e = min(lo_e, R.pl(enemy)["ammo"]); lo_m = min(lo_m, R.pl(mate)["ammo"])
        res[v] = (f_e - lo_e, f_e, f_m - lo_m)
    print("   Fan Storm ammo: carrier (drop, full, mate drop) %s, control %s, host %s" % (res[0], res[1], R.stat(0)), flush=True)
    return judge_storm(res[0][0], res[0][1], res[0][2], res[1][0])


def main():
    a = CS.parser(__doc__, add=lambda ap: ap.add_argument("--only", default="", help="scene numbers (comma separated); default all")).parse_args()
    if a.check: return _check()
    spots = SA.find_spots(SA.MAP); homes = CS.home(spots)
    op, ws = spots_of(*grid())
    O, g = far_spot(op, homes, keep=(0, 1, 2, 3, 5, 6, SHOOTER)); W_, g2 = far_spot(ws, homes, keep=(0, 1, SHOOTER))
    O, W_ = centre(*O), centre(*W_)
    print("sp3_check: open spot %s (%.0f u from a parked player), wall spot %s (%.0f u)" % (O, g, W_, g2), flush=True)
    inst, secs = CS.boot("sp3", a.host_args)
    print("sp3_check: host ready in %.0f s" % secs, flush=True)
    fails, s = {}, SEED + a.seed
    scenes = [("Kenji's Nigiri Nemesis: 60 % off the first hit after 5 s untouched", lambda k: kenji(inst, k, homes, O)),
              ("Hank's Take Cover: 20 % less near a wall, nothing in the open", lambda k: hank(inst, k, homes, O, W_)),
              ("Jacky's Counter Crush: 30 % of her loss to every enemy within 4 tiles", lambda k: jacky(inst, k, homes, O)),
              ("Larry's Protect: 30 % of a hit goes to Lawrie", lambda k: larry_share(inst, k, homes, O)),
              ("Larry's Assist: 0.3 bar a Lawrie attack", lambda k: larry_assist(inst, k, homes, O)),
              ("Leon's Smoke Trails: 30 % faster while invisible", lambda k: leon_speed(inst, k, homes, O)),
              ("Leon's Invisiheal: 20 % of max hp a second invisible", lambda k: leon_heal(inst, k, homes, O)),
              ("Kaze's Fan Storm card: 34 % of an enemy's ammo at the storm's start", lambda k: kaze(inst, k, homes, O))]
    try:
        for k, (name, fn) in enumerate(scenes):
            if a.only and str(k + 1) not in a.only.split(","): continue
            try: fails[name] = fn(s + k + 1)
            except Exception as e:   # a broken scene is a failed one; the others still run
                import traceback; traceback.print_exc(); fails[name] = ["%s: %s" % (type(e).__name__, e)]
    finally:
        inst.close()
    CS.report(fails, "sp3_check")


def _check():
    assert judge_shield([400, 1000, 400], [1000, 1000, 1000]) == [] and len(judge_shield([1000, 1000, 1000], [1000] * 3)) == 2
    assert ratio(800, 1000, 0.8) == [] and len(ratio(1000, 1000, 0.8)) == 1 and len(ratio(1, 0, 1.0)) == 1
    assert judge_reflect(1000, [300, 300], 0, [0, 0]) == [] and len(judge_reflect(1000, [0, 0], 0, [0, 0])) == 2
    assert len(judge_reflect(1000, [300, 300], 300, [0, 0])) == 1 and len(judge_reflect(1000, [300], 0, [300])) == 1
    assert judge_share(700, 1000, 300, 0) == [] and len(judge_share(1000, 1000, 0, 0)) == 2
    assert judge_assist(1500, 900, 2) == [] and len(judge_assist(900, 900, 0)) == 1 and len(judge_assist(900, 900, 2)) == 1
    assert judge_heal(2640, 0, 6600, 2) == [] and len(judge_heal(0, 0, 6600, 0)) == 1
    assert judge_storm(1020, 3000, 0, 0) == [] and len(judge_storm(0, 3000, 0, 0)) == 1 and len(judge_storm(1020, 3000, 1020, 0)) == 1
    free, wall = grid(); op, ws = spots_of(free, wall)
    assert op and ws, "no open or wall spot on %s" % SA.MAP
    y, x = ws[0]; assert wall[y - 1, x] and free[y, x]
    y, x = op[0]; assert not wall[y - OPEN_R:y + OPEN_R + 1, x - OPEN_R:x + OPEN_R + 1].any()
    assert OPEN_R * TILE > 450 + TILE   # open: no wall within Take Cover's 1.5 tiles (starfx.c WALL_NEAR)
    from checks import star_check
    assert set(CARDS) <= set(star_check.CARDS), "the sp3 cards are in star_check.CARDS"
    print("sp3_check ok: judging (shield, ratio, reflect, share, assist, heal, storm), %d open / %d wall spots" % (len(op), len(ws)))


if __name__ == "__main__":
    main()
