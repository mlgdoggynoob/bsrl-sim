# Colt (codename Gunslinger), batch 5

## 1. Identity
- Live name Colt, codename Gunslinger, class Damage Dealer, rarity Rare (since 12 Dec 2022) [wiki-only: fandom (stored copy)].
- HP: sim 3100 lvl 1 (6200 lvl 11); game8 shows 2800 lvl 1 (undated copy, likely older) [unconfirmed: tried fandom (no current value), liquipedia (not listed), game8]. [v68 table: different, characters Gunslinger Hitpoints = 3100 (6200 at lvl 11); game8 copy is undated, likely older than v68]
- Move speed: live 720, sim 720 -> match [confirmed: liquipedia + fandom + table].
- Playstyle: long-range sharpshooter; six-bullet straight volleys that reward accurate aim, and a long piercing
  bullet storm super that also breaks walls.

## 2. Main attack: Six-Shooters
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per bullet | 360 / 720 | 360 | yes | [confirmed: liquipedia 720 + fandom 360 + table] |
| bullets per shot | 6 | floor(650 / 100) = 6, TwoGuns | yes | [confirmed: liquipedia + fandom + game8 + table] |
| range | 9 tiles | 27 -> 9 tiles | yes | [confirmed: liquipedia + fandom + table] |
| reload | 1.4 s in the (2024) wiki copies | 1300 ms | ? | [unconfirmed: tried fandom, liquipedia (both stored, no 2025-26 history); table is newer data] [v68 table: different, skills GunslingerWeapon RechargeTime = 1300; live from 2024 wiki copies; table is newer] |
| ammo | 3 | 3 | n/a | [unconfirmed: tried fandom, liquipedia; table only] [v68 table: table only, skills GunslingerWeapon MaxCharge = 3] |
| projectile speed | 4000 | 4000 | yes | [confirmed: liquipedia + fandom + table] |
| bullet width | 0.33 tiles each, 2 streams 0.33 apart | Radius 50 | ? | [unconfirmed: unit link not checked] [v68 table: confirmed, projectiles_logic GunslingerProjectile Radius = 50 (0.33 tile diameter)] |
| attack duration | 0.8 s (fandom) | ActiveTime 650 ms | ? | [unconfirmed: fandom only, table differs] [v68 table: different, skills GunslingerWeapon ActiveTime = 650; fandom only] |
| hits to charge super | 15 bullets (6.96 % each) | UltiChargeMul 93 | ? | [wiki-only: liquipedia] [v68 table: not in tables; 15 bullets / 6.96 % is a formula result; UltiChargeMul 93 checked] |

**How it works**
- Two streams of straight bullets, 6 per volley, fired over about 0.65-0.8 s, each bullet hits one target
  [confirmed: fandom + liquipedia + table]. Sim: native skill (TwoGuns), same counts.
- No pierce, stopped by walls [confirmed: fandom (only the gadget pierces) + table has no pierce flag]. Sim: same.
- Can move while shooting (CanMoveAtSameTime) [single-source: table only].
- Damage per bullet is flat, no falloff [confirmed: wiki + table]. Sim: same.
- Gadget Silver Bullet: one piercing bullet worth 2 bullets that breaks walls; Speedloader: +2 ammo (no longer charges
  the super since Feb 2026) [confirmed: fandom + official Feb 2026 notes + desc_audit]. Sim: Silver Bullet is a gadget
  SHOT row; Speedloader fires two quick shots in the sim's card text (desc_audit Gunslinger_Reload).
- Star Power Magnum Special: +11 % range and bullet speed [confirmed: fandom + liquipedia]. Sim: missing (attack_range
  has no host hook, issue47). Slick Boots +13 % speed: sim has it (issue47 measured 1.144).

## 3. Super: Bullet Storm
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| bullets | 12 | floor(1250 / 100) = 12, TwoGuns | yes | [confirmed: liquipedia + fandom + game8 + table] |
| damage per bullet | 320 / 640 | 320 | yes | [confirmed: liquipedia 640 + game8 320 + table] |
| range | 11 tiles | 33 -> 11 tiles | yes | [confirmed: liquipedia + fandom + table] |
| projectile speed | 4891 | 4891 | yes | [confirmed: liquipedia + table] |
| width | 1.01 tiles total (1.41 hypercharged) | Radius 101 | yes (likely) | [wiki-only: liquipedia + table radius 101] [v68 table: not in tables; total width adds the TwoGuns stream gap (code); hyper card Value 120 offset, hyper Radius also 101] |
| duration | 1.4 s (fandom) | ActiveTime 1250 ms | ? | [unconfirmed: fandom only] [v68 table: different, skills GunslingerUlti ActiveTime = 1250; fandom only] |
| pierce | enemies yes; walls: breaks them, bullet stops | PiercesCharacters, PiercesEnvironment | partly | [confirmed: fandom + table for enemies; walls wiki-only] |

**How it works**
- Long straight double stream of 12 bullets [confirmed: fandom + liquipedia + table]. Sim: native skill.
- Bullets pass through enemies (each bullet can hit several) [confirmed: fandom + table PiercesCharacters].
- Each bullet destroys the wall tile it hits and then vanishes (it does not pass through) [single-source (wiki-only): fandom]. Sim:
  unknown: the row says PiercesEnvironment, wall breaking is in libg's projectile code, not measured in the host.
- Colt cannot attack or reload during the super; knockback, pull or stun cancels it [single-source (wiki-only): fandom]. Sim: unknown.
- Hypercharge Dual Wielding: streams 0.33 -> 0.73 tiles apart (super 120 % wider) [confirmed: fandom + liquipedia].
  Sim: hyper audit lists no Colt issue (not checked here).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as |
|---|---|---|---|---|---|
| wall-breaking piercing super | 12 bullets through enemies, each breaks one wall tile | aimed shot | enemy hiding behind a wall line within 11 tiles, or two enemies in a line; open a lane for teammates | unknown (wall break not measured) | own rule |
| six-bullet volley aim | full damage only if all 6 land | aimed shot | shoot at 6-9 tiles at targets moving toward or away (not strafing); hold fire on a dodger | has it (native) | snipe_band-like (keep 6-9 tiles) |
| Magnum Special (SP) | +11 % range (10 tiles) and speed | passive | long lanes | missing (issue47) | own rule |

Rule sketches
- wall super: super ready and enemy behind a destructible wall within 11 tiles -> super through the wall ("Bullet Storm opens cover").
- volley band: enemy at 6-9 tiles and Colt HP > 40 % -> keep distance and shoot (snipe_band style, "Colt range band").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Magnum Special range | not applied | +11 % range and speed | issue47 + fandom | low (star powers off) | host missing |
| reload | 1300 ms | 1400 ms in 2024 wiki copies | fandom, liquipedia (stored) | low (probably the wiki is stale, table newer) | unknown |
none other found.

## 6. Planner note
- super_role: finisher (7680 burst at lvl 11 if all land) and utility (breaks walls).

## 7. Gaps
- Current live reload and HP (sim 1300 ms / 3100): no 2025-2026 source found; the table is newer than every copy read.
- Measure in the sim: do super bullets break walls and stop?

## 8. Sources
1. https://liquipedia.net/brawlstars/Colt : numbers (stored copy, history to Feb 2024).
2. https://brawlstars.fandom.com/wiki/Colt : fandom (stored copy, history to Sep 2024): mechanics, walls, cancel.
3. https://game8.co/games/Brawl-Stars/archives/317092 : 2800 HP, 360 x 6, 320 x 12 (undated copy).
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 : Speedloader no longer charges the super.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 and release-notes-april-2026 : Brawl Arena only changes.
6. https://seemeta.com/en/brawl-stars/balance-changes : 2026 list (only the Speedloader change).
7. Repo: sim card Gunslinger.md; notes/issue47.md (Slick Boots measured, Magnum Special no hook); notes/desc_audit.md.

SUMMARY | Colt | Gunslinger | values confirmed=9 unconfirmed=7 | behaviours confirmed=8 single-source=3 no-source=0 | custom rules=3 (sim has=1 wrong=0 missing=1 unknown=1) | mismatches high=0 med=0 low=2 | top: none high; Magnum Special star power range not applied in host
