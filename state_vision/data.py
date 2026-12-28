"""Training data of the state network: rendered battles with the exact game state (WSL / Linux, after `source env.sh`).

    python -m state_vision.data --check                               # self-check (no game)
    python -m state_vision.data OUT --split train --workers 6 --minutes 30
    python -m state_vision.data OUT --split test --workers 4 --battles 24
    python -m state_vision.data OUT --sheet sheet.png                 # labels drawn on frames, to look at

One worker = one game instance. Every player is a native bot; every SCENE ticks some of them are moved next to player 0
(the camera's brawler) so that fights stay on screen. Train and test share no map and no skin (split_of).
Two battles in three have teams of 2 or 3 (mates), the rest are solo.
Frames: 1280 x 720 RGB, the middle 16:9 of the 2400 x 1080 render, most battles passed through H.264 as the live picture
is, stored as JPEG. A battle is OUT/<split>/<name>.jpgs (the JPEGs back to back) + <name>.npz:
  off (n + 1,) bytes | tick, clip (n,) | cam (n, 2) world anchor | obj (m, F) with obj_off (n + 1,) rows per frame, columns
  COLS | me (n, 4) world x, y, HP fraction, ammo 0..3 | tiles (k, H, W) uint8 obs_v5.SEG ids, tile_i (n,) the map of a frame
  | gas (n,) storm rings: tiles closer than that to the map edge
  | raw state dumps: st, st_off (labels can be rebuilt without rendering).
Frames of one `clip` are consecutive ticks (50 ms); test clips are long so that trackers can run on them.
obj has only what the client draws in the frame: u, v = pixel of the drawn point, gx, gy = its place on the ground.
"""
import argparse, glob, os, sys, time, zlib
from fractions import Fraction
import numpy as np

W, H, TICK_S, TILE = 1280, 720, 0.05, 300
CLASSES = ("me", "mate", "enemy", "mate_summon", "enemy_summon", "box", "cube", "enemy_shot", "mate_shot", "enemy_area", "mate_area")
COLS = ("cls", "u", "v", "gx", "gy", "vx", "vy", "hp", "radius", "id", "gu", "gv")   # world units; vx, vy tiles / s; gu, gv = pixel of (gx, gy)
C = {n: i for i, n in enumerate(COLS)}
K = {n: i for i, n in enumerate(CLASSES)}
SCENE, CLIP, SKIP = 60, 6, 10   # ticks between moves, frames per train clip, ticks between clips
SCALE, X0 = 2 / 3, 160          # full render (2400 x 1080) -> 1600 x 720, the 16:9 middle starts at column 160


def split_of(name):
    """'test' for one map / skin name in six, else 'train' (fixed by the name)"""
    return "test" if zlib.crc32(name.encode()) % 6 == 0 else "train"


def to_px(x, y, z, cam, P):
    """world -> pixel of the stored frame; cam = the anchor in world units"""
    import proj
    u, v = proj.project(x, y, z, (cam[0] * 0.16, cam[1] * 0.12), P)
    return u * SCALE - X0, v * SCALE


def to_ground(u, v, cam, P):
    """pixel of the stored frame -> world place on the ground"""
    import proj
    return proj.unproject((np.asarray(u) + X0) / SCALE, np.asarray(v) / SCALE, 0.0, (cam[0] * 0.16, cam[1] * 0.12), P)


def objects(buf, nxt, local, cam, P, areas, margin=8):
    """state dump (and the next tick's, or None) -> (rows (m, len(COLS)), me row or None): what the client draws"""
    import state2 as S
    v = S.StateView(buf, {}, None); pl = v.s["players"]; ch = v.s["chars"]
    mine = pl[pl[:, 0] == local][0, 1]; team = {int(r[0]): int(r[1]) for r in pl}
    after = {}
    if nxt is not None:
        n = S.parse(nxt)
        after = {int(r[0]): (r[3], r[4]) for r in list(n["chars"]) + list(n["proj"])} if 0 < n["tick"] - v.tick <= 2 else {}
        dt = n["tick"] - v.tick
    rows, me = [], None

    def add(cls, r, hp=0.0, rad=0.0, z=None, vel=None):
        q = after.get(int(r[0]))
        if vel is None: vel = ((q[0] - r[3]) / dt, (q[1] - r[4]) / dt) if q is not None else (np.nan, np.nan)
        z = max(0, int(r[5])) if z is None else z
        u, w = to_px(r[3], r[4], z, cam, P); gu, gw = to_px(r[3], r[4], 0, cam, P)
        if -margin <= u < W + margin and -margin <= w < H + margin:
            k = 1 / (TILE * TICK_S)
            rows.append((K[cls], u, w, r[3], r[4], vel[0] * k, vel[1] * k, hp, rad, r[0], gu, gw))

    for i, r in enumerate(ch):
        if r[18] != 0 or r[6] <= 0 or r[19] != 1: continue
        hp = r[6] / max(1, r[7]); own = int(r[2]); friend = team.get(own) == mine
        if v.box[i]: add("box", r, hp)
        elif v.brawler[i]:
            if own == local: me = (r[3], r[4], hp, max(0, r[13]) / 1000)
            add("me" if own == local else "mate" if friend else "enemy", r, hp)
        elif v.summon[i]: add("mate_summon" if friend else "enemy_summon", r, hp)
    for r in v.s["proj"]:
        if r[14] != 1 or r[12]: continue
        moved = r[6] or r[7]
        vel = ((r[3] - r[6]), (r[4] - r[7])) if moved and (r[3] != r[6] or r[4] != r[7]) else None
        add("mate_shot" if team.get(int(r[2])) == mine else "enemy_shot", r, vel=vel)
    lut, n_area = areas
    for r in v.s["items"]:
        if r[8] != 1: continue
        if r[1] == S.CUBE_ITEM: add("cube", r, z=0, vel=(0.0, 0.0)); continue
        code = int(r[1]) - 16999999   # obs_v5: area_effects_skin rows are 17xxxxxx
        if 0 < code < n_area and lut[code, 0] > 0 and lut[code, 1:].any():
            add("mate_area" if team.get(int(r[2])) == mine else "enemy_area", r, rad=lut[code, 0] * 10, z=0, vel=(0.0, 0.0))
    return np.array(rows, np.float32).reshape(-1, len(COLS)), me


class Codec:
    """H.264 round trip, frame by frame (the live picture is a compressed stream)"""

    def __init__(self, crf):
        import av
        self.e = av.CodecContext.create("libx264", "w"); self.e.width, self.e.height, self.e.pix_fmt = W, H, "yuv420p"
        self.e.time_base, self.e.framerate = Fraction(1, 20), Fraction(20)
        self.e.options = {"preset": "ultrafast", "tune": "zerolatency", "crf": str(crf)}
        self.d = av.CodecContext.create("h264", "r"); self.d.thread_type = "NONE"; self.av = av; self.last = None

    def __call__(self, f):
        for p in self.e.encode(self.av.VideoFrame.from_ndarray(f, format="rgb24")):
            for o in self.d.decode(p): self.last = o.to_ndarray(format="rgb24")
        return f if self.last is None else self.last


def tables(split):
    """-> maps, {brawler: [skin names]} of a split, themes"""
    from nbpc import diversity as D
    maps = [r["Name"] for r in D._rows("locations.csv") if r["Name"] and r["GameModeVariation"] in ("Showdown", "DuoShowdown")   # Trio maps crash this host when the storm starts
            and split_of(r["Map"]) == split]
    conf = {r["Name"]: r.get("Character") for r in D._rows("skin_confs.csv") if r["Name"]}
    heroes = {r["Name"] for r in D._rows("characters.csv") if r.get("Type") == "Hero" and len(r["Name"]) < 30 and "SuperNova" not in r["Name"]
              and r["Name"] not in ("MechaDudeBig", "CannonGirlSmall", "Godzilla", "DiggerDrill", "GeishaTransformed")}
    skins = {}
    for r in D._rows("skins.csv"):
        if r["Name"] and conf.get(r["Conf"]) in heroes and split_of(r["Name"]) == split: skins.setdefault(conf[r["Conf"]], []).append(r["Name"])
    return maps, skins, D.THEMES


def heal(inst, li):
    """player 0 below 40 % HP: set down where they stand, which heals them (a battle ends with their death)"""
    import state2 as S
    s = S.parse(inst.state_bytes()); p = s["players"][s["players"][:, 0] == li][0]
    c = s["chars"][(s["chars"][:, 0] == (p[3] if p[3] not in (0, S.NIL) else p[2])) & (s["chars"][:, 18] == 0)]
    if len(c) and 0 < c[0, 6] < .4 * c[0, 7]: inst.setup(positions={li: (int(c[0, 3]), int(c[0, 4]))})


def battle(inst, rng, split, tab, P, areas, lut, frames, base):
    """play one battle and store it; -> frames stored"""
    import cv2, state2 as S
    from nbpc import proto as Q, diversity as D
    maps, skins, themes = tab
    loc = maps[rng.integers(len(maps))]; n = D.players_of(loc)
    chr_ = [sorted(skins)[i] for i in rng.integers(len(skins), size=n)]; skin = [skins[c][rng.integers(len(skins[c]))] for c in chr_]
    div = D.make_div(location=loc, theme=None if rng.random() < .5 else themes[rng.integers(len(themes))], chr=chr_, skin=skin)
    size = int(rng.choice((1, 2, 3), p=(.4, .3, .3))); group = [0] * n   # solo, or teams of 2 / 3 in the same battle
    if size > 1:
        for k, p in enumerate(rng.permutation(n)[:n // size * size]): group[int(p)] = k // size + 1
        div["team_groups"] = group
    gas = int(rng.random() < .7); allm = 0xffffffff; pix = (1600, 720)
    inst.reset(int(rng.integers(1 << 30)), div=div, gas=gas, native_mask=allm, intro_ai=True, flags=Q.F_STATE | Q.F_MAP)
    MW, MH = inst.resp.map_w, inst.resp.map_h
    codec = Codec(int(rng.integers(20, 33))) if rng.random() < .8 else None
    q = int(rng.integers(80, 93)); jpg, rec, maps_, obj, raw = [], [], [], [], []
    inst.step(ticks=int(rng.integers(40, 300)), flags=Q.F_STATE, native_mask=allm)
    clip = 0; length = CLIP if split == "train" else 120
    while len(jpg) < frames:
        r = inst.resp; ch = S.parse(inst.state_bytes()); li = int(r.local_index)
        ctl = {int(p[0]): int(p[3]) if int(p[3]) not in (0, S.NIL) else int(p[2]) for p in ch["players"]}
        pos = {k: c for c in ch["chars"] for k, i in ctl.items() if c[0] == i and c[6] > 0 and c[18] == 0}
        if li not in pos or len(pos) < 3 or r.done: break
        tiles = lut[np.clip(inst.map_tiles().reshape(MH, MW) - 27000000 + 1, 0, 255)]
        free = np.argwhere(np.isin(tiles, (0, 4)))   # floor, bush
        x, y = pos[li][3:5]; put = {}
        if rng.random() < .3:   # another part of the map
            y, x = free[rng.integers(len(free))] * TILE + TILE // 2; put[li] = (int(x), int(y))
        d = np.hypot((free[:, 1] + .5) * TILE - x, (free[:, 0] + .5) * TILE - y); near = free[(d > 500) & (d < 3000)]
        others = [k for k in pos if k != li]; rng.shuffle(others)
        if group[li] and rng.random() < .6: others.sort(key=lambda k: group[k] != group[li])   # my team first
        if len(near):
            for k in others[:int(rng.integers(1, 6))]:
                ty, tx = near[rng.integers(len(near))]; put[k] = (int(tx * TILE + 150), int(ty * TILE + 150))
        inst.setup(positions=put, super_fill=[k for k in pos if rng.random() < .35], unprotect=list(pos))
        inst.step(ticks=4, flags=Q.F_STATE, native_mask=allm)   # the camera arrives
        for _ in range(max(1, SCENE // (CLIP + SKIP)) if split == "train" else 1):
            if split == "train": inst.step(ticks=int(rng.integers(3, 2 * SKIP - 2)), flags=Q.F_STATE, native_mask=allm)
            for t_ in range(length):
                if t_ % 10 == 0: heal(inst, li)
                inst.step(ticks=1, flags=Q.F_STATE | Q.F_PIXELS | Q.F_MAP, native_mask=allm, pix=pix); r = inst.resp
                px = inst.pixels_rgba()
                if px is None or r.done: break
                f = np.ascontiguousarray(px[::-1, X0:X0 + W, :3])
                if codec: f = codec(f)
                jpg.append(cv2.imencode(".jpg", f[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q])[1].tobytes())
                t = lut[np.clip(inst.map_tiles().reshape(MH, MW) - 27000000 + 1, 0, 255)]
                if not maps_ or (maps_[-1] != t).any(): maps_.append(t)
                raw.append(inst.state_bytes()); rec.append((r.tick, clip, r.cam_x / 0.16, r.cam_y / 0.12, li, len(maps_) - 1, S.gas_step(r.tick) * gas))
            clip += 1
    n = 0; me = []; keep = []
    for i, b in enumerate(raw):
        nxt = raw[i + 1] if i + 1 < len(raw) and rec[i + 1][1] == rec[i][1] else None
        o, m = objects(b, nxt, rec[i][4], rec[i][2:4], P, areas)
        obj.append(o); me.append(m or (np.nan,) * 4)
    if len(jpg) < 3: return 0
    rec = np.array(rec, np.float64); cum = lambda a: np.cumsum([0] + [len(x) for x in a])
    with open(base + ".jpgs.tmp", "wb") as fh: fh.writelines(jpg)
    np.savez_compressed(base + ".tmp.npz", off=cum(jpg), tick=rec[:, 0].astype(int), clip=rec[:, 1].astype(int), cam=rec[:, 2:4], tile_i=rec[:, 5].astype(int), gas=rec[:, 6].astype(int),
             local=rec[:, 4].astype(int), obj=np.concatenate(obj), obj_off=cum(obj), me=np.array(me, np.float32), tiles=np.stack(maps_),
             st=np.frombuffer(b"".join(raw), np.uint8), st_off=cum(raw), info=np.array([loc, str(div["theme"]), " ".join(chr_), " ".join(skin)]))
    os.rename(base + ".jpgs.tmp", base + ".jpgs"); os.rename(base + ".tmp.npz", base + ".npz")   # the npz last: a battle is there when it is
    return len(jpg)


def worker(a, w):
    import proj
    from obs_v5 import _area_lut, _tile_lut
    from nbpc.instance import Instance
    rng = np.random.default_rng([a.seed, w, a.split == "test"]); out = os.path.join(a.out, a.split); os.makedirs(out, exist_ok=True)
    P = proj.load_params(); tab = tables(a.split); end = time.time() + a.minutes * 60; done = k = fails = 0; inst = None
    while time.time() < end and (not a.battles or k < a.battles) and fails < 40:
        try:
            if inst is None:
                inst = Instance(w, tag=f"sv{a.split[:2]}{w}", gl=True, size="2400x1080", bell=True, log_dir=os.path.join(a.out, "logs")).start(); inst.wait_ready(120)
            n = battle(inst, rng, a.split, tab, P, _area_lut(), _tile_lut(), a.frames, os.path.join(out, f"s{a.seed}w{w}b{k:05d}"))
            done += n; k += n > 0
        except Exception as e:   # some brawlers crash this client: a new instance, the next battle
            fails += 1; print(f"worker {w}: {type(e).__name__} {str(e)[:160]}", flush=True)
            try: inst and inst.close()
            finally: inst = None
        print(f"worker {w}: {k} battles, {done} frames, {fails} restarts", flush=True) if k % 5 == 1 else None
    if inst: inst.close()
    print(f"worker {w} done: {k} battles, {done} frames, {fails} restarts", flush=True)


def names(folder):
    return sorted(f[:-4] for f in glob.glob(os.path.join(folder, "*.npz")) if not f.endswith((".tmp.npz", ".lbl.npz")))


def read(base, z, i):
    """frame i of a stored battle, RGB"""
    import cv2
    with open(base + ".jpgs", "rb") as fh:
        fh.seek(int(z["off"][i])); b = fh.read(int(z["off"][i + 1] - z["off"][i]))
    return cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)[..., ::-1]


def tile_map(z, i):
    """(H, W) SEG ids of frame i, with the storm over floor (= obs_v5.grid_classes)"""
    t = z["tiles"][z["tile_i"][i]].copy(); h, w = t.shape; y, x = np.mgrid[:h, :w]
    t[(np.minimum(np.minimum(x, y), np.minimum(w - 1 - x, h - 1 - y)) < z["gas"][i]) & (t == 0)] = 15
    return t


def draw(f, z, i, P, lab=None):
    """labels on a frame: a cross at the drawn point, a line = 0.2 s of motion, walls / bushes as dots on the ground.
    lab = labels.load(): the repaired ones, grey = ignored, magenta = place not to be trusted, a `v` / `h` behind the name = velocity /
    HP masked, a thin line to the logic's place, a yellow arrow = facing, a ring = where a thrown shot lands"""
    import cv2
    from obs_v5 import SEG
    f = np.ascontiguousarray(f[..., ::-1]).copy(); cam = z["cam"][i]; pix = lambda x, y: tuple(int(v) for v in to_px(x, y, 0, cam, P))
    if lab is not None: from state_vision.labels import BAD_HP, BAD_PLACE, BAD_VEL, IGNORE, L, S
    q = z if lab is None else lab; k0, k1 = q["obj_off"][i:i + 2]
    for j, o in enumerate(q["obj"][k0:k1], k0):
        name = CLASSES[int(o[0])]; col = (0, 0, 255) if "enemy" in name else (0, 200, 255) if name in ("box", "cube") else (0, 255, 0); mark = ""
        if lab is not None:
            s, g = q["sig"][j], int(o[L["flag"]]); col = (150, 150, 150) if g & IGNORE else (255, 0, 255) if g & BAD_PLACE else col; mark = " v" * (g & BAD_VEL > 0) + " h" * (g & BAD_HP > 0)
            cv2.line(f, (int(o[1]), int(o[2])), (int(o[10]), int(o[11])), col, 1)
            if np.isfinite(s[S["face_x"]]): cv2.arrowedLine(f, (int(o[10]), int(o[11])), pix(o[3] + 300 * s[S["face_x"]], o[4] + 300 * s[S["face_y"]]), (0, 255, 255), 2, tipLength=.3)
            if s[S["lob"]] == 1 and np.isfinite(s[S["land_t"]]): cv2.circle(f, pix(o[3] + 300 * s[S["land_dx"]], o[4] + 300 * s[S["land_dy"]]), 14, col, 2)
            mark += " windup" * (s[S["windup"]] == 1) + " trap" * (s[S["trap"]] == 1) + (f" {s[S['left']]:.1f}s" if np.isfinite(s[S["left"]]) else "")
        p = (int(o[1]), int(o[2])); cv2.drawMarker(f, p, col, cv2.MARKER_CROSS if "shot" not in name else cv2.MARKER_TILTED_CROSS, 14, 2)
        cv2.putText(f, name.replace("enemy", "e").replace("mate", "m") + mark, (p[0] + 6, p[1] - 6), 0, .45, col, 1)
        if np.isfinite(o[5]): cv2.line(f, pix(o[3], o[4]), pix(o[3] + o[5] * 60, o[4] + o[6] * 60), col, 2)
        if o[8] > 0:
            a = to_px(o[3] + o[8] * 300, o[4], 0, cam, P); cv2.ellipse(f, (int(o[10]), int(o[11])), (int(abs(a[0] - o[10])), int(abs(a[0] - o[10]) * .8)), 0, 0, 360, col, 1)
    t = tile_map(z, i)
    for ty, tx in np.argwhere(t > 0):
        u, v = to_px(tx * 300 + 150, ty * 300 + 150, 0, cam, P)
        if 0 <= u < W and 0 <= v < H: cv2.circle(f, (int(u), int(v)), 2, (0, 255, 0) if SEG[t[ty, tx]] == "bush" else (255, 200, 0) if SEG[t[ty, tx]] == "water" else (0, 0, 255) if SEG[t[ty, tx]] == "poison" else (255, 255, 255), -1)
    return f


def sheet(folder, path, n=9, seed=0):
    """n random frames with the old labels; battles that labels.py has read get a second sheet with the repaired ones (<path>_new.png)"""
    import cv2, proj
    from state_vision import labels
    P = proj.load_params(); rng = np.random.default_rng(seed); fs = names(folder); out, new = [], []
    for _ in range(n):
        b = fs[rng.integers(len(fs))]; z = np.load(b + ".npz"); i = int(rng.integers(len(z["tick"]))); f = read(b, z, i); q = labels.load(b)
        out.append(draw(f, z, i, P)); new.append(np.zeros_like(out[-1]) if q is None else draw(f, z, i, P, q))
    grid = lambda s: np.concatenate([np.concatenate(s[k:k + 3], 1) for k in range(0, n, 3)], 0)
    cv2.imwrite(path, grid(out))
    if any(x.any() for x in new): cv2.imwrite(os.path.splitext(path)[0] + "_new.png", grid(new))


def check():
    import proj, state2 as S
    P = proj.load_params(); cam = (9000.0, 9000.0)
    u, v = to_px(9300.0, 8700.0, 0.0, cam, P); x, y = to_ground(u, v, cam, P); assert abs(x - 9300) < .01 and abs(y - 8700) < .01
    pl = [[0, 0, 1, 0, 0, 1, 1, 0], [1, 1, 2, 0, 0, 1, 1, 0]]
    c = lambda i, own, x, y, seen=1: [i, S.SNIPER, own, x, y, 0, 500, 1000, 0, 0, 0, 0, 0, 2000, 0, 0, 0, 0, 0, seen, S.NIL, S.NIL, S.NIL]
    shot = lambda x: [9, 5, 1, x, 9000, 0, x - 150, 9000, 2, 1, 0, 0, 0, 0, 1, S.NIL, S.NIL, S.NIL]
    area = [7, 17000000, 1, 9000, 9600, 0, 0, 1, 1, S.NIL, S.NIL, S.NIL]

    def dump(tick, ex, seen=1):
        body = [v for r in pl + [c(1, 0, 9000, 9000), c(2, 1, ex, 8400, seen)] + [shot(9600)] + [area] for v in r]
        return np.array([S.MAGIC, 8 + len(body), tick, 2, 2, 1, 1, 0] + body, "<i4").tobytes()
    areas = (np.array([[0, 0, 0, 0], [.2, 1, 0, 0]], np.float32), 2)
    o, me = objects(dump(10, 9000), dump(11, 9030), 0, cam, P, areas)
    assert [CLASSES[int(k)] for k in o[:, 0]] == ["me", "enemy", "enemy_shot", "enemy_area"] and me[2:] == (.5, 2.0)
    assert np.allclose(o[1, 5:8], (2, 0, .5)) and np.allclose(o[2, 5:7], (10, 0)) and o[3, 8] == 2
    assert len(objects(dump(10, 9000, seen=0), None, 0, cam, P, areas)[0]) == 3   # not drawn = no label
    m = tables("train"); t = tables("test")
    assert not set(m[0]) & set(t[0]) and not {s for v in m[1].values() for s in v} & {s for v in t[1].values() for s in v}
    print(f"data OK: train {len(m[0])} maps, {len(m[1])} brawlers, {sum(map(len, m[1].values()))} skins; test {len(t[0])}, {len(t[1])}, {sum(map(len, t[1].values()))}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out", nargs="?"); ap.add_argument("--split", default="train", choices=("train", "test"))
    ap.add_argument("--workers", type=int, default=6); ap.add_argument("--minutes", type=float, default=30); ap.add_argument("--battles", type=int, default=0, help="per worker (0 = until the time is up)")
    ap.add_argument("--frames", type=int, default=360, help="per battle"); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--worker", type=int, default=-1)
    ap.add_argument("--sheet"); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    if a.check: check()
    elif a.sheet: sheet(a.out, a.sheet)
    elif a.worker >= 0: worker(a, a.worker)
    else:
        import subprocess
        ps = [subprocess.Popen([sys.executable, "-m", "state_vision.data", *sys.argv[1:], "--worker", str(w)]) for w in range(a.workers)]
        sys.exit(max(p.wait() for p in ps))
