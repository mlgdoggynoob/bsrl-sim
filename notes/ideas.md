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
