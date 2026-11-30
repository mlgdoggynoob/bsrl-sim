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
| 5 | empty | 1-3 | on | hard | on | + storm deaths <= 2 % |
| 6 | sparse walls + bushes | 1-3 | on | hard | on | same as 5 |
| 7 | real maps | 1-3 | on | hard | on | same as 5 |
| 8 | full Showdown (league) | 9 FFA | natural | mixed | on | beats r51 on eval + scenarios |

Gates are first guesses, tuned on the step 0 numbers. 20 % replay of earlier steps (Prioritized Level Replay: worse
scores replay more). Aux heads on (`--aux-w 0.1 --vlive 1`): `hit` for dodging, `fut` for aim lead.

## Duel scenarios (built)
`scenarios.py` `duel_1v1` / `duel_2v1` / `duel_3v1` on `arena:empty` (`arena.py`, booted as `env_v5.GEN_BASE`):
Piper + k native enemies on team 1, `DUEL_D` = 13 tiles away, 60 s, no storm. Pre-roll `clear`: the 8 extras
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
