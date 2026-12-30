"""Live check of Clancy's token stages and star powers (Crab, bsrl-sim #113; superfix_cc.c crab_hit / crab_tick: libg's server-side token
counter is compiled out of the client, its encoder sends 0 tokens). One boot, four battles on super_audit.MAP (storm off,
every native AI off), Clancy (player 0) against Franks (HammerDude: the most HP, so a burst of hits does not knock one out):
battle 1
  1. stage 1 at the start: one main attack fires one bullet (CrabWeapon1); his super, aimed down an empty lane, flies about
     CrabUlti1's range;
  2. misses give no tokens: MISS_N attacks into an empty lane, then one attack still fires one bullet;
  3. stage 2: main attack hits on a Frank up to characters.csv UniquePropertyValue1 (6) tokens, then an attack fires two
     bullets (CrabWeapon2) of CrabWeapon2 / CrabWeapon1 damage, and the super flies further (CrabUlti2's range 25 > 17);
  4. stage 3: hits up to UniquePropertyValue2 (21) tokens, then an attack fires four bullets (CrabWeapon3: two volleys of
     AttackPattern 20), some off the aim line, of CrabWeapon3 / CrabWeapon1 damage, and the super's bullets carry
     CrabUlti3 / CrabUlti1 damage;
battle 2 (a new battle)
  5. stage 1 again: the tokens are per battle;
  6. the super's distance falloff (CrabUltiProjectile DamagePercentStart 50 -> End 100 over 0..750 promille of its travel,
     env.c proj_pct): HP lost per hit by a Frank point blank is at most FALLOFF_MAX x that of one at the far end (two
     stage 1 supers: the far one hits too few times to reach stage 2);
  7. super hits give tokens: the bullets of those two supers that hit (at least UniquePropertyValue1, fewer than
     UniquePropertyValue2), then an attack fires two bullets;
battles 3 and 4 (star powers, starfx.c; Clancy against Franks and one Piper, player PIPER, a brawler his bullets defeat)
  8. Pumping Up (Crab_unique_2, battle 3): at the tick his bullet defeats the Piper his ammo is full (>= AMMO_FULL bars);
  9. Recon (Crab_unique, battle 4): he starts with its Value1 (2) tokens: after UniquePropertyValue1 - Value1 - 1 hits an
     attack still fires one bullet, the attack after it (that hit's token makes UniquePropertyValue1) two;
 10. without Pumping Up (battle 4) his ammo at the tick his bullet defeats the Piper is below AMMO_FULL bars.
python -m checks.clancy_check            python -m checks.clancy_check --check   (no host: the judging rules)"""
import numpy as np
from checks import super_audit as SA
from checks import charge_check as CC
from checks import check_scene as CS
from checks import star_check as SC
from checks.gear_check import card_id as CC_card

TILE = SA.TILE
TGT_D = 1200         # Frank this far ahead for main attack hits (4 tiles; CrabWeapon range 23 -> 2300 u)
MISS_N = 8           # scene 2: attacks into the empty lane (more than the 6 tokens of stage 2)
WATCH = 24           # ticks watched after an attack (a 400 ms volley is 8 ticks, a bullet flies 2300 u in 13)
SUPER_WATCH = 40     # ticks after a super (its 1000 ms of volleys + 2500 u at 3000 u/s)
NEAR_SUPER = 1900    # u: a stage 1 super (CrabUlti1 CastingRange 17 -> 1700 u) flies no further than this
FAR_SUPER = 2000     # u: a stage 2 super (CrabUlti2 CastingRange 25 -> 2500 u; the lane's wall may stop it ~2500) flies past this
DMG_TOL = 0.03       # bullet damage ratios within 3 % of the table's
CLOSE_D, FAR_D = 300, 1450   # scene 7: Frank point blank / at 0.85 of CrabUlti1's 1700 u (past the falloff's 75 %)
ULTI1_RANGE = 1700   # u: CrabUlti1 CastingRange 17 (scene 7's super_dist scale)
FALLOFF_MAX = 0.8    # point-blank damage per hit / far damage per hit (the table: 50 % rising to 100 % by 75 % of the travel)
OFF_AXIS = 3.0       # degrees: a stage 3 bullet this far off the aim line is a diagonal one
NAMES = ["Crab"] + ["HammerDude"] * 9
PIPER = 9            # battles 3 and 4: the Piper (Sniper) a few of his bullets defeat; the Franks stay for the Recon hits
NAMES_STAR = ["Crab"] + ["HammerDude"] * 8 + ["Sniper"]
AMMO_FULL = 2.9      # bars: a reload to full (3 bars) vs about 2 after a shot from full ammo (2000 ms a bar: +0.2 in flight)


def table():
    """the stage thresholds and the per-stage damages from the game tables"""
    from nbpc import diversity as D
    T = SA._tables(); c = T["char"]["Crab"]; s = T["skill"]
    dmg = lambda n: int(s[n]["Damage"])
    return {"t2": int(c["UniquePropertyValue1"]), "t3": int(c["UniquePropertyValue2"]),
            "w": [dmg("CrabWeapon%d" % k) for k in (1, 2, 3)], "u": [dmg("CrabUlti%d" % k) for k in (1, 2, 3)],
            "recon": int(next(r["Value"] for r in D._rows("cards.csv") if r["Name"] == "Crab_unique"))}


def lanes(spots):
    """(spot index, target direction, empty direction): a spot with two clear corridors at a right angle"""
    for k, (_, _, dirs) in enumerate(spots):
        for d in dirs:
            for e in dirs:
                if d[0] * e[0] + d[1] * e[1] == 0: return k, d, e
    raise RuntimeError("no spot with two corridors at a right angle")


def judge_bullets(n, want, dmg=None, want_dmg=None, off=None):
    """bullets one attack fired (n), their damage against the expected (ratios to stage 1), off-axis bullets -> [problems]"""
    bad = []
    if n != want: bad.append(f"{n} bullets (want {want})")
    if dmg is not None and want_dmg is not None and abs(dmg / want_dmg - 1) > DMG_TOL:
        bad.append(f"bullet damage ratio {dmg:.3f} (want {want_dmg:.3f})")
    if off is not None and off < 2: bad.append(f"{off} bullets off the aim line (want 2 diagonal)")
    return bad


def judge_super(travel, far, ratio=None, want_ratio=None):
    """the super's flight (u) for stage 1 (far False) / 2+ (far True), its bullet damage ratio -> [problems]"""
    bad = []
    if far and travel < FAR_SUPER: bad.append(f"super flew {travel:.0f} u (want > {FAR_SUPER}: CrabUlti2's range)")
    if not far and travel > NEAR_SUPER: bad.append(f"super flew {travel:.0f} u (want <= {NEAR_SUPER}: CrabUlti1's range)")
    if ratio is not None and abs(ratio / want_ratio - 1) > DMG_TOL: bad.append(f"super bullet damage ratio {ratio:.3f} (want {want_ratio:.3f})")
    return bad


def judge_ammo(bars, card):
    """Clancy's ammo (bars) at a takedown with / without Pumping Up -> [problems]"""
    if bars is None: return ["the Piper was not defeated"]
    if card: return [] if bars >= AMMO_FULL else [f"{bars:.2f} bars (want full: >= {AMMO_FULL})"]
    return [] if bars < AMMO_FULL else [f"{bars:.2f} bars (want < {AMMO_FULL}: no reload)"]


def judge_falloff(close, far):
    """HP per hit point blank / far -> [problems]"""
    if close <= 0 or far <= 0: return [f"no hits measured (close {close:.0f}, far {far:.0f})"]
    return [] if close <= FALLOFF_MAX * far else [f"point blank {close:.0f} per hit vs far {far:.0f} (want <= {FALLOFF_MAX:.0%})"]


class Run(CC.Run):
    def bullets(self, acts, watch, kind):
        """step with acts once (1 tick), then watch 1-tick steps -> {proj id: (damage, (x, y) last seen, dist max)} of Clancy's
        projectiles named kind, and the hits / damage he dealt"""
        st0 = SA.parse_state(self.inst.state_bytes()); seen0 = {int(p[0]) for p in st0["pj"]} if st0 else set()
        r = self.step(acts, 1); x0, y0 = r.pl[0].x, r.pl[0].y; out = {}; hits = dealt = 0
        for n in range(watch):
            hits += r.pl[0].hits; dealt += r.pl[0].damage_dealt
            st = SA.parse_state(self.inst.state_bytes())
            for p in st["pj"]:
                pid = int(p[0])
                if pid in seen0 or SA.data_name(int(p[1])) != kind: continue
                d = float(np.hypot(p[3] - x0, p[4] - y0)); o = out.get(pid)
                out[pid] = (max(int(p[9]), o[0] if o else 0), (int(p[3]), int(p[4])), max(d, o[2] if o else 0))
            if n < watch - 1: r = self.step(ticks=1)
        self.last = r; self.x0, self.y0 = x0, y0
        return out, hits, dealt

    def attack(self, aim):
        return self.bullets({0: CS.act(CS.ATTACK, aim, 1.0)}, WATCH, "CrabProjectile")

    def super(self, aim, sd=1.0):
        self.inst.setup(super_fill=[0]); self.step(ticks=1)
        return self.bullets({0: CS.act(CS.SUPER, aim, sd)}, SUPER_WATCH, "CrabUltiProjectile")

    def reload_full(self):
        """wait until Clancy's ammo is full"""
        for _ in range(120):
            r = self.step()
            if r.pl[0].ammo >= 2990: return r
        return r

    def kill(self, aim, vi):
        """main attacks from full ammo on player vi until it is defeated -> Clancy's ammo (bars) at that tick (None: alive)"""
        for _ in range(12):
            self.reload_full(); r = self.step({0: CS.act(CS.ATTACK, aim, 1.0)}, 1)
            for _ in range(WATCH):
                if r.pl[vi].hp <= 0 or not r.pl[vi].alive: return r.pl[0].ammo / 1000
                r = self.step(ticks=1)
        return None

    def reload(self):
        """wait until Clancy has a full bar of ammo"""
        for _ in range(60):
            r = self.step()
            if r.pl[0].ammo >= 1000: return r
        return r


def off_axis(out, x0, y0, aim):
    """bullets whose flight is more than OFF_AXIS degrees off the aim"""
    n = 0
    for _, (x, y), d in out.values():
        if d < 150: continue
        a = np.degrees(np.arctan2(y - y0, x - x0)); n += abs((a - aim + 180) % 360 - 180) > OFF_AXIS
    return n


class Lanes:
    """Clancy's spot k (lanes), the Frank's direction d and the empty lane's e, their aims, the Frank's spot, everyone's home
    (Clancy and spot k's owner swapped)"""
    def __init__(self, spots):
        self.k, self.d, self.e = lanes(spots)
        self.sx, self.sy, _ = spots[self.k]; self.aim_t = CS.aim_of(*self.d); self.aim_e = CS.aim_of(*self.e)
        self.tgt = (self.sx + self.d[0] * TGT_D, self.sy + self.d[1] * TGT_D)
        self.park = CS.home(spots); self.park[0], self.park[self.k] = self.park[self.k], self.park[0]

    def at(self, dist):
        """dist ahead of Clancy toward the Frank"""
        return (self.sx + self.d[0] * dist, self.sy + self.d[1] * dist)


def say(*x): print("clancy_check:", *x, flush=True)


def battle(inst, seed, G, names=NAMES, star=None):
    """a new battle (seed added to the base), everyone home; star: Clancy's star power card, checked equipped -> the runner"""
    dv = CS.div(names)
    if star: dv["star"] = {0: CC_card(star)}
    R = CS.battle(inst, 93800000 + seed, dv, Run); R.place(G.park)
    if star:
        s = SC.snap(inst.resp, 0)
        if not (s["valid"] == 1 and s["card"] == CC_card(star) and s["kind"] != 0): raise RuntimeError(f"{star} not equipped: {s}")
    return R


def hit_until(R, G, want, got, vi=9):
    """main attacks on the Frank vi until Clancy's hits reach want (healed when below half) -> hits"""
    for _ in range(80):
        if got >= want: break
        r = R.reload()
        if r.pl[vi].hp < r.pl[vi].max_hp // 2: R.place({0: (G.sx, G.sy), vi: G.tgt})
        _, h, _ = R.attack(G.aim_t); got += h
    return got


def _best(out, i):
    """the largest field i of the bullets (0 damage, 2 distance flown); 0 with none"""
    return max((v[i] for v in out.values()), default=0)


def stage1(R, G, fails):
    """battle 1, scenes 1-2: one bullet, the short super, misses give no tokens -> (hits so far, stage 1 bullet damage, stage 1
    super bullet damage)"""
    out, h, _ = R.attack(G.aim_t); hits = h; d1 = max(v[0] for v in out.values()) if out else 0
    say(f"stage 1: {len(out)} bullets, damage {d1}, hits {h}")
    fails["stage 1: one bullet"] = judge_bullets(len(out), 1)
    R.reload(); sup, sh, _ = R.super(G.aim_e); trav1 = _best(sup, 2); u1 = _best(sup, 0)
    say(f"stage 1 super (empty lane): {len(sup)} bullets, flew {trav1:.0f} u, damage {u1}, hits {sh}")
    fails["stage 1: super at CrabUlti1's range"] = judge_super(trav1, False) + ([] if sup else ["no super bullets"])
    for _ in range(MISS_N): R.reload(); _, h, _ = R.attack(G.aim_e); hits += h
    R.reload(); out, h, _ = R.attack(G.aim_t); hits += h
    say(f"after {MISS_N} misses: {len(out)} bullets, hits so far {hits}")
    fails["misses give no tokens"] = judge_bullets(len(out), 1)
    return hits, d1, u1


def stage2(R, G, T, fails, hits, d1):
    """battle 1, scene 3: hits up to T["t2"], then two bullets and a longer super -> hits so far"""
    hits = hit_until(R, G, T["t2"], hits); R.place({0: (G.sx, G.sy), 9: G.tgt}); R.reload()
    out, h, _ = R.attack(G.aim_t); hits += h; d2 = max(v[0] for v in out.values()) if out else 0
    R.reload(); sup, _, _ = R.super(G.aim_e); trav2 = _best(sup, 2)
    say(f"stage 2 ({hits} hits): {len(out)} bullets, damage {d2}; super flew {trav2:.0f} u")
    fails["stage 2: two bullets, more damage"] = judge_bullets(len(out), 2, d2 / max(1, d1), T["w"][1] / T["w"][0])
    fails["stage 2: super reaches further"] = judge_super(trav2, True)
    return hits


def stage3(R, G, T, fails, hits, d1, u1):
    """battle 1, scene 4: hits up to T["t3"], then four bullets (two off the aim line) and a stronger super"""
    hits = hit_until(R, G, T["t3"], hits); R.place({0: (G.sx, G.sy), 9: G.tgt}); R.reload()
    out, h, _ = R.attack(G.aim_t); hits += h; d3 = max(v[0] for v in out.values()) if out else 0; off = off_axis(out, R.x0, R.y0, G.aim_t)
    R.reload(); sup, _, _ = R.super(G.aim_e); trav3 = _best(sup, 2); u3 = _best(sup, 0)
    say(f"stage 3 ({hits} hits): {len(out)} bullets ({off} off the aim line), damage {d3}; super flew {trav3:.0f} u, damage {u3}")
    fails["stage 3: four bullets, more damage"] = judge_bullets(len(out), 4, d3 / max(1, d1), T["w"][2] / T["w"][0], off)
    fails["stage 3: stronger super"] = judge_super(trav3, True, u3 / max(1, u1), T["u"][2] / T["u"][0])


def new_battle(R, G, T, fails):
    """battle 2, scenes 5-7: stage 1 again, the super's falloff, super hits give tokens"""
    out, h, _ = R.attack(G.aim_t)
    say(f"new battle: {len(out)} bullets")
    fails["new battle: stage 1 again"] = judge_bullets(len(out), 1)
    R.place({0: (G.sx, G.sy), 9: G.at(FAR_D)}); R.reload()
    sup, sh, sdl = R.super(G.aim_t, FAR_D / ULTI1_RANGE); far = sdl / max(1, sh)
    say(f"super on a Frank at {FAR_D} u: {sh} hits, {sdl} HP ({far:.0f} per hit)")
    R.place({0: (G.sx, G.sy), 9: G.at(CLOSE_D)}); R.reload()
    _, ch_, cdl = R.super(G.aim_t, CLOSE_D / ULTI1_RANGE); close = cdl / max(1, ch_)
    say(f"super point blank ({CLOSE_D} u): {ch_} hits, {cdl} HP ({close:.0f} per hit)")
    fails["super falloff: weaker point blank"] = judge_falloff(close, far)
    R.place({0: (G.sx, G.sy), 9: G.tgt}); R.reload(); out, h, _ = R.attack(G.aim_t)
    say(f"after {sh + ch_} super hits (+{h} of this attack): {len(out)} bullets")
    fails["super hits give tokens"] = ([] if T["t2"] <= sh + ch_ < T["t3"] else [f"{sh + ch_} super hits: the scene is void"]) + judge_bullets(len(out), 2)


def pumping(R, G, fails):
    """battle 3, scene 8: Pumping Up: full ammo at the takedown"""
    R.place({0: (G.sx, G.sy), PIPER: G.tgt})
    am = R.kill(G.aim_t, PIPER)
    say(f"Pumping Up: ammo {am} bars at the takedown")
    fails["Pumping Up: full ammo on a takedown"] = judge_ammo(am, True)


def recon(R, G, T, fails):
    """battle 4, scenes 9-10: Recon's start tokens, then a takedown without Pumping Up"""
    R.place({0: (G.sx, G.sy), 8: G.tgt}); v = T["recon"]
    out, h, _ = R.attack(G.aim_t); hits = h; n0 = len(out)
    hits = hit_until(R, G, T["t2"] - v - 1, hits, 8); h1 = hits; R.reload(); out, h, _ = R.attack(G.aim_t); hits += h; n1 = len(out)
    R.reload(); out, h, _ = R.attack(G.aim_t); n2 = len(out)
    say(f"Recon: {n0} bullet(s) at the start, {n1} after {h1} hits, {n2} after {hits} hits")
    fails["Recon: starts with tokens"] = judge_bullets(n0, 1) + judge_bullets(n1, 1) + judge_bullets(n2, 2) + \
        ([] if hits == T["t2"] - v else [f"{hits} hits (want {T['t2'] - v}): the scene is void"])
    R.place({0: (G.sx, G.sy), 8: G.park[8], PIPER: G.tgt}); am = R.kill(G.aim_t, PIPER)
    say(f"no Pumping Up: ammo {am} bars at the takedown")
    fails["no Pumping Up: no reload on a takedown"] = judge_ammo(am, False)


def main():
    a = CS.parser(__doc__).parse_args()
    if a.check: return _check()
    T = table(); spots = SA.find_spots(SA.MAP)
    inst, secs = CS.boot("clancy", a.host_args)
    print("clancy_check: host ready in %.0f s; stages at %d / %d tokens" % (secs, T["t2"], T["t3"]), flush=True)
    fails = {}
    try:
        G = Lanes(spots)
        R = battle(inst, a.seed + 0, G); R.place({0: (G.sx, G.sy), 9: G.tgt})
        hits, d1, u1 = stage1(R, G, fails)
        hits = stage2(R, G, T, fails, hits, d1)
        stage3(R, G, T, fails, hits, d1, u1)
        R = battle(inst, a.seed + 1, G); R.place({0: (G.sx, G.sy), 9: G.tgt})
        new_battle(R, G, T, fails)
        pumping(battle(inst, a.seed + 2, G, NAMES_STAR, "Crab_unique_2"), G, fails)
        recon(battle(inst, a.seed + 3, G, NAMES_STAR, "Crab_unique"), G, T, fails)
    finally:
        inst.close()
    CS.report(fails, "clancy_check")


def _check():
    T = table()
    assert T["t2"] == 6 and T["t3"] == 21 and T["w"] == [700, 750, 800] and T["u"] == [600, 600, 700] and T["recon"] == 2, T
    assert CC_card("Crab_unique") == 23000772 and CC_card("Crab_unique_2") == 23000773   # starfx.c CARD_START_TOKENS / RELOAD_KILL
    assert judge_ammo(3.0, True) == [] and len(judge_ammo(2.1, True)) == 1 and judge_ammo(2.1, False) == [] and len(judge_ammo(3.0, False)) == 1
    assert len(judge_ammo(None, True)) == 1
    assert judge_bullets(1, 1) == [] and len(judge_bullets(1, 2)) == 1
    assert judge_bullets(2, 2, 1500 / 1400, 750 / 700) == [] and len(judge_bullets(2, 2, 1.0, 750 / 700)) == 1
    assert judge_bullets(4, 4, 1600 / 1400, 800 / 700, 2) == [] and len(judge_bullets(4, 4, 1600 / 1400, 800 / 700, 0)) == 1
    assert judge_super(1700, False) == [] and len(judge_super(2500, False)) == 1
    assert judge_super(2450, True, 1400 / 1200, 700 / 600) == [] and len(judge_super(1700, True, 1.0, 700 / 600)) == 2
    assert judge_falloff(700, 1200) == [] and len(judge_falloff(1200, 1200)) == 1 and len(judge_falloff(0, 1200)) == 1
    sp = [(0, 0, [(1, 0), (-1, 0)]), (0, 0, [(0, 1), (1, 0)])]
    assert lanes(sp) == (1, (0, 1), (1, 0))
    out = {1: (0, (1000, 0), 1000.0), 2: (0, (1000, 0), 1000.0), 3: (0, (980, 120), 990.0), 4: (0, (980, -120), 990.0)}
    assert off_axis(out, 0, 0, 0.0) == 2
    assert NEAR_SUPER < FAR_SUPER and TGT_D < 2300 and FAR_D > 0.75 * 1700 and FAR_D < 1700 and SA.CORR * TILE > FAR_SUPER
    print("clancy_check ok: table numbers, card ids, judging (bullets, super, falloff, takedown ammo), lane pick, off-axis count")


if __name__ == "__main__":
    main()
