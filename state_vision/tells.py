"""Full super, read off the ring round a brawler's feet. Numpy only, so that the bot can copy ring() and full().

    python -m state_vision.tells                    # self-check (no game)
    python -m state_vision.tells DATA/test [...]    # AUC on stored battles, enemies, mates and me apart, 95 % interval over battles
    python -m state_vision.tells --fit DATA/train   # new WEIGHT

The client draws a badge under every brawler, enemies too (ui.sc enemy_ / teammate_ / player_info_badge_btm, clips by name):
  player_circle                 always: a filled circle, red = enemy, blue = mate, green = me, out to .8 tile
  ulti_ready                    super full: four arcs that turn, .95 to 1.15 tile out, red = enemy, blue = mates and me
  ulti_ring                     the same in yellow, a little wider: the super is being used (seen one tick after the press in a drawn battle without
                                AI; the client shows it when the super is full and the brawler's flag +0x2bc is set). The game's own bots have it
                                on nearly always when full, so expect red arcs from people who only hold a super
  oc_ready, oc_ring             hypercharge full: four comets in the same colours, further out; oc_ulti_ready, oc_ulti_ring: both
Super below full: no arcs. The share is drawn for nobody but me (my button). The arcs come up 3 ticks after the super is full and stay 2 to
4 ticks after it is spent, as long as the cast lasts for some (labels.py leaves those frames out).

full() asks at 16 radii how much of the circle has a thin line there in the side's colour (red / blue) and in yellow, against the ground .15
tile further in and out: a floor, a bush or a big area of the same colour is no line. A logistic rule (WEIGHT, made by --fit) weighs the 32
shares: arcs lie nearer than comets and further out than the rim of the filled circle. What fools it: a badge or a fight of others on top,
and arcs hidden by bushes, walls and explosions.
On 12 rendered battles that --fit did not see (4 of the game's bots, 8 without AI, so with red arcs), hidden ones counted as misses: AUC .90 for enemies
(95 % .85 to .93), .94 for mates, .90 for me; a small convolutional net on the same patch .94, .97, .94. Never tried on a live frame.
In the bot: p = ring(frame of 1280 x 720 RGB, *feet pixel of a row of the state network), full(p, enemy), then the mean over some frames of a track.
"""
import argparse, os
import numpy as np

W, H = 1280, 720
RADII = np.arange(.6, 1.66, .05)                             # tiles
ANGLES = np.arange(72) * np.pi / 36
GAP = 3                                                      # radii between a line and the ground that it is compared with
RED, BLUE, YELLOW = (255, 114, 86), (108, 214, 255), (250, 235, 15)   # the arcs' colours as drawn (ring 1 and 2 of the controlled battles)
NEAR = 150.0                                                 # RGB distance at which a pixel has nothing of the colour
WEIGHT = {                                                   # the constant, 16 radii in the side's colour, 16 in yellow; --fit on 44 rendered battles
    "enemy": [-2.1, -2.1, -1.4, -0.5, 0.4, 1.4, 2.5, 2.5, 2.6, 2.5, 2.4, 1.9, 1.6, 0.9, 0.5, 0.2, -1.7, -1.0, 0.4, -0.0, 0.1, 1.1, 1.9, 2.2, 2.1, 2.4, 2.8, 2.7, 2.9, 3.4, 3.5, 2.9, 1.1],
    "friend": [-3.0, -0.5, -0.6, -0.8, 0.3, 2.7, 3.4, 3.4, 3.4, 2.9, 3.6, 1.9, 3.0, 2.0, 2.1, -1.1, -2.6, 1.8, 1.6, 0.6, -0.4, 1.0, 2.2, 3.0, 2.9, 3.3, 3.3, 2.4, 2.6, 3.4, 2.9, 3.8, 4.6]}


def scale(v):
    """pixels a tile at row v of a 1280 x 720 frame, along a row (up and down: .8 of it)"""
    return 45.1 + .0133 * v


def ring(f, u, v):
    """RGB frame, pixel of the feet (the state network's place) -> (len(RADII), 72, 3) float32, the ground round them; outside the frame = its edge"""
    a, c = scale(v), v - .055 * (v - 327); out = 0           # the badge sits a little nearer to the middle row than the feet do
    for r, t in ((-.02, -.02), (-.02, .02), (.02, -.02), (.02, .02)):   # the mean of four pixels: less noise of the video codec
        x = np.rint(u + a * (RADII + r)[:, None] * np.cos(ANGLES + t)).astype(int); y = np.rint(c + .8 * a * (RADII + r)[:, None] * np.sin(ANGLES + t)).astype(int)
        out = out + f[np.clip(y, 0, f.shape[0] - 1), np.clip(x, 0, f.shape[1] - 1)].astype(np.float32) / 4
    return out


def lines(p, enemy):
    """ring() -> (32,) for 16 radii, .75 to 1.5 tile, the share of the circle with a line in the side's colour, then in yellow"""
    out = []
    for c in (RED if enemy else BLUE, YELLOW):
        m = np.clip(1 - np.sqrt(((p - np.array(c, np.float32)) ** 2).sum(-1)) / NEAR, 0, 1); d = m[GAP:-GAP] - np.maximum(m[:-2 * GAP], m[2 * GAP:]); out.append(np.clip(4 * d, 0, 1).mean(1))
    return np.concatenate(out)


def full(p, enemy):
    """ring() -> chance 0..1 that the brawler's super is full; enemy: 1 for an enemy, 0 for a mate or me"""
    w = np.array(WEIGHT["enemy" if enemy else "friend"]); return float(1 / (1 + np.exp(-(w[0] + w[1:] @ lines(p, enemy)))))


def fit(x, y, ridge=.03):
    """logistic rule for full(): (1 + 32,) weights, by Newton steps; ridge on the weights of the standardised columns"""
    mu, sd = x.mean(0), x.std(0) + 1e-3; a = np.c_[np.ones(len(x)), (x - mu) / sd]; w = np.zeros(a.shape[1]); r = 2 * ridge * np.r_[0, np.ones(x.shape[1])]
    for _ in range(30): q = 1 / (1 + np.exp(-a @ w)); w -= np.linalg.solve((a * (q * (1 - q))[:, None]).T @ a / len(x) + np.diag(r + 1e-9), a.T @ (q - y) / len(x) + r * w)
    return np.r_[w[0] - (w[1:] * mu / sd).sum(), w[1:] / sd]


def auc(s, y):
    """chance that a full one scores higher than a not full one"""
    _, i, n = np.unique(s, return_inverse=True, return_counts=True); r = (np.cumsum(n) - (n - 1) / 2)[i]; a = y.sum()
    return (r[y].sum() - a * (a + 1) / 2) / (a * (len(y) - a)) if 0 < a < len(y) else np.nan


def interval(s, y, b, n=1000):
    """95 % interval of auc() when the battles b are drawn anew"""
    rng = np.random.default_rng(0); at = [np.flatnonzero(b == k) for k in np.unique(b)]
    return np.nanpercentile([auc(s[i], y[i]) for i in (np.concatenate([at[k] for k in rng.integers(len(at), size=len(at))]) for _ in range(n))], (2.5, 97.5))


def rows(bases, noise=0.0, margin=45):
    """every brawler whose charge is known -> (m, 3): battle, class 0..2 of data.CLASSES, super full, and its lines(); noise: pixels of error on the place"""
    from state_vision import labels as LB
    from state_vision.data import read
    out, x = [], []; rng = np.random.default_rng(0)
    for b, base in enumerate(bases):
        z = dict(np.load(base + ".npz")); q = LB.load(base) or LB.label(z); fr = np.repeat(np.arange(len(z["tick"])), np.diff(q["obj_off"])); o, s = q["obj"], q["sig"][:, LB.S["super"]]; seen = -1
        for j in np.flatnonzero((o[:, 0] < 3) & np.isfinite(s) & (o[:, 1] > margin) & (o[:, 1] < W - margin) & (o[:, 2] > margin) & (o[:, 2] < H - margin)):
            if fr[j] != seen: seen = fr[j]; f = read(base, z, seen)
            out.append((b, o[j, 0], s[j] >= 1)); x.append(lines(ring(f, *(o[j, 1:3] + noise * rng.normal(size=2))), o[j, 0] == 2))
    return np.array(out, float).reshape(-1, 3), np.array(x).reshape(-1, 32)


def report(folders, noise=0.0, make=False):
    from state_vision.data import CLASSES, names
    a, x = rows([b for d in folders for b in names(d)], noise)
    if make:
        for k, on in (("enemy", a[:, 1] == 2), ("friend", a[:, 1] < 2)): WEIGHT[k] = fit(x[on], a[on, 2]).round(1).tolist(); print(f'"{k}": {WEIGHT[k]},')
    for k in (2, 1, 0):
        on = a[:, 1] == k; b, y = a[on, 0], a[on, 2] > 0; w = np.array(WEIGHT["enemy" if k == 2 else "friend"]); s = w[0] + x[on] @ w[1:]
        if not 0 < y.sum() < len(y): print(f"{CLASSES[k]:6s} {len(y)} seen, {int(y.sum())} full: no AUC"); continue
        lo, hi = interval(s, y, b)
        print(f"{CLASSES[k]:6s} {len(y)} seen in {len(np.unique(b))} battles, {y.mean():.0%} full: AUC {auc(s, y):.3f} (95 % {lo:.3f} to {hi:.3f}); called full: {(s > 0)[y].mean():.0%} of the full, {(s > 0)[~y].mean():.0%} of the others")


def badge(f, u, v, col, arcs=False, comets=False, turn=0.0):
    """draws the badge as the client does (for the self-check)"""
    a, c = scale(v), v - .055 * (v - 327); y, x = np.mgrid[:f.shape[0], :f.shape[1]]; x, y = (x - u) / a, (y - c) / (.8 * a); r, t = np.hypot(x, y), (np.arctan2(y, x) + turn) % (np.pi / 2)
    f[r < .8] = f[r < .8] * .5 + np.array(col) * .5
    if arcs: f[(r > .95) & (r < 1.12) & (t < 1.3)] = col
    if comets: f[(r > 1.2) & (r < 1.32) & (t < .5)] = col


def check():
    rng = np.random.default_rng(0); red, blue, yellow = RED, BLUE, YELLOW; s = {}
    for i in range(20):   # grounds of any colour with some noise, the feet up to 3 px off
        for name, enemy, col, kw in (("red", 1, red, dict(arcs=1)), ("yellow", 1, yellow, dict(arcs=1)), ("blue", 0, blue, dict(arcs=1)), ("mate yellow", 0, yellow, dict(arcs=1)),
                                     ("none", 1, red, {}), ("mate none", 0, blue, {}), ("comets", 1, red, dict(comets=1))):
            f = np.clip(rng.integers(0, 200, 3) + rng.normal(0, 6, (H, W, 3)), 0, 255); u, v = rng.uniform(100, W - 100), rng.uniform(100, H - 100); badge(f, u, v, col, turn=rng.uniform(0, 2), **kw)
            s.setdefault(name, []).append(full(ring(f.astype(np.uint8), u + rng.uniform(-3, 3), v + rng.uniform(-3, 3)), enemy))
    lo = {k: min(v) for k, v in s.items()}; hi = {k: max(v) for k, v in s.items()}
    assert min(lo[k] for k in ("red", "yellow", "blue", "mate yellow")) > .85 > .75 > hi["comets"] and max(hi["none"], hi["mate none"]) < .25, (lo, hi)
    flat = np.full((H, W, 3), 90, np.uint8); assert max(full(ring(flat, 5, 5), 1), full(ring(flat, W + 50, H + 50), 0)) < .2   # no line; the edge of the frame
    x = rng.random((400, 32)); y = rng.random(400) < 1 / (1 + np.exp(4 - 8 * x[:, 3])); w = fit(x, y); assert np.argmax(np.abs(w[1:])) == 3 and 2 < w[4] < 9 and auc(w[0] + x @ w[1:], y) > .85   # finds the column that counts
    y = np.array([0, 0, 1, 1]) > 0; assert auc(np.array([.1, .2, .3, .4]), y) == 1 and auc(np.array([.1, .3, .3, .4]), y) == .875 and auc(np.zeros(4), y) == .5 and np.isnan(auc(y * 1.0, y | True))
    assert np.allclose(interval(np.array([0, 1, 0, 1.0]), np.array([0, 1, 0, 1]) > 0, np.array([0, 0, 1, 1])), 1)
    import proj
    from state_vision.data import to_px
    P = proj.load_params()
    for y in (7000, 9000, 11000):   # scale() is the camera's
        (u0, v0), (u1, _) = to_px(9000, y, 0, (9000, 9000), P), to_px(9300, y, 0, (9000, 9000), P); assert not 0 < v0 < H or abs(u1 - u0 - scale(v0)) < .5
    print("tells OK: lowest with arcs", round(min(lo[k] for k in ("red", "yellow", "blue", "mate yellow")), 2), "highest with comets", round(hi["comets"], 2), "with nothing", round(max(hi["none"], hi["mate none"]), 2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("data", nargs="*"); ap.add_argument("--noise", type=float, default=0.0, help="pixels of error put on every place"); ap.add_argument("--fit", action="store_true", help="make WEIGHT from these battles"); a = ap.parse_args()
    report(a.data, a.noise, a.fit) if a.data else check()
