# Gigi (codename Daredevil), batch 4

## 1. Identity
- Live name **Gigi**, codename `Daredevil`, class assassin, rarity Mythic [confirmed: S1 + S3]. Released Nov 2025 (History 20/11/25, S1).
- HP: live 4100 / 8200 (lvl 1 / 11) [confirmed: S3 matches sim table]; sim 4100. S2 says 7600 (pre-release stored copy, ignored).
- Move speed: live "very fast" [confirmed: S1 + S3]; sim Speed 820 (2.73 tiles/s). No numeric live value found.
- Playstyle: close-range spinning brawler that charges her super by standing near enemy projectiles (trait), then blinks
  behind lines and can blink back, hitting when she leaves.
- Build check: the table has the Feb 2026 super nerf (2600 at lvl 11), April 2026 ammo 10 and speed-up 35 %, so the sim
  build is after April 2026 (S4).

## 2. Main attack: Pirouette Power-Up
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per tick | 600 / 1200 | Damage 600 (DaredevilDamageArea 600) | yes | [confirmed: S3 + table] |
| hit radius | 2.33 tiles (S1 gives 2.33 for the super; attack area same row size) | area Radius 700 = 2.33 tiles | yes | [wiki-only: S1] [v68 table: table only, area_effects_logic DaredevilDamageArea Radius = 700 (2.33 tiles)] |
| range (planner) | "short" / 3.33 tiles | CastingRange 10 = 3.33 tiles (facts.range) | yes vs S3 | [confirmed: S3 + table] |
| reload per ammo | 0.22 s | RechargeTime 220 | yes | [confirmed: S3 + table] |
| ammo | 10 (was 8 before Apr 2026) | MaxCharge 10 | yes | [confirmed: S4 + S3 + table] |
| hold duration | 2.2 s held | 10 ammo x 220 ms | yes | [wiki-only: S1] [v68 table: not in tables; 2.2 s is a formula (10 x 220 ms), no hold-duration field; inputs match the table.] |
| time between hits | starts slow, speeds up as ammo drops | MsBetweenAttacks 660, CustomValue 15 | unknown | [unconfirmed: tried S1, S3 for the ramp numbers] [v68 table: table only, skills DaredevilWeapon MsBetweenAttacks = 660] |
| speed while spinning | +35 % (30 -> 35 % Apr 2026) | status DaredevilWeaponSpeedup SpeedBoostPercent 35, Stacking | yes | [confirmed: S4 + table] |
| windup | 30 % (Feb 2026: 20 -> 30 %) | not a column | unknown | [wiki-only: S4] [v68 table: not in tables; No windup-percent field in Daredevil rows; ActiveTime 190 / MsBetweenAttacks 660 = 29 % may be related (unverified).] |
| projectiles / spread / proj. speed | none (area around her) | RapidFireArea, no projectile | yes | [confirmed: S1 + table] |

**How it works**
- Shape: a circle around Gigi, no aim, she can move while spinning (CanMoveAtSameTime); tap = one spin, hold = continuous
  [confirmed: S1 + table HoldToShoot]. Sim: libg's RapidFireArea code spawns DaredevilDamageArea; has it (not measured here).
- Hit timing speeds up as ammo drains [single-source (wiki-only): S1]. Sim: unknown (client skill code, CustomValue 15 not decoded).
- Each spin gives a stacking short speed buff (35 %, 3 ticks) [confirmed: S4 + table]. Sim: speed statuses go through
  superfix_status_speed in env's mover; has it if libg applies the status (unknown, not measured).
- Hits all enemies in the circle, no pierce question, walls do not block an area [single-source (wiki-only): S1]. Sim: area apply; RequireLineOfSight is empty, so walls do not block in the sim either.
- No knockback, stun or other effect on hit [confirmed: S1 + table]. Sim: same.
- Main-attack hits barely charge the super: the trait does most of it (UltiChargeMul 75) [single-source (wiki-only): S1]. Sim: table value used.

## 3. Super: Shadow Puppet
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| blink range | 7.33 tiles | CastingRange 22 = 7.33 | yes | [confirmed: S3 + table] |
| charge-up before blink | 0.8 s | CastingTime 800 | yes | [confirmed: S1 + S3 + texts.csv] |
| damage | 1300 / 2600 (3000 -> 2600 Feb 2026) | Damage 1300 (both Ulti and UltiReturn) | yes | [confirmed: S3 + S4 + table] |
| damage radius | 2.33 tiles | areas Radius 700 | yes | [confirmed: S1 + table] |
| return window | 3 s, else puppet and charge lost | component Brawler_Daredevil Values=60 (3 s if ticks) | likely | [wiki-only: S1] [v68 table: confirmed, character_components_logic Brawler_Daredevil Values = 60 (3 s if ticks)] |
| where it hits | on return, at the spot she leaves | sim: on arrival (enter area), none on return | **no** | [confirmed: texts.csv card + S1 + S2] |
| self pushback | n/a | DaredevilUltiDamage PushbackStrengthSelf 150 (HC area) | n/a | [wiki-only: table] [v68 table: table only, area_effects_logic DaredevilUltiDamage PushbackStrengthSelf = 150] |
| heal (Star Power A Helping Hand) | 1200 / 2400 after the first blink | card 1200 | yes | [confirmed: S1 + S3 + desc_audit] |

**How it works**
- Targeted blink (ForceValidTile: pulled back to a walkable tile), goes over walls, 0.8 s visible charge-up first
  [confirmed: S1 + table]. Sim: superfix_moves.c blink_start teleports and pulls back to a walkable tile; has it.
- After the blink she has a short window to recast and return to the start; the recast deals the damage "when she leaves"
  (the arrival spot) [confirmed: texts.csv TID_DAREDEVIL_ULTI_DESC + S1]; S2 also says the big hit comes on the return and
  the arrival does little. Sim: damages enemies within 700 u of the ARRIVAL at once (Effect enter area -> hit loop), and the
  BlinkReturn (type 23) deals nothing: has it wrong.
- Hypercharge (Pas de Deux): damage on appearing AND on returning [confirmed: texts.csv + S3]. Sim: OC enter area gets the
  damage (hyper_supers_fix.patch), return still none: half right.
- If she does not recast in time, the teleporters despawn and the super is spent [single-source (wiki-only): S1]. Sim: unknown (g_home is
  kept with no expiry; whether libg ends the secondary skill is not documented).
- Trait (super charging area): 2.4-tile circle (720 u, enemy cannot see it); each enemy brawler projectile inside gives
  charge (CustomValue 240 = 6 % of 4000; S1 says 5 %, then +15 % on 30 Mar 2026) [confirmed: S1 + S4 + table]. Sim: the area
  type ChargeSuperFromProjectiles is shipped libg code (0xb2aa00, superfix_status.c comment): likely has it, not measured.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| projectile super charge (trait) | charges super when enemy shots pass within 2.4 tiles | passive area | stay 2-4 tiles from a shooter, dodge rather than hide behind walls; super < 100 % | unknown (shipped code, unmeasured) | own rule |
| spin speed-up | +35 % speed while spinning, faster hits as ammo drops | stacking self status | chase: enemy within 3 tiles; spin while closing in | unknown | own rule |
| blink out / blink back | teleport 7.33 tiles, return within 3 s with a 2600 hit at the left spot | dash (blink) + return | blink onto a low-hp target or a backline, recast once the area spot has enemies; escape when hp < 40 % | has it wrong (hit on arrival, none on return) | super_engage (enter part only) |
| heal on blink (SP) | +2400 after the first blink | passive | blink when hp < 60 % | unknown (card 1200 not in the host card list checked) | heal_self flavour |

Rule sketches:
- trait: `super < 1.0 and enemy shooter within 2-5 tiles and my hp > 50 % -> strafe inside 2.4 tiles of its shot line ("charging off their shots")`.
- spin: `enemy within 3.3 tiles and ammo >= 3 -> hold spin and move onto it ("spin chase")`.
- blink back: `blinked < 3 s ago and enemies within 2.33 tiles of the arrival spot, or my hp < 40 % -> recast return ("puppet pop / bail out")`.

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| when / where the super hits | 1300 (x2) on arrival, enemies within 700 u; nothing on return | nothing on arrival (normal); hit when she leaves on the return | texts.csv card, S1, S2 | high | superfix guess (superfix_moves.c blink_start) |
| hypercharged return hit | none | return also hits | texts.csv TID_DAREDEVIL_OVERCHARGE_DESC, S3 | med | superfix guess |
| planner attack range | facts.range 3.33 tiles (CastingRange) | hits within 2.33 tiles (area radius) | table + S1 | low | units (CastingRange is not the hit radius) |
| return window expiry | no expiry in host (unknown in libg) | 3 s then lost | S1 | low (unknown) | unknown |

## 6. Planner note
super_role: **engage_dash** + **escape_dash** (the return gives a free way home, and the damage is on leaving, so blink in,
wait for enemies to gather at the puppet, then pop back). Secondary utility: trait wants her near enemy fire, not in cover.

## 7. Gaps
- Exact hit-rate ramp of the spin (MsBetweenAttacks 660 and CustomValue 15) and the 30 % windup: needs a sim measurement.
- Whether the 3 s return window ends in the sim, and whether the trait area actually charges her (count charge per enemy shot).
- Whether live arrival deals any small damage (S2 says "minor"); the data has no damage on the normal enter area.
- Live numeric move speed (not found).

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Gigi - fandom (stored copy): kit text, 2.33-tile return radius, 2.4-tile trait, 5 %/shot, 3 s window, heal 2400; History has no balance lines.
2. https://www.sportskeeda.com/mobile-games/gigi-brawl-stars-skills-super-explained - (stored copy) HP 7600 (old), damage on return ~3000.
3. https://metaforge.app/brawlstars/brawlers/gigi - (stored copy) HP 4100/8200, 600 dmg, 3.33 tiles, 0.22 s, 10 ammo, super 1300, 7.33 tiles, 0.8 s, HC text.
4. https://seemeta.com/en/brawl-stars/balance-changes - balance log (last updated 2026-12-07): Feb 2026 super 3000 -> 2600, windup 20 -> 30 %; 30 Mar 2026 trait +15 %; Apr 2026 ammo 8 -> 10, speed 30 -> 35 %.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - (stored copy, posted 3 Aug 2026) only a Brawl Arena line for Gigi.
6. Game tables of the sim build: skills.csv, area_effects_logic.csv, status_effects_logic.csv, localization/texts.csv (card texts).
7. Repo: engine/native/loader/superfix_moves.c (Blink), notes/history/hyper_supers.md, hyper_supers_fix.patch, superfix_status.c.
8. FAILED: https://www.noff.gg/brawl-stars/brawler/gigi (site error).

SUMMARY | Gigi | Daredevil | values confirmed=12 unconfirmed=6 | behaviours confirmed=7 single-source=4 no-source=0 | custom rules=4 (sim has=0 wrong=1 missing=0 unknown=3) | mismatches high=1 med=1 low=2 | top: super hits on arrival in sim; live hits when she returns
