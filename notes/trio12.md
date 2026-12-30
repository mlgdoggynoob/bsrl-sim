# Trio Showdown with 12 players

Real Trio Showdown has 12 players: 4 teams of 3. The sim used to fake it as 3 teams of 3 plus one solo player in a
10-player Solo Showdown battle (variation 6). Since the host change `engine/patches/trio12.patch` a `TrioShowdown`
location (variation 38, `locations.csv` rows `SurvivalTrio*`) gives the real battle, and the Python side now plays it.

## What libg does (the spawn finding)

- libg builds the 12 players and their teams itself: team = player index // 3 (`reserved[2]`), variation 38. The group ids a
  request sends (`team_groups` = [1,1,1,2,2,2,3,3,3,4,4,4], players 10, 11 in `NbeDiv.team_hi`) must match them; a request
  without groups works too.
- The offline libg does not place the players: the server's spawn step is missing, every brawler sits at (-150, 150).
  The host (`env.c` `trio_spawn`) reads the map's spawn layer (`map +0x68 -> grid +0x68`, ASCII tile codes) and puts each team on
  3 of the 12 `3` tiles. The tiles of a team are not always three in a row (they can be vertical, or two teams can share rows), so
  they are grouped by distance (greedy: the first free tile in row-major order plus its 2 nearest free ones); checked on the 27
  enabled trio maps: every triple has a pair distance of 4 tiles at most (all of them in a row, 2 tiles apart).
- Respawn, the team-based end, the cube drop cap of 2 (`MaxPowerCubesToDrop`) and the storm ramp run as for Duo / Trio before.

## What changed in the sim

- One player count per battle: `env_v5.battle_n(team_size)` = 10 (solo, duo) or 12 (trio); `tag["n"]` carries it
  (`env_v5.tag_n(tag)`: `tag["n"]`, else `len(tag["groups"])`, else 10 for old tags). Groups, brawlers, `ctl`, the slider state,
  HUD numbers, ranks, intents' world, aux labels and the replay frames are sized by it.
- `make_battle_fn`: a trio battle picks a random enabled `TrioShowdown` location whose map is one of the solo pool's maps
  (`trio_locations`; the generated layouts of `--gen` have no trio spawns and play duo instead), 12 brawlers, groups 4 x 3.
  The rng draws of solo / duo battles are unchanged.
  `trio_for` and `trio_of` give the trio location of a battle's own map.
- `nbpc.maenv`: rank of an eliminated player with no rank = n, place = (n - rank) / (n - 1) (`s.nplayers` = the reset
  response's present players). `nbpc.diversity`: `players_of(location)`; `expected`, `check_battle`, `save_battle_map` read n players.
  Both in `engine/patches/trio12_players.patch`. `env_v5.rank10` puts a rank on the 10-player scale.
- Observation: no change of `OBS_VERSION`. cond's players-left is `left / 10` as before (4 teams at the start of a trio
  battle, `obs_v5.LEFT0[3] = 4`, as live); `encode.c` `nalive / 10` is in the host's raw vector but `obs_v5` does not read it. The 39 entity
  slots (9 enemy / teammate / summon rows) are filled by distance; 11 other brawlers instead of 9 only means farther ones drop out.
- Aux labels (`env_v5.AUX`): `tpos` / `talive` have `MAXN` = 12 rows, so `AUX_W` is 46 (was 40). They are labels only, no
  observation holds them.

## Checks

`python -m realgame.env_v5 --check` (`_check_trio`), `python -m checks.showdown_check` (`--check` without a battle; live: 12 players / 4 teams at the start, the end on the last team, respawns, cube drops capped at 2,
storm; `--trio` plays only trio), `python -m checks.live_check` (team_place with n).
