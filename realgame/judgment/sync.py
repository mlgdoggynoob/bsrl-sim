"""Refresh the rule player's data files from the judgment rules in a bsrl checkout (dev/docs/judgment).

    python -m realgame.judgment.sync --bsrl ~/bsrl --p96 DIR     # DIR = the #96 attack / super research (brawlers/<Name>.md)

Writes, next to this file:
  rules.csv    one row per rule: id, file (brawler or shared topic), layer (brawler / shared), class, priority, scope,
               needs (perception codes), when, do (the index rule_player's coverage report and self-check read)
  numbers.csv  every number in the rules' when / do lines with its unit and evidence status (tools/extract.py)
  values.csv   the guessed numbers with lo / start / hi and their knob group (tools/build.py; the tuning plan's file)
  knobs.csv    the class knobs (tools/groups.py; the tuning plan's file)
Value ids (V0001 ...) are positions and move when the rules change; the rule player keys numbers by (rule id, the
number as written, occurrence), never by value id.
Run it after the bsrl judgment docs change, then `python -m realgame.rule_player` (the self-check names a rule whose number moved)."""
import argparse, csv, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "tools")


def rules_index(jdir):
    """[{id, file, layer, cls, pri, scope, needs, when, do}] of every rule file under jdir/brawlers and jdir/shared"""
    sys.path.insert(0, TOOLS)
    out = []
    for sub, layer in (("brawlers", "brawler"), ("shared", "shared")):
        d = os.path.join(jdir, sub)
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".md"): continue
            text = open(os.path.join(d, fn), encoding="utf-8").read()
            m = re.search(r"## 1\. Identity\n(.*)", text)
            cls = "shared" if layer == "shared" else _klass(m.group(1) if m else "")
            for blk in re.split(r"\n(?=### )", text)[1:]:
                h = re.match(r"### (\S+)\s*\((P\d)[,;]?\s*([^)]*)\)", blk.split("\n", 1)[0])
                if not h: continue
                f = dict(re.findall(r"^- (when|do|why|needs|covers|source):\s*(.*)$", blk, re.M))
                out.append(dict(id=h.group(1), file=fn[:-3], layer=layer, cls=cls, pri=h.group(2), scope=h.group(3).strip(),
                                needs=f.get("needs", ""), when=f.get("when", ""), do=f.get("do", "")))
    return out


def _klass(line):
    l = line.lower()
    for c in ("tank", "assassin", "marksman", "artillery", "thrower", "controller", "support", "damage dealer", "sniper"):
        if c in l: return {"thrower": "artillery", "sniper": "marksman"}.get(c, c)
    return "?"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--bsrl", required=True, help="bsrl checkout (reads dev/docs/judgment and cfg/brawlers_info.json)")
    ap.add_argument("--p96", required=True, help="#96 attack / super research folder (holds brawlers/<Name>.md)")
    ap.add_argument("--out", default=HERE)
    a = ap.parse_args()
    jdir = os.path.join(a.bsrl, "dev", "docs", "judgment"); info = os.path.join(a.bsrl, "cfg", "brawlers_info.json")
    with tempfile.TemporaryDirectory() as tmp:
        rw = os.path.join(tmp, "rows.json")
        for cmd in (["extract.py", jdir, os.path.dirname(a.p96.rstrip("/")) if a.p96.rstrip("/").endswith("brawlers") else a.p96, rw],
                    ["build.py", rw, info, a.out], ["groups.py", a.out]):
            subprocess.run([sys.executable, os.path.join(TOOLS, cmd[0])] + cmd[1:], check=True, cwd=tmp, stdout=subprocess.DEVNULL)
        rows = json.load(open(rw))
    F = ["rule", "file", "field", "value", "unit", "status"]
    with open(os.path.join(a.out, "numbers.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, F); w.writeheader()
        for r in rows: w.writerow({k: r[k] for k in F})
    idx = rules_index(jdir)
    with open(os.path.join(a.out, "rules.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, list(idx[0])); w.writeheader(); w.writerows(idx)
    print("%d rules, %d numbers -> %s" % (len(idx), len(rows), a.out))


if __name__ == "__main__":
    main()
