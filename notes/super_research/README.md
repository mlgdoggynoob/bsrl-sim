# Super roles and bush play: research pilot (#91, #92)

Pilot of the #91 / #92 research pass, 2026-11-28: one brawler per class, one Sonnet 5.5 subagent each (medium effort;
Piper also at high effort to compare). Web only: this container has no game files, so no number here is confirmed in
`skills.csv` or the sim yet. Tags in the files: [wiki] fandom MediaWiki API, [multi-source] 2+ independent sources,
[community] one guide / stats site, [unverified] inference, [repo] this repo's data.

| Class | Brawler (codename) | super_role | can_ambush | trigger | lurk / notes | file |
|---|---|---|---|---|---|---|
| Marksman | Piper (Sniper) | escape_dash, finisher (rare), utility (walls) | no (ranged snipe from a bush only) | shoot at 8.5-10 tiles | lurk vs assassins / melee; jump 8.67 tiles, ~2 s airborne immune [wiki] | piper.md (high), piper_medium.md |
| Damage Dealer | Shelly (ShotgunGirl) | finisher, utility (breaks walls / bushes) | yes | ~3 tiles (cap 4) | super 7.67 tiles; don't super a Piper mid-jump (immune) | shelly.md |
| Tank | Bull (BullDude) | engage_dash, escape_dash (team modes), utility | yes, also without super | shells ~3 tiles; charge 5-9 tiles | charge ~11 tiles [unverified], breaks walls, no stop on hit | bull.md |
| Assassin | Edgar (Enrager) | engage_dash, escape_dash | yes, always | <= 2-3 tiles; super 6.67 tiles | lurk until super ready (charges itself ~30 s) | edgar.md |
| Support | Poco (DeadMariachi) | heal_team, heal_self; finisher only with Screeching Solo | no | none | cone 9.33 tiles, 65 deg, through walls, ~2100 heal | poco.md |
| Controller | Sandy (Sandstorm) | stealth, zone (star power), utility | weak | 4-6 tiles | cloak r 6.67 tiles, 9 s, enemies see you within 4 tiles [wiki + repo] | sandy.md |
| Artillery | Dynamike (TntDude) | zone, finisher | no (Satchel Charge counter only) | none | lurk behind a wall vs assassins; barrel lobs, 1.3 s fuse | dynamike.md |

## What the pilot showed
- **Bush reveal duration: no source has it** (8 of 8 agents). Measure it in the sim (`w["sees"]`, `hid_vs` after a
  shot, #92) instead of searching for it per brawler.
- The issue examples hold: Piper / Dynamike lurk vs Edgar, Shelly / Bull / Edgar ambush, Poco is no healer bucket from
  BehaviorType. Piper's jump is her escape (keep it for assassins, the `hold_super` gate in piper.md).
- Matchup lists are weak: one stats site per brawler, often contradicting guides (Piper beats Edgar 60 % in 2026 3v3
  stats vs "assassins are a major counter" on the wiki). Use them as priors, not rules.
- Numbers: wiki infoboxes mix power levels and lag balance patches (Dynamike super 2200 vs 6000 in the same page, Poco
  rework Aug 2026). The game tables have to win every conflict.

## Round 2: attack dashers (Sonnet 5.5, high effort)
| Brawler (codename) | profile | checked in the tables | open |
|---|---|---|---|
| Mortis (Undertaker) | finisher + heal_self super; dash_escape (main attack), lane (a wall cuts the dash), ambush 3 tiles | attack dash 2.67 tiles (CastingRange 8, AlwaysCastAtMaxRange), super Attack 10 tiles, 900 damage, 4000 HP | the "4.67-tile long dash bar" the wiki describes is not in skills.csv; whether a dash into a bush stays hidden. Built since: super_finish (900 vs enemy HP), avoid_brawl |
| Mico (Leaper) | engage_dash + escape_dash super (sreach 10), dash_escape, ambush 3.5 tiles | attack jump 4 tiles (Charge), super FlyJump: CastingTime 1000 ms, ActiveTime 6000 ms, MovementSpeed 1025, CastingRange 0 | the super's real landing reach (sreach 10 is a stand-in). Built since: finish_jump (1140 damage from skills.csv), no_dive_grouped |

## Checked against the game tables (2026-11-28, `roles._check`)
- Ranges and super ranges in the table match skills.csv (CastingRange / 3 = tiles): Piper 10 / 8.67, Shelly 7.67 /
  7.67, Bull 5.33 / **11** (the agent's unconfirmed 11-tile charge is right), Edgar 2 / 6.67, Poco 7 / 9.33, Dynamike
  super damage **2200** (the wiki's 6000 is stale).
- Poco's heal and Sandy's cloak are BehaviorType **Attack**: planner rule 4 (attack super at a low enemy) fires them
  today. With `RulePlanner(roles=True)` rule 4 needs the finisher role.
- Edgar's punch is a projectile in the tables (obs melee flag 0); Mortis is `Undertaker`.
- Classes come from characters.csv `ClassArchetype`, so every brawler has a class default (roles.py).

## Round 3: own planner rules for every researched brawler
From each note's section 6 (rule sketch), the plays the shared role rules did not cover; names and conditions in the
planner module doc "Brawler rules" (B1-B14), self-check scenes in `planner._check`:

| Brawler | rules | from | left out (needs what) |
|---|---|---|---|
| Piper | snipe_band (+ kite an even enemy within 6 tiles) | piper.md: max_range_kite | auto_aimer_peel (gadget state in the planner), wall_open (team modes) |
| Shelly | point_blank (super within 3 tiles; knockback at low hp; rule 4 beyond 3 tiles only on a finish) | shelly.md: super_point_blank, low_hp_knockback | dive_sniper (a flanking path), wall break with the super |
| Bull | charge_cover (hold the charge in a bush / behind a wall vs a longer-range enemy at hp < 80 %) | bull.md: bull_no_open_dash | Stomper follow-up and gas cancel (gadget state) |
| Edgar | avoid_brawl, dive_ranged | edgar.md: avoid_tank, super_engage variant | lurk until the super is ready (overlaps hide / farm) |
| Poco | heal_mate, heal_panic (super mode heal: achieved when the healed hp rises) | poco.md: heal_mate, heal_self_panic | the Screeching Solo finish (star power not in cond) |
| Sandy | cloak_escape, cloak_engage, cloak_endgame (mode escape / place) | sandy.md: cloak_* | zone_bush_check (Rude Sands only), lurk_in_zone; does the cloak hide him after he fires (sim check) |
| Dynamike | barrel_zone (2 enemies together, next to the gas, walled pocket) | dynamike.md: barrel_zone | hold_barrel (rule 4 already needs < 50 %), wall_buffer, super_deny_wall |
| Mortis | super_finish (absolute hp, or a heal below 50 %), avoid_brawl | mortis.md: super finish / heal, avoid_heavy | the long-dash bar (not in the tables), dive_squishy (= engage today) |
| Mico | finish_jump, guard no_dive_grouped | mico.md section 6 | his super's real reach |

## Round 4: rules from the game tables (`roles.MECHANIC`)
These rules switch on for every brawler whose skills.csv / projectiles_logic.csv rows show the mechanic (35 of 106
brawlers had own rules on 2026-11-28, 12 before; 32 after round 4b below, 2026-12-07; `roles._check` lists who gets each one). They are a starting default until the
brawler's own research confirms that it plays the mechanic exactly that way (see "Rule principle"); where it plays it
differently it gets its own rule instead (Frank's stun wave under point_blank is the first to check). The checklist
marks these unconfirmed rules with `?` (`roles.unconfirmed`: 27 brawlers on 2026-11-28, 24 after round 4b; of the pilot 9 only Mico's
avoid_brawl, which mico.md does not back). The 9 pilot notes got a "Unique mechanics" table (light pass, no new web
research) in section 6:

| rule | test in the tables | brawlers |
|---|---|---|
| point_blank | attack super, >= 4 bullets with a spread that each hit (no DamageOnlyWithOneProj), >= 2000 damage in all | Shelly, Griff |
| barrel_zone | lobbed attack super, >= 800 damage, not a jump, no dropped item, no pull | Dynamike, Barley, Brock, Byron, Squeak, Grom, Chester |
| heal_mate, heal_panic | an aimed / lobbed super that heals: its projectile (HealOwnPercent), or a heal area its projectile or summon brings (`super_audit.effect_tree`) | Poco, Byron, Pam |
| charge_cover | tank with a Charge super | Bull, El Primo, Darryl, Ollie, Trunk, Gladiator |
| avoid_brawl | assassin with range <= 4 tiles | Edgar, Mortis, Mico, Fang, Buzz, Sam, Lily, Shade, Kaze, Alli, Gigi, Katanakid, Samurai |
| dash_escape | main attack is a Charge | Mortis, Mico, Kaze, Alli, Samurai |
| super_finish | attack super whose whole damage measured by `super_audit` is >= 1800 (no summon); only with `$ROLES_SUPER_AUDIT` | Mortis (research) without the json |

Round 4b (#91, tables only): the area / summon heals switch heal_mate / heal_panic on for Byron (SnakeOilUltiExplosion,
HealAndDamage) and Pam (her turret HealingStation's AreaEffect HealingStationHeal, Hot; it is no longer a `finisher`, so
rule 4 stops throwing it at a weak enemy). Not Berry (a Charge: he heals a mate by dashing through, env.c type 21) and not
Jae (an AreaBuff aura on him): their own rules after research. A turret heal's achieved window is
`intent.HEAL_SLOW_S` = 3.5 s after the fire (it lands <= 1.25 s later, then heals 14 % of Pam's max hp once a second,
superfix.c), not 2 s; no OBS change. The "to review in play" cases are out by their table rows: Frank's and Mender's 4
projectiles are one wave (DamageOnlyWithOneProj: 1240 / 750 a target; Frank's stuns 2 s), Tara's super pulls
(BlackHoleUltiSuck PushbackStrength -150 over 4 tiles: the "pull: area super" family), Ruffs's drops a power-up
(RuffsSupplyExplosion SpawnItem RuffsBuff, CanBePickedUp). super_finish reads a whole super's damage from a
`super_audit.json` when `$ROLES_SUPER_AUDIT` names one (`python -m realgame.roles --audit FILE` lists who gets it); without it
nothing changes. To check in play: Byron's heal_panic assumes his splash heals him too (the game text: "heals
friendlies"); Griff's coins do more damage the farther they fly (DamagePercentStart 50 -> End 100), which point_blank's
premise does not match.

## Rule principle (owner, 2026-11-28)
- **Every playable brawler gets web research and its own brawler rules** for its unique mechanics: main attack, super
  and passives. Example: Piper's damage grows with distance, so she has `snipe_band`. There is no "class default only"
  end state; the class default only covers a brawler until its research is done.
- **A shared rule only for the exact same mechanic used the exact same way**: the same effect, delivered the same way
  (aimed shot / area / stacking attacks / passive), and good players use it under the same conditions. Otherwise each
  brawler gets its own rule.
  - Pull is not stun, and stun is not freeze: each effect is its own rule family.
  - Even one effect differs by delivery. Lou freezes a target by hitting it with his main attack until it freezes
    (keep shooting the same target); Buzz stuns with an aimed super. Gene pulls one target with an aimed super; Tara
    pulls everyone in an area.

## Mechanics without a rule yet
State of 2026-11-28. Most of these brawlers have their own rules since Dec 23: CHECKLIST.md is current.

Survey of every super in the tables (2026-11-28; CHECKLIST "Per super mechanic" and the `super kind` column, from
`roles.kind`). Covered so far: dash / jump supers (super_engage, super_escape, charge_cover), shotguns (point_blank),
lobbed damage (barrel_zone), single-shot attack supers (rule 4), Poco's heal, attack dashes, short-reach assassins.

| mechanic | brawlers | what a rule would do | table signal |
|---|---|---|---|
| summons / turrets | Jessie, Nita, Pam, Penny, Tick, 8-Bit, Mr. P, Amber, Eve, Juju, Meeple, Twins, ... (most of "lobbed no dmg") | place it near a fight or a choke; Pam's heal turret by herself when hurt | `SpawnCharacter` / summon rows, lobbed with no Damage |
| pull: aimed super | Gene | pull a squishy or low enemy out of cover onto me / the team | none (web research) |
| pull: area super | Tara | pull 2+ enemies together, then follow up | `super_audit.effect_tree` pull |
| stun: cone super | Frank | stun before a dive or to stop one (long windup) | `StunLengthMS` |
| stun: aimed super | Buzz | hook / stun a target, then close in | none (web research) |
| freeze: stacking attack | Lou | keep hitting one target until it freezes, then burst it | none (web research) |
| slow: area around me | Emz | super when enemies are close; kite inside the slow | `effect_tree` slow (MummyUltiAreaSlow) |
| push: wide aimed wave | Gale | push an enemy into the gas or a wall, or peel a diver | `PushbackStrength` 450 |
| cocoon | Charlie | take one of two enemies out (2v1 -> 1v1) | `SpawnCharacter` CocoonerCocoon |
| mind control | Willow | control a high-HP enemy near its mates | none (web research) |
| shields | Rosa, Buster | fire when taking burst damage or charging in | BehaviorType Shield / ProjectileShield |
| invisibility | Leon (Sandy has her cloak rules) | close in unseen, or escape | BehaviorType Invisibility |
| area buffs | Emz, Max, Jae | Emz with enemies close; Max's speed for an engage or escape | BehaviorType AreaBuff |
| one-offs | Meg, Draco, Carl, Artie, Gray, Bolt, Alli, Sprout's wall | each needs its own research and rule | ChangeCharacter, MountUp, Ww, Split, Portals, StatusEffect |
| main-attack mechanics | throwers in general; healing attacks (Byron, Pam, Gus) | throwers keep a wall between them and non-throwers; heal a mate with the attack | weapon projectile `Indirect`; heal on the weapon |

Known issue: the ~30 Attack supers with no skills.csv Damage ("lobbed no dmg", "attack no dmg") default to the
`finisher` role, so rule 4 can fire them at a weak enemy (Sprout's wall; Pam's turret is a heal_team since round 4b). Check `area_effects.csv` /
summons before relabelling: some deal their damage through an area effect (Jacky).

The profiles, rules and checklist built on this: `roles.py`, planner role rules, [WORKFLOW.md](WORKFLOW.md),
[CHECKLIST.md](CHECKLIST.md).

## Corrections made at merge
- sandy.md: codename is `Sandstorm` (desc_audit keys `Sandstorm_*`), not `Sandy` as the agent guessed.
- piper.md: cond 9 is BehaviorType == Attack; #91 lists Piper's jump as Charge, so rule 4 does not fire her jump today.
- piper_medium.md, dynamike.md: dropped Reddit mirror links that came back in search results (Reddit blocks this IP;
  the brief ruled out mirrors).

## Access (from a cloud container)
- Reddit: Reddit's own "Blocked" 403 on www / old / api / oauth / .json / .rss. Only search snippets are usable.
- fandom HTML: Cloudflare challenge; `api.php?action=parse&page=<Page>&prop=wikitext&format=json` works.
- noff.gg, exitlag, sportskeeda, destructoid: 403. brawl-up, brawlio, brawlhub, powerleagueprodigy, samurai-gamers: ok.

## Medium vs high (Piper)
| | medium | high |
|---|---|---|
| time | 100 s | 200 s |
| subagent tokens | 103 k | 119 k |
| web calls | 11 | ~24 (wiki Showdown page, 3 stats sites) |
| extra in high | | win-rate matchups, source conflicts, landing rules (wall / water, 6 tiles from others), quick-fire caveat |
| extra in medium | patch history (June 2026 HP 2500 -> 2800, Oct 2025 Auto Aimer) | |
| mistakes | cited a Reddit mirror | wrong cond 9 assumption |

Both are usable. High costs about 15 % more tokens for roughly twice the sources and a better conflicts section.

## For the full roster
- Research every playable brawler, in rounds of 6-8 (WORKFLOW step 1). Planned first round: the 8 control brawlers
  above (Gene, Tara, Frank, Buzz, Gale, Lou, Charlie, Willow), one per effect and delivery.
- One wiki API call per brawler first (infobox, super, tips), then one stats page for matchups. One bush-mechanics query
  for all brawlers, not per brawler.
- Give agents the codename list (from `obs_v5` / desc_audit) so they don't guess.
- Then confirm every number used by a rule against `skills.csv` / `super_audit` on a host.
