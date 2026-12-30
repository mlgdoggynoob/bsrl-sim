# Experiments

The one log of runs and comparisons: what was tried, what it gave, what waits for a result. Sources are `notes/ideas.md`, `notes/fastsim.md`, `notes/brawlnet.md`.

## How to use it

- One row in [Log](#log) per finished run or comparison, newest first, added in the session that reads the result. Then update the answer in "What works" and, if a bar moved, "Bars to beat".
- A row has: date, question, command or run name, commit, battles, place / win %, verdict (keep, drop, unclear), where the long story is.
- Under 300 battles, or without a comparison on the same battles, a result is "unclear" at best. A default changes only after two seeds.
- Lower place is better (1 to 10; an even match is 5.5 and 10 % wins). ± and [ ] are 95 % intervals of the battles alone; two runs of the same way differ by more. **Bold** = the interval excludes 0.
- Every training run leaves `$SIM_WORK/fast/<run>/`: `runs.jsonl` (time, commit, `RULES`, changed flags of every start), `config.json` (all flags of the last start), `log.jsonl`, `last.pt`.
- `race` writes `$SIM_WORK/fast/race.md` (`size.md` for sizes), `judge` writes `judge.md` there. Each run overwrites its table, so copy it here first.
- Exam rows: `$SIM_WORK/ladder/field_Sniper_piper/fast_<run>_<mode>.jsonl`, table in `table.md`; with `--plain 1` (no added cards): folder `field_Sniper`; `exam_hard`: folder `hard.hard_Sniper_piper`.

## Bars to beat now

Policy k4: 22.8 M decisions, 60 minutes on 4 cloud cores, December 26. "Present build" = `fastsim.PIPER` (Snappy Sniping, damage and healing gears, no gadget, no hypercharge), the other nine with full builds in the exam.
"Old build" = she also has a gadget, a hypercharge and the shield gear. Delay = 1 to 5 ticks. Nothing misread unless said.

| bar | build, delay | battles | place | wins | source |
|---|---|---|---|---|---|
| **piper_512 in the exam without added cards** (`exam --plain 1`, the reference since 12-30) | none for all ten, delay | 300 | 4.09 ± .33 | 28 % ± 5 | log |
| piper_512 in the exam | present, delay | 300 | 3.23 ± .31 | 43 % ± 6 | log |
| k4 in the exam (the reference before) | present, delay | 700 | 4.15 | 16.3 % | ideas |
| k4 in the exam against the dodging AI (`exam_hard`) | present, delay | 300 | 5.64 ± .31 | 1 win | ideas |
| k4 in fastsim, usual opponents | present, delay | 1,024 | 4.01 ± .16 | 15.7 % ± 2.2 | ideas |
| k4 in fastsim, scripted ones at their best | present, delay | 1,024 | 4.48 ± .16 | 6.1 % ± 1.5 | ideas |
| k4 in fastsim, nine of k4 | present, delay | 1,024 | 7.25 ± .16 | .7 % ± .5 | ideas |
| the game's own AI on Piper, in the exam | full build for all ten, no delay of ours | 300 | 6.73 ± .29 | 1 % ± 1 | fastsim |
| k4 without delay, clean eyes (what delay hides) | old, none | 300 | 3.84 ± .29 | 27 % ± 5 | fastsim |

- Owner, 12-30: judge by the game's own logic only. The exam is `--plain 1` (nobody has a gadget, star power, gear or hypercharge); `exam_hard` is no bar any more, its dodging, retreating AI is this project's `botfx.c`.
  Many supers are still the host's own version (`superfix*.c`). k4 was never measured with `--plain 1` under these rules, and its file was not found on the PC.
- piper_512: width 512, 1.31 G decisions in 1 hour on the PC, 12-30, one seed.
- The same k4 with the present build also appears as 4.39 (300 battles) and 4.04 (200 battles). Only the 700 battle row is used. The spread between them is what luck does at that size.
- The three fastsim rows are one `judge --battles 1024` run on the same battles. Other samples: usual 3.98 ± .11 and 15.5 % (2,048), best 4.57 ± .21 (600), nine of k4 7.21 ± .21 (600).
- The native AI and the no-delay row were never measured with the present build. Do not subtract them from the 4.15.

## What works, what does not

"k4 as she is" = a switch at play time, nothing trained. F = fastsim, E = exam.

| question | answer | numbers | verdict | source |
|---|---|---|---|---|
| Delay | costs the most wins | E 300, old build: 3.84 / 27 % without, 3.96 / 16 % with | main loss | brawlnet |
| Misreads (BrawlNet's rates) | cost less than delay | E 300: 4.00 / 13 % with delay and misses | practice with `--eyes 1` not raced yet | brawlnet |
| New inputs (orders on their way, 6 numbers a move) | better | E 300, old build: 3.96 / 16 % to 3.77 / 21 %; no paired interval | keep (in) | brawlnet |
| Trying moves out (`*_try`) | more wins, place not clear | E 300, old build: 28 % against 21 %, +7 points [0, +13], place -.23 [-.59, +.11] | option; repeat with the present build | brawlnet |
| No gadget | costs her | E 300: -7 points [-13, -1], place **+.70 [+.36, +1.05]** | owner's choice, kept | brawlnet |
| No gadget, no hypercharge, healing gear | costs her | E 300: -5 points [-11, +1], place **+.62 [+.26, +.97]** | owner's choice, kept | brawlnet |
| `--top-adv .25` (`top`) | best way so far | E 700: 3.99 / 17.0 %; **-.43 ± .25** against plain, -.16 ± .24 against k4 | keep trying, needs seeds and a long run | ideas |
| Plain practice, 4 M more decisions | nothing gained | E 700: 4.41 / 14.9 %, **+.27 ± .25** against k4 | drop as a short run | ideas |
| `selfplay` | helps against herself only | E 700: 4.41 / 16.3 %, **+.26 ± .24** against k4; nine of k4 6.90 | drop as a short run | ideas |
| Tougher opponents (`best`, `spoiler`), `open` | within the error | F 1,024: 4.01, 4.06, 4.02 (k4 4.01); no exam | unclear | ideas |
| Lead by half (`--ease .5`), k4 as she is | large in F, not in E | F 2,048: 4.04 / 16.1 % to 3.74 / 23.6 %. E 700: +.15 ± .24, +2.7 ± 3.8 points | off; worth a try live | ideas |
| 1 hour on the PC's card, width 512 (`piper_512`) | far better | E 300: 3.23 / 43 % (k4 4.15 / 16.3 %, 700 battles). F, last test: 2.39 / 63.9 % | keep, go on from it; one seed | log |
| Added cards in the exam | without them she wins less | E 300, same battles: 28 % against 43 %, **-15 points [-22, -7]**, place **+.86 [+.46, +1.25]** | not known why; she lost her own star power and gears too, which she had in all practice | log |
| Opponents that dodge, her aim | the weak spot | E hard 300: hits k4 6 %, piper_512 23 % of the shots, 1 win each | no goal any more: made-up AI (owner, 12-30) | ideas, log |
| Styles (`--styles`) | the input works, small effect | F: careful minus reckless place **-.40 ± .10** (1,536); Piper 4.24 with, 4.07 without (2,048) | unclear, needs hours | ideas |
| Reading habits (`--habits`) | no better aim | F 3,072: 38.2 % against 38.5 % hits, -.3 ± 1.5 points | drop | ideas |
| Extra decisions (`--react .1`) | no gain | F 2,048: 4.10 / 14.4 % against 4.04 / 16.1 % | drop | ideas |
| Opening book | small at best | F 2,048: 3.95 / 15.2 % against 4.07 / 14.5 %, -.12 ± .14 | unclear, not in the exam or the bot | ideas |
| The network inside the try-out | picks no better than the scripted player | F 120 moments: +.0014 ± .0027 against +.0003 ± .0031 | drop | ideas |
| Shots 2 ticks late | cost wins, 1 tick hardly | F 2,048: 3.98 / 15.5 %, 3.97 / 14.9 %, 4.15 / 12.4 % for 0, 1, 2 | keep the lag at 1; practice with it not scored | ideas |
| `ema`, `explore` | not scored, the runs were cut short | none | waiting | ideas |
| Signals off the screen | no gain | E 298, old build: -.08 [-.43, +.28], 0 points [-5, +4] | drop for k4 | fastsim |
| Lessons from trying out (`--teach`) | no gain seen in 3 M decisions | too few to tell | unclear | brawlnet |
| A copy of the game's AI as opponent | not like the AI | F 1,024: k4 3.44 ± .16 / 27 % against it | drop as a judge; as practice not tried | ideas |
| The newest game's numbers (`--numbers current`) | k4 plays the same | F 2,048: 3.96 / 15.1 % | safe to use | ideas |

Two lessons on judging: after little practice the place against nine of herself did not predict the exam (`selfplay`), and a gain in fastsim need not carry over (`--ease`). The exam decides.

## Log

Date and commit are those of the commit that added the numbers (UTC); before `runs.jsonl` existed (`743bb0b`) the code a run used was not written down. All in the cloud on CPU unless said.

| date | question | command or run | commit | battles | place / win % | verdict | story |
|---|---|---|---|---|---|---|---|
| 12-30 | Exam without added cards | `exam --plain 1`, `piper_512` | `0b72d28` | 300, 300, 100, 100 | delay 4.09 ± .33 / 28; try-out 3.85 ± .31 / 27; no delay 4.01 ± .55 / 27; place unknown 4.36 ± .56 / 19 | the new reference | here |
| 12-30 | `piper_512` against the dodging AI | `exam_hard` | `0b72d28` | 300 each | 5.79 ± .30 / 1 win; try-out 5.68 ± .30 / 6 wins | as weak as k4; not a bar any more | here |
| 12-30 | `piper_512` in the exam | `exam` | `0b72d28` | 300, 300, 100, 100 | delay 3.23 ± .31 / 43; try-out 3.31 ± .33 / 48; no delay 3.50 ± .59 / 44; place unknown 3.57 ± .58 / 39 | keep | here |
| 12-30 | 1 hour on the PC, width 512, from zero | `practice 1 --d 512`, `piper_512` | `0b72d28` | fastsim's last test | delay 2.39 / 63.9; with misreads 2.84 / 52.4; no delay 2.00 / 75.4; place unknown 2.36 / 63.3 | keep | here |
| 12-30 | Speed on the PC's card | `measure` | `0b72d28` | none | 398,000 decisions/s at width 256, 382,000 at 512; in practice about 366,000 at 512. `graph_check` ok | 2,048 battles, batch 8,192, graphs on | here |
| 12-30 | Race runs against the dodging AI | `host --suite hard` | `63502e7` | 300 each | k4 5.64 ± .31 / 1 win; `top` 5.30 ± .29 / 0; k4 `--ease .5` 5.56 ± .30 / 4 | unclear, all weak | ideas |
| 12-30 | Race runs in the exam | `host`, `race_top_0`, `race_plain_0`, `race_selfplay_0` | `63502e7` | 700 each | 3.99 / 17.0, 4.41 / 14.9, 4.41 / 16.3; k4 4.15 / 16.3 | `top` keep, others drop | ideas |
| 12-30 | Half lead in the exam | `host --ease .5` | `3830aaf` | 700 | 4.30 / 19.0 against 4.15 / 16.3 | unclear | ideas |
| 12-30 | Opening book | `openings --test` | `3830aaf` | 2,048 | 3.95 ± .10 / 15.2 against 4.07 ± .10 / 14.5 | unclear | ideas |
| 12-30 | Which way of practice | `race --set more`, then `judge`; 4 M decisions from k4 (`top` 3.3, `open` 2.6) | `16b21d7` | 1,024 | usual: `top` 3.74 / 18.3, `best` 4.01 / 18.2, `open` 4.02 / 15.6, `spoiler` 4.06 / 16.0, `selfplay` 4.12 / 14.8, `plain` 4.21 / 14.8 | `top` leads, one seed | ideas |
| 12-30 | Half lead in fastsim | `judge --ease .5` | `16b21d7` | 2,048 | 3.74 / 23.6 against 4.04 / 16.1 | keep as a switch | ideas |
| 12-30 | Extra decisions | `judge --react .1` | `16b21d7` | 2,048 | 4.10 / 14.4 against 4.04 / 16.1 | drop | ideas |
| 12-30 | The network inside the try-out | `tryout --compare` | `16b21d7` | 120 moments | gain +.0014 ± .0027, scripted +.0003 ± .0031 | drop | ideas |
| 12-30 | Copy of the game's AI | `copyai` | `e5687c6` | 1,024 | k4 3.44 ± .16 / 27 | drop as a judge | ideas |
| 12-30 | Is fastsim like the game? | `drift`, k4 | `e5687c6` | 100 | damage 1.5 s after an attack: 912 game, 921 fastsim | close; single brawlers far off | ideas |
| 12-30 | Habits | `--habits 1`, 1.5 M | `6bb5780` | 3,072 | 4.26 with, 4.30 without, k4 3.91 | drop | ideas |
| 12-30 | Styles | `--styles`, 2.5 M and 1.3 M more | `f5cf1db` | 2,048 | 4.24 with, 4.07 without, k4 4.04 | unclear | ideas |
| 12-30 | Late shots, 0 / 1 / 2 ticks | `judge --shot-lag` | `efc2027` | 2,048 each | 3.98 / 15.5, 3.97 / 14.9, 4.15 / 12.4 | 2 ticks cost | ideas |
| 12-30 | Harder judges for k4 | `judge` | `efc2027` | 2,048, 600, 600 | usual 3.98 / 15.5, best 4.57 / 5.5, self 7.21 / 2.2 | keep the judges | ideas |
| 12-29 | What she carries | `host --build` | `94198d1` | 300 each | gadget + hypercharge 3.77 / 21; hypercharge + shield 4.46 / 14, healing 4.23 / 17, bush 4.30 / 13; present 4.39 / 16 | owner chose present | brawlnet |
| 12-29 | New inputs, try-out | `host`, `bot`, `bot_try` | `85659b6` | 300 each | old inputs 3.96 / 16, new 3.77 ± .27 / 21, try-out 3.53 ± .28 / 28 | keep | brawlnet |
| 12-29 | The bot's code with the try-out | `link_try` | `85659b6` | 100 | 3.46 ± .48 / 28 ± 9 | unclear (100) | brawlnet |
| 12-29 | Delay or misreads? | `host` | `93b12db` | 300 each | nothing 3.84 / 27, delay 3.96 / 16, both 4.00 / 13 | delay costs more | brawlnet |
| 12-28 | Signals | `link` with signals (flag is gone) | `16c8a98` | 298 | 4.25 ± .28 / 10 against 4.33 ± .28 / 10 | no gain | fastsim |
| 12-28 | Speed on the PC's card (run 12-27) | `tune` | `3e09b8e` | none | 36,000, 147,000 and 498,000 decisions/s: default, bigger batches, with graphs | keep graphs; inputs grew since | fastsim |
| 12-26 | The bot's own code | `host --mode link` | `a8cd22e` | 300 each | 4.38 ± .27 / 9; no names 4.04 ± .28 / 10; C code 4.27 ± .29 / 12 | same within error | fastsim |
| 12-26 | k4, second fastsim | `host` | `800bcb4` | 300 | 4.27 ± .29 / 12; clean 3.84 ± .29 / 27; the AI's Piper 6.73 ± .29 / 1 | keep k4 | fastsim |
| 12-26 | k1, an earlier run | `host` | `800bcb4` | 300 | 4.70 ± .30 / 8 | replaced by k4 | fastsim |
| 12-26 | First fastsim policy, no builds in the exam | `fast_f3a` | `911b596` | 300 | 3.82 ± .31 / 25; the AI's Piper 6.81 ± .30 / 2; rule player 4.98 ± .31 / 2 | fastsim replaces the old trainer | fastsim |

Before December 26 the old trainer played the real game for every decision (`train_ppo`, `train_fast`; last in the tree at `ce4ec20`). r48 learned a host bug and stopped, r49 was stopped early, r50 broke after 4 updates.
r51 went from rank 3.63 to 2.94 and 3 % to 12.5 % wins on 32 seeds, but in ten-Piper battles on one map. r52 to r54 in full Showdown went badly, and curriculum run c1 passed its first three duel steps.
Their numbers do not compare with the ones here. Story: `cloud_runs.md`, `piper_plan.md` and `curriculum.md` in [notes/history/old_trainer/](../notes/history/old_trainer/).

## Waiting for a result

Only the PC can do these. First, in the repository: `./update.sh && source env.sh`, and `export RUN=<name>` if the run is not called `piper_fast`. `DRY=1` before `bash` prints the command and stops.

| run | command | question |
|---|---|---|
| race | `bash launch_fast.sh race` | the first list: `eyes`, `late`, `hard`, `mirror`, `weak`, `teach`, `league`, `ten`, `piper`, `all` against `plain` |
| exam | `bash launch_fast.sh exam --plain 1` | her place in the real game's code, no added cards: 4.09 / 28 % to beat |
| only her own cards | needs a new option in `fastsim/host.py` | is the loss without cards her own missing star power and gears? |
| judge | `bash launch_fast.sh judge` | the finished race runs against hard opponents |
| `top` again | `bash launch_fast.sh race --only plain,top --seeds 2 --tough 1` | does `top` hold on a card with two seeds? |
| `ema`, `explore` | `bash launch_fast.sh race --only plain,ema,explore --tough 1` | not scored yet |

The long run needs the owner's yes.

**Three traps:**
- `race` skips training for a folder `race_<way>_<seed>` whose file `done` holds the current `fastsim.RULES` (2 now), even when the starting policy, `--minutes` or other flags differ, and scores the old run as if it were new.
  For a comparison from another start, first rename the old folders so that they no longer begin with `race_` (`judge` reads every `race_*/last.pt`, also `race_spoil_*`).
- The exam skips every battle that `fast_<run>_<mode>.jsonl` already has, whichever checkpoint played it. After more practice of the same run add `--name <new name>`, or the table shows the old policy.
- Exam rows of two policies compare battle by battle only when both files are in the same folder (`python -m realgame.ladder --report FOLDER`). k4's 700 rows were made in the cloud; whether they are on the PC is not checked.
