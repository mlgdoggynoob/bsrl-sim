# Ideas of the Dec 29 plan: what is built, and what it did

Owner, Dec 29: "Build everything that you can build in the cloud". Every idea is a switch that is off by default: without it practice, the exam and the
export come out as before (three updates of training from the same policy gave bit-identical weights before and after the change, with and
without `--p-late`, `--hard` and `--mirror`). Numbers are policy k4 (22.8 M decisions, December 26) on a cloud CPU, Piper with `fastsim.PIPER`, the
bot's delay, nothing misread. ± is the 95 % interval of the battles alone.

## Tougher opponents (ideas 1 and 3)

`fastsim.train.evaluate(field=...)`, `python -m fastsim.judge`, `race --tough 1`:

| opponents | battles | place | wins |
|---|---|---|---|
| `usual`: scripted, clumsy to good, as practice deals them | 2,048 | 3.98 ± .11 | 15.5 % |
| `best`: the scripted ones at their best (`fastsim.tough`) | 600 | 4.57 ± .21 | 5.5 % |
| `self`: nine random brawlers played by k4 | 600 | 7.21 ± .21 | 2.2 % |

An even match would be place 5.5 and 10 %. Part of the gap in the last row is Piper herself: with k4 in all ten seats she came 105th of 106 brawlers.
So sort by `self`, and read `usual` only next to it.

Practice against them: `--p-best SHARE` (scripted ones at their best), `--p-bots` / `--p-old` (more battles against herself), and a spoiler:
`--spoil CKPT` trains one to three opponents that are paid for what CKPT's Piper loses, `--foes A.pt,B.pt` lets them join the older selves.
`race --set more --tough 1` runs all of these.

In the real game's code, `fastsim.host --suite hard`: the game's AI with `NB_BOT_PROFILE` (dodges, retreats, remembers bushes, leads its
shots; `hard` also 15 % more damage and HP). Until now this suite only led its shots, because the profile was set in `ladder.py` alone. Rows
are in a folder of their own (`hard.<profile>_Sniper_*`).

## Late shots (idea 5)

The live bot presses, drags and lets go on three ticks, so a shot leaves 2 ticks after the move of the same order. Practice fired at once, the exam's host one tick
late. Seat column `shotlag` (practice `--shot-lag 2`, exam `--shot-lag 2`), 2,048 battles each, the aim planned for it:

| ticks late | place | wins |
|---|---|---|
| 0 | 3.98 | 15.5 % |
| 1 | 3.97 | 14.9 % |
| 2 | 4.15 | 12.4 % |

An earlier 4,096 battles gave -2.3 ± 1.5 points for two ticks. One tick costs little, so the bot's `brain_hold_aim` (a finger rests on the attack button, one tick)
is worth most of what there is to gain. A policy that practiced with `--shot-lag` is exported with `shot_lag`, and the bot then plans its aims for the lag of the finger it has.

## Openings (idea 6)

She holds .6 cubes 30 s in. `--p-open SHARE` stops that share of the battles after `--open-secs` 30 and lets the value function say what was still to come, so
the opening is practiced more often. `evaluate` reports `cubes30`.

## The newest game's numbers (idea 7)

`python -m fastsim.numbers ../bsrl/dev/docs/game_data/game_csvs.csv` reads the bot's mirror of the game's tables (v70.756.1) into `$SIM_WORK/fast/numbers.json`,
`--numbers current` practices with them, `--diff` lists the changes: 40 of 106 brawlers have another attack, super, HP or super charge, all walk 1 to 4 % faster,
5 are new (Attractor, Stacker, FrogWizard, Tracker, CardDealer). An export of such a policy carries the new numbers. The exam stays on
its build. k4 plays the same with them: 3.96 and 15.1 % (2,048).

## The trainer (idea 9)

`--ema .99` (what is saved, shown and joins the league is the average of the last weights), `--top-adv .25` (only the decisions that went most differently than
expected are learned from; an update takes a quarter of the time), `--ent .03 --ent-end .01` (more random tries).

## New map looks for BrawlNet (idea 2, Dec 30)

13 of the 25 maps of the newest game (v70.756) have a look whose models our game files (v68) lack: Katana Kingdom Rebuilt, Puzzle World, Love Swamp, Snowtel, Stunt Show. The bot's
`dev/tools/look_check.py` lists them, checks a newer download (`--game`) and measures BrawlNet on screenshots.

`state_vision.train --looks P` repaints that share of the training samples (`state_vision/looks.py`): ground, walls, crates, bushes, water and the land outside each get another colour,
contrast and pattern, the same in the three frames of a sample and fixed to the ground. No renderer mask is needed: the surfaces follow from the stored tiles and the camera, and
things are spared by their colour, not by a cut-out that would mark them. Off (default): samples bit for bit as before (tested on 7). Looked at on 2 drawn battles
(Default and Scrapyard). A repainted sample takes about 110 ms more of one busy cloud core (a plain one 45 to 55), so at .5 the loader needs about twice the CPU: check
`launch_vision.sh speed` with `EXTRA="--looks .5"`.
**Whether it helps is not known.** Here 30 steps ran with a tiny stand-in network (no `ultralytics` and no graphics card): losses finite, nothing more. The test is
`launch_vision.sh looks`: two trainings without Scrapyard and Hub, one of them repainted, and the loss of both on the two looks they never saw. Shapes are not changed.

Found on the way: with the client drawn here, tiles stand up to 35 px nearer to the middle than `engine/py/proj_params_pc.json` says (the drawn focal length is 5 to 6 % smaller; 12 pictures
of 2 battles). The labels use that file on both ways, so the network learns the difference along. `looks.py` uses the camera that fits; the labels were not touched.

## Network size (idea 10, Dec 30)

`launch_fast.sh size MINUTES [CKPT]` = `fastsim.race --set size --tough 1`: width 256 and 512 (`--only d256,d512,d256deep` adds one with two residual blocks), each from nothing for the
same wall time, then `judge.py`'s battles for both. A stopped run goes on when called again; `practice` with `RUN=size_d512_120m_0` carries the winner on (a resumed run keeps its
size). `fastsim.train --d 512`, `--deep N` for a run of its own. Default: 256, 0; three updates give the same weights as before.

One row on **this cloud container's CPU** (4 shared cores with a load of 20 to 25, fresh weights, 1,320 runs each), not on the owner's PC. `python -m fastsim.export --bench A.onnx B.onnx` measures his:

| size | trained numbers | in the bot's file | 1 thread, median ms | 2 threads | 3 threads | 4 threads |
|---|---|---|---|---|---|---|
| 256 (now) | .48 M | .39 M | .21 | .25 | .28 | .27 |
| 512 | 1.30 M | 1.00 M | .39 | .44 | .46 | .47 |
| 256 + 2 blocks | .74 M | .59 M | .31 | .35 | .40 | .39 |
| 1024 | 4.12 M | 3.00 M | .87 | 1.55 | 1.75 | 1.74 |

So 512 costs the bot about .2 ms of its 10 ms. More threads do not help so small a network, and on a busy machine they make the slowest tenth much slower (512: 1.3 ms with one thread, 22 ms
with four). Trying moves out first costs the same for every size and is the large part: 29 ms of one busy core here (best of 3, median), shared by 4 threads in the bot.
Which size plays better is not known: that needs the graphics card.

## Windows (idea 13, Dec 30)

`.github/workflows/windows.yml`: on every pull request and by hand, `fastsim.c` and the bot's try-out library are built with zig on a Windows runner, the library is loaded, and the 16
self-checks that need neither game files nor a card run. The same steps passed on Linux in a fresh clone (with gcc); on Windows they have not run yet.
