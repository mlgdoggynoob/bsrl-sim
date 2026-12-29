# Fast practice version (`fastsim/`): why, what it copies, what it proved

What the policy sees, the exam's modes and the ways of practicing changed on Dec 29 (`brawlnet.md`): `pixels_today`, `pixels_looks`, `pixels_state` are one mode `pixels` now, `linkid0` is
`link_id0`, `--signals` is gone. The numbers below were measured before that.

Branch `claude/pro-agent-plan-6zvi86`, 2026-12-26. Asked by the owner: rethink the RL setup from the ground up.

## Why

The trainer plays the real game (libg under qemu) for every decision. In a 4-core container two hosts give 3,209 decisions/s
with random actions, and boots take 2-5 minutes. Agents that reached a high level in comparable games needed about a billion
decisions. The rest of the old layout has limits of its own:

- ObsV5's self row (8) and cond (37) hold no map position, clock or gas timer; nirkt's state2 vector had all three.
- Nothing keeps where an enemy was last seen but the GRU, trained through 8 decisions (0.8 s).
- 360 aim bins; every trade costs more than it earns (1,000 dealt = 0.5, 1,000 lost = 1.0).
- BC and the KL anchor copy the native AI's Piper: place 6.81, 2 % wins on mixed battles.

## What fastsim does (second version, after the owner's "make it as close to showdown as we get")

- `kits.py` reads every brawler's kit from the game's tables: skill rows point at projectile, area, status, summon, item and
  gadget rows, and `fastsim.c` follows them. 106 brawlers' attacks and supers, 133 of 212 gadgets, Piper's two star powers,
  gears, hypercharge with hypercharged supers.
- Rules: knockback, slows, stuns, silence, fear, shields, damage over time, dashes and jumps, summons, traps, chain shots,
  walls and bushes that break (each battle has its own map), boxes, cubes, gas, camera and bush visibility.
- The bot's eyes and hands: `perceive()` turns what is on screen into tracks with detector misses, jitter and unknown brawlers,
  and orders reach the game 1-5 ticks late (`fastsim.vision`; ranges around `obs_v5.NOISE` and the bot's measured latency).
- One C function builds the observation for a fast battle and for the real host's state (`fs_fill`). Enemies stay in it for 10 s.
- The policy points at an entity (enemy, summon, box) or one of 16 directions and shifts the shot by up to 16 degrees.
- Reward: dealt and lost health weigh the same; kills, cubes, place, win. No native-AI cloning.
- `train.py`: two groups of battles take turns, so the CPU and the graphics card work at the same time; half floats, bf16.
  `tune.py` finds the fastest settings on any PC and `--auto 1` uses them. `launch_fast.sh` has the steps.
- `locate.py`: her place on the map from the walls and bushes in view. One look finds the right map and tile in 60 of 60 tries
  at 5, 15 and 30 % wrong tiles with 10 % hidden (the bot's tile model is wrong on about 7 %). The bot has its own faster copy.

## How close it is (`python -m fastsim.parity`: super_audit's scenes in the real game and here)

| | damage | movement | pull | push | summons |
|---|---|---|---|---|---|
| attacks | 93 of 106 | 106 | | | 106 |
| supers | 85 of 106 | 102 | 97 | 100 | 104 |

Agree = within 20 %, or 150 damage or 100 units apart. One scene per brawler, one target standing still. Some misses are the scene's (Surge, Clancy
and Byron hit nothing in the host's). Too strong here: Crow, Bo, Brock, Barley, Lumi (supers that scatter). Piper's own kit was
checked in more detail: jump time, landing, four bombs (six hypercharged) and when each goes off.

## Not copied yet

79 gadgets, star powers other than Piper's, R-T's and Draco's supers, Charlie's cocoon, Willow's control, map objects other than walls.

## Second version in the real game (every player with gadget, star power, gears, hypercharge)

Piper vs nine native bots on the ladder's fixed battles (`python -m fastsim.host`):

| player | battles | rank (95 %) | win | top 3 | kills | hits / shot | storm deaths |
|---|---|---|---|---|---|---|---|
| native AI's Piper | 300 | 6.73 ± 0.29 | 1 % ± 1 | 14 % | 0.35 | 0.38 | 2 % |
| k4, the bot's eyes and delay | 300 | 4.27 ± 0.29 | 12 % ± 4 | 52 % | 0.78 | 0.29 | 8 % |
| k4, clean eyes, no delay | 300 | 3.84 ± 0.29 | 27 % ± 5 | 51 % | 1.52 | 0.40 | 6 % |
| k4, the bot's eyes, place unknown | 100 | 4.09 ± 0.49 | 16 % ± 7 | 51 % | 0.76 | 0.29 | 10 % |
| k1, the bot's eyes and delay | 300 | 4.70 ± 0.30 | 8 % ± 3 | 43 % | 0.77 | 0.28 | 16 % |
| k1, clean eyes, no delay | 100 | 3.62 ± 0.52 | 29 % ± 9 | 58 % | 1.49 | 0.38 | 14 % |

k4 = 60 minutes on 4 cloud cores (6,300 decisions/s with learning), 22.8 M decisions, from random weights, final code:
`--envs 512 --steps 24 --mb 2048 --amp 1 --p-bots .7 --lr 1.2e-3 --lr-end 2e-4 --ent .008 --snap-min 4`. k1 is an earlier run
(63 minutes) whose code and settings changed twice on the way. In fastsim k4 wins 27 % (rank 3.51) through the bot's eyes and
44 % (2.97) with clean ones: she places about 0.8 worse in the real game, so the scripted opponents are still easier. For k1
the delay cost most of the bot's errors in fastsim (25 % with all of them, 36 % without the delay). Not knowing her place no
longer breaks her (first version: 2 % and 5.14).

Learned on the way:
- 11 gradient steps an update moved the policy too little (KL .003). `--mb 2048` and a learning rate steered by the KL
  (`--kl-target`, at most twice `--lr`) fixed that.
- She fired every bar the moment it was ready, 4 in 10 with nothing in reach (run k3: 9 % wins at 13 M decisions, k4 15 %).
  An attack now needs an enemy, a summon or a box in reach (`net.py`).
- Attack, super and gadget used to share one target score, so she jumped onto the enemies she shot at and gave the super up.
  Each has its own now, and training tries the super now and then (`--super-floor`). She still uses it little; making her jump
  away from close enemies changed her rank by less than the error (3.85 to 3.78 +- 0.27).
- `host.compare` lists the observation columns that differ most between the real game and here. It showed that power boxes went
  too slowly here (opponents now rush them) and two columns the host never fills (shield left, hypercharge fraction; now flags).

## First runs on a graphics card (2026-12-27, Windows 11, RTX 5070 Ti, Ryzen 7 7800X3D, kits from a v70 game's tables)

- Decisions a second with learning: 36,000 at the default settings, 147,000 with `--envs 2048 --mb 8192`, 498,000 with `--graph 1` as
  well (`python -m fastsim.tune`). Without graphs a gradient step took 12 ms whatever its size: the card waited on Python.
- The policy acted on 32-bit observations and learned from the 16-bit copies. Where rounding opened or shut "an enemy is in reach",
  the stored action had another chance (up to 0.8 in log-prob after 6 updates), the KL jumped to 0.06-0.10 and `--kl-target` held the
  learning rate at a tenth. It acts on the 16-bit numbers now; `graph_check` compares the two. CPU runs (k1, k4) never had this.
- The KL that steers the learning rate could count gradient steps of the epoch before (small last minibatches are skipped).

## The bot's own code in the real game

`export.py` writes a policy file with the numbers it needs (brawlers, maps). The bot (`bsrl/brain/fast_policy.py`) rebuilds places,
tracks, map and clock from its detections and computes the observation in numpy (`fast_obs.py`), so Windows needs no compiler;
372 scenes give the C code's numbers. `python -m fastsim.host --mode link --onnx FILE --bot ../bsrl` lets that code play the
exam; `botview.py` hands it what the adapter would (same misses, jitter and delay as `--mode bot`, plus 7 % wrong tiles, poison over
tiles, HP as a share, no super charge below full, new track numbers after every loss of sight). Policy k4:

| player | battles | rank (95 %) | win | top 3 |
|---|---|---|---|---|
| the C code (table above) | 300 | 4.27 ± 0.29 | 12 % ± 4 | 52 % |
| the bot's code | 300 | 4.38 ± 0.27 | 9 % ± 3 | 44 % |
| the bot's code, no enemy brawler known (`brain_name_tags` off, the default) | 300 | 4.04 ± 0.28 | 10 % ± 4 | 53 % |

The three are within each other's error. Her place on the map was right in 99.4 % of 202,712 decisions, wrong in 0.3 % and unknown in 0.4 %.
What this does not test: the detector on real frames, touches on the emulator, the start of the battle clock, thrown shots (the bot
cannot tell them from straight ones).

## The drawn exam (`--mode pixels_*`): which battles crash, and why (2026-12-28)

27 of the first 60 battles killed the drawn host in their first tick, the same ones for every player. Each had one of
these cards. Likely reason (from the crash sites and `engine/native/loader/bar_fix.c`, not proved): the client gives their owner a second bar
that the simulation does not send, so it misreads the first snapshot; the crash site differs from battle to battle:

| card | battles of 0-59 (of 0-99) | pairs run: crashes with the card, plays without |
|---|---|---|
| gadgets with a countdown over the head (`accessories.csv` ShowCountdown, 10 brawlers) | 22 (33) | battles 2, 4, 6 |
| Mr. P's star power `SpawnerDude_unique` | 4 more (6 more) | battles 14, 20, 27, 51 |
| Fang's star power `KickerDude_unique_2` | 1 more (1 more) | battle 54 |

The other 33 of 0-59 play (their first 100 to 400 ticks were drawn). Every other card `host.py` hands out (75 star powers, 202 gadgets, all with hypercharges) was drawn for up to 160 ticks,
ten a battle: none crashes. Gears, maps, areas and Sandy herself are not a cause. `host.drawable()` swaps the bad cards for the brawler's other
one in `pixels_*` (40 of 0-99 change, 27 of 0-59; the rest, and so every row played before, stay the same battle) and undrawn modes
keep theirs. With the swap the first 400 ticks of battles 60-79 play, and 15 whole battles that used to crash (2, 4, 5, 6, 10, 12, 14, 19, 20, 23, 27-31) were
played to the end by policy k4 (through `link`'s eyes) on a drawing host: no crash.

Rows of the same policy and eyes from before the swap still count (`--name full` goes on with `full_*.jsonl`). `--want 60` plays battles 0, 1, 2, ... until every mode has the same 60. One whose host still dies three times goes into `crashed.json` beside the rows,
by host build, and is left out for every mode, then and in later runs (delete the file to try them again). Until now a battle that died before its first tick
was dropped without a retry or a word, so a run could end with fewer rows than asked.

    # WSL, in ~/bsrl-sim after `source env.sh`; the files are the owner's
    DET=/path/det_v8.onnx SEG=/path/seg_v6.onnx P=work/onnx/piper_fast.onnx B=../bsrl
    # today's eyes, det + seg on every tick, and the state network: the same 60 battles each
    python -m fastsim.host --mode pixels_today --also pixels_looks,pixels_state --want 60 --n 4 --name old --onnx $P --eyes work/onnx/sv_full.onnx,$DET,$SEG --bot $B
    # a new network on those battles; its table starts with the old rows
    python -m fastsim.host --mode pixels_state --want 60 --n 4 --name new --vs old_pixels_state,old_pixels_looks,old_pixels_today --onnx $P --eyes work/onnx/NEW.onnx,$DET,$SEG --bot $B
    # perfect eyes on the same battles, not drawn
    python -m fastsim.host --mode link --want 60 --drawn 1 --n 4 --name old --onnx $P --bot $B

Undrawn modes in a run with `--drawn 1` play the drawn kits and save their rows as `*_drawn`; add `old_link_drawn` to `--vs` to see them.

## What the signals are worth (`--mode link`, `--signals 1`)

With `--signals 1` the bot's policy gets the numbers a reader could take off the screen (`o["sig"]`): HP numbers, thrown shots and their landing, width and
damage of shots, areas that hurt, mines, still summons, her super and hypercharge bar and statuses. They come from the exact state with gaps (`botview.GAPS`): the
HP gaps are measured with the digit reader on one drawn battle; all the others are assumed, since no network with signal outputs was trained yet. Policy k4, `link`, the same 298 battles
(300 planned; the time ran out on two), 2 hosts, bot at 93b3e5d:

| policy | rank (95 %) | win | top 3 | kills | seconds alive |
|---|---|---|---|---|---|
| signals off | 4.33 ± 0.28 | 10 % ± 3 | 47 % | 0.71 | 65 |
| signals on | 4.25 ± 0.28 | 10 % ± 3 | 52 % | 0.81 | 69 |
| on - off, battle by battle | -0.08 [-0.43, +0.28] | 0 points [-5, +4] | +6 points [-2, +13] | +0.10 [-0.07, +0.28] | +4 [-1, +10] |

No gain shown. After 103 battles it had looked like one (-0.69 [-1.27, -0.12]), so do not read less than 300. A gain over 0.4 ranks for this policy is unlikely; a smaller one
would need well over 1,000 battles. Brawlers were known 3 times in 4 here; `linkid0` (nobody known, where an HP number says more) and a policy trained longer were not tried.

## First version in the real game (`ladder` field battles, Piper vs nine native bots)

| player | battles | rank (95 %) | win | top 3 | kills | dealt | taken | hits / shot | storm deaths | seconds alive | rank vs native | win vs native |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| native | 300 | 6.81 ± 0.30 | 2 % ± 2 | 15 % | 0.32 | 6.3 | 7.6 | 0.35 | 3 % | 32 |  |  |
| rules | 300 | 4.98 ± 0.31 | 2 % ± 2 | 43 % | 0.12 | 3.6 | 6.6 | 0.06 | 18 % | 63 | -1.82 [-2.21, -1.45] | -0 [-3, +2] |
| fast_f3a | 300 | 3.82 ± 0.31 | 25 % ± 5 | 57 % | 1.51 | 23.9 | 8.8 | 0.47 | 16 % | 71 | -2.98 [-3.38, -2.60] | +23 [+18, +28] |
| fast_f3a_noloc | 150 | 5.14 ± 0.37 | 2 % ± 2 | 27 % | 0.45 | 8.2 | 7.9 | 0.27 | 55 % | 44 | -1.62 [-2.11, -1.11] | +0 [-3, +3] |
| fast_f3a_delay1 | 150 | 5.11 ± 0.46 | 9 % ± 5 | 37 % | 0.57 | 14.3 | 9.1 | 0.37 | 15 % | 55 | -1.65 [-2.21, -1.09] | +7 [+2, +13] |

`fast_f3a` had 29.7 M decisions: 28 minutes on 4 cloud cores, no GPU, from random weights (`--run f2`, then `--resume` with
`--lr 7e-4 --ent .005`; both `--mb 4096 --epochs 2 --envs 384 --p-bots .7`). At 15 minutes: 4.45 ± 0.56 and 19 % over 100 battles.
It was never trained with a delay or without its place, so those two rows are what the live bot would lose today, not a limit.

Numbers of the first version (three families of supers, no kits, clean eyes). These read the battle state cleanly: no vision noise, and Piper's place on the map is known. `noloc` blanks that place,
`delay1` holds each action back one decision (0.2 s).
