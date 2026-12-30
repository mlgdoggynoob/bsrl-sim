"""Repaired labels and signal labels, built from the raw state stored with every battle (no rendering).

    python -m state_vision.labels                         # self-check
    python -m state_vision.labels DATA/train --workers 8  # writes <battle>.lbl.npz beside every <battle>.npz (--redo: also where there is one)
    python -m state_vision.labels --sheet DATA/train OUT.png   # frames with the old labels on the left, the repaired ones on the right

data.py's own `obj` stays as it is (the "old" labels). <battle>.lbl.npz holds:
  obj (m, 14), obj_off (n + 1,)  rows per frame, columns LCOLS = data.COLS + flag, data
      u, v = pixel of the DRAWN place (cx, cy, cz of the dump), the thing the network finds; gx, gy and gu, gv = the game logic's
      place, the answer the policy gets; vx, vy = NaN and flag & BAD_VEL where the value is impossible; data = the game's data id
      (float64: the ids do not fit float32)
  sig (m, len(SIG))   a row's signals, NaN = does not apply or is not known (the loss skips it)
  own (n, len(OWN))   my own buttons and status per frame, NaN = not known
  counts (len(RULES),)   rows every rule touched
flag is a bit set: a row with IGNORE is neither a thing to find nor "nothing here".

The picture runs behind the dump. Other things are drawn .43 ticks back; my own brawler slides after its place (26 % of the way per
tick: 140 units back at a walk). HP is one tick back. A height is drawn .85 as high (HEIGHT). In the first frame after ticks that were not drawn everything is far behind.
Picture = what the tables name for that side: a clip, a model, or an effect that has particles or a clip (tables()).
Areas on the ground = area effects, and items that set one off when stepped on (mines, bombs: trap = 1).
A mine that is still flying is drawn at its height; in the client's first frame of it the dump has a wrong place (IGNORE).
"""
import argparse, functools, os, re
import numpy as np
from state_vision.data import CLASSES, COLS, K, TICK_S, TILE, names, to_px

LCOLS = COLS + ("flag", "data")
L = {n: i for i, n in enumerate(LCOLS)}
IGNORE, BAD_VEL, BAD_HP, BAD_PLACE = 1, 2, 4, 8

# signals of one row (docs: bsrl dev/docs/VISION_SIGNALS.md; the number in brackets is its row there)
SIG = ("hp_abs", "hp_max",                                      # B1 C5 E4: hit points (characters, summons, boxes)
       "super",                                                 # B3: super charge 0..1 (players)
       "face_x", "face_y", "windup",                            # B5: unit vector of the facing; 1 = an attack is about to leave
       "stun", "slow", "fast", "silence", "shield", "immune",   # B4, D4: 0 / 1 (players)
       "lob", "land_dx", "land_dy", "land_t",                   # C1: 1 = thrown; landing place from the row's place (tiles), seconds to it
       "width", "damage",                                       # C2: radius of the shot (tiles), damage in hit points
       "hurts", "slows", "heals", "trap", "left",               # C3, C4: areas, 0 / 1 for a member of the other team; seconds left
       "moves", "shoots")                                       # C5: summons, 0 / 1
S = {n: i for i, n in enumerate(SIG)}
OWN = ("super", "hyper_charge", "hyper_on", "gadget_ready", "gadget_uses", "gadget_cd", "stun", "slow", "fast", "silence", "shield", "immune")   # D1..D4; shares and 0 / 1; gadget_cd in seconds
O = {n: i for i, n in enumerate(OWN)}
UNSEEN = ("slow", "silence", "shield", "immune", "left", "gadget_ready", "gadget_uses", "gadget_cd")   # columns of SIG and OWN that data.py's pictures do not show, looked at
         # in 22 battles: a slowed brawler, a shield gear and Lou's gadget look like nothing (Rosa's super is a yellow dome, but most shields are not hers), an area's age does not
         # show, the gadget button has one look; silence never came up. train.py leaves them out
STATUS = ("stun", "silence", "slow", "fast", "shield", "immune")   # bits 0.. of the host's st_flags

RULES = ("old rows", "rows", "area without damage: added", "mine or bomb: added", "area without a picture: ignore", "area not drawn yet or faded: ignore", "other item with a picture: ignore",
         "shot without a picture: ignore", "ended shot: ignore", "drawn over .1 tile from the logic", "bad velocity", "bad HP", "bad place", "frames score.moved() leaves out")

HEIGHT = .85         # drawn height / cz with this camera: the client draws .6 of the height under a steeper camera than proj.py fits. Measured on 14 battles as
                     # the height where the moving pixels are: .83 for thrown shots above 1200 units, .86 for 550 to 1200; 1 is 20 px off for Tick's bombs
STEP_CHAR = 300      # units a tick (20 tiles / s): the fastest dash of the skill table (ChargeSpeed 6000) is 300; the two above it (8000, 9000) are leaps between two places
STEP_SHOT = 500      # units a tick (33 tiles / s): ordinary shots go up to 350 (Speed 7000); 10000, 15000 and 29000 are lines and instant hits
JUMP = 100           # units: a step over this with neighbours under a third of it is a set-down, not a run (walking = 36 to 60, dashes last 3 ticks and more)
FAR = 180            # units between the drawn and the logic place: me at a walk is up to 160 back, others 20, a dash at 300 a tick 130
FAR_T = 1.5          # and for shots this many ticks of their own flight (they are .43 back, 1.1 in the first drawn frame)
HP_STEP = .01        # share of the bar in one tick: the drawn HP is one tick old; under this (pets that wear out) the error does not matter
ENDED = 2            # frames: the client draws a shot for .1 s after its end
TURN = 3             # ticks a facing must hold (within 37 degrees): the model turns, it does not jump
WIND = 3             # ticks before a shot that count as winding up
FLASH, FADE = ("Damage", "BulletExplosion", "Pushback", "Stun", "DamageAndStatusEffect", "Effect"), 6   # areas that act once and are drawn as one burst: they stay in the dump for .7 s, most
                     # bursts are gone after .3 s (Tick's, Bo's), some are not (Lumi's): from then on neither a thing to find nor nothing
HYPER_SHIELD = 5     # percent: every hypercharge takes this much off a hit (characters.csv OverchargeShieldPercent); alone it is no shield, hyper_on and fast say it
SPENT, CAST = 4, 40  # ticks: a spent super's ring stays round the feet for 2 to 4 ticks, and as long as the cast lasts (up to 24 ticks, Barley's, Frank's): the charge is then neither full nor empty to see
RISE = 2             # ticks before the ring of a super that has just filled up is drawn
FOREVER = 60         # s: table times over this (300, 500, 600: Rosa's hypercharged super) mean "until something else ends it"
GAP = 10             # ticks not stored: a birth or an end in a gap this long is known to .25 s

EMPTY = re.compile("empty|dummy", re.I)   # gen_particle_empty, particle_dummy, ...: clips with nothing in them


def path(base): return base + ".lbl.npz"


def load(base, z=None):
    """a battle's repaired labels -> dict(obj, obj_off, sig, own), or None when labels.py has not run on it"""
    if not os.path.exists(path(base)): return None
    with np.load(path(base)) as q: return {k: q[k] for k in q.files}


def seen(q):
    """load()'s dict as the network can learn it: the UNSEEN columns not known, a brawler's super as 1 = full, 0 = not (its share shows on nobody)"""
    sig, own = q["sig"].copy(), q["own"].copy(); sig[:, [S[n] for n in UNSEEN if n in S]] = np.nan; k = np.isfinite(sig[:, S["super"]]); sig[k, S["super"]] = sig[k, S["super"]] >= 1; own[:, [O[n] for n in UNSEEN if n in O]] = np.nan; return {**q, "sig": sig, "own": own}


@functools.lru_cache(None)
def tables():
    """the game tables by row number (data id % 1000000), each row (pictured for my team, pictured for the other, ...):
    shot: + lob, width (tiles) | area: + radius (tiles), hurts, slows, heals, seconds, had an old label, one flash | item: + area row or None (what it sets off), goes off by itself | char: moves, shoots"""
    import csv
    from nbpc import diversity as D
    from realgame.obs_v5 import _HARM_T, _area_lut
    lut = _area_lut()[0]   # the old rule: an area counts when it does something to someone
    R = {k: [r for r in D._rows(f + ".csv", live=False) if r["Name"]] for k, f in dict(ps="projectiles_skin", pl="projectiles_logic", as_="area_effects_skin", al="area_effects_logic",
         se="status_effects_logic", it="items", ch="characters", sk="skills").items()}
    by = {k: {r["Name"]: r for r in v} for k, v in R.items()}; num = lambda r, k: int((r.get(k) or "0").split(";")[0] or 0); yes = lambda r, k: r.get(k, "").lower() == "true"
    with open(os.path.join(D.ASSETS, "csv_client", "effects.csv"), newline="", encoding="utf-8") as f: rows = list(csv.reader(f))
    eff = {}; cur = None
    for r in rows[2:]:   # a nameless row goes on with the effect above
        r = dict(zip(rows[0], r)); cur = r["Name"] or cur; eff.setdefault(cur, []).append(r)
    clip = lambda *n: any(x and not EMPTY.search(x) for x in n)

    def drawn(n, d=0): return bool(n) and d < 4 and any(clip(r["ParticleEmitterName"], r["ExportName"]) or drawn(r["Effect"], d + 1) for r in eff.get(n, ()))

    def area(a, d=0):   # what an area does to the other team, itself or as the area it turns into (a warning before a blast)
        if a is None: return [0.0, 0.0]
        e = by["se"].get(a["StatusEffectEnemy"], {}); v = [a["Type"] in _HARM_T or num(a, "Damage") > 0 or num(e, "Damage") > 0 or yes(e, "FullStun"), num(e, "SpeedReducePercent") > 0 or num(e, "SpeedReduceAbsolute") > 0]
        return np.maximum(v, area(by["al"].get(a["ChainAreaEffect"]), d + 1)).tolist() if d < 3 else v
    shot = [(clip(r["BlueExportName"], r["BlueSCW"]) or drawn(r["TrailEffect"]) or drawn(r["SpecialTrailEffect"]), clip(r["RedExportName"], r["RedSCW"]) or drawn(r["TrailEffect"]) or drawn(r["SpecialTrailEffect"]),
             yes(q, "Indirect"), num(q, "Radius") / TILE) for r in R["ps"] for q in [by["pl"][r["LogicProjectile"]]]]
    areas, row = [], {}
    for r in R["as_"]:
        a = by["al"].get(r["Logic"] or r["Name"], {}); e = drawn(r["Effect"]) or drawn(r["LoopingEffect"]); al = by["se"].get(a.get("StatusEffectAlly"), {})
        row[r["Name"]] = len(areas)
        areas.append((e or clip(r["OwnExportName"], r["BlueExportName"], r["NeutralExportName"], r["ExportNameTop"], r["BlueSCW"]), (e or clip(r["RedExportName"], r["NeutralExportName"], r["ExportNameTopRed"], r["RedSCW"])) and not yes(a, "DontShowToEnemy"),
                      num(a, "Radius") / TILE, *area(a or None), float(a.get("Type", "").startswith(("Heal", "Hot")) or num(al, "Healing") > 0), num(a, "TimeMs") / 1000, bool(lut[len(areas) + 1, 0] > 0 and lut[len(areas) + 1, 1:].any()),
                      a.get("Type") in FLASH and not any(r[k] for k in ("LoopingEffect", "OwnExportName", "BlueExportName", "RedExportName", "NeutralExportName", "ExportNameTop", "BlueSCW"))))
    logic = {r["Logic"]: row[r["Name"]] for r in reversed(R["as_"])}   # an item names a skin row or a logic row
    item = [(clip(r["ExportName"], r["SCW"]) or drawn(r["LoopingEffect"]), clip(r["ExportNameEnemy"], r["SCWEnemy"]) or drawn(r["LoopingEffect"]), None if "Soul" in r["Name"] else row.get(r["TriggerAreaEffect"], logic.get(r["TriggerAreaEffect"])), not yes(r, "CanBePickedUp")) for r in R["it"]]   # Gus' souls: their team picks them up
    char = [(float(num(r, "Speed") > 0), float(bool(r["AutoAttackProjectile"] or by["sk"].get(r["WeaponSkill"], {}).get("Projectiles")))) for r in R["ch"]]
    return dict(shot=shot, area=areas, item=item, char=char)


def flight(p, v):
    """a thrown shot: the ticks left and the landing place, from the dump's share of the way flown (per mille) and its share per tick"""
    n = max(0, 1000 - int(p[10])) // max(1, int(p[11])); return p[3] + v[0] * n, p[4] + v[1] * n, n


def label(z):
    """a stored battle -> dict(obj, obj_off, sig, own, counts)"""
    import proj, state2 as G
    from state_vision.score import moved
    T = tables(); st, so, clip, tick, n = z["st"], z["st_off"], z["clip"], z["tick"], len(z["tick"]); D = [G.parse(st[so[i]:so[i + 1]].tobytes()) for i in range(n)]
    P = proj.load_params(); face_on = "facing" in z and bool(z["facing"]); pst = {k: z["pst"][:, :, j] for j, k in enumerate(z["pst_cols"].tolist())} if "pst" in z else None
    same = lambda i, j: 0 <= j < n and clip[i] == clip[j]; at = [{int(r[0]): r for k in ("chars", "proj", "items") for r in d[k]} for d in D]
    ids = {}   # frames where an area is in the dump
    for i, d in enumerate(D):
        for r in d["items"]: ids.setdefault(int(r[0]), []).append(i)
    first, seen = {}, set()   # character -> {frame: directions of their shots that are new in it}
    for i, d in enumerate(D):
        for r in d["proj"]:
            j = int(r[0])
            if j not in seen and same(i, i - 1): first.setdefault(int(r[8]), {}).setdefault(i, []).append((r[3] - r[6], r[4] - r[7]) if r[6] or r[7] else (0, 0))
            seen.add(j)
    rows, sig, frame, xyz, tag = [], [], [], [], []; full, less = {}, {}; own = np.full((n, len(OWN)), np.nan, np.float32); face = {}; shooters = {int(r[8]) for d in D for r in d["proj"]}

    def end_of(j, i):   # seconds until the area is gone: seen to go, or its table time from its first sight
        f = ids[j]; a, b = f[0], f[-1]
        if b + 1 < n and tick[b + 1] - tick[b] <= GAP: return (tick[b + 1] - (tick[b + 1] - tick[b] - 1) / 2 - tick[i]) * TICK_S
        s = T["area"][int(at[i][j][1]) % 1000000][6] if at[i][j][1] // 1000000 == 17 else 0
        if s > FOREVER: return np.nan
        if s and a and tick[a] - tick[a - 1] <= GAP: return max(0.0, s + TICK_S - (tick[i] - tick[a] + (tick[a] - tick[a - 1] - 1) / 2) * TICK_S)
        return np.nan

    for i, d in enumerate(D):
        pl = d["players"]; me = int(z["local"][i]); team = {int(r[0]): int(r[1]) for r in pl}; mine = team[me]; ctl = {int(p[3]) if int(p[3]) not in (0, G.NIL) else int(p[2]): p for p in pl}
        prev, nxt = at[i - 1] if same(i, i - 1) else {}, at[i + 1] if same(i, i + 1) else {}

        def add(cls, r, c, flag=0, hp=0.0, rad=0.0, vel=None, z0=None, rule="", **s):
            """r: the dump row, c: where cx, cy, cz stand in it, z0: the height that counts"""
            h = max(0, int(r[5])) if z0 is None else z0; x, y, w = (r[c], r[c + 1], max(0, r[c + 2]) if z0 is None else z0) if r[c] != G.NIL else (r[3], r[4], h)
            q = nxt.get(int(r[0])); v = vel if vel is not None else (q[3] - r[3], q[4] - r[4]) if q is not None else (np.nan, np.nan); k = 1 / (TILE * TICK_S)
            rows.append([K[cls], 0, 0, r[3], r[4], v[0] * k, v[1] * k, hp, rad, r[0], 0, 0, flag, r[1]]); xyz.append((x, y, w * HEIGHT)); frame.append(i); tag.append(rule)
            g = np.full(len(SIG), np.nan, np.float32)
            for a, b in s.items(): g[S[a]] = b
            sig.append(g)

        def status(p):   # {signal: 0 / 1 / NaN} of player p from the host's own fields
            if pst is None: return {}
            f = int(pst["st_flags"][i, p]); o = {k: float(f >> b & 1) if f >= 0 else np.nan for b, k in enumerate(STATUS)}
            if 0 < pst["st_shield"][i, p] <= HYPER_SHIELD: o["shield"] = 0.0
            if pst["gear_shield"][i, p] > 0: o["shield"] = 1.0
            return o

        def charge(p, cool):   # share of player p's super, NaN while the ring round the feet does not show it yet or still
            c = np.clip(p[4] / p[5], 0, 1) if p[5] > 0 else np.nan; k = int(p[0]); (full if c >= 1 else less)[k] = tick[i]; ago = tick[i] - (less if c >= 1 else full).get(k, -1e9)
            return np.nan if ago <= (RISE if c >= 1 else CAST if cool > 0 else SPENT) else c
        for r in d["chars"]:
            j = int(r[0]); p = ctl.get(j); q, w = prev.get(j), nxt.get(j)
            if r[18] != 0: continue
            if p is not None and r[6] > 0:   # facing as the game turns a model: to the shot while attacking, else to the walk; kept when standing
                fan = np.array(first.get(j, {}).get(i, [(0, 0)])); s = fan.sum(0) * (np.hypot(*fan.sum(0)) > .3 * np.hypot(*fan.T).sum())   # a fan of shots: its middle; a circle points nowhere
                if np.hypot(*s) <= 5 and q is not None and r[14] <= 0: s = (r[3] - q[3], r[4] - q[4])
                if np.hypot(*s) > 5: s = np.array(s) / np.hypot(*s); old = face.get((j, clip[i])); face[j, clip[i]] = s, old[1] if old and s @ old[0] > .8 else i
            if r[6] <= 0 or r[19] != 1: continue
            box = int(r[1]) in G.BOX_IDS; o = int(r[2])
            if o < 0 and not box: continue
            step = lambda a, b: np.hypot(b[3] - a[3], b[4] - a[4]) if a is not None and b is not None else np.nan
            s0, s1, s2 = step(q, r), step(r, w), step(w, at[i + 2].get(j) if same(i, i + 2) else None); far = r[20] != G.NIL and np.hypot(r[3] - r[20], r[4] - r[21]) > FAR; flag = BAD_PLACE * far
            if s1 > STEP_CHAR or s1 > JUMP and s0 < s1 / 3 and s2 < s1 / 3 or far: flag |= BAD_VEL   # far: the picture slides after the logic
            if r[7] <= 0 or r[6] > r[7] or q is not None and abs(q[6] / max(1, q[7]) - r[6] / max(1, r[7])) > HP_STEP: flag |= BAD_HP
            hp = min(1.0, r[6] / max(1, r[7])); s = dict(hp_abs=r[6], hp_max=r[7])
            if p is not None:
                e = status(o); im = max(float(r[11] > 0), np.nan_to_num(e.get("immune", 0.0))); s.update(e, immune=im, super=charge(p, r[14]))
                if o == me: own[i, [O[k] for k in ("super", *STATUS)]] = [np.clip(p[4] / p[5], 0, 1) if p[5] > 0 else np.nan, *(s.get(k, np.nan) for k in STATUS)]
                f = face.get((j, clip[i])); new = first.get(j, {}); go = [k for k in range(1, WIND + 1) if i + k in new and same(i, i + k)]
                if f is not None and face_on and i - f[1] >= TURN: s["face_x"], s["face_y"] = f[0]
                if go: s["windup"] = 1.0 if r[14] > 0 else np.nan   # an attack that starts in the next ticks cannot be seen yet
                elif same(i, i + WIND): s["windup"] = 0.0
            elif not box:
                t = T["char"][int(r[1]) % 1000000]; s.update(moves=t[0], shoots=max(t[1], float(j in shooters)))
            add("box" if box else "me" if p is not None and o == me else ("mate" if team.get(o) == mine else "enemy") + ("" if p is not None else "_summon"), r, 20, flag, hp, **s)
        for r in d["proj"]:
            if r[14] != 1: continue
            j = int(r[0]); friend = team.get(int(r[2])) == mine; b, e, lob, wid = T["shot"][int(r[1]) % 1000000]; flag = 0; w = nxt.get(j); rule = ""
            v = (r[3] - r[6], r[4] - r[7]) if (r[6] or r[7]) and (r[3] != r[6] or r[4] != r[7]) else (w[3] - r[3], w[4] - r[4]) if w is not None else (r[3] - q[3], r[4] - q[4]) if (q := prev.get(j)) is not None else (np.nan, np.nan)
            if r[12]:
                k = 1
                while same(i, i - k) and j in at[i - k] and at[i - k][j][12]: k += 1
                if k > ENDED: continue
                flag, rule = IGNORE, "ended shot: ignore"; v = (np.nan, np.nan)
            elif not (b if friend else e): flag, rule = IGNORE, "shot without a picture: ignore"
            sp = np.hypot(*v)
            if sp > STEP_SHOT: flag |= BAD_VEL
            if r[15] != G.NIL and np.hypot(r[3] - r[15], r[4] - r[16]) > max(FAR, FAR_T * np.nan_to_num(sp)): flag |= BAD_PLACE
            s = dict(lob=float(lob), width=wid, damage=r[9] or np.nan)   # 0: the harm comes from the area or the pet it leaves (Crow's super, Nita's), so the shot says nothing
            if lob and np.isfinite(sp):
                x, y, t = flight(r, v); k = 1
                while same(i, i + k) and j in at[i + k] and not at[i + k][j][12]: k += 1
                if same(i, i + k) and j in at[i + k]: x, y, t = *at[i + k][j][3:5], k
                s.update(land_dx=(x - r[3]) / TILE, land_dy=(y - r[4]) / TILE, land_t=t * TICK_S)
            add("mate_shot" if friend else "enemy_shot", r, 15, flag, vel=v, rule=rule, **s)
        for r in d["items"]:
            if r[8] != 1: continue
            j = int(r[0]); friend = team.get(int(r[2])) == mine; row = int(r[1]) % 1000000; cls = "mate_area" if friend else "enemy_area"
            if r[1] == G.CUBE_ITEM: add("cube", r, 9, z0=0, vel=(0.0, 0.0)); continue
            if r[1] // 1000000 == 17:
                b, e, rad, hurts, slows, heals, _, old, flash = T["area"][row]; pic = (b if friend else e) and rad > 0
                if not pic and not hurts: continue   # nothing to see and no harm: not there
                f = ids[j][0]; age = tick[i] - tick[f - 1] - 1 if f else 99; gone = pic and (age == 0 or flash and age >= FADE)   # the picture comes one tick after the area
                add(cls, r, 9, 0 if pic and not gone else IGNORE, rule="area without a picture: ignore" if not pic else "area not drawn yet or faded: ignore" if gone else "" if old else "area without damage: added", rad=rad, z0=0, vel=(0.0, 0.0), hurts=hurts, slows=slows, heals=heals, trap=0.0, left=end_of(j, i))
            elif r[1] // 1000000 == 18 and r[2] >= 0 and T["item"][row][0 if friend else 1]:
                k, timed = T["item"][row][2:]
                if k is None: add(cls, r, 9, IGNORE, z0=0, vel=(0.0, 0.0), rule="other item with a picture: ignore"); continue
                _, _, rad, hurts, slows, heals, *_ = T["area"][k]
                new = r[9] != G.NIL and (np.hypot(r[3] - r[9], r[4] - r[10]) > FAR or abs(r[5] - r[11]) > 2 * FAR)   # the client's first frame of it: nothing is drawn at the place in the dump
                add(cls, r, 9, IGNORE * new, rule="mine or bomb: added", rad=rad, vel=None if r[5] > 0 else (0.0, 0.0), hurts=hurts, slows=slows, heals=heals, trap=1.0, left=end_of(j, i) if timed else np.nan)   # a mine waits for someone
        if pst is not None:
            g = {k: float(v[i, me]) for k, v in pst.items()}
            if g["hyp_max"] > 0: own[i, O["hyper_charge"]] = min(1.0, g["hyp_charge"] / g["hyp_max"]); own[i, O["hyper_on"]] = g["hyp_left"] > 0
            if g["gad_kind"] > 0: own[i, O["gadget_ready"]] = g["gad_charges"] > 0 and g["gad_cd"] <= 0; own[i, O["gadget_uses"]] = g["gad_charges"] if g["gad_charges"] < 100 else np.nan; own[i, O["gadget_cd"]] = max(0, g["gad_cd"]) * TICK_S
    a = np.array(rows, np.float64).reshape(-1, len(LCOLS)); s = np.array(sig, np.float32).reshape(-1, len(SIG)); fr = np.array(frame, int); q = np.array(xyz, float).reshape(-1, 3); cam = z["cam"][fr].T
    a[:, L["u"]], a[:, L["v"]] = to_px(*q.T, cam, P); a[:, L["gu"]], a[:, L["gv"]] = to_px(a[:, L["gx"]], a[:, L["gy"]], 0, cam, P)
    f = a[:, L["flag"]].astype(int); a[(f & BAD_VEL) > 0, L["vx"]:L["vy"] + 1] = np.nan
    from state_vision.data import H, W
    ok = (a[:, L["u"]] >= -8) & (a[:, L["u"]] < W + 8) & (a[:, L["v"]] >= -8) & (a[:, L["v"]] < H + 8); a, s, fr, f, q, tag = a[ok], s[ok], fr[ok], f[ok], q[ok], np.array(tag)[ok].tolist()
    cnt = {k: tag.count(k) for k in RULES}
    cnt.update({"old rows": len(z["obj"]), "rows": len(a), "drawn over .1 tile from the logic": int((np.hypot(q[:, 0] - a[:, L["gx"]], q[:, 1] - a[:, L["gy"]]) > 30).sum()), "bad velocity": int((f & BAD_VEL > 0).sum()), "bad HP": int((f & BAD_HP > 0).sum()),
                "bad place": int((f & BAD_PLACE > 0).sum()), "frames score.moved() leaves out": int(moved(z).sum())})
    return dict(obj=a, obj_off=np.searchsorted(fr, np.arange(n + 1)), sig=s, own=own, counts=np.array([cnt[k] for k in RULES]))


def build(base):
    """writes <battle>.lbl.npz -> its counts per rule"""
    with np.load(base + ".npz") as q: o = label({k: q[k] for k in q.files})
    np.savez_compressed(base + ".lbl.tmp.npz", **o); os.replace(base + ".lbl.tmp.npz", path(base)); return o["counts"]


def sheet(folder, out, n=6, seed=0):
    """n frames, old labels left, repaired ones right (data.draw), from as many battles as there are"""
    import cv2, proj
    from state_vision.data import draw, read
    P = proj.load_params(); rng = np.random.default_rng(seed); fs = [b for b in names(folder) if os.path.exists(path(b))]; rows = []
    for b in [fs[k % len(fs)] for k in rng.permutation(max(n, len(fs)))[:n]]:
        z = dict(np.load(b + ".npz")); q = load(b); w = np.bincount(np.repeat(np.arange(len(z["tick"])), np.diff(q["obj_off"])), q["obj"][:, L["cls"]] >= K["enemy_shot"], len(z["tick"])) + .1
        w[np.r_[True, np.diff(z["clip"]) != 0]] = 0; i = int(rng.choice(len(w), p=w / w.sum())); f = read(b, z, i)   # frames with shots and areas more often, never a clip's first
        rows.append(np.concatenate([draw(f, z, i, P), draw(f, z, i, P, q)], 1))
    cv2.imwrite(out, np.concatenate(rows, 0))


def check():
    """one battle made by hand, 8 ticks, me = player 0 on the left; every rule and signal once"""
    import state2 as G
    from nbpc import diversity as D
    import proj
    T = tables(); ident = lambda f, t, name: t * 1000000 + [r["Name"] for r in D._rows(f, live=False) if r["Name"]].index(name)
    pj, ar, it, ch = (functools.partial(ident, f, t) for f, t in (("projectiles_skin.csv", 6), ("area_effects_skin.csv", 17), ("items.csv", 18), ("characters.csv", 16)))
    assert it("BattleRoyaleBuff") == G.CUBE_ITEM and {ch("LootBox")} == G.BOX_IDS and ch("Sniper") == G.SNIPER   # a data id counts the named rows
    N = G.NIL; X, Y = 9000, 9000; tick = [100 + i for i in range(8)]

    def char(i, data, own, x, y, hp=1000, cool=0, back=0, prot=0): return [i, data, own, x, y, 0, hp, 2000, 0, 0, 0, prot, 0, 3000, cool, 0, 0, 0, 0, 1, x - back, y, 0]

    def shot(i, data, own, x, y, z=0, v=150, src=N, end=0, trav=0, per=0, lag=60): return [i, pj(data), own, x, y, z, x - v, y, src, 900, trav, per, end, 0, 1, *((x - lag, y, z) if lag is not None else (N,) * 3)]

    def thing(i, data, own, x, y): return [i, data, own, x, y, 0, 0, 0, 1, x, y, 0]
    st = []
    for i in range(8):
        P = [[0, 0, 1, 0, 1000, 4000, 1, 0], [1, 1, 2, 0, 4000, 4000, 1, 0], [2, 1, 3, 0, 0, 4000, 1, 0], [3, 0, 4, 0, 0, 4000, 1, 0]]
        c = [char(1, G.SNIPER, 0, X, Y, back=400 if i == 0 else 140, prot=i < 2), char(2, G.SNIPER, 1, X + 40 * i, Y - 900, 800 if i >= 4 else 1000, cool=300 if i >= 2 else 0, back=17), char(3, G.SNIPER, 2, X + 200 * i, Y - 1500),
             char(4, G.SNIPER, 3, X + (0 if i < 3 else 700), Y + 600), char(5, ch("MechanicTurret"), 1, X + 900, Y), char(6, ch("ShamanPet"), 0, X + 900, Y + 300), char(7, ch("LootBox"), -1, X - 900, Y), char(8, ch("ShamanPet"), 1, X + (0 if i < 4 else 160), Y + 900)]
        j = [shot(20, "CactusProjectile", 1, X - 600 + 150 * min(i, 3), Y - 600, 400, end=1 if i >= 3 else 0), shot(21, "FuryProjectile", 1, X, Y - 300)]
        if i >= 3: j.append(shot(22, "CactusProjectile", 1, X - 900, Y + 150 * i - 1200, src=2, lag=None)); j[-1][6:8] = [X - 900, Y + 150 * i - 1350]
        if i < 5: j.append(shot(23, "VoodooProjectileEarth", 1, X - 900 + 100 * i, Y + 300, 500, 100, trav=100 + 100 * i, per=100))
        a = [thing(30, ar("IceDudeUltiArea"), 1, X, Y), thing(31, ar("CactusSpikeExplosion"), 1, X, Y), thing(32, it("Mine"), 1, X, Y + 300), thing(33, it("SilencerHugger"), 1, X, Y), thing(34, G.CUBE_ITEM, -1, X, Y)] + [thing(35, ar("Bo_def_atk_area"), 0, X, Y)] * (i < 6) \
            + [thing(36, ar("Barley_def_ulti"), 0, X, Y), thing(38, ar("Bo_def_atk_area"), 0, X, Y), thing(41, ar("RosaOverchargedUltiArea"), 0, X, Y)] * (i > 0) + [thing(37, ar("RopeDudeSuperChargeArea"), 1, X, Y)] \
            + [thing(39, it("Mine"), 1, X + 100 * i, Y - 300), thing(40, it("Mine"), 1, X, Y + 900)]
        a[-2][5] = a[-2][11] = 600 * (i < 4); a[-1][9] -= 2000 * (i == 2)
        b = [v for r in P + c + j + a for v in r]; st.append(np.array([G.MAGIC, 8 + len(b), tick[i], len(P), len(c), len(j), len(a), 0] + b, "<i4"))
    z = dict(st=np.concatenate(st).view(np.uint8), st_off=np.cumsum([0] + [4 * len(x) for x in st]), tick=np.array(tick), clip=np.zeros(8, int), local=np.zeros(8, int), cam=np.full((8, 2), 9000.0), obj=np.zeros((0, 12)))
    o = label(z); obj, sig, off = o["obj"], o["sig"], o["obj_off"]; val = lambda i, name: sig[i, S[name]]

    def at(i, j, k=None):
        """row of object j in frame i, or None"""
        q = [r for r in range(off[i], off[i + 1]) if obj[r, L["id"]] == j]; assert len(q) <= 1; return q[0] if q else None
    F = lambda i, j: int(obj[at(i, j), L["flag"]])
    r = at(2, 30); assert F(2, 30) == 0 and CLASSES[int(obj[r, 0])] == "enemy_area" and abs(obj[r, L["radius"]] - 1100 / 300) < 1e-6 and obj[r, L["data"]] == ar("IceDudeUltiArea") and val(r, "hurts") == 0   # an area that only makes slippery is drawn
    assert F(2, 31) == IGNORE and val(at(2, 31), "hurts") == 1 and at(2, 37) is None                                    # harm without a picture; nothing to see and no harm
    assert [F(i, 36) for i in range(1, 8)] == [IGNORE] + [0] * 6 and [F(i, 38) for i in range(1, 8)] == [IGNORE] + [0] * 5 + [IGNORE]   # drawn from the second tick; a burst fades
    r = at(2, 39); assert F(2, 39) == 0 and np.allclose(obj[r, 1:3], to_px(9200, 8700, 600 * HEIGHT, (9000, 9000), proj.load_params())) and np.allclose(obj[r, 5:7], (100 / 15, 0)) and np.allclose(obj[at(5, 39), 1:7:4], (to_px(9500, 8700, 0, (9000, 9000), proj.load_params())[0], 0))   # a mine in the air, and down
    assert [F(i, 40) for i in (1, 2, 3)] == [0, IGNORE, 0]                                                               # the client has only just got it
    r = at(2, 32); assert F(2, 32) == 0 and val(r, "trap") == 1 and val(r, "hurts") == 1 and obj[r, L["radius"]] == 2 and val(at(2, 30), "trap") == 0 and F(2, 33) == IGNORE   # a mine; a thing stuck to someone
    assert F(2, 21) == IGNORE and F(2, 20) == 0                                                                         # a shot without a picture
    assert [None if at(i, 20) is None else F(i, 20) for i in range(8)] == [0, 0, 0, IGNORE, IGNORE, None, None, None]   # ended shots
    P_ = proj.load_params(); r = at(2, 20); assert np.allclose(obj[r, 1:3], to_px(8640, 8400, 400 * HEIGHT, (9000, 9000), P_)) and obj[r, L["gx"]] == 8700 and np.allclose(obj[r, 10:12], to_px(8700, 8400, 0, (9000, 9000), P_))   # u, v: drawn
    r = at(5, 22); assert np.allclose(obj[r, 1:3], obj[r, 10:12]) and np.allclose(obj[r, 5:7], (0, 10))                 # not in the client's list yet: the logic's place
    assert np.allclose([obj[at(i, 3), L["vx"]] for i in range(7)], 200 / 15) and [F(i, 4) for i in range(5)] == [0, 0, BAD_VEL, 0, 0] and np.isnan(obj[at(2, 4), L["vx"]]) and obj[at(1, 4), L["vx"]] == 0   # a dash, a set-down
    assert [F(i, 8) for i in range(5)] == [0, 0, 0, BAD_VEL, 0]                                                         # a jump of one tick under the limit
    assert F(0, 1) == BAD_PLACE | BAD_VEL and F(1, 1) == 0 and [F(i, 2) for i in range(6)] == [0, 0, 0, 0, BAD_HP, 0]   # a sliding picture; HP one tick late
    r = at(4, 2); assert tuple(sig[r, :3]) == (800, 2000, 1) and val(at(4, 1), "super") == .25 and val(at(4, 7), "hp_abs") == 1000 and np.isnan(val(at(4, 7), "super"))
    assert [val(at(i, 2), "windup") for i in range(1, 5)][1:3] == [1, 0] and np.isnan(val(at(1, 2), "windup")) and np.isnan(val(at(6, 2), "windup")) and val(at(4, 3), "windup") == 0
    assert np.isnan(val(at(4, 2), "face_x")); q = label(dict(z, facing=1)); face = lambda i, j: q["sig"][at(i, j), S["face_x"]:S["face_y"] + 1].tolist()
    assert np.isnan(face(3, 2)).all() and face(4, 3) == [1, 0] and np.isnan(face(5, 2)).all() and face(6, 2) == [0, 1] and np.isnan(face(1, 1)).all()                   # walk, then the aim of the shot
    assert [val(at(i, 1), "immune") for i in (1, 2)] == [1, 0] and np.isnan(val(at(2, 1), "stun"))
    r = at(1, 23); assert val(r, "lob") == 1 and np.allclose(sig[r, S["land_dx"]:S["land_t"] + 1], (800 / 300, 0, .4)) and val(at(1, 20), "width") == .5 and val(r, "width") == 0 and val(r, "damage") == 900   # 8 of 10 steps to go
    assert np.allclose(obj[at(7, 22), 5:7], (0, 10))   # a clip's last frame
    b = np.concatenate(st); x = z["st_off"][1] // 4 + 8 + 4 * 8 + 8 * 23 + 9; assert b[x] == 900; b[x] = 0; a = label(dict(z, st=b.view(np.uint8))); assert np.isnan(a["sig"][at(1, 20), S["damage"]]) and a["sig"][at(1, 21), S["damage"]] == 900   # harm by what it leaves
    assert val(at(1, 20), "lob") == 0 and np.isnan(val(at(1, 20), "land_t"))
    assert np.allclose([val(at(i, 35), "left") for i in (0, 5)], (.3, .05)) and np.allclose(val(at(3, 36), "left"), T["area"][ar("Barley_def_ulti") % 1000000][6] - .05) and np.isnan(val(at(3, 30), "left"))   # seen to go; table time; neither
    assert T["area"][ar("RosaOverchargedUltiArea") % 1000000][6] == 600 and F(3, 41) == 0 and np.isnan(val(at(3, 41), "left"))   # a table time that is none
    assert (val(at(2, 5), "moves"), val(at(2, 5), "shoots"), val(at(2, 6), "moves"), val(at(2, 6), "shoots")) == (0, 1, 1, 0) and np.isnan(val(at(2, 2), "moves"))
    from state_vision.data import PST
    h = np.full((8, 4, len(PST)), -1); k = {n: i for i, n in enumerate(PST)}; own = lambda pst: dict(zip(OWN, label(dict(z, pst=pst, pst_cols=np.array(PST)))["own"][3].tolist()))
    for a, b in dict(hyp_left=0, hyp_charge=500, hyp_max=2000, gad_charges=2, gad_cd=60, gad_kind=1, gear_shield=0).items(): h[:, 0, k[a]] = b
    a = own(h); assert (a["super"], a["hyper_charge"], a["hyper_on"], a["gadget_ready"], a["gadget_uses"], a["gadget_cd"]) == (.25, .25, 0, 0, 2, 3) and np.isnan(a["stun"]) and np.isnan(o["own"][3, O["hyper_charge"]])
    h[:, 0, k["st_flags"]] = 1 << 2 | 1 << 4; a = own(h); assert [a[x] for x in STATUS] == [0, 0, 1, 0, 1, 0]
    h[:, 0, k["st_shield"]] = HYPER_SHIELD; a = own(h); h[:, 0, k["st_shield"]] = 43; assert (a["shield"], own(h)["shield"]) == (0, 1)   # a hypercharge's 5 % alone; 40 % and it
    b = np.concatenate(st)
    for i, x in enumerate(z["st_off"][:-1] // 4): b[x + 8 + 8 * np.arange(1, 4) + 4] = np.array([4000 * (i < 3), 4000 * (i < 2), 4000 * (i > 3)])   # charge of players 1 (still cooling down), 2, 3
    a = label(dict(z, st=b.view(np.uint8))); sup = lambda j: a["sig"][[at(i, j) for i in range(8)], S["super"]].tolist()
    assert np.array_equal([sup(j) for j in (2, 3, 4)], [[1] * 3 + [np.nan] * 5, [1] * 2 + [np.nan] * 4 + [0] * 2, [0] * 4 + [np.nan] * 2 + [1] * 2], equal_nan=True)
    assert o["counts"][RULES.index("bad HP")] == 1 and o["counts"][RULES.index("mine or bomb: added")] == 24 and o["counts"][RULES.index("area without damage: added")] == 8
    a = seen(o); k = [n in UNSEEN for n in SIG]; q = S["super"]; assert np.array_equal(a["sig"][:, q], np.where(np.isnan(sig[:, q]), np.nan, sig[:, q] >= 1), equal_nan=True); a["sig"][:, q] = sig[:, q]
    assert np.isnan(a["sig"][:, k]).all() and np.array_equal(a["sig"][:, ~np.array(k)], sig[:, ~np.array(k)], equal_nan=True) and np.isfinite(sig[:, S["left"]]).any() and np.isfinite(sig[:, S["immune"]]).any()
    assert set(UNSEEN) <= set(SIG) | set(OWN) and np.isnan(a["own"][:, O["immune"]]).all() and np.isfinite(a["own"][:, O["super"]]).all()
    print("labels OK:", len(T["area"]), "areas,", len(T["shot"]), "shots,", sum(not a[0] for a in T["shot"]), "of them without a picture")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("data", nargs="?"); ap.add_argument("out", nargs="?"); ap.add_argument("--workers", type=int, default=1); ap.add_argument("--redo", action="store_true"); ap.add_argument("--sheet", action="store_true"); a = ap.parse_args()
    if a.data is None: check()
    elif a.sheet: sheet(a.data, a.out)
    else:
        from multiprocessing import Pool
        fs = [b for b in names(a.data) if a.redo or not os.path.exists(path(b))]; tot = np.zeros(len(RULES), int)
        with Pool(a.workers) as p:
            for k, c in enumerate(p.imap_unordered(build, fs), 1):
                tot += c
                if k % 50 == 0: print(k, "of", len(fs), flush=True)
        print(f"{len(fs)} battles"); [print(f"{v:9d}  {k}") for k, v in zip(RULES, tot)]
