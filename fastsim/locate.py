"""Where on which map is she? The live bot is not told; this finds it from the walls, water and bushes it sees.

    python -m fastsim.locate       # self-check, then how often the place is right on the 25 maps at several tile error rates
The visible window of tiles (blocked / bush, unknown = -1) is slid over every known map; the best agreement wins. After the first
hit only the places she can have walked to are searched (Tracker), and several looks add up, so one unclear view does no harm."""
import numpy as np


def planes(c):
    """tile bits (H, W) -> (3, H, W): walls that stop shots, water (stops walking only), bush"""
    b = np.asarray(c).astype(int); return np.stack([b & 1, (b >> 1 & 1) & ~(b & 1), b >> 2 & 1]).astype(np.float32)


def score(view, m):
    """view (3, h, w) with NaN = not seen, m (3, H, W) -> agreement of the view with the map at every top-left tile, off-map tiles count as walls that disagree"""
    _, h, w = view.shape; P = np.pad(m, ((0, 0), (h, h), (w, w)), constant_values=.5); ok = ~np.isnan(view[0]); v = np.where(ok, view, 0); n = max(ok.sum() * 3, 1)
    H, W = P.shape[1:]; s = (H, W); f = lambda a: np.fft.rfft2(a, s); g = np.zeros((H, W)); K = np.conj(f(ok.astype(np.float32)))
    for p, q in zip(P, v): g += np.fft.irfft2(f(p * p) * K - 2 * f(p) * np.conj(f(q)), s) + (q * q).sum()
    return 1 - g[:H - h, :W - w] / n      # index (r, c) = top-left at map tile (r - h, c - w)


def best(views, M):
    """views on every map -> (map, row, col of the window's top-left, agreement, lead over the best other place)"""
    out = []
    for k, m in enumerate(M):
        s = score(views, m); r, c = np.unravel_index(s.argmax(), s.shape); t = s.copy(); t[max(r - 2, 0):r + 3, max(c - 2, 0):c + 3] = -1; out.append((s[r, c], k, r - views.shape[1], c - views.shape[2], t.max()))
    out.sort(reverse=True); a = out[0]; return a[1], a[2], a[3], a[0], a[0] - max(a[4], out[1][0] if len(out) > 1 else -1)


class Tracker:
    """adds up looks: the map's log-odds over the battle, the place by the best agreement near where she can be"""
    def __init__(self, M): self.M = M; self.s = np.zeros(len(M)); self.at = None

    def look(self, view, moved=3):
        if self.at is None or self.s.max() - np.sort(self.s)[-2 if len(self.s) > 1 else -1] < .15:
            best_ = []
            for k, m in enumerate(self.M): s = score(view, m); self.s[k] = .8 * self.s[k] + s.max(); r, c = np.unravel_index(s.argmax(), s.shape); best_.append((r, c))
            k = int(self.s.argmax()); self.k = k; r, c = best_[k]
        else:
            s = score(view, self.M[self.k]); r0, c0 = self.at; a, b = max(r0 - moved, 0), max(c0 - moved, 0); t = s[a:r0 + moved + 1, b:c0 + moved + 1]; r, c = np.unravel_index(t.argmax(), t.shape); r, c = r + a, c + b
        self.at = (int(r), int(c)); return self.k, self.at[0] - view.shape[1], self.at[1] - view.shape[2]


def window(m, y, x, err, rng, h=17, w=25, unseen=.1):
    """what the bot reads around tile (y, x): the camera's tiles, `err` of them wrong, `unseen` hidden (players, effects, HUD)"""
    P = np.full((3, h, w), np.nan, np.float32); H, W = m.shape[1:]; r0, c0 = y - 9, int(np.clip(x, 10, W - 11)) - 12
    ys, xs = np.mgrid[0:h, 0:w]; ok = (ys + r0 >= 0) & (ys + r0 < H) & (xs + c0 >= 0) & (xs + c0 < W); P[:, ok] = m[:, (ys + r0)[ok], (xs + c0)[ok]]
    bad = ok & (rng.random((h, w)) < err); one = np.eye(4, 3, dtype=np.float32)[rng.integers(0, 4, int(bad.sum()))].T; P[:, bad] = one; P[:, rng.random((h, w)) < unseen] = np.nan; return P, r0, c0


def check():
    g = np.random.default_rng(0); M = [planes(np.where(g.random((60, 60)) < .3, g.choice([3, 2, 4], (60, 60)), 0)) for _ in range(4)]
    for t in range(12): k, y, x = g.integers(4), g.integers(2, 58), g.integers(2, 58); v, r0, c0 = window(M[k], y, x, .1, g); assert best(v, M)[:3] == (k, r0, c0)
    T = Tracker(M); y = x = 20
    for t in range(12): v, r0, c0 = window(M[2], y, x, .15, g); assert T.look(v) == (2, r0, c0); y += int(g.integers(0, 3)); x += int(g.integers(0, 3))
    print("locate ok")


def real(n=60):
    import fastsim as F
    ms = F.maps(); M = [planes(np.asarray(m[3]).reshape(m[2], m[1])) for m in ms]; g = np.random.default_rng(1)
    for err in (.05, .15, .3):
        hit = near = 0
        for _ in range(n):
            k = int(g.integers(len(M))); free = np.argwhere(M[k][:2].sum(0) == 0); y, x = free[g.integers(len(free))]; v, r0, c0 = window(M[k], int(y), int(x), err, g); b = best(v, M); hit += b[:3] == (k, r0, c0); near += b[0] == k and abs(b[1] - r0) + abs(b[2] - c0) <= 2
        print("one look, %2.0f %% of tiles wrong, 10 %% hidden: exact place %.0f %%, within 2 tiles %.0f %%" % (err * 100, 100 * hit / n, 100 * near / n))


if __name__ == "__main__":
    check()
    try: real()
    except (OSError, ImportError) as e: print("real maps skipped: no game tables (%s)" % type(e).__name__)
