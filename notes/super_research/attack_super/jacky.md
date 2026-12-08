# Jacky (codename Driller), batch 10

## 1. Identity
- Live name Jacky, codename Driller, class tank (Heavyweight until 27/10/21), rarity Super Rare [confirmed: S1 + S2].
- HP: live 5200 lvl 1 since the 8 Jul 2026 maintenance (5000 -> 5200) = sim Hitpoints 5200 [confirmed: S3 official + sim].
- Move speed: live "fast", same as other tanks [wiki-only: S1, S2]; sim Speed 770 = 2.57 tiles/s [unconfirmed: tried S1, S2]. [v68 table: table only, characters Driller Speed = 770 (2.57 tiles/s)]
- Playstyle: walks into enemies and shakes the ground around her; the area goes through walls; the super pulls nearby
  enemies in. Super charges only from damage taken (trait).

## 2. Main attack: Groundbreaker
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1240 lvl 1 (since 31/08/22) | DrillerDamageArea Damage 1240 | yes | [confirmed: S1 + S2 + sim] |
| radius | circle around her, no tile value | Radius 1000 = 3.33 tiles; CastingRange 10 = 3.33 tiles | ? | [unconfirmed: tried S1, S2] [v68 table: table only, area_effects_logic DrillerDamageArea Radius = 1000 (3.33 tiles)] |
| reload | 1.8 s | RechargeTime 1800 | yes | [confirmed: S1 + sim] |
| ammo | not stated | MaxCharge 3 | ? | [unconfirmed: tried S1, S2] [v68 table: table only, skills DrillerWeapon MaxCharge = 3] |
| hit timing | instant, no travel; delay +25 % (26/03/20) | ActiveTime 150, area TimeMs 300, MsBetweenAttacks 1000 | ? | [wiki-only: S1] [v68 table: table only, skills DrillerWeapon ActiveTime = 150] |
| moves while attacking | yes | CanMoveAtSameTime true | yes | [confirmed: S1 (aim optional, keeps walking) + sim] |
| hits to charge super | trait: 2.4x max HP of damage taken; hits charge nothing | UltiChargeMul 82 | ? | [wiki-only: S1] [v68 table: confirmed, characters Driller ChargeUltiFromDamage = 240 (2.4x)] |

**How it works**
- A ring of damage centred on Jacky, instant (no projectile), follows her (AreaEffectFollowType follow); aiming only
  shows the area [confirmed: S1 + sim area row]. Sim: has it; the client's spawnAreaEffect is compiled out, so
  superfix.c rebuilds the area from libg's helper chain (Jacky named in its header; task notes list Jacky as working).
- Hits every enemy in the circle, including behind walls (about a tile behind them) [single-source (wiki-only): S1]. Sim: libg area
  apply, no wall check expected; unknown (not measured).
- No falloff, knockback or status [confirmed: S1 + sim row (Type Damage only)].
- Does not break walls [unconfirmed: tried S1]. Sim: area Type Damage has no wall break.
- Counter Crush star power: 30 % of damage taken returns as a Groundbreaker in a ~4-tile radius [confirmed: S1 + S2 +
  table DrillerReflectArea Radius 1200 = 4 tiles]. Sim: missing (issue47: "not implemented").
- Hardy Hard Hat star power: -20 % damage taken, raised to 25 % in the 1 Sep 2026 notes [confirmed: S1 + S4 official].
  Sim: has 20 % (issue47 measured 936 -> 749 = 0.80 x).

## 3. Super: Holey Moley!
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | none stated | no Damage on DrillerUltiArea | yes (none) | [wiki-only: S1, S2 give no damage] |
| pull radius | "up to 3 tiles" | Radius 1500 = 5 tiles | differs | [wiki-only: S1] [v68 table: different, area_effects_logic DrillerUltiArea Radius = 1500 (5 tiles); no patch date named; live 3 tiles vs table 5 tiles] |
| pull stops at | 1.33 tiles from Jacky | PushbackDeadzone 400 = 1.33 tiles | yes | [confirmed: S1 + sim] |
| pull strength | not stated | PushbackStrength -150 (pull) | ? | [unconfirmed: tried S1, S2] [v68 table: table only, area_effects_logic DrillerUltiArea PushbackStrength = -150] |
| duration | not stated | area TimeMs 1000, skill ActiveTime 500 | ? | [unconfirmed: tried S1] [v68 table: table only, area_effects_logic DrillerUltiArea TimeMs = 1000] |
| activation delay | none (removed 28/09/21), moves while using | CanMoveAtSameTime true | yes | [confirmed: S1 + sim] |
| hypercharge slow | 1.5 s, "8.67 tiles" | DrillerOverchargedUltiArea r1500, slow 10 % 30 ticks refreshable | 1.5 s yes / radius differs | [wiki-only: S1 radius; 1.5 s confirmed S1 + S2 + sim] [v68 table: different, area_effects_logic DrillerOverchargedUltiArea Radius = 1500 (5 tiles); tag is on radius; slow DurationTicks 30 (1.5 s) and SpeedReducePercent 10 match] |

**How it works**
- Instant pull area around her: every enemy inside is dragged toward her and stops ~1.33 tiles away; enemies already
  closer are knocked back slightly [confirmed: S1 + sim PushbackDeadzone]. Sim: has it, the area rebuilt by superfix.c
  (spawnAreaEffect compiled out), pull from libg's Pushback area.
- Pulls toward where she stood at activation, even if she moves [single-source (wiki-only): S1]. Sim: AreaEffectFollowType follow, so
  the area may move with her; unknown.
- Reveals pulled bush / invisible enemies [single-source (wiki-only): S1]. Sim: unknown.
- Her ammo does not reload during the super [single-source (wiki-only): S1]. Sim: unknown.
- The pull sets up her own Groundbreaker or a teammate's area attack [single-source (wiki-only): S1].
- No damage reduction since 27/10/21 [single-source (wiki-only): S1]. Sim: none, same.
- Hypercharge (Seismic Event) adds a slow for 1.5 s [confirmed: S1 + S2 + sim]. Sim: shipped area row; whether the
  overcharged area is used is not checked here.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| through-wall ring | 3.33-tile circle around her, hits behind walls | area | enemy within 3 tiles, even across a wall; keep walking while attacking | has it (superfix area; walls not measured) | own rule (closest: point_blank, but main attack, no aim) |
| pull super | drags enemies within 5 tiles to 1.33 tiles | area | 1-2 enemies 2-5 tiles away and her ammo >= 2 (pull, then hit); pull a carrier off a goal or gem zone | has it (superfix area) | own rule |
| damage-taken charge | super charges only from damage received | passive | take trades with hp > 50 % to fill the super | unknown | own rule |
| Counter Crush | reflects 30 % of damage taken in a 4-tile ring | passive | stand close to attackers | missing (issue47) | own rule |
| Hardy Hard Hat | -25 % damage taken (sim 20 %) | passive | always | has it wrong (20 %) | own rule |

Rule sketches
- quake_close: enemy within 3.2 tiles (walls ignored) and ammo >= 1 -> attack ("Groundbreaker hits all around, through walls").
- pull_combo: super ready and 1+ enemy 2-5 tiles away and ammo >= 2 -> super, then attack next tick ("pull into the quake").
- pull_objective: super ready and enemy holding the ball / gems within 5 tiles -> super ("drag the carrier in").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| super pull radius | 1500 = 5 tiles | "up to 3 tiles" (old wiki copy) | S1, table | med (if the wiki is right) | unknown (wiki may be stale; table is the game's own) |
| Hardy Hard Hat | 20 % | 25 % (1 Sep 2026 notes) | S4 | low (star power) | patch after 68.278.1 |
| Counter Crush | not applied | 30 % reflect | S1, notes/issue47.md | low (star power off by default) | host: no hook |
| hypercharge slow radius | 5 tiles | 8.67 tiles (wiki) | S1 | low | unknown |

## 6. Planner note
- super_role: utility (pull) + engage. Why: no damage and no movement for Jacky, but it drags enemies into her 3.33-tile
  quake; used as an engage tool or to pull objective carriers.

## 7. Gaps
- Super pull radius: measure the farthest enemy pulled (expect 1500 u from the table).
- Through-wall hits of the quake in the sim: dummy 1 tile behind a wall within 3 tiles.
- Whether the pull area follows her when she moves (follow type) vs live "pulls to where she stood".
- Live 2025-2026 fandom history (stored copy ends 27/08/24); official notes checked Feb-Nov 2026.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Jacky - fandom (stored copy, history to 27/08/24): damage, reload, pull 3 tiles / 1.33 tiles, walls, star powers.
2. https://gamewith.net/brawl-stars/48119 - GameWith, 8 Jun 2025 (stored copy): 1240 damage, hypercharge 1.5 s, star powers.
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official, 3 Aug 2026 (Jul 8 maintenance): HP 5000 -> 5200.
4. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ - official, 1 Sep 2026: Hardy Hard Hat 20 -> 25 %.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-april-2026/ - official, 12 May 2026: Arena-only lines.
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026 - official, 11 Nov 2026: no Jacky lines.
7. /home/user/bsrl-sim superfix.c header, notes/issue47.md, desc_audit.md; game tables csv_logic (skills,
   area_effects_logic, status_effects_logic); sim card Driller.md.

SUMMARY | Jacky | Driller | values confirmed=9 unconfirmed=11 | behaviours confirmed=6 single-source=6 no-source=1 | custom rules=5 (sim has=2 wrong=1 missing=1 unknown=1) | mismatches high=0 med=1 low=3 | top: super pull radius 5 tiles in sim vs 3 tiles on old wiki
