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

Only against scripted opponents, who turn often; not tried in the exam and not built. It comes before more work on habits.

Also found: the "time since his last shot" and "bars left" columns never move for scripted opponents in practice (0 of 940 rows, 75 % when a policy plays them). Their attacks start with the step, and `perceive` asks for
`tatk > tick - DT`. Left as it is, since a repair changes practice.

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
