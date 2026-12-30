"""Keeps the repository in order: no loose Python files in the root, a short AGENTS.md, and living docs (README, SETUP, AGENTS, docs/,
notes/ without notes/history/ and the research notes) whose links, commands and script names exist. No game files needed.

    python -m checks.repo_check [--check]        lists what is wrong; exit 1 when something is
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENTS_LINES = 100             # every session reads the whole file, so it stays a map
PACKAGES = ("fastsim", "realgame", "checks", "state_vision")


def module_exists(name):
    p = os.path.join(ROOT, *name.split("."))
    return os.path.exists(p + ".py") or os.path.exists(os.path.join(p, "__init__.py"))


def problems(path, text):
    """what is wrong in one text file: dead relative links, `python -m` of a module of ours that is not there"""
    out = []; base = os.path.dirname(os.path.join(ROOT, path))
    if path.endswith(".md"):
        for t in re.findall(r"\]\(([^)\s]+)\)", re.sub(r"```.*?```|`[^`\n]*`", "", text, flags=re.S)):
            t = t.split("#")[0]
            if t and not re.match(r"[a-z]+:", t) and not os.path.exists(os.path.join(base, t)): out.append("%s: dead link %s" % (path, t))
    moved = {os.path.basename(f)[:-3] for p in ("checks", "realgame") for f in glob.glob(os.path.join(ROOT, p, "[a-z]*.py"))}
    for m in re.findall(r"(?<!Written by `)python3? -m ([a-z_][\w.]*\w)", text):      # not the line that live_numbers_gen.h begins with
        if m.split(".")[-1].isupper(): continue      # a placeholder: checks.NAME
        if m.split(".")[0] in PACKAGES and not module_exists(m): out.append("%s: no module %s" % (path, m))
        elif m in moved: out.append("%s: python -m %s is in a package now" % (path, m))
    return out


def main():
    t = problems("README.md", "[a](nowhere.md) [b](SETUP.md) [c](https://x.y) `[d](no)`\npython -m fastsim.nothing\npython -m fastsim.train\npython -m env_v5\npython -m pip")
    assert t == ["README.md: dead link nowhere.md", "README.md: no module fastsim.nothing", "README.md: python -m env_v5 is in a package now"], t
    rel = lambda *g: [os.path.relpath(p, ROOT).replace(os.sep, "/") for x in g for p in sorted(glob.glob(os.path.join(ROOT, *x.split("/"))))]
    living = rel("*.md", "docs/*.md", "notes/*.md", "*.sh", ".github/*/*", "checks/*.py", "realgame/*.py", "fastsim/*.py", "state_vision/*.py")
    bad = [p for f in living if f not in ("notes/desc_audit.md", "checks/repo_check.py") for p in problems(f, open(os.path.join(ROOT, f), encoding="utf-8").read())]
    bad += ["%s: Python files go into a package (AGENTS.md)" % f for f in rel("*.py")]
    n = len(open(os.path.join(ROOT, "AGENTS.md"), encoding="utf-8").read().splitlines())
    if n > AGENTS_LINES: bad.append("AGENTS.md has %d lines, more than %d: move something to docs/" % (n, AGENTS_LINES))
    from checks.__main__ import names
    bad += ["checks/__main__.py: no module %s" % c for c in names() if not module_exists(c.split()[0])]
    print("\n".join(bad) if bad else "repo_check ok: %d living files" % len(living))
    return 1 if bad else 0


if __name__ == "__main__": sys.exit(main())
