"""Piper curriculum (notes/curriculum.md): the step table, the pass gates, the replay of earlier steps and the battle
set-up of a step, for train_fast --curriculum.

    python -m curriculum            # the step table
    python -m curriculum --check    # gates, replay weights, battle configs (no host)

A step's battles are scenarios.py duels on its arena: player 0 = the learner as Piper, its k native enemies on one team,
their shots led at a fraction drawn from the step's "lead" per battle; the step's "reward" overrides MAEnv REWARD_W in
training (--reward-w on top). A step with "intents" switches intents on (train_fast: --intent-scale 0 -> INTENT_SCALE;
random intents, no planner; its battles drop the scenarios' fixed "intent": "none" tag, replayed steps 1-3 keep it). A
step with "storm" plays its duels with a forced ring closing on the map centre (scenarios.STORM_S / STORM_ZONE).
Terrain: "arena" = an arena.py layout; arena None = the shipped Showdown maps (env_v5.locations(), those where the duel
has a layout). Step 8 ("showdown", no duels): battle() returns None and train_fast plays its usual battle (10-player
Showdown vs natives or league snapshots, PFSP; all maps), natives led at a fraction drawn from "lead" per battle.
A run whose next step is not in STEPS (after 8) keeps training the passed step (no exit, so an unattended run never idles).
Gate (Curriculum.passed): over the last gate_n scored episodes of the step itself (no BC): every gate key holds. Duels
(kind "curr"): survived = survive rate >= it, e_hit_rate = mean enemy hits per shot <= it (no enemy shot at all passes),
follow = intents achieved / started of FOLLOW_KINDS >= it (none started = not passed), storm_death = share of
episodes the agent was eliminated by the storm <= it. Step 8 (finished battles alone vs 9 natives, kind k1): rank =
mean place <= it, storm_death as above. A key without data (except e_hit_rate) fails.
Replay: from step 2 on, REPLAY of the battles play an earlier step, uniform, or with plr by gap = gate survived - that
step's recent survive rate (+ PLR_EPS): worse steps replay more (Prioritized Level Replay, Jiang et al. 2021). A replay
plays the earlier step's duels, enemy lead, storm and intents on the current step's terrain (the instances boot that).
Replayed episodes feed that step's history (its replay weight), never the current gate.
A step whose arena or native profile differs from the one before needs new instances: promote() returns True and
train_fast saves and exits 3 (launch_curriculum.sh relaunches with --resume).
"""
import argparse, sys
import numpy as np

GATE_N = 200      # scored episodes per gate check (first guess, notes/curriculum.md)
REPLAY = 0.2      # share of battles from earlier steps (no forgetting)
PLR_EPS = 0.05    # replay weight floor: a passed step still comes back sometimes
WINDOW = 400      # recent episodes kept per step
NLAY = 16         # duel layouts per (duel, arena) in training (evals: 4)
INTENT_SCALE = 0.25   # --intent-scale for steps with "intents" when the flag is 0 (train_ppo's suggested start)
FOLLOW_KINDS = ("move_to", "avoid", "hold")   # gate "follow": achieved / started of these (engage / farm / super are
                                              # mostly invalid or impossible in a duel: c1 u132 achieved 0-1 %)

DUEL_REWARD = {"place": 0.0, "win": 0.0}   # MAEnv REWARD_W overrides in duels: a death paid place ~ +4 while a 60 s
                                           # survivor ends truncated (no place), so dying was not worse (owner, 2026-11-29)
# gate e_hit_rate = the step 0 native baseline of the same duel (notes/curriculum.md; hits per shot, Colt's 6 bullets
# count 6, so > 1); survived = the plan's first guesses
STEPS = {
    1: dict(reward=DUEL_REWARD, duels=("duel_1v1",), lead=(0.0,), arena="empty", profile="", gate={"survived": 0.70, "e_hit_rate": 2.62}),
    2: dict(reward=DUEL_REWARD, duels=("duel_2v1",), lead=(0.0, 0.7), arena="empty", profile="", gate={"survived": 0.60, "e_hit_rate": 2.01}),
    3: dict(reward=DUEL_REWARD, duels=("duel_3v1",), lead=(0.7,), arena="empty", profile="none,hard", gate={"survived": 0.50, "e_hit_rate": 1.31}),
    # step 4 gate: e_hit_rate <= the 3v1 baseline (strictest of the mixed duels; first guess, c1 passed step 3 at 0.85);
    # follow 0.5 = first guess (owner 2026-11-30: gate intents before step 5; c1 u132 was 0.12 on these kinds)
    4: dict(reward=DUEL_REWARD, duels=("duel_1v1", "duel_2v1", "duel_3v1"), lead=(0.7,), arena="empty", profile="none,hard",
            intents=True, gate={"survived": 0.60, "e_hit_rate": 1.31, "follow": 0.5}),
    # step 8: full Showdown (kind k1.. vs natives / sp vs the league, PFSP), MAEnv's own reward (place / win back), plain or
    # led natives; gate = first guess (r51 is not on this machine): mean place <= 3 alone vs 9 natives, storm deaths <= 2 %
    8: dict(showdown=True, duels=(), lead=(0.0, 0.7), arena=None, profile="none,hard", intents=True, gate={"rank": 3.0, "storm_death": 0.02}),
}
# steps 5-7 = step 4 + the storm (5: empty arena, 6: sparse walls + bushes, 7: the shipped maps); gate = step 4's + storm
# deaths <= 2 % (r53 went 1 % -> 12 % straight in Showdown)
for _s, _ar in ((5, "empty"), (6, "sparse"), (7, None)):
    STEPS[_s] = {**STEPS[4], "arena": _ar, "storm": True, "gate": {**STEPS[4]["gate"], "storm_death": 0.02}}
STEPS = dict(sorted(STEPS.items()))
UPPER = ("e_hit_rate", "storm_death", "rank")   # gate keys that are upper bounds (the rest: lower bounds)


def built(s): return s in STEPS and STEPS[s].get("built", True)


def boot(s):
    """what the instances boot with for step s: (arena, native profile, reward overrides, intents); a change between steps = relaunch"""
    sp = STEPS[s]; return (sp.get("arena"), sp.get("profile"), sorted((sp.get("reward") or {}).items()), bool(sp.get("intents")))


class Curriculum:
    def __init__(self, step, state=None, plr=False, gate_n=GATE_N, gate_off=False):
        self.step = int(state["step"]) if state else int(step)
        self.hist = {int(k): list(v) for k, v in (state or {}).get("hist", {}).items()}   # step -> [[survived, e_hit_rate], ...]
        self.plr, self.gate_n, self.gate_off = plr, gate_n, gate_off

    def state(self): return {"step": self.step, "hist": self.hist}

    def add(self, row):
        """an episode row of a curriculum battle (tag "cstep"): a duel (kind "curr"; without scores = set-up failed,
        skipped) or a finished step 8 battle alone vs natives (kind k1: rank, storm death); other kinds are skipped.
        History entry: [survived, e_hit_rate, intents started, achieved, storm_death, rank] (older entries are shorter)"""
        t = row["tag"]; sc = row.get("scn")
        it = [v for k, v in (row.get("intents") or {}).items() if k in FOLLOW_KINDS]   # [started, achieved, ...] per kind
        it = [sum(v[0] for v in it), sum(v[1] for v in it)]
        if t.get("kind") == "curr" and sc: e = [sc["scores"]["survived"], sc["scores"].get("e_hit_rate"), *it, sc["scores"].get("storm_death", 0)]
        elif t.get("kind") == "k1" and row.get("rank") is not None and not row.get("truncated"):   # alone vs 9 natives (k2..: its own copies share places)
            e = [None, None, *it, row.get("storm_death", 0), row["rank"]]
        else: return
        h = self.hist.setdefault(int(t["cstep"]), []); h.append(e)
        del h[:-WINDOW]

    def stats(self, s):
        h = self.hist.get(s, [])[-self.gate_n:]
        if not h: return None
        col = lambda j: [x[j] for x in h if len(x) > j and x[j] is not None]   # older entries: no intents / storm / rank
        mean = lambda v: round(float(np.mean(v)), 3) if v else None; started = sum(col(2))
        return {"n": len(h), "survived": mean(col(0)), "e_hit_rate": mean(col(1)), "follow": round(sum(col(3)) / started, 3) if started else None,
                "storm_death": mean(col(4)), "rank": mean(col(5))}

    def passed(self):
        st = self.stats(self.step); g = STEPS[self.step]["gate"]
        if st is None or st["n"] < self.gate_n: return False
        ok = lambda k: (st[k] is None and k == "e_hit_rate") or (st[k] is not None and (st[k] <= g[k] if k in UPPER else st[k] >= g[k]))
        return self.gate_off or all(ok(k) for k in g)

    def replay_w(self):
        """{earlier step: probability} of a replayed battle"""
        prev = [s for s in STEPS if s < self.step and built(s)]
        w = [max(0.0, STEPS[s]["gate"]["survived"] - (self.stats(s) or {"survived": 0.0})["survived"]) + PLR_EPS if self.plr else 1.0 for s in prev]
        return {s: x / sum(w) for s, x in zip(prev, w)}

    def promote(self):
        """next step; True = it needs a relaunch (other arena / native profile, or not built)"""
        old = self.step; self.step += 1
        return not built(self.step) or boot(old) != boot(self.step)


def terrain(step, name, nlay=NLAY):
    """locations a duel plays on at `step`: the step's arena, else the shipped Showdown maps where it has a layout
    (Survival605 has none, 607 only 1v1 ones)"""
    import env_v5 as E, scenarios as SC
    ar = STEPS[step]["arena"]
    return [SC.ARENA + ar] if ar else [l for l in E.locations() if SC.layouts(name, l, nlay)]


def battle(step, replay_w, rng, bc=False, replay=REPLAY, nlay=NLAY):
    """MAEnv cfg of one training battle (train_fast's workers): a duel of `step`, or with probability `replay` one of an
    earlier step drawn by replay_w, on `step`'s terrain. bc: player 0 played by its native AI (BC labels), kind "bc";
    else kind "curr". None = a step 8 battle (train_fast's usual Showdown battle)."""
    import env_v5 as E, scenarios as SC
    s = step
    if replay_w and rng.random() < replay: s = int(rng.choice(list(replay_w), p=list(replay_w.values())))
    sp = STEPS[s]
    if not sp["duels"]: return None
    name = str(rng.choice(sp["duels"])); locs = terrain(step, name, nlay)
    it = {"name": name, "loc": locs[int(rng.integers(len(locs)))] if len(locs) > 1 else locs[0], "pick": int(rng.integers(len(SC.SCENARIOS[name]["picks"]))),
          "seed": int(rng.integers(nlay)), "update": None}
    cfg = SC.battle_cfg(it, native=bc, nlay=nlay)
    if sp.get("storm"): cfg["scenario"] = {**cfg["scenario"], "storm": True}
    cfg["seed"] = int(rng.integers(10_000_000, 2 ** 31 - 1))      # a new battle every time (the item seed only picks the layout)
    cfg["tag"] = {**cfg["tag"], "kind": "bc" if bc else "curr", "cstep": s, "replay": s != step}
    if sp.get("intents"): cfg["tag"].pop("intent", None)          # scenarios tag "intent": "none" (fixed: no intents)
    return E.with_native_lead(cfg, float(rng.choice(sp["lead"])))


def _check():
    import scenarios as SC
    row = lambda s, sv, hr: {"tag": {"kind": "curr", "cstep": s}, "scn": {"scores": {"survived": sv, "e_hit_rate": hr}}}
    c = Curriculum(1, gate_n=4)
    for _ in range(3): c.add(row(1, 1, 1.0))
    assert not c.passed()                                      # 3 < gate_n
    c.add({"tag": {"kind": "curr", "cstep": 1}, "scn": None}); assert c.stats(1)["n"] == 3   # failed set-up: skipped
    c.add(row(1, 0, None)); assert c.stats(1) == {"n": 4, "survived": 0.75, "e_hit_rate": 1.0, "follow": None, "storm_death": 0.0, "rank": None} and c.passed()
    c.add(row(1, 1, 3.0)); assert c.stats(1) == {"n": 4, "survived": 0.75, "e_hit_rate": 1.667, "follow": None, "storm_death": 0.0, "rank": None} and c.passed()   # the last 4 only
    c2 = Curriculum(1, gate_n=2); [c2.add(row(1, 1, 3.0)) for _ in range(2)]; assert not c2.passed()   # survive 1.0, hit 3.0 > 2.62
    c2.gate_off = True; assert c2.passed()
    # step 4 follow gate: achieved / started of FOLLOW_KINDS only; old 2-field entries (resumed state) count no intents
    c4 = Curriculum(4, gate_n=3); ir = lambda it: {**row(4, 1, 0.5), "intents": it}
    c4.hist[4] = [[1, 0.5]]; c4.add(ir({"move_to": [4, 1, 3, 0], "engage": [5, 0, 5, 0]})); c4.add(ir({"avoid": [2, 1, 1, 0]}))
    assert c4.stats(4)["follow"] == round(2 / 6, 3) and not c4.passed()   # engage not counted; 0.333 < 0.5
    c4.add(ir({"hold": [2, 2, 0, 0]})); assert c4.stats(4)["follow"] == 0.5 and c4.passed()   # the last 3: 4 of 8
    c5 = Curriculum(4, gate_n=1); c5.add(row(4, 1, 0.5)); assert c5.stats(4)["follow"] is None and not c5.passed()
    assert c.replay_w() == {}
    assert c.promote() is False and c.step == 2 and c.replay_w() == {1: 1.0}   # same arena / profile: no relaunch
    assert boot(1) == boot(2) and dict(boot(3)[2]) == DUEL_REWARD
    assert c.promote() is True and c.step == 3                 # step 3 boots hard natives: relaunch
    c.plr = True; c.hist[2] = [[0, None]] * 4                  # step 1 survive 0.75 (gap 0 -> eps), step 2 survive 0 (gap 0.6)
    w = c.replay_w(); assert abs(w[2] / w[1] - (0.6 + PLR_EPS) / PLR_EPS) < 1e-9 and abs(sum(w.values()) - 1) < 1e-9, w
    c.plr = False; assert c.replay_w() == {1: 0.5, 2: 0.5}
    r = Curriculum(1, state=c.state()); assert r.step == 3 and r.hist == c.hist   # resume: the checkpoint's step wins
    assert boot(4) != boot(3) and STEPS[4]["intents"]          # step 4 switches intents on: relaunch
    assert c.promote() is True and c.step == 4 and built(4) and built(8) and not built(9)
    assert set(c.replay_w()) == {1, 2, 3}
    # steps 5-8: storm deaths gate; 4 -> 5 in place (storm is per battle), 5 -> 6 -> 7 -> 8 new instances (arena, reward)
    assert c.promote() is False and c.step == 5 and [c.promote() for _ in range(3)] == [True, True, True] and c.step == 8
    c6 = Curriculum(6, gate_n=2); sr = lambda sv, sd: {**row(6, sv, 0.5), "intents": {"hold": [1, 1, 0, 0]}, "scn": {"scores": {"survived": sv, "e_hit_rate": 0.5, "storm_death": sd}}}
    c6.add(sr(1, 0)); c6.add(sr(0, 1)); assert c6.stats(6)["storm_death"] == 0.5 and not c6.passed()   # survive 0.5, storm 0.5
    c6.add(sr(1, 0)); c6.add(sr(1, 0)); assert c6.stats(6)["storm_death"] == 0.0 and c6.passed()
    c8 = Curriculum(8, gate_n=2); kr = lambda k, rk, sd, tr=False: {"tag": {"kind": k, "cstep": 8}, "rank": rk, "storm_death": sd, "truncated": tr}
    c8.add(kr("sp", 1, 0)); c8.add(kr("bc", 1, 0)); c8.add(kr("k1", 1, 0, True)); c8.add(kr("k1", None, 0)); assert c8.stats(8) is None   # not scored
    c8.add(kr("k2", 1, 0)); c8.add(kr("k1", 2, 0)); c8.add(kr("k1", 5, 0)); assert c8.stats(8)["rank"] == 3.5 and c8.stats(8)["survived"] is None and not c8.passed()
    c8.add(kr("k1", 1, 0)); assert c8.stats(8)["rank"] == 3.0 and c8.passed()
    c8.add(kr("k1", 1, 1)); assert not c8.passed()                                      # storm death 0.5
    # battle configs on a synthetic arena (no layout.txt needed)
    SC.grid = lambda loc: SC._synth_grid()
    rng = np.random.default_rng(0); steps = []
    for k in range(40):
        cfg = battle(3, {1: 0.5, 2: 0.5}, rng, bc=k == 0, replay=0.5)
        t = cfg["tag"]; s = t["cstep"]; steps.append(s)
        assert t["kind"] == ("bc" if k == 0 else "curr") and bool(cfg.get("native_ctl")) == (k == 0) and t["replay"] == (s != 3)
        assert t["scn"] in STEPS[s]["duels"] and cfg["ctl"] == [0] and t["loc"] == SC.ARENA + "empty" and "scenario" in cfg
        assert cfg.get("lead_frac", 0.0) in STEPS[s]["lead"] and t["chr"][0] == "Sniper"
        k_ = int(t["scn"][5]); assert cfg["div"]["team_groups"][1:k_ + 1] == [1] * k_ and cfg["div"]["team_groups"][0] == 0
    assert {1, 2, 3} <= set(steps) and 10 < steps.count(3) < 32, steps
    scn4 = {battle(4, {}, rng)["tag"]["scn"] for _ in range(30)}; assert scn4 == set(STEPS[4]["duels"]), scn4
    assert "intent" not in battle(4, {}, rng, replay=0)["tag"] and battle(3, {}, rng)["tag"]["intent"] == "none"   # intents from step 4
    assert "storm" not in battle(4, {}, rng)["scenario"] and battle(5, {}, rng)["scenario"]["storm"] and battle(6, {}, rng)["tag"]["loc"] == SC.ARENA + "sparse"
    import env_v5 as E; E.locations = lambda: ["Survival651", "Survival612"]       # step 7 / 8: the shipped maps (synthetic grid)
    b7 = [battle(7, {3: 1.0}, rng, replay=0.5) for _ in range(30)]
    assert {b["tag"]["loc"] for b in b7} == {"Survival651", "Survival612"} and all(b["scenario"].get("storm", False) == (b["tag"]["cstep"] == 7) for b in b7)
    assert battle(8, {}, rng) is None and battle(8, {5: 1.0}, rng, replay=1)["tag"]["cstep"] == 5   # 8: train_fast's battle; replays: duels on the maps
    print("curriculum ok: %d steps (%d built), gate, replay weights, battles" % (len(STEPS), sum(built(s) for s in STEPS)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0]); ap.add_argument("--check", action="store_true")
    if ap.parse_args().check: return _check()
    for s, sp in STEPS.items():
        print(s, "%s on %s%s, lead %s, profile %s, gate %s" % ("/".join(sp["duels"]) or "Showdown", sp["arena"] or "the shipped maps",
              " + storm" if sp.get("storm") else "", sp["lead"], sp["profile"] or "none", sp["gate"]))


if __name__ == "__main__":
    sys.exit(main())
