"""Host check of the status labels NbeResp.st_* (engine/native/loader/env.c status_publish) and of hyp_left, gad_cd, gad_charges:
each effect is made to happen in a real battle and the response is read on every tick.

    python -m checks.status_label_check            # one boot, about 2 minutes after it
    python -m checks.status_label_check --check    # the judging alone (no host)

A label must be on while the effect works and off when it ends, judged by what the brawler does, not by the label's source:
  stun       Frank's super on a target that wants to walk: on = it stands, st_left counts 1 a tick, off = it walks
  slow       Spike's super: the measured walk against st_speed percent of its own; back at 100 later
  fast       Max's super: the same
  silence    Cordelius's gadget: the target's super is refused while on and goes off after
  shield     Rosa's super, Hank's gadget, a hypercharge, Hank's gadget under his hypercharge: Piper's shot against the one before it
  immune     Lou's gadget and the spawn protection: Piper's shot takes nothing
  asleep     Sandy's gadget reads as a stun; cc immune: Kenji hidden in his super (rooted and immune as well)
  fear       Glowy's super
  hypercharge  hyp_left counts 1 a tick, the walk is hyp_speed_pct faster until it is 0
  gadget     gad_cd counts 1 a tick; a press during it does nothing, one at 0 works
  battle     one battle of the game's own AI: the flags agree with the numbers in every response, none on a dead player"""
import math, sys
import numpy as np
from checks import check_scene as CS
from checks.check_scene import act, ATTACK, SUPER, GADGET, HYPER, STAND

SEED = 93650000
V = 9                          # the target (ShotgunGirl)
NAMES1 = ["Sniper", "HammerDude", "Cactus", "Duelist", "Speedy", "Rosa", "IceDude", "FishTank", "Sandstorm", "ShotgunGirl"]
GADGETS1 = {3: 23000588, 6: 23000326, 7: 23000580, 8: 23000270}   # Duelist_Silence, IceDude_Freeze, FishTank_Shield, Sandstorm_Sleep
NAMES2 = ["Mender", "HammerDude"] + ["ShotgunGirl"] * 7 + ["Samurai"]
FRANK_STUN, SPAWN = 40, 60     # ticks: HammerDudeUltiProjectile StunLengthMS 2000; the test needs at least this much protection left
WALK_TOL = 0.12                # a walk over a few ticks against st_speed (path start, rounding)
DMG_TOL = 0.03                 # a shot against st_shield (integer rounding)


def spans(tr, bit):
    """[(first, last)] tick spans in which the bit is on, of a trace [(tick, flags, ...)]"""
    out = []
    for q in tr:
        if q[1] & bit:
            if out and out[-1][1] == q[0] - 1: out[-1][1] = q[0]
            else: out.append([q[0], q[0]])
    return [tuple(s) for s in out]


def judge_count(tr, bit, k, lo, hi, what):
    """the bit is on in one span of lo..hi ticks, column k counts down 1 a tick in it, is 1 in its last tick and 0 outside"""
    s = spans(tr, bit); e = []
    if len(s) != 1: return ["%s: %d spans, not 1: %s" % (what, len(s), s)]
    a, b = s[0]; q = [r[k] for r in tr if a <= r[0] <= b]
    if not lo <= b - a + 1 <= hi: e.append("%s: on for %d ticks, not %d..%d" % (what, b - a + 1, lo, hi))
    if q != list(range(len(q), 0, -1)): e.append("%s: the ticks left do not count down to 1: %s" % (what, q))
    if any(r[k] for r in tr if not a <= r[0] <= b): e.append("%s: ticks left outside the span" % what)
    if b == tr[-1][0]: e.append("%s: still on at the end" % what)
    return e


def judge_ratio(got, want, tol, what):
    return [] if abs(got - want) <= tol else ["%s: measured %.3f, the label says %.3f" % (what, got, want)]


def consistent(r, n, eliminated=()):
    """problems of one response: flags against numbers, for players 0..n-1"""
    from nbpc import proto as P
    e = [] if r.st_valid == 1 else ["st_valid %d" % r.st_valid]
    for i in range(n):
        f, v, s, l, p = r.st_flags[i], r.st_speed[i], r.st_shield[i], r.st_left[i], r.pl[i]
        want = (bool(l > 0), v < 100, v > 100, s > 0)
        if want != tuple(bool(f & b) for b in (P.STF_STUN, P.STF_SLOW, P.STF_FAST, P.STF_SHIELD)) or not 0 <= s <= 100 or v < 0 or (s == 100 and not f & P.STF_IMMUNE):
            e.append("player %d: flags %d speed %d shield %d left %d" % (i, f, v, s, l))
        if (p.hp <= 0 or not p.alive) and (f or v != 100 or s or l): e.append("player %d is down with flags %d" % (i, f))
    return e


class Run(CS.Scene):
    def one(self, v, acts=None):
        """one tick -> (tick, flags, speed, shield, left, x, y, hp) of player v"""
        r = self.r = self.step(acts, 1); p = r.pl[v]; self.bad += consistent(r, CS.PLAYERS)
        return (r.tick, r.st_flags[v], r.st_speed[v], r.st_shield[v], r.st_left[v], p.x, p.y, p.hp)

    def watch(self, v, n, acts=None, until=0):
        """up to n ticks; until = a bit: stops with the first tick that has it"""
        out = []
        for _ in range(n):
            out.append(self.one(v, acts))
            if until and out[-1][1] & until: break
        return out

    def pair(self, s, v, d):
        """shooter s and target v d units apart on a clear lane, the rest at home -> (aim s to v, move_dir away from s)"""
        x, y = self.spots[self.k][:2]; a, b = self.d; home = [q for i, q in enumerate(self.spots) if i != self.k]
        pos = dict(zip([i for i in range(CS.PLAYERS) if i not in (s, v)], [q[:2] for q in home])); pos[s] = (x, y); pos[v] = (x + a * d, y + b * d)
        self.r = self.place(pos); return CS.aim_of(a, b), CS.dir_of(a, b)

    def shot(self, s, v, aim, n=14):
        """damage one Piper shot of s does to v, with v's lowest / highest shield label while it flew"""
        h = self.r.pl[v].hp; t = [self.one(v, {s: act(ATTACK, aim)})] + self.watch(v, n); low = [q for q in t if q[7] < h]
        k = t.index(low[0]) if low else len(t) - 1
        return h - t[-1][7], t[max(0, k - 1)][3], t[max(0, k - 1)][1]


def walked(tr, i, j):
    return math.hypot(tr[j][5] - tr[i][5], tr[j][6] - tr[i][6]) / (tr[j][0] - tr[i][0])


def scenes(inst, seed):
    from checks import super_audit as SA
    from nbpc import proto as P
    rng = lambda b: SA.expected(b)["range"]; fails, bad = {}, []; spots = SA.find_spots(); free = SA.track_spots(spots, 1500); lane = CS.lane([(*q[:2], free.get(i, [])) for i, q in enumerate(spots)])
    def new(names, k, **kw):
        CS.new_battle(inst, seed + k, names, teams=False, hyper=list(range(10)), **kw); R = Run(inst); R.bad, R.spots, R.k, R.d = bad, spots, *lane; R.r = inst.resp; return R
    R = new(NAMES1, 0, gadget=[GADGETS1.get(i, 0) for i in range(10)]); assert not inst.resp.div_err, "a card was rejected"
    # spawn protection: no unprotect here
    f0 = inst.resp.st_flags[V]; x, y = spots[lane[0]][:2]; a, b = lane[1]
    inst.setup(positions={0: (x, y), V: (x + a * 1500, y + b * 1500)}, ai_off=list(range(10))); R.watch(V, 6); aim = CS.aim_of(a, b)
    d0, s0, g0 = R.shot(0, V, aim); aim, away = R.pair(0, V, 1500); d1, _, g1 = R.shot(0, V, aim); base = d1
    fails["immune: spawn protection"] = [] if g0 & P.STF_IMMUNE and d0 == 0 and d1 > 0 and not g1 & P.STF_IMMUNE else ["protected: damage %d flags %d (at the reset %d); after: %d, %d" % (d0, g0, f0, d1, g1)]
    # stun
    aim, away = R.pair(1, V, 900); go = {V: (away, 0, 0., 0.)}; ref = walked(R.watch(V, 12, go), 4, 11)
    aim, away = R.pair(1, V, 900); R.cast(1, aim, min(1, 900 / rng("HammerDude"))); t = R.watch(V, 40, None, P.STF_STUN); t += R.watch(V, FRANK_STUN + 20, go)
    e = judge_count(t, P.STF_STUN, 4, FRANK_STUN - 1, FRANK_STUN + 1, "stun"); s = spans(t, P.STF_STUN)
    if s:
        i, j = (next(k for k, q in enumerate(t) if q[0] == z) for z in s[0])
        if t[j][5:7] != t[min(j, i + 8)][5:7]: e.append("it moved while stunned")
        if walked(t, j + 1, j + 8) < .8 * ref: e.append("it does not walk after the stun: %.1f u a tick, before %.1f" % (walked(t, j + 1, j + 8), ref))
    fails["stun: Frank's super"] = e
    # slow
    aim, away = R.pair(2, V, 900); R.cast(2, aim, min(1, 900 / rng("Cactus"))); t = R.watch(V, 60, None, P.STF_SLOW); q = R.watch(V, 12, {V: (away, 0, 0., 0.)}); on = [z for z in q if z[1] & P.STF_SLOW]; late = R.watch(V, 200)
    fails["slow: Spike's super"] = (judge_ratio(walked(on, 2, len(on) - 1) / ref, on[-1][2] / 100, WALK_TOL, "walk") if len(on) > 5 else ["slowed for %d ticks" % len(on)]) + ([] if late[-1][2] == 100 else ["still at %d %%" % late[-1][2]])
    # silence: the target's super is refused, then works
    aim, away = R.pair(3, V, 900); R.fill_super(V); R.one(V, {3: act(GADGET, aim)}); t = R.watch(V, 40, {3: act(ATTACK, aim)}, P.STF_SILENCE); full = R.r.pl[V].super_max
    c1 = [R.one(V, {V: act(SUPER, 0.)}) and R.r.pl[V].super_charge for _ in range(3)]; t += R.watch(V, 40); s = spans(t[-41:], P.STF_SILENCE); R.fill_super(V); R.watch(V, 3, {V: act(SUPER, 0.)}); c2 = R.r.pl[V].super_charge
    fails["silence: Cordelius's gadget"] = [] if t[-41][1] & P.STF_SILENCE and min(c1) == full and not t[-1][1] & P.STF_SILENCE and c2 < full else ["label first %d last %d, super %s of %d while on, %d after" % (t[-41][1], t[-1][1], c1, full, c2)]
    # fast
    aim, away = R.pair(4, V, 1200); w0 = walked(R.watch(4, 12, {4: (away, 0, 0., 0.)}), 4, 11); aim, away = R.pair(4, V, 2400); R.cast(4, 0., .05); t = R.watch(4, 20, None, P.STF_FAST); q = R.watch(4, 12, {4: (away, 0, 0., 0.)}); late = R.watch(4, 110)
    fails["fast: Max's super"] = judge_ratio(walked(q, 4, 11) / w0, q[-1][2] / 100, WALK_TOL, "walk") + ([] if q[-1][1] & P.STF_FAST and late[-1][2] == 100 else ["speed %d then %d" % (q[-1][2], late[-1][2])])
    # shields: Piper's shot with and without
    def shield(v, start, what, lo, hyper=False):
        aim, _ = R.pair(0, v, 1500); R.watch(v, 60); aim, _ = R.pair(0, v, 1500); d0, s0, _ = R.shot(0, v, aim); R.watch(v, 40); aim, _ = R.pair(0, v, 1500)
        if hyper: inst.setup(hyper_fill=[v]); R.one(v); R.one(v, {v: act(HYPER, 0.)})
        if start == SUPER: R.cast(v, 0., 0.)
        elif start: R.one(v, {v: act(start, 0.)})
        d1, s1, g1 = R.shot(0, v, aim); left = R.r.hyp_left[v]; late = R.watch(v, left + 90)
        e = ["no damage before (%d) or a label (%d)" % (d0, s0)] if d0 <= 0 or s0 else judge_ratio(1 - d1 / d0, s1 / 100, DMG_TOL, "shot")
        if s1 < lo: e.append("shield %d %%, expected at least %d" % (s1, lo))
        if s1 == 100 and not g1 & P.STF_IMMUNE: e.append("100 % without the immune flag")
        if late[-1][3]: e.append("still %d %%" % late[-1][3])
        fails[what] = e; print("%s: shot %d -> %d, label %d %%" % (what, d0, d1, s1), flush=True)
    shield(5, SUPER, "shield: Rosa's super", 50); shield(7, GADGET, "shield: Hank's gadget", 40); shield(6, GADGET, "immune: Lou's gadget", 100)
    shield(5, 0, "shield: hypercharge", 5, True); shield(7, GADGET, "shield: Hank's gadget under his hypercharge", 41, True)
    # asleep
    R.pair(0, 8, 1500); R.one(8, {8: act(GADGET, 0.)}); t = R.watch(8, 60); fails["stun: Sandy asleep"] = judge_count(t, P.STF_STUN, 4, 25, 35, "asleep")
    # hypercharge
    R.pair(4, V, 1200); w0 = walked(R.watch(4, 12, {4: (away, 0, 0., 0.)}), 4, 11); R.watch(4, 60); _, away = R.pair(4, V, 2400); inst.setup(hyper_fill=[4]); R.one(4); h = []
    R.one(4, {4: act(HYPER, 0.)}); h.append(R.r.hyp_left[4]); q = []
    for k in range(12): q.append(R.one(4, {4: (away, 0, 0., 0.)})); h.append(R.r.hyp_left[4])
    while R.r.hyp_left[4] and len(h) < 400: z = R.one(4); h.append(R.r.hyp_left[4]); last = z
    e = judge_ratio(walked(q, 4, 11) / w0, 1 + R.r.hyp_speed_pct[4] / 100, WALK_TOL, "walk")
    if h != list(range(h[0], -1, -1)): e.append("hyp_left does not count down 1 a tick: %s" % h[:6])
    if last[2] != 100 or q[-1][2] != 100 + R.r.hyp_speed_pct[4]: e.append("speed label %d, at the end %d" % (q[-1][2], last[2]))
    fails["hypercharge: hyp_left"] = e; print("hypercharge: %d ticks, speed %d %%" % (h[0], q[-1][2]), flush=True)
    # gadget
    R.pair(7, V, 1500);
    while R.r.gad_cd[7]: R.one(7)
    u0 = R.r.gad_used[7]; cd = []; R.one(7, {7: act(GADGET, 0.)}); u1 = R.r.gad_used[7]; cd.append(R.r.gad_cd[7]); R.one(7, {7: act(GADGET, 0.)}); u2 = R.r.gad_used[7]; cd.append(R.r.gad_cd[7])
    while R.r.gad_cd[7] and len(cd) < 1000: R.one(7); cd.append(R.r.gad_cd[7])
    R.one(7, {7: act(GADGET, 0.)}); u3 = R.r.gad_used[7]
    fails["gadget: gad_cd"] = ([] if (u1 - u0, u2 - u0, u3 - u0) == (1, 1, 2) else ["used %s" % [u0, u1, u2, u3]]) + ([] if cd == list(range(cd[0], -1, -1)) and cd[0] > 0 else ["gad_cd does not count down 1 a tick: %s" % cd[:6]])
    print("gadget: cooldown %d ticks, gad_charges %d" % (cd[0], R.r.gad_charges[7]), flush=True)
    # fear, stun immunity
    R = new(NAMES2, 1)
    aim, away = R.pair(0, 5, 900); face = {5: ((away + 8) % 16, ATTACK, aim + 180, 0.)}; R.one(5, face); R.fill_super(0); R.one(5, {0: act(SUPER, aim, min(1, 900 / rng("Mender"))), **face}); t = R.watch(5, 40, face, P.STF_FEAR) + R.watch(5, 60, face); s = spans(t, P.STF_FEAR)
    fails["fear: Glowy's super"] = [] if len(s) == 1 and 35 <= s[0][1] - s[0][0] + 1 <= 45 else ["spans %s" % s]
    # Frank's super lands on Kenji, a tick count after the cast, while he is hidden (cast together it lands after it and stuns him)
    aim, away = R.pair(1, V, 900); R.fill_super(V); R.cast(1, aim, min(1, 900 / rng("HammerDude"))); R.watch(V, 11); t = [R.one(V, {V: act(SUPER, aim + 90, .5)})] + R.watch(V, 100); s = spans(t, P.STF_CC_IMMUNE)
    e = [] if len(s) == 1 and s[0][1] < t[-1][0] else ["spans %s" % s]
    if spans(t, P.STF_STUN): e.append("stunned %s" % spans(t, P.STF_STUN))
    if s and any(not q[1] & P.STF_IMMUNE or q[2] for q in t if s[0][0] <= q[0] < s[0][1]): e.append("not immune or not rooted in it")   # the flag drops one tick after the root
    fails["cc immune: Kenji hidden in his super"] = e; print("Kenji hidden: %s" % s, flush=True)
    # the game's own AI
    cnt = np.zeros(8, int); n = 0; r = inst.reset(seed + 2, gas=1, native_mask=0xffffffff, intro_ai=True, obs_mask=0, div={**CS.div(NAMES1), "hyper": list(range(10))})
    while not r.done and n < 2500:
        r = inst.step(ticks=1, native_mask=0xffffffff); n += 1; bad += consistent(r, 10)
        for k in range(8): cnt[k] += any(r.st_flags[i] >> k & 1 for i in range(10))
    print("battle of the game's AI: %d ticks, ticks with a flag: %s" % (n, dict(zip(("stun", "silence", "slow", "fast", "shield", "immune", "cc_immune", "fear"), cnt.tolist()))), flush=True)
    fails["battle: flags agree with the numbers"] = sorted(set(bad))[:5]; return fails


def _check():
    tr = [(t, 1 if 3 <= t <= 6 else 0, 100, 0, max(0, 7 - t) if t >= 3 else 0) for t in range(12)]
    assert spans(tr, 1) == [(3, 6)] and judge_count(tr, 1, 4, 4, 4, "x") == []
    assert judge_count(tr, 1, 4, 5, 9, "x") and judge_count([(t, f, v, s, l + (f and 1)) for t, f, v, s, l in tr], 1, 4, 4, 4, "x")
    assert judge_count(tr[:7], 1, 4, 4, 4, "x") == ["x: still on at the end"] and judge_count([(t, 0, 100, 0, 0) for t in range(4)], 1, 4, 1, 9, "x")
    assert judge_ratio(.7, .71, .03, "x") == [] and judge_ratio(.7, .6, .03, "x")
    from nbpc import proto as P
    r = P.Resp(); r.st_valid = 1
    for i in range(2): r.st_speed[i] = 100; r.pl[i].hp = r.pl[i].alive = 1
    assert consistent(r, 2) == []
    r.st_speed[0] = 48; assert consistent(r, 2); r.st_flags[0] = P.STF_SLOW; assert consistent(r, 2) == []
    r.st_shield[1] = 100; r.st_flags[1] = P.STF_SHIELD; assert consistent(r, 2); r.st_flags[1] |= P.STF_IMMUNE; assert consistent(r, 2) == []
    r.pl[1].hp = 0; assert consistent(r, 2)
    print("status_label_check: judging OK")


if __name__ == "__main__":
    a = CS.args(__doc__)
    if a.check: _check(); sys.exit()
    inst, t = CS.boot("stl", a.host_args); print("boot %.0f s" % t, flush=True)
    try: f = scenes(inst, SEED + a.seed)
    finally: inst.close()
    CS.report(f, "status_label_check")
