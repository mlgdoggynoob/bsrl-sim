# Nita (codename Shaman), batch 7

Build dating used below (from official notes vs the tables of all four batch-7 brawlers): the sim tables carry the June 2026
notes (Pearl heat 380, Najia super-from-super 50, dated 3 Aug 2026) but not the 1 Sep 2026 notes (Rico Multiball 980) nor
the 11 Nov 2026 notes (Rico Robo Retreat 35 %), so build 68.278.1 is about Aug 2026.

## 1. Identity
- Live name Nita, codename Shaman, class Damage Dealer (Fighter until 27/10/21), rarity Common (wiki lists her as a Common
  Brawler, starting brawler) [wiki-only, fandom (stored copy)].
- HP: live 4200 lvl 1 / 8400 lvl 11 [confirmed: seemeta Dec 2026 = sim table 4200]; sim 4200.
- Move speed: sim 720; seemeta lists 750 [community: seemeta lists every "normal" brawler at 750, see mismatches]. [v68 table: different, characters Shaman Speed = 720 (2.4 tiles/s); seemeta lists 750 for all normal brawlers; its own ~+4 % scale, likely not a real change]
- Playstyle: mid-range piercing shockwave poke; the super throws a bear over walls that hunts the nearest enemy and
  charges her super back with its hits.

## 2. Main attack: Rupture
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 960 / 1920 | Damage 960 | yes | [confirmed] seemeta 1920 lvl 11 = table |
| range | 6 tiles | CastingRange 18 = 6.0 tiles | yes | [confirmed] seemeta 6 = table |
| reload | 1.1 s | RechargeTime 1100 | yes | [confirmed] seemeta 1.1 s, fandom 1.1 s |
| ammo | 3 | MaxCharge 3 | yes | [unconfirmed: tried fandom, game8, seemeta (no ammo field)] [v68 table: confirmed, skills ShamanWeapon MaxCharge = 3] |
| projectiles per shot | 1 shockwave | NumBulletsInOneAttack 1 | yes | [confirmed] fandom "sends forth a shockwave" = table |
| spread | 0 | Spread 0 | yes | [confirmed] single wave, table 0 |
| projectile speed | n/a | Speed 2718 | ? | [unconfirmed: tried fandom, game8] [v68 table: table only, projectiles_logic ShamanProjectile Speed = 2718 (9.06 tiles/s)] |
| width / radius | "fairly wide" (+25 % size 23/03/18) | Radius 250 (0.83 tile) | plausible | [wiki-only] fandom (stored copy) [v68 table: table only, projectiles_logic ShamanProjectile Radius = 250 (0.83 tiles)] |
| hits to charge super | 6 hits (since 10/09/20) | UltiChargeMul 85 | ? | [wiki-only] fandom (stored copy, history ends 2022) [v68 table: not in tables; hits-to-super is a formula result; UltiChargeMul 85 matches notes (UltiChargeUltiMul 100)] |

**How it works**
- Straight shockwave, one per shot, instant first attack (ExecuteFirstAttackImmediately) [confirmed: fandom + table]; sim: same (libg weapon).
- Pierces: hits every enemy in its line [confirmed: fandom "can pierce and hit multiple enemies" = table PiercesCharacters=true]; sim: same.
- Can be fired while moving (CanMoveAtSameTime) [single-source (wiki-only): table only, no live text]; sim: same.
- Blocked by walls, does not break them; no falloff, no knockback [unconfirmed: tried fandom, game8]; sim: no wall-break flag in the table.
- Charges the super; with Bear with Me (star power) each Nita hit heals the bear 800 (lvl-1 card number 137? see gaps) [single-source (wiki-only): fandom 800, card value 137 in desc_audit]; sim: missing (issue47: pet_lifesteal not implemented).

## 3. Super: Overbearing (Big Baby Bear)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| throw range | "short", thrown over walls | CastingRange 15 = 5.0 tiles | ? | [unconfirmed: tried fandom, game8 (only "short")] [v68 table: table only, skills ShamanUlti CastingRange = 15 (5 tiles)] |
| bear HP | n/a (old wiki: = Nita's HP) | ShamanPet Hitpoints 4300 | ? | [unconfirmed: tried fandom (stored, pre-2022), game8 (4000, old)] [v68 table: table only, characters ShamanPet Hitpoints = 4300] |
| bear damage per swipe | 400 / 800 | AutoAttackDamage 400 | yes | [confirmed] game8 400 lvl 1, seemeta super 800 lvl 11 = table |
| bear swipe interval | 0.6 s | AutoAttackSpeedMs 600 | yes | [confirmed] fandom 0.6 s = table |
| bear move speed | 610 | Speed 610 | yes | [confirmed] fandom 610 = table |
| bear attack range | "very short" | AutoAttackRange 6 (unit unclear) | ? | [wiki-only] fandom [v68 table: table only, characters ShamanPet AutoAttackRange = 6 (2 tiles if thirds)] |
| bear count | 1 (new throw replaces) | NumSpawns 1, MaxSpawns 1 | yes | [confirmed] fandom/game8 one bear = table |
| bear hits to charge Nita's super | 10 | bear UltiChargeMul 1 | ? | [wiki-only] fandom (stored copy) [v68 table: not in tables; hits-to-super is a formula result; bear UltiChargeMul 1 matches notes] |

**How it works**
- Lobbed throw (Indirect, Gravity 170), lands over walls, bear spawns at the landing spot (ForceValidTile) [confirmed: fandom "can pass over walls" = table Indirect=true]; sim: same, libg's projectile-end summon (gadget.c comment names Nita's bear; super_audit: Nita works, notes/issue19-final.md).
- Bear walks to the nearest enemy, including ones in bushes, and reveals them [single-source (wiki-only): fandom Tips]; sim: libg AI Type=Minion_FindEnemies (has it; bush reveal not measured).
- Bear returns to Nita when no enemies remain (since 11/11/20) [single-source (wiki-only): fandom]; sim: unknown.
- Bear melee swipes every 0.6 s for 400; bear hits charge Nita's super [confirmed: fandom + table]; sim: same (libg).
- No damage on landing (the throw has no Damage) [confirmed: table, fandom describes no landing hit]; sim: same.
- Hyper Bear star power: 60 % less time between swipes (0.6 -> 0.24 s) [confirmed: fandom + game8, card value 60]; sim: missing (issue47: pet_attack_speed, no host hook).
- Bear with Me: Nita heals 800 when the bear hits a brawler [confirmed: fandom + game8]; sim: missing (issue47).
- Hypercharge: pet gets a movement-speed bonus, made percentage-based on 11 Nov 2026 [confirmed: official Nov 2026 notes]; sim: hyper.c buff 20 / 0 / 150 (flat, pre-change).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| bear summon | lobbed bear that hunts the nearest enemy, tanks and charges super | summon | super ready, enemy within 5 tiles or behind a wall / in a bush within 5 tiles; or to zone a choke | has it (super_audit works; libg summon AI) | own rule |
| bear re-charge loop | bear hits charge Nita's next super (10 hits) | passive | keep the bear alive near enemies: fight near it | has it (libg ulti charge on pet hits; not measured) | own rule |
| piercing shockwave | one wide wave hits every enemy in line | aimed shot | 2+ enemies (or enemy + its pet) in a line within 6 tiles | has it (table PiercesCharacters) | same as other piercing shots (no named rule) |
| Bear with Me | Nita and bear heal each other 800 per brawler hit | passive | trade near the bear when low | missing (issue47 pet_lifesteal) | own rule |
| Hyper Bear | swipe interval 0.6 -> 0.24 s | passive | bear in melee with an enemy | missing (issue47 pet_attack_speed) | own rule |

Rule sketches:
- bear_drop: super ready and (enemy within 5 tiles or enemy behind wall within 5 tiles or enemy in bush within 5 tiles) -> throw super at the enemy ("bear on target, tanks and charges super").
- fight_with_bear: own bear alive and enemy within 2 tiles of it -> move to keep enemy within 6 tiles and shoot ("focus the bear's target, 2-on-1 and charge the next bear").
- (Bear with Me / Hyper Bear: no rule until the sim has them.)

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| move speed | 720 | 750 (seemeta) | seemeta Dec 2026 | low | unknown (seemeta lists every "normal" brawler at 750; no patch note found) |
| Bear with Me heal | absent | 800 per hit (card 137 lvl 1?) | fandom, game8 | med | host gap (issue47) |
| Hyper Bear | absent | -60 % swipe time | fandom, game8 | low | host gap (issue47) |
| hypercharged bear speed | flat bonus | percentage since 11 Nov 2026 | official Nov 2026 notes | low | patch after 68.278.1 |

## 6. Planner note
super_role: summon (primary), zone (bear thrown into a choke or a bush to scout). Not a finisher: the throw does no damage.

## 7. Gaps
- Bear HP 4300 (sim) vs live: no current source; the stored wiki is pre-2022 (bear = Nita's HP, 4000 then).
- Throw range 5 tiles, ammo 3, projectile speed 2718: no live number found.
- Hits to charge (6 attacks / 10 bear hits) are 2020 wiki numbers; measure in the sim (shots until super ready).
- Measure: bear targets bush-hidden enemies and returns to Nita when none are left.
- Bear with Me card value 137 vs wiki 800: the 137 may be a different scaling; not decoded.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Nita (fandom (stored copy), history to 17/01/22): attack/super text, 0.6 s swipes, bear speed 610, 6 / 10 hits, star powers, gadgets, tips.
2. https://seemeta.com/en/brawl-stars/brawlers/pearl (page covers many brawlers, tier list dated 7 Dec 2026): Nita HP 4200/8400, attack 1920, super 800, speed 750, range 6, reload 1.1.
3. https://game8.co/games/Brawl-Stars/archives/317093 (stored copy, undated, old): bear damage 400, bear HP 4000, star powers.
4. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ (11 Nov 2026): hypercharged pet speed now %.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 , .../release-notes-april-2026/ , .../release-notes-june-2026/ , https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ : no Nita balance change (bug fixes only).
6. Repo: notes/issue47.md (Shaman_unique / _unique_2 not implemented), notes/issue19-final.md (Nita super works), engine/native/loader/gadget.c (bear via projectile-end summon), hyper.c (Nita 20 / 0 / 150).
7. Failed: https://wiki.biligame.com/brawlstars/... (returned the wiki home page only).

SUMMARY | Nita | Shaman | values confirmed=9 unconfirmed=8 | behaviours confirmed=8 single-source=4 no-source=1 | custom rules=5 (sim has=3 wrong=0 missing=2 unknown=0) | mismatches high=0 med=1 low=3 | top: Bear with Me lifesteal missing in sim
