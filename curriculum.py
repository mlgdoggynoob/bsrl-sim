"""Piper curriculum (notes/curriculum.md): the step table, the pass gates, the replay of earlier steps and the battle
set-up of a step, for train_fast --curriculum.

    python -m curriculum            # the step table
    python -m curriculum --check    # gates, replay weights, battle configs (no host)

A step's battles are scenarios.py duels on its arena: player 0 = the learner as Piper, its k native enemies on one team,
their shots led at a fraction drawn from the step's "lead" per battle; the step's "reward" overrides MAEnv REWARD_W in
training (--reward-w on top). A step with "intents" switches intents on (train_fast: --intent-scale 0 -> INTENT_SCALE;
random intents, no planner; its battles drop the scenarios' fixed "intent": "none" tag, replayed steps 1-3 keep it). Steps 5-8 are in
the table but not built (built False): train_fast refuses to start one, and a run whose next step is not built keeps
training the passed step (no exit, so an unattended run never idles).
Gate (Curriculum.passed): over the last gate_n scored episodes of the step itself (kind "curr", no BC): survive rate >=
gate survived and mean e_hit_rate <= gate e_hit_rate (no enemy shot at all counts as passing that part); a gate with
"follow" also needs intents achieved / started of FOLLOW_KINDS >= it (no intent started = not passed).
Replay: from step 2 on, REPLAY of the battles play an earlier step, uniform, or with plr by gap = gate survived - that
step's recent survive rate (+ PLR_EPS): worse steps replay more (Prioritized Level Replay, Jiang et al. 2021). Replayed
episodes feed that step's history (its replay weight), never the current gate.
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
    5: dict(built=False, desc="step 4 + storm"),
    6: dict(built=False, desc="sparse walls + bushes"),
    7: dict(built=False, desc="real maps"),
    8: dict(built=False, desc="full Showdown, league"),
}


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
        """an episode row of a curriculum battle (tag kind "curr", "cstep"); rows without scores (set-up failed) are skipped"""
        sc = row.get("scn")
        if not sc: return
        it = [v for k, v in (row.get("intents") or {}).items() if k in FOLLOW_KINDS]   # [started, achieved, ...] per kind
        h = self.hist.setdefault(int(row["tag"]["cstep"]), [])
        h.append([sc["scores"]["survived"], sc["scores"].get("e_hit_rate"), sum(v[0] for v in it), sum(v[1] for v in it)])
        del h[:-WINDOW]

    def stats(self, s):
        h = self.hist.get(s, [])[-self.gate_n:]
        if not h: return None
        hr = [x[1] for x in h if x[1] is not None]; started = sum(x[2] for x in h if len(x) > 2)   # older entries: no intents
        return {"n": len(h), "survived": round(float(np.mean([x[0] for x in h])), 3), "e_hit_rate": round(float(np.mean(hr)), 3) if hr else None,
                "follow": round(sum(x[3] for x in h if len(x) > 2) / started, 3) if started else None}

    def passed(self):
        st = self.stats(self.step); g = STEPS[self.step]["gate"]
        if st is None or st["n"] < self.gate_n: return False
        return self.gate_off or (st["survived"] >= g["survived"] and (st["e_hit_rate"] is None or st["e_hit_rate"] <= g["e_hit_rate"])
                                 and ("follow" not in g or (st["follow"] or 0.0) >= g["follow"]))

    def replay_w(self):
        """{earlier step: probability} of a replayed battle"""
        prev = [s for s in STEPS if s < self.step and built(s)]
        w = [max(0.0, STEPS[s]["gate"]["survived"] - (self.stats(s) or {"survived": 0.0})["survived"]) + PLR_EPS if self.plr else 1.0 for s in prev]
        return {s: x / sum(w) for s, x in zip(prev, w)}

    def promote(self):
        """next step; True = it needs a relaunch (other arena / native profile, or not built)"""
        old = self.step; self.step += 1
        return not built(self.step) or boot(old) != boot(self.step)


def battle(step, replay_w, rng, bc=False, replay=REPLAY, nlay=NLAY):
    """MAEnv cfg of one training battle (train_fast's workers): a duel of `step`, or with probability `replay` one of an
    earlier step drawn by replay_w. bc: player 0 played by its native AI (BC labels), kind "bc"; else kind "curr"."""
    import env_v5 as E, scenarios as SC
    s = step
    if replay_w and rng.random() < replay: s = int(rng.choice(list(replay_w), p=list(replay_w.values())))
    sp = STEPS[s]; name = str(rng.choice(sp["duels"]))
    it = {"name": name, "loc": SC.ARENA + sp["arena"], "pick": int(rng.integers(len(SC.SCENARIOS[name]["picks"]))),
          "seed": int(rng.integers(nlay)), "update": None}
    cfg = SC.battle_cfg(it, native=bc, nlay=nlay)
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
    c.add(row(1, 0, None)); assert c.stats(1) == {"n": 4, "survived": 0.75, "e_hit_rate": 1.0, "follow": None} and c.passed()
    c.add(row(1, 1, 3.0)); assert c.stats(1) == {"n": 4, "survived": 0.75, "e_hit_rate": 1.667, "follow": None} and c.passed()   # the last 4 only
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
    assert c.promote() is True and c.step == 4 and built(4) and not built(5)
    assert set(c.replay_w()) == {1, 2, 3}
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
    assert "intent" not in battle(4, {}, rng, replay=0)["tag"] and battle(3, {}, rng)["tag"]["intent"] == "none"   # intents only in step 4
    print("curriculum ok: %d steps (%d built), gate, replay weights, battles" % (len(STEPS), sum(built(s) for s in STEPS)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0]); ap.add_argument("--check", action="store_true")
    if ap.parse_args().check: return _check()
    for s, sp in STEPS.items():
        print(s, sp.get("desc") if not built(s) else "%s on %s, lead %s, profile %s, gate %s" % (
            "/".join(sp["duels"]), sp["arena"], sp["lead"], sp["profile"] or "none", sp["gate"]))


if __name__ == "__main__":
    sys.exit(main())
