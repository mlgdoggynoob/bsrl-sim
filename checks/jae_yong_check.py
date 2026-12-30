"""Live check of Jae-Yong's mode swap (Alternator, bsrl-sim #113; engine/native/loader/superfix_cc.c jae_tick). One boot,
one battle on super_audit.MAP (storm off, every native AI off, teams of two: 0+5, 1+6, ...): Jae-Yong (player 0), Shelly
fillers, Jae-Yong on a spot with a clear corridor both ways along one direction:
  1. he starts in Work mode: his shot is AlternatorSpeedProjectile and takes WORK_DMG off an enemy;
  2. his first super (AlternatorUltiHeal) heals a hurt teammate within its Radius by BURST_HEAL, and swaps him to Party mode
     without refilling his ammo (he cast it with his shots spent);
  3. in Party mode his shot is AlternatorHealProjectile and takes PARTY_DMG off an enemy;
  4. the Party shot pierces a hurt teammate in its path and heals it by SHOT_HEAL (AlternatorProjectileHeal);
  5. his second super (AlternatorUltiSpeed) heals nobody, speeds him up (+30 % for 2 s) and swaps him back to Work mode;
  6. a Work shot's slipstream (AlternatorProjectileSpeedTrail, +20 %) speeds him up while he walks along it.
python -m checks.jae_yong_check            python -m checks.jae_yong_check --check   (no host: the judging rules)"""
import numpy as np
from checks import super_audit as SA
from checks import check_scene as CS

WORK_DMG = 1500       # AlternatorWeaponSpeed Damage 750 x2 (power 11)
PARTY_DMG = 1700      # AlternatorWeaponHeal Damage 850 x2
BURST_HEAL = 1500     # status AlternatorHealAura Healing 750 x2 (ScaleWithUpgrades)
SHOT_HEAL = 1300      # status AlternatorProjectileHeal Healing 650 x2 (the table's value; 750 only in newer patch notes)
TOL = 0.1             # an HP change within 10 % of its number (Work and Party damage differ by 13 %)
BURST_MIN = 0.18      # the speed burst (+30 %): a walk at least 18 % faster than his plain walk (a step of slack)
TRAIL_MIN = 0.1       # the slipstream (+20 %): at least 10 % faster
AMMO_SLACK = 600      # scene 2: his ammo may grow this much while the swap is watched (14 ticks of reload, 1000 per 30)
NO_HEAL = 300         # scene 5: the teammate gains less than this (no heal burst)
SHOT_D = 900          # the enemy this far ahead (CastingRange 25 -> 2500)
MATE_D = 450          # scene 4: the hurt teammate this far ahead, on the shot's path
NEAR_D = 600          # scenes 2, 5: the hurt teammate this far ahead of him (the auras' Radius 1250)
BAND = 9              # the lane: tiles 0..8 from a find_spots spot along a corridor direction, 3 tiles wide, free of track
HALF = 1200           # the lane's origin this far along from the spot (its middle): scenes stay within +-HALF of it
WALK = 10             # steps of 2 ticks per walk (1 s, under the speed burst's 40 ticks)
HURT_VOLLEYS, HURT_SETTLE = 8, 6   # the Shelly's volleys at the teammate, ticks after each
NAMES = ["Alternator"] + [SA.FILLER] * 9
MATE, EN, SH = 5, 2, 3   # Jae-Yong's teammate, the enemy, the Shelly that hurts the teammate (an enemy of it)
WORK, PARTY = "AlternatorSpeedProjectile", "AlternatorHealProjectile"
SEED = 93600700


def near(v, want): return abs(v - want) <= TOL * want


def judge_shot(kinds, loss, want_kind, want_dmg):
    """scenes 1, 3, 5: projectile names of his shot, the enemy's HP loss -> [problems]"""
    bad = []
    if kinds != {want_kind}: bad.append(f"shot {sorted(kinds)} (want {want_kind})")
    if not near(loss, want_dmg): bad.append(f"the enemy lost {loss} HP (want {want_dmg})")
    return bad


def judge_heal(gain, want):
    return [] if near(gain, want) else [f"the teammate gained {gain} HP (want {want})"]


def judge_ammo(before, after):
    """scene 2: his ammo (x1000) at the cast and once swapped: the swap keeps it (no refill, only the reload)"""
    return [] if after <= before + AMMO_SLACK else [f"ammo {before} -> {after} at the swap (refilled)"]


def lane(spots, trk):
    """(origin (x, y), direction) of the first find_spots spot direction whose BAND tiles ahead, 3 tiles wide, hold no
    PayloadTrack tile (trk: the map's track mask [y, x]); the origin is HALF along from the spot"""
    H, W = trk.shape
    for x, y, dirs in spots:
        cx, cy = int(x // SA.TILE), int(y // SA.TILE)
        for dx, dy in dirs:
            band = [(cx + dx * s - dy * w, cy + dy * s + dx * w) for s in range(BAND) for w in (-1, 0, 1)]
            if all(0 <= tx < W and 0 <= ty < H and not trk[ty, tx] for tx, ty in band):
                return (x + dx * HALF, y + dy * HALF), (dx, dy)
    raise RuntimeError("no lane free of PayloadTrack")


def judge_faster(v, v0, need, what):
    return [] if v >= v0 * (1 + need) else [f"{what}: {v:.0f} u/s, not {100 * need:.0f} % faster than {v0:.0f}"]


class Run(CS.Scene):
    """check_scene.Scene with his shots' projectile names, HP gains, walks and reloads"""
    def projs(self, i):
        st = SA.parse_state(self.inst.state_bytes())
        return {} if st is None else {int(p[0]): SA.data_name(int(p[1])) for p in st["pj"] if int(p[2]) == i}

    def shot(self, aim, en, n=12):
        """his main attack at aim -> (projectile names, HP player en lost over n ticks)"""
        r = self.step(ticks=1); hp0 = int(r.pl[en].hp); seen = {}
        self.step({0: CS.act(CS.ATTACK, aim, 1.0)}, 1); low = hp0
        for _ in range(n // 2):
            r = self.step(); seen.update(self.projs(0)); low = min(low, int(r.pl[en].hp))
        return set(seen.values()), hp0 - low

    def gain(self, i, acts, n=12):
        """acts on the first step, then n ticks -> the HP player i gained (sum of rises)"""
        r = self.step(ticks=1); h = int(r.pl[i].hp); g = 0
        self.step(acts, 1)
        for _ in range(n // 2):
            r = self.step(); v = int(r.pl[i].hp); g += max(0, v - h); h = v
        return g

    def walk(self, d, steps=WALK):
        """walk along move_dir d for steps x 2 ticks -> his speed (u/s)"""
        r = self.step(); x0, y0, t0 = r.pl[0].x, r.pl[0].y, r.tick
        for _ in range(steps): r = self.step({0: (d, CS.NONE, 0.0, 0.0)})
        return float(np.hypot(r.pl[0].x - x0, r.pl[0].y - y0)) * 20.0 / max(1, r.tick - t0)

    def reload(self):
        for _ in range(40):
            r = self.step()
            if r.pl[0].ammo >= 2990: break
        return r

    def hurt(self, i, sh, aim, below, r):
        """player sh shoots player i at aim until its HP is below `below` -> the last response"""
        for _ in range(HURT_VOLLEYS):
            if r.pl[i].hp < below: break
            self.step({sh: CS.act(CS.ATTACK, aim)}, 1)
            for _ in range(HURT_SETTLE // 2): r = self.step()
        return r


def main():
    a = CS.args(__doc__)
    if a.check: return _check()
    spots = SA.find_spots(SA.MAP)
    inst, dt = CS.boot("jae", a.host_args)
    print("jae_yong_check: host ready in %.0f s" % dt, flush=True)
    fails = {}
    try:
        CS.new_battle(inst, SEED + a.seed, NAMES)
        R = Run(inst); R.step(ticks=CS.SETTLE)
        (cx, cy), (dx, dy) = lane(spots, SA._track_map(SA.MAP))
        home = CS.home(spots); home[0] = (cx, cy)
        at = lambda d: (cx + dx * d, cy + dy * d)   # d within +-HALF
        fwd = CS.aim_of(dx, dy); back = (fwd + 180) % 360; dfwd = CS.dir_of(dx, dy)
        R.place(home)

        def hurt_mate(p):
            r = R.place({MATE: p, SH: (p[0] - dx * 300, p[1] - dy * 300)})
            R.hurt(MATE, SH, fwd, r.pl[MATE].max_hp - 3000, r)
            R.place({SH: home[SH]})

        # 0. his plain walk (the reference of scenes 5 and 6)
        R.place({0: at(-1000)}); v0 = R.walk(dfwd)
        print(f"jae_yong_check: plain walk {v0:.0f} u/s", flush=True)

        # 1. Work mode at the start
        R.place({0: at(-600), EN: at(-600 + SHOT_D)}); R.reload()
        kinds, loss = R.shot(fwd, EN)
        print(f"jae_yong_check: first shot {sorted(kinds)}, enemy lost {loss}", flush=True)
        fails["starts in Work mode"] = judge_shot(kinds, loss, WORK, WORK_DMG)
        R.place({EN: home[EN]})

        # 2. the first super: heal burst on a hurt teammate, Party mode, ammo kept
        R.place({0: at(-600)}); hurt_mate(at(-600 + NEAR_D))
        for _ in range(3): R.step({0: CS.act(CS.ATTACK, (fwd + 90) % 360, 1.0)}, 1); R.step(ticks=6)   # his shots spent (aimed aside)
        r = R.fill_super(0); am0 = int(r.pl[0].ammo)
        g = R.gain(MATE, {0: CS.act(CS.SUPER, back)}); r = R.step(ticks=2); am1 = int(r.pl[0].ammo)
        print(f"jae_yong_check: first super: teammate gained {g}, ammo {am0} -> {am1}", flush=True)
        fails["first super: heal burst, ammo kept"] = judge_heal(g, BURST_HEAL) + judge_ammo(am0, am1)

        # 3. Party mode: the heal shot's damage
        R.place({MATE: home[MATE], EN: at(-600 + SHOT_D)}); R.reload()
        kinds, loss = R.shot(fwd, EN)
        print(f"jae_yong_check: shot after the first super {sorted(kinds)}, enemy lost {loss}", flush=True)
        fails["Party mode after the first super"] = judge_shot(kinds, loss, PARTY, PARTY_DMG)

        # 4. the Party shot heals a hurt teammate it pierces
        hurt_mate(at(-600 + MATE_D)); R.place({EN: at(-600 + SHOT_D)}); R.reload()
        g = R.gain(MATE, {0: CS.act(CS.ATTACK, fwd, 1.0)})
        print(f"jae_yong_check: Party shot through a hurt teammate: it gained {g}", flush=True)
        fails["Party shot heals a teammate it pierces"] = judge_heal(g, SHOT_HEAL)
        R.place({EN: home[EN]})

        # 5. the second super: no heal, a speed burst, Work mode again
        R.place({0: at(-1000)}); hurt_mate(at(-1000 + NEAR_D)); R.reload()
        R.fill_super(0)
        g = R.gain(MATE, {0: CS.act(CS.SUPER, back)}); v = R.walk(dfwd)
        R.place({MATE: home[MATE], 0: at(-600), EN: at(-600 + SHOT_D)}); R.reload()
        kinds, loss = R.shot(fwd, EN)
        print(f"jae_yong_check: second super: teammate gained {g}, walk {v:.0f} u/s (plain {v0:.0f}); next shot {sorted(kinds)}, "
              f"enemy lost {loss}", flush=True)
        fails["second super: speed burst, back to Work mode"] = ([f"the teammate gained {g} HP (no heal burst)"] if g >= NO_HEAL else []) + \
            judge_faster(v, v0, BURST_MIN, "his walk after the super") + judge_shot(kinds, loss, WORK, WORK_DMG)
        R.place({EN: home[EN]})

        # 6. the slipstream of a Work shot
        R.place({0: at(-1000)}); R.reload(); R.step({0: CS.act(CS.ATTACK, fwd, 1.0)}, 1); v = R.walk(dfwd)
        print(f"jae_yong_check: walk along his Work shot's trail {v:.0f} u/s (plain {v0:.0f})", flush=True)
        fails["Work shot slipstream"] = judge_faster(v, v0, TRAIL_MIN, "his walk on the trail")
    finally:
        inst.close()
    CS.report(fails, "jae_yong_check")


def _check():
    assert judge_shot({WORK}, 1500, WORK, WORK_DMG) == [] and judge_shot({PARTY}, 1690, PARTY, PARTY_DMG) == []
    assert len(judge_shot({WORK}, 1500, PARTY, PARTY_DMG)) == 2   # Work where Party was due fails both rules
    assert len(judge_shot(set(), 0, WORK, WORK_DMG)) == 2 and len(judge_shot({WORK, PARTY}, 1500, WORK, WORK_DMG)) == 1
    assert judge_heal(1500, BURST_HEAL) == [] and len(judge_heal(0, BURST_HEAL)) == 1 and len(judge_heal(1300, BURST_HEAL)) == 1
    assert judge_ammo(0, 0) == [] and judge_ammo(1165, 1627) == [] and len(judge_ammo(1165, 3000)) == 1
    assert judge_faster(1000, 770, BURST_MIN, "x") == [] and len(judge_faster(780, 770, BURST_MIN, "x")) == 1
    assert judge_faster(900, 770, TRAIL_MIN, "x") == [] and len(judge_faster(800, 770, TRAIL_MIN, "x")) == 1
    assert abs(WORK_DMG - PARTY_DMG) > TOL * PARTY_DMG   # the damage alone tells the modes apart
    assert NEAR_D < 1250 and MATE_D < SHOT_D < 2500 and WALK * 2 + 14 < 40   # scene 5's walk inside the 40-tick burst
    assert 1000 <= HALF and -600 + SHOT_D <= HALF and (BAND - 1) * SA.TILE >= 2 * HALF   # every spot used is on the band
    trk = np.zeros((20, 20), bool); trk[7, :] = True                   # a track row at y 7
    assert lane([(4 * SA.TILE + 150, 4 * SA.TILE + 150, [(0, 1), (1, 0)])], trk) == ((4 * SA.TILE + 150 + HALF, 4 * SA.TILE + 150), (1, 0))
    try: lane([(150, 2250, [(1, 0)])], trk); raise AssertionError("a lane on the track")
    except RuntimeError: pass
    assert MATE % 5 == 0 and EN % 5 and SH % 5 and (SH - MATE) % 5   # the teammate on his team (0+5), the enemy and the Shelly not
    print("jae_yong_check ok: judging (shot, heal, ammo, speed), scene distances, teams, lane pick")


if __name__ == "__main__":
    main()
