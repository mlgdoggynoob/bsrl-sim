# Griff (codename AssaultShotgun) - attack and super research (batch 18)

## 1. Identity
- Live name **Griff**, codename `AssaultShotgun`, class controller [confirmed: gamewith [2] + table]; rarity Epic
  [wiki-only: gamewith [2]].
- HP: sim 3700 (lvl 11: 7400); live 3700 / 7400 [confirmed: clutchpoints level table (Jun-Jul 2026) [3] + table]. The
  gamewith stored copy shows 3400 (old).
- Move speed: sim 720 u/s (2.4 tiles/s); live "normal" [confirmed: gamewith [2] + table 720 = normal].
- Playstyle: ranged burst controller; three quick salvos of coins in a cone, and a super of piercing banknotes that
  hit hardest at max range and fly back to him (can hit twice).

## 2. Main attack: Coin Toss
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per coin | 280 / 560 | 280 | yes | [confirmed] clutchpoints [3] + gamewith [2] + table |
| salvos | 3 | ActiveTime 600, MsBetweenAttacks 200 | yes | [confirmed] clutchpoints [3] + noff [4] + gamewith [2] + table timing |
| coins per attack | 9 ("9 x 280") | NumBulletsInOneAttack 3, AttackPattern 10 | ? | [wiki-only: gamewith [2]] (which table field is per salvo is unclear) [v68 table: confirmed, skills AssaultShotgunWeapon NumBulletsInOneAttack = 3 per salvo (x3 salvos = 9)] |
| range | "long" | 8.33 tiles (CastingRange 25) | ? | [unconfirmed: tried gamewith, clutchpoints, noff] [v68 table: table only, skills AssaultShotgunWeapon CastingRange = 25 (8.33 tiles)] |
| reload | "normal" | 1600 ms | ? | [unconfirmed: tried gamewith, clutchpoints, noff] [v68 table: table only, skills AssaultShotgunWeapon RechargeTime = 1600] |
| ammo | not given | 3 | ? | [unconfirmed: tried gamewith, clutchpoints] [v68 table: table only, skills AssaultShotgunWeapon MaxCharge = 3] |
| spread | cone | Spread 30 | ? | [unconfirmed: table only] [v68 table: table only, skills AssaultShotgunWeapon Spread = 30] |
| projectile speed | not given | 3100 (Radius 50); obs_v5 says 0 | no (obs) | [unconfirmed: table only] [v68 table: table only, projectiles_logic AssaultShotgunProjectile Speed = 3100] |

**How it works**
- Ranged, not melee: Griff fires three waves of coins in a cone, straight bullets out to 8.33 tiles [confirmed:
  clutchpoints [3] + noff [4] + gamewith [2] + table]. Sim battle: client weapon, same. Sim observation: wrong:
  obs_v5.brawler_stats looks up `Projectiles` as one name, but the row lists two
  (`AssaultShotgunProjectile;AssaultShotgunProjectileSp1Buddy`), so the lookup is empty and Griff is marked melee with
  projectile speed 0 (the card's facts also say melee: true).
- Coins stop on the first enemy and on walls (no pierce flags) [single-source: table only].
- Keep the Change star power: a full salvo takes 25 % less time; since the June 2026 update it fires a 4th salvo in the
  time of 3, and its spread grew 55 % on 4 Aug 2026 [confirmed: official June 2026 notes [5] + gamewith [2] + noff [4]].
  Sim: AssaultShotgun_unique is a generic trait, not measured (issue47); unknown.

## 3. Super: Cashback
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per note | 360 -> 720 (lvl 11: 720 -> 1440) from close to max range | 720, DamagePercentStart 50 -> End 100 | yes | [confirmed] clutchpoints [3] + gamewith "5 x 720" [2] + table |
| notes | 5 | NumBulletsInOneAttack 5 | yes | [confirmed] gamewith [2] + table (clutchpoints says three) |
| full damage reached at | max range | at 90 % of the range (DamageChangeEndPromille 900) | ? | [unconfirmed: table only] [v68 table: table only, projectiles_logic AssaultShotgunUltiProjectile DamageChangeEndPromille = 900] |
| range | "long" | 9 tiles (CastingRange 27) | ? | [unconfirmed: tried gamewith, clutchpoints, noff] [v68 table: table only, skills AssaultShotgunUlti CastingRange = 27 (9 tiles)] |
| spread / speed | not given | Spread 150, Speed 3200, Radius 150 | ? | [unconfirmed: table only] [v68 table: table only, skills AssaultShotgunUlti Spread = 150] |
| super charge from super | 88 at the build; 70 since 1 Sep 2026 | UltiChargeUltiMul 88 | yes (build) | [confirmed] official Aug 2026 notes [6] + seemeta [7] + table |

**How it works**
- Five banknotes fly out in a wide fan, pierce enemies (PiercesCharacters), and fly back to Griff, so one enemy can be
  hit going out and coming back [confirmed: clutchpoints [3] + gamewith [2] + noff [4] + table BoomerangType 1]. Sim:
  has it (the return pair AssaultShotgunUltiProjectile -> ...2 in ret_codes.h, hyper_supers_all.patch "Griff return
  fix").
- Damage grows with distance: 50 % at point blank up to 100 % near max range [confirmed: clutchpoints [3] + table].
  Sim: client damage-change columns, same.
- Normal notes are stopped by walls; only the hypercharged ones "pierce the environment" [single-source (wiki-only): clutchpoints [3]
  (hypercharge text); table has no PassesEnvironment].
- Damage of the returning notes (full or scaled) [unconfirmed: tried clutchpoints, gamewith].

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| max-range cashback | 5 piercing notes, 2x damage at max range, return for a second hit | aimed shot (spread, returning) | enemy 7-9 tiles away, or several enemies in a line; stand so the return path crosses them again | has it (table damage columns + host return codes) | own rule (NOT point_blank: the super is weakest up close) |
| Business Resilience | every 2 s regains 15 % of missing hp | passive | trade at range while hurt; disengage below 40 % and wait | has it (issue47: measured 15 % every 40 ticks) | own rule |
| Keep the Change | faster salvo / 4th salvo, wider spread | passive (on attack) | burst a target within 5 tiles | unknown (generic trait, not measured) | own rule |

Rule sketches:
- max-range cashback: super ready and an enemy 7-9 tiles away (or 2+ enemies on one line within 9 tiles) -> super at it
  ("griff_cashback_band"); never use point_blank for Griff.
- Business Resilience: hp < 40 % and no enemy within 6 tiles -> hold cover and regen ("griff_regen_wait").
- Keep the Change: enemy within 5 tiles and ammo >= 2 -> attack twice ("griff_burst").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| melee flag / projectile speed in the observation | melee 1, projectile speed 0 (obs_v5.brawler_stats) | ranged, 8.33 tiles, coins at 3100 | table row + clutchpoints [3] | high | host bug (obs_v5 reads only one name from a ';' list of Projectiles) |
| planner super rule | super_research README lists Griff under point_blank | super does 50 % up close, 100 % at max range | clutchpoints [3] + table | med | planner table error |
| super charge from super | 88 | 70 (1 Sep 2026) | official [6] | med | patch after 68.278.1 |
| Piggy Bank radius | r800 (issue64 measured) | r600 (4 Aug 2026) | official June 2026 notes [5] | low | patch after 68.278.1 (the table lacks this 4 Aug change) |
| Coin Shower cooldown | 15 s (issue46: 300 ticks) | 18 s (1 Sep 2026) | official [6] | low | patch after 68.278.1 |
| Keep the Change spread | not on the card | +55 % (4 Aug 2026) | official [5] | low | unknown (cannot check against the table) |

## 6. Planner note
super_role: finisher (burst at 7-9 tiles, piercing return); not point_blank.

## 7. Gaps
- Live range, reload, ammo, spread and coins per salvo: guides give only words ("long", "normal").
- Needs sim measurement: coins per attack (3 salvos x 3?), return-note damage, whether the obs fix changes the melee
  flag for other rows with ';' projectile lists.

## 8. Sources
1. Repo: sim_cards/AssaultShotgun.md; obs_v5.py brawler_stats; notes/issue47.md, history/issue46.md, history/issue64.md, desc_audit.md,
   super_research/README.md; engine/native/loader/ret_codes.h, starfx.c (heal_continuous).
2. https://gamewith.net/brawl-stars/48107 - gamewith (stored copy, Nov 2026): Epic, 9 x 280, 5 x 720, star powers, gadgets.
3. https://clutchpoints.com/gaming/brawl-stars-griff-guide - clutchpoints (30 Jun 2026, mod. 23 Jul 2026): level table 3700 / 280 / 360-720, three waves, returning piercing notes.
4. https://noff.gg/brawl-stars/brawler/griff - noff (stored copy): three salvos in a cone, star power texts.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official (post 3 Aug 2026): Piggy Bank 800 -> 600, Keep the Change +55 % spread (4 Aug), 4th salvo, Coin Shower changes.
6. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official, 1 Sep 2026: super charge from super 88 -> 70, Coin Shower 15 -> 18 s.
7. https://seemeta.com/en/brawl-stars/balance-changes - seemeta: same Griff dates and numbers.
8. Failed: https://metaforge.app/brawlstars/brawlers/griff (client_error); no fandom page in search.

SUMMARY | Griff | AssaultShotgun | values confirmed=8 unconfirmed=10 | behaviours confirmed=4 single-source=2 no-source=1 | custom rules=3 (sim has=2 wrong=0 missing=0 unknown=1) | mismatches high=1 med=2 low=3 | top: obs_v5 marks Griff melee with projectile speed 0; he is ranged
