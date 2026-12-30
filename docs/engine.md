# engine/: the battle host and this project's changes to it

`engine/` holds [nirkt](https://github.com/nirkt)'s code: a host that runs the real game's battle code (`libg.so`, build 68.279) without a phone, and the Python around it.
It is redistributed under nirkt's terms, not this repository's licence; [engine/NOTICE.md](../engine/NOTICE.md) says which file came from which repository.
This project's changes are applied in place and recorded one by one in `engine/patches/`.

The client build of `libg.so` lacks what the server does (most status effects, many supers, gadgets, star powers). Most patches add that back in C.
The spec of a change is the header of its patch and the comments in the C file. Longer notes: [notes/README.md](../notes/README.md), and one old paragraph per patch in [notes/history/host_changes.md](../notes/history/host_changes.md).

## Folders

| Path | What | Used by the sim |
|---|---|---|
| `native/loader/` | the host's C sources; `setup.sh` builds `nbhost_rl` from them | yes |
| `native/qemu/` | build of a faster `qemu-aarch64` | yes (else the system's) |
| `native/payloads/`, `native/LIBG_SHA256` | two server messages the game boots from; the game build that fits | yes |
| `native/glhost/` | `nbgl`, which draws the game's frames; not built by `setup.sh` | only to render: `state_vision.data`, the drawn exam ([SETUP.md](../SETUP.md)) |
| `py/nbpc/` | host processes, the shared-memory protocol, `MAEnv`, battle setup, camera rules | yes |
| `py/state2.py` | reads a battle's state dump | yes (`state_vision`, some checks) |
| `py/proj.py`, `py/proj_params_pc.json` | world to screen; any `NB_PROJ` but `pc` takes `proj_params.json`. Nothing reads the `_512` and `_1200` files | yes (`state_vision`) |
| `requirements.txt` | Python packages, installed by `setup.sh` | yes |
| the other files in `py/` (`labels.py`, `models4.py`, ...), `train/` | nirkt's earlier trainers and their helpers | no |
| `labeller/`, `framegen/`, `debug/`, `data/`, `docs/`, `tests/`, `bl.py`, `setup.sh`, `native/compose/`, `native/prebuilt/` | nirkt's tools for labelled pictures, with their own README and prebuilt host | no |

Main files of the loader: `env.c` (battle, damage, movement, storm), `offline.c` (battle setup), `encode.c` (the host's own observation), `gadget.c` and `gadget_self.c`, `hyper.c`, `gear.c`, `starfx.c`, `superfix*.c` (supers, areas, statuses, stuns), `spawnfix.c` (explosion bullets, chains, walls), `newbrawl*.c`, `botfx.c`, `showdown_mods.c`. `nbenv_proto.h` is the protocol; `py/nbpc/proto.py` mirrors it, so change both.

## What the host can do

- **Fire codes** (`NbeAction.fire`): 0 none, 1 attack, 2 super, 3 gadget, 4 hypercharge, 5 Nori's held cast (no policy sends it).
- **Gadgets**: fire only when the host implements the card's kind and it is off cooldown (`realgame.env_v5.gadget_ready`). 114 of the 213 gadgets are implemented, by `checks/super_audit.py`'s copy of the host's rules. Six cards that did nothing are switched off (`g_masked` in `gadget.c`: `TntDude_Stun`, `ShieldTank_Pull`, `Beamer_Pierce`, `InsectMan_Pierce`, `Stalker_Lifesteal`, `FishTank_Slow`).
- **Hypercharge**: needs the card, a full charge and none running (`hyper_ready`). It lasts 5 s, gives speed, damage and shield from `characters.csv`, and uses the tables' `Overcharged*` skills. Chester, Mandy, Larry & Lawrie, Ollie, Trunk, Mina and Meg's mech cast a separate super.
- **Gears**: 7 of 19 (`gear_check.LIVE`): speed in bushes, health regen, damage at low HP, shield, reload, super charge, gadget cooldown. Two per brawler.
- **Star powers**: 77 of 215 cards: 14 that libg still reads (`star_audit.LIVE`) and 63 confirmed by a check (`star_check.LIVE`). The others have no confirmed effect and are not handed out.
- `realgame/env_v5.py` hands the cards out: `with_gadgets`, `with_hyper`, `with_gears`, `with_star_powers`.

## Changing the host

1. Edit under `engine/`, as little as possible. Give a behaviour that can be doubted an `NB_*` switch.
2. Record the change against the last commit, from `engine/` (first `git add -N` each new file): `git diff --relative HEAD -- . ':!patches' > patches/NAME.patch`. Put a few `#` lines on top: what, why, issue.
3. Add `NAME` at the end of `engine/patches/series`.
4. Run `engine/patches/check_chain.sh`. It replays the series on commit 7ac04b9 and compares every tracked file with `engine/`, comments included; only Markdown files that no patch touches are left out. Without that commit in the clone it skips and exits 0.
5. `./setup.sh --no-apt --no-python` rebuilds the host: it compares a hash of the sources in `native/loader` with the last build's.
6. Write or extend a check in `checks/`, run it, and add a row to the table below.

## The patches, in replay order

`training_round`, `fair_view`, `live_state` and `gadgets` (team play, camera view, live map tiles, the first gadget work) are older: they were in the tree at 7ac04b9 and are not replayed.
A check runs as `python -m checks.NAME` and boots the game (`desc_audit` only reads the tables); `-` in that column means that no script checks the patch by itself.

| Patch | What it does | Issue | Check |
|---|---|---|---|
| `gadgets_dash_heal` | first gadget kinds in `gadget.c`: dashes and heals over time | #3 | `gadget_check` |
| `charge` | charge supers: pushback, wall breaks, landing hits, trails, area zones | #5 | `charge_check` |
| `hypercharge` | hypercharge card, activation (fire 4), drain, speed / damage / shield buffs | #4 | `hyper_check` |
| `hypercharged_supers` | hypercharged brawlers use the tables' `Overcharged*` skills | #4 | `super_audit --hyper` |
| `supers` | supers whose effect the client lacks: statuses, areas, summons | #6 | `super_audit` |
| `status_movement` | speed boosts, slows, stuns, silences, Draco's weapon swap | #19 | `status_check` |
| `showdown` | team end, power cube drops at death, teammate respawn after 17 s | #21 | `showdown_check` |
| `obs_invisibility` | the observation leaves out far invisible enemies | #19 | `status_check` |
| `area_gadgets` | gadgets that drop an area at the brawler | #3 | `super_audit --gadget` |
| `star_probe` | logs which star power cards libg reads (`NB_STAR_PROBE`) | #20 | `star_audit` |
| `showdown_leftovers` | storm ramp, half healing in gas, meteors and mushrooms, wall / bush areas | #21 | `showdown_check` |
| `gadgets_batch2` | gadget shots, items, R-T's super charge, instant heals | #3 | `super_audit --gadget` |
| `hyper_supers_fix` | homing shots steer; Lumi, Pam, Gigi hypercharged | #32 | `super_audit --hyper` |
| `star_card_hits` | the star power probe logs which card answered | #20 | `star_audit` |
| `trio_respawn_gas` | a trio respawn on gas gets no spawn protection | #22 | `showdown_check` |
| `broken_supers` | supers of Moe, Bonnie, Lou, Kenji | #32 | `super_audit` |
| `guessed_numbers` | gadgets limited by cooldown only; meteor and mushroom timing | #22 | - |
| `status_leftovers` | reload and lifesteal statuses, taunt, fear, smoke, more area types | #19 | `status_check` |
| `meg_mech` | Meg spawns in her mech and ejects at 0 HP | #32 | `charge_check` |
| `split_and_paint` | R-T's split, Berry's paint and dash heal | #6, #5 | `charge_check` |
| `status_final` | area stuns with line of sight, more area types, summons' own areas | #19 | `status_check` |
| `heal_scale` | heals at power 11 like damage; Bonnie's hypercharged teeth | #22, #6 | `status_check` |
| `gears` | two gears per player; four effects re-implemented | #51 | `gear_check` |
| `repeat_spin_off` | wrong volley gadgets off; Piper's Auto Aimer redone | #54 | `gadget_check` |
| `hyper_piper_bombs` | Piper's hypercharged bombs explode | #56 | `super_audit --hyper` |
| `hyper_supers_all` | hypercharge card values and supers that ignored them | #56 | `super_audit --hyper` |
| `desc_audit` | gadgets match their description: Tick's shield, Colt's two shots, Meeple's knockback | #55 | `desc_audit` |
| `gadget_damage` | gadgets that did no damage: Griff, 8-Bit, Belle | #55 | `super_audit --gadget` |
| `repeat_spin_rebuild` | volley gadgets rebuilt from the game data; Gale's tornado | #54 | `super_audit --gadget` |
| `hyper_desc_match` | hypercharges do what their descriptions say | #56 | `super_audit --hyper` |
| `split_extras` | R-T's split: linked death, storm on the legs, water, blocked rejoin | #6 | `charge_check` |
| `hyper_unmodelled` | hypercharges and supers not modelled before (Gray, Kit, Buzz, ...); Squeak's blobs blow | #65, #66, #67 | `super_audit --attack` |
| `gadgets_batch3` | next-attack gadgets; `gadget_self.c`: gadgets on the brawler itself | #46 | `status_check --battles 5,6,7,8` |
| `no_trains` | `NB_NO_TRAINS=1` leaves out Survival651's trains | - | - |
| `bolt_overdrive` | Bolt's super: speed and damaging trail | - | `bolt_check` |
| `facing_sync` | brawlers face their aim in rendered frames (`NBHOST_FACING=1`) | - | - |
| `repeat_masked` | gadgets of Darryl, Fang, Bea and Amber work and are unmasked | #63 | `super_audit --gadget` |
| `star_powers2` | `starfx.c`: star powers from their card's values (damage, reload, heal, speed) | #47 | `star_check` |
| `masked_seven` | seven more gadgets unmasked: Bo, Max, Frank, Griff, Leon, Damian, Starr Nova | #64 | `super_audit --gadget` |
| `summons_dashes` | gadgets that summon or run a Charge skill | #46 | `super_audit --gadget` |
| `bush_attack_reveal` | an enemy that attacks from a bush is visible while its attack runs | #92 | - |
| `bot_level` | `NB_BOT_LEVEL` pins the game AI's level | - | - |
| `botfx` | `NB_BOT_*`: harder, more human-like native bots | - | - |
| `trio12` | real Trio Showdown battles: 12 players, 4 teams of 3 | - | - |
| `trio12_players` | `nbpc` reads the battle's player count instead of 10 | - | - |
| `star_snappy` | Piper's Snappy Sniping: a hit gives ammo back | - | `star_check` |
| `summon_spawn_hit` | a summon's area deals the summoner's damage on its first hit too | #81 | `super_audit --gadget` |
| `bolt_ramp_ram` | Bolt's speed ramp, rams and vent | - | `bolt_check` |
| `kit_super` | Kit's super: stun ride on enemies, heal ride on teammates | #113 | `status_check --battles 9` |
| `bonnie_launch` | Clyde's straight launch over walls; Bonnie's Crash Test hits once | #113 | `charge_check` |
| `colette_dash` | Colette's super comes back and hits by percent of HP | #113 | `charge_check --only colette` |
| `wendy_dome` | Wendy's dome moves part of the damage onto her generator | #113 | `status_check --battles 10` |
| `chuck_rail` | Chuck's super dashes to his nearest post in sight | #113 | `rail_check` |
| `berry_super` | Berry's attack puddle damages and heals | #113 | `berry_check` |
| `chester_super` | Chester gets a new random super after each cast | #113 | `chester_check` |
| `damian_super` | Damian's Mosh Pit: speakers bounce, hurt and break | #113 | `damian_check` |
| `ash_super` | Ash's Rage meter | #113 | `ash_check` |
| `clancy_super` | Clancy's token stages | #113 | `clancy_check` |
| `doug_super` | Doug's hot dog revive; areas that both heal and damage | #113 | `doug_check` |
| `draco_super` | super charge from damage taken; Draco's lance tip | #113 | `draco_check` |
| `gigi_super` | Gigi's blink, return and hits | #113 | `gigi_check` |
| `glowy_super` | Glowy's tethers damage enemies, heal teammates | #113 | `glowy_check` |
| `gray_super` | Gray's doors: cast teleport, delays, cooldown | #113 | `gray_check` |
| `ziggy_storm` | Ziggy's storm hits once a second, slower over an enemy | - | `fury_check` |
| `surge_super` | Surge's stages: speed, range, six splits | #113 | `surge_check` |
| `meeple_super` | Meeple's star powers in her zone | #113 | `meeple_check` |
| `nani_super` | Nani steers Peep and stands still; Tempered Steel | #113 | `nani_check` |
| `pearl_super` | Pearl's Heat is spent by cookies and super | #113 | `pearl_check` |
| `jae_yong_super` | Jae-Yong swaps modes; his shots leave a speed trail | #113 | `jae_yong_check` |
| `nori_super` | Nori's held rod cast (fire 5) and super landing | #113 | `nori_check` |
| `pierce_super` | Pierce's clip, last shot and shells | #113 | `pierce_check` |
| `sp1` | star powers of Carl, Bibi, Bea, Belle, Crow, Byron, Colt; Amber's oil burns bushes | - | `sp1_check` |
| `newbrawl` | Cosmo and Vince (rows from `realgame.v70_port`) | #31 | `newbrawl_check` |
| `newbrawl_nov` | Thunder Frogs, Rey and Ruby (rows from `realgame.v70_port`) | #31 | `newbrawl_check2` |
| `sp2` | star powers of Darryl, El Primo, Emz, Fang, Gale, Grom | - | `sp2_check` |
| `sp3` | star powers of Hank, Kenji, Larry & Lawrie, Jacky, Leon, Kaze | #113 | `sp3_check` |
| `sp4` | star powers of Lola, Meg, Mandy, Lily, Lou | #47 | `sp4_check` |
| `sp5` | five star powers of Rosa, Mr. P, R-T and Ollie | - | `sp5_check` |
| `sp6` | star powers of Stu, Sprout, Willow, Ziggy, Shade; Stu's dash pushes nobody | #47 | `sp6_check` |
| `live_numbers` | `NB_LIVE_NUMBERS=1`: balance changes newer than this build | #113 | `live_numbers_check` |
| `newbrawl_kit` | Cosmo's and Vince's star powers, gadgets, hypercharges | #31 | `newbrawl_kit_check` |
| `status_labels` | every player's statuses at the end of the response | - | `status_label_check` |
| `glhost_libm` | the GL host keeps `libm`, which Mesa's software renderer needs | - | - |
| `live_numbers_import` | `nbpc` imports `realgame.live_numbers` after the move into packages | - | - |

The checks of the ported brawlers (`newbrawl*`) need `python -m realgame.v70_port` first.

## Switches

Environment variables that the host reads at its start; `nbpc` passes the environment on, and `Instance.env_extra` sets them for one host. "Default" is what holds when the variable is not set.

| Switch | Default | Effect |
|---|---|---|
| `NB_AUTOCHARGE` | 1 | 0: no super charge over time (Darryl, Edgar, Kit, ...) |
| `NB_BOT_LEVEL` | the account's (2) | 0 to 4: level of the game's AI |
| `NB_BOT_PROFILE` | none | `human`, `hard` or `brutal`: a set of the knobs below; a knob set by hand wins |
| `NB_BOT_GAS` | 0 | tiles the bots keep inside the safe ring |
| `NB_BOT_DODGE` | 0 | 1: side step out of an enemy shot's path |
| `NB_BOT_BUSH` | 0 | 1: shoot at an enemy's last-seen bush; 2: also check bushes |
| `NB_BOT_MATE` | 0 | 1: go for the enemy that hit a mate |
| `NB_BOT_RETREAT` | 0 | 1: walk away at low HP until healed |
| `NB_BOT_FOCUS` | 0 | 1: aim at the weakest enemy in range |
| `NB_BOT_LEAD` | 0 | share of lead in the bots' aim (`human` and up: 0.7) |
| `NB_BOT_DMG`, `NB_BOT_HP`, `NB_BOT_CHARGE`, `NB_BOT_SPEED` | 0 | percent more damage, max HP, super charge, speed |
| `NB_BOT_SEE` | 0 | 1: bush shots use the enemy's true place |
| `NB_BOT_REPLAN` | 0 | ticks between the AI's plans, all bots (0: by level) |
| `NB_BOT_MASK` | all | bit mask of the player indexes the knobs apply to |
| `NB_GAD_NEXT` | 1 | 0: no next-attack gadgets |
| `NB_GAD_SELF` | 1 | 0: no gadgets of `gadget_self.c` |
| `NB_GAD_USES` | 9999 | uses of a gadget per battle |
| `NB_GAS_RULES` | 1 | 0: no trio storm ramp, no halved healing in gas, no respawn rule on gas |
| `NB_GEARS` | 1 | 0: no re-implemented gear effects (libg's own stay) |
| `NB_HEAL_SCALE` | 1 | 0: heal areas keep power-1 numbers |
| `NB_LIVE_NUMBERS` | off | 1: newer balance numbers (`realgame/live_numbers.py`; `nbpc` reads it too) |
| `NB_NEWBRAWL` | 1 | 0: no code for the five ported brawlers |
| `NB_NO_TRAINS` | 0 | 1: no trains on Survival651 |
| `NB_RAIL` | 1 | 0: Chuck's super only throws a post |
| `NB_SD_MODIFIERS` | none | `3` meteors, `5` healing mushrooms, `3,5` both |
| `NB_SPAWNFIX` | 1 | 0: none of `spawnfix.c` (explosion bullets, chains, wall areas) |
| `NB_SPAWNFIX_ANGLE`, `NB_SPAWNFIX_OFFSET` | 1 | 0: no angle offset / no start ring for explosion bullets |
| `NB_SPAWNFIX_CHAIN`, `NB_SPAWNFIX_WALLS` | 1 | 0: no chain bullets / no wall areas |
| `NB_STAR_FX` | 1 | 0: no star power effects of `starfx.c` |
| `NB_STAR_PROBE` | 0 | 1: log libg's star power lookups (`star_audit`) |
| `NB_SUPERFIX` | 1 | 0: none of `superfix*.c`, nor the ported brawlers |
| `NB_SUPERFIX_CC` | 1 | 0: no stuns, silences, weapon swaps, Chester or Clancy stages |
| `NB_SUPERFIX_ITEMS` | 1 | 0: no areas from items and ended areas |
| `NB_SUPERFIX_STATUS` | 1 | 0: no status effects |
| `NBHOST_FACING` | 0 | 1: drawn brawlers face their aim (rendering only) |

For debugging only, all off by default (logs go to the host's `game_*.log`): `NB_BOT_DBG`, `NB_GAD_DBG`, `NB_NEWBRAWL_DBG`, `NB_REP_DBG`, `NB_SD_DBG`, `NB_SPAWNFIX_DBG`, `NB_SPAWNFIX_TILEDIAG`, `NB_STAR_VT`, `NB_SUPERFIX_DBG`, `NB_TRACE`, `NBHOST_CAMDBG`, `NBHOST_GLDBG`, `NBHOST_HYPER_TRACE`, `NBHOST_LOCKTRACE`, `NBHOST_PROF_BUILD`, `NBHOST_PROF_RAW`, `NBHOST_TRACE_ASSET`, `NBHOST_TRACE_MBANK`.
