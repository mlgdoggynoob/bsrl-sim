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

## Exam against fastsim, second by second (`fastsim.drift`)

`python -m fastsim.drift --ckpt CKPT --battles 30` records exam battles (`fastsim.host --tape DIR`, `fastsim/tape.py`: every tick as the host gave it), copies the host's state into
fastsim once a second, lets both go on with the same steps and shots, and ranks the differences by brawler. Without `--ckpt` it compares the tapes that are there. Table on the console and in
`$SIM_WORK/fast/drift_<name>.json`. 100 battles of k4 (numbers 1000 to 1099; 34,458 player seconds, 11,648 single attacks followed for 1.5 s):

| everyone | game | fastsim |
|---|---|---|
| damage to brawlers in the 1.5 s from an attack | 912 | 921 |
| damage to boxes, the same | 1,285 | 1,414 |
| damage to brawlers in the 1.5 s from a super | 1,674 | 1,586 |
| units walked in a second | 647 | 660 |
| distance apart after a second | | 18 |

So the rules as a whole are close, and the gap between exam (4.39) and practice (4.0) does not come from the damage everyone deals. Single brawlers are far off (1.5 s from an attack, n attacks):

| brawler | what | n | game | fastsim | cause (guess) |
|---|---|---|---|---|---|
| Hank | brawlers | 133 | 745 | 2,284 | the AI lets go of the bubble at once, fastsim counts the time since the last attack as holding |
| Angelo | boxes | 121 | 455 | 2,435 | the same with his arrow |
| Kaze | boxes | 245 | 81 | 1,843 | a dash at something he already touches hurts it here, not in the game |
| Mortis | brawlers | 125 | 317 | 914 | the same |
| Mico | brawlers | 80 | 242 | 1,294 | the same, with his jump |
| Bibi | brawlers | 134 | 1,307 | 1,943 | her swing hits later in the game |
| Colette | brawlers | 96 | 2,252 | 1,203 | her share of the target's HP is computed another way |
| Ash | brawlers | 141 | 1,870 | 1,296 | his rage is not in fastsim |
| Willow, Tick | boxes | 125, 85 | 1,221, 716 | 0, 0 | what their shots leave behind does not hurt boxes here |
| Lumi | ammo a second | 276 | 0 | .71 | hers comes back when she picks it up; fastsim guesses a time |
| who walks a whole second, Speed 720 | units a second | 8,590 | 729 | 750 | measured, no guess: the game walks Speed to 1.01 x Speed units a second at every Speed, fastsim 1.04 x |

Everyone 4 % slower in fastsim changes nothing for k4: 4.01 and 4.02 (1,024 battles each). Read `air` (shots in flight when the second began) as a limit of the comparison, not a difference.
A by-find about the exam, not about fastsim: a shot that has ended stays in the host's list for 7 ticks, and `fastsim.host` shows it to her as a shot that flies. Half of the shots she sees in the exam are
such (.43 a decision, .22 without them); 11 % of her observations change, and in those her likeliest move in 58 %. Leaving them out did not change her place: 4.25 against 4.04, difference +.21 [-.22, +.65], 200 battles each. Left as it is.

## The game's own AI as an opponent (`fastsim.copyai`)

`python -m fastsim.copyai --ckpt CKPT --battles 100` records exam battles and trains a network on what the nine AI players did (4 minutes on one CPU core) -> `$SIM_WORK/fast/copy.pt`. Practice: `fastsim.train --foes copy.pt --p-foes .5`. Judge: `--fields usual,copy --copy copy.pt`.

**It falls short of the mark.** k4's Piper should place against nine copies as in the exam:

| nine opponents | battles | place | wins | kills | dealt |
|---|---|---|---|---|---|
| the game's AI, in the exam | 200 | 4.04 +- .34 | 16 % | 1.08 | 18.5 |
| the same, 300 battles of December 29 | 300 | 4.39 | 16 % | | |
| copies | 1,024 | 3.44 +- .16 | 27 % | 1.03 | 17.7 |
| copies that see late like the bot (as most seats of practice do) | 1,024 | 2.86 | 46 % | 1.66 | 24.4 |
| scripted, usual | 1,024 | 4.01 +- .16 | 16 % | .83 | 12.2 |

How she fights against them is nearer to the exam than against the scripted ones, how often she wins is not. The copies shoot at her about half as often as the AI does (.06 a second against .11): 27 % of the AI's shots at her go
where fastsim's policy may not fire (`net.py`: nobody in reach). On 20 held-out battles (118,080 decisions, 6,524 attacks) the copy names the move in 41.5 % (55 % within one direction); going on as before 74 %, always the commonest 24 %.
Its surprise at when he attacks is .307, .425 for a flat guess; the target is right in 82 %, the nearest enemy in 31 %.

What was tried: knowing its own walk (moves right in 71 %, but k4 then places 2.5, 256 battles); learning his aim (3.0 against 3.8 with fastsim's lead, 48 battles); 40 battles in place of 100 (loss 2.31 against 2.03, on 8 and 20 held-out battles). Practicing the copy against k4 for 8 minutes (`--spoil`) brings k4 to
4.7 and 20 %, but it is no longer the AI: moves right in 17 %, attacks four times as often, and the nine hardly fight each other. The tapes end when she dies, so late fights are rare on them. Whether practice against copies helps her in the exam has not been tried.

## Practice with the delay that the live bot measures (idea 4)

`--lat LO,HI` (ticks from frame to action, drawn per battle) for `fastsim.train`, `race`, `judge` and `host`; `evaluate(lat=...)`. Without it 1 to 5, as before: three updates gave
bit-identical weights before and after the change. The range is in the checkpoint's `args`, the scores that training prints use it too, and the export's `wait` (what the bot plans
for until it has measured) is its middle. The bot's `dev/tools/match_card.py` prints the flag for the live matches in its log. No match has been measured yet, so nothing is trained with it.

## A report card for every match (idea 8)

The bot (`bsrl/brain/card.py`) writes a card into each match's row, and `botview.py` fills in the same card with the same code for the exam's `link*` and `pixels*` battles (`card`
in the row; there `place` is the true one, `said` what the bot would have written, `lat` the delay it really had). `match_card.py --exam ROWS.jsonl` lays both side by side.
50 battles of the real game's code against its own count: attacks 21.6 / 21.9 a battle (correlation 1.0), HP lost 8,050 / 7,990 (.99), cubes the same. The place that the bot would write down
was right in 96 % and never off by more than one (here it is told the players left; live it reads them, with a delay). Hits are a lower limit: 3.7 / 5.9 (.88), damage dealt 10,300 / 16,900
(.87), mostly because supers are left out. The delay meter: .08 ± .28 ticks off the true delay (28 battles).

## The surprise meter (idea 18)

The bot (`bsrl/brain/surprise.py`, setting `brain_surprise`, off) plays every second of a battle again in the try-out library with the walks and attacks it saw, and logs where HP or
the way walked differ. `python -m fastsim.botview --onnx P.onnx --bot ../bsrl --surprise 1` runs it on battles of the fast copy, where nothing should differ; `--wrong
"ShotgunGirl:speed:1.3"` changes one brawler's number in the battles only. 1 = 120 units walked or 6 % of the HP bar:

| battles of the fast copy | compared | over 1 | what it called wrong |
|---|---|---|---|
| as they are (20 battles) | 2,397 | 3.0 % | nothing in any single battle |
| Shelly walks 1.3 times as fast (20) | 2,857 | 8.8 % | "SHELLY walks 1.30 x" in 15 of the 20 battles, first in the sum (277 moments) |
| as they are, misread as BrawlNet does, `--eyes 1` (12) | 2,360 | 6.8 % | nothing |
| the same, Shelly 1.2 times as fast (12) | 1,612 | 11.4 % | "SHELLY walks 1.22 x", 7 of the 12 battles |
| Brock on three seats, as they are (40) | 5,269 | 3.3 % | not Brock; Trunk's walk 1.13 x (5 moments, a false alarm) |
| the same, Brock's rockets hurt 1.5 times as much (40) | 4,634 | 3.1 % | "BROCK, his attacks cost her 1.48 x", first in the sum, but only 8 moments and in no single battle |

In the real game's own battles (`fastsim.host --mode link --surprise 1`, 24 battles, 2,309 compared) 8.1 % are over 1 and no brawler's number stands out; the biggest single ones are a dash of
Fang's, Darryl's super and unexplained losses of half a bar.

A wrong speed shows within a match. A wrong damage needs many matches: few hits land in a second that is compared, the one that kills her never is, and a sum of under 10 moments also raises
false alarms (Shelly's damage at 1.21 x with 7 moments in battles where it was right). The highest single moments are mostly supers and
shots from outside the picture, which the bot does not see. Cost: .21 ms a decision on average, 2.2 ms at the 99th percentile (one cloud core).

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
