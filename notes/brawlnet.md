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

