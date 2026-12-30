<p align="center">
  <a href="https://youtu.be/KqxcA1EehUY"><img src="docs/img/intro.gif" alt="An RL policy playing a real match with detection boxes drawn over it" width="720"></a><br>
  <sub>RL agent playing a match · <a href="https://youtu.be/KqxcA1EehUY">full video</a></sub>
</p>

<h1 align="center">bsrl-sim</h1>

<p align="center"><b>Reinforcement-learning environment and trainer for a 10-player top-down battle royale, played from imperfect perception.</b></p>

<p align="center">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white">
  <img alt="PyTorch" src="https://img.shields.io/badge/PyTorch-EE4C2C?logo=pytorch&logoColor=white">
  <a href="LICENSE"><img alt="Licence: AGPL v3" src="https://img.shields.io/badge/licence-AGPL--3.0-green"></a>
</p>

A policy here never gets the true game state. It gets what a vision model would read from the screen, late, so it can play behind the real vision model without
retraining. Practice runs in `fastsim/`, a fast C copy of Solo Showdown; the real game's own battle code, included under `engine/`, is the exam. Game files are not included.

## How it works

```mermaid
flowchart LR
    T["Game tables and maps"] -->|"kits"| F["fastsim: many battles in C"]
    F -->|"what BrawlNet and the buttons would say"| P["Policy (fastsim/net.py)"]
    P -->|"move, fire, target, aim offset"| F
    F -->|"rollouts"| U["PPO (fastsim/train.py)"] -->|"weights"| P
    P -->|"checkpoint"| H["Exam in the real game (fastsim/host.py)"]
    P -->|"export"| B["The BSRL bot"]
```

- **Practice** reads every attack, super and gadget from the game's own tables. Piper always has the same build (`fastsim.PIPER`: Snappy Sniping, the damage and healing
  gears, no gadget, no hypercharge); the others get random damage, HP, speed and reload in place of a build. Carry Piper's build in the real game too.
- **The policy** picks a move, what to fire, a target and a small aim offset. In training only, the value function also sees the truth about everyone.
- **The exam** plays fixed battles in the real game, where the others have full builds. Battle k has the same map, brawlers and seed for every player, so two policies are
  compared battle by battle.

## Train a policy

After [Setup](#setup):

```bash
source env.sh
python -m fastsim                      # compiles fastsim.c, self-check, speed
bash launch_fast.sh measure            # the fastest settings for this PC (about 5 minutes, needs an NVIDIA card)
bash launch_fast.sh practice HOURS     # train for HOURS more; stop with Ctrl+C, call again to carry on
bash launch_fast.sh race               # which way of practicing makes her better: eleven ways from the same policy, 10 minutes each
bash launch_fast.sh race --set more --tough 1   # a second list of ways (tougher opponents, openings, trainer upgrades, styles, habits), scored against hard opponents too
bash launch_fast.sh size 120           # width 256 or 512? Each from nothing for 120 minutes, then the same battles for both: before a long run
bash launch_fast.sh judge              # scores finished race runs against easy, hard and her own opponents; trains nothing
bash launch_fast.sh exam_hard          # the exam against a better version of the game's AI
bash launch_fast.sh exam               # battles in the real game: the bot's delay, with moves tried out first, clean, place unknown
bash launch_fast.sh drawn              # the bot's whole code on the drawn game with BrawlNet (needs BRAWLNET=, BOT= beside this repo)
bash launch_fast.sh export             # the file the BSRL bot plays: $SIM_WORK/fast/policy_z_<run>.onnx
```

`DRY=1` in front prints a step's command and stops. `--lat LO,HI` behind `practice`, `race`, `judge` or `exam` sets the bot's delay in game ticks (1 to 5 without it). A run writes `$SIM_WORK/fast/<run>/`: `log.jsonl`, `last.pt`, the snapshots and `runs.jsonl` (its starts and their flags). The
header of `launch_fast.sh` explains every step, also `loadout`; `python -m fastsim.train --help` lists every flag. Options that are off by default, and what each did when it was
tried: [notes/ideas.md](notes/ideas.md). Every run and result: [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md).

## Where things are

| Path | What it is |
|---|---|
| `fastsim/` | Practice, the trainer and the exam's entry (modules below) |
| `realgame/` | Battles of the real game (`env_v5.py`), the ladder's fixed battles, the rule-based players |
| `checks/` | Checks of the real game's host, one script per topic or brawler: [docs/checks.md](docs/checks.md) |
| `state_vision/` | Renders and labels battles, trains and scores the vision network |
| `engine/` | nirkt's battle host and environment with this project's changes: [docs/engine.md](docs/engine.md) |
| `docs/` | How things are now |
| `notes/` | Dated notes of past work: [notes/README.md](notes/README.md) |
| `launch_fast.sh` | From practice to the bot's file, one step a call |
| `launch_vision.sh` | The vision network's training, one stage a call |
| `setup.sh`, `update.sh` | Build everything; bring a checkout to the latest `main` |
| `env.sh` | Paths and variables: `source` it before anything else |

The main modules of `fastsim/` (`python -m fastsim.NAME`; each file's docstring is its manual):

| Module | What it does |
|---|---|
| `fastsim.c`, `kits`, `net` | The battles in C, the brawlers' numbers from the game's tables, the network |
| `train`, `tune` | PPO; the fastest settings for a PC |
| `race`, `judge` | Trains ways of practicing against each other; scores finished runs against easy and hard opponents |
| `host` | The exam: a policy in the real game |
| `export` | Writes the file that the BSRL bot plays |
| `tryout` | Plays a policy's proposed moves out in copies of the battle before one is taken |
| `parity`, `tape`, `drift` | How close the copy is to the real game: scene by scene, or second by second on recorded exam battles |
| `openings`, `loadout` | The best first boxes for every start; what Piper should carry, and her worst maps |
| `copyai` | Learns the game's own AI from recorded battles, as an opponent |
| `numbers` | Practice with the newest game's numbers |
| `locate` | Finds her place on the map from the tiles in view |
| `botview` | Lets the bot's own code play |
| `graph_check` | Checks that the trainer's CUDA graphs compute what the plain code does |

Comments that say `HISTORY N` cite numbered entries of a private decision log: why a value is what it is. The log is not published.

## The contract with the bot

The policy's observation is built by `fs_obs1` in `fastsim/fastsim.c`, for practice and for the exam. The BSRL bot has a copy in numpy, `bsrl/brain/fast_obs.py`, and both must
give the same numbers. A change needs the same change there, new test rows (`python -m fastsim.export --fixture FILE`) and a new export. The rules are in [AGENTS.md](AGENTS.md).

## Vision models

The bot sees through one network, BrawlNet, from **[showdown-vision](https://github.com/mlgdoggynoob/showdown-vision)**: three game frames in, the state on the ground out.
`state_vision/` trains and scores such a network. What it gets wrong: [notes/brawlnet.md](notes/brawlnet.md).

## Requirements

- Linux or WSL2 (developed on Ubuntu 24.04), Python 3.11+, PyTorch. CUDA or ROCm for real runs; a CPU is enough for the self-checks. RTX cards, and practice on Windows
  without WSL: [SETUP.md](SETUP.md).
- The game build that the host is made for. `setup.sh` downloads it once from nirkt's copy, or takes `APK=/path/to.apk`, and checks it against nirkt's checksum.

## Setup

```bash
git clone https://github.com/mlgdoggynoob/bsrl-sim && cd bsrl-sim
./setup.sh                  # about 10 minutes the first time
source env.sh
```

What it does, and troubleshooting: [SETUP.md](SETUP.md).

### Updating

```bash
./update.sh                 # pull the latest main (or merge it into your branch), rebuild what changed
./update.sh --check         # the same, then the self-checks (docs/checks.md)
```

It stops before changing anything when tracked files have uncommitted changes, and undoes a merge that conflicts. When it says that `fastsim.c` changed, run the bot's
`tests/test_brain_fast.py` and export the policy again.

## Licence

GNU Affero General Public License v3.0, see [LICENSE](LICENSE), for this project's own code. `engine/` is not covered by
it (see Credits).

## Credits

Built on [nirkt](https://github.com/nirkt)'s work: the battle host
([bulletlabels](https://github.com/nirkt/bulletlabels) @ `52184b2`) and the environment
([nbrl-env](https://github.com/nirkt/nbrl-env) @ `7ff57bc`) in `engine/` are nirkt's code, redistributed here , with this project's changes from `engine/patches/`
applied.
