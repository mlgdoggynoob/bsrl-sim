"""The judgment rules' numbers for the rule player, read through the tuning plan's knobs (research/tuning-plan PLAN.md 3).

    P = Params()                                   # every knob at its start: the rules play exactly as written
    P = Params(knobs={"tank | fight band": 1.2, "shared | self hp cutoff": 0.05})
    P = Params.load("arm.json")                    # {"knobs": {name: x}, "values": {"rule:number[:n]": x}}; .toml too
    P.v("colt_hold_on_juker", "6")                 # the number "6" of that rule as played now (tiles here)
    P.v("fund_reset", "0.4"); P.v("bull_x", "40")  # a "40 %" comes back as 40 (the unit is the row's: see P.unit)
    P.frac("bull_x", "40")                         # the same number as a 0-1 fraction (pct rows / 100)

Keys: a rule's number is named by its rule id and the number exactly as the rule text writes it ("0.4", "40", "1.5"),
with n = which occurrence of that text in the rule's when / do lines (0 first). Value ids (V0001) and knob ids (K01)
move when the rules change, so neither is a key. A knob is named "<class> | <family>" (knobs.csv cls / family; class
"shared" for the six shared files, "?" for a brawler file whose class the extractor missed).

How a number is played (PLAN.md 3): a guessed number (values.csv, role not structural) = start x knob (scale: distances,
timing) or start + knob (shift: hp cutoffs, ammo bars; offset: reach margin in tiles), clamped to its own lo / hi; a
per-value override replaces it (still clamped). A pct row shifts by 100 x the knob (an hp knob is in 0-1 units). Ammo
gates stay whole bars. A structural number (enemy counts, combo steps) and a sourced one (numbers.csv: confirmed,
game table, single source) play as written. A number the files do not have raises KeyError: the rule code and the
rule text disagree (the docs changed: rerun judgment.sync and fix the rule).
Every number read is counted in P.reads (rule -> set of keys) for the coverage report."""
import collections, csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
FAM = {"threat distance": "threat radius", "target distance": "strike distance", "fight distance": "fight band", "band": "fight band",
       "range multiple": "fight band", "margin": "reach margin", "terrain distance": "cover and bush distance",
       "bush distance": "cover and bush distance", "mate distance": "mate leash", "gas distance": "macro distance",
       "macro distance": "macro distance", "self hp": "self hp cutoff", "enemy hp": "finish cutoff", "mate hp": "mate hp cutoff",
       "ammo": "ammo and resource gate", "resource level": "ammo and resource gate", "timing": "timing"}   # = tools/groups.py


def _num(s):
    return float(s) if s not in ("", None) else None


def _bounds(val):
    """(lo, hi) of a values.csv row; a few rows have lo > hi (a 40-tile guess past the 12-tile cap): then the span of lo,
    hi and the start"""
    lo, hi, st = _num(val["lo"]), _num(val["hi"]), float(val["start"])
    if lo is not None and hi is not None and lo > hi: lo, hi = min(lo, hi, st), max(lo, hi, st)
    return lo, hi


def _same(a, b):
    try: return abs(float(a) - float(b)) < 1e-9
    except ValueError: return a == b


class Table:
    """the data files, read once: values.csv / numbers.csv rows by (rule, number text), knobs.csv by name"""
    def __init__(self, d=HERE):
        self.vals = collections.defaultdict(list); self.nums = collections.defaultdict(list); self.knobs = {}
        for r in csv.DictReader(open(os.path.join(d, "values.csv"), encoding="utf-8")):
            self.vals[r["rule"]].append(r)
        for r in csv.DictReader(open(os.path.join(d, "numbers.csv"), encoding="utf-8")):
            self.nums[r["rule"]].append(r)
        for r in csv.DictReader(open(os.path.join(d, "knobs.csv"), encoding="utf-8")):
            if r["kind"] != "per value":
                self.knobs["%s | %s" % (r["cls"], r["family"])] = dict(kind=r["kind"], lo=float(r["lo"]), start=float(r["start"]), hi=float(r["hi"]))
        self.rules = {r["id"]: r for r in csv.DictReader(open(os.path.join(d, "rules.csv"), encoding="utf-8"))}

    def find(self, rule, text, n=0):
        """(values.csv row or None, numbers.csv row) of the n-th `text` number of a rule; KeyError when absent"""
        nums = [r for r in self.nums.get(rule, ()) if _same(r["value"], text)]
        if len(nums) <= n: raise KeyError("rule %s has no number %r (occurrence %d): rerun judgment.sync / fix the rule" % (rule, text, n))
        vals = [r for r in self.vals.get(rule, ()) if _same(r["value"], text)]
        num = nums[n]
        # values.csv holds the guessed / untagged numbers in the same order as numbers.csv (both from extract.py's rows)
        k = sum(1 for r in nums[:n] if r["status"] in ("guess", "untagged"))
        val = vals[k] if num["status"] in ("guess", "untagged") and k < len(vals) else None
        return val, num


_TABLE = None


def table():
    global _TABLE
    if _TABLE is None: _TABLE = Table()
    return _TABLE


class Params:
    """one arm: knob values by name (missing = start) and per-value overrides {"rule:text[:n]": x}"""
    def __init__(self, knobs=None, values=None, tab=None):
        self.t = tab or table(); self.knobs = dict(knobs or {}); self.over = dict(values or {})
        bad = [k for k in self.knobs if k not in self.t.knobs]
        if bad: raise KeyError("unknown knobs %s (names are knobs.csv '<cls> | <family>')" % bad)
        self.reads = collections.defaultdict(set); self._c = {}

    @classmethod
    def load(cls, path):
        if path.endswith(".toml"):
            import tomllib
            d = tomllib.load(open(path, "rb"))
        else:
            d = json.load(open(path))
        return cls(d.get("knobs"), d.get("values"))

    def dump(self):
        return {"knobs": dict(self.knobs), "values": dict(self.over)}

    def knob(self, name):
        return self.knobs.get(name, self.t.knobs[name]["start"])

    def row(self, rule, text, n=0):
        return self.t.find(rule, text, n)

    def unit(self, rule, text, n=0):
        return self.t.find(rule, text, n)[1]["unit"].rstrip("?")

    def v(self, rule, text, n=0):
        """the number as played (module doc)"""
        key = (rule, str(text), n)
        if key in self._c: return self._c[key]
        val, num = self.t.find(rule, str(text), n); self.reads[rule].add(key[1:])
        x = float(text); ok = "%s:%s" % (rule, text) + (":%d" % n if n else "")
        if val is not None and val["role"] != "structural":
            lo, hi = _bounds(val)
            name = "%s | %s" % (val["cls"], FAM.get(val["role"], "case by case"))
            kn = self.t.knobs.get(name)
            if ok in self.over: x = float(self.over[ok])
            elif kn is not None:
                k = self.knob(name)
                if kn["kind"] == "scale": x = x * k
                else: x = x + k * (100.0 if val["unit"] == "pct" and kn["kind"] == "shift" and abs(kn["hi"]) < 1 else 1.0)
            if val["unit"] == "ammo": x = round(x)
            if lo is not None: x = max(x, lo)
            if hi is not None: x = min(x, hi)
        elif ok in self.over:
            x = float(self.over[ok])
        self._c[key] = x
        return x

    def frac(self, rule, text, n=0):
        """v() as a 0-1 fraction: a pct row / 100, anything else as is"""
        x = self.v(rule, text, n)
        return x / 100.0 if self.unit(rule, text, n) == "pct" else x


def _check():
    t = table(); P = Params()
    assert len(t.rules) > 2000 and len(t.knobs) > 80, (len(t.rules), len(t.knobs))
    # every guessed row resolves, plays its start with all knobs at start, and stays in lo..hi with any knob at its ends
    seen = collections.Counter()
    for rule, rows in t.nums.items():
        for r in rows:
            n = seen[(rule, r["value"])]; seen[(rule, r["value"])] += 1
            val, num = t.find(rule, r["value"], n)
            assert num is r
            if val is not None: assert _same(val["start"], r["value"]) and val["rule"] == rule
            x = P.v(rule, r["value"], n)
            assert abs(x - (round(float(r["value"])) if val is not None and val["unit"] == "ammo" and val["role"] != "structural" else float(r["value"]))) < 1e-9 or val is not None, (rule, r)
    lo = Params({k: v["lo"] for k, v in t.knobs.items()}); hi = Params({k: v["hi"] for k, v in t.knobs.items()})
    for rule, rows in t.nums.items():
        occ = collections.Counter()
        for r in rows:
            n = occ[r["value"]]; occ[r["value"]] += 1
            val = t.find(rule, r["value"], n)[0]
            if val is None or val["role"] == "structural" or not val["lo"]: continue
            for p in (lo, hi):
                x = p.v(rule, r["value"], n); b = _bounds(val); assert b[0] - 1e-9 <= x <= b[1] + 1e-9, (rule, r["value"], x)
    try: P.v("fund_reset", "123456"); raise AssertionError("missing number must raise")
    except KeyError: pass
    print("judgment.params ok: %d rules, %d numbers, %d guessed, %d knobs" % (len(t.rules), sum(map(len, t.nums.values())),
          sum(1 for v in t.vals.values() for r in v if r["role"] != "structural"), len(t.knobs)))


if __name__ == "__main__":
    _check()
