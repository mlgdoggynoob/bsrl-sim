"""Randomised Showdown battles on top of nirkt's MAEnv (run in WSL after `source rl/env.sh`).

    python3 -m env_v5 --n 12 --minutes 5 --agents 10      # benchmark: random actions, one summary line + bench.jsonl
    python3 -m env_v5 --n 3 --minutes 15 --native 1 --episodes nat.jsonl && python3 -m env_v5 --norm nat.jsonl
                                                          # slider_norm factors from native-AI battles (NORM_MEASURED)

battle_fn(): every battle a random Showdown map, a random playable brawler per player (heroes()), solo / duo (5 x 2) / trio
(4 x 3: the real Trio Showdown, 12 players, a TrioShowdown location on a map of the solo pool) teams, and `agents`
policy-controlled slots (the rest = native AI). The player count n of a battle is 10 (solo, duo) or 12 (trio; `battle_n`,
tag "n"); everything per player (groups, brawlers, slider state, ranks, aux labels) is sized by it.
Solo and duo are still Solo Showdown underneath (teams only change who can hurt whom), trio is variation 38: respawn,
team-based end and cube drops are the host's. MAEnv's rank / place reward is per player ((n - rank) / (n - 1)); `Env`
holds a grouped agent's final transition until its team's rank is known and swaps in the team's place / win
(`team_ranks`). Solo players: unchanged.
Hard scenarios (scenarios.py, cfg "scenario"): Env runs the scripted set-up before MAEnv's trackers start
(_start_battle), sends the scenario's forced storm ring and events every step, ends the battle at its horizon, keeps a
trace and puts the scores / pass into the agent's episode row ("scn").
Aux-head labels (trainer --aux-w, model.Policy.aux), from the sim's true state: `Env.aux_now(ids)` at poll time (AUX
row: true positions, alive enemies, own index, gas margin, hidden enemies in bushes by sector), and the enemy damage
taken per step `te` in every transition's terms.
Intents (intent.py, behaviour design 4; on iff Env.intent_scale > 0 = trainer --intent-scale): `Env.intents(ids, o,
cond)` after the observation build gives the (B, N_INT) block of s (all zeros when off). Per agent and battle: free
(always none) or steered (p_steer); a steered agent's planner tick (every INTENT_EVERY decisions, staggered by player
index, and the decision right after an achieved end) with no active intent takes the rule planner's pick with p_plan
(Env.planner = planner.RulePlanner, trainer --p-plan; its "none" = free play), a random valid intent with p_rand_intent,
else none; at a tick with a held planner intent the planner may preempt it (planner.preempts; random intents never).
Battles tagged "intent": "plan" (evalp_plan) ask the planner at every tick; any other "intent" tag (evals, scenarios:
"none") and native-AI battles (BC) stay none. The world target is kept per agent; reward and ends are computed in
_finish_step on the true positions: reward += intent_scale x intent.step_reward, transition term "i_rew" (the scaled
part; the trainers' rew_int), episode rows "intents" {kind: [started, achieved, timeout, invalid]} (a preempted intent
has no end), "plan_rules" {rule: [picked, started, preempted]} (planner agents), "intent_mode" free | steered and terms
"i_rew". Two optional end / pay rules (trainer flags, default off): int_gas (--int-gas 1) ends an intent as invalid when I
stand in the gas or its point / tile target is in the gas (the gas wins over any goal); int_quiet (--int-quiet 1) pays no
intent reward (the potential still moves, so nothing is caught up later) for move_to / hold / farm / regroup / plain hide
while an enemy I see is within my main attack range, so the intent stream never pays for walking away from a fight
(engage, super, check_bush, avoid, hide quiet keep their pay). `Env.last_why` = per row of the last intents() call the reason of the active intent ("random" or the planner's)
or of the planner's none (replay frames). The planner's role rules' modes (intent.py "Modes": super escape, hide quiet)
are scored in _intent_step from the true state: the threat's distance / my sight of it, a main attack fired (acts fire 1
and an ammo bar spent).
Identity (obs v5.6): every poll sets `Env.last_who` = who(ids, vec), the owner player / brawler / side of each fair
observation row, read from the host's snap2 dump of that response (F_STATE; no host change) and matched to the rows by
position; obs_v5.ObsV5.build(..., who=env.last_who) turns it into the identity columns (with the identity noise).
Gadgets (obs v5.7, issue #3, off by default): make_battle_fn(gadgets=True) / with_gadgets (trainer --gadgets 1) give
every player one of its brawler's gadget cards; Env.gadget(ids) = whether the agent's gadget can be used now, from the
host's gadget state (NbeResp gad_*), for obs_v5's self 3 (ObsV5.build(..., gadget=)). The native AI's gadget use is not
in the BC labels (the controller records have no gadget calls).
Hypercharge (obs v5.8, issue #4, off by default): make_battle_fn(hyper=True) / with_hyper (trainer --hyper 1) equip every
player's hypercharge card (a brawler without one gets none); Env.hyper(ids) = whether the agent can activate it now, from
the host's hypercharge state (NbeResp hyp_*, native/loader/hyper.c), for obs_v5's self 4 (ObsV5.build(..., hyper=)).
Star powers (issue #20, off by default, no observation change): make_battle_fn(star_powers=True) / with_star_powers (trainer
--star-powers 1) give every player one of its brawler's star power cards (div "star", offline.c my_player_ctor), drawn
from the cards the star power probe found read by this build plus the ones the host re-implements and star_check confirmed
(star_audit.equipped); a brawler with none gets none. The
policy does not see which card it carries.
Shot reveal (issue #92, off by default, no observation change): with Env.shot_reveal (trainer --shot-reveal 1) the
Python visibility rules on true positions (fair_vis: the intents' hide / quiet tests and scenes, slider_terms: bush_camp /
bush_control / the visible-enemy counters, aux_now: the hidden-in-a-bush labels) reveal a brawler on a bush tile while
its main attack runs, as the host's observation already does (bush_attack_reveal.patch: env.c g_attack, encode.c):
an attack = an ammo drop between two responses, assumed to start halfway between them, running for its weapon
ActiveTime (attack_ticks; shot_reveal()). Off: a brawler in a bush stays hidden while it shoots (the shortcut before).
Gears (issue #51, off by default, no observation change): make_battle_fn(gears=True) / with_gears (trainer --gears 1) give
every player two gears of different kinds (div "gear", offline.c my_player_ctor -> gear.c), drawn from the gears its
brawler may carry (gear_boosts.csv: Rare gears all, the others the listed heroes that are not HeroDeprecated; libg's
0xae2aa4) whose effect gear_check confirmed (gear_check.LIVE); a brawler with fewer gets fewer. The policy does not see them.
"""
import argparse, collections, ctypes as C, functools, json, operator, os, sys, time
import numpy as np
from nbpc import diversity as D, proto as P, fair as FAIR
from nbpc.maenv import MAEnv
import obs_v5 as O, intent as I

SKIP_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "skip.json")   # {"brawlers": [...], "locations": [...]}


def _skip():
    return json.load(open(SKIP_FILE)) if os.path.exists(SKIP_FILE) else {}


def SC():
    import scenarios                                     # lazy: only scenario battles (cfg "scenario") use it
    return scenarios


def _off(r):
    """a csv row's Disabled flag (cards.csv writes both true and TRUE)"""
    return (r.get("Disabled") or "").lower() == "true"


@functools.lru_cache(None)
def _unlocked():
    """brawlers (characters.csv Name) with an enabled unlock card (cards.csv MetaType 0, Type unlock, Target = the brawler)"""
    return frozenset(r["Target"] for r in D._rows("cards.csv")
                     if r[next(iter(r))] and r.get("MetaType") == "0" and r.get("Type") == "unlock" and r.get("Target") and not _off(r))


def heroes():
    """playable brawlers = obs_v5.hero_names rows with an enabled unlock card (106 in this build), table order, minus
    skip.json: the battle pool. The hero_names rows without one are forms()."""
    bad = set(_skip().get("brawlers", []))
    return [n for n in O.hero_names() if n in _unlocked() and n not in bad]


def forms():
    """hero_names rows without an unlock card (9 in this build): other forms a brawler turns into in battle (Meg's mech
    MechaDudeBig, Bonnie's CannonGirlSmall, Moe's DiggerDrill, Kaze's GeishaTransformed) and the SuperNova* event
    transforms. Never picked; they keep their identity rows (a transformed Meg is still a brawler to identify)."""
    return [n for n in O.hero_names() if n not in _unlocked()]


T_CARD = 23   # cards.csv data type (gadget cards are 23xxxxxx; ids count the named rows, as nbpc.diversity.table)


@functools.lru_cache(None)
def gadget_cards():
    """brawler (characters.csv Name) -> cards.csv data ids of its gadget cards (MetaType 5, Target = the brawler). The host
    checks each request (offline.c my_player_ctor) and flags a rejected one in div_err."""
    out, k = {}, 0
    for r in D._rows("cards.csv"):
        if not r[next(iter(r))]: continue
        if r.get("MetaType") == "5" and r.get("Target") and not _off(r):
            out.setdefault(r["Target"], []).append(T_CARD * 1000000 + k)
        k += 1
    return out


def with_gadgets(cfg, rng):
    """battle cfg -> the same cfg, every player (tag "chr") with a random gadget card of its brawler (none if it has none)"""
    gc = gadget_cards(); div = dict(cfg["div"])
    div["gadget"] = [int(rng.choice(gc[b])) if gc.get(b) else 0 for b in cfg["tag"]["chr"]]
    return {**cfg, "div": div}


@functools.lru_cache(None)
def star_cards(live_only=True):
    """brawler (characters.csv Name) -> cards.csv data ids of its star power cards (MetaType 4, Target = the brawler);
    live_only: only the ones star_audit.equipped() lists (the probe saw this build read them, or star_check confirmed the
    host's re-implementation)"""
    import star_audit; eq = star_audit.equipped()
    out, k = {}, 0
    for r in D._rows("cards.csv"):
        if not r[next(iter(r))]: continue
        if r.get("MetaType") == "4" and r.get("Target") and not _off(r) and (not live_only or r["Name"] in eq):
            out.setdefault(r["Target"], []).append(T_CARD * 1000000 + k)
        k += 1
    return out


def with_star_powers(cfg, rng, live_only=True):
    """battle cfg -> the same cfg, every player (tag "chr") with a random star power card of its brawler (star_cards; none
    if it has none)"""
    sc = star_cards(live_only); div = dict(cfg["div"])
    div["star"] = [int(rng.choice(sc[b])) if sc.get(b) else 0 for b in cfg["tag"]["chr"]]
    return {**cfg, "div": div}


T_GEAR = 62   # gear_boosts.csv data type (libg 0xb05020); ids count the named rows (an unnamed row continues a gear's lists)


@functools.lru_cache(None)
def gear_rows():
    """gear_boosts.csv -> [{id, name, type (LogicType), value (ModifierValue), unit (ModifierType), rarity, all (its
    rarity is AvailableToAllBrawlers), heroes, deprecated (ExtraHerosAvailableTo rows with / without HeroDeprecated)}]"""
    allb = {r["Name"] for r in D._rows("gear_rarities.csv") if r["Name"] and r.get("AvailableToAllBrawlers", "").upper() == "TRUE"}
    out = []
    for r in D._rows("gear_boosts.csv"):
        if r["Name"]:
            out.append({"id": T_GEAR * 1000000 + len(out), "name": r["Name"], "type": int(r["LogicType"]), "value": int(r["ModifierValue"]),
                        "unit": r["ModifierType"], "rarity": r["Rarity"], "all": r["Rarity"] in allb, "heroes": [], "deprecated": []})
        if r.get("ExtraHerosAvailableTo") and out:
            out[-1]["deprecated" if r.get("HeroDeprecated", "").upper() == "TRUE" else "heroes"].append(r["ExtraHerosAvailableTo"])
    return out


def gear_ok(g, brawler):
    """libg's 0xae2aa4: the gear row may go to this brawler (all brawlers or listed, and not deprecated for it)"""
    return (g["all"] or brawler in g["heroes"]) and brawler not in g["deprecated"]


@functools.lru_cache(None)
def gear_cards(live_only=True):
    """brawler (heroes()) -> gear_boosts.csv data ids it may carry; live_only: only the gears gear_check.LIVE lists"""
    import gear_check
    rows = [g for g in gear_rows() if not live_only or g["name"] in gear_check.LIVE]
    return {b: [g["id"] for g in rows if gear_ok(g, b)] for b in heroes()}


def with_gears(cfg, rng, live_only=True, n=2):
    """battle cfg -> the same cfg, every player (tag "chr") with n (2, as in the game) distinct gears of its brawler
    (gear_cards; fewer if it has fewer). Every gear row has its own LogicType, so distinct rows are distinct kinds."""
    gc = gear_cards(live_only); div = dict(cfg["div"]); out = []
    for b in cfg["tag"]["chr"]:
        c = gc.get(b, [])
        out.append([int(x) for x in rng.choice(c, size=min(n, len(c)), replace=False)] if c else [])
    div["gear"] = out
    return {**cfg, "div": div}


def with_hyper(cfg):
    """battle cfg -> the same cfg, every player (tag "chr") with its brawler's hypercharge card (the host looks the card up;
    a brawler without one gets none). No random draw."""
    return {**cfg, "div": {**cfg["div"], "hyper": list(range(len(cfg["tag"]["chr"])))}}


NATIVE_PROFILES = ("none", "human", "hard", "brutal")   # the host's NB_BOT_PROFILE (botfx.c); none = plain native bots


def native_profiles(spec):
    """--native-profile "none,human,hard" -> ["none", "human", "hard"] (instance i plays profile [i % len]); "" -> None"""
    if not spec: return None
    ps = [p.strip() for p in spec.split(",") if p.strip()]
    bad = [p for p in ps if p not in NATIVE_PROFILES]
    if bad: raise SystemExit("--native-profile: unknown %s (one of %s)" % (bad, ", ".join(NATIVE_PROFILES)))
    return ps


def profile_env(profiles):
    """MAEnv inst_env for a profile list: instance i boots with NB_BOT_PROFILE = profiles[i % len] (None: no extra env)"""
    if not profiles: return None
    return lambda i: {"NB_BOT_PROFILE": profiles[i % len(profiles)]} if profiles[i % len(profiles)] != "none" else None


def plain_inst(profiles, i):
    """instance i plays plain native bots (evals go only to these, so their numbers stay comparable)"""
    return not profiles or profiles[i % len(profiles)] == "none"


def with_native_lead(cfg, frac):
    """battle cfg -> every native player leads its shots at frac ("native + lead"; MAEnv masks out the controlled players)"""
    return {**cfg, "lead_mask": (1 << 10) - 1, "lead_frac": float(frac)} if frac > 0 else cfg


@functools.lru_cache(None)
def hyper_brawlers():
    """brawlers (characters.csv Name) with a hypercharge card (cards.csv MetaType 6, Target = the brawler)"""
    return frozenset(r["Target"] for r in D._rows("cards.csv")
                     if r[next(iter(r))] and r.get("MetaType") == "6" and r.get("Target") and not _off(r))


def locations():
    bad = set(_skip().get("locations", []))
    return [n for n, (_, r) in D.table("locations.csv").items()
            if r.get("GameModeVariation") == "Showdown" and r.get("Disabled") != "true" and n not in bad]


SOLO_N, TRIO_N = 10, 12   # players of a Solo / Duo Showdown battle (variation 6) and of a Trio Showdown battle (variation 38, 4 x 3)
MAXN = TRIO_N             # most players of any battle: the sizes of the aux labels and of the per-player defaults


def battle_n(team_size):
    """players in a battle of this team size: 12 for trio (the real mode), else 10"""
    return TRIO_N if team_size == 3 else SOLO_N


def tag_n(tag):
    """players of the battle a cfg tag describes: tag "n", else the length of its groups, else 10 (tags of older runs / tests)"""
    tag = tag or {}
    return int(tag.get("n") or len(tag.get("groups") or ()) or SOLO_N)


def rank10(rank, n):
    """a rank of an n-player battle on the 10-player scale (1 -> 1, n -> 10): the PFSP weights and their 5.5 prior are 10-player ranks"""
    return 1 + (rank - 1) * (SOLO_N - 1.0) / (n - 1.0)


def trio_for(loc, trio, rng):
    """a trio location for the map of the solo location `loc` (the same Map; a random one of `trio` when that map has none)"""
    T = D.table("locations.csv"); m = T[loc][1]["Map"] if loc in T else None
    same = [t for t in trio if T[t][1]["Map"] == m]
    return (same or trio)[int(rng.integers(len(same or trio)))]


def trio_of(loc):
    """the trio location on the map of the solo location `loc` (first in locations.csv order), None if its map has none"""
    t = trio_locations([loc]); return t[0] if t else None


def trio_locations(locs):
    """the enabled TrioShowdown locations (locations.csv) whose map is one of the maps of `locs` (solo locations): trio battles
    play the solo pool's maps, with the 12 spawn tiles of the map's '3' layer"""
    bad = set(_skip().get("locations", [])); T = D.table("locations.csv")
    maps = {T[n][1]["Map"] for n in locs if n in T}
    return [n for n, (_, r) in T.items() if r.get("GameModeVariation") == "TrioShowdown" and r.get("Disabled") != "true"
            and n not in bad and r.get("Map") in maps]


WORK = os.path.expanduser(os.environ.get("SIM_WORK", "~/nb68/rl"))   # run outputs + generated maps (env.sh sets it)
GEN_DIR = os.path.join(WORK, "genmaps")   # framegen/genmap.py OUT --seed N: OUT/game = game files with OUT's layout
GEN_BASE = "Survival612"                              # as this location's map (genmap's default base)


def use_genmaps(n_inst, dirs=None):
    """instances 0..n_inst-1 boot from a generated map's game dir (one layout per instance, round robin); call before
    Env(). Returns {instance: dir}. On those instances location GEN_BASE plays the generated layout."""
    from nbpc import instance as NI
    if dirs is None:   # a PayloadTrack tile ('b', from a Payload source map) crashes the boot (rc 139)
        dirs = sorted(os.path.join(GEN_DIR, d, "game") for d in os.listdir(GEN_DIR)) if os.path.isdir(GEN_DIR) else []
        dirs = [d for d in dirs if "b" not in open(os.path.join(os.path.dirname(d), "layout.txt")).read()]
    NI.APK_BY_IDX.clear(); NI.APK_BY_IDX.update({i: dirs[i % len(dirs)] for i in range(n_inst)} if dirs else {})
    return dict(NI.APK_BY_IDX)


def make_battle_fn(agents=10, seed0=10_000_000, roster=None, locs=None, p_team=0.5, gen=None, p_gen=0.5, gadgets=False, hyper=False,
                   star_powers=False, gears=False):
    """gen = use_genmaps()'s {instance: dir}: there a battle plays the generated layout with probability p_gen;
    gadgets: every player gets a random gadget card of its brawler (none if it has none); hyper: every player gets its
    brawler's hypercharge card (with_hyper); star_powers: every player gets a random live star power card of its brawler
    (with_star_powers); gears: every player gets two live gears of its brawler (with_gears)"""
    roster = roster or heroes(); locs = locs or locations(); gen = gen or {}; trio = trio_locations(locs)
    seeds = iter(range(seed0, seed0 + 10 ** 9))

    def battle_fn(rng, i):
        br = [roster[int(rng.integers(len(roster)))] for _ in range(10)]
        g = gen.get(i) if i in gen and rng.random() < p_gen else None
        loc = GEN_BASE if g else locs[int(rng.integers(len(locs)))]
        if not g and i in gen and loc == GEN_BASE: loc = locs[(locs.index(loc) + 1) % len(locs)]   # shipped map not on this instance
        div = D.make_div(location=loc, chr=br)
        size = int(rng.integers(2, 4)) if rng.random() < p_team else 1
        if size == 3 and (g or not trio): size = 2          # no trio location for a generated layout / a pool without one: duo
        n = battle_n(size)
        if size == 3:                                        # the real Trio Showdown: 12 players, a trio location on a pool map
            br += [roster[int(rng.integers(len(roster)))] for _ in range(n - len(br))]
            loc = trio[int(rng.integers(len(trio)))]; div = D.make_div(location=loc, chr=br)
        groups = [0] * n                                     # group id per player, 0 = alone (host: nbhost_rl; trio: libg builds 4 x 3 itself, same ids)
        if size == 3: groups = [p // 3 + 1 for p in range(n)]   # the host's teams are players 3k..3k+2 (reserved[2] = p // 3); brawlers / ctl are random anyway
        elif size > 1:
            for k, p in enumerate(rng.permutation(n)[:n // size * size]): groups[int(p)] = k // size + 1
        if size > 1: div["team_groups"] = groups
        ctl = sorted(int(p) for p in rng.choice(n, size=agents, replace=False))
        cfg = {"seed": next(seeds), "ctl": ctl, "end": "agents", "div": div,
               "tag": {"loc": os.path.basename(os.path.dirname(g)) if g else loc, "chr": br, "team_size": size, "groups": groups, "n": n}}
        cfg = with_gadgets(cfg, rng) if gadgets else cfg   # drawn last: the rest of the battle is the same without gadgets
        cfg = with_star_powers(cfg, rng) if star_powers else cfg   # after the gadgets: their draws stay the same
        cfg = with_gears(cfg, rng) if gears else cfg               # after the star powers, for the same reason
        return with_hyper(cfg) if hyper else cfg            # no draw
    return battle_fn


SL = O.SLIDERS
_COVER = [O.SEG.index(c) for c in ("indestructible", "destructible_wall", "fragile_wall", "bouncer", "gravity", "destructible")]
_WALK = [O.SEG.index(c) for c in ("floor", "bush", "slow_tile", "fast_tile", "ice")]   # where a random move_to / hold point may be
_PL = ("x", "y", "hp", "max_hp", "damage_dealt", "bomb_damage", "damage_taken", "gas_damage", "box_damage", "cubes",
       "cubes_total", "in_gas", "kills")
_PL_GET = operator.attrgetter(*_PL)
# the host's players as int32 words (proto.Player: every field int32, reserved 4 of them): a ctypes array of them is read
# in one numpy view (_pl_words) instead of one attribute access per field and player
_PLW = C.sizeof(P.Player) // 4
_PLC = {k: getattr(P.Player, k).offset // 4 for k, _ in P.Player._fields_}   # field -> its word (reserved: its first)
_PL_FAST = _PLW * 4 == C.sizeof(P.Player) and all(t is C.c_int32 or (getattr(t, "_type_", None) is C.c_int32 and k == "reserved")
                                                   for k, t in P.Player._fields_)
_PL_COLS = [_PLC[k] for k in _PL] + [_PLC["reserved"] + 2] if _PL_FAST else None   # slider_terms' columns: _PL + team
# behaviour counters per player and battle (row["beh"]; scorecard's per-preset / slider-slope metrics), steps unless noted:
# alive, on a bush tile, hidden by a bush from an enemy whose screen it is on, enemy in range with >= 40 % hp, in gas,
# a living mate, mate 1.5-4 tiles, mate < 1 tile, mate distance (tiles, summed), visible enemy <= 12 tiles, its distance /
# own range (summed), damage dealt / 1000, box damage / 1000, then cubes held: max, at the end; then near the gas (gas_safe)
BEH = ("alive", "bush", "hidden", "engaged", "gas", "mate", "mate_band", "clump", "mate_tiles", "near", "range_ratio",
       "dealt", "box", "cubes_max", "cubes_end", "gas_near")
# per-slider factors on the terms so each is worth ~0.5 per battle at weight 1 (0.5 / mean per-battle sum of |term| per
# player, norm_from; against the 8 of place + win). Measured 2026-11-24 on the native AI (the BC target), on main after
# #34-#38 plus Trio's no respawn shield in the gas: `env_v5 --n 3 --minutes 15 --native 1` = 822 battles / 8199 player
# rows, random maps / brawlers, half in teams, then `--norm`. Re-measure when the terms or the host's rules change, or the
# policy is far from the native AI.
NORM_MEASURED = {"bush_camp": 0.2449, "collect": 0.0747, "protect": 0.3754, "retreat": 0.1932, "kite": 0.1491, "peek": 0.0537,
                 "focus": 0.0455, "aggressive": 0.0346, "third_party": 2.6454, "bush_control": 0.5798, "leash": 2.0781,
                 "gas_safe": 5.3048}


def slider_norm(spec):
    """--slider-norm: '' = all 1.0 (terms as computed), 'measured' = NORM_MEASURED, else a JSON file {slider: factor}"""
    d = {} if not spec else NORM_MEASURED if spec == "measured" else json.load(open(spec))
    return np.array([float(d.get(k, 1.0)) for k in SL])


def sample_sliders(rng, n, mode="uniform"):
    """(n, len(SL)) per-battle slider weights 0-2. uniform: U(0, 2) each (the original sampler, same draws). mix (train
    --slider-sample mix): per player 40 % uniform, 40 % a preset + N(0, 0.3) (density where people steer), 10 % an exact
    preset, 10 % sparse (all 0.5, one or two sliders at 2: single-style coverage)"""
    if mode == "uniform": return rng.uniform(0, 2, (n, len(SL)))
    names = list(O.PRESETS); w = np.zeros((n, len(SL)))
    for p in range(n):
        u = rng.random(); pre = O.preset_vec(names[int(rng.integers(len(names)))])
        if u < 0.4: w[p] = rng.uniform(0, 2, len(SL))
        elif u < 0.8: w[p] = np.clip(pre + rng.normal(0, 0.3, len(SL)), 0, 2)
        elif u < 0.9: w[p] = pre
        else: w[p] = 0.5; w[p, rng.choice(len(SL), int(rng.integers(1, 3)), replace=False)] = 2.0
    return w


def slider_map(sl, tiles, W, H):
    """sl["bush"] / sl["nearcover"] (cover within 2 tiles) / sl["walk"] (intent points) from the host's tile ids (H*W,),
    in place; Env calls it again whenever the live tiles change (a bush or wall destroyed)"""
    t = O._tile_lut()[np.clip(np.asarray(tiles).reshape(H, W) % 1000000 + 1, 0, 255)] if tiles is not None else np.zeros((H, W), np.uint8)
    cover = np.pad(np.isin(t, _COVER), 2)
    near = np.zeros((H, W), bool)
    for dy in range(5):
        for dx in range(5): near |= cover[dy:dy + H, dx:dx + W]
    sl["bush"], sl["nearcover"], sl["walk"] = t == O.SEG.index("bush"), near, np.isin(t, _WALK)
    return sl


def slider_state(tiles, W, H, brawlers, rng, n=10, w=None, mode="uniform"):
    """per-battle state of the slider rewards: weights 0-2 per player and slider (w: (len(SL),) for every player or
    (n, len(SL)); None = sample_sliders(rng, n, mode)), map masks, trackers, behaviour counters"""
    # own attack range (units); floor 600 = 2 tiles, the shortest real melee reach (Rock has no CastingRange)
    rg = [max(float(O.brawler_stats(b)[0]) * 3000, 600.0) if b else 2400.0 for b in (list(brawlers) + [None] * n)[:n]]
    w = sample_sliders(rng, n, mode) if w is None else np.broadcast_to(np.asarray(w, np.float64), (n, len(SL))).copy()
    sr = [float(O.brawler_stats(b)[12]) * 3000 if b else 0.0 for b in (list(brawlers) + [None] * n)[:n]]   # super range (units)
    at = [attack_ticks(b or None) for b in (list(brawlers) + [None] * n)[:n]]   # shot reveal (Env.shot_reveal)
    return slider_map({"w": w, "range": np.array(rg), "srange": np.array(sr),
                       "act_t": np.array(at, np.float64), "ammo": np.full(n, np.nan), "shot": np.full(n, -np.inf), "atk": np.zeros(n, bool),
                       "hid": np.zeros(n, bool), "low": np.zeros(n, bool), "hp": np.full(n, np.nan),
                       "held": np.zeros(n), "was": np.zeros(n, bool), "mhit": np.zeros(n),
                       "checked": np.zeros((n, H, W), bool), "sum": np.zeros((n, len(SL))), "sumw": np.zeros((n, len(SL))),
                       "asum": np.zeros((n, len(SL))),
                       "ret": np.zeros(n), "beh": np.zeros((n, len(BEH)))}, tiles, W, H)


def gas_margin(x, y, ring, W, H):
    """tiles from the gas edge per position (< 0 = in the gas) and the safe zone's half-size: the host's storm rule
    (env.c in_gas_tile: a tile is gas iff min(tx, ty, W-1-tx, H-1-ty) < ring), ring = the latched storm step
    (NbeResp.reserved[0], 1 tile per step)"""
    return _gas_margin(np.asarray(x), np.asarray(y), ring, W, H)


def _gas_margin(x, y, ring, W, H):
    """gas_margin on numpy x, y"""
    tx, ty = _clamp(x // 300, 0, W - 1), _clamp(y // 300, 0, H - 1)
    return np.minimum(np.minimum(tx, ty), np.minimum(W - 1 - tx, H - 1 - ty)) - ring, (np.minimum(W, H) - 1) / 2.0 - ring


TICK_MS = 50.0            # host ticks: 20 per second
ATTACK_MS = 150.0         # a main attack's ActiveTime when skills.csv has none (a one-volley shot; Mortis's dash)


@functools.lru_cache(None)
def attack_ticks(name):
    """host ticks a brawler's main attack runs: its weapon skill's ActiveTime (skills.csv: 150 ms a one-volley shot, 250
    Edgar, 650 Colt, 950 Pam; ATTACK_MS when empty or no brawler), the time the host shows it attacking from a bush"""
    if not name: return ATTACK_MS / TICK_MS
    w = O._tables()[0].get(D.table("characters.csv")[name][1].get("WeaponSkill"), {})
    return float(w.get("ActiveTime") or ATTACK_MS) / TICK_MS


def shot_reveal(sl, pl, tick, ptick, n=None):
    """(n,) bool: per player, its main attack runs at this response (Env.shot_reveal; module doc). Reads and updates
    sl["ammo"] (the last ammo), sl["shot"] (the tick its last attack started) and sets sl["atk"]. An attack = an ammo
    drop since the last response (tick ptick), started halfway between the two (the host's step is 2 ticks: a 150 ms
    shot is seen at 1 response, Edgar's 250 ms at 2, as the host's g_attack on average)"""
    n = len(sl["ammo"]) if n is None else n; a = _pl_words(pl, n)
    am = a[:, _PLC["ammo"]].astype(np.float64) if a is not None else np.array([float(pl[p].ammo) for p in range(n)])
    drop = am < sl["ammo"]                               # nan (first response) compares False
    sl["shot"] = np.where(drop, tick - 0.5 * max(tick - ptick, 0), sl["shot"]); sl["ammo"] = am
    sl["atk"] = tick - sl["shot"] < sl["act_t"]
    return sl["atk"]


def _clamp(a, lo, hi):
    """np.clip without its Python-level wrapper, the same values (a tie with a bound keeps a, so a -0.0 stays -0.0)"""
    return np.minimum(hi, np.maximum(lo, a))


def _pl_words(pl, n):
    """(n, _PLW) int32 view of pl[:n] when pl is the host's ctypes array of proto.Player, else None (any other stand-in:
    the per-attribute path)"""
    if _PL_FAST and isinstance(pl, C.Array) and pl._type_ is P.Player and n <= len(pl):
        return np.frombuffer(pl, np.int32).reshape(len(pl), _PLW)[:n]
    return None


def _pl_up(a):
    """(n,) bool per row of _pl_words: in play = alive, not eliminated, not respawning (reserved[3] <= 0)"""
    return (a[:, _PLC["alive"]] != 0) & (a[:, _PLC["eliminated"]] == 0) & (a[:, _PLC["reserved"] + 3] <= 0)


def _pl_table(pl, n):
    """slider_terms' gather: (n, len(_PL) + 1) float64 of the _PL fields + the team (reserved[2]) per player, (n,) bool
    in play (alive, not eliminated, not respawning)"""
    a = _pl_words(pl, n)
    if a is not None: return a[:, _PL_COLS].astype(np.float64), _pl_up(a)
    A = np.array([_PL_GET(q) + (q.reserved[2], q.alive and not q.eliminated and q.reserved[3] <= 0) for q in [pl[p] for p in range(n)]],
                 np.float64)
    return A[:, :-1], A[:, -1] > 0


def fair_vis(x, y, inb, W, atk=None):
    """the fair visibility of nbpc.fair on true positions (n,): screen[q, p] = p is on q's screen (camera x clamped to
    [3000, W x 300 - 3000], |dx| < 4500, -3500 < dy < 2900), sees[q, p] = and not hidden in a bush (on a bush tile,
    > 900 away, and not attacking: atk (n,) bool = its main attack runs, shot_reveal; None = never, the shortcut of
    Env.shot_reveal off); d = distances (units). The host's observation always reveals the attacker (issue #92: env.c
    g_attack, encode.c). The intents' hide / quiet tests and slider_terms use this rule"""
    return _fair_vis(x, y, inb, W, atk, np.hypot(x[None, :] - x[:, None], y[None, :] - y[:, None]))


def _fair_vis(x, y, inb, W, atk, d):
    """fair_vis with the distances d already computed"""
    camx = _clamp(x, 3000.0, W * 300 - 3000.0); ry = y[None, :] - y[:, None]
    screen = (np.abs(x[None, :] - camx[:, None]) < 4500) & (ry > -3500) & (ry < 2900)
    hid = inb if atk is None else inb & ~np.asarray(atk, bool)
    return screen, screen & ~(hid[None, :] & (d > 900)), d


_WIN = np.arange(-3, 4)   # slider_terms' bush_control window: tiles within 3


def slider_terms(sl, pl, n=None, ring=0, atk=None, world=None):
    """(n, len(SLIDERS)) slider reward terms of one env step, order SLIDERS; pl = the response's players. Units as MAEnv's terms
    (1000 damage = 1), before the weights and slider_norm. A respawning player (reserved[3] > 0) counts as out. Enemy
    damage taken `te` = damage_taken - gas_damage (the host's damage_taken includes the gas). The host reports damage per
    player, not per target, so `focus`, `protect`, `third_party` and `bush_control` use "that enemy took damage this step"
    instead of "I hit it". Bushes / cover = sl's map masks, the live tiles (Env refreshes them every MAP_EVERY steps).
      bush_camp     0.002 per step hidden by a bush from an enemy that has me on its screen, + damage dealt the step after
      collect       out of the gas: 0.2 x box damage + cubes picked up; - cubes lost (knock-out / elimination drops them)
      protect       damage dealt while a mate within 6 tiles took enemy damage in the last 10 steps (peel)
      retreat       hp regained while low (latched < 40 % until 80 %); not the respawn refill, not a cube's +hp
      kite          damage dealt taking no enemy damage, the nearest enemy >= 0.7 x own range away
      peek          damage dealt within 2 tiles of cover
      focus         damage dealt while the lowest-hp enemy in range is taking enemy damage
      aggressive    damage dealt + 0.5 per kill + 0.002 per step with an enemy in range while >= 40 % hp
      third_party   damage dealt taking none, an enemy in range taking more than I dealt
      bush_control  0.005 per bush tile first within 3 tiles this battle + damage dealt while an enemy hidden in a bush in
                    my range takes damage (checking bushes from range)
      leash         0.002 per step with the nearest living mate 1.5-4 tiles away, -0.002 under 1 tile (clumping into AoE)
      gas_safe      -0.01 per step in the gas, -0.002 per step within 2 tiles of it while the safe zone is >= 4 tiles
                    across from the centre (the endgame zone is all near the gas); ring = the latched storm step
    Also accumulates sl["beh"] (BEH). n = the battle's players (default: the rows of sl). atk = fair_vis's attackers
    (Env.shot_reveal: shot_reveal(); None = a brawler in a bush stays hidden while it shoots). world: a dict to fill with
    the true state it read, Env._world's keys but "ring" (the same arrays: Env._finish_step hands them to the intents)."""
    n = len(sl["w"]) if n is None else n
    A, alive = _pl_table(pl, n)
    x, y, hp, mhp, dealt, bomb, taken, gasd, box, cubes, held, ingas, kills, team = A.T
    was = sl["was"]; H, W = sl["bush"].shape; db = dealt + bomb; dk = db / 1000.0; idx = np.arange(n)
    te = np.maximum(taken - gasd, 0.0); ingas = ingas > 0
    d = np.hypot(x[None, :] - x[:, None], y[None, :] - y[:, None])
    both = alive[:, None] & alive[None, :]; same = team[:, None] == team[None, :]
    en = both & ~same; mate = both & same; mate[idx, idx] = False
    tx, ty = _clamp(x // 300, 0, W - 1).astype(int), _clamp(y // 300, 0, H - 1).astype(int)
    inb = sl["bush"][ty, tx]
    # screen[q, p]: p is on q's screen (the camera rule of nbpc.fair); sees[q, p]: and not hidden in a bush (> 900 away)
    screen, sees, _ = _fair_vis(x, y, inb, W, atk, d)
    if world is not None:
        world.update(x=x, y=y, up=alive, team=team.astype(np.int64), tx=tx, ty=ty, inb=inb, screen=screen, sees=sees, W=W, H=H)
    es = en & sees
    hid = inb & alive & ~es.any(0) & (en & screen).any(0)   # the bush is what hides me from someone
    d_en = np.where(en, d, np.inf); near = d_en.min(1); has = np.isfinite(near)
    inr = en & (d <= sl["range"][:, None]); inra = inr.any(1)
    low_hp = np.where(inr, (hp / np.maximum(mhp, 1))[None, :], np.inf).argmin(1)
    sl["mhit"] = np.where(alive & (te > 0), 10, np.maximum(sl["mhit"] - 1, 0))   # 10 steps = 1 s of "under fire"
    peel = (mate & (d < 1800) & (sl["mhit"] > 0)[None, :]).any(1)               # 6 tiles: near enough to help
    gain = np.maximum(hp - sl["hp"], 0); gain[gain != gain] = 0.0               # sl["hp"] nan while out / respawning: no gain
    gain = gain / 1000.0 * (cubes == 0)
    m4 = 0.4 * mhp; low = sl["low"] | (hp < m4)
    engaged = inra & (hp >= m4)                                                 # not while low: no suicide rushes
    dm = np.where(mate, d, np.inf).min(1); hm = np.isfinite(dm) & alive
    band, clump = hm & (dm >= 450) & (dm <= 1200), hm & (dm < 300)
    gm, zone = _gas_margin(x, y, ring, W, H); gnear = alive & (gm >= 0) & (gm < 2) & (zone >= 4)
    others = te[None, :] > db[:, None]                   # others[p, q]: q took more than p dealt = someone else hit it too
    bushhit = (inr & inb[None, :] & ~sees & (te > 0)[None, :]).any(1)          # sees[p, q]: p sees q
    new = _new_bushes(sl, np.flatnonzero(alive), tx, ty, n)
    held = np.where(alive, held, 0.0); lost = np.minimum(held - sl["held"] - cubes, 0) * was   # an elimination: held -> 0
    nte = te == 0
    T = np.empty((n, len(SL)))                           # one column per slider, SLIDERS order
    T[:, 0] = 0.002 * hid + dk * sl["hid"]                                      # bush_camp
    T[:, 1] = ~ingas * (0.2 * box / 1000.0 + cubes)                             # collect (+ lost below)
    T[:, 2] = dk * peel                                                         # protect
    T[:, 3] = gain * low                                                        # retreat
    T[:, 4] = dk * nte * (has & (near >= 0.7 * sl["range"]))                    # kite
    T[:, 5] = dk * sl["nearcover"][ty, tx]                                      # peek
    T[:, 6] = dk * inra * (te[low_hp] > 0)                                      # focus
    T[:, 7] = dk + 0.5 * kills + 0.002 * engaged                                # aggressive
    T[:, 8] = dk * nte * (inr & others).any(1)                                  # third_party
    T[:, 9] = 0.005 * new + dk * bushhit                                        # bush_control
    T[:, 10] = 0.002 * band - 0.002 * clump                                     # leash: 1.5-4 tiles (Pyla), clump < 1 tile
    T[:, 11] = -0.01 * ingas - 0.002 * gnear                                    # gas_safe
    T *= alive[:, None]
    T[:, 1] += lost
    dv = np.where(es, d, np.inf).min(1); nv = alive & (dv < 3600)             # a visible enemy within 12 tiles
    b = sl["beh"]                                        # BEH order
    for k, v in enumerate((alive, inb & alive, hid, engaged, ingas & alive, hm, band, clump, np.where(hm, dm, 0) / 300.0, nv,
                           np.where(nv, dv, 0) / sl["range"], dk * alive, box / 1000.0)): b[:, k] += v
    b[:, 13] = np.maximum(b[:, 13], held); b[:, 14] = held; b[:, 15] += gnear
    sl["hid"], sl["hp"], sl["low"] = hid, np.where(alive, hp, np.nan), low & (hp < 0.8 * mhp)
    sl["held"], sl["was"] = held, alive
    return T


def _new_bushes(sl, ap, tx, ty, n):
    """slider_terms' bush_control count: (n,) per player in play (rows ap, on tile tx, ty) the bush tiles within 3 tiles
    (the 7 x 7 window, cut at the map edge) it has not had in its window before this battle; marks them in sl["checked"]"""
    new = np.zeros(n)
    if not len(ap): return new
    ck = sl["checked"]; H, W = sl["bush"].shape
    wy, wx = ty[ap, None] + _WIN, tx[ap, None] + _WIN; cy, cx = np.minimum(np.maximum(wy, 0), H - 1), np.minimum(np.maximum(wx, 0), W - 1)
    ok = (cy == wy)[:, :, None] & (cx == wx)[:, None, :]  # on the map
    if ck.flags.c_contiguous and sl["bush"].flags.c_contiguous:   # flat indices: one gather per mask
        lin = cy[:, :, None] * W + cx[:, None, :]; at = lin + (ap * (H * W))[:, None, None]; flat = ck.reshape(-1)
        fresh = sl["bush"].reshape(-1)[lin] & ~flat[at] & ok                 # a bush not checked yet
        new[ap] = fresh.sum((1, 2)); flat[at[fresh]] = True
        return new
    cy, cx = cy[:, :, None], cx[:, None, :]
    fresh = (sl["bush"][cy, cx] > ck[ap[:, None, None], cy, cx]) & ok
    new[ap] = fresh.sum((1, 2)); k, j, i = np.nonzero(fresh); ck[ap[k], cy[k, j, 0], cx[k, 0, i]] = True
    return new


# Env.aux_now row layout (float32): name -> (offset, shape). tpos = the players' true positions (tiles; MAXN rows, a 10-player
# battle leaves rows 10, 11 at 0), talive = an alive, not respawning enemy of mine (False for the rows past the battle's players), me = own player index, gm = gas margin (tiles, < 0 in the gas), be = per 45-degree
# sector (0 = right, clockwise as the y-down screen; centred on k x 45 degrees) an enemy hidden from me (fair rule) in a
# bush within 5 tiles (1500 units: the design's "hidden enemy near me", beyond the 900-unit bush reveal)
AUX = {"tpos": (0, (MAXN, 2)), "talive": (2 * MAXN, (MAXN,)), "me": (3 * MAXN, ()), "gm": (3 * MAXN + 1, ()), "be": (3 * MAXN + 2, (8,))}
AUX_W = 3 * MAXN + 10   # labels only (no checkpoint holds them): the layout may change freely
BUSH_NEAR = 1500.0


def aux_split(A):
    """(B, AUX_W) aux_now rows -> {name: (B, ...) array} (AUX layout)"""
    return {k: A[:, o:o + int(np.prod(sh, dtype=int))].reshape((len(A),) + sh) for k, (o, sh) in AUX.items()}


def gadget_ready(r, p):
    """host response r, player p -> the gadget can be used now (Env.gadget's rule)"""
    pl = r.pl[p]
    return bool(getattr(r, "gad_valid", 0) and r.gad_kind[p] != P.GAD_NONE and r.gad_charges[p] > 0 and r.gad_cd[p] <= 0
                and pl.alive and not pl.eliminated and pl.reserved[3] <= 0)


def hyper_ready(r, p):
    """host response r, player p -> the hypercharge can be activated now (Env.hyper's rule): the host runs hypercharge
    (hyp_valid, native/loader/hyper.c), the player has its card, the charge (reserved[0]) is full (>= reserved[1]), it is
    not active, the brawler is in play"""
    pl = r.pl[p]
    return bool(getattr(r, "hyp_valid", 0) and r.hyp_card[p] and r.hyp_left[p] <= 0 and pl.reserved[1] > 0
                and pl.reserved[0] >= pl.reserved[1] and pl.alive and not pl.eliminated and pl.reserved[3] <= 0)


def player_ranks(r, n=SOLO_N):
    """(n,) rank each player has / would get if its episode ended now (MAEnv._finish_step's rule), (n,) eliminated"""
    done, alive = bool(r.done), int(r.alive or 0); pr = np.zeros(n); dead = np.zeros(n, bool)
    for p in range(n):
        pl = r.pl[p]
        if pl.eliminated or not pl.alive: pr[p] = pl.elim_rank if pl.elim_rank > 0 else n; dead[p] = True
        elif done: pr[p] = 1 if (r.winner == p or alive <= 1) else max(1, alive)
        else: pr[p] = (1 + alive) / 2.0
    return pr, dead


def team_ranks(groups, pr, dead, over):
    """(n,) placement per player: group 0 = own rank; a group = the best rank among its members (alive members outrank
    eliminated ones), nan while a member lives and the battle goes on.
    shortcut: a battle cut short (end "agents" once every agent is out, max_ticks) ranks a living native mate by MAEnv's
    truncation estimate (1 + alive) / 2; exact only with end "done"."""
    g, out = np.asarray(groups), np.asarray(pr, np.float64).copy()
    for k in set(g[g > 0].tolist()):
        m = g == k; out[m] = out[m].min() if over or dead[m].all() else np.nan
    return out


QUIET_KINDS = ("move_to", "hold", "farm", "regroup", "hide")
_SK, _SNK, _SAK = (tuple(pre + m for m in SL) for pre in ("s_", "sn_", "sa_"))   # the slider term keys


SNAP2_MAGIC = 0x4e423253   # "NB2S": the host's snap2 dump (state_ints): [3, 4, 5] = players / characters / projectiles
SNAP2_PL, SNAP2_CH, SNAP2_PJ = 8, 23, 18   # ints per player / character / projectile row of the dump
POWER_BOX = 16000120       # characters.csv data id of the Showdown power box (a character, never a brawler row)


@functools.lru_cache(4096)
def _hero_rows(chrs):
    """(16,) int64 obs_v5.id_row of a battle's tag brawlers, -1 past them (Env.who; copy before changing it)"""
    return np.array([O.id_row(c) for c in chrs] + [-1] * 16, np.int64)[:16]   # --int-quiet: no pay while an enemy is in my range


class Env(MAEnv):
    """MAEnv + a log of every instance restart with the battle that caused it + the slider rewards: every player gets
    weights 0-2 per battle (tag "sliders": fixed, one vector for every player or one per player; else sample_sliders
    with slider_sample); reward += slider_scale x sum(weight x slider_norm x term). The transitions' terms carry the raw
    terms ("s_<slider>"); the episode rows carry the raw sums ("s_<slider>"), the reward they gave ("sn_<slider>"), the
    weights ("sliders"), the sums of |term| ("sa_<slider>", slider_norm's measure) and the behaviour counters ("beh", BEH).
    Intents (module doc): intents(ids, o, cond) -> the block; reward += intent_scale x intent reward (term "i_rew")."""
    crashes = []
    slider_scale = 1.0
    slider_sample = "uniform"     # train --slider-sample
    slider_norm = np.ones(len(SL))   # train --slider-norm (env_v5.slider_norm)
    dead_aids = set()   # agents respawning right now (host: duo / trio knock-out with a living mate, 17 s): dead(ids)
    resp = {"out": 0, "back": 0, "wiped": 0}   # knock-outs into respawn, respawns, waits ended by the team's wipe
    record = False    # True: battles with cfg "native_ctl" put the native AI's action into the transition terms ("_act": BC labels)
    # sim_plan B3 (train_fast --cube-shaping K): the flat per-cube reward becomes potential shaping on the cubes held,
    # K x (gamma x held_after - held_before), held = NbePlayer.cubes_total (the host zeroes it at a team knock-out, as Duo
    # Showdown does) and 0 once eliminated, so losing the cubes gives their reward back.
    cube_k, cube_gamma = 0.0, 0.999
    # the slider rewards' bush / cover masks follow the live tiles: F_MAP every MAP_EVERY steps per instance, masks rebuilt
    # when map_hash changed. 10 steps = 1 s at ticks 2: a destroyed bush keeps paying for <= 1 s. Cost (measured): F_MAP ~45 us
    # of host time per request (us_state 575 vs 530 us), ~4.5 us per step at k = 10; the rebuild (~120 us) only when a tile
    # changed (live_check: ~1.7 refreshes per battle)
    MAP_EVERY = 10
    # intents (module doc; intent.py): off at intent_scale 0 (block all zeros, no reward, no random draws)
    intent_scale = 0.0             # train --intent-scale (start 0.25)
    p_steer, p_rand_intent = 0.7, 0.3   # train --p-steer, --p-rand-intent (design 4.4)
    p_plan, planner = 0.0, None    # train --p-plan: the rule planner's share at a tick; planner.RulePlanner (None = off)
    int_gas, int_quiet = 0, 0      # train --int-gas / --int-quiet (module doc; r54: r53 followed intents into the gas and stopped shooting)
    shot_reveal = 0                # train --shot-reveal 1: the Python visibility rules reveal a brawler attacking from a bush (module doc)
    intent_jitter = O.NOISE["jitter"]   # per-episode sigma range of the target offset noise (10-tile units; trainer --noise 0: none)
    INTENT_EVERY = 10              # decisions between planner ticks (1 s at ticks 2)

    def __init__(self, *a, **kw):
        self._irng = np.random.default_rng([int(kw.get("seed", 0)), 44])   # intents' own stream: the battle draws stay as without
        super().__init__(*a, **kw)

    def _ir(self):
        r = getattr(self, "_irng", None)
        if r is None: r = self._irng = np.random.default_rng([0, 44])
        return r

    def _gather(self):
        out = super()._gather(); self.last_vec = out[0]["vec"]   # the fair state2 rows of this poll (intents: boxes / cubes in view)
        self.last_who = self.who(out[1], out[0]["vec"])           # the rows' owners (obs_v5 identity columns)
        return out

    def _flags(self):
        # F_STATE: the host keeps state_ints of the snap2 dump it encodes the observations from anyway (env.c: no other
        # effect), so who() can read the owners of the rows
        return super()._flags() | P.F_STATE | (P.F_REC if self.record else 0) | (P.F_MAP if getattr(self, "_map_now", False) else 0)

    def who(self, ids, vec):
        """(B, N_ENT, 4) int16 per observation row (obs_v5 `who`): owner player index, its brawler's obs_v5.id_lut row,
        side (obs_v5.WHO_FOE / WHO_MATE / WHO_ME), the owner's power cubes held (obs v5.10: the HUD count of this poll,
        NbePlayer.cubes_total, 0 after a team knock-out); -1 = none. From the host's snap2 dump of this response (the state the
        encoder wrote the rows from; characters [0] id, [1] data id, [2] owner player, [3, 4] x, y, [6] hp, [18] not a
        brawler class; projectiles [2] owner, [3, 4] x, y; players [0] index, [1] team, [2] character, [3] controlled),
        matched to the fair rows by position: a row's dx, dy are float32((x - my x) / 3000) of exactly one dump row (an
        exact tie of two objects takes the first in dump order). Enemy-block rows that are brawlers (feature 14 = 0) match
        the players' brawlers, projectile rows the projectiles; summons, boxes, items: -1. The brawler = the character's
        data id (the tag's pick if its character is gone, e.g. a projectile of an eliminated player)."""
        B = len(ids); out = np.full((B, O.N_ENT, 4), -1, np.int16)
        if not B: return out
        ids = np.asarray(ids, np.int64); by = {s.battle: s for s in self.I}
        for bat in np.unique(ids >> 4):
            s = by.get(int(bat)); rows = np.flatnonzero((ids >> 4) == bat)
            a = np.asarray(s.inst.state_i32) if s is not None else None
            if a is None or a[0] != SNAP2_MAGIC or not 0 < a[3] <= 16: continue   # no dump (e.g. an older host)
            self._who_battle(s, a, ids[rows] & 15, vec[rows], out, rows)
        return out

    @staticmethod
    def _who_battle(s, a, p, v, out, rows):
        """who() of one battle: a = its snap2 dump, p = the players of its observation rows v; writes out[rows]"""
        npl, nch, npj = int(a[3]), int(a[4]), int(a[5]); k0 = 8 + npl * SNAP2_PL
        pl = a[8:k0].reshape(npl, SNAP2_PL); ch = a[k0:k0 + nch * SNAP2_CH].reshape(nch, SNAP2_CH)
        pj = a[k0 + nch * SNAP2_CH:k0 + nch * SNAP2_CH + npj * SNAP2_PJ].reshape(npj, SNAP2_PJ)
        team = np.full(16, -999, np.int64); bid = np.full(16, -1, np.int64); ok = (pl[:, 0] >= 0) & (pl[:, 0] < 16)
        team[pl[ok, 0]] = pl[ok, 1]
        bid[pl[ok, 0]] = np.where((pl[ok, 3] != 0) & (pl[ok, 3] != -2 ** 31), pl[ok, 3], pl[ok, 2])   # the controlled character, else its own
        own = ch[:, 2]; br = (ch[:, 18] == 0) & (own >= 0) & (own < 16) & (ch[:, 0] == bid[_clamp(own, 0, 15)])
        hero = _hero_rows(tuple((s.cfg.get("tag") or {}).get("chr") or [""] * SOLO_N)).copy()
        held = np.full(16, -1, np.int64)                   # cubes per player: the HUD numbers of this poll (_hud)
        if getattr(s, "hud", None): held[:len(s.hud[0])] = s.hud[0][:16]
        for o_, c_ in zip(own[br].tolist(), ch[br, 1].tolist()):   # the character on the map names the brawler
            r_ = O.id_row_of_data(c_)
            if r_ >= 0: hero[o_] = r_
        mine = br[None, :] & (own[None, :] == p[:, None])  # my brawler's dump row (the encoder's origin)
        has = mine.any(1); mi = np.where(has, mine.argmax(1), 0) if nch else np.zeros(len(p), np.int64)
        mx, my = ch[mi, 3].astype(np.float64), ch[mi, 4].astype(np.float64)
        f32 = lambda c, m: ((c[None].astype(np.float64) - m[:, None]) / FAIR.R).astype(np.float32)   # encode.c's dx, dy
        for blk, K, Fn, cand, cx, cy, co in ((0, FAIR.EN_K, FAIR.EN_F, br & (ch[:, 6] > 0) & (ch[:, 1] != POWER_BOX), ch[:, 3], ch[:, 4], own),
                                             (FAIR.EN_K, FAIR.PJ_K, FAIR.PJ_F, (pj[:, 2] >= 0) & (pj[:, 2] < 16), pj[:, 3], pj[:, 4], pj[:, 2])):
            off = FAIR.EN0 if blk == 0 else FAIR.PJ0; e = v[:, off:off + K * Fn].reshape(len(rows), K, Fn)
            if not cand.any(): continue
            on = (e[:, :, 0] > 0.5) & has[:, None]         # listed rows of a viewer whose brawler is in the dump
            if blk == 0: on &= e[:, :, 14] < 0.5           # summons stay unknown
            if not on.any(): continue                      # nothing to match: the block stays -1
            dx, dy = f32(cx[cand], mx), f32(cy[cand], my); oc = co[cand].astype(np.int64)
            hit = (e[:, :, 1, None] == dx[:, None]) & (e[:, :, 2, None] == dy[:, None]) & on[:, :, None]
            if blk == 0: hit &= oc[None, None] != p[:, None, None]   # my own brawler is never a row
            got = hit.any(2); q = oc[hit.argmax(2)]
            side = np.where(q == p[:, None], O.WHO_ME, np.where(team[q] == team[p][:, None], O.WHO_MATE, O.WHO_FOE))
            w = np.stack([q, hero[q], side, held[q]], -1); w[~got] = -1
            out[rows, blk:blk + K] = w

    def _send_step(self, i, acts):
        s = self.I[i]; s.wc = None; s.nstep = getattr(s, "nstep", 0) + 1; self._map_now = s.nstep % self.MAP_EVERY == 0
        try:
            if getattr(s, "scn", None) is not None: SC().send_step(self, i, acts)   # scenario: its events + forced storm ring
            else: super()._send_step(i, acts)
        finally: self._map_now = False

    def _battle_over(self, i, r):
        s = self.I[i]; sc = getattr(s, "scn", None)
        if sc is not None and r.tick - s.start_tick >= sc["horizon"]: return True   # a scenario ends at its horizon
        return super()._battle_over(i, r)

    def _labels(self, s, r):
        """player -> [move, fire, aim, dist] the native AI did this step: the rules of nirkt's collect_demos4 (move = the
        displacement's 16-direction bucket, fire = first unblocked controller record, super wins)"""
        rec = np.frombuffer(s.inst.mm, np.int32, r.rec_n * 8, P.OFF_REC).reshape(-1, 8) if r.rec_n else np.zeros((0, 8), np.int32)
        jump = {int(r.jumps[k][0]) for k in range(r.njumps)}; out = {}
        for p in s.ep:
            pl = r.pl[p]; cid = int(pl.char_id); x0, y0 = s.pos[p]; dx, dy = float(pl.x - x0), float(pl.y - y0); act = [0, 0, 0, 0]
            if cid not in jump and cid not in s.pjump and dx * dx + dy * dy >= (10.0 * self.ticks) ** 2 and pl.alive:
                act[0] = 1 + int(np.round(np.arctan2(dy, dx) / (np.pi / 8))) % 16
            for c in rec[(rec[:, 1] == cid) & (rec[:, 2] == 1)]:
                if c[6] == 1: continue
                f = min(1.0, max(0.0, (float(c[0]) - s.ptick) / max(1.0, float(r.tick - s.ptick))))
                tx, ty = float(c[3] - (x0 + f * dx)), float(c[4] - (y0 + f * dy)); ang = int(round(np.degrees(np.arctan2(ty, tx)))) % 360
                if c[5] == 1 and act[1] != 2: act[1:] = [2, ang, min(7, max(0, int(np.ceil(np.hypot(tx, ty) / 2600.0 * 8)) - 1))]
                elif c[5] == 0 and act[1] == 0: act[1], act[2] = 1, ang
            out[p] = act
        return out

    def _restart(self, i, why):
        self.crashes.append({"why": str(why)[:200], **(self.I[i].cfg or {}).get("tag", {})})
        self._trans += getattr(self.I[i], "hold", {}).values(); self.I[i].hold = {}   # crashed: own placement only
        return super()._restart(i, why)

    def _start_battle(self, i, r):
        s = self.I[i]; s.wc = None; scn = (s.cfg or {}).get("scenario")
        if scn:                                          # hard scenario: scripted set-up first, r (= s.inst.resp) is its end state
            from nbpc.instance import InstanceDead
            try: SC().preroll(self, i)
            except InstanceDead as e: s.scn = None; return self._restart(i, "scenario pre-roll: %s" % e)   # the item is lost
        super()._start_battle(i, r)
        s.scn = SC().start(self, s) if scn else None     # its trace (scores at the episode's end)
        if scn and 0 not in s.agents:                    # the agent did not survive the set-up: an invalid row, no battle
            self.episodes.append({"seed": int(s.cfg["seed"]), "player": 0, "rank": None, "win": None, "ticks": 0, "steps": 0, "ret": 0.0,
                                  "terms": {}, "storm_death": 0, "truncated": True, "restart": False, "tag": s.cfg.get("tag"), "ctl": s.ctl,
                                  "invalid": "agent out after the scenario set-up", "scn": None})
        s.hold = {}                                      # player -> its final transition, held until the team's rank is known
        s.it = {}                                        # player -> intent state (Env.intents)
        tag = s.cfg.get("tag") or {}
        n = s.n = tag_n(tag)                             # the battle's players: 10 solo / duo, 12 trio
        s.sl = slider_state(s.map_tiles, s.W, s.H, tag.get("chr", []), self.rng, n=n, w=tag.get("sliders"), mode=self.slider_sample)
        s.map_hash = int(r.map_hash)
        s.pos = {p: (r.pl[p].x, r.pl[p].y) for p in range(n)}; s.ptick = r.tick; s.pjump = set(); s.wprev = set()
        s.cprev = {p: int(r.pl[p].cubes_total) for p in range(n)}
        s.hud = self._hud(s, r)

    def _hud(self, s, r):
        """the two Showdown HUD numbers per player: own cubes held (cubes_total: 0 after a team knock-out, as B3), teams
        left (a group with a member not eliminated, or a solo player still in)"""
        tag = s.cfg.get("tag") or {}; n = tag_n(tag); g = tag.get("groups") or [0] * n; inn = [not r.pl[p].eliminated for p in range(n)]
        left = len({g[p] for p in range(n) if inn[p] and g[p]}) + sum(1 for p in range(n) if inn[p] and not g[p])
        return [int(r.pl[p].cubes_total) for p in range(n)], left

    def dead(self, ids):
        """(B,) bool: the agent is respawning (its observation is all zeros, its actions are ignored by the host)"""
        return np.array([int(x) in self.dead_aids for x in ids], bool)

    def _finish_step(self, i, r):
        """one host step of instance i (response r): the slider terms and intent rewards from r, MAEnv's transitions /
        episode rows, then this env's changes to them (respawns, cube shaping, team placement, the extra terms)"""
        s = self.I[i]; sl = s.sl                         # sl stays this battle's (super() may reset the instance)
        self._live_map(s, r)
        T, extra = self._slider_step(s, r)
        n0, e0 = len(self._trans), len(self.episodes)
        lab = self._labels(s, r) if self.record and s.cfg.get("native_ctl") else {}
        if getattr(s, "scn", None) is not None: SC().trace(s.scn, r, lab.get(0) if s.cfg.get("native_ctl") else s.acts.get(0))
        n = tag_n(s.cfg.get("tag")); pls = [r.pl[p] for p in range(n)]
        s.pos = {p: (q.x, q.y) for p, q in enumerate(pls)}; s.ptick = r.tick; s.pjump = {int(r.jumps[k][0]) for k in range(r.njumps)}
        g = np.array((s.cfg.get("tag") or {}).get("groups") or [0] * n)
        if g.any(): pr, dead = player_ranks(r, n); b0 = s.battle   # read r before a reset reuses it
        wait, back, elim = self._respawns(s, pls)
        s.hud = self._hud(s, r)                          # cond's HUD numbers for the next poll (a reset sets them anew)
        te = [max(q.damage_taken - q.gas_damage, 0) / 1000.0 for q in pls]   # enemy damage taken (aux hit label)
        irew = self._intent_step(s, r) if self.intent_scale and getattr(s, "it", None) else {}   # from r before a reset
        shaped = self._cube_shaping(s, r, wait) if self.cube_k else {}       # B3, from r before super() may reset the instance
        super()._finish_step(i, r)                       # may reset the instance
        self._rewrite_trans(s, n0, T, extra, lab, wait, back - elim, shaped, irew, te)
        if g.any(): self._team_place(s, n0, g, pr, dead, s.battle != b0, n)   # duo / trio: placement = the team's
        self._episode_rows(s, sl, e0)

    def _live_map(self, s, r):
        """a tile changed (bush / wall destroyed): the slider masks from the live tiles"""
        if getattr(r, "map_written", 0) and int(r.map_hash) != s.map_hash:
            s.map_tiles = s.inst.map_tiles(); s.map_hash = int(r.map_hash); slider_map(s.sl, s.map_tiles, s.W, s.H)

    def _slider_step(self, s, r):
        """the step's slider terms T (n, len(SL)) and their weighted reward per player, added to sl's sums; the true
        state slider_terms reads is kept as the intents' _world of r. Off (slider_scale 0, the speed round): zeros"""
        sl = s.sl
        atk = shot_reveal(sl, r.pl, int(r.tick), int(s.ptick), n=tag_n(s.cfg.get("tag"))) if self.shot_reveal else None   # before ptick moves on
        w = {}
        T = slider_terms(sl, r.pl, ring=int(r.reserved[0]), atk=atk, world=w) if self.slider_scale else np.zeros(np.shape(sl["w"]))   # off: no reward, s_* log 0
        if w and len(w["x"]) == tag_n(s.cfg.get("tag")): w["ring"] = int(r.reserved[0]); self._keep_world(s, r, w)
        Tw = T * sl["w"] * self.slider_norm * self.slider_scale; extra = Tw.sum(1); sl["sum"] += T; sl["sumw"] += Tw; sl["ret"] += extra
        sl["asum"] += np.abs(T)
        return T, extra

    def _respawns(self, s, pls):
        """duo / trio knock-outs: (waiting to respawn, back since the last step (or wiped out with the team), eliminated)
        player sets; counts them in resp and keeps dead_aids (the agents respawning now)"""
        wait = {p for p, q in enumerate(pls) if q.reserved[3] > 0}; agents = dict(s.agents); elim = {p for p, q in enumerate(pls) if q.eliminated}
        back = s.wprev - wait
        self.resp["out"] += len(wait - s.wprev); self.resp["wiped"] += len(back & elim); self.resp["back"] += len(back - elim)
        for p, aid in agents.items(): (self.dead_aids.add if p in wait else self.dead_aids.discard)(aid)
        s.wprev = wait
        return wait, back, elim

    def _cube_shaping(self, s, r, wait):
        """B3 (cube_k): player -> the potential-shaped cube reward of this step (class doc); updates s.cprev"""
        shaped = {}
        for p in list(s.ep):
            pl = r.pl[p]; after = 0 if (pl.eliminated or not pl.alive) and p not in wait else int(pl.cubes_total)
            shaped[p] = self.cube_k * (self.cube_gamma * after - s.cprev.get(p, 0)); s.cprev[p] = after
        return shaped

    def _rewrite_trans(self, s, n0, T, extra, lab, wait, respawned, shaped, irew, te):
        """MAEnv's transitions of this step (from n0): no hp gain for a respawn refill, cube shaping, the intent reward
        (term i_rew), the slider reward + terms, the BC label (_act), dead, te"""
        Tl = T.tolist()
        for k in range(n0, len(self._trans)):
            aid, rew, fin, t, rank = self._trans[k]; p = aid & 15
            if p in respawned: rew -= self.w.get("hp", 0) * t["hp"]; t = {**t, "hp": 0.0}   # respawn refill is no hp gain
            if p in shaped: rew += shaped[p] - self.w.get("cubes", 0) * t["cubes"]; t = {**t, "cube_shaped": shaped[p]}
            if fin: self.dead_aids.discard(aid)
            ix = {}
            if self.intent_scale:                        # the intent reward (scaled) in rew and as term i_rew
                ix = {"i_rew": self.intent_scale * irew.get(p, 0.0)}; st = s.it.get(p)
                if st is not None: st["sum"] += ix["i_rew"]
            tt = dict(t); tt.update(zip(_SK, Tl[p])); tt["_act"] = lab.get(p); tt["dead"] = float(p in wait); tt["te"] = te[p]; tt.update(ix)
            self._trans[k] = (aid, rew + float(extra[p]) + ix.get("i_rew", 0.0), fin, tt, rank)

    def _team_place(self, s, n0, g, pr, dead, over, n):
        """duo / trio (Solo Showdown underneath): a grouped player's final transition waits in s.hold until its team's
        rank is known (team_ranks), then gets the team's place / win in place of its own"""
        for k in range(len(self._trans) - 1, n0 - 1, -1):
            p = self._trans[k][0] & 15
            if self._trans[k][2] and g[p]: s.hold[p] = self._trans.pop(k)
        tr = team_ranks(g, pr, dead, over)
        for p in [p for p in s.hold if not np.isnan(tr[p])]:
            aid, rew, fin, t, rank = s.hold.pop(p); place = (n - tr[p]) / (n - 1.0); win = float(tr[p] == 1)
            rew += self.w.get("place", 0) * (place - t["place"]) + self.w.get("win", 0) * (win - t["win"])
            self._trans.append((aid, rew, fin, {**t, "team_place": place}, rank))

    def _episode_rows(self, s, sl, e0):
        """the episode rows MAEnv wrote this step (from e0): slider sums / weights / behaviour counters, the intent
        counts, the scenario's scores"""
        for row in self.episodes[e0:]:
            p = row["player"]; row["ret"] += float(sl["ret"][p]); row["sliders"] = [round(float(v), 3) for v in sl["w"][p]]
            for keys, src in ((_SK, "sum"), (_SNK, "sumw"), (_SAK, "asum")):
                row["terms"].update(zip(keys, [round(v, 4) for v in sl[src][p].tolist()]))
            row["beh"] = {k: round(float(v), 3) for k, v in zip(BEH, sl["beh"][p])}
            st = getattr(s, "it", {}).get(p) if self.intent_scale else None
            if st is not None:
                row["ret"] += st["sum"]; row["terms"]["i_rew"] = round(st["sum"], 4); row["intent_mode"] = "steered" if st["steer"] else "free"
                row["intents"] = {k: list(v) for k, v in st["cnt"].items() if v[0]}
                if st.get("rules"): row["plan_rules"] = {k: list(v) for k, v in st["rules"].items()}
            if getattr(s, "scn", None) is not None and p == 0 and (row["tag"] or {}).get("scn"):   # the scenario's agent
                row["scn"] = {"name": s.scn["name"], "item": s.scn["item"], "battle": s.scn["battle"], "pre": s.scn["pre"], **SC().score(s.scn)}

    # ------------------------------------------------------------------ intents (intent.py, design 4)
    def intents(self, ids, o=None, cond=None):
        """(B, N_INT) intent blocks of the agents of the last poll() (intent.encode; all zeros when intents are off).
        Runs the planner ticks: a steered agent with no active intent picks one at its tick (decision n with
        (n + player) % INTENT_EVERY == 0, or the decision after an achieved end; not while respawning); at a tick with a
        held planner intent the planner may preempt it (planner.preempts: gas rule / higher rule or same rule with the
        target > 2 tiles away; random intents never). The offset is the target's true world point (an anchored player:
        where it is now) minus the true own position, plus the episode's detector jitter. o / cond = this poll's
        observation / conditioning rows (what the planner reads). Sets last_why: per row the active intent's reason, or
        the planner's reason for none at its last tick (None: no reason; replay frames)."""
        ids = np.asarray(ids, np.int64); B = len(ids)
        if not self.intent_scale or not B: self.last_why = None; return np.zeros((B, O.N_INT), np.float32)
        by = {s.battle: s for s in self.I}; rg = self._ir(); ws = {}; why = [None] * B
        kind, dx, dy, rad, lf = np.zeros(B, np.int64), np.zeros(B), np.zeros(B), np.zeros(B), np.zeros(B)
        for b, a in enumerate(ids):
            s, p = by[int(a) >> 4], int(a) & 15
            if getattr(s, "it", None) is None: s.it = {}
            st = s.it.get(p) or self._intent_agent(s, p)
            tick = (st["n"] + p) % self.INTENT_EVERY == 0 or st["replan"]; st["n"] += 1
            w = ws.get(s.battle)
            if st["act"] is None and tick:
                st["replan"] = False
                if st["steer"] and int(a) not in self.dead_aids:
                    w = ws[s.battle] = w or self._world(s)
                    c = self._choose(s, p, b, w, o, cond)
                    if c is not None: self._intent_start(s, p, st, c, w)
            elif tick and self.planner is not None and st["act"].get("rule") and int(a) not in self.dead_aids:
                w = ws[s.battle] = w or self._world(s); self._preempt(s, p, st, b, w, o, cond)
            it = st["act"]
            if it is None: why[b] = st.get("why"); continue
            why[b] = it["reason"]
            w = ws[s.battle] = w or self._world(s)
            tx, ty = (w["x"][it["q"]], w["y"][it["q"]]) if it["q"] >= 0 else it["pt"]
            nz = rg.normal(0.0, st["jit"], 2) * 10.0 if st["jit"] > 0 else np.zeros(2)   # 10-tile units -> tiles
            kind[b] = I.K[it["kind"]]; dx[b] = (tx - w["x"][p]) / 300.0 + nz[0]; dy[b] = (ty - w["y"][p]) / 300.0 + nz[1]
            rad[b] = it["r"]; lf[b] = I.left(it)
        self.last_why = why
        return I.encode(kind, dx, dy, rad, lf)

    def _intent_agent(self, s, p):
        """per agent and battle: free (always none) or steered (p_steer); tag "intent" "plan" (evalp_plan battles): steered
        with every tick the planner's (needs Env.planner); any other tag "intent" (evals / scenarios: "none") or a
        native-AI battle (BC): free"""
        rg = self._ir(); mode = (s.cfg.get("tag") or {}).get("intent"); fixed = mode is not None or bool(s.cfg.get("native_ctl"))
        plan = mode == "plan" and self.planner is not None and not s.cfg.get("native_ctl")
        st = s.it[p] = {"steer": plan or ((not fixed) and rg.random() < self.p_steer), "n": 0, "act": None, "replan": False,
                        "jit": float(rg.uniform(*self.intent_jitter)), "cnt": {k: [0, 0, 0, 0] for k in I.SPEC}, "sum": 0.0}
        if plan: st["plan_only"] = True
        return st

    def _keep_world(self, s, r, w):
        """keep w = _world(s, r) for the next calls on this response (cleared when the instance is sent a step / starts a
        battle: the host then writes a new response into the same object)"""
        s.wc = (r, bool(self.shot_reveal), w)

    def _kept_world(self, s):
        """the kept _world of the instance's current response, None when there is none"""
        wc = getattr(s, "wc", None)
        return wc[2] if wc is not None and wc[0] is s.inst.resp and wc[1] == bool(self.shot_reveal) else None

    def _world(self, s, r=None):
        """true state of a battle for the intents: positions, up (alive, not respawning), team, own tile, bush, fair_vis.
        Read once per response (_keep_world); r = None: the instance's current response"""
        wc = getattr(s, "wc", None)
        if wc is not None and wc[0] is (r if r is not None else s.inst.resp) and wc[1] == bool(self.shot_reveal): return wc[2]
        w = self._read_world(s, r)
        if r is not None: self._keep_world(s, r, w)
        return w

    def _read_world(self, s, r=None):
        """_world without the kept copy"""
        r = r if r is not None else s.inst.resp; pl = r.pl; H, W = s.sl["bush"].shape
        n = tag_n(s.cfg.get("tag")); a = _pl_words(pl, n)
        if a is not None:
            x, y, up = a[:, _PLC["x"]].astype(np.float64), a[:, _PLC["y"]].astype(np.float64), _pl_up(a)
            team = a[:, _PLC["reserved"] + 2].astype(np.int64)
        else:
            x = np.array([pl[q].x for q in range(n)], np.float64); y = np.array([pl[q].y for q in range(n)], np.float64)
            up = np.array([bool(pl[q].alive) and not pl[q].eliminated and pl[q].reserved[3] <= 0 for q in range(n)])
            team = np.array([pl[q].reserved[2] for q in range(n)])
        tx, ty = _clamp(x // 300, 0, W - 1).astype(int), _clamp(y // 300, 0, H - 1).astype(int); inb = s.sl["bush"][ty, tx]
        screen, sees, _ = fair_vis(x, y, inb, W, s.sl["atk"][:n] if self.shot_reveal and "atk" in s.sl else None)
        return {"x": x, "y": y, "up": up, "team": team, "tx": tx, "ty": ty, "inb": inb,
                "screen": screen, "sees": sees, "W": W, "H": H, "ring": int(r.reserved[0])}

    def _scene(self, s, p, b, w):
        """intent.candidates' scene of agent p (row b of the last poll): the enemies it sees and the mates on its screen
        (true positions), the boxes / cubes in its fair state2 row (exact positions), the live walk / bush masks"""
        x, y, team = w["x"], w["y"], w["team"]; oth = w["up"].copy(); oth[p] = False
        foes = [[q, x[q], y[q]] for q in np.flatnonzero(oth & (team != team[p]) & w["sees"][p])]
        mates = [[q, x[q], y[q]] for q in np.flatnonzero(oth & (team == team[p]) & w["screen"][p])]
        boxes = cubes = np.zeros((0, 2)); sup, ammo = False, 1.0
        v = getattr(self, "last_vec", None)
        if v is not None and b < len(v):
            sup, ammo = bool(v[b, 5] >= 1.0), float(min(v[b, 2], 1.0))   # obs self 2 / self 1 (super ready, ammo)
            bx = v[b, FAIR.BX0:FAIR.BX0 + FAIR.BX_K * FAIR.BX_F].reshape(FAIR.BX_K, FAIR.BX_F)
            it = v[b, FAIR.IT0:FAIR.IT0 + FAIR.IT_K * FAIR.IT_F].reshape(FAIR.IT_K, FAIR.IT_F)
            at = lambda blk: np.stack([x[p] + blk[:, 1] * FAIR.R, y[p] + blk[:, 2] * FAIR.R], 1)
            boxes = at(bx[bx[:, 0] > 0.5]); cubes = at(it[(it[:, 0] > 0.5) & (it[:, 3] > 0.5)])
        return {"me": (x[p], y[p]), "range": float(s.sl["range"][p]), "W": w["W"], "H": w["H"], "ring": w["ring"],
                "walk": s.sl["walk"], "bush": s.sl["bush"], "foes": foes, "mates": mates, "boxes": boxes, "cubes": cubes,
                "super": sup, "super_range": float(s.sl.get("srange", np.zeros(MAXN))[p]), "ammo": ammo}

    def _choose(self, s, p, b, w, o, cond):
        """a steered agent's planner tick with no active intent -> an intent.new candidate or None (none for this second).
        One draw u: u < p_plan -> the rule planner (self.planner.plan(env, s, p, b, w, o, cond); its none = None); u < p_plan
        + p_rand_intent -> a random valid intent (intent.sample); else none. An evalp_plan agent (plan_only) always asks the
        planner (no draw)."""
        st = s.it[p]
        if st.get("plan_only"): return self._plan(s, p, b, w, o, cond)
        u = self._ir().random(); st["why"] = None
        if self.planner is not None and u < self.p_plan: return self._plan(s, p, b, w, o, cond)
        if u < self.p_plan + self.p_rand_intent: return I.sample(self._scene(s, p, b, w), self._ir())
        return None

    def _plan(self, s, p, b, w, o, cond):
        """the planner's pick at a tick -> the candidate (None for its none); counts st["rules"][rule] = [picked, started,
        preempted] (an anchor not matched: picked, not started); st["why"] = the reason of a none pick (replay frames)"""
        c = self.planner.plan(self, s, p, b, w, o, cond); st = s.it[p]
        n = st.setdefault("rules", {}).setdefault(c["rule"], [0, 0, 0]); n[0] += 1
        if c["kind"] == "none": st["why"] = c["reason"]; return None
        n[1] += 1; st["why"] = None
        return c

    def _preempt(self, s, p, st, b, w, o, cond):
        """a tick while a planner intent is held: the planner's pick replaces it when planner.preempts says so (the old one
        is dropped: no end counted, its reward so far stays)"""
        import planner as PL
        c = self.planner.plan(self, s, p, b, w, o, cond); it = st["act"]
        if c["kind"] == "none": return
        xy = lambda q, pt: (w["x"][q] / 300.0, w["y"][q] / 300.0) if q >= 0 else (pt[0] / 300.0, pt[1] / 300.0)
        if not PL.preempts(it.get("rule"), xy(it["q"], it["pt"]), c["rule"], xy(c.get("q", -1), c.get("pt"))): return
        n = st.setdefault("rules", {}).setdefault(c["rule"], [0, 0, 0]); n[0] += 1; n[1] += 1; n[2] += 1
        self._intent_start(s, p, st, c, w)

    def _intent_start(self, s, p, st, c, w):
        tx, ty = (w["x"][c["q"]], w["y"][c["q"]]) if c.get("q", -1) >= 0 else c["pt"]
        d0 = np.hypot(tx - w["x"][p], ty - w["y"][p]) / 300.0
        st["act"] = I.new(c, d0, s.sl["range"][p] / 300.0, steps_per_s=max(1, 20 // self.ticks),
                          super_t=s.sl.get("srange", np.zeros(MAXN))[p] / 300.0); st["cnt"][c["kind"]][0] += 1
        st["act"]["rule"] = c.get("rule")                # the planner rule (None: a random intent, never preempted)
        if c["kind"] == "check_bush": st["cb_n"] = st["n"]   # planner: the last bush check (its cooldown)

    def _raw_has(self, s, r, p, pt, obj):
        """is a box / cube still at pt (within 1 tile)? From agent p's raw state2 row of this response (the nearest 6 boxes /
        8 items, any distance); True when the list is full and ends before pt (cannot tell)"""
        if not (int(getattr(r, "obs_written", 0)) >> p) & 1: return True
        NV = P.OBS_VEC; v = np.asarray(s.inst.obs_f32[p * (NV + P.OBS_GRID):p * (NV + P.OBS_GRID) + NV])
        if obj == "box": blk = v[FAIR.BX0:FAIR.BX0 + FAIR.BX_K * FAIR.BX_F].reshape(FAIR.BX_K, FAIR.BX_F); listed = blk[:, 0] > 0.5; mine = listed
        else: blk = v[FAIR.IT0:FAIR.IT0 + FAIR.IT_K * FAIR.IT_F].reshape(FAIR.IT_K, FAIR.IT_F); listed = blk[:, 0] > 0.5; mine = listed & (blk[:, 3] > 0.5)
        mx, my = float(r.pl[p].x), float(r.pl[p].y); ex, ey = mx + blk[:, 1] * FAIR.R, my + blk[:, 2] * FAIR.R
        if (np.hypot(ex - pt[0], ey - pt[1])[mine] <= 300).any(): return True
        far = np.hypot(ex - mx, ey - my)[listed].max() if listed.any() else 0.0
        return bool(listed.all() and far < np.hypot(pt[0] - mx, pt[1] - my) + 300)

    def _intent_step(self, s, r):
        """the active intents of battle s over the step that produced r (true state) -> {player: intent reward before
        intent_scale}; ends counted per kind, an achieved end asks for a re-plan at the next decision"""
        act = {p: st for p, st in s.it.items() if st["act"] is not None}
        if not act: return {}
        w = self._world(s, r); pl = r.pl; x, y, up, team = w["x"], w["y"], w["up"], w["team"]; out = {}
        n = len(x); dk = np.array([(pl[q].damage_dealt + pl[q].bomb_damage) / 1000.0 for q in range(n)])
        te = np.array([max(pl[q].damage_taken - pl[q].gas_damage, 0) for q in range(n)])
        for p, st in act.items():
            it = st["act"]; k, q, t, sps = it["kind"], it["q"], it["t"] + 1, it["sps"]   # t: the step being scored
            px, py = (x[q], y[q]) if q >= 0 else it["pt"]; d = float(np.hypot(px - x[p], py - y[p]) / 300.0)
            ev = {"d": d, "out": not up[p], "dk": dk[p], "box": pl[p].box_damage / 1000.0}
            if k == "super" and it["mode"] == "heal": got, lost, seen = self._score_heal(w, pl, p, it, q, t, sps)
            elif q >= 0: got, lost, seen = self._score_player(w, pl, p, it, k, q, t, sps, dk, te, ev)
            elif k == "super": got, lost, seen = self._score_escape(w, pl, p, it, t, sps)
            else: got, lost, seen = self._score_point(s, r, w, pl, p, it, k, px, py, t, sps, d, dk, te, ev)
            it["unseen"] = 0 if seen else it["unseen"] + 1
            if self.int_gas and not got and self._gas_ends(w, p, q, px, py): lost = True
            ev["lost"] = lost or (not got and it["unseen"] >= I.SEEN_S * sps); ev["got"] = got
            out[p], end = I.step_reward(it, ev)
            if self.int_quiet and out[p] and (k in QUIET_KINDS and not (k == "hide" and it["mode"] == "quiet")):
                en = up & (team != team[p]) & w["sees"][p]
                if (en & (np.hypot(x - x[p], y - y[p]) <= float(s.sl["range"][p]))).any(): it["tot"] -= out[p]; out[p] = 0.0
            if end: st["cnt"][k][1 + I.END.index(end)] += 1; st["act"] = None; st["replan"] = end == "achieved"
        return out

    # _intent_step's scorers of one active intent it of player p at step t -> (got, lost, seen); seen False counts toward
    # the unseen rule (intent.SEEN_S). w = the true state, pl = the response's players, sps = steps per second.
    @staticmethod
    def _full(q):
        """the super charge is full (ready)"""
        return q.super_max > 0 and q.super_charge >= q.super_max

    def _score_heal(self, w, pl, p, it, q, t, sps):
        """super, mode heal (planner heal_mate / heal_panic): fired, then the healed one's hp (a mate q, or me) rises >=
        HEAL_RISE x its max hp in a step; a turret (heal_s = HEAL_SLOW_S) waits longer"""
        up = w["up"]; got = lost = False
        h = q if q >= 0 else p; hh = float(pl[h].hp)
        if it["fire_t"] is None and not self._full(pl[p]): it["fire_t"] = t
        if it["fire_t"] is not None:
            if hh - it.get("hpl", hh) >= I.HEAL_RISE * max(float(pl[h].max_hp), 1.0): got = True
            elif not up[h] or t - it["fire_t"] > it.get("heal_s", I.HIT_S) * sps: lost = True
        elif not up[h]: lost = True
        it["hpl"] = hh
        return got, lost, (bool(w["screen"][p, q]) if q >= 0 else True)

    def _score_player(self, w, pl, p, it, k, q, t, sps, dk, te, ev):
        """an intent anchored to player q: engage (q down after my hit / kill), super (fired, then my damage + its
        damage the same step), the rest (regroup) lost when q is down; unseen = an enemy I do not see / a mate off screen"""
        up = w["up"]; got = lost = False
        seen = w["sees"][p, q] if w["team"][q] != w["team"][p] else w["screen"][p, q]
        if k == "engage":
            ev["in_range"] = ev["d"] <= it["range"]
            if dk[p] > 0 and ev["in_range"] and te[q] > 0: it["hit_t"] = t
            if not up[q]: got = pl[p].kills > 0 or t - it["hit_t"] <= I.HIT_S * sps; lost = not got
        elif k == "super":
            if it["fire_t"] is None and not self._full(pl[p]): it["fire_t"] = t       # fired (ready at the pick: candidates / planner)
            if it["fire_t"] is not None:
                if dk[p] > 0 and te[q] > 0: got = True                    # shortcut: my damage + its damage, same step
                elif not up[q] or t - it["fire_t"] > I.HIT_S * sps: lost = True
            elif not up[q]: lost = True
        elif not up[q]: lost = True
        return got, lost, seen

    def _score_escape(self, w, pl, p, it, t, sps):
        """super at a point (planner super_escape: the landing point, away from the threat; mode place, Sandy's cloak:
        fired at the point); a point is never lost unseen"""
        x, y, up = w["x"], w["y"], w["up"]; got = False
        th = it["threat"]
        dth = float(np.hypot(x[th] - x[p], y[th] - y[p]) / 300.0) if th >= 0 else 0.0
        if it["td0"] is None: it["td0"] = dth
        if it["fire_t"] is None and not self._full(pl[p]): it["fire_t"] = t
        if it["mode"] == "place": got = it["fire_t"] is not None
        elif it["fire_t"] is not None and t - it["fire_t"] >= I.ESC_S * sps:   # not by the 3 s: timeout (Mico's 1 s windup)
            if th < 0 or not up[th] or not w["sees"][p, th] or dth >= it["td0"] + I.ESC_GAIN: got = True
        return got, False, True

    def _score_point(self, s, r, w, pl, p, it, k, px, py, t, sps, d, dk, te, ev):
        """an intent at a point / tile: farm (a box / cube still there, from my raw state2 row), check_bush (a main attack
        aimed at the bush tile, then a hit on an enemy hidden there), hide (on the bush tile, hidden; mode quiet: no main
        attack, the threat near / gone); move_to / hold / avoid score by distance alone (intent.step_reward)"""
        x, y, up, team = w["x"], w["y"], w["up"], w["team"]; got = lost = False
        seen = k != "farm" or bool(I.on_screen(x[p], y[p], px, py, w["W"]))   # unseen rule: anchored targets (players, farm objects)
        gx, gy = min(max(int(px // 300), 0), w["W"] - 1), min(max(int(py // 300), 0), w["H"] - 1)
        if k == "farm":
            if I.gas_margin_t(gx, gy, w["ring"], w["W"], w["H"]) < 0: lost = True
            elif it["obj"] == "box":
                if pl[p].box_damage > 0: it["box_t"] = t
                if not self._raw_has(s, r, p, (px, py), "box"): got = t - it["box_t"] <= I.HIT_S * sps; lost = not got
            elif pl[p].cubes > 0 and d <= I.PICK: got = True
            elif not self._raw_has(s, r, p, (px, py), "cube"): lost = True
        elif k == "check_bush":
            if not s.sl["bush"][gy, gx]: lost = True
            a = getattr(s, "acts", {}).get(p); am = int(pl[p].ammo)
            if a is not None and int(a[1]) == 1 and am < it.get("ammo", -1):   # fire 1 and an ammo bar spent
                to = np.degrees(np.arctan2(py - y[p], px - x[p]))
                if abs((float(a[2]) - to + 180.0) % 360.0 - 180.0) <= I.SPEC["check_bush"]["ang"]:
                    ev["shot"] = True; en = up & (team != team[p]) & ~w["sees"][p] & w["inb"]
                    it["hide_q"] = [int(e) for e in np.flatnonzero(en & (np.abs(w["tx"] - gx) <= 1) & (np.abs(w["ty"] - gy) <= 1))]
                    it["shot_at"] = t
            it["ammo"] = am
            hq = it.get("hide_q") or []
            if hq and dk[p] > 0 and any(te[e] > 0 for e in hq): got = True
            ev["wait"] = bool(hq) and t - it.get("shot_at", t) <= I.HIT_S * sps
            seen = True                                                    # a static tile: never lost unseen
        elif k == "hide":
            if not s.sl["bush"][gy, gx]: lost = True
            en = up & (team != team[p])
            hid = w["inb"][p] and not (en & w["sees"][:, p]).any() and (en & w["screen"][:, p]).any()   # env slider_terms hid_vs
            ev["on"] = (w["tx"][p], w["ty"][p]) == (gx, gy); ev["hid"] = hid or not (en & w["sees"][p]).any()
            if it["mode"] == "quiet":                  # lurk / ambush wait: a main attack reveals me (invalid)
                a = getattr(s, "acts", {}).get(p); am = int(pl[p].ammo)
                if a is not None and int(a[1]) == 1 and am < it.get("ammo", -1): lost = True
                it["ammo"] = am; th = it["threat"]
                if th >= 0:
                    ev["near"] = bool(up[th]) and np.hypot(x[th] - x[p], y[th] - y[p]) / 300.0 <= float(it["near"] or 0.0)
                    ev["gone"] = not up[th] or not w["sees"][p, th]
        return got, lost, seen

    @staticmethod
    def _gas_ends(w, p, q, px, py):
        """--int-gas: the gas ends the intent (me in the gas, or a point / tile target in it)"""
        tx_, ty_ = min(max(int(px // 300), 0), w["W"] - 1), min(max(int(py // 300), 0), w["H"] - 1)
        return I.gas_margin_t(int(w["tx"][p]), int(w["ty"][p]), w["ring"], w["W"], w["H"]) < 0 or \
            (q < 0 and I.gas_margin_t(tx_, ty_, w["ring"], w["W"], w["H"]) < 0)

    def aux_now(self, ids):
        """(B, AUX_W) aux-head labels of the agents of the last poll() from the true state of their battle's current
        response (as train_ppo.priv): AUX layout. The fair visibility rule as nbpc.fair / slider_terms: camera x clamped
        to [3000, W x 300 - 3000], in view iff |dx| < 4500 and -3500 < dy < 2900, a brawler on a bush tile hidden beyond
        900 units (Env.shot_reveal: not while its main attack runs, sl["atk"]); bushes = the live slider mask sl["bush"]."""
        ids = np.asarray(ids, np.int64); B = len(ids); out = np.zeros((B, AUX_W), np.float32)
        if not B: return out
        by = {s.battle: s for s in self.I}; ub, inv = np.unique(ids >> 4, return_inverse=True)
        tab = np.zeros((len(ub), 6, MAXN)); tab[:, 3] = -1; geo = np.zeros((len(ub), 3))   # rows past a battle's players: dead, on no team
        for u, k in enumerate(ub):
            s = by[int(k)]; r = s.inst.resp; pl = r.pl; H, W = s.sl["bush"].shape; n = tag_n(s.cfg.get("tag")); wk = self._kept_world(s)
            a = _pl_words(pl, n) if wk is None else None
            if wk is not None:                           # this response's true state, read already (_keep_world)
                x, y, up, team, inb = wk["x"], wk["y"], wk["up"], wk["team"], wk["inb"]
            elif a is not None:
                x, y = a[:, _PLC["x"]].astype(np.float64), a[:, _PLC["y"]].astype(np.float64)
                up, team = _pl_up(a), a[:, _PLC["reserved"] + 2]
            else:
                x = np.array([pl[q].x for q in range(n)], np.float64); y = np.array([pl[q].y for q in range(n)], np.float64)
                up = [bool(pl[q].alive) and not pl[q].eliminated and pl[q].reserved[3] <= 0 for q in range(n)]
                team = [pl[q].reserved[2] for q in range(n)]
            if wk is None:
                tx, ty = _clamp(x // 300, 0, W - 1).astype(int), _clamp(y // 300, 0, H - 1).astype(int); inb = s.sl["bush"][ty, tx]
            tab[u, :, :n] = [x, y, up, team, inb, s.sl["atk"][:n] if self.shot_reveal and "atk" in s.sl else np.zeros(n)]
            geo[u] = int(r.reserved[0]), W, H
        x, y, al, team, inb, atk = tab[inv].transpose(1, 0, 2); ring, W, H = geo[inv].T; me = ids & 15; ar = np.arange(B)
        mx, my = x[ar, me], y[ar, me]; dx, dy = x - mx[:, None], y - my[:, None]; d = np.hypot(dx, dy)
        en = (al > 0.5) & (team != team[ar, me][:, None])
        camx = _clamp(mx, 3000.0, W * 300 - 3000.0)
        sees = (np.abs(x - camx[:, None]) < 4500) & (dy > -3500) & (dy < 2900) & ~((inb > 0.5) & (atk < 0.5) & (d > 900))
        hb = en & (inb > 0.5) & ~sees & (d <= BUSH_NEAR)
        sec = (np.floor((np.degrees(np.arctan2(dy, dx)) + 22.5) % 360.0 / 45.0)).astype(int) % 8
        col = lambda k: AUX[k][0]
        out[:, :2 * MAXN] = (np.stack([x, y], -1) / 300.0).reshape(B, 2 * MAXN); out[:, col("talive"):col("talive") + MAXN] = en
        out[:, col("me")] = me; out[:, col("gm")] = gas_margin(mx, my, ring, W, H)[0]
        for k in range(8): out[:, col("be") + k] = (hb & (sec == k)).any(1)
        return out

    def cmd_vel(self, ids):
        """(B, 2) tiles / tick: the agents' last commanded move x their brawler speed (sim_plan A2; what the agent uses live
        as its own velocity: BSRL brain.player / play_live). 0 when stopped or before the first action of a battle."""
        by = {s.battle: s for s in self.I}; out = np.zeros((len(ids), 2), np.float32)
        for k, a in enumerate(ids):
            s, p = by[int(a) >> 4], int(a) & 15; act = s.acts.get(p)
            if act is not None and int(act[0]) > 0:
                sp = O.brawler_stats(s.cfg["tag"]["chr"][p])[1] / 6.0   # stats[1] = Speed / 1000; units/s / 300 / 20 ticks
                t = np.deg2rad((int(act[0]) - 1) * 22.5); out[k] = sp * np.cos(t), sp * np.sin(t)
        return out

    def gadget(self, ids):
        """(B,) float32: 1 = the agent's gadget can be used now (obs_v5 self 3): the host publishes gadget state (gad_valid),
        activates this gadget's kind (gad_kind != NONE), a use is left and no cooldown runs, and the brawler is in play.
        All 0 with a host without gadget activation."""
        by = {s.battle: s for s in self.I}; out = np.zeros(len(ids), np.float32)
        for k, a in enumerate(ids):
            s = by.get(int(a) >> 4)
            if s is not None: out[k] = gadget_ready(s.inst.resp, int(a) & 15)
        return out

    def hyper(self, ids):
        """(B,) float32: 1 = the agent can activate its hypercharge now (obs_v5 self 4; hyper_ready): the host runs
        hypercharge (hyp_valid), the card is equipped, the charge is full, it is not active and the brawler is in play.
        All 0 with a host without hyper.c."""
        by = {s.battle: s for s in self.I}; out = np.zeros(len(ids), np.float32)
        for k, a in enumerate(ids):
            s = by.get(int(a) >> 4)
            if s is not None: out[k] = hyper_ready(s.inst.resp, int(a) & 15)
        return out

    def cond(self, ids):
        """(B, N_COND) conditioning vectors (obs_v5.cond) of the agents of the last poll()"""
        by = {s.battle: s for s in self.I}
        if not len(ids): return np.zeros((0, O.N_COND), np.float32)
        name, w, ts, hud = [], [], [], []
        for a in ids:
            s, p = by[int(a) >> 4], int(a) & 15; tag = s.cfg["tag"]; t = tag["team_size"] if tag["groups"][p] else 1
            cubes, left = getattr(s, "hud", (None, None)); c = cubes[p] if cubes else 0
            name.append(tag["chr"][p]); w.append(s.sl["w"][p]); ts.append(t)
            hud.append((min(c, 20) / 10.0, (O.LEFT0[t] if left is None else left) / 10.0))
        # obs_v5.cond's layout for all rows at once (_check asserts the rows equal it): stats, sliders[:10], team size
        # one-hot, HUD, sliders[10:], class one-hot
        w = np.array(w, np.float32); t = np.zeros((len(ids), 3), np.float32); t[np.arange(len(ids)), np.array(ts) - 1] = 1.0
        rows = [O.id_row(b) for b in name]               # an identity brawler: its id_lut / cls_lut rows (= brawler_stats / _class)
        st, cl = (O.id_lut()[1][rows], O.cls_lut()[rows]) if min(rows) >= 0 else \
            (np.stack([O.brawler_stats(b) for b in name]), np.stack([O.brawler_class(b) for b in name]))
        return np.concatenate([st, w[:, :10], t, np.array(hud, np.float32), w[:, 10:], cl], 1)


def _check():
    from types import SimpleNamespace as NS
    def players(n=10, **over):
        pl = [NS(x=1650 + 3000 * (p % 5), y=1650 + 6000 * (p // 5), hp=3000, max_hp=4000, damage_dealt=0, bomb_damage=0, damage_taken=0,
                 box_damage=0, cubes=0, cubes_total=0, gas_damage=0, in_gas=0, kills=0, reserved=[0, 0, p, 0], alive=1, eliminated=0,
                 super_charge=0, super_max=1000, ammo=3000, present=1, elim_rank=0) for p in range(n)]
        for k, v in over.items(): setattr(pl[int(k[1:].split("_", 1)[0])], k.split("_", 1)[1], v)
        return pl
    cub, left = Env._hud(None, NS(cfg={"tag": {"groups": [1, 1, 1, 2, 2, 2, 3, 3, 3, 0]}}),   # cond's HUD numbers
                         NS(pl=players(p0_eliminated=1, p3_eliminated=1, p4_eliminated=1, p5_eliminated=1, p9_cubes_total=4)))
    assert left == 3 and cub[9] == 4 and cub[0] == 0, (left, cub)
    tiles = np.full((40, 60), 27000000); bush = D.table("tiles.csv")["Forest"][0]; wall = D.table("tiles.csv")["Indestructible"][0]
    tiles[5, 5] = bush; tiles[20:23, 30] = bush; tiles[25, 10] = wall
    sl, fresh = _check_sliders(players, tiles, bush)
    _check_ranks(players, NS)
    _check_finish(players, sl, fresh, NS)
    _check_aux(players, tiles, bush, NS)
    _check_shot_reveal(players, tiles, bush, NS)
    _check_trio(players, tiles, bush, NS)
    _check_intents(players, tiles, NS)
    _check_planner(players, tiles, NS)
    _check_who(NS)
    _check_gadgets(NS)
    _check_star_powers()
    _check_gears()
    _check_hyper(NS)
    _check_cond(NS)
    _check_roster()
    _check_profiles()
    print("env_v5 sliders, aux labels, shot reveal, trio 12-player battles, intents, planner hook, identity rows, gadget / hypercharge readiness, star powers, gears, roster ok")


def _check_sliders(players, tiles, bush):
    """slider masks, slider_terms per slider and its trackers, gas_margin, the weight samplers, slider_norm -> (the
    shared slider state, fresh() = a new one)"""
    sl = slider_state(tiles.ravel(), 60, 40, ["Sniper"] * 10, np.random.default_rng(0))
    assert sl["w"].shape == (10, len(SL)) and 0 <= sl["w"].min() and sl["w"].max() <= 2 and sl["range"][0] == 3000
    assert sl["bush"].sum() == 4 and sl["nearcover"][23, 8] and sl["nearcover"][27, 12] and not sl["nearcover"][28, 10]
    t2 = tiles.copy(); t2[25, 10] = 27000000; t2[5, 5] = 27000000; s2 = slider_map(dict(sl), t2.ravel(), 60, 40)   # destroyed
    assert s2["bush"].sum() == 3 and not s2["bush"][5, 5] and not s2["nearcover"][23, 8] and sl["bush"][5, 5]
    col = lambda T, name: T[:, SL.index(name)]
    fresh = lambda: slider_state(tiles.ravel(), 60, 40, ["Sniper"] * 10, np.random.default_rng(0))
    T = slider_terms(sl, players())                      # p0 on the bush tile (5, 5), on p1's screen 10 tiles away: hidden
    assert col(T, "bush_camp")[0] == 0.002 and col(T, "bush_camp")[1:].sum() == 0 and col(T, "bush_control")[0] == 0.005
    assert sl["beh"][0, BEH.index("hidden")] == 1 and sl["beh"][0, BEH.index("bush")] == 1 and sl["beh"][1, BEH.index("bush")] == 0
    T = slider_terms(sl, players(p0_damage_dealt=500, p0_box_damage=1000, p0_cubes=1, p0_cubes_total=1, p1_damage_taken=800))
    assert np.isclose(col(T, "bush_camp")[0], 0.502) and np.isclose(col(T, "collect")[0], 1.2) and col(T, "bush_control")[0] == 0
    assert col(T, "kite")[0] == 0.5 and col(T, "focus")[0] == 0.5 and col(T, "third_party")[0] == 0.5 and col(T, "peek")[0] == 0
    assert col(T, "kite")[1] == 0 and col(T, "protect").sum() == 0 and np.isclose(col(T, "aggressive")[0], 0.502)   # + p1 in range
    g = fresh(); slider_terms(g, players(p0_eliminated=1, p2_eliminated=1, p3_eliminated=1, p4_eliminated=1, p5_eliminated=1,
                                          p6_eliminated=1, p7_eliminated=1, p8_eliminated=1, p9_eliminated=1, p1_x=15000))
    assert g["beh"][0, BEH.index("hidden")] == 0 and g["beh"][1, BEH.index("alive")] == 1   # A4: a bush with nobody around is no hiding
    gas = players(p0_damage_dealt=500, p1_damage_taken=800, p1_gas_damage=800, p0_box_damage=1000, p0_in_gas=1)
    T = slider_terms(fresh(), gas)                       # A2: gas damage is no enemy hit; A5: no farming in the gas
    assert col(T, "third_party")[0] == 0 and col(T, "focus")[0] == 0 and col(T, "collect")[0] == 0 and col(T, "kite")[1] == 0.0
    T = slider_terms(sl, players(p0_hp=1000)); assert col(T, "retreat")[0] == 0 and sl["low"][0]
    T = slider_terms(sl, players(p0_hp=1600)); assert np.isclose(col(T, "retreat")[0], 0.6)
    T = slider_terms(sl, players(p0_hp=3500)); assert np.isclose(col(T, "retreat")[0], 1.9) and not sl["low"][0]
    T = slider_terms(sl, players(p0_hp=3600, p0_x=1800)); assert col(T, "retreat")[0] == 0
    T = slider_terms(fresh(), players(p0_damage_dealt=1000, p0_kills=1)); assert np.isclose(col(T, "aggressive")[0], 1.502)
    T = slider_terms(fresh(), players(p0_hp=1000)); assert col(T, "aggressive")[0] == 0   # in range but low: no engagement pay
    assert slider_terms(fresh(), players(p1_x=9000))[0, SL.index("aggressive")] == 0      # nobody in range
    assert gas_margin(1650, 1650, 4, 60, 40) == (1, 15.5) and gas_margin(-5, 99999, 0, 60, 40)[0] == 0
    T = slider_terms(fresh(), players(), ring=4); assert col(T, "gas_safe")[0] == -0.002 and col(T, "gas_safe")[6] == 0   # p0 1 tile in, p6 10 in
    T = slider_terms(fresh(), players(p0_in_gas=1), ring=6); assert col(T, "gas_safe")[0] == -0.01
    T = slider_terms(fresh(), players(p0_x=9150, p0_y=6150), ring=18); assert col(T, "gas_safe")[0] == 0   # endgame zone (1.5): no near-gas cost
    g = fresh(); slider_terms(g, players(p0_hp=1000))   # A1 / A7: knocked out low, respawned full: no retreat for the refill
    ko = players(p0_hp=0); ko[0].reserved = [0, 0, 0, 100]; assert not slider_terms(g, ko)[0].any()
    assert col(slider_terms(g, players(p0_hp=4000)), "retreat")[0] == 0 and g["beh"][0, BEH.index("alive")] == 2
    g = fresh(); slider_terms(g, players(p0_hp=1000)); assert col(slider_terms(g, players(p0_hp=1400, p0_cubes=1, p0_cubes_total=1)), "retreat")[0] == 0
    g = fresh(); slider_terms(g, players(p0_cubes=3, p0_cubes_total=3))           # cubes lost at a knock-out / an elimination
    ko = players(); ko[0].reserved = [0, 0, 0, 100]; assert col(slider_terms(g, ko), "collect")[0] == -3
    g = fresh(); slider_terms(g, players(p0_cubes=2, p0_cubes_total=2))
    assert col(slider_terms(g, players(p0_eliminated=1, p0_cubes_total=2)), "collect")[0] == -2 and g["beh"][0, BEH.index("cubes_max")] == 2
    mates = lambda **o: [setattr(q, "reserved", [0, 0, 0 if k < 3 else k, 0]) or q for k, q in enumerate(players(**o))]
    g = fresh(); T = slider_terms(g, mates(p2_damage_taken=1000, p2_x=2500, p0_damage_dealt=400))   # A3: peel, no proximity pay
    assert np.isclose(col(T, "protect")[0], 0.4) and col(T, "protect")[1] == 0
    for k in range(8): slider_terms(g, mates())          # steps k+1 .. k+8
    assert np.isclose(col(slider_terms(g, mates(p0_damage_dealt=400, p2_x=2500)), "protect")[0], 0.4)   # step k+9: still (10 steps)
    assert col(slider_terms(g, mates(p0_damage_dealt=400, p2_x=2500)), "protect")[0] == 0
    T = slider_terms(fresh(), mates(p2_damage_taken=1000, p0_damage_dealt=400)); assert col(T, "protect")[0] == 0   # p2 15+ tiles away
    assert slider_terms(fresh(), mates())[:, SL.index("protect")].sum() == 0   # being near a mate pays nothing by itself
    T = slider_terms(fresh(), mates(p1_x=2500)); assert np.allclose(col(T, "leash")[:3], [0.002, 0.002, 0])   # 850 apart: band
    T = slider_terms(fresh(), mates(p1_x=1800)); assert np.allclose(col(T, "leash")[:3], [-0.002, -0.002, 0])   # 150 apart: clump
    assert not slider_terms(fresh(), mates())[:, SL.index("leash")].any() and not slider_terms(fresh(), players())[:, SL.index("leash")].any()
    hb = players(p1_x=4500, p1_y=6300, p1_damage_taken=500, p0_damage_dealt=300, p0_x=4500, p0_y=4200)   # p1 in the bush (15, 21)
    tiles2 = tiles.copy(); tiles2[21, 15] = bush; g = slider_state(tiles2.ravel(), 60, 40, ["Sniper"] * 10, np.random.default_rng(0))
    assert np.isclose(col(slider_terms(g, hb), "bush_control")[0], 0.3)   # hidden in a bush 7 tiles off, in range, hit
    w = slider_state(tiles.ravel(), 60, 40, [], np.random.default_rng(0), w=O.preset_vec("bush_camper"))["w"]
    assert w.shape == (10, len(SL)) and (w == O.preset_vec("bush_camper")).all()
    r0, r1 = np.random.default_rng(5), np.random.default_rng(5)
    assert np.array_equal(sample_sliders(r0, 10), r1.uniform(0, 2, (10, len(SL))))   # uniform = the original draws
    m = sample_sliders(np.random.default_rng(1), 4000, "mix"); pre = np.stack([O.preset_vec(k) for k in O.PRESETS])
    exact = (m[:, None] == pre[None]).all(2).any(1).mean(); sparse = ((m == 0.5) | (m == 2.0)).all(1).mean()
    assert m.min() >= 0 and m.max() <= 2 and 0.08 < exact < 0.13 and 0.08 < sparse < 0.15, (exact, sparse)
    assert (slider_norm("") == 1).all() and slider_norm("measured").shape == (len(SL),)
    dead = players(p0_alive=0, p0_damage_dealt=900); assert not slider_terms(sl, dead)[0].any()
    return sl, fresh


def _check_ranks(players, NS):
    """player_ranks / team_ranks: solo ranks, a team's best rank once it is out, the estimate when cut short"""
    pl = players(p0_alive=0, p1_eliminated=1, p2_eliminated=1, p3_eliminated=1)          # team placement
    for p, k in ((0, 9), (1, 8), (2, 10), (3, 7)): pl[p].elim_rank = k
    pr, dd = player_ranks(NS(done=0, alive=6, winner=-1, pl=pl))
    assert list(pr[:5]) == [9, 8, 10, 7, 3.5] and list(dd[:5]) == [1, 1, 1, 1, 0]
    g = [1, 1, 2, 2, 2, 0, 0, 0, 0, 0]                   # team 1 out (best 8), team 2 alive through p4, rest alone
    tr = team_ranks(g, pr, dd, False); assert list(tr[:2]) == [8, 8] and np.isnan(tr[2:5]).all() and tr[5] == 3.5
    assert list(team_ranks(g, pr, dd, True)[:5]) == [8, 8, 3.5, 3.5, 3.5]                     # cut short: p4's estimate
    assert np.array_equal(team_ranks([0] * 10, pr, dd, False), pr)                            # solo: own rank


def _check_finish(players, sl, fresh, NS):
    """Env._finish_step on MAEnv stand-ins: team placement held until the team is out, respawn (no hp gain, dead),
    the slider reward and episode row sums, norm_from, the aux hit label te"""
    def fake(self, i, r):                                # MAEnv._finish_step stand-in: the final transitions of r.fin
        for p in r.fin: rk = r.pl[p].elim_rank; self._trans.append((16 + p, 1.0, True, {"place": (10 - rk) / 9, "win": 0.0}, rk))
        self.I[i].battle += r.over
    env = Env.__new__(Env); env._trans, env.episodes, env.w, env.slider_scale = [], [], {"place": 5.0, "win": 3.0}, 0.0
    for groups, want in (([0] * 10, [1.0, 1.0]), ([1, 1] + [0] * 8, [1.0, 1.0 + 5 * (10 - 3) / 9 - 5 * (10 - 8) / 9])):
        env.I = [NS(sl=sl, cfg={"tag": {"groups": groups}}, hold={}, battle=1, pos={}, ptick=0, pjump=set(), agents={}, wprev=set())]
        mk = lambda fin, over, **o: NS(pl=players(**o), fin=fin, over=over, tick=1, njumps=0, jumps=[], done=0, alive=8, winner=-1, reserved=[0] * 8)
        r1 = mk([1], 0, p1_eliminated=1); r1.pl[1].elim_rank = 8
        r2 = mk([0], 0, p0_eliminated=1, p1_eliminated=1); r2.pl[0].elim_rank = 3; r2.pl[1].elim_rank = 8
        sup, MAEnv._finish_step = MAEnv._finish_step, fake
        try:
            env._finish_step(0, r1); n1 = len(env._trans); env._finish_step(0, r2)
        finally: MAEnv._finish_step = sup
        got = {a & 15: rw for a, rw, *_ in env._trans}; env._trans = []
        assert n1 == (0 if groups[0] else 1) and np.allclose([got[0], got[1]], want), (groups, n1, got)   # p1 held until p0 out
    def fake2(self, i, r):                               # p0 steps on: its hp term is the host's hp change
        self._trans.append((16, 2.0 * r.pl[0].hp / 1000, False, {"hp": r.pl[0].hp / 1000, "place": 0.0, "win": 0.0}, None))
    env.w = {"hp": 2.0}; env.I = [NS(sl=sl, cfg={"tag": {"groups": [1, 1] + [0] * 8}}, hold={}, battle=1, pos={}, ptick=0, pjump=set(), agents={0: 16}, wprev=set())]
    sup, MAEnv._finish_step = MAEnv._finish_step, fake2
    try:
        rw = mk([], 0, p0_hp=0); rw.pl[0].reserved[3] = 120; env._finish_step(0, rw)       # respawning: hp 0, dead
        assert env.dead([16, 17]).tolist() == [True, False] and env._trans[-1][3]["dead"] == 1.0
        env._finish_step(0, mk([], 0, p0_hp=4000))                                         # back with full hp
        assert env._trans[-1][1] == 0.0 and env._trans[-1][3]["hp"] == 0.0 and not env.dead([16]).any()
        assert env.resp == {"out": 1, "back": 1, "wiped": 0}
    finally: MAEnv._finish_step = sup
    def fake3(self, i, r):                               # p0 steps on with base reward 0 and finishes: an episode row
        self._trans.append((16, 0.0, False, {"hp": 0.0, "place": 0.0, "win": 0.0}, None)); self.episodes.append({"player": 0, "ret": 0.0, "terms": {}})
    sl3 = fresh(); sl3["w"][:] = 2.0; env.slider_scale = 0.5; env.slider_norm = np.full(len(SL), 3.0); env.w = {}
    env.I = [NS(sl=sl3, cfg={"tag": {"groups": [0] * 10}}, hold={}, battle=1, pos={}, ptick=0, pjump=set(), agents={0: 16}, wprev=set())]
    sup, MAEnv._finish_step = MAEnv._finish_step, fake3
    try: env._finish_step(0, mk([], 0)); env._finish_step(0, mk([], 0, p0_damage_dealt=1000))   # hidden, then an ambush hit
    finally: MAEnv._finish_step = sup
    want = 2.0 * 3.0 * 0.5 * np.array([0.002 + 0.005 + 0.002, 0.002 + 1.0 + 1.0 + 1.002])   # weight x norm x scale x (bush_camp + bush_control's
    # new tile + aggressive's engagement; bush_camp + ambush + kite + aggressive)
    assert np.allclose([t[1] for t in env._trans[-2:]], want), [t[1] for t in env._trans[-2:]]
    row = env.episodes[-1]; assert np.isclose(row["terms"]["sn_bush_camp"], 3 * 1.004) and np.isclose(row["terms"]["s_bush_camp"], 1.004)
    assert row["beh"]["alive"] == 2 and row["sliders"] == [2.0] * len(SL) and np.isclose(row["terms"]["sa_bush_camp"], 1.004)
    nr = lambda ts, leash, sa: {"sliders": [1.0] * len(SL), "tag": {"team_size": ts},
                                "terms": {**{"s_" + k: 1.0 for k in SL}, "s_leash": leash, **({"sa_leash": sa} if sa is not None else {})}}
    f, m = norm_from([nr(3, 0.01, 0.4), nr(3, -0.01, 0.6), nr(1, 0.0, 0.0)])   # band / clump cancel in the sum, not in |term|
    assert np.isclose(m["leash"], 0.5) and np.isclose(f["leash"], 1.0) and np.isclose(f["kite"], 0.5)   # leash: team rows only
    assert np.isclose(norm_from([nr(3, 0.2, None)])[1]["leash"], 0.2)   # rows without sa_: |s_|
    def fake4(self, i, r):                               # p0 takes 800 damage, 300 of it from the gas
        self._trans.append((16, 0.0, False, {"hp": 0.0, "place": 0.0, "win": 0.0}, None))
    env.I = [NS(sl=fresh(), cfg={"tag": {"groups": [0] * 10}}, hold={}, battle=1, pos={}, ptick=0, pjump=set(), agents={0: 16}, wprev=set())]
    sup, MAEnv._finish_step = MAEnv._finish_step, fake4
    try: env._finish_step(0, mk([], 0, p0_damage_taken=800, p0_gas_damage=300))
    finally: MAEnv._finish_step = sup
    assert np.isclose(env._trans[-1][3]["te"], 0.5), env._trans[-1][3]          # aux hit label: enemy damage only


def _check_profiles():
    ps = native_profiles("none, human,hard"); assert ps == ["none", "human", "hard"] and native_profiles("") is None
    f = profile_env(ps); assert f(0) is None and f(1) == {"NB_BOT_PROFILE": "human"} and f(5) == {"NB_BOT_PROFILE": "hard"}
    assert profile_env(None) is None and plain_inst(ps, 3) and not plain_inst(ps, 4) and plain_inst(None, 4)
    try: native_profiles("human,easy"); raise AssertionError("bad profile accepted")
    except SystemExit: pass
    c = with_native_lead({"seed": 1}, 0.7); assert c["lead_mask"] == 1023 and c["lead_frac"] == 0.7 and with_native_lead({"seed": 1}, 0) == {"seed": 1}


def _check_roster():
    """the battle pool (issue #23): the playable brawlers, not the other forms or event transforms (the game's tables)"""
    hs, fs = heroes(), forms()
    import v70_port
    assert len(hs) == 106 + sum(n in hs for n in v70_port.PORTED_HEROES) and len(fs) == 9 and not set(hs) & set(fs) \
        and set(hs) | set(fs) == set(O.hero_names()), (len(hs), fs)   # 106 + Cosmo / Vince once v70_port ran
    assert {"MechaDudeBig", "CannonGirlSmall", "DiggerDrill", "GeishaTransformed", "SuperNovaCactus"} <= set(fs)
    assert {"MechaDude", "CannonGirl", "Digger", "Geisha", "ShotgunGirl", "KatanaKid", "FutureGirl"} <= set(hs)
    assert all(O.id_row(f) >= 0 for f in fs)                                    # forms keep their identity rows
    cfg = make_battle_fn(10, seed0=7)(np.random.default_rng(1), 0)
    assert set(cfg["tag"]["chr"]) <= set(hs), cfg["tag"]["chr"]
    gc = gadget_cards()                                                         # Disabled TRUE (Driller_Proto, Baseball_Proto): out
    assert len(gc["Driller"]) == 2 and len(gc["Baseball"]) == 2, (gc.get("Driller"), gc.get("Baseball"))


def _check_gears():
    """the gear loadout request: the game's gear_boosts.csv, the allowed rule, LIVE-only by default, drawn after the star powers"""
    import gear_check
    g = {r["name"]: r for r in gear_rows()}
    assert len(g) >= 19 and g["ForestSpeed"]["id"] == 62000000 and g["SuperBulletSpeed"]["id"] == 62000018, sorted(g)
    assert all(r["type"] == r["id"] - 62000000 for r in g.values())   # this build: the row order is the LogicType order
    assert g["ConsumableShield"]["all"] and g["ConsumableShield"]["value"] == 900 and not g["ReloadSpeed"]["all"]
    assert gear_ok(g["ReloadSpeed"], "ElectroSniper") and not gear_ok(g["ReloadSpeed"], "Gunslinger") and not gear_ok(g["SuperHealth"], "ShotgunGirl")
    assert set(gear_check.LIVE) <= set(g), set(gear_check.LIVE) - set(g)
    hs = heroes(); ga, gl = gear_cards(False), gear_cards()
    assert all(set(gl[b]) <= set(ga[b]) for b in hs) and all(len(ga[b]) >= 5 for b in hs)
    cfg = with_gears({"div": {}, "tag": {"chr": hs[:10]}}, np.random.default_rng(0))
    assert all(len(set(x)) == len(x) <= 2 and set(x) <= set(gl[b]) for x, b in zip(cfg["div"]["gear"], hs[:10]))
    r1, r2 = np.random.default_rng(5), np.random.default_rng(5)
    c1 = make_battle_fn(3, seed0=7, gadgets=True, star_powers=True)(r1, 0)
    c2 = make_battle_fn(3, seed0=7, gadgets=True, star_powers=True, gears=True)(r2, 0)
    assert c1["tag"] == c2["tag"] and c1["div"]["star"] == c2["div"]["star"] and "gear" not in c1["div"] and len(c2["div"]["gear"]) == 10
    from nbpc import instance as NI
    d = P.Div(); NI.set_div(d, {"gear": [[62000004, 62000000], [], [62000001]]})
    assert [list(d.gear[i]) for i in range(4)] == [[62000004, 62000000], [0, 0], [62000001, 0], [0, 0]]


def _check_star_powers():
    """the star power loadout request: the game's cards.csv, LIVE-only by default, drawn after the gadgets"""
    import star_audit
    sa, sl, hs = star_cards(False), star_cards(), heroes()
    assert sum(map(len, sa.values())) >= 200 and all(c // 1000000 == T_CARD for v in sa.values() for c in v)
    assert all(set(v) <= set(sa[b]) for b, v in sl.items()) and sum(map(len, sl.values())) <= len(star_audit.equipped())
    for live in (False, True):
        sc = star_cards(live); cfg = with_star_powers({"div": {"chr": [0] * 16}, "tag": {"chr": hs[:10]}}, np.random.default_rng(0), live)
        assert all((c in sc.get(b, [])) or (c == 0 and not sc.get(b)) for c, b in zip(cfg["div"]["star"], hs[:10]))
    r1, r2 = np.random.default_rng(4), np.random.default_rng(4)
    c1, c2 = make_battle_fn(3, seed0=7, gadgets=True)(r1, 0), make_battle_fn(3, seed0=7, gadgets=True, star_powers=True)(r2, 0)
    assert c1["tag"] == c2["tag"] and c1["div"]["gadget"] == c2["div"]["gadget"] and "star" not in c1["div"] and len(c2["div"]["star"]) == 10


def _check_gadgets(NS):
    """gadget readiness from the host's gad_* fields (fake responses) and the loadout request (the game's cards.csv)"""
    pl = lambda **o: NS(**{"alive": 1, "eliminated": 0, "reserved": [0, 0, 0, 0], **o})
    def resp(valid=1, kind=P.GAD_DASH, charges=3, cd=0, **o):
        return NS(gad_valid=valid, gad_kind=[kind] * 16, gad_charges=[charges] * 16, gad_cd=[cd] * 16, pl=[pl(**o)] * 16)
    assert gadget_ready(resp(), 0) and not gadget_ready(NS(pl=[pl()] * 16), 0)          # a host without gad_*: never
    for bad in (dict(valid=0), dict(kind=P.GAD_NONE), dict(charges=0), dict(cd=5), dict(alive=0), dict(eliminated=1), dict(reserved=[0, 0, 0, 40])):
        assert not gadget_ready(resp(**bad), 0), bad
    env = Env.__new__(Env); env.I = [NS(battle=3, inst=NS(resp=resp())), NS(battle=4, inst=NS(resp=resp(cd=2)))]
    assert env.gadget(np.array([3 << 4 | 2, 4 << 4 | 2, 9 << 4])).tolist() == [1, 0, 0]       # unknown battle: 0
    gc = gadget_cards(); hs = heroes()
    assert gc and all(k // 1000000 == T_CARD for v in gc.values() for k in v) and sum(b in gc for b in hs) > len(hs) // 2, len(gc)
    cfg = with_gadgets({"div": {"chr": [0] * 16}, "tag": {"chr": hs[:10]}}, np.random.default_rng(0))
    assert all((g in gc.get(b, [])) or (g == 0 and not gc.get(b)) for g, b in zip(cfg["div"]["gadget"], hs[:10]))
    r1, r2 = np.random.default_rng(4), np.random.default_rng(4)                              # gadgets drawn last: the battle
    c1, c2 = make_battle_fn(3, seed0=7)(r1, 0), make_battle_fn(3, seed0=7, gadgets=True)(r2, 0)   # is the same without them
    assert c1["tag"] == c2["tag"] and c1["ctl"] == c2["ctl"] and "gadget" not in c1["div"] and len(c2["div"]["gadget"]) == 10


def _check_hyper(NS):
    """hypercharge readiness from the host's hyp_* fields (fake responses) and the loadout request"""
    pl = lambda **o: NS(**{"alive": 1, "eliminated": 0, "reserved": [4000, 4000, 0, 0], **o})
    def resp(valid=1, card=23000777, left=0, **o):
        return NS(hyp_valid=valid, hyp_card=[card] * 16, hyp_left=[left] * 16, pl=[pl(**o)] * 16)
    assert hyper_ready(resp(), 0) and not hyper_ready(NS(pl=[pl()] * 16), 0)                 # a host without hyp_*: never
    for bad in (dict(valid=0), dict(card=0), dict(left=30), dict(reserved=[3999, 4000, 0, 0]), dict(reserved=[0, 0, 0, 0]),
                dict(alive=0), dict(eliminated=1), dict(reserved=[4000, 4000, 0, 40])):
        assert not hyper_ready(resp(**bad), 0), bad
    env = Env.__new__(Env); env.I = [NS(battle=3, inst=NS(resp=resp())), NS(battle=4, inst=NS(resp=resp(left=2)))]
    assert env.hyper(np.array([3 << 4 | 2, 4 << 4 | 2, 9 << 4])).tolist() == [1, 0, 0]        # unknown battle: 0
    hb = hyper_brawlers(); assert "ShotgunGirl" in hb and len(hb) > 50, len(hb)
    r1, r2 = np.random.default_rng(4), np.random.default_rng(4)                              # no draw: the same battle
    c1, c2 = make_battle_fn(3, seed0=7, gadgets=True)(r1, 0), make_battle_fn(3, seed0=7, gadgets=True, hyper=True)(r2, 0)
    assert c1["tag"] == c2["tag"] and c1["div"]["gadget"] == c2["div"]["gadget"] and "hyper" not in c1["div"]
    assert c2["div"]["hyper"] == list(range(10))


def _check_cond(NS):
    """Env.cond's batched rows equal obs_v5.cond per agent (team size from the groups, HUD numbers, no HUD yet)"""
    hs = heroes(); rng = np.random.default_rng(5); env = Env.__new__(Env); env.I = []
    for b, (ts, hud) in enumerate(((1, ([0, 3, 25] + [1] * 7, 6)), (2, ([2] * 10, None)), (3, None))):
        s = NS(battle=b, sl={"w": rng.uniform(0, 2, (10, len(SL)))}, cfg={"tag": {"chr": [hs[int(k)] for k in rng.integers(len(hs), size=10)],
               "team_size": ts, "groups": [0, 0] + [1] * 8}})
        if hud is not None: s.hud = hud
        env.I.append(s)
    ids = np.array([b << 4 | p for b in range(3) for p in range(10)])
    want = np.stack([O.cond(s.cfg["tag"]["chr"][p], s.sl["w"][p], s.cfg["tag"]["team_size"] if p >= 2 else 1,
                            s.hud[0][p] if getattr(s, "hud", None) else 0, getattr(s, "hud", (0, None))[1]) for s in env.I for p in range(10)])
    got = env.cond(ids); assert got.dtype == want.dtype and np.array_equal(got, want) and env.cond([]).shape == (0, O.N_COND)


def _check_aux(players, tiles, bush, NS):
    """Env.aux_now on a synthetic battle: positions, alive enemies (no mate, no respawning player), gas margin, hidden
    enemies in bushes by sector (900 < d <= 1500 units, a mate / a respawning enemy / one too far do not count)"""
    tl = tiles.copy()
    for ty, tx in ((18, 15), (14, 19), (14, 21), (14, 12), (12, 13)): tl[ty, tx] = bush
    pl = players(p0_x=4650, p0_y=4350, p1_x=4650, p1_y=5400, p2_x=5700, p2_y=4350, p3_x=6450, p3_y=4350, p4_x=3600, p4_y=4350,
                 p6_x=3900, p6_y=3600)
    pl[2].reserved = [0, 0, 0, 0]; pl[4].reserved = [0, 0, 4, 50]   # p2: p0's mate; p4: respawning
    env = Env.__new__(Env)
    env.I = [NS(battle=1, inst=NS(resp=NS(pl=pl, reserved=[3, 0, 0, 0])), sl=slider_state(tl.ravel(), 60, 40, [], np.random.default_rng(0)),
                cfg={"tag": {"groups": [0] * 10}})]
    A = aux_split(env.aux_now([16, 17, 18]))
    assert np.allclose(A["tpos"][0, 0], [15.5, 14.5]) and np.allclose(A["tpos"][1], A["tpos"][0]) and list(A["me"]) == [0, 1, 2]
    assert A["talive"][0].tolist() == [0, 1, 0, 1, 0, 1, 1, 1, 1, 1, 0, 0] and A["tpos"].shape == (3, MAXN, 2) and A["talive"][1, 0] == 1 and A["talive"][2, 0] == 0
    assert A["gm"][0] == 14 - 3, A["gm"]                    # tile (15, 14) on a 60 x 40 map, storm ring 3
    assert np.flatnonzero(A["be"][0]).tolist() == [2, 5], A["be"][0]   # p1 below (90 deg), p6 up-left (225 deg)
    assert np.flatnonzero(A["be"][2]).tolist() == [3] and env.aux_now([]).shape == (0, AUX_W)   # p2: p1 down-left 1485 away; p3 750 away = seen


def _check_shot_reveal(players, tiles, bush, NS):
    """Env.shot_reveal (issue #92): attack_ticks from skills.csv, shot_reveal's timing from ammo drops, fair_vis /
    slider_terms / Env._world / Env.aux_now reveal an attacker in a bush only with it on, and fair_vis agrees with
    nbpc.fair on a state2 row whose bush feature the host's encoder clears while the brawler attacks (encode.c)"""
    assert [attack_ticks(b) for b in ("Sniper", "Enrager", "Gunslinger", "MinigunDude", None)] == [3, 5, 13, 19, 3]
    sl = slider_state(tiles.ravel(), 60, 40, ["Sniper", "Enrager", "Gunslinger"] + ["Sniper"] * 7, np.random.default_rng(0))
    seen = []
    for t, am in ((0, 3000), (2, 2000), (4, 2100), (6, 1100), (8, 1200), (10, 1300), (12, 1400), (14, 1500), (16, 1600)):
        pl = players(p0_ammo=am, p1_ammo=am, p2_ammo=am); pl[3].ammo = 3000 if t < 8 else 900   # p3: a refill (respawn), then a drop
        seen.append(shot_reveal(sl, pl, t, max(t - 2, 0))[:4].tolist())
    a = np.array(seen)                                   # ticks 2 and 6 drop: Piper 1 response each, Edgar 2, Colt 13 ticks from 5
    assert a[:, 0].tolist() == [0, 1, 0, 1, 0, 0, 0, 0, 0] and a[:, 1].tolist() == [0, 1, 1, 1, 1, 0, 0, 0, 0], a
    assert a[:, 2].tolist() == [0, 1, 1, 1, 1, 1, 1, 1, 1] and a[:, 3].tolist() == [0, 0, 0, 0, 1, 0, 0, 0, 0], a
    # p0 in the bush (5, 5), p1 10 tiles E: hidden, unless attacking (slider_terms bush_camp / the beh "hidden" counter)
    x, y = np.array([1650.0, 4650.0]), np.array([1650.0, 1650.0]); inb = np.array([True, False])
    assert not fair_vis(x, y, inb, 60)[1][1, 0] and fair_vis(x, y, inb, 60, [True, False])[1][1, 0]
    assert not fair_vis(x, y, inb, 60, [False, True])[1][1, 0] and fair_vis(x, y, inb, 60, [True, False])[0][1, 0]
    g = slider_state(tiles.ravel(), 60, 40, ["Sniper"] * 10, np.random.default_rng(0))
    T0 = slider_terms(g, players()); g = slider_state(tiles.ravel(), 60, 40, ["Sniper"] * 10, np.random.default_rng(0))
    T1 = slider_terms(g, players(), atk=np.eye(10, dtype=bool)[0])
    assert T0[0, SL.index("bush_camp")] == 0.002 and T1[0, SL.index("bush_camp")] == 0 and not g["hid"][0]
    # nbpc.fair on the host's state2 rows: the encoder writes the enemy's bush feature (10) as "on a bush and not
    # attacking", fair hides by it: the same answer as fair_vis with atk (observer p1 at (4500, 1650), enemy 1500 W / 600 W)
    for dx in (-1500.0, -600.0):
        for at in (False, True):
            vec = np.zeros((1, FAIR.IT0 + FAIR.IT_K * FAIR.IT_F), np.float32); vec[0, 10], vec[0, 11] = 4500.0 / 18000, 1650.0 / 12000
            e = vec[0, FAIR.EN0:FAIR.EN0 + FAIR.EN_F]; e[0], e[1], e[10] = 1, dx / FAIR.R, float(not at)
            xx = np.array([4500.0 + dx, 4500.0]); want = fair_vis(xx, np.array([1650.0, 1650.0]), np.array([True, False]), 60, [at, False])[1][1, 0]
            assert bool(FAIR.enemy_visible(vec, 60, 40)[0, 0]) == bool(want) == (at or dx > -900), (dx, at)
    # Env: _world and aux_now read sl["atk"] only with shot_reveal on (p1 in a bush 1050 units below p0: aux sector 2)
    tl = tiles.copy(); tl[18, 15] = bush
    pl = players(p0_x=4650, p0_y=4350, p1_x=4650, p1_y=5400)
    env = Env.__new__(Env); g = slider_state(tl.ravel(), 60, 40, [], np.random.default_rng(0)); g["atk"][1] = True
    env.I = [NS(battle=1, inst=NS(resp=NS(pl=pl, reserved=[3, 0, 0, 0])), sl=g, cfg={"tag": {"groups": [0] * 10}})]
    assert aux_split(env.aux_now([16]))["be"][0, 2] == 1 and not env._world(env.I[0])["sees"][0, 1]
    env.shot_reveal = 1
    assert aux_split(env.aux_now([16]))["be"][0, 2] == 0 and env._world(env.I[0])["sees"][0, 1]


def _check_trio(players, tiles, bush, NS):
    """the real Trio Showdown (12 players, 4 x 3) wherever the sim sized things for 10: battle_fn, slider state, HUD numbers, ranks
    and places, the aux labels and MAEnv's own place; solo / duo stay 10"""
    assert (battle_n(1), battle_n(2), battle_n(3), tag_n(None), tag_n({"groups": [0] * 12}), tag_n({"n": 12, "groups": [0]})) == (10, 10, 12, 10, 12, 12)
    assert rank10(1, 12) == 1 and rank10(12, 12) == 10 and rank10(7, 10) == 7 and np.isclose(rank10(6.5, 12), 1 + 5.5 * 9 / 11)
    T = D.table("locations.csv"); pool = {T[n][1]["Map"] for n in locations()}
    tl = trio_locations(locations()); assert len(tl) >= 20 and all(T[n][1]["Map"] in pool and T[n][1]["GameModeVariation"] == "TrioShowdown" for n in tl)
    assert trio_of("Survival612") == "SurvivalTrio612" and trio_of("Survival_nope") is None and trio_locations(["Survival612"]) == ["SurvivalTrio612"]
    bf = make_battle_fn(10, seed0=7, p_team=1.0); seen = collections.Counter(); rng = np.random.default_rng(3)
    for k in range(60):
        c = bf(rng, 0); tag = c["tag"]; ts, n = tag["team_size"], tag["n"]; seen[ts] += 1
        assert n == battle_n(ts) == len(tag["chr"]) == len(tag["groups"]) == len(c["div"]["team_groups"]) and set(c["ctl"]) <= set(range(n)) and len(c["ctl"]) == 10
        assert D.players_of(c["div"]["location"]) == n and all(c["div"]["chr"][p] for p in range(n)) and not any(c["div"]["chr"][n:])
        if ts == 3:
            assert tag["groups"] == [1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4] and tag["loc"] in tl and T[tag["loc"]][1]["Map"] in pool
        else:
            assert max(tag["groups"]) == 5 and tag["groups"].count(0) == 0 and sorted(tag["groups"]) == [1, 1, 2, 2, 3, 3, 4, 4, 5, 5]
    assert seen[2] > 10 and seen[3] > 10 and seen[1] == 0, seen
    solo = [make_battle_fn(10, seed0=7, p_team=0.0)(np.random.default_rng(k), 0) for k in range(3)]
    assert all(c["tag"]["n"] == 10 and c["tag"]["groups"] == [0] * 10 and "team_groups" not in c["div"] and D.players_of(c["div"]["location"]) == 10 for c in solo)
    g12 = make_battle_fn(10, seed0=7, p_team=1.0, gen={0: "/x/genmap/game"}, p_gen=1.0)
    assert all(g12(np.random.default_rng(k), 0)["tag"]["team_size"] <= 2 for k in range(20))   # a generated layout has no trio spawns: duo
    # per-battle state of 12 players
    sl = slider_state(tiles.ravel(), 60, 40, ["Sniper"] * 12, np.random.default_rng(0), n=12)
    assert sl["w"].shape == (12, len(SL)) and sl["beh"].shape[0] == 12 and slider_terms(sl, players(12)).shape == (12, len(SL))
    g = [p // 3 + 1 for p in range(12)]; tag = {"groups": g, "n": 12}
    cub, left = Env._hud(None, NS(cfg={"tag": tag}), NS(pl=players(12, p0_eliminated=1, p3_cubes_total=5, p11_cubes_total=2)))
    assert len(cub) == 12 and cub[3] == 5 and cub[11] == 2 and left == 4
    pl = players(12, **{"p%d_eliminated" % p: 1 for p in range(3, 6)})
    cub, left = Env._hud(None, NS(cfg={"tag": tag}), NS(pl=pl)); assert left == 3
    for p, k in ((3, 12), (4, 11), (5, 9)): pl[p].elim_rank = k
    pr, dd = player_ranks(NS(done=0, alive=9, winner=-1, pl=pl), 12)
    assert len(pr) == len(dd) == 12 and list(pr[3:6]) == [12, 11, 9] and dd[3:6].all() and pr[0] == 5.0 and not dd[:3].any()
    tr = team_ranks(g, pr, dd, False); assert list(tr[3:6]) == [9, 9, 9] and np.isnan(tr[:3]).all() and np.isnan(tr[6:]).all()
    pl[0].eliminated = pl[1].eliminated = pl[2].eliminated = 1; pl[0].elim_rank, pl[1].elim_rank, pl[2].elim_rank = 8, 7, 6
    pr, dd = player_ranks(NS(done=0, alive=6, winner=-1, pl=pl), 12); tr = team_ranks(g, pr, dd, False); assert list(tr[:6]) == [6, 6, 6, 9, 9, 9]
    pl = players(12); pr, dd = player_ranks(NS(done=1, alive=3, winner=9, pl=pl), 12)   # the end: the winner's team is 1, the rest of its living mates
    assert pr[9] == 1 and list(team_ranks(g, pr, dd, True)[9:]) == [1, 1, 1]
    # MAEnv's own rank / place with 12 players: eliminated without a rank = last, place (n - rank) / (n - 1)
    class M(MAEnv):
        def _battle_over(self, i, r): return False
        def _end_agent(self, *a, **k): pass
    m = M.__new__(M); m.w = collections.defaultdict(float); m.stats = collections.Counter(); m._trans = []; m.ticks = 2; m.max_ticks = 10 ** 6
    for n in (12, 10):
        pl = players(n, p0_eliminated=1, p1_eliminated=1); pl[0].elim_rank = 3                  # p0 out 3rd; p1 out with no rank: last
        for q in pl: q.hits = q.gas_ticks = 0; q.elim_gas = 0
        s = NS(state="stepping", ep={p: {"steps": 0, "ret": 0.0, "terms": collections.defaultdict(float), "attack_steps": 0, "super_steps": 0, "move_steps": 0} for p in (0, 1)},
               prev={0: (3000, 3000), 1: (3000, 3000)}, agents={0: 16, 1: 17}, acts={}, nplayers=n, start_tick=0)
        m.I = [s]; m._finish_step(0, NS(pl=pl, done=0, alive=n - 2, tick=5, reserved=[0] * 8))
        got = {a & 15: t["place"] for a, rw, fin, t, rk in m._trans}; m._trans = []
        assert np.isclose(got[1], 0.0) and np.isclose(got[0], (n - 3) / (n - 1.0)), (n, got)


def _check_who(NS):
    """Env.who on a synthetic snap2 dump + the fair rows the encoder would write from it (dx, dy = float32 of the offset
    / 3000): brawlers -> owner / tag brawler (or the character's data id) / side; summons, boxes, items none; projectiles
    their owner (mine = WHO_ME); my own brawler is never a row; a vacant slot none; cubes held from the HUD numbers"""
    chr_ = ["Sniper", "BullDude", "ShotgunGirl", "Gunslinger", "RocketGirl", "Sniper", "BullDude", "Sniper", "Sniper", "Sniper"]
    team = [0, 0, 1, 1, 2, 2, 3, 3, 4, 4]; NIL = -2 ** 31; cd = lambda n: D.table("characters.csv")[n][0]
    pl = [[i, team[i], 100 + i, NIL if i != 4 else 400, 0, 1, 0, 0] for i in range(10)]   # player 4 controls character 400
    xy = {i: (3000 + 450 * i, 6000 - 300 * i) for i in range(10)}
    ch = [[100 + i, cd(chr_[i]), i, *xy[i], 0, 3000, 3000] + [0] * 15 for i in range(10) if i != 4]
    ch.append([400, cd("Gunslinger"), 4, *xy[4], 0, 3000, 3000] + [0] * 15)         # 4's brawler on the map: Gunslinger, not its tag pick
    ch.append([200, cd("Sniper"), 3, 3300, 6300, 0, 900, 900] + [0] * 15)            # a summon of player 3 (not its brawler)
    ch.append([300, 16000120, -1, 3600, 6300, 0, 4000, 4000] + [0] * 15)             # a power box
    pj = [[500 + k, 0, q, 3000 + 100 * k, 5000, 0] + [0] * 12 for k, q in enumerate([0, 2, 1, 7])]
    a = np.zeros(8192, np.int32); a[[0, 3, 4, 5, 6]] = [0x4e423253, 10, len(ch), len(pj), 0]
    flat = np.array(sum(pl, []) + sum(ch, []) + sum(pj, []), np.int32); a[8:8 + len(flat)] = flat
    held = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
    env = Env.__new__(Env); env.I = [NS(battle=1, inst=NS(state_i32=a), cfg={"tag": {"chr": chr_}}, hud=(held, 9))]
    vec = np.zeros((1, 436), np.float32); mx, my = xy[0]; f = lambda v, m: np.float32((v - m) / FAIR.R)
    rows = [(xy[2], 0, 0), (xy[1], 0, 1), (xy[4], 0, 0), ((3300, 6300), 1, 0)]        # (position, summon, on my team): players 2, 1, 4, the summon
    for k, ((x, y), summ, mate) in enumerate(rows):
        o = FAIR.EN0 + k * FAIR.EN_F; vec[0, o:o + 3] = [1, f(x, mx), f(y, my)]; vec[0, o + 14] = summ; vec[0, o + 15] = mate
    for k, r in enumerate(pj): o = FAIR.PJ0 + k * FAIR.PJ_F; vec[0, o:o + 3] = [1, f(r[3], mx), f(r[4], my)]; vec[0, o + 5] = r[2] == 0
    o = FAIR.BX0; vec[0, o:o + 3] = [1, f(3600, mx), f(6300, my)]
    w = env.who(np.array([16]), vec)[0]
    assert w.shape == (O.N_ENT, 4) and w.dtype == np.int16
    assert w[0].tolist() == [2, O.id_row("ShotgunGirl"), O.WHO_FOE, 2] and w[1].tolist() == [1, O.id_row("BullDude"), O.WHO_MATE, 1], w[:3]
    assert w[2].tolist() == [4, O.id_row("Gunslinger"), O.WHO_FOE, 4] and (w[3] == -1).all() and (w[4:9] == -1).all()
    side = [O.WHO_ME, O.WHO_FOE, O.WHO_MATE, O.WHO_FOE]
    assert [w[FAIR.EN_K + k].tolist() for k in range(4)] == [[q, O.id_row(chr_[q]), sd, q] for q, sd in zip([0, 2, 1, 7], side)], w[9:13]
    assert (w[FAIR.EN_K + 4:] == -1).all()                                            # vacant projectile slots, boxes, items
    vec[0, FAIR.EN0 + 1:FAIR.EN0 + 3] = [0, 0]                                       # a row at my own spot: never my brawler
    assert (env.who(np.array([16]), vec)[0, 0] == -1).all() and env.who(np.zeros(0, np.int64), vec[:0]).shape == (0, O.N_ENT, 4)


def _check_intents(players, tiles, NS):
    """Env.intents and the intent reward in _finish_step on a synthetic solo battle (agents p0, p3): off = zeros and no
    state; tag "intent" none / native-AI battles = free; the staggered ticks; the block's encoding; signed progress into
    rew and term i_rew (x intent_scale); achieved -> counts + a re-plan at the next decision; engage invalid when the
    target goes down without my damage, achieved after it; a box broken by me (raw state2 row); the episode row"""
    NW = P.OBS_VEC + P.OBS_GRID
    mk = lambda **o: NS(pl=players(**o), fin=[0] if o.get("p0_eliminated") else [], over=0, tick=1, njumps=0, jumps=[], done=0,
                        alive=10, winner=-1, reserved=[0] * 8, obs_written=1)
    def battle(tag=None, **cfg):
        sl = slider_state(tiles.ravel(), 60, 40, ["Sniper"] * 10, np.random.default_rng(0))
        return NS(sl=sl, cfg={"tag": {"groups": [0] * 10, **(tag or {})}, **cfg}, hold={}, battle=1, pos={}, ptick=0, pjump=set(),
                  agents={0: 16, 3: 19}, wprev=set(), it={}, inst=NS(resp=mk(), obs_f32=np.zeros(10 * NW, np.float32)))
    def fake(self, i, r):                                # MAEnv._finish_step stand-in: base reward 0, p0's row when it is out
        for p, aid in self.I[i].agents.items(): self._trans.append((aid, 0.0, p in r.fin, {"hp": 0.0, "place": 0.0, "win": 0.0}, None))
        for p in r.fin: self.episodes.append({"player": p, "ret": 0.0, "terms": {}})
    def step(r):
        env.I[0].inst.resp = r; n0 = len(env._trans); sup, MAEnv._finish_step = MAEnv._finish_step, fake
        try: env._finish_step(0, r)
        finally: MAEnv._finish_step = sup
        return {a & 15: (rw, t) for a, rw, _, t, _ in env._trans[n0:]}
    env = Env.__new__(Env); env._trans, env.episodes, env.w, env.slider_scale, env.ticks, env.dead_aids = [], [], {}, 0.0, 2, set()
    env.I = [battle()]; ids = np.array([16, 19])
    assert not env.intents(ids).any() and env.I[0].it == {} and "i_rew" not in step(mk())[0][1]   # off: zeros, no state, no term
    env.intent_scale, env.p_steer, env.p_rand_intent, env.intent_jitter = 0.25, 1.0, 1.0, (0.0, 0.0)
    for tag, cfg in (({"intent": "none"}, {}), ({}, {"native_ctl": True})):       # eval / scenario tag, BC: always none
        env.I = [battle(tag, **cfg)]
        assert not any(env.intents(ids).any() for _ in range(12)) and not env.I[0].it[0]["steer"]
    env.I = [battle()]; first = {}
    for n in range(10):                                  # ticks staggered by player: p0 at its decision 0, p3 at 7
        blk = env.intents(ids); first.update({int(a): n for b, a in enumerate(ids) if blk[b].any() and int(a) not in first})
    assert first == {16: 0, 19: 7}, first
    s = env.I[0]; st = s.it[0]; mv = lambda: I.new(dict(kind="move_to", q=-1, pt=(1650.0 + 1500, 1650.0)), 5.0)
    st["act"] = mv(); st["cnt"]["move_to"][0] += 1; blk = env.intents(ids[:1])[0]
    assert blk[I.K["move_to"] - 1] == 1 and blk[:7].sum() == 1 and np.allclose(blk[O.I_XY:], [0.5, 0, 0.1, 1.0]), blk
    tr = step(mk(p0_x=2250)); assert np.isclose(tr[0][0], 0.25 * 0.01 * 2) and np.isclose(tr[0][1]["i_rew"], tr[0][0])   # 2 tiles closer
    assert np.isclose(env.intents(ids[:1])[0, O.I_LEFT], 1 - 1 / 40)
    tr = step(mk(p0_x=3150)); assert np.isclose(tr[0][0], 0.25 * (0.01 * 3 + 0.03)) and st["act"] is None and st["replan"]   # arrived
    assert st["cnt"]["move_to"][1] == 1 and env.intents(ids[:1]).any() and not st["replan"]   # re-planned at once (off its tick)
    st["act"] = mv(); st["cnt"]["move_to"][0] += 1
    tr = step(mk(p0_x=1050)); assert tr[0][0] < 0                               # away from it: negative (signed progress)
    e = lambda: I.new(dict(kind="engage", q=1, pt=None), 10.0, 10.0)
    st["act"] = e(); n_inv = st["cnt"]["engage"][3]
    tr = step(mk(p1_eliminated=1)); assert tr[0][0] == 0 and st["act"] is None and st["cnt"]["engage"][3] == n_inv + 1   # someone else's kill
    st["act"] = e(); step(mk(p0_damage_dealt=600, p1_damage_taken=600)); tr = step(mk(p1_eliminated=1))
    assert st["cnt"]["engage"][1] == 1 and tr[0][0] >= 0.25 * 0.05 and st["replan"]
    raw = s.inst.obs_f32.reshape(10, NW); o = FAIR.BX0; raw[0, o:o + 5] = [1, 900 / FAIR.R, 0, 1, 0.43]   # a box 3 tiles right of p0
    st["act"] = I.new(dict(kind="farm", q=-1, pt=(1650.0 + 900, 1650.0), obj="box"), 3.0)
    tr = step(mk(p0_box_damage=1000)); assert np.isclose(tr[0][0], 0.25 * 0.03) and st["act"] is not None   # box part (capped)
    raw[0, o:o + 5] = 0; tr = step(mk()); assert np.isclose(tr[0][0], 0.25 * 0.03) and st["cnt"]["farm"][1] == 1   # broken by me
    # super on p1 (10 tiles right): fired (charge full -> 0), then my damage + its damage -> achieved; a miss: invalid after 2 s
    su = lambda: I.new(dict(kind="super", q=1, pt=None), 10.0, 10.0, steps_per_s=10, super_t=8.0)
    st["act"] = su(); step(mk(p0_super_charge=1000)); step(mk()); assert st["act"]["fire_t"] == 2
    tr = step(mk(p0_damage_dealt=900, p1_damage_taken=900)); assert st["cnt"]["super"][1] == 1 and tr[0][0] >= 0.25 * 0.05
    st["act"] = su(); step(mk(p0_super_charge=1000)); n_inv = st["cnt"]["super"][3]
    for _ in range(25): step(mk())
    assert st["act"] is None and st["cnt"]["super"][3] == n_inv + 1
    # check_bush: a bush tile 4 tiles right; fire 1 toward it with an ammo bar spent -> achieved; aimed 90 deg off: no shot;
    # an enemy hidden on it: the hit pays the extra bonus
    s.sl["bush"][5, 9] = True; bt = (9.5 * 300, 5.5 * 300); cb = lambda: I.new(dict(kind="check_bush", q=-1, pt=bt), 4.0, 8.0, steps_per_s=10)
    st["act"] = cb(); s.acts = {0: [0, 0, 0, 0]}; step(mk()); s.acts = {0: [0, 1, 90, 0]}; step(mk(p0_ammo=2000))
    assert st["act"] is not None and st["act"]["shot_t"] is None                                         # aimed down: not at it
    s.acts = {0: [0, 1, 2, 0]}; tr = step(mk(p0_ammo=1000)); assert st["act"] is None and st["cnt"]["check_bush"][1] == 1 and np.isclose(tr[0][0], 0.25 * 0.03)
    hid = dict(p1_x=int(bt[0]), p1_y=int(bt[1]))
    st["act"] = cb(); s.acts = {0: [0, 0, 0, 0]}; step(mk(**hid)); s.acts = {0: [0, 1, 0, 0]}; step(mk(p0_ammo=2000, **hid))
    assert st["act"] is not None and st["act"]["hide_q"] == [1]                                          # waits for the hit
    tr = step(mk(p0_damage_dealt=500, p1_damage_taken=500, **hid)); assert st["act"] is None and np.isclose(tr[0][0], 0.25 * 0.08), tr[0][0]
    # super, mode escape (planner super_escape): p1 the threat 10 tiles right, landing 8 tiles left; fired, then >= 1 s
    # later 3 tiles farther from it -> achieved; fired and staying put -> timeout at the 3 s
    es = lambda: I.new(dict(kind="super", q=-1, pt=(1650.0 - 2400, 1650.0), mode="escape", threat=1), 8.0, 10.0, steps_per_s=10, super_t=8.0)
    st["act"] = es(); step(mk(p0_super_charge=1000)); step(mk()); assert st["act"]["fire_t"] == 2 and st["act"]["td0"] == 10.0
    for _ in range(9): step(mk(p0_x=750))
    assert st["act"] is not None; n_ach = st["cnt"]["super"][1]
    tr = step(mk(p0_x=750)); assert st["act"] is None and st["cnt"]["super"][1] == n_ach + 1 and tr[0][0] >= 0.25 * 0.05
    st["act"] = es(); step(mk(p0_super_charge=1000)); n_to = st["cnt"]["super"][2]
    for _ in range(29): step(mk())
    assert st["act"] is None and st["cnt"]["super"][2] == n_to + 1
    # super, mode heal (planner heal_mate / heal_panic) on mate p1 (team of p0 for the test): fired, then its hp rises
    # >= 10 % of its max hp in a step -> achieved; fired with no rise: invalid after 2 s; on me (q -1): my own hp
    tm = dict(p1_reserved=[0, 0, 0, 0]); hl = lambda q=1: I.new(dict(kind="super", q=q, pt=None if q >= 0 else (1650.0, 1650.0), mode="heal"),
                                                                  10.0, 10.0, steps_per_s=10, super_t=9.0)
    st["act"] = hl(); step(mk(p0_super_charge=1000, **tm)); step(mk(**tm)); assert st["act"]["fire_t"] == 2
    step(mk(p1_hp=3200, **tm)); assert st["act"] is not None                        # +200 of 4000: not a heal
    n_ach = st["cnt"]["super"][1]; tr = step(mk(p1_hp=3900, **tm)); assert st["act"] is None and st["cnt"]["super"][1] == n_ach + 1 and tr[0][0] >= 0.25 * 0.05
    st["act"] = hl(); step(mk(p0_super_charge=1000, **tm)); n_inv = st["cnt"]["super"][3]
    for _ in range(25): step(mk(**tm))
    assert st["act"] is None and st["cnt"]["super"][3] == n_inv + 1
    st["act"] = hl(-1); step(mk(p0_super_charge=1000)); n_ach = st["cnt"]["super"][1]; step(mk(p0_hp=3800))
    assert st["act"] is None and st["cnt"]["super"][1] == n_ach + 1
    # a turret heal (candidate heal_s = intent.HEAL_SLOW_S: Pam): no rise 2.5 s after the fire is still pending, a tick
    # at 3 s is achieved; the intent lasts heal_s + 1 s
    st["act"] = I.new(dict(kind="super", q=1, pt=None, mode="heal", heal_s=I.HEAL_SLOW_S), 10.0, 10.0, steps_per_s=10, super_t=9.0)
    assert st["act"]["T"] == 45 and st["act"]["heal_s"] == I.HEAL_SLOW_S
    step(mk(p0_super_charge=1000, **tm)); n_ach = st["cnt"]["super"][1]
    for _ in range(25): step(mk(**tm))
    assert st["act"] is not None; tr = step(mk(p1_hp=3900, **tm)); assert st["act"] is None and st["cnt"]["super"][1] == n_ach + 1
    # super, mode place (planner cloak_endgame / cloak_engage): achieved once fired
    st["act"] = I.new(dict(kind="super", q=-1, pt=(1650.0 + 1500, 1650.0), mode="place"), 5.0, 10.0, steps_per_s=10, super_t=7.0)
    step(mk(p0_super_charge=1000)); n_ach = st["cnt"]["super"][1]; step(mk()); assert st["act"] is None and st["cnt"]["super"][1] == n_ach + 1
    # hide, mode quiet (lurk / ambush wait) on p0's bush tile, threat p1: hidden while it walks in, achieved when it is
    # within 3 tiles; a main attack (fire 1, an ammo bar spent) is invalid
    s.sl["bush"][5, 5] = True; qh = lambda: I.new(dict(kind="hide", q=-1, pt=(1650.0, 1650.0), mode="quiet", threat=1, near=3.0), 0.0, 10.0, steps_per_s=10)
    st["act"] = qh(); s.acts = {0: [0, 0, 0, 0]}; step(mk()); step(mk(p1_x=1650 + 1800)); assert st["act"] is not None
    n_ach = st["cnt"]["hide"][1]; step(mk(p1_x=1650 + 750)); assert st["act"] is None and st["cnt"]["hide"][1] == n_ach + 1
    st["act"] = qh(); step(mk(p0_ammo=2000)); s.acts = {0: [0, 1, 0, 0]}; n_inv = st["cnt"]["hide"][3]
    step(mk(p0_ammo=1000)); assert st["act"] is None and st["cnt"]["hide"][3] == n_inv + 1
    s.sl["bush"][5, 5] = False
    s.acts = {}
    # --int-gas: me in the gas (ring 6 covers p0's tile 5) or a point target in it -> invalid, no pay; off: kept
    gas = lambda: NS(**{**vars(mk(p0_x=2250)), "reserved": [6] + [0] * 7})
    st["act"] = mv(); step(gas()); assert st["act"] is not None                                          # off: still on
    env.int_gas = 1; st["act"] = mv(); n_inv = st["cnt"]["move_to"][3]; tr = step(gas())
    assert tr[0][0] == 0 and st["act"] is None and st["cnt"]["move_to"][3] == n_inv + 1
    st["act"] = I.new(dict(kind="move_to", q=-1, pt=(1650.0 + 900, 1650.0 + 9000)), 9.0)                   # target tile (8, 35): in the gas at ring 6
    tr = step(NS(**{**vars(mk(p0_x=1650 + 2400, p0_y=1650 + 2400)), "reserved": [6] + [0] * 7})); assert st["act"] is None and tr[0][0] == 0
    env.int_gas = 0
    # --int-quiet: a move_to step toward its target pays 0 while an enemy I see is within my range (p1 3 tiles away), the
    # potential still moves (no catch-up later); off / an engage intent / the enemy out of range: paid
    far = lambda: I.new(dict(kind="move_to", q=-1, pt=(1650.0 + 2700, 1650.0)), 9.0)
    st["act"] = far(); assert step(mk(p0_x=2250, p1_x=2550, p1_y=1650))[0][0] > 0                                # off: paid
    env.int_quiet = 1; st["act"] = far(); tr = step(mk(p0_x=2250, p1_x=2550, p1_y=1650))
    assert tr[0][0] == 0 and st["act"]["tot"] == 0 and st["act"]["phi"] < 9.0                                  # quiet, phi moved
    assert step(mk(p0_x=2850, p1_x=12000))[0][0] > 0                                                            # p1 back far: paid again
    env.int_quiet = 0
    st["act"] = mv(); st["cnt"]["move_to"][0] += 1
    tr = step(mk(p0_eliminated=1)); assert tr[0][0] == 0 and st["cnt"]["move_to"][3] >= 1                  # knocked out: invalid
    row = env.episodes[-1]; got = sum(t.get("i_rew", 0.0) for a, _, _, t, _ in env._trans if a == 16)
    assert np.isclose(row["terms"]["i_rew"], round(got, 4)) and np.isclose(row["ret"], got) and row["intent_mode"] == "steered"
    assert row["intents"] == {k: v for k, v in st["cnt"].items() if v[0]} and row["intents"]["move_to"][3] == 3, row   # 1 knocked out + 2 --int-gas ends


def _check_planner(players, tiles, NS):
    """the planner hook (step E) on a synthetic solo battle (agent p0, enemy p1 10 tiles right): p_plan 1 -> the
    planner's pick starts, anchored to the true player, with its rule / reason (last_why, plan_rules); the same pick at
    the next tick keeps it; a gas pick preempts it; a random intent is never preempted; the planner's none and an
    unmatched anchor = no intent (reason kept); tag "intent": "plan" asks the planner even at p_plan 0; the episode row"""
    import planner as PL
    NW = P.OBS_VEC + P.OBS_GRID
    mk = lambda **o: NS(pl=players(**o), fin=[0] if o.get("p0_eliminated") else [], over=0, tick=1, njumps=0, jumps=[], done=0,
                        alive=10, winner=-1, reserved=[0] * 8, obs_written=1)
    def battle(tag=None):
        sl = slider_state(tiles.ravel(), 60, 40, ["Sniper"] * 10, np.random.default_rng(0))
        return NS(sl=sl, cfg={"tag": {"groups": [0] * 10, **(tag or {})}}, hold={}, battle=1, pos={}, ptick=0, pjump=set(),
                  agents={0: 16}, wprev=set(), it={}, inst=NS(resp=mk(), obs_f32=np.zeros(10 * NW, np.float32)))
    def fake(self, i, r):
        for p, aid in self.I[i].agents.items(): self._trans.append((aid, 0.0, p in r.fin, {"hp": 0.0, "place": 0.0, "win": 0.0}, None))
        for p in r.fin: self.episodes.append({"player": p, "ret": 0.0, "terms": {}})
    def obs(**kw):
        s8, e, g, c = PL.synth(**kw); return {"self": s8[None], "ent": e[None], "grid": g[None]}, c[None]
    env = Env.__new__(Env); env._trans, env.episodes, env.w, env.slider_scale, env.ticks, env.dead_aids = [], [], {}, 0.0, 2, set()
    env.intent_scale, env.p_steer, env.p_rand_intent, env.p_plan, env.intent_jitter = 0.25, 1.0, 0.0, 1.0, (0.0, 0.0)
    env.planner = PL.RulePlanner(); env.last_meta = np.array([[1650, 1650, 0, 60, 40]]); ids = np.array([16])
    env.I = [battle()]; st = None
    weak = obs(foes=[((10, 0), 0.4, None, False)])                    # p1 is 10 tiles right of p0, at 40 % as seen
    blk = env.intents(ids, *weak); st = env.I[0].it[0]
    assert blk[0, I.K["engage"] - 1] == 1 and st["act"]["q"] == 1 and st["act"]["rule"] == "engage" and st["rules"] == {"engage": [1, 1, 0]}
    assert env.last_why == [st["act"]["reason"]] and st["act"]["reason"] == "enemy 10 tiles E at 40 %: engaging", env.last_why
    for _ in range(10): env.intents(ids, *weak)                       # its next tick: the same pick keeps it
    assert st["rules"] == {"engage": [1, 1, 0]} and st["cnt"]["engage"][0] == 1
    gas = np.full((O.G, O.G), O.SEG.index("floor"), np.uint8); gas[:, 11:] = O.SEG.index("poison")
    g_o = obs(foes=[((10, 0), 0.4, None, False)], grid=gas)
    for _ in range(9): env.intents(ids, *g_o)                         # between ticks: no planner call
    assert st["act"]["rule"] == "engage"
    env.intents(ids, *g_o); assert st["act"]["rule"] == "gas" and st["act"]["kind"] == "move_to" and st["rules"]["gas"] == [1, 1, 1]
    assert st["act"]["pt"][0] < 1650 and env.last_why[0].startswith("in the gas")
    st["act"] = I.new(dict(kind="hold", q=-1, pt=(2250.0, 1650.0)), 2.0); n = dict(st["rules"])   # a random intent: never preempted
    for _ in range(10): env.intents(ids, *g_o)
    assert st["act"]["kind"] == "hold" and st["act"].get("rule") is None and st["rules"] == n and env.last_why == ["random"]
    env.I = [battle()]; blk = env.intents(ids, *obs()); st = env.I[0].it[0]   # nothing in view: the planner's none
    assert not blk.any() and st["act"] is None and env.last_why == ["no plan fits: free play"] and st["rules"] == {"none": [1, 0, 0]}
    env.I = [battle()]; env.intents(ids, *obs(foes=[((0, 5), 0.4, None, False)])); st = env.I[0].it[0]   # nobody there
    assert st["act"] is None and env.last_why[0].endswith("(target not matched)") and st["rules"] == {"engage": [1, 0, 0]}
    env.p_plan, env.p_rand_intent = 0.0, 1.0; env.I = [battle({"intent": "plan"})]   # evalp_plan: the planner on every tick
    env.intents(ids, *weak); st = env.I[0].it[0]
    assert st["plan_only"] and st["steer"] and st["act"]["rule"] == "engage"
    env.I[0].inst.resp = mk(p0_eliminated=1); sup, MAEnv._finish_step = MAEnv._finish_step, fake
    try: env._finish_step(0, env.I[0].inst.resp)
    finally: MAEnv._finish_step = sup
    row = env.episodes[-1]; assert row["plan_rules"] == {"engage": [1, 1, 0]} and row["intents"]["engage"] == [1, 0, 0, 1], row
    # resolve of the brawler rules' super modes: heal on a mate -> its true player (p1 made p0's mate), heal on me -> my
    # point, place -> the point as aimed; no mate at the offset: not matched
    sb = battle(); sb.inst.resp = mk(p1_reserved=[0, 0, 0, 0]); wb = env._world(sb); R = PL.RulePlanner()
    res = lambda rule, dx, dy, **m: R.resolve(env, sb, 0, 0, wb, PL.pick(rule, "super", dx, dy, reason="r", **m))
    c = res("heal_mate", 10, 0, slot=0, mode="heal"); assert c["mode"] == "heal" and c["q"] == 1 and c["kind"] == "super", c
    c = res("heal_panic", 0, 0, mode="heal"); assert c["q"] == -1 and c["pt"] == (1650.0, 1650.0) and c["mode"] == "heal", c
    assert res("heal_panic", 0, 0, mode="heal", heal_s=I.HEAL_SLOW_S)["heal_s"] == I.HEAL_SLOW_S and "heal_s" not in c   # Pam's turret
    c = res("cloak_engage", 5, 0, mode="place"); assert c["mode"] == "place" and c["pt"] == (1650.0 + 1500, 1650.0), c
    assert res("heal_mate", 0, 5, slot=0, mode="heal")["kind"] == "none"


TEAM_SLIDERS = ("protect", "leash")   # fire only with a mate: normalised over team battles


def norm_from(rows, budget=0.5):
    """{slider: factor} so that each term's mean per-battle sum of |term| (row "sa_<slider>"; older rows: |"s_<slider>"|)
    becomes `budget` (0.5: a slider at weight 1 is worth ~0.5 per battle, against the 8 of place + win). |term| per step,
    not |sum|: a signed term (leash: band +, clump -) would cancel and get a huge factor. Team sliders over team battles
    only (in solo they are 0 by definition). A term that never fired: 1.0"""
    rows = [r for r in rows if "sliders" in r and not r.get("restart")]
    a = lambda r, k: r["terms"]["sa_" + k] if "sa_" + k in r["terms"] else abs(r["terms"].get("s_" + k, 0.0))
    use = lambda k: [r for r in rows if k not in TEAM_SLIDERS or r["tag"].get("team_size", 1) > 1]
    m = {k: float(np.mean([a(r, k) for r in use(k)])) if use(k) else 0.0 for k in SL}
    return {k: round(budget / v, 4) if v > 1e-6 else 1.0 for k, v in m.items()}, m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=12); ap.add_argument("--minutes", type=float, default=5)
    ap.add_argument("--agents", type=int, default=10); ap.add_argument("--ticks", type=int, default=2)
    ap.add_argument("--out", default="bench.jsonl"); ap.add_argument("--gen", type=int, default=0, help="instances on generated maps")
    ap.add_argument("--native", type=int, default=0, help="1 = the native AI plays the agents (observed; the slider-norm reference)")
    ap.add_argument("--episodes", default="", help="also write every episode row to this jsonl")
    ap.add_argument("--norm", default="", help="RUN dir or episodes jsonl -> slider_norm factors (no game)")
    ap.add_argument("--native-profile", default="", help="instance i boots with NB_BOT_PROFILE = LIST[i %% len] (none / human / hard / brutal; botfx.c)")
    ap.add_argument("--native-lead", type=float, default=0, help="FRAC > 0: every native player leads its shots at FRAC (cfg lead_mask / lead_frac)")
    ap.add_argument("--check", action="store_true", help="slider reward self-check (no game)")
    a = ap.parse_args()
    if a.check: return _check()
    if a.norm:
        fn = os.path.join(a.norm, "episodes.jsonl") if os.path.isdir(a.norm) else a.norm
        f, m = norm_from([json.loads(l) for l in open(fn)])
        print("mean |term| per player and battle:", {k: round(v, 4) for k, v in m.items()}); print(json.dumps(f)); return
    bf = make_battle_fn(a.agents, gen=use_genmaps(a.gen) if a.gen else None)
    bf0 = (lambda rng, i: {**bf(rng, i), "native_ctl": True}) if a.native else bf
    battle_fn = lambda rng, i: with_native_lead(bf0(rng, i), a.native_lead)
    env = Env(a.n, battle_fn, ticks=a.ticks, fair=True, max_ticks=4000, inst_env=profile_env(native_profiles(a.native_profile)))
    rng = np.random.default_rng(0); t0 = None; steps = 0
    try:
        while t0 is None or time.time() - t0 < a.minutes * 60:
            obs, ids, _ = env.poll(min_ready=1, max_wait=0.003)
            if not len(ids): continue
            if t0 is None: t0 = time.time()     # clock starts at the first observation (after boot)
            B = len(ids); steps += B
            if steps == B: assert env.cond(ids).shape == (B, O.N_COND)
            act = np.stack([rng.integers(0, 17, B), rng.integers(0, 3, B), rng.integers(0, 360, B), rng.integers(0, 8, B)], 1)
            env.send(ids, act)
    finally:
        dt = time.time() - (t0 or time.time()); env.close()
    with open(a.out, "w") as f:
        for c in env.crashes: f.write(json.dumps(c) + "\n")
    if a.episodes:
        with open(a.episodes, "w") as f:
            for r in env.episodes: f.write(json.dumps(r) + "\n")
    print("n %d agents %d ticks %d: %.0f decisions/s, %d battles, %d episodes, %d restarts (%s), %d brawlers, %d maps" % (
        a.n, a.agents, a.ticks, steps / max(dt, 1e-9), env.stats["battles"], len(env.episodes), env.stats["restarts"],
        a.out, len(heroes()), len(locations())))
    rows = [e["terms"] for e in env.episodes if "sliders" in e]
    print("slider terms per episode (mean over %d): %s" % (len(rows), {m: round(float(np.mean([t["s_" + m] for t in rows])), 3) for m in SL} if rows else {}))


if __name__ == "__main__":
    sys.exit(main())
