"""Reads training samples in blocks, for a data set bigger than the memory (train.py --loader blocks).

    python -m state_vision.pack      # self-check: every sample is seen, the order is well mixed (no game)

The plain loader opens three small pieces of a random battle per sample. Here a block = SIZE samples in a row of one battle, whose
JPEGs are read with one sequential read. Every worker holds HOLD blocks in memory and draws each sample from a random one of
them, so the 16 images of a batch come from about 14 battles (a random draw: 16); a used-up block is replaced by the next of a list shuffled
over all battles. A pass (epoch) gives every sample at least once: weight / smallest weight times, a fraction by chance.
Memory: workers x HOLD x SIZE x 1.5 frames (about 75 KB each): 14 x 64 x 3.5 MB = 3.1 GB."""
from collections import deque
import numpy as np
from torch.utils.data import IterableDataset, get_worker_info

SIZE, HOLD = 32, 64


class Blocks(IterableDataset):
    """an endless stream over train.Frames (or anything with b, z, idx, w and make())"""

    def __init__(self, ds, seed=0, size=SIZE, hold=HOLD):
        self.ds, self.seed, self.hold = ds, seed, hold; self.w = ds.w / ds.w.min(); self.blocks = []
        n = np.array([q[0] for q in ds.idx]); cut = np.flatnonzero(np.diff(n)) + 1
        for a, b in zip(np.r_[0, cut], np.r_[cut, len(n)]): self.blocks += [(int(k), int(min(k + size, b))) for k in range(a, b, size)]

    def queue(self, epoch, w, workers):
        """this worker's blocks of a pass, shuffled: [(block, its samples in random order)]"""
        out = []
        for k in np.random.default_rng([self.seed, epoch]).permutation(len(self.blocks))[w::workers]:
            a, b = self.blocks[k]; g = np.random.default_rng([self.seed, epoch, int(k)]); x = self.w[a:b]
            s = np.repeat(np.arange(a, b), np.floor(x + g.random(b - a)).astype(int)); g.shuffle(s); out.append((int(k), s.tolist()))
        return out

    def load(self, k):
        """-> get(j) = the JPEG bytes of frame j of the block's battle"""
        a, b = self.blocks[k]; n, i = self.ds.idx[a]; last = self.ds.idx[b - 1][1]; z = self.ds.z[n]; off, clip = z["off"], z["clip"]
        lo = i   # a sample needs up to 4 earlier frames of its clip
        while lo and lo > i - 4 and clip[lo - 1] == clip[i]: lo -= 1
        with open(self.ds.b[n] + ".jpgs", "rb") as f: f.seek(int(off[lo])); buf = f.read(int(off[last + 1] - off[lo]))
        return lambda j: buf[off[j] - off[lo]:off[j + 1] - off[lo]]

    def order(self, w=0, workers=1):
        """-> (sample, get) without end"""
        rng = np.random.default_rng([self.seed, w, 1 << 20]); q, epoch, held = deque(), 0, []
        if len(self.blocks) < workers: raise SystemExit(f"{len(self.blocks)} blocks for {workers} loader workers: use fewer workers")

        def pop():
            nonlocal epoch
            if not q: q.extend(self.queue(epoch, w, workers)); epoch += 1
            return q.popleft()
        for k in range(self.hold):   # the first ones are used in part, the rest later: else all would run out at the same time
            b, s = pop(); n = max(1, len(s) * (k + 1) // self.hold); held.append((self.load(b), s[:n]))
            if s[n:]: q.append((b, s[n:]))
        while True:
            k = int(rng.integers(len(held))); get, s = held[k]; yield s.pop(), get
            if not s: b, s = pop(); held[k] = self.load(b), s

    def __iter__(self):
        i = get_worker_info(); w, n = (i.id, i.num_workers) if i else (0, 1); rng = np.random.default_rng([self.seed, w])
        for q, get in self.order(w, n): yield self.ds.make(*self.ds.idx[q], rng, get)


def check():
    import os, tempfile
    from types import SimpleNamespace as NS
    d = tempfile.mkdtemp(); g = np.random.default_rng(0); ds = NS(b=[], z=[], idx=[])
    for n in range(30):   # 30 battles of 40 clips of 6 frames; a frame's bytes say which one it is
        fr = [f"{n}.{j}.".encode() * int(g.integers(1, 9)) for j in range(240)]; ds.b.append(os.path.join(d, str(n)))
        with open(ds.b[-1] + ".jpgs", "wb") as f: f.writelines(fr)
        ds.z.append(dict(off=np.cumsum([0] + [len(x) for x in fr]), clip=np.arange(240) // 6)); ds.idx += [(n, j) for j in range(240) if j % 6 > 1]
    N = len(ds.idx); ds.w = np.where(np.arange(N) % 5 == 0, 2.5, 1.0); s = Blocks(ds, seed=3, hold=32); total = ds.w.sum()
    for w in range(2):   # one worker of two: its first pass has every sample of its blocks, a weight 2.5 one 2 or 3 times
        mine = [x for k, x in s.queue(0, w, 2)]; both = mine if w == 0 else both + mine
    c = np.bincount(np.concatenate(both).astype(int), minlength=N); assert (c[ds.w == 1] == 1).all() and set(c[ds.w > 1]) == {2, 3} and abs(c.sum() / total - 1) < .02
    seen, out = np.zeros(N, int), []
    for w in range(2):
        o = s.order(w, 2)
        for _ in range(int(total * .75)):   # half of a pass each, and half as much again for what is still held
            q, get = next(o); seen[q] += 1; out.append(q); n, j = ds.idx[q]
            for b in range(5 if j % 6 >= 4 else 3): assert get(j - b).startswith(f"{n}.{j - b}.".encode()), "wrong frame"
    assert (seen > 0).all(), f"{(seen == 0).sum()} samples not seen"
    bat = np.array([q[0] for q in ds.idx]); o = bat[np.array(out)]; mix = lambda v: np.mean([len(set(v[k:k + 16])) for k in range(0, len(v) - 16, 16)])
    a, r = mix(o), mix(g.permutation(o)); assert a > .8 * r, (a, r)
    near = np.mean(np.abs(np.diff(np.array(out))) < 32); assert near < .1, near   # two samples in a row are seldom neighbours
    assert mix(bat) < .2 * r   # the measure sees an unmixed order
    print(f"pack OK: every one of {N} samples seen, {a:.1f} battles in a batch of 16 (random order {r:.1f})")


if __name__ == "__main__": check()
