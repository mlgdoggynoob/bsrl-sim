"""Super audit: which brawlers' supers work on this host (a client build of the game: server-only code is bare `ret` stubs,
some of it re-implemented in nirkt's env.c / spawnfix.c). Output is a per-brawler checklist for a GitHub tracking issue.

    python -m checks.super_audit [--n 2] [--only BullDude,Sniper]     # live: boots --n hosts (60-90 s each)
    python -m checks.super_audit --check                              # classification self-check, no host
    python -m checks.super_audit --hyper --only Jester,Twins          # the hypercharged supers (hypercharge first, host hyper.c)
    python -m checks.super_audit --attack                             # the main attacks (fire 1 in place of the super)
    python -m checks.super_audit --hyper-desc [--live DIR]            # offline: hypercharge descriptions vs tables and live audits

Setup (one battle per 10 brawlers, map MAP = the most open Showdown map, storm off, every player's native AI off):
players 0-4 shoot in phase A, players 5-9 in phase B; in each phase every shooter stands on its own clear spot (a 3-tile
wide corridor of open tiles in at least two directions, spots >= SPACING apart; A and B use different spots) with one
enemy target at distance d along a corridor. Per phase: teleport + heal everyone and end spawn protection; the target fires
one normal attack at the shooter (so a self-heal is visible); fill the shooters' supers; fire the super (fire 2, aim at the
target, super_dist = d / CastingRange, a charge aims ~1 tile past the target); watch WATCH ticks (LONG_WATCH for Bo's mines and Mico's jump). Bo's mines land in a ring around the aim point
and go off only when an enemy comes within their trigger range, so from TRAP_WALK ticks after the fire the target walks to the
nearest of the shooter's proximity traps (`is_trap`; its push is not read while it walks). A super the player steers
while it runs (FlyJump, Ww) has its shooter walk towards the target once its CastingTime is over (moves sent while it
casts are dropped), so its "move" is plain walking.
A ProjectileShield super (Buster) has its target SHIELD_D away, past the shield line, shooting into it at the first
step POST_HIT_SHIELD ticks or more after the fire. Projectiles end on a PayloadTrack tile on this host (MAP has a loop of
them), so Buster and Bibi (her ball) take a spot and direction with none on the line to past the target (`track_spots`); a type-16 charge (Bonnie, who hits where she lands) is aimed at the target, not past it.
Measured per shooter (state2 dump each step, attributed by owner player index): super consumed (charge < half of max),
damage = target HP lost (or the shooter's NbeResp damage_dealt summed over the watch steps: the host reports it per step), own max displacement (dash / jump / charge; host `leaping` flag), target max
displacement (pushback / pull), own HP gain (only when the pre-damage hit), new projectiles / summons / area effects
(name, table radius) / other items owned by the shooter, a change of the brawler's character (transform), the skill's
"active" word (state2 ultiActive, informational), foreign summons near the pair (contamination from phase A).
Expected effects come from the game's tables (skills.csv UltimateSkill row, its projectiles_logic / projectiles_skin
rows, area_effects_logic): damage, move, push, heal, projectile, summon, area, item, change (`expected()`).
An EdgeCrossing area's PushbackStrength (Damian's arena) is not expected as a push: it pushes only at the arena's edge.
Two supers hurt only after a second action, so their scenes add it (super round only, not --hyper / --gadget / --attack):
an EdgeCrossing ring (Damian's Mosh Pit) bounces and hits an enemy inside only at its edge, so from EDGE_WALK[0] to
EDGE_WALK[1] ticks after the fire the target walks out through the ring on the shooter's side (towards the shooter's start
and past it: the corridor is clear both ways) and damage is expected (`edge_walk`); a Blink whose SecondarySkill is a
BlinkReturn (Gigi) hurts only where she leaves on the return, so the shooter fires the super again RECAST_T ticks after the
fire (the return, inside its window) and the return's Damage area is expected as damage (`recast`).
Meg's row is her mech's super (START_FORM: the client spawns her as MechaDudeBig); the eject and small Meg's change back
are charge_check's. R-T's split (Split) shows only its SplitterLegs summon here (unverified); his faster walk, the attack
from head and legs, the rejoin (also onto water), his head's water walking, the head dying with the legs and the legs
in the storm are charge_check's.
Classes (`classify()`): works = consumed and every expected effect seen; partial = consumed, some effect seen but not all
expected (listed as missing); unverified = consumed, but the super's effect is of a kind not visible here (shield,
invisibility, status buff, a heal when the pre-damage missed); no_effect = consumed, nothing seen; not_fired = charge not
consumed (or the brawler was not spawned); crash = the host died with this brawler as the only shooter; no_hyper (--hyper
only) = consumed, but neither the brawler nor the brawler it is a form of has a hypercharge card (`hyper_owner`: Wendy, Nori,
the SuperNova forms), so there is nothing hypercharged to judge.
Not detectable: stuns / slows / silences, shields, damage boosts and invisibility (outside --gadget's hide / boost rows),
wall breaking, effects that start after WATCH ticks, effects on allies (every player is solo), how close a
re-implementation is to the real game.
Every non-works brawler is retried once (other corridor direction, d from a smaller fraction of its range); the best
attempt counts. A host crash requeues that phase's shooters one at a time (a reboot each) to find the brawler.
Output: $SIM_WORK/super_audit.json (per brawler: name, super, type, class, attempts with measurements, watch_ticks) and
$SIM_WORK/super_audit.md (also stdout): a checklist grouped by class then super type. The default list is env_v5.heroes()
(the playable brawlers) then env_v5.forms() (the other forms and event transforms, spawned directly as shooters). With --only the brawlers are
merged into an existing super_audit.json.
--hyper (hypercharge round): every player gets its hypercharge card; each shooter's hypercharge is filled with its super and
activated (fire 4) one tick before the super. The expected effects are the hypercharged super's (`hyper_skill`: characters.csv
OverchargedUltimateSkill, else the UltimateSkill's OverchargedVersion, with the row's Overcharged* columns; a negative
OverchargedChargePushback expects a pull, the target ending nearer the shooter), plus hyper_cast
(the host reports a super cast while hypercharged, NbeResp hyp_supers / hyp_super_id, with the OverchargedUltimateSkill's data
where there is one) and hyper (a projectile / summon / area / item only the hypercharged super has, when it has one).
Output: super_audit_hyper.json / .md.
--hyper-desc (offline, no host; issue #56): each hypercharge's game description (texts.csv <card TID>_DESC, `hyper_desc`) as
claims (`desc_claims`: a keyword table HDESC_KEYS -> features: more projectiles / bombs, split, bigger, faster, range, homing,
returns, pierces, bounces, destroys terrain, pull / push, slow / stun / silence / fear, shield, heal, damage, damage over time,
summon health, all-direction shots, new area). `check_claims` compares the feature on the normal super's effect rows and the
hypercharged one's (`effect_tree`: skills.csv row -> projectiles, chain bullets, areas, items, summons, statuses, followed down;
`tree_features`): data_ok (more of it), data_contradicts (the tables carry it, no more of it, a plain overcharge_default card),
no_data (not in the tables, or only in a brawler-specific card type's own code: card=True). `live_claim` maps a claim to a field
the live audits record (objects / projectiles count, damage, push, heal, move): super_audit_hyper.json vs super_audit.json ->
live_ok / live_wrong, else live_unchecked. Output: super_audit_hyper_desc.json / .md (--live: folder of the two audits).
--gadget (gadget round, issue #3): the brawlers with a gadget the host implements and this audit can see (`audit_gadgets`,
`gadget_kind` mirrors nbhost gadget.c's and gadget_self.c's classify functions: the dashes and the Charge-skill gadgets
("dash", "charge", issue #46 batch 4: `move_expect`), area at the brawler, the gadget's own skill
shot or area, items, summons ("summon", issue #46 batch 3b: `summon_expect`), instant heals, Piper's Auto Aimer, the other
repeat_shot / spin_shoot volleys ("repeat", issue #54 redo), the next-attack modifiers ("next", issue #46); the super charges (R-T, Buzz's buoy) are gadget_check's, the statuses and
shields on the brawler (gadget_self.c: "status", "shield") status_check's). Each shooter gets that gadget card and fires it (fire 3, aimed at the target, super_dist = d / CastingRange as
for a super: a thrown gadget lands there) in place of the super; consumed = the host counted a use (NbeResp gad_used). An
item gadget (a trap, a tornado) acts on an enemy that comes to it, so its target walks to the shooter's spot after the fire
(walk_in; push = how far it is kept from that spot). Expected effects come from the tables and from the card's own
description (`expected_gadget`: damage, push and heal that texts.csv names are expected too, issue #55; the other effects it
names are listed as not checked live). A spin_shoot row with CustomValue6 (Darryl: "recharges his Super by <VALUE2>% if it
hits enemies", code 10 = CustomValue6 / 40) expects recharge: the shooter's super charge rises by at least one hit's worth
(CustomValue6 / 4000 of the full super) during the watch. A thrown shot whose projectiles hit nobody in flight and whose areas deal no damage
(Damian's wall, Wendy's grenade, Spike's cactus) does not expect its skill's Damage (`thrown_harms`). A row may carry a
`prep` (fill the super and / or fire 1 or 2, then wait some ticks, before the gadget), `follow` (ticks after the gadget at
which the shooter fires its main attack: the next-attack rows fire twice, the first attack must be modified and the second
plain) and its own `watch` length. A shot whose skill summons or drops an item, and Max's rewind, get effects of their
own (`shot_effects`, issue #64): decay (the summon's HP drops), hide (a SmokeScreen summon: the far target, d_fix away,
sees the shooter before the fire and not after; `obs_step` / `sees`), boost (an ExtraSuperCharge summon: charge per
damage of a main attack from inside its area vs one before the gadget, both thrown to the aimed range, atk_sd; not
testable, `boost_capped`, when the super is full before the second attack deals damage), float (a Levitation area: the
target's second shot takes no HP; thrown off the target's line, aim_off), the pick-up heal (the shooter walks to its item;
one step's HP rise near the target's hit, at least heal_min) and Max's move + heal + reactivate (a second fire 3
REWIND_AGAIN ticks after the throw must bring her back within REWIND_EARLY ticks, before the 3 s end). These summons land
near the shooter (`land`); rewind and pick-up rows get no pre-damage (their hit comes after the fire). Rico's Multiball
Launcher (BURST_CARD) also expects burst: from BURST_FROM ticks the target shoots his container every BURST_EVERY ticks, and
once it is destroyed its explosion's CustomValue bullets (BulletExplosionBullet) must show up as the shooter's projectiles.
A summon row (gadget.c SUMMON) measures what `summon_expect` lists: placed, decay, damage, slow / speed (a walker's speed
inside the summon's area against its characters.csv Speed), reveal (Grom: the target in a bush), block (Penny's barrel loses
HP to the target's shot), expire (Tara's shadows), cover_hp (Ruffs' sandbags).
A dash / charge row (gadget.c DASH, CHARGE) measures what `move_expect` lists: move and reach (the farthest the shooter got
against the distance gadget.c gives it), the damage / push / heal of the areas it spawns (the target stands where a jump
lands, or inside a take-off area), stun (Maisie: the target walks during the stun and must stay slow), reload (Shelly,
Clancy: the ammo after one main attack rises by a bar within a few ticks) and immune (Max: the target's shot during the
dash takes no HP).
--gadget-slot 1 audits each brawler's second such gadget. Output: super_audit_gadget.json / .md (slot 1: super_audit_gadget_2.*).
--attack (main attack round): the same scene, but each shooter fires its main attack (fire 1, aimed at the target; the host
always throws it at full range) in place of the super, with no super fill. Expected effects come from the brawler's
characters.csv WeaponSkill row read as a super's (`expected(attack=True)`, Meg: her mech's weapon); consumed = the attack's
ammo (state2 skill 0 word, NbeResp ammo) dropped, or damage dealt. A thrown attack (an Indirect projectile: Dynamike, Barley,
Tick, ...) lands at full range, so its target stands at min(CastingRange, DIST_MAX) on both attempts (`throw`). No LONG_WATCH;
an attack whose projectile leaves fused items (Tick's ClusterMine) is watched until they pop (`fuse_watch`).
Output: super_audit_attack.json / .md."""
import argparse, collections, functools, json, os, re, sys, threading, time
import numpy as np

NIL = -2147483648
MAP = "Survival651"                      # the most open Showdown map (88 % open tiles; others give < 6 clear spots)
TILE = 300
CORR = 8                                 # corridor length in tiles from the shooter's tile: targets up to 7 tiles (2100 u)
SPACING = 13                             # tiles between spot centres (3900 u: a long super past its target stays clear)
WATCH = 50                               # ticks watched after the fire (2.5 s at 20 ticks/s; regen starts 3 s after a hit)
LONG_WATCH = {"BowDude": 160, "Leaper": 160,   # Bo's mines arm and go off after 2.5 s; Mico's jump lasts 6 s: watched 8 s
              "Tracker": 100}                  # Rey's super channels 3 s before its shots fly (newbrawl_nov.c)
TRAP_WALK = 40       # ticks after the fire: the target walks to the nearest of the shooter's armed proximity traps (Bo's mines
                     # land in a ring ~500 u around the aim point and arm 25-32 ticks after the fire: host run, items log)
TRAP_RANGE = 10      # items.csv TriggerRangeSubTiles up to this is a proximity trap (Bo's Mine 3; Tick's 200 is a timer)
STEP = 2                                 # ticks per env step while watching
POST_HIT = 0                             # --post-hit: tick after the fire at which the target shoots the shooter again (0 off)
POST_HIT_SHIELD = 8                      # ProjectileShield (Buster): the target shoots into the shield at the first step >= this tick
SHIELD_D = 1500.0                        # ProjectileShield: target distance, past the shield line (CastingRange 9 -> 900 u in front)
DIST_F = (0.6, 0.35)                     # target distance per attempt, as a fraction of the super's CastingRange
DIST_MIN, DIST_MAX = 450, (CORR - 1) * TILE
MOVE_MIN, PUSH_MIN, HEAL_MIN = 300, 100, 100   # units / units / HP: above walk jitter, setup rounding and regen ticks
FILLER = "ShotgunGirl"                   # target-only slot filler when a battle has fewer than 10 brawlers to audit
# brawlers the client spawns in another form (the spawner 0xc2806c swaps in the pet form): Meg starts in her mech, so the
# super she casts is the mech's; small Meg's ChangeCharacter (after the mech breaks) is charge_check's "Meg eject" scene
START_FORM = {"MechaDude": "MechaDudeBig"}
CLASSES = ("works", "partial", "unverified", "no_hyper", "no_effect", "not_fired", "crash")   # best first
P2, C2, J2, I2, HDR = 8, 23, 18, 12, 8   # state2 row sizes (engine/py/state2.py)
BOX_IDS = {16000120}


# ------------------------------------------------------------------ game tables
@functools.lru_cache(None)
def _tables():
    from nbpc import diversity as D
    named = lambda f: {r[next(iter(r))]: r for r in D._rows(f) if r[next(iter(r))]}
    rows = lambda f: [r for r in D._rows(f) if r[next(iter(r))]]
    return {"char": named("characters.csv"), "skill": named("skills.csv"), "plog": named("projectiles_logic.csv"),
            "pskin": named("projectiles_skin.csv"), "alog": named("area_effects_logic.csv"), "askin": named("area_effects_skin.csv"),
            "item": named("items.csv"), "rows": {6: rows("projectiles_skin.csv"), 16: rows("characters.csv"), 17: rows("area_effects_skin.csv"), 18: rows("items.csv")},
            "skill_rows": rows("skills.csv")}


def skill_name(did):
    """a SkillData's global data id (NbeResp.hyp_super_id) -> skills.csv row name"""
    r = _tables()["skill_rows"]; i = int(did) % 1000000
    return r[i][next(iter(r[i]))] if did and 0 <= i < len(r) else str(did)


# hypercharged super (--hyper): the skills.csv columns the game's own code reads while isOvercharged (host hyper.c)
OC_COLS = (("Projectiles", "OverchargedProjectiles"), ("AreaEffectObject", "OverchargedAreaEffectObject"),
           ("AreaEffectObject2", "OverchargedAreaEffectObject2"), ("SummonedCharacters", "OverchargedSummonedCharacters"),
           ("SpawnedItem", "OverchargedSpawnedItem"), ("ChargePushback", "OverchargedChargePushback"))


def hyper_skill(name):
    """the super a hypercharged brawler casts: (skills.csv row name, row): its OverchargedUltimateSkill (characters.csv; 7
    brawlers) or its UltimateSkill, then that row's OverchargedVersion if it has one, with its Overcharged* columns in
    place of the normal ones"""
    T = _tables(); ch = T["char"][name]; n = ch.get("OverchargedUltimateSkill") or ch.get("UltimateSkill", "")
    s = T["skill"].get(n, {})
    if s.get("OverchargedVersion") in T["skill"]: n = s["OverchargedVersion"]; s = T["skill"][n]
    s = dict(s)
    for k, ko in OC_COLS:
        if s.get(ko) and s[ko] != "0": s[k] = s[ko]   # an empty or 0 overcharged column keeps the normal value
    return n, s


def data_name(did):
    """global data id (6 projectiles_skin, 16 characters, 17 area_effects_skin, 18 items) -> row name"""
    t, i = divmod(int(did), 1000000); r = _tables()["rows"].get(t)
    if not r or not 0 <= i < len(r): return str(did)
    return r[i][next(iter(r[i]))]


@functools.lru_cache(None)
def _texts():
    from nbpc import diversity as D
    import csv
    p = os.path.join(os.path.dirname(D.ASSETS.rstrip("/")), "assets", "localization", "texts.csv")
    try:
        return {r[0]: r[1] for r in csv.reader(open(p, encoding="utf-8")) if len(r) > 1}
    except OSError:
        return {}


def display(name):
    t = _texts().get(_tables()["char"].get(name, {}).get("TID", ""), "")
    return t.title() if t else name


def is_trap(did):
    """an items data id -> True for a proximity trap: a TriggerAreaEffect set off by an enemy within TriggerRangeSubTiles"""
    r = _tables()["item"].get(data_name(did), {})
    return bool(r.get("TriggerAreaEffect")) and 0 < _num(r, "TriggerRangeSubTiles") <= TRAP_RANGE


def area_radius(did):
    """area_effects_skin data id -> table radius (units; obs_v5's lookup)"""
    from realgame import obs_v5 as O
    lut, na = O._area_lut(); i = int(did) - 16999999
    return int(round(float(lut[i, 0]) * 3000)) if 0 < i < na else 0


def _num(r, k):
    try: return float((r.get(k) or "0").split(";")[0] or 0)
    except ValueError: return 0.0


def _alog_row(T, nm):
    """an area name (area_effects_skin row, else an area_effects_logic row of that name) -> its area_effects_logic row, {}"""
    return T["alog"].get(T["askin"].get(nm, {}).get("Logic") or nm, {})


def _plog_row(T, nm):
    """a projectile name (projectiles_skin row, else a projectiles_logic row of that name) -> its projectiles_logic row, {}"""
    return T["plog"].get(T["pskin"].get(nm, {}).get("LogicProjectile") or nm, {})


@functools.lru_cache(None)
def _accessories():
    """accessories.csv rows by Name"""
    from nbpc import diversity as D
    return {r["Name"]: r for r in D._rows("accessories.csv") if r.get("Name")}


@functools.lru_cache(None)
def hyper_owner(name):
    """the brawler whose hypercharge card this one gets (hyper.c hyper_card_for): itself when a cards.csv MetaType 6 card
    targets it, else the carded brawler it is a form of (characters.csv Pet or its super's SummonedCharacters: Meg's mech,
    Kaze's GeishaTransformed), else None"""
    from realgame import env_v5
    T = _tables(); carded = env_v5.hyper_brawlers()   # the cards the audit equips (env_v5.with_hyper)
    if name in carded: return name
    for b in sorted(carded & set(T["char"])):
        c = T["char"][b]; sc = (T["skill"].get(c.get("UltimateSkill", ""), {}).get("SummonedCharacters") or "").split(";")
        if c.get("Pet") == name or name in sc: return b
    return None


def expected(name, hyper=False, attack=False):
    """the brawler's super from the tables -> dict(skill, type (BehaviorType), kind (finer group label), range (units),
    charge (bool), expect (effects that must be seen), notes). A brawler in START_FORM (Meg: the client spawns her in her
    mech) gets its start form's super, with a note. hyper: its hypercharged super (hyper_skill); expect adds
    hyper_cast (the host cast it while hypercharged, with this skill's data where characters.csv names an
    OverchargedUltimateSkill) and hyper (one of the projectiles / summons / areas / items only the hypercharged super has,
    `hyper_names`, when it has any); a brawler with no card (`hyper_owner` None) keeps its normal super, no_hyper=True. attack (--attack): its main attack (characters.csv WeaponSkill) in place of its super"""
    if name in START_FORM:
        out = expected(START_FORM[name], hyper, attack)
        out["notes"].append(f"spawns as {START_FORM[name]}: its {'attack' if attack else 'super'} is audited; the eject and the change back: charge_check")
        return out
    T = _tables(); ch = T["char"][name]; sk_name = ch.get("WeaponSkill" if attack else "UltimateSkill", ""); s = T["skill"].get(sk_name, {})
    if attack:   # its projectile's fused items (Tick's mines) pop past WATCH: watched until they do
        out = expected_skill(sk_name, s); fw = max([fuse_watch(T, p) for p in out["projectiles"]] or [(0, "")])
        if fw[0]: out.update(watch=fw[0]); out["notes"].append("the projectile leaves %s items that pop later: watched %d ticks" % (fw[1], fw[0]))
        return out
    if hyper and not hyper_owner(name):   # no hypercharge card (Wendy, Nori, the SuperNova forms): its normal super, class no_hyper
        out = expected_skill(sk_name, s); out["no_hyper"] = True
        out["notes"].append("no hypercharge card (cards.csv MetaType 6) for it or the brawler it is a form of: no hypercharge")
        return out
    if hyper:
        base = expected(name); sk_name, s = hyper_skill(name)
    out = expected_skill(sk_name, s); ex, notes = out["expect"], out["notes"]
    if not hyper:
        _second_action(T, s, out)
    if hyper:
        names = lambda i: set(i["projectiles"]) | set(i["summons"]) | set(i["areas"]) | set(i["items"])
        out["hyper_names"] = sorted(names(out) - names(base)); out["own_skill"] = bool(ch.get("OverchargedUltimateSkill"))
        ex.append("hyper_cast")
        if out["hyper_names"]: ex.append("hyper")
        else: notes.append("hypercharged super: no projectile / summon / area / item of its own (its difference is not visible here)")
    return out


def _second_action(T, s, out):
    """a super that hurts only after a second action (super round): the target walks out through an EdgeCrossing ring
    (`edge_walk`, Damian), a Blink recasts its BlinkReturn (`recast`, Gigi); either expects damage (module docstring)"""
    ex = out["expect"]
    if any(_alog_row(T, a).get("Type") == "EdgeCrossing" for a in out["areas"]):
        out.update(edge_walk=EDGE_WALK, watch=EDGE_WATCH)
        if "damage" not in ex: ex.append("damage")
        out["notes"].append("EdgeCrossing ring: the target walks out through its edge (bounce damage at the edge)")
    ret = T["skill"].get(s.get("SecondarySkill") or "", {})
    if out["type"] == "Blink" and ret.get("BehaviorType") == "BlinkReturn":
        hurts = _num(ret, "Damage") > 0 and any(_alog_row(T, a).get("Type") == "Damage"
                                                 for a in (ret.get("AreaEffectObject"), ret.get("AreaEffectObject2")) if a)
        out.update(recast=RECAST_T, watch=RECAST_WATCH)
        if hurts and "damage" not in ex: ex.append("damage")
        out["notes"].append("BlinkReturn: the super is fired again %d ticks after the fire (the return hits where she leaves)" % RECAST_T)


def expected_skill(sk_name, s):
    """a skills.csv row (name, row) -> expected()'s dict for that skill (a super's, or a gadget's own skill)"""
    T = _tables(); bt = s.get("BehaviorType") or "?"; ex = []; notes = []
    projs = [p for p in (s.get("Projectiles") or "").split(";") if p]
    pl = [_plog_row(T, p) for p in projs]
    ps = [T["pskin"].get(p, {}) for p in projs]
    areas = [a for a in (s.get("AreaEffectObject"), s.get("AreaEffectObject2")) if a]
    areas += [a for r in ps for a in (r.get("SpawnAreaEffectObject"), r.get("SpawnAreaEffectObject2")) if a]
    alog = [_alog_row(T, a) for a in areas]
    chain = [r.get(k) for r in alog for k in ("ChainAreaEffect", "ChainAreaEffect2", "ChainAreaEffect3") if r.get(k)]
    alog += [_alog_row(T, a) for a in chain]   # an area's follow-up area
    summons = [x for x in (s.get("SummonedCharacters") or "").split(";") if x] + [r["SpawnCharacter"] for r in pl if r.get("SpawnCharacter")]
    items = [x for x in [s.get("SpawnedItem")] + [r.get("SpawnItem") for r in ps] if x]
    charge = bt == "Charge"
    if charge or bt in ("Blink", "BlinkReturn", "BlinkToPlaceholder", "BlinkToProjectile", "FlyJump"): ex.append("move")
    turns = bt == "ChangeCharacter" or (charge and bool(s.get("SummonedCharacters")))   # Bonnie / Moe: the charge ends in the other form
    if turns: ex.append("change")
    if projs: ex.append("projectile")
    if turns: summons = []   # SummonedCharacters is the character it turns into, not a summon
    if summons: ex.append("summon")
    if areas: ex.append("area")
    if items: ex.append("item")
    leap_bombs = charge and bool(items)          # Piper: the damage is the bombs left at the start point, not on the target
    heals_only = any(_num(r, "HealOwnPercent") > 0 for r in pl)   # Poco: the skill Damage is the heal, enemies are not hit
    # a Blink's Damage is dealt only by a Damage area among its areas (Gigi: her arrival does none, the hypercharged one does;
    # her return hits where she leaves: gigi_check)
    blink_quiet = bt == "Blink" and not any(r.get("Type") == "Damage" for r in alog)
    if ((_num(s, "Damage") > 0 or any(_num(r, "Damage") > 0 and r.get("Type") not in NO_DAMAGE_AREAS for r in alog)) and not leap_bombs and not heals_only
            and not blink_quiet and bt not in ("ChangeCharacter", "ProjectileShield")): ex.append("damage")
    # an EdgeCrossing ring (Damian's arena) pushes only who crosses its edge: the target here stands still inside it
    # (charge_check checks the edge)
    if _num(s, "ChargePushback") > 0 or any(_num(r, "PushbackStrength") > 0 and r.get("Type") != "EdgeCrossing" for r in pl + alog):
        ex.append("push")
    if _num(s, "ChargePushback") < 0: ex.append("pull")   # El Primo hypercharged (OverchargedChargePushback -100): hit enemies pulled to the landing point
    elif any(_num(r, "PushbackStrength") < 0 for r in pl): ex.append("pull")   # Frank's Pull gadget (-150): the target ends nearer
    if any(r.get("Type") == "EdgeCrossing" for r in alog): notes.append("EdgeCrossing push: only at the arena edge, checked by charge_check")
    if (_num(s, "HealSelfOnActivationPower") > 0 or any(_num(r, "HealOwnPercent") > 0 for r in pl)
            or any(r.get("Type") in ("Heal", "Hot", "HealRegen", "HealAndDamage", "HotAndDot") for r in alog)): ex.append("heal")
    if bt in ("Shield", "Invisibility", "StatusEffect", "ProjectileShield", "MountUp", "Split", "Ww", "RecallWeapon"):
        notes.append(f"{bt}: its main effect is not visible here")
    kind = (f"Charge {s.get('ChargeType') or '?'}" if charge else
            "Attack: summon" if bt == "Attack" and summons else "Attack: area" if bt == "Attack" and areas and not projs else
            "Attack: item" if bt == "Attack" and items else "Attack: projectile" if bt == "Attack" else bt)
    cr = _num(s, "CastingRange") * 100
    ring = max((( _num(r, "InnerRadius") + _num(r, "Radius")) / 2 for r in alog
                if _num(r, "InnerRadius") > 0 and _num(r, "InnerRadiusDamagePercent") == 0), default=0.0)
    if cr <= 0 and not projs and alog and not charge:   # no aim range, the effect is an area at the brawler: the target stands inside it
        cr = max((_num(r, "Radius") for r in alog), default=0.0)
    # a BulletExplosion area at the brawler (Hank) spreads its children over 360 degrees from world angle 0 (spawnfix.c: no
    # parent projectile): the target stands on angle 0, not between two children
    east = not projs and any(r.get("Type") == "BulletExplosion" for r in alog)
    steer = bt in ("FlyJump", "Ww")   # the brawler moves under its player's control while the super runs: walk it to the target
    out = {"skill": sk_name, "type": bt, "kind": kind, "range": cr if cr > 0 else 2600.0, "charge": charge, "ring": ring, "east": east,
           "steer": steer, "cast": _num(s, "CastingTime"), "expect": ex,
           "post_hit": POST_HIT_SHIELD if bt == "ProjectileShield" else 0,
           "land": charge and s.get("ChargeType") == "16",   # Bonnie: she hits where she lands, aimed at the target (not past it)
           "throw": any(r.get("Indirect") == "true" for r in pl),   # --attack: a thrown attack lands at full range (env.c fire 1)
           # projectiles end on a PayloadTrack tile on this host (Bibi's ball never leaves one; the targets' shells hit 2 of 13
           # shooters standing on one, 6-10 of 13 elsewhere): Bibi's ball and the shots into Buster's shield need a corridor with
           # none up to past the target (`track_free`, phase())
           "track": bt == "ProjectileShield" or any(r.get("IsBouncing") == "true" and _num(r, "DamagesConstantlyTickDelay") > 0 for r in pl),
           "projectiles": projs, "summons": summons, "areas": areas, "items": items, "notes": notes}
    return out


def super_dist(inf, d):
    """fire 2's super_dist (a fraction of the super's range, `expected()` info inf) for a target d units away: a charge
    aims ~1 tile past the target (not a landing one, Bonnie), a ring super lands its ring on the target"""
    return min(1.0, (d + TILE if inf["charge"] and not inf.get("land") else d + inf.get("ring", 0)) / inf["range"])


# area types whose Damage column hits no one: WallSpawn (the walls' HP), StatusEffect (Max's / Sandy's speed boosts),
# ChargeSuper (Max's drink), EnragerOverchargeSuper (Edgar's hypercharged super: a reload / super charge buff for its owner,
# texts TID_ENRAGER_OVERCHARGE_DESC; its effect is compiled out of this libg)
NO_DAMAGE_AREAS = ("WallSpawn", "StatusEffect", "ChargeSuper", "EnragerOverchargeSuper")
HEAL_TYPES = ("Heal", "Hot", "HealRegen", "HealAndDamage", "HotAndDot")


MASKED = {"TntDude_Stun", "ShieldTank_Pull", "Beamer_Pierce", "InsectMan_Pierce", "Stalker_Lifesteal",
          "FishTank_Slow"}   # issue #46 NEXT rows with no effect seen
# -> not usable
GADGET_KINDS = ("dash", "charge", "area", "shot", "skill_area", "item", "summon", "heal_now", "super", "auto_aim", "repeat", "next",
                "status", "shield")
# next_attack_change SubTypes gadget.c's NEXT kind takes (next_classify): libg's own branches once the accessory is armed (7, 14,
# 15, 16, 21, 23, 24, 32), the hit fields the host applies (3, 10, 11, 29), the status on hit (33); 2 needs a CustomObject
# projectile or a range (CustomValue1)
NEXT_SUBTYPES = (2, 3, 7, 10, 11, 14, 15, 16, 21, 23, 24, 29, 32, 33)


def gadget_kind(a, masked=True):
    """accessories.csv row -> the host's gadget.c implementation that handles it (GADGET_KINDS), None = not usable
    (masked=False: the kind a MASKED row classifies as).
    Mirrors gadget.c's and gadget_self.c's classify functions (accessory Type, AreaEffect, the Skill's BehaviorType, CustomObject's
    table, the status / shield columns). The host's SELF kinds also need superfix's status store (on by default)."""
    T = _tables(); t = a.get("Type") or ""; num = lambda k: _num(a, k)
    if masked and a.get("Name") in MASKED: return None
    obj = (a.get("CustomObject") or "").split(";")[0]
    is_proj = obj in T["pskin"] or obj in T["plog"]
    st = int(num("SubType"))
    if t == "dash": return "dash" if num("CustomValue1") > 0 and num("CustomValue2") > 0 else None   # gadget.c DASH
    if charge_skill(a): return "charge"   # gadget.c CHARGE (issue #46 batch 4; published DASH)
    # AREA: the area at the brawler (Fang's sweep, Buster's heal too), Rosa's WallSpawn left out
    if (not t or (t == "spin_shoot" and not is_proj) or (t == "heal" and st == 6)) and a.get("AreaEffect"):
        return "area" if T["alog"].get(a["AreaEffect"], {}).get("Type") != "WallSpawn" else None
    if t in ("", "aim_with_gadget_collision") and a.get("Skill"):   # Type 76 (Rico) only bends the client's aim line: a SHOT
        sk = T["skill"].get(a["Skill"], {}); bt = sk.get("BehaviorType") or "Attack"   # an empty BehaviorType parses as Attack
        if bt == "Attack" and sk.get("Projectiles"): return "shot"
        if bt in ("Attack", "AimableArea") and not sk.get("Projectiles") and sk.get("AreaEffectObject"): return "skill_area"
        return None
    if not t:   # gadget_self.c ROW / SHIELD (no AreaEffect, no Skill here)
        if a.get("StatusEffectSelf"): return "status"
        return "shield" if num("ShieldPercent") > 0 and num("ShieldTicks") > 0 else None
    if t == "next_attack_change":
        return "next" if st in NEXT_SUBTYPES and (st != 2 or is_proj or num("CustomValue1") > 0) else None
    if a.get("Name") == "Sniper_HandGun" and is_proj and num("Range") > 0: return "auto_aim"   # gadget.c AUTO AIMER (#54 redo)
    if t in ("repeat_shot", "spin_shoot"):   # gadget.c REPEAT / SPIN (#54 redo): ActiveTicks // CustomValue1 shots of the CustomObject
        return "repeat" if is_proj and num("CustomValue1") > 0 and num("ActiveTicks") > 0 and a.get("Name") != "Sniper_HandGun" else None
    if t == "spawn" and obj in T["item"]: return "item"
    if t == "spawn" and obj in T["char"] and (st in (1, 2) or st == 5 and num("CustomValue1") > 0 and num("CustomValue2") > 0):
        return "summon"   # gadget.c SUMMON (issue #46 batch 3b)
    if t in ("heal_attached_and_self", "heal_damage_taken") and num("CustomValue1") > 0: return "heal_now"
    if t == "charge_ulti" and num("CustomValue1") > 0: return "super"
    if t == "ulti_change" and st == 1 and num("CustomValue5") > 0: return "super"   # gadget.c BUOY (Buzz)
    # gadget_self.c's status kinds: SPEED, DIVE, VOODOO, BOX, ALLY, CHARGE (buff 17), STAND (buff 21), SLEEP, VISION
    if t == "movement_speed" and a.get("StatusEffectSelf"): return "status"
    if t in ("dive", "voodoo_self_buff", "invisible", "vision") and num("ActiveTicks") > 0: return "status"
    if t == "give_status_effect" and a.get("StatusEffectAlly"): return "status"
    if t == "give_buff_to_self" and num("ActiveTicks") > 0 and ((num("CustomValue1") == 17 and num("CustomValue2") > 0) or num("CustomValue1") == 21):
        return "status"
    if t == "heal" and st == 1 and num("ActivationDelay") > 0: return "status"
    return None


def charge_skill(a):
    """gadget.c charge_skill: the skills.csv row of an empty-Type row's Skill, or of an activate_skill row's CustomObject, when its
    BehaviorType is Charge with a ChargeSpeed (else None)"""
    t = a.get("Type") or ""
    nm = a.get("Skill") if not t else (a.get("CustomObject") or "").split(";")[0] if t == "activate_skill" else ""
    sk = _tables()["skill"].get(nm or "", {})
    return sk if sk.get("BehaviorType") == "Charge" and _num(sk, "ChargeSpeed") > 0 else None


@functools.lru_cache(None)
def all_gadgets():
    """brawler -> [(cards.csv data id, accessories.csv row name, gadget_kind or None)] of its enabled gadget cards, in card
    order. Card ids count the named cards.csv rows, as env_v5.gadget_cards."""
    from nbpc import diversity as D
    acc = _accessories()
    out, k = {}, 0
    for r in D._rows("cards.csv"):
        if not r[next(iter(r))]: continue
        a = acc.get(r.get("Skill") or "")
        if r.get("MetaType") == "5" and r.get("Target") and (r.get("Disabled") or "").lower() != "true":
            out.setdefault(r["Target"], []).append((23 * 1000000 + k, a["Name"] if a else r.get("Skill"), gadget_kind(a) if a else None))
        k += 1
    return out


AUDIT_KINDS = ("dash", "charge", "area", "shot", "skill_area", "item", "summon", "heal_now", "auto_aim", "repeat", "next")   # "super"
# (R-T, Buzz): gadget_check's
NEXT_T1, NEXT_T2, NEXT_WATCH = 2, 30, 60   # next: ticks after the gadget of the first / second main attack, ticks watched
NEXT_DIST_F = (0.95, 0.8)   # next: target distance per attempt as a fraction of the main attack's range (lobs land at full range)
RECOIL_MIN = 150            # next SubType 15 (Janet's self knockback, CustomValue1 300): units she moves
NEXT_TEXT_SELF = {15: ("push",), 21: ("heal",), 24: ("heal",)}   # next SubTypes whose text push / heal is not on the target:
# Janet's push is her own recoil ("recoil"), Doug's and Pearl's heal is for allies (solo players here)


@functools.lru_cache(None)
def audit_gadgets(slot=0):
    """--gadget: brawler -> (card, accessories.csv row name, kind) of its slot-th gadget (0 = first) that the host implements
    with an effect this audit can see (AUDIT_KINDS)"""
    out = {}
    for b, gs in all_gadgets().items():
        ok = [g for g in gs if g[2] in AUDIT_KINDS]
        if slot < len(ok): out[b] = ok[slot]
    return out


def area_gadgets():
    """brawler -> (card, row name) of its first AREA gadget (gadget.c AREA)"""
    return {b: next((c, n) for c, n, k in gs if k == "area") for b, gs in all_gadgets().items() if any(k == "area" for _, _, k in gs)}


def thrown_harms(T, e):
    """a SHOT gadget's expected_skill() -> False when its projectiles are all thrown (Indirect) with Radius 0 (they hit nobody
    in flight) and none of its areas has a Damage: the skill's own Damage column then reaches no one (issue #55)"""
    pl = [T["plog"].get(T["pskin"].get(p, {}).get("Logic") or p, {}) for p in e["projectiles"]]
    if not pl or not all(r.get("Indirect") == "true" and _num(r, "Radius") == 0 for r in pl): return True
    al = [_alog_row(T, a) for a in e["areas"]]
    return any((_num(r, "Damage") > 0 and r.get("Type") != "Effect") or r.get("Type") in ("Dot", "HotAndDot") for r in al)   # an Effect
    # area (Max's SpeedyRewindArea, a marker) is outside the area apply's type mask: its Damage column hits no one


def fuse_watch(T, proj):
    """projectile name -> (ticks to watch from its spawn until the fused items its area leaves pop, item name), or (0, "")
    when it leaves none: its BulletExplosion area's BulletExplosionItem with a TriggerAreaEffect (Fang's KickerDudeMine,
    Tick's ClusterMine: superfix_items.c pops them). The flight (TriggerWithDelayMs) + the item's arming (Value ms) + its
    fuse (Value2 ms; started at once by an enemy within TriggerRangeSubTiles, the audit's target) at 50 ms a tick, + 20
    ticks for the pop's own delay and the step granularity."""
    sk = T["pskin"].get(proj, {}); pl = T["plog"].get(sk.get("LogicProjectile") or proj, {}); ar = sk.get("SpawnAreaEffectObject") or ""
    it = T["item"].get(_alog_row(T, ar).get("BulletExplosionItem") or "", {})
    if not it or not it.get("TriggerAreaEffect"): return 0, ""
    return int((_num(pl, "TriggerWithDelayMs") + _num(it, "Value") + _num(it, "Value2")) // 50) + 20, it.get("Name") or "?"


def _expected_gadget(name, slot=0):
    """--gadget: the brawler's audit_gadgets(slot) gadget -> the same dict as expected(). area: area always; damage, push,
    heal from the area's area_effects_logic row, range = its radius (the target stands inside it). shot / skill_area: the
    gadget's own skill as expected_skill() reads a super. item: an item. heal_now: a heal (the target hits the shooter
    first). auto_aim: the CustomObject projectile, damage, and a push when the projectile has PushbackStrength; range = the
    row's Range in tiles (the shot goes at the nearest enemy within it). repeat: the CustomObject projectile and damage (heal for
    a TargetFriends row: Barley's potion), range = the row's Range in tiles, else CustomValue4 (spin_shoot), else 600; a circling
    projectile with a ring (TravelType 8, TravelTypeVariable: Amber's flames) puts the target on the ring and watches its
    SteerLifeTime (on_ring: the retry keeps it there), a spiralling one (Bea's bees) watches the volley plus SteerLifeTime, and a
    projectile whose area leaves items (Fang's popcorn) watches until they pop (`fuse_watch`; issue #63); a spin_shoot row with
    CustomValue6 (Darryl) expects recharge, recharge_hit = CustomValue6 / 4000 of the full super per enemy hit. next: the
    shooter fires its main attack NEXT_T1 ticks after the gadget and again at NEXT_T2 (`follow`), with the target at NEXT_DIST_F
    of the main attack's range; expected per SubType from the first attack (`next_expect`)."""
    T = _tables(); card, acc, kind = audit_gadgets(slot)[name]
    a = _accessories()[acc]
    base = {"skill": acc, "type": "Gadget", "charge": False, "ring": 0.0, "east": False, "steer": False, "cast": 0.0, "card": card,
            "delay": _num(a, "ActivationDelay"), "projectiles": [], "summons": [], "areas": [], "items": [], "notes": [], "gadget_kind": kind}
    if kind == "area": return _gadget_area(T, base, a)
    if kind in ("shot", "skill_area"): return _gadget_skill(T, a, acc, card, kind)
    if kind == "next": return _gadget_next(T, base, a, name)
    if kind == "auto_aim":
        obj = a["CustomObject"].split(";")[0]; pl = _plog_row(T, obj)
        ex = ["projectile", "damage"] + (["push"] if _num(pl, "PushbackStrength") > 0 else [])
        return {**base, "kind": "Gadget: auto_aim", "range": _num(a, "Range") * TILE, "expect": ex, "projectiles": [obj]}
    if kind == "repeat": return _gadget_repeat(T, base, a)
    if kind == "summon": return summon_expect(T, base, a)
    if kind in ("dash", "charge"): return move_expect(T, base, a, kind)
    if kind == "item":
        return {**base, "kind": "Gadget: item", "range": GADGET_NEAR, "expect": ["item"], "items": [a["CustomObject"].split(";")[0]],
                "walk_in": True}   # a trap / tornado acts on an enemy that comes to it: the target walks to the shooter
    return {**base, "kind": "Gadget: heal_now", "range": GADGET_NEAR, "expect": ["heal"]}


GADGET_NEAR = 600.0   # units: the target distance for an item / heal_now gadget and a repeat row without a range


def _gadget_area(T, base, a):
    """kind "area": the area at the brawler; damage, push, heal from its area_effects_logic row, range = its radius"""
    area = a["AreaEffect"]; al = _alog_row(T, area)
    ex = ["area"]
    if _num(al, "Damage") > 0 and al.get("Type") == "Damage": ex.append("damage")
    if _num(al, "PushbackStrength") > 0: ex.append("push")
    if al.get("Type") in HEAL_TYPES: ex.append("heal")
    if al.get("Type") in ("StatusEffect", "Cleanse", "HpBasedStun"): base["notes"].append(f"{al['Type']}: its main effect is not visible here")
    return {**base, "kind": "Gadget: area " + (al.get("Type") or "?"), "range": _num(al, "Radius") or 1000.0, "expect": ex, "areas": [area]}


def _gadget_skill(T, a, acc, card, kind):
    """kinds "shot" / "skill_area": the gadget's own skill as expected_skill() reads a super (a thrown shot that lands on
    nothing that deals damage expects no damage; a shot's summon / item / rewind effects: shot_effects)"""
    e = expected_skill(a["Skill"], T["skill"].get(a["Skill"], {}))
    if kind == "shot" and "damage" in e["expect"] and not thrown_harms(T, e):   # Damian's wall, Wendy's grenade, Spike's cactus
        e = {**e, "expect": [x for x in e["expect"] if x != "damage"],
             "notes": e["notes"] + ["thrown, lands on nothing that deals damage: the skill's Damage is not expected"]}
    out = {**e, "skill": acc, "type": "Gadget", "kind": "Gadget: " + kind, "card": card, "delay": 0.0, "gadget_kind": kind}
    return shot_effects(T, out, a) if kind == "shot" else out


def _gadget_next(T, base, a, name):
    """kind "next": the main attacks NEXT_T1 and NEXT_T2 ticks after the gadget (follow), the target at NEXT_DIST_F of the
    main attack's range; expected per SubType from the first attack (next_expect)"""
    att = T["skill"].get(T["char"].get(name, {}).get("WeaponSkill", ""), {})
    ex, notes, nx = next_expect(a)
    return {**base, "kind": "Gadget: next SubType %d" % int(_num(a, "SubType")), "range": _num(att, "CastingRange") * 100 or 2000.0,
            "expect": ex, "notes": base["notes"] + notes, "next": nx, "follow": [NEXT_T1, NEXT_T2], "watch": NEXT_WATCH,
            "dist_f": NEXT_DIST_F, "dist_max": (CORR - 0.5) * TILE}


def _gadget_repeat(T, base, a):
    """kind "repeat": the CustomObject projectile and damage (heal for a TargetFriends row), range = Range tiles, else
    CustomValue4 (spin_shoot), else GADGET_NEAR; the watch for circling / spiralling / mine-leaving projectiles; Darryl's
    recharge"""
    obj = a["CustomObject"].split(";")[0]; fr = (a.get("TargetFriends") or "").lower() == "true"
    rng = _num(a, "Range") * TILE or (_num(a, "CustomValue4") if a.get("Type") == "spin_shoot" else 0) or GADGET_NEAR
    out = {**base, "kind": "Gadget: repeat " + a.get("Type", ""), "range": rng, "expect": ["projectile", "heal" if fr else "damage"],
           "projectiles": [obj]}
    pl = _plog_row(T, obj)
    shots = int(_num(a, "ActiveTicks") // max(1.0, _num(a, "CustomValue1")))
    if pl.get("TravelType") == "8" and _num(pl, "TravelTypeVariable") > 0:   # issue #63: Amber's flames orbit at that radius:
        # the target stands on the ring; watched until one of the |CustomValue3| flames has swept past it (hyper.c
        # circle_travel turns them at Speed u/s: 120 degrees of an 800 u ring at 560 u/s ~ 60 ticks) [?]
        out.update(range=_num(pl, "TravelTypeVariable"), dist_f=(1.0, 1.0), on_ring=True, watch=int(_num(pl, "SteerLifeTime")) or WATCH)
        out["notes"] = out["notes"] + ["not checked live: hits per pass (a flame hits again every %d ticks while it overlaps the "
                                       "target; how often it passes depends on hyper.c's guessed orbit speed)" % int(_num(pl, "DamagesConstantlyTickDelay"))]
    elif pl.get("TravelType") == "8":   # Bea's bees spiral out over SteerLifeTime ticks: watched for their flight
        out.update(watch=shots * int(_num(a, "CustomValue1")) + int(_num(pl, "SteerLifeTime")))
        out["notes"] = out["notes"] + ["not checked live: the damage ramp with distance (DamagePercentStart %d %% -> End %d %%)"
                                       % (int(_num(pl, "DamagePercentStart")), int(_num(pl, "DamagePercentEnd")))]
    else:   # Fang's kernels burst at TriggerWithDelayMs into mines that arm (item Value ms) then pop (Value2 ms)
        fw, it = fuse_watch(T, obj)
        if fw:
            out["watch"] = shots * int(_num(a, "CustomValue1")) + fw
            out["notes"] = out["notes"] + ["the projectile leaves %s items that pop later: watched %d ticks" % (it, out["watch"])]
    if a.get("Type") == "spin_shoot" and _num(a, "CustomValue6") > 0:   # Darryl: super charge per enemy hit (gadget.c)
        out["expect"] = out["expect"] + ["recharge"]; out["recharge_hit"] = _num(a, "CustomValue6") / 4000
        out["notes"] = out["notes"] + ["recharge: the super charge rises by CustomValue6 / 4000 (%g %%) of the full super per enemy hit"
                                       % (_num(a, "CustomValue6") / 40)]
    return out


LAND_NEAR = 450      # issue #64: a summon whose area acts on the shooter's team is thrown this far, so the shooter stands in it
HIDE_D, HIDE_T = 1800.0, 30   # SmokeScreen summon (Leon): the target this far away (outside the area: an invisible brawler is seen
                              # from ~1200 u, status_check), looked at HIDE_T ticks after the fire (the summon's area is up)
BOOST_PREP, BOOST_T = 30, 20  # ExtraSuperCharge summon (Bo): a plain attack BOOST_PREP ticks before the gadget (the charge per
                              # damage without the totem), a second one BOOST_T ticks after it, from inside the totem's area
BOOST_D = 800.0      # the target this far from Bo (at 1320 u his arrows missed it on the first try)
BOOST_MIN = 1.3      # the second attack's charge per damage at least this many times the first (the card: +50 %)
FLOAT_T = 30         # Levitation area (Starr Nova): the target shoots the shooter again this many ticks after the fire
                     # (the device lands and starts the levitation ~19 ticks after it)
BURST_CARD, BURST_AREA = "TrickshotDude_ShootAround", "TrickshotDudeAccessoryExplosion"   # Rico's card, its container's burst
BURST_LAND, BURST_WATCH = 900, 120   # Rico: the container lands this far out (the target, further, shoots it), ticks watched
REWIND_CARD = "Speedy_Rewind"   # gadget.c REWIND (CARD_REWIND): the bolt, and the rewind 3 s later (60 ticks + the area tick)
REWIND_HIT, REWIND_WATCH = 6, 70   # the target hits Max after the throw, the rewind heals that hit back
REWIND_AGAIN, REWIND_EARLY = 16, 10   # the reactivation (fire 3) this many ticks after the throw (the target's hit has landed);
                                      # Max must be back within REWIND_EARLY ticks of it, long before the 3 s (60 ticks) end
EDGE_WALK = (12, 70)   # ticks after the fire the target of an EdgeCrossing ring walks out: Damian lands ~9 ticks after the fire
                       # (~1400 u at ChargeSpeed 3000); the ring (TimeMs 5000) lasts 100; ~1100 u to its edge at 770 u/s is ~30
EDGE_WATCH = 80        # ... and the watch covers that walk
RECAST_T = 40          # ticks after the fire a Blink with a BlinkReturn recasts (Gigi: the 0.8 s charge-up lands her at ~17;
                       # her return window is 60 ticks after that, component Brawler_Daredevil Values; gigi_check recasts 20 after)
RECAST_WATCH = 70      # ... and the watch covers the return and its leave area (TimeMs 700)
REWIND_HEAL = 0.8   # at least this share of that hit healed back (regen adds, the hit sits inside the 3 s window)
PICKUP_HIT, REGEN_T = 2, 55   # a pick-up heal (Damian's microphone): the target hits the shooter PICKUP_HIT ticks after the
                              # fire; HP rises count only REGEN_T ticks from that hit (regen waits 3 s = 60 ticks after damage
                              # and then gives ~600 in one step, which a full-HP pick-up would be mistaken for)


SUM_PLACE_R = 400    # summon: SubType 1 / 2 summons stand this near the shooter (libg moves one off a blocked spot by itself)
SUM_PLACE_SLACK = 250   # SubType 5: within CustomValue2 +- this of the shooter (a spot pulled back off a wall is nearer;
                        # the spots are clear corridors, so a ring placed at the shooter, 0 u, fails)
SUM_BEAR_TOL = 45.0     # Ruffs (CustomValue4 arc): the sandbags' mean bearing from the shooter within this of the aim (SUM_ARC
                        # 35 degrees apart: the outer ones are 35 off it)
SUM_EXPIRE_SLACK = 12   # Tara: every shadow gone by CustomValue3 + this many ticks after the fire (the fire lands a step late)
SUM_HP_TOL = 0.02       # Ruffs: a sandbag's HP within 2 % of CustomValue4 % of the shooter's max HP
SUM_SPEED_MIN = 120     # u/s: Stu's booster (SpeedBoostAbsolute 200) makes him at least this much faster than his table Speed
SUM_SLOW_MIN = 150      # u/s: Bea's honey (SpeedReduceAbsolute 350) makes the target at least this much slower (status_check SLOW_MIN)
SUM_WALK = (6, 22)      # ticks after the fire between which the walker's speed is measured (the summon's area is up by then)
REVEAL_T = 10           # Grom: ticks after the fire at which the shooter must see the target in its bush
BLOCK_T = 10            # Penny: ticks after the fire at which the target shoots the shooter through the barrel
BURST_FROM, BURST_EVERY = 16, 8   # Rico: the target shoots the container from this tick on, this often (it has 2000 HP)


REACH_TOL, REACH_TOL_U = 0.2, 200   # dash / charge: the farthest the shooter got within 20 % (at least 200 u) of the distance
                                    # gadget.c gives it (a jump's landing is pulled back onto walkable ground)
STUN_WALK = (3, 11)  # Maisie: ticks after the fire between which the target walks to the shooter's start (the stun area spawns at
                     # the fire, a step late, and stuns for its CustomValue 10 ticks)
STUN_V = 200         # u/s: a stunned walker covers less (status_check STUN_MOVE: a free one walks ~720 u/s, ~600 measured)
RELOAD_PREP, RELOAD_T = 4, 6   # reload: the shooter fires one main attack RELOAD_PREP ticks before the gadget (one bar spent); the
                               # ammo must rise within RELOAD_T ticks after the fire (natural reload gives < 200 there)
RELOAD_MIN = 700     # ammo (1000 a bar) that the gadget must give back in that time
IMMUNE_T = 2         # Max: the target shoots her this many ticks after the fire (her dash lasts ~9 ticks)
HEAL_BY = 30         # Glowy: his heal counted up to this tick (the pre-damage hit lands ~26 ticks before the fire; regen
                     # starts 60 ticks after a hit)
DRAIN_D = 450.0      # Angelo: the target this far away, inside his take-off area (Radius 700)
DASH_HIT_D = 300.0   # Bonnie's Crash Test: the target this far along her 600 u dash


def move_expect(T, base, a, kind):
    """--gadget kinds "dash" / "charge" (gadget.c DASH and CHARGE): move, and reach: the farthest the shooter gets is within
    REACH_TOL of the distance gadget.c gives it (a dash row's CustomValue1; a charge skill's CastingRange x 100, or for a
    jump (ChargeType 11) without AlwaysCastAtMaxRange the aimed distance, super_dist of it). The areas the skill spawns
    (AreaEffectObject at take-off, AreaEffectObject2 at the landing with AreaEffect2AtEndOfCharge; a dash row's AreaEffect at the
    start) give damage / push (Damage, DamageDrain with Damage; PushbackStrength: the target stands where the jump lands, or
    within the take-off area, DRAIN_D), heal (a StatusEffect area whose Self status heals: counted up to HEAL_BY) and stun (a Stun
    area, Maisie: she dashes at right angles to the target, aim_off, which walks to her start STUN_WALK ticks and must stay
    under STUN_V u/s). Plus: reload (the skill's Reload flag, Shelly; dash SubType 3, Clancy: after one main attack, the ammo
    rises by RELOAD_MIN within RELOAD_T ticks), immune (an ActivationSelfStatusEffects status with ShieldPercent 100, Max: the
    target's shot IMMUNE_T ticks after the fire takes no HP, against the pre-damage shot as a baseline, as "float"; that
    baseline only shows the aim works on a standing shooter: a shot that misses her during the dash would also read 0); damage
    and push for dash SubType 1 (Bonnie's Crash Test: CustomValue4 / CustomValue3), the target DASH_HIT_D along her lane."""
    sk = charge_skill(a) if kind == "charge" else {}
    ex, notes = ["move", "reach"], []
    if kind == "dash":
        rng = _num(a, "CustomValue1"); reach = rng
        start, end = a.get("AreaEffect") or "", ""
    else:
        rng = _num(sk, "CastingRange") * 100
        aimed = sk.get("ChargeType") == "11" and (sk.get("AlwaysCastAtMaxRange") or "").lower() != "true"
        reach = "aim" if aimed else rng
        start = sk.get("AreaEffectObject") or ""
        end = sk.get("AreaEffectObject2") or "" if (sk.get("AreaEffect2AtEndOfCharge") or "").lower() == "true" else ""
        if sk.get("ChargeType") in ("11", "20"): notes.append("airborne (ChargeType %s): a straight path over walls [?]" % sk["ChargeType"])
    out = {**base, "kind": "Gadget: %s%s" % (kind, " ChargeType " + sk["ChargeType"] if sk else ""), "range": rng, "reach": reach,
           "areas": [x for x in (start, end) if x]}
    if out["areas"]: ex.append("area")
    for nm, where in ((start, "start"), (end, "end")):
        if not nm: continue
        al = _alog_row(T, nm); ty = al.get("Type") or ""
        if _num(al, "Damage") > 0 and ty in ("Damage", "DamageDrain") and "damage" not in ex: ex.append("damage")
        if _num(al, "PushbackStrength") > 0 and "push" not in ex: ex.append("push")
        if ty == "StatusEffect" and _num(_status_row(al.get("StatusEffectSelf")), "Healing") > 0: ex.append("heal"); out["heal_by"] = HEAL_BY
        if ty == "Stun": ex.append("stun"); out.update(aim_off=90.0, d_fix=DRAIN_D, walk="t", walk_win=STUN_WALK, stun=True)
        if where == "start" and ty != "Stun" and ("damage" in ex or "push" in ex): out["d_fix"] = DRAIN_D   # in the take-off area
        if ty == "DamageDrain": notes.append("not modelled: the drain's heal-back to the shooter (server code)")
    if kind == "dash" and int(_num(a, "SubType")) == 1:   # Bonnie's Crash Test (gadget.c DASH_HIT): the target stands in her lane
        if _num(a, "CustomValue4") > 0: ex.append("damage")
        if _num(a, "CustomValue3") > 0: ex.append("push")
        if "damage" in ex or "push" in ex: out["d_fix"] = DASH_HIT_D
    if "reload" in (sk.get("BooleanAttributes") or "").lower().split(";") or kind == "dash" and int(_num(a, "SubType")) == 3 and _num(a, "CustomValue3") > 0:
        ex.append("reload"); out.update(prep={"fire": 1, "wait": RELOAD_PREP})
    if any(_num(_status_row(x), "ShieldPercent") >= 100 for x in (sk.get("ActivationSelfStatusEffects") or "").split(";") if x):
        ex.append("immune"); out.update(post_hit=IMMUNE_T)
    return {**out, "expect": ex, "notes": base["notes"] + notes}


def move_measures(m, inf, names, t):
    """dash / charge: move_expect's measures (reach from the farthest move; stun from the target's walk; reload from the
    ammo in the first RELOAD_T ticks; heal up to HEAL_BY; immune from the target's shot after the fire)"""
    want = max(300.0, inf["range"] * m["super_dist"]) if inf["reach"] == "aim" else float(inf["reach"])   # gadget.c AIM_MIN 300
    m["reach_want"] = int(want); m["reach"] = abs(m["move"] - want) <= max(REACH_TOL_U, REACH_TOL * want)
    if inf.get("stun"):
        tr = m.get("walk_tr", [])
        m["stun_v"] = (sum(float(np.hypot(b[1] - a[1], b[2] - a[2])) for a, b in zip(tr, tr[1:])) * 20.0 / (tr[-1][0] - tr[0][0])
                       if len(tr) >= 2 and tr[-1][0] > tr[0][0] else None)
    if "reload" in inf["expect"]: m["reload_got"] = m.get("ammo_early", m["ammo0"]) - m["ammo0"]
    if inf.get("heal_by"): m["heal"] = m.get("hp_max_by", m["hp0"]) - m["hp0"]
    if "immune" in inf["expect"]: m["immune_hit"] = m.get("post_hit", -1)


def summon_expect(T, base, a):
    """--gadget kind "summon" (gadget.c SUMMON): the CustomObject summon(s) of the shooter's player, placed as the SubType says
    ("placed": CustomValue1 of them for SubType 5, else one; each within SUM_PLACE_R of the shooter, or CustomValue2 +-
    SUM_PLACE_SLACK for SubType 5, and for a CustomValue4 arc, Ruffs, their mean bearing within SUM_BEAR_TOL of the aim);
    the summon's area when it has one, and its effect, measured here:
      decay (HealthPromilleLostPerSecond: its HP drops); damage (an attacking summon, a damaging area: Janet's speaker, Leon's
      clone, Tara's shadows, Charlie's spiders); slow (an enemy StatusEffect area with a speed reduction, Bea's honey: the target
      walks to the shooter's spot inside it, SUM_WALK ticks, at least SUM_SLOW_MIN u/s under its table Speed); speed (a Self /
      Ally speed area, Stu's booster: the shooter walks towards the target inside it, at least SUM_SPEED_MIN over his table
      Speed); reveal (a Vision area, Grom's tower: the target stands in a bush 5-6 tiles away, status_check.bush_spot; the
      target is not visible to the shooter before the fire and is REVEAL_T ticks after, by state2's visible flag: the shooter
      is player 0, the local player, the only one env.c's bush hiding is for); block (UniqueProperty 8, Penny's
      barrel: the target shoots the shooter BLOCK_T ticks after the fire and the barrel loses HP); expire (CustomValue3, Tara:
      every shadow gone within CustomValue3 + SUM_EXPIRE_SLACK ticks); cover_hp (CustomValue4, Ruffs: each sandbag's HP is
      CustomValue4 % of the shooter's max HP, within SUM_HP_TOL)."""
    obj = a["CustomObject"].split(";")[0]; c = T["char"].get(obj, {}); st_ = int(_num(a, "SubType"))
    n = int(_num(a, "CustomValue1")) if st_ == 5 else 1; R = _num(a, "CustomValue2") if st_ == 5 else 0.0
    ar = c.get("AreaEffect") or ""; al = _alog_row(T, ar)
    ex = ["summon", "placed"]; notes = []
    out = {**base, "kind": "Gadget: summon SubType %d" % st_, "summons": [obj] * n, "sum_obj": obj, "sum_n": n,
           "place_r": R + SUM_PLACE_SLACK if st_ == 5 else SUM_PLACE_R, "place_min": max(0.0, R - SUM_PLACE_SLACK) if st_ == 5 else 0.0,
           "place_arc": st_ == 5 and _num(a, "CustomValue4") > 0, "range": _num(al, "Radius") or 1200.0}
    if ar: ex.append("area"); out["areas"] = [ar]
    if _num(c, "HealthPromilleLostPerSecond") > 0: ex.append("decay")
    ty = al.get("Type") or ""
    attacks = c.get("Type") in ("Minion_FindEnemies", "Minion_Mirage") and (_num(c, "AutoAttackDamage") > 0 or bool(c.get("WeaponSkill")))
    if attacks or (ty in ("Dot", "Damage") and _num(al, "Damage") > 0):
        ex.append("damage"); out["watch"] = 80
        if attacks: out["range"] = 1000.0   # the target within reach of a walking pet (a clone's AutoAttackRange 5 tiles)
    if ty == "StatusEffect" and _num(_status_row(al.get("StatusEffectEnemy")), "SpeedReduceAbsolute") > 0:
        ex.append("slow"); out.update(walk="t", walk_need=-SUM_SLOW_MIN, d_fix=min(_num(al, "Radius") - 150, DIST_MAX))
    if ty == "StatusEffect" and _num(_status_row(al.get("StatusEffectAlly") or al.get("StatusEffectSelf")), "SpeedBoostAbsolute") > 0:
        ex.append("speed"); out.update(walk="s", walk_need=SUM_SPEED_MIN, d_fix=min(_num(al, "Radius"), DIST_MAX))
    if ty == "Vision": ex.append("reveal"); out.update(bush=True, reveal_t=REVEAL_T)
    if c.get("UniqueProperty") == "8": ex.append("block"); out.update(post_hit=BLOCK_T)
    if st_ == 5 and _num(a, "CustomValue3") > 0:
        out["life"] = int(_num(a, "CustomValue3")); ex.append("expire"); out["watch"] = out["life"] + 2 * SUM_EXPIRE_SLACK
    if st_ == 5 and _num(a, "CustomValue4") > 0: out["cover_pct"] = _num(a, "CustomValue4"); ex.append("cover_hp")
    if c.get("Type") == "Minion_Mirage":
        notes.append("the clone is a summon in the observation (encode.c: not a brawler row), unlike the real client")
    return {**out, "expect": ex, "notes": base["notes"] + notes}


def shot_effects(T, out, a):
    """issue #64: what a SHOT gadget's summon / item / rewind does, as effects this audit measures:
      summon whose characters.csv HealthPromilleLostPerSecond > 0: decay (its HP drops during the watch, "slowly loses its
        health"); its AreaEffect SmokeScreen: hide (the shooter, standing in it, is not in the far target's observation HIDE_T
        ticks after the fire, but was before it); ExtraSuperCharge: boost (charge per damage of a main attack from inside the
        area >= BOOST_MIN x that of one before the gadget; both attacks aimed at full range, atk_sd: Bo's arrows land at
        the aimed distance); StatusEffect whose Ally status has Levitation: float (the
        target's second shot, FLOAT_T ticks after the fire, takes no HP: libg's hit test skips a levitating character; the
        device is thrown at right angles to the target, aim_off, so the target's shots do not destroy it first). These
        summons land LAND_NEAR from the shooter.
      item with a StatusEffectAlly that heals (Damian's microphone): heal, the shooter (hit before the fire) walks to it and
        picks it up after the target's hit (pickup: one step's HP rise within REGEN_T ticks of that hit, at least REWIND_HEAL
        x the hit).
      REWIND_CARD (Max): no pre-damage; move (back to the bolt) and heal (the target's hit after the throw, REWIND_HIT ticks in, healed back:
        HP after the rewind - the lowest HP after that hit, at least REWIND_HEAL x that hit), and reactivate (a second fire 3
        REWIND_AGAIN ticks after the throw; the move comes after it and within REWIND_EARLY ticks), watched REWIND_WATCH ticks."""
    ex, notes = list(out["expect"]), list(out["notes"])
    for sm in out["summons"]:
        c = T["char"].get(sm, {}); ar = c.get("AreaEffect") or ""
        al = _alog_row(T, ar)
        if _num(c, "HealthPromilleLostPerSecond") > 0 and "decay" not in ex: ex.append("decay")
        ty = al.get("Type")
        if ty == "SmokeScreen": ex.append("hide"); out.update(land=LAND_NEAR, hide_t=HIDE_T, d_fix=HIDE_D)
        elif ty == "ExtraSuperCharge":
            ex.append("boost"); out.update(land=LAND_NEAR, prep={"fire": 1, "wait": BOOST_PREP}, follow=[BOOST_T], boost=True, atk_sd=1.0,
                       d_fix=BOOST_D)
        elif ty == "StatusEffect" and "levitation" in (_status_row(al.get("StatusEffectAlly")).get("BooleanAttributes") or "").lower():
            ex.append("float"); out.update(land=LAND_NEAR, post_hit=FLOAT_T, float=True, aim_off=90.0)
    for it in out["items"]:
        se = _status_row(T["item"].get(it, {}).get("StatusEffectAlly"))
        if _num(se, "Healing") > 0:
            if "heal" not in ex: ex.append("heal")
            out.update(pickup=True, post_hit=PICKUP_HIT, watch=80)
            notes.append("heal: the shooter picks up its own %s (libg's pick-up scan does not leave the thrower out; the text says "
                         "\"teammate\": every player is solo here)" % it)
    if a.get("Name") == BURST_CARD:   # Rico: the container bursts into bouncing bullets once destroyed (libg; spawnfix.c BulletExplosion)
        al = T["alog"].get(BURST_AREA, {})
        ex.append("burst"); out.update(burst=(al.get("BulletExplosionBullet") or "?", int(_num(al, "CustomValue"))), land=BURST_LAND,
                                     shoot_box=True, watch=BURST_WATCH)
    if a.get("Name") == REWIND_CARD:
        ex = [x for x in ex if x != "damage"] + [x for x in ("move", "heal", "reactivate") if x not in ex]
        out.update(post_hit=REWIND_HIT, watch=REWIND_WATCH, rewind=True, again=REWIND_AGAIN)
    return {**out, "expect": ex, "notes": notes}


@functools.lru_cache(None)
def _status_rows():
    from nbpc import diversity as D
    return [r for r in D._rows("status_effects_logic.csv") if r[next(iter(r))]]


@functools.lru_cache(None)
def _status_named():
    return {r[next(iter(r))]: r for r in _status_rows()}


def _status_row(nm):
    """a status_effects_logic row by name ({} for none)"""
    return _status_named().get(nm or "", {})


TEXT_OBSERVABLE = ("damage", "push", "heal")     # text_effects names this audit measures (observed()): the rest is "not checked live"


@functools.lru_cache(None)
def _gadget_text():
    """(brawler, accessories row name) -> the card's description text (desc_audit.rows())"""
    from checks import desc_audit
    return {(r["brawler"], r["card"]): r["text"] for r in desc_audit.rows() if r["type"] == "gadget"}


def text_expectation(name, acc):
    """the card's description text -> (effects it names that observed() can measure, notes for the rest / the text itself)"""
    from checks import desc_audit
    text = _gadget_text().get((name, acc), ""); fx = desc_audit.text_effects(text)
    seen = [e for e in TEXT_OBSERVABLE if e in fx]
    rest = sorted(fx - set(TEXT_OBSERVABLE))
    notes = []
    if rest: notes.append("not checked live (text names): " + ", ".join(rest))
    if re.search(r"split|divid|in 2|in two", text.lower()): notes.append("not checked live (text names): split")
    if re.search(r"shield", text.lower()) and "shield" not in rest: notes.append("not checked live (text names): shield")
    if re.search(r"follow|homing|closest|seek", text.lower()): notes.append("not checked live (text names): homing")
    if seen: notes.append("text says: " + ", ".join(seen))
    return seen, notes


def expected_gadget(name, slot=0):
    """_expected_gadget (the data-derived effects) plus the damage / push / heal the card's description text names (text_expect);
    other text effects (slow, speed, invisible, split, homing, stun, ...) go to notes as "not checked live" """
    e = _expected_gadget(name, slot)
    seen, notes = text_expectation(name, e["skill"])
    skip = NEXT_TEXT_SELF.get(e["next"]["sub"], ()) if e.get("next") else ()
    if set(seen) & set(skip): notes.append("not checked live (text names, on the shooter or its allies): " + ", ".join(sorted(set(seen) & set(skip))))
    e["text_expect"] = [x for x in seen if x not in e["expect"] and x not in skip]
    e["expect"] = e["expect"] + e["text_expect"]
    e["notes"] = e["notes"] + notes
    return e


def next_expect(a):
    """next_attack_change row -> (expected effects, notes, what to look for): effects of the first main attack after the gadget,
    seen by this audit; "once": the second attack is the plain one again (the modifier was used up)"""
    st = int(_num(a, "SubType")); obj = (a.get("CustomObject") or "").split(";")[0]; T = _tables(); nx = {"sub": st}
    ex, notes = [], []
    if st == 2:
        if obj in T["pskin"] or obj in T["plog"]: ex += ["next_proj", "damage", "once"]; nx["proj"] = obj
        else: ex.append("damage"); notes.append("range +%d %%: not visible here" % _num(a, "CustomValue1"))
        if a.get("StatusEffectEnemy"): notes.append("status on hit %s: host log (NB_GAD_DBG / NB_SUPERFIX_DBG)" % a["StatusEffectEnemy"])
    elif st == 7: ex += ["damage", "push"]
    elif st == 14: ex += ["multi", "damage", "once"]; nx["n"] = int(_num(a, "CustomValue1"))
    elif st == 15: ex.append("recoil")
    elif st == 16: ex += ["pierce", "damage"]
    elif st == 21:
        ex.append("next_area"); nx["area"] = obj
        al = _alog_row(T, obj)
        if _num(al, "Damage") > 0 and al.get("Type") not in HEAL_TYPES: ex.append("damage")
    elif st == 24: ex.append("pass"); notes.append("heals allies (%s): not visible here (solo players)" % a.get("StatusEffectAlly"))
    elif st == 29: ex += ["damage", "heal"]
    else:   # 3 stun, 10 ammo, 11 sleep, 23 / 32 / 33 enemy statuses: the hit is seen here, the effect in the host log
        ex.append("damage")
        notes.append({3: "stun", 10: "ammo sink", 11: "sleep"}.get(st, "status %s" % a.get("StatusEffectEnemy")) + ": host log (NB_GAD_DBG / NB_SUPERFIX_DBG)")
    return ex, notes, nx


def next_seen(m, nx):
    """next: the measurements -> effects of the first attack (next_expect's labels). m["pj"]: own projectiles {id: (name, first
    tick, farthest distance from the shooter's start)}, m["ar"]: own areas {id: (name, first tick)}"""
    t2 = NEXT_T2 + 2   # a projectile first seen from here on belongs to the second attack (the fire lands one step later)
    p1 = [v for v in m.get("pj", {}).values() if v[1] < t2]; p2 = [v for v in m.get("pj", {}).values() if v[1] >= t2]
    a1 = [v[0] for v in m.get("ar", {}).values() if v[1] < t2]; a2 = [v[0] for v in m.get("ar", {}).values() if v[1] >= t2]
    o = []
    if nx.get("proj") and any(v[0] == nx["proj"] for v in p1): o.append("next_proj")
    if nx.get("n") and len(p1) >= nx["n"]: o.append("multi")
    if nx.get("area") and nx["area"] in a1: o.append("next_area")
    if nx["sub"] == 16 and any(v[2] > m.get("d", 0) + 300 for v in p1): o.append("pierce")   # past the target it hit
    if nx["sub"] == 15 and m.get("move", 0) >= RECOIL_MIN: o.append("recoil")
    if nx["sub"] == 24 and p1 and m.get("thp0", 0) - m.get("thp_t2", m.get("thp0", 0)) <= 0: o.append("pass")   # no hit on the enemy
    once = (p2 or a2) and (not nx.get("proj") or all(v[0] != nx["proj"] for v in p2)) and (not nx.get("n") or len(p2) < nx["n"])
    if once: o.append("once")
    return o


# ------------------------------------------------------------------ classification
def observed(m):
    """measurements -> the set of effects seen"""
    o = set()
    if m.get("damage", 0) > 0 and not m.get("foreign_near"): o.add("damage")
    if m.get("move", 0) >= MOVE_MIN or m.get("leaping"): o.add("move")
    if m.get("push", 0) >= PUSH_MIN: o.add("push")
    if m.get("pull", 0) >= PUSH_MIN: o.add("pull")
    if m.get("heal", 0) >= m.get("heal_min", HEAL_MIN): o.add("heal")
    if m.get("recharge_need", 0) > 0 and m.get("recharge", 0) >= m["recharge_need"]: o.add("recharge")
    if m.get("decay"): o.add("decay")   # issue #64 (shot_effects)
    for k in ("placed", "expire", "cover_hp", "block", "burst", "reach"):   # issue #46 batch 3b (summon_expect, Rico's burst), batch 4
        if m.get(k): o.add(k)
    if m.get("stun_v") is not None and m["stun_v"] <= STUN_V: o.add("stun")   # issue #46 batch 4 (move_expect)
    if m.get("reload_got", 0) >= RELOAD_MIN: o.add("reload")
    if m.get("pre_hit", 0) > 0 and m.get("immune_hit") == 0: o.add("immune")
    if m.get("walk_v") is not None and m.get("walk_need"):
        if m["walk_need"] < 0 and m["walk_v"] <= m["walk_v0"] + m["walk_need"]: o.add("slow")
        if m["walk_need"] > 0 and m["walk_v"] >= m["walk_v0"] + m["walk_need"]: o.add("speed")
    if m.get("rseen0") is False and m.get("rseen1"): o.add("reveal")
    if m.get("seen0") and m.get("seen1") is False: o.add("hide")
    if m.get("boost_base", 0) > 0 and m.get("boost_ratio", 0) >= BOOST_MIN: o.add("boost")
    if m.get("pre_hit", 0) > 0 and m.get("float_hit") == 0: o.add("float")
    if "again_n" in m and m["again_n"] <= m.get("move_n", -1) <= m["again_n"] + REWIND_EARLY: o.add("reactivate")
    for k, e in (("projectiles", "projectile"), ("summons", "summon"), ("areas", "area"), ("items", "item")):
        if m.get(k): o.add(e)
    if m.get("changed"): o.add("change")
    if m.get("hyper_cast"): o.add("hyper_cast")
    if m.get("hyper_seen"): o.add("hyper")
    o |= set(m.get("next_seen", ()))
    return o


def classify(m, expect, no_hyper=False):
    """(measurements, expected effects) -> (class, missing effects, effects seen); no_hyper (--hyper, a brawler with no
    hypercharge card): a fired super is no_hyper, not judged"""
    if m.get("crashed"): return "crash", [], set()
    if not m.get("spawned", True) or not m.get("consumed"): return "not_fired", [], set()
    if no_hyper: return "no_hyper", [], observed(m)
    ex = [e for e in expect if (e != "heal" or m.get("pre_damaged")) and (e != "boost" or not m.get("boost_capped"))]
    seen = observed(m); missing = [e for e in ex if e not in seen]
    if not ex: return "unverified", [], seen
    if not missing: return "works", [], seen
    return ("partial" if seen else "no_effect"), missing, seen


def describe(m, missing=()):
    """what was seen, short (the checklist line)"""
    if m.get("crashed"): return "host crashed with it as the only shooter"
    if not m.get("spawned", True): return "brawler not spawned (host rejected it)"
    if not m.get("filled", True): return "super could not be filled (super max %s)" % m.get("super_max")
    if not m.get("consumed"): return "attack ammo not used" if m.get("attack") else "super charge not consumed"
    p = []
    if m.get("damage", 0) > 0: p.append("%d damage%s" % (m["damage"], " (foreign summon near: not counted)" if m.get("foreign_near") else ""))
    if m.get("move", 0) >= MOVE_MIN or m.get("leaping"): p.append("moved %d u%s" % (m.get("move", 0), " (leap)" if m.get("leaping") else ""))
    if m.get("pull", 0) >= PUSH_MIN: p.append("target pulled %d u nearer" % m["pull"])
    elif m.get("push", 0) >= PUSH_MIN: p.append("target pushed %d u" % m["push"])
    if m.get("heal", 0) >= HEAL_MIN: p.append("healed %d" % m["heal"])
    if m.get("recharge", 0) > 0: p.append("super charge +%d" % m["recharge"])
    if "decay" in m: p.append("summon HP %s" % ("dropping (%d -> %d)" % tuple(m["decay_hp"]) if m["decay"] else "not dropping"))
    if "seen1" in m: p.append("seen by the far target before / after: %s / %s" % (m.get("seen0"), m["seen1"]))
    if "placed_n" in m: p.append("%d summon(s) placed, %d..%d u from the shooter%s" % (m["placed_n"], m["placed_near"], m["placed_far"],
                                 ", %+d deg off the aim" % m["placed_bear"] if "placed_bear" in m else ""))
    if "expire_last" in m: p.append("last summon seen at tick %s" % m["expire_last"])
    if "cover_hps" in m: p.append("summon HP %s (want %d)" % (m["cover_hps"], m["cover_want"]))
    if "walk_v" in m: p.append("walker %s u/s (table %d)" % ("%.0f" % m["walk_v"] if m["walk_v"] is not None else "?", m["walk_v0"]))
    if "rseen1" in m: p.append("the bushed target seen by the shooter before / after: %s / %s" % (m.get("rseen0"), m["rseen1"]))
    if "block_hp" in m: p.append("barrel HP %d -> %d" % tuple(m["block_hp"]))
    if "burst_n" in m: p.append("%d burst bullets" % m["burst_n"])
    if "reach_want" in m: p.append("farthest %d u (want %d)" % (m.get("move", 0), m["reach_want"]))
    if "stun_v" in m: p.append("target walked %s u/s (stun: <= %d)" % ("%.0f" % m["stun_v"] if m["stun_v"] is not None else "?", STUN_V))
    if "reload_got" in m: p.append("ammo +%d in %d ticks" % (m["reload_got"], RELOAD_T))
    if "immune_hit" in m: p.append("target's hit before / during the dash: -%d / -%d HP" % (m.get("pre_hit", 0), m["immune_hit"]))
    if "boost_ratio" in m: p.append("charge per damage %.3f -> %.3f (x%.2f)" % (m.get("boost_base", 0), m.get("boost_fol", 0), m["boost_ratio"]))
    if "float_hit" in m: p.append("target's hit before / after: -%d / -%d HP" % (m.get("pre_hit", 0), m["float_hit"]))
    if "again_n" in m: p.append("reactivated at tick %d, moved at tick %s" % (m["again_n"], m.get("move_n", "never")))
    cnt = lambda xs: ", ".join("%s x%d" % (k, v) if v > 1 else k for k, v in collections.Counter(xs).items())
    if m.get("projectiles"): p.append("projectiles: " + cnt(m["projectiles"]))
    if m.get("summons"): p.append("summons: " + cnt(m["summons"]))
    if m.get("areas"): p.append("areas: " + cnt("%s r%d" % (a["name"], a["radius"]) for a in m["areas"]))
    if m.get("items"): p.append("items: " + cnt(m["items"]))
    if m.get("changed"): p.append("character changed")
    if "next_seen" in m:
        p.append("next attack: %s; second attack: %s" % (", ".join(e for e in m["next_seen"] if e != "once") or "plain",
                                                         "plain" if "once" in m["next_seen"] else "modified or none"))
    if "hyper_on" in m:
        p.append(("hypercharged super cast (%s)" % m.get("hyper_skill", "?")) if m.get("hyper_cast") else
                 "hypercharge %s, super cast %s" % ("on" if m["hyper_on"] else "OFF", m.get("hyper_skill") or "not hypercharged"))
    s = "; ".join(p) if p else "nothing seen"
    if missing: s += "; missing: " + ", ".join(missing)
    if "heal" in m.get("expect", []) and not m.get("pre_damaged"): s += "; heal not testable (pre-damage missed)"
    if m.get("boost_capped") and "boost" not in observed(m): s += "; boost not testable (super charge full)"
    return s


def best(attempts):
    return min(attempts, key=lambda a: CLASSES.index(a["class"]))


def burst_measures(m, inf):
    """Rico's burst: the container's bullets (inf["burst"]: the explosion's bullet name, its count) among the shooter's new
    projectiles (m["projectiles"]: id -> name)"""
    m["burst_n"] = sum(1 for v in m["projectiles"].values() if v == inf["burst"][0]); m["burst"] = m["burst_n"] >= inf["burst"][1]


def summon_measures(m, inf, n_end, names, t):
    """issue #46 batch 3b: summon_expect's measures from the watch's records (m["sum"]: summon id -> [name, first x, first y,
    first HP, last HP, first tick, last tick]; m["walk_tr"]: the walker's (tick, x, y))"""
    ss = [v for v in m.get("sum", {}).values() if v[0] == inf["sum_obj"]]
    d = [float(np.hypot(v[1] - m["x0"], v[2] - m["y0"])) for v in ss]
    m["placed_n"] = len(ss); m["placed_far"] = int(max(d, default=0)); m["placed_near"] = int(min(d, default=0))
    m["placed"] = len(ss) >= inf["sum_n"] and m["placed_far"] <= inf["place_r"] and m["placed_near"] >= inf.get("place_min", 0.0)
    if inf.get("place_arc") and ss:   # Ruffs: the arc points along the aim (m["aim"]: the fire's aim, the phase's geo)
        b = np.degrees(np.arctan2(sum(v[2] - m["y0"] for v in ss), sum(v[1] - m["x0"] for v in ss)))
        m["placed_bear"] = int(round((b - m.get("aim", 0.0) + 180.0) % 360.0 - 180.0))
        m["placed"] = m["placed"] and abs(m["placed_bear"]) <= SUM_BEAR_TOL
    if inf.get("life"):
        m["expire_last"] = max((v[6] for v in ss), default=None)
        m["expire"] = bool(ss) and n_end >= inf["life"] + SUM_EXPIRE_SLACK and m["expire_last"] <= inf["life"] + SUM_EXPIRE_SLACK
    if inf.get("cover_pct"):
        m["cover_want"] = int(round(m["max_hp"] * inf["cover_pct"] / 100)); m["cover_hps"] = [v[3] for v in ss]
        m["cover_hp"] = len(ss) >= inf["sum_n"] and all(abs(h - m["cover_want"]) <= SUM_HP_TOL * m["cover_want"] for h in m["cover_hps"])
    if "block" in inf["expect"] and ss:
        b = max(ss, key=lambda v: v[3]); m["block_hp"] = [b[3], b[4]]; m["block"] = b[4] < b[3] and m.get("post_hit") is not None
    if inf.get("walk"):
        nm = (names[m["s"]] if inf["walk"] == "s" else names[t]) if names else FILLER
        m["walk_v0"] = int(_num(_tables()["char"].get(nm, {}), "Speed")); m["walk_need"] = inf["walk_need"]
        tr = m.get("walk_tr", [])
        m["walk_v"] = (sum(float(np.hypot(b[1] - a[1], b[2] - a[2])) for a, b in zip(tr, tr[1:])) * 20.0 / (tr[-1][0] - tr[0][0])
                       if len(tr) >= 2 and tr[-1][0] > tr[0][0] else None)


# ------------------------------------------------------------------ map spots
@functools.lru_cache(None)
def _map_ref(location):
    """D.map_reference(location), read once (maps.csv is large): (tile data ids, raw rows)"""
    from nbpc import diversity as D
    return D.map_reference(location)


SPOT_CLEAR = 2   # find_spots: a spot's tile has no blocking tile within this many tiles (a 5 x 5 square)


def _box_any(S, r0, r1, c0, c1):
    """per cell: any blocked tile in rows r0..r1, columns c0..c1 (inclusive index arrays) of the summed-area table S"""
    return (S[r1 + 1, c1 + 1] - S[r0, c1 + 1] - S[r1 + 1, c0] + S[r0, c0]) > 0


def _clear_cells(b, H, W, o):
    """find_spots' candidates on the padded blocked mask b (map cell (cx, cy) at b[cy + o, cx + o]): [(cx, cy, [(dx, dy) with a
    clear 3-tile-wide corridor CORR tiles long])] in row-major order, only cells with SPOT_CLEAR tiles free around them and
    at least two such corridors"""
    S = np.zeros((b.shape[0] + 1, b.shape[1] + 1), np.int64); S[1:, 1:] = b.cumsum(0).cumsum(1)
    y, x = np.mgrid[0:H, 0:W]; y = y + o; x = x + o; c = SPOT_CLEAR
    free = ~_box_any(S, y - c, y + c, x - c, x + c)
    dirs = ((1, 0), (0, 1), (-1, 0), (0, -1))
    ok = []
    for dx, dy in dirs:   # the corridor: CORR tiles along (dx, dy) from the spot, one tile to each side of it
        r0, r1 = np.minimum(y, y + dy * CORR) - (dx != 0), np.maximum(y, y + dy * CORR) + (dx != 0)
        c0, c1 = np.minimum(x, x + dx * CORR) - (dy != 0), np.maximum(x, x + dx * CORR) + (dy != 0)
        ok.append(free & ~_box_any(S, r0, r1, c0, c1))
    ok = np.stack(ok)
    cand = []
    for cy, cx in zip(*np.nonzero(free & (ok.sum(0) >= 2))):
        cand.append((int(cx), int(cy), [d for d, k in zip(dirs, ok[:, cy, cx]) if k]))
    return cand


def find_spots(location=MAP, n=10, seed=0, tries=400):
    """clear spots on the location's map: [(x, y world units of the shooter, [unit direction vectors with a clear corridor])],
    >= SPACING tiles apart; the A / B halves (first / second n/2) sorted by x so the two phases are far apart"""
    from nbpc import diversity as D
    ids, rows = _map_ref(location); H, W = len(rows), len(rows[0])
    blk = {i for _, (i, r) in D.table("tiles.csv").items() if r.get("BlocksMovement") == "true" or r.get("BlocksProjectiles") == "true"}
    raw = np.array([list(r) for r in rows])
    b = np.isin(ids, list(blk)).reshape(H, W) | np.char.isdigit(raw)   # digits: spawn points and power-cube boxes
    b = np.pad(b, CORR + 2, constant_values=True); o = CORR + 2
    cand = _clear_cells(b, H, W, o)
    rng, top = np.random.default_rng(seed), []
    for t in range(tries):
        order = cand if t == 0 else [cand[i] for i in rng.permutation(len(cand))]
        got = []
        for c in order:
            if all(max(abs(c[0] - g[0]), abs(c[1] - g[1])) >= SPACING for g in got): got.append(c)
            if len(got) == n: break
        if len(got) > len(top): top = got
        if len(top) == n: break
    top = sorted(top, key=lambda c: (c[0], c[1]))
    return [((c[0] + 0.5) * TILE, (c[1] + 0.5) * TILE, c[2]) for c in top]


TRACK_TILE = "PayloadTrack"   # tiles.csv row that ends projectiles on this host (Survival651 has a loop of it)


@functools.lru_cache(None)
def _track_map(location=MAP):
    from nbpc import diversity as D
    ids, rows = _map_ref(location); H, W = len(rows), len(rows[0])
    tid = D.table("tiles.csv")[TRACK_TILE][0]
    return (np.asarray(ids) == tid).reshape(H, W)


def track_free(x, y, dx, dy, location=MAP):
    """tiles from the shooter's tile (x, y world units) along (dx, dy) before the first PayloadTrack tile on that line (0: the
    shooter stands on one), at most CORR + 2"""
    trk = _track_map(location); H, W = trk.shape; cx, cy = int(x // TILE), int(y // TILE); k = 0
    while k <= CORR + 1 and 0 <= cx + dx * k < W and 0 <= cy + dy * k < H and not trk[cy + dy * k, cx + dx * k]: k += 1
    return k


def track_spots(spots, d):
    """{spot index: [directions]} with no PayloadTrack on the line from the shooter to 2 tiles past a target d units away
    (expected()'s `track`)"""
    need = int(np.ceil(d / TILE)) + 2
    out = {}
    for i, (x, y, dirs) in enumerate(spots):
        ok = [dv for dv in dirs if track_free(x, y, dv[0], dv[1]) >= need]
        if ok: out[i] = ok
    return out


# ------------------------------------------------------------------ live
def parse_state(buf):
    a = np.frombuffer(buf, "<i4")
    if len(a) < HDR or a[0] != 0x4E423253: return None
    npl, nch, npj, nit = (int(x) for x in a[3:7]); k = HDR
    pl = a[k:k + npl * P2].reshape(npl, P2); k += npl * P2
    ch = a[k:k + nch * C2].reshape(nch, C2); k += nch * C2
    pj = a[k:k + npj * J2].reshape(npj, J2); k += npj * J2
    it = a[k:k + nit * I2].reshape(nit, I2)
    return {"tick": int(a[2]), "pl": pl, "ch": ch, "pj": pj, "it": it}


def brawler_ids(st):
    return {int(p[0]): (int(p[3]) if int(p[3]) not in (0, NIL) else int(p[2])) for p in st["pl"]}


# fire codes of an action (env.c): the main attack, the super, the gadget, the hypercharge
FIRE_ATTACK, FIRE_SUPER, FIRE_GADGET, FIRE_HYPER = 1, 2, 3, 4
IDLE_ACT = (-1, 0, 0.0, 0.0)   # (joystick direction, -1 = none; fire code, 0 = none; aim degrees; super_dist)
SETTLE_STEPS, PRE_HIT_STEPS = 4, 12   # steps after the setup, and after the pre-damage shot (it lands within 12 steps)
WALK_STOP = 150      # units: a walker (steered shooter, walk-in target) stops this near its goal
REACH_NEAR = 50      # units: a pick-up / trap walker is at its item within this
FOREIGN_R = 2000     # units: someone else's summon this near the shooter or the target marks the pair foreign_near
TICK_MS = 50         # ms per tick (20 ticks/s)
CAST_SLACK_MS = 100  # a steered super walks once its CastingTime and this much more are over (moves sent while it casts are dropped)
RECHARGE_SLACK = 0.9   # Darryl's recharge: at least this share of one enemy hit's charge


def _walk(dy, dx):
    """a walk action towards (dx, dy): one of 16 joystick directions (22.5 degrees each, 0 = east)"""
    return (int(round(np.degrees(np.arctan2(dy, dx)) / 22.5)) % 16, 0, 0.0, 0.0)


def boost_measures(m):
    """issue #64 boost rows (Bo's totem): the main attack's charge per damage before the gadget (prep) and after it (the
    follow, up to the last step below a full super: a shooter that was a target in an earlier phase starts with the charge
    its pre-damage shot gave), their ratio, and boost_capped when the super was full before any follow damage"""
    m["boost_base"] = m.get("prep_charge", 0) / max(1, m.get("prep_dd", 0)) if m.get("prep_dd", 0) > 0 else 0.0
    sc, dd = m.pop("fol_last", None) or (m["sc_max"], m.get("dd", 0))
    fdd = dd - m.get("fol_dd0", 0); m["fol_dd"] = fdd
    m["boost_fol"] = (sc - m.get("fol_sc0", sc)) / fdd if fdd > 0 else 0.0
    m["boost_ratio"] = m["boost_fol"] / m["boost_base"] if m["boost_base"] > 0 else 0.0
    m["boost_capped"] = fdd <= 0 and m["sc_max"] >= m["super_max"]   # full before any follow damage: not testable


class Job:
    def __init__(self, name, attempt=0, solo=False):
        self.name, self.attempt, self.solo, self.requeues = name, attempt, solo, 0


class Auditor:
    def __init__(self, names, n=1, retry=True, log_dir=None, seed=0, host_args=(), verbose=True, hyper=False, gadget=False, slot=0, attack=False):
        from nbpc import diversity as D
        self.D = D; self.hyper = hyper; self.gadget = gadget; self.attack = attack; self.retry = retry; self.verbose = verbose
        self.info = {b: expected_gadget(b, slot) if gadget else expected(b, hyper, attack) for b in names}
        self.results = {b: [] for b in names}; self.lock = threading.Lock(); self.inflight = 0
        self.queue = collections.deque(Job(b) for b in names); self.seed = 93000000 + seed
        self.spots = find_spots(MAP)
        if len(self.spots) < 2: raise RuntimeError(f"{MAP}: no clear spots")
        self.npair = min(5, len(self.spots) // 2)
        self.log_dir = log_dir or os.path.join(os.environ.get("SIM_WORK", "work"), "super_audit_logs")
        self.n, self.host_args, self.t0 = n, list(host_args), time.time(); self.timing = []

    def log(self, *a):
        if self.verbose: print("[%5.0f s]" % (time.time() - self.t0), *a, flush=True)

    # one attempt's record + the follow-up job
    def record(self, job, m):
        inf = self.info[job.name]; m["expect"] = inf["expect"]
        cls, miss, seen = classify(m, inf["expect"], inf.get("no_hyper", False))
        a = {"attempt": job.attempt, "solo": job.solo, "class": cls, "missing": miss, "seen": sorted(seen), "what": describe(m, miss), "m": m}
        with self.lock:
            self.results[job.name].append(a)
            if self.retry and job.attempt == 0 and cls not in ("works", "unverified", "no_hyper", "crash"):
                self.queue.append(Job(job.name, 1, solo=job.solo))
        self.log("%-22s try %d %-10s %s" % (job.name, job.attempt, cls, a["what"]))

    def take(self):
        with self.lock:
            if not self.queue: return None
            if self.queue[0].solo: jobs = [self.queue.popleft()]
            else:
                jobs = []
                for j in list(self.queue):
                    if not j.solo and j.name not in {x.name for x in jobs}: jobs.append(j); self.queue.remove(j)
                    if len(jobs) == 2 * self.npair: break
            self.inflight += 1
            return jobs

    def done(self):
        with self.lock: self.inflight -= 1

    def worker(self, idx):
        from nbpc.instance import Instance, InstanceDead
        inst = Instance(idx, tag=f"sa{os.getpid()}", log_dir=self.log_dir, bell=True, extra_args=self.host_args)
        def boot():   # 1800 s: a loaded machine (other hosts on the same cores) boots well past 300 s
            t = time.time(); inst.start(); inst.wait_ready(timeout=1800); self.log(f"instance {idx} ready in {time.time() - t:.0f} s")
        try:
            boot()
            while True:
                jobs = self.take()
                if jobs is None:
                    with self.lock: idle = self.inflight == 0 and not self.queue
                    if idle: return
                    time.sleep(0.5); continue
                try:
                    t = time.time(); self.battle(inst, jobs); self.timing.append((len(jobs), time.time() - t))
                except InstanceDead as e:
                    self.log(f"instance {idx} died: {str(e)[:160]}")
                    self.crashed(jobs)
                    try: inst.close()
                    except Exception: pass
                    boot()
                finally:
                    self.done()
        finally:
            inst.close()

    def crashed(self, jobs):
        """the running phase's shooters (self.cur) go one at a time; a solo crash is final; unrun jobs requeue"""
        undone = [j for j in jobs if not getattr(j, "_done", False)]
        cur = list(getattr(threading.current_thread(), "phase_jobs", ())) or undone   # outside a phase: all suspects
        final = []
        with self.lock:
            for j in undone:
                if j not in cur: self.queue.appendleft(Job(j.name, j.attempt, j.solo))
                elif j.solo: final.append(j)
                else: self.queue.appendleft(Job(j.name, j.attempt, solo=True))
        for j in final: self.record(j, {"crashed": True})

    def battle(self, inst, jobs):
        from nbpc import proto as P
        jobs = sorted(jobs, key=lambda j: not self.info[j.name].get("bush"))   # Grom's tower: env.c hides bushed enemies only from
        th = threading.current_thread(); th.phase_jobs = list(jobs)   # the local player (index 0), so a "bush" row shoots first
        A = jobs[:self.npair]; B = jobs[self.npair:2 * self.npair]
        names = [j.name for j in A] + [FILLER] * (self.npair - len(A)) + [j.name for j in B]
        names += [FILLER] * (10 - len(names)); th.names = names
        self.seed += 1
        div = self.D.make_div(location=MAP, chr=names)
        if self.hyper: div["hyper"] = list(range(10))   # every player's hypercharge card (only the shooters activate)
        if self.gadget: div["gadget"] = [self.info[x]["card"] if x in self.info else 0 for x in names]   # fillers: none
        inst.reset(self.seed, gas=0, flags=P.F_STATE, native_mask=0, obs_mask=0, div=div)
        info = inst.battle_info(); got = info["chr"][:10] if info else None
        want = [self.D.cid(x) for x in names]
        inst.step(ticks=10, flags=0, native_mask=0)
        th.phase_jobs = []
        pairs = [(A, list(range(len(A))), [i + 5 for i in range(len(A))], self.spots[:self.npair]),
                 (B, [i + 5 for i in range(len(B))], list(range(len(B))), self.spots[self.npair:2 * self.npair])]
        for js, sh, tg, spots in pairs:
            if not js: continue
            run = []
            for j, s, t in zip(js, sh, tg):
                if got is not None and got[s] != want[s]: j._done = True; self.record(j, {"spawned": False}); continue
                if not inst.resp.pl[s].alive or inst.resp.pl[s].hp <= 0:   # killed as an earlier phase's target: again later
                    with self.lock: self.queue.appendleft(Job(j.name, j.attempt, j.solo))
                    j._done = True; continue
                run.append((j, s, t))
            if run:
                th.phase_jobs = [r[0] for r in run]
                for (j, m) in self.phase(inst, run, spots):
                    j._done = True; self.record(j, m)
                th.phase_jobs = []

    def phase(self, inst, run, spots):
        """one phase: run = [(job, shooter index, target index)] on spots -> [(job, measurements)]. Steps: place the pairs
        (`_place`), pre-damage (`_pre_damage`), prepare the fire (`_ready`: a gadget row's prep, the super fill, the
        hypercharge), the first measurements (`_start`), the fire, the watch (`_watch`), the results (`_finish`)"""
        from nbpc import proto as P
        geo, pos = self._place(run, spots)
        allp = list(range(10)); idle = {i: IDLE_ACT for i in allp}
        stp = lambda acts=None, ticks=STEP: inst.step(actions=acts or idle, ticks=ticks, flags=P.F_STATE, native_mask=0)
        inst.setup(positions=pos, ai_off=allp, unprotect=allp)
        self._pre_damage(stp, idle, run, geo)
        sh = [s for _, s, _ in run]
        r, gu0, prep_m, hy0 = self._ready(inst, stp, idle, run, geo, sh)
        st = parse_state(inst.state_bytes())
        if st is None: raise RuntimeError("no state2 dump in the response (host without F_STATE?)")
        ids0 = set(st["pj"][:, 0].tolist()) | set(st["it"][:, 0].tolist()) | set(st["ch"][:, 0].tolist())
        bid0 = brawler_ids(st)
        M = self._start(inst, idle, run, geo, r, st, bid0, prep_m)
        acts = dict(idle)
        fire = FIRE_ATTACK if self.attack else FIRE_GADGET if self.gadget else FIRE_SUPER
        for j, s, t in run:   # aim_off (issue #64, Starr Nova): the gadget thrown off the line to the target
            acts[s] = (-1, fire, (geo[j]["aim"] + self.info[j.name].get("aim_off", 0.0)) % 360, geo[j]["super_dist"])
        r = stp(acts, 1)
        if self.hyper:
            for j, s, t in run: M[j]["hyper_on"] = hy0[s][0] > 0
        r, n = self._watch(inst, stp, idle, run, geo, M, r, ids0, bid0)
        return [(j, self._finish(j, s, t, M[j], r, n, gu0, hy0)) for j, s, t in run]

    def _place(self, run, spots):
        """each pair's spot, direction and target distance -> (geo: job -> d / aim / super_dist / spot, pos: player -> (x, y))"""
        geo, pos = {}, {}
        sk = list(range(len(spots)))   # spot of each run position; a `track` super (Bibi, Buster) takes one clear of PayloadTrack
        for a, (j, s, t) in enumerate(run):
            if not self.info[j.name].get("track"): continue
            good = track_spots(spots, DIST_MAX)
            if sk[a] in good: continue
            busy = {sk[b] for b, (jb, _, _) in enumerate(run) if b != a and self.info[jb.name].get("track")}
            free = [b for b in range(len(sk)) if sk[b] in good and sk[b] not in busy]
            if free: b = free[0]; sk[a], sk[b] = sk[b], sk[a]
        for k, (j, s, t) in enumerate(run):
            inf = self.info[j.name]; x, y, dirs = spots[sk[k]]
            if inf.get("track"): dirs = track_spots([spots[sk[k]]], DIST_MAX).get(0, dirs)
            dx, dy = dirs[min(j.attempt, len(dirs) - 1)]
            if inf.get("east") and (1, 0) in dirs: dx, dy = 1, 0
            d = float(np.clip(inf.get("dist_f", DIST_F)[min(j.attempt, 1)] * inf["range"], DIST_MIN, inf.get("dist_max", DIST_MAX)))
            if j.attempt and len(dirs) == 1 and not inf.get("on_ring"): d = float(np.clip(d * 0.6, DIST_MIN, DIST_MAX))   # (Amber: on her ring)
            if inf["type"] == "ProjectileShield": d = SHIELD_D   # the target shoots from beyond the shield line
            if self.attack and inf.get("throw"): d = float(min(inf["range"], DIST_MAX))   # fire 1 throws at full range
            if inf.get("d_fix"): d = float(inf["d_fix"])   # issue #64: Leon's target outside the area, beyond the invisible reach; Bo's in arrow reach
            tx, ty = x + dx * d, y + dy * d
            if inf.get("ring") and inf["range"] > inf["ring"]:   # no damage inside InnerRadius (Kaze): land past the target
                d = float(np.clip(inf["range"] - inf["ring"], DIST_MIN, DIST_MAX))
            sd = super_dist(inf, d)
            if inf.get("land") and inf["land"] is not True:   # issue #64: the summon lands near the shooter (True: Bonnie, above)
                sd = round(min(1.0, inf["land"] / inf["range"]), 3)
            aim = float(np.degrees(np.arctan2(dy, dx)))
            if inf.get("bush"):   # issue #46 batch 3b (Grom's tower): the target in a bush 5-6 tiles from the shooter
                from checks import status_check as SC
                bs = SC.bush_spot(MAP)
                if bs is not None:
                    (x, y), (tx, ty) = bs; d = float(np.hypot(tx - x, ty - y)); aim = float(np.degrees(np.arctan2(ty - y, tx - x)))
            geo[j] = dict(d=round(d), aim=aim, super_dist=round(sd, 3), spot=[round(x), round(y)])
            pos[s] = (int(x), int(y)); pos[t] = (int(tx), int(ty))
        return geo, pos

    def _pre_damage(self, stp, idle, run, geo):
        """settle, then each target shoots its shooter once (not a rewind or pick-up row: their hit comes after the fire; Max
        did not survive both, and Damian's regen looked like a pick-up), then wait for the shot to land"""
        for _ in range(SETTLE_STEPS): stp()
        acts = dict(idle)
        for j, s, t in run:
            inf = self.info[j.name]
            if not (inf.get("rewind") or inf.get("pickup")): acts[t] = (-1, FIRE_ATTACK, (geo[j]["aim"] + 180.0) % 360, 0.0)
        stp(acts, 1)
        for _ in range(PRE_HIT_STEPS): stp()

    def _ready(self, inst, stp, idle, run, geo, sh):
        """before the fire: a gadget row's prep (a super fill and / or an attack, then its wait), the super fill (not for a
        gadget or an attack), the hypercharge (fire 4) -> (last response, gadget uses before the fire, prep_m: shooter ->
        [super charge before the prep attack, after, damage it dealt] (issue #64 boost rows), hy0: shooter -> (hypercharge
        left, hypercharged supers) after the activation)"""
        gu0, prep_m, hy0 = None, {}, None
        if self.gadget:   # no super: the gadget is fired after its row's prep (a super cast or an attack first)
            pre = [(s, self.info[j.name]["prep"]) for j, s, _ in run if self.info[j.name].get("prep")]
            if pre:
                if any(p.get("super") for _, p in pre): inst.setup(super_fill=[s for s, p in pre if p.get("super")]); stp(ticks=1)
                r = stp(ticks=1); prep_m = {s: [int(r.pl[s].super_charge), 0, 0] for s, _ in pre}
                acts = dict(idle)
                for j, s, _ in run:
                    p = self.info[j.name].get("prep") or {}
                    if p.get("fire"):
                        acts[s] = (-1, p["fire"], geo[j]["aim"], self.info[j.name].get("atk_sd", 0.0) if p["fire"] == FIRE_ATTACK else geo[j]["super_dist"])
                r = stp(acts, 1)
                for s in prep_m: prep_m[s][2] += int(r.pl[s].damage_dealt)
                for _ in range(max(p.get("wait", 0) for _, p in pre) // STEP):
                    r = stp()
                    for s in prep_m: prep_m[s][2] += int(r.pl[s].damage_dealt)
                for s in prep_m: prep_m[s][1] = int(r.pl[s].super_charge)
            r = stp(ticks=1); gu0 = {s: int(r.gad_used[s]) for s in sh}
        elif self.attack: r = stp(ticks=1); gu0 = {s: int(r.gad_used[s]) for s in sh}   # no super: fired in phase()
        else: inst.setup(super_fill=sh, hyper_fill=sh if self.hyper else ()); r = stp(ticks=1)
        if self.hyper:   # --hyper: activate (fire 4), then the super fired in phase() is the hypercharged one
            acts = dict(idle)
            for s in sh: acts[s] = (-1, FIRE_HYPER, 0.0, 0.0)
            r = stp(acts, 1)
            hy0 = {s: (int(r.hyp_left[s]), int(r.hyp_supers[s])) for s in sh}
        return r, gu0, prep_m, hy0

    def _start(self, inst, idle, run, geo, r, st, bid0, prep_m):
        """the measurements before the fire (response r, state2 dump st): job -> dict; a gadget row's prep charge and damage,
        and whether the far target sees the shooter (hide rows) / the shooter sees the bushed target (reveal rows)"""
        M = {}
        for j, s, t in run:
            p, q = r.pl[s], r.pl[t]; ch = st["ch"][st["ch"][:, 0] == bid0.get(s, -1)]
            M[j] = dict(geo[j], spawned=True, filled=bool(p.super_max > 0 and p.super_charge >= p.super_max), super_max=int(p.super_max),
                        sc0=int(p.super_charge), sc_min=int(p.super_charge), sc_max=int(p.super_charge), hp0=int(p.hp), hp_max=int(p.hp), max_hp=int(p.max_hp),
                        pre_damaged=bool(p.hp < p.max_hp), x0=int(p.x), y0=int(p.y), tx0=int(q.x), ty0=int(q.y), thp0=int(q.hp), thp_min=int(q.hp),
                        ammo0=int(p.ammo), ammo_min=int(p.ammo), move=0, push=0, pull=0, leaping=False, projectiles={}, summons={}, areas={}, items={},
                        changed=False, data0=int(ch[0, 1]) if len(ch) else NIL, ulti0=int(ch[0, 15]) if len(ch) else NIL,
                        ulti_active=False, foreign_near=False, target_dead=False, s=s, t=t, pj={}, ar={})
        if self.gadget:
            for j, s, t in run:
                if s in prep_m: M[j]["prep_charge"], M[j]["prep_dd"] = prep_m[s][1] - prep_m[s][0], prep_m[s][2]
            hid = [(j, s, t) for j, s, t in run if self.info[j.name].get("hide_t")]
            if hid:   # issue #64: does the far target see the shooter before the fire
                r = self.obs_step(inst, idle, [t for _, _, t in hid], 1)
                for j, s, t in hid: M[j]["seen0"] = self.sees(inst, r, t, s)
            rev = [(j, s, t) for j, s, t in run if self.info[j.name].get("reveal_t")]
            if rev:   # issue #46 batch 3b (Grom): does the shooter see the target in its bush before the fire
                r = self.obs_step(inst, idle, [s for _, s, _ in rev], 1)
                for j, s, t in rev: M[j]["rseen0"] = self.local_sees(inst, t)
        return M

    def _watch(self, inst, stp, idle, run, geo, M, r, ids0, bid0):
        """the watch after the fire (r: its response, n: ticks since it): each step's records (`_record`, `_record_walk`),
        then the next step's actions (`_moves`, `_shots`) until the longest watch of the phase -> (last response, n)"""
        n = 1
        watch = max([WATCH] + [LONG_WATCH.get(j.name, 0) for j, _, _ in run if not self.attack]
                    + [self.info[j.name].get("watch", 0) for j, _, _ in run])
        while True:
            st = parse_state(inst.state_bytes()); bid = brawler_ids(st) if st is not None else {}
            for j, s, t in run: self._record(j, s, t, M[j], r, st, bid, bid0, ids0, n)
            self._record_walk(run, M, r, n)
            if n >= watch: break
            acts = dict(idle)
            self._moves(run, M, r, st, bid, ids0, n, acts)
            r, n = self._shots(inst, stp, run, geo, M, r, n, acts)
        return r, n

    def _record(self, j, s, t, m, r, st, bid, bid0, ids0, n):
        """one watch step's records for shooter s and target t into m: charge, HP, ammo, moves, push / pull, damage dealt; from
        the state2 dump st (None: none this step) the brawler's change, its new projectiles / areas / items / summons and
        foreign summons near the pair"""
        p, q = r.pl[s], r.pl[t]; inf = self.info[j.name]
        m["sc_min"] = min(m["sc_min"], int(p.super_charge)); m["sc_max"] = max(m["sc_max"], int(p.super_charge)); m["hp_max"] = max(m["hp_max"], int(p.hp))
        m["thp_min"] = min(m["thp_min"], int(q.hp) if q.alive else 0); m["target_dead"] |= bool(not q.alive or q.eliminated)
        m["leaping"] |= bool(p.leaping); m["ammo_min"] = min(m["ammo_min"], int(p.ammo))
        if n <= RELOAD_T: m["ammo_early"] = max(m.get("ammo_early", int(p.ammo)), int(p.ammo))   # issue #46 batch 4: reload
        if n <= inf.get("heal_by", 0) and p.alive: m["hp_max_by"] = max(m.get("hp_max_by", int(p.hp)), int(p.hp))
        if p.alive: m["move"] = max(m["move"], int(np.hypot(p.x - m["x0"], p.y - m["y0"])))
        if p.alive and m["move"] >= MOVE_MIN and "move_n" not in m: m["move_n"] = n   # issue #64: Max's rewind tick
        if q.alive and not q.eliminated:
            if inf.get("walk_in"):   # walking in: pushed back = away from the shooter's spot again
                rr = float(np.hypot(q.x - m["x0"], q.y - m["y0"])); m["r_min"] = min(m.get("r_min", rr), rr)
                m["push"] = max(m["push"], int(rr - m["r_min"]))
            elif not m.get("trap_walk"):   # (a walk-in target ends nearer the shooter by itself: no pull read from it)
                m["push"] = max(m["push"], int(np.hypot(q.x - m["tx0"], q.y - m["ty0"])))
                if p.alive and m["push"] >= PUSH_MIN:   # pull: the target ends nearer the shooter than it started from
                    m["pull"] = max(m["pull"], int(np.hypot(m["tx0"] - p.x, m["ty0"] - p.y) - np.hypot(q.x - p.x, q.y - p.y)))
        m["dd"] = m.get("dd", 0) + int(p.damage_dealt)   # per step (the host clears it after every response)
        if "fol_sc0" in m and inf.get("boost") and int(p.super_charge) < m["super_max"]:
            m["fol_last"] = [int(p.super_charge), m["dd"]]   # issue #64: the follow's charge / damage before a full super
        if st is None: return
        if bid.get(s) != bid0.get(s): m["changed"] = True
        for row in st["pj"]:
            if row[2] == s and row[0] not in ids0:
                k = int(row[0]); m["projectiles"][k] = data_name(row[1]); far = float(np.hypot(row[3] - m["x0"], row[4] - m["y0"]))
                m["pj"][k] = (m["projectiles"][k], m["pj"][k][1] if k in m["pj"] else n, max(far, m["pj"][k][2] if k in m["pj"] else 0.0))
        for row in st["it"]:
            if row[2] == s and row[0] not in ids0:
                if int(row[1]) // 1000000 == 17:
                    m["areas"][int(row[0])] = {"name": data_name(row[1]), "radius": area_radius(row[1])}
                    m["ar"].setdefault(int(row[0]), (data_name(row[1]), n))
                else: m["items"][int(row[0])] = data_name(row[1])
        for row in st["ch"]:
            own = int(row[2]); cid = int(row[0])
            if row[18] != 0 or int(row[1]) in BOX_IDS or own < 0: continue
            if cid == bid.get(s):
                if m["data0"] != NIL and int(row[1]) != m["data0"]: m["changed"] = True
                if row[15] not in (NIL, m["ulti0"]): m["ulti_active"] = True
            elif own == s and cid not in bid.values() and cid not in ids0:
                m["summons"][cid] = data_name(row[1])
                hp = m.setdefault("sum_hp", {}).setdefault(cid, [int(row[6]), int(row[6])]); hp[1] = int(row[6])
                sm = m.setdefault("sum", {}).setdefault(cid, [m["summons"][cid], int(row[3]), int(row[4]), int(row[6]), 0, n, n])
                sm[4] = int(row[6]); sm[6] = n   # issue #46 batch 3b: name, first x / y / HP, last HP, first / last tick
            elif own not in (s, t) and cid not in bid.values():   # someone else's summon near this pair
                if min(np.hypot(row[3] - m["tx0"], row[4] - m["ty0"]), np.hypot(row[3] - m["x0"], row[4] - m["y0"])) < FOREIGN_R:
                    m["foreign_near"] = True

    def _record_walk(self, run, M, r, n):
        """issue #46 batch 3b: the walker's positions inside the summon's area (walk_win ticks)"""
        for j, s, t in run:
            w = self.info[j.name].get("walk"); ww = self.info[j.name].get("walk_win", SUM_WALK)
            if w and ww[0] <= n <= ww[1]:
                pw = r.pl[s if w == "s" else t]
                if pw.alive: M[j].setdefault("walk_tr", []).append((n, int(pw.x), int(pw.y)))

    def _moves(self, run, M, r, st, bid, ids0, n, acts):
        """the next step's walks and the target's shots at a container, into acts: the pick-up walk (and its one-step HP
        rise), steered supers, walk-in targets, summon / stun walkers, Rico's container, Bo's proximity traps"""
        for j, s, t in run:   # issue #64: one step's HP rise (a pick-up heal, not regen); a pick-up row walks to its item
            p = r.pl[s]; m = M[j]
            if p.alive and (not self.info[j.name].get("pickup") or "ph_tick" in m and n - m["ph_tick"] <= REGEN_T):
                m["heal_jump"] = max(m.get("heal_jump", 0), int(p.hp) - m.get("hp_last", int(p.hp)))
            if p.alive: m["hp_last"] = int(p.hp)
            if self.info[j.name].get("pickup") and p.alive and st is not None:
                its = [(float(row[3]), float(row[4])) for row in st["it"] if row[2] == s and row[0] not in ids0 and int(row[1]) // 1000000 == 18]
                if its:
                    x, y = min(its, key=lambda c: np.hypot(c[0] - p.x, c[1] - p.y))
                    if np.hypot(x - p.x, y - p.y) > REACH_NEAR: acts[s] = _walk(y - p.y, x - p.x)
        for j, s, t in run:   # steered supers (FlyJump, Ww): once cast, the shooter walks to the target
            p, q = r.pl[s], r.pl[t]; inf = self.info[j.name]; m = M[j]
            if inf.get("steer") and n * TICK_MS > inf.get("cast", 0) + CAST_SLACK_MS and q.alive and np.hypot(q.x - p.x, q.y - p.y) > WALK_STOP:
                acts[s] = _walk(q.y - p.y, q.x - p.x)
            if inf.get("walk_in") and q.alive and np.hypot(q.x - m["x0"], q.y - m["y0"]) > WALK_STOP:   # item gadgets: the target walks in
                acts[t] = _walk(m["y0"] - q.y, m["x0"] - q.x)
            ew = inf.get("edge_walk")
            if not (self.gadget or self.attack or self.hyper) and ew and ew[0] <= n < ew[1] and q.alive:   # Damian's ring: the
                acts[t] = _walk(m["y0"] - m["ty0"], m["x0"] - m["tx0"])   # target walks out on the shooter's side, past his start
            ww = inf.get("walk_win", SUM_WALK)
            if inf.get("walk") and ww[0] <= n < ww[1]:   # summon slow / speed, Maisie's stun: the target walks to the shooter's
                w, gx, gy = (s, m["tx0"], m["ty0"]) if inf["walk"] == "s" else (t, m["x0"], m["y0"])   # spot, the shooter to the target's
                pw = r.pl[w]
                if pw.alive: acts[w] = _walk(gy - pw.y, gx - pw.x)
            if inf.get("shoot_box") and q.alive and st is not None and n >= m.get("box_next", BURST_FROM):   # Rico: the target
                bx = [(float(row[3]), float(row[4])) for row in st["ch"] if int(row[2]) == s and data_name(row[1]) in inf["summons"]
                      and int(row[0]) != bid.get(s)]   # shoots his container
                if bx:
                    m["box_next"] = n + BURST_EVERY
                    acts[t] = (-1, FIRE_ATTACK, float(np.degrees(np.arctan2(bx[0][1] - q.y, bx[0][0] - q.x))), 0.0)
            if not (self.gadget or self.attack) and n >= TRAP_WALK and q.alive and st is not None:   # proximity traps (Bo's mines)
                tr = [(float(row[3]), float(row[4])) for row in st["it"] if row[2] == s and row[0] not in ids0 and is_trap(row[1])]
                if tr:
                    x, y = min(tr, key=lambda c: np.hypot(c[0] - q.x, c[1] - q.y)); m["trap_walk"] = True
                    if np.hypot(x - q.x, y - q.y) > REACH_NEAR: acts[t] = _walk(y - q.y, x - q.x)

    def _shots(self, inst, stp, run, geo, M, r, n, acts):
        """the next step: the target's shot at the shooter (post_hit / --post-hit), the main attacks after a gadget (follow),
        Max's reactivation, the observation looks (hide / reveal rows), then the step itself -> (its response, n after it)"""
        # shield / status supers: the target shoots the shooter again (--post-hit for all; a ProjectileShield always)
        due = [(j, s, t) for j, s, t in run if "ph_hp0" not in M[j] and (POST_HIT or self.info[j.name].get("post_hit"))
               and n >= (POST_HIT or self.info[j.name]["post_hit"])]
        fol = [(j, s, t) for j, s, t in run if M[j].setdefault("fol", 0) < len(self.info[j.name].get("follow", ()))
               and n >= self.info[j.name]["follow"][M[j]["fol"]]]   # next: the main attacks after the gadget
        for j, s, t in fol:
            if M[j]["fol"] == 1: M[j]["thp_t2"] = int(r.pl[t].hp)
            if M[j]["fol"] == 0: M[j]["fol_sc0"], M[j]["fol_dd0"] = int(r.pl[s].super_charge), M[j].get("dd", 0)
            M[j]["fol"] += 1; acts[s] = (-1, FIRE_ATTACK, geo[j]["aim"], self.info[j.name].get("atk_sd", 0.0))
        for j, s, t in run:   # issue #64: Max's reactivation, a second gadget fire while the rewind is pending
            ag = self.info[j.name].get("again")
            if self.gadget and ag and "again_n" not in M[j] and n >= ag:
                M[j]["again_n"] = n; acts[s] = (-1, FIRE_GADGET, geo[j]["aim"], geo[j]["super_dist"])
            rc = self.info[j.name].get("recast")   # Gigi: the super again inside the return window (the BlinkReturn)
            if not (self.gadget or self.attack or self.hyper) and rc and "recast_n" not in M[j] and n >= rc:
                M[j]["recast_n"] = n; acts[s] = (-1, FIRE_SUPER, geo[j]["aim"], geo[j]["super_dist"])
        look = [(j, s, t) for j, s, t in run if self.info[j.name].get("hide_t") and "seen1" not in M[j] and n >= self.info[j.name]["hide_t"]]
        rlook = [(j, s, t) for j, s, t in run if self.info[j.name].get("reveal_t") and "rseen1" not in M[j] and n >= self.info[j.name]["reveal_t"]]
        if (look or rlook) and not (due or fol):   # issue #64: the far target's observation, once the smoke is up; issue #46
            r = self.obs_step(inst, acts, [t for _, _, t in look] + [s for _, s, _ in rlook], STEP); n += STEP   # batch 3b: the
            for j, s, t in look: M[j]["seen1"] = self.sees(inst, r, t, s)                                       # shooter's, Grom
            for j, s, t in rlook: M[j]["rseen1"] = self.local_sees(inst, t)
        elif due or fol:
            for j, s, t in due:
                M[j]["ph_hp0"] = int(r.pl[s].hp); M[j]["ph_hp_min"] = int(r.pl[s].hp); M[j]["ph_tick"] = n
                acts[t] = (-1, FIRE_ATTACK, (geo[j]["aim"] + 180.0) % 360, 0.0)
            r = stp(acts, 1); n += 1
        else:
            r = stp(acts); n += STEP
        for j, s, t in run:
            if "ph_hp0" in M[j]: M[j]["ph_hp_min"] = min(M[j]["ph_hp_min"], int(r.pl[s].hp))
        return r, n

    def _finish(self, j, s, t, m, r, n, gu0, hy0):
        """the watch's records -> the attempt's measurements (consumed, damage, heal and every kind's own measures; the
        per-step records dropped, ids as strings, the lists sorted)"""
        inf = self.info[j.name]
        m["consumed"] = bool(m["filled"] and m["sc_min"] < m["super_max"] / 2)
        if self.gadget: m["consumed"] = int(r.gad_used[s]) > gu0[s]; m["filled"] = True   # the host counted a use
        if self.attack: m.update(consumed=m["ammo_min"] < m["ammo0"] or m.get("dd", 0) > 0, filled=True, attack=True)   # ammo spent
        m["damage"] = max(m["thp0"] - m["thp_min"], m.get("dd", 0))
        m["heal"] = m["hp_max"] - m["hp0"]
        m["watch_ticks"] = n   # the phase's watch (the longest of its shooters'): desc_audit --live bounds "per second" numbers by it
        if inf.get("recharge_hit"):   # Darryl: one enemy hit's charge (capped at the full super), 10 % slack
            m["recharge"] = m["sc_max"] - m["sc0"]
            m["recharge_need"] = max(1, min(int(RECHARGE_SLACK * m["super_max"] * inf["recharge_hit"]), m["super_max"] - m["sc0"]))
        m["pre_hit"] = m["max_hp"] - m["hp0"]                     # the target's shot before the super
        if "ph_hp0" in m: m["post_hit"] = m["ph_hp0"] - m["ph_hp_min"]   # its shot POST_HIT ticks after the fire
        if inf.get("next"): m["next_seen"] = next_seen(m, inf["next"])
        if "decay" in inf["expect"] and m.get("sum_hp"):   # issue #64 (shot_effects)
            cid = max(m["sum_hp"], key=lambda k: m["sum_hp"][k][0]); m["decay_hp"] = m["sum_hp"][cid]
            m["decay"] = m["decay_hp"][1] < m["decay_hp"][0]
        elif "decay" in inf["expect"]: m["decay"] = False
        m.pop("sum_hp", None); m.pop("hp_last", None)
        names = getattr(threading.current_thread(), "names", None)
        if inf.get("gadget_kind") == "summon": summon_measures(m, inf, n, names, t)
        if inf.get("gadget_kind") in ("dash", "charge"): move_measures(m, inf, names, t)
        if inf.get("burst"): burst_measures(m, inf)
        m.pop("sum", None); m.pop("walk_tr", None); m.pop("box_next", None)
        if inf.get("boost"): boost_measures(m)
        if inf.get("float"): m["float_hit"] = m.get("post_hit", -1)
        if inf.get("pickup"):   # the hit is what the pick-up can heal back
            m["heal"] = m.get("heal_jump", 0); m["pre_damaged"] = m.get("post_hit", 0) > 0
            m["heal_min"] = max(HEAL_MIN, int(REWIND_HEAL * m.get("post_hit", 0)))
        if inf.get("rewind") and "ph_hp_min" in m:   # healed back to HP at the throw: from the lowest HP after the target's hit
            m["heal"] = int(r.pl[s].hp) - m["ph_hp_min"]; m["pre_damaged"] = m.get("post_hit", 0) > 0
            m["heal_min"] = max(HEAL_MIN, int(REWIND_HEAL * m.get("post_hit", 0)))   # most of that hit back, not regen
        m["pj"] = {str(k): v for k, v in m["pj"].items()}; m["ar"] = {str(k): v for k, v in m["ar"].items()}
        for k in ("projectiles", "summons", "items"): m[k] = sorted(m[k].values())
        m["areas"] = sorted(m["areas"].values(), key=lambda a: a["name"])
        if self.hyper:   # the fire reaches the game one step later (env.c g_fire_delay): counted after the watch
            m.update(hyper_supers=int(r.hyp_supers[s]) - hy0[s][1], hyper_id=int(r.hyp_super_id[s]))
            seen = set(m["projectiles"]) | set(m["summons"]) | set(m["items"]) | {a["name"] for a in m["areas"]}
            m["hyper_skill"] = skill_name(m["hyper_id"]) if m["hyper_supers"] > 0 else ""
            m["hyper_cast"] = bool(m["hyper_on"] and m["hyper_supers"] > 0 and (not inf["own_skill"] or m["hyper_skill"] == inf["skill"]))
            m["hyper_seen"] = sorted(seen & set(inf.get("hyper_names", [])))   # none for a no_hyper brawler
        return m

    @staticmethod
    def obs_step(inst, acts, players, ticks):
        """issue #64: a step that also writes the observations of these players (status_check.sees)"""
        from nbpc import proto as P
        mask = 0
        for i in players: mask |= 1 << i
        return inst.step(actions=acts, ticks=ticks, flags=P.F_STATE | P.F_OBS, native_mask=0, obs_mask=mask)

    @staticmethod
    def local_sees(inst, other):
        """issue #46 batch 3b (Grom): is player other's brawler visible to the local player 0 (state2's visible flag, env.c's
        bush hiding; status_check.seen)"""
        st = parse_state(inst.state_bytes()); cid = brawler_ids(st).get(other)
        row = st["ch"][st["ch"][:, 0] == cid]
        return bool(len(row) and row[0][19] == 1)

    @staticmethod
    def sees(inst, r, obs, other):
        """is player other's cell of grid channel 5 (enemy brawlers) set in player obs's observation of response r"""
        from nbpc import proto as P
        if not (int(r.obs_written) >> obs) & 1: return None
        g = inst.obs_f32.reshape(P.MAXP, P.OBS_VEC + P.OBS_GRID)[obs, P.OBS_VEC:].reshape(6, 25, 25)
        o, t = r.pl[obs], r.pl[other]
        gx, gy = int(t.x // TILE) - int(o.x // TILE) + 12, int(t.y // TILE) - int(o.y // TILE) + 12
        return bool(0 <= gx < 25 and 0 <= gy < 25 and g[5, gy, gx] > 0)

    def run(self):
        ths = [threading.Thread(target=self.worker, args=(i,), daemon=True) for i in range(self.n)]
        for i, t in enumerate(ths):
            t.start()
            if i + 1 < self.n: time.sleep(2)
        for t in ths: t.join()
        return self.results


# ------------------------------------------------------------------ output
def summary(names, results, info):
    out = []
    for b in names:
        at = results.get(b) or []
        inf = info[b]
        row = {"name": b, "display": display(b), "skill": inf["skill"], "type": inf["type"], "kind": inf["kind"],
               "expect": inf["expect"], "notes": inf["notes"], "attempts": at}
        if at:
            bb = best(at); row.update({"class": bb["class"], "what": bb["what"], "missing": bb["missing"]})
            if any(a["class"] == "crash" for a in at) and bb["class"] != "crash": row["what"] += " (one attempt crashed the host)"
        else:
            row.update({"class": "not_run", "what": "not run", "missing": []})
        out.append(row)
    return out


def markdown(rows, hyper=False):
    L = ["# Super audit" + (" (hypercharged)" if hyper else ""), "", "One battle per 10 brawlers on %s, native AI off: each brawler fires its super at one enemy %s-%d units "
         "away and is watched for %.1f s (`python -m checks.super_audit`). Expected effects come from the game's tables (skills.csv "
         "UltimateSkill + its projectile / area rows). Classes: works (every expected effect seen), partial (some), unverified "
         "(effect not visible to the audit), no_effect, not_fired (charge not consumed), crash. Not visible: stuns, slows, "
         "shields, buffs, wall breaking, ally effects." % (MAP, DIST_MIN, DIST_MAX, WATCH / 20.0), ""]
    if hyper: L[2:2] = ["--hyper: every shooter activates its hypercharge first; expected: the hypercharged super (characters.csv "
                        "OverchargedUltimateSkill, else the UltimateSkill's OverchargedVersion and Overcharged* columns), cast by the "
                        "host while hypercharged (hyper_cast), and one of its own projectiles / summons / areas / items (hyper) where "
                        "it has any.", ""]
    cnt = collections.Counter(r["class"] for r in rows)
    L += ["Totals: " + ", ".join("%s %d" % (c, cnt[c]) for c in CLASSES + ("not_run",) if cnt[c]), ""]
    for c in CLASSES + ("not_run",):
        rs = [r for r in rows if r["class"] == c]
        if not rs: continue
        L += ["## %s (%d)" % (c, len(rs)), ""]
        for kind in sorted({r["kind"] for r in rs}):
            L += ["### %s" % kind, ""]
            for r in sorted((r for r in rs if r["kind"] == kind), key=lambda r: r["display"]):
                box = "x" if c == "works" else " "
                tail = "" if c == "works" else ": " + r["what"]
                if c == "works" and r["what"] != "nothing seen": tail = " (" + r["what"] + ")"
                L.append("- [%s] %s (`%s`, %s): %s%s" % (box, r["display"], r["name"], r["kind"], c, tail))
            L.append("")
    return "\n".join(L)


# ------------------------------------------------------------------ hypercharge descriptions (--hyper-desc, issue #56)
# The game's own text for each hypercharge (texts.csv <card TID>_DESC, the brawler's cards.csv MetaType 6 card) turned into
# checkable claims, each checked against the tables (the normal super's effect rows vs the hypercharged super's) and, where a
# claim maps to a field the live audits record, against super_audit_hyper.json vs super_audit.json. Offline: no host.
# claim keywords, first match per feature: (feature, regex on the lower-cased text, tags stripped, VALUEn filled in)
HDESC_KEYS = (
    ("count", r"more (bombs|rats|mines)|instead of|\b(\d+|two|three) (mines|jars|cannonballs|big brews|hurricanes|different "
              r"hands|spiders|hypercharge notes)|double the|fires twice|2 waves|three different directions|extra prototype|"
              r"two active|spawns hatchlings|additional time warp|extra blast"),
    ("split", r"split|cluster|smaller bombs|multiply|secondary explosion|minimines|extra blast"),
    ("radius", r"larger|bigger|wider|increase in size|grows in size|entire circle|360 degrees|surrounds|area is increased"),
    ("speed", r"faster|increased speed|increased movement speed|quickly|more speed"),
    ("range", r"(increased|longer|unlimited) range|farther|further|distance and"),
    ("duration", r"lasts for longer|lingering|keeps burning"),
    ("homing", r"home in|homing|follows the closest|will follow"),   # Spiders that "seek": summon AI, not a table column
    ("boomerang", r"boomerang|returns? to (him|her|ziggy|mortis)|before returning|also returns"),
    ("pierce", r"pierc|through walls|walk through walls"),
    ("bounce", r"\bbounces?\b"),                                      # not Bibi's "bouncing ball" (its name)
    ("destroys", r"destroy|breaks walls"),
    ("pull", r"\bpull|brings enemies to|to the middle"),
    ("push", r"\bpush|knocks? enemies back|knock"),
    ("slow", r"\bslow"),
    ("stun", r"\bstun|freez"),
    ("silence", r"silence"),
    ("fear", r"fear"),
    ("shield", r"shield|invulnerab|reduces damage taken"),
    ("invisible", r"invisible"),
    ("heal", r"\bheal(s|ing)?\b"),
    ("damage", r"more damage|deal(s|ing)? damage(?! over time)|damages|damaging|maximum damage|double damage|stronger"),
    ("dot", r"damage over time|poison|burns on contact|on fire|\bants\b"),
    ("hp", r"more health|increased health|higher health|stronger porters"),
    ("spray", r"all directions|every direction|around (him|her)\b|in three different directions"),
    ("new_area", r"trail|cloud|leaves .*(area|behind)|steam|lasers|slowing area|time warp|sets the ground"),
)
# cards.csv Type of a hypercharge card -> the claim features its own code (libg, keyed on the card) carries with its Value*
HDESC_CARD = {"overcharge_weapon_spread": ("radius",), "overcharge_weapon_offset": ("radius",), "overcharge_area_radius": ("radius",),
              "overcharge_projectile_scale": ("radius",), "overcharge_reduce_all_damage_while_charging": ("shield",),
              "overcharge_global_slow": ("slow",), "overcharge_slowing_area": ("slow",), "overcharge_projectile_spawn": ("count",),
              "overcharge_more_pets": ("count",), "overcharge_pet_buff_stats": ("hp", "damage", "speed", "radius"),
              "overcharge_attack_pattern_override": ("radius", "spray")}
# a claim's live check: the field of the live audits it maps to (super_audit_hyper.json vs super_audit.json)
DMG_AREAS = ("Damage", "Dot", "DelayedDamage", "DamageAndStatusEffect", "HealAndDamage", "HotAndDot", "DamageDrain", "Pushback", "Stun",
             "CrossSlashGround")   # area types that hit enemies (Effect / StatusEffect rows carry a Damage column that hits no one)
# (range / speed: the audit aims at a fixed distance and records no speed, so neither maps to its move field)
HDESC_LIVE = {"count": "objects", "split": "children", "spray": "projectiles", "damage": "damage", "dot": "damage", "push": "push",
              "pull": "pull", "heal": "heal"}


def _hd_rows():
    from nbpc import diversity as D
    T = _tables()
    if "card" not in T:
        named = lambda f: {r[next(iter(r))]: r for r in D._rows(f) if r[next(iter(r))]}
        T["card"] = named("cards.csv"); T["status"] = named("status_effects_logic.csv"); T["action"] = named("character_actions.csv")
    return T


def hyper_card(name):
    """a brawler's hypercharge card row (cards.csv MetaType 6, Target = the brawler), {} if it has none"""
    return next((r for r in _hd_rows()["card"].values() if r.get("MetaType") == "6" and r.get("Target") == name), {})


def hyper_desc(name):
    """the game's description of the brawler's hypercharge (texts.csv <card TID>_DESC), tags stripped, <VALUEn> filled in from
    the card's Value columns, other placeholders as N"""
    import re
    c = hyper_card(name)
    t = _texts().get((c.get("OverrideDescription") or c.get("TID", "") + "_DESC"), "") if c else ""
    for i, k in ((1, "Value"), (2, "Value2"), (3, "Value3")): t = t.replace("<VALUE%d>" % i, c.get(k) or "N")
    t = re.sub(r"<!?[^<>]*>", lambda m: "N" if m.group(0).startswith("<!") else "", t)
    return re.sub(r"\s+", " ", t.replace("\\n", " ").replace("\\q", '"')).strip()


def desc_claims(text):
    """a description -> its claims [(feature, matched words)], one per feature (HDESC_KEYS order); [("other", text)] when
    no keyword matches. "larger area" is a radius claim, not a new area; an "also"/"now" damage on a new area is dot."""
    import re
    t = text.lower(); out = []
    for f, rx in HDESC_KEYS:
        m = re.search(rx, t)
        if not m: continue
        if f == "new_area" and any(g == "radius" for g, _ in out) and "larger area" in t: continue
        if f == "range" and m.group(0) == "distance" and "max distance" not in t: continue
        out.append((f, m.group(0)))
    return out or ([("other", text[:60])] if text else [])


def _status_kinds(name):
    """status_effects_logic row -> the claim features it carries"""
    s = {a: (v or "").lower() for a, v in _hd_rows()["status"].get(name, {}).items()}; k = set(); nm = name.lower()
    if _num(s, "SpeedReducePercent") > 0 or _num(s, "SpeedReduceAbsolute") > 0 or "slow" in nm: k.add("slow")
    if s.get("FullStun") == "true" or s.get("LosePlayerControl") == "true" or s.get("Stasis") == "true" or "stun" in nm or "freez" in nm: k.add("stun")
    if s.get("Silence") == "true" or "silence" in nm: k.add("silence")
    if "fear" in nm or s.get("Taunt") == "true": k.add("fear")
    if _num(s, "ShieldPercent") > 0 or _num(s, "DamageReducePercent") > 0 or "shield" in nm: k.add("shield")
    if s.get("Invisibility") == "true": k.add("invisible")
    if _num(s, "Healing") > 0: k.add("heal")
    if _num(s, "Damage") > 0: k.add("dot")
    if _num(s, "SpeedBoostPercent") > 0 or _num(s, "SpeedBoostAbsolute") > 0: k.add("speed")
    if s.get("MoveThroughWalls") == "true" or s.get("AttackThroughWalls") == "true": k.add("pierce")
    return k


def effect_tree(sk_name, s, hyper=False):
    """a super's effect rows, followed from its skills.csv row (hyper: the Overcharged* columns of the rows it reaches) ->
    {"skill": row, "proj": [(skin name, skin row, logic row)], "area": [(skin name, logic row)], "item": [(name, row)],
     "summon": [(name, row)], "status": set(names)}"""
    T = _hd_rows(); out = {"skill": s, "proj": [], "area": [], "item": [], "summon": [], "status": set()}; seen = set()
    sp = lambda v: [x for x in (v or "").split(";") if x]
    turns = s.get("BehaviorType") == "ChangeCharacter" or (s.get("BehaviorType") == "Charge" and bool(s.get("SummonedCharacters")))

    def proj(n, d=0):
        if not n or ("p", n) in seen or d > 4: return
        seen.add(("p", n)); sk = T["pskin"].get(n, {}); lg = T["plog"].get(sk.get("LogicProjectile") or n, {})
        out["proj"].append((n, sk, lg))
        for k in ("SpawnAreaEffectObject", "SpawnAreaEffectObject2", "SpawnAreaEffectObjectsAdditional", "SpawnAreaEffectTrail"):
            for a in sp(sk.get(k)): area(a, d + 1)
        for k in ("StatusEffectEnemy", "StatusEffectAlly", "StatusEffectSelfOnHit"): out["status"].update(sp(sk.get(k)))
        if sk.get("SpawnItem"): item(sk["SpawnItem"], d + 1)
        if sk.get("ChainBullet"): proj(sk["ChainBullet"], d + 1)
        if lg.get("SpawnCharacter"): summon(lg["SpawnCharacter"], d + 1)
        for k in ("OnEnemyHitActions", "OnAllyHitActions"):
            for a in sp(lg.get(k)): action(a, d + 1)

    def area(n, d=0):
        if not n or ("a", n) in seen or d > 4: return
        seen.add(("a", n)); lg = _alog_row(T, n); out["area"].append((n, lg))
        for k in ("StatusEffectEnemy", "StatusEffectSelf", "StatusEffectAlly"): out["status"].update(sp(lg.get(k)))
        ch = ("OverchargedChainAreaEffect", "OverchargedChainAreaEffect2", "OverchargedChainAreaEffect3")
        for k in ("ChainAreaEffect", "ChainAreaEffect2", "ChainAreaEffect3") + (ch if hyper else ()):
            area(lg.get(k), d + 1)
        for b in sp(lg.get("BulletExplosionBullet")):   # one occurrence per explosion (Grom's second X explosion fires the same row)
            if ("p", b) in seen: out["proj"] += [x for x in out["proj"] if x[0] == b][:1]
            else: proj(b, d + 1)
        for k in ("BulletExplosionItem", "SpawnItem"):
            if lg.get(k): item(lg[k], d + 1)
        for k in ("ActionsSelf", "ActionsAlly", "ActionsEnemy"):
            for a in sp(lg.get(k)): action(a, d + 1)

    def item(n, d=0):
        if not n or ("i", n) in seen or d > 4: return
        seen.add(("i", n)); r = T["item"].get(n, {}); out["item"].append((n, r))
        for k in ("TriggerAreaEffect", "CustomAreaEffect1", "CustomAreaEffect2"): area(r.get(k), d + 1)
        for k in ("StatusEffectAlly", "StatusEffectEnemy"): out["status"].update(sp(r.get(k)))

    def summon(n, d=0):
        if not n or ("c", n) in seen or d > 4: return
        seen.add(("c", n)); c = T["char"].get(n, {}); out["summon"].append((n, c))
        oc = lambda k, ko: (c.get(ko) if hyper and c.get(ko) else c.get(k))
        proj(oc("AutoAttackProjectile", "OverchargedAutoAttackProjectile"), d + 1)
        area(oc("DeathAreaEffect", "DeathOverchargedAreaEffect"), d + 1); area(c.get("AreaEffect"), d + 1)
        w = T["skill"].get(c.get("WeaponSkill"), {})
        if hyper and w.get("OverchargedVersion") in T["skill"]: w = T["skill"][w["OverchargedVersion"]]
        for x in sp(w.get("OverchargedProjectiles") if hyper and w.get("OverchargedProjectiles") else w.get("Projectiles")): proj(x, d + 1)

    def action(n, d=0):
        a = T["action"].get(n, {}); out["status"].update(sp(a.get("StatusEffects")))
        for p in sp(a.get("Projectiles")): proj(p, d + 1)
        for x in sp(a.get("AreaEffects")): area(x, d + 1)

    for p in sp(s.get("Projectiles")): proj(p)
    if hyper and s.get("OverchargedChainProjectile"): proj(s["OverchargedChainProjectile"], 1)
    for k in ("AreaEffectObject", "AreaEffectObject2"): area(s.get(k))
    if s.get("SpawnedItem"): item(s["SpawnedItem"])
    if not turns:
        for c in sp(s.get("SummonedCharacters")): summon(c)
    for k in ("ActivationSelfStatusEffects", "OnChargeHitStatusEffect"):
        out["status"].update(sp(s.get(k + "Overcharged") if hyper and s.get(k + "Overcharged") else s.get(k)))
    return out


def tree_features(tr):
    """effect_tree -> {feature: (value, row that gives it)} for the claim features the tables carry (bigger = more of it)"""
    s = tr["skill"]; P, A, I, C = tr["proj"], tr["area"], tr["item"], tr["summon"]; f = {}
    status = sorted(tr["status"])   # a set: sorted so a tie in best() names the same row on every run (hash seed)
    best = lambda xs: max(xs, key=lambda x: x[0], default=(0.0, ""))
    nb = max(1.0, _num(s, "NumBulletsInOneAttack")); top = len([p for p in (s.get("Projectiles") or "").split(";") if p])
    cnt = top * nb + sum(_num(r, "Value") for n, r in I if _num(r, "Value") > 1) + len(C) * max(1.0, _num(s, "MaxSpawns"))
    cnt += sum(max(1.0, _num(r, "NumBulletsInOneAttack")) for _, c in C for r in [_hd_rows()["skill"].get(c.get("WeaponSkill"), {})])
    f["count"] = (cnt, "%s x%g" % (s.get("Name", ""), nb))
    ba = [n for n, lg in A if lg.get("Type") == "BulletExplosion"]
    f["split"] = (sum(_num(lg, "ChainBullets") + bool(sk.get("ChainBullet")) for n, sk, lg in P) + len(ba) + max(0, len(P) - top),
                  next((n for n, sk, lg in P if _num(lg, "ChainBullets") or sk.get("ChainBullet")), ba[-1] if ba else ""))
    f["radius"] = best([(_num(lg, "Radius"), n) for n, lg in A] + [(_num(lg, "Radius") + _num(sk, "Scale"), n) for n, sk, lg in P]
                       + [(_num(lg, "ScaleEnd"), n) for n, _, lg in P] + [(_num(c, "Scale"), n) for n, c in C])
    f["speed"] = best([(_num(lg, "Speed"), n) for n, _, lg in P] + [(_num(s, "ChargeSpeed"), "ChargeSpeed")] + [(_num(c, "Speed"), n) for n, c in C]
                      + [(1.0, x) for x in status if "speed" in _status_kinds(x)])
    f["range"] = best([(_num(s, "CastingRange") * 100 + _num(s, "MaxCastingRange") * 100, "CastingRange")]
                      + [(_num(lg, "DistanceAddFromBounce") * max(1, _num(lg, "MaxDistanceBounces")) + _num(lg, "ChainTravelDistance") * 10, n) for n, _, lg in P])
    f["duration"] = best([(_num(lg, "TimeMs"), n) for n, lg in A] + [(_num(r, "Lifetime"), n) for n, r in I])
    f["homing"] = best([(1.0, n) for n, _, lg in P if lg.get("TravelType") == "4" or lg.get("IsHomingMissile") == "true" or _num(lg, "SteerStrength") > 0])
    f["boomerang"] = best([(_num(lg, "BoomerangType"), n) for n, _, lg in P])
    st = {x: _status_kinds(x) for x in status}
    pier = [(sum(lg.get(k) == "true" for k in ("PiercesCharacters", "PiercesEnvironment", "PassesEnvironment", "PiercesEnvironmentLikeButter")), n)
            for n, _, lg in P] + [(1.0, x) for x, ks in st.items() if "pierce" in ks]
    f["pierce"] = (sum(v for v, _ in pier), best(pier)[1])
    f["bounce"] = best([(_num(lg, "MaxDistanceBounces") + (lg.get("IsBouncing") == "true") + _num(lg, "DistanceAddFromBounce") / 1000, n) for n, _, lg in P])
    f["destroys"] = best([(1.0, n) for n, lg in A if "true" in (lg.get("DestroysEnvironment"), lg.get("DestroysDecorations"), lg.get("DestroysOnlyBushes"))]
                         + [(1.0, n) for n, _, lg in P if lg.get("PiercesEnvironmentLikeButter") == "true"])
    push = [(_num(lg, "PushbackStrength"), n) for n, _, lg in P] + [(_num(lg, "PushbackStrength"), n) for n, lg in A if lg.get("Type") != "EdgeCrossing"]
    cp = _num(s, "OverchargedChargePushback") if tr.get("hyper") and s.get("OverchargedChargePushback") else _num(s, "ChargePushback")
    push.append((cp, "ChargePushback"))
    pp = [(v, n) for v, n in push if v > 0]; f["push"] = (sum(v for v, _ in pp), best(pp)[1])   # summed: a second pushing explosion counts
    f["pull"] = best([(-v, n) for v, n in push if v < 0])
    for k in ("slow", "stun", "silence", "fear", "shield", "invisible"):
        f[k] = best([(1.0, x) for x, ks in st.items() if k in ks] + [(_num(lg, "StunTicks") if k == "stun" else 0.0, n) for n, lg in A]
                    + [(_num(lg, "StunLengthMS") if k == "stun" else _num(lg, "SilenceDurationMS") if k == "silence" else 0.0, n) for n, _, lg in P])
    f["shield"] = best([f["shield"]] + [(_num(lg, "MaxOverHeal") + _num(lg, "OverHealTicks"), n) for n, lg in A] + [(_num(s, "ConsumableShieldValue"), "ConsumableShieldValue")])
    boom = lambda lg: 2.0 if _num(lg, "BoomerangType") > 0 else 1.0   # a returning projectile hits again
    f["heal"] = best([(1.0, n) for n, lg in A if lg.get("Type") in HEAL_TYPES]
                     + [((_num(lg, "HealOwnPercent") + _num(lg, "LifeStealPercent")) * boom(lg), n) for n, _, lg in P]
                     + [(_num(s, "HealSelfOnActivationPower"), "HealSelfOnActivationPower")] + [(1.0, x) for x, ks in st.items() if "heal" in ks])
    dmg = [(_num(lg, "Damage") or _num(s, "Damage"), n) for n, lg in A if lg.get("Type") in DMG_AREAS]   # no Damage column: the skill's
    dmg += [(_num(s, "Damage") * boom(lg), n) for n, _, lg in P[:max(1, top)]] or [(_num(s, "Damage"), "Damage")]
    dmg += [(_num(s, "Damage"), n) for n in ba] + [(1.0, x) for x, ks in st.items() if "dot" in ks]
    dmg += [(_num(c, "AutoAttackDamage") + _num(_hd_rows()["skill"].get(c.get("WeaponSkill"), {}), "Damage"), n) for n, c in C]
    f["damage"] = (sum(v for v, _ in dmg), best(dmg)[1])
    f["dot"] = best([(1.0, n) for n, lg in A if lg.get("Type") in DMG_AREAS and _num(lg, "Damage") > 0 and _num(lg, "TimeMs") > 1000]
                    + [(1.0, x) for x, ks in st.items() if "dot" in ks])
    f["hp"] = best([(_num(c, "Hitpoints"), n) for n, c in C])
    f["spray"] = best([(1.0, n) for n, lg in A if lg.get("Type") == "BulletExplosion"] + [(_num(s, "Spread") / 100, "Spread")])
    f["new_area"] = (float(len(A)), A[-1][0] if A else "")
    return f


def _hd_skills(name):
    """(normal (name, row), hypercharged (name, row)) of the brawler whose card it is (its own super, not START_FORM's)"""
    T = _tables(); n = T["char"][name].get("UltimateSkill", "")
    return (n, T["skill"].get(n, {})), hyper_skill(name)


def check_claims(name):
    """the brawler's description claims, each checked against the tables -> [dict(feature, words, data, why, normal, hyper,
    row, card)]: data_ok (the hypercharged rows have more of it; or no row does but the card's own code type carries it:
    card=True, the host runs it only if libg's card code survived), data_contradicts (the tables carry the feature, the
    hypercharged rows have no more of it and the card is a plain overcharge_default / one whose code is for another feature),
    no_data (not a table feature, or only a brawler-specific card type's code, e.g. overcharge_sniper)"""
    (nn, ns), (hn, hs) = _hd_skills(name); c = hyper_card(name); ctype = c.get("Type", "")
    tn = effect_tree(nn, ns); th = effect_tree(hn, hs, hyper=True); th["hyper"] = True
    fn, fh = tree_features(tn), tree_features(th); out = []
    for feat, words in desc_claims(hyper_desc(name)):
        r = {"feature": feat, "words": words, "card": False, "row": ""}
        if feat in fn:
            vn, vh = fn[feat][0], fh[feat][0]; r.update(normal=round(vn, 2), hyper=round(vh, 2), row=fh[feat][1])
            if vh > vn: r.update(data="data_ok", why="%s %g -> %g (%s)" % (feat, vn, vh, fh[feat][1]))
            elif feat in HDESC_CARD.get(ctype, ()):
                r.update(data="data_ok", card=True, why="no row change; card %s %s" % (ctype, "/".join(c.get(k) for k in ("Value", "Value2", "Value3") if c.get(k)) or "-"))
            elif ctype in ("overcharge_default", "") or ctype in HDESC_CARD:
                r.update(data="data_contradicts", why="%s %g -> %g: the hypercharged rows have no more of it (card %s)" % (feat, vn, vh, ctype or "none"))
            else:
                r.update(data="no_data", card=True, why="%s %g -> %g; left to the card's own code %s" % (feat, vn, vh, ctype))
        else:
            r.update(data="no_data", why="not a table feature" + (" (card %s)" % ctype if ctype not in ("overcharge_default", "") else ""),
                     card=ctype not in ("overcharge_default", ""))
        out.append(r)
    return out


def _live_m(rows, name):
    r = rows.get(name)
    if not r or not r.get("attempts"): return None
    return next((a["m"] for a in r["attempts"] if a["class"] == r["class"]), r["attempts"][0]["m"])


def live_claim(claim, mh, mn, name):
    """one claim vs the live audits: mh = the hypercharged run's measurements (super_audit_hyper.json best attempt), mn = the
    normal run's (super_audit.json) or None -> (live_ok / live_wrong / live_unchecked, why). Without a normal run, a count
    compares with the hypercharged table count, and a damage / push / heal the normal super's tables do not expect compares
    with 0. An equal damage with the target dead in both runs is unchecked (its HP caps the measure)"""
    fld = HDESC_LIVE.get(claim["feature"])
    if not fld: return "live_unchecked", "no recorded field"
    if not mh: return "live_unchecked", "no hypercharged run"
    if not mh.get("consumed") or not mh.get("hyper_cast"): return "live_unchecked", "super not cast hypercharged"
    if fld == "heal" and not mh.get("pre_damaged"): return "live_unchecked", "heal not testable (pre-damage missed)"
    n_obj = lambda m: sum(len(m.get(k, [])) for k in ("projectiles", "items", "summons", "areas"))
    # children: a split's parts are projectiles or, from a BulletExplosion area's BulletExplosionItem, items (Tick's minimines)
    get = {"objects": n_obj, "projectiles": lambda m: len(m.get("projectiles", [])),
           "children": lambda m: len(m.get("projectiles", [])) + len(m.get("items", [])), "damage": lambda m: m.get("damage", 0),
           "push": lambda m: m.get("push", 0), "pull": lambda m: m.get("pull", 0), "heal": lambda m: m.get("heal", 0)}[fld]
    vh = get(mh)
    if fld == "pull":   # the normal super never pulls: judged on the hypercharged run alone
        return ("live_ok" if vh >= PUSH_MIN else "live_wrong"), "target pulled %d u nearer the shooter" % vh
    if mn is not None and mn.get("consumed"):
        vn = get(mn); why = "%s %g -> %g (normal run -> hypercharged run)" % (fld, vn, vh)
        if fld == "heal" and vh == vn: return "live_unchecked", why + ": equal, capped by the pre-damage"
        if fld == "damage" and vh == vn and mh.get("target_dead") and mn.get("target_dead"):
            return "live_unchecked", why + ": equal, the target died in both runs (capped by its HP)"
        if vh == vn == 0: return "live_unchecked", why + ": none in either run (the setup does not reach it)"
        return ("live_ok" if vh > vn else "live_wrong"), why
    ex = expected(name)["expect"]
    if fld in ("damage", "push", "pull", "heal") and fld not in ex:
        return ("live_ok" if vh > {"damage": 0, "push": PUSH_MIN, "pull": PUSH_MIN, "heal": HEAL_MIN}[fld] - (fld == "damage") else "live_wrong",
                "%s %g (the normal super's tables expect none)" % (fld, vh))
    if fld == "objects" and claim.get("hyper"):
        return ("live_ok" if n_obj(mh) >= claim["hyper"] else "live_wrong"), "%d objects seen, hypercharged tables %g" % (n_obj(mh), claim["hyper"])
    if fld in ("projectiles", "children") and claim.get("hyper", 0) > claim.get("normal", 0):
        top = len([p for p in (hyper_skill(name)[1].get("Projectiles") or "").split(";") if p]) * max(1.0, _num(hyper_skill(name)[1], "NumBulletsInOneAttack"))
        return ("live_ok" if vh > top else "live_wrong"), "%d %s seen, %g fired (children expected)" % (vh, fld, top)
    return "live_unchecked", "no normal run (super_audit.json) to compare %s with" % fld


def hyper_desc_report(live_dirs=()):
    """per brawler with a hypercharge card: its description, claims with the table result and the live result -> rows"""
    from realgame import env_v5
    def load(stem):
        for d in live_dirs:
            p = os.path.join(d, stem + ".json")
            if d and os.path.exists(p): return {r["name"]: r for r in json.load(open(p)).get("brawlers", [])}, p
        return {}, None
    hyp, hp = load("super_audit_hyper"); nor, np_ = load("super_audit")
    rows = []
    names = set(env_v5.hyper_brawlers()) | set(env_v5.heroes()) | set(env_v5.forms())
    for b in sorted(names, key=lambda x: (display(x), x)):
        own = hyper_owner(b); lc = (hyp.get(b) or {}).get("class", "not_run")
        if own != b:   # no card of its own: a form (described under its brawler) or no hypercharge at all (no_hyper)
            rows.append({"name": b, "display": display(b), "card": "", "card_type": "", "skill": "", "claims": [],
                         "desc": "form of %s: described under it" % own if own else "no hypercharge card",
                         "status": "form" if own else "no_hyper", "live_class": lc if own or lc == "not_run" else "no_hyper"})
            continue
        cl = check_claims(b); mh, mn = _live_m(hyp, b), _live_m(nor, b)
        for c in cl: c["live"], c["live_why"] = live_claim(c, mh, mn, b)
        rows.append({"name": b, "display": display(b), "card": hyper_card(b).get("Name", ""), "card_type": hyper_card(b).get("Type", ""),
                     "desc": hyper_desc(b), "skill": _hd_skills(b)[1][0], "claims": cl, "status": "card", "live_class": lc})
    return rows, {"hyper_json": hp, "normal_json": np_}


def hyper_desc_markdown(rows, src):
    cnt = collections.Counter(c["data"] for r in rows for c in r["claims"]); lc = collections.Counter(c["live"] for r in rows for c in r["claims"])
    L = ["# Hypercharge descriptions vs data (issue #56)", "",
         "Each brawler's hypercharge text (texts.csv <card TID>_DESC) as claims (`desc_claims`), checked against the tables (normal "
         "super's effect rows vs the hypercharged super's, `check_claims`) and the live audits (`live_claim`: %s vs %s). "
         "card = only the card's own code type carries it (the host runs it only if libg kept that code)." %
         (src.get("hyper_json") or "no super_audit_hyper.json", src.get("normal_json") or "no super_audit.json"), "",
         "Claims: " + ", ".join("%s %d" % kv for kv in sorted(cnt.items())) + "; live: " + ", ".join("%s %d" % kv for kv in sorted(lc.items())), ""]
    bad = [r for r in rows if any(c["data"] == "data_contradicts" or c["live"] == "live_wrong" for c in r["claims"])]
    L += ["## Contradicted by the data or wrong live (%d)" % len(bad), ""]
    line = lambda c: "%s [%s%s, %s]: %s; %s" % (c["feature"], c["data"], " card" if c["card"] else "", c["live"], c["why"], c["live_why"])
    for r in bad:
        L.append("- **%s** (`%s`, %s, live %s): \"%s\"" % (r["display"], r["name"], r["card_type"], r["live_class"], r["desc"]))
        L += ["  - " + line(c) for c in r["claims"] if c["data"] == "data_contradicts" or c["live"] == "live_wrong"]
    nh = [r for r in rows if r["status"] != "card"]
    L += ["", "## No card of their own (%d)" % len(nh), ""] + ["- %s (`%s`): %s, live %s" % (r["display"], r["name"], r["desc"], r["live_class"]) for r in nh]
    L += ["", "## All brawlers with a card", ""]
    for r in rows:
        if r["status"] != "card": continue
        L.append("- %s (`%s`, %s): %s" % (r["display"], r["name"], r["card_type"], "; ".join(
            "%s %s%s/%s" % (c["feature"], c["data"].replace("data_", ""), "(card)" if c["card"] else "", c["live"].replace("live_", "")) for c in r["claims"])))
    return "\n".join(L)


def hyper_desc_main(out, live):
    rows, src = hyper_desc_report([d for d in (live, out, os.environ.get("SIM_WORK", "work")) if d])
    os.makedirs(out, exist_ok=True)
    json.dump({"meta": {**src, "time": time.strftime("%F %T")}, "brawlers": rows}, open(os.path.join(out, "super_audit_hyper_desc.json"), "w"), indent=1)
    md = hyper_desc_markdown(rows, src); open(os.path.join(out, "super_audit_hyper_desc.md"), "w").write(md + "\n")
    cnt = collections.Counter(c["data"] for r in rows for c in r["claims"]); lc = collections.Counter(c["live"] for r in rows for c in r["claims"])
    print("hyper-desc: %d brawlers, %d claims: %s; live: %s; wrote %s/super_audit_hyper_desc.md / .json" % (
        len(rows), sum(cnt.values()), dict(cnt), dict(lc), out))


# ------------------------------------------------------------------ self-check
CHECK_BASE = dict(spawned=True, filled=True, consumed=True, damage=0, move=0, push=0, heal=0, pre_damaged=True, projectiles=[],
                  summons=[], areas=[], items=[], changed=False, leaping=False, foreign_near=False)


def _cm(**k):
    """a synthetic measurement for the self-check: CHECK_BASE with k over it"""
    return dict(CHECK_BASE, **k)


def _gadget_census():
    """(kind -> count of the enabled gadget cards, accessories row name -> kind)"""
    gs = all_gadgets()
    return collections.Counter(k for g in gs.values() for _, _, k in g), {n: k for g in gs.values() for _, n, k in g}


def _check_judging():
    """classification, descriptions, next-attack reading, hypercharge claims and the live comparison on synthetic data"""
    m = _cm
    assert classify(m(), ["damage"])[0] == "no_effect"
    assert classify(m(push=300, pull=300), ["pull"])[0] == "works" and classify(m(push=780), ["pull"])[:2] == ("partial", ["pull"])   # El Primo hyper: a push is not a pull
    assert classify(m(consumed=False, damage=500), ["damage"])[0] == "not_fired"
    assert classify(m(spawned=False), ["damage"])[0] == "not_fired"
    assert classify({"crashed": True}, ["damage"])[0] == "crash"
    sd = lambda **k: super_dist({"charge": False, "range": 3000.0, **k}, 600.0)
    assert sd() == 0.2 and sd(charge=True) == 0.3 and sd(charge=True, land=True) == 0.2 and sd(ring=600.0) == 0.4 and sd(range=500.0) == 1.0
    assert classify(m(damage=900, projectiles=["P"]), ["projectile", "damage"])[0] == "works"
    c, miss, seen = classify(m(projectiles=["P"]), ["projectile", "damage"])
    assert c == "partial" and miss == ["damage"] and seen == {"projectile"}
    c, miss, _ = classify(m(move=2100, damage=1960), ["move", "damage", "push", "area"])   # Bull: env charge, no pushback
    assert c == "partial" and miss == ["push", "area"]
    assert classify(m(move=MOVE_MIN - 1), ["move"])[0] == "no_effect" and classify(m(leaping=True), ["move"])[0] == "works"
    assert classify(m(push=PUSH_MIN), ["push"])[0] == "works" and classify(m(push=PUSH_MIN - 1), ["push"])[0] == "no_effect"
    assert classify(m(summons=["ShamanPet"], projectiles=["X"]), ["projectile", "summon"])[0] == "works"
    assert classify(m(areas=[{"name": "A", "radius": 300}]), ["area"])[0] == "works"
    assert classify(m(items=["BoxOfBombs"], move=2000), ["move", "item"])[0] == "works"
    assert classify(m(changed=True), ["change"])[0] == "works"
    assert classify(m(), [])[0] == "unverified" and classify(m(damage=5), [])[0] == "unverified"
    # heal: only checked when the pre-damage landed
    assert classify(m(heal=HEAL_MIN, damage=10, projectiles=["P"]), ["projectile", "damage", "heal"])[0] == "works"
    assert classify(m(damage=10, projectiles=["P"]), ["projectile", "damage", "heal"])[0] == "partial"
    assert classify(m(pre_damaged=False, damage=10, projectiles=["P"]), ["projectile", "damage", "heal"])[0] == "works"
    assert classify(m(pre_damaged=False), ["heal"])[0] == "unverified"
    # damage next to a foreign summon is not counted
    assert classify(m(damage=800, foreign_near=True), ["damage"])[0] == "no_effect"
    # --hyper: the host's hypercharged cast and a hypercharged-only effect
    assert classify(m(projectiles=["P"], hyper_cast=True, hyper_seen=["P"]), ["projectile", "hyper_cast", "hyper"])[0] == "works"
    c, miss, _ = classify(m(projectiles=["P"]), ["projectile", "hyper_cast", "hyper"])
    assert c == "partial" and miss == ["hyper_cast", "hyper"]
    assert "hypercharged super cast (S)" in describe(m(hyper_on=True, hyper_cast=True, hyper_skill="S"))
    assert "hypercharge OFF" in describe(m(hyper_on=False, hyper_skill=""))
    # --gadget next: first attack modified, second plain (projectile names and first-seen ticks)
    nx = {"sub": 2, "proj": "Gp"}
    pj = {1: ("Gp", 6, 900.0), 2: ("Wp", NEXT_T2 + 4, 900.0)}
    assert next_seen(m(pj=pj, d=800), nx) == ["next_proj", "once"]
    assert next_seen(m(pj={1: ("Gp", 6, 900.0), 2: ("Gp", NEXT_T2 + 4, 900.0)}, d=800), nx) == ["next_proj"]
    assert next_seen(m(pj={1: ("Wp", 6, 900.0)}, d=800), nx) == []
    assert next_seen(m(pj={i: ("Wp", 6, 0.0) for i in range(3)}, d=800), {"sub": 14, "n": 3}) == ["multi"]
    assert next_seen(m(pj={1: ("Wp", 6, 1300.0)}, d=800), {"sub": 16}) == ["pierce"] and next_seen(m(pj={1: ("Wp", 6, 900.0)}, d=800), {"sub": 16}) == []
    assert next_seen(m(move=200), {"sub": 15}) == ["recoil"] and next_seen(m(ar={5: ("A", 8)}), {"sub": 21, "area": "A"}) == ["next_area"]
    assert next_seen(m(pj={1: ("Wp", 6, 900.0)}, thp0=3000, thp_t2=3000), {"sub": 24}) == ["pass"]
    assert next_seen(m(pj={1: ("Wp", 6, 900.0)}, thp0=3000, thp_t2=2000), {"sub": 24}) == []
    assert classify(m(damage=500, next_seen=["next_proj", "once"]), ["next_proj", "damage", "once"])[0] == "works"
    assert "next attack: next_proj; second attack: plain" in describe(m(next_seen=["next_proj", "once"]))
    # --hyper: a brawler with no hypercharge card is no_hyper once its super fired, not partial
    assert classify(m(projectiles=["P"]), ["projectile"], no_hyper=True)[0] == "no_hyper"
    assert classify(m(consumed=False), ["projectile"], no_hyper=True)[0] == "not_fired" and best([{"class": "no_hyper"}, {"class": "not_fired"}])["class"] == "no_hyper"
    # --hyper-desc: the description claim parser (pure) and the live comparison
    fs = lambda t: [f for f, _ in desc_claims(t)]
    assert fs("Piper drops even more bombs as she departs at an increased speed! She also destroys terrain when she lands.") == ["count", "speed", "destroys"]
    assert fs("Belle's spotting shot automatically follows the closest target") == ["homing"]
    assert fs("Bibi's bouncing ball splits when hitting an enemy") == ["split"]   # "bouncing ball" is its name, not a bounce claim
    assert fs("Stick Around has 20% larger area.") == ["radius"] and fs("Bo's Super deploys 5 mines instead of 3.") == ["count"]
    assert fs("Kenji pulls nearby enemies to the middle of his Super") == ["pull"] and fs("Leon stays invisible while attacking his enemies.") == ["invisible"]
    assert fs("Jessie's turret has 50% more health and deals 20% more damage.") == ["damage", "hp"]   # "health" is not a heal claim
    assert fs("Trunk's Super causes them to leave ants on enemies which deal damage over time.") == ["dot"] and fs("Jae is boosted.") == ["other"]
    assert desc_claims("") == []
    hm = m(hyper_cast=True, items=["B"] * 7, damage=900, push=0)
    assert live_claim({"feature": "count"}, hm, m(items=["B"] * 5), "x")[0] == "live_ok"
    assert live_claim({"feature": "count"}, hm, m(items=["B"] * 7), "x")[0] == "live_wrong"
    assert live_claim({"feature": "pull"}, hm, m(push=780), "x")[0] == "live_wrong" and live_claim({"feature": "radius"}, hm, None, "x")[0] == "live_unchecked"
    assert live_claim({"feature": "pull"}, m(hyper_cast=True, push=300, pull=300), m(push=780), "x")[0] == "live_ok"
    assert live_claim({"feature": "push"}, hm, m(), "x")[0] == "live_unchecked"           # nothing in either run: the setup does not reach it
    assert live_claim({"feature": "damage"}, m(hyper_cast=True, damage=7400, target_dead=True), m(damage=7400, target_dead=True), "x")[0] == "live_unchecked"   # Grom: both kill the filler
    assert live_claim({"feature": "damage"}, m(hyper_cast=True, damage=7400), m(damage=7400), "x")[0] == "live_wrong"
    assert live_claim({"feature": "count"}, m(items=["B"]), m(), "x") == ("live_unchecked", "super not cast hypercharged")
    assert live_claim({"feature": "split"}, m(hyper_cast=True, projectiles=["P"], items=["M"] * 6), m(projectiles=["P"]), "x")[0] == "live_ok"   # Tick's minimines
    # best attempt, descriptions, checklist
    at = [{"class": "no_effect"}, {"class": "works"}]
    assert best(at)["class"] == "works" and best([{"class": "crash"}, {"class": "not_fired"}])["class"] == "not_fired"
    d = describe(m(damage=1960, move=2100, areas=[{"name": "BullSlowArea", "radius": 300}], expect=["move"]), ["push"])
    assert "1960 damage" in d and "moved 2100" in d and "BullSlowArea r300" in d and d.endswith("missing: push"), d
    assert describe(m(consumed=False, attack=True)) == "attack ammo not used"
    assert describe(m(consumed=False)) == "super charge not consumed" and "not testable" in describe(m(pre_damaged=False, expect=["heal"]))
    rows = [{"name": "BullDude", "display": "Bull", "kind": "Charge 1", "class": "partial", "what": d},
            {"name": "Shaman", "display": "Nita", "kind": "Attack: summon", "class": "works", "what": "summons: ShamanPet"},
            {"name": "Rosa", "display": "Rosa", "kind": "Shield", "class": "unverified", "what": "nothing seen"}]
    md = markdown(rows)
    assert "- [ ] Bull (`BullDude`, Charge 1): partial: " in md and "- [x] Nita (`Shaman`, Attack: summon): works (summons: ShamanPet)" in md
    assert md.index("## works") < md.index("## partial") < md.index("## unverified") and "Totals: works 1, partial 1, unverified 1" in md
    assert "hide" in observed(m(seen0=True, seen1=False)) and "hide" not in observed(m(seen0=False, seen1=False))
    assert "boost" in observed(m(boost_base=0.5, boost_ratio=1.5)) and "boost" not in observed(m(boost_base=0.5, boost_ratio=1.1))
    assert classify(m(projectiles=["P"], boost_capped=True), ["projectile", "boost"])[0] == "works"
    assert "not testable" in describe(m(projectiles=["P"], boost_capped=True, expect=["boost"]))
    assert "float" in observed(m(pre_hit=900, float_hit=0)) and "float" not in observed(m(pre_hit=900, float_hit=900))
    assert "heal" not in observed(m(heal=300, heal_min=480)) and "heal" in observed(m(heal=600, heal_min=480))
    assert "reactivate" in observed(m(again_n=16, move_n=18)) and "reactivate" not in observed(m(again_n=16, move_n=62))
    assert "reactivate" not in observed(m(again_n=16, move_n=10)) and "reactivate" not in observed(m(again_n=16))


def _check_supers(hs):
    """the supers, hypercharged supers and main attacks the tables give; the hypercharge description claims"""
    from realgame import env_v5
    inf = {h: expected(h) for h in hs}
    b = inf["BullDude"]
    assert b["type"] == "Charge" and b["kind"] == "Charge 1" and {"move", "damage", "push"} <= set(b["expect"]) and b["range"] == 3300, b
    assert {"projectile", "summon"} <= set(inf["Shaman"]["expect"]) and "damage" not in inf["Shaman"]["expect"]
    assert inf["Sniper"]["expect"] == ["move", "item"], inf["Sniper"]            # leap: bombs at the start, no target damage
    assert {"projectile", "area", "damage"} <= set(inf["TntDude"]["expect"])
    assert "heal" in inf["DeadMariachi"]["expect"] and inf["Rosa"]["expect"] == [] and "change" in inf["CannonGirlSmall"]["expect"]
    assert inf["MechaDude"]["skill"] == "MechaDudeBigUlti" and "damage" in inf["MechaDude"]["expect"]   # Meg starts in her mech
    assert all(i["range"] > 0 and i["skill"] for i in inf.values())
    assert inf["Gladiator"]["expect"] == ["move", "area", "damage"] and any("EdgeCrossing" in x for x in inf["Gladiator"]["notes"]), inf["Gladiator"]
    assert inf["Gladiator"]["edge_walk"] == EDGE_WALK and inf["Gladiator"]["watch"] == EDGE_WATCH and "recast" not in inf["Gladiator"]
    gg = expected("Daredevil")   # Gigi: no hit on arrival; the recast (BlinkReturn) hits where she leaves
    assert gg["recast"] == RECAST_T and "damage" in gg["expect"] and "edge_walk" not in gg, gg
    assert "recast" not in expected("Daredevil", hyper=True) and "edge_walk" not in expected("Gladiator", hyper=True)
    assert EDGE_WALK[1] <= EDGE_WATCH <= 100 and RECAST_T < RECAST_WATCH and RECAST_T - 17 < 60   # ring 100 ticks, window 60
    assert not any(inf[h].get("recast") or inf[h].get("edge_walk") for h in inf if h not in ("Gladiator", "Daredevil")), \
        [h for h in inf if inf[h].get("recast") or inf[h].get("edge_walk")]
    assert inf["ShieldTank"]["post_hit"] == POST_HIT_SHIELD and inf["BullDude"]["post_hit"] == 0
    iid = {r[next(iter(r))]: 18000000 + i for i, r in enumerate(_tables()["rows"][18])}
    assert is_trap(iid["Mine"]) and is_trap(iid["OverchargedMine"]) and not is_trap(iid["BoxOfMines"]) and not is_trap(iid["ClusterMine"])
    assert "MechaDudeBig" in inf and len(env_v5.forms()) == 9 and "MechaDudeBig" not in env_v5.heroes()   # forms audited, never picked
    assert display("BullDude") == "Bull" and data_name(16000000 + list(_tables()["char"]).index("BullDude")) == "BullDude"
    hy = {h: expected(h, hyper=True) for h in ("Jester", "Beamer", "Twins", "Skater", "Domain", "Dancer", "MechaDudeBig", "ShotgunGirl", "PowerLeveler")}
    lh = expected("Luchador", hyper=True)   # El Primo's hypercharged landing pulls
    assert "pull" in lh["expect"] and "push" not in lh["expect"] and "push" in inf["Luchador"]["expect"], lh["expect"]
    assert hy["Jester"]["skill"] == "JesterOverchargedUlti" and "ChesterOverchargedUltiProjectile" in hy["Jester"]["hyper_names"]
    assert {"TwinsHCUltiProjectile", "TwinsPetHyper"} <= set(hy["Twins"]["hyper_names"]) and hy["Twins"]["own_skill"]
    assert hy["Skater"]["hyper_names"] == ["SkaterUltiLandingOvercharged"] and "hyper" in hy["Skater"]["expect"]
    assert hy["Domain"]["hyper_names"] == [] and "hyper" not in hy["Domain"]["expect"] and "hyper_cast" in hy["Domain"]["expect"]
    assert hy["PowerLeveler"]["skill"] == "PowerLevelerUltiOvercharged" and not hy["PowerLeveler"]["own_skill"]
    assert hy["ShotgunGirl"]["skill"] == "ShotgunGirlUlti" and "hyper_cast" in hy["ShotgunGirl"]["expect"]
    assert "hyper_cast" not in inf["Jester"]["expect"]
    at = {h: expected(h, attack=True) for h in ("ShotgunGirl", "TntDude", "Undertaker", "MechaDude", "Rock")}   # --attack: WeaponSkill
    assert at["ShotgunGirl"]["skill"] == "ShotgunGirlWeapon" and at["ShotgunGirl"]["expect"] == ["projectile", "damage"], at["ShotgunGirl"]
    assert at["TntDude"]["throw"] and not at["ShotgunGirl"]["throw"] and {"move", "damage"} <= set(at["Undertaker"]["expect"])
    assert at["MechaDude"]["skill"] == _tables()["char"]["MechaDudeBig"]["WeaponSkill"] and at["Rock"]["expect"] == [], at["Rock"]
    assert hyper_owner("Sniper") == "Sniper" and hyper_owner("MechaDudeBig") == "MechaDude" and hyper_owner("GeishaTransformed") == "Geisha"
    assert hyper_owner("FutureGirl") is None and hyper_owner("KatanaKid") is None and hyper_owner("SuperNovaCactus") is None
    assert expected("FutureGirl", hyper=True).get("no_hyper") and "hyper_cast" not in expected("FutureGirl", hyper=True)["expect"]
    assert not expected("GeishaTransformed", hyper=True).get("no_hyper") and "hyper_cast" in expected("GeishaTransformed", hyper=True)["expect"]
    assert hyper_desc("Sniper").startswith("Piper drops even more bombs") and hyper_desc("Knight") == "Little Helper spawns 5 more rats!"
    cc = {c["feature"]: c for c in check_claims("Sniper")}   # box Value 4 -> 6; the speed and the terrain are the card's own code
    assert cc["count"]["data"] == "data_ok" and "4 -> 6" in cc["count"]["why"] and cc["speed"]["data"] == "no_data" and cc["destroys"]["card"]
    assert [c["data"] for c in check_claims("ElectroSniper")] == ["data_ok"]   # TravelType 4
    k = check_claims("Knight")[0]; assert k["data"] == "data_ok" and k["card"], k   # overcharge_more_pets 5: no row change
    assert {c["feature"]: c["data"] for c in check_claims("Luchador")}["pull"] == "data_ok"   # OverchargedChargePushback -100
    assert all(c["data"] in ("data_ok", "data_contradicts", "no_data") for b in env_v5.hyper_brawlers() for c in check_claims(b))


def _check_gadgets():
    """the gadget kinds (gadget.c's coverage), the area / shot / repeat / next rows and issue #64's shot effects"""
    m = _cm
    ag = area_gadgets()   # --gadget: the host's AREA gadgets, Rosa's WallSpawn left out
    assert {"Barkeep", "DeadMariachi", "Ghost", "Domain", "Meeple", "KickerDude"} <= set(ag) and "Rosa" not in ag, sorted(ag)
    assert all(c // 1000000 == 23 for c, _ in ag.values())
    eb = expected_gadget("ClusterBombDude")   # Tick's: the host also gives the 50 % shield, which observed() cannot see
    assert "ClusterBombDude" in ag and eb["skill"] == "ClusterBombDude_Explosion" and {"area", "damage", "push"} <= set(eb["expect"]) and eb["delay"] == 20, eb
    assert expected_gadget("DeadMariachi")["expect"] == ["area", "heal"] and expected_gadget("Ghost")["expect"] == ["area"]
    kinds, nk = _gadget_census()   # gadget.c's coverage of the enabled cards
    from realgame import v70_port   # Cosmo's / Vince's 4 gadgets once ported: 3 throws (SHOT) and Metamothosis (AREA)
    from nbpc import diversity as D
    kit = sum(n in {r["Name"] for r in D._rows("cards.csv")} for n in v70_port.KIT_CARDS if "_gadget_" in n)
    assert sum(kinds.values()) == 213 + kit and kinds["shot"] == 33 + 3 * (kit == 4) and kinds["repeat"] == 8 and "spin" not in kinds, kinds
    dr, fa, be, am = (_expected_gadget(n, k) for n, k in (("BarrelBot", 0), ("KickerDude", 0), ("BeeSniper", 1), ("FireDude", 0)))   # issue #63
    assert dr["expect"] == ["projectile", "damage", "recharge"] and dr["recharge_hit"] == 0.25 and "watch" not in dr, dr
    assert fa["watch"] == 108 and "recharge" not in fa["expect"], fa   # 7 x 2 ticks + (900 + 800 + 2000) / 50 + 20
    assert be["watch"] == 113 and "dist_f" not in be, be               # 4 x 4 ticks + SteerLifeTime 97
    assert am["range"] == 800 and am["dist_f"] == (1.0, 1.0) and am["on_ring"] and am["watch"] == 100, am
    assert expected("ClusterBombDude", attack=True)["watch"] == 94 and "watch" not in expected("ShotgunGirl", attack=True)   # 900 + 800 + 2000 ms
    assert classify(m(damage=600, projectiles=["P"], recharge=1000, recharge_need=900), dr["expect"])[0] == "works"
    assert classify(m(damage=600, projectiles=["P"], recharge=0, recharge_need=900), dr["expect"])[:2] == ("partial", ["recharge"])
    assert kinds["item"] == 2 and kinds["heal_now"] == 2 and kinds["super"] == 2 and kinds["skill_area"] == 2, kinds   # Gale's WindWall: item
    assert kinds["next"] == 16 and kinds["status"] == 13 and kinds["shield"] == 2, kinds   # issue #46 batches 1-2
    assert nk["FishTank_Slow"] is None and nk["FishTank_Shield"] == "shield", nk   # issue #46 review: Hank's slow masked
    assert nk["CrossBomber_Burst"] is None and nk["StickyBomb_Range"] == "next" and nk["Silencer_BigProjectiles"] == "next" and nk["Whirlwind_Fly"] is None, nk
    sk = expected_gadget("Skater", 1)   # slot 0 is Ollie's jump (DASH) since issue #46 batch 4
    assert sk["gadget_kind"] == "next" and sk["expect"][:3] == ["next_proj", "damage", "once"] and sk["follow"] == [NEXT_T1, NEXT_T2], sk
    assert "push" not in expected_gadget("JetpackGirl", 1)["expect"] and "recoil" in expected_gadget("JetpackGirl", 1)["expect"]
    assert expected_gadget("SnakeOil")["next"] == {"sub": 14, "n": 3} and expected_gadget("Reviver")["next"]["area"] == "ReviverDamageAreaDoubleHeal"
    assert "damage" not in _expected_gadget("Reviver")["expect"] and "damage" in _expected_gadget("Reviver", 1)["expect"]
    assert nk["FishTank_Shield"] == nk["IceDude_Freeze"] == "shield" and nk["ClusterBombDude_Explosion"] == "area", nk
    assert nk["ShieldTank_Heal"] == "area" and nk["RopeDude_WeakUlti"] == "super" and nk["Sandstorm_Sleep"] == "status", nk
    assert nk["Samurai_OneAttackOnly"] is None and nk["Crab_DoubleTokens"] is None and nk["Digger_Treasure"] == "status", nk
    assert expected_gadget("ShieldTank")["expect"][:2] == ["area", "heal"] and "ShieldTank" in area_gadgets()
    assert audit_gadgets(0)["Gunslinger"][1] == "Gunslinger_Reload" and audit_gadgets(1)["Gunslinger"][1] == "Gunslinger_BigBullet"
    assert expected_gadget("Gunslinger")["expect"][:1] == ["projectile"] and expected_gadget("Gunslinger")["gadget_kind"] == "shot"
    assert audit_gadgets(0)["HookDude"][2] == "repeat"   # Gene's homing hand: repeat (#54 redo)
    assert not {"BowDude_Totem", "Speedy_Rewind", "HammerDude_Pull", "AssaultShotgun_Bomb", "Ninja_InvisibleArea", "Gladiator_Amp",
                "MagicalGirl_FlyArea"} & set(MASKED)   # issue #64
    bo, le, st, da, mx, fr = (_expected_gadget(n, k) for n, k in (("BowDude", 0), ("Ninja", 1), ("MagicalGirl", 0), ("Gladiator", 0),
                                                                 ("Speedy", 1), ("HammerDude", 1)))
    assert {"summon", "decay", "boost"} <= set(bo["expect"]) and bo["land"] == LAND_NEAR and bo["follow"] == [BOOST_T], bo
    assert "heal" not in expected_gadget("BowDude")["expect"] and "heal" not in expected_gadget("Ninja", 1)["expect"]   # "health" is no heal
    assert "hide" in le["expect"] and le["d_fix"] == HIDE_D and le["hide_t"] == HIDE_T, le
    assert "float" in st["expect"] and st["post_hit"] == FLOAT_T and st["aim_off"] == 90, st
    assert {"item", "heal"} <= set(da["expect"]) and da["pickup"] and da["post_hit"] == PICKUP_HIT, da
    assert {"move", "heal", "reactivate"} <= set(mx["expect"]) and "damage" not in mx["expect"] and mx["rewind"], mx
    assert mx["again"] == REWIND_AGAIN and REWIND_AGAIN + REWIND_EARLY < 60 and not any("reactivation" in x for x in mx["notes"]), mx
    assert "pull" in fr["expect"] and "damage" in fr["expect"], fr


def _check_summons():
    """issue #46 batch 3b: the SUMMON rows, Rico's container, the summon measures (Penny's barrel, Rico's burst)"""
    m = _cm
    kinds, nk = _gadget_census()
    # issue #46 batch 3b: SUMMON (9 rows, each its brawler's first audited gadget) and Rico's container shot
    assert kinds["summon"] == 9 and nk["TrickshotDude_ShootAround"] == "shot" and nk["Crab_DoubleTokens"] is None, kinds
    assert audit_gadgets(0)["Ninja"][1] == "Ninja_Fake" and audit_gadgets(1)["Ninja"][1] == "Ninja_InvisibleArea"
    assert audit_gadgets(0)["TrickshotDude"][1] == "TrickshotDude_ShootAround" and audit_gadgets(1)["TrickshotDude"][1] == "TrickshotDude_BounceHeal"
    sx = {n: _expected_gadget(n) for n in ("ArtilleryDude", "BeeSniper", "CrossBomber", "JetpackGirl", "Roller", "BlackHole",
                                           "Cocooner", "Ruffs", "Ninja", "TrickshotDude")}
    assert sx["ArtilleryDude"]["expect"] == ["summon", "placed", "block"] and sx["ArtilleryDude"]["post_hit"] == BLOCK_T, sx["ArtilleryDude"]
    assert sx["BeeSniper"]["expect"] == ["summon", "placed", "area", "decay", "slow"] and sx["BeeSniper"]["walk"] == "t", sx["BeeSniper"]
    assert sx["CrossBomber"]["expect"] == ["summon", "placed", "area", "decay", "reveal"] and sx["CrossBomber"]["bush"], sx["CrossBomber"]
    assert sx["JetpackGirl"]["expect"] == ["summon", "placed", "area", "decay", "damage"], sx["JetpackGirl"]
    assert sx["Roller"]["expect"] == ["summon", "placed", "area", "decay", "speed"] and sx["Roller"]["walk"] == "s", sx["Roller"]
    assert sx["BlackHole"]["expect"] == ["summon", "placed", "damage", "expire"] and sx["BlackHole"]["life"] == 120, sx["BlackHole"]
    assert sx["BlackHole"]["sum_n"] == 3 and sx["BlackHole"]["place_r"] == 400 + SUM_PLACE_SLACK and sx["BlackHole"]["watch"] == 144
    assert sx["Cocooner"]["expect"] == ["summon", "placed", "decay", "damage"] and sx["Cocooner"]["sum_n"] == 3, sx["Cocooner"]
    assert sx["Ruffs"]["expect"] == ["summon", "placed", "cover_hp"] and sx["Ruffs"]["cover_pct"] == 40, sx["Ruffs"]
    assert sx["Ninja"]["expect"] == ["summon", "placed", "damage"] and sx["Ninja"]["sum_n"] == 1, sx["Ninja"]
    assert "burst" in sx["TrickshotDude"]["expect"] and sx["TrickshotDude"]["burst"] == ("TrickshotDudeGadgetProjectile", 8), sx["TrickshotDude"]
    assert "TrickshotDudeGadgetSkillContainer" in sx["TrickshotDude"]["summons"] and "damage" not in sx["TrickshotDude"]["expect"]
    mm = lambda **k: m(**k)
    assert classify(mm(summons=["S"], placed=True, walk_v=350.0, walk_v0=770, walk_need=-SUM_SLOW_MIN), ["summon", "placed", "slow"])[0] == "works"
    assert classify(mm(summons=["S"], placed=True, walk_v=700.0, walk_v0=770, walk_need=-SUM_SLOW_MIN), ["summon", "placed", "slow"])[1] == ["slow"]
    assert "speed" in observed(mm(walk_v=920.0, walk_v0=720, walk_need=SUM_SPEED_MIN)) and "speed" not in observed(mm(walk_v=760.0, walk_v0=720, walk_need=SUM_SPEED_MIN))
    assert "reveal" in observed(mm(rseen0=False, rseen1=True)) and "reveal" not in observed(mm(rseen0=True, rseen1=True))
    ms = dict(x0=0, y0=0, aim=0.0, max_hp=6000, sum={1: ["RuffsCover", 400, 0, 2400, 2400, 2, 50], 2: ["RuffsCover", 328, 229, 2400, 2400, 2, 50],
                                                     3: ["RuffsCover", 328, -229, 2390, 2390, 2, 50]}, s=0)
    summon_measures(ms, sx["Ruffs"], 50, None, 5); assert ms["placed"] and ms["cover_hp"] and ms["cover_want"] == 2400, ms
    ms["aim"] = 180.0; summon_measures(ms, sx["Ruffs"], 50, None, 5); assert not ms["placed"] and abs(ms["placed_bear"]) == 180, ms   # arc away
    m0 = dict(x0=0, y0=0, aim=0.0, max_hp=6000, sum={k: [sx["Cocooner"]["sum_obj"], 0, 0, 700, 700, 2, 50] for k in (1, 2, 3)}, s=0)
    summon_measures(m0, sx["Cocooner"], 50, None, 5); assert not m0["placed"] and m0["placed_near"] == 0, m0   # a 0 u ring
    m0["sum"] = {1: [sx["Cocooner"]["sum_obj"], 400, 0, 700, 700, 2, 50], 2: [sx["Cocooner"]["sum_obj"], -200, 346, 700, 700, 2, 50], 3: [sx["Cocooner"]["sum_obj"], -200, -346, 700, 700, 2, 50]}
    summon_measures(m0, sx["Cocooner"], 50, None, 5); assert m0["placed"] and "placed_bear" not in m0, m0
    mt = dict(x0=0, y0=0, max_hp=6000, sum={1: ["BlackHolePetGadget", 400, 0, 540, 540, 2, 122]}, s=0)
    summon_measures(mt, sx["BlackHole"], 144, None, 5); assert not mt["placed"] and mt["expire"], mt   # 1 of 3
    mt["sum"][1][6] = 140; summon_measures(mt, sx["BlackHole"], 144, None, 5); assert not mt["expire"], mt
    mb = dict(x0=0, y0=0, max_hp=6000, sum={1: ["SpeedBooster", 100, 0, 1000, 900, 2, 50]}, s=0, walk_tr=[(6, 0, 0), (8, 90, 0), (22, 736, 0)])
    summon_measures(mb, sx["Roller"], 50, None, 5); assert mb["walk_v0"] == 770 and abs(mb["walk_v"] - 920) < 1 and "speed" in observed(mb), mb   # FILLER
    assert kinds["auto_aim"] == 1 and audit_gadgets(0)["Sniper"][1:] == ("Sniper_HandGun", "auto_aim"), kinds
    pa = expected_gadget("Sniper")
    assert pa["expect"] == ["projectile", "damage", "push"] and pa["range"] == 2100 and pa["projectiles"] == ["PiperHandgunProjectile"], pa
    assert audit_gadgets(1)["Barkeep"][1] == "Barkeep_HealPotion" and expected_gadget("ElectroSniper")["expect"][:1] == ["item"]
    eh = _expected_gadget("Barkeep", 1)   # the potion: TargetFriends -> a heal, range Range 10 tiles
    assert eh["gadget_kind"] == "repeat" and eh["expect"] == ["projectile", "heal"] and eh["range"] == 3000, eh
    ed = _expected_gadget("TntDude")   # Dynamike's spin: no Range -> CustomValue4
    assert ed["expect"] == ["projectile", "damage"] and ed["range"] == 700 and ed["projectiles"] == ["TntDudeProjectile"], ed
    assert expected_gadget("BullDude", 1)["gadget_kind"] == "skill_area" and "area" in expected_gadget("BullDude", 1)["expect"]
    eg = expected_gadget("ElectroSniper")   # text effects: damage the data did not give goes to text_expect, the unmeasurable to notes
    assert eg["text_expect"] == ["damage"] and "damage" in eg["expect"] and any("slow" in x for x in eg["notes"]), eg
    assert expected_gadget("DeadMariachi")["text_expect"] == [] and any("not checked live" in x and "slow" in x for x in expected_gadget("Ghost")["notes"])
    assert any("slow, stun" in x for x in expected_gadget("BullDude", 1)["notes"])
    assert eg.get("walk_in") and audit_gadgets(0)["Blower"][1:] == ("Blower_Stopper", "item")   # item gadgets: the target walks in
    fg = expected_gadget("FutureGirl", 1)   # Wendy's grenade: thrown, its areas deal no damage -> its skill's Damage is not expected
    assert "damage" not in fg["expect"] and any("thrown" in x for x in fg["notes"]), fg
    assert "damage" in expected_gadget("AssaultShotgun")["expect"]   # Griff's coins land on a damage area: still expected
    assert expected_gadget("Samurai")["expect"] == ["heal"] and "Splitter" not in audit_gadgets(0)
    mk = dict(x0=0, y0=0, max_hp=3000, sum={1: ["ArtilleryDudeGadgetBarrel", 0, 50, 1500, 900, 2, 50]}, s=0, post_hit=1200)
    sk_ = sx["ArtilleryDude"]["sum_obj"]; mk["sum"][1][0] = sk_
    summon_measures(mk, sx["ArtilleryDude"], 50, None, 5); assert mk["block"] and mk["block_hp"] == [1500, 900], mk   # Penny
    mk["sum"][1][4] = 1500; summon_measures(mk, sx["ArtilleryDude"], 50, None, 5); assert not mk["block"], mk   # untouched barrel
    mk["sum"][1][4] = 900; mk.pop("post_hit"); summon_measures(mk, sx["ArtilleryDude"], 50, None, 5); assert not mk["block"], mk   # no shot
    bn, bk = sx["TrickshotDude"]["burst"]; mu = dict(projectiles={k: bn for k in range(bk)})
    burst_measures(mu, sx["TrickshotDude"]); assert mu["burst"] and mu["burst_n"] == 8 and "burst" in observed(mu), mu   # Rico
    mu["projectiles"] = {k: (bn if k < bk - 1 else "TrickshotDudeGadgetSkillProjectile") for k in range(bk + 2)}
    burst_measures(mu, sx["TrickshotDude"]); assert not mu["burst"] and mu["burst_n"] == bk - 1, mu   # the gadget's own shot not counted


def _check_moves():
    """issue #46 batch 4: the CHARGE and DASH rows and their measures"""
    kinds, nk = _gadget_census()
    # issue #46 batch 4: CHARGE (7 rows) and the DASH rows, each its brawler's first audited gadget
    assert kinds["charge"] == 7 and kinds["dash"] == 7 and nk["InsectMan_Fly"] == "charge" and nk["Maisie_Dash"] == "dash", kinds
    assert audit_gadgets(0)["Speedy"][1] == "Speedy_Dash" and audit_gadgets(1)["Speedy"][1] == "Speedy_Rewind"
    assert audit_gadgets(1)["ShotgunGirl"][1] == "ShotgunGirl_Focus" and audit_gadgets(0)["Crab"][1] == "Crab_Dash"
    cx = {n: _expected_gadget(n) for n in ("Rock", "RocketGirl", "Mender", "Speedy", "ShotgunGirl", "FutureGirl", "InsectMan", "Maisie", "Crab")}
    assert cx["Rock"]["expect"] == ["move", "reach", "area", "damage"] and cx["Rock"]["reach"] == "aim", cx["Rock"]
    assert cx["RocketGirl"]["expect"] == ["move", "reach", "area", "damage", "push"] and cx["RocketGirl"]["d_fix"] == DRAIN_D, cx["RocketGirl"]
    assert cx["Mender"]["expect"] == ["move", "reach", "area", "heal"] and cx["Mender"]["reach"] == 1300 and cx["Mender"]["heal_by"] == HEAL_BY
    assert cx["Speedy"]["expect"] == ["move", "reach", "immune"] and cx["Speedy"]["post_hit"] == IMMUNE_T, cx["Speedy"]
    assert cx["ShotgunGirl"]["expect"] == ["move", "reach", "reload"] and cx["ShotgunGirl"]["reach"] == 800, cx["ShotgunGirl"]
    assert cx["FutureGirl"]["expect"] == ["move", "reach"] and cx["FutureGirl"]["reach"] == 1500, cx["FutureGirl"]
    assert cx["InsectMan"]["expect"] == ["move", "reach", "area", "damage"] and cx["InsectMan"]["reach"] == 1800 and cx["InsectMan"]["d_fix"] == DRAIN_D
    assert cx["Maisie"]["expect"] == ["move", "reach", "area", "stun"] and cx["Maisie"]["walk_win"] == STUN_WALK and cx["Maisie"]["aim_off"] == 90
    cg = _expected_gadget("CannonGirl")   # Crash Test: hits and knocks back the enemy in her lane
    assert cg["expect"] == ["move", "reach", "damage", "push"] and cg["d_fix"] == DASH_HIT_D and cg["reach"] == 600, cg
    assert cx["Crab"]["expect"] == ["move", "reach", "reload"] and cx["Crab"]["reach"] == 1000 and "reload" not in _expected_gadget("Digger")["expect"]
    mr = dict(move=700, super_dist=0.6, ammo0=1500, ammo_early=3000, pre_hit=900, post_hit=0, hp0=3000, hp_max_by=3900)
    move_measures(mr, {**cx["Rock"], "expect": ["move", "reload", "immune"]}, None, 5)
    assert mr["reach_want"] == 720 and mr["reach"] and "reload" in observed(mr) and "immune" in observed(mr), mr
    mh = dict(move=1300, super_dist=1.0, ammo0=3000, hp0=3000, hp_max_by=5500, pre_damaged=True, spawned=True, consumed=True)
    move_measures(mh, cx["Mender"], None, 5); assert mh["heal"] == 2500 and "heal" in observed(mh), mh   # Glowy: hp_max_by - hp0
    mh.pop("hp_max_by"); move_measures(mh, cx["Mender"], None, 5); assert mh["heal"] == 0 and "heal" not in observed(mh), mh
    mr = dict(move=400, super_dist=1.0, ammo0=1500, walk_tr=[(3, 0, 0), (11, 10, 0)])
    move_measures(mr, cx["Maisie"], None, 5); assert not mr["reach"] and "stun" in observed(mr), mr
    mr["walk_tr"] = [(3, 0, 0), (11, 250, 0)]; move_measures(mr, cx["Maisie"], None, 5); assert "stun" not in observed(mr), mr


def _check_spots():
    """the clear spots on MAP and the PayloadTrack lanes"""
    sp = find_spots(MAP)
    assert len(sp) == 10 and all(len(d) >= 2 for _, _, d in sp), len(sp)
    assert min(max(abs(a[0] - c[0]), abs(a[1] - c[1])) for i, a in enumerate(sp) for c in sp[i + 1:]) >= SPACING * TILE
    assert expected("Baseball")["track"] and expected("Baseball", True)["track"] and expected("ShieldTank")["track"]
    assert not expected("TrickshotDude")["track"] and not expected("ShotgunGirl")["track"]
    assert track_free(1950, 4650, 0, 1) == 0 and track_free(3450, 750, 1, 0) == CORR + 2   # Bibi's ball: on / clear of the track
    assert track_spots(sp[:5], DIST_MAX) and track_spots(sp[5:], DIST_MAX)   # each phase has a spot for it


def _check_tree_order():
    # two speed statuses tie in best(): the row named is the first by name, whatever the set's (hash-seeded) order
    names = ["ChronomancerTimebendSpeedBoost", "ChronomancerTimebendBoostSelf"]
    if not all(n in _hd_rows()["status"] for n in names): return
    tr = {"skill": {}, "proj": [], "area": [], "item": [], "summon": [], "status": set(names)}
    assert tree_features(tr)["speed"] == (1.0, "ChronomancerTimebendBoostSelf"), tree_features(tr)["speed"]


def _check():
    _check_judging()
    n_tab = 0
    try:                                                     # the tables (game files from setup.sh), when present
        from realgame import env_v5
        hs = env_v5.heroes() + env_v5.forms(); _tables()
    except Exception as e:
        print("super_audit: game tables not available (%s): table checks skipped" % type(e).__name__)
    else:
        n_tab = len(hs)
        _check_supers(hs); _check_gadgets(); _check_summons(); _check_moves(); _check_spots(); _check_tree_order()
    print("super_audit ok: classification%s" % (", tables of %d brawlers and forms, %d spots on %s" % (n_tab, 10, MAP) if n_tab else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="self-check of the classification (no host)")
    ap.add_argument("--n", type=int, default=1, help="game host instances")
    ap.add_argument("--only", default="", help="comma-separated brawler names (characters.csv Name); merged into an existing json")
    ap.add_argument("--no-retry", action="store_true", help="no second attempt for non-works brawlers")
    ap.add_argument("--out", default=os.environ.get("SIM_WORK", "work"), help="folder of super_audit.json / .md")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--watch", type=int, default=WATCH, help="ticks watched after the fire (default %d)" % WATCH)
    ap.add_argument("--post-hit", type=int, default=0, help="the target shoots the shooter again this many ticks after the fire "
                    "(pre_hit / post_hit HP in the json: shields, damage reduction); 0 = off")
    ap.add_argument("--host-args", default="", help="extra game host arguments, e.g. '--native-charge 0'")
    ap.add_argument("--hyper", action="store_true", help="the hypercharged supers: hypercharge each shooter first (fire 4), expect "
                    "the hypercharged super's effects; writes super_audit_hyper.json / .md")
    ap.add_argument("--gadget", action="store_true", help="the gadgets the host implements (gadget.c, audit_gadgets): fire each brawler's "
                    "gadget (fire 3) in place of the super; writes super_audit_gadget.json / .md")
    ap.add_argument("--gadget-slot", type=int, default=0, help="--gadget: which of a brawler's implemented gadgets (0 = first, 1 = "
                    "second: Gene, Colt, ...); slot 1 writes super_audit_gadget_2.json / .md")
    ap.add_argument("--attack", action="store_true", help="the main attacks: fire each brawler's attack (fire 1) in place of the "
                    "super, expect its WeaponSkill's effects; writes super_audit_attack.json / .md")
    ap.add_argument("--hyper-desc", action="store_true", help="offline (no host): each hypercharge's game description as claims, "
                    "checked against the tables and the live --hyper / normal audits; writes super_audit_hyper_desc.json / .md")
    ap.add_argument("--live", default="", help="--hyper-desc: folder of super_audit.json / super_audit_hyper.json (default --out, "
                    "then $SIM_WORK)")
    a = ap.parse_args()
    if a.check: return _check()
    if a.hyper_desc: return hyper_desc_main(a.out, a.live)
    globals()["WATCH"] = a.watch; globals()["POST_HIT"] = a.post_hit
    from realgame import env_v5
    roster, forms = env_v5.heroes(), env_v5.forms()     # forms (Meg's mech, event transforms): never a pick, audited after
    if a.gadget: roster, forms = sorted(b for b in audit_gadgets(a.gadget_slot) if b in roster), []
    names = [x for x in a.only.split(",") if x] or roster + forms
    bad = [x for x in names if x not in _tables()["char"] or (a.gadget and x not in audit_gadgets(a.gadget_slot))]
    if bad: sys.exit(f"unknown brawlers{' (or no implemented gadget in that slot)' if a.gadget else ''}: {bad}")
    au = Auditor(names, n=a.n, retry=not a.no_retry, seed=a.seed, host_args=a.host_args.split(), hyper=a.hyper, gadget=a.gadget,
                 slot=a.gadget_slot, attack=a.attack)
    stem = ("super_audit_gadget" + ("_%d" % (a.gadget_slot + 1) if a.gadget_slot else "")) if a.gadget else "super_audit_hyper" if a.hyper else "super_audit_attack" if a.attack else "super_audit"
    nf = sum(x in forms for x in names)
    au.log(f"{len(names) - nf} brawlers + {nf} forms, {a.n} instances, {au.npair} pairs per phase on {MAP}")
    res = au.run()
    rows = summary(names, res, au.info)
    os.makedirs(a.out, exist_ok=True); jp = os.path.join(a.out, stem + ".json")
    if a.only and os.path.exists(jp):
        old = {r["name"]: r for r in json.load(open(jp)).get("brawlers", [])}
        old.update({r["name"]: r for r in rows}); rows = [old[k] for k in sorted(old)]
    bt = [t / max(k, 1) for k, t in au.timing]
    meta = {"map": MAP, "hyper": a.hyper, "attack": a.attack, "watch_ticks": WATCH, "instances": a.n, "seconds": round(time.time() - au.t0),
            "battles": len(au.timing), "battle_s": round(float(sum(t for _, t in au.timing)), 2),
            "battle_s_per_brawler": round(float(np.mean(bt)), 3) if bt else None, "host_args": a.host_args, "time": time.strftime("%F %T")}
    json.dump({"meta": meta, "brawlers": rows}, open(jp, "w"), indent=1)
    md = markdown(rows, a.hyper)
    if a.gadget: md = md.replace("# Super audit", "# Gadget audit (gadget slot %d, fire 3 in place of the super)" % (a.gadget_slot + 1), 1)
    if a.attack: md = md.replace("# Super audit", "# Main attack audit (fire 1 in place of the super; expected: the WeaponSkill row)", 1)
    open(os.path.join(a.out, stem + ".md"), "w").write(md + "\n")
    print(md)
    au.log(f"wrote {jp} and {stem}.md; {meta['battles']} battles in {meta['battle_s']} s ({meta['battle_s_per_brawler']} s per brawler-attempt)")


if __name__ == "__main__":
    main()
