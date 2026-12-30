"""Look at what the state network misses and makes up: pictures of random enemy-shot mistakes, sorted by hand into a floor.

    python -m state_vision.review                                          # self-check
    python -m state_vision.review DATA/test --pred PRED --out REVIEW [--n 200] [--thr .3]
    python -m state_vision.review --count REVIEW/review.csv                # after the column `verdict` is filled

Writes REVIEW/miss_01.jpg.. and false_01.jpg.. (20 items a sheet), review.csv and totals.json. An item: its number, then the frames
100 ms before, 50 ms before, now, and now with marks: green circle = enemy shot in the labels, blue circle = shot of my team,
red square = reported enemy shot, yellow square = a weak report (under the threshold); the thick one is the item.
Mistakes are those of score.py's ruler "paired" (every pair found, data.py's labels), drawn at random from all of them, --seed.
Columns: number, kind (miss / false), battle, frame, x, y (world units), guess, verdict. guess = a first sort by the raw state:
  double (another report has found that shot) | label hidden (the repaired label says IGNORE) | no picture | 3D model only (both score.pictures()) |
  shot just ended (up to .4 s ago; score.py itself lets .15 s pass) | area without label (one is drawn here) | plain
verdict = one of, by eye:
  visible      the right answer can be seen in the frames, so a better network could give it (a double too)
  hidden       it cannot be seen: covered, not drawn (yet), or it looks exactly like a shot and is none
  label wrong  the network is right: no shot there / a real enemy attack that has no label
--count: what is left when every `visible` mistake is gone = the floor. The 95 % interval (Wilson) is the luck of drawing 200
mistakes; it does not cover other battles than these."""
import argparse, csv, glob, json, os
import numpy as np
from state_vision import labels as LB, score as SC
from state_vision.data import C, CLASSES, H, K, TILE, W, names, read, to_px

FIELDS = ("number", "kind", "battle", "frame", "x", "y", "guess", "verdict")
VERDICTS = ("visible", "hidden", "label wrong")
CUT, SHOW, ROWS = 128, 192, 10   # px cut from a frame (2.5 tiles), px on the sheet, items per column (2 columns)
LIFT = 28                        # px a shot is drawn above its place on the ground (median of 5 rendered battles: 20 to 30)
ENDED = 8                        # frames back a hit may still be drawn


def guess_false(f, j, lab):
    at = f.q[j, 1:3]; far = lambda p: np.hypot(*(np.reshape(p, (-1, 2)) - at).T)
    if f.double[j]: return "double"
    me = f.z["me"][f.i][:2]
    if lab is not None and (far(lab[(lab[:, LB.L["flag"]].astype(int) & LB.IGNORE > 0) & (lab[:, 0] == K["enemy_shot"])][:, [C["gx"], C["gy"]]] - me) < SC.MATCH).any(): return "label hidden"
    if "st" not in f.z: return "plain"
    if (far(SC.ended(f.z, f.i, f.z["me"][f.i], ENDED)) < 1.5 * SC.MATCH).any(): return "shot just ended"
    from realgame.obs_v5 import _area_lut
    lut, n = _area_lut(); t = SC.things(f.z, f.i); code = t[:, 1].astype(int) - 16999999; a = (code > 0) & (code < n) & ~np.isin(t[:, 0], f.o[:, C["id"]].astype(int))   # as data.objects()
    return "area without label" if (far(t[a, 3:5] - me) < np.maximum(lut[code[a], 0] * 3000, SC.MATCH)).any() else "plain"


def mistakes(truth, pred, thr):
    """-> misses, false reports (dicts; u, v = pixel of the drawn thing), totals dict(n, hit, extra)"""
    import proj
    P = proj.load_params(); shot = K["enemy_shot"]; out = [], []; tot = dict(n=0, hit=0, extra=0)
    for f in SC.frames(truth, pred, thr, ruler="paired"):
        L = f.lab; lab = L["obj"][L["obj_off"][f.i]:L["obj_off"][f.i + 1]] if L else None; me = f.z["me"][f.i]; cam = f.z["cam"][f.i]
        px = lambda q, uv: uv if uv is not None else np.stack(to_px(me[0] + q[:, 1], me[1] + q[:, 2], 0, cam, P), 1) - (0, LIFT)
        uv = f.p.get("uv"); at = px(f.q, uv[f.qi] if uv is not None else None); low = f.low[f.low[:, 0] == shot]
        marks = dict(said=at[f.q[:, 0] == shot], weak=px(low, None))
        e = np.flatnonzero((f.o[:, 0] == shot) & f.tv); tot["n"] += len(e)
        data = {int(r[0]): int(r[1]) for r in SC.things(f.z, f.i)} if "st" in f.z else {}
        no = {int(r[C["id"]]) for r in lab if int(r[LB.L["flag"]]) & LB.IGNORE} if L else set()
        item = lambda kind, x, y, u, v, guess: dict(kind=kind, battle=os.path.basename(f.b), frame=f.i, x=round(float(x)), y=round(float(y)), guess=guess, u=float(u), v=float(v), base=f.b, marks=marks)
        for x in e:
            if x in f.got: tot["hit"] += 1; continue
            r = f.o[x]; j = int(r[C["id"]]); out[0].append(item("miss", r[C["gx"]], r[C["gy"]], r[C["u"]], r[C["v"]], "label hidden" if j in no else "no picture" if data.get(j) in SC.pictures()[0] else "3D model only" if data.get(j) in SC.pictures()[1] else "plain"))
        for j in np.flatnonzero((f.q[:, 0] == shot) & f.spare & f.qv):
            tot["extra"] += 1; out[1].append(item("false", *(me[:2] + f.q[j, 1:3]), *at[j], guess_false(f, j, lab)))
    return *out, tot


def cut(img, u, v):
    """CUT x CUT px round (u, v), grey outside the frame, SHOW x SHOW px on the sheet"""
    import cv2
    h = CUT // 2; x, y = int(np.clip(u, 0, W - 1)), int(np.clip(v, 0, H - 1)); p = cv2.copyMakeBorder(img, h, h, h, h, cv2.BORDER_CONSTANT, value=(114,) * 3)
    return cv2.resize(p[y:y + CUT, x:x + CUT], (SHOW, SHOW), interpolation=cv2.INTER_CUBIC)


def panel(it, z):
    """one item: number | -100 ms | -50 ms | now | now with marks (BGR)"""
    import cv2
    i = it["frame"]; ims = [cut(read(it["base"], z, max(j, 0))[..., ::-1], it["u"], it["v"]) for j in (i - 2, i - 1, i)]; m = ims[2].copy(); k = SHOW / CUT
    x0, y0 = int(np.clip(it["u"], 0, W - 1)) - CUT // 2, int(np.clip(it["v"], 0, H - 1)) - CUT // 2; here = lambda p: (int((p[0] - x0) * k), int((p[1] - y0) * k))
    def ring(p, col, own): cv2.circle(m, here(p), 13, col, 3 if own else 1)
    def box(p, col, own): a, b = here(p); cv2.rectangle(m, (a - 11, b - 11), (a + 11, b + 11), col, 3 if own else 1)
    for o in z["obj"][z["obj_off"][i]:z["obj_off"][i + 1]]:
        if o[0] in SC.SHOTS: ring(o[1:3], (0, 255, 0) if o[0] == K["enemy_shot"] else (255, 120, 0), it["kind"] == "miss" and abs(o[1] - it["u"]) + abs(o[2] - it["v"]) < .01)
    for p in it["marks"]["weak"]: box(p, (0, 230, 255), False)
    for p in it["marks"]["said"]: box(p, (0, 0, 255), it["kind"] == "false" and abs(p[0] - it["u"]) + abs(p[1] - it["v"]) < .01)
    tag = np.full((SHOW, 60, 3), 30, np.uint8); cv2.putText(tag, str(it["number"]), (4, SHOW // 2), 0, .8, (255, 255, 255), 2)
    return cv2.copyMakeBorder(np.concatenate([tag, *ims, m], 1), 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=(255,) * 3)


def write(truth, pred, out, thr, n=200, seed=0):
    import cv2
    path = os.path.join(out, "review.csv"); os.makedirs(out, exist_ok=True)
    if os.path.exists(path) and any(r["verdict"].strip() for r in csv.DictReader(open(path, newline=""))): raise SystemExit(f"{path} has verdicts in it: choose another --out")
    for f in glob.glob(os.path.join(out, "miss_*.jpg")) + glob.glob(os.path.join(out, "false_*.jpg")): os.remove(f)   # an earlier run's sheets
    *both, tot = mistakes(truth, pred, thr); rng = np.random.default_rng(seed); items = []; z = {}
    for v in both: items += [v[j] for j in rng.permutation(len(v))[:n]]
    for k, it in enumerate(items): it["number"] = k + 1; it["verdict"] = ""
    for kind in ("miss", "false"):
        ps = []
        for it in (it for it in items if it["kind"] == kind):
            if it["base"] not in z: z[it["base"]] = {k: v for k, v in np.load(it["base"] + ".npz").items() if k in ("off", "obj", "obj_off")}
            ps.append(panel(it, z[it["base"]]))
        for s in range(0, len(ps), 2 * ROWS):
            q = ps[s:s + 2 * ROWS]; q += [np.full_like(ps[0], 255)] * (-len(q) % 2); cv2.imwrite(os.path.join(out, f"{kind}_{s // (2 * ROWS) + 1:02d}.jpg"), np.concatenate([np.concatenate(q[r:r + 2], 1) for r in range(0, len(q), 2)]), [cv2.IMWRITE_JPEG_QUALITY, 92])
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS, extrasaction="ignore"); w.writeheader(); w.writerows(items)
    json.dump(tot, open(os.path.join(out, "totals.json"), "w"))
    print(f"{path}: {len(items)} items; {tot['n']} enemy shots, {tot['n'] - tot['hit']} missed, {tot['extra']} false reports")
    for kind, v in zip(("miss", "false"), both): print(f"  all {len(v)} of kind {kind}: " + ", ".join(f"{g} {sum(i['guess'] == g for i in v)}" for g in sorted({i["guess"] for i in v})))


def wilson(k, n, z=1.96):
    p = k / n; m = p + z * z / 2 / n; r = z * np.sqrt(p * (1 - p) / n + z * z / 4 / n / n); return (m - r) / (1 + z * z / n), (m + r) / (1 + z * z / n)


def count(path):
    """-> {(kind, labels): (now, floor, low, high)} in %, labels = 'as they are' / 'repaired' (label wrong no longer counts)"""
    rows = [r for r in csv.DictReader(open(path, newline=""))]; tot = json.load(open(os.path.join(os.path.dirname(path) or ".", "totals.json")))
    for r in rows: r["verdict"] = r["verdict"].strip().lower()
    bad = [r["number"] for r in rows if r["verdict"] and r["verdict"] not in VERDICTS]
    if bad: raise SystemExit(f"verdict must be one of {', '.join(VERDICTS)}: numbers {', '.join(bad[:20])}")
    N, hit, extra = tot["n"], tot["hit"], tot["extra"]; lost = N - hit; has = {}; res = {}
    for kind in ("miss", "false"):
        v = [r for r in rows if r["kind"] == kind and r["verdict"]]; has[kind] = {x: sum(r["verdict"] == x for r in v) for x in VERDICTS} | {"all": len(v)}
        print(f"{kind}: {len(v)} of {sum(r['kind'] == kind for r in rows)} sorted; " + ", ".join(f"{x} {has[kind][x]}" for x in VERDICTS))
        for g in sorted({r["guess"] for r in v}): print(f"   guess {g}: " + ", ".join(f"{x} {sum(r['guess'] == g and r['verdict'] == x for r in v)}" for x in VERDICTS))
    if not has["miss"]["all"] or not has["false"]["all"]: raise SystemExit("needs sorted misses and sorted false reports")
    share = lambda kind, x: has[kind][x] / has[kind]["all"]; both = lambda kind: has[kind]["hidden"] + has[kind]["label wrong"]
    mw, mh, fw = share("miss", "label wrong"), share("miss", "hidden"), share("false", "label wrong")
    calc = {("missed", "as they are"): ("miss", both, 100 * lost / N, lambda s: s * lost / N), ("missed", "repaired"): ("miss", lambda k: has[k]["hidden"], 100 * lost / N, lambda s: s * lost / (N - mw * lost)),
            ("false", "as they are"): ("false", both, 100 * extra / (extra + hit), lambda s: s * extra / (s * extra + N - (mh + mw) * lost)),
            ("false", "repaired"): ("false", lambda k: has[k]["hidden"], 100 * extra / (extra + hit), lambda s: s * extra / (s * extra + N - (mh + mw) * lost + fw * extra))}
    print(f"\n{'enemy shots':12}{'labels':14}{'now %':>8}{'floor %':>9}   95 % interval")
    for key, (kind, k, now, f) in calc.items():
        a = k(kind); n = has[kind]["all"]; res[key] = (now, *(100 * f(s) for s in (a / n, *wilson(a, n)))); print(f"{key[0]:12}{key[1]:14}{now:8.1f}{res[key][1]:9.1f}   {max(0, res[key][2]):.1f} to {res[key][3]:.1f}")
    return res


def check():
    import cv2, tempfile
    d = tempfile.mkdtemp(); b = SC._fake(d); z = dict(np.load(b + ".npz")); n = len(z["clip"]); thr = np.full(len(CLASSES), .3)
    f = np.zeros((H, W, 3), np.uint8); u, v = z["obj"][1, 1:3]; cv2.circle(f, (int(u), int(v)), 4, (255, 255, 255), -1); j = cv2.imencode(".jpg", f)[1].tobytes()   # a white dot where missed shot 2 is
    open(b + ".jpgs", "wb").write(j * n); np.savez(b + ".npz", **z, off=np.arange(n + 1) * len(j), tick=np.arange(n))
    miss, false, tot = mistakes([b], d + "/p", thr); g = lambda v: {k: sum(i["guess"] == k for i in v) for k in {i["guess"] for i in v}}
    assert tot == dict(n=24, hit=12, extra=12) and g(miss) == {"no picture": 4, "plain": 8} and g(false) == {"double": 4, "area without label": 4, "shot just ended": 4}
    p = dict(np.load(d + "/p/b.npz")); w = p["rows"][:, 2] != -1700; os.makedirs(d + "/q"); np.savez(d + "/q/b.npz", rows=p["rows"][w], done=p["done"])   # without the report beside the ignored shot, and no uv
    miss, false, _ = mistakes([b], d + "/q", thr); assert g(miss) == {"label hidden": 4, "no picture": 4, "plain": 8}
    write([b], d + "/p", d + "/r", thr, n=9, seed=1); rows = list(csv.DictReader(open(d + "/r/review.csv", newline=""))); assert tuple(rows[0]) == FIELDS and [r["number"] for r in rows] == [str(k + 1) for k in range(18)] and [r["kind"] for r in rows] == ["miss"] * 9 + ["false"] * 9
    s = cv2.imread(d + "/r/miss_01.jpg"); hit = [k for k, r in enumerate(rows[:9]) if r["x"] == "1200"]; assert hit and s.shape == (5 * (SHOW + 4), 2 * (4 * SHOW + 64), 3)
    for k in range(9): c = s[k // 2 * (SHOW + 4) + 2 + SHOW // 2, k % 2 * (4 * SHOW + 64) + 62 + SHOW // 2]; assert (c.min() > 200) == (k in hit), (k, c)   # the thing is in the middle of its cut
    for k, r in enumerate(rows): r["verdict"] = ("visible", "visible", "visible", "hidden", "label wrong", "visible", "visible", "visible", " Visible")[k % 9]
    with open(d + "/r/review.csv", "w", newline="") as fh: w = csv.DictWriter(fh, FIELDS); w.writeheader(); w.writerows(rows)
    r = count(d + "/r/review.csv"); left = 12 * 2 / 9; assert np.isclose(r["missed", "as they are"][:2], (50, 100 * left / 24)).all() and np.isclose(r["missed", "repaired"][1], 100 * 12 / 9 / (24 - 12 / 9))
    assert np.isclose(r["false", "as they are"][:2], (50, 100 * left / (left + 24 - left))).all() and all(a < b < c for _, b, a, c in r.values()) and np.allclose(wilson(2, 9), (.0632, .5474), atol=1e-3)
    try: write([b], d + "/p", d + "/r", thr); raise AssertionError("verdicts overwritten")
    except SystemExit: pass
    print("review OK")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("data", nargs="?"); ap.add_argument("--pred"); ap.add_argument("--out"); ap.add_argument("--n", type=int, default=200, help="misses, and as many false reports"); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--thr", type=float, nargs="*", default=[.3], help="one, or one per class, as in score.py"); ap.add_argument("--count", metavar="CSV"); a = ap.parse_args()
    if a.count: count(a.count)
    elif not a.data: check()
    else: write(names(a.data), a.pred, a.out, np.array(a.thr if len(a.thr) > 1 else a.thr * len(CLASSES)), a.n, a.seed)
