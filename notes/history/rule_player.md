# Rule player: first battles on the host (2026-12-23)

Branch claude/project-thread-5tdvsg from main f7e1774 (#146 merged). Cloud container, CPU torch from PyPI, system
qemu-aarch64 (download.qemu.org and pytorch.org are blocked by the proxy here), game files = bsrl-game linked as
`engine/game` after `git lfs pull` there (without it the host segfaults at "loading 45%").

## What ran (no tuning runs)
- `rule_player --battles` (player 0 on the rules, solo Showdown, native AI level 2): 1 Bull, 4 + 2 + 1 Piper battles
  before the fixes below, then 1 Bull and 4 Piper after. No rule raised in any battle.
- `scenarios --rules 1 --seeds 1` (28 episodes) before and after.

## Two player bugs, fixed here
- Velocity units: obs velocities (ent VEL, self 6-7) are tiles per host tick (obs_v5 ObsV5.build); W read them as
  10-tile units per decision, 5x too fast (enemy walk median 12 tiles / s). Every speed rule (dash_sidestep at 4 tiles / s,
  "stays put" tests, aim lead) fired on ordinary walking. Now x 20 ticks / s: median 2.5 tiles / s.
- Turning on the spot: rules that re-pick a cover / flee / band tile each 0.1 s decision flipped the move; 40 % of
  consecutive moves turned >= 90 degrees. rule_player._steady keeps a rule's target while the new one is within 2 tiles
  (HYST) and holds any target 0.4 s (MIN_HOLD) against rules of the same or a lower priority: 15 %.

## Results (smoke size, not a measurement)
| | Piper ranks (solo, of 10) | scenario passes (of 28) |
|---|---|---|
| before | 9, 9, 10, 9, 10, 4, 8 | 7 |
| after | 8, 4, 3, 2 | 6 |
Scenarios: assassin_rush 3 / 4, third_party, low_hp_close and bush_memory 1 / 4 each, gas_endgame, cube_rich_low and
mate_under_fire 0 / 4. Single-seed runs: noise, not a comparison; stage 0 of the tuning plan measures it.

## Next
- Stage 0 of the tuning plan (rules vs today's fallback, 14 brawlers) once Randy says go.
- The battle's gadget / star power cards into RulePlayer.loadout (gadget rules only fire in checks today).
