# BrawlNet: one format for the simulator, the policy and the bot (Dec 29, 2026)

BrawlNet is the final state network (release tag `BrawlNet` in showdown-vision). The policy now sees only what BrawlNet and the buttons say, the
simulator produces exactly that, and the bot feeds it live. Owner's decisions: no made-up misdetections, the made-up delay stays; Piper only.

## What she sees (`NPUB` = 941 numbers, `fs_obs1` in `fastsim.c`, `bsrl/brain/fast_obs.py` in the bot)

- The layout of the first fastsim policies (831 numbers) with these always zero, since the picture does not say them reliably: her own statuses, what an area
  does, a loaded shot. HP of others is a share; an unknown brawler has the mean HP. A shot's width, damage and kind are known only when its shooter is.
- 8 numbers for the orders that are still on their way: the two before the last one and where they will have taken her when a new order arrives. Every
  target angle starts from that place.
- 6 numbers for each of the 17 moves: how near a shot passes, how soon, how far the way is free, bush, gas, the nearest enemy from there.
- An enemy who dies in sight is forgotten; one who dies out of sight is remembered as anyone out of sight (10 s). The bot has no death signal of its own: `Live._bury`
  takes a track out when it vanished from open ground in view and the players left went down, or little HP was left.
- `NPRIV` = 123 more numbers, the truth about everyone, go to the value function in training and to nothing else.

`upgrade()` in `net.py` loads older checkpoints: the policy plays exactly as before until it is trained on.

## BrawlNet's errors, as recorded

Six freshly drawn battles, network output against the game's state, tracks followed over looks. `fastsim.ERR` holds them; the seat column `eyes` (0-1) turns them on
(`train --eyes 1`, exam modes `eyes`, `link_eyes`), off by default.

| kind | never seen | missed a look | place, sd per axis (units) | speed, sd per axis (units a tick) |
|---|---|---|---|---|
| enemy | 0.5 % | 3.4 % | 21 | 3.4 |
| summon | 5 % | 7 % | 23 | 3 |
| enemy shot | 5.8 % | 27 % | 55 | 19 |
| area | 15 % | 12 % | 34 | - |
| box | 1 % | 1.8 % | 17 | - |
| cube | 5 % | 6 % | 21 | - |

and 0.23 shots that are not there per real one. What they cost policy k4 (300 battles each in the real game's code, old layout, so she had practiced with older made-up errors):

| what stands in between | rank | wins |
|---|---|---|
| nothing | 3.84 | 27 % |
| delay | 3.96 | 16 % |
| delay + misses at these rates | 4.00 | 13 % |

Delay costs more than the misses. A policy that never saw a miss may cope worse: `python -m fastsim.race --only plain,eyes` measures that.

## In the real game's code (300 battles each, policy k4, the bot's delay, nothing misread)

| | rank | wins |
|---|---|---|
| old inputs | 3.96 | 16 % |
| new inputs (`bot`) | 3.77 ± .27 | 21 % ± 5 |
| new inputs, moves tried out first (`bot_try`) | 3.53 ± .28 | 28 % ± 5 |

Battle by battle: try-out against without +7 points [0, +13], rank -.23 [-.59, +.11]; both changes against the old inputs +11 points [+5, +18], rank -.42 [-.79, -.07].
Through the bot's own code with the try-out (`link_try`, 100 battles): 28 % ± 9, 3.46 ± .48; her place on the map right in 35,472 of 36,033 decisions, wrong in 61. The drawn game:
the whole chain ran on 48 recorded frames, no battle was finished on the cloud's CPU.

## Ideas for the policy (Dec 29)

High risk, high reward was the brief. Numbers are policy k4 (22.8 M decisions, cloud) unless said otherwise.

| idea | how | state |
|---|---|---|
| Try moves out first | `tryout.py`, exam mode `*_try`, the bot's `brain_tryout`: 24 proposed actions x 16 copies x 10 decisions, half a millisecond | measured, see below |
| Lessons from trying out | `--teach`: the same with the true state in practice, the policy is pulled to what went well | built; no gain seen in 3 M cloud decisions, too few to tell |
| She sees her orders on their way | observation, both repos | in |
| Every move scored by what it leads to | 6 numbers per move, one shared small network scores it | in |
| A value function that sees everything | `NPRIV`, training only | in |
| Practice endings | `--p-late`: battles restart from saved endgames of four players or fewer | built, for the race |
| A handicap that grows | `--hard`: opponents get damage and HP until she wins 30 % | built, for the race |
| Opponents that dodge | `bots()`, seat column `dodge` | in |
| Flipped maps | `--mirror`: 100 maps from 25 | built, for the race |
| Practice where she loses | `--weak-maps`: her wins run from 7 % on `Survival602` and `606` to 30 % on `681` (about 655 battles each) | built, for the race |
| What to carry | see "Practice without builds" | Snappy Sniping, damage and healing gears |
| Ten decisions a second | `--ticks 2` | built, for the race |
| The bot measures its own delay | the bot's `brain/delay.py` | in, made-up traces only |
| Several policies vote | the last snapshots each propose actions to the try-out | not built |
| A spoiler | a policy that is paid for what she loses, met in practice: `fastsim.train --spoil CKPT`, `--foes` | built, see `ideas.md` |
| A risk switch | reward weights as an input: safe for places, bold for wins, chosen by players left | not built |
| Learn from her own matches | `brain_record_raw` recordings: fit the opponents' dodging, lead and range to the people she met | not built |
| Rewards that evolve | several runs with other weights, the ones that place best in the exam go on | not built |

Not wanted (owner): learning from pro players on Brawl TV.

`python -m fastsim.race` trains the built ones from the same policy for the same time and plays the same battles. On the cloud's cores a run is seconds of a graphics
card's work, so nothing was concluded there.

## Practice without builds (Dec 29)
Owner's choice: no star powers, gears, gadgets or hypercharges in practice, because most of them are not copied or not checked against the game. Everyone but Piper gets
random damage, HP and reload (up to 20 % either way) and walking speed (10 %), drawn per battle (`fastsim.STRENGTH`). Piper always carries `fastsim.PIPER`: Snappy
Sniping, the damage and healing gears, no gadget, no hypercharge; the exam, the export and the bot give her the same. The exam keeps full builds for the other nine.

Policy k4 (it practiced with builds, so this is what she loses by carrying less, not what the new practice is worth), 300 battles each in the real game's code, the bot's delay:

| she carries | rank | wins |
|---|---|---|
| gadget, hypercharge, damage + shield gears (before) | 3.77 | 21 % |
| hypercharge, damage + shield gears | 4.46 | 14 % |
| hypercharge, damage + healing gears | 4.23 | 17 % |
| hypercharge, damage + bush speed gears | 4.30 | 13 % |
| damage + healing gears (`piper`) | 4.39 | 16 % |

The gadget alone: -7 points [-13, -1], rank +.70 [+.36, +1.05]. The three second gears are within luck of each other (healing against bush +4 points [-1, +9]).
All of it together: -5 points [-11, +1], rank +.62 [+.26, +.97].
Whether opponents' hypercharges hurt a Piper who never met one is not known: k4 had practiced against them. The exam after the first practice hour is the test.
In the copy (3,072 paired battles): no gadget -2.6 +- 1.9 points; without it shield 17.8 %, healing 15.8 %, bush 15.1 %. Her own hypercharge -.5 +- 1.9 points and everyone
else's -.9 +- 1.9 (2,560 battles, scripted opponents that use it when she is near).
An earlier table here had the shield gear best over 16,384 battles of the copy: there the shield never came back once spent. It does now (10 s at full HP, as in `engine/native/loader/gear.c`).
