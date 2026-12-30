# Making the sim run

Everything the sim needs except the game files is in this repository. nirkt's battle host and environment are in `engine/`
with this project's changes already applied ([docs/engine.md](docs/engine.md)). `setup.sh` builds it.

## Quick start (Linux x86-64 or WSL2 Ubuntu 24.04)

```bash
git clone https://github.com/mlgdoggynoob/bsrl-sim && cd bsrl-sim
./setup.sh                                                         # ~10 min the first time
source env.sh
python -m checks                                                   # all self-checks: no battle, need the game files
python -m checks.live_check --n 2 --minutes 8                      # boots the host: teams, respawn, maps, HUD mask
python -m fastsim.train --run t --minutes 2                        # two minutes of practice in fastsim (README "Train a policy")
```

`setup.sh` does not install three packages that the policy export, the `state_vision` tools and their self-checks need:
`pip install onnx onnxruntime opencv-python`.

The game build is not stored in this repository. `setup.sh` downloads it (1.2 GB) once into `work/` from `APK_URL`, by default
nirkt's copy (the link from nirkt's original `setup.sh`; not an official Null's Brawl host, so it may go away). To use
a copy you already have: `APK=/path/to/nb_68.279_release_7c5c5152.apk ./setup.sh`. Either way its
`lib/arm64-v8a/libg.so` must match `engine/native/LIBG_SHA256`, or `setup.sh` stops before anything runs it.

## Updating

`./update.sh` (from the repo root) brings a checkout to the latest `main` and rebuilds what changed: README "Updating".
`./update.sh --check` also runs the self-checks and `engine/patches/check_chain.sh`.

## What setup.sh and env.sh do

`setup.sh` (safe to run again; it skips what is done):

1. installs the system packages (the `APT` list at its top; `--no-apt` skips this);
2. builds the host `engine/native/loader/nbhost_rl`, a static ARM64 program that runs under qemu. It builds again when the sources in `engine/native/loader` changed since the last build (their hash is in `nbhost_rl.src`);
3. builds nirkt's patched qemu (about 5 minutes, once). If that fails, `env.sh` uses the system's `qemu-aarch64`: same results, about 2x slower;
4. creates `.venv` and installs `engine/requirements.txt` and torch (`--no-python` skips this; `TORCH_INDEX_URL` picks the torch build);
5. downloads (unless `APK=` is given), unpacks and checks the game files into `engine/game`.

`env.sh` sets the paths the code reads, puts the repository, `engine/py` and `engine/train` on `PYTHONPATH` and activates the venv. Source it in every new shell. Set these before sourcing it to use other places:

| Variable | Default | What |
|---|---|---|
| `SIM_ENGINE` | `engine/` | the engine folder |
| `SIM_WORK` | `work/` | runs and other outputs; also where `setup.sh` puts the downloaded game build |
| `SIM_VENV` | `.venv/` | the Python environment (`setup.sh` reads it too) |

What is in `engine/`, the host's patches and its switches: [docs/engine.md](docs/engine.md).

### Drawing the game (for `state_vision.data` and `launch_fast.sh drawn`)

`setup.sh` does not build `nbgl`, the program that draws the game's frames, but `env.sh` points `NBGL_BIN` at `engine/native/glhost/nbgl`. Practice, the usual exams and the checks draw nothing and don't need it. Before you record pictures with `python -m state_vision.data` or play the drawn exam (`launch_fast.sh drawn`), build it once:

```bash
engine/native/glhost/build.sh
```

The packages it needs are in `setup.sh`'s `APT` list. `nbgl` shows no window but connects to an X display (WSLg has one; without one use `xvfb-run -a`).

## An NVIDIA RTX PC (WSL2)

Written for an RTX 5070 Ti with a Ryzen 7 7800X3D (8 cores, 16 threads) and 32 GB of RAM; the same steps fit other
RTX cards. Practice (`fastsim`) uses the card and the CPU cores and boots no game host; the exam and the live checks boot
hosts, which run on the CPU.

1. **Driver.** WSL2 uses the Windows NVIDIA driver; install no Linux driver inside WSL. `nvidia-smi` in WSL shows the
   driver's CUDA Version, which must be at least the torch build's (`python -c "import torch; print(torch.version.cuda)"`).
   `setup.sh` warns when torch cannot use the GPU or has no kernels for it.
2. **torch.** An RTX 50 card (Blackwell, sm_120) needs a build for CUDA 12.8 or newer. The default `pip install torch`
   is one today; to pick one: `TORCH_INDEX_URL=https://download.pytorch.org/whl/cu128 ./setup.sh` (delete `.venv`'s
   torch first: setup.sh skips the install when torch imports).
3. **WSL2 memory.** WSL2 gets half of the PC's RAM by default (16 GB of 32). One instance (qemu + the host, a
   10-player battle) used about 1.6 GB in a cloud test (system qemu), so 16 GB holds about 7 instances with
   4 GB to spare, and 26 GB about 13 (`N=` of `launch_fast.sh exam`; no measure for practice). In
   `%UserProfile%\.wslconfig`:
   ```ini
   [wsl2]
   memory=26GB
   processors=16
   swap=8GB
   ```
   then `wsl --shutdown` and open WSL again. Leave the rest to Windows (MuMu, the browser).
4. **Measure.** `bash launch_fast.sh measure` (about 5 minutes) finds the fastest `fastsim.train` settings for this PC and saves
   them; `--auto 1`, which `launch_fast.sh practice` sets, uses them. Measured on such a PC under Windows: 498,000 decisions a second
   with learning (`notes/fastsim.md`).
5. **Train.** `bash launch_fast.sh practice HOURS`, then `exam` and `export` (README "Train a policy").

Notes: `nbpc.maenv`'s VRAM guard (`NBENV_MAX_VRAM_MB`) reads AMD's sysfs file and reads 0 on NVIDIA (the hosts
use the GPU only to render). The patched qemu (`engine/native/qemu/build.sh`)
is about 2x faster than the system `qemu-aarch64`: if `setup.sh` printed "qemu build failed", fix that first.

## fastsim on Windows without WSL
`fastsim` (the fast copy: practice only, not the exam in the real game) runs in plain Windows Python with a CUDA PyTorch, numpy
and `zig` on PATH (it compiles `fastsim.c`; the OpenMP runtime is PyTorch's). `env.sh` is for Linux, so set by hand: `SIM_WORK`
(a folder for outputs), `NBHOST_APK` (a folder with `assets/csv_logic/*.csv`; a v70 game's tables work too) and `PYTHONPATH` =
`<repo>;<repo>\engine\py;<repo>\engine\train`. Then `python -m fastsim`, `python -m fastsim.tune` and
`python -m fastsim.train --run piper_fast --auto 1 --resume 1 --minutes N`.

## Troubleshooting
- **Nothing printed after start.** `MAEnv` retries a failed boot forever without a message. Boot one `nbpc.instance`
  with `log_dir=.` and read its `game_*.log`.
- **Every boot dies at once.** `NB_PIX_CAP` (set in `env.sh`, `2400*1080*4`) must equal the frame slot the host was
  built with (`NBE_PIX_CAP` in `engine/native/loader/nbenv_proto.h`).
- **Variables come out empty.** `env.sh` must have LF line endings (CRLF breaks every variable). From Windows, pass
  scripts to `wsl.exe ... bash -s` on stdin.
- **Slow start.** One boot takes 60-90 s. Batch your checks into one run.
- **A gadget does nothing.** The host implements 114 of the 213 gadgets ([docs/engine.md](docs/engine.md)); for every other one
  `realgame.env_v5.gadget_ready` stays false. `python -m checks.gadget_check` shows which kinds the built host has.
- **Hypercharge never activates.** The battle must hand out the card (`realgame.env_v5.with_hyper`).
  `python -m checks.hyper_check` checks the built host.
- **Every boot crashes at "loading 45%".** A game file is a Git LFS pointer, not the file (seen with `assets/sc/ui.sc`
  from a git clone of the game files): run `git lfs pull` in that clone.
- **`checks.gadget_check` / `checks.hyper_check` say the host publishes no gadget / hypercharge state.** The host is older than
  its sources. `./setup.sh --no-apt --no-python` rebuilds it when `engine/native/loader` changed.
- **"nbgl did not start", or no such file `nbgl`.** Build it (above, "Drawing the game") and check that there is a display.
