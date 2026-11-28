# Native bot level (difficulty) in the host

Branch `claude/bsrl-better-bot-difficulty-bgoe0k`, base `10ca330` (2026-11-28). Static reading of libg v68.279
(the `LIBG_SHA256` build) plus one live probe. All addresses are libg file offsets.

## Result

The native AI has a bot level 0..4. The host's battles run at **level 2**: no handicap against the "human" player, but
the AI re-plans only every 20 ticks (1 s). Level 3 re-plans every 10 ticks, level 4 every 6. (The first reading of
0xb87254 had this backwards; corrected 2026-11-28, see the table.) `NB_BOT_LEVEL=4` therefore gives faster-reacting bots.
Better play beyond that needs part 2.

## Where the level comes from

- `startGame` 0x962880, offline mode 3: global 0x12eefb8 (GOT 0x1238880) = `0xa4cbec(home, selected brawler)`:
  score = (sum over unlocked brawlers of stat 1, via `0xa4c1d4(home, 1, chardata)`) / 10 + the selected brawler's stat 1
  (stat 1 is probably trophies; not checked). Score < 31 -> 0, < 81 -> 1, < 301 -> 2, < 501 -> 3, else 4.
- Builder 0x9bb710, at 0x9bbbd8: `sim+0x11c` = that global (setter 0xc252cc). If either debug byte (`*GOT 0x1238a48`,
  `*GOT 0x1238930`) is set, `sim+0x123` = 1 and the level = 4 (0x9bbc88).
- Per-player override `player+0x1ac` (-1 = use `sim+0x11c`). Getter 0xb393a8(char) = owner player +0x1ac, else sim+0x11c.
- Dynamic adjuster 0xc25300 (called from 0xc2613c while `sim+0x50b` is set): finds the first human player
  (+0x48 set, +0x49 clear) and gives every bot +0x1ac = sim+0x11c + v (enemies of the human) or sim+0x11c - v/3 (its
  teammates). v = the human config's entry of type 0x17 (`0xc451d8(player+0x1f0)`); in mode `sim+0xa4 == 2` a
  score from other counters instead. Probably a win / loss streak (not checked). This is the real game's "easy bots
  after a losing run".

## What the level changes (the only 3 callers of 0xb393a8)

| Site | Effect |
|---|---|
| 0xb8722c (AI tick 0xb871c8) | re-plan interval w23: with `sim+0x123` clear (the host) level < 3 -> 20 ticks, 3 -> 10, 4 -> 6; with it set 6 for every level (0xb87254 `csel w23, w11, w9, eq`) |
| 0xb8cf74 (targeted attack 0xb8cf28) | if the target is a brawler that is not AI-driven (`0xb46470` false: char+0x469 clear), skip the attack with chance 70 % (level 0), 50 % (level 1), 0 % (>= 2) |
| 0xb8e46c (0xb8e438, under `sim+0x50c`) | a level-scaled value, only when `sim+0x50c` is set (0 in the host) |

No other AI code reads +0x1ac / +0x11c inline (searched 0xb30000-0xb95000).

## Live probe (removed again)

Temporary LOG in `env.c` `apply_teams` (both reset paths), `python -m env_v5 --n 1 --minutes 3 --agents 1`:
145 battles, every sample `sim+0x11c 2, +0x123 0, +0x50b 0, +0x50c 0, mode 6`; every player +0x1ac = -1;
p0 = the human (+0x49 = 0, the client's local player), p1-p9 bots.

Side note: the local player (p0) is the only slot the game treats as human (char+0x469 clear while it is policy
controlled, env.c `pre_snapshot`). At level 0 / 1 the bots would go easy on it only; at level 2 there is no difference.

## Status

- Part 1 done: `NB_BOT_LEVEL=0..4` (`engine/patches/bot_level.patch`). Live check (`env_v5 --n 1 --minutes 3 --agents 1`,
  ~135 battles each): unset reads back level 2, overrides -1, adjuster 0; `NB_BOT_LEVEL=0` reads 0 on every build and the
  overrides stay -1 mid-battle. In 0xb8cf28 the skip roll passed 5156 of 7357 calls at level 0 (70 %) and 0 at unset. Only
  71 attacks were actually skipped, because the skip also needs a target without the AI (0xb46470 false), and nearly every
  target is a bot. The AI's main attack site 0xb8dd3c (where `lead_aim` acts) is not behind this roll.

## Next (owner asked 2026-11-28)

1. Insurance: a host knob that pins the level (e.g. `NB_BOT_LEVEL`, default unset = the account's level): set
   `sim+0x11c`, every player's +0x1ac = -1, clear `sim+0x50b` after every build (`apply_teams`). Record it as an
   engine patch (`engine/patches/`, `series`, `check_chain.sh`).
2. Better native bots for training. Known weaknesses (`behaviour_design.md`, scenario results): the native AI walks
   out of the forced gas zone, does not shoot into bushes, plays `mate_under_fire` badly. Existing lever: "native +
   lead" aim (`lead_mask`, `lead_frac`).

## Running the host in a cloud container

`./setup.sh` works with the game files from the `bsrl-game` repo: `ln -s /home/user/bsrl-game engine/game` (keep it
out of git: `.git/info/exclude`) and `git lfs pull --include assets/sc/ui.sc` there first (a pointer file stalls the boot
at "loading 40%").
