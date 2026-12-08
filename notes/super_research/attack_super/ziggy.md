# Ziggy (codename Fury) - attack and super research (batch 18)

## 1. Identity
- Live name **Ziggy** (the table's display name "Fury" is a placeholder; the card texts in desc_audit.md say "Ziggy"),
  codename `Fury`, class controller, rarity Mythic [confirmed: metaforge [4] + yardbarker [5]; class also = table].
- HP: sim 3200 (lvl 11: 6400); live 3200 / 6400 since the Feb 2026 buff (6000 -> 6400 at lvl 11) [confirmed: official
  Feb 2026 [8] + metaforge [4] + brawlplanet [3] + table]. Launch value was 2800 [wiki-only: yardbarker [5]]. [v68 table: different, characters Fury Hitpoints = 3200; 2800 is the launch value, before the Feb 2026 buff and the v68 build]
- Move speed: sim 770 u/s (2.57 tiles/s, "fast"); live 770 [confirmed: liquipedia [2] + table].
- Playstyle: long-range controller that calls delayed lightning strikes on a spot (over walls) and sends a big slow-moving
  storm down a lane to zone and chip.

## 2. Main attack: Ta-Da!
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 950 / 1900 at the build; 1050 / 2100 since 11 Nov 2026 | 950 | yes (build) | [confirmed] official Nov 2026 [6] + brawlplanet [3] + metaforge [4] + table |
| range | 7.33 tiles | 7.33 (CastingRange 22) | yes | [confirmed] liquipedia [2] + metaforge [4] + table |
| reload | 1.8 s | 1800 ms | yes | [confirmed] brawlplanet [3] + metaforge [4] + table (liquipedia stored copy says 1.7 s) |
| ammo | 3 | 3 | yes | [confirmed] metaforge [4] + table |
| strikes per shot | 1 | 1 | yes | [confirmed] liquipedia [2] + yardbarker [5] + table |
| projectile speed | 29000 | 29000 (Indirect, Gravity 250) | yes | [confirmed] liquipedia [2] + table |
| strike delay | 750 ms (700 -> 750, Apr 2026) | not on the card | ? | [confirmed] official Apr 2026 [7] (sim field unknown) |
| strike area radius | not given | projectile Radius 0; the area row is not on the card | ? | [unconfirmed: tried liquipedia, brawlplanet, metaforge, yardbarker] [v68 table: table only, area_effects_logic FuryExplosion Radius = 450 (1.5 tiles)] |
| super charge per hit | 20.4 % (about 5 hits) | UltiChargeMul 80 | ? | [wiki-only: liquipedia [2]] [v68 table: not in tables; per-hit charge is a formula result; UltiChargeMul 80 matches notes] |
| super charge rate | 85 -> 80 (Apr 2026) | UltiChargeMul 80 | yes | [confirmed] official Apr 2026 [7] + table |
| Great Ziggini bonus | 18 % at the build; 7 % since 11 Nov 2026 | FuryWeaponSp 1130 = 950 x 1.19 | yes (build) | [confirmed] official Nov 2026 [6] + liquipedia [2] + table |

**How it works**
- Not a travelling bullet: a lightning strike is summoned at the aimed spot and lands after a short, visible delay
  (750 ms live), dealing area damage there [confirmed: liquipedia [2] + yardbarker [5] + official Apr 2026 [7]].
  Sim: client weapon with an Indirect (lobbed) 29000-speed projectile, AimIndirectAsFlat; how the delay is produced and
  whether it is 700 or 750 ms in the build: sim unknown.
- Because it lands on the spot, walls between Ziggy and the target do not block it [confirmed: liquipedia "at a
  targeted area" [2] + table Indirect]. Sim: same (Indirect projectile; obs_v5 marks him thrown).
- After a strike hits, the next main attack switches to a critical version (+18 % at the build) through
  SkillChangeType -> FuryWeaponSp (AlwaysCriticalHit) [confirmed: official Nov 2026 [6] + table]. This is the
  Great Ziggini star power; sim: Fury_unique_2 is "off/generic" (issue47, issue20), but the switch sits in the base
  weapon row, so whether the sim does it without the star power is unknown.
- He can move while attacking (CanMoveAtSameTime) [single-source: table only; tried liquipedia, metaforge].

## 3. Super: Ziggy's Fantastical Storm
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 700 / 1400 per second | 700 | yes | [confirmed] yardbarker [5] + metaforge [4] + table |
| range | 13.33 tiles (always max range) | 13.33 (CastingRange 40, AlwaysCastAtMaxRange) | yes | [confirmed] liquipedia [2] + metaforge [4] + table |
| width | 10 tiles | Radius 1500 u = 5-tile radius | yes | [confirmed] liquipedia [2] + table |
| travel speed | 1000, 500 while an enemy is inside | Speed 1000, TravelType 14 var 50 | yes | [confirmed] liquipedia [2] + table |
| duration | 3-8 s | from speed and range (about 4 s at full speed) | ? | [wiki-only: liquipedia [2]] [v68 table: confirmed, area_effects_logic FuryUltiArea MinTimeMs = 3000 (3 s); TimeMs 10000] |
| super charge rate | +6 % (1 Sep 2026) | build rate | no | [confirmed] official Aug 2026 notes [9] |
| Thunderstruck slow | 20 % for 1 s | Fury_unique_1 off | no | [confirmed] liquipedia [2] + metaforge [4] + desc_audit card |
| hypercharge | storm returns at max range / lifetime | FuryOverchargedUltiProjectile -> Return | yes | [confirmed] liquipedia [2] + brawlplanet [3] + ret_codes.h |

**How it works**
- A giant storm travels straight to max range across the map, through walls (PassesEnvironment) and through brawlers
  (PiercesCharacters) [confirmed: brawlplanet "travels rapidly across the environment" [3] + liquipedia [2] + table].
  Sim: client projectile with CustomObject FuryUltiArea.
- It slows to half speed while an enemy brawler is inside, so it stays longer on targets ("the more damage it causes
  extends its length") [confirmed: liquipedia [2] + yardbarker [5] + brawlplanet [3] + table TravelType 14 / 50].
  Sim: TravelType 14 is client code; unknown.
- Damage over time from the attached area, 700/s at lvl 1 [confirmed: yardbarker [5] + table]. Sim: env.c skips a
  NULL-owner attach on "Fury's super" (0xb29350, removed server code) to avoid a crash; whether the area still damages:
  unknown, needs a measurement.
- Hypercharged storm comes back to Ziggy at max range [confirmed: liquipedia [2] + metaforge [4]]. Sim: has the return
  pair in ret_codes.h (hyper_supers_all.patch).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| delayed point strike | lightning lands on a spot after ~0.75 s, over walls | aimed area (delayed) | enemy 4-7.3 tiles away that is still, in a bush, behind a wall, or channelling | has it (client Indirect weapon; delay value unknown) | own rule |
| Great Ziggini crit | a hit makes the next strike critical (+18 % build, +7 % live) | stacking | after a hit, keep the next strike on the same target within 1.8 s | unknown (SkillChangeType in the base row; SP "off") | own rule |
| slowing storm | storm crawls at half speed over enemies, 700/s, through walls | area (travelling) | 2+ enemies in a lane 5-13 tiles, an enemy holding a zone / choke / gem spot, or to push enemies off a point | unknown (NULL-owner attach skipped in env.c) | own rule (zone) |
| Thunderstruck | brawlers hit by the storm are slowed 20 % for 1 s | passive | always with the storm | missing (Fury_unique_1 off, issue47) | own rule |

Rule sketches:
- delayed point strike: enemy 4-7.3 tiles, enemy speed low or behind a wall / in a bush -> strike at its position plus
  0.75 s of its motion ("ziggy_lead_strike").
- Great Ziggini: last strike hit < 1.8 s ago and ammo >= 1 -> strike the same target ("ziggy_crit_follow").
- slowing storm: super ready and (>= 2 enemies within 3 tiles of the aim line 5-13 tiles out, or an enemy on the
  objective) -> cast storm down that line ("ziggy_storm_zone").
- Thunderstruck: storm cast and an enemy inside -> follow with strikes at it ("ziggy_storm_chase").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| main attack damage | 950 | 1050 (11 Nov 2026) | official Nov 2026 [6] | med | patch after 68.278.1 |
| Great Ziggini bonus | +18 % (1130) | +7 % | official Nov 2026 [6] | low | patch after 68.278.1 |
| super charge rate | build rate (80) | +6 % (1 Sep 2026) | official Aug 2026 notes [9] | low | patch after 68.278.1 |
| crit row reload | FuryWeaponSp RechargeTime 1900 vs base 1800 | Oct 2025: "no longer reloads slower while The Great Ziggini is active" | liquipedia [2] | low | unknown (Feb 2026 -5 % maybe not applied to the Sp row) |

## 6. Planner note
super_role: zone (storm crawls over enemies and holds a lane / objective), secondary finisher (700/s through walls).

## 7. Gaps
- Strike delay in the build (700 or 750 ms) and the strike's area radius: neither is on the card.
- Needs sim measurement: does the storm deal damage after env.c's NULL-owner skip; does it slow to 500 on enemies; does
  the crit switch (FuryWeaponSp) happen without the star power; storm lifetime.
- Live super duration (3-8 s) from one source only.

## 8. Sources
1. Repo: sim_cards/Fury.md; notes/desc_audit.md (Ziggy card texts), notes/issue47.md, notes/issue20.md;
   engine/native/loader/env.c (0xb29350 NULL-owner skip), ret_codes.h / hyper_supers_all.patch (hypercharge return).
2. https://liquipedia.net/brawlstars/Ziggy - liquipedia (stored copy): speed 770, range, 29000, super width 10, speed 1000/500, 3-8 s, history Oct-Nov 2025.
3. https://www.brawlplanet.com/brawlers/ziggy - brawlplanet: 3200 HP, 950, 7.3 tiles, 1.8 s, super text.
4. https://metaforge.app/brawlstars/brawlers/ziggy - metaforge (stored copy): Mythic, controller, 3200 / 6400, 950, 1.8 s, 3 ammo, super 700, 13.33 tiles.
5. https://www.yardbarker.com/video_games/articles/brawl_stars_ziggy_guide_best_setup_for_new_mythic_brawler/s1_17123_42946867 - launch guide (Oct 2025): 2800 HP, 880 attack, super 700/s, storm lengthens.
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026: 950 -> 1050, Ziggini 18 -> 7 %.
7. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ - official, Apr 2026 (published 12 May 2026): delay 700 -> 750, charge 85 -> 80.
8. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 - official, Feb 2026: HP 6000 -> 6400, reload -5 %.
9. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official, 1 Sep 2026: super charge +6 %.
10. https://seemeta.com/en/brawl-stars/balance-changes - seemeta (Feb-Sep 2026 list): same Ziggy entries as 7-9.
11. Failed: seemeta Ziggy brawler page (card not in the fetched text); no fandom page in search.

SUMMARY | Ziggy | Fury | values confirmed=19 unconfirmed=4 | behaviours confirmed=7 single-source=1 no-source=0 | custom rules=4 (sim has=1 wrong=0 missing=1 unknown=2) | mismatches high=0 med=1 low=3 | top: main attack 950 vs 1050 live (11 Nov 2026 buff)
