# Checks

Two kinds. **Self-checks** boot no battle and run in one call. **Live checks** boot the real game (60 to 90 s a boot) and judge what happens in a battle.
Both need `source env.sh` first. Each script's docstring is its full description, with the numbers and where they come from.

## Self-checks

```bash
python -m checks                 # all of them, a few at a time; exit 1 when one fails
python -m checks planner sp3     # only those with one of these words in their name
python -m checks --no-game       # those that also work on a fresh clone, without game files
python -m checks --list          # print the names and stop (add --no-game or words to see that selection)
./update.sh --check              # update the checkout, then all of them and engine/patches/check_chain.sh
```

`-j N` sets how many run at a time. Install numpy and PyTorch first. Most of them read the game's tables, and `fastsim.export` needs `onnx` and `onnxruntime`. `.github/workflows/windows.yml` runs the `--no-game` ones on every pull request.

To add one:

- A new script in `checks/` is found by itself and run with `--check`. That option must judge made-up numbers without booting a game. A script that never boots a game and takes no `--check` goes into `PLAIN` in `checks/__main__.py`.
- A module in another folder gets one line in `OTHERS` in `checks/__main__.py`: `+` in front when it works without game files, a space when it does not.
- Judge with asserts or a non-zero exit code.

## Live checks

`python -m checks.NAME` boots the host and judges. `python -m checks.NAME --check` tests the script alone, without the game. Run the ones for the code you touched, and batch them, because the boot is most of the time. They need the host that `setup.sh` builds.

"v70" = first add the newer brawlers to the host's tables with `python -m realgame.v70_port SRC` (SRC: the v70 tables, see its docstring; `--undo` takes them out again).

Most of the brawler scripts share `checks/check_scene.py` (boot, scene runner, aiming, command line) and take `--seed N` and `--host-args "..."`. `python -m checks.check_scene` is its self-check.

### The host and Showdown's rules

| Command | What it proves |
|---|---|
| `python -m checks.live_check --n 2 --minutes 8` | Team reward, area effects, teammate respawn, HUD mask, live map tiles, cubes lost at a knock-out, gas margin, HP at power 11. `--gen K`: K instances on generated maps |
| `python -m checks.showdown_check --n 2 --minutes 10` | A battle ends when one team is left, cube drops, spawn protection, the storm's ramp and its cut of healing. `--trio`: only the 12-player trio; `--mods 3,5`: meteors and healing mushrooms |
| `python -m checks.status_check` | Speed boosts, slows, stuns, taunt, fear, invisibility, lifesteal, shields and Wendy's dome, in ten battles. `--battles 3,4` runs only those |
| `python -m checks.status_label_check` | The status fields that the host reports (stun, slow, silence, shield, immune, fear, hypercharge and gadget time) agree with what the brawler then does |
| `python -m checks.live_numbers_check` | The switch `NB_LIVE_NUMBERS`: off = the game build's numbers, on = the newer patch notes'. Two boots |

### Every brawler at once

| Command | What it proves |
|---|---|
| `python -m checks.super_audit --n 2` | Fires every brawler's super at a target and sorts the results (works, partial, no effect, ...). `--attack`: main attacks; `--hyper`: hypercharged supers; `--gadget`: gadgets; `--only A,B`: these brawlers. `--hyper-desc` compares hypercharge texts with the tables, no game |
| `python -m checks.behavior_check` | Every brawler's attack and super do what `checks/behavior_spec.py` expects; known gaps are marked there (`XFAIL`). 15 to 25 minutes. `--only A,B`, `--rounds attack,super,status`, `--reuse` (judge the stored results again, no game) |

### Gadgets, gears, star powers, hypercharge

| Command | What it proves |
|---|---|
| `python -m checks.gadget_check` | Each gadget kind that the host implements fires, has its effect and spends its use and cooldown; one that is not ready spends nothing |
| `python -m checks.hyper_check` | Hypercharge: charging, activation only when full, the buffs, their end, the hypercharged super's damage. `--brawler Piper`: another brawler |
| `python -m checks.gear_check` | Each gear in `gear_check.LIVE` against the same brawler without it |
| `python -m checks.star_audit` | Which star power cards the game's own code still reads. `--cards A,B`: only these |
| `python -m checks.star_check` | Star powers that the host re-implements, each against its card's numbers. `--only A,B` |
| `python -m checks.sp1_check` | Star powers of Carl, Bibi (two), Bea, Belle, Crow, Byron and Colt; Amber's lit oil burns bushes |
| `python -m checks.sp2_check` | Star powers of Darryl, El Primo, Emz, Fang, Gale and Grom. `--off`: none works with `NB_STAR_FX=0`; `--only` |
| `python -m checks.sp3_check` | Star powers of Kenji, Hank, Jacky, Larry (two), Leon (two) and Kaze. `--only 1,3` |
| `python -m checks.sp4_check` | Star powers of Lola, Meg (two), Mandy, Lily and Lou; Lily's gadgets are still not usable. `--only` |
| `python -m checks.sp5_check` | Star powers of Rosa, Mr. P, R-T and Ollie (two) |
| `python -m checks.sp6_check` | Star powers of Stu, Sprout, Willow, Shade and Ziggy; Stu's dash pushes no one |

### One brawler

| Command | What it proves |
|---|---|
| `python -m checks.charge_check` | Charge supers: Bull, El Primo and walls, Damian's arena edge, Berry's paint, Meg's mech, R-T's split, Bonnie's launch. `--only colette`: Colette's scene |
| `python -m checks.ash_check` | Ash's Rage: damage and speed rise with it, it fades, damage taken and his rats fill it |
| `python -m checks.berry_check` | Berry's puddle hurts and heals once a second and charges the super; the super's trail does not |
| `python -m checks.bolt_check` | Bolt's speed ramp, ram and vent |
| `python -m checks.chester_check` | Chester's bells come 1, 2, 3, 4; each of the five supers has its effect |
| `python -m checks.clancy_check` | Clancy's three stages from hits; Recon and Pumping Up |
| `python -m checks.damian_check` | Damian's pit: a speaker bounces and hurts an enemy inside once, then is broken |
| `python -m checks.doug_check` | Doug heals and charges his super; his hot dog finds a teammate and revives them |
| `python -m checks.draco_check` | Draco's lance tip, charge from damage taken, mounted shield, flames, mount time |
| `python -m checks.fury_check` | Ziggy's storm hits once a second, slows down over an enemy, ends at its range |
| `python -m checks.gigi_check` | Gigi's blink: no hit on arrival, a hit where she leaves, the 3 s window, hypercharged, A Helping Hand |
| `python -m checks.glowy_check` | Glowy's tether hurts an enemy, heals a teammate, breaks out of range or behind a wall |
| `python -m checks.gray_check` | Gray's doors: who goes through and when, their cooldown, New Perspective |
| `python -m checks.jae_yong_check` | Jae-Yong's two modes: shots, supers and the swap |
| `python -m checks.meeple_check` | Meeple's zone lets her team shoot through walls; Do Not Pass Go, Rule Bending |
| `python -m checks.nani_check` | Nani's Peep flies straight or follows the joystick; Tempered Steel |
| `python -m checks.nori_check` | Nori's tap slashes, his held attack casts the rod and pulls him; the super's landing |
| `python -m checks.pearl_check` | Pearl's Heat raises damage, is spent and refills; Heat Retention, Heat Shield |
| `python -m checks.pierce_check` | Pierce's shells give ammo and an extra shot; the last shot; the full reload |
| `python -m checks.rail_check` | Chuck throws a post, or dashes to one in sight |
| `python -m checks.surge_check` | Surge's stages: speed, range, splits; lost when he is knocked out |
| `python -m checks.newbrawl_check` | v70. Cosmo's orbit and magnet, Vince's caterpillars, moths and super |
| `python -m checks.newbrawl_kit_check` | v70. Star powers, gadgets and hypercharges of Cosmo and Vince |
| `python -m checks.newbrawl_check2` | v70. Thunder Frogs' triangle, Rey's marks and channel, Ruby's cards and zone |

### Outside `checks/`

| Command | What it proves |
|---|---|
| `python -m realgame.env_v5 --n 4 --minutes 2 --agents 10` | Speed of the real game here, with random actions |
| `python -m fastsim.parity` | Every attack and super in fastsim against the real game. It boots no game: it reads what `python -m checks.super_audit --attack --n 2` and `python -m checks.super_audit --n 2` wrote |
| `python -m fastsim.drift --ckpt CKPT --battles 30 --n 2` | Where fastsim goes another way than the real game, second by second, over exam battles that it records first |

## Card texts, no game

These read the game's tables only.

| Command | What it does |
|---|---|
| `python -m checks.desc_audit` | Compares each gadget's and star power's own text with what the host does; rewrites `notes/desc_audit.md`. `--live DIR`: against the results of `super_audit --gadget` |
| `python -m checks.desc_values` | Prints the numbers in those texts |
| `python -m checks.behavior_spec` | Self-check of the table that `behavior_check` judges by |
