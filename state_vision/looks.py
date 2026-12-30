"""Made-up map looks: a training picture's ground, walls, crates, bushes, water and the land outside the map each get other colours and another pattern,
so that the network learns what a wall is by its shape and shade and not by the colours of the few looks that the game files can draw.

    python -m state_vision.looks                                    # self-check on a made-up picture (needs no game files)
    python -m state_vision.looks DATA/train --sheet OUT.png         # real training pictures, before on the left and after on the right
    python -m state_vision.train ... --looks .5                     # half of the training samples are repainted; 0 (default): none, nothing changes

No mask is drawn by the renderer: which surface a pixel shows follows from the battle's tiles, its camera and the height of walls and bushes (HEIGHTS).
The labels' camera (engine/py/proj.py) is not quite the drawn one: near the edges tiles are drawn up to 35 px nearer to the middle. CAMERAS has both, and each
battle takes the one under which its surfaces have the plainer colours.
Things are left as they are by their colour, not by a cut-out round their label (its edge would give their place away): a pixel changes as far as its
colour is a common one on that surface, away from every label. So a thing in the colour of the ground changes with it, and what is drawn over the picture stays.
A look is the same in the three frames of a sample and its pattern lies on the ground, so that it moves as the ground does. Shapes stay: a wall of a new look
that is built differently is still new to the network. The storm's tiles are left alone."""
import argparse
import numpy as np
from state_vision.data import C, H, K, SCALE, TILE, W, X0, names, read, tile_map
from realgame.obs_v5 import SEG

SURFACES = ("kept", "ground", "wall", "crate", "bush", "water", "outside")
OF = np.array([dict(indestructible=2, bouncer=2, gravity=2, destructible_wall=3, fragile_wall=3, destructible=3, power_box=3, bush=4, faded_bush=4, water=5, poison=0, out_of_bounds=6).get(n, 1) for n in SEG], np.uint8)
HEIGHTS, STANDS = (340, 230, 120), (2, 3, 4)                  # world units from the top down; walls, crates and bushes are all about as high
CAMERAS = ({}, dict(Fx=2997., Fy=2628., th=.461, v0=445.8, oy=-177.))      # what differs from proj_params_pc.json; the second was fitted on 12 pictures of 2 drawn battles (Dec 30)
STEP = 4                                                     # px a cell of the surface map
SEEN = 4e-4                                                  # a colour that covers this share of a surface is its own
BINS = 32
# brightness and colour strength (distance from grey) each may get, and how unlike the ground it has to be (0-255 a channel)
RANGE = dict(ground=((70, 205), (0, 55), 0), wall=((55, 205), (0, 60), 40), crate=((60, 200), (10, 75), 40), bush=((60, 180), (30, 85), 50), water=((60, 200), (25, 85), 50), outside=((40, 190), (0, 60), 0))
LUMA = np.array([.299, .587, .114], np.float32)
_AT = {}


def places(k):
    """world place, from the camera's anchor, of the surface map's cells at height 0 and at each of HEIGHTS, and of every second pixel on the ground; k: of CAMERAS"""
    if k not in _AT:
        import proj
        P = {**proj.load_params(), **CAMERAS[k]}; grid = lambda w, h, st: ((np.arange(w)[None] + .5) * st, (np.arange(h)[:, None] + .5) * st); at = lambda u, v, z: tuple(np.broadcast_to(a, (v.shape[0], u.shape[1])) for a in proj.unproject((u + X0) / SCALE, v / SCALE, z, (0.0, 0.0), P))
        _AT[k] = {z: at(*grid(W // STEP, H // STEP, STEP), z) for z in (0, *HEIGHTS)}; _AT[k]["fine"] = tuple(np.ascontiguousarray(a, np.float32) for a in at(*grid(W // 2, H // 2, 2), 0))
    return _AT[k]


def surfaces(z, i, k=0):
    """frame i of a stored battle -> (H / STEP, W / STEP) index into SURFACES of what each cell shows"""
    t = np.pad(OF[tile_map(z, i)], 1, constant_values=6); cam = z["cam"][i]; at = places(k)      # one row of "outside" all round
    look = lambda q: t[np.clip(np.floor((q[1] + cam[1]) / TILE).astype(int) + 1, 0, t.shape[0] - 1), np.clip(np.floor((q[0] + cam[0]) / TILE).astype(int) + 1, 0, t.shape[1] - 1)]
    out = look(at[0]).copy()
    for h in HEIGHTS[::-1]: s = look(at[h]); up = np.isin(s, STANDS); out[up] = s[up]      # the highest one hides the others
    return out


def camera(f, z, i):
    """which of CAMERAS drew frame f: how much of the picture has the commonest surface of its colour"""
    q = f[STEP // 2::STEP, STEP // 2::STEP].astype(int) >> 4; q = q[..., 0] << 8 | q[..., 1] << 4 | q[..., 2]
    return int(np.argmax([np.bincount((surfaces(z, i, k).astype(int) * 4096 + q).ravel(), minlength=7 * 4096).reshape(7, -1).max(0).sum() for k in range(len(CAMERAS))]))


def recipe(rng):
    """a made-up look: per surface the new mean colour, contrast, turn of the hues and their strength; the pattern"""
    def colour(name):
        (y0, y1), (c0, c1), _ = RANGE[name]; d = rng.normal(size=3); d -= d @ LUMA; return rng.uniform(y0, y1) + d / max(np.abs(d).max(), 1e-6) * rng.uniform(c0, c1)
    out = dict(ground=colour("ground"))
    for n in SURFACES[2:]:
        for _ in range(20):
            out[n] = colour(n)
            if np.linalg.norm(out[n] - out["ground"]) >= RANGE[n][2] * 1.7: break
    r = {n: dict(mean=np.clip(v, 15, 240), keep=rng.random() < .12, contrast=rng.uniform(.6, 1.35), turn=rng.uniform(0, 2 * np.pi), strength=rng.uniform(.3, 1.2), rough=rng.uniform(0, 14) if n != "bush" else rng.uniform(0, 6)) for n, v in out.items()}
    return r, pattern(rng), rng.uniform(.6, 2.5) * TILE


def pattern(rng):
    """(128, 128) in -1..1, goes on at its edges: blots, tiles, or stripes"""
    import cv2
    y, x = np.mgrid[:128, :128] / 128 * 2 * np.pi; k = rng.integers(4)
    if k == 0: return np.sign(np.sin(x) * np.sin(y)).astype(np.float32) * .6                          # another floor of squares
    if k == 1: a, b = rng.integers(0, 5), rng.integers(1, 5); return np.sin(a * x + b * y).astype(np.float32)
    n = np.tile(rng.normal(size=(128, 128)).astype(np.float32), (3, 3)); n = cv2.GaussianBlur(n, (0, 0), rng.uniform(1, 7))[128:256, 128:256]; return np.clip(n / (2 * n.std()), -1, 1)


def table(f, s, o, r):
    """the newest frame, its surfaces, its label rows and a recipe -> (len(SURFACES) * BINS ** 3,), four int16 in one int64 (one look-up a pixel):
    what to add to R, G, B, and how much of the pattern"""
    import cv2
    p = f[STEP // 2::STEP, STEP // 2::STEP]; inner = cv2.erode(s, np.ones((3, 3), np.uint8)) == cv2.dilate(s, np.ones((3, 3), np.uint8)); free = inner.astype(np.uint8)
    for q in o:      # the colours of things do not count as the surface's
        n = 22 if q[0] in (K["enemy_shot"], K["mate_shot"], K["cube"]) else 48; cv2.circle(free, (int(q[C["u"]]) // STEP, (int(q[C["v"]]) - (12 if n > 40 else 0)) // STEP), n // STEP, 0, -1)
    k = free > 0; b = p[k] >> 3; out = np.zeros((len(SURFACES), BINS ** 3, 4), np.float32); g = np.arange(BINS, dtype=np.float32) * 8 + 4
    full = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3)
    for i, name in enumerate(SURFACES):
        if not i or r[name]["keep"]: continue
        q = b[s[k] == i].astype(int)
        if len(q) < 60: continue
        n = np.bincount(q[:, 0] << 10 | q[:, 1] << 5 | q[:, 2], minlength=BINS ** 3).astype(np.float32).reshape(BINS, BINS, BINS); mean = (q * 8 + 4).mean(0)
        for ax in range(3): m = np.pad(n, [(1, 1) if a == ax else (0, 0) for a in range(3)]); at = lambda a, z: m[tuple(slice(a, z) if d == ax else slice(None) for d in range(3))]; n = .5 * at(1, -1) + .25 * (at(0, -2) + at(2, None))
        w = np.minimum(1, n.reshape(-1) / (SEEN * len(q))); on = np.flatnonzero(w > .02); w = w[on, None]; e = r[name]; y = full[on] @ LUMA; ym = mean @ LUMA
        c = (full[on] - y[:, None]) - (mean - ym); a = e["turn"]; u = np.ones(3) / 3 ** .5; turn = np.cos(a) * np.eye(3) + np.sin(a) * np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]) + (1 - np.cos(a)) * np.outer(u, u)
        new = e["mean"] + e["contrast"] * (y - ym)[:, None] + e["strength"] * c @ turn.T; out[i, on, :3] = w * (np.clip(new, 0, 255) - full[on]); out[i, on, 3] = w[:, 0] * e["rough"]
    return np.ascontiguousarray(np.round(out).astype(np.int16)).view(np.int64).reshape(-1)


def repaint(fs, z, ix, o, rng):
    """frames fs (RGB, the newest first) of a stored battle (a dict: its camera is kept in it), ix = their numbers, o = label rows of the newest -> the same frames in a made-up look"""
    import cv2
    if "drawn" not in z: z["drawn"] = camera(fs[0], z, ix[0])
    r, pat, size = recipe(rng); k = z["drawn"]; ss = [surfaces(z, i, k) for i in ix]; t = table(fs[0], ss[0], o, r); x, y = places(k)["fine"]; out = []
    for f, s, i in zip(fs, ss, ix):
        cx, cy = z["cam"][i] % size; n = np.float32(128 / size); p = cv2.remap(pat, (x + np.float32(cx)) * n, (y + np.float32(cy)) * n, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); p = cv2.resize(p, (W, H), interpolation=cv2.INTER_LINEAR)
        b = (f >> 3).astype(np.int32); b = ((cv2.resize(s, (W, H), interpolation=cv2.INTER_NEAREST).astype(np.int32) << 5 | b[..., 0]) << 5 | b[..., 1]) << 5 | b[..., 2]
        *d, rough = cv2.split(t[b].view(np.int16).reshape(H, W, 4)); q = cv2.multiply(rough, p, dtype=cv2.CV_16S); out.append(cv2.add(np.ascontiguousarray(f), cv2.merge([cv2.add(c, q) for c in d]), dtype=cv2.CV_8U))
    return out


def look_of(info):
    """a stored battle's `info` -> the name of its look (location_themes.csv): the one it was drawn with, else its map's own"""
    from nbpc import diversity as D
    t = int(info[1]) if str(info[1]).isdigit() else 0; return D.name_of(t) if t else D.table("locations.csv")[str(info[0])][1]["LocationTheme"]


def sheet(folder, path, n=8, seed=0):
    """n random frames (another battle each while there are enough), before | after | the surfaces"""
    import cv2
    rng = np.random.default_rng(seed); fs = names(folder); out = []; col = np.array([(0, 0, 0), (90, 90, 90), (230, 230, 230), (200, 140, 60), (40, 200, 40), (60, 120, 255), (120, 40, 120)], np.uint8)
    for b in rng.permutation(fs * (n // len(fs) + 1))[:n]:
        z = dict(np.load(b + ".npz")); i = int(rng.integers(len(z["tick"]))); f = read(b, z, i).copy(); o = z["obj"][z["obj_off"][i]:z["obj_off"][i + 1]]
        new = repaint([f], z, [i], o, rng)[0]; s = cv2.resize(col[surfaces(z, i, z["drawn"])], (W, H), interpolation=cv2.INTER_NEAREST); out.append(np.concatenate([f, new, cv2.addWeighted(f, .5, s, .5, 0)], 1)[::2, ::2])
    cv2.imwrite(path, np.concatenate(out)[..., ::-1])


def check():
    import cv2, proj
    P = proj.load_params(); t = np.zeros((60, 60), np.uint8); t[28, 20:40] = SEG.index("indestructible"); t[33:35, 24:28] = SEG.index("bush"); cam = np.array([[9150.0, 9150.0], [9190.0, 9150.0]])
    z = dict(tiles=t[None], tile_i=np.zeros(2, int), gas=np.zeros(2, int), cam=cam); s = surfaces(z, 0); from state_vision.data import to_px
    at = lambda x, y, h=0: tuple(int(q) for q in to_px(x, y, h, cam[0], P)); cell = lambda u, v: SURFACES[s[v // STEP, u // STEP]]
    assert cell(*at(9150, 9150)) == "ground" and cell(*at(9150, 8550)) == "wall" and cell(*at(9150, 8550, 300)) == "wall" and cell(*at(7800, 10050)) == "bush" and cell(*at(9150, 8250)) == "wall"      # a wall hides the ground behind it
    g = np.random.default_rng(0); paint = np.array([(0, 0, 0), (200, 170, 120), (120, 90, 70), (0, 0, 0), (60, 150, 60), (0, 0, 0), (0, 0, 0)], np.uint8)
    def shot(i): f = paint[cv2.resize(surfaces(z, i), (W, H), interpolation=cv2.INTER_NEAREST)] + g.integers(0, 8, (H, W, 1), np.uint8); u, v = (int(q) for q in to_px(9600, 9400, 0, cam[i], P)); cv2.circle(f, (u, v), 14, (240, 20, 200), -1); return f, (u, v)
    (a, pa), (b, pb) = shot(0), shot(1); o = np.zeros((1, 12), np.float32); o[0, :3] = K["enemy_shot"], *pa; rng = np.random.default_rng(1); far = []
    for _ in range(12):
        q = repaint([a, b], z, [0, 1], o, rng); assert q[0].shape == a.shape and q[0].dtype == np.uint8
        assert np.abs(q[0][pa[1], pa[0]].astype(int) - a[pa[1], pa[0]]).max() < 3 and np.abs(q[1][pb[1], pb[0]].astype(int) - b[pb[1], pb[0]]).max() < 3      # the thing keeps its colour, also where only the older frame shows it
        far.append(np.abs(q[0][500, 200:400].astype(int) - a[500, 200:400]).mean())
        u, v = at(9000, 9600); u2, v2 = (int(k) for k in to_px(9000, 9600, 0, cam[1], P)); m = lambda f, u, v: f[v - 3:v + 4, u - 3:u + 4].mean((0, 1)); assert np.abs(m(q[0], u, v) - m(q[1], u2, v2)).max() < 6      # a spot of the ground looks the same in both
    assert z["drawn"] == 0 and np.mean(np.array(far) > 15) > .5 and np.array_equal(repaint([a], z, [0], o, np.random.default_rng(3))[0], repaint([a], z, [0], o, np.random.default_rng(3))[0])
    z["gas"][:] = 60; assert not surfaces(z, 0)[int(at(9150, 9150)[1]) // STEP, at(9150, 9150)[0] // STEP]      # storm: left alone
    print("looks OK")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("data", nargs="?"); ap.add_argument("--sheet"); ap.add_argument("--n", type=int, default=8); ap.add_argument("--seed", type=int, default=0); a = ap.parse_args()
    sheet(a.data, a.sheet, a.n, a.seed) if a.sheet else check()
