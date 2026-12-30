> History: about the trainer removed on Dec 29 (last commit with it: ce4ec20).

# Piper to the highest level this sim can train: why runs stalled, and the plan

Branch `claude/pro-agent-plan-6zvi86`, 2026-12-26. Scope (owner, 2026-12-26): Piper only, the owner's PC only, at most two
weeks of continuous training. The long run needs the owner's go. Commands: `launch_piper.sh`; ratings: `ladder.py`.

## What the past runs show

- **r51 did not stall.** Its rollouts' "average rank 5.2, flat since u120" is mostly self-play (`--sp 0.8`): copies of one
  policy share the ranks 1-10, so their mean stays near 5.5 however good it gets. On the same 32 seeds r51 went from rank
  3.63 (u680) to 3.28 (u1027) to 2.94 (u1883), wins 3 / 3 / 12.5 % (#48). progress.jsonl now has `rank_native` / `win_native`.
- **It learned one matchup.** The launch line has no `--loc` / `--roster` / `--opp-roster`: every training battle and every
  eval was ten Pipers on the first map, out of 25 maps and 106 brawlers.
- **It had little practice.** 15.4 M decisions is about 18 days of play. Agents that beat professionals in comparable games
  had years (Blade & Soul, arXiv 1904.03821: about 4 years at the same 10 decisions a second).
- **The CPU update was the limit.** One 4,096-row minibatch took 6.0 s on one thread here, so 3 epochs cap training near
  227 decisions/s, r51's speed. Two hosts alone gave 3,209 decisions/s (random actions, 4 cores, system qemu).
- **Its teacher is weak.** BC copies the native AI's Piper, and the KL floor (0.02) pulls toward it for the whole run. On
  mixed battles that Piper is below average (table below).
- **What it does wrong** (#48 evals): it reaches the top 3 in 62-75 % of battles and wins 6-12 %, with under 0.5 kills a
  battle. It survives and does not finish fights.
- **The reward may teach that** (not tested yet: `arm-trade`): 1,000 damage dealt pays 0.5, 1,000 HP lost costs 1.0, so an
  even trade is a loss and avoiding fights pays until the last place is decided.

## Baselines (`python -m ladder --suite field`, 300 battles, 25 maps, nine random brawlers)

| player | battles | rank (95 %) | win | top 3 | kills | dealt | taken | hits / shot | storm deaths | seconds alive | rank vs native | win vs native |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| native | 300 | 6.81 ± 0.30 | 2 % ± 2 | 15 % | 0.32 | 6.3 | 7.6 | 0.35 | 3 % | 32 |  |  |
| rules | 300 | 4.98 ± 0.31 | 2 % ± 2 | 43 % | 0.12 | 3.6 | 6.6 | 0.06 | 18 % | 63 | -1.82 [-2.21, -1.45] | -0 [-3, +2] |

The game's own Piper, which BC copies, places well below the middle and wins 2 %: a mixed battle's average bot is at 5.5 and
10 %. The rule player places 1.8 better by staying alive twice as long, but hits 6 % of its shots, kills less, dies to the gas in
18 % of its battles and wins no more. So it is no better teacher for fighting yet: fix its aim and gas play first, then use
`ladder --record` + `--imit-data` (both work; checked on 100 battles).

## Stages

Superseded 2026-12-26 by the fast practice version (`fastsim.md`): stages 1-3 practice there first and use the real game as the judge
and for the finish.

| Stage | Command | Hours | Pass | Stop |
|---|---|---|---|---|
| 0 measure | `launch_piper.sh measure`: `bench_hw`, then the ladder on every run's last checkpoint (field and mirror) | 6 | at least 1,000 learner decisions/s | under 500/s: fix speed first |
| 1 base | `launch_piper.sh base` | 30 | field: rank <= 3.5 and win >= 25 % | two ladder checks 10 h apart without a paired gain |
| 2 comparisons | `arm-control`, `arm-trade`, `arm-horizon`, `arm-free`, `arm-memory` from base's checkpoint | 40 | an arm is kept when its paired rank difference to arm-control excludes 0 | no arm wins: keep the control's flags |
| 3 league | `launch_piper.sh league` + the kept flags | 150 | field win >= 45 %, hard win >= 30 %, and >= 20 % against nine copies of stage 1's last checkpoint (10 % = equal) | 36 h without a paired gain on `hard` |
| 4 robust | `launch_piper.sh robust` | 40 | `--noise 2` loses at most 5 points of field win rate to `--noise 1` | 20 h without a gain |
| 5 real game | export, then 50 live matches | - | the owner's go; mean place within 1.0 of the sim's | a repeated failure the sim does not have: fix the sim first |

266 of the 336 hours; the rest is for restarts, ladder runs and one repeated stage. The pass bars are first guesses, set
from nirkt's perfect-information teacher (rank 2.86, 41 % wins against natives in mirror battles, 24 M decisions).
Rate a checkpoint with `NB_LIVE_NUMBERS=1 python -m ladder --cmd-vel 1 ...`, the terms launch_piper.sh trains on.
