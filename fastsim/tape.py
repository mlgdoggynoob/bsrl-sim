"""Exam battles written down tick by tick, so that they can be looked at again without the game: fastsim.drift compares fastsim with them,
fastsim.copyai learns the game's own AI from them.

    python -m fastsim.host --ckpt A.pt --first 1000 --episodes 30 --n 2 --name tape --tape $SIM_WORK/fast/tapes      # records: any exam run can
    python -m fastsim.tape --check                                                                                     # self-check, no game
A tape is DIR/<k>.npz: every response of the host (its player table, HP, statuses, ...) as raw bytes, the objects of the battle (brawlers, shots,
items), the controller calls (who was sent where, who fired at what: the AI's too) and the tiles that changed. Tape(path) gives a tick
back as the host gave it, so fastsim.host.State reads it as it reads the running game. The tape ends when the player under test does."""
import glob, json, os
import numpy as np

CALL = ("tick", "char", "kind", "a", "b", "c", "d", "owner")      # kind 0 move (a, b = target), 1 fire (a, b = target, c = super, d = refused), 2 stop


class Writer:
    """one host's battles -> DIR/<k>.npz; add() is called on every response"""
    def __init__(self, out): self.out, self.cur = out, None; os.makedirs(out, exist_ok=True)

    def add(self, s):
        from nbpc import proto as P
        i = s.inst; r = i.resp
        if s.battle != self.cur: self.save(); self.cur = s.battle; self.meta = dict(tag=s.cfg["tag"], div=s.cfg["div"], start=s.start_tick, W=r.map_w, H=r.map_h); self.R, self.O, self.C, self.T, self.map = [], [], [], [], None
        m = i.map_tiles(); d = np.flatnonzero(m != self.map) if self.map is not None else np.arange(len(m)); self.map = m
        self.T.append(np.stack([np.full(len(d), len(self.R)), d, m[d]], 1).astype(np.int32)); self.R.append(np.frombuffer(bytes(r), np.uint8)); self.O.append(i.state_i32[:r.state_ints].copy()); self.C.append(np.frombuffer(i.mm, np.int32, r.rec_n * 8, P.OFF_REC).reshape(-1, 8).copy())

    def save(self):
        if self.cur is None: return
        n = lambda x: np.cumsum([0] + [len(q) for q in x]); p = os.path.join(self.out, "%d.npz" % self.meta["tag"]["k"]); R = np.stack(self.R); R[1:] ^= R[:-1].copy()      # what changed since the tick before: packs ten times smaller
        np.savez_compressed(p + ".tmp.npz", meta=json.dumps(self.meta, default=int), resp=R, obj=np.concatenate(self.O), obj_at=n(self.O), call=np.concatenate(self.C), call_at=n(self.C), tiles=np.concatenate(self.T)); os.replace(p + ".tmp.npz", p); self.cur = None


class Tape:
    """n ticks; resp(t), obj(t), calls(t) (what was ordered between tick t - 1 and t), tiles(t): data ids of the whole map (t may only grow)"""
    def __init__(self, path):
        z = np.load(path); self.meta = json.loads(str(z["meta"])); self.R = np.bitwise_xor.accumulate(z["resp"], 0); self.O, self.oa, self.C, self.ca, self.T = (z[k] for k in ("obj", "obj_at", "call", "call_at", "tiles")); self.n = len(self.R); self.at = -1; self.m = np.zeros(self.meta["W"] * self.meta["H"], np.int32); self.ta = np.searchsorted(self.T[:, 0], np.arange(self.n + 1))

    def resp(self, t):
        from nbpc import proto as P
        return P.Resp.from_buffer_copy(self.R[t].tobytes())
    def obj(self, t): return self.O[self.oa[t]:self.oa[t + 1]]
    def calls(self, t): return self.C[self.ca[t]:self.ca[t + 1]]
    def tiles(self, t):
        assert t >= self.at; d = self.T[self.ta[self.at + 1]:self.ta[t + 1]]; self.m[d[:, 1]] = d[:, 2]; self.at = t; return self.m


GEARBIT = {0: 1, 1: 2, 2: 4, 4: 8, 5: 16, 17: 32, 6: 64}      # LogicType of a gear in the game's table -> bit in the seat's gears; fastsim has no others


def view(L, tape, step, gears=True):
    """the tape as fastsim Worlds: v.at(t) fills v.W with tick t as it was, nothing hidden or late, everybody's brawler and place known; step = ticks between two calls.
    gears=True: the gears that fastsim knows are given to the players who carried them (star powers, gadgets and hypercharges of the others stay out)"""
    import fastsim as F; from realgame import env_v5 as E
    from fastsim.host import State, ids
    kind = {g["id"]: GEARBIT.get(g["type"], 0) for g in E.gear_rows()}; pj, un, ar, it, tb = ids(); a = F.kit_tables()["ar"][1]; last = np.isin(a[:, 0], (2, 3, 6, 8, 9, 10, 11, 12)) | (a[:, 10] >= 0); known = pj, un, {k: r if r >= 0 and last[r] else -1 for k, r in ar.items()}, it, tb      # COLS["ar"]: TYPE (the ones that last, as area() in fastsim.c keeps them), CHAIN: without those that fastsim is done with at once (an explosion stays in the host for some ticks)
    class View(State):
        def __init__(self): super().__init__(L, tape.meta, "clean", tape.meta["tag"]["k"], step); self.tape = tape; g = tape.meta["div"].get("gear") or [[0, 0]] * 10; self.seat = F.seats(10, loc=1, known=1, gears=[sum(kind.get(x, 0) for x in g[i]) if gears else 0 for i in range(10)])
        def left(self, q): return 0 if q[12] > 0 else max(1, round((1000 - q[10]) / max(q[11], 1)))      # one that has ended lies around for some ticks; else the rest of its way, in 1/1000 and 1/1000 a tick
        def ids(self): return known
        def at(self, t): r = tape.resp(t); self.tiles = tb[tape.tiles(t) % 1000000 + 1]; self.fill(r, tape.obj(t), tape.meta["start"], None, step); return r
    return View()


def shots(tape, t, n):
    """what the players fired between tick t and tick t + n -> {player: [(1 attack / 2 super, angle, distance)]}. Calls of summons and refused ones are left out:
    the AI's are never refused, those of the policy in seat 0 when they cost nothing (she was busy or empty)"""
    out = {}
    for k in range(t + 1, min(t + n, tape.n - 1) + 1):
        C = tape.calls(k); C = C[(C[:, 2] == 1) & (C[:, 6] == 0)]
        if not len(C): continue
        o = tape.obj(k); me = {int(o[8 + 8 * i + 2]): i for i in range(10)}; r, r1 = tape.resp(k - 1), tape.resp(k)
        for z in C:
            i = me.get(int(z[1]), -1)
            if i < 0 or not r.pl[i].alive or (i == 0 and not (r.pl[0].super_charge > r1.pl[0].super_charge if z[5] else r.pl[0].ammo > r1.pl[0].ammo + 300)): continue
            dx, dy = int(z[3]) - r.pl[i].x, int(z[4]) - r.pl[i].y; out.setdefault(i, []).append((2 if z[5] else 1, float(np.arctan2(dy, dx)), float(np.hypot(dx, dy))))
    return out


def record(a):
    """the folder of the tapes; with --ckpt battles a.first ... are played and written down first"""
    import subprocess, sys
    d = a.tapes or os.path.join(os.path.expanduser(os.environ.get("SIM_WORK", "work")), "fast", "tapes")
    if a.ckpt: subprocess.run([sys.executable, "-m", "fastsim.host", "--ckpt", a.ckpt, "--first", str(a.first), "--episodes", str(a.battles), "--n", str(a.n), "--name", "tape", "--tape", d], check=True)
    assert paths(d), "no tapes in %s: record some with --ckpt" % d
    return d


def paths(d): return sorted(glob.glob(os.path.join(d, "*.npz")), key=lambda p: int(os.path.basename(p)[:-4]))


def check():
    import tempfile, types
    from nbpc import proto as P
    r = P.Resp(); r.map_w = r.map_h = 4; mm = bytearray(P.OFF_REC + 64); m = np.arange(16, dtype=np.int32); st = np.arange(50, dtype=np.int32); g = np.random.default_rng(0); want = []
    s = types.SimpleNamespace(inst=types.SimpleNamespace(resp=r, mm=mm, state_i32=st, map_tiles=lambda: m.copy()), battle=1, cfg=dict(tag=dict(k=7), div=dict(chr=[np.int64(3)])), start_tick=200)
    with tempfile.TemporaryDirectory() as d:
        w = Writer(d)
        for t in range(30):
            r.tick = 200 + t; r.pl[3].hp = int(g.integers(9999)); r.state_ints = int(g.integers(50)); r.rec_n = t % 3; mm[P.OFF_REC:P.OFF_REC + 64] = g.integers(0, 99, 16).astype(np.int32).tobytes(); m[t % 16] += t % 2
            want.append((bytes(r), st[:r.state_ints].copy(), np.frombuffer(bytes(mm[P.OFF_REC:P.OFF_REC + 32 * r.rec_n]), np.int32).reshape(-1, 8), m.copy())); w.add(s)
        w.save(); q = Tape(paths(d)[0]); assert q.n == 30 and q.meta["start"] == 200 and q.meta["div"]["chr"] == [3]
        for t, (a, b, c, e) in enumerate(want): assert bytes(q.resp(t)) == a and (q.obj(t) == b).all() and (q.calls(t) == c).all() and (t % 4 or (q.tiles(t) == e).all())
    print("tape ok: 30 ticks read back as they were written")


if __name__ == "__main__": check()
