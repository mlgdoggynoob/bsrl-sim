# Making the sim run

Everything the sim needs is in this repository: nirkt's battle host and environment are in `engine/` with this
project's changes already applied (README "Credits"). `setup.sh` builds it.

## Quick start (Linux x86-64 or WSL2 Ubuntu 24.04)

```bash
git clone https://github.com/mlgdoggynoob/bsrl-sim && cd bsrl-sim
./setup.sh                                                         # ~10 min the first time
source env.sh
python -m obs_v5 && python -m model && python -m env_v5 --check   # self-checks: no battle, need the game files
python -m live_check --n 2 --minutes 8                             # boots the host: teams, respawn, maps, HUD mask
python -m train_ppo --run t --smoke                                # 3-update plumbing check of the trainer
```

The game build is not stored in this repository. `setup.sh` downloads it (1.2 GB) once into `work/` from `APK_URL`, by default
nirkt's copy (the link from nirkt's original `setup.sh`; not an official Null's Brawl host, so it may go away). To use
a copy you already have: `APK=/path/to/nb_68.279_release_7c5c5152.apk ./setup.sh`. Either way its
`lib/arm64-v8a/libg.so` must match `engine/native/LIBG_SHA256`, or `setup.sh` stops before anything runs it. `./setup.sh --no-apt` skips system packages, `--no-python` skips
the venv. `TORCH_INDEX_URL` picks the torch build (for example ROCm or CPU wheels).

## Updating

`./update.sh` (from the repo root) brings a checkout to the latest `main` and rebuilds what changed: README "Updating".
`./update.sh --check` also runs the self-checks.

## What is in engine/

One tree of nirkt's code (`engine/NOTICE.md` says which file came from which repo):

| Folder | What | From |
|---|---|---|
| `engine/native` | Battle host: `loader` (host binary sources), `qemu` (patched `qemu-aarch64` build), `glhost`, `payloads`, `LIBG_SHA256` | [nirkt/bulletlabels](https://github.com/nirkt/bulletlabels) @ `52184b2` |
| `engine/py` | `nbpc` (instances, observation encoding, `MAEnv`, camera rules), `state2.py`, `dumps.py` (bulletlabels' `vendor/`); `models4.py` (network blocks, masked log-prob / entropy) and nbrl-env's other `py/` scripts | bulletlabels; [nirkt/nbrl-env](https://github.com/nirkt/nbrl-env) @ `7ff57bc` |
| `engine/train` | nbrl-env's example training loop | nbrl-env |
| `engine/labeller`, `framegen`, `debug`, `data`, `docs`, `tests`, `bl.py` | bulletlabels' vision-label tools (not used by the sim) | bulletlabels |
| `engine/patches` | This project's changes, listed below | this project |

Changes made to nirkt's code, all recorded in `engine/patches/`, listed here in the order `engine/patches/series` replays
them. The first four were already in the tree when it was folded into `engine/` (their paths are bulletlabels'); from
`gadgets_dash_heal.patch` on, each patch is relative to `engine/` and applies on the tree the one before it leaves.
`engine/patches/check_chain.sh` (also run by `./update.sh --check`) replays the series on the fold commit and compares the
result with `engine/`:
- `training_round.patch`: team groups, summons and area effects in the observation, per-instance map folders,
  teammate respawn.
- `fair_view.patch`: camera view window (measured trapezoid, per-episode zoom, teammates never bush-hidden).
- `live_state.patch`: live map tiles in `F_MAP` and the observation grid (a destroyed wall / bush reads as open),
  area effects' data id in item feature 5 (obs_v5 looks up radius and kind), power cubes lost at a team knock-out.
- `gadgets.patch` (issue #3, a diff on top of the three above): per-player gadget state in the response (`NbeResp`
  `gad_*`, mirrored in `nbpc/proto.py`) and the host's own gadget activation in `native/loader/gadget.c`, which
  `env.c` `gadget_input` tries first. It implements dash gadgets (the native charge mover, through `env.c`
  `env_dash_start`) and heal-over-time gadgets (Bibi, Byron; ticked from `env.c` `pre_snapshot`), with 3 uses per
  battle (unlimited since `guessed_numbers.patch`) and the game's own cooldown. Every other gadget still reads as not usable.
- `gadgets_dash_heal.patch` (issue #3, a diff on top of the fold's tree, which held an earlier `gadget.c`): the part of
  `gadgets.patch` that landed after the fold into `engine/`: `gadget.c`'s DASH and HEAL kinds, `env.c` `gadget_tick`,
  `env_dash_start` and `env_obj_by_id`. `gadgets.patch` above is the whole gadget work against bulletlabels' paths; this one
  is the step the chain replays.
- `charge.patch` (issue #5, a diff on top of `gadgets_dash_heal.patch`): the charge supers in `native/loader/env.c`. The skill's
  ChargePushback after each contact hit (the game's knockback 0xb49834), Bull's straight lane that breaks walls and bushes
  up to the first unbreakable tile, El Primo breaking the tiles around his landing, trail areas (Stu, Berry, Trunk)
  through the game's own per-tick spawn, Crow's knives at take-off and landing, the end-of-charge area (Bull, Nori,
  Ollie, Damian), and env zones for the two area types the client never applies: Berry's paint (damage to enemies,
  heal to allies) and Damian's arena edge (knockback toward the side an enemy started on). `--native-charge 2` keeps
  only the movement.
- `hypercharge.patch` (issue #4, a diff on top of `gadgets.patch`): the hypercharge card on request (`NbeDiv.hyper_mask`,
  put in the player config by `offline.c`), activation by `NbeAction.fire` 4 through libg's own activation, and in
  `native/loader/hyper.c` the parts the client build lacks: the drain to 0 over 5 s, the end, and the speed / damage /
  shield buffs from `characters.csv` (`env.c` `rec_move` / `my_root`). State in `NbeResp` `hyp_*`, mirrored in `nbpc/proto.py`.
- `hypercharged_supers.patch` (a diff on top of `hypercharge.patch`): libg's `Character::isOvercharged` (0xb35bf0, a
  `return false` in the client build) answers true while a brawler's hypercharge is on, so the game's own skill code uses
  the `Overcharged*` columns of `skills.csv`; where `characters.csv` has an `OverchargedUltimateSkill` (7 brawlers; the
  game builds it as the brawler's third skill instance) it takes the super's place while hypercharged (`hyper.c`
  `swap_ulti` / `hyper_unswap`). Meg's mech takes Meg's card. `NbeResp` `hyp_supers` / `hyp_super_id` count the supers cast
  while hypercharged (`python -m super_audit --hyper`).
- `supers.patch` (issue #6, a diff on top of `gadgets.patch`): supers whose effect the client libg compiles out, in
  `native/loader/superfix*.c` (status-effect store, areas, summons; `NB_SUPERFIX=0` turns it off).
- `status_movement.patch` (issue #19, a diff on top of `supers.patch`): speed boosts and slows from statuses in the mover
  (`env.c` `rec_move`), damage boost / reduce in `my_root`, stuns (projectile `StunLengthMS`, stun and silence areas,
  Bo's stun trap) through libg's stun counter, silence, `CcImmunity`, and Draco's weapon swap on mount
  (`native/loader/superfix_cc.c`; `NB_SUPERFIX_CC=0` turns the stuns, silence and swap off). `python -m status_check`.
- `showdown.patch` (issue #21, a diff on top of the others): Showdown rules the client build lacks. `native/loader/env.c`
  `elimination_tick` ends a battle with teams when one team is left (`NbeResp.winner` = that team's lowest-index player);
  `env.c` mirrors each brawler's power cubes into character `+0x874`, so libg's own death drop (inside the damage root)
  drops min(cubes / 3 + 1, 5) cubes, 2 at most for a trio group, as Trio Showdown does; a respawned teammate comes back
  after 17 s (`RespawnSeconds`) with 3 s of spawn protection. `python -m showdown_check` checks it live.
- `obs_invisibility.patch` (issue #19, obs v5.9, a diff on top of `status_movement.patch`): the observation encoder
  (`native/loader/encode.c`) leaves out an invisible enemy brawler farther than its reveal distance (1200; "full"
  invisibility: any distance) from the enemy rows and grid channel 5; `env.c` `invis_reach` reads the status
  aggregate and Leon's super (broken by his attack).
- `area_gadgets.patch` (issue #3, a diff on top of the patches above): `gadget.c`'s AREA kind (published as SPAWN), the
  gadgets that only drop their area at the brawler (Barley, Poco x2, Tick, Shade, Trunk), spawned with libg's
  `0xb35c40` after the row's ActivationDelay. `python -m super_audit --gadget` checks their effects.
- `star_probe.patch` (issue #20, a diff on top of the others): `native/loader/star.c`, the star power probe. With
  `NB_STAR_PROBE=1` it counts the config lookups 0xc34be0 / 0xc34c6c / 0xc34d10 per card type and logs them per battle
  (`offline.c` calls it at each build and tick); without it nothing is hooked. `python -m star_audit`.
- `showdown_leftovers.patch` (issue #21, a diff on top of the others): the storm's ramp starts after 1 s in Trio (5 s in
  Solo / Duo) and healing inside the gas is halved (`env.c` `gas_tick`; `NB_GAS_RULES=0` restores the phone agent's storm);
  the Meteors and HealingMushrooms event modifiers as env tick jobs in `native/loader/showdown_mods.c`, off unless
  `NB_SD_MODIFIERS=3,5`; WallSpawn areas place every tile closer than their Radius (Sprout: a plus of 5, Rosa's Grow Light:
  3x3) and bush-grow areas grow bushes (`spawnfix.c` `wall_ring`). `NB_SD_DBG=1` logs storm hits and events.
- `gadgets_batch2.patch` (issue #3, a diff on top of `area_gadgets.patch`): more kinds in `gadget.c`. The gadget's own
  skill fired as its projectile(s) through libg's projectile spawn `0xb78190` (SHOT, published PROJECTILE) or as its area
  (Bull's Stomp, 8-Bit's Extra Credits); repeat_shot / spin_shoot volleys of the row's CustomObject projectile (off in
  `repeat_spin_off.patch`, rebuilt from the game data in `repeat_spin_rebuild.patch`); items
  through the item factory `0xb55684` (Bolt, Gale); R-T's super charge (new `NBE_GAD_SUPER`, mirrored in `nbpc/proto.py`);
  instant heals through libg's heal `0xb41554` (Kit, Kenji). Eight rows that classify but showed no effect live are masked
  (`gadget.c` `g_masked`). `python -m super_audit --gadget [--gadget-slot 1]` and `python -m gadget_check` check them.
- `hyper_supers_fix.patch` (issue #32 item 3, a diff on top of `hypercharged_supers.patch`): `hyper.c` steers homing
  projectiles (TravelType 4: the client build leaves their target position at 0,0; this changes every homing shot, not only
  hypercharged ones), takes the overcharged list for AttackPattern 11's per-attack projectile (Lumi) and the Attack
  handler's summon (Pam), and heals with a hypercharged brawler's Heal areas (Pam); `superfix_moves.c` gives Blink's
  Damage enter area the scaled damage (Gigi).
- `star_card_hits.patch` (issue #20, a diff on top of `star_probe.patch`): `star.c` also logs, for every lookup hit, the
  card that answered and the player slot whose config it was (`[star] h` lines), so `star_audit` counts a card as read
  only when it answered itself, not when another card of the same Type did.
- `trio_respawn_gas.patch` (issue #22, a diff on top of `showdown_leftovers.patch`): a brawler in a group of 3 that
  respawns on a gas tile gets no spawn protection (`env.c` `respawn_tick`; `NB_GAS_RULES=0` off). `NB_SD_DBG=1` logs
  every respawn's gas / protect decision.
- `broken_supers.patch` (issue #32 item 5, #6 / #5, a diff on top of the others): normal supers whose server half is
  compiled out. `env.c`: Moe's dive (charge type 22; the folded change to DiggerDrill at 0xb3eae0 / 0xb3eae4 goes to
  `dig_change`, which sets the drill timer and spawns the surfacing hit) and Bonnie's landing hit (type 16, `charge_land`).
  `superfix.c`: Lou's Slippery area deals its damage once a second. `superfix_moves.c`: Kenji's cross slash (area type
  38) and the area of a ChangeCharacter super (Bonnie's return to Clyde, `bl` at 0xb7d010). `superfix_status.c`:
  `superfix_status_cancel` ends Kenji's hide at the slash.
- `guessed_numbers.patch` (issue #22, #32 item 7, a diff on top of the others): numbers checked against the game data and
  public sources. Gadgets have no per-battle use limit, only their cooldown, as in the live game since February 2025
  (`gadget.c` `GAD_USES`; `NB_GAD_USES=3` restores 3 uses). The meteor's warning and the mushroom's growth take 2.5 s,
  the ExplosionSpawn / HealingSpawn areas' TimeMs (`showdown_mods.c`). The other changes are source comments next to
  the numbers that stay guesses (`notes/issue22.md`).
- `status_leftovers.patch` (issue #19 leftovers, a diff on top of the others): `superfix_status.c` answers libg's
  compiled-out reload query 0xb38e04 (statuses' DecreaseReloadTimePercent: Starr Nova's hypercharged super) and
  lifesteal query 0xba3258 (LifeSteal / SourceLifeSteal: Starr Nova's super), keeps the Taunt / Fear flags of a
  character's statuses (`superfix_status_taunt`), and runs area types the apply drops: SmokeScreen (1, hides the owner's
  team inside, Sandy), DamageBoost (10), Heal without pushback (3), HealRegen (17), Cleanse (23), ExtraSuperCharge (31),
  Enemy / AllyChargeSuper (26 / 29). `env.c`: a taunted character walks at the source and a feared one away from it,
  for the policy's actions (`apply_actions`) and the native AI (`rec_move`), and neither attacks (`my_skill_block`).
  `superfix_cc.c` logs the taunt counters.
- `meg_mech.patch` (issue #32 item 5, a diff on top of the others): Meg spawns in her mech and the eject at
  0 HP is server code. `env.c` `mech_pop`: when the mech reaches 0 HP in any damage path, the client's own eject 0xb95364
  makes her small Meg (no kill, no duo / trio knock-out, super reset, no other hit that tick); knocked out as small Meg
  she respawns in her mech (`respawn_tick`). `hyper.c` `hyper_char_changed`: a running hypercharge follows any character
  change. `python -m charge_check` scene 5.
- `split_and_paint.patch` (issues #6 / #5, a diff on top of `meg_mech.patch`): R-T's split and Berry's paint.
  `superfix_moves.c`: the partner getter 0xb392d4 (compiled out) finds R-T's legs and the legs' head, and the host runs his
  Brawler_Splitter component tick 0xb9c42c, which libg never calls: while split his weapon is the legs' Eat Static (both
  blast when he attacks, client code) and he walks +100 faster (the stub 0xb5901c at that call site only, through
  `superfix_status_speed`); his second super puts him where his legs stand, removes them and heals him by 1000
  (SplitterLegs_ulti Value3); legs whose head is knocked out go too. `superfix_cc.c`: the weapon swap takes R-T's call
  site. `env.c`: Berry's paint (DamageScaleType 4) is a percent of his main attack Damage (660 damage / 330 heal per second
  at power 1, x2 at power 11) and his dash heals the teammates he passes by the skill's Damage. `python -m charge_check`
  scenes 4 and 6.
- `status_final.patch` (issue #19 final, a diff on top of `split_and_paint.patch`): `superfix_cc.c` applies Stun, Silence
  and HpBasedStun areas (Meeple's RageQuit, longer the less HP she has) with libg's own target test (circle, InnerRadius
  ring, RequireLineOfSight through the tile map's line test: Fang's sweep) and swaps Angelo's weapon to its SecondarySkill
  inside his SwitchSkill area. `superfix_status.c` runs more area types the apply drops: ChargeSuper and GiveUlti (Max's
  hypercharge), EnragerOverchargeSuper (Edgar: reload and super charge), BulletSpin (Darryl), HotAndOverheals (Pam's
  turret, as Hot). `superfix.c`: Max's hypercharged drinks to each teammate, and a summon's own AreaEffect (the turrets'
  heal, 8-Bit's booster, ...), which no client code spawns. `spawnfix.c`: Meeple's and Damian's wall areas. `gadget.c`: Fang's
  sweep, Painter's push and Meeple's RageQuit are AREA gadgets. `env.c`: Edgar's super charge percent. `python -m status_check`
  scenes 12-20.
- `heal_scale.patch` (issue #22, a diff on top of `status_final.patch`): heals at power 11, like damage (the owner's clip:
  Pam's turret +1400 a second at 10000 hp). `nbhost.h`: `P11_SCALE` 2. `env.c` hooks the area create 0xb2aefc: a heal
  word from power-1 numbers is x2 (not DamageScaleType 2 of a brawler, already a percent of power-11 hp; `NB_HEAL_SCALE=0`
  off). `superfix.c`: Pam's turrets heal 14 % of Pam's max hp a second (the clip; the data's 10 % of the turret's own hp
  gave 304), Poco's super heal x2. `superfix_status.c`: status Healing x2. `superfix_moves.c`: R-T's rejoin heal x2.
  `python -m status_check` scene 16. Notes: `notes/issue22.md`. Also (#6) Bonnie's hypercharged teeth: `spawnfix.c` starts
  BulletExplosion bullets BulletExplosionBulletOffset units from the centre (a ring; `NB_SPAWNFIX_OFFSET=0` off), and
  `env.c` charge_land gives the DamageScaleType 4 chain its Damage % of the skill's Damage (`notes/issue6-leftovers.md`).
  And (#19) `superfix.c`: a summon area of DamageScaleType 1 / 3 on a summon without that skill is made with type 0 (8-Bit's
  booster crashed the host; `notes/issue19-final.md`).
- `gears.patch` (issue #51, a diff on top of `heal_scale.patch`): two gears per player (`gear_boosts.csv`, ids 62xxxxxx)
  from the RESET's `div.gear` into the player config (+0x18 / +0x20, `offline.c` -> `gear.c` gear_equip: libg's own
  "allowed for this brawler" test, else `div_err`). `battle_fix.c`: the character's gear instances for every gear kind
  (were speed and regen only), so libg's own readers run (health regen, super charge, gadget cooldown, ...). `gear.c`
  re-implements the compiled-out ones: damage below 50 % hp and the 900 shield (`env.c` my_root), speed in bushes
  (`env.c` rec_move), reload (`superfix_status.c`); `NB_GEARS=0` turns those off. `NbeResp` gear_* fields.
  `python -m gear_check`. Notes: `notes/issue51.md`.
- `repeat_spin_off.patch` (issue #54, a diff on top of `gears.patch`): `gadget.c` no longer publishes the REPEAT / SPIN
  kinds (repeat_shot / spin_shoot rows with a projectile: Fang's Mines, Dynamike, Leaper, Gene, Barley's HealPotion,
  Bea, Darryl, Amber): they fired N copies of the main attack at full damage and range, not the game's numbers, so they
  publish kind NONE until redone from the game data (the code is kept under `#if 0`). Piper's Auto Aimer is redone as
  the AUTO AIMER kind (PROJECTILE): one PiperHandgunProjectile at the nearest enemy within the row's Range (7 tiles),
  main attack Damage x CustomValue1 % (90), refused with no enemy in range; the push is the projectile's own.
- `hyper_piper_bombs.patch` (issue #56, a diff on top of `hyper_supers_fix.patch`): Piper's hypercharged super dealt 0 damage.
  While hypercharged, libg drops its overcharged box of bombs (items.csv rows 145 / 146, `OverchargedBomb`) where `env.c` only
  exploded `PiperdefBomb`: `sf_bomb_state` explodes both (LEAP_BOMB), `encode.c` gives the hypercharged box and bomb item
  feature 4 like the normal ones, `superfix_items.c` skips `OverchargedBomb`'s TriggerAreaEffect as it does BOMB_ITEM's.
- `hyper_supers_all.patch` (issue #56, a diff on top of `hyper_piper_bombs.patch`): hypercharged supers that ignored their
  `Overcharged*` data or card values. `hyper.c` `my_card_value` answers libg's card-value stub (0xb5281c) from the
  hypercharge card for the card types whose libg call sites apply it, and the host applies the ones libg never reads (pets,
  Griff's extra note, Lumi's side blasts, Colette's spirit hit, Berry's extra scoops); `env.c`: El Primo's negative
  ChargePushback pulls the hit enemies to the landing point, the charge contact applies the skill's
  OnChargeHitStatusEffect (Trunk); `spawnfix.c` chains on a recorded hit (Bea, Bibi) and Griff's notes return;
  `superfix*.c`: same-area damage spacing for ChargeSuper (Max), StunTicks areas (Mico), an ownerless pet area takes its
  summoner (Tick). `python -m super_audit --hyper`.
- `desc_audit.patch` (issue #55, a diff on top of `repeat_spin_off.patch` and `hyper_supers_all.patch`): gadgets made to match the game's own description
  (`python -m desc_audit`). AREA gives the row's ShieldPercent for ShieldTicks (Tick's shield before the burst) through a
  new `superfix_status.c` zone, `superfix_status_shield`; SHOT fires extra waves for the cards in `g_waves` (Colt's
  Gunslinger_Reload: two shots); Barley's healing potion (REPEAT fires it as main-attack damage) joins `g_masked`;
  `superfix_cc.c` gives Meeple's RageQuit its knockback (PushbackStrength, scaled like the stun) and lets it run under the stun.
- `gadget_damage.patch` (issue #55 follow-up, a diff on top of `desc_audit.patch`): gadgets that ran without the damage
  their data or text names. Fire 3's `super_dist` sets where a thrown gadget lands (`gadget.c` aimed_range, at least 300 u;
  Griff's coin shower); a SKILL AREA with AreaEffectFollowType 1 stays at the brawler (8-Bit's Extra Credits); ITEM gives
  the item the main attack's Damage x CustomValue1 % (Belle's trap); Gale's tornado joins `g_masked` (this libg has no
  WindWall push). `python -m super_audit --gadget`.
- `repeat_spin_rebuild.patch` (issue #54 redo, a diff on top of `gadget_damage.patch`): `gadget.c`'s REPEAT kind (published
  PROJECTILE) rebuilt from the game data for the repeat_shot / spin_shoot rows with a CustomObject projectile (Piper's
  stays AUTO AIMER): ActiveTicks / CustomValue1 shots, one every CustomValue1 ticks; spin turns CustomValue2 degrees a shot,
  range CustomValue4, main attack Damage x CustomValue3 %; repeat main attack Damage x CustomValue2 %, by SubType (1: one
  shot per target within Range, Barley's potion at allies with a Hitpoints x |CustomValue2| % heal; 2: Bea's bees turned
  360 / n; 4: Amber's |CustomValue3| flames around her; 5: Mico's |CustomValue3| at the nearest enemy in Range). Barley's
  potion and Gene's homing hand leave `g_masked`; so does Gale's tornado (the WindWall item plus `env.c`'s repel zone,
  `env_repel_zone`). Darryl's spin, Fang's popcorn, Bea's bees and Amber's flames run the same code but stay in
  `g_masked`: their shots fly but do not work (Darryl's stop ~1280 u out and hit only there, Fang's kernels never pop,
  Bea's bees and Amber's flames spawn at the map origin instead of circling the brawler). `python -m desc_audit`, `python -m super_audit --gadget`.
- `hyper_desc_match.patch` (issue #56, second wave, a diff on top of `hyper_supers_all.patch`): hypercharges made to do what
  their descriptions (texts.csv `TID_*_OVERCHARGE_DESC`) say, where the effect lives in the card's or a component's code:
  `superfix_status.c` (Pierce's marked shots and second wave, Najia's snakes, Meg's mech deploy, Alli's boost, dash-end
  cancels, Sandy's areas), `env.c` (Bolt's wall pass, Piper's tile breaks, Fang's charge through walls, the charge-end event,
  Alli, Stu, Leon), `hyper.c` (Carl's trail, Gus's spirits, Alli's card 319, Melodie, Ruffs, Poco, Shade, Kaze),
  `spawnfix.c` (a weak call from `on_explode`: Gus).
- `split_extras.patch` (issue #6, a diff on top of `hyper_desc_match.patch`): the rest of R-T's split. `env.c` `split_link`: when his
  legs reach 0 HP in any damage path, his head dies too, hit by the same attacker through the damage root without the
  damage modifiers (one kill credit, counted on the head's hit and never on the legs; the attacker's super charge is put
  back; a storm death of the legs is the head's storm elimination); a knocked-out head (duo / trio) takes his legs with
  him; `split_gas`: the storm hits the legs, 20 % of their max HP a second [?]. `superfix_moves.c`: the split head walks
  over water (canWalkOverWater 0xb51200; `env.c` raycasts his joystick target past water). A rejoin onto a blocked spot, a
  head left on water after his legs are gone, and a teammate respawning on a split head's water spot are moved to the
  nearest walkable spot (100 u rings up to 900 u [?], then the nearest walkable tile of the map). `python -m charge_check`
  scene 6 and its storm battle.
- `hyper_unmodelled.patch` (issues #65, #66, #67, a diff on top of `split_extras.patch`): the hypercharges and supers the host
  could not model (Gray's portals, Kit's attach, Buzz's grapple, Mr. P's porters, Sirius's shadows, TravelType 8 circling,
  Grom's diagonal walls, Pam, Cordelius, Lou, Amber, Moe, Jae-Yong, Carl's trail) and Squeak's blomb (`superfix_items.c`).
  `NB_SPAWNFIX_ANGLE=0` and `NB_AUTOCHARGE=0` turn off the angle offset and the auto charge. `python -m super_audit --attack`.
- `gadgets_batch3.patch` (issue #46, a diff on top of `hyper_unmodelled.patch`, the whole chain above): `gadget.c`'s NEXT
  kind (published STATUS), the next-main-attack gadgets (`next_attack_change`): the accessory getter 0xb422c8 (a stub)
  replaced so libg arms the modifier and runs its own SubType branch, the "modifier used" stub 0xb27cfc hooked to clear it,
  0xb78c28 hooked for SubType 2 / 33's enemy status, and `gadget_root_post` (called from `env.c` my_root) for the hit
  fields the client leaves to the server (sleep, Pam's ammo sink). A readiness test per kind (no fire while a modifier is
  pending), the skill gadgets' cooldown from the skill's BonusSkillCooldown, six more masked rows (Squeak's next-attack
  range is not one of them: it works since `superfix_items.c` makes his blobs blow). `superfix_cc.c`: `superfix_cc_stun`
  returns whether the stun was applied (one function for `superfix_moves.c` and `gadget.c`).
  `NB_GAD_NEXT=0` turns the kind off. Batch 2: `gadget_self.c` (new) for the gadgets that act on the brawler itself
  (published STATUS, Hank's and Lou's SHIELD): statuses in superfix's store (the card's row or a synthetic one), Draco's
  Last Stand and Trunk's damage inversion (`gadget_root_pre`, from `env.c` my_root), CancelOnDamage and Surge's ammo,
  Sandy's sleep, Tara's and Buzz's bush vision (`gadget_vision`, from `env.c`'s bush hiding); `gadget.c`: Meg's heal (in
  her mech), Byron's ammo cost, Buster's heal area, Buzz's buoy (BUOY, SUPER; `superfix_moves.c`'s grapple asks
  `gadget_buoy_nostun`, so the torpedo after a buoy does not stun), Kenji's percent and window the right way round;
  `superfix_status.c`: the statuses' UltiChargeBoostPercent in `superfix_status_charge_pct`. `NB_GAD_SELF=0` turns the
  SELF kinds off; `python -m status_check --battles 5,6,7,8`. Review fixes: the gadget table cleared when a battle is
  built, the accessory getter only for the brawler's own NEXT gadget, readiness refreshed before each response (Byron's
  counting his queued attacks), Shelly's and Colette's 3 shots per cooldown, Willow's dive no longer invisible, Hank's
  slow masked, the skill Cooldown fallback read as ms. `desc_audit.py` reads the new kinds as the game's own data
  (next, status) or a shield. Notes: `notes/issue46.md`.
- `no_trains.patch` (a diff on top of `gadgets_batch3.patch`): `NB_NO_TRAINS=1` skips libg's creation of Survival651's
  trains (`env.c` `no_trains`, the call at 0xc2f570). They are invisible to the observation but stop shots; off by default,
  which keeps them.
- `bolt_overdrive.patch` (a diff on top of `no_trains.patch`): Bolt's super gets the speed (+20 %, RockSpeedUpMovement) and
  the damaging trail (RockUltiTrail) of his Brawler_Rock component, whose tick 0xb99070 is a bare `ret` (`superfix_status.c`
  `rock_tick`, while the super's 80-tick self status is on him; the trail spacing copies Carl's 0xba1028 [?]).
- `facing_sync.patch` (a diff on top of `bolt_overdrive.patch`, from nirkt's nb_gpu_compositing 116e3c4): brawlers turn to
  their aim / walking direction in rendered frames (`env.c` `facing_sync` copies the simulation's facing +0x324 and walking
  direction +0x320 into the client's characters, which the offline snapshot never sends). Rendering only; off unless
  `NBHOST_FACING=1`, which `policy_video.py` sets (docs/RECORDING.md).
- `repeat_masked.patch` (issue #63, a diff on top of `facing_sync.patch`): the four REPEAT gadgets that stayed in
  `g_masked` work and are unmasked. Darryl's spin recharges his super by CustomValue6 / 4000 of it per enemy hit
  (`gadget.c` `gadget_root_post`); Bea's bees and Amber's flames (TravelType 8 projectiles) get the circling angle (+0x454)
  and flag (+0x415) that libg's own circling spawn sets, so `hyper.c` `circle_travel` spaces Amber's flames on their ring;
  Bea's bees, which have no ring radius, spiral out from her (`circle_travel`, radius Speed x time, one turn per
  SteerLifeTime [?]; only for REPEAT gadget shots, so R-T's radius-less hypercharge lasers keep their old path);
  `superfix_items.c`'s FUSE_TYPES mask had a wrong constant that left out item type 25, so Fang's popcorn mines (and
  Tick's ClusterMine) now pop when their fuse runs out. `NB_REP_DBG=1` logs the path and hits of each REPEAT shot fired
  one at a time (not Mico's volley). `gadget.c` `targets()` no longer reads an unset distance (it crashed Mico's gadget
  and could drop Gene's nearest target). Notes: `notes/issue63.md`. `python -m super_audit --gadget`, `python -m gadget_check`.
- `star_powers2.patch` (issue #47, a diff on top of `repeat_masked.patch`; first recorded on top of `gears.patch`, re-recorded on main): `native/loader/starfx.c` re-implements star power cards
  whose reader is compiled out of libg, from the card's own Value columns (`cards.csv`, read from the card at +0x110):
  damage taken (-V1 %, below an hp line, at full hp) and damage dealt (to a target at low hp, after a kill) in the damage
  root `env.c` my_root (before the gear shield), a kill hook in `record_event` (every damage path ends there), double
  reload below an hp line (`superfix_status.c` my_reload_pct), a heal every V2 ticks and a move speed below an hp line
  (`env.c` rec_move; an hp-line change re-sends the move). `NB_STAR_FX=0` turns them off; `NB_STAR_VT=1` logs the calls of
  libg's lazy init 0xb2fe44 (notes/issue47.md). `NbeResp` star_* fields (card, effect, counts). `python -m star_check`.
  Notes: `notes/issue47.md`.
- `masked_seven.patch` (issue #64, a diff on top of `star_powers2.patch`): the last seven masked gadgets work and are
  unmasked. `gadget.c`: a SHOT gadget's projectiles carry the skill's summon or item the way libg's attack path arms them
  (`arm_shot`: 0xb703c8 / 0xb79130, which the plain spawn 0xb78190 skips), so Bo's totem, Leon's smoke, Starr Nova's fly
  area, Spike's cactus and Damian's microphone appear where the shot ends; a skill with UseWeaponAmmo (Frank's pull,
  Shelly's Clay Pigeons, ...) needs and spends one ammo bar; the REWIND kind throws Max's bolt (whose end spawns its
  SpeedyRewindArea) and, when the area runs out or at a second fire (the reactivation; no cooldown while the rewind is
  pending), teleports her back to it and restores her HP at the throw. `superfix_moves.c`: `superfix_teleport` and
  `superfix_valid_spot` (a walkable spot). `superfix_status.c`: a Levitation status from an area sets libg's levitating byte (+0x9b0), so
  enemy shots pass through Starr Nova's floating teammates; a summon's area with a Refreshable ally status re-applies every
  tick; Bo's ExtraSuperCharge area adds +CustomValue % to the charge of each hit while inside. `superfix_items.c`: a pick-up heal item (type 72)
  gives its StatusEffectAlly to whoever picks it up. `superfix.c` / `env.c`: the summon-area table is emptied when a new
  battle is built (character ids restart; an old entry kept a new summon from getting its area). Frank's and Griff's masks were
  stale (both already worked). Notes:
  `notes/issue64.md`. `python -m super_audit --gadget`, `python -m gadget_check`.
- `summons_dashes.patch` (issue #46 batches 3b and 4, a diff on top of `masked_seven.patch`): `gadget.c`'s SUMMON kind
  places a spawn row's characters.csv summon with libg's summon factory 0xb56e00 (Penny's barrel, Bea's honey pot, Grom's
  watchtower, Janet's speaker, Stu's booster and Leon's clone at the brawler; Tara's shadows, Charlie's spiders and Ruffs'
  sandbags CustomValue1 of them CustomValue2 out; Tara's go after CustomValue3 ticks, Ruffs' get CustomValue4 % of his max
  HP; Grom's tower answers the bush hiding through `gadget_summon_vision`), and Rico's Type 76 row is a SHOT (libg bursts
  the container). The CHARGE kind runs a gadget's Charge skill (Wendy, Glowy, Bolt, Brock, Max, Shelly; Angelo's
  activate_skill) through `env.c`'s new `env_charge_start`: the native charge with the skill's ChargeType (jumps and
  flights straight over walls), no super slot or contact damage, the skill's areas at take-off / landing, its
  ActivationSelfStatusEffects (Max's shield) and Reload flag (Shelly). DASH rows get their AreaEffect at the start (Maisie's
  stun) and SubType 3's ammo (Clancy), and DASH / CHARGE are not ready mid-charge. `superfix.c`: a summon's damage area
  takes the summoner's weapon Damage and its Dot area hits every 20 ticks (Janet). Notes: `notes/issue46_b34.md`.
  `python -m super_audit --gadget`, `python -m gadget_check`.
- `bot_level.patch` (a diff on top of `bush_attack_reveal.patch`): `NB_BOT_LEVEL=0..4` pins the native AI's bot level
  (`env.c` `bot_level_apply`, after every build: sim+0x11c, every player's +0x1ac = -1, the dynamic adjuster off). Unset:
  the account's level (2). The level sets the AI's re-plan interval (level 2: 20 ticks, 3: 10, 4: 6) and, at 0 / 1, a
  70 / 50 % chance to skip a targeted attack on a brawler without the AI. Notes: `notes/native_bot_level.md`.
- `botfx.patch` (a diff on top of `bot_level.patch`): `native/loader/botfx.c` (new, in `build.sh`) makes the native bots
  harder and more human-like for training, every knob an `NB_BOT_*` env var, off by default: the safe ring, dodging, bush
  shots, guarding mates, retreating, finishing weak enemies, lead aim; more damage / HP / super charge / speed, bush vision,
  a faster re-plan; profiles `NB_BOT_PROFILE=human|hard|brutal`; `NB_BOT_MASK` picks the players; `NB_BOT_DBG=1` logs
  behaviour counters. Hooks in `env.c` (rec_move, my_skill_block, my_root, my_charge, pre_snapshot, apply_teams). `nbpc`:
  `Instance.env_extra` and `MAEnv(inst_env=)` (per-instance env, for `--native-profile`). Notes: `notes/native_bot_level.md`.
- `trio12.patch` (a diff on top of `botfx.patch`): a real 12-player Trio Showdown battle (4 teams of 3, game mode variation 38). A RESET
  whose `div.location` is a `TrioShowdown` location (`SurvivalTrio*`, e.g. `SurvivalTrio1`) is accepted on the Solo PLAY battle
  (`env.c` `div_reset`); libg then builds 12 players in teams 0..3 (players 3k..3k+2 = team k), `env.c` `trio_spawn` puts each team
  on a random triple of the map's `3` spawn tiles, the 12 tiles grouped by distance (a team's 3 tiles need not be in a row; libg leaves
  the players at (-150, 150) offline), and the Showdown rules that checked
  variation 6 also run for 38 (`env_tick_leave`, `offline.c` `my_player_ctor` roster pinning, `sd_group_size` from libg's teams,
  respawn on). `NbeDiv.team_hi` (`nbpc` `Div.team_hi`, `set_div`) carries the groups of players 10..15 of the `team_groups` encoding.
- `trio12_players.patch` (a diff on top of `trio12.patch`, `engine/py/nbpc` only): the battle's player count n (10, or 12 for a
  `TrioShowdown` location) instead of a fixed 10: `maenv.py` `s.nplayers` (the present players of the reset response) gives the
  default rank n and the place (n - rank) / (n - 1); `diversity.py` `players_of(location)`, `expected` / `check_battle` /
  `save_battle_map` read n players. The observation and the host's `encode.c` (`nalive / 10`, not read by `obs_v5`) are unchanged.
- `summon_spawn_hit.patch` (issue #81, a diff on top of `star_snappy.patch`): a summon's scaled Dot / Damage area (Janet's
  speaker) deals the summoner-scaled damage on its spawn hit too, not the row's raw value (`superfix.c` `superfix_summon_area`).
- `bolt_ramp_ram.patch` (a diff on top of `summon_spawn_hit.patch`): the rest of Bolt's Brawler_Rock component (`superfix_status.c`
  `rock_tick`). His speed grows with the distance he drives, from 540 to the component's Values[0] 900 over 8 tiles [?], and
  is lost when he stands still for 2 ticks or jumps (`superfix_status_speed` scales the mover; the super holds it full).
  Moving into an enemy rams it once per contact for 540 [?] .. 760 by speed (power 1, x2 at power 11; no super charge), and
  his main attack (RockWeaponDamageBoost, +100 % damage) vents: a ram on every enemy in contact and more speed [?].
  `python -m bolt_check`.
- `kit_super.patch` (issue #113, a diff on top of `bolt_ramp_ram.patch`): Kit's super (`superfix_moves.c`): on an enemy a 1.5 s
  stun while he rides it (hypercharged: the stun with Kit free); on a teammate an 8 s ride healing 15 % of its max HP a second
  (25 % hypercharged); `env.c`'s charge contact hit skips teammates. `python -m status_check --battles 9`.
- `bonnie_launch.patch` (issue #113, a diff on top of `kit_super.patch`): Clyde's Star Launcher (charge type 16) flies a straight
  line over walls to the aim (`env.c` `native_charge_start`); Bonnie's Crash Test hits each enemy she passes once and knocks it
  back (`gadget.c`, `env.c` `env_dash_hits`). `python -m charge_check`.
- `colette_dash.patch` (issue #113, a diff on top of `bonnie_launch.patch`): Colette's super comes back to her start (`env.c`
  `charge_back`, ChargeType 10) and each pass takes max(PercentDamage % of max HP, Damage) through libg's percent function, so
  an enemy is hit out and back. `python -m charge_check --only colette`.
- `wendy_dome.patch` (issue #113, a diff on top of `colette_dash.patch`): Wendy's dome: DamagePercentRedirectToSource moves that
  part of a hit on her team inside it onto her generator (`superfix_status.c` `superfix_status_redirect`, `env.c` damage root);
  a refreshed status whose source is gone passes to the new source. `python -m status_check --battles 10`.
- `chuck_rail.patch` (issue #113, a diff on top of `wendy_dome.patch`): Chuck's super dashes him to his nearest post in line of
  sight. libg's route (the super's SecondarySkill ConductorUltiCharge) has no skill slot, so `env.c` `rail_dash` does it at the
  super input: a landed post of his within the dash's CastingRange (2000 u; any range while hypercharged) and not behind a wall
  starts the native charge to it along a straight lane (ChargeSpeed 3700, ChargeType 17) with env's charge contact (Damage 1750
  x2), spends the super and gives him UniquePropertyValue2 (50 %) shield until the charge ends; with none the post is thrown as
  before. `NB_RAIL=0` off. `python -m rail_check`.
- `berry_super.patch` (issue #113, a diff on top of `chuck_rail.patch`): Berry's attack puddle (PainterAreaEffect, HotAndDot,
  chained from the impact) acted on nobody: the area apply skips HotAndDot and `env.c`'s zones were made only for a charge's
  areas. `superfix.c`'s area tick hands each HotAndDot area to `env.c` `env_area_tick`, which gives one that no charge zoned a
  zone: 100 % of her attack's Damage a second to enemies (x2 power level), 50 % of that as a heal to teammates, its hits
  charging her super as the attack's hits do. `python -m berry_check`.
- `chester_super.patch` (issue #113, a diff on top of `chuck_rail.patch`): Chester's super is a new random candy each charge
  (`superfix_cc.c` `jester_*`). libg rolls his first super at spawn with its own picker (0xb5c588) and hands it to the
  change-skill stub for slot 1, which the host now honours; after each cast the next one (char +0x800, rolled by libg's picker
  so never the same twice in a row) takes slot 1 and the one after it is rolled. Strong Mint, whose Heal behaviour has no code
  in this libg, heals its Damage x2 over 3 s [?]. `NB_SUPERFIX_CC=0` off (with the stuns). `python -m chester_check`.
- `damian_super.patch` (issue #113, a diff on top of `chuck_rail.patch`): Damian's Mosh Pit (`env.c`'s EdgeCrossing zone):
  an enemy inside that hits a speaker takes the bounce damage (his Brawler_Gladiator component's Values[2], 800, x2 power
  level and cubes; TID_GLADIATOR_ULTI_DESC), through the damage root with his super charge kept; the ring is CustomValue
  (10) speakers, and a speaker that bounced an enemy brawler breaks and lets everyone cross there. Speaker HP (shooting
  them) is not modelled. `python -m damian_check`.
- `ash_super.patch` (issue #113, a diff on top of `damian_super.patch`): Ash's Rage meter (`superfix_status.c`
  `superfix_rage_*`, called from `env.c`'s damage root). libg keeps only the bar's decay and the client's level (min(2,
  3 x value / max)); the host fills it from his wave's hits on enemies, his rats' blasts and damage enemies deal him, empties
  it at his knock-out, scales his wave by the level as his KnightProjectile2 / 3 rows (150 / 200 %) and adds speed per level.
  Guessed from one source [?]: 145 a hit, 150 a rat hit, 125 % of max HP taken for a full bar, +50 u/s a level.
  `NB_SUPERFIX_STATUS=0` off (with the statuses). `python -m ash_check`.
- `clancy_super.patch` (issue #113, a diff on top of `damian_super.patch`): Clancy's token stages (`superfix_cc.c` `crab_*`).
  libg's token counter is server code, compiled out: every projectile of his (attack or super) that takes HP off an enemy
  brawler is a token (`env.c`'s damage root), and at characters.csv UniquePropertyValue1 / 2 (6 / 21) tokens his weapon and
  super slots get their rows' stage 2 / 3 (CrabWeapon2-3, CrabUlti2-3: two then four bullets, a longer then stronger super).
  Tokens are per battle (kept on a respawn). `starfx.c`: Recon (Crab_unique) starts him with its Value1 tokens, Pumping Up
  (Crab_unique_2) refills his ammo on a takedown. `NB_SUPERFIX_CC=0` off (with the stuns). `python -m clancy_check`.
- `doug_super.patch` (issue #113, a diff on top of `clancy_super.patch`): Doug's Second Serving and the HealAndDamage heal
  (`env.c` `life_mark`, `area_heal`; `hyper.c` `steer_target`). The client's revive setter (0xb5903c, called by the hot dog's
  hit, UniqueProperty 14) is a bare ret: `life_mark` keeps the mark (CustomUniquePropertyValue 40 ticks, 100 % HP) for a
  teammate of the thrower, and a marked brawler knocked out inside it is parked like a teammate respawn and comes back where
  it fell 20 ticks later [?] (no number for the "short delay"), with or without a living teammate. The homing steer turns a
  hot dog toward the nearest teammate (it chased enemies). HealAndDamage areas (Doug's ring, Berry's impact) hurt enemies but
  healed nobody: `area_heal` heals the owner's teammates inside by CustomValue % of the area's damage through libg's heal,
  which charges the owner's super (ChargeUltiFromHealing) [?] (the kind passed). `python -m doug_check`.
- `draco_super.patch` (issue #113, a diff on top of `clancy_super.patch`): two `env.c` fixes found measuring Draco. `my_charge`
  leaves the victim's own super charge from damage taken (libg's call returning at 0xb43498: characters.csv
  ChargeUltiFromDamage 240, a share of the victim's max HP) undivided by the power level and without the hitter's charge
  percent, so the tanks with 240 fill their super from 2.4x max HP taken (was 4.8x). `proj_pct` keeps a projectile's damage at
  100 % before DamageChangeStartPromille, so Draco's lance (200 / 200 from 700) doubles only at its tip (was over the whole
  flight). The mount's shield, flames, time and recast were right already. `python -m draco_check`.
- `gigi_super.patch` (issue #113, a diff on top of `draco_super.patch`): Gigi's Shadow Puppet (`superfix_moves.c`
  `blink_start`, `blink_tick`). Her blink hit every character (her teammates too) within 700 u of the arrival, the recast
  was another blink forward and the super was never spent (what swaps in her SecondarySkill, SkillChangeType 7, and spends
  the charge is compiled out). Now only a Damage area among the blink's two areas deals the scaled damage, through libg's
  area apply: none on arrival (DaredevilUltiNoDamageEnter), the hypercharged arrival does (DaredevilOverchargedUltiDamage);
  once the blink is idle the super instance runs DaredevilUltiReturn for 60 ticks (component Brawler_Daredevil Values 60)
  with the charge kept for the press; the return takes her back and its leave area (DaredevilUltiDamage) hits at the spot
  she leaves; after the return or the window the blink comes back and the super is spent. `starfx.c`: her star power A
  Helping Hand (Daredevil_unique_2, heal_on_blink) heals her by Value1 at power 11 (2400) at the blink (`starfx_blink`).
  `python -m gigi_check`.
- `glowy_super.patch` (issue #113, a diff on top of `draco_super.patch`): Glowy's glowbeam tethers (`superfix_status.c`
  `mender_tick`, `superfix_mender_hit`; one call in `env.c`'s damage root). His Brawler_Mender component (type 15) keeps the
  client's tether model, but the stubbed status manager drives it and its tick is never called: his beam only did its hit,
  to enemies and to teammates alike. Now a hit on an enemy brawler makes it his enemy tether, a hit on a teammate deals
  nothing and makes it his ally tether; every Values[2] (4) ticks in range (CastingRange x 100 + 2 x the projectile's Radius)
  and in sight an enemy tether deals Values[1] (110, power 1) and an ally tether heals Values[0] (90) x P11_SCALE (charging
  his super); a tether out of range or sight for the tether status's 30 ticks breaks, and all break when he loses control or
  is knocked out. Star powers and More Lumens are not modelled. `python -m glowy_check`.
- `gray_super.patch` (issue #113, a diff on top of `glowy_super.patch`): Gray's Dimensional Doors (`superfix_moves.c`
  `portal_tick`, `portal_pass`). A door that opened under him did not move him (he had to step off and back on) and the doors
  had no delays. Now his cast moves him to the far door at once (allies at his feet stay); the pair is then off for 1 s + 3 s;
  anyone standing in a door of a pair that is off and not cooling turns it on after 1 s, an on pair moves each character of
  its team that steps in, stays on 1 s after its first pass, then cools down 3 s (fandom's times, marked [?]: no data column
  has them); enemies are never moved. `starfx.c`: his star power New Perspective (DoorMan_unique_2, portal_healing) heals a
  character that goes through his doors (him at the cast too) by Value1 % (20) of its max hp (`starfx_portal`).
  `python -m gray_check`.
- `ziggy_storm.patch` (a diff on top of `gray_super.patch`): Ziggy's Fantastical Storm (`superfix.c` `storm_tick`, env.c's
  root). The storm projectile (TravelType 14, DamagesConstantlyTickDelay -1) hit every character in its 1500 radius on
  every tick (7800 HP in 8 ticks); its Dot area hit once at the spawn and never again. Now the projectile deals nothing
  itself; the area hits nothing at the spawn (DelayFirstTick), then the skill's damage once a second (700, x2 power level)
  while it lives; the storm moves at TravelTypeVariable 50 % of its speed while an enemy brawler is inside; the area ends
  with its projectile (followTargetGone, not before MinTimeMs). `python -m fury_check`.
- `surge_super.patch` (issue #113, a diff on top of `ziggy_storm.patch`): Surge's stage ladder (`superfix_status.c`
  `surge_tick`, `superfix_surge_*`; one call each in `env.c`'s charge start, `hyper.c`'s projectile spawn and `spawnfix.c`'s
  chain). His Brawler_PowerLeveler component (type 36) has a bare `ret` tick and the stage getter returns 0, so he stayed
  at 680 u/s with 2 splits after any number of supers; his shot also split at its range end, and both splits flew straight
  on (ChainSpread 0). Now each super (its jump's start) raises his stage, up to 3, lost when he is knocked out: stage 1 adds
  PowerLevelsSpeedBuff (140), stage 2 aims his shot 2600 u out (8.67 tiles, [?]), stage 3 splits it into 6 ([?]); the
  shot splits only on an enemy hit, its splits evenly round the circle from a right angle to the flight ([?] the server's
  rule). Not modelled: the hypercharge's extra stage, the reset on a goal / round end, immunity in the air.
  `python -m surge_check`.
- `meeple_super.patch` (issue #113, a diff on top of `ziggy_storm.patch`): Meeple. Her super's wall pierce (MeepleCheatArea 44)
  is libg's own and was already right: measured, her shots and her teammates' from inside the zone go through walls, an
  enemy's do not, and none after the zone's 10 s. Her star powers had no reader: Rule Bending (Meeple_unique_2) gives brawlers
  of her team inside the zone the card's 20 % faster reload (`superfix_status.c` `cheat_zone`, `starfx.c`
  `starfx_area_reload`); Do Not Pass Go (Meeple_unique) adds its 300 at the power level (600) to a hit of her projectile
  whose line from its start to the victim crosses environment (`starfx.c` `starfx_pierce_bonus`, from env.c's root).
  `python -m meeple_check`.
- `nani_super.patch` (issue #113, a diff on top of `ziggy_storm.patch`): Nani's Peep (`hyper.c` `on_travel`, `env.c`
  `guided_flying` / `env_steer_dir`). Peep (TravelType 5, HomeDistance 0) flew straight along the aim: the player steer
  is server code, compiled out. Now, while a guided projectile of a brawler flies, its player's joystick turns it from
  SteerIgnoreTicks (10) on by at most SteerStrength (7) degrees a tick towards the joystick direction, and the brawler stands
  (her super has no CanMoveAtSameTime); no joystick, straight on. `starfx.c`: her star power Tempered Steel
  (Controller_unique_2, shield_while_ulti) takes Value1 % (80) off the damage she takes while Peep flies.
  `python -m nani_check`.
- `pearl_super.patch` (issue #113, a diff on top of `ziggy_storm.patch`): Pearl's Heat (`superfix_status.c`
  `superfix_heat_*`, called from `superfix.c`'s area spawn and through `superfix_rage_damage` at env.c's damage root;
  `starfx.c`). libg fills her Heat bar (bar type 6, max UniquePropertyValue1 9000) 50 a tick and adds Heat x
  UniquePropertyValue2 (75) / max to her damage percent, but the spending is compiled out: the bar stayed full, every cookie
  hit for x1.75 and her super never used it (3100 at power 11). Now each cookie spends its projectile's
  CustomUniquePropertyValue (-380, libg's own read at 0xb4c31c, whose result was dropped); her super's hits get the Heat
  percent at the cast and the cast empties the bar. Her star powers: Heat Retention (Cooker_unique, ulti_consume_heat) keeps
  Value1 % (50) of the Heat at the super, Heat Shield (Cooker_unique_2, heat_shield) takes Value2 % (20) off the damage she
  takes while her Heat is over Value1 % (80). `python -m pearl_check`.
- `jae_yong_super.patch` (issue #113, a diff on top of `ziggy_storm.patch`): Jae-Yong's Mix It Up! never swapped his modes:
  libg's both-skills change (0xb80e3c, from the cast of a super with SkillChangeType 5) calls the stubbed change-skill for slot
  0 (the weapon's SecondarySkill) and slot 1 (the super's), and both stayed as they were, so he shot the Work shot and cast the
  heal burst forever. `superfix_cc.c` (`jae_*`) serves those two calls for a brawler whose own weapon pairs with its
  SecondarySkill: each slot takes the paired row once idle, keeping its ammo and timers (Work shot 1500 <-> Party shot 1700 that
  heals teammates it pierces by 1300; heal burst 1500 <-> speed burst +30 %). `superfix_status.c` `superfix_proj_trail`
  (called from `env.c` `env_tick_leave`; RE-IMPLEMENTED, nothing in this libg spawns them): a flying projectile whose
  SpawnAreaEffectTrail (ProjectileData +0x158) is a StatusEffect area drops it every AreaEffectTrailMinDistance (+0x160, 300)
  units, and those areas apply their Self / Ally status every tick while they live (his slipstream: +20 % speed for 15 ticks to
  him and teammates on it). `python -m jae_yong_check`.
- `nori_super.patch` (issue #113, a diff on top of `ziggy_storm.patch`): Nori's Fishing Fury (`superfix_moves.c` `nori_*`,
  env.c, `nbenv_proto.h`). His charged rod cast was missing (the hold-aim skill swap, the pull and the jump are server code;
  his component's tick only forgets the projectile): a held attack did nothing past the slash's 3.7 tiles. Now
  NbeAction.fire 5 (aim, super_dist = the charge share; other brawlers: nothing; no policy sends it yet) charges for 20 x share
  ticks [?], then casts KatanaKidProjectile (the full-charge one at share 1) CastingRange .. MaxCastingRange (800 .. 2400 u)
  with the skill's Damage (720, x2 power level); on a brawler he is pulled through it (300 u past it [?]), on a wall to the
  open ground in front of it, at full charge over the wall (a straight jump, 700 high [?], to open ground within 900 u
  behind it [?]); every other enemy he dashes through takes the same Damage once; at the range end nothing. Pull speed 4000 u/s [?]
  (the projectile's Speed). env.c: his super's jump (the one damaging ChargeType 11 skill) no longer hits enemies on its
  path; its end area KatanaKidUltiWarning (KatanaKidHide on him) now carries the skill's Damage, so the burst it chains
  (KatanaKidUltiDamage) hits at the landing after 800 ms (it dealt 0 before). `python -m nori_check`.
- `pierce_super.patch` (issue #113, a diff on top of `ziggy_storm.patch`): Pierce's clip and shells (`superfix_status.c`
  `pierce_ammo`, `superfix_pierce_shell`, `my_pierce_hit`; `superfix_items.c`'s pick-up for item type 69). His weapon has no
  RechargeTime and the rest of his component tick (libg never calls it) was missing: after three shots he had no ammo for the
  rest of the battle, his last ammo fired the plain shot, and a picked-up shell gave nothing. Now 60 ticks (Values[0]) at 0
  ammo give a full clip; at his last ammo slot 0 becomes BulletstormWeaponLastShot (superfix_cc.c's weapon swap) and back
  once a shell takes him over one ammo; a shell he picks up gives one ammo [?] and fires BulletstormOnShellPickedUpProjectile
  at the nearest visible enemy within 3000 u [?] for Values[3] 600 [?] (1200 at power 11), whose hit drops no shell [?].
  `python -m pierce_check`.
- `sp1.patch` (bsrl-sim sp1, a diff on top of `pierce_super.patch`): eight star powers whose reader is compiled out, re-implemented
  in `starfx.c` from their Value columns (each measured missing first: `NB_STAR_FX=0` gives the control's numbers): Carl's
  Protective Pirouette (Value2 35 % less damage taken while his super runs), Bibi's Batting Stance (20 % less) and Home Run
  (the card's status BaseballStarPowerSpeedBoost, +12 % speed) while her Home Run bar is full, Bea's Honeycomb (30 % less
  while her next shot is charged: a hit of hers, no shot since), Belle's Positive Feedback (20 % less for Value2 20 ticks [?]
  after her bolt hits), Crow's Extra Toxic (his dagger hits give the status CrowCrippleSP: 15 % less damage dealt for 80
  ticks), Byron's Malaise (his super's hit: 75 % less healing for 180 ticks, cut in `hyper.c`'s heal wrapper; libg's regen
  heals through it too) and Colt's Magnum Special (main attack aim 3 range units = 300 u farther, speed and end tick by the
  same ratio [?], from `hyper.c`'s spawn wrapper). `superfix_status.c` `oil_ignite`: Amber's lit oil burns the bushes under
  it (libg's circle tile destroy with onlyBushes). `env.c` passes the victim to `starfx_hit`. `python -m sp1_check`.
- `newbrawl.patch` (issue #31, a diff on top of `sp1.patch`): Cosmo and Vince, whose rows `python -m v70_port`
  appends to the tables (off until it ran: with no such rows nothing here acts). New `newbrawl.c`: Cosmo's three orbiters
  spawned at his carrier shot's spawn (hyper.c's spawn hook; CirclingProjectiles Values 3 / 0 / 1000), circling the carrier
  with a radius 100 -> 600 over their 31-tick life (hyper.c's circling hook asks first) and damage 25 -> 100 % over 0 -> 80 %
  of it (env.c's proj_pct asks first); his super's hit attaches the magnet area to the enemy (6 s, 1200 radius) and his and his
  teammates' projectiles inside it steer onto that enemy, 20 % faster (libg's steer strength getter 0xb7634c hooked, hyper.c's
  steer takes the target). Vince's caterpillars (Brawler_Stacker: every 80-140 ticks within 2400 u, at most 5; kept by
  newbrawl.c, not as libg summons, which would stop enemy shots: so the observation does not show them), taken by walking over or his shot (1 moth each, 99 at most, half lost
  at a knock-out), his super slot on StackerUltiLevel1 / 2 / 3 at 5 / 10 / 20 moths (Clancy's swap), the super's damage
  + 20 per moth per projectile and its 10 s mark (+50 % main attack [?] unit), and the stage 2-4 extras from one guide (one
  ammo back per super hit, one bounce within 2000 u, the 20 % slow).
  The radius curve, the turn rate, the ramp's time base and the mark's unit are marked [?] in the code.
  `python -m newbrawl_check`.
- `newbrawl_nov.patch` (issue #31, a diff on top of `newbrawl.patch`): Thunder Frogs, Rey and Ruby, whose rows `python -m
  v70_port` also appends (off without them). New `newbrawl_nov.c`: Thunder Frogs' landed frogs (their lobs' targets, from
  hyper.c's spawn hook) and, 8 ticks after the second is down, the triangle between the two frogs and him (1500 within 100 u
  of a side, 1050 inside; through the damage root as a main attack's hit, `env_hit`), then both ammo bars back (the weapon's
  reload is off in the port). Rey's marks (up to 3 enemies in sight within the 10 degree cone of the step's aim, 22 ticks to
  fill, kept 60 ticks; env.c keeps each player's aim, `env_aim`): his shot deals 900 -> 1800 by the fill (env.c's root asks
  first); his super input (env.c's `fire_input_now` asks first) starts a 60-tick channel with a 30 % shield
  (`superfix_status_shield`) that marks every enemy in sight within 3000 u and blocks his attacks, a second press fires
  early, and at the end a homing TrackerUltiMarkedProjectile flies at each such enemy. Ruby's cards as steered projectiles on a
  figure eight (hyper.c's travel hook asks first; SteerStrength / SteerLifeTime set by the port), +400 when both hit one enemy
  within 5 ticks; her super's zone (where the lob lands): 15 % of max HP on entry and every 21 ticks, grounded (env.c's dash,
  charge and native charge starts ask `newbrawl_nov_grounded`), and every 21 ticks five cards on a pentagram through it, 15 %
  of max HP a hit. His shot through her heals her 800, her card through him 400; moving the same way, both get
  TrackerCardDealerSynergySpeedBoost. env.c adds `env_player_ptr`, `env_aim`, `env_hit`, `env_heal`. The guesses (side band,
  cone, card path, the zone's trigger, the bursts' geometry) are marked [?] in the code. `python -m newbrawl_check2`.
- `sp2.patch` (bsrl-sim sp2, a diff on top of `sp1.patch`): ten star powers of Darryl, El Primo, Emz, Fang, Gale and
  Grom that had no reader (`starfx.c`, hooks in `env.c`'s damage root, super charge start / end / contact and per-player
  tick). A card with a StatusEffect row puts that row into `superfix_status.c`'s store: Steel Hoops (BarrelbotAfterChargeShield
  after his roll), El Fuego (LuchadorFire on the enemies El Primo's super hits), Meteor Rush (his speed boost after the super),
  Freezing Snow (the slow on an enemy Gale's snowball hits), Foot Patrol (Grom's speed boost while his super is full). The
  others: Rolling Reload doubles Darryl's reload for Value1 ticks from his super, Bad Karma adds Value1 % per spray hit in a
  row, Fresh Kicks gives Fang Value1 % of his super back when it defeats an enemy brawler, Divine Soles takes Value2 % of his
  max hp [?] (at most Value3 % of the hit) off one hit every Value1 ticks, X-Factor adds up to Value1 % to a shrapnel hit by
  its flight [?]. `python -m sp2_check` (`--off`: the same scenes with NB_STAR_FX=0 show no change).
- `sp3.patch` (issue #113, a diff on top of `sp2.patch`): star powers whose readers this libg compiles out
  (`starfx.c`, `env.c`). Hank's Take Cover: 20 % less damage with a wall within 450 u [?] (libg's line test). Kenji's Nigiri
  Nemesis: after 5 s untouched the next enemy hit is 60 % less (SamuraiShield). Larry's Protect: 30 % of a hit on Larry goes
  to Lawrie within 8 tiles (env.c's damage root, as Wendy's dome); Assist: a Lawrie hit within 8 tiles gives Larry 0.3 of an
  ammo bar, once a tick [?]. Jacky's Counter Crush: 30 % of the hp she loses hits every enemy within 1200 (DrillerReflectArea;
  not for the storm [?]). Leon's Smoke Trails: 30 % faster while invisible (NinjaUltiSpeedBoost); Invisiheal: 20 % of his
  max hp a second while invisible. Kaze's Geisha_unique_2: her storm takes 34 % of a full magazine [?] from enemies within
  1200 of it at its first tick (GeishaStormLoseAmmo). `python -m sp3_check`.
- `sp4.patch` (issue #47, a diff on top of `sp3.patch`): six star powers in `starfx.c` (their readers are compiled
  out of this libg): Lola's Improvise (her main attack's hit while she has under one ammo bar deals Value2 30 % more [?] read
  at the hit, through `starfx_shot_damage` at env.c's damage root), Meg's Force Field (Value1 40 % less damage taken for
  Value2 100 ticks after `mech_pop`) and Heavy Metal (each hit of the mech on an enemy brawler while its super runs heals the
  mech Value1 at power 11, 1200), Mandy's Hard Candy (Value1 50 % less damage taken while her Focus bar is full [?]), Lily's
  Vigilance (AmbusherStarPowerSpeedBoost 15 % faster while an enemy brawler is within AmbusherSuperChargeArea's 1800 u) and
  Lou's Hypothermia (a brawler with a freeze meter deals IceDudeHypothermia's 50 % x meter / 1000 less, `superfix_cc.c`
  `superfix_freeze_pm`; [?] the meter does not keep who froze it). `python -m sp4_check`.
- `sp5.patch` (round sp5, a diff on top of the other patches, after `sp4.patch`): five star powers whose reader
  is compiled out (`starfx.c`, by data id). Thorny Gloves (Rosa_unique_2): her main attack projectile does Value1 % (30)
  more while her super runs [?] (the text's "+<VALUE1> damage" read as a percent: 30 % of her 1000 punch is the wiki's
  +300). Handle With Care (SpawnerDude_unique): every Value1 ms (4000) the next suitcase explosion (his damage with no
  source object) does Value2 % (40) more on every target it hits [?] (the timer from the start, then from the charged
  explosion). Recording (Splitter_unique_2): R-T's head while his legs live and the legs take Value1 % (20) less
  (`superfix_moves.c` `superfix_split_partner`, `starfx_pet_taken` from env.c's root). Kick, Push (Skater_unique): 20 %
  faster (status SkaterStarPowerSpeedBoost) while a wall tile is within one tile [?] (`env.c` `env_wall_near`). Renegade
  (Skater_unique_2): from the end of his super dash (`env.c` `charge_end`) a Value1 (3000) shield that decays to 0 over
  Value2 ticks (80) takes damage first. `python -m sp5_check`.
- `sp6.patch` (issue #47, a diff on top of `sp5.patch`): star powers of Stu, Sprout, Willow, Ziggy and Shade, and
  Stu's dash (`starfx.c`, `env.c`, `superfix.c`). Stu's dash pushed the enemies it passed 600 u (the table's ChargePushback
  100; game8: "can't knockback enemies anymore"): ChargeType 12 now pushes no one. Gaso-Heal (Roller_unique_2,
  heal_on_charge) heals Value1 % (8) of his max HP at his super's dash; Photosynthesis (Wally_unique_2, bush_shield) takes
  Value1 % (30) off the damage Sprout takes on a bush tile and Value2 (60) ticks after; Love Is Blind (Puppeteer_unique,
  reload_debuff) slows the reload of an enemy brawler Willow damages by Value1 % (30) for Value2 (60) ticks; Thunderstruck
  (Fury_unique_1, ulti_area_status) gives the card's status FurySlowdown to an enemy brawler Ziggy's storm hits
  (superfix.c `superfix_storm_area`); Spooky Speedster (Ghost_unique, melee_dead_center_reward) answers libg's dead-centre
  trait-133 status lookup (bl at 0xb5ae10) with the card's status GhostDeadCenterReward. `python -m sp6_check`.
- `live_numbers.patch` (issue #113 part 3, a diff on top of `sp6.patch`): the balance changes newer than this build, off by
  default. With `NB_LIVE_NUMBERS=1` libg's csv_logic tables that hold cells of bsrl-sim's `live_numbers.py` are served with
  those cells set to their live value (`android_shim.c` `ln_open`, from the new generated `live_numbers_gen.h`: table, row,
  column, line under the row, build and live value; a missing cell is skipped and logged), and Rico's Robo Retreat speed
  (`starfx.c` `SPEED_LOWHP_PCT`) is 25 % instead of 35 %. `py/nbpc/diversity.py`: `_rows` / `table` take `live` (default:
  the same switch) and apply the same cells. `python -m live_numbers`, `python -m live_numbers_check`.
- `status_labels.patch` (a diff on top of the earlier patches): the statuses of every player in the response, appended at its end
  (`st_valid`, `st_flags`, `st_speed`, `st_shield`, `st_left`; bits in `py/nbpc/proto.py` `STF_*`), read-only: `env.c`
  `status_publish`. `python -m status_label_check`.
- `glhost_libm.patch`: the GL host keeps `libm` loaded; Mesa's software renderer jumped to address 0 without it.
- `newbrawl_kit.patch` (issue #31, a diff on top of `sp6.patch`): Cosmo's and Vince's star powers, gadgets and
  hypercharges, whose cards and rows `python -m v70_port` also appends (off without them). In `newbrawl.c`: the equipped star
  card per player (env.c calls `newbrawl_reset_player` beside starfx's), Precession (the orbit turns 25 % faster), Ammo
  Attractor (a magnet hit gives 2 ammo bars), Come to Papa (caterpillars within 2400 u [?] crawl to him at 220 u/s), Bug
  Bandage (a caterpillar heals 1200); Hot Coffee's landing takes the caterpillars within 600 u (hyper.c's spawn hook gives
  the throw), Telescope Trap grounds enemies inside its 1000 u for 6 s (env.c's dash and charge starts ask `newbrawl_grounded`),
  Metamothosis takes every caterpillar within 2000 u as 2 moths (gadget.c's AREA kind calls `newbrawl_gadget_area`); Cosmic
  Capture's hit attaches the magnet and roots 40 ticks, Bug Swarm's super deals max power (99 moths) with the last stage's
  extras and summons 6 hypercharged caterpillars (gadget.c exports `gadget_summon_at`). Pushback, the trap's reveal and Hot
  Coffee's damage are libg's own. `python -m newbrawl_kit_check`.
- `maenv.py` and `fair.py` copied from nbrl-env's `py/nbpc` into bulletlabels' `vendor/nbpc` (now `engine/py/nbpc`),
  so one `nbpc` package holds the host side and the environment side.
- The game download link removed from bulletlabels' `setup.sh` (`engine/setup.sh`) (this repo's `setup.sh` downloads it instead).

What `setup.sh` does: system packages (APT list at its top), builds the host as `native/loader/nbhost_rl` (static
ARM64 binary, runs under qemu; rebuilt when the sources in `native/loader` changed since the last build, whose hash is kept in
`nbhost_rl.src`), builds nirkt's patched qemu (~5 min; if that fails, `env.sh` uses the system
`qemu-aarch64`, about 2x slower, same results), creates `.venv`, downloads (unless `APK=` is given), unpacks and checks the game files.

`env.sh` finds all of it under `engine/`. Each path can be overridden: `SIM_ENGINE` (the engine folder), `SIM_WORK` (runs and the
downloaded game build, default `work/`), `SIM_VENV`.

## An NVIDIA RTX PC (WSL2)

Written for an RTX 5070 Ti with a Ryzen 7 7800X3D (8 cores, 16 threads) and 32 GB of RAM; the same steps fit other
RTX cards. Measure with `python -m bench_hw` rather than trusting the numbers here: they were not measured on that PC.

1. **Driver.** WSL2 uses the Windows NVIDIA driver; install no Linux driver inside WSL. `nvidia-smi` in WSL shows the
   driver's CUDA Version, which must be at least the torch build's (`python -c "import torch; print(torch.version.cuda)"`).
   `setup.sh` warns when torch cannot use the GPU or has no kernels for it.
2. **torch.** An RTX 50 card (Blackwell, sm_120) needs a build for CUDA 12.8 or newer. The default `pip install torch`
   is one today; to pick one: `TORCH_INDEX_URL=https://download.pytorch.org/whl/cu128 ./setup.sh` (delete `.venv`'s
   torch first: setup.sh skips the install when torch imports).
3. **WSL2 memory.** WSL2 gets half of the PC's RAM by default (16 GB of 32). One instance (qemu + the host, a
   10-player battle) used about 1.6 GB in a cloud test (bench_hw, system qemu), so 16 GB holds about 7 instances with
   4 GB left for the trainer, and 26 GB about 13. In
   `%UserProfile%\.wslconfig`:
   ```ini
   [wsl2]
   memory=26GB
   processors=16
   swap=8GB
   ```
   then `wsl --shutdown` and open WSL again. Leave the rest to Windows (MuMu, the browser).
4. **Measure.** `python -m bench_hw --json work/bench_hw.json` (about 10 minutes: one boot per instance count) prints
   the GPU math settings that are faster here and a `train_fast` command line with `--n`, `--workers` and
   `--update-threads` for this PC. `--hosts 0` skips the host sweep.
5. **Train.** The GPU flags are all off by default: `--tf32 1` (TF32 matmuls), `--cudnn-bench 1` (cuDNN autotune),
   `--amp 1` (bf16 autocast in the update; the actor stays float32). They change the update's math slightly (bench_hw
   prints by how much), so compare a short run's kl_bc / clipfrac with an fp32 run before a long one. The hosts
   (CPU) are usually the limit, not the GPU: progress.jsonl's `t_poll_build_act_rest` and `update_s` show which.

Notes: `nbpc.maenv`'s VRAM guard (`NBENV_MAX_VRAM_MB`) reads AMD's sysfs file and reads 0 on NVIDIA (training mode
does not use the GPU in the hosts; only client-mode rendering does). The patched qemu (`engine/native/qemu/build.sh`)
is about 2x faster than the system `qemu-aarch64`: if `setup.sh` printed "qemu build failed", fix that first.

## fastsim on Windows without WSL
`fastsim` (the fast copy: practice only, not the exam in the real game) runs in plain Windows Python with a CUDA PyTorch, numpy
and `zig` on PATH (it compiles `fastsim.c`; the OpenMP runtime is PyTorch's). `env.sh` is for Linux, so set by hand: `SIM_WORK`
(a folder for outputs), `NBHOST_APK` (a folder with `assets/csv_logic/*.csv`; a v70 game's tables work too) and `PYTHONPATH` =
`<repo>;<repo>\engine\py;<repo>\engine\train`. Then `python -m fastsim`, `python -m fastsim.tune` and
`python -m fastsim.train --run piper_fast --auto 1 --resume 1 --minutes N`.

## Troubleshooting
- **Nothing printed after start.** `MAEnv` retries a failed boot forever without a message. Boot one `nbpc.instance`
  with `log_dir=.` and read its `game_*.log`.
- **Every boot dies at once.** `NB_PIX_CAP` (set in `env.sh`, `2400*1080*4`) must equal the frame slot the host was
  built with (`NBE_PIX_CAP` in `native/loader/nbenv_proto.h`).
- **Variables come out empty.** `env.sh` must have LF line endings (CRLF breaks every variable). From Windows, pass
  scripts to `wsl.exe ... bash -s` on stdin.
- **Slow start.** One boot takes 60-90 s. Batch your checks into one run.
- **The fire head never uses some gadgets.** The game build compiles gadget activation out, and the
  host activates only the kinds `native/loader/gadget.c` implements (117 of the 213 gadgets, README "Notes"; the rows in
  `g_masked` stay off), so for every other gadget the class stays masked. Training also needs `--gadgets 1`.
  `python -m gadget_check` shows which kinds the built host publishes.
- **The fire head never uses hypercharge.** It needs `--hyper 1` (players get their card) and a host built with
  `native/loader/hyper.c`. `python -m hyper_check` checks the built host.
- **Every boot crashes at "loading 45%".** A game file is a Git LFS pointer, not the file (seen with `assets/sc/ui.sc`
  from a git clone of the game files): run `git lfs pull` in that clone.
- **`gadget_check` / `hyper_check` say the host publishes no gadget / hypercharge state.** The host is older than its
  sources. `./setup.sh --no-apt --no-python` rebuilds it when `engine/native/loader` changed (a host built before
  `nbhost_rl.src` existed is rebuilt once).
