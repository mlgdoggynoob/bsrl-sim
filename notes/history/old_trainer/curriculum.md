> History: about the trainer removed on Dec 29 (last commit with it: ce4ec20).

# Piper curriculum: empty arena 1v1 -> full Showdown

Goal: an expert Piper that adapts to any opponent and follows intents while her reflexes (dodge, spacing, aim) stay
good. r52-r54 trained straight in full Showdown and went badly (r53: storm deaths 1 % -> 12 %, hit rate 0.185 -> 0.134;
r54: eval hang). So the skills come one at a time. Enemies in steps 1-7 are one team (`team_groups`) hunting Piper.

| # | map | enemies | storm | enemy aim | intents | pass to next |
|---|---|---|---|---|---|---|
| 0 | empty | 3 | off | plain / lead / hard | off | measure only (baseline) |
| 1 | empty | 1 | off | plain | off | survive >= 70 %, enemy hit rate <= baseline |
| 2 | empty | 2 | off | plain -> lead | off | survive >= 60 % |
| 3 | empty | 3 | off | lead -> hard | off | survive >= 50 %, clearly above step 0 |
| 4 | empty | 1-3 | off | hard | on (random targets) | dodge within 5 % of step 3 |
| 5 | empty | 1-3 | closing (forced) | hard | on | step 4's + storm deaths <= 2 % |
| 6 | sparse walls + bushes | 1-3 | closing (forced) | hard | on | same as 5 |
| 7 | real maps | 1-3 | closing (forced) | hard | on | same as 5 |
| 8 | full Showdown (league) | 9 FFA | natural | plain / lead, none / hard | on | mean place <= 3 alone vs 9 natives, storm deaths <= 2 % (proxy; vs r51 by hand) |

Gates are first guesses, tuned on the step 0 numbers. 20 % replay of earlier steps (Prioritized Level Replay: worse
scores replay more). Aux heads on (`--aux-w 0.1 --vlive 1`): `hit` for dodging, `fut` for aim lead.

## Duel scenarios (built)
`scenarios.py` `duel_1v1` / `duel_2v1` / `duel_3v1` on `arena:empty` (`arena.py`, booted as `env_v5.GEN_BASE`):
Piper + k native enemies on team 1, `DUEL_D` = 13 tiles away, 60 s, no storm (steps 1-4; storm duels below). Pre-roll `clear`: the 8 extras
stand on the map edge in forced ring `CLEAR_RING` until eliminated (28 steps), then the scene is teleported (full HP).
Picks: ranged (Colt, Brock, Piper) / rushers (Shelly, Bull, Edgar). Not in the default eval set (`DEFAULT`).
Scores: survived, t_alive_s, win (all enemies down), e_down, e_shots (enemy ammo drops), e_hits, e_hit_rate (hits per
shot: Colt's 6 bullets count 6, so > 1 is normal), taken_per_s (k damage per second alive).

    python -m scenarios --native 1 --n 2 --only duel_1v1,duel_2v1,duel_3v1 --seeds 4 [--lead 0.7] [--profile hard]
    python -m scenarios --ckpt CKPT --n 2 --only duel_3v1 --seeds 4

Why 13 tiles and the clear: at 9 tiles the 3 natives' first volley (~5.6k) killed Piper in 0.6 s, nothing to dodge;
with idle extras on the map both sides farmed free kills on them (kills did not match e_down).

## Baselines (step 0)
2026-11-29, native AI as Piper, plain enemies, 8 episodes per duel (2 picks x 4 layouts; small sample):

| duel | survive | win | t_alive_s | e_hit_rate | taken_per_s |
|---|---|---|---|---|---|
| 1v1 | 0.25 | 0.25 | 4.8 | 2.62 | 1.21 |
| 2v1 | 0.25 | 0.00 | 17.8 | 2.01 | 1.24 |
| 3v1 | 0.00 | 0.00 | 3.3 | 1.31 | 1.90 |

r51-r54 checkpoints: not on this machine yet (cloud runs); their rows go here once measured.

## Training (steps 1-4)
`curriculum.py` holds the step table (duels, enemy lead per battle, native profile, arena, gate), the gate check and
the replay of earlier steps; `train_fast --curriculum STEP` plays it. Every training battle is a duel of the current
step (kind `curr`; no self-play, the league is idle) or, from step 2, 20 % a replay of an earlier step (`--curr-plr 1`:
by gap to the gate, else uniform). BC (`--bc-updates`) imitates the native Piper in the same duels. Evals are the
usual ones on the first location. After each update the gate is checked on the step's last `--curr-gate-n` (200)
episodes: survive >= gate and mean e_hit_rate <= the step 0 baseline of that duel (1v1 2.62, 2v1 2.01, 3v1 1.31).
Reward in duels: `curriculum.DUEL_REWARD` = place / win 0 (owner, 2026-11-29). With them a death paid place ~ +4
(extras already out) while a 60 s survivor ends truncated with no place term, so dying was not worse; now the hp,
dealt and kills terms carry it. `--reward-w` still overrides.
progress.jsonl has `curr_step`, `curr_n`, `curr_survived`, `curr_e_hit_rate`, `curr_replay`.
Step 3 boots `none,hard` natives (half the instances, evals on the plain ones), so 2 -> 3 is a relaunch: the run
saves `ckpt_last.pt` (with `curr`) and exits 3; `launch_curriculum.sh` restarts it with `--resume`.
Step 4 (built 2026-11-30): duel_1v1 / 2v1 / 3v1 mixed, lead 0.7, `none,hard`, intents on (random intents, no planner;
`--intent-scale` 0 becomes `curriculum.INTENT_SCALE` 0.25; step 4 battles drop the scenarios' `"intent": "none"` tag,
replayed steps 1-3 keep it, so they stay intent-free). Gate: survive >= 0.60, e_hit_rate <= 1.31 (3v1 baseline) and follow >= 0.5 (achieved / started of move_to / avoid /
hold; engage / farm / super are mostly impossible in a duel; owner 2026-11-30: gate intents before step 5; first
guesses; progress.jsonl `curr_follow`). c1 passed survive / hit at u124 with follow ~0.12, so the gate was added. 3 -> 4 is a relaunch (intents on).

## Steps 5-8 (built 2026-12-15, smoke only)
Enemies, lead 0.7, `none,hard`, intents and reward as step 4 (`curriculum.STEPS`):
- Storm duels (steps 5-7): cfg `scenario.storm`; `scenarios.send_step` forces a ring closing on the map centre:
  0 until `STORM_S[0]` = 10 s, linear to the `STORM_ZONE` = 8-tile zone at `STORM_S[1]` = 50 s, held (60 x 60: ring
  26; the agent's start tile, margin >= 16, is in gas from ~35 s). Score `storm_death` = the agent eliminated by the
  storm (trace column `egas` = `NbePlayer.elim_gas`, same as MAEnv's row `storm_death`).
- 5: empty arena + storm. 4 -> 5 is in place (storm is per battle, same instances).
- 6: arena `sparse` (`arena.py`): empty + 30 2 x 2 walls + 20 3 x 3 bushes at fixed spots (`SPARSE_SEED`), none within
  4 tiles of the edge (extras + clear ring); every duel solves 16 layouts. Relaunch (new arena).
- 7: the 25 shipped Showdown maps (`env_v5.locations()`) where the duel has a layout (Survival605 none, 607 1v1 only;
  3v1 has 1-14 per map). The instances boot the plain game. Relaunch.
- Gate 5-7: step 4's (survive >= 0.60, e_hit_rate <= 1.31, follow >= 0.5) + storm_death <= 0.02 (r53 went 1 % -> 12 %).
- 8: full Showdown: `curriculum.battle` returns None and train_fast plays its usual battle (10 players, `--sp` 0.8
  self-play vs league snapshots with PFSP, the rest the learner as k of 10 (`--kmix`) vs natives; every map unless
  `--loc`), natives led at 0 or 0.7 per battle, `none,hard` instances, MAEnv's own reward (place / win back: relaunch).
  Gate on finished battles alone vs 9 natives (kind `k1`): mean place <= 3.0 and storm_death <= 0.02 (first guesses;
  r51 is not on this machine, so "beats r51 on eval + scenarios" is checked by hand with `scenarios --ckpt`). Step 8 is
  the last: passed, it keeps training (`[curr] ... step 9 not built: training on`), so an unattended run never idles.
- Replays (20 %) play the earlier step's duels, lead, storm and intents on the current step's terrain (the instances
  boot one terrain): in step 6 a step 3 replay is a 3v1 without storm on the sparse arena; in 8 duels on the real maps.
- progress.jsonl adds `curr_storm_death`, `curr_rank`.

Smoke (2026-12-15, 1 instance each, the native Piper, storm forced to close in 6 s): 5 / 6 / 7 boot (empty, sparse,
real maps), the ring latches 0 -> 26, storm deaths scored = MAEnv's. `train_fast --curriculum 8 --n 2 --rollout 512
--curr-gate-off 1` (3 min, CPU): Showdown battles (sp, k2 / k3 / k5) on 14 maps tagged cstep 8, replays of steps 4-6
as scored duels on real maps, progress.jsonl curr_* fine; no k1 battle finished in 3 min.
Step 8 gate speed: with the defaults (`--sp 0.8`, `--kmix 1,2,3,4,5`) only ~3 % of battles are k1, so 200 gate
battles take long; `--kmix 1` at step 8 makes every native battle a k1 (owner to choose).

    source env.sh; bash launch_curriculum.sh --run c1 --curriculum 1 --n 14 --update-threads 8 --aux-w 0.1 --vlive 1 --curr-plr 1

`--n 14` on the local 26 GB WSL (n 16 risked OOM at boot). Run c1 (2026-11-29): steps 1 -> 3 in ~3.5 h (u80 step 2,
u119 step 3, passed at u120: survive 0.53, e_hit_rate 0.85 in 3v1; native baseline 0.00 / 1.31).

Not done yet: PLR over duel layouts (steps only), roster widening from step 2 (`--opp-roster` is ignored in duels).
