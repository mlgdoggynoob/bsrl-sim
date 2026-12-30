"""Expected-behaviour tests per brawler (issue #96): behavior_spec's rows judged on live scenes, so a sim change (#113, the
superfix work) or a bot change can be checked against what the research says each brawler's attack and super do.

The scenes are super_audit's (one shooter, one enemy target at 60 % then 35 % of the range along an open corridor, storm
and native AI off; see its docstring), run in three rounds on the same host:
  attack   every brawler fires its main attack (super_audit --attack);
  super    every brawler with super rows fires its super (super_audit's default round);
  status   the brawlers with a super stun / slow row fire the super again in status_check's way (status_round): once the
           target is hit it walks away for WALK steps, and its speed is the measure; with no hit seen, a last scene walks it
           away LATE steps after the super (a separate round: the walk would spoil the push / pull reading of the super round).
A test passes when any attempt of its round that fired shows the effect (judge): damage, move, push, pull, heal, summon,
area, change as super_audit.observed reads them (MOVE_MIN, PUSH_MIN, HEAL_MIN there; a heal only counts after the target's
pre-damage shot landed), stun = the walk at most STUN_V u/s, slow = at least SLOW_MIN u/s under the same target's free walk. A brawler whose attack / super never
fired (not spawned, host crash, ammo or charge not used) gives an "error" for that round's tests. obs.kind needs no host:
the attack kind (melee / thrown / ranged) against obs_v5.brawler_stats' melee and thrown columns.
A brawler with a failing or skipped test runs its round once more and its attempts are added (a scene can miss: a push read
where a pull was due, the pre-damage shot a heal needs missing the target); --no-rerun turns that off.
Outcomes: pass, fail (an unexpected failure), xfail (fails and behavior_spec.XFAIL says why), XPASS (an XFAIL test that
passes: remove its marker), error, skip (a heal test whose pre-damage shot missed every time: nothing to judge). Exit 1 on
any fail, XPASS or error.

    python -m checks.behavior_check                       # all rounds (15-25 min with --n 2 on 4 cores)
    python -m checks.behavior_check --only Attacher,Rock --rounds super,status
    python -m checks.behavior_check --reuse               # judge the stored round results again (after an XFAIL edit), no host
    python -m checks.behavior_check --check               # self-check: the judging rules and obs.kind (no host)

Output: $SIM_WORK/behavior_check_<round>.json (super_audit's per-brawler attempts with measurements; with --only merged
into the stored file) and $SIM_WORK/behavior_check.md / .json (every test with its outcome and what the scene saw).
Not seen by these scenes (behavior_spec's unprobed lists): effects on teammates, steering, second presses (but Gigi's recast,
super_audit `recast`), charge-up,
pierce, walls, invisibility, shields."""
import argparse, json, os, sys
import numpy as np
from checks import status_check as SC
from checks import super_audit as SA
from checks import behavior_spec as S

ROUNDS = ("attack", "super", "status")
STUN_V = SA.STUN_V      # u/s: a stunned walker (a free one walks ~600 measured, super_audit)
SLOW_MIN = 150          # u/s: a slowed walker walks at least this much slower than the same target's free walk
                        # (status_check SLOW_MIN; Spike's slow is -400 u/s)
FREE_V = 600            # u/s: a free walk when none was measured (super_audit: ~600 measured, table 770)
STATUS_FX = ("stun", "slow")
OUTCOMES = ("pass", "fail", "xfail", "XPASS", "error", "skip")


def work():
    return os.environ.get("SIM_WORK", "work")


def round_of(t):
    """the round that judges a test row: status for a stun / slow row, else its phase"""
    return "status" if t.effect in STATUS_FX else t.phase


def names_for(rnd, only=None):
    """codenames a round runs: attack = all; super = those with a super row; status = those with a super stun / slow row"""
    out = []
    for c, b in S.SPEC.items():
        if only and c not in only: continue
        ph = [t for t in b.tests if t.phase == "super"]
        if rnd == "attack" or rnd == "super" and ph or rnd == "status" and any(t.effect in STATUS_FX for t in ph): out.append(c)
    return out


SHOOTERS = 5        # shooters per battle: players 0-4, their targets 5-9
SEED0 = 93700000    # status round battle seeds (+ seed + the group's first index)
READY_S = 1800      # s to wait for the host to boot
SPAWN_TICKS = 10    # ticks after the reset before the brawlers are placed
SETTLE = 25         # steps of 2 ticks after a scene: the rest of any stun / area before the next pair


def scene_plan(i, spots):
    """status_round's scenes for shooter i -> [(spot, corridor direction, distance fraction, late)]: up to TRIES on its own
    spot (2 directions x SA.DIST_F), then (shooters 1-4) both directions on spot 0, then the late walk on its own spot"""
    tries = [(i, j, f, False) for j in range(min(2, len(spots[i][2]))) for f in SA.DIST_F][:TRIES]
    if i: tries += [(0, j, SA.DIST_F[0], False) for j in range(min(2, len(spots[0][2])))]
    return tries + [(i, 0, SA.DIST_F[0], True)]


HIT_WAIT = 30   # steps of 2 ticks (3 s): Frank's super winds up before it lands (status_check waits up to 40 ticks)
WALK = 8        # steps of 2 ticks the target walks away after the hit (status_check.WALK)
TRIES = 4       # scenes per shooter on its own spot: 2 corridor directions x 2 distances (+2 on spot 0, then the late walk)
LATE = 6        # steps of 2 ticks after the super before the late walk (most supers land within 12 ticks)
MOVED_MIN = 100  # u the target moved without walking: a pull or a carry counts as the hit (Buzz's hook)


def status_round(names, seed=0, verbose=True, tag="bc"):
    """the status round on one host (status_check's Run): battles of up to 5 shooters (players 0-4, the targets 5-9 FILLER).
    The target's free walk is measured first (v_free); then per shooter, on its own spot, up to TRIES scenes (corridor
    direction x distance): the target stands d (a fraction SA.DIST_F of the super's range, DIST_MIN..DIST_MAX) along the
    corridor (then on spot 0, whose pair steps aside: some spots' corridors stop a super), the super is fired at it, the
    scene waits up to HIT_WAIT steps for the hit (the target loses HP or is moved
    MOVED_MIN without walking: Frank's super winds up, Buzz's hook pulls), then the target walks away for WALK steps:
    stun_v = its speed. When no scene hits, a last scene walks the target away LATE steps after the super whether or not it
    was hit (a stun that deals no damage). -> {codename: [attempt dicts]} in super_audit's shape (class, what, m)"""
    from nbpc import diversity as D
    from nbpc.instance import Instance
    spots = SA.find_spots(SA.MAP); res = {}
    inst = Instance(0, tag=tag, log_dir=os.path.join(work(), "behavior_check_logs")); inst.start(); inst.wait_ready(timeout=READY_S)
    try:
        for k in range(0, len(names), SHOOTERS):
            group = names[k:k + SHOOTERS]
            chr_ = group + [SA.FILLER] * (10 - len(group))
            inst.reset(SEED0 + seed + k, gas=0, flags=0, native_mask=0, obs_mask=0, div=D.make_div(location=SA.MAP, chr=chr_))
            R = SC.Run(inst); R.step(ticks=SPAWN_TICKS); R.place({i: spots[i][:2] for i in range(10)})
            x, y = spots[9][:2]; dx, dy = spots[9][2][0]
            R.place({9: (x, y)}); v_free, _, _ = R.walk(9, SC.dir_of(dx, dy))
            for i, b in enumerate(group):
                inf = SA.expected(b); res[b] = []
                for p, j, f, late in scene_plan(i, spots):
                    if p != i: R.place({0: spots[i][:2], 5: spots[i][:2]})   # spot 0's pair steps aside (brawlers overlap)
                    m = status_scene(R, i, i + 5, spots[p], inf, f, j, late); m["spot"] = p
                    if p != i: R.place({0: spots[0][:2], 5: spots[5][:2]})   # back, out of the shooter's own corridor
                    m["v_free"] = v_free; a = {"class": "works" if m["consumed"] else "not_fired", "m": m, "what": status_what(m)}
                    res[b].append(a)
                    if verbose: print("[status] %-20s %s" % (b, a["what"]), flush=True)
                    if m.get("stun_v") is not None: break
    finally:
        inst.close()
    return res


def status_scene(R, s, t, spot, inf, f, j=0, late=False):
    """one shooter's super at its target along corridor direction j (status_round) -> measurements"""
    x, y, dirs = spot; dx, dy = dirs[j]
    d = float(np.clip(f * inf["range"], SA.DIST_MIN, SA.DIST_MAX))
    r = R.place({s: (x, y), t: (x + dx * d, y + dy * d)})
    hp0 = int(r.pl[t].hp); tx, ty = r.pl[t].x, r.pl[t].y; aim = float(np.degrees(np.arctan2(dy, dx)))
    r = R.fire(s, aim, SA.super_dist(inf, d))
    m = {"d": round(d), "dir": j, "late": late, "thp0": hp0, "consumed": False, "hit": False, "stun_v": None}
    sm = int(r.pl[s].super_max) or 1
    used = lambda r: int(r.pl[s].super_charge) < sm / 2   # under half the bar: the super went off
    for n in range(LATE if late else HIT_WAIT):
        r = R.step()
        if used(r): m["consumed"] = True
        moved = float(np.hypot(r.pl[t].x - tx, r.pl[t].y - ty))
        if r.pl[t].hp < hp0 or moved >= MOVED_MIN:
            m["hit"] = True; m["hit_tick"] = 2 * n; m["moved"] = round(moved); break
    m["consumed"] = m["consumed"] or used(r)
    if m["hit"] or late:
        v, _, _ = R.walk(t, (SC.dir_of(dx, dy) + 8) % 16, steps=WALK); m["stun_v"] = float(v)
    m["damage"] = hp0 - int(r.pl[t].hp)
    for _ in range(SETTLE): R.step()
    return m


def status_what(m):
    if not m["consumed"]: return "super charge not consumed"
    if m.get("late") and not m["hit"]:
        return "no hit seen; %d ticks after the super the target walked %.0f u/s (free %.0f, d %d)" % (
            2 * LATE, m["stun_v"], m.get("v_free", 0), m["d"])
    if not m["hit"]: return "super did not hit the target within %d ticks (d %d, dir %d)" % (2 * HIT_WAIT, m["d"], m.get("dir", 0))
    return "hit at tick %d (spot %d, d %d, dir %d), then the target walked %.0f u/s (free %.0f)" % (
        m["hit_tick"], m.get("spot", 0), m["d"], m.get("dir", 0), m["stun_v"], m.get("v_free", 0))


def run_round(rnd, names, n, retry=True, verbose=True):
    """one round on fresh hosts -> {codename: [attempt dicts]} (super_audit.Auditor.results' shape)"""
    if rnd == "status": return status_round(names, verbose=verbose)
    au = SA.Auditor(names, n=n, retry=retry, verbose=verbose, attack=rnd == "attack",
                    log_dir=os.path.join(work(), "behavior_check_logs"))
    return au.run()


def store(rnd, res):
    path = os.path.join(work(), "behavior_check_%s.json" % rnd)
    old = json.load(open(path)) if os.path.exists(path) else {}
    old.update(res); os.makedirs(work(), exist_ok=True)
    json.dump(old, open(path, "w"), indent=1, default=str)
    return old


def load(rnd):
    path = os.path.join(work(), "behavior_check_%s.json" % rnd)
    return json.load(open(path)) if os.path.exists(path) else {}


def fired(a):
    m = a.get("m", {})
    return a.get("class") not in ("not_fired", "crash") and bool(m.get("consumed"))


def judge(m, effect):
    """one attempt's measurements (super_audit's m) -> did it show the effect (None: a heal the scene could not set up)"""
    if effect in STATUS_FX:
        v = m.get("stun_v")
        if v is None: return False
        return v <= STUN_V if effect == "stun" else v <= m.get("v_free", FREE_V) - SLOW_MIN
    if effect == "heal" and not m.get("pre_damaged"): return None   # untestable: the target's pre-damage shot missed
    return effect in SA.observed(m)


def obs_kind(codename):
    """(melee, thrown) of obs_v5.brawler_stats: the policy's view of the main attack"""
    from realgame import obs_v5
    s = obs_v5.brawler_stats(codename)
    return bool(s[7]), bool(s[6])


KIND_FLAGS = {"melee": (True, False), "thrown": (False, True), "ranged": (False, False)}


def outcome(ok, key):
    if ok is None: return "error"
    if ok == "skip": return "skip"
    if key in S.XFAIL: return "XPASS" if ok else "xfail"
    return "pass" if ok else "fail"


def judge_obs(c, kind):
    """obs.kind of one brawler -> (ok, seen); ok None when the tables are missing"""
    try:
        got = obs_kind(c); return got == KIND_FLAGS[kind], "obs melee %d, thrown %d" % got
    except Exception as e:
        return None, "no tables (%s)" % type(e).__name__


def judge_test(c, t, results):
    """one host test row against its round's attempts -> (ok, seen): ok True / False, "skip" (every attempt's heal could not
    be set up) or None (round not run for the brawler, or it never fired)"""
    rnd = round_of(t); got = results.get(rnd, {})
    if c not in got: return None, "round %s not run for it" % rnd
    atts = [a for a in got[c] if fired(a)]
    if not atts: return None, "never fired: " + "; ".join(a.get("what", a.get("class", "?")) for a in got[c])
    js = [judge(a["m"], t.effect) for a in atts]
    ok = True if any(js) else ("skip" if all(j is None for j in js) else False)
    return ok, " | ".join(a.get("what", "") for a in atts)


def evaluate(results, only=None):
    """results: round -> {codename: attempts} -> list of test records (codename, brawler, id, outcome, seen, xfail why)"""
    out = []
    for c, i, t in S.tests():
        if only and c not in only: continue
        b = S.SPEC[c]
        rec = {"codename": c, "brawler": b.name, "id": i,
               "behavior": t.behavior if t else "main attack is %s in the observation" % b.kind,
               "source": t.source if t else "", "xfail": S.XFAIL.get((c, i), "")}
        ok, rec["seen"] = judge_obs(c, b.kind) if t is None else judge_test(c, t, results)
        rec["outcome"] = outcome(ok, (c, i))
        out.append(rec)
    return out


REPORT_ORDER = {"fail": 0, "XPASS": 1, "error": 2, "skip": 3, "xfail": 4, "pass": 5}   # report rows: problems first
CELL_MAX = 300   # characters of a report cell


def cell(s):
    """a markdown table cell: no column breaks or newlines, at most CELL_MAX characters"""
    return str(s).replace("|", "/").replace("\n", " ")[:CELL_MAX]


def report(recs):
    cnt = {k: sum(r["outcome"] == k for r in recs) for k in OUTCOMES}
    head = ("# Behaviour tests (behavior_check)\n\n%d tests: %d pass, %d expected-fail (xfail), %d fail, %d XPASS, %d error, "
            "%d skip.\n" % (len(recs), cnt["pass"], cnt["xfail"], cnt["fail"], cnt["XPASS"], cnt["error"], cnt["skip"]))
    lines = [head, "| brawler | test | outcome | behaviour | seen | why expected to fail |", "|---|---|---|---|---|---|"]
    for r in sorted(recs, key=lambda r: (REPORT_ORDER[r["outcome"]], r["brawler"].lower(), r["id"])):
        lines.append("| %s (%s) | %s | %s | %s | %s | %s |" % (r["brawler"], r["codename"], r["id"], r["outcome"], cell(r["behavior"]),
                                                             cell(r.get("seen", "")), cell(r["xfail"])))
    return "\n".join(lines) + "\n", cnt


def _check():
    m = dict(consumed=True, damage=500, move=0, push=0, pull=0, heal=0, pre_damaged=True, projectiles=[], summons=[], areas=[], items=[])
    assert judge(m, "damage") and not judge(m, "move") and not judge(m, "heal")
    assert judge({**m, "foreign_near": True}, "damage") is False   # a foreign summon near the pair: not counted (super_audit)
    assert judge({**m, "move": SA.MOVE_MIN}, "move") and judge({**m, "leaping": True}, "move")
    assert judge({**m, "push": SA.PUSH_MIN}, "push") and judge({**m, "push": 400, "pull": 200}, "pull")
    assert judge({**m, "heal": 300}, "heal") and judge({**m, "heal": 300, "pre_damaged": False}, "heal") is None
    assert outcome("skip", ("x", "y")) == "skip" and outcome(None, ("x", "y")) == "error"
    assert judge({**m, "summons": ["Bear"]}, "summon") and judge({**m, "areas": [{"name": "A", "radius": 1}]}, "area")
    assert judge({**m, "changed": True}, "change")
    assert judge({**m, "stun_v": 100}, "stun") and judge({**m, "stun_v": 100}, "slow")
    assert not judge({**m, "stun_v": 300}, "stun") and judge({**m, "stun_v": 300, "v_free": 600}, "slow")
    assert not judge({**m, "stun_v": 500, "v_free": 600}, "slow") and judge({**m, "stun_v": 440}, "slow")
    assert not judge({**m, "stun_v": None}, "stun")
    assert set(S.EFFECTS) == {"damage", "move", "push", "pull", "heal", "summon", "area", "change"} | set(STATUS_FX)
    assert not fired({"class": "works", "m": {"consumed": False}}) and fired({"class": "partial", "m": {"consumed": True}})
    S._check()
    key = next(iter(S.XFAIL), None)
    if key:
        assert outcome(False, key) == "xfail" and outcome(True, key) == "XPASS"
    assert outcome(True, ("x", "y")) == "pass" and outcome(False, ("x", "y")) == "fail" and outcome(None, ("x", "y")) == "error"
    assert set(names_for("attack")) == set(S.SPEC) and set(names_for("status")) <= set(names_for("super"))
    # results without any live round: every host test is an error, the obs tests are judged (tables present) or errors
    recs = evaluate({}); assert all(r["outcome"] == "error" for r in recs if r["id"] != "obs.kind")
    obs = [r for r in recs if r["id"] == "obs.kind"]
    if any(r["outcome"] != "error" for r in obs):
        bad = [r for r in obs if r["outcome"] in ("fail", "XPASS")]
        assert not bad, ("obs.kind", [(r["codename"], r["outcome"], r["seen"]) for r in bad])
    print("behavior_check --check ok (%d tests; obs.kind judged: %s)" % (len(recs), any(r["outcome"] != "error" for r in obs)))


def run_rounds(rounds, only, a):
    """every round: run it (stored, merged into the stored file) or, with --reuse or not asked for, load the stored one"""
    results = {}
    for rnd in ROUNDS:
        if rnd in rounds and not a.reuse:
            names = names_for(rnd, only)
            print("[behavior_check] round %s: %d brawlers" % (rnd, len(names)), flush=True)
            results[rnd] = store(rnd, run_round(rnd, names, a.n, retry=not a.no_retry)) if names else load(rnd)
        else:
            results[rnd] = load(rnd)
    return results


def rerun_names(recs, rounds):
    """{round: codenames} with a failing or skipped test in a round that was run (a scene can miss: a push read where a
    pull was due, a pre-damage shot that missed)"""
    again = {}
    for r in recs:
        t = S.test(r["codename"], r["id"])
        if r["outcome"] in ("fail", "skip") and t is not None and round_of(t) in rounds:
            again.setdefault(round_of(t), set()).add(r["codename"])
    return again


def rerun(again, results, a):
    """one more go of each round for its names; the new attempts are added to results and the stored file"""
    for rnd, names in again.items():
        print("[behavior_check] round %s again for %d brawlers: %s" % (rnd, len(names), ",".join(sorted(names))), flush=True)
        new = run_round(rnd, sorted(names), min(a.n, len(names)), retry=not a.no_retry)
        for c, atts in new.items(): results[rnd].setdefault(c, []).extend(atts)
        store(rnd, {c: results[rnd][c] for c in new})


def write_report(recs, only):
    """behavior_check.md / .json in work(); prints the summary (the whole table with --only) -> outcome counts"""
    md, cnt = report(recs)
    open(os.path.join(work(), "behavior_check.md"), "w").write(md)
    json.dump(recs, open(os.path.join(work(), "behavior_check.json"), "w"), indent=1)
    print(md if only else md.split("\n| brawler")[0])
    print("wrote %s" % os.path.join(work(), "behavior_check.md"))
    return cnt


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--only", default="", help="codenames, comma separated")
    ap.add_argument("--rounds", default=",".join(ROUNDS))
    ap.add_argument("--n", type=int, default=2, help="hosts per round")
    ap.add_argument("--reuse", action="store_true", help="judge the stored round results, run nothing")
    ap.add_argument("--no-retry", action="store_true", help="no retry of a brawler that did not fire (super_audit's)")
    ap.add_argument("--no-rerun", action="store_true", help="no second go for the brawlers with a failing or skipped test")
    a = ap.parse_args()
    if a.check: return _check()
    only = [x for x in a.only.split(",") if x] or None
    if not only:   # Cosmo / Vince (bsrl-sim #31) only once v70_port put their rows in the tables
        from realgame import env_v5, v70_port
        hs = set(env_v5.heroes()); gone = [c for c in v70_port.PORTED_HEROES if c in S.SPEC and c not in hs]
        if gone: print("behavior_check: %s not in the tables (python -m realgame.v70_port): left out" % ", ".join(gone)); only = [c for c in S.SPEC if c not in gone]
    if only:
        unknown = [x for x in only if x not in S.SPEC]
        if unknown: sys.exit("not in behavior_spec.SPEC: %s" % unknown)
    rounds = [r for r in a.rounds.split(",") if r]
    results = run_rounds(rounds, only, a)
    recs = evaluate(results, only)
    again = {} if a.reuse or a.no_rerun else rerun_names(recs, rounds)
    rerun(again, results, a)
    if again: recs = evaluate(results, only)
    cnt = write_report(recs, only)
    sys.exit(1 if cnt["fail"] or cnt["XPASS"] or cnt["error"] else 0)


if __name__ == "__main__":
    main()
