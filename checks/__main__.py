"""Runs the repository's self-checks: they boot no battle, and most read the game's tables.

    python -m checks                 all of them, a few at a time; exit 1 when one fails
    python -m checks planner ash     only those with one of these words in their name
    python -m checks --no-game       those that also work on a fresh clone, without game files (the Windows workflow runs these)
    python -m checks --list          name them and stop

Every script in checks/ is found by itself (run with `--check`). A new module elsewhere goes into OTHERS, one line.
The checks that boot the real game are not here: docs/checks.md.
"""
import argparse, concurrent.futures as cf, glob, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAIN = ("check_scene", "behavior_spec")          # no battle in these at all: they take no --check
FREE = ("repo_check",)                           # of the scripts here, those that work without game files
# + = works without game files
OTHERS = """
+ fastsim
  fastsim.graph_check
+ fastsim.export --check
  fastsim.host --check
+ fastsim.locate
  fastsim.tryout
+ fastsim.race --check
+ fastsim.judge --check
+ fastsim.openings
+ fastsim.numbers --check
+ fastsim.loadout --check
  fastsim.tape --check
  fastsim.drift --check
  fastsim.copyai --check
+ realgame.ladder --check
+ realgame.intent
+ realgame.judgment.params
+ realgame.live_numbers
  realgame.obs_v5
  realgame.planner
  realgame.rule_player
  realgame.roles
  realgame.env_v5 --check
  realgame.v70_port --check
  state_vision.score
  state_vision.review
  state_vision.labels
  state_vision.net
+ state_vision.pack
+ state_vision.tune
+ state_vision.tells
+ state_vision.looks
+ state_vision.train --check
  state_vision.data --check
"""


def names(no_game=False):
    rows = [(l[0] == "+", l[2:]) for l in OTHERS.splitlines() if l]
    own = sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(ROOT, "checks", "[a-z]*.py")))
    return [n for free, n in rows if free or not no_game] + ["checks." + n + ("" if n in PLAIN else " --check") for n in own if n in FREE or not no_game]


def run(name):
    t = time.time(); r = subprocess.run([sys.executable, "-m", *name.split()], capture_output=True, text=True, errors="replace", cwd=ROOT)
    out = (r.stdout + r.stderr).strip().splitlines() or [""]
    print("%s %4.0f s  python -m %s" % ("FAIL" if r.returncode else "ok  ", time.time() - t, name), *(out[-12:] if r.returncode else []), sep="\n      ", flush=True)
    return r.returncode == 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("words", nargs="*"); ap.add_argument("--no-game", action="store_true"); ap.add_argument("--list", action="store_true")
    ap.add_argument("-j", type=int, default=max(1, min(4, (os.cpu_count() or 2) // 2)), help="how many at a time")
    a = ap.parse_args(); todo = [n for n in names(a.no_game) if not a.words or any(w in n for w in a.words)]
    if a.list: print("\n".join(todo)); return 0
    if not todo: print("no self-check has one of these in its name:", *a.words); return 2
    first = todo[0] == "fastsim"                  # it compiles fastsim.c, which the others then load
    ok = [run(todo[0])] if first else []
    with cf.ThreadPoolExecutor(a.j) as ex: ok += ex.map(run, todo[first:])
    print("%d of %d self-checks passed" % (sum(ok), len(ok)))
    return 0 if all(ok) else 1


if __name__ == "__main__": sys.exit(main())
