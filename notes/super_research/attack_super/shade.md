# Shade (codename Ghost) - attack and super research (batch 13)

## 1. Identity
- Live name **Shade**, codename `Ghost`, class assassin, rarity Epic [confirmed: gamewith [2] + clutchpoints [3]].
- HP: sim 3700 (lvl 11: 7400); live 3700 at the build (3500 at launch), **3400 since 11 Nov 2026** [confirmed: official
  Nov 2026 notes "3700 to 3400" [5] + brawlplanet 3700 [4] + table].
- Move speed: sim 820 u/s (2.73 tiles/s); live "very fast" [confirmed: gamewith [2] + table]. brawlplanet lists 855
  (site scale). Hovers over water [confirmed: clutchpoints [3] + CanWalkOverWater (notes/history/issue6-split-extras.md)].
- Trait: charges his super by being near enemies (Buzz-like radius) [confirmed: clutchpoints [3] + official Sep / Nov
  2026 notes that cut it [5][6]].
- Playstyle: very fast melee flanker; a two-armed hug that hits through walls and doubles at the centre, and a super that
  lets him walk through walls for a few seconds.

## 2. Main attack: Haunted Hug
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage (one arm / off-centre) | 800 / 1600 | 800 | yes | [confirmed] clutchpoints [3] + gamewith [2] + brawlplanet [4] + table |
| damage at the centre | 1600 / 3200 (double) | +100 % (trait GhostDeadCenterBoost 100) | yes | [confirmed] clutchpoints [3] + sportskeeda [7] + host measurement (1600 vs 3200, hyper wave c5) |
| range | 3.7 tiles | 3.67 tiles (CastingRange 11) | yes | [confirmed] brawlplanet [4] + table |
| reload | 0.8 s ("very fast") | 800 ms per bar | yes | [confirmed] brawlplanet [4] + gamewith [2] + table |
| ammo | not given | 3 | ? | [unconfirmed: tried gamewith, clutchpoints, brawlplanet] [v68 table: table only, skills GhostWeapon MaxCharge = 3] |
| arc | 150 degrees | Spread 300 | ? (unit) | [wiki-only: clutchpoints [3]] [v68 table: confirmed, skills GhostWeapon Spread = 300; matches if the source quotes the half-angle (table Spread is the full fan in degrees, gadget_check.py); same 2:1 for 7 brawlers] |
| windup | "brief windup" (no time) | CastingTime 350 ms | ? | [wiki-only: clutchpoints [3]] (number unconfirmed) [v68 table: table only, skills GhostWeapon CastingTime = 350 (0.35 s)] |
| hits to charge super | not given (trait also charges) | UltiChargeMul 100 | ? | [unconfirmed: tried clutchpoints, gamewith] [v68 table: table only, characters Ghost UltiChargeMul = 100] |

**How it works**
- Melee: two arms sweep a wide arc in front of him after a short windup; an enemy at the centre, where the arms meet,
  takes double damage [confirmed: clutchpoints + sportskeeda + table trait]. Sim: has it (client melee 0xb5ad54 with
  MeleeDeadCenterBoost; measured 1600 off-aim vs 3200 centred).
- Hits through walls (MeleeAttackPiercesEnvironment) [confirmed: gamewith + sportskeeda + table]. Sim: client flag, same.
- He can move while attacking (CanMoveAtSameTime); InterruptType 2 [single-source: table only].
- Spooky Speedster: a centre hit gives a short speed boost, 15 % -> 20 % on 1 Sep 2026 [confirmed: official Aug 2026
  notes + timesaver]. Sim: off (issue47: no hook for melee_dead_center_reward).

## 3. Super: Incorporeal Form
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| dash length | "short distance forward" | 3.33 tiles (CastingRange 10, AlwaysCastAtMaxRange) | ? | [unconfirmed: tried clutchpoints, sportskeeda, gamewith] [v68 table: table only, skills GhostUlti CastingRange = 10 (3.33 tiles); AlwaysCastAtMaxRange true] |
| dash speed | not given | ChargeSpeed 3000 | ? | [unconfirmed: tried clutchpoints, sportskeeda] [v68 table: table only, skills GhostUlti ChargeSpeed = 3000 (10 tiles/s)] |
| form duration | 6 s at the build; 4 s since 11 Nov 2026 | GhostIncorporeal 120 ticks = 6 s | yes (build) | [confirmed] official Nov 2026 [5] + hyper.c DC_TICKS comment |
| speed boost | yes, no number | in the status row (not on card) | ? | [unconfirmed: tried gamewith, clutchpoints, sportskeeda] |
| damage | none | 0 | yes | [confirmed] gamewith [2] + clutchpoints [3] + table (no Damage) |
| super charge rate | -15 % near enemies (16 Sep 2026), -12 % rate and -13 % trait (11 Nov 2026) | build values | no | [confirmed] seemeta [6] + official Nov 2026 [5] |
| Hardened Hoodie | 30 % less damage in the form; 20 % since 11 Nov 2026 | off | ? | [confirmed] gamewith [2] + clutchpoints [3] + official Nov 2026 [5] |

**How it works**
- A short dash forward, then Shade becomes incorporeal: he moves straight through walls and other environment, faster
  [confirmed: gamewith + sportskeeda + clutchpoints]. Sim: the dash is client Charge type 25; whether env.c's mover lets
  him walk through walls while the status runs is unknown (no host code found for it).
- The form lasts 6 s in the build (4 s live now) [confirmed: official Nov 2026 notes]. Sim: 6 s status row.
- Whether he can attack during the form: not documented; the hypercharge text ("attacks during its Hypercharged Super all
  deal maximum damage") implies he can [single-source (wiki-only): hyper card text in hyper.c]. Sim: hypercharged forced dead centre has
  it (hyper.c hyper_dead_centre, measured 3360 off-aim).
- Super charge comes from hits and from standing near enemies (trait) [confirmed: clutchpoints + official notes].
  Sim: the near-enemy charge is not on the card; unknown.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| dead-centre hug | an enemy at the centre of the arc takes 2x | aimed shot (melee) | aim straight at an enemy within ~3 tiles; prefer targets that stand still | has it (measured) | own rule |
| hug through walls | the melee hits through walls | aimed shot (melee) | enemy within 3.67 tiles behind a wall: hit without stepping out | has it (client flag) | own rule |
| walk through walls | super: incorporeal, faster, passes environment for 6 s (4 s live) | dash + passive | flank through a wall to a target 4-10 tiles away, or escape through a wall at hp < 40 % | unknown | super_engage / super_escape with a wall-pass condition |
| proximity super charge | super charges near enemies | passive | stay within ~5 tiles of enemies, in cover | unknown | own rule (Buzz-like) |
| Spooky Speedster | speed boost after a centre hit | passive | chase after a centre hit | missing (issue47) | own rule |

Rule sketches:
- dead-centre hug: enemy within 3.5 tiles and in the aim line -> hug at its centre ("shade_centre_hug").
- hug through walls: enemy within 3.67 tiles, a wall between, no line of sight needed -> hug from cover ("shade_wall_hug").
- proximity charge: super not ready, enemy within 5 tiles, cover available -> hold near it behind a wall ("shade_lurk_charge").
- Spooky Speedster: centre hit landed and target hp < 50 % -> chase ("shade_speed_chase").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| health | 3700 | 3400 | official 11 Nov 2026 | med | patch after 68.278.1 |
| super duration | 6 s | 4 s | official 11 Nov 2026 | med | patch after 68.278.1 |
| super charge | build rates | -15 % near enemies, -12 % rate, -13 % trait | seemeta (16 Sep 2026), official Nov 2026 | med | patch after 68.278.1 |
| Jump Scare gadget | slow area r1000 (GhostSpookyArea) | reworked into a short jump that fears, r600, 24 s cooldown | timesaver, official Sep / Nov 2026 | low | patch after 68.278.1 |
| Spooky Speedster / Hardened Hoodie | no effect | 20 % speed / 20 % reduction | issue47, official notes | low | host gap (no hook) |

## 6. Planner note
super_role: engage_dash (flank through walls) + escape_dash (leave through walls); stealth-like utility, no damage.

## 7. Gaps
- Live dash length, form speed boost, windup time, ammo: no source with numbers.
- Needs sim measurement: does the host let him walk through walls during GhostIncorporeal (env.c mover); his speed in
  the form; whether the near-enemy super charge exists on the host; windup 350 ms vs live.

## 8. Sources
1. Repo: sim_cards/Ghost.md; engine/native/loader/hyper.c (hyper_dead_centre, DC_TICKS 120); notes/issue47.md,
   history/issue6-split-extras.md, desc_audit.md; .task-notes/hyper-wave4/c5.md (1600 vs 3200 measured).
2. https://gamewith.net/brawl-stars/50010 - gamewith (stored copy, updated 8 Jun 2025): 800, through walls, Epic, star powers.
3. https://clutchpoints.com/gaming/brawl-stars-shade-guide - clutchpoints (2 Jan 2025): level table 800 / centre 1600, 150 deg arc, windup, trait, water.
4. https://www.brawlplanet.com/brawlers/shade - brawlplanet (Dec 2026, stored copy): 3700, 800, 3.7 tiles, 0.8 s, speed 855 (site scale).
5. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026: HP 3700 -> 3400, super 6 s -> 4 s, charge cuts.
6. https://seemeta.com/en/brawl-stars/balance-changes - seemeta (updated 7 Dec 2026): 16 Sep 2026 maintenance nerfs, Sep buff.
7. https://sportskeeda.com/mobile-games/shade-brawl-stars-main-attack-super - sportskeeda (stored copy, pre-release Nov 2024): 1600 per arm, 3200 both, walls.
8. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ - official, 1 Sep 2026: Spooky Speedster 15 -> 20 %, Jump Scare / Long arms changes.
9. https://timesaver.gg/blog/brawl-stars-september-2026-balance-changes - timesaver (8 Sep 2026): Jump Scare rework.
10. Failed: https://www.noff.gg/brawl-stars/app/brawler/shade (client_error); no fandom page came up in search.

SUMMARY | Shade | Ghost | values confirmed=8 unconfirmed=7 | behaviours confirmed=6 single-source=2 no-source=0 | custom rules=5 (sim has=2 wrong=0 missing=1 unknown=2) | mismatches high=0 med=3 low=2 | top: HP 3700 vs 3400, super 6 s vs 4 s (Nov 2026)
