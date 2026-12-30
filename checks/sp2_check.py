"""Live check of the sp2 star powers (Darryl, El Primo, Emz, Fang, Gale, Grom; engine/native/loader/starfx.c, its sp2 part).
One boot, one small scripted battle per card on star_check's map (Survival642, storm off, native AI off, spawn protection off,
no teams), on star_check's open runs (gear_check.layout) with its battle runner (star_check.Bat). Each carrier of a card is
compared with a control of the same brawler without it, given the same treatment (the card's numbers are cards.csv Values
and the StatusEffect rows of status_effects_logic.csv):
  BarrelBot_unique     Steel Hoops     a Piper shot right after Darryl's roll costs (1 - ShieldPercent %) of the control's
  BarrelBot_unique_2   Rolling Reload  the ammo Darryl regains in RR_TICKS ticks from his super is twice the control's
  Luchador_unique      El Fuego        an enemy El Primo's super hits burns: (DurationTicks / TriggerRate) x Damage x 2
                                       (power 11) more hp lost after the hit than the control's victim
  Luchador_unique_2    Meteor Rush     El Primo walks (1 + SpeedBoostPercent %) as far as the control after his super
  Mummy_unique         Bad Karma       the k-th hit (from 0) of one spray on one target costs (1 + k x Value %) of the control's k-th
  KickerDude_unique    Fresh Kicks     an enemy brawler Fang's super defeats gives his super back (Value % of it); the control's
                                       stays spent
  KickerDude_unique_2  Divine Soles    the first Piper shot costs the control's less min(Value2 % of max hp [?], Value3 % of it)
  Blower_unique_2      Freezing Snow   a target Gale's snowballs hit walks (speed - SpeedReduceAbsolute) / speed as far as the control's
  CrossBomber_unique   Foot Patrol     Grom walks (1 + SpeedBoostPercent %) as far with his super full as with it empty; the control the same
  CrossBomber_unique_2 X-Factor        a shrapnel hit XF_D u from the burst costs more than the control's, at most (1 + Value %)
--off runs the same scenes on a host with NB_STAR_FX=0 (the host effects off, as before sp2) and wants no change at all:
the measure that each card was missing.
python -m checks.sp2_check            python -m checks.sp2_check --off            python -m checks.sp2_check --check   (no host: the judging rules)"""
import os, numpy as np
from checks import check_scene as CS
from checks import star_check as SC
from checks.star_check import Bat, Lab, PIPER, SLOT

T = 1                 # ticks per step in the watches
TOL = 0.06            # relative: whole-unit hits and positions, a tick of regeneration
SPEED_TOL = 0.08      # relative: walks quantise to the tick ends
RR_TICKS = 30         # Rolling Reload: ticks of reload watched from the super (Darryl's bar: RechargeTime 1800 = 36 ticks)
WALK = 16             # ticks walked (Meteor Rush, Foot Patrol)
SLOW_WALK = 7         # ticks walked right after a snowball hit (BlowerStarPowerAttackProjectileSlow lasts 10)
BURN_WATCH = 100      # ticks a burnt target is watched (LuchadorFire: 80)
XF_D = 900            # u from the burst to the X-Factor target (the shrapnel flies 1000)
KARMA_WATCH = 40      # ticks one spray is watched



def table(csv, name):
    from nbpc import diversity as D
    return next(r for r in D._rows(csv) if r.get("Name") == name)


def card_v(name, k=1):
    return int(table("cards.csv", name)["Value" if k == 1 else "Value%d" % k] or 0)


def status(card):
    """the card's StatusEffect row (status_effects_logic.csv)"""
    return table("status_effects_logic.csv", table("cards.csv", card)["StatusEffect"])


def sint(r, k):
    return int(r.get(k) or 0)


# ------------------------------------------------------------ judging (no host)
def judge_ratio(got, base, want, tol, off, what):
    """got / base against want (off: against 1) -> [problems]"""
    w = 1.0 if off else want
    ok, txt = SC.ratio_ok(float(got), float(base), w, tol)
    return [] if ok else ["%s: %s" % (what, txt)]


def judge_burn(extra_c, extra_k, want, off):
    """El Fuego: the carrier's victim's hp lost after the hit beyond the control's"""
    w = 0 if off else want
    return [] if abs((extra_c - extra_k) - w) <= TOL * max(want, 1) else ["burn %d - %d = %d (want %d)" % (extra_c, extra_k, extra_c - extra_k, w)]


def judge_karma(hc, hk, pct, off):
    """Bad Karma: per-hit losses of one spray (carrier hc, control hk, in order) -> [problems]"""
    n = min(len(hc), len(hk))
    if n < 2: return ["only %d / %d hits" % (len(hc), len(hk))]
    bad = []
    for k in range(n):
        w = 1.0 if off else 1 + k * pct / 100
        if hk[k] <= 0 or abs(hc[k] / hk[k] - w) > TOL * w: bad.append("hit %d: %d / %d (want x%.2f)" % (k, hc[k], hk[k], w))
    return bad


def judge_kicks(sc_c, mx_c, sc_k, dead_c, dead_k, pct, off):
    """Fresh Kicks: the super charge after the kill (carrier, control) -> [problems]"""
    bad = [] if dead_c and dead_k else ["the victims were not both defeated (%s, %s)" % (dead_c, dead_k)]
    want = 0 if off else mx_c * pct // 100
    if abs(sc_c - want) > 0.05 * mx_c: bad.append("carrier's super %d of %d after the kill (want %d)" % (sc_c, mx_c, want))
    if sc_k > 0.05 * mx_c: bad.append("control's super %d after the kill (want 0)" % sc_k)
    return bad


def judge_soles(lc, lk, mx, v2, v3, off):
    """Divine Soles: the first hit's loss (carrier lc, control lk) -> [problems]"""
    want = lk if off else lk - min(mx * v2 // 100, lk * v3 // 100)
    return [] if abs(lc - want) <= TOL * lk + 2 else ["first hit %d, control %d (want %d)" % (lc, lk, want)]


def judge_xf(dc, dk, pct, off):
    """X-Factor: the shrapnel hit's loss (carrier dc, control dk) -> [problems]"""
    if dk <= 0: return ["the control's target took no shrapnel"]
    q = dc / dk
    if off: return [] if abs(q - 1) <= TOL else ["%d / %d = %.3f (want 1)" % (dc, dk, q)]
    lo, hi = 1 + 0.5 * pct * XF_D / 1000 / 100, 1 + pct / 100 + TOL   # a hit XF_D u out: at least half the ramp's share
    return [] if lo <= q <= hi else ["%d / %d = %.3f (want %.2f .. %.2f)" % (dc, dk, q, lo, hi)]


# ------------------------------------------------------------ scene helpers
def walk(bt, p, d, ticks):
    """p walks along move_dir d for ticks (1-tick steps) -> the path length"""
    s = bt.S(p); pts = [(s["x"], s["y"])]
    for _ in range(ticks): bt.step({p: (d, 0, 0.0, 0.0)}, k=T); s = bt.S(p); pts.append((s["x"], s["y"]))
    bt.step({p: (-1, 0, 0.0, 0.0)}, k=T)
    return float(np.hypot(*np.diff(np.array(pts), axis=0).T).sum())


def cast(bt, p, aim, dist, wait):
    bt.inst.setup(super_fill=[p]); bt.step(k=1)
    bt.step({p: (-1, 2, aim, dist)}, k=1)
    for _ in range(wait): bt.step(k=1)


def watch_hp(bt, v, ticks):
    """v's hp each tick for ticks -> [hp]"""
    out = []
    for _ in range(ticks): bt.step(k=1); out.append(bt.S(v)["hp"])
    return out


def losses(hp0, hps):
    """the hp drops of a watch, in order"""
    out, h = [], hp0
    for x in hps:
        if x < h: out.append(h - x)
        h = x
    return out


def shot_on(bt, v, xy, d=600):
    """Piper (SLOT) d u left of v at xy hits it once -> v's hp loss"""
    bt.put(v, xy); bt.put(SLOT, (xy[0] - d, xy[1])); bt.reload((SLOT,), 200)
    hp0 = bt.S(v)["hp"]; bt.step({SLOT: (-1, 1, 0.0, 0.0)}); bt.settle((v,), {v: hp0})
    return hp0 - bt.S(v)["hp"]


# ------------------------------------------------------------ scenes: each -> (name, [problems])
def steel_hoops(L, off):
    name = "BarrelBot_unique"; st = status(name); pct = sint(st, "ShieldPercent")
    bt = Bat(L, ["BarrelBot", "BarrelBot"], {0: name}); L.equip_ok(bt, 0, name); loss = {}
    for p, xy in ((0, L.opens[0]), (1, L.opens[1])):
        bt.put(p, xy); cast(bt, p, 180.0, 1.0, 22)   # the roll west along the run (7 tiles), then still
        loss[p] = shot_on(bt, p, xy)   # back on the run's end (the teleport heals; the status stays)
    print("sp2_check: Steel Hoops: Piper shot after the roll %d, control %d (ShieldPercent %d)" % (loss[0], loss[1], pct), flush=True)
    return judge_ratio(loss[0], loss[1], 1 - pct / 100, TOL, off, "shot after the roll")


def rolling_reload(L, off):
    name = "BarrelBot_unique_2"
    bt = Bat(L, ["BarrelBot", "BarrelBot"], {0: name}); L.equip_ok(bt, 0, name); gain = {}
    for p, xy in ((0, L.opens[0]), (1, L.opens[1])):
        bt.put(p, xy)
        for _ in range(3): bt.step({p: (-1, 1, 270.0, 0.0)}); [bt.step() for _ in range(3)]
        a0 = bt.S(p)["ammo"]; cast(bt, p, 180.0, 1.0, RR_TICKS - 1); gain[p] = bt.S(p)["ammo"] - a0
    print("sp2_check: Rolling Reload: ammo regained in %d ticks from the super %d, control %d (Value %d ticks)" % (RR_TICKS, gain[0], gain[1], card_v(name)), flush=True)
    return judge_ratio(gain[0], gain[1], 2.0, 0.1, off, "ammo regained")


def el_fuego(L, off):
    name = "Luchador_unique"; st = status(name)
    want = sint(st, "DurationTicks") // sint(st, "TriggerRate") * sint(st, "Damage") * 2
    bt = Bat(L, ["Luchador", "Luchador", PIPER, PIPER], {0: name}); L.equip_ok(bt, 0, name); extra = {}
    for p, v, xy in ((0, 2, L.opens[0]), (1, 3, L.opens[1])):
        bt.put(v, (xy[0] - 600, xy[1])); bt.put(p, xy); hp0 = bt.S(v)["hp"]
        cast(bt, p, 180.0, 600 / 2700, 0)   # LuchadorUlti CastingRange 27 = 2700 u: onto the victim
        ls = losses(hp0, watch_hp(bt, v, BURN_WATCH)); extra[p] = sum(ls[1:])
        print("sp2_check: El Fuego: player %d's victim lost %s" % (p, ls), flush=True)
    print("sp2_check: El Fuego: burn %d, control %d (want %d more)" % (extra[0], extra[1], want), flush=True)
    return judge_burn(extra[0], extra[1], want, off)


def meteor_rush(L, off):
    name = "Luchador_unique_2"; pct = sint(status(name), "SpeedBoostPercent")
    bt = Bat(L, ["Luchador", "Luchador"], {0: name}); L.equip_ok(bt, 0, name); w = {}
    for p, xy in ((0, L.opens[0]), (1, L.opens[1])):
        bt.put(p, xy); cast(bt, p, 180.0, 0.3, 16); w[p] = walk(bt, p, 0, WALK)   # a short jump west, then walk east
    print("sp2_check: Meteor Rush: walked %.0f after the super, control %.0f (+%d %%)" % (w[0], w[1], pct), flush=True)
    return judge_ratio(w[0], w[1], 1 + pct / 100, SPEED_TOL, off, "walk after the super")


def bad_karma(L, off):
    name = "Mummy_unique"; pct = card_v(name)
    bt = Bat(L, ["Mummy", "Mummy", PIPER, PIPER], {0: name}); L.equip_ok(bt, 0, name); hs = {}
    for p, v, xy in ((0, 2, L.opens[0]), (1, 3, L.opens[1])):
        bt.put(v, (xy[0] - 500, xy[1])); bt.put(p, xy); hp0 = bt.S(v)["hp"]
        bt.step({p: (-1, 1, 180.0, 0.0)}, k=1); hs[p] = losses(hp0, watch_hp(bt, v, KARMA_WATCH))
    print("sp2_check: Bad Karma: one spray's hits %s, control %s (Value %d %%)" % (hs[0], hs[1], pct), flush=True)
    return judge_karma(hs[0], hs[1], pct, off)


def fresh_kicks(L, off):
    name = "KickerDude_unique"; pct = card_v(name); out = {}
    for p in (0, 1):   # a battle each: the carrier (player 0 with the card), the control
        bt = Bat(L, ["KickerDude", PIPER], {0: name} if p == 0 else {}, seed=7 + p)
        if p == 0: L.equip_ok(bt, 0, name)
        SC.kill_setup(bt, 0, 1, L.opens[0])
        cast(bt, 0, 0.0, 1.0, 30)
        r = bt.inst.resp; out[p] = (int(r.pl[0].super_charge), int(r.pl[0].super_max), not bt.S(1)["alive"])
    print("sp2_check: Fresh Kicks: super after the kill %d of %d (victim out %s), control %d (victim out %s)" % (out[0][0], out[0][1], out[0][2], out[1][0], out[1][2]), flush=True)
    return judge_kicks(out[0][0], out[0][1], out[1][0], out[0][2], out[1][2], pct, off)


def divine_soles(L, off):
    name = "KickerDude_unique_2"; v2, v3 = card_v(name, 2), card_v(name, 3)
    bt = Bat(L, ["KickerDude", "KickerDude"], {0: name}); L.equip_ok(bt, 0, name)
    lc, lk = shot_on(bt, 0, L.opens[0]), shot_on(bt, 1, L.opens[1]); mx = bt.S(0)["max_hp"]
    print("sp2_check: Divine Soles: first shot %d, control %d (max hp %d, Values %s)" % (lc, lk, mx, (card_v(name), v2, v3)), flush=True)
    return judge_soles(lc, lk, mx, v2, v3, off)


def freezing_snow(L, off):
    name = "Blower_unique_2"; st = status(name); red = sint(st, "SpeedReduceAbsolute")
    bt = Bat(L, ["Blower", "Blower", PIPER, PIPER], {0: name}); L.equip_ok(bt, 0, name); w = {}
    for p, v, xy in ((0, 2, L.opens[0]), (1, 3, L.opens[1])):
        bt.put(p, (xy[0] - 2000, xy[1])); bt.put(v, (xy[0] - 1400, xy[1])); hp0 = bt.S(v)["hp"]
        bt.step({p: (-1, 1, 0.0, 0.0)}, k=1)
        for _ in range(20):
            bt.step(k=1)
            if bt.S(v)["hp"] < hp0: break
        w[p] = walk(bt, v, 0, SLOW_WALK)   # away from Gale, east
    base = w[1] / SLOW_WALK * 20   # the control target's speed (u/s)
    print("sp2_check: Freezing Snow: target walked %.0f after the hit, control's %.0f (speed %.0f, -%d)" % (w[0], w[1], base, red), flush=True)
    return judge_ratio(w[0], w[1], (base - red) / base if base > red else 0.0, 0.15, off, "target's walk")


def foot_patrol(L, off):
    name = "CrossBomber_unique"; pct = sint(status(name), "SpeedBoostPercent")
    bt = Bat(L, ["CrossBomber", "CrossBomber"], {0: name}); L.equip_ok(bt, 0, name); q = {}
    for p, xy in ((0, L.opens[0]), (1, L.opens[1])):
        bt.put(p, xy); e = walk(bt, p, 8, WALK)
        bt.put(p, xy); bt.inst.setup(super_fill=[p]); bt.step(k=2); f = walk(bt, p, 8, WALK); q[p] = (f, e)
    print("sp2_check: Foot Patrol: walked %.0f with the super full, %.0f empty; control %.0f / %.0f (+%d %%)" % (q[0] + q[1] + (pct,)), flush=True)
    return judge_ratio(q[0][0], q[0][1], 1 + pct / 100, SPEED_TOL, off, "carrier full / empty") + judge_ratio(q[1][0], q[1][1], 1.0, SPEED_TOL, False, "control full / empty")


def x_factor(L, off):
    name = "CrossBomber_unique_2"; pct = card_v(name)
    bt = Bat(L, ["CrossBomber", "CrossBomber", PIPER, PIPER], {0: name}); L.equip_ok(bt, 0, name); d = {}
    for p, v, xy in ((0, 2, L.opens[0]), (1, 3, L.opens[1])):
        bt.put(p, xy); bt.put(v, (xy[0] - 600 - XF_D, xy[1])); hp0 = bt.S(v)["hp"]
        bt.step({p: (-1, 1, 180.0, 600 / 2300)}, k=1)   # CrossBomberWeapon CastingRange 23 = 2300 u: the burst 600 u west
        ls = losses(hp0, watch_hp(bt, v, 40)); d[p] = ls[0] if ls else 0
        print("sp2_check: X-Factor: player %d's target lost %s" % (p, ls), flush=True)
    print("sp2_check: X-Factor: shrapnel hit %d u out %d, control %d (Value %d %%)" % (XF_D, d[0], d[1], pct), flush=True)
    return judge_xf(d[0], d[1], pct, off)


SCENES = [("Steel Hoops", steel_hoops), ("Rolling Reload", rolling_reload), ("El Fuego", el_fuego), ("Meteor Rush", meteor_rush),
          ("Bad Karma", bad_karma), ("Fresh Kicks", fresh_kicks), ("Divine Soles", divine_soles), ("Freezing Snow", freezing_snow),
          ("Foot Patrol", foot_patrol), ("X-Factor", x_factor)]
CARDS = ["BarrelBot_unique", "BarrelBot_unique_2", "Luchador_unique", "Luchador_unique_2", "Mummy_unique", "KickerDude_unique",
         "KickerDude_unique_2", "Blower_unique_2", "CrossBomber_unique", "CrossBomber_unique_2"]


def main():
    ap = CS.parser(__doc__, add=lambda ap: (ap.add_argument("--off", action="store_true", help="host effects off (NB_STAR_FX=0): want no change"),
                                            ap.add_argument("--only", default="", help="scenes (comma separated names) to run")))
    a = ap.parse_args()
    if a.check: return _check()
    if a.off: os.environ["NB_STAR_FX"] = "0"
    from nbpc import proto as P, diversity as D
    from checks import gear_check
    _, opens = gear_check.layout()
    want = set(a.only.split(",")) if a.only else None
    inst, secs = CS.boot("sp2", a.host_args)
    print("sp2_check: host ready in %.0f s%s" % (secs, " (NB_STAR_FX=0)" if a.off else ""), flush=True)
    L = Lab(inst, P, D, opens, set(CARDS)); fails = {}
    try:
        for k, f in SCENES:
            if want and k not in want: continue
            try: fails[k] = f(L, a.off)
            except Exception as e: fails[k] = ["error: %r" % e]
    finally:
        inst.close()
    if L.fails: fails["cards reached their players"] = L.fails
    CS.report(fails, "sp2_check" + (" --off" if a.off else ""))


def _check():
    assert judge_ratio(750, 1000, 0.75, TOL, False, "x") == [] and judge_ratio(1000, 1000, 0.75, TOL, True, "x") == []
    assert len(judge_ratio(1000, 1000, 0.75, TOL, False, "x")) == 1 and len(judge_ratio(1, 0, 1.0, TOL, False, "x")) == 1
    assert judge_burn(1800, 0, 1800, False) == [] and len(judge_burn(0, 0, 1800, False)) == 1 and judge_burn(0, 0, 1800, True) == []
    assert judge_karma([1000, 1250, 1500], [1000, 1000, 1000], 25, False) == [] and len(judge_karma([1000, 1000], [1000, 1000], 25, False)) == 1
    assert judge_karma([1000, 1000], [1000, 1000], 25, True) == [] and len(judge_karma([1000], [1000], 25, False)) == 1
    assert judge_kicks(4000, 4000, 0, True, True, 100, False) == [] and len(judge_kicks(0, 4000, 0, True, True, 100, False)) == 1
    assert judge_kicks(0, 4000, 0, True, True, 100, True) == [] and len(judge_kicks(4000, 4000, 0, False, True, 100, False)) == 1
    assert judge_soles(500, 1000, 5000, 10, 90, False) == [] and judge_soles(100, 1000, 20000, 10, 90, False) == []
    assert len(judge_soles(1000, 1000, 5000, 10, 90, False)) == 1 and judge_soles(1000, 1000, 5000, 10, 90, True) == []
    assert judge_xf(1300, 1000, 35, False) == [] and len(judge_xf(1000, 1000, 35, False)) == 1 and judge_xf(1000, 1000, 35, True) == []
    assert losses(100, [100, 90, 90, 70, 75, 60]) == [10, 20, 15]
    assert len(SCENES) == len(CARDS) == 10
    try:
        st = status("BarrelBot_unique")
        assert sint(st, "ShieldPercent") == 25 and sint(status("Luchador_unique"), "TriggerRate") == 20 and card_v("KickerDude_unique_2", 3) == 90
        print("sp2_check ok: judging, card rows")
    except Exception as e:   # no game tables
        print("sp2_check ok: judging (card rows skipped: %r)" % e)


if __name__ == "__main__":
    main()
