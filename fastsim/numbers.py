"""The newest game's numbers for practice, while the exam stays on the game build in engine/game.

    python -m fastsim.numbers ../bsrl/dev/docs/game_data/game_csvs.csv      # once, and again after a game update
    python -m fastsim.train ... --numbers current                          # practice with them; fastsim.judge and the export follow the checkpoint
    python -m fastsim.numbers --check                                      # self-check, no game
    python -m fastsim.numbers --diff                                       # what differs from the build, brawler by brawler
FILE is the bot's mirror of the game's tables: one line per cell (file, row, name, column, type, value), written by the bot's
dev/tools/update_game_data.py. The tables that kits.py reads go into $SIM_WORK/fast/numbers.json: made from the game's files, so never
into git. Maps, the reward and the rules of Showdown stay as they are."""
import argparse, csv, json, os, sys

FILES = ("characters.csv", "skills.csv", "projectiles_logic.csv", "projectiles_skin.csv", "area_effects_logic.csv", "area_effects_skin.csv", "status_effects_logic.csv", "items.csv", "items_logic.csv",
         "accessories.csv", "cards.csv", "character_actions.csv", "actions.csv")


def path(): return os.path.join(os.path.expanduser(os.environ.get("SIM_WORK", "work")), "fast", "numbers.json")


def tables(lines):
    """rows of the mirror -> {file: [{column: value}] in table order}"""
    out = {}
    for f, row, _, col, _, val in lines:
        if f.startswith("csv_logic/") and f[10:] in FILES: out.setdefault(f[10:], {}).setdefault(int(row), {})[col] = val
    return {f: [t[i] for i in sorted(t)] for f, t in out.items()}


def write(src):
    csv.field_size_limit(10 ** 9)
    with open(src, newline="", encoding="utf-8") as f: r = csv.reader(f); assert next(r) == ["file", "row", "name", "column", "type", "value"], "not the bot's game_csvs.csv: %s" % src; T = tables(r)
    assert all(k in T for k in FILES[:7]), "tables missing in %s: %s" % (src, [k for k in FILES[:7] if k not in T]); p = path(); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w") as f: json.dump(T, f)
    os.replace(p + ".tmp", p); return {k: len(v) for k, v in T.items()}


def read():
    if not os.path.exists(path()): sys.exit("no newer numbers yet: python -m fastsim.numbers PATH_TO/bsrl/dev/docs/game_data/game_csvs.csv")
    with open(path()) as f: return json.load(f)


def diff():
    """prints every brawler whose row, attack or super has other numbers now"""
    import fastsim as F
    from fastsim.kits import COLS
    def look():
        T = F.kit_tables(); nm, B = T["br"]; c = COLS["br"].index; S = T["sk"][1]; P = T["pj"][1]; out = {}
        for n, b in zip(nm, B):
            d = {k: b[c(k)] for k in ("SPEED", "HP", "SCH", "SCHU")}
            for w, k in (("attack", "WPN"), ("super", "ULT")):
                s = S[int(b[c(k)])]; d.update({"%s %s" % (w, q.lower()): s[COLS["sk"].index(q)] for q in ("DMG", "NB", "RANGE", "RELOAD", "WAVES", "CD")}); p = int(s[COLS["sk"].index("PJ")])
                if p >= 0: d.update({"%s shot %s" % (w, q.lower()): P[p][COLS["pj"].index(q)] for q in ("SPD", "RAD")})
            out[n] = d
        return out
    F.use_numbers("build"); a = look(); F.use_numbers("current"); b = look(); F.use_numbers("build"); n = 0
    for k in b:
        if k not in a: print("%-18s new" % k); continue
        d = ["%s %.4g -> %.4g" % (q, a[k].get(q, 0), v) for q, v in b[k].items() if q != "SPEED" and abs(v - a[k].get(q, 0)) > 1e-6 * max(1, abs(v))]; n += bool(d)
        if d: print("%-18s %s" % (k, "; ".join(d)))
    r = sorted({round(float(b[k]["SPEED"] / a[k]["SPEED"]), 3) for k in a}); print("%d of %d brawlers have another attack, super, HP or charge; walking speed x %s; %d new brawlers" % (n, len(a), " to ".join(str(x) for x in (r[0], r[-1])), len(b) - len(a)))


def check():
    rows = [("csv_logic/skills.csv", "2", "B", "Damage", "int", "7"), ("csv_logic/skills.csv", "1", "A", "Name", "string", "A"), ("csv_logic/skills.csv", "2", "B", "Name", "string", "B"), ("csv_client/animations.csv", "1", "X", "Name", "string", "X")]
    assert tables(rows) == {"skills.csv": [dict(Name="A"), dict(Damage="7", Name="B")]}; print("numbers ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("file", nargs="?"); ap.add_argument("--diff", action="store_true"); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    if a.file: print(write(a.file))
    if a.diff: diff()
    if a.check or not (a.file or a.diff): check()
