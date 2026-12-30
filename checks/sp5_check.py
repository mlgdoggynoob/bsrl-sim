"""Live check of five star powers the host re-implements in round sp5 (engine/native/loader/starfx.c; env.c env_wall_near,
charge_end; superfix_moves.c superfix_split_partner). One boot, one battle a scene on super_audit.MAP (storm off, every
native AI off), the brawler under test (player 0) in the open band along the map's top edge (tile row 2, as nani_check),
the other players on find_spots spots far below. Each card is compared with the same brawler without it (a control
battle, or the carrier's own uncharged shot), and the change with the card's Value columns / table rows:
  1. Rosa's Thorny Gloves (Rosa_unique_2, damage_buff_super 30): a punch volley during her super does 1 + V1 % of the one
     before it; without the card the same;
  2. Mr. P's Handle With Care (SpawnerDude_unique, explosion_damage_increase 4000 / 40): a suitcase thrown after V1 ms
     does V2 % more explosion damage (the targets past the first one); one thrown straight after it, no more;
  3. R-T's Recording (Splitter_unique_2, reduce_all_damage_splitter 20): split, the head and the legs take 1 - V1 % of the
     control's damage from the same Piper shot; before the split the same;
  4. Ollie's Kick, Push (Skater_unique, wall_speed; status SkaterStarPowerSpeedBoost 20): along a wall he walks 1 + 20 %
     as far as the control, in the open as far;
  5. Ollie's Renegade (Skater_unique_2, consumable_shield_charge 3000 / 80): a Piper shot just after his dash costs the
     control's damage less the decayed shield (V1 x the ticks left / V2), a shot V2 ticks later the control's.
Ollie runs before R-T: an R-T battle's split speed (superfix_moves.c g_ss, kept by character pointer and id) can still be
live for player 0's next brawler after a reset, and it adds to a move with the host's own speed (Kick, Push's).
python -m checks.sp5_check            python -m checks.sp5_check --check   (no host: the judging rules)
NB_STAR_FX=0 python -m checks.sp5_check   (the host effects off: every carrier scene fails, the controls pass)"""
import numpy as np
from checks import super_audit as SA
from checks import check_scene as CS

TILE = SA.TILE
SEED = 95500000
START = (3.5 * TILE, 2.5 * TILE)   # tile (3, 2) of the open band along the top edge (rows 0-5, row 2 has no wall)
FAR_Y = 2400                       # everyone else on find_spots spots below this
TOL = 0.05                         # a damage / distance ratio within this of its number
WALL_PCT = 20                      # status SkaterStarPowerSpeedBoost SpeedBoostPercent
PIPER_D = 1500                     # the Piper shooter this far from her target, in line along the band
WALK = 30                          # ticks of a walk (Kick, Push)
WALL_OFF = 0.75                    # Ollie walks this far into the row below the wall (225 u off it: no contact, within WALL_NEAR)


def table(csv, name):
    from nbpc import diversity as D
    return next(r for r in D._rows(csv) if r.get("Name") == name)


def values(card):
    r = table("cards.csv", card)
    return [int(r[k]) if r[k] not in ("", None) else 0 for k in ("Value", "Value2", "Value3")]


def ratio_bad(name, got, base, want, tol=TOL):
    """[problem] unless got / base is within tol of want (base > 0)"""
    if base <= 0: return [f"{name}: the base did nothing ({base}): void"]
    r = got / base
    return [] if abs(r - want) <= tol else [f"{name}: {got} / {base} = {r:.3f} (want {want:.3f})"]


def judge_rosa(before, during, pct):
    """1: the volley's loss before / during the super, the card's % (0 = control) -> [problems]"""
    return ratio_bad("punches during the super", during, before, 1 + pct / 100)


def judge_mrp(charged, plain, direct, pct):
    """2: the targets' total loss of the charged throw, of the plain one, the direct hit's part -> [problems]"""
    expl = plain - direct
    if expl <= 0: return [f"the plain throw's explosion did nothing (total {plain}, direct {direct}): void"]
    want = plain + expl * pct / 100
    return [] if abs(charged - want) <= TOL * want else [f"charged throw {charged}, plain {plain} (explosion {expl}): want {want:.0f}"]


def judge_split(car, ctl, pct):
    """4: {part: loss} of carrier and control (unsplit, head, legs), the card's % -> [problems]"""
    bad = ratio_bad("unsplit", car["unsplit"], ctl["unsplit"], 1.0)
    for part in ("head", "legs"): bad += ratio_bad(part, car[part], ctl[part], 1 - pct / 100)
    return bad


def judge_wall(car, ctl, pct):
    """5: {"wall": u, "open": u} walked by the carrier / control -> [problems]"""
    return ratio_bad("along the wall", car["wall"], ctl["wall"], 1 + pct / 100, 0.07) + ratio_bad("in the open", car["open"], ctl["open"], 1.0, 0.07)


def judge_renegade(car, ctl, absorb):
    """6: (loss just after the dash, loss later) of carrier / control; the least the shield must take of the first shot
    -> [problems]"""
    bad = [] if ctl[0] > 0 else ["the control's first shot did nothing: void"]
    took = ctl[0] - car[0]
    if took < min(absorb, ctl[0]): bad.append(f"shot after the dash: {car[0]} vs control {ctl[0]} (the shield took {took}, want >= {min(absorb, ctl[0])})")
    return bad + ratio_bad("shot after the shield", car[1], ctl[1], 1.0)


class Run(CS.Scene):
    def loss_watch(self, s, acts, v, ticks):
        """send acts once, then watch player v's hp for ticks -> [(tick, hp)] (the first entry before the act)"""
        r = self.step(ticks=1); tr = [(0, r.pl[v].hp)]
        r = self.step(acts, 1); tr.append((1, r.pl[v].hp))
        for t in range(ticks): r = self.step(ticks=1); tr.append((t + 2, r.pl[v].hp))
        return tr

    def shot(self, s, v, watch=24, kind=CS.ATTACK):
        """player s fires at player v -> v's hp loss (lowest hp over watch ticks)"""
        r = self.step(ticks=1); aim = CS.aim_of(r.pl[v].x - r.pl[s].x, r.pl[v].y - r.pl[s].y)
        tr = self.loss_watch(s, {s: CS.act(kind, aim)}, v, watch)
        return tr[0][1] - min(h for _, h in tr)

    def legs(self, owner, head_id):
        """(x, y, hp) of player owner's other living character (R-T's legs), None"""
        st = SA.parse_state(self.inst.state_bytes())
        for c in st["ch"]:
            if int(c[2]) == owner and int(c[0]) != head_id and int(c[6]) > 0: return int(c[3]), int(c[4]), int(c[6])
        return None


def far_home(spots, n=CS.PLAYERS):
    far = [s for s in spots if s[1] > FAR_Y]
    at = [s[:2] for s in far] + [(x + 2 * TILE * d[0][0], y + 2 * TILE * d[0][1]) for x, y, d in far]
    if len(at) < n - 1: raise RuntimeError(f"only {len(far)} spots below y {FAR_Y}")
    pos = {i + 1: at[i] for i in range(n - 1)}; pos[0] = START
    return pos


def at(dx, dy=0.0):
    return (START[0] + dx, START[1] + dy)


def rosa(R, pos):
    p = dict(pos); p[1] = at(300); R.place(p); R.step(ticks=10)
    before = R.shot(0, 1)
    R.place(p); R.cast(0, 0.0, 0.0); R.step(ticks=2)
    during = R.shot(0, 1)
    return before, during


def mrp(R, pos, wait):
    p = dict(pos); p.update({1: at(600), 2: at(1300), 3: at(1600), 4: at(1900)})
    R.place(p); R.step(ticks=wait)
    out = []
    for _ in range(2):
        r = R.place(p); hp0 = {k: int(r.pl[k].hp) for k in range(1, 5)}   # copied: the response is reused
        lows = dict(hp0)
        R.step({0: CS.act(CS.ATTACK, 0.0, 1.0)}, 1)
        for _ in range(40):
            r = R.step(ticks=1)
            for k in lows: lows[k] = min(lows[k], r.pl[k].hp)
        out.append({k: hp0[k] - lows[k] for k in lows})
    return out


def rt(R, pos):
    """-> {unsplit, head, legs}: a Piper (player 1) shot's loss on each"""
    out = {}
    p = dict(pos); p[1] = at(PIPER_D); R.place(p); R.step(ticks=10)
    out["unsplit"] = R.shot(1, 0)
    R.place(p); R.cast(0, 0.0, 0.0); R.step(ticks=4)
    head_id = int(SA.parse_state(R.inst.state_bytes())["pl"][0][3])
    for _ in range(10): R.step({0: CS.act(CS.NONE, 0.0, 0, CS.DIRS[(0, 1)])}, 2)   # the head walks south, off the legs' row
    r = R.step(ticks=2); lg = R.legs(0, head_id)
    if lg is None: return None
    R.teleport({1: (r.pl[0].x + PIPER_D, r.pl[0].y)}); R.step(ticks=4)
    out["head"] = R.shot(1, 0)
    R.teleport({1: (lg[0] + PIPER_D, lg[1])}); R.step(ticks=30)
    st0 = R.legs(0, head_id)
    r = R.step(ticks=1); aim = CS.aim_of(lg[0] - r.pl[1].x, lg[1] - r.pl[1].y)
    R.step({1: CS.act(CS.ATTACK, aim)}, 1); low = st0[2] if st0 else 0
    for _ in range(24):
        R.step(ticks=1); l2 = R.legs(0, head_id)
        if l2: low = min(low, l2[2])
    out["legs"] = (st0[2] - low) if st0 else 0
    return out


def wall_rows(tiles):
    """(a wall run's walk row, x0, x1, an open row, x0, x1): a row below 6+ wall tiles whose own and next row are clear, and
    a row with no wall in it or the rows beside it over 8+ tiles"""
    from state2 import _WALL_ROWS
    wall = np.isin(tiles - 27000000, _WALL_ROWS) & (tiles >= 27000000)
    H, W = wall.shape; walk = opn = None
    for y in range(1, H - 2):
        if walk is None:
            run = 0
            for x in range(W):
                ok = wall[y - 1, x] and not wall[y, x] and not wall[y + 1, x]
                run = run + 1 if ok else 0
                if run >= 8: walk = (y, x - run + 2, x); break
        if opn is None and y < H - 3:
            run = 0
            for x in range(1, W - 1):
                ok = not wall[y - 1:y + 2, x - 1:x + 2].any()
                run = run + 1 if ok else 0
                if run >= 10: opn = (y, x - run + 2, x - 1); break
    return walk, opn


def ollie_walk(R, pos, rows):
    out = {}
    for name, (y, x0, x1) in zip(("wall", "open"), rows):
        p = dict(pos); p[0] = ((x0 + 0.5) * TILE, (y + WALL_OFF) * TILE); r = R.place(p); R.step(ticks=4)
        r = R.step(ticks=1); x_0 = r.pl[0].x
        for _ in range(WALK): r = R.step({0: CS.act(CS.NONE, 0.0, 0, CS.DIRS[(1, 0)])}, 1)
        out[name] = r.pl[0].x - x_0
    return out


def renegade(R, pos, v):
    p = dict(pos); R.place(p); R.step(ticks=10)
    R.cast(0, 0.0, 1.0)
    for _ in range(20): R.step(ticks=1)
    r = R.step(ticks=1); t_shot = 21
    R.teleport({1: (r.pl[0].x + PIPER_D, r.pl[0].y)}); R.step(ticks=1)
    first = R.shot(1, 0)
    R.step(ticks=v[1] + 20)
    r = R.place({0: (r.pl[0].x, r.pl[0].y), 1: (r.pl[0].x + PIPER_D, r.pl[0].y)}); R.step(ticks=4)
    later = R.shot(1, 0)
    return (first, later), t_shot


def main():
    a = CS.parser(__doc__).parse_args()
    if a.check: return _check()
    from checks.gear_check import card_id
    spots = SA.find_spots(SA.MAP); pos = far_home(spots)
    v_rosa, v_mrp, v_rt, v_ren = values("Rosa_unique_2"), values("SpawnerDude_unique"), values("Splitter_unique_2"), values("Skater_unique_2")
    direct = 2 * int(table("skills.csv", "SpawnerDudeWeapon")["Damage"])   # the suitcase's direct hit at power 11 (x 2)
    inst, secs = CS.boot("sp5", a.host_args)
    print("sp5_check: host ready in %.0f s" % secs, flush=True)
    fails = {}

    def bt(k, names, card=None):
        dv = CS.div(names + [SA.FILLER] * (CS.PLAYERS - len(names)))
        if card: dv["star"] = {0: card_id(card)}
        return CS.battle(inst, SEED + k + a.seed, dv, Run)
    import os
    only = os.environ.get("SP5_ONLY", "")   # debugging: run only the scenes whose block name is in it (rosa,mrp,ollie,rt)
    want = lambda k: not only or k in only.split(",")
    try:
        if want("rosa"):
            for card, k in ((None, 0), ("Rosa_unique_2", 1)):
                b, d = rosa(bt(k, ["Rosa"], card), pos); pct = v_rosa[0] if card else 0
                print(f"sp5_check: Rosa {card or 'control'}: volley {b} before her super, {d} during", flush=True)
                fails[f"Thorny Gloves ({card or 'control'}): punches during the super"] = judge_rosa(b, d, pct)
        if want("mrp"):
            ch, pl = mrp(bt(2, ["SpawnerDude"], "SpawnerDude_unique"), pos, v_mrp[0] // 50 + 10)
            print(f"sp5_check: Mr. P charged throw {ch}, plain throw {pl} (direct hit {direct})", flush=True)
            fails["Handle With Care: the charged explosion"] = judge_mrp(sum(ch.values()), sum(pl.values()), direct, v_mrp[1])
        if want("ollie"):
            R = bt(7, ["Skater"]); walk, opn = wall_rows(R.tiles())
            print(f"sp5_check: Ollie rows: by the wall {walk}, open {opn}", flush=True)
            if walk and opn:
                wc = ollie_walk(R, pos, (walk, opn)); wk = ollie_walk(bt(8, ["Skater"], "Skater_unique"), pos, (walk, opn))
                print(f"sp5_check: Ollie walked control {wc}, Kick, Push {wk}", flush=True)
                fails["Kick, Push: faster along a wall"] = judge_wall(wk, wc, WALL_PCT)
            else: fails["Kick, Push: faster along a wall"] = ["no wall run / open row on the map: void"]
            rc, _ = renegade(bt(9, ["Skater", "Sniper"]), pos, v_ren)
            rk, t = renegade(bt(10, ["Skater", "Sniper"], "Skater_unique_2"), pos, v_ren)
            print(f"sp5_check: Ollie shots (after the dash, later) control {rc}, Renegade {rk}", flush=True)
            fails["Renegade: the decaying shield after the dash"] = judge_renegade(rk, rc, RENEGADE_LEFT)
        if want("rt"):
            res = {}
            for card, k in ((None, 5), ("Splitter_unique_2", 6)):
                res[card] = rt(bt(k, ["Splitter", "Sniper"], card), pos)
                print(f"sp5_check: R-T {card or 'control'}: {res[card]}", flush=True)
            fails["Recording: head and legs while split"] = judge_split(res["Splitter_unique_2"], res[None], v_rt[0]) if all(res.values()) else ["no legs found: void"]
    finally:
        inst.close()
    CS.report(fails, "sp5_check")


RENEGADE_LEFT = 1500   # the least the shield takes of the first shot: about 20 ticks after the dash's end it holds 3000 x 60 / 80


def _check():
    assert judge_rosa(3000, 3900, 30) == [] and len(judge_rosa(3000, 3000, 30)) == 1 and judge_rosa(3000, 3000, 0) == []
    assert len(judge_rosa(0, 0, 0)) == 1
    assert judge_mrp(1520 + 3 * 2128, 1520 + 3 * 1520, 1520, 40) == [] and len(judge_mrp(6080, 6080, 1520, 40)) == 1
    ok = {"unsplit": 1000, "head": 800, "legs": 800}; base = {"unsplit": 1000, "head": 1000, "legs": 1000}
    assert judge_split(ok, base, 20) == [] and len(judge_split(base, base, 20)) == 2
    assert judge_wall({"wall": 600, "open": 500}, {"wall": 500, "open": 500}, 20) == [] and len(judge_wall({"wall": 500, "open": 500}, {"wall": 500, "open": 500}, 20)) == 1
    assert judge_renegade((0, 2000), (1800, 2000), 1500) == [] and len(judge_renegade((1800, 2000), (1800, 2000), 1500)) == 1
    t = np.full((8, 20), 27000000); t[2, 2:14] = 27000001   # tiles.csv row 1: a wall
    walk, opn = wall_rows(t)
    assert walk[0] == 3 and opn is not None and opn[0] != 3
    print("sp5_check ok: judging (Thorny Gloves, Handle With Care, Recording, Kick, Push, Renegade), wall rows")


if __name__ == "__main__":
    main()
