"""Training arenas: generated layouts of the base Showdown map (env_v5.GEN_BASE) for the curriculum's early steps.

    python -m arena --build                  # writes $SIM_WORK/genmaps_curr/<name>/{game,layout.txt} for every ARENAS entry
    python -m arena --check                  # layouts + install on a temp game copy (no host)

empty = every tile open floor, the base map's player spawns ('1' / '2') kept, no boxes, walls, bushes or water.
sparse = empty + SPARSE wall blocks and bush patches at fixed random spots (SPARSE_SEED), none near the edge; spawns kept.
An instance boots an arena with env_v5.use_genmaps(n, dirs=[game_dir(name)]); location GEN_BASE then plays it.
scenarios.grid("arena:<name>") reads layout.txt, so scenario layouts are placed on the arena's tiles.
"""
import argparse, os, re, shutil, sys
import numpy as np

ARENAS = ("empty", "sparse")
SPARSE = ((30, 2, "M"), (20, 3, "F"))   # sparse: (count, side, tile) = 30 2 x 2 walls (Wall1) + 20 3 x 3 bushes (Forest),
                                        # ~3 % + ~5 % of a 60 x 60 map (first guess: cover to break lines of fire, still open)
SPARSE_EDGE = 4                         # no cover within 4 tiles of the edge: the duels' extras + clear ring (scenarios.CLEAR_RING)
SPARSE_SEED = 6


def root():
    import env_v5 as E
    return os.path.join(E.WORK, "genmaps_curr")


def game_dir(name): return os.path.join(root(), name, "game")


def base_rows(base=None):
    import env_v5 as E
    from nbpc import diversity as D
    return D.map_reference(base or E.GEN_BASE)[1]


def layout(name, rows):
    """(H, W) array of tile codes of arena `name` built on the base map's rows"""
    bm = np.array([list(r) for r in rows])
    if name == "empty":
        m = np.full(bm.shape, ".", "<U1"); sp = np.isin(bm, ["1", "2"]); m[sp] = bm[sp]
        return m
    if name == "sparse":
        m = layout("empty", rows); H, W = m.shape; r = np.random.default_rng(SPARSE_SEED)
        for n, k, ch in SPARSE:
            for _ in range(n):
                x, y = int(r.integers(SPARSE_EDGE, W - SPARSE_EDGE - k + 1)), int(r.integers(SPARSE_EDGE, H - SPARSE_EDGE - k + 1))
                b = m[y:y + k, x:x + k]; b[b == "."] = ch          # spawns stay
        return m
    raise KeyError(name)


def install(m, out, game, mname):
    """OUT/game = symlinks to `game` except csv_logic/maps.csv, whose rows of map `mname` carry m (same row count)"""
    g = os.path.join(out, "game"); src = os.path.realpath(game)
    assert os.path.realpath(g) != src and not src.startswith(os.path.realpath(g) + os.sep), "OUT/game is the game itself"
    shutil.rmtree(g, ignore_errors=True); os.makedirs(os.path.join(g, "assets", "csv_logic"))
    for d in os.listdir(src):
        if d != "assets": os.symlink(os.path.join(src, d), os.path.join(g, d))
    for d in os.listdir(os.path.join(src, "assets")):
        if d != "csv_logic": os.symlink(os.path.join(src, "assets", d), os.path.join(g, "assets", d))
    csv = os.path.join(src, "assets", "csv_logic")
    for f in os.listdir(csv):
        if f != "maps.csv": os.symlink(os.path.join(csv, f), os.path.join(g, "assets", "csv_logic", f))
    lines = open(os.path.join(csv, "maps.csv"), encoding="utf8", newline="").read().split("\n")
    i = next(k for k, l in enumerate(lines) if l.startswith('"%s",' % mname)); j = i + 1
    while j < len(lines) and lines[j].startswith(","): j += 1
    assert j - i == len(m), (mname, j - i, len(m))       # only the Data field of each row changes
    new = [re.sub(r'^((?:"[^"]*")?),"[^"]*"', lambda q, row=row: q.group(1) + ',"%s"' % "".join(row), l, count=1) for l, row in zip(lines[i:j], m)]
    open(os.path.join(g, "assets", "csv_logic", "maps.csv"), "w", encoding="utf8", newline="").write("\n".join(lines[:i] + new + lines[j:]))
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "layout.txt"), "w").write("\n".join("".join(r) for r in m) + "\n")
    return g


def build(names=ARENAS):
    import env_v5 as E
    from nbpc import diversity as D
    mname = D.table("locations.csv")[E.GEN_BASE][1]["Map"]; rows = base_rows()
    out = {n: install(layout(n, rows), os.path.join(root(), n), os.environ["NBHOST_APK"], mname) for n in names}
    for n, g in out.items(): print("arena %s -> %s" % (n, g))
    return out


def rows_of(name):
    """the arena's layout rows (layout.txt; built on demand)"""
    p = os.path.join(root(), name, "layout.txt")
    if not os.path.exists(p): build([name])
    return [l for l in open(p).read().split("\n") if l]


def _check():
    rows = ["WW1.W", "W.B2W", "W3..W"]
    m = layout("empty", rows)
    assert m.shape == (3, 5) and m[0, 2] == "1" and m[1, 3] == "2" and (m == ".").sum() == 13, m
    big = ["." * 60] * 59 + ["1" + "." * 59]
    sp = layout("sparse", big); e = SPARSE_EDGE; inner = sp[e:-e, e:-e]
    assert sp[-1, 0] == "1" and (sp == "M").sum() + (sp == "F").sum() == (inner != ".").sum() > 0 and (sp != ".").sum() - 1 == (inner != ".").sum()
    assert 60 < (sp == "M").sum() <= 120 and 90 < (sp == "F").sum() <= 180 and (layout("sparse", big) == sp).all()   # overlaps; deterministic
    try: layout("nope", rows); raise AssertionError("unknown arena accepted")
    except KeyError: pass
    import tempfile
    with tempfile.TemporaryDirectory() as t:              # install on a fake game dir
        game = os.path.join(t, "g"); os.makedirs(os.path.join(game, "assets", "csv_logic")); os.makedirs(os.path.join(game, "lib"))
        open(os.path.join(game, "assets", "csv_logic", "tiles.csv"), "w").write("x\n")
        open(os.path.join(game, "assets", "csv_logic", "maps.csv"), "w").write('"Map","Data"\n"Other","abc"\n"M","WW1.W"\n,"W.B2W"\n,"W3..W"\n"Z","q"\n')
        g = install(m, os.path.join(t, "o"), game, "M")
        txt = open(os.path.join(g, "assets", "csv_logic", "maps.csv")).read().split("\n")
        assert txt[2] == '"M","..1.."' and txt[3] == ',"...2."' and txt[4] == ',"....."' and txt[5] == '"Z","q"' and txt[1] == '"Other","abc"', txt
        assert os.path.islink(os.path.join(g, "lib")) and os.path.islink(os.path.join(g, "assets", "csv_logic", "tiles.csv"))
        assert open(os.path.join(t, "o", "layout.txt")).read() == "..1..\n...2.\n.....\n"
    print("arena ok: %d arenas, layout + install" % len(ARENAS))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true"); ap.add_argument("--build", action="store_true")
    a = ap.parse_args()
    if a.check: return _check()
    build()


if __name__ == "__main__":
    sys.exit(main())
