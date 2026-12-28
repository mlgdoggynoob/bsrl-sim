"""Score what a vision system says about the test battles against the game's state.

    python -m state_vision.score                                     # self-check
    python -m state_vision.score DATA/test --ckpt RUN/last.pt --out PRED      # run the state network -> PRED/<battle>.npz
    python -m state_vision.score DATA/test --pred A B [--thr .3]     # table: one column per prediction folder
        --breakdown                  where the missed enemy shots are: crowded, alone, no picture
        --signals                    the signal columns against the labels' (needs labels.py's files)
        --brawlers A,B | --not-brawlers A,B      only what belongs to these brawlers / to anything else (names as in characters.csv)

A prediction file: rows (m, 9) = class (data.CLASSES), dx, dy world units from my brawler, vx, vy tiles / s, HP fraction,
radius tiles, score, frame; done (n,) bool = frames it read. Optional, a file without them is scored the same:
  uv (m, 2)              pixel of the drawn thing (review.py cuts its pictures there)
  sig (m, len(labels.SIG)), own (n, len(labels.OWN))   the signals of a row / of my own buttons in a frame, in the units of
      labels.py; 0 / 1 signals as a probability; NaN = says nothing
Only objects inside the policy's view count (view()); a found object = same class, within
MATCH units, one to one, nearest first. A shot reported where one has just ended (its hit is still drawn) is neither right
nor wrong. Frames before the WARM-th of a clip are left out (trackers start cold),
and so are the WARM frames after the recorder set a brawler down elsewhere (data.py SCENE; no battle has such jumps).

Three rulers (RULERS), printed side by side, never one instead of another: a kinder ruler is not a better network.
  old       data.py's labels and pairs() as it was: its table never changes, so that old scores stay comparable. It loses pairs
            where objects crowd (see pairs()): reports made from the truth itself, moved by .1 tile, score 24 % of the enemy shots
            missed and 21 % false on five rendered battles with crowded shots, and 0 / 0 on two without
  paired    the same labels, every pair found
  repaired  paired, on the labels of labels.py (<battle>.lbl.npz) for the battles that have them:
            - a row with IGNORE is not missed, and a report of its class within MATCH of it is not false;
            - a shot or area reported inside an area of the same side that only the repaired labels have is not false ("excused");
            - such an area is something to find, so a network trained without it misses it: here this ruler is the harder one.
Doubles = false reports within MATCH of an object of their class that another report has found; part of false%.
A false report has no owner: for --brawlers it goes to the owner of the nearest thing drawn in that frame."""
import argparse, functools, os
from types import SimpleNamespace
import numpy as np
from state_vision import labels as LB
from state_vision.data import C, CLASSES, K, TICK_S, TILE, names, read

MATCH, WARM, NEW = 300.0, 6, 2   # units; frames; a shot is new in its first NEW frames on screen
VIEW_X, VIEW_UP, VIEW_DOWN, SLOPE = 3850.0, 3090.0, 2330.0, -0.138   # the policy's view window around my brawler
WEAK = .1                        # predict() stores nothing under this score
SHOT0 = 6000000                  # data id of the first projectiles_skin.csv row
SHOTS, AREAS = (K["enemy_shot"], K["mate_shot"]), (K["enemy_area"], K["mate_area"])
RULERS = ("old", "paired", "repaired")
KINDS = ("no picture", "3D model only", "same or next cell", "within 1 tile", "alone")   # breakdown()
YES_NO = {"windup", "stun", "slow", "fast", "silence", "shield", "immune", "lob", "hurts", "slows", "heals", "trap", "moves", "shoots", "hyper_on", "gadget_ready"}   # 0 / 1 signals


def view(dx, dy, cx):
    """in the policy's view; cx = camera x - my x"""
    return (np.abs(dx - cx) < VIEW_X + SLOPE * dy) & (dy > -VIEW_UP) & (dy < VIEW_DOWN)


def pairs(a, b, stop=True):
    """one-to-one nearest pairs of points closer than MATCH -> [(i, j)]. stop=True is the old ruler and has a fault: it ends at the
    first pair of which one point is taken, so where objects crowd, the pairs after it count as missed and as false"""
    if not len(a) or not len(b): return []
    d = np.hypot(a[:, None, 0] - b[None, :, 0], a[:, None, 1] - b[None, :, 1]); out = []; far = d >= MATCH
    for q in np.argsort(d, axis=None):
        i, j = np.unravel_index(q, d.shape)
        if far[i, j] or stop and d[i, j] >= MATCH: break
        if d[i, j] >= MATCH: continue
        out.append((i, j)); d[i], d[:, j] = np.inf, np.inf
    return out


def ended(z, i, me, back=3):
    """places (n, 2) relative to me of the shots that ended in the last frames and may still be drawn"""
    from state2 import parse
    st, so = z["st"], z["st_off"]; p = [parse(st[so[j]:so[j + 1]].tobytes())["proj"] for j in range(max(0, i - back), i + 1) if z["clip"][j] == z["clip"][i]]
    p = np.concatenate(p); return p[p[:, 12] != 0][:, 3:5] - me[:2]


def moved(z):
    """(n,) bool: a character was set down elsewhere (over 2 tiles in one tick) in the last WARM frames"""
    from state2 import parse
    st, so = z["st"], z["st_off"]; out = np.zeros(len(so) - 1, bool); last = {}
    for i in range(len(out)):
        at = {int(r[0]): (r[3], r[4]) for r in parse(st[so[i]:so[i + 1]].tobytes())["chars"]}
        if i and z["clip"][i] == z["clip"][i - 1] and any(j in last and np.hypot(x - last[j][0], y - last[j][1]) > 2 * TILE for j, (x, y) in at.items()): out[i:i + WARM] = True
        last = at
    return out


def state(z, i):
    from state2 import parse
    return parse(z["st"][z["st_off"][i]:z["st_off"][i + 1]].tobytes())


def things(z, i):
    """everything the raw state has drawn in frame i, labelled or not: id, data id, owner (player index, -1 = nobody), x, y"""
    s = state(z, i); c = s["chars"]; p = s["proj"]; t = s["items"]
    return np.concatenate([c[(c[:, 19] == 1) & (c[:, 18] == 0) & (c[:, 6] > 0)][:, :5], p[p[:, 14] == 1][:, :5], t[t[:, 8] == 1][:, :5]])


@functools.cache
def pictures():
    """(data ids of the shots without a picture in the game's table, of those with only a 3D one): projectiles_skin.csv rows with no
    ExportName (2D), and no SCW (3D) or one. A row that names an empty picture (gen_particle_empty: Frank's wave) is neither: its trail
    shows it. Tick's bomb is 3D only: it is drawn, but 15 to 50 px beside its label, the further the higher it flies"""
    from nbpc.diversity import _rows
    r = [(SHOT0 + i, r["BlueSCW"] or r["RedSCW"]) for i, r in enumerate(_rows("projectiles_skin.csv")) if not r["BlueExportName"] and not r["RedExportName"]]
    return np.array([i for i, m in r if not m]), np.array([i for i, m in r if m])


def picker(who, but=False):
    """brawler names -> f(z, owners (n,) player indices) -> (n,) bool: theirs (but: anything else, what nobody owns included)"""
    def f(z, own):
        own = np.asarray(own, int); name = np.array(str(z["info"][2]).split() + [""]); at = np.where((own >= 0) & (own < len(name) - 1), own, -1)   # -1 = nobody
        return np.isin(name[at], who) != but
    return f


def frames(truth, pred, thr, pick=None, ruler="old"):
    """every scored frame, truth and reports matched -> namespaces:
      b, z battle | i frame | start first frame of its clip | first {id: frame it came on screen} | p the prediction file
      o (n, 12) truth rows, flag (n,), sig (n, len(SIG)) or None, t (n, 2) their places from my brawler, tv (n,) bool: counts
      q (m, 9) reports at or over thr, qi their rows in the file, qv (m,) bool: false if it found nothing
      lab the battle's repaired labels or None | got {row of o: row of q} | spare (m,) found nothing | double, excused (m,) | low the reports under thr
    ruler: one of RULERS. pick: picker()"""
    for b in truth:
        f = os.path.join(pred, os.path.basename(b) + ".npz")
        if not os.path.exists(f): continue
        z = dict(np.load(b + ".npz")); p = dict(np.load(f)); rows, done = p["rows"], p["done"]; ok = rows[:, 7] >= thr[rows[:, 0].astype(int)]
        lab = LB.load(b); L = lab if ruler == "repaired" else None; obj, off = (L["obj"], L["obj_off"]) if L else (z["obj"], z["obj_off"])
        clip = z["clip"]; seen = {}; jump = moved(z) if "st" in z else np.zeros(len(clip), bool)
        for i in range(len(clip)):
            o = obj[off[i]:off[i + 1]]; start = np.searchsorted(clip, clip[i])
            for j in o[:, C["id"]]: seen.setdefault((clip[i], j), i)
            if i - start < WARM or jump[i] or not done[i] or not np.isfinite(z["me"][i, 0]): continue
            me = z["me"][i]; cx = z["cam"][i, 0] - me[0]; qi = np.flatnonzero((rows[:, 8] == i) & ok); q = rows[qi]
            t = np.c_[o[:, C["gx"]] - me[0], o[:, C["gy"]] - me[1]]; flag = o[:, LB.L["flag"]].astype(int) if L else np.zeros(len(o), int); real = flag & LB.IGNORE == 0
            tv, qv = view(t[:, 0], t[:, 1], cx) & real, view(q[:, 1], q[:, 2], cx)
            shot = np.isin(q[:, 0], SHOTS)
            if shot.any() and "st" in z:
                e = ended(z, i, me); near = (np.hypot(q[:, None, 1] - e[None, :, 0], q[:, None, 2] - e[None, :, 1]) < 1.5 * MATCH).any(1); qv = qv & ~(shot & near)
            if pick:
                h = things(z, i); own = {int(r[0]): int(r[2]) for r in h}; tv = tv & pick(z, [own.get(int(j), -1) for j in o[:, C["id"]]])
                if len(q): qv = qv & pick(z, h[np.hypot(q[:, 1, None] + me[0] - h[None, :, 3], q[:, 2, None] + me[1] - h[None, :, 4]).argmin(1), 2])
            got = {}
            for k in range(1, len(CLASSES)):
                ti, qk = np.flatnonzero((o[:, 0] == k) & real), np.flatnonzero(q[:, 0] == k); got.update({int(ti[x]): int(qk[y]) for x, y in pairs(t[ti], q[qk, 1:3], ruler == "old")})
            spare = np.ones(len(q), bool); spare[list(got.values())] = False; taken = np.zeros(len(o), bool); taken[list(got)] = True
            d = np.hypot(q[:, 1, None] - t[None, :, 0], q[:, 2, None] - t[None, :, 1]); same = q[:, 0, None] == o[None, :, 0]; exc = np.zeros(len(q), bool)
            if L:
                old = z["obj"][z["obj_off"][i]:z["obj_off"][i + 1], C["id"]]; area = real & np.isin(o[:, 0], AREAS) & ~np.isin(o[:, C["id"]], old)
                side = np.isin(q[:, 0], (K["enemy_shot"], K["enemy_area"]))[:, None] == (o[None, :, 0] == K["enemy_area"])
                exc = spare & qv & ((same & ~real & (d < MATCH)).any(1) | np.isin(q[:, 0], SHOTS + AREAS) & (area & side & (d < np.maximum(o[:, C["radius"]] * TILE, MATCH))).any(1))
            yield SimpleNamespace(b=b, z=z, i=i, start=start, first=seen, p=p, lab=lab, o=o, flag=flag, sig=L["sig"][off[i]:off[i + 1]] if L else None, t=t, tv=tv, q=q, qi=qi, qv=qv & ~exc,
                                  got=got, spare=spare, double=spare & (same & taken & (d < MATCH)).any(1), excused=exc, low=rows[(rows[:, 8] == i) & ~ok & (rows[:, 7] >= WEAK)], clip=clip[i])


def score(truth, pred, thr, pick=None, ruler="old"):
    """-> {class: dict(n, hit, extra, err (list, tiles), vel, vel0 (new objects), known0, hp, rad, double, excused)}; pick, ruler: frames()"""
    res = {c: dict(n=0, hit=0, extra=0, err=[], vel=[], new=0, new_hit=0, vel0=[], hp=[], rad=[], double=0, excused=0) for c in CLASSES}
    for f in frames(truth, pred, thr, pick, ruler):
        o, t = f.o, f.t; cls = f.q[:, 0]
        for k, c in enumerate(CLASSES):
            if c == "me": continue
            r = res[c]; no = (cls == k) & f.spare & f.qv; r["extra"] += int(no.sum()); r["double"] += int((no & f.double).sum()); r["excused"] += int((f.excused & (cls == k)).sum())
            for x in np.flatnonzero(o[:, 0] == k):
                if not f.tv[x]: continue   # an object at the rim still explains a detection
                first = f.first[(f.clip, o[x, C["id"]])]; new = first > f.start and f.i - first < NEW; r["n"] += 1; r["new"] += new
                if x not in f.got: continue
                y = f.q[f.got[x]]; r["hit"] += 1; r["new_hit"] += new
                if not f.flag[x] & LB.BAD_PLACE: r["err"].append(np.hypot(*(y[1:3] - t[x])) / TILE)
                if np.isfinite(o[x, C["vx"]]) and not f.flag[x] & LB.BAD_VEL:
                    e = np.hypot(y[3] - o[x, C["vx"]], y[4] - o[x, C["vy"]]); r["vel"].append(e)
                    if new: r["vel0"].append(e)
                if not f.flag[x] & LB.BAD_HP: r["hp"].append(abs(y[5] - o[x, C["hp"]]))
                r["rad"].append(abs(y[6] - o[x, C["radius"]]))
    return res


def pct(a, b): return 100 * a / max(1, b)


def compare(res, title):
    """res = {ruler: score()}: every ruler's numbers side by side"""
    cell = lambda v: f"{v:8.1f}" if v is not None else "       -"; many = lambda f: "".join(cell(f(r)) for r in rs); w = 8 * len(res)
    print(f"\n{title}: {' | '.join(res)}\n{'class':13}{'n':>{w}}  {'missed%':>{w}}  {'false%':>{w}}  {'of it doubles':>{w}}  excused")
    for c in CLASSES:
        rs = [r[c] for r in res.values()]
        if any(r["n"] or r["extra"] for r in rs):
            said = lambda k: many(lambda r: pct(r[k], r["extra"] + r["hit"]) if r["extra"] + r["hit"] else None)
            print(f"{c:13}" + "".join(f"{r['n']:8d}" for r in rs) + f"  {many(lambda r: 100 - pct(r['hit'], r['n']) if r['n'] else None)}  {said('extra')}  {said('double')}  {rs[-1]['excused']:7d}")


def shot_kind(f):
    """(row numbers of the enemy shots of a frame that count, the KINDS number of each); the first kind that fits.
    Neighbours are every enemy shot drawn, whether it counts or not. Cells are net.py's: 8 px, 8 grey rows on top"""
    e = np.flatnonzero(f.o[:, 0] == K["enemy_shot"]); c = np.floor(np.c_[f.o[e, C["u"]], f.o[e, C["v"]] + 8] / 8)
    cell = np.abs(c[:, None] - c[None]).max(2) <= 1; tile = np.hypot(*(f.t[e][:, None] - f.t[e][None]).transpose(2, 0, 1)) < TILE; cell[np.diag_indices(len(e))] = tile[np.diag_indices(len(e))] = False
    data = {int(r[0]): int(r[1]) for r in things(f.z, f.i)} if "st" in f.z else {}
    d = np.array([data.get(int(j), 0) for j in f.o[e, C["id"]]], int); none, model = pictures() if data else ((), ())
    return e[f.tv[e]], np.select([np.isin(d, none), np.isin(d, model), cell.any(1), tile.any(1)], [0, 1, 2, 3], 4)[f.tv[e]]


def breakdown(truth, pred, thr, pick=None, ruler="old"):
    """where the enemy shots are missed -> {kind: dict(n, miss, weak, weak1, vel)}: weak = missed ones with a report of their class
    from WEAK to thr within MATCH, weak1 = the same with every report used once; vel = velocity errors of the found ones"""
    res = {k: dict(n=0, miss=0, weak=0, weak1=0, vel=[]) for k in KINDS}
    for f in frames(truth, pred, thr, pick, ruler):
        e, kind = shot_kind(f); lost = np.array([x not in f.got for x in e], bool); low = f.low[f.low[:, 0] == K["enemy_shot"], 1:3]
        near = np.hypot(*(f.t[e][:, None] - low[None]).transpose(2, 0, 1)) < MATCH if len(low) and len(e) else np.zeros((len(e), 1), bool); once = {np.flatnonzero(lost)[a] for a, _ in pairs(f.t[e[lost]], low, False)}
        for j, x in enumerate(e):
            r = res[KINDS[kind[j]]]; r["n"] += 1
            if lost[j]: r["miss"] += 1; r["weak"] += bool(near[j].any()); r["weak1"] += j in once
            elif np.isfinite(f.o[x, C["vx"]]) and not f.flag[x] & LB.BAD_VEL: y = f.q[f.got[x]]; r["vel"].append(np.hypot(y[3] - f.o[x, C["vx"]], y[4] - f.o[x, C["vy"]]))
    return res


def breakdown_table(res, title):
    al = {k: sum((r[k] for r in res.values()), [] if k == "vel" else 0) for k in ("n", "miss", "weak", "weak1", "vel")}
    print(f"\n{title}: missed enemy shots\n{'':20}{'n':>7}{'missed':>8}{'share of misses%':>18}{'missed%':>9}{'weak near%':>12}{'used once%':>12}  vel med mean")
    for k, r in [*res.items(), ("all", al)]:
        v = f"{np.median(r['vel']):7.2f}{np.mean(r['vel']):6.2f}" if r["vel"] else "      -     -"
        print(f"{k:20}{r['n']:7d}{r['miss']:8d}{pct(r['miss'], al['miss']):18.1f}{pct(r['miss'], r['n']):9.1f}{pct(r['weak'], r['miss']):12.1f}{pct(r['weak1'], r['miss']):12.1f} {v}")


def auc(y, s):
    """chance that a 1 scores higher than a 0 (ties half); NaN without both"""
    _, j, n = np.unique(s, return_inverse=True, return_counts=True); rank = (np.cumsum(n) - (n - 1) / 2)[j]; p = int((y == 1).sum()); m = len(y) - p
    return (rank[y == 1].sum() - p * (p + 1) / 2) / (p * m) if p and m else np.nan


def score_signals(truth, pred, thr, pick=None):
    """the reports' `sig` against the labels' on every found object that counts, and `own` on every scored frame (with pick: where my
    own brawler is one of them) -> {name: dict(n, silent (label known, report NaN), ones, bal, auc) or dict(n, silent, med, mean)}"""
    got = {("sig", k): [] for k in LB.SIG} | {("own", k): [] for k in LB.OWN}
    for f in frames(truth, pred, thr, pick, "repaired"):
        if f.lab is None: continue
        if "sig" in f.p:
            for x, y in f.got.items():
                if f.tv[x]:
                    for k, a, b in zip(LB.SIG, f.sig[x], f.p["sig"][f.qi[y]]): got["sig", k].append((a, b))
        if "own" in f.p and (pick is None or pick(f.z, [f.z["local"][f.i]])[0]):
            for k, a, b in zip(LB.OWN, f.lab["own"][f.i], f.p["own"][f.i]): got["own", k].append((a, b))
    res = {}
    for (w, k), v in got.items():
        v = np.array(v, float).reshape(-1, 2); v = v[np.isfinite(v[:, 0])]; y, s = v[np.isfinite(v[:, 1])].T
        if not len(v): continue
        r = res[f"{w}.{k}"] = dict(n=len(y), silent=len(v) - len(y))
        if k in YES_NO: one = y > .5; r.update(ones=int(one.sum()), bal=(np.mean(s[one] >= .5) + np.mean(s[~one] < .5)) / 2 if one.any() and not one.all() else np.nan, auc=auc(one, s))
        else: e = np.abs(s - y); r.update(med=np.median(e) if len(e) else np.nan, mean=np.mean(e) if len(e) else np.nan)
    return res


def signal_table(res, title):
    print(f"\n{title}: signals of the found objects\n{'signal':18}{'n':>7}{'silent':>8}{'ones':>7}{'balanced%':>11}{'AUC':>7}{'err med':>10}{'err mean':>10}")
    for k, r in res.items():
        print(f"{k:18}{r['n']:7d}{r['silent']:8d}" + (f"{r['ones']:7d}{100 * r['bal']:11.1f}{r['auc']:7.3f}" if "bal" in r else f"{'':25}{r['med']:10.3f}{r['mean']:10.3f}"))


def table(res, title):
    md = lambda v: f"{np.median(v):6.2f}{np.mean(v):6.2f}" if len(v) else "     -     -"
    print(f"\n{title}\n{'class':13}{'n':>7}{'missed%':>9}{'false%':>8}  place med mean  vel med mean  new n missed%  vel med mean  hp err  rad err")
    for c, r in res.items():
        if r["n"]: print(f"{c:13}{r['n']:7d}{100 * (1 - r['hit'] / r['n']):9.1f}{100 * r['extra'] / max(1, r['extra'] + r['hit']):8.1f}  {md(r['err'])}  {md(r['vel'])}  "
                         f"{r['new']:5d} {100 * (1 - r['new_hit'] / max(1, r['new'])):6.1f}  {md(r['vel0'])}  {np.mean(r['hp'] or [0]):6.3f}  {np.mean(r['rad'] or [0]):6.2f}")


def rows_of(d, i):
    """net.decode rows of frame i -> prediction rows (thresholded later)"""
    m = d[d[:, 0] == K["me"]]; at = m[m[:, 1].argmax(), 4:6] if len(m) else np.zeros(2); d = d[d[:, 0] != K["me"]]
    return np.c_[d[:, 0], d[:, 4:6] - at, d[:, 6:9], d[:, 9], d[:, 1], np.full(len(d), i)]


def predict(fs, ckpt, out, thr=.1, every=1):
    import torch
    from concurrent.futures import ThreadPoolExecutor
    from state_vision.net import PAD, build, decode, split
    dev = "cuda" if torch.cuda.is_available() else "cpu"; os.makedirs(out, exist_ok=True)
    n = build(); n.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True)["ema"]); n.to(dev).eval()
    with ThreadPoolExecutor(8) as ex, torch.no_grad(), torch.autocast(dev, torch.bfloat16):
        for b in fs:
            z = dict(np.load(b + ".npz")); N = len(z["tick"]); clip = z["clip"]; rows = [np.zeros((0, 9))]; uv = [np.zeros((0, 2))]; done = np.zeros(N, bool); f = {k: ex.submit(read, b, z, k) for k in range(N)}
            for i in range(2, N, every):
                if clip[i] != clip[i - 2]: continue
                x = torch.as_tensor(np.concatenate([f[i - k].result() for k in range(3)], 2)).to(dev).permute(2, 0, 1)[None].float() / 255
                o = split(n(torch.nn.functional.pad(x, (0, 0, PAD, PAD), value=114 / 255), torch.full((1, 2), TICK_S, device=dev)))
                h = o["heat"][0].float(); h = torch.where(torch.nn.functional.max_pool2d(h[None], 3, 1, 1)[0] == h, h, -99.0)
                d = decode(h.cpu().numpy(), o["reg"][0].float().cpu().numpy(), thr); rows.append(rows_of(d, i)); uv.append(d[d[:, 0] != K["me"], 2:4]); done[i] = True
            np.savez(os.path.join(out, os.path.basename(b) + ".npz"), rows=np.concatenate(rows), done=done, uv=np.concatenate(uv))


def _fake(d, n=10):
    """a made-up battle with raw states, repaired labels and reports in folder d -> its name; the same in each of its n frames (4 are scored)"""
    import state2 as S
    bare = int(pictures()[0][0]); up = SHOT0; N = S.NIL; os.makedirs(d + "/p", exist_ok=True)
    shots = [(1, 1000, 0, 1, up), (2, 1200, 0, 1, up), (3, -1500, 0, 2, bare), (4, 0, 1500, 2, up), (5, 30, 1500, 1, up), (6, -1500, -1500, 1, up)]   # id, x, y, owner, data id
    body = [[k, k, 100 + k, 0, 0, 1, 1, 0] for k in range(3)] + [[100 + k, S.SNIPER, k, x, y, 0, 500, 1000] + [0] * 11 + [1, N, N, N] for k, x, y in ((0, 0, 0), (1, 2000, 1000), (2, -2500, -1000))]
    body += [[j, k, own, x, y, 0, x, y, 0, 0, 0, 0, 0, 0, 1, N, N, N] for j, x, y, own, k in shots] + [[7, 17000000, 2, 2000, -1500, 0, 0, 1, 1, N, N, N]]
    end = [8, up, 1, -3000, 1500, 0, 0, 0, 0, 0, 0, 0, 1, 0, 1, N, N, N]; at = 3 * S.P2 + 3 * S.C2 + len(shots) * S.J2; body = sum(body, [])   # a shot that ends in frame 2
    st = [np.array([S.MAGIC, 8 + len(w), t, 3, 3, len(w[at:-S.I2]) // S.J2 + len(shots), 1, 0] + w, "<i4").tobytes() for t in range(n) for w in [body[:at] + end * (t == 2) + body[at:]]]
    row = lambda k, j, x, y, r=0: (K[k], 640 + x / 6, 360 + y / 7.3, x, y, 0, 0, 0, r, j, 640 + x / 6, 360 + y / 7.3)
    o = np.array([row("enemy_shot", *s[:3]) for s in shots]); lo = np.c_[np.vstack([o, row("enemy_area", 7, 2000, -1500, 2)]), np.zeros((7, 2))]; lo[5, 12] = LB.IGNORE
    sig = np.full((7, len(LB.SIG)), np.nan); sig[:2, LB.S["lob"]] = 1, 0; sig[3, LB.S["lob"]] = 0; sig[[0, 3], LB.S["damage"]] = 1000; own = np.full((n, len(LB.OWN)), np.nan); own[:, LB.O["super"]] = .5; own[:, LB.O["stun"]] = np.arange(n) % 2
    np.savez(d + "/b.npz", clip=np.zeros(n), obj=np.tile(o, (n, 1)), obj_off=np.arange(n + 1) * 6, me=np.tile([0.0, 0, 1, 3], (n, 1)), cam=np.zeros((n, 2)), local=np.zeros(n, int), st=np.frombuffer(b"".join(st), np.uint8),
             st_off=np.cumsum([0] + [len(v) for v in st]), info=np.array(["m", "t", "A B C", "a b c"]))
    np.savez(LB.path(d + "/b"), obj=np.tile(lo, (n, 1)), obj_off=np.arange(n + 1) * 7, sig=np.tile(sig, (n, 1)), own=own)
    say = [("enemy_shot", 1000, 0, 1), ("enemy_shot", 900, 150, 1), ("enemy_shot", 1250, 0, .2), ("enemy_shot", 0, 1500, 1), ("enemy_shot", -1500, -1700, 1),   # shot 1, a double of it, weak on 2, shot 4, beside the ignored 6
           ("enemy_shot", 2200, -1500, 1), ("mate_shot", 2200, -1500, 1), ("enemy_shot", -3000, 1500, 1)]   # in the unlabelled area, the same on the wrong side, nothing
    r = np.concatenate([[(K[c], x, y, 0, 0, 0, 0, v, i) for c, x, y, v in say] for i in range(n)]).astype(float)
    ps = np.full((n, len(say), len(LB.SIG)), np.nan); ps[:, [0, 3], LB.S["lob"]] = .9, .4; ps[:, 0, LB.S["damage"]] = 900; po = np.full((n, len(LB.OWN)), np.nan); po[:, LB.O["super"]] = .7; po[:, LB.O["stun"]] = .8 * (np.arange(n) % 2)
    np.savez(d + "/p/b.npz", rows=r, done=np.ones(n, bool), sig=ps.reshape(-1, len(LB.SIG)), own=po, uv=np.c_[640 + r[:, 1] / 6, 360 + r[:, 2] / 7.3])
    return d + "/b"


def check():
    import tempfile
    d = tempfile.mkdtemp(); t = os.path.join(d, "b"); n = 10; o = np.zeros((n, 12)); o[:, 0] = K["enemy_shot"]; o[:, C["gx"]] = 1000 + 150 * np.arange(n); o[:, C["vx"]] = 10; o[:, C["id"]] = 5
    np.savez(t + ".npz", clip=np.zeros(n), obj=o, obj_off=np.arange(n + 1), me=np.tile([0.0, 0, 1, 3], (n, 1)), cam=np.zeros((n, 2)))
    p = np.zeros((n, 9)); p[:, 0] = K["enemy_shot"]; p[:, 1] = o[:, C["gx"]] + 30; p[:, 3] = 9; p[:, 7] = 1; p[:, 8] = np.arange(n); p[7, 1] += 900
    os.makedirs(d + "/p"); np.savez(d + "/p/b.npz", rows=p, done=np.ones(n, bool)); r = score([t], d + "/p", np.zeros(11))["enemy_shot"]
    assert (r["n"], r["hit"], r["extra"], r["new"]) == (4, 3, 1, 0) and np.allclose(r["err"], .1) and np.allclose(r["vel"], 1)
    b = [_fake(d)]; P = d + "/p"; thr = np.full(11, .3); four = lambda r, *k: tuple(r[j] / 4 for j in k); q = ("n", "hit", "extra", "double", "excused")
    was, old, new = score(b, P, thr), score(b, P, thr, ruler="paired"), score(b, P, thr, ruler="repaired")
    assert four(old["enemy_shot"], *q) == (6, 3, 3, 1, 0) and four(new["enemy_shot"], *q) == (5, 2, 2, 1, 2)   # the ignored shot and what is reported in the unlabelled area
    assert four(was["enemy_shot"], *q) == (6, 2, 4, 1, 0)   # the old ruler loses the pair at the ignored shot
    assert four(old["mate_shot"], *q) == four(new["mate_shot"], *q) == (0, 0, 1, 0, 0) and four(new["enemy_area"], *q) == (1, 0, 0, 0, 0) and old["enemy_area"]["n"] == 0
    r = breakdown(b, P, thr, ruler="paired"); assert [four(v, "n", "miss", "weak", "weak1") for v in r.values()] == [(1, 1, 0, 0), (0, 0, 0, 0), (2, 1, 0, 0), (2, 1, 1, 1), (1, 0, 0, 0)] and len(r["within 1 tile"]["vel"]) == 4
    assert breakdown(b, P, thr, ruler="repaired")["alone"]["n"] == 0
    a, c = (score(b, P, thr, picker(["B"], but), "paired")["enemy_shot"] for but in (False, True)); assert four(a, *q) == (4, 2, 1, 1, 0) and four(c, *q) == (2, 1, 2, 0, 0)
    g = score_signals(b, P, thr); assert g["sig.lob"] == dict(n=8, silent=0, ones=4, bal=1, auc=1) and g["own.stun"] == dict(n=4, silent=0, ones=2, bal=1, auc=1)
    assert g["sig.damage"] == dict(n=4, silent=4, med=100, mean=100) and np.isclose(g["own.super"]["med"], .2) and set(g) == {"sig.lob", "sig.damage", "own.super", "own.stun"}
    assert auc(np.array([0, 0, 1, 1, 1]) > 0, np.array([.1, .5, .5, .4, .9])) == (1 + .5 + 1 + 0 + 1 + 1) / 6 and np.isnan(auc(np.ones(3) > 0, np.ones(3)))
    print("score OK")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("data", nargs="?"); ap.add_argument("--ckpt"); ap.add_argument("--out"); ap.add_argument("--pred", nargs="*"); ap.add_argument("--every", type=int, default=1)
    ap.add_argument("--thr", type=float, nargs="*", default=[.3], help="one, or one per class"); ap.add_argument("--breakdown", action="store_true"); ap.add_argument("--signals", action="store_true")
    ap.add_argument("--brawlers"); ap.add_argument("--not-brawlers"); a = ap.parse_args()
    if not a.data: check()
    elif a.ckpt: predict(names(a.data), a.ckpt, a.out, every=a.every)
    else:
        t = np.array(a.thr if len(a.thr) > 1 else a.thr * len(CLASSES)); fs = names(a.data); pick, who = None, ""
        if a.brawlers or a.not_brawlers:
            w = (a.brawlers or a.not_brawlers).split(","); lost = set(w) - {n for b in fs for n in str(np.load(b + ".npz")["info"][2]).split()}
            if lost: raise SystemExit(f"in none of these battles: {', '.join(sorted(lost))}")
            pick = picker(w, not a.brawlers); who = f" ({'only' if a.brawlers else 'without'} {', '.join(w)})"
        have = sum(os.path.exists(LB.path(b)) for b in fs); rulers = RULERS[:3 if have else 2]
        for p in a.pred:
            r = {k: score(fs, p, t, pick, k) for k in rulers}; table(r["old"], p + who)
            compare(r, f"{p}{who}, {have} of {len(fs)} battles with repaired labels"); table(r[rulers[-1]], f"{p}{who}, ruler {rulers[-1]}")
            if a.breakdown:
                for k in rulers: breakdown_table(breakdown(fs, p, t, pick, k), f"{p}{who}, ruler {k}")
            if a.signals: signal_table(score_signals(fs, p, t, pick), p + who)
