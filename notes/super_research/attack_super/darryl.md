# Darryl (codename BarrelBot), batch 9

## 1. Identity
- Live name Darryl, codename BarrelBot, class tank (fandom: Heavyweight, the old class name), rarity Super Rare
  [wiki-only: S1].
- HP: sim Hitpoints 5500 lvl 1 (11000 at lvl 11); game8 (undated stored copy, about Mar 2026) says 5300, the fandom
  stored copy (history to Dec 2020) says 5000 [unconfirmed: tried S1, S3, S4 (cut off before Darryl), official notes [v68 table: different, characters BarrelBot Hitpoints = 5500; Both live copies are older or undated; table 5500.]
  Oct 2025 - Nov 2026 (no Darryl HP line)].
- Move speed: 770 (fast, 2.57 tiles/s) = sim Speed 770 [confirmed: S1 + sim table].
- Playstyle: close-range shotgun tank whose super rolls him inside a barrel into enemies (knockback, bounces off walls)
  and recharges by itself over time; plays from bushes and ambushes.

## 2. Main attack: Double Deuce
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per shell | 240 / 480 | Damage 240 | yes | [confirmed: S1 + S3 + sim] |
| shells per attack | 10 (2 blasts of 5) | NumBulletsInOneAttack 5, TwoGuns | yes | [confirmed: S1 + S3 (10x240) + sim] |
| reload | 1.8 s | RechargeTime 1800 | yes | [confirmed: S1 + sim] |
| ammo | 3 (not stated) | MaxCharge 3 | ? | [unconfirmed: tried S1, S3] [v68 table: table only, skills BarrelBotWeapon MaxCharge = 3] |
| range | "between Bull's and Shelly's" | CastingRange 18 = 6 tiles | ? | [unconfirmed: tried S1, S3 (no tile value)] [v68 table: table only, skills BarrelBotWeapon CastingRange = 18 (6 tiles)] |
| attack time | 0.8 s | ActiveTime 550, MsBetweenAttacks 250 | close | [wiki-only: S1] [v68 table: different, skills BarrelBotWeapon ActiveTime = 550 (0.55 s); ActiveTime 550 + MsBetweenAttacks 250 = 800 would match if the wiki sums them.] |
| spread | not stated | Spread 80 | ? | [unconfirmed: tried S1] [v68 table: table only, skills BarrelBotWeapon Spread = 80] |
| projectile speed | not stated | 4000 u/s = 13.3 tiles/s | ? | [unconfirmed: tried S1] [v68 table: table only, projectiles_logic BarrelBotProjectile Speed = 4000 (13.3 tiles/s)] |
| hits to charge super | 11 shells | UltiChargeMul 85 | ? | [wiki-only: S1] [v68 table: not in tables; Hits-to-charge is a formula result; UltiChargeMul 85 matches notes.] |

**How it works**
- Two shotgun blasts in quick succession, one per barrel, each 5 shells in a cone; shells stop on the first enemy
  [confirmed: S1 + sim card (5 bullets, TwoGuns, no pierce)]. Sim: shipped weapon code.
- More damage up close only because more shells land; no per-shell falloff [single-source (wiki-only): S1]. Sim: card has no falloff.
- Shots come from his centre (29/8/19) [single-source (wiki-only): S1]. Sim: shipped code.
- Walls block shells; they do not break walls [unconfirmed: tried S1]. Sim: no PiercesEnvironment on the card.
- No status effect, no knockback on the main attack [single-source (wiki-only): S1]. Sim: same.

## 3. Super: Barrel Roll
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 720 / 1440 since 11 Nov 2026 (660 from 28 Apr 2026, 400 before) | Damage 660 | NO (patch after build) | [confirmed: S5 + S6 official] |
| roll length | 7 tiles | CastingRange 21 = 7 tiles, AlwaysCastAtMaxRange | yes | [confirmed: S1 + sim] |
| roll speed | 2400 | ChargeSpeed 2400 (8 tiles/s) | yes | [confirmed: S1 + sim] |
| knockback | "pushes back" (no number) | ChargePushback 70 (host: 6 x 70 = 420 u, 1.4 tiles) | ? | [wiki-only: S1] [v68 table: table only, skills BarrelBotUlti ChargePushback = 70] |
| auto recharge | full bar in 30 s | ChargeUltiAutomatically 132 (host: per second of 4000 = 30.3 s) | yes | [confirmed: S1 + sim data, the host's unit is a guess] |
| super charge kept on death | yes since 11 Nov 2026 | build era: lost | NO (patch after build) | [confirmed: S6 official] |

**How it works**
- Dash in a straight line at max range (always 7 tiles), hitting and knocking back every enemy he rolls through
  [confirmed: S1 + sim card ChargeType 7, AlwaysCastAtMaxRange, ChargePushback]. Sim: env.c charge contact (CHARGE_HIT_R
  250, ChargePushback via the game's knockback 0xb49834).
- Bounces off walls; the bounce does not add distance [single-source (wiki-only): S1]. Sim: native per-tick charge code (env.c "every
  other charge (Bull, Darryl, El Primo)"); bounce not checked [unconfirmed: sim unknown].
- Rolls over water; destroys decorations (2020 fixes) [single-source (wiki-only): S1]. Sim: unknown.
- The super refills by itself over 30 s even without hits [single-source (wiki-only): S1]. Sim: re-implemented (hyper_unmodelled.patch
  auto charge, NB_AUTOCHARGE=0 turns it off; unit read as charge per second, a guess) [confirmed: S1 + sim number].
- Hypercharge: during the roll, trail areas spray extra shells around him (BarrelBotOverchargedProjectile, BulletSpin
  40) [unconfirmed: tried S1 (no hypercharge section)]. Sim: superfix_status.c BulletSpin, 14 bullets, audit 1320 -> [v68 table: table only, area_effects_logic BarrelBotOverchargeChargeArea Type = BulletSpin; CustomValue 2; BulletExplosionBulletDistance 13; Damage 300; TimeMs 700; notes' sim value was wrong; No value 40 in the row; card BarrelBot_overcharge Value 4000.]
  3178 damage (.task-notes hyper-wave4/c2.md); the card's Value1 4000 is unread.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| Barrel Roll engage | 7-tile roll, damage + knockback, bounces off walls | dash | enemy 3-7 tiles, Darryl hp > 50 %, 2+ ammo to follow with shotgun | has it (bounce unknown) | super_engage (same: dash into enemy, then attack) |
| Barrel Roll escape | same roll used to leave | dash | hp < 35 %, enemy <= 4 tiles, roll away toward bush / walls | has it | dash_escape |
| auto-recharging super | full bar every 30 s | passive | use the super freely: it comes back; save it only if < 10 s from full is not needed | has it (unit guessed) | own rule |
| double shotgun burst | 10 shells, more land up close | aimed shot | enemy <= 3 tiles for full damage; from a bush | has it (shipped code) | own rule (like point_blank, but main attack) |
| Steel Hoops (star power) | 90 % damage cut while rolling (0.9 s) | passive | roll through enemy fire | missing (issue47.md BarrelBot_unique) | own rule |
| Rolling Reload (star power) | double reload for 5 s after the super | passive | roll in, then fire all ammo | missing (issue47.md BarrelBot_unique_2) | own rule |

Rule sketches
- autocharge_spend: super ready and enemy within 7 tiles and (super charge will refill within 30 s) -> roll in, then
  shoot ("Barrel Roll comes back on its own").
- shotgun_close: enemy <= 3 tiles and ammo >= 1 -> shoot ("Double Deuce: all 10 shells land up close").
- reload_after_roll (only with Rolling Reload): super just used -> spend ammo at once ("double reload for 5 s").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| super damage | 660 | 720 since 11 Nov 2026 | S6 | low | patch after 68.278.1 |
| super charge lost on death | lost | kept since 11 Nov 2026 | S6 | low | patch after 68.278.1 |
| HP | 5500 | 5300 per game8 (undated) | S3 | low (unverified) | unknown (game8 may be stale) |
| Steel Hoops / Rolling Reload | not applied | applied when equipped | S1, issue47.md | low | host: no hook |
| hypercharge Value1 4000 | unread | ? | hyper-wave4/c2.md | low | superfix guess |

## 6. Planner note
- super_role: engage_dash (primary), escape_dash (secondary). Why: the roll is a long, fast, knockback dash that also
  refills itself in 30 s, so it is cheap to use to close in or to leave.

## 7. Gaps
- Current live HP (5300 or 5500?) and the hypercharge's live name and numbers: no 2026 source found.
- Measure: does the host roll bounce off walls; knockback distance from ChargePushback 70; full auto-charge time.
- Main-attack range in tiles and ammo count are from the sim table only.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Darryl - fandom (stored copy, history to 15 Dec 2020): attack, roll, 30 s
   recharge, star powers.
2. /home/user/bsrl-sim: sim card, env.c (charge), notes/issue47.md, history/issue63.md, desc_audit.md; .task-notes hyper5/a.md,
   hyper-wave4/c2.md.
3. https://game8.co/games/Brawl-Stars/archives/317097 - game8 (stored copy, undated): HP 5300, 10x240, super 400.
4. https://seemeta.com/en/brawl-stars/brawlers/darryl - 2026-12-07: page cut off before Darryl's card (no numbers).
5. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ - official, 12 May 2026 (28 Apr
   maintenance): super damage 400 -> 660.
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026:
   super damage 660 -> 720, super no longer loses unused charges on death.
7. https://seemeta.com/en/brawl-stars/balance-changes - aggregator (2026-12-07): Darryl 400 -> 660 only.
8. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official, 1 Sep 2026: no
   Darryl balance lines.

SUMMARY | Darryl | BarrelBot | values confirmed=9 unconfirmed=9 | behaviours confirmed=3 single-source=5 no-source=2 | custom rules=6 (sim has=4 wrong=0 missing=2 unknown=0) | mismatches high=0 med=0 low=5 | top: super damage 660 vs live 720 (patch 11 Nov 2026)
