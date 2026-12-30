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
