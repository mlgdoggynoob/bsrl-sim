# Lola (codename Duplicator) - attack and super research (batch 6)

## 1. Identity
- Live name **Lola**, codename `Duplicator`, class damage_dealer, rarity Epic (Chromatic -> Epic, 12 Dec 2023)
  [wiki-only: fandom (stored copy)].
- HP: sim 4000 (lvl 11: 8000); live 4000 lvl 1 [confirmed: noff.gg (stored copy, Oct 2026) + table].
- Move speed: sim 720 u/s; live "Normal" [confirmed: noff.gg + table].
- Playstyle: long-range burst shooter; the super summons her Ego, a copy that walks and shoots in the same direction as
  she does, doubling her output when both can hit.

## 2. Main attack: Diamond Eyes
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per jewel | 280 / 560 (260 -> 280, Aug 2024) | 280 | yes | [confirmed] noff.gg + fandom + table [1][2] |
| jewels per attack | 6 | 1 per tick, MsBetweenAttacks 100 over ActiveTime 650 (6-7) | likely | [confirmed] fandom + noff.gg (live 6); sim count unmeasured |
| range | "long" | 9.0 tiles (CastingRange 27) | ? | [unconfirmed: tried fandom, noff.gg] [v68 table: table only, skills DuplicatorWeapon CastingRange = 27 (9 tiles)] |
| reload | "Normal" | 1700 ms per bar | ? | [unconfirmed: tried noff.gg, fandom] [v68 table: table only, skills DuplicatorWeapon RechargeTime = 1700] |
| ammo | not given | 3 | ? | [unconfirmed: tried noff.gg, fandom] [v68 table: table only, skills DuplicatorWeapon MaxCharge = 3] |
| spread | "slight spread" | Spread 30, AttackPattern 3 | ? (unit) | [wiki-only: fandom] [v68 table: table only, skills DuplicatorWeapon Spread = 30] |
| projectile speed | not given | 4500 | ? | [unconfirmed: tried fandom, noff.gg] [v68 table: table only, projectiles_logic DuplicatorProjectile Speed = 4500 (15 tiles/s)] |
| projectile radius | not given | 100 | ? | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic DuplicatorProjectile Radius = 100] |
| unload time | "noticeably long" | ActiveTime 650 ms | yes (shape) | [wiki-only: fandom] [v68 table: table only, skills DuplicatorWeapon ActiveTime = 650] |

**How it works**
- A straight burst of 6 jewels with slight spread, fired over ~0.65 s; full damage only if the target stays in the line
  [confirmed: fandom + noff.gg for the 6 x 280; burst time from the table]. Sim: has it (client attack).
- No pierce, bounce or area on the card [unconfirmed: tried fandom]. Sim: same as table.
- She can move while firing (CanMoveAtSameTime) [single-source: table only].
- Star power Improvise: +30 % damage on the last ammo bar [confirmed: fandom + noff.gg + card text]. Sim:
  `last_shot_damage` has no host hook (notes/issue47.md) -> missing.

## 3. Super: Megalomaniac (Ego)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| super range | "Normal" | 5.0 tiles (CastingRange 15), lobbed | ? | [unconfirmed: tried noff.gg, fandom] [v68 table: table only, skills DuplicatorUlti CastingRange = 15 (5 tiles)] |
| Ego HP | 2200 / 4400 (4000 -> 4400 lvl 11, Mar 2026) | 2200 (DuplicatorPet) | yes | [confirmed] official Mar 2026 notes + table [3] |
| Ego damage | same as Lola's jewels | WeaponSkill DuplicatorWeapon (280) | yes | [confirmed] fandom + table (same weapon row) |
| Ego damage near Lola | -35 % within 3.33 tiles (50 % -> 35 %, 12 May 2026) | UniqueProperty 85 on DuplicatorPet (meaning unknown) | ? | [confirmed: official May 2026 notes for 35 %]; 3.33 tiles [wiki-only: fandom] [v68 table: confirmed, status_effects_logic DuplicatorPetTooCloseCripple DamageReducePercent = 35] |
| Ego move speed | slower than Lola until build; same as Lola since 1 Sep 2026 | 720 (= Lola's 720) | ? | [confirmed] official notes Sep 2026 [4]; sim slow factor unknown |
| Ego lifetime | until destroyed (no timer given) | no LifeTime on card | ? | [unconfirmed: tried fandom, noff.gg] |
| Ego count | 1 | MaxSpawns 1 | yes | [confirmed] fandom + table |
| Ego super charge | charges her super half as fast | UltiChargeUltiMul 50 (meaning unclear) | ? | [wiki-only: fandom] [v68 table: confirmed, characters Duplicator UltiChargeUltiMul = 50] |
| Ego collision radius | not given | 145 | ? | [unconfirmed: tried official notes (only the hypercharged Ego's was cut)] [v68 table: table only, characters DuplicatorPet CollisionRadius = 145] |

**How it works**
- The Ego is thrown over walls to the target tile [single-source (wiki-only): fandom; table Indirect projectile]. Sim: has the lob.
- The Ego copies Lola: it moves in the same direction and fires whenever she fires, in her aim direction (parallel, not
  at her target) [confirmed: fandom + noff.gg description]. Sim: Type Minion_Duplicate is client code; unmeasured.
- Near Lola (within 3.33 tiles) the Ego deals 35 % less damage [confirmed: official notes for the number]. Sim: unknown.
- Walking into a wall used to stop the Ego; fixed Nov 2026 [confirmed: official Nov 2026 notes]. Sim: the old bug may
  be present (build is earlier) -> unknown.
- Hypercharge Inflated Ego: a bigger Ego with more HP and damage [single-source (wiki-only): noff.gg]. Sim: unknown.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| mirrored Ego | a copy that walks and shoots in her direction | summon | place it 4-6 tiles to the side of a lane so both lines cross the enemy; enemy 6-9 tiles away | unknown (client minion) | own rule |
| Ego spacing | Ego deals 35 % less within 3.33 tiles of her | summon (passive condition) | keep Ego > 3.33 tiles from Lola | unknown | own rule |
| last-bar bonus (Improvise) | +30 % damage on the last ammo | passive | ammo == 1 and enemy in range | missing | own rule |

Rule sketches:
- mirrored Ego: super ready, enemy 6-9 tiles away, no Ego alive -> throw Ego 4-5 tiles to the side of the enemy line ("lola_ego_flank").
- Ego spacing: Ego alive and within 3.33 tiles -> move so the gap is > 3.5 tiles before firing ("lola_ego_spread").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Ego move speed | table 720; any pre-Sep 2026 slow kept | same as Lola | official notes 1 Sep 2026 | low | patch after 68.278.1 |
| Ego stops at walls | possibly (bug fixed Nov 2026) | fixed | official notes Nov 2026 | low | patch after 68.278.1 |
| Improvise | no effect | +30 % on last bar | fandom, noff.gg, card text | low | host gap (no hook) |

## 6. Planner note
super_role: summon (a mirrored second shooter that doubles burst damage) + utility (the Ego soaks shots and can be swapped
to with the Stunt Double gadget).

## 7. Gaps
- Live range, reload, ammo, projectile speed and the Ego's lifetime: no source with numbers.
- Needs sim measurement: jewels per burst (6 or 7), whether the Ego mirrors moves and shots, the 35 % near-Lola falloff
  (UniqueProperty 85?), the Ego's real speed, Ego behaviour at walls.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Lola - fandom (stored copy): text, 6 jewels, Ego rules, 3.33-tile falloff, history to Aug 2024.
2. https://www.noff.gg/brawl-stars/app/brawler/lola - noff.gg (stored copy, 10 Oct 2026): HP 4000, 6 x 280, hypercharge.
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 - published 31 Mar 2026: Ego HP 4000 -> 4400.
4. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ - 12 May 2026: Ego falloff 50 % -> 35 %.
5. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ - 1 Sep 2026: Ego speed matches Lola.
6. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ - 11 Nov 2026: Ego wall-stop bug fixed.
7. Repo: notes/issue20.md, issue47.md, issue51.md, desc_audit.md.

SUMMARY | Lola | Duplicator | values confirmed=7 unconfirmed=11 | behaviours confirmed=5 single-source=3 no-source=1 | custom rules=3 (sim has=0 wrong=0 missing=1 unknown=2) | mismatches high=0 med=0 low=3 | top: Ego speed / wall bug fixed after the build (low)
