"""Live check of six star powers of Lily, Lola, Lou, Mandy and Meg (bsrl-sim issue #47; engine/native/loader/starfx.c,
env.c mech_pop, superfix_cc.c's freeze meter), and that Lily's two gadgets are still not usable. One boot, one battle per
card on super_audit.MAP (storm off, every native AI off), the carrier is player 0 on a super_audit.find_spots spot, its
targets stand along the spot's clear corridor; each number is the card's (cards.csv) or its status effect's / area's
(status_effects_logic.csv, area_effects_logic.csv):
  1. Improvise (Duplicator_unique, last_shot_damage, Value2 30; TID_SPEC_ABI_DUPLICATOR_1_DESC "When down to her last
     round, Lola deals an extra <VALUE2>% damage"): her burst fired from her last ammo bar costs a Bull (1 + V2 %) x the one
     fired with full ammo;
  2. Force Field (MechaDude_unique, downgrade_shield, Values 40 / 100; "Meg is protected by a <VALUE1>% shield for <VALUE2>
     seconds when her Mecha is destroyed", Value2 in ticks): three Shelly supers break the mech; FF_WAIT ticks after the
     eject (it leaves her unhurt for a while), a Mandy bullet costs small Meg (1 - V1 %) of the same bullet FF_LATER ticks after the eject (past Value2);
  3. Hard Candy (Beamer_unique_2, shield_while_charged_up, Value 50; "Mandy receives <VALUE1>% shield while Focused"): a
     shell costs Mandy (1 - V1 %) after she stood FOCUS_STAND ticks (her Focus bar full) of what it costs while she walks;
  4. Heavy Metal (MechaDude_unique_2, heal_ulti, Value 600 at power 1, 1200 at 11; "The Mecha recovers <VALUE1> health for
     each enemy hit with Feel the Steel (Super in Mech)"): the hurt mech's super on two Shellys heals it V1 per enemy hit
     (each damage event of the swing on an enemy brawler), capped at the HP it had lost;
  5. Vigilance (Ambusher_unique_2, enemy_area_increase_speed: status AmbusherStarPowerSpeedBoost 15 %; "Gain <..>% movement
     speed while an enemy is in her Super charge radius", AmbusherSuperChargeArea Radius 1800): Lily walks (1 + 15 %) as
     far with an enemy within 1800 u as with every enemy far away;
  6. Hypothermia (IceDude_unique_2, freeze_damage: status IceDudeHypothermia DamageReducePercent 50, PartialStunBasedDamageReduce;
     "Opponents lose up to <VALUE1>% of their damage based on how frozen they are from Lou's attacks"): a Shelly hit by
     LOU_CONES of Lou's attacks (PartialStunPromille 143 a snowball; the meter the host used is the card's star_stat[3])
     deals (1 - 50 % x meter / 1000) of a fresh Shelly's shell to Lou;
  7. Lily's gadgets Vanish (Ambusher_gadget, shadowrealm_transfer_self) and Repot (Ambusher_gadget_2, ulti_change SubType 8)
     reach the host and publish gad_kind NONE (not implemented: the Shadow Realm and the thrown super are not in the host).
Not here (measured 2026-12-23, no host effect): Mina's Zum Zum Zum (the sim's combo never reaches step 3), Lily's Spiky (her
super's teleport does not happen in the sim), Melodie's Fast Beats (no notes orbit her: her main attack's notes are not
spawned in the sim).
python -m checks.sp4_check            python -m checks.sp4_check --check   (no host: the judging rules)
python -m checks.sp4_check --only lola,lou   (some scenes)"""
import numpy as np
from checks import super_audit as SA
from checks import check_scene as CS

TILE = SA.TILE
BULL = "BullDude"     # a target with HP for a few shots
SHELLY = "ShotgunGirl"
SEED = 94400000
NEAR = 300            # a point-blank target: every pellet hits
TOL_R = 0.08          # a damage / distance ratio within this of its number (whole hp, pellets, tick ends)
HEAL_TOL = 0.2        # of the wanted heal
WATCH = 14            # ticks a shot is watched
LOLA_GAP = 15         # ticks between Lola's bursts (DuplicatorWeapon ActiveTime 650 ms)
FF_SHOOTER = 4        # Force Field: a Mandy (one bullet, the same damage at any distance) shoots her
FF_WAIT = 40          # Force Field: ticks after the eject before the bullet (shells hurt her from 17-25 ticks on, 2026-12-23)
FF_LATER = 130        # Force Field: the second shell this many ticks after the eject (Value2 100 ticks and slack)
FOCUS_STAND = 120     # Mandy stands this long before the shell (6 s: her Focus bar fills while she stands [?])
WALK_TICKS = 16       # a speed sample
VIG_NEAR = 900        # Vigilance: the enemy this far from Lily's start (her walk keeps it inside 1800)
VIG_R = 1800          # AmbusherSuperChargeArea Radius
LOU_CONES = 3         # snow cones on the Shelly before her shell
CONE_PM = 143         # IceDudeProjectile PartialStunPromille
HYPO_PCT = 50         # IceDudeHypothermia DamageReducePercent
SCENES = ("lola", "meg_ff", "mandy", "meg_hm", "lily_vig", "lou", "lily_gadgets")


def card_values(name):
    """cards.csv Value .. Value3 of a card (0 for empty)"""
    from nbpc import diversity as D
    r = next(x for x in D._rows("cards.csv") if x.get("Name") == name)
    return [int(r[k]) if r.get(k) else 0 for k in ("Value", "Value2", "Value3")]


def ratio_bad(got, base, want, what="ratio", tol=TOL_R):
    """[problems]: got / base within tol of want (base 0: void)"""
    if base <= 0: return [f"{what}: the baseline did nothing: void"]
    r = got / base
    return [] if abs(r - want) <= tol * max(1.0, want) else [f"{what}: {got} vs {base} (ratio {r:.3f}, want {want:.3f})"]


def judge_heal(heal, want, what):
    """[problems]: a heal within HEAL_TOL of want (want 0: none)"""
    if want <= 0: return [] if heal <= 0 else [f"{what}: healed {heal}, want none"]
    return [] if abs(heal - want) <= HEAL_TOL * want else [f"{what}: healed {heal}, want {want:.0f}"]


def rises(seq):
    """sum of the positive steps of a sequence (hp regained)"""
    return int(sum(max(0, b - a) for a, b in zip(seq, seq[1:])))


def drops(seq):
    """the number of falls of a sequence (damage events seen a tick apart)"""
    return int(sum(1 for a, b in zip(seq, seq[1:]) if b < a))


def layout(spots, a=0, b=1, d=NEAR, k=0, dirn=0):
    """player a on spot k, player b d units along its clear corridor dirs[dirn], every other player on its own spot"""
    sx, sy, dirs = spots[k]; dx, dy = dirs[dirn % len(dirs)]
    pos, free = {a: (sx, sy), b: (sx + dx * d, sy + dy * d)}, [s for j, s in enumerate(spots) if j != k]
    for i, p in zip([i for i in range(CS.PLAYERS) if i not in (a, b)], free): pos[i] = p[:2]
    return pos, (dx, dy)


class Run(CS.Scene):
    def shot(self, s, v, fire=CS.ATTACK, watch=WATCH, sd=0.0, move=CS.STAND):
        """player s fires at player v -> v's HP loss (lowest HP over watch ticks)"""
        r = self.step(ticks=1); hp0 = r.pl[v].hp
        aim = CS.aim_of(r.pl[v].x - r.pl[s].x, r.pl[v].y - r.pl[s].y)
        r = self.step({s: CS.act(fire, aim, sd, move)}, 1); low = r.pl[v].hp
        for _ in range(watch): r = self.step({s: CS.act(CS.NONE, aim, 0, move)}, 1); low = min(low, r.pl[v].hp)
        return hp0 - low

    def walk(self, p, d, ticks=WALK_TICKS):
        """player p walks direction (dx, dy) for ticks -> the distance"""
        r = self.step(ticks=1); x0, y0 = r.pl[p].x, r.pl[p].y; md = CS.dir_of(*d)
        for _ in range(ticks): r = self.step({p: CS.act(CS.NONE, 0, 0, md)}, 1)
        return float(np.hypot(r.pl[p].x - x0, r.pl[p].y - y0))

    def ammo_full(self, p, cap=120):
        for _ in range(cap):
            r = self.step(ticks=1)
            if r.pl[p].ammo >= 2900: break
        return r



def lola(R, spots, v):
    pos, (dx, dy) = layout(spots)
    R.place(pos); R.ammo_full(0); full = R.shot(0, 1)
    R.place(pos); R.ammo_full(0); back = CS.aim_of(-dx, -dy)
    for _ in range(4):   # bursts away (ActiveTime 650 ms) until one bar is left
        R.step({0: CS.act(CS.ATTACK, back)}, 1); am = R.step(ticks=LOLA_GAP).pl[0].ammo
        if am < 2000: break
    last = R.shot(0, 1)
    print(f"sp4_check: lola: full-ammo shot {full}, last-round shot {last} (ammo {am} before it), card {v[1]} %", flush=True)
    bad = ratio_bad(last, full, 1 + v[1] / 100, "last round")
    return bad if am < 2000 else bad + [f"ammo {am} before the third shot (want < 2000): void"]


def break_mech(R, spots):
    """Shellys 1-3 super Meg's mech (player 0) until she ejects -> the response, or None"""
    inst = R.inst; (sx, sy, dirs) = spots[0]; dx, dy = dirs[0]; att = (1, 2, 3)
    pos, _ = layout(spots)
    for k, q in enumerate(att): pos[q] = (sx + dx * NEAR + (k - 1) * dy * 150, sy + dy * NEAR + (k - 1) * dx * 150)
    r = R.place(pos); cid0 = r.pl[0].char_id; back = CS.aim_of(-dx, -dy)
    for _ in range(6):
        inst.setup(super_fill=list(att)); R.step(ticks=1)
        r = R.step({q: CS.act(CS.SUPER, back, 0.15) for q in att}, 1)
        for _ in range(6):
            r = R.step(ticks=1)
            if r.pl[0].char_id != cid0: return r, pos
    return None, pos


def meg_ff(R, spots, v):
    r, pos = break_mech(R, spots)
    if r is None: return ["the mech did not break: void"]
    x, y = r.pl[0].x, r.pl[0].y
    R.inst.setup(positions={FF_SHOOTER: (x + NEAR, y), 1: pos[6], 2: pos[7], 3: pos[8]}, ai_off=list(range(CS.PLAYERS)), unprotect=list(range(CS.PLAYERS)))
    t = R.step(ticks=1).tick
    while R.step(ticks=1).tick - t < FF_WAIT: pass   # the eject leaves small Meg unhurt for a while: a shot then is lost
    dt = R.step(ticks=1).tick - t
    first = R.shot(FF_SHOOTER, 0, watch=6)
    while R.step(ticks=2).tick - t < FF_LATER: pass
    r = R.step(ticks=1); x, y = r.pl[0].x, r.pl[0].y
    R.place({0: (x, y), FF_SHOOTER: (x + NEAR, y)}); later = R.shot(FF_SHOOTER, 0)
    print(f"sp4_check: meg_ff: bullet {dt} ticks after the eject {first}, {FF_LATER} ticks later {later}, card {v[0]} % for {v[1]} ticks", flush=True)
    bad = ratio_bad(first, later, 1 - v[0] / 100, "shield after the eject")
    return bad if dt < v[1] else bad + [f"the bullet came {dt} ticks after the eject (shield {v[1]}): void"]


def mandy(R, spots, v):
    pos, (dx, dy) = layout(spots)
    R.place(pos); R.step(ticks=FOCUS_STAND); still = R.shot(1, 0)
    R.place(pos); md = CS.dir_of(dy, -dx)    # across the line to the Shelly
    for k in range(20): R.step({0: CS.act(CS.NONE, 0, 0, md if k % 10 < 5 else (md + 8) % 16)}, 1)
    moving = R.shot(1, 0, move=md)
    print(f"sp4_check: mandy: shell after standing {FOCUS_STAND} ticks {still}, while walking {moving}, card {v[0]} %", flush=True)
    return ratio_bad(still, moving, 1 - v[0] / 100, "shield while Focused")


def meg_hm(R, spots, v):
    pos, (dx, dy) = layout(spots, d=250)
    pos[2] = (pos[1][0] - dy * 150, pos[1][1] + dx * 150)
    R.place(pos)
    for q in (1, 2): R.shot(q, 0, watch=4)
    r = R.step(ticks=1); hp_lost = r.pl[0].max_hp - r.pl[0].hp
    aim = CS.aim_of(r.pl[1].x - r.pl[0].x, r.pl[1].y - r.pl[0].y)
    R.fill_super(0); R.step({0: CS.act(CS.SUPER, aim, 0.2)}, 1)
    s0, s1, s2 = [], [], []
    for _ in range(30): r = R.step(ticks=1); s0.append(r.pl[0].hp); s1.append(r.pl[1].hp); s2.append(r.pl[2].hp)
    hits = drops(s1) + drops(s2); heal = rises(s0); lvl = v[0] + 10 * (v[0] // 10)
    print(f"sp4_check: meg_hm: mech down {hp_lost}, super: {hits} enemy hits, the mech regained {heal}, card {lvl} a hit", flush=True)
    if hits == 0: return ["the mech's super hit nobody: void"]
    return judge_heal(heal, min(lvl * hits, hp_lost), "heal per enemy hit")


def lily_vig(R, spots, v, pct=15):
    sx, sy, dirs = spots[0]; d = dirs[0]; e = dirs[1] if len(dirs) > 1 else (-d[0], -d[1])
    pos, _ = layout(spots)
    far = dict(pos); far[1] = spots[9][:2]; R.place(far); base = R.walk(0, d)
    near = dict(pos); near[1] = (sx + e[0] * VIG_NEAR, sy + e[1] * VIG_NEAR)
    R.place(near); fast = R.walk(0, d)
    print(f"sp4_check: lily_vig: walk with every enemy far {base:.0f} u, with one within {VIG_R} u {fast:.0f} u ({WALK_TICKS} ticks), {pct} %", flush=True)
    return ratio_bad(fast, base, 1 + pct / 100, "speed with an enemy near")


def lou(R, spots, v):
    pos, _ = layout(spots)
    R.place(pos); plain = R.shot(1, 0, watch=6)
    R.place(pos); R.ammo_full(0); hits = 0
    for _ in range(LOU_CONES):
        hits += R.shot(0, 1, watch=5) > 0
    frozen = R.shot(1, 0, watch=6); pm = int(R.step(ticks=1).star_stat[0][3])   # starfx.c: the meter the last reduced hit had
    want = 1 - HYPO_PCT * min(1000, pm) / 1000 / 100
    print(f"sp4_check: lou: fresh Shelly's shell {plain}, after {hits} cones {frozen} (meter {pm} promille), want x{want:.3f}", flush=True)
    bad = [] if pm > 0 and pm % CONE_PM == 0 else [f"meter {pm} promille: not a multiple of a cone's {CONE_PM}"]
    return bad + ratio_bad(frozen, plain, want, "frozen attacker's damage")


def lily_gadgets(inst, R_cls, a):
    from checks.gear_check import card_id
    from nbpc import proto as P
    out = {}
    for g in ("Ambusher_gadget", "Ambusher_gadget_2"):
        names = ["Ambusher"] + [SHELLY] * 9
        CS.new_battle(inst, SEED + 50 + a.seed, names, gadget=[card_id(g)] + [0] * 9)
        R = R_cls(inst); r = R.step(ticks=CS.SETTLE)
        out[g] = (int(r.gad_valid), int(r.gad_card[0]), int(r.gad_kind[0]), card_id(g))
    print(f"sp4_check: lily gadgets (valid, card, kind, want card): {out}", flush=True)
    return [f"{g}: gad_card {c} (want {w}), kind {k}" for g, (ok, c, k, w) in out.items() if not ok or c != w or k != P.GAD_NONE]


PLAN = {   # scene -> (card, brawler, target)
    "lola": ("Duplicator_unique", "Duplicator", BULL), "meg_ff": ("MechaDude_unique", "MechaDude", SHELLY), "mandy": ("Beamer_unique_2", "Beamer", SHELLY),
    "meg_hm": ("MechaDude_unique_2", "MechaDude", SHELLY), "lily_vig": ("Ambusher_unique_2", "Ambusher", SHELLY),
    "lou": ("IceDude_unique_2", "IceDude", SHELLY)}
FUN = {"lola": lola, "meg_ff": meg_ff, "mandy": mandy, "meg_hm": meg_hm, "lily_vig": lily_vig, "lou": lou}


def main():
    a = CS.parser(__doc__, add=lambda ap: ap.add_argument("--only", default="", help="scenes (comma separated)")).parse_args()
    if a.check: return _check()
    from checks.gear_check import card_id
    only = [s for s in a.only.split(",") if s] or list(SCENES)
    spots = SA.find_spots(SA.MAP)
    inst, secs = CS.boot("sp4", a.host_args)
    print("sp4_check: host ready in %.0f s" % secs, flush=True)
    fails = {}
    try:
        for k, s in enumerate(only):
            if s == "lily_gadgets": fails["Lily's gadgets: not implemented (kind NONE)"] = lily_gadgets(inst, Run, a); continue
            card, who, tgt = PLAN[s]
            names = [who] + [tgt] * 4 + [SA.FILLER] * 5
            if s == "meg_ff": names[FF_SHOOTER] = "Beamer"
            CS.new_battle(inst, SEED + k + a.seed, names, star={0: card_id(card)})
            R = Run(inst); R.step(ticks=CS.SETTLE)
            r = R.step(ticks=1)
            print(f"sp4_check: {s}: star card {int(r.star_card[0])} kind {int(r.star_kind[0])} stat {list(r.star_stat[0])}", flush=True)
            try: fails[f"{s} ({card})"] = FUN[s](R, spots, card_values(card))
            except Exception as e: fails[f"{s} ({card})"] = [f"scene error: {e!r}"]
            r = R.step(ticks=1)
            print(f"sp4_check: {s}: after: star stat {list(r.star_stat[0])}", flush=True)
    finally:
        inst.close()
    CS.report(fails, "sp4_check")


def _check():
    assert ratio_bad(130, 100, 1.3) == [] and len(ratio_bad(100, 100, 1.3)) == 1 and len(ratio_bad(5, 0, 1.0)) == 1
    assert ratio_bad(60, 100, 0.6) == [] and len(ratio_bad(100, 100, 0.6)) == 1
    assert judge_heal(500, 500, "x") == [] and len(judge_heal(0, 500, "x")) == 1 and judge_heal(0, 0, "x") == [] and len(judge_heal(9, 0, "x")) == 1
    assert rises([10, 5, 8, 8, 12]) == 7 and drops([10, 5, 8, 7, 7]) == 2
    sp = [(1000.0 * k, 500.0, [(1, 0), (0, 1)]) for k in range(10)]
    pos, d = layout(sp)
    assert d == (1, 0) and pos[0] == (0.0, 500.0) and pos[1] == (NEAR, 500.0) and len(pos) == CS.PLAYERS and len(set(pos.values())) == CS.PLAYERS
    assert set(PLAN) == set(FUN) and set(SCENES) == set(FUN) | {"lily_gadgets"}
    assert 1 - HYPO_PCT * CONE_PM * LOU_CONES / 1000 / 100 < 1 - 2 * TOL_R
    print("sp4_check ok: judging (ratio, heal), rises / drops, layout, scene table")


if __name__ == "__main__":
    main()
