"""Rule player: plays a slot with the per-brawler judgment rules (bsrl dev/docs/judgment, 2,145 rules; the tuning plan
in research/tuning-plan PLAN.md 4.2 needs it before any run). Numpy only, deterministic, no host for the self-check.

    python -m realgame.rule_player                         # self-check (synthetic observations, no game) + coverage summary
    python -m realgame.rule_player --coverage [--brawler Colt]   # which rules are encoded / need perception the sim lacks / not yet
    python -m realgame.rule_player --battles 4 --n 1 --brawler BullDude [--params arm.json] [--out DIR]
                                                  # player 0 on the rules, the rest native AI; one row per battle (placement,
                                                  # rule census) in DIR/rule_battles.jsonl
    python -m realgame.ladder --players native,rules       # the same fixed battles for it and the native AI, with intervals

    rp = RulePlayer(params=judgment.params.Params())   # knobs at their starts = the rules as written
    a, info = rp.act(self8, ent, grid, cond, sub, key=player)   # one agent's obs rows -> action [move, fire, aim, dist], info
    A = rp.act_batch(o, s, ids, meta)              # a poll: o = ObsV5.build(...), s = env_v5.policy_s rows -> (B, 4) actions
    rp.census                                      # Counter {(rule id, channel): decisions it set that channel; channel
                                                   # "held" = it fired but the channels it set were taken by earlier rules}

How a decision is made (judgment/core.py has the rule format):
  1. W = the agent's observation rows (planner.View plus identity, velocity, shots, areas, memory) and Mem (per key).
  2. The default target: the lowest-hp enemy in range, else the nearest (bsrl's pick).
  3. Rules in order: priority P0 .. P5 (the docs'), then brawler rules (only my own brawler's), class rules, shared
     rules, then the base behaviours (judgment/rules/base.py, priority 9: the fallback player as it is today). Each rule
     returns None (its `when` fails) or a Dec. Channels target / move / fire each take the first rule that sets them; a
     target pick changes w.target for every later rule. Fire "hold" blocks the main attack only (a later rule may still
     use the super, gadget or hypercharge); "keep" blocks the super, gadget and hypercharge only; core.quiet takes the
     fire channel with no fire at all. A rule out of scope (3v3 rules, duo / trio rules in solo) never runs.
  4. The action: move ("to", dx, dy) (kept from the decision before while the same rule wins the move channel and the
     new target is within HYST tiles of the old, and for MIN_HOLD s against any rule of the same or a lower priority:
     _steady) -> the first step of the 8-neighbour A* path (planner.path over walkable tiles,
     gas allowed only when I am in it) as move_dir 1..16 (0 = stand); a target under 0.35 tile = stand. Fire kind ->
     fire code, only when ready (super / gadget / hypercharge flags, >= 1 ammo bar for an attack); aim = the target's
     direction, led by its velocity x the shot's flight time (projectile speed from the brawler stats; none for melee);
     dist = the distance bin 0-7 of the aim point over the super range (thrown and jump supers).
Rules whose needs include perception the observation does not have (enemy ammo, enemy super ready, status effects,
match clock; NEW:* codes in the docs beyond what Mem counts) are not encoded; `coverage` lists them. In the sim these
read the true state only where the observation carries it (identity, cubes, area effects): results with such rules
are "with sim perception" (PLAN.md 4)."""
import argparse, collections, importlib, json, math, os, pkgutil, sys, time
import numpy as np
from realgame import obs_v5 as O, planner as PL
from realgame.judgment import core as C
from realgame.judgment.params import Params

_RULES_LOADED = False
HYST = 2.0                     # tiles: a rule's new move target replaces its earlier one only when this far from it
MIN_HOLD = 0.4                 # s: a move target holds this long against rules of the same or a lower priority


def load_rules():
    """import every module of judgment/rules (each registers its rules on import)"""
    global _RULES_LOADED
    if _RULES_LOADED: return C.RULES
    from realgame.judgment import rules as R
    for m in _modules(R):
        importlib.import_module("realgame.judgment.rules." + m.name)
    _RULES_LOADED = True
    return C.RULES


def _modules(R):
    """the rule modules; env RULES_ONLY=a,b loads base + only those (a helper checking its own modules)"""
    only = {x for x in os.environ.get("RULES_ONLY", "").split(",") if x}
    return [m for m in sorted(pkgutil.iter_modules(R.__path__), key=lambda m: m.name) if not only or m.name in only | {"base"}]


def _dir16(dx, dy):
    return int(round(math.degrees(math.atan2(dy, dx)) / 22.5)) % 16


class RulePlayer:
    """the judgment rules as a player (module doc). params: judgment.params.Params; noisy: the observation is the noisy
    one (planner.View's confirmed-row test); only: a set of rule ids to allow (None = all; base behaviours always run)"""

    def __init__(self, params=None, noisy=True, only=None, census=True):
        load_rules(); self.P = params or Params(); self.noisy = noisy; self.only = only
        self.order = C.ordered(); self.pri = {r.id: r.pri for r in self.order}; self.mem = {}; self.census = collections.Counter(); self.count = census
        tr = os.environ.get("RULES_TRACE"); self.trace = open(tr, "a") if tr else None
        self.errors = collections.Counter(); self.loadout = {}   # key -> {"gadget": name, "star": name} (the battle's cards)

    def reset(self, key=None):
        if key is None: self.mem.clear()
        else: self.mem.pop(key, None)

    def world(self, self8, ent, grid, cond, sub=(0.5, 0.5), key=0):
        m = self.mem.get(key)
        if m is None: m = self.mem[key] = C.Mem()
        w = C.W(self8, ent, grid, cond, sub, mem=m, noisy=self.noisy)
        w.loadout = self.loadout.get(key) or m.state.get("loadout")   # checks set it in Mem.state
        m.update(w); w.t = m.t
        return w

    def decide(self, w):
        """-> {"target": k | None, "move": .. , "fire": .., "why": {channel: (rule, reason)}, "held": [rule ids that held]}"""
        from realgame.judgment.rules.base import default_target
        w.target = default_target(w)
        out = {"target": w.target, "move": None, "fire": None, "why": {}, "held": []}
        hold = keep = False
        for r in self.order:
            if r.layer == "brawler" and r.owner != w.live: continue
            if self.only is not None and r.layer != "base" and r.id not in self.only: continue
            if not C.in_scope(r.scope, w.team): continue
            if out["move"] is not None and out["fire"] is not None and r.layer == "base": break
            try:
                d = r.fn(w, self.P)
            except Exception as ex:                    # a rule bug must not stop a battle: count it, skip the rule
                self.errors[(r.id, type(ex).__name__)] += 1
                if os.environ.get("RULES_STRICT"): raise
                continue
            if d is None: continue
            d.rule = r.id; set_any = False
            if d.target is not None and "target" not in out["why"] and r.layer != "base":
                out["target"] = w.target = int(d.target); out["why"]["target"] = (r.id, d.why); set_any = True
            if d.move is not None and out["move"] is None:
                out["move"] = d.move; out["why"]["move"] = (r.id, d.why); set_any = True
            if d.fire is not None and out["fire"] is None:
                if d.fire == "hold":
                    if not hold: hold = True; out["why"]["hold"] = (r.id, d.why); set_any = True
                elif d.fire == "keep":
                    if not keep: keep = True; out["why"]["keep"] = (r.id, d.why); set_any = True
                elif not (hold and d.fire[0] == C.ATTACK) and not (keep and d.fire[0] in (C.SUPER, C.GADGET, C.HYPER)) and self._ready(w, d.fire[0]):
                    out["fire"] = d.fire; out["why"]["fire"] = (r.id, d.why); set_any = True
            if not set_any and r.layer != "base": out["held"].append(r.id)
        if self.count:
            for ch, (rid, _) in out["why"].items(): self.census[(rid, ch)] += 1
            for rid in out["held"]: self.census[(rid, "held")] += 1
        return out

    @staticmethod
    def _ready(w, kind):
        return {C.ATTACK: w.bars >= 1 - 1e-3, C.SUPER: w.sup, C.GADGET: w.gad, C.HYPER: w.hyp}.get(kind, True)

    def _steady(self, w, dec):
        """move hysteresis: while the same rule keeps winning the move channel, keep its earlier target (shifted by my own
        move) unless the new one is more than HYST tiles from it; a rule re-picking a cover / flee tile every 0.1 s
        otherwise turns the brawler on the spot"""
        m = dec["move"]; st = w.mem.state; old = st.get("_mv")
        if m is None or m[0] != "to": st.pop("_mv", None); return m
        rid = dec["why"]["move"][0]
        if old is not None:
            ox, oy = old[1] - w.myvel[0] * C.DT, old[2] - w.myvel[1] * C.DT
            if math.hypot(ox, oy) >= 0.35 and not w.in_gas(ox, oy):
                same = old[0] == rid and math.hypot(m[1] - ox, m[2] - oy) <= HYST
                young = w.t - old[3] < MIN_HOLD and self.pri.get(rid, 9) >= self.pri.get(old[0], 9)   # no higher priority
                if same or young:
                    st["_mv"] = (old[0], ox, oy, old[3] if same else old[3]); dec["why"]["move"] = (old[0], dec["why"]["move"][1]) if young and not same else dec["why"]["move"]
                    return ("to", ox, oy)
        st["_mv"] = (rid, m[1], m[2], w.t); return m

    def action(self, w, dec):
        """a decision -> [move 0..16, fire 0..4, aim degrees 0..359, dist bin 0..7] (module doc step 4)"""
        mv = 0; f = C.NONE; aim = 0; dist = 0
        m = self._steady(w, dec)
        if m is not None and m[0] == "to":
            dx, dy = m[1], m[2]
            if math.hypot(dx, dy) >= 0.35:
                st = self._step(w, dx, dy)
                if st is not None: mv = 1 + _dir16(*st)
        fr = dec["fire"]
        if fr is not None:
            kind, a, dd = fr; f = int(kind)
            k = dec["target"] if a is None else a
            if isinstance(k, (int, np.integer)):
                x, y = self._lead(w, int(k), kind); aim = int(round(math.degrees(math.atan2(y, x)))) % 360
                dd = dd if dd is not None else math.hypot(x, y) / max(w.srng if kind == C.SUPER else w.rng, 1.0)
            elif k is not None:
                x, y = k; aim = int(round(math.degrees(math.atan2(y, x)))) % 360
                dd = dd if dd is not None else math.hypot(x, y) / max(w.srng if kind == C.SUPER else w.rng, 1.0)
            dist = int(np.clip(math.floor((dd or 0.0) * 8), 0, 7))
        return [mv, f, aim, dist]

    @staticmethod
    def _lead(w, k, kind):
        """aim point of enemy row k: its position + velocity x flight time (projectile speed, tiles / s; none for melee)"""
        x, y = w.xy[k]
        if kind == C.ATTACK and not w.c[7] > 0.5:          # cond 7 = my attack is melee
            v = float(w.c[3]) * 4000.0 / 300.0                # cond 3 = projectile speed / 4000 (units / s)
            if v > 1.0:
                t = math.hypot(x, y) / v; x, y = x + w.vel[k, 0] * t, y + w.vel[k, 1] * t
        return float(x), float(y)

    @staticmethod
    def _step(w, dx, dy):
        """(sx, sy) of the next path step toward (dx, dy), or the straight line when no path"""
        G = w.g.shape[0]; r, c = w._cell(dx, dy); r, c = int(np.clip(r, 0, G - 1)), int(np.clip(c, 0, G - 1))
        walk = PL._WALK[w.g] | (w.poison if w.poison[PL._C, PL._C] else False)
        if (r, c) == (PL._C, PL._C): return dx, dy
        p = PL.path(walk, (PL._C, PL._C), (r, c))
        if not p or len(p) < 2: return dx, dy
        # walk toward the farthest path tile still in a straight line from my tile (fewer zig-zags), at most 3 ahead
        j = min(len(p) - 1, 3)
        while j > 1 and any(not walk[pr, pc] for pr, pc in _line((PL._C, PL._C), p[j])): j -= 1
        tr, tc = p[j]
        return float(w.ox[tr, tc]), float(w.oy[tr, tc])

    def act(self, self8, ent, grid, cond, sub=(0.5, 0.5), key=0):
        w = self.world(self8, ent, grid, cond, sub, key); self._last_w = w
        d = self.decide(w); a = self.action(w, d)
        w.mem.last_rule = d["why"].get("move", ("", ""))[0]
        if a[1]: w.mem.last_fire[a[1]] = w.t
        return a, d

    def act_batch(self, o, s, ids, meta=None):
        """one poll: o = ObsV5.build(...) rows, s = policy_s rows (self | cond | intent), ids = agent keys, meta = env.last_meta
        (my position for the in-tile offset) -> (B, 4) int actions"""
        out = np.zeros((len(ids), 4), np.int64); N = O.N_SELF
        for b, key in enumerate(ids):
            sub = ((float(meta[b, 0]) % PL.TILE) / PL.TILE, (float(meta[b, 1]) % PL.TILE) / PL.TILE) if meta is not None and b < len(meta) else (0.5, 0.5)
            a, d = self.act(o["self"][b], o["ent"][b], o["grid"][b], s[b, N:N + O.N_COND], sub, key=int(key))
            out[b] = a
            if self.trace is not None:                 # RULES_TRACE=<file>: one line per decision (debugging a battle)
                w = self._last_w
                self.trace.write(json.dumps({"key": int(key), "t": round(w.t, 1), "hp": round(w.hp, 2), "bars": round(w.bars, 2),
                    "foes": [[round(float(w.xy[k, 0]), 1), round(float(w.xy[k, 1]), 1), round(float(w.ehp[k]), 2), w.ename(k),
                             round(float(w.vel[k, 0]), 2), round(float(w.vel[k, 1]), 2)] for k in w.foes],
                    "myvel": [round(float(x), 2) for x in w.myvel],
                    "gas": None if not np.isfinite(w.gas_d) else round(w.gas_d, 1), "a": [int(x) for x in a],
                    "why": {ch: list(v) for ch, v in d["why"].items()}}) + "\n")
        return out


def _line(a, b):
    (r0, c0), (r1, c1) = a, b; n = max(abs(r1 - r0), abs(c1 - c0))
    return [(int(round(r0 + (r1 - r0) * t / n)), int(round(c0 + (c1 - c0) * t / n))) for t in range(1, n + 1)] if n else []


# ------------------------------------------------------------------ coverage
PERCEPTION_SIM = {"NEW:summon", "NEW:area_effect", "NEW:own_summon_alive", "NEW:enemy_summon", "NEW:enemy_cubes", "NEW:match_time",
                  "NEW:time_since_damage", "NEW:enemy_id", "NEW:team_mode", "NEW:mate_id", "NEW:shot_origin", "NEW:own_summon",
                  "NEW:own_summon_pos", "NEW:own_area", "NEW:class_table", "NEW:own_gadget_kind", "NEW:own_gadget_type",
                  "NEW:own_gadget", "NEW:own_star_power", "NEW:own_loadout", "NEW:own_build", "NEW:own_super_type",
                  "NEW:own_hit_landed", "NEW:own_hit_feedback"}   # what W / Mem / the battle's loadout stand in for


def skipped():
    """{rule id: reason} of the rules a module chose not to encode (its SKIPPED)"""
    from realgame.judgment import rules as R
    out = {}
    for m in _modules(R): out.update(getattr(importlib.import_module("realgame.judgment.rules." + m.name), "SKIPPED", {}))
    return out


def coverage(brawler=None):
    """{"encoded": [...], "skipped": [...], "needs_new": [...], "not_yet": [...], "3v3": [...]} rule ids of rules.csv
    (brawler: only its file and the shared files); skipped = a module's SKIPPED (with its reason); needs_new = a NEW:*
    perception code outside PERCEPTION_SIM (files nobody has encoded yet)"""
    load_rules(); enc = {r.id for r in C.RULES if r.layer != "base"}; out = collections.defaultdict(list); sk = skipped()
    for rid, r in C.index().items():
        if brawler and r["layer"] == "brawler" and r["file"] != brawler: continue
        if rid in sk and rid not in enc: out["skipped"].append(rid); continue
        scope = r["scope"].lower().replace(" ", "")
        new = [x.strip() for x in r["needs"].split(",") if x.strip().startswith("NEW:") and x.strip().split()[0] not in PERCEPTION_SIM]
        if rid in enc: out["encoded"].append(rid)
        elif "3v3" in scope and not any(s in scope for s in ("all", "showdown", "duo", "trio", "solo")): out["3v3"].append(rid)
        elif new: out["needs_new"].append(rid)
        else: out["not_yet"].append(rid)
    return out


def coverage_table():
    """per file (shared files and brawlers with any encoded rule): encoded / needs_new / not_yet counts"""
    load_rules(); enc = {r.id for r in C.RULES if r.layer != "base"}; per = collections.defaultdict(collections.Counter)
    cov = coverage(); kind = {rid: k for k, v in cov.items() for rid in v}
    for rid, r in C.index().items(): per[r["file"]][kind[rid]] += 1
    return {f: dict(c) for f, c in sorted(per.items()) if c["encoded"] or f in {r["file"] for r in C.index().values() if r["layer"] == "shared"}}


# ------------------------------------------------------------------ battles (stage 0 of the tuning plan)
def run_battles(a):
    """player 0 = the rule player, the rest native AI, a.battles battles on a.n instances; one row per battle"""
    from realgame import env_v5 as E
    P = Params.load(a.params) if a.params else Params()
    rp = RulePlayer(P)
    out = a.out or os.path.join(E.WORK, "rule_battles"); os.makedirs(out, exist_ok=True)
    bf0 = E.make_battle_fn(agents=1, p_team=0.0 if a.solo else 0.5)
    left = [a.battles]

    def bf(rng, i):
        if left[0] <= 0: return None
        left[0] -= 1; cfg = bf0(rng, i)
        if a.brawler:                                    # the agent's slot plays --brawler; the native AI keeps its random picks
            from nbpc import diversity as D
            br = list(cfg["tag"]["chr"]); br[cfg["ctl"][0]] = a.brawler
            div = dict(cfg["div"]); dv = D.make_div(chr=br); div["chr"], div["skin"] = dv["chr"], dv["skin"]
            cfg = {**cfg, "div": div, "tag": {**cfg["tag"], "chr": br}}
        cfg["tag"]["intent"] = "none"
        return cfg
    env = E.Env(a.n, bf, ticks=2, fair=True, max_ticks=6000, verbose=True, tag="rules%d" % os.getpid())
    ob = O.ObsV5(noise=O.NOISE if a.noise else None, seed=a.seed); n_ep = 0; rows = []; t0 = time.time()
    try:
        while True:
            obs, ids, _ = env.poll(min_ready=1, max_wait=0.003)
            for r in env.episodes[n_ep:]:
                row = {"t": round(time.time() - t0, 1), "brawler": a.brawler, "params": a.params,
                       **{k: v for k, v in r.items() if k not in ("terms", "sliders")},   # the env's episode row: rank, beh, tag ...
                       "census": {"%s/%s" % k: v for k, v in rp.census.most_common()}, "rule_errors": {"%s/%s" % k: v for k, v in rp.errors.items()}}
                rows.append(row); rp.census.clear(); rp.reset()
                open(os.path.join(out, "rule_battles.jsonl"), "a").write(json.dumps(row) + "\n")
            n_ep = len(env.episodes)
            if all(s.state == "idle" for s in env.I): break
            if not len(ids): continue
            o = ob.build(obs["vec"], obs["grid"], env.last_meta, ids, who=env.last_who); s = E.policy_s(env, ids, o)
            env.send(ids, rp.act_batch(o, s, ids, env.last_meta))
    finally:
        env.close()
    print("%d battles -> %s" % (len(rows), out))
    for r in rows: print("  rank %s  %s  rules %d  errors %d" % (r.get("rank"), r["tag"].get("loc"), len(r["census"]), sum(r["rule_errors"].values())))
    return rows


# ------------------------------------------------------------------ rule scene checks
def scene(me, foes=(), mates=(), vel=None, **kw):
    """synthetic rows of one agent (planner.synth) with live names: foes / mates = [(dx, dy), hp, live name or None,
    wall, new]; vel = {foe index: (vx, vy) tiles / s}; me = live name; the rest as planner.synth (hp, ammo, sup, inbush,
    grid, boxes, cubes, team, left, mycubes, sub). gadget / hyper = True: self 3 / 4 (ready)"""
    cv = lambda rows: [tuple(r[:2]) + ((C.code(r[2]) if r[2] else None),) + tuple(r[3:]) for r in rows]
    gad, hyp = kw.pop("gadget", False), kw.pop("hyper", False)
    if isinstance(kw.get("grid"), dict): kw["grid"] = grid_of(**kw["grid"])
    self8, ent, g, cond = PL.synth(foes=cv(foes), mates=cv(mates), me=C.code(me), **kw)
    self8[3], self8[4] = float(gad), float(hyp)
    for i, v in (vel or {}).items(): ent[i, O.VEL:O.VEL + 2] = np.asarray(v, np.float32) / C.TICKS_S   # tiles / tick
    return self8, ent, g, cond


def grid_of(**cls):
    """(25, 25) floor grid with tiles of other seg classes at (dx, dy) tile offsets from me: grid_of(bush=[(2, 0), (2, 1)],
    indestructible=[(1, -1)], poison=[...]); a class's tile list may hold (dx0, dy0, dx1, dy1) boxes too (inclusive).
    "wall" = indestructible. Note planner.View counts a bush / gas / edge tile only with a same-class 4-neighbour."""
    g = np.full((O.G, O.G), PL._S("floor"), np.uint8)
    for name, tiles in cls.items():
        k = PL._S("indestructible" if name == "wall" else name)
        for t in tiles:
            x0, y0, x1, y1 = (t if len(t) == 4 else (t[0], t[1], t[0], t[1]))
            g[PL._C + min(y0, y1):PL._C + max(y0, y1) + 1, PL._C + min(x0, x1):PL._C + max(x0, x1) + 1] = k
    return g


def run_checks(verbose=False):
    """every module's CHECKS: [dict(rule=id, me=live name, scene=dict(scene kwargs), expect=channel, steps=1, mem={})] with
    expect = "move" / "fire" / "target" / "hold" (the rule must set that channel), "held" (it fires and sets nothing),
    "none" (it must not fire); the rule plays alone (RulePlayer(only={rule})), with the base behaviours behind it;
    steps = decisions on the same scene (memory); mem = Mem attributes set before the last decision (timers, state);
    loadout = {"gadget": name, "star": name} (also read from mem state "loadout"); expect "keep" = the rule kept the
    super / gadget; "fire" passes on a shot or a keep by the rule"""
    from realgame.judgment import rules as R
    n = 0; bad = []
    for m in _modules(R):
        mod = importlib.import_module("realgame.judgment.rules." + m.name)
        for c in getattr(mod, "CHECKS", ()):
            rp = RulePlayer(noisy=False, only={c["rule"]}); key = ("chk", n)
            if c.get("loadout"): rp.loadout[key] = c["loadout"]
            rows = scene(c["me"], **c.get("scene", {}))
            for i in range(c.get("steps", 1)):
                if i == c.get("steps", 1) - 1 and c.get("mem"):
                    mm = rp.mem.setdefault(key, C.Mem())
                    for k2, v2 in c["mem"].items():
                        if k2 == "timers": mm.timers.update({t: mm.t + C.DT - v for t, v in v2.items()})   # {key: s ago}
                        elif k2 == "state": mm.state.update(v2)
                        else: setattr(mm, k2, v2)
                a, d = rp.act(*rows, key=key)
            assert not rp.errors, (c, dict(rp.errors))
            ex = c["expect"]; got = {ch: v[0] for ch, v in d["why"].items()}
            if ex == "none": ok = c["rule"] not in got.values() and c["rule"] not in d["held"]
            elif ex == "held": ok = c["rule"] in d["held"]
            elif ex == "fire": ok = c["rule"] in (got.get("fire"), got.get("keep"))   # its fire decision: a shot, or keeping the super
            else: ok = got.get(ex) == c["rule"]
            if not ok: bad.append("check %s (%s) expected %s, got %s held %s" % (c["rule"], m.name, ex, d["why"], d["held"]))
            n += 1
            if verbose: print("  ok %-34s %-6s %s" % (c["rule"], ex, d["why"].get(ex, ("", ""))[1]))
    assert not bad, "%d of %d checks failed:\n%s" % (len(bad), n, "\n".join(bad))
    return n


# ------------------------------------------------------------------ self-check
def _check():
    load_rules()
    idx = C.index(); n_enc = sum(r.layer != "base" for r in C.RULES)
    for r in C.RULES:                                      # every registered rule is in the docs' index with its priority
        if r.layer == "base": continue
        assert r.id in idx and int(idx[r.id]["pri"][1:]) == r.pri, r.id
    rp = RulePlayer(noisy=False)
    syn = PL.synth
    # base: an enemy in range -> attack it, keep the band; no enemy, a box -> farm it; in the gas -> out
    a, d = rp.act(*syn(foes=[((5, 0), 1.0, "Sniper")], me="Sniper"), key=1)
    assert a[1] == C.ATTACK and abs(((a[2] + 180) % 360) - 180) < 5, (a, d)
    a, d = rp.act(*syn(boxes=[(4, 0)], me="Sniper"), key=2)
    assert a[0] == 1 + 0 and a[1] == 0, (a, d)               # walks E to the box
    g = np.full((O.G, O.G), PL._S("floor"), np.uint8); g[:, :14] = PL._S("poison")
    a, d = rp.act(*syn(grid=g, me="Sniper"), key=3)
    assert d["why"]["move"][0] in ("base_gas",) or d["why"]["move"][0] in idx, d
    assert a[0] in (1 + 15, 1, 1 + 1), a                     # E out of the gas (a little N / S of E is fine)
    # every rule runs without an error on a spread of synthetic scenes, for its own brawler
    scenes = [dict(foes=[((5, 0), 1.0, "Sniper")]), dict(foes=[((2, 1), 0.3, "BullDude"), ((6, -3), 0.9, None)], hp=0.35),
              dict(foes=[((8, 0), 0.6, "ShotgunGirl", True)], mates=[((-2, 1), 0.5)], team=2, sup=True),
              dict(foes=[((3, 0), 1.0, "Undertaker"), ((4, 1), 0.2, "Crow")], ammo=0.3, inbush=True, sup=True),
              dict(cubes=[(2, 2)], boxes=[(-5, 3)], mycubes=3), dict(foes=[((10, 4), 0.15, "Sniper")], left=2, sup=True)]
    owners = sorted({r.owner for r in C.RULES if r.layer == "brawler"})
    strict = RulePlayer(noisy=False); n = 0
    for name in owners + ["Piper"]:
        cn = C.code(name)
        try: O.brawler_stats(cn)
        except Exception: continue
        for i, sc in enumerate(scenes):
            for k in range(3):                               # 3 decisions: memory paths run
                a, d = strict.act(*syn(me=cn, **sc), key=(name, i))
                assert 0 <= a[0] <= 16 and 0 <= a[1] <= 4 and 0 <= a[2] < 360 and 0 <= a[3] <= 7, (name, a)
                n += 1
    assert not strict.errors, "rule errors: %s" % dict(strict.errors)
    # act_batch on stacked rows (the env path): same actions as act() one by one
    rows = [syn(foes=[((5, 1), 0.6, "Sniper")], me="Sniper"), syn(foes=[((3, -2), 1.0, "BullDude")], me="ShotgunGirl", sup=True)]
    o = {"self": np.stack([r[0] for r in rows]), "ent": np.stack([r[1] for r in rows]), "grid": np.stack([r[2] for r in rows])}
    sv = np.zeros((2, O.N_S), np.float32); sv[:, :O.N_SELF] = o["self"]; sv[:, O.N_SELF:O.N_SELF + O.N_COND] = [r[3] for r in rows]
    meta = np.array([[150.0, 150.0], [150.0, 150.0]])
    A = RulePlayer(noisy=False).act_batch(o, sv, [7, 8], meta); B = RulePlayer(noisy=False)
    assert A.shape == (2, 4) and all(list(A[i]) == B.act(*rows[i], key=k)[0] for i, k in enumerate((7, 8))), A
    # knobs reach the rules: at 45 % hp fund_reset (cutoff 0.4) holds still at the start set and fires with the shared self
    # hp knob at +0.15 (cutoff 0.55)
    if any(r.id == "fund_reset" for r in C.RULES):
        sc = scene("Piper", foes=[((6, 0), 1.0, "Colt")], hp=0.45, grid=grid_of(wall=[(2, -1, 2, 1)]))
        got = lambda P: RulePlayer(P, noisy=False, only={"fund_reset"}).act(*sc, key=0)[1]["why"].get("move", ("",))[0]
        assert got(Params()) != "fund_reset" and got(Params({"shared | self hp cutoff": 0.15})) == "fund_reset"
    nchk = run_checks()
    cov = coverage()
    print("%d rule scene checks ok" % nchk)
    print("rule_player ok: %d rules encoded (%d decisions on %d brawlers' scenes, no errors); docs: %d rules, %d need perception the "
          "sim lacks, %d 3v3 only, %d skipped with a reason, %d not encoded yet" % (n_enc, n, len(owners) + 1, len(idx), len(cov["needs_new"]),
          len(cov["3v3"]), len(cov["skipped"]), len(cov["not_yet"])))
    for k, v in sorted(strict.census.items(), key=lambda kv: -kv[1])[:12]: print("  %-34s %-6s %d" % (k[0], k[1], v))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--coverage", action="store_true"); ap.add_argument("--brawler", default="", help="codename (battles) / live name (coverage)")
    ap.add_argument("--battles", type=int, default=0); ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--params", default=""); ap.add_argument("--out", default=""); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--solo", type=int, default=1, help="1 = solo Showdown only"); ap.add_argument("--noise", type=int, default=1)
    a = ap.parse_args()
    if a.coverage:
        if a.brawler:
            sk = skipped()
            for k, v in coverage(a.brawler).items():
                print("%-10s %3d" % (k, len(v)))
                for rid in sorted(v): print("    %-36s %s" % (rid, sk.get(rid, "")))
        else:
            for f, c in coverage_table().items(): print("%-28s %s" % (f, c))
        return
    if a.battles:
        run_battles(a); return 0
    _check()


if __name__ == "__main__":
    sys.exit(main())
