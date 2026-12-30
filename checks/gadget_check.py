"""Live check of gadget activation (issue #3): one boot, 10 random agents with a gadget loadout (env_v5.with_gadgets).
  1. the host publishes gadget state (NbeResp gad_valid) and the requested card reached it (gad_card = div.gadget);
  2. for each gadget kind the host implements (gad_kind != NONE, nbhost gadget.c), fire it (NbeAction.fire 3) a few
     times and assert, on the next response, that a use was spent (gad_charges - 1, gad_used + 1, gad_cd > 0), and
     SETTLE ticks later that the kind's effect happened (EFFECT; a kind without an effect test fails, so a new kind comes
     with its test). Only DASH, HEAL and SUPER effects are in the response; for SPAWN, PROJECTILE, STATUS and SHIELD the
     test passes on the spent use alone, and their effects are checked by super_audit --gadget (areas, projectiles, summons,
     next attack) and status_check battles 5-8 (statuses, shields). A kind whose precondition does not hold (gadget.c
     ready(): a NEXT modifier already pending, Meg out of her mech, Byron or a UseWeaponAmmo SHOT skill without an ammo
     bar, Buzz's super full, a sleep / last stand / vision still running, a form gate, a DASH or CHARGE gadget while the
     brawler is already charging: dash_ready) reads as a cooldown of 1 tick, so
     it is not ready and a fire spends nothing. Max's Speedy_Rewind (gadget.c REWIND, REWIND_CARD; `judge_rewind`): the
     throw spends a use and starts no cooldown (the gadget stays ready while the rewind is pending), a fire while it is
     pending is the reactivation, which spends nothing and starts the cooldown (the rewind happened); random play fires
     a pending one now and then (REWIND_P) so the reactivation is exercised. The effect has to show in at least EFFECT_SHARE of the activations of each kind: a dash aimed into a wall
     stops short and enemy fire can outweigh a heal over time, and the check plays random agents in a real battle;
  3. fire 3 on a gadget that is not ready (no use left / cooldown / kind not implemented) spends nothing; a ready gadget
     whose row has RequireEnemyInRange (`needs_enemy`) may refuse with no enemy in Range, which spends nothing either;
  4. env_v5.Env.gadget (obs_v5 self 3) agrees with the response;
  5. volley damage (issue #54), a scripted scene on the same boot after the random battles: every brawler with a SHOT
     gadget (super_audit.all_gadgets kind "shot", gadget.c SHOT / REWIND, published PROJECTILE) stands on a super_audit.find_spots
     spot on super_audit.MAP (storm off, native AI off) with an enemy target ADJ units in front along its corridor.
     Teleport + heal, one main attack (fire 1) aimed at the target, HIT_WATCH ticks; teleport + heal again, one gadget
     use (fire 3) aimed the same way, HIT_WATCH ticks. Damage = the target's HP lost (or the shooter's damage_dealt
     summed over the watch, if more). One use must deal at most VOLLEY_K x the main attack's damage and must not kill the
     full-HP target (`volley`); a gadget that deals none (a push, a pull) passes, a main attack that deals none leaves it
     unjudged, and at least one must be judged.
  6. Auto Aimer (gadget.c AUTO AIMER, super_audit kind "auto_aim": Piper's Sniper_HandGun) against its description, "pops a
     defensive shot at the closest enemy, dealing <VALUE2> damage, while also pushing them back", and the row's
     RequireEnemyInRange / Range: a scripted scene on the same boot (super_audit.MAP, storm and native AI off, the shooter
     alone at a find_spots spot whose lines stay off the PayloadTrack, the 7 fillers at other spots >= 3900 u away). Scene A: one enemy AA_OUT units away (past
     the Range), fire 3 aimed at it. Scene B: a near enemy AA_NEAR units behind the aim, a far one AA_FAR units along it,
     fire 3 aimed at the far one; AA_WATCH ticks each. `auto_aim` judges the recorded numbers, one named line each:
     closest enemy (only the near one loses HP), one shot (a use spent, the near one's loss within AA_DMG_TOL of main
     attack Damage x CustomValue1 % x the damage percent, and at most AA_MAIN_SHARE of a main attack), pushback (the near
     one ends >= AA_PUSH_MIN farther from the shooter, the unhit far one moves < AA_STILL), needs an enemy in range (A
     spends no use, charge or cooldown, nobody loses HP).
  7. (also --check) no usable gadget disagrees with the game's own description (desc_audit, issue #55) beyond DESC_OPEN.
With no implemented kind in play (an old host build) it checks 1, 3 and 4 and says so.
python -m checks.gadget_check [--minutes 4] [--per-kind 6] [--roster Splitter,Attacher,Samurai] [--volleys 99] [--auto-aim 1]
(--roster: only these brawlers, e.g. to reach a kind that one brawler has: R-T's SUPER; --volleys: SHOT gadgets judged
in 5, 0 = skip it; --auto-aim 0 skips 6; --minutes 0 skips 1-4 (one random step), for the scenes alone)
python -m checks.gadget_check --check   (no game: the judging rules)"""
import argparse, collections, sys, time, numpy as np
P = None   # nbpc.proto, imported in main / _check (the self-check needs no host)

SETTLE = 6         # ticks from the fire to the effect judgement; a heal over time (60..80 ticks) has given 8..10 % of its hp
DASH_MIN = 400.0   # world units in SETTLE ticks: a walk covers < 220 (720 u/s x 6 ticks x 50 ms), a dash (600..1300 u at
                   # 2000..3500 u/s) 600 unless a wall stops it
EFFECT_SHARE = 0.6
ADJ = 300.0        # target distance in 5 (one tile): a 30-degree spread is +-80 u wide there, every bullet reaches the target
HIT_WATCH = 24     # ticks watched after a fire in 5 (1.2 s): the fire lands a step late, a bullet crosses ADJ in < 4 ticks,
                   # a lobbed shot or its explosion in < 20; regen starts 3 s after a hit
VOLLEY_K = 4.0     # one SHOT use vs one main attack at ADJ: the gadget fires its own skill once (NumBulletsInOneAttack x
                   # Damage, 1..5 bullets), about one attack's worth (a 5-bullet shotgun gadget point-blank ~ the shotgun
                   # attack, Colt's single bullet < his 6); 4 leaves room for attacks weak at point blank (Piper's grows
                   # with distance). The issue #54 bug: Piper's 5 x 1800 vs a 720 attack = 12.5 x
AA_NEAR = 600.0    # near enemy in 6, behind the aim: 2 tiles, well inside the 2100 u Range; its 8-tile corridor (find_spots)
                   # leaves room for the push
AA_FAR = 1500.0    # far enemy in 6, along the aim: 5 tiles, inside the Range too, so only "closest" picks the near one
AA_OUT = 2700.0    # the lone enemy of scene A: 9 tiles, 600 u past the Range (a tile's rounding cannot bring it in)
AA_WATCH = 30      # ticks watched after the fire in 6 (1.5 s): the 4000 u/s shot crosses 600 u in 3 ticks, a knockback runs
                   # some ticks after the hit; regen starts 3 s after a hit
AA_DMG_TOL = 0.35  # relative: the damage percent is estimated as max HP / characters.csv Hitpoints (the level scales both
                   # alike), plus integer rounding; the bugs this is for are 5 x (one shot per CustomValue) or 20 x (a main
                   # attack's damage)
AA_MAIN_SHARE = 0.25   # "far less than one main attack": the data gives 5 % of it (CustomValue1); issue #54 gave 5 x 1800
AA_PUSH_MIN = 100.0    # units farther from the shooter, as super_audit.PUSH_MIN: above walk jitter and setup rounding
                       # (PushbackStrength 70, Shelly's super's knockback)
AA_STILL = 50.0        # the unhit control's largest move: setup rounding only (AI off, told to stand)
REWIND_CARD = 23000311   # cards.csv Speedy_Rewind (gadget.c CARD_REWIND)
REWIND_TICKS = 60        # the rewind's own end (SpeedyRewindArea TimeMs 3000): a pending rewind is older than this never
REWIND_P = 0.3           # chance per step that random play reactivates a pending rewind
DESC_OPEN = {"JetpackGirl_JumpAttack": 46, "Twins_Dash": 46, "Digger_Dash": 46, "Rock_Jump": 46,
             "Skater_Jump": 46, "InsectMan_Fly": 46}   # desc_audit
# mismatches with an open fix (card -> issue); #54 closed Piper's and Leaper's. Janet's recoil (NEXT SubType 15) is libg's own
# knockback branch; "even over walls" is not checked yet. The dashes move only (gadget.c DASH; Bonnie's hits and knockback are done): Moe's knockback,
# Moe's wall breaking, the Twins' heal and Ollie's landing taunt (SkaterGadgetTaunt) are not done; Bolt's jump does
# not lose its speed on landing, Angelo's drain does not heal him back (gadget.c CHARGE). Skater_Jump and InsectMan_Fly are
# not flagged by desc_audit (their move and damage match its keywords): listed so the gap is on record


def desc_mismatches():
    """usable gadgets whose kind disagrees with the game's own description (desc_audit, issue #55), minus DESC_OPEN. None:
    no game data. A new mismatch fails the check: mask the card (gadget.c g_masked, super_audit.MASKED) or fix its kind."""
    try:
        from checks import desc_audit
        rows = desc_audit.flagged()
    except (OSError, KeyError, StopIteration):
        return None
    return ["%s %s (%s): %s" % (r["brawler"], r["card"], r["kind"], ", ".join(r["flags"])) for r in rows if r["card"] not in DESC_OPEN]


def snap(r, p):
    """the fields of player p this check compares, copied out of the (live, shared-memory) response r"""
    pl = r.pl[p]
    return dict(valid=int(getattr(r, "gad_valid", 0)), card=int(r.gad_card[p]), kind=int(r.gad_kind[p]),
                charges=int(r.gad_charges[p]), cd=int(r.gad_cd[p]), used=int(r.gad_used[p]), tick=int(r.tick),
                x=float(pl.x), y=float(pl.y), hp=int(pl.hp), max_hp=int(pl.max_hp), alive=int(pl.alive),
                sc=int(pl.super_charge), sm=int(pl.super_max),
                out=int(pl.eliminated or pl.reserved[3] > 0))


def ready(s):
    return bool(s["valid"] and s["kind"] != P.GAD_NONE and s["charges"] > 0 and s["cd"] <= 0 and s["alive"] and not s["out"])


def effect_dash(a, b):   # gadget.c DASH and CHARGE (both published DASH); a charge's areas / shield / reload: super_audit --gadget
    d = float(np.hypot(b["x"] - a["x"], b["y"] - a["y"])); return d >= DASH_MIN, "moved %.0f" % d
def effect_heal(a, b): return b["hp"] > a["hp"], "hp %d -> %d" % (a["hp"], b["hp"])
def effect_spawn(a, b):   # an area / item / summon (gadget.c AREA, SKILL AREA, ITEM, SUMMON): not in NbeResp; its effects: `super_audit --gadget`
    return True, "use spent (area / item / summon: super_audit --gadget)"
def effect_projectile(a, b):   # projectiles (gadget.c SHOT, AUTO AIMER, REPEAT / SPIN): not in NbeResp; seen by `super_audit --gadget`, damage by 5
    return True, "use spent (projectiles: super_audit --gadget, damage: the volley scene)"
def effect_super(a, b): return b["sc"] > a["sc"], "super %d -> %d of %d" % (a["sc"], b["sc"], b["sm"])
def effect_status(a, b):   # STATUS / SHIELD (NEXT modifiers, gadget_self.c statuses): not in NbeResp; super_audit / status_check
    return True, "use spent (see super_audit / status_check)"
EFFECT = {"DASH": effect_dash, "HEAL": effect_heal, "SPAWN": effect_spawn, "PROJECTILE": effect_projectile,
          "SUPER": effect_super, "STATUS": effect_status, "SHIELD": effect_status}   # by GAD_* name; one per kind gadget.c implements
WANT = {"HEAL": lambda s: s["hp"] < 0.9 * s["max_hp"],   # judged only when the effect can show (a heal needs missing hp,
        "SUPER": lambda s: s["sc"] < s["sm"]}             # a super charge a super that is not full)


def needs_enemy():
    """cards.csv data ids of the usable gadgets whose accessories.csv row has RequireEnemyInRange (gadget.c refuses their
    fire 3 with no enemy in Range: Piper's Auto Aimer, Gene, Mico), from super_audit's mirror"""
    from checks import super_audit as SA
    from nbpc import diversity as D
    acc = {r["Name"]: r for r in D._rows("accessories.csv") if r.get("Name")}
    return {c for gs in SA.all_gadgets().values() for c, n, k in gs
            if k and (acc.get(n, {}).get("RequireEnemyInRange") or "").lower() == "true"}


def judge(a, b):
    """snapshots before / on the next response after a fire 3 -> list of failures of the bookkeeping (empty = fine)"""
    bad = []
    if not ready(a):
        if b["used"] != a["used"] or b["charges"] > a["charges"]: bad.append("not ready, yet a use was spent")
        return bad
    if b["used"] != a["used"] + 1 or b["charges"] != a["charges"] - 1: bad.append("use not spent: charges %d -> %d, used %d -> %d" % (a["charges"], b["charges"], a["used"], b["used"]))
    if b["cd"] <= 0 and a["charges"] > 1: bad.append("no cooldown started")
    if EFFECT.get(KIND[a["kind"]]) is None: bad.append("no effect test for kind %s (add one to gadget_check.EFFECT)" % KIND[a["kind"]])
    return bad


def judge_rewind(a, b, pending):
    """Max's Speedy_Rewind (gadget.c REWIND): snapshots before / after a fire 3 on a ready gadget, pending = a rewind of this
    player's was pending at the fire -> failures. A throw spends a use and starts no cooldown (the reactivation must stay
    possible); the reactivation spends nothing and starts the cooldown (the rewind happened)"""
    if pending:
        bad = [] if b["used"] == a["used"] and b["charges"] == a["charges"] else ["reactivation spent a use: used %d -> %d" % (a["used"], b["used"])]
        return bad + ([] if b["cd"] > 0 else ["reactivation started no cooldown (no rewind)"])
    bad = [x for x in judge(a, b) if x != "no cooldown started"]
    return bad + (["the throw started a cooldown (no reactivation possible)"] if b["cd"] > 0 and not bad else [])


def effect(a, c):
    """snapshot before a (spent) fire 3, snapshot SETTLE ticks later -> (effect happened, what was measured)"""
    return EFFECT[KIND[a["kind"]]](a, c)


def volley(att, gad, hp, k=VOLLEY_K):
    """damage of one main attack / one gadget use on the adjacent target, its full HP before the use -> (ok, what); ok None
    = unjudged (no reference). A kill from full HP fails too: the damage is capped at the target's HP, so a big attack's
    k x can be more than the target has"""
    if att <= 0: return None, "attack %d, gadget %d: no reference" % (att, gad)
    return gad <= k * att and gad < hp, "attack %d, gadget %d of %d hp (%.1f x, limit %g x)" % (att, gad, hp, gad / att, k)


def shot_gadgets(roster=None):
    """[(brawler, card, accessories.csv row)] of every enabled SHOT gadget (super_audit's mirror of gadget.c)"""
    from checks import super_audit as SA
    return [(b, c, n) for b, gs in sorted(SA.all_gadgets().items()) for c, n, k in gs if k == "shot" and (not roster or b in roster)]


IDLE = (-1, 0, 0.0, 0.0)   # NbeAction (move_dir, fire, aim_deg, super_dist): stand, no fire
PLACE_STEPS = 4            # 5-6: steps after a teleport + heal before the fire
READY_STEPS = 100          # 5-6: at most this many more steps for a gadget that starts on cooldown


def _stepper(inst):
    """a scripted scene on a booted instance (no state, native AI off) -> (the idle actions, step(acts=None, ticks=2))"""
    idle = {i: IDLE for i in range(10)}
    return idle, lambda acts=None, ticks=2: inst.step(actions=acts or idle, ticks=ticks, flags=0, native_mask=0)


def _place(inst, stp, pos, ok=None):
    """teleport + heal the players at pos, PLACE_STEPS steps, then up to READY_STEPS steps until ok(response) (ok None: no
    wait) -> the last response"""
    inst.setup(positions=pos, ai_off=list(range(10)), unprotect=list(range(10)))
    for _ in range(PLACE_STEPS): r = stp()
    if ok is not None:
        for _ in range(READY_STEPS):   # a gadget that starts on cooldown
            if ok(r): break
            r = stp()
    return r


def _watch(stp, acts, ticks, each):
    """send acts for one tick, then 2-tick steps: each(response) on every response up to `ticks` ticks -> the last response"""
    r = stp(acts, 1); n = 1
    while True:
        each(r)
        if n >= ticks: return r
        r = stp(); n += 2


def volleys(inst, shots, seed=0):
    """check 5 on a booted instance, 5 shooters a battle (players 0-4, targets 5-9) -> [(brawler, row, attack, gadget, target
    hp before the use, why unjudged or "")]"""
    from checks import super_audit as SA
    from nbpc import diversity as D
    spots = SA.find_spots(SA.MAP); npair = min(5, len(spots)); out = []
    idle, stp = _stepper(inst)
    for b0 in range(0, len(shots), npair):
        grp = shots[b0:b0 + npair]; sh = range(len(grp))
        div = D.make_div(location=SA.MAP, chr=[g[0] for g in grp] + [SA.FILLER] * (10 - len(grp)))
        div["gadget"] = [g[1] for g in grp] + [0] * (10 - len(grp))
        inst.reset(93700000 + seed + b0, gas=0, flags=0, native_mask=0, obs_mask=0, div=div); stp(ticks=10)
        pos, aim = {}, {}
        for s in sh:
            x, y, dirs = spots[s]; dx, dy = dirs[0]
            pos[s] = (int(x), int(y)); pos[s + 5] = (int(x + dx * ADJ), int(y + dy * ADJ)); aim[s] = float(np.degrees(np.arctan2(dy, dx)))

        def hit(fire):   # teleport + heal, every shooter fires at its target -> ({s: damage}, {s: snapshot before})
            r = _place(inst, stp, pos, (lambda r: all(ready(snap(r, s)) for s in sh)) if fire == 3 else None)
            b = {s: snap(r, s) for s in sh}; hp0 = {s: int(r.pl[s + 5].hp) for s in sh}; low = dict(hp0); dd = dict.fromkeys(sh, 0)

            def each(r):
                for s in sh:
                    q = r.pl[s + 5]; low[s] = min(low[s], int(q.hp) if q.alive else 0); dd[s] += int(r.pl[s].damage_dealt)
            r = _watch(stp, {**idle, **{s: (-1, fire, aim[s], 0.0) for s in sh}}, HIT_WATCH, each)
            return {s: max(hp0[s] - low[s], dd[s]) for s in sh}, b, r, hp0

        att = hit(1)[0]; gad, b, r, hp = hit(3)
        for s, (name, card, row) in zip(sh, grp):
            why = ("card %d not on the player (host has %d)" % (card, b[s]["card"]) if b[s]["card"] != card else
                   "kind %s, not PROJECTILE" % KIND[b[s]["kind"]] if b[s]["kind"] != P.GAD_PROJECTILE else
                   "gadget not ready" if not ready(b[s]) else "no use spent" if int(r.gad_used[s]) <= b[s]["used"] else "")
            out.append((name, row, att[s], gad[s], hp[s], why))
    return out


def aa_expected(damage, cv1, hitpoints, max_hp):
    """main attack table Damage, accessory CustomValue1 (%), characters.csv Hitpoints, the brawler's max HP -> (expected
    Auto Aimer damage, one main attack's damage), both scaled by the damage percent as gadget.c auto_aim_dmg / dmg_scaled
    do; the percent is taken from max HP / Hitpoints (the level table scales HP and damage alike)"""
    pct = 100.0 * max_hp / hitpoints if hitpoints > 0 else 100.0
    return int(int(damage * cv1 / 100) * pct / 100), int(damage * pct / 100)


def auto_aim(m, tol=AA_DMG_TOL, share=AA_MAIN_SHARE, push=AA_PUSH_MIN, still=AA_STILL):
    """check 6's numbers (auto_aim_scene) -> [(rule, ok, what)], one per rule of the description. m: scene A (o_*: ready
    before the fire, uses / charges / cooldown before and after the watch, the largest HP loss of any player, the nearest
    enemy's distance, the range) and scene B (ready, uses / charges before and after, HP lost by the near / aimed-at far /
    any other player, the near one's distance gain from the shooter, the far one's largest move, exp / main from
    aa_expected)"""
    out = [("closest enemy", m["near_dmg"] > 0 and m["far_dmg"] == 0 and m["other_dmg"] == 0,
            "near enemy (behind the aim) lost %d hp, the aimed-at far one %d, the others %d" % (m["near_dmg"], m["far_dmg"], m["other_dmg"]))]
    spent = m["ready"] and m["used1"] == m["used0"] + 1 and m["ch1"] == m["ch0"] - 1
    near_ok = abs(m["near_dmg"] - m["exp"]) <= tol * m["exp"] and m["near_dmg"] <= share * m["main"]
    out.append(("one shot", bool(spent and near_ok),
                "%s; near lost %d, expected %d (+-%d %%), main attack %d (limit %g x)"
                % ("one use spent" if spent else "not ready" if not m["ready"] else "uses %d -> %d, charges %d -> %d" % (m["used0"], m["used1"], m["ch0"], m["ch1"]),
                   m["near_dmg"], m["exp"], round(100 * tol), m["main"], share)))
    out.append(("pushback", m["away"] >= push and m["ctrl"] < still,
                "near one %+.0f u from the shooter (min %g), unhit far one moved %.0f u (max %g)" % (m["away"], push, m["ctrl"], still)))
    kept = m["o_ready"] and m["o_used1"] == m["o_used0"] and m["o_ch1"] == m["o_ch0"] and m["o_cd1"] <= max(m["o_cd0"], 0)
    out.append(("needs an enemy in range", bool(kept and m["o_dmg"] == 0 and m["o_dist"] > m["o_range"]),
                "%snearest enemy %.0f u (range %.0f): uses %d -> %d, charges %d -> %d, cooldown %d -> %d, hp lost %d"
                % ("" if m["o_ready"] else "gadget not ready before the fire; ", m["o_dist"], m["o_range"], m["o_used0"], m["o_used1"],
                   m["o_ch0"], m["o_ch1"], m["o_cd0"], m["o_cd1"], m["o_dmg"])))
    return out


def _aa_tiles():
    """super_audit.MAP for scene 6 -> (H, W, wall: tiles that block movement or projectiles or are spawns, trk: the
    PayloadTrack tiles)"""
    from checks import super_audit as SA
    from nbpc import diversity as D
    ids, rows = D.map_reference(SA.MAP); H, W = len(rows), len(rows[0])
    blk = {i for _, (i, r) in D.table("tiles.csv").items() if r.get("BlocksMovement") == "true" or r.get("BlocksProjectiles") == "true"}
    wall = np.isin(ids, list(blk)).reshape(H, W) | np.char.isdigit(np.array([list(r) for r in rows]))
    # off Survival651's PayloadTrack ('b', not blocking in tiles.csv): from the first spot (6,15), on a vertical track,
    # every shot with a y component ended within 49 u (projectile end reason +0x90 = 2, no tile hit) while horizontal ones
    # flew on; shots from off the track fly their range. So the shooter's lines along d keep clear of track tiles
    trk = np.isin(ids, [i for _, (i, r) in D.table("tiles.csv").items() if r.get("Name") == "PayloadTrack"]).reshape(H, W)
    return H, W, wall, trk


def _aa_spots(spots, H, W, wall, trk):
    """scene 6's shooter spot and lines -> (x0, y0, d the aim's direction, nd the near enemy's, the lone enemy's spot of
    scene A or None, the other spots)"""
    from checks import super_audit as SA
    clear = lambda x, y: (1 <= int(x // SA.TILE) < W - 1 and 1 <= int(y // SA.TILE) < H - 1
                          and not wall[int(y // SA.TILE) - 1:int(y // SA.TILE) + 2, int(x // SA.TILE) - 1:int(x // SA.TILE) + 2].any())
    reach = int(np.ceil(max(AA_NEAR, AA_FAR) / SA.TILE)) + 1
    def off_track(s, v):   # the tiles from the spot AA_NEAR / AA_FAR (+1 tile) both ways along v: none on the track
        cx, cy = int(s[0] // SA.TILE), int(s[1] // SA.TILE)
        return not any(trk[cy + v[1] * k, cx + v[0] * k] for k in range(-reach, reach + 1)
                       if 0 <= cy + v[1] * k < H and 0 <= cx + v[0] * k < W)
    pair = lambda s: [v for v in s[2] if (-v[0], -v[1]) in s[2]]
    home = next((s for s in spots if any(off_track(s, v) for v in pair(s))),
                next((s for s in spots if pair(s)), spots[0]))
    x0, y0, dirs = home; d = next((v for v in pair(home) if off_track(home, v)), next(iter(pair(home)), dirs[0]))
    nd = (-d[0], -d[1]) if (-d[0], -d[1]) in dirs else next(v for v in dirs if v != d)
    others = [s for s in spots if s is not home]
    if len(others) < 8: return x0, y0, d, nd, None, others
    compass = [d] + [v for v in ((1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)) if v != d]
    out_xy = None
    for rr in (AA_OUT, AA_OUT + 150, AA_OUT + 300, AA_OUT - 150):   # half-tile steps, all >= 450 u past the Range
        for u, w in compass:
            k = rr / np.hypot(u, w)
            if clear(x0 + u * k, y0 + w * k): out_xy = (x0 + u * k, y0 + w * k); break
        if out_xy: break
    return x0, y0, d, nd, out_xy, others


def auto_aim_scene(inst, seed=0):
    """check 6 on a booted instance (player 0 the shooter, 1 / 2 its enemies, 3-9 fillers at other spots) -> (numbers for
    auto_aim, "") or (None, why the scene could not run)"""
    from checks import super_audit as SA
    from nbpc import diversity as D
    g = [(b, c, n) for b, gs in sorted(SA.all_gadgets().items()) for c, n, k in gs if k == "auto_aim"]
    if not g: return None, "no auto_aim gadget in the data"
    name, card, row = g[0]
    acc = {r["Name"]: r for r in D._rows("accessories.csv") if r.get("Name")}[row]
    chr_ = D.table("characters.csv")[name][1]
    sk = {r["Name"]: r for r in D._rows("skills.csv") if r.get("Name")}[chr_["WeaponSkill"]]
    rng_u = float(acc["Range"]) * SA.TILE   # gadget.c AD_RANGE_U: 300 u per tile
    spots = SA.find_spots(SA.MAP)
    x0, y0, d, nd, out_xy, others = _aa_spots(spots, *_aa_tiles())
    if len(others) < 8: return None, "only %d other spots on %s (8 needed)" % (len(others), SA.MAP)
    if out_xy is None: return None, "no open tile %.0f u from the shooter's spot" % AA_OUT
    fill = {3 + i: (int(others[i][0]), int(others[i][1])) for i in range(7)}
    posA = {0: (int(x0), int(y0)), 1: (int(out_xy[0]), int(out_xy[1])), 2: (int(others[7][0]), int(others[7][1])), **fill}
    posB = {0: (int(x0), int(y0)), 1: (int(x0 + nd[0] * AA_NEAR), int(y0 + nd[1] * AA_NEAR)),
            2: (int(x0 + d[0] * AA_FAR), int(y0 + d[1] * AA_FAR)), **fill}
    ang = lambda p: float(np.degrees(np.arctan2(p[1] - y0, p[0] - x0)))
    idle, stp = _stepper(inst)
    div = D.make_div(location=SA.MAP, chr=[name] + [SA.FILLER] * 9); div["gadget"] = [card] + [0] * 9
    inst.reset(93800000 + seed, gas=0, flags=0, native_mask=0, obs_mask=0, div=div); stp(ticks=10)

    def scene(pos, aim):   # teleport + heal, fire 3 at `aim`, AA_WATCH ticks -> (before, after, hp lost, moved, gain from the shooter, positions)
        r = _place(inst, stp, pos, lambda r: ready(snap(r, 0)))
        b = snap(r, 0); xy = {i: (float(r.pl[i].x), float(r.pl[i].y)) for i in range(10)}
        hp0 = {i: int(r.pl[i].hp) for i in range(10)}; low = dict(hp0); mv = dict.fromkeys(range(10), 0.0); gain = dict.fromkeys(range(10), 0.0)
        far0 = {i: float(np.hypot(xy[i][0] - xy[0][0], xy[i][1] - xy[0][1])) for i in range(10)}

        def each(r):
            for i in range(10):
                q = r.pl[i]; low[i] = min(low[i], int(q.hp) if q.alive else 0)
                if q.alive and not q.eliminated:
                    mv[i] = max(mv[i], float(np.hypot(q.x - xy[i][0], q.y - xy[i][1])))
                    gain[i] = max(gain[i], float(np.hypot(q.x - xy[0][0], q.y - xy[0][1])) - far0[i])
        r = _watch(stp, {**idle, 0: (-1, 3, aim, 0.0)}, AA_WATCH, each)
        return b, snap(r, 0), {i: hp0[i] - low[i] for i in range(10)}, mv, gain, far0

    bA, aA, lostA, _, _, farA = scene(posA, ang(posA[1]))
    if bA["card"] != card: return None, "card %d not on the player (host has %d)" % (card, bA["card"])
    if bA["kind"] != P.GAD_PROJECTILE: return None, "kind %s, not PROJECTILE" % KIND[bA["kind"]]
    bB, aB, lostB, mvB, gainB, _ = scene(posB, ang(posB[2]))
    exp, main = aa_expected(float(sk["Damage"]), float(acc["CustomValue1"]), float(chr_["Hitpoints"]), bB["max_hp"])
    return dict(o_ready=ready(bA), o_used0=bA["used"], o_used1=aA["used"], o_ch0=bA["charges"], o_ch1=aA["charges"], o_cd0=bA["cd"],
                o_cd1=aA["cd"], o_dmg=max(lostA.values()), o_dist=min(farA[i] for i in range(1, 10)), o_range=rng_u,
                ready=ready(bB), used0=bB["used"], used1=aB["used"], ch0=bB["charges"], ch1=aB["charges"],
                near_dmg=lostB[1], far_dmg=lostB[2], other_dmg=max(lostB[i] for i in (0,) + tuple(range(3, 10))),
                exp=exp, main=main, away=gainB[1], ctrl=mvB[2]), ""


KIND = {}


def _load_proto():
    global P, KIND
    from nbpc import proto
    P = proto; KIND = {getattr(P, n): n[4:] for n in dir(P) if n.startswith("GAD_")}


def _check():
    _load_proto()
    base = dict(valid=1, card=23000001, kind=P.GAD_DASH, charges=3, cd=0, used=0, tick=100, x=0.0, y=0.0, hp=3000, max_hp=4000, alive=1, out=0,
                sc=0, sm=3000)
    s = lambda **o: {**base, **o}
    assert ready(s()) and not ready(s(cd=4)) and not ready(s(charges=0)) and not ready(s(kind=P.GAD_NONE)) and not ready(s(valid=0)) and not ready(s(out=1))
    assert judge(s(), s(charges=2, used=1, cd=100)) == []
    assert effect(s(), s(x=900.0)) == (True, "moved 900") and effect(s(), s(x=50.0)) == (False, "moved 50")
    assert judge(s(), s(x=900.0))[0].startswith("use not spent")
    assert judge(s(), s(charges=2, used=1)) == ["no cooldown started"]
    assert judge(s(charges=1), s(charges=0, used=1)) == []                            # last use: no cooldown needed
    assert judge(s(kind=P.GAD_HEAL), s(kind=P.GAD_HEAL, charges=2, used=1, cd=9)) == []
    assert effect(s(kind=P.GAD_HEAL), s(hp=3500))[0] and not effect(s(kind=P.GAD_HEAL), s(hp=2900))[0]
    assert not WANT["HEAL"](s(hp=4000)) and WANT["HEAL"](s(hp=3000))                    # fired at full hp: nothing to show
    assert judge(s(kind=P.GAD_SPAWN), s(kind=P.GAD_SPAWN, charges=2, used=1, cd=9)) == []
    assert judge(s(kind=P.GAD_STATUS), s(kind=P.GAD_STATUS, charges=2, used=1, cd=9)) == [] and effect(s(kind=P.GAD_STATUS), s())[0]
    assert judge(s(kind=P.GAD_SHIELD), s(kind=P.GAD_SHIELD, charges=2, used=1, cd=9)) == []
    ef = EFFECT.pop("SHIELD")
    try: assert judge(s(kind=P.GAD_SHIELD), s(kind=P.GAD_SHIELD, charges=2, used=1, cd=9))[0].startswith("no effect test")
    finally: EFFECT["SHIELD"] = ef
    # a kind whose precondition fails (gadget.c ready(): NEXT while a modifier is pending, DASH / CHARGE while charging:
    # dash_ready) is published with a 1-tick cooldown
    assert not ready(s(kind=P.GAD_STATUS, cd=1)) and judge(s(kind=P.GAD_STATUS, cd=1), s(kind=P.GAD_STATUS, cd=1)) == []
    assert judge(s(kind=P.GAD_PROJECTILE), s(kind=P.GAD_PROJECTILE, charges=2, used=1, cd=9)) == []
    assert effect(s(kind=P.GAD_SUPER, sc=500), s(sc=3000))[0] and not effect(s(kind=P.GAD_SUPER, sc=500), s(sc=500))[0]
    assert WANT["SUPER"](s(sc=0)) and not WANT["SUPER"](s(sc=3000))
    assert judge(s(cd=5), s(cd=4)) == [] and judge(s(cd=5), s(cd=4, used=1)) == ["not ready, yet a use was spent"]
    rw = dict(kind=P.GAD_PROJECTILE, card=REWIND_CARD)   # Max: the throw keeps the gadget ready, the reactivation rewinds
    assert judge_rewind(s(**rw), s(**rw, charges=2, used=1), False) == []
    assert judge_rewind(s(**rw), s(**rw, charges=2, used=1, cd=300), False) == ["the throw started a cooldown (no reactivation possible)"]
    assert judge_rewind(s(**rw), s(**rw, cd=300), True) == []
    assert judge_rewind(s(**rw), s(**rw), True) == ["reactivation started no cooldown (no rewind)"]
    assert judge_rewind(s(**rw), s(**rw, charges=2, used=1, cd=300), True)[0].startswith("reactivation spent a use")
    assert judge(s(kind=P.GAD_NONE, charges=0), s(kind=P.GAD_NONE, charges=0)) == []
    assert volley(720, 5 * 1800, 12000) == (False, "attack 720, gadget 9000 of 12000 hp (12.5 x, limit 4 x)")   # issue #54: Piper's Auto Aimer
    assert volley(720, 720, 4000)[0] and volley(1000, 4000, 5000)[0] and not volley(1000, 4001, 5000)[0]
    assert not volley(720, 2600, 2600)[0] and not volley(1200, 3600, 3600)[0]               # a one-shot from full hp (capped at it)
    assert volley(2000, 0, 4000)[0] and volley(0, 500, 4000)[0] is None and volley(0, 0, 4000)[0] is None   # a push gadget; attack missed
    assert aa_expected(1800, 5, 2800, 2800) == (90, 1800) and aa_expected(1800, 5, 2800, 3080) == (99, 1980)   # Piper level 1 / +10 %
    aa = dict(o_ready=True, o_used0=0, o_used1=0, o_ch0=3, o_ch1=3, o_cd0=0, o_cd1=0, o_dmg=0, o_dist=2700.0, o_range=2100.0,
              ready=True, used0=0, used1=1, ch0=3, ch1=2, near_dmg=90, far_dmg=0, other_dmg=0, exp=90, main=1800, away=180.0, ctrl=3.0)
    A = lambda **o: {n: ok for n, ok, _ in auto_aim({**aa, **o})}
    names = ["closest enemy", "one shot", "pushback", "needs an enemy in range"]
    assert list(A()) == names and all(A().values())
    assert A(near_dmg=0, far_dmg=90) == dict(zip(names, (False, False, True, True)))      # shot along the aim, not at the nearest
    assert not A(far_dmg=90)["closest enemy"] and not A(other_dmg=40)["closest enemy"]
    assert not A(near_dmg=450)["one shot"] and not A(near_dmg=1800)["one shot"]         # 5 shots (CustomValue1 read as a count); a main attack
    assert A(near_dmg=60)["one shot"] and A(near_dmg=121)["one shot"] and not A(near_dmg=55)["one shot"]   # +-35 % of 90
    assert not A(exp=1800, near_dmg=1800)["one shot"]                                     # in tolerance, yet a whole main attack
    assert not A(used1=0, ch1=3)["one shot"] and not A(ready=False)["one shot"]           # damage without a use spent
    assert not A(away=40.0)["pushback"] and not A(away=-200.0)["pushback"] and not A(ctrl=300.0)["pushback"]   # pulled; scene drifting
    assert not A(o_used1=1, o_ch1=2, o_cd1=120)["needs an enemy in range"]                # fired into nothing, a use spent
    assert not A(o_cd1=120)["needs an enemy in range"] and not A(o_dmg=90)["needs an enemy in range"]
    assert not A(o_dist=1900.0)["needs an enemy in range"] and not A(o_ready=False)["needs an enemy in range"]   # scene, not judged
    bad = desc_mismatches()
    assert not bad, "gadgets that disagree with their description: " + "; ".join(bad)
    print("gadget_check self-check ok" + ("" if bad is not None else " (no game data: description audit skipped)"))


def _args():
    ap = argparse.ArgumentParser(); ap.add_argument("--minutes", type=float, default=4)
    ap.add_argument("--per-kind", type=int, default=6, help="activations to judge per implemented kind")
    ap.add_argument("--roster", default="", help="comma-separated brawlers (characters.csv Name) to draw from (default: all)")
    ap.add_argument("--volleys", type=int, default=99, help="SHOT gadgets whose volley damage is judged (check 5; 0 = skip)")
    ap.add_argument("--auto-aim", type=int, default=1, help="the Auto Aimer scene (check 6; 0 = skip)")
    ap.add_argument("--check", action="store_true", help="the judging rules on made-up responses (no game)")
    return ap.parse_args()


FIRE_NOT_READY_P = 0.05   # chance per step that random play fires a gadget that is not ready (check 3)


class Play:
    """checks 1-4 over the random battles: what each agent's response shows, the fires to judge and their tallies"""
    def __init__(self, gate, per_kind):
        self.gate, self.per_kind = gate, per_kind   # needs_enemy(); activations to judge per kind
        self.pend = {}; self.fails = []; self.done = collections.Counter(); self.refused = collections.Counter()
        self.rw = {}   # agent id -> tick of Max's throw while a rewind is pending (gadget.c REWIND)
        self.settle = {}; self.eff = collections.Counter(); self.eff_ok = collections.Counter(); self.eff_what = collections.defaultdict(list)
        self.seen = collections.Counter(); self.steps = 0

    def agent(self, aid, s, gk, rng):
        """one agent's response (s: its battle slot, gk: Env.gadget's word for it) -> True: fire its gadget (fire 3) now,
        None: stop (the host publishes no gadget state), False: leave its random action"""
        p = int(aid) & 15; r = s.inst.resp; now = snap(r, p)
        if not now["valid"]: self.fails.append("host publishes no gadget state (gad_valid 0): rebuild nbhost with gadget.c"); return None
        req = s.cfg["div"].get("gadget", [0] * 16)[p]
        if req and now["card"] not in (0, req): self.fails.append("player %d: requested card %d, host has %d" % (p, req, now["card"]))
        self.seen[("card" if now["card"] else "no card", KIND[now["kind"]])] += 1
        if gk != ready(now): self.fails.append("Env.gadget %s but the response says %s" % (gk, ready(now)))
        rw = self.rw
        if aid in rw and (now["cd"] > 0 or now["tick"] - rw[aid] > REWIND_TICKS or now["card"] != REWIND_CARD or not now["alive"] or now["out"]):
            rw.pop(aid)   # rewound (cooldown), timed out, or Max gone
        if aid in self.pend and self._fired(aid, p, self.pend.pop(aid), now): return False
        if aid in self.settle and now["tick"] - self.settle[aid]["tick"] >= SETTLE:
            b0 = self.settle.pop(aid)
            if now["card"] == b0["card"] and now["alive"] and not now["out"]:
                ok, what = effect(b0, now); kn = KIND[b0["kind"]]; self.eff[kn] += 1; self.eff_ok[kn] += ok; self.eff_what[kn].append(what)
        kind = KIND[now["kind"]]
        want = WANT.get(kind, lambda s: True)(now)
        if aid not in self.settle and ((ready(now) and want and self.eff[kind] < self.per_kind) or (not ready(now) and rng.random() < FIRE_NOT_READY_P)
                                       or (aid in rw and ready(now) and rng.random() < REWIND_P)):
            self.pend[aid] = dict(now, rw_pending=aid in rw); return True
        return False

    def _fired(self, aid, p, b0, now):
        """judge the fire 3 sent with snapshot b0, now its next response -> True when it was refused for want of an enemy in
        range (nothing more to do for this agent this step)"""
        if not (b0["tick"] < now["tick"] and not now["out"] and now["card"] == b0["card"]): return False   # same battle, still in play
        if ready(b0) and b0["card"] in self.gate and now["used"] == b0["used"] and now["charges"] == b0["charges"]:
            self.refused[KIND[b0["kind"]] + " (no enemy in range)"] += 1; return True   # RequireEnemyInRange
        again = b0.get("rw_pending", False)
        bad = judge_rewind(b0, now, again) if ready(b0) and b0["card"] == REWIND_CARD else judge(b0, now)
        self.fails += ["player %d %s: %s" % (p, KIND[b0["kind"]], m) for m in bad]
        (self.done if ready(b0) else self.refused)[KIND[b0["kind"]] + (" (rewind reactivation)" if again else "")] += 1
        if ready(b0) and b0["card"] == REWIND_CARD and not again and not bad: self.rw[aid] = b0["tick"]
        if ready(b0) and not bad and not again: self.settle[aid] = b0
        return False

    def enough(self):
        """every implemented kind judged per_kind times and 5+ fires while not ready"""
        impl = {k for (c, k) in self.seen if k != "NONE"}
        return impl and all(self.eff[k] >= self.per_kind for k in impl) and sum(self.refused.values()) >= 5


def random_play(env, play, minutes):
    """checks 1-4: random agents on env for `minutes` (from the first response), or until play has enough"""
    rng = np.random.default_rng(0); t0 = None
    by = lambda aid: {s.battle: s for s in env.I}.get(int(aid) >> 4)
    while t0 is None or time.time() - t0 < minutes * 60:
        obs, ids, _ = env.poll(min_ready=1, max_wait=0.01)
        if not len(ids): continue
        t0 = t0 or time.time(); B = len(ids); play.steps += B; g = env.gadget(ids)
        act = np.stack([rng.integers(0, 17, B), rng.integers(0, 2, B), rng.integers(0, 360, B), rng.integers(0, 8, B)], 1)
        for k, aid in enumerate(ids):
            s = by(aid)
            if s is None: continue
            fire = play.agent(aid, s, g[k], rng)
            if fire is None: break
            if fire: act[k, 1] = 3
        if play.fails: break
        env.send(ids, act)
        if play.enough(): break


def report(play, vol, aa, a):
    """print checks 1-6 and assert them"""
    fails = play.fails; eff, eff_ok, seen, refused = play.eff, play.eff_ok, play.seen, play.refused
    print("agent-steps %d | loadouts seen (agent-steps): %s | checked activations %s, fire 3 while not ready %s"
          % (play.steps, dict(seen), dict(play.done), dict(refused)))
    for k in sorted(eff): print("  %s effect after %d ticks in %d of %d: %s" % (k, SETTLE, eff_ok[k], eff[k], ", ".join(play.eff_what[k][:12])))
    judged = 0
    for name, row, att, gad, hp, why in vol:
        ok, what = volley(att, gad, hp) if not why else (None, why)
        judged += ok is not None; print("  SHOT %s %s: %s%s" % (name, row, what, "" if ok or ok is None else "  FAIL"))
        if ok is False: fails.append("%s %s: one gadget use dealt more than %g x the main attack or killed from full hp (%s)" % (name, row, VOLLEY_K, what))
    if vol and not judged: fails.append("no SHOT gadget volley judged (%d tried)" % len(vol))
    if aa is not None:
        m, why = aa
        if m is None: fails.append("Auto Aimer scene: %s" % why)
        for rule, ok, what in (auto_aim(m) if m is not None else []):
            print("  AUTO AIMER %s: %s%s" % (rule, what, "" if ok else "  FAIL"))
            if not ok: fails.append("Auto Aimer %s: %s" % (rule, what))
    for f in fails[:20]: print("FAIL", f)
    assert not fails, "%d failures" % len(fails)
    if a.minutes <= 0:
        print("gadget_check ok (--minutes 0: checks 1-4 skipped)"); return
    assert any(c == "card" for c, _ in seen), "no player got a gadget card (loadout request lost?)"
    impl = sorted({k for (c, k) in seen if k != "NONE"})
    if not impl:
        print("no implemented gadget kind showed up (an old host build, or no player drew a dash / heal gadget): nothing activated")
    for k in impl:
        assert eff[k] >= a.per_kind, "kind %s: only %d activations judged in %.0f min" % (k, eff[k], a.minutes)
        assert eff_ok[k] >= EFFECT_SHARE * eff[k], "kind %s: effect in only %d of %d activations" % (k, eff_ok[k], eff[k])
    assert sum(refused.values()) > 0, "fire 3 while not ready was never tried"
    print("gadget_check ok: kinds", impl or "none")


def main():
    a = _args()
    if a.check: return _check()
    bad = desc_mismatches(); assert not bad, "gadgets that disagree with their description: " + "; ".join(bad)
    _load_proto(); from realgame import env_v5 as E
    roster = [x for x in a.roster.split(",") if x] or None
    env = E.Env(1, E.make_battle_fn(10, roster=roster, gadgets=True), ticks=2, fair=True, max_ticks=4000)
    play = Play(needs_enemy(), a.per_kind)
    try:
        random_play(env, play, a.minutes)
        vol = []; aa = None
        if not play.fails and (a.volleys > 0 or a.auto_aim):
            inst = env.I[0].inst; inst.wait()   # the random battles' last command, then the instance is the scenes'
            if a.volleys > 0: vol = volleys(inst, shot_gadgets(roster)[:a.volleys])
            if a.auto_aim: aa = auto_aim_scene(inst)
    finally:
        env.close()
    report(play, vol, aa, a)


if __name__ == "__main__":
    sys.exit(main())
