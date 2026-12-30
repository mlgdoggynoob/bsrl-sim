# bsrl-sim: guide for coding agents

RL environment + trainer for a top-down battle royale. Python, numpy, PyTorch, C. Practice and training are in `fastsim/`, the real
game (`engine/` and `realgame/`) is the judge. Everything runs from the repo root as `python -m <package>.<module>` after
`source env.sh`. This repository is public: no personal details, no game files, nothing about accounts.

## Before you change anything
- What is done, running, next and waiting on the owner stands in `STATUS.md` of the private bot repo (mlgdoggynoob/bsrl). Read it first if you have it.
- Then README "Where things are" and the docstring of the file you touch: the docstrings are the spec. `docs/` says how things are now
  (`engine.md` the host, `checks.md`, `EXPERIMENTS.md`), `notes/` holds the long stories (its README.md is the index); open them only when the
  task needs them. `notes/desc_audit.md` is generated (130 KB), so grep it rather than read it.
- A fresh cloud container has no game files and no torch. With a CPU torch (`pip install torch`), numpy, onnx and onnxruntime and `source env.sh`,
  `python -m checks --no-game` runs what works there. Say which checks you could not run.
- `engine/` is nirkt's code (`engine/NOTICE.md`), not under this repo's licence. Keep changes there small and record
  each one in `engine/patches/*.patch` (a diff on top of the earlier patches, paths relative to `engine/`; add its name at the
  end of `engine/patches/series` and run `engine/patches/check_chain.sh`).
- `./setup.sh` builds everything (SETUP.md); `./update.sh` pulls `main` and rebuilds what changed.
- No game files, binaries, checkpoints, datasets or run outputs in git (`.gitignore`).

## Where things go
| What | Home |
|---|---|
| New code | `fastsim/` practice and training, `realgame/` battles of the real game, `checks/` tests of the host, `state_vision/` the vision network. No Python files in the root |
| The result of a run, race or exam | one row in `docs/EXPERIMENTS.md`, in the session that reads it. The long story, if there is one, in `notes/` |
| A task for a later session | a GitHub issue: one issue, one session, one pull request |
| Status and the owner's decisions | the bot repo's `STATUS.md` and `dev/docs/DECISIONS.md` |
| A note whose work is over | `git mv` to `notes/history/` |

## Checks
- Self-checks (no battle): `python -m checks`, or `python -m checks WORD ...` for the modules you touched; `./update.sh --check` runs them all. A new
  module gets an assert self-check and a line in `checks/__main__.py` (scripts in `checks/` are found by themselves).
- Host checks (60-90 s boot each, so batch them): `docs/checks.md`. After a change of the host at least `checks.live_check`, `checks.showdown_check`,
  `checks.status_check`, `checks.star_audit`, `checks.star_check`, `checks.gear_check`, `fastsim.parity`.

## Rules
- The policy's observation is a contract with the BSRL bot: `fs_obs1` in `fastsim/fastsim.c` <-> the bot's `bsrl/brain/fast_obs.py`.
  Change both together: `python -m fastsim.export --fixture ../bsrl/tests/assets/fast_obs.json.gz` rewrites the rows, the bot's
  `tests/test_brain_fast.py` replays them, and the PR says that policies must be exported again. `spec.n_obs` guards it: the bot
  refuses a file with another number of inputs, but not one whose columns changed meaning.
- `obs_v5` is the observation of the rule player, the planner and the host checks. No policy is trained on it any more;
  a change to it bumps `obs_v5.OBS_VERSION`.
- New training flags (`fastsim.train`) default to the current behaviour (off).
- Docstrings describe the current state. The reason for a number goes in a short comment next to it.
- No long GPU jobs or many host instances unless the person you work for asked.

## Branches
- One branch per pull request, cut from the latest `main`; never push to `main`. Once its PR merges, restart the
  branch from `main` before adding anything (no new commits on a merged branch).
- To carry an old branch's work over, merge that branch; re-applying or cherry-picking makes duplicate commits.
- Subagent worktrees end committed and merged, or removed. None is left with uncommitted edits.

## Sessions
- One task, one session, one PR. A long session re-reads its whole context on every turn, so when a PR merges,
  suggest a fresh session for the next task and leave a short "next" line in the PR body instead of a handoff file.
