"""Live check of the host / env round (one boot, random agents, always teams):
  1. team reward (Env._finish_step hold-back): teammates' final transitions share team_place == (n - best member rank) / (n - 1), n = the battle's players
     (10 solo / duo, 12 trio: half the team battles are the real Trio Showdown);
  2. area effects (nbhost_rl encode.c item feature 4: 1 = bomb / enemy area, -1 = my team's area) reach the observation;
  3. generated maps (--gen k instances on $SIM_WORK/genmaps) play without restarts;
  4. teammate respawn (host, 17 s): knock-outs with a living mate come back at a mate's position, play on (can be
     knocked out again), dead steps carry terms["dead"] = 1 and a zero observation;
  5. HUD (obs_v5 noisy path, measured hud_ui.npy): tiles hidden live match the measured chance;
  6. live map: destroyed walls / bushes leave the slider masks (Env.MAP_EVERY) and read as open in the observation grid;
  7. cubes held (cubes_total) drop to 0 at a team knock-out (and the brawler's max HP by 400 per cube); half the battles
     are played by the native AI (cfg native_ctl), which collects cubes;
  8. area effects carry a radius (> 0) and a kind (harms / helps / slows me) in the observation;
  9. gas margin (env_v5.gas_margin from the latched storm step NbeResp.reserved[0], slider gas_safe) < 0 exactly where
     the host flags in_gas;
 10. power level 11 (#22 wiki findings: +10 % HP per level, since 05/09/23): a player in play has max HP = 2 x its
     characters.csv Hitpoints + 400 per cube held, from the spawn on and after every respawn (HP_OFF: brawlers
     with another form, not checked).
python -m checks.live_check --n 2 --minutes 8 [--gen 1]
python -m checks.live_check --check      (no host: the team-place grouping, the step rules and the final judging on made-up numbers)"""
import argparse, collections, contextlib, io, time, numpy as np
from realgame import env_v5 as E, obs_v5 as O
from nbpc import fair as F

RS = collections.Counter(); RD = []; RDN = []   # respawn stats; distance respawned -> nearest living mate (RDN: native-played battles)
MP = collections.Counter(); OPENED = {}; CB = collections.Counter()   # live map; battle -> {tile index: now open}; cubes
NB = collections.Counter()   # steps per battle size (players)
GS = collections.Counter()   # 9: alive player-steps, in gas, margin < 0 agrees with in_gas
HP = collections.Counter(); HPB = collections.Counter()   # 10: player-steps in play, at 2x; brawlers off it
HP_OFF = None            # hp_off(), set by run() (reads the game tables)
LV = 2.0                 # power 11 = 1 + 10 x 10 % (env.c my_root scales damage by the same 2)
CUBE_HP = 400            # max HP per cube held
MATE_NEAR = 600          # 4: a respawn lands within this of a living mate
GRID_C = 12              # 6: the observation grid's centre tile (25 x 25 window)


def hp_off():
    """brawlers that play part of a battle as another form with its own Hitpoints (characters.csv Pet = an env_v5.forms
    row): Meg (in her mech MechaDudeBig from the spawn on, a game rule, issue #6), Bonnie, Moe, Kaze"""
    return {n for n in E.heroes() if O.D.table("characters.csv")[n][1].get("Pet") in set(E.forms())}


def max_hp_at(hitpoints, cubes):
    """10: max HP at power 11 of a brawler with characters.csv `hitpoints` holding `cubes` cubes"""
    return LV * hitpoints + CUBE_HP * cubes


def _cubes(s, r, n, prev):
    """7: knock-outs into respawn with cubes held drop them all and the max HP they gave"""
    for p in range(n):
        if r.pl[p].reserved[3] > 0 and p not in prev and s.held.get(p, (0, 0))[0] > 0:
            c0, m0 = s.held[p]; CB["out_with_cubes"] += 1; CB["dropped"] += int(r.pl[p].cubes_total == 0)
            CB["max_hp_ok"] += int(r.pl[p].max_hp == m0 - CUBE_HP * c0); CB["cubes_step_neg"] += int(r.pl[p].cubes < 0)
        s.held[p] = (int(r.pl[p].cubes_total), int(r.pl[p].max_hp))


def _max_hp(s, r, n):
    """10: max HP at power 11 of every player in play (not respawning, not a form brawler)"""
    for p in range(n):
        pl, nm = r.pl[p], s.cfg["tag"]["chr"][p]
        if not pl.alive or pl.eliminated or pl.reserved[3] > 0 or nm in HP_OFF: continue
        want = max_hp_at(int(O.D.table("characters.csv")[nm][1]["Hitpoints"]), int(pl.cubes_total))
        HP["n"] += 1; HP["ok"] += int(pl.max_hp == want); HP["back"] += int(p in getattr(s, "back", set()))
        if pl.max_hp != want: HPB[nm] += 1


def _gas(s, r, n):
    """9: gas margin vs the host's in_gas flag"""
    for p in range(n):
        pl = r.pl[p]
        if pl.alive and not pl.eliminated and pl.reserved[3] <= 0:
            m = E.gas_margin(pl.x, pl.y, int(r.reserved[0]), s.W, s.H)[0]
            GS["n"] += 1; GS["in_gas"] += int(pl.in_gas > 0); GS["match"] += int((pl.in_gas > 0) == (m < 0))


def _respawns(s, r, n, g, prev):
    """4: the players back from respawn this step (distance to the nearest living mate), out again after one, waiting"""
    for p in prev:
        if r.pl[p].reserved[3] == 0 and not r.pl[p].eliminated and r.pl[p].alive:   # a wipe: hp 0 a step before eliminated
            m = [np.hypot(r.pl[q].x - r.pl[p].x, r.pl[q].y - r.pl[p].y) for q in range(n) if q != p and g[q] == g[p] and r.pl[q].alive and r.pl[q].reserved[3] == 0]
            (RDN if s.cfg.get("native_ctl") else RD).append(min(m) if m else -1); s.back = getattr(s, "back", set()) | {p}
    for p in getattr(s, "back", set()) - prev:
        if r.pl[p].reserved[3] > 0 or r.pl[p].eliminated: RS["again"] += 1; s.back.discard(p)   # out again after a respawn
    for p in range(n): RS["wait_steps"] += int(r.pl[p].reserved[3] > 0)


def _live_map(s, old, b0, sl):
    """6: Env refreshed the slider masks from the live tiles: covers / bushes gone leave the masks, the opened tiles are
    remembered for the grid check (OPENED)"""
    lut = O._tile_lut(); seg = lambda t: lut[np.clip(np.asarray(t) % 1000000 + 1, 0, 255)]
    a0, a1 = seg(old), seg(s.map_tiles); MP["refresh"] += 1
    cov = np.isin(np.arange(len(O.SEG)), E._COVER + [O.SEG.index("bush")])
    gone = cov[a0] & ~cov[a1]; MP["cover_or_bush_gone"] += int(gone.sum()); MP["bush_gone"] += int(((a0 == O.SEG.index("bush")) & ~(a1 == O.SEG.index("bush"))).sum())
    want = E.slider_map({}, s.map_tiles, s.W, s.H)
    MP["masks_live"] += int(np.array_equal(want["bush"], sl["bush"]) and np.array_equal(want["nearcover"], sl["nearcover"]))
    op = OPENED.setdefault(b0, {}); op.update({int(k): int(s.map_tiles[k]) for k in np.nonzero(gone)[0]})


class T(E.Env):
    """the env of the check: each host step's response r read for checks 4, 6, 7, 9 and 10 around Env's own step"""
    bg = {}; bl = {}
    def _finish_step(self, i, r):
        s = self.I[i]; g = s.cfg["tag"]["groups"]; prev = set(getattr(s, "wprev", set())); n = E.tag_n(s.cfg["tag"]); NB[n] += 1
        _cubes(s, r, n, prev); _max_hp(s, r, n); _gas(s, r, n)
        old = s.map_tiles
        _respawns(s, r, n, g, prev)
        b0, sl = s.battle, s.sl; MP["map_reads"] += int(r.map_written)
        super()._finish_step(i, r)
        if s.map_tiles is not old and old is not None: _live_map(s, old, b0, sl)
    def _start_battle(self, i, r):
        super()._start_battle(i, r); tag = self.I[i].cfg["tag"]; self.bg[self.I[i].battle] = tag["groups"]; self.bl[self.I[i].battle] = tag["loc"]
        self.I[i].held = {}


def item_rows(it, area):
    """2: the item rows (B, IT_K, IT_F) of a poll counted into area: enemy / bomb areas, my team's, cubes, other"""
    on = it[..., 0] > 0.5; area["enemy_or_bomb"] += int((on & (it[..., 4] > 0.5)).sum()); area["mine"] += int((on & (it[..., 4] < -0.5)).sum())
    area["cube"] += int((on & (it[..., 3] > 0.5)).sum()); area["other"] += int((on & (abs(it[..., 4]) < 0.5) & (it[..., 3] < 0.5)).sum())


def _observe(env, ob, obs, ids, area, HUD):
    """checks 2, 4 (dead rows are zero), 5 (HUD), 6 (opened tiles in the grid) and 8 (area radius / kind) on one poll"""
    it = obs["vec"][:, F.IT0:F.IT0 + F.IT_K * F.IT_F].reshape(len(ids), F.IT_K, F.IT_F)
    dd = env.dead(ids); RS["dead_obs"] += int(dd.sum()); RS["dead_obs_nonzero"] += int(np.abs(obs["vec"][dd]).sum(1).astype(bool).sum())
    item_rows(it, area)
    cl = O.from_state2(obs["vec"], obs["grid"], env.last_meta); c = cl["grid"]; n_ = ob.build(obs["vec"], obs["grid"], env.last_meta, ids)["grid"]
    ae = cl["ent"][..., 1 + O.ENT.index("enemy_area_effect")] + cl["ent"][..., 1 + O.ENT.index("teammate_area_effect")] > 0.5   # 8
    area["rows"] += int(ae.sum()); area["radius>0"] += int((cl["ent"][..., O.RAD] > 0)[ae].sum())
    for k, nm in enumerate(("harms", "helps", "slows")): area[nm] += int((cl["ent"][..., O.RAD + 1 + k] > 0.5)[ae].sum())
    for b, aid in enumerate(ids):                    # 6: an opened tile in the window reads as its live tile in grid channel 0
        op = OPENED.get(int(aid) >> 4)
        if not op or not obs["grid"][b].any(): continue
        W_, H_ = int(env.last_meta[b, 3]), int(env.last_meta[b, 4]); tx, ty = int(env.last_meta[b, 0]) // 300, int(env.last_meta[b, 1]) // 300
        for k, tid in op.items():
            gx, gy = k % W_ - tx + GRID_C, k // W_ - ty + GRID_C
            if 0 <= gx < 25 and 0 <= gy < 25: MP["grid_open_ok" if obs["grid"][b, 0, gy, gx] == tid % 1000000 + 1 else "grid_open_bad"] += 1
    vis = c != O.UNKNOWN; HUD["hidden"] += int((vis & (n_ == O.UNKNOWN)).sum()); HUD["expect"] += float(O.hud_p(env.last_meta)[vis].sum()); HUD["vis"] += int(vis.sum())


def run(a):
    """boot a.n instances, play random agents (team battles, half of them by the native AI) for a.minutes -> (env, the
    final transitions, agent-steps, item rows, HUD counts)"""
    global HP_OFF
    HP_OFF = hp_off()
    gen = E.use_genmaps(a.gen) if a.gen else None
    bf = E.make_battle_fn(10, p_team=1.0, gen=gen, p_gen=1.0)
    def battle_fn(rng, i):   # every other battle the native AI plays the agents (observed as usual): it collects cubes (check 7)
        cfg = bf(rng, i); cfg["native_ctl"] = rng.random() < 0.5; return cfg
    env = T(a.n, battle_fn, ticks=2, fair=True, max_ticks=4000)
    rng = np.random.default_rng(1); ob = O.ObsV5(noise=dict(O.NOISE, latency=(0, 0)), seed=1)  # no latency: compare with the same frame
    HUD = collections.Counter(); t0 = None; fins = []; steps = 0; area = collections.Counter()
    try:
        while t0 is None or time.time() - t0 < a.minutes * 60:
            obs, ids, tr = env.poll(min_ready=1, max_wait=0.01)
            fins += [t for t in tr if t[2]]; RS["dead_tr"] += sum(1 for t in tr if t[3].get("dead"))
            if not len(ids): continue
            _observe(env, ob, obs, ids, area, HUD)
            t0 = t0 or time.time(); B = len(ids); steps += B
            env.send(ids, np.stack([rng.integers(0, 17, B), rng.integers(0, 3, B), rng.integers(0, 360, B), rng.integers(0, 8, B)], 1))
    finally:
        env.close()
    return env, fins, steps, area, HUD


def team_finals(fins, bg):
    """1: the final transitions of grouped players -> ({(battle, group): [(team_place, rank, place)]}, finals without a
    team_place (a crashed battle: own placement only))"""
    grp = collections.defaultdict(list); nogroup_final = 0
    for aid, rew, fin, t, rank in fins:
        b, p = aid >> 4, aid & 15; g = bg.get(b)
        if g is None or not g[p]: continue
        if "team_place" not in t: nogroup_final += 1; continue      # crashed battle: own placement only
        grp[(b, g[p])].append((t["team_place"], rank, t["place"]))
    return grp, nogroup_final


def team_match(grp, bg):
    """1: teammates share one team_place; a full team's is (n - best member rank) / (n - 1) -> (rank match, full teams, mismatch)"""
    n_ok = n_full = bad = 0
    for k, v in grp.items():
        tps = {round(x[0], 6) for x in v}; assert len(tps) == 1, ("teammates differ", k, v)
        b, gid = k; size = sum(1 for x in bg[b] if x == gid)
        if len(v) == size:
            n_full += 1; best = min(x[1] for x in v)
            n = len(bg[b])
            if abs(v[0][0] - (n - best) / (n - 1.0)) < 1e-6: n_ok += 1
            else: bad += 1; print("MISMATCH", k, v)
    return n_ok, n_full, bad


def judge(env, fins, steps, area, HUD, gen):
    """the report and the asserts of checks 1-10 on a finished run (the module counters, run()'s results)"""
    grp, nogroup_final = team_finals(fins, env.bg)
    n_ok, n_full, bad = team_match(grp, env.bg)
    mine = [x[0] for v in grp.values() for x in v]
    locs = collections.Counter(env.bl.values()); genb = sum(c for l, c in locs.items() if not l.startswith("Survival"))
    print("steps %d battles %d episodes %d restarts %d | grouped finals %d in %d team-battles, full teams %d, rank match %d, mismatch %d, no-team_place finals %d"
          % (steps, env.stats["battles"], len(env.episodes), env.stats["restarts"], len(mine), len(grp), n_full, n_ok, bad, nogroup_final))
    print("steps by battle size (players):", dict(NB))
    assert NB[12] > 0 and NB[10] > 0, "a run needs both Duo (10 players) and Trio (12 players) battles"
    print("team_place mean %.3f min %.3f max %.3f; own place mean %.3f" % (np.mean(mine), min(mine), max(mine), np.mean([x[2] for v in grp.values() for x in v])))
    print("item rows seen (agent-steps x slots):", dict(area), "| battles on generated maps %d of %d" % (genb, len(env.bl)), "| crashes", [c.get("loc") for c in env.crashes])
    assert n_full and not bad
    assert area["mine"] > 0, "no own-team area effect seen (host encode.c not rebuilt?)"
    print("respawn:", env.resp, dict(RS), "| dist to mate at respawn: n %d median %.0f max %.0f" % (len(RD), np.median(RD) if RD else -1, max(RD) if RD else -1),
          "| final dead transitions", sum(1 for f in fins if f[3].get("dead")))
    print("native-played battles: respawns %d, > 600 from a mate %d (max %.0f; not asserted)" % (len(RDN), sum(1 for d in RDN if d > MATE_NEAR), max(RDN, default=-1)))
    if gen: assert genb > 0
    assert env.resp["out"] > 0 and env.resp["back"] > 0 and RD and max(RD) < MATE_NEAR and RS["dead_obs_nonzero"] == 0
    print("HUD: hidden %d of %d visible tiles, expected %.0f from hud_ui.npy" % (HUD["hidden"], HUD["vis"], HUD["expect"]))
    assert HUD["hidden"] > 0 and abs(HUD["hidden"] - HUD["expect"]) < 4 * HUD["expect"] ** .5 + 10   # within 4 sigma (+ 10 tiles)
    print("live map:", dict(MP), "| cubes at knock-outs:", dict(CB))
    assert MP["refresh"] > 0 and MP["cover_or_bush_gone"] > 0 and MP["masks_live"] == MP["refresh"]
    assert MP["grid_open_ok"] > 0 and MP["grid_open_bad"] <= 0.01 * MP["grid_open_ok"], "observation grid not live"
    assert CB["out_with_cubes"] > 0 and CB["dropped"] == CB["out_with_cubes"] == CB["max_hp_ok"] and not CB["cubes_step_neg"]
    print("gas margin vs in_gas:", dict(GS))
    print("max HP at power 11: %d of %d player-steps (%d after a respawn); off by brawler %s" % (HP["ok"], HP["n"], HP["back"], dict(HPB)))
    assert HP["n"] and HP["back"] and HP["ok"] == HP["n"], dict(HPB)
    assert GS["in_gas"] > 0 and GS["n"] - GS["match"] <= 0.02 * GS["in_gas"], dict(GS)
    assert area["radius>0"] > 0.8 * area["rows"] and area["harms"] > 0 and area["helps"] + area["slows"] > 0, dict(area)


def _check():
    """no host: the team-place grouping and match, the item-row counts, max HP at power 11, and judge() on a made-up run
    that passes and on runs that break one rule each"""
    from types import SimpleNamespace as NS
    bg = {1: [1, 1, 2, 2] + [0] * 6, 2: [p // 3 + 1 for p in range(12)]}   # a duo battle (10 players), a trio (12)
    fin = lambda b, p, tp, rank, **t: ((b << 4) | p, 0.0, True, {"team_place": tp, "place": 0.5, **t}, rank)
    fins = [fin(1, 0, 8 / 9, 2), fin(1, 1, 8 / 9, 4), fin(1, 2, 0.0, 10), fin(1, 3, 0.0, 9), fin(1, 5, 0.3, 5),   # 5 is alone
            fin(2, 0, 1.0, 1), fin(2, 1, 1.0, 3), ((2 << 4) | 3, 0.0, True, {"place": 0.2}, 7), fin(3, 0, 0.5, 1)]   # 3: unknown battle
    grp, nog = team_finals(fins, bg)
    assert nog == 1 and set(grp) == {(1, 1), (1, 2), (2, 1)} and grp[(1, 1)] == [(8 / 9, 2, 0.5), (8 / 9, 4, 0.5)], grp
    with contextlib.redirect_stdout(io.StringIO()) as out: assert team_match(grp, bg) == (1, 2, 1)   # (2, 1) is not a full team
    assert out.getvalue().startswith("MISMATCH (1, 2)"), out.getvalue()   # (1, 2): best 9 of 10 -> 1 / 9, not 0
    grp[(1, 2)] = [(1 / 9, 10, 0.5), (1 / 9, 9, 0.5)]; assert team_match(grp, bg) == (2, 2, 0)
    try: team_match({(1, 1): [(0.5, 2, 0.5), (0.4, 4, 0.5)]}, bg); raise AssertionError("teammates with two team places")
    except AssertionError as e: assert e.args[0][0] == "teammates differ", e
    area = collections.Counter(); it = np.zeros((2, 3, 6), np.float32)
    it[0, 0, [0, 4]] = 1, 1; it[0, 1, [0, 4]] = 1, -1; it[1, 0, [0, 3]] = 1, 1; it[1, 1, 0] = 1; it[1, 2, 4] = -1   # 1, 2: off
    item_rows(it, area); assert area == {"enemy_or_bomb": 1, "mine": 1, "cube": 1, "other": 1}, area
    assert max_hp_at(3700, 0) == 7400 and max_hp_at(3700, 3) == 8600
    def good():                                      # a made-up run that passes every rule
        for c in (RS, MP, CB, NB, GS, HP, HPB): c.clear()
        del RD[:], RDN[:]; RD.extend([120.0, 450.0]); RDN.append(900.0)
        NB.update({10: 50, 12: 40}); RS.update(again=1, wait_steps=30, dead_obs=5, dead_obs_nonzero=0)
        MP.update(map_reads=9, refresh=3, cover_or_bush_gone=4, bush_gone=1, masks_live=3, grid_open_ok=200, grid_open_bad=1)
        CB.update(out_with_cubes=2, dropped=2, max_hp_ok=2); GS.update(n=1000, in_gas=100, match=999); HP.update(n=900, ok=900, back=40)
        env = NS(bg={1: [1, 1, 2, 2, 3, 3, 4, 4, 5, 5], 2: [p // 3 + 1 for p in range(12)]}, bl={1: "Survival651", 2: "gen3_651"},
                 stats={"battles": 2, "restarts": 0}, episodes=[{}] * 22, resp={"out": 3, "back": 2, "wiped": 1}, crashes=[])
        ranks = {1: [3, 7, 1, 9, 2, 5, 10, 8, 4, 6], 2: [p + 1 for p in range(12)]}
        fins = [fin(b, p, (len(g) - min(ranks[b][q] for q in range(len(g)) if g[q] == g[p])) / (len(g) - 1.0), ranks[b][p])
                for b, g in env.bg.items() for p in range(len(g))]
        area = collections.Counter({"enemy_or_bomb": 30, "mine": 4, "cube": 9, "other": 2, "rows": 20, "radius>0": 19, "harms": 5, "helps": 2})
        return env, fins, 4000, area, collections.Counter(hidden=100, expect=110.0, vis=5000)
    def judged(run, gen=0):
        with contextlib.redirect_stdout(io.StringIO()) as out: judge(*run, gen)
        return out.getvalue()
    out = judged(good(), gen=1)
    assert "full teams 9, rank match 9, mismatch 0" in out and "battles on generated maps 1 of 2" in out, out
    breaks = [lambda e, f, s, a, h: NB.pop(12), lambda e, f, s, a, h: f.__setitem__(0, fin(1, 0, 0.5, 3)),
              lambda e, f, s, a, h: a.pop("mine"), lambda e, f, s, a, h: RD.append(700.0), lambda e, f, s, a, h: RS.update(dead_obs_nonzero=1),
              lambda e, f, s, a, h: h.update(hidden=200), lambda e, f, s, a, h: MP.update(masks_live=-1),
              lambda e, f, s, a, h: MP.update(grid_open_bad=5), lambda e, f, s, a, h: CB.update(dropped=-1),
              lambda e, f, s, a, h: HP.update(ok=-1), lambda e, f, s, a, h: GS.update(match=-10), lambda e, f, s, a, h: a.update(harms=-5),
              lambda e, f, s, a, h: e.bl.pop(2)]   # the last one: --gen without a generated-map battle
    for k, brk in enumerate(breaks):
        r = good(); brk(*r)
        try: judged(r, gen=1)
        except AssertionError: continue
        raise AssertionError("judge passed a broken run (%d)" % k)
    print("live_check --check ok: team places, item rows, max HP, judging (%d broken runs caught)" % len(breaks))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=2); ap.add_argument("--minutes", type=float, default=8)
    ap.add_argument("--gen", type=int, default=0); ap.add_argument("--check", action="store_true", help="no host: the rules on made-up numbers")
    a = ap.parse_args()
    if a.check: return _check()
    judge(*run(a), a.gen)


if __name__ == "__main__":
    main()
