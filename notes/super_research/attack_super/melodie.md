# Melodie (codename AxeJuggler) - attack and super research (batch 13)

## 1. Identity
- Live name **Melodie** (table display "Melody"; host comments say Melodie), codename `AxeJuggler`, class assassin,
  rarity Mythic [community: gamewith [2]].
- HP: sim 3800 (lvl 11: 7600); live 3800 at the build, 4000 since 1 Sep 2026 [confirmed: official Aug 2026 notes [3] +
  seemeta [6] + timesaver [7]; brawlplanet Dec 2026 lists 4000 [5]].
- Move speed: sim 720 u/s (2.4 tiles/s); live "normal" [confirmed: gamewith [2] + table]. brawlplanet lists 750 (its own
  scale: it lists +30 over the table for every brawler checked in this batch).
- Playstyle: long-range poke that "collects" up to 3 orbiting notes on hits, then dives with a 3-use dash super so the
  notes brush through enemies.

## 2. Main attack: Monster Notes
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 460 / 920 at the build; 500 / 1000 since 11 Nov 2026 | 460 | yes (build) | [confirmed] gamewith [2] + clutchpoints [8] + table; official Nov 2026 [4] |
| orbiting note damage | 920 / 1840 (2x the shot) at the build; 1000 since 11 Nov 2026 | AxeJugglerProjectile2 damage not on card | ? | [confirmed] official Nov 2026 [4] + clutchpoints [8]; sim unknown |
| range | 8 tiles | 8.0 tiles (CastingRange 24) | yes | [confirmed] brawlplanet [5] + table |
| reload | 1.5 s | 1500 ms per bar | yes | [confirmed] brawlplanet [5] + sportskeeda [9] + table |
| ammo | not given | 3 | ? | [unconfirmed: tried gamewith, sportskeeda, brawlplanet] [v68 table: table only, skills AxeJugglerWeapon MaxCharge = 3] |
| projectiles per shot | 1 | NumBulletsInOneAttack 1 | yes | [confirmed] sportskeeda [9] + table |
| projectile speed | not given | 4500 | ? | [unconfirmed: tried sportskeeda, brawlplanet] [v68 table: table only, projectiles_logic AxeJugglerProjectile Speed = 4500 (15 tiles/s)] |
| projectile radius | not given | 125 | ? | [unconfirmed: tried sportskeeda, brawlplanet] [v68 table: table only, projectiles_logic AxeJugglerProjectile Radius = 125] |
| max notes | 3 | ChainBulletsMax 3 | yes | [confirmed] sportskeeda [9] + clutchpoints [8] + table |
| note lifetime | 8 s (10 s with Extended Mix) | not on card | ? | [confirmed] sportskeeda [9] + clutchpoints [8]; sim unknown |
| orbit radius | not given | 650 u (TravelTypeVariable, hyper.c comment) | ? | [unconfirmed: tried sportskeeda, clutchpoints] [v68 table: table only, projectiles_logic AxeJugglerProjectile2 TravelTypeVariable = 650] |
| orbit speed | not given | Speed 860 read as u/s along the ring (host guess: a lap in 4.7 s) | ? | [unconfirmed: tried sportskeeda, clutchpoints] [v68 table: table only, projectiles_logic AxeJugglerProjectile2 Speed = 860] |
| hits to charge super | 4 (25 % per hit) | UltiChargeMul 180 (meaning unmeasured) | ? | [wiki-only: sportskeeda [9]] [v68 table: not in tables; hits-to-super is a formula result; UltiChargeMul 180 (UltiChargeUltiMul 100) matches notes] |

**How it works**
- A single fast straight projectile; she can move while firing (CanMoveAtSameTime) [confirmed: gamewith + sportskeeda
  for the shot; table for the move]. Sim: client attack, same.
- A hit spawns one note that orbits her (chain bullet AxeJugglerProjectile2, ExecuteChainSpecialCase 4), up to 3; a hit
  with 3 notes refreshes the oldest [single-source (wiki-only): sportskeeda [9]]. Sim: has the ring (hyper.c circle_travel, TravelType 8,
  notes/history/issue63.md "Melodie works"); the refresh rule unknown.
- A miss removes one orbiting note [single-source (wiki-only): sportskeeda [9]]. Sim: unknown.
- Each note damages enemies it passes through on its orbit, for 2x the shot's damage [confirmed: official Nov 2026 notes
  + clutchpoints table]. Sim: has it (circling projectiles hit), but the orbit speed is a host guess, so hits per lap
  may differ [unconfirmed sim side].
- Notes vanish after 8 s [confirmed: sportskeeda + clutchpoints]. Sim: lifetime row not on the card; unknown.
- No pierce, bounce or area on the shot itself [single-source: table only].

## 3. Super: Catchy Chorus
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| uses per super | 3 dashes | not on the card | ? | [confirmed] gamewith [2] + sportskeeda [9] + clutchpoints [8]; sim unknown |
| dash length | not given ("forward") | 5.33 tiles (CastingRange 16, AlwaysCastAtMaxRange) | ? | [unconfirmed: tried sportskeeda, clutchpoints, gamewith] [v68 table: table only, skills AxeJugglerUlti CastingRange = 16 (5.33 tiles)] |
| dash speed | not given | ChargeSpeed 3700 (12.3 tiles/s) | ? | [unconfirmed: tried sportskeeda, clutchpoints] [v68 table: table only, skills AxeJugglerUlti ChargeSpeed = 3700 (12.3 tiles/s)] |
| dash damage | none | 0 (no Damage on the ulti row) | yes | [confirmed] clutchpoints [8] + sportskeeda [9] + table |
| charge lost on death | yes at the build; kept since 11 Nov 2026 | ? | ? | [confirmed] official Nov 2026 [4] |
| hypercharge notes | up to 3, 300 dmg each (card 3 / 120) | AxeJugglerOverchargedProjectile2 via hyper.c | yes | [wiki-only: gamewith [2]] + desc text in hyper.c [v68 table: different, cards AxeJuggler_overcharge Value2 = 120; note count Value 3 matches; Value2 120 (240 lvl 11), not 300; display formula not decoded, could be post-build change] |

**How it works**
- Three separate dashes in any direction; the next super cannot charge until all three are used [confirmed:
  sportskeeda + clutchpoints]. Sim: the card has no use counter; unknown whether the host gives 3 dashes or 1.
- The dashes themselves deal no damage; the damage comes from the orbiting notes she drags through enemies [confirmed:
  clutchpoints + sportskeeda]. Sim: has the notes; dash damage 0 matches.
- Fixed-length dash (AlwaysCastAtMaxRange) [single-source: table only]. Sim: client Charge type 5.
- Walls: whether a dash stops at walls is not documented [unconfirmed: tried sportskeeda, clutchpoints, gamewith].
  Sim: unknown (facts sjump true).
- Hypercharge Flash Mob adds up to 3 hypercharge notes [confirmed: gamewith + desc text]. Sim: has it (hyper.c
  hyper_axe_card, measured in hyper wave c4).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| orbiting notes | each hit adds a note (max 3) that circles her and hits for 2x the shot | stacking | build 2-3 notes at 6-8 tiles, then close to < 1.5 tiles (the ring, ~2.2 tiles) | has it (ring; orbit speed a host guess) | own rule |
| note loss on miss | a miss removes a note | stacking | with 2+ notes, do not fire at targets > 7 tiles or behind cover | unknown | own rule |
| 3-use dash super | three dashes, no damage | dash | notes >= 2: dash through an enemy within 5 tiles; keep 1 dash to leave at hp < 40 % | unknown (use count) | own rule (engage + dash_escape in one) |
| Fast Beats | +6 % move speed per note | passive | with 3 notes she out-runs normal-speed enemies | missing (issue47: no host hook) | own rule |

Rule sketches:
- orbiting notes: notes >= 2, enemy 1.5-5 tiles, hp > 40 % -> walk or dash so the enemy sits on the note ring ("melodie_note_brush").
- note loss: notes >= 2 and no target within 7 tiles in line of sight -> hold fire ("melodie_keep_notes").
- 3-use dash: super ready, notes >= 2, enemy within 5 tiles -> dash through it, keep the last dash for escape ("melodie_chorus_dive").
- Fast Beats: notes == 3 and enemy chasing -> kite at 6-8 tiles ("melodie_fast_kite").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| health | 3800 | 4000 | official 1 Sep 2026 [3] | med | patch after 68.278.1 |
| shot / note damage | 460 / (note row unknown) | 500 / 1000 | official 11 Nov 2026 [4] | med | patch after 68.278.1 |
| Perfect Pitch gadget | 25 % speed, 60 % orbit, 14 s (desc_audit) | 35 %, 70 %, 10 s | official 1 Sep 2026 [3] | low | patch after 68.278.1 |
| super charges on death | lost (build rule, assumed) | kept | official 11 Nov 2026 [4] | low | patch after 68.278.1 |
| Fast Beats / Extended Mix | no effect | +6 % speed per note / +25 % note life | issue47, desc_audit, gamewith | low | host gap (no hook) |

## 6. Planner note
super_role: engage_dash (three no-damage dashes that carry the note ring through enemies) + escape_dash (a spare dash
gets her out). Not a finisher by itself: damage depends on notes held.

## 7. Gaps
- Live dash length, dash speed, orbit radius / speed, ammo: no source with numbers.
- Needs sim measurement: does the host give 3 dashes per super; note damage per pass and hits per lap (orbit speed is a
  guess); note lifetime; whether a miss removes a note; dash vs walls.

## 8. Sources
1. Repo: sim_cards/AxeJuggler.md; engine/native/loader/hyper.c (circle_travel, hyper_axe_card); notes/issue47.md,
   history/issue63.md, history/issue46.md, desc_audit.md; .task-notes/hyper-wave4/c4.md.
2. https://gamewith.net/brawl-stars/48059 - gamewith (stored copy, updated 8 Jun 2025): 460 dmg, 3 super uses, Mythic, hypercharge 3 x 300.
3. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ - official, 1 Sep 2026: HP 3800 -> 4000, Perfect Pitch buffs.
4. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026: 460 -> 500, note 920 -> 1000, super charges kept on death.
5. https://www.brawlplanet.com/brawlers/melodie - brawlplanet (stored copy, Dec 2026): HP 4000, 460, 8 tiles, 1.5 s, speed 750.
6. https://seemeta.com/en/brawl-stars/balance-changes - seemeta (updated 7 Dec 2026): Sep 2026 changes.
7. https://timesaver.gg/blog/brawl-stars-september-2026-balance-changes - timesaver (8 Sep 2026): same Sep changes.
8. https://clutchpoints.com/gaming/brawl-stars-melodie-guide - clutchpoints (2 Apr 2024, stored copy): level table 460 / 920 note, 3 notes, 8 s, no dash damage.
9. https://www.sportskeeda.com/esports/melodie-brawl-stars-stats-abilities - sportskeeda (stored copy, undated): reload 1.5 s, 3 notes, miss rule, 4 hits to charge.
10. Failed: https://www.noff.gg/brawl-stars/app/brawler/melodie (client_error); no fandom page came up in search.

SUMMARY | Melodie | AxeJuggler | values confirmed=10 unconfirmed=9 | behaviours confirmed=6 single-source=4 no-source=1 | custom rules=4 (sim has=1 wrong=0 missing=1 unknown=2) | mismatches high=0 med=2 low=3 | top: HP 3800 vs 4000 and damage 460 vs 500 (patches after build)
