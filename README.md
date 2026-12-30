<p align="center">
  <a href="https://youtu.be/KqxcA1EehUY"><img src="docs/img/intro.gif" alt="An RL policy playing a real match with detection boxes drawn over it" width="720"></a><br>
  <sub>RL agent playing a match · <a href="https://youtu.be/KqxcA1EehUY">full video</a></sub>
</p>

<h1 align="center">bsrl-sim</h1>

<p align="center"><b>Reinforcement-learning environment and trainer for a 10-player top-down battle royale, played from imperfect perception.</b></p>

<p align="center">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white">
  <img alt="PyTorch" src="https://img.shields.io/badge/PyTorch-EE4C2C?logo=pytorch&logoColor=white">
  <a href="LICENSE"><img alt="Licence: AGPL v3" src="https://img.shields.io/badge/licence-AGPL--3.0-green"></a>
</p>

## Contents

- [How it works](#how-it-works)
- [Train a policy](#train-a-policy)
- [What is here](#what-is-here)
- [Vision models](#vision-models)
- [Requirements](#requirements)
- [Setup](#setup)
- [Notes](#notes)
- [Licence](#licence)
- [Credits](#credits)

Reinforcement-learning environment and trainer for a 10-player top-down battle royale (Showdown mode). The policy
does not get the true game state. It gets what a vision model reads from the screen, late, so a policy trained here can
play behind the real vision model without retraining.

Practice runs in `fastsim/`, a fast C copy of Solo Showdown. The real game's own battle code stays the judge: it runs in
**nirkt's** battle host and environment, included under `engine/` (see Credits). `setup.sh` builds everything. Game files
are not included: you supply them.

## How it works

```mermaid
flowchart LR
    T["Game tables and maps"] -->|"kits"| F["fastsim: many battles in C"]
    F -->|"what BrawlNet and the buttons would say"| P["Policy (fastsim/net.py)"]
    P -->|"move, fire, target, aim offset"| F
    F -->|"rollouts"| U["PPO (fastsim/train.py)"] -->|"weights"| P
    P -->|"checkpoint"| H["Exam in the real game (fastsim/host.py)"]
    P -->|"export"| B["The BSRL bot"]
```

- **Builds**: practice deals no star powers, gears, gadgets or hypercharges. The others get random damage, HP, speed and reload instead; Piper always has Snappy
  Sniping, the damage and healing gears, no gadget and no hypercharge (`fastsim.PIPER`), and so has the exported policy: carry the same in the game. The exam gives the others full builds.
- **Kits** come from the game's own tables (`fastsim/kits.py`): the numbers of every attack, super and gadget are read, not typed in.
- **The observation** is built by `fs_obs1` in `fastsim/fastsim.c` from what the camera and the bush rule show. The same
  function runs on a practice battle and on the real host's state, and the bot has a copy in numpy (`bsrl/brain/fast_obs.py`).
  All three must give the same numbers: `python -m fastsim.export --fixture` writes the rows the bot's
  `tests/test_brain_fast.py` replays, and the bot refuses a policy whose `spec.n_obs` is not its own.
- **The policy** picks a move (17), a fire class (none, attack, super, gadget, hypercharge), a target (an entity in view or one of
  16 directions) and a small aim offset. In training only, the value function also sees the truth about everyone.
- **The exam** plays the ladder's fixed battles in the real game: battle k has the same map, brawlers and seed for every player,
  so two policies, the game's own AI and the rule player are compared battle by battle (`ladder.py`).

`notes/ideas.md` lists the ideas of the Dec 29 plan: what is built, the switch, what it did here. `notes/brawlnet.md` says what she sees and what BrawlNet gets wrong, `notes/fastsim.md` why, how close the copy is to the real game and what has been measured.

The older observation `obs_v5` (a 25 x 25 tile grid of terrain classes, 39 entity rows, HUD numbers) stays for the rule player,
the planner and the host checks; no policy is trained on it. The trainer that did (`train_ppo` / `train_fast` and its tools) is not in
this tree: the last commit with it is `ce4ec20`.

## Train a policy

```bash
source env.sh
python -m fastsim                      # compiles fastsim.c, self-check, speed
bash launch_fast.sh measure            # the fastest settings for this PC (about 5 minutes, needs an NVIDIA card)
bash launch_fast.sh practice HOURS     # train for HOURS more; stop with Ctrl+C, call again to carry on
bash launch_fast.sh race               # which way of practicing makes her better: eleven ways from the same policy, 10 minutes each
bash launch_fast.sh race --set more --tough 1   # a second list of ways (tougher opponents, openings, trainer upgrades, styles, habits), scored against hard opponents too
bash launch_fast.sh size 120           # width 256 or 512? Each from nothing for 120 minutes, then the same battles for both: before a long run
bash launch_fast.sh judge              # scores finished race runs against easy, hard and her own opponents; trains nothing
bash launch_fast.sh exam_hard          # the exam against a better version of the game's AI
bash launch_fast.sh exam               # battles in the real game: the bot's delay, with moves tried out first, clean, place unknown
bash launch_fast.sh drawn              # the bot's whole code on the drawn game with BrawlNet (needs BRAWLNET=, BOT= beside this repo)
bash launch_fast.sh export             # the file the BSRL bot plays: $SIM_WORK/fast/policy_z_<run>.onnx
```

`--lat LO,HI` behind `practice`, `race`, `judge` or `exam` sets the bot's delay in game ticks (1 to 5 without it). After some live matches the bot's `dev/tools/match_card.py`
prints the flag with what they measured.

`DRY=1` prints a step's command and stops. A run writes `$SIM_WORK/fast/<run>/`: `log.jsonl`, `last.pt` and the snapshots.
`python -m fastsim.train --help` lists every flag.
`--styles .7` gives other players reward weights of their own, from careful to reckless, and lets the exam, the judge and an export set hers (`--style careful`). `--habits 1` lets her read
what each enemy did so far in the battle; the BSRL bot cannot play such a policy yet and refuses its file (`notes/ideas.md`). On an RTX card or on Windows without WSL: SETUP.md.

## What is here

| File | What it does |
|---|---|
| `fastsim/` | A fast copy of Solo Showdown for practice (`fastsim.c`: all shipped maps, breakable walls, statuses, summons, boxes, cubes, gas, the camera; `kits.py`: every brawler's attack, super and gadget read from the game's tables), the bot's delay and, when asked for, BrawlNet's recorded errors, a small policy (`net.py`), PPO (`train.py`), the fastest settings for a PC (`tune.py`), a check that its CUDA graphs compute what the plain code does (`graph_check.py`), her place on the map from the tiles in view (`locate.py`), and the policy in the real game on the ladder's battles (`host.py`; the same C code builds both observations); `tryout.py` plays a policy's proposed actions out in copies of the battle before one is taken; `race.py` trains the ways of practicing against each other, or network sizes from nothing (`--set size`); `judge.py` scores finished runs against easy opponents, the scripted ones at their best and nine players run by one policy (`--fields` also: with styles, with styles never practiced, one-sided strafers); `numbers.py` lets practice use the newest game's numbers while the exam stays on its build; `tape.py` writes exam battles down tick by tick (`fastsim.host --tape DIR`), `drift.py` lets fastsim go on from every second of them and ranks what comes out differently by brawler, `openings.py` searches a first box for every start of every map and lets her walk there, `copyai.py` learns a network from the game's own AI on them, an opponent for practice (`--foes`) and for the judge (`--fields copy`); `loadout.py` finds the gadget, star power, gears and maps she does best with; `export.py` writes the file the BSRL bot plays (`--bench`: what a file costs per decision), and `--mode link` lets the bot's own code take the exam (`botview.py`; `python -m fastsim.botview` lets it play battles of the fast copy instead, seconds each, and tests its surprise meter). Every such battle's row carries the report card that the bot also writes after a live match. The real host stays the judge (`parity.py` compares the two scene by scene). `launch_fast.sh` has the steps; why and results: `notes/fastsim.md` |
| `launch_fast.sh` | The steps from practice to the bot's file, one a call: `measure`, `practice HOURS`, `race`, `size MINUTES`, `judge`, `exam`, `exam_hard`, `drawn`, `loadout`, `export`; `DRY=1` prints one |
| `ladder.py` | Rating ladder: the same fixed battles for the native AI and the rule player, with 95 % intervals and paired differences; `fastsim/host.py` rates policies on the same battles and with the same table. Suites `field` (25 maps, nine random brawlers) and `hard` (field against stronger natives). `python -m ladder --players native,rules --suite field --episodes 300`, `--report DIR`, `--check` |
| `state_vision/`, `launch_vision.sh` | One network that reads three game frames and gives the state on the ground: objects with place, velocity, HP and radius, the tiles, my own HP and ammo; with `--signals 1` also what `labels.SIG` and `labels.OWN` name (thrown or straight, landing place, stuns, buttons, ...). `data.py` (rendered battles with the raw state), `labels.py` (repaired labels and signal labels from that raw state, no rendering), `net.py` (the network and its ONNX export, `--bench`), `train.py` (resumable), `pack.py` (block loader for data larger than the memory), `tune.py` (thresholds, comparison of runs), `score.py` (errors against the game's state, old and fair ruler), `tells.py` (is a super full, by the ring round the feet), `looks.py` (made-up map looks: `train.py --looks P` repaints ground, walls, bushes and water of that share of the samples; `--sheet` to look at), `review.py` (sheets of misses and false alarms to sort by eye). `launch_vision.sh labels\|speed\|runs\|full\|signals\|newbrawler\|looks [--dry]` runs the steps of the bot repo's `VISION_PLAN.md` on the PC. Self-checks: `python -m state_vision.{score,review,net,pack,tune,tells,looks}`, `state_vision.train --check`; `state_vision.labels` and `state_vision.data --check` need the game tables |
| `env_v5.py` | Randomised Showdown battles on top of nirkt's `MAEnv`: random map, brawlers, solo / duo (10 players) / trio (the real Trio Showdown: 12 players, 4 teams of 3, `notes/trio12.md`) teams, policy-controlled slots vs the native AI, team placement reward, behaviour-slider reward terms (per-slider normalisation from native-AI battles: `--native 1 --episodes F`, then `--norm F`), gadget loadouts (`with_gadgets`) and gadget readiness from the host (`Env.gadget` = self 3), hypercharge cards (`with_hyper`) and hypercharge readiness (`Env.hyper` = self 4); the reveal of a brawler attacking from a bush (the host's observation always has it) also in the Python visibility rules of intents, slider terms and aux labels (`Env.shot_reveal`, default off); `hero_table` (names and speeds of every brawler for `fastsim/export.py`), `policy_s` (the vector input the rule player reads). `python -m env_v5 --check` |
| `obs_v5.py` | The observation of the rule player, the planner and the host checks (its brawler stats and names are used everywhere): `self` (8; self 3 = gadget ready, v5.7; self 4 = hypercharge ready, v5.8), `ent` (39 x 38 entity slots; area effects with radius and harms / helps / slows me; enemy / teammate brawler and projectile-owner identity (brawler stats + known flag, per-battle identity noise); wall / water between me and each player; power cubes each player holds + known, v5.10, with per-battle read noise), `grid` (25 x 25 tile classes), `cond` (30: brawler stats, 12 slider weights, team size, cubes, players left), the intent block (11: kind one-hot, target offset, radius, time left; all zeros = free play); named slider presets (play-style modes: bush camper, aggressive, cube farmer, ...). Per-episode detector noise, latency and HUD masking. `python -m obs_v5` |
| `intent.py` | Intents (per-second goals: move to, avoid, hold, engage, farm, regroup, hide, super, check bush): kind specs and end rules, the block encoder, the intent-following reward (signed progress, capped per intent), the random-valid sampler. `env_v5.Env.intents` runs them in battles (`Env.intent_scale`, default 0 = off). `python -m intent` |
| `planner.py` | Rule planner: 17 priority rules (gas, rotate, low HP, super, thrower behind a wall, keep away from a short-range enemy, outclassed, fight / third party, endgame, regroup, engage, pin, check bush, farm, hide, explore, none) on what the policy sees, a cube-aware strength test for fights, wall-aware move targets, thresholds from the sliders, rules needing the enemy's brawler skip unknown ones; each pick has a readable reason. Its view of the observation, paths and self-check scenes are what `judgment/` builds on; `env_v5.Env.planner` runs its picks as intents (default off). `python -m planner` |
| `rule_player.py`, `judgment/` | Judgment rule player (the tuning plan's player, research/tuning-plan PLAN.md 4.2): plays a slot with the per-brawler judgment rules of bsrl `dev/docs/judgment` (`judgment/rules/*.py`, one module per rule file: the six shared topics and the 14 tuning brawlers so far, each rule with scene checks, rules it cannot play listed with a reason) over base behaviours close to the bsrl fallback player; rule priority P0 first, brawler rules before shared ones, a channel each for target / move / fire; every guessed number read through the plan's class knobs (`judgment/params.py`: knob files in JSON / TOML, per-value overrides); a census of which rule set what. `judgment/sync.py` refreshes its data files (`rules.csv`, `numbers.csv`, `values.csv`, `knobs.csv`) from a bsrl checkout. `python -m rule_player` (self-check), `--coverage`, `--battles N --brawler X` (player 0 on the rules vs the native AI); fixed battles: `python -m ladder --players native,rules` |
| `roles.py` | Super roles and bush play per brawler for the planner's role rules (#91 / #92): class defaults from characters.csv ClassArchetype and the super's BehaviorType, overrides for the researched brawlers (notes/super_research), the research numbers checked against the game tables. `python -m roles`; `--checklist` writes notes/super_research/CHECKLIST.md |
| `super_audit.py` | Per-brawler super audit: fires every brawler's super at a target and records what happened (works / partial / unverified / no effect / not fired / crash); checklist in issue #6; `--hyper` audits the hypercharged supers (hypercharge first, expects the hypercharged super's own effects). `python -m super_audit [--n 2] [--only A,B] [--hyper]`, `--check` |
| `status_label_check.py` | One-boot check of the status fields of the response (`st_flags`, `st_speed`, `st_shield`, `st_left`): stuns, slows, silences, speed-ups and shields against walks, shots and refused supers. `python -m status_label_check`, `--check` |
| `check_scene.py` | What the one-boot brawler check scripts (`charge_check`, `bolt_check`, `ash_check`, `chester_check`, `clancy_check`, `rail_check`, `meeple_check`, `berry_check`, `doug_check`, `fury_check`, `glowy_check`, `gigi_check`, `damian_check`, `draco_check`, `gray_check`, `surge_check`, `nani_check`, `live_numbers_check`, `pearl_check`, `jae_yong_check`, `nori_check`, `pierce_check`, `sp1_check`, `sp2_check`, `sp3_check`, `sp4_check`, `sp5_check`, `sp6_check`) share: host boot, battle reset, the `Scene` runner (step, place, cast, teleport, fill super), lane pick, aim and action helpers, the command line and the scene report. `python -m check_scene` |
| `charge_check.py` | One-boot check of the charge supers' extras that `super_audit` cannot see: Bull's lane and El Primo's landing break a destructible wall, Damian's arena knocks an enemy at its edge back in, Berry's paint damages an enemy and heals Berry, Meg's mech ejects her and her super rebuilds it, R-T's split (faster walk, Eat Static from head and legs, the rejoin heal, water walking, the head dying with the legs: one kill, no super charge from the head; in a second battle the legs in the storm). `python -m charge_check`, `--check` |
| `nani_check.py` | One-boot check of Nani's Peep (hyper.c `on_travel`'s guided steer, env.c `env_steer_dir`): with no joystick he flies straight; the joystick turns him to its direction (from SteerIgnoreTicks, at most SteerStrength degrees a tick) while Nani stands, and walks her again once he is gone; a steered Peep hits an enemy off the straight line that a straight one misses; a shell hurts her as much while he flies, and with Tempered Steel (starfx.c) Value1 % less. `python -m nani_check`, `--check` |
| `live_numbers.py` | The balance changes official patch notes made after the game build (issue #113 part 3): 48 table cells (brawler, table, row, column, build value, live value, date) and one host number (Rico's Robo Retreat in `starfx.c`), plus the changes not done and why. Off by default; `NB_LIVE_NUMBERS=1` has the host serve libg those cells (`android_shim.c` `ln_open`, through `engine/native/loader/live_numbers_gen.h`, written by `python -m live_numbers --gen`) and `nbpc.diversity` give the Python readers the same values; the observation's brawler identity keeps the build's. `python -m live_numbers` (every build value is the current table's: a newer game build shows the moot rows), `--list` |
| `live_numbers_check.py` | Two-boot check of the `live_numbers` switch, the same battle off then on: Shade / Starr Nova / Melodie / Nori max HP, Bo's arrow damage, Clancy's reload, 8-Bit's super charge (on / off = 80 / 99) and Griff's Coin Shower cooldown (60 ticks longer on). `python -m live_numbers_check`, `--check` |
| `sp1_check.py` | One-boot check of eight star powers `starfx.c` re-implements and Amber's bush burn (`superfix_status.c` `oil_ignite`), each carrier against a control of the same brawler: Carl's Protective Pirouette, Bibi's Batting Stance and Home Run (full bar), Bea's Honeycomb (charged), Belle's Positive Feedback (after a hit), Crow's Extra Toxic (his victims' damage), Byron's Malaise (his super's victims' regen), Colt's Magnum Special (a farther target); lit oil leaves fewer bush tiles. `NB_STAR_FX=0`: the control's numbers. `python -m sp1_check`, `--check` |
| `sp5_check.py` | One-boot check of five star powers `starfx.c` re-implements (round sp5): Rosa's Thorny Gloves (+V1 % punches during her super), Mr. P's Handle With Care (every V1 ms the next explosion +V2 %), R-T's Recording (head and legs -V1 % while split), Ollie's Kick, Push (+20 % speed by a wall, env.c `env_wall_near`) and Renegade (a decaying V1 shield after his dash), each against the same brawler without the card; `--check` the judging |
| `sp6_check.py` | One-boot check of seven brawlers' star powers and Stu's dash (`starfx.c`, env.c `native_charge_start`, superfix.c `superfix_storm_area`): Stu's Gaso-Heal heals 8 % of his max HP at his dash, his dash knocks no one back, Sprout's Photosynthesis takes 30 % off a hit in a bush and 3 s after, a Shelly cursed by Willow with Love Is Blind reloads 30 % slower, Shade's Spooky Speedster makes him 15 % faster after a dead-centre hit, a Shelly hit by Ziggy's storm with Thunderstruck walks 20 % slower; probes (not judged) of Sam's recall and Starr Nova's transformed attacks. `python -m sp6_check`, `--check` |
| `rail_check.py` | One-boot check of Chuck's super (env.c `rail_dash`): with no post in sight it throws a post; with his post in sight it dashes him to the post, damaging an enemy on the rail, and spends the super; a post beyond the dash's range gets a new throw; a super that is not full does neither. `python -m rail_check`, `--check` |
| `meeple_check.py` | One-boot check of Meeple's super zone (its wall pierce is libg's; Rule Bending superfix_status.c `cheat_zone`, Do Not Pass Go starfx.c `starfx_pierce_bonus`): with no zone a wall stops her shot at an enemy behind it; in her zone her shot and her teammate's go through the wall, an enemy's shot from inside it does not, and after 10 s the wall stops her again; Do Not Pass Go adds its 600 only through a wall; Rule Bending makes allies in the zone reload 20 % faster. `python -m meeple_check` (`--check`: no host) |
| `nori_check.py` | One-boot check of Nori's Fishing Fury (superfix_moves.c `nori_*`): a tap slashes and never casts; the held attack (NbeAction.fire 5, the charge share) casts his rod 800 .. 2400 u and pulls him through the brawler it hooks (720 x2 to it, nothing to a teammate on the way), a short charge falls short, at a wall he is pulled to it and at full charge jumps over it; his super's jump hits nothing on its path and the burst hits at the landing. `python -m nori_check`, `--check` |
| `pierce_check.py` | One-boot check of Pierce's clip and shells (`superfix_status.c` `pierce_ammo` / `superfix_pierce_shell`, `superfix_items.c`'s pick-up): a hit drops one shell near him; his shell gives one ammo and an auto shot that hits the nearest enemy (not a nearer teammate) and drops no shell; the clip's last ammo is BulletstormWeaponLastShot (3000 at power 11); an empty clip reloads in full 60 ticks later; a shell picked up on the last shot takes him back to the plain shot. `python -m pierce_check`, `--check` |
| `sp3_check.py` | One-boot check of the star powers sp3 added (`starfx.c`; env.c's damage root for Protect and Counter Crush, `env_area_tick` for Kaze's storm), each carrier against a control of the same brawler: Kenji's Nigiri Nemesis (60 % off the first hit after 5 s untouched), Hank's Take Cover (20 % less with a wall beside him, nothing in the open), Jacky's Counter Crush (30 % of her loss to every enemy within 4 tiles, not her teammate), Larry's Protect (30 % of a hit to Lawrie) and Assist (0.3 bar a Lawrie attack), Leon's Smoke Trails (1.3 x walk while invisible) and Invisiheal (20 % of max hp a second invisible), Kaze's Fan Storm card (34 % of an enemy's ammo). `NB_STAR_FX=0` shows the state before. `python -m sp3_check` (`--check`: no host) |
| `sp4_check.py` | One-boot check of six star powers (`starfx.c`): Lola's Improvise (+30 % from her last round), Meg's Force Field (40 % less damage for 100 ticks after the eject) and Heavy Metal (the mech's super heals 1200 per enemy hit), Mandy's Hard Candy (50 % less while Focused), Lily's Vigilance (+15 % speed with an enemy within 1800 u), Lou's Hypothermia (a frozen brawler deals up to 50 % less); Lily's two gadgets still not usable. `python -m sp4_check` |
| `chester_check.py` | One-boot check of Chester (superfix_cc.c `jester_*`): his bells come 1, 2, 3, 4 per shot; his super is a new random candy each charge, never the same twice in a row, all five come; Candy Popper breaks a wall and knocks back, Jawbreaker stuns, Salmiakki poisons, Pop Rocks damages and slows around him, Strong Mint heals him. `python -m chester_check`, `--check` |
| `damian_check.py` | One-boot check of Damian's Mosh Pit (env.c's EdgeCrossing zone): the leap's landing deals nothing; a teammate at the edge is untouched; an enemy inside at a speaker is bounced back in and takes the bounce damage (Brawler_Gladiator Values[2]), again at another speaker; the speaker that bounced it is broken and lets it walk out; an enemy outside is bounced away unhurt, then walks in at the broken speaker. `python -m damian_check`, `--check` |
| `ash_check.py` | One-boot check of Ash's Rage (superfix_status.c `superfix_rage_*`): no Rage, his wave deals its table damage and he walks at his base; his hits climb it to 1.5x then 2x and he walks faster at full Rage; it empties out of combat; damage he takes and his rats' blasts fill it too. `python -m ash_check`, `--check` |
| `clancy_check.py` | One-boot check of Clancy's token stages (superfix_cc.c `crab_*`) and star powers (starfx.c): one bullet and a short super at the start; misses give no tokens; after 6 hits two bullets of CrabWeapon2 damage and a longer super, after 21 four (two diagonal) and a CrabUlti3 super; a new battle starts at stage 1; the super's point-blank falloff; super hits give tokens; Recon's 2 start tokens; Pumping Up's full ammo on a takedown (none without it). `python -m clancy_check`, `--check` |
| `doug_check.py` | One-boot check of Doug (env.c `life_mark` / `area_heal`, hyper.c's steer): his ring heals a hurt teammate by half its damage and the heal charges his super, it hurts an enemy once, Berry's impact heals her teammate, his hot dog homes to a teammate past an enemy and that teammate killed inside the 40-tick window comes back 20 ticks later where it fell at full HP, none for an enemy or after the window. `python -m doug_check`, `--check` (no host) |
| `draco_check.py` | One-boot check of Draco with the table numbers (env.c `my_charge`, `proj_pct`; superfix_status.c / superfix_cc.c MountUp): a hit he takes charges his super from 2.4x max HP (ChargeUltiFromDamage 240); his lance deals its Damage near and 2x at its tip only; mounted he takes 20 % less; a flame volley deals 4 x its Damage; he dismounts 10.5 s after the cast and a recast restarts that time. `python -m draco_check`, `--check` |
| `gigi_check.py` | One-boot check of Gigi's Shadow Puppet (superfix_moves.c `blink_start` / `blink_tick`): her blink deals no damage on arrival, her recast inside the 3 s window takes her back and hits an enemy at the spot she leaves once (not a teammate there, not an enemy at the start) and spends the super, a recast after the window does nothing (super spent), hypercharged she hits on arrival and on return, she walks faster while spinning, and with A Helping Hand (starfx.c) her blink heals her 2400; the trait's super charge from passing shots is measured, not judged (open). `python -m gigi_check`, `--check` (no host) |
| `glowy_check.py` | One-boot check of Glowy's glowbeam tethers (`superfix_status.c` `mender_tick`, `superfix_mender_hit`): his beam hits an enemy and tethers it, which then takes 220 every 4 ticks; out of range briefly the tether holds, out of range or out of sight (a wall) for longer than 30 ticks it breaks; on a hurt teammate the beam deals nothing and the tether heals 180 every 4 ticks, charging his super. `python -m glowy_check`, `--check` |
| `pearl_check.py` | One-boot check of Pearl's Heat (`superfix_status.c` `superfix_heat_*`, `starfx.c`): a full bar makes her cookies and her super deal x1.75 (libg's percent, UniquePropertyValue2 75), each cookie spends 380 (CookerProjectile), the bar refills 50 a tick, her super empties it (Heat Retention keeps 50 %), Heat Shield takes 20 % off a hit over 80 % Heat. `python -m pearl_check` |
| `jae_yong_check.py` | One-boot check of Jae-Yong's Work / Party modes (`superfix_cc.c` `jae_*`, `superfix_status.c` `superfix_proj_trail`): he starts in Work mode (speed shot, 1500); his first super heals a hurt teammate by 1500 and swaps him to Party mode (heal shot, 1700) without a refill; a Party shot heals a teammate it pierces by 1300; his second super heals nobody, speeds him up (+30 %) and swaps him back; a Work shot's slipstream speeds him up (+20 %). `python -m jae_yong_check`, `--check` (no host) |
| `gray_check.py` | One-boot check of Gray's Dimensional Doors (superfix_moves.c `portal_tick`): his cast moves him to the far door at once and not his teammate at his feet; a teammate first goes through 5 s after the cast; a door stays on 1 s after a pass (Gray goes at once), then cools down 3 s and needs 1 s standing; an enemy standing on a door turns it on and is not moved; with New Perspective (starfx.c) the cast and a teammate's pass heal 20 % of max hp. `python -m gray_check`, `--check` (no host) |
| `surge_check.py` | One-boot check of Surge's stage ladder and splits (`superfix_status.c` `surge_tick` / `superfix_surge_*`, `spawnfix.c`'s chain): stage 0 walks 680, his shot misses 8 tiles out and does not split at its range end; a hit splits into 2 half-damage shots at right angles; each super raises a stage: 1 walks 820, 2 reaches 8.67 tiles, 3 splits into 6; knocked out, he is back at stage 0. `python -m surge_check`, `--check` |
| `v70_port.py` | Cosmo (`Attractor`), Vince (`Stacker`), Thunder Frogs (`FrogWizard`), Rey (`Tracker`) and Ruby (`CardDealer`), the brawlers newer than this build (issue #31): appends their v70 rows (BSRL's `dev/docs/game_data/game_csvs.csv`, or a v70 `csv_logic` folder), mapped to this build's columns, to the host's tables (`$NBHOST_APK/assets`; the 68 tables kept as `*.v68`), with stand-in skins and their display names; v70's words in number columns (AttackPattern, ChargeType, ...) mapped to 68's numbers through the rows both builds have; what libg 68 has no code for is listed and done by `engine/native/loader/newbrawl.c` (Cosmo, Vince) and `newbrawl_nov.c` (the other three). A row already there is skipped, so it can run on tables that hold an earlier port. Once run, they join `env_v5.heroes()` (the observation's shape does not change). Off until run. `python -m v70_port SRC [--dry]`, `--undo`, `--check` |
| `newbrawl_check.py` | One-boot check of Cosmo and Vince (newbrawl.c; needs `v70_port`): Cosmo's 3 orbiters hit harder far than near, his magnet makes a teammate's off-aim shot home onto the marked enemy; Vince's caterpillars spawn near him, his shot, super (400 + 20 per moth) and the super's mark (+50 % main attack), a caterpillar he walks over becomes a moth, at 5 moths his super fires 3. `python -m newbrawl_check`, `--check` (no host) |
| `newbrawl_check2.py` | One-boot check of Thunder Frogs, Rey and Ruby (newbrawl_nov.c; needs `v70_port`): a frog hurts where it lands, the second frog closes the triangle (sides 1500, inside 1050, x2) and the ammo comes back; Rey's shot grows with the aim's mark (900 -> 1800), his super channels 3 s then fires a full-mark shot, a second press fires at once; Ruby's two cards hurt both where they cross (+400) and one beside the lane, her zone takes 15 % of max HP and grounds a charge; his shot heals her, walking together speeds both 10 %. `python -m newbrawl_check2`, `--check` (no host) |
| `newbrawl_kit_check.py` | One-boot check of Cosmo's and Vince's star powers, gadgets and hypercharges (newbrawl.c; needs `v70_port`), three battles: Precession turns the orbit 25 % faster, Come to Papa brings caterpillars to a still Vince, Planetary Pushback pushes, Hot Coffee takes the caterpillar it lands on and hurts, Ammo Attractor gives 2 ammo on a super hit, Bug Bandage heals 1200 a caterpillar, Metamothosis gives 2 moths a caterpillar, Telescope Trap stops a dash inside it, Cosmic Capture roots, Bug Swarm releases 6 hypercharged caterpillars at max-power damage. `python -m newbrawl_kit_check`, `--check` (no host) |
| `fury_check.py` | One-boot check of Ziggy's Fantastical Storm (superfix.c `storm_tick`, env.c's root): no hit when the storm starts, then 1400 (700 x2 power level) once a second while a Bull is inside its 1500 radius and no other loss; it moves 500 u/s over the Bull and 1000 u/s past it; it ends at max range (4000 u) and its area with it. `python -m fury_check --check` |
| `bolt_check.py` | One-boot check of Bolt's speed ramp (driving straight reaches top speed, a stop loses it), his ram (more damage at top speed than right after a start) and his vent (double damage), the super's speed from a standstill, all host code (`superfix_status.c` `rock_tick`), and a measurement of his trait's super charge while moving. `python -m bolt_check`, `--check` |
| `berry_check.py` | One-boot check of Berry's ice cream (env.c `env_area_tick` and the HotAndDot zones): her attack's puddle hurts an enemy once a second after the impact and charges her super as the attack does, is over after its 6 s, heals a hurt teammate once a second without hurting it; her super's trail hurts at most once a second and does not charge her super. `python -m berry_check`, `--check` |
| `status_check.py` | One-boot check of status effects and movement (issue #19): walk speeds against the table, Max's super speeds him up, Spike's super slows its target, Frank's super stuns its target (no move, no attack, then free again), Draco's mount speeds him up and swaps his weapon, Leon's super hides him from a far enemy's observation (obs v5.9); in a second battle Ollie's super taunts and Glowy's fears their target, Starr Nova's super heals her by its damage and her hypercharged super speeds up her reload, Sandy's sandstorm hides her; in a third battle (hypercharged, teams of two) Max's drink charges a teammate's super, Edgar's hypercharged super speeds up his reload and super charge, Darryl's hypercharged roll shoots, Pam's turret heals 14 % of her max hp a second (#22) and her hypercharged turret heals, Angelo's super poisons his arrows; in a fourth Fang's sweep stuns only in line of sight, Meeple's RageQuit stuns and Damian's wall gadget builds walls; in a ninth (#113) Kit's super stuns an enemy and heals a teammate he rides; in a tenth Wendy's dome moves 75 % of a hit on her or a teammate inside it onto her generator. `python -m status_check`, `--check`, `--battles 3,4` |
| `behavior_spec.py`, `behavior_check.py` | Expected behaviour of every playable brawler's attack and super (issue #96, from the research in `notes/super_research/`): `behavior_spec.SPEC` holds one row per behaviour (damage, move, push, pull, heal, summon, area, stun, slow, change), the attack kind against the observation, the behaviours no scene can see, and `XFAIL` with why the sim fails a row today; `behavior_check` judges every row on super_audit / status_check scenes (pass, fail, xfail, XPASS, error, skip), so a sim or bot change shows which behaviours it fixed or broke. `python -m behavior_check [--only A,B] [--rounds attack,super,status] [--reuse]`, `--check`; `python -m behavior_spec` |
| `gadget_check.py` | One-boot check of gadget activation: the loadout reaches the host, each implemented kind's effect, uses and cooldown spent, fire 3 while not ready spends nothing, `Env.gadget` agrees with the host. `python -m gadget_check`, `--check` |
| `star_audit.py` | Star power probe (issue #20): one boot, native-AI battles where every player carries a star power card, the host counting which card types libg looks up and which card answered each hit (`star.c`, `NB_STAR_PROBE=1`), plus a static scan of libg's lookup call sites; classes per card and `LIVE` (the cards found read, what `env_v5.with_star_powers` hands out). Results in `notes/issue20.md`. `python -m star_audit [--rounds 3] [--cards A,B]`, `--check` |
| `desc_audit.py` | Offline description audit (issue #55): one row per gadget / star power card, the game's own text against what the host implements, flags effect / aim / range / count / number, with the numbers the text shows filled in, also for the star powers the host runs itself (`star_check.LIVE`: effect / number against starfx.c's model); writes `notes/desc_audit.md`. `python -m desc_audit`, `--check`, `--live DIR` (the numbers against the live gadget audits) |
| `desc_values.py` | The numbers the game's card descriptions show (issue #55 step 2), from the game data: `<!path>` placeholders (component and trait paths too), libg's `<VALUEn>` codes for gadgets and the star powers' `<VALUEn>` by card Type (`notes/desc_values.md`). `python -m desc_values`, `--check` |
| `star_check.py` | One-boot check of the star power cards the host re-implements or libg attaches itself (issue #47): the loadout reaches the host, then per card a small scripted battle with a carrier and a control of the same brawler (damage taken, damage dealt, reload, periodic heal, heal and damage after a kill, speed below an hp line, trait speed and super at spawn), each effect against the card's own Value columns; `LIVE` = what `env_v5.with_star_powers` hands out besides `star_audit.LIVE`; fails (also `--check`) on a `LIVE` card desc_audit flags. `python -m star_check [--only A,B]`, `--check` |
| `sp2_check.py` | One-boot check of ten star powers `starfx.c` re-implements for Darryl, El Primo, Emz, Fang, Gale and Grom (sp2), each carrier against a control of the same brawler on `star_check`'s runs: Steel Hoops (a shot after the roll), Rolling Reload (ammo after the super), El Fuego (the burn after the super's hit), Meteor Rush (walk after the super), Bad Karma (hits of one spray), Fresh Kicks (super back after a super kill), Divine Soles (the first hit), Freezing Snow (the hit target's walk), Foot Patrol (walk with the super full), X-Factor (a far shrapnel hit). `python -m sp2_check`, `--off` (NB_STAR_FX=0: no change wanted), `--check` |
| `hyper_check.py` | One-boot check of hypercharge: the card reaches the host, charging from hits, fire 4 activates only at a full charge with the card, +speed / +damage / shield while active, the end after 5 s and normal speed after it, a hypercharged super deals at least the normal super's damage, `Env.hyper` agrees with the host. `python -m hyper_check [--brawler Piper]`, `--check` |
| `gear_check.py` | One-boot check of gears (issue #51): per gear in `LIVE` a carrier and a control of the same brawler (damage below 50 % hp, the 900 shield, regen, bush speed, reload, super charge, gadget cooldown); `LIVE` = what `env_v5.with_gears` hands out. `python -m gear_check`, `--check` |
| `live_check.py` | One-boot check of the host round: team reward, area effects (radius, kind), teammate respawn, HUD mask, live map tiles, cubes lost at a knock-out. `python -m live_check --n 2 --minutes 8`, `--check` |
| `showdown_check.py` | Showdown rules (issue #21), played by the native AI in solo / duo / trio (10 / 10 / 12 players; `--trio` plays only the 12-player trio): the battle ends when one team is left, death cube drops, spawn protection after a respawn, the storm's ramp and gas heal cut, and with `--mods 3,5` meteors and healing mushrooms. `--check` without the host. |
| `hud_ui.npy` | Measured share of each tile hidden by the game HUD (used by the noisy observation). |
| `env.sh` | Environment variables for the host, nirkt's packages and the work folder. |
| `setup.sh` | One-command setup: host build, venv, game files (SETUP.md). Rebuilds the host when its sources changed. |
| `update.sh` | Updates a checkout to the latest `main` (fast-forward, or a merge into your branch), then reruns `setup.sh`; `--check` runs the self-checks. |
| `engine/` | nirkt's battle host and environment as one tree: `native/` (host sources, qemu patches), `py/` (`nbpc`, `models4.py`), `train/`, nirkt's vision-label tools; this project's changes applied. What came from where: `engine/NOTICE.md`. |
| `engine/patches/` | Record of this project's changes to nirkt's host and camera rules (in the order of `engine/patches/series`: `training_round`, `fair_view`, `live_state`, `gadgets`, `gadgets_dash_heal`, `charge`, `hypercharge`, `hypercharged_supers`, `supers`, `status_movement`, `showdown`, `obs_invisibility`, `area_gadgets`, `star_probe`, `showdown_leftovers`, `gadgets_batch2`, `hyper_supers_fix`, `star_card_hits`, `trio_respawn_gas`, `broken_supers`, `guessed_numbers`, `status_leftovers`, `meg_mech`, `split_and_paint`, `status_final`, `heal_scale`, `gears`, `repeat_spin_off`, `hyper_piper_bombs`, `hyper_supers_all`, `desc_audit`, `gadget_damage`, `repeat_spin_rebuild`, `hyper_desc_match`, `split_extras`, `hyper_unmodelled`, `gadgets_batch3`, `no_trains`, `bolt_overdrive`, `facing_sync`, `repeat_masked`, `star_powers2`, `masked_seven`, `summons_dashes`, `bot_level`, `botfx`, `trio12`, `trio12_players`, `star_snappy`, `summon_spawn_hit`, `bolt_ramp_ram`, `kit_super`, `bonnie_launch`, `colette_dash`, `wendy_dome`, `chuck_rail`, `berry_super`, `chester_super`, `damian_super`, `ash_super`, `clancy_super`, `draco_super`; already applied in `engine/`; `engine/patches/check_chain.sh` replays them). |
| `notes/` | Working notes from the sessions behind each host change (libg offsets, measurements, guesses); index and dates in `notes/README.md`; `notes/pro_strategies.md`: community Showdown habits and what each means for the observation / reward. |

## Vision models

The bot sees through one network, BrawlNet, from **[showdown-vision](https://github.com/mlgdoggynoob/showdown-vision)**: three
game frames in, the state on the ground out. `state_vision/` here renders battles, labels them and trains and scores such
a network. The older detector and segmentation models are releases of the same repository (`v6`).

## Requirements

- Linux or WSL2 (developed on Ubuntu 24.04), Python 3.11+, PyTorch (CUDA or ROCm for real runs; CPU is fine for the
  self-checks). An RTX 50 card (Blackwell) needs a torch build for CUDA 12.8 or newer: SETUP.md "An NVIDIA RTX PC".
- The game build the host is made for. `setup.sh` downloads it once from nirkt's copy (or takes `APK=/path/to.apk`)
  and checks it against nirkt's checksum.

## Setup

```bash
git clone https://github.com/mlgdoggynoob/bsrl-sim && cd bsrl-sim
./setup.sh                  # or APK=/path/to/nb_68.279_release_7c5c5152.apk ./setup.sh
source env.sh
```

What `setup.sh` does, the pinned versions and troubleshooting: **[SETUP.md](SETUP.md)**.

### Updating

```bash
./update.sh                 # pull the latest main, rebuild what changed
./update.sh --check         # the same, then the self-checks below
```

On `main` it fast-forwards to `origin/main`. On another branch it merges `origin/main` into that branch, and on a
conflict it undoes the merge and stops. It stops before changing anything if tracked files have uncommitted changes. Then it
reruns `setup.sh --no-apt` (`--apt` to include system packages), which rebuilds the host when `engine/native/loader`
changed and installs new Python requirements; the game files and qemu are kept. It lists the new commits and says when
`fastsim.c` changed (its observation may have: run the bot's `tests/test_brain_fast.py`, then export the policy again).
Before `update.sh` existed: `git pull` once, then `./update.sh`.

Self-checks (no battle is booted; most read the game's data tables, so they need the game files; `fastsim.export` needs
`onnx` and `onnxruntime`). `./update.sh --check` runs all of them:

```bash
python -m fastsim && python -m fastsim.export --check && python -m fastsim.host --check && python -m fastsim.locate && python -m fastsim.graph_check && python -m fastsim.tryout && python -m fastsim.race --check && python -m fastsim.judge --check && python -m fastsim.numbers --check && python -m fastsim.loadout --check && python -m fastsim.tape --check && python -m fastsim.drift --check && python -m fastsim.copyai --check && python -m fastsim.openings && python -m ladder --check
python -m obs_v5 && python -m intent && python -m planner && python -m rule_player && python -m judgment.params && python -m roles && python -m env_v5 --check
python -m state_vision.score && python -m state_vision.review && python -m state_vision.labels && python -m state_vision.net && python -m state_vision.pack && python -m state_vision.tune && python -m state_vision.tells && python -m state_vision.looks && python -m state_vision.train --check && python -m state_vision.data --check
python -m check_scene && python -m gadget_check --check && python -m hyper_check --check && python -m charge_check --check && python -m bolt_check --check && python -m rail_check --check && python -m meeple_check --check && python -m nani_check --check && python -m live_numbers && python -m live_numbers_check --check && python -m sp1_check --check && python -m sp2_check --check && python -m sp3_check --check && python -m sp4_check --check && python -m sp5_check --check && python -m sp6_check --check && python -m nori_check --check && python -m pierce_check --check && python -m berry_check --check && python -m chester_check --check && python -m damian_check --check && python -m ash_check --check && python -m clancy_check --check && python -m doug_check --check && python -m draco_check --check && python -m gigi_check --check && python -m glowy_check --check && python -m pearl_check --check && python -m gray_check --check && python -m surge_check --check && python -m jae_yong_check --check && python -m fury_check --check && python -m gear_check --check && python -m newbrawl_check --check && python -m newbrawl_kit_check --check && python -m newbrawl_check2 --check && python -m v70_port --check
python -m showdown_check --check && python -m live_check --check && python -m status_check --check && python -m status_label_check --check && python -m super_audit --check && python -m behavior_spec && python -m behavior_check --check
python -m star_audit --check && python -m star_check --check && python -m desc_audit --check && python -m desc_values --check
```

`.github/workflows/windows.yml` builds `fastsim.c` and the bot's try-out library on Windows and runs the self-checks that work on a fresh clone (no game files, no
graphics card), on every pull request and by hand.

Live checks (boot the host; each boot takes about 60-90 s):

```bash
python -m live_check --n 2 --minutes 8
python -m gadget_check                              # which gadget kinds the built host activates
python -m hyper_check                               # hypercharge activation, buffs, their end, hypercharged super damage
python -m charge_check                              # charge supers: walls, Damian's arena edge, Berry's paint, Meg's eject, R-T's split
python -m rail_check                                # Chuck's super: post throw, dash to a post in sight
python -m meeple_check                              # Meeple's super zone: team shots pass walls, Do Not Pass Go, Rule Bending
python -m nani_check                                # Nani: Peep straight / steered by the joystick, she stands, steered hit, Tempered Steel
python -m live_numbers_check                        # the live_numbers switch: off = the build's numbers, on = the patch notes' (two boots)
python -m sp1_check                                 # Carl, Bibi x 2, Bea, Belle, Crow, Byron, Colt star powers; Amber's lit oil burns bushes
python -m sp5_check                                 # Thorny Gloves, Handle With Care, Recording, Kick, Push, Renegade (star powers)
python -m sp6_check                                 # Gaso-Heal, Stu's dash (no push), Photosynthesis, Love Is Blind, Spooky Speedster, Thunderstruck
python -m nori_check                                # Nori: tap slash, held rod cast pulls through a brawler / to a wall, full-charge wall jump, super path
python -m pierce_check                              # Pierce: hit drops a shell, shell ammo + auto shot, last shot, empty-clip reload
python -m sp2_check                                 # star powers of Darryl, El Primo, Emz, Fang, Gale, Grom (starfx.c sp2); --off: none with NB_STAR_FX=0
python -m sp3_check                                 # star powers: Nigiri Nemesis, Take Cover, Counter Crush, Protect, Assist, Smoke Trails, Invisiheal, Fan Storm ammo
python -m sp4_check                                 # Improvise, Force Field, Heavy Metal, Hard Candy, Vigilance, Hypothermia; Lily's gadgets off
python -m chester_check                             # Chester: bells 1-2-3-4, the super roll and each candy's effect
python -m damian_check                              # Damian's Mosh Pit: speaker bounce damage, a speaker breaks after a bounce
python -m ash_check                                 # Ash's Rage: wave 1x / 1.5x / 2x, speed, decay, from damage taken and rats
python -m clancy_check                              # Clancy: token stages 1-2-3, super falloff, Recon and Pumping Up
python -m doug_check                                # Doug: ring heal (+ super charge), Berry's impact heal, hot dog homing and revive
python -m draco_check                               # Draco: charge from damage taken, lance tip, mounted shield, flames, mount time
python -m gigi_check                                # Gigi: no hit on arrival, return hits where she leaves, 3 s window, hypercharge, spin speed, blink heal
python -m glowy_check                               # Glowy: beam hit, enemy tether damage, ally tether heal (+ charge), break by range / wall
python -m pearl_check                               # Pearl: Heat x1.75 on cookies and super, cookies spend it, super empties it, Heat Retention, Heat Shield
python -m gray_check                                # Gray: cast moves him to the far door, door delays / cooldown, enemy turns a door on, New Perspective
python -m surge_check                               # Surge: stage speed / range / 6 splits, splits only on a hit, stages lost when knocked out
python -m jae_yong_check                            # Jae-Yong: Work / Party swap on each super, heal shot, heal and speed bursts, slipstream
python -m newbrawl_check                            # Cosmo and Vince (after python -m v70_port): orbit, magnet homing, caterpillars, moths, super stages
python -m newbrawl_kit_check                        # Cosmo / Vince star powers, gadgets, hypercharges (after python -m v70_port)
python -m newbrawl_check2                           # Thunder Frogs, Rey, Ruby (after python -m v70_port): triangle, marks, channel, cards, zone, partners
python -m fury_check                                # Ziggy: storm hits once a second (none at the start), slows over an enemy, ends with its projectile
python -m bolt_check                                # Bolt: speed ramp, stop, ram by speed, vent, super speed, trait charge (measured)
python -m berry_check                               # Berry: attack puddle damage / heal / super charge, trail once a second
python -m status_check                              # speed boosts, slows, stuns, Draco's mount, Leon unseen, taunt, fear, lifesteal, reload, smoke, hypercharge areas, LoS stun
python -m behavior_check                            # every brawler's expected attack / super behaviours (behavior_spec), xfail where the sim lacks one
python -m showdown_check                            # team end, death cube drops, respawn protection, storm
python -m star_audit                                # which star power cards libg still reads in battle
python -m star_check                                # the star power cards the host re-implements (starfx.c): each effect against the card's Values
python -m gear_check                                # each gear in gear_check.LIVE against a control without it
python -m fastsim.parity                            # the same scenes in the real game and in fastsim, side by side
python -m env_v5 --n 4 --minutes 2 --agents 10      # random-action benchmark
```

## Notes

- Comments cite numbered entries of the project's private decision log (`HISTORY N`). They explain why a value is
  what it is; the log itself is not published.
- Fire codes of the host: none / attack / super / gadget / hypercharge. A gadget fires only when the host activates its kind (`gadget.c`: dashes, heals, areas, the gadget's own skill shot, items, R-T's super charge, Piper's Auto Aimer and the other repeat / spin volleys, rebuilt from the game data in `repeat_spin_rebuild.patch` (Darryl, Fang, Bea and Amber since `repeat_masked.patch`), Max's rewind and the skill shots that throw a summon or an item (Bo, Leon, Starr Nova, Spike, Damian; `masked_seven.patch`), the next-attack modifiers, Buzz's buoy, the self statuses and shields, Draco's last stand, Sandy's sleep, Tara's / Buzz's vision (`gadgets_batch3.patch`), the summons (Penny, Bea, Grom, Janet, Stu, Tara, Charlie, Ruffs, Leon's clone, Rico's container) and the Charge-skill gadgets (Wendy, Glowy, Bolt, Brock, Max, Shelly, Angelo; `summons_dashes.patch`); 117 of the 213 gadgets) and a use is left (`env_v5.gadget_ready`). The hypercharge
  fires only when the brawler has its card, the charge is full and it is not active (`hyper.c`, `env_v5.hyper_ready`); active,
  it gives the brawler's speed, damage and shield buffs for 5 s, and its skills are the hypercharged ones: the game's own
  skill code runs the tables' `Overcharged*` columns (the client build's "is hypercharged" check always said no), and the
  seven brawlers with a separate hypercharged super (`characters.csv` `OverchargedUltimateSkill`: Chester, Mandy,
  Larry & Lawrie, Ollie, Trunk, Mina, Meg's mech) cast that one. `env_v5.with_gadgets` and `with_hyper` hand the cards out.
- Gears (issue #51): `env_v5.with_gears` gives every player two gears its brawler may carry (the seven `gear_check`
  confirmed: speed in bushes, health regen, damage below 50 % hp, the 900 shield, reload, super charge, gadget cooldown).
  `python -m gear_check` asserts each gear's effect in one battle, `--check` without the host; the gear list and what libg still reads: `notes/issue51.md`.
- Star powers (issues #20, #47): `env_v5.with_star_powers` gives every player one star power card of its brawler
  from the cards this build really runs: 15 that libg still reads (`star_audit.LIVE`), 11 more
  that `star_check` confirmed (8 re-implemented in the host, `starfx.c`: damage taken -20 % / -30 % below 30 % hp / -50 %
  at full hp, +50 % damage to a target at 30 % hp or less, double reload below 60 % hp, 15 % of the missing hp every 2 s,
  20 % max hp back after a kill, +15 % damage for 12 s after a kill; Rico's +35 % speed below 40 % hp; and 2 trait cards libg
  runs by itself: Colt's speed, Surge's full super at spawn), 26 of the 215 cards. The other 189 stay out: no reader, or an
  effect that needs a number or state the host does not have (`notes/issue47.md`).
  `python -m star_check` asserts each effect in one boot, `--check` without the host.
- The observation is a contract with the bot: a change to `fs_obs1` in `fastsim/fastsim.c` needs the same change in the bot's
  `bsrl/brain/fast_obs.py`, new fixture rows (`python -m fastsim.export --fixture`) and a new export.

## Licence

GNU Affero General Public License v3.0, see [LICENSE](LICENSE), for this project's own code. `engine/` is not covered by
it (see Credits).

## Credits

Built on [nirkt](https://github.com/nirkt)'s work: the battle host
([bulletlabels](https://github.com/nirkt/bulletlabels) @ `52184b2`) and the environment
([nbrl-env](https://github.com/nirkt/nbrl-env) @ `7ff57bc`) in `engine/` are nirkt's code, redistributed here , with this project's changes from `engine/patches/`
applied.
