# Issue #96: attack and super research for the 97 unresearched brawlers

Made 2026-12-07/08 by research helpers following [BRIEF.md](BRIEF.md). One file per brawler in this folder. Each was checked against a card of the game-table rows the sim uses (bsrl-game build 68.278.1: character, attack and super skills and the projectiles, areas, summons and statuses they link to); the cards are game data, so they are not committed. Research only: no sim code was changed; mismatches are flagged, not fixed.

This copy is the state of Dec 8, 2026 for game build 68.278 and is not updated here.

## Where things stand

- Covered: 97 of 97 brawlers (106 playable, 9 were done before).
- Numbers: 973 confirmed, 906 unconfirmed. Checked against the full v68 game tables on 2026-12-08 ([TABLE_CHECK.md](TABLE_CHECK.md)): of 908 tagged number lines, 82 now confirmed, 620 table only (the quoted value is the table's, no live number), 98 different, 108 not in the tables. Each line carries a `[v68 table: ...]` tag.
- Behaviours (850 bullets under "How it works"): 510 confirmed, 305 single-source (included with their source), 35 with no live source (from the sim's code or data only, or a gap).
- Custom rules (unique mechanics): 451 found. Sim has 224, has wrong 35, missing 90, unknown 102.
- Sim mismatches: 33 high, 125 medium, 249 low.
- The last 33 brawlers (batches 17-24: Bo to Twins) ran after the shared web-search limit was used up, so they lean on old fandom copies, official notes already found and the game tables; their numbers are less often confirmed (see the per-brawler counts below).

## Tags

A behaviour that any one source describes is included and tagged `[single-source (...)]` with that source. Numbers still need confirming: `[confirmed]` (official notes, two sources, or the wiki matching the game table), `[wiki-only]` / `[community]` (one source), `[unconfirmed: tried ...]`.

## Cross-cutting findings

- **The sim's tables are about 4 months old.** Build 68.278.1 holds balance changes up to about late July / early Aug 2026 (some 4 Aug 2026 changes are in, others not) and none from 1 Sep 2026 on. Most medium and low mismatches are later balance patches (Sep, Oct, Nov 2026), not sim bugs.
- **obs_v5.brawler_stats marks 7 ranged brawlers as melee with projectile speed 0**: Chester (Jester), Bea (BeeSniper), Griff (AssaultShotgun), Eve (Flea), Finx (Chronomancer), Sirius (Shadowdemon), Starr Nova (MagicalGirl). Their weapon's `Projectiles` field is a `;` list and `pj.get(...)` looks the whole string up (obs_v5.py line 568). Checked: brawler_stats returns melee 1 for them. A fix changes the observation, so it needs an `OBS_VERSION` bump.
- **Server-side logic is the main source of high mismatches**: supers the client build compiled out and the host re-implements (superfix) or leaves out: Chuck's post dash, Kit's stun and ride, Bolt's ram, Gray's teleport, Colette's %-HP double hit, Gigi's hit timing, Bonnie's landing, Wendy's dome, Nani's steering, Nori's charged cast, Jae-Yong's mode swap.
- Many star powers and some gadgets are off in the host (issue47 list); helpers flagged them per brawler as low or medium.
- Several table display names are placeholders; live names: Artie = R-T, Dancer = Mina, Redirecter = Najia, Katanakid = Nori, Mender = Glowy, Fishtank = Hank, Gladiator = Damian, Samurai = Kenji, Fury = Ziggy, Shadowdemon = Sirius, MagicalGirl = Starr Nova, Digger = Moe, Twins = Larry & Lawrie, FutureGirl = Wendy, Duplicator = Lola, AxeJuggler = Melodie.

## High-severity mismatches (sim logic differs from the live game)

| brawler | top mismatch (helper's words) | file |
|---|---|---|
| Chuck | super never dashes to posts in sim; host lacks the secondary skill slot | [Chuck](chuck.md) |
| Kit | normal super does not stun enemies; ally ride 20 s vs 8 s | [Kit](kit.md) |
| Bolt | ram and vent damage absent in sim (server component compiled out) | [Bolt](bolt.md) |
| Bonnie | Star Launcher landing radius 0.67 tiles vs 2.33 live; no straight flight over walls | [Bonnie](bonnie.md) |
| Colette | super deals flat 4400 once; live 22% max HP twice | [Colette](colette.md) |
| Wendy | shield dome absorbs nothing in sim; live 75 % (now 60 %) | [Wendy](wendy.md) |
| Ash | Rage meter (damage/speed boost) not modelled by the host | [Ash](ash.md) |
| Berry | attack's lingering puddle likely inert in sim (HotAndDot zones only for dashes) | [Berry](berry.md) |
| Chester | obs marks Chester melee; super type roll likely missing in sim | [Chester](chester.md) |
| Clancy | stage/token system likely missing in host (no token counter): stuck at stage 1 | [Clancy](clancy.md) |
| Damian | Mosh Pit speaker bounce deals no damage in sim (live 400) | [Damian](damian.md) |
| Doug | hot dog homes on enemies in sim; revive not found in host | [Doug](doug.md) |
| Draco | dragon flame damage +45 % (Nov 2026) and 25 % shield not in sim | [Draco](draco.md) |
| Finx | obs marks Finx melee with projectile speed 0; attack is ranged | [Finx](finx.md) |
| Gigi | super hits on arrival in sim; live hits when she returns | [Gigi](gigi.md) |
| Glowy | tether damage/heal over time probably not modelled; sim shows hit only | [Glowy](glowy.md) |
| Gray | Gray is not teleported to the far door when he casts | [Gray](gray.md) |
| Griff | obs_v5 marks Griff melee with projectile speed 0; he is ranged | [Griff](griff.md) |
| Jae-Yong | super probably never swaps Work/Party mode (change-skill stub) | [Jae-Yong](jae_yong.md) |
| Meeple | super's wall-pierce zone does nothing in the sim (status flags unread) | [Meeple](meeple.md) |
| Nani | Peep flies straight in the sim; live he is steered by the player | [Nani](nani.md) |
| Nori | charged rod cast (pull, wall jump) absent; sim Nori only taps the slash | [Nori](nori.md) |
| Pearl | Heat damage scaling not modelled or verified in the host | [Pearl](pearl.md) |
| Pierce | shell drop and reload from attack hits possibly missing in sim | [Pierce](pierce.md) |
| Surge | stage upgrades (speed/range/6 splits) not shown to run in the sim | [Surge](surge.md) |

## Every brawler

| brawler | codename | class | values conf / unconf | behaviours conf / single / none | custom rules (has / wrong / missing / unknown) | mismatches H / M / L | top |
|---|---|---|---|---|---|---|---|
| [8-Bit](8_bit.md) | Arcade | damage_dealer | 12 / 5 | 10 / 1 / 0 | 3 (3 / 0 / 0 / 0) | 0 / 1 / 3 | super charge rate 99 in sim, 80 live since 4 Aug 2026 |
| [Alli](alli.md) | Stalker | assassin | 10 / 6 | 8 / 3 / 0 | 4 (2 / 0 / 0 / 2) | 0 / 1 / 2 | bush/water leap swap unverified in sim; gadget lifesteal never heals |
| [Amber](amber.md) | FireDude | controller | 12 / 6 | 8 / 2 / 1 | 4 (3 / 0 / 1 / 0) | 0 / 2 / 3 | new flask removes old oil in sim; live keeps it since Sep 2026 |
| [Angelo](angelo.md) | InsectMan | marksman | 9 / 12 | 4 / 7 / 0 | 5 (3 / 0 / 0 / 2) | 0 / 0 / 5 | charge time 10 % faster since 11 Nov 2026 not in table |
| [Ash](ash.md) | Knight | tank | 6 / 13 | 5 / 3 / 1 | 3 (2 / 0 / 0 / 1) | 1 / 2 / 2 | Rage meter (damage/speed boost) not modelled by the host |
| [Barley](barley.md) | Barkeep | artillery | 3 / 11 | 5 / 5 / 0 | 4 (4 / 0 / 0 / 0) | 0 / 0 / 1 | none (only star powers absent, a host gap) |
| [Bea](bea.md) | BeeSniper | marksman | 7 / 13 | 4 / 6 / 0 | 4 (2 / 0 / 1 / 1) | 0 / 3 / 3 | obs marks Bea melee with projectile speed 0; super 100 -> 130 |
| [Belle](belle.md) | ElectroSniper | marksman | 9 / 11 | 4 / 5 / 0 | 4 (1 / 0 / 1 / 2) | 0 / 1 / 3 | main attack damage 1040 -> 1140 (16 Sep 2026) not in table |
| [Berry](berry.md) | Painter | support | 9 / 9 | 9 / 0 / 1 | 5 (3 / 0 / 2 / 0) | 1 / 0 / 1 | attack's lingering puddle likely inert in sim (HotAndDot zones only for dashes) |
| [Bibi](bibi.md) | Baseball | tank | 12 / 9 | 3 / 6 / 2 | 5 (2 / 1 / 2 / 0) | 0 / 2 / 3 | super ball stops on PayloadTrack tiles (host bug) |
| [Bo](bo.md) | BowDude | controller | 12 / 12 | 8 / 3 / 0 | 3 (2 / 0 / 0 / 1) | 0 / 1 / 2 | main attack damage 640 in sim vs 700 live (Sep 2026) |
| [Bolt](bolt.md) | Rock | tank | 11 / 5 | 8 / 2 / 0 | 6 (2 / 0 / 1 / 3) | 2 / 3 / 4 | ram and vent damage absent in sim (server component compiled out) |
| [Bonnie](bonnie.md) | CannonGirl | marksman | 8 / 14 | 4 / 8 / 1 | 6 (3 / 2 / 1 / 0) | 2 / 1 / 4 | Star Launcher landing radius 0.67 tiles vs 2.33 live; no straight flight over walls |
| [Brock](brock.md) | RocketGirl | marksman | 9 / 12 | 7 / 5 / 0 | 5 (4 / 0 / 0 / 1) | 0 / 0 / 5 | none high; super charge 80->70 (16 Sep 2026) not in table |
| [Buster](buster.md) | ShieldTank | tank | 11 / 8 | 5 / 5 / 1 | 4 (4 / 0 / 0 / 0) | 0 / 0 / 4 | Slo-Mo Replay pull gadget consumed with no pull |
| [Buzz](buzz.md) | RopeDude | assassin | 8 / 14 | 0 / 0 / 0 | 5 (3 / 2 / 0 / 0) | 0 / 2 / 3 | landing stun radius 2 tiles in sim vs 2.33 live |
| [Byron](byron.md) | SnakeOil | support | 7 / 10 | 8 / 1 / 0 | 5 (3 / 0 / 2 / 0) | 0 / 1 / 1 | Malaise heal cut missing in sim (75 % less healing for 9 s) |
| [Carl](carl.md) | Whirlwind | damage_dealer | 11 / 8 | 5 / 5 / 0 | 6 (3 / 0 / 1 / 2) | 0 / 2 / 2 | spin hit rate (600 ms per target) and 1-tile radius are guesses |
| [Charlie](charlie.md) | Cocooner | controller | 6 / 15 | 4 / 7 / 0 | 3 (1 / 0 / 0 / 2) | 0 / 0 / 0 | none (cocoon disable of the victim not yet measured) |
| [Chester](chester.md) | Jester | damage_dealer | 11 / 6 | 10 / 1 / 0 | 4 (2 / 0 / 0 / 2) | 1 / 1 / 1 | obs marks Chester melee; super type roll likely missing in sim |
| [Chuck](chuck.md) | Conductor | controller | 15 / 7 | 7 / 3 / 0 | 4 (1 / 2 / 1 / 0) | 3 / 4 / 4 | super never dashes to posts in sim; host lacks the secondary skill slot |
| [Clancy](clancy.md) | Crab | damage_dealer | 10 / 12 | 4 / 6 / 0 | 4 (1 / 0 / 1 / 2) | 1 / 1 / 1 | stage/token system likely missing in host (no token counter): stuck at stage 1 |
| [Colette](colette.md) | Percenter | damage_dealer | 10 / 6 | 6 / 6 / 0 | 4 (0 / 1 / 1 / 2) | 2 / 0 / 2 | super deals flat 4400 once; live 22% max HP twice |
| [Colt](colt.md) | Gunslinger | damage_dealer | 9 / 7 | 8 / 3 / 0 | 3 (1 / 0 / 1 / 1) | 0 / 0 / 2 | none high; Magnum Special star power range not applied in host |
| [Cordelius](cordelius.md) | Duelist | assassin | 8 / 12 | 0 / 0 / 0 | 5 (3 / 0 / 0 / 2) | 0 / 1 / 2 | realm speed/reload buff not found in the sim |
| [Crow](crow.md) | Crow | assassin | 11 / 11 | 0 / 0 / 0 | 5 (2 / 1 / 1 / 1) | 0 / 2 / 2 | main dagger 380 in sim vs 320 live since 4 Aug 2026 |
| [Damian](damian.md) | Gladiator | tank | 15 / 9 | 9 / 1 / 1 | 5 (1 / 1 / 1 / 2) | 1 / 4 / 3 | Mosh Pit speaker bounce deals no damage in sim (live 400) |
| [Darryl](darryl.md) | BarrelBot | tank | 9 / 9 | 3 / 5 / 2 | 6 (4 / 0 / 2 / 0) | 0 / 0 / 5 | super damage 660 vs live 720 (patch 11 Nov 2026) |
| [Doug](doug.md) | Reviver | support | 13 / 7 | 9 / 1 / 1 | 4 (2 / 0 / 0 / 2) | 1 / 1 / 3 | hot dog homes on enemies in sim; revive not found in host |
| [Draco](draco.md) | DragonRider | tank | 12 / 8 | 6 / 5 / 0 | 8 (4 / 0 / 2 / 2) | 1 / 2 / 2 | dragon flame damage +45 % (Nov 2026) and 25 % shield not in sim |
| [El Primo](el_primo.md) | Luchador | tank | 11 / 9 | 3 / 5 / 1 | 7 (4 / 1 / 1 / 1) | 0 / 0 / 5 | gadgets reworked 1 Sep 2026, sim has the old ones |
| [Emz](emz.md) | Mummy | controller | 11 / 7 | 0 / 0 / 0 | 6 (3 / 0 / 2 / 1) | 0 / 2 / 2 | Bad Karma and Hype star powers are off in the sim |
| [Eve](eve.md) | Flea | damage_dealer | 7 / 11 | 5 / 4 / 1 | 3 (2 / 0 / 0 / 1) | 0 / 1 / 2 | super spawns 3 hatchlings, live 4 since Sep 2026 |
| [Fang](fang.md) | KickerDude | assassin | 9 / 11 | 0 / 0 / 0 | 7 (4 / 1 / 2 / 0) | 0 / 1 / 3 | super never bounces between enemies; one straight lane hits everyone passed |
| [Finx](finx.md) | Chronomancer | controller | 8 / 14 | 5 / 4 / 0 | 3 (2 / 0 / 0 / 1) | 1 / 0 / 0 | obs marks Finx melee with projectile speed 0; attack is ranged |
| [Frank](frank.md) | HammerDude | tank | 13 / 8 | 8 / 4 / 0 | 5 (4 / 0 / 0 / 1) | 0 / 0 / 3 | main attack 1160 lvl 1 vs 1240 on 2023 wiki (likely stale) |
| [Gale](gale.md) | Blower | controller | 12 / 8 | 4 / 4 / 0 | 3 (2 / 0 / 1 / 0) | 0 / 0 / 3 | Freezing Snow slow star power has no effect in the sim |
| [Gene](gene.md) | HookDude | controller | 12 / 6 | 4 / 3 / 0 | 4 (1 / 0 / 2 / 1) | 0 / 0 / 2 | Spirit Slap and Magic Puffs star powers do nothing in the sim |
| [Gigi](gigi.md) | Daredevil | assassin | 12 / 6 | 7 / 4 / 0 | 4 (0 / 1 / 0 / 3) | 1 / 1 / 2 | super hits on arrival in sim; live hits when she returns |
| [Glowy](glowy.md) | Mender | support | 12 / 11 | 9 / 2 / 0 | 5 (2 / 0 / 0 / 3) | 1 / 0 / 2 | tether damage/heal over time probably not modelled; sim shows hit only |
| [Gray](gray.md) | DoorMan | support | 8 / 12 | 0 / 0 / 0 | 6 (3 / 1 / 2 / 0) | 1 / 1 / 4 | Gray is not teleported to the far door when he casts |
| [Griff](griff.md) | AssaultShotgun | controller | 8 / 10 | 4 / 2 / 1 | 3 (2 / 0 / 0 / 1) | 1 / 2 / 3 | obs_v5 marks Griff melee with projectile speed 0; he is ranged |
| [Grom](grom.md) | CrossBomber | artillery | 3 / 11 | 5 / 7 / 0 | 5 (2 / 0 / 3 / 0) | 0 / 2 / 2 | super range 8.33 tiles in sim vs 5.67 on the wiki |
| [Gus](gus.md) | SoulCollector | support | 14 / 9 | 10 / 0 / 2 | 4 (3 / 0 / 0 / 1) | 0 / 2 / 3 | sim allows 10 spirits on map, live cut to 3 (Nov 2026) |
| [Hank](hank.md) | FishTank | tank | 12 / 5 | 5 / 4 / 0 | 5 (1 / 1 / 1 / 2) | 0 / 2 / 3 | HP 5200 vs live 6000 (patches 1 Sep and 11 Nov 2026) |
| [Jacky](jacky.md) | Driller | tank | 9 / 11 | 6 / 6 / 1 | 5 (2 / 1 / 1 / 1) | 0 / 1 / 3 | super pull radius 5 tiles in sim vs 3 tiles on old wiki |
| [Jae-Yong](jae_yong.md) | Alternator | support | 15 / 3 | 0 / 0 / 0 | 7 (4 / 0 / 1 / 2) | 1 / 2 / 2 | super probably never swaps Work/Party mode (change-skill stub) |
| [Janet](janet.md) | JetpackGirl | marksman | 4 / 17 | 5 / 7 / 0 | 5 (2 / 0 / 0 / 3) | 0 / 1 / 3 | High Note damage 1000 vs 1100 live (1 Sep 2026) |
| [Jessie](jessie.md) | Mechanic | controller | 14 / 8 | 0 / 0 / 0 | 5 (3 / 0 / 1 / 1) | 0 / 1 / 2 | turret damage 260 in sim vs 300 live (1 Sep 2026 buff) |
| [Juju](juju.md) | Voodoo | artillery | 11 / 10 | 6 / 4 / 0 | 4 (3 / 0 / 0 / 1) | 0 / 2 / 2 | HP 3100 in sim vs 3500 live since 16 Sep 2026 |
| [Kaze](kaze.md) | Geisha | assassin | 9 / 8 | 0 / 0 / 0 | 7 (3 / 1 / 2 / 1) | 0 / 2 / 3 | Fan Storm does not blind enemies inside in the sim |
| [Kenji](kenji.md) | Samurai | assassin | 5 / 12 | 6 / 5 / 0 | 5 (1 / 2 / 1 / 1) | 0 / 2 / 4 | cross centre hit once, slash size guessed (superfix) |
| [Kit](kit.md) | Attacher | support | 19 / 6 | 10 / 2 / 0 | 5 (3 / 2 / 0 / 0) | 3 / 1 / 3 | normal super does not stun enemies; ally ride 20 s vs 8 s |
| [Larry & Lawrie](larry_lawrie.md) | Twins | artillery | 8 / 10 | 4 / 5 / 0 | 4 (1 / 1 / 1 / 1) | 0 / 2 / 2 | Fall Back heal and Protect / Assist star powers missing in sim |
| [Leon](leon.md) | Ninja | assassin | 8 / 12 | 0 / 0 / 0 | 7 (4 / 0 / 3 / 0) | 0 / 2 / 4 | damage taken does not reveal invisible Leon in the sim |
| [Lily](lily.md) | Ambusher | assassin | 8 / 11 | 0 / 0 / 0 | 8 (3 / 0 / 4 / 1) | 0 / 1 / 3 | Vanish and Repot gadgets not usable in the sim; super teleport unmeasured |
| [Lola](lola.md) | Duplicator | damage_dealer | 7 / 11 | 5 / 3 / 1 | 3 (0 / 0 / 1 / 2) | 0 / 0 / 3 | Ego speed / wall bug fixed after the build (low) |
| [Lou](lou.md) | IceDude | controller | 10 / 11 | 0 / 0 / 0 | 5 (4 / 0 / 1 / 0) | 0 / 3 / 4 | super's slippery slide not implemented; freeze and damage work |
| [Lumi](lumi.md) | Morningstar | damage_dealer | 8 / 9 | 8 / 3 / 0 | 4 (2 / 0 / 0 / 2) | 0 / 1 / 2 | recall damage 900 in sim, 800 live since Sep 2026 |
| [Maisie](maisie.md) | Maisie | marksman | 8 / 12 | 6 / 6 / 0 | 5 (4 / 0 / 0 / 1) | 0 / 0 / 2 | none high; rocket speed 3000 vs 3200 live (1 Sep 2026) |
| [Mandy](mandy.md) | Beamer | marksman | 5 / 11 | 10 / 0 / 0 | 4 (2 / 0 / 1 / 1) | 0 / 2 / 1 | Nov 2026 Focus-speed base kit and gadget rework absent from sim |
| [Max](max.md) | Speedy | support | 8 / 11 | 6 / 4 / 1 | 5 (5 / 0 / 0 / 0) | 0 / 1 / 3 | super charge rate 92 in sim, live cut to 80 then -8 % |
| [Meeple](meeple.md) | Meeple | controller | 6 / 15 | 0 / 0 / 0 | 6 (2 / 1 / 3 / 0) | 1 / 1 / 3 | super's wall-pierce zone does nothing in the sim (status flags unread) |
| [Meg](meg.md) | MechaDude | tank | 16 / 8 | 6 / 4 / 0 | 7 (4 / 0 / 2 / 1) | 0 / 1 / 4 | Heavy Metal per-hit Mecha heal (Aug 2026 rework) not run in sim |
| [Melodie](melodie.md) | AxeJuggler | assassin | 10 / 9 | 6 / 4 / 1 | 4 (1 / 0 / 1 / 2) | 0 / 2 / 3 | HP 3800 vs 4000 and damage 460 vs 500 (patches after build) |
| [Mina](mina.md) | Dancer | damage_dealer | 13 / 7 | 8 / 3 / 1 | 4 (0 / 0 / 1 / 3) | 0 / 0 / 1 | none; only star powers missing, combo and knock-up unmeasured |
| [Moe](moe.md) | Digger | damage_dealer | 7 / 12 | 6 / 8 / 0 | 5 (1 / 1 / 0 / 3) | 0 / 2 / 3 | super dive has no path damage and routes round walls |
| [Mr. P](mr_p.md) | SpawnerDude | controller | 12 / 9 | 0 / 0 / 0 | 5 (3 / 0 / 1 / 1) | 0 / 1 / 4 | star powers Handle With Care and Revolving Door are off in the sim |
| [Najia](najia.md) | Redirecter | damage_dealer | 13 / 7 | 9 / 2 / 1 | 6 (3 / 0 / 2 / 1) | 0 / 2 / 2 | Venomous star power missing; redirect timing unverified |
| [Nani](nani.md) | Controller | marksman | 3 / 13 | 3 / 6 / 0 | 4 (0 / 1 / 2 / 1) | 1 / 1 / 2 | Peep flies straight in the sim; live he is steered by the player |
| [Nita](nita.md) | Shaman | damage_dealer | 9 / 8 | 8 / 4 / 1 | 5 (3 / 0 / 2 / 0) | 0 / 1 / 3 | Bear with Me lifesteal missing in sim |
| [Nori](nori.md) | KatanaKid | assassin | 7 / 11 | 0 / 0 / 0 | 7 (2 / 1 / 3 / 1) | 1 / 4 / 5 | charged rod cast (pull, wall jump) absent; sim Nori only taps the slash |
| [Ollie](ollie.md) | Skater | tank | 8 / 12 | 7 / 5 / 0 | 5 (2 / 1 / 2 / 0) | 0 / 2 / 2 | main attack 900 in sim vs 1000 live since 16 Sep 2026 |
| [Otis](otis.md) | Silencer | controller | 14 / 5 | 7 / 1 / 2 | 3 (1 / 1 / 0 / 1) | 0 / 1 / 2 | sim attack lock while grabbed is unverified; live disarms 3 s |
| [Pam](pam.md) | MinigunDude | support | 13 / 5 | 7 / 3 / 1 | 4 (3 / 1 / 0 / 0) | 0 / 2 / 1 | turret heals 14 % (1400) in sim; live 12 % since Sep 2026 |
| [Pearl](pearl.md) | Cooker | damage_dealer | 11 / 9 | 8 / 2 / 1 | 5 (3 / 0 / 1 / 1) | 1 / 1 / 2 | Heat damage scaling not modelled or verified in the host |
| [Penny](penny.md) | ArtilleryDude | controller | 12 / 13 | 8 / 3 / 1 | 3 (2 / 1 / 0 / 0) | 0 / 1 / 3 | cannon HP 3400 in sim (data hp); live 6800 at lvl 11 |
| [Pierce](pierce.md) | Bulletstorm | marksman | 5 / 8 | 8 / 3 / 0 | 3 (2 / 0 / 0 / 1) | 1 / 2 / 1 | shell drop and reload from attack hits possibly missing in sim |
| [R-T](r_t.md) | Splitter | damage_dealer | 13 / 6 | 6 / 3 / 0 | 7 (4 / 1 / 1 / 1) | 0 / 2 / 4 | legs knock-out ending R-T not modelled; legs 29 % shield unknown |
| [Rico](rico.md) | TrickshotDude | damage_dealer | 8 / 9 | 7 / 1 / 0 | 4 (2 / 1 / 1 / 0) | 0 / 2 / 2 | Robo Retreat +35 % speed in sim, live +25 % since Nov 2026 |
| [Rosa](rosa.md) | Rosa | tank | 7 / 12 | 5 / 5 / 1 | 4 (2 / 0 / 2 / 0) | 0 / 0 / 3 | Thorny Gloves +30 % punch damage during super not modelled |
| [Ruffs](ruffs.md) | Ruffs | support | 13 / 7 | 7 / 3 / 0 | 3 (2 / 0 / 0 / 1) | 0 / 1 / 2 | power-up pick-up effect unverified in sim (+20 % dmg, +700 HP live) |
| [Sam](sam.md) | WeaponThrower | assassin | 9 / 10 | 6 / 5 / 0 | 5 (1 / 0 / 1 / 3) | 0 / 0 / 2 | star powers Hearty Recovery / Remote Recharge have no effect (low) |
| [Shade](shade.md) | Ghost | assassin | 8 / 7 | 6 / 2 / 0 | 5 (2 / 0 / 1 / 2) | 0 / 3 / 2 | HP 3700 vs 3400, super 6 s vs 4 s (Nov 2026) |
| [Sirius](sirius.md) | Shadowdemon | controller | 15 / 6 | 8 / 1 / 1 | 4 (2 / 1 / 0 / 1) | 0 / 2 / 2 | obs_v5 marks Sirius melee, projectile speed 0; live ranged 7.33 tiles |
| [Spike](spike.md) | Cactus | damage_dealer | 10 / 10 | 6 / 3 / 0 | 3 (2 / 0 / 0 / 1) | 0 / 0 / 1 | super charge rate 94 in table vs 90 live (June 2026) |
| [Sprout](sprout.md) | Wally | artillery | 8 / 8 | 4 / 7 / 0 | 4 (2 / 0 / 2 / 0) | 0 / 1 / 3 | hedge does not grow toward nearby walls in sim |
| [Squeak](squeak.md) | StickyBomb | controller | 17 / 3 | 7 / 5 / 0 | 4 (3 / 0 / 0 / 1) | 0 / 1 / 2 | sim fuse for blombs stuck on ground or walls is unverified |
| [Starr Nova](starr_nova.md) | MagicalGirl | assassin | 11 / 10 | 9 / 3 / 1 | 5 (3 / 0 / 2 / 0) | 0 / 3 / 3 | obs_v5 marks her melee with speed 0; she fires piercing 5.67-tile shots |
| [Stu](stu.md) | Roller | assassin | 11 / 8 | 7 / 3 / 0 | 5 (3 / 1 / 1 / 0) | 0 / 1 / 2 | sim dash knocks enemies back 600 u; live dash has no knockback |
| [Surge](surge.md) | PowerLeveler | damage_dealer | 16 / 7 | 7 / 2 / 1 | 3 (1 / 1 / 0 / 1) | 1 / 1 / 3 | stage upgrades (speed/range/6 splits) not shown to run in the sim |
| [Tara](tara.md) | BlackHole | damage_dealer | 9 / 11 | 4 / 3 / 1 | 3 (2 / 0 / 0 / 1) | 0 / 1 / 2 | super pull not shown to work in the sim (needs measurement) |
| [Tick](tick.md) | ClusterBombDude | artillery | 5 / 10 | 3 / 7 / 1 | 3 (2 / 0 / 0 / 1) | 0 / 0 / 3 | HP 2400 in sim vs 2200 on an old brawlify copy |
| [Trunk](trunk.md) | Domain | tank | 8 / 14 | 0 / 0 / 0 | 5 (4 / 0 / 0 / 1) | 0 / 2 / 3 | ant speed buff 25 % in sim vs 30 % live since 16 Sep 2026 |
| [Wendy](wendy.md) | FutureGirl | support | 13 / 5 | 5 / 1 / 1 | 5 (0 / 0 / 4 / 1) | 2 / 2 / 2 | shield dome absorbs nothing in sim; live 75 % (now 60 %) |
| [Willow](willow.md) | Puppeteer | controller | 11 / 10 | 3 / 9 / 0 | 5 (2 / 0 / 1 / 2) | 0 / 2 / 1 | reload 2000 -> 1800 and HP 3300 -> 3600 (16 Sep 2026) not in table |
| [Ziggy](ziggy.md) | Fury | controller | 19 / 4 | 7 / 1 / 0 | 4 (1 / 0 / 1 / 2) | 0 / 1 / 3 | main attack 950 vs 1050 live (11 Nov 2026 buff) |

## What #96 still needs

1. Review and check (WORKFLOW step 3-4): compare each file's numbers with the tables (`roles.facts`) and add `roles._check` asserts.
2. Profiles and own rules (steps 5): each file's section 4 has rule sketches; most need a `planner._<rule>`.
3. Scenes (step 6) and training (step 7).
4. The bush / ambush / mode sections of the full BRIEF (#92) are not in these files: this round covered attack and super only.
5. Sim measurements the helpers could not do (each file's Gaps section), and the host fixes for the high mismatches if wanted.
