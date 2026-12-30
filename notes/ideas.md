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
self-checks that need neither game files nor a card run. The first run on Windows found two mistakes (an OpenMP
symbol that the import list lacks, folder names that differ in case only); since then all of it passes there. The bot's workflow is by hand only, because its repository is private, and has not run.

## Opponents with a style (idea 15)

`--styles SHARE`: that share of the learners who are not Piper practice with reward weights of their own, drawn per battle: five numbers from -1 to 1 for damage dealt, damage
taken (with healing), cubes (with boxes), kills and place (with the win), each multiplying its weight by 3 to the power of the number. The network reads them in five self columns
that were always zero (`fastsim.STYLE`, 34 to 38), so one network plays the careful and the reckless. Piper gets a style a quarter as often and the normal weights otherwise. Zeros are the
normal weights: the bot sends zeros there already and needs no change, and an older checkpoint plays the same with every style (its chance weights on those columns are set to 0).
Practice never deals one corner, about an eighth of the styles (`fastsim.held`: cubes above all, damage taken for nothing); `judge --fields self,styles,held --ref RUN` plays against the others and that corner.

At play time it is a risk switch: `--style careful | reckless | greedy | five numbers` in `fastsim.judge`, `fastsim.host` and `fastsim.export` (written into the graph; for the exam's `link*` and `pixels*`
modes export with it). Trying moves out keeps the normal weights. With `--teach` only players with the normal weights get lessons. `race --set more` runs it as `styles`.

Measured, from k4. Half of the ten seats careful, half reckless, all run by the same policy; the nine who are not Piper, careful minus reckless, ± over battles:

| practice with `--styles` | battles | place | seconds alive | damage taken | damage dealt | kills |
|---|---|---|---|---|---|---|
| 2.5 M decisions | 1,024 | -.20 ± .13 | +2.6 ± 1.6 | +.15 ± .28 of 11 | +.48 ± .47 | +.07 ± .06 |
| 1.3 M more, smaller updates | 1,536 | -.40 ± .10 | +5.2 ± 1.3 | -.14 ± .22 of 11 | +.07 ± .38 | -.04 ± .04 |

So the input works and its effect grows with practice, mostly through the weight of the place: the careful live longer, and take about 8 % (± 4) less damage a second. Over a whole battle they do
**not** take measurably less. For Piper alone nothing is certain yet (place -.08 ± .25; she practices styles least).

Against styles she never practiced she does as well as against the others, but so does a run without `--styles` (2.5 M, else the same), and the styles are still too alike to be a hard test (512 battles each, ± .22):

| Piper's place against nine played by the styles run | normal | styles from practice | the corner left out |
|---|---|---|---|
| practiced with styles (3.8 M) | 7.03 | 7.04 | 7.09 |
| without (2.5 M) | 6.96 | 6.93 | 6.96 |

The short run cost her a little against the usual opponents: 4.24 with, 4.07 without, 4.04 before (2,048 battles, ± .11). It needs hours of practice before it can be judged.

## What each enemy did so far (idea 17)

`--habits 1` (`fastsim.habits`): every enemy row goes on with `NHAB` = 12 numbers about what that enemy did in this battle, as far as she saw it. They stand in a block of KE x 12 behind the
941 inputs, so an export asks for 1,013 and says `habits: 12` in its spec: the bot as it is refuses the file. An older checkpoint is widened with zero weights and plays as before. Off, the observation is the same bit for bit.
`--p-fixed SHARE` gives scripted opponents a habit worth reading, a side they always strafe to: the usual ones pick a side at random and change it in 15 % of their strafing decisions, about every two seconds.
`race --set more` runs both as `habits`.

It did **not** pass its mark. From k4, 1.5 M decisions each with `--p-bots 1 --p-fixed 1 --main-share 1 --ent .03 --ent-end .01`, then 3,072 battles against one-sided strafers
(`evaluate(field="fixed")`), the share of her attacks aimed at an enemy that hit one, by how many she had fired at the same enemy (± 95 %, attacks taken as independent):

| | 1st to 3rd | 4th to 6th | 7th to 12th | later | place |
|---|---|---|---|---|---|
| k4 | 36.7 ± .7 % | 38.9 ± 1.2 | 36.2 ± 1.7 | 30.8 ± 4.1 | 3.91 |
| without habits | 36.6 ± .8 % | 40.1 ± 1.3 | 35.4 ± 2.0 | 34.9 ± 4.7 | 4.30 |
| with habits | 37.8 ± .8 % | 40.1 ± 1.3 | 35.3 ± 1.8 | 32.4 ± 4.2 | 4.26 |

From the 4th on: 38.2 % with, 38.5 % without, -.3 ± 1.5 points. (Both lost place to the extra random tries.)

Why, and what it could be worth: k4 turns its aim off the computed lead in 1.4 % of its attacks, so practice never finds out what a turn is good for. A linear fit of where the enemy really was when
the shot arrived (21,000 firing decisions of k4, scored on other battles) puts 45 % of the shots within 220 units with the computed lead, 60 % turned by what she sees now, 61 % with the habits too; after three shots at him 44, 63 and 66 %.
So the habits hold 1 to 3 points, and the plain lead 15. A rule that takes back a share of the lead shows it in battles (k4, 1,536 against the usual opponents):

| lead taken back | hits, 1st to 3rd | wins | place |
|---|---|---|---|
| none (now) | 39.1 % | 16.5 ± 1.9 % | 4.08 |
| a quarter | 45.0 % | 19.1 ± 2.0 % | 3.97 |
| half | 46.8 % | 20.8 ± 2.0 % | 3.94 |
| three quarters | 44.1 % | 20.1 ± 2.0 % | 3.90 |

Built since as `--ease`: see "Aiming half as far ahead".

Also found: the "time since his last shot" and "bars left" columns never move for scripted opponents in practice (0 of 940 rows, 75 % when a policy plays them). Their attacks start with the step, and `perceive` asks for
`tatk > tick - DT`. `--see-shots 1` (`fs_shots`) repairs it, off by default since it changes practice; k4, which never saw it, plays the same with it: 4.19 and 14.8 % (2,048).

**What the bot has to compute** for `--habits` (`habits()` and `known()` in `fastsim.c` are the spec). It keeps sums per enemy for the battle and updates them at every decision (DT ticks), after the tracks. Units and ticks as
in `fast_obs.py`; v = the enemy's walking speed (his brawler's Speed / 19.2, 37.5 when unknown); all speeds are divided by v and cut at ± 1.5. Crosswise = component along (-uy, ux) of a direction u: + is where a larger angle turns.

- For every enemy on screen now, within 3,500 units, u = from her to him: `t` += DT / 20; `sid` += crosswise speed x DT / 20; `app` += speed towards her x DT / 20; `rec` moves to the crosswise speed by DT / 40;
  `near` += DT / 20 if he is within his range (2,500 when unknown) + 150; `att` += 1 if he attacked in the last DT ticks.
- His course: note place, u and crosswise speed l1; at the first look 12 or more ticks later l = the way he went crosswise / ticks: `cxy` += l l1, `cxx` += l1 l1, note anew. Forget the note when he is out of sight or too far.
- Her attack (not the super) when its shot is .5 to DT + .5 ticks of its flight away from her. The bot knows its own orders: a straight line at the aimed angle, at her shot speed. It counts for the enemy on screen whose
  distance to the line, now or where he is heading at its arrival, is least and under 500, if it arrives in 3 to 20 ticks and no shot is pending for him. Note place, tick and l0 = his crosswise speed with u = the shot's direction.
  At the first look at him from the arrival on: l = the way he went crosswise / ticks; `n` += 1, `mag` += min(|l|, 1), `side` += l, `kxy` += l l0, `kxx` += l0 l0. Drop it if he is not seen within 8 ticks of the arrival.
- Every enemy shot on screen whose shooter is known and on screen, thrown ones of known brawlers left out; u = its direction, t = ticks until it is beside her, c = how far she stands crosswise of its line, m = her crosswise speed (units) x t.
  If 0 <= t < DT: `nm` += 1, `miss` += min(|c + m| / 600, 1). If it is new (as hers above, from its shooter), |c| < 900 and t < 25: with m cut at ± 600, `lx` += -c m / 200², `ll` += m m / 200².

The 12 numbers, 0 as long as nothing was seen, cut at ± 2: n / (n + 3) | (mag - .35 n) / (n + 3) | side / (n + 3) | (kxy - .5 kxx) / (kxx + .5) | t / (t + 10) | sid / (t + 2) | rec | app / (t + 2) |
(cxy - .5 cxx) / (cxx + .5) | att / (near + 3) | (miss - .5 nm) / (nm + 2) | (lx - .5 ll) / (ll + 1). The rows are in the order of the enemy rows; an empty row is zeros. The screen must tell whose shot it is, which BrawlNet does not say:
the enemy its line leads back to is the best guess.

## Aiming half as far ahead (`--ease`)

The computed aim leads by the whole way an enemy would walk until the shot arrives. He often turns before that. `--ease .5` leads by half of it: a seat column (`ease`), a flag of `train`, `judge`, `host`
and `export`, and `ease` in the exported spec, which the bot's `fast_obs.View` reads. Nothing has to be practiced again: k4 as she is, 2,048 battles each:

| opponents | lead | place | wins | first three shots at someone that hit |
|---|---|---|---|---|
| usual | whole | 4.04 | 16.1 ± 1.6 % | 39.6 % |
| usual | half | 3.74 | 23.6 ± 1.8 % | 49.1 % |
| best | whole | 4.54 | 5.1 ± 1.0 % | 13.1 % |
| best | half | 4.45 | 7.7 ± 1.2 % | |
| nine of k4 | whole | 7.25 | .7 ± .5 % | |
| nine of k4 | half | 6.40 | 6.4 ± 1.5 % (1,024) | 36.7 % |
| nine of k4 | three quarters | 6.83 | 4.3 ± 1.2 % (1,024) | 27.1 % |
| usual, shots 2 ticks late | half | 3.94 | 18.9 ± 1.7 % (12.4 without) | 42.5 % |

**In the exam it does not carry over**, 700 battles of the real game's code, the same ones for both:

| lead | place | wins | kills | hits a battle |
|---|---|---|---|---|
| whole | 4.15 | 16.3 % | 1.05 | 6.8 |
| half | 4.30 | 19.0 % | 1.18 | 6.8 |
| difference | +.15 ± .24 | +2.7 ± 3.8 | +.13 ± .13 | .0 ± .4 |

She hits no more often there. A guess at the reason: the game's AI walks straighter than fastsim's scripted players, who strafe. People strafe too, so the switch may be worth a try live, but the gain
above is one against fastsim's opponents, and it shows how far those are from the game's.

## Deciding between decisions (idea 12)

`judge --react .1`: she also decides half way to the next decision when the shots on the way she walks have come nearer by more than that (2 to 3 times a minute). No gain: k4 4.10 and 14.4 % against 4.04 and 16.1 % (2,048 battles), damage
taken 6.5 against 6.7. An earlier 6,000 battles: 12.9 and 13.8 % (.1 and .03) against 13.1 %. Deciding every 2 ticks all the time: 13.5 against 11.0 % (1,500). Not carried into the exam or the bot.

## The network inside the try-out (idea 11)

`tryout.NetTryout`: the copies are played on by the policy, for her alone or for everyone, in place of the scripted player. `python -m fastsim.tryout --compare CKPT --field self` measures what a pick is worth: 8 proposed actions of a moment are played on in
plain copies of the battle itself (32 each), and a pick's gain is its value minus the mean of the 8, in units of the reward. k4 against nine of herself, 120 moments:

| who plays the copies | gain of the pick |
|---|---|
| scripted, as now | +.0003 ± .0031 |
| the network for her, scripted others | +.0014 ± .0027 |
| the network for everyone | +.0004 ± .0033 |
| (the best of the 8, chosen by the 32 themselves) | +.0113 ± .0041 |

Against the usual opponents (120 moments): +.0011 ± .0051, +.0025 ± .0050, -.0012 ± .0045, best of the 8 +.0152 ± .0057. So the network in the copies picks no better than the scripted player, at 10 to 100 times
the work, and it is not in the exam or the bot. The gain of the try-out as it is (15 to 32 % in fastsim, 21 to 28 % in the exam) probably comes from few moments that a sample of 120 does not catch.

## Opening book (idea 6, `fastsim.openings`)

`python -m fastsim.openings --search CKPT --battles 10000` plays the first 30 s from every start of every map with five options: she plays by herself, or walks to the nearest, second, third or fourth box first (until an enemy
comes within 3,300 units). Cubes and HP at 30 s are turned into a place with a line fitted to whole battles (a cube is worth .24 places). A route is kept where it beats herself by more than its error: 117 of 250 starts.
k4 on 2,048 other battles (`--test`):

| opening | place | wins | cubes at 30 s | alive at 30 s |
|---|---|---|---|---|
| herself | 4.07 ± .10 | 14.5 % | .61 | 85.7 % |
| always the nearest box | 4.21 ± .12 | 16.3 % | 1.02 | 81.3 % |
| the book | 3.95 ± .10 | 15.2 % | .88 | 88.1 % |

The book against herself: -.12 ± .14 places, so a small gain at best, and a third more cubes in place of the two more that were hoped for. An enemy comes near within seconds on most starts and ends the walk (29 % of the decisions were the route's). Not carried into the exam or the bot.

## The race of December 30

Eight ways of practice (`race.MORE`) went on from k4 on two cloud cores each, 4 million decisions (18 % of what k4 had), then `judge --battles 1024`. `ema` and `explore` were cut short by the machine and are left out; `top` had 3.3 and `open` 2.6 million.

| way | place, usual | wins | place, best | wins | place, nine of k4 | wins | cubes at 30 s |
|---|---|---|---|---|---|---|---|
| `top` | 3.74 ± 0.16 | 18.3 % ± 2.4 | 4.29 ± 0.16 | 6.2 % ± 1.5 | 6.87 ± 0.16 | 3.7 % ± 1.2 | 0.38 |
| `selfplay` | 4.12 ± 0.16 | 14.8 % ± 2.2 | 4.61 ± 0.16 | 3.9 % ± 1.2 | 6.90 ± 0.16 | 3.6 % ± 1.1 | 0.78 |
| `best` | 4.01 ± 0.16 | 18.2 % ± 2.4 | 4.54 ± 0.16 | 4.4 % ± 1.3 | 7.09 ± 0.16 | 2.6 % ± 1.0 | 0.73 |
| `open` | 4.02 ± 0.16 | 15.6 % ± 2.2 | 4.73 ± 0.16 | 5.0 % ± 1.3 | 7.12 ± 0.16 | 3.7 % ± 1.2 | 0.69 |
| `spoiler` | 4.06 ± 0.16 | 16.0 % ± 2.2 | 4.69 ± 0.16 | 5.9 % ± 1.4 | 7.17 ± 0.16 | 2.5 % ± 1.0 | 0.65 |
| k4 (before) | 4.01 ± 0.16 | 15.7 % ± 2.2 | 4.48 ± 0.16 | 6.1 % ± 1.5 | 7.25 ± 0.16 | 0.7 % ± 0.5 | 0.63 |
| `plain` | 4.21 ± 0.16 | 14.8 % ± 2.2 | 4.77 ± 0.16 | 4.3 % ± 1.2 | 7.30 ± 0.16 | 1.6 % ± 0.8 | 0.63 |

One run a way, so a gap of .3 can be luck. `top` (learning from the quarter of decisions that surprised most) leads on all three; more battles against herself (`selfplay`) help against herself
only; plain practice of this length gained nothing. `spoiler`, `best` and `open` are within the error. A long run on a graphics card has to confirm `top`.

The same runs in the exam, 700 battles each, the same ones (differences are paired):

| way | place | wins | shots that hit | place against k4 | place against plain |
|---|---|---|---|---|---|
| `top` | 3.99 | 17.0 % | 42.3 % | -.16 ± .24 | **-.43 ± .25** |
| k4 (before) | 4.15 | 16.3 % | 32.1 % | | |
| `plain` | 4.41 | 14.9 % | 33.1 % | +.27 ± .25 | |
| `selfplay` | 4.41 | 16.3 % | 29.6 % | +.26 ± .24 | .00 |

So `top` beats plain practice here too, and `selfplay` does not, though it was second against nine of herself: after so little practice the place against herself does not predict the exam. Judge by both.

**Against the game's AI when it dodges** (`--suite hard`, profile hard: it also leads its shots and has 15 % more damage and HP), 300 battles each: k4 5.64 ± .31 and 1 win, `top` 5.30 ± .29 and none, k4 with `--ease .5` 5.56 ± .30 and 4.
k4 lands 1.2 of 20 shots a battle there (6 %) against 32 % in the plain exam. This is the number to move next: a policy that hits players who dodge.
