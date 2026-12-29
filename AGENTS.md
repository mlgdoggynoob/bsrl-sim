# bsrl-sim: guide for coding agents

RL environment + trainer for a top-down battle royale. Python, numpy, PyTorch, C. Practice and training are in `fastsim/`, the real
game (`engine/`, `env_v5.py`) is the judge. Flat modules at the repo root, run as `python -m <module>` from the root after
`source env.sh`.

## Before you change anything
- Read README "What is here" (the file map) and the docstring of the file you touch: the docstrings are the spec.
  Open the rest of README, SETUP.md and `notes/` only when the task needs them. `notes/` is dated history (its
  README.md indexes it); `notes/desc_audit.md` is generated (130 KB), so grep it rather than read it.
- A fresh cloud container has no game files and no torch. With a CPU torch (`pip install torch --index-url
  https://download.pytorch.org/whl/cpu`) and `source env.sh`, the self-checks that skip the game tables run: `intent`,
  `fastsim`, `fastsim.export --check` (needs `onnx`, `onnxruntime`). Say which checks you could not run.
- `engine/` is nirkt's code (`engine/NOTICE.md`), not under this repo's licence. Keep changes there small and record
  each one in `engine/patches/*.patch` (a diff on top of the earlier patches, paths relative to `engine/`; add its name at the
  end of `engine/patches/series` and run `engine/patches/check_chain.sh`).
- `./setup.sh` builds everything (SETUP.md); `./update.sh` pulls `main` and rebuilds what changed.
- No game files, binaries, checkpoints, datasets or run outputs in git (`.gitignore`).

## Checks
- Self-checks (no battle): the list is in README "Self-checks"; `./update.sh --check` runs them all. Run the ones for
  the modules you touched. Every new module gets an assert self-check (`python -m <module>` or `--check`).
- Host checks (60-90 s boot each, so batch them): `live_check`, `showdown_check`, `status_check`, `star_audit`,
  `star_check`, `gear_check`, `fastsim.parity`.

## Rules
- The policy's observation is a contract with the BSRL bot: `fs_obs1` in `fastsim/fastsim.c` <-> the bot's `bsrl/brain/fast_obs.py`.
  Change both together: `python -m fastsim.export --fixture ../bsrl/tests/assets/fast_obs.json.gz` rewrites the rows, the bot's
  `tests/test_brain_fast.py` replays them, and the PR says that policies must be exported again. `spec.n_obs` guards it: the bot
  refuses a file with another number of inputs, but not one whose columns changed meaning.
- `obs_v5` is the observation of the rule player, the planner and the host checks. The bot's older brain (`brain/spec.py`,
  `adapter.py`) has the same layout, so a change to it bumps `obs_v5.OBS_VERSION`.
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
