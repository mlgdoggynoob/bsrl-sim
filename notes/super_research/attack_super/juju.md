# Juju (codename Voodoo), batch 24

Build dating: the table holds the June 2026 Gris-Gris HP buff (3600 -> 4000) but not the 16 Sep 2026 Juju buff (HP 3100 ->
3500, super charge 65 -> 75) (seemeta balance list), so build 68.278.1 is before mid-Sep 2026. Web search budget was
spent before this batch began; only direct fetches were possible.

## 1. Identity
- Live name Juju, codename Voodoo, class Artillery (sim card), rarity Mythic [wiki-only: fandom (stored copy)].
- HP: live 3500 lvl 1 / 7000 lvl 11 since 16 Sep 2026 [confirmed: seemeta balance list 3100 -> 3500 + seemeta card 7000]; sim 3100.
- Move speed: sim 720; seemeta 750 [community: seemeta lists every normal brawler at 750]. Walks over water [confirmed: fandom + table CanWalkOverWater on the pet, issue6 note on Voodoo]. [v68 table: different, characters Voodoo Speed = 720 (2.4 tiles/s); seemeta lists every normal brawler at 750 (own scale); Voodoo CanWalkOverWater true also on table]
- Playstyle: mid-range thrower whose attack changes with the ground under her (ground damage, bush range, water slow);
  the super drops Gris-Gris, a ranged doll that hunts enemies.

## 2. Main attack: Elemental Energy
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage (ground) | 1000 / 2000 | VoodooWeaponEarth Damage 1000 | yes | [confirmed] seemeta 2000 lvl 11 = table |
| damage (bush / water) | ground is +25 % | Forest / Water Damage 800 | yes | [confirmed] fandom +25 % = 1000 / 800 |
| range (ground / water) | 6.33 tiles | CastingRange 19 = 6.33 | yes | [confirmed] seemeta 6.33 = table |
| range (bush) | +2.67 tiles = 9 | Forest CastingRange 27 = 9.0 | yes | [confirmed] fandom +2.67 = table |
| reload | 1.6 s | RechargeTime 1600 | yes | [confirmed] seemeta 1.6 s = table |
| ammo | not given | MaxCharge 3 | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, skills VoodooWeaponEarth MaxCharge = 3] |
| projectiles per shot | 1 toy | NumBulletsInOneAttack 1 | yes | [confirmed] fandom = table |
| explosion radius | 2 tiles | Radius 0 (area not on card) | ? | [wiki-only] fandom (stored copy) [v68 table: confirmed, area_effects_logic VoodooAttackEarth Radius = 600 (2 tiles)] |
| water slow | 300 speed for 3 s | status not on card | ? | [wiki-only] fandom [v68 table: confirmed, status_effects_logic VoodooAreaSlow SpeedReduceAbsolute = 300] |
| projectile speed | lands sooner when thrown closer | Speed 1750, no ConstantFlyTime | yes | [confirmed] fandom text = table flag |
| hits to charge super | 7 ground / 8 bush or water (Jun 2025) | UltiChargeMul 65 (live 75 since 16 Sep 2026) | no | [confirmed] seemeta 65 -> 75 |

**How it works**
- Lobbed over walls, explodes in an area at the landing spot [confirmed: fandom + table Indirect]; sim: same (libg).
- Terrain picks the weapon: ground +25 % damage, bush +2.67 tiles range, water slows [confirmed: fandom + table's three skills with SkillChangeType]; sim: unknown (the three skill rows exist; no note says the host picks them by terrain).
- Attack cooldown resets when she changes terrain [single-source (wiki-only): fandom]; sim: unknown.
- Voodoo Chile gadget: next attack has all three buffs [confirmed: fandom + card swap_weapon_skill VoodooWeaponAll]; sim: unknown.
- Elementalist gadget: 3 s buff by terrain (ground 30 % damage cut, bush invisible, water +40 % speed) [confirmed: fandom + card voodoo_self_buff 60 ticks]; sim: has it (gadget_self.c SK_VOODOO, invisibility level a guess).

## 3. Super: From the Other Side (Gris-Gris)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| throw range | not given | CastingRange 15 = 5.0 tiles | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, skills VoodooUlti CastingRange = 15 (5 tiles)] |
| Gris-Gris HP | 4000 (3600 -> 4000, Jun 2026) | VoodooPet Hitpoints 4000 | yes | [confirmed] seemeta balance list = table |
| Gris-Gris damage | 800 / 1600 | AutoAttackDamage 800 | yes | [confirmed] seemeta 1600 lvl 11 = table |
| attack interval | "medium frequency" | AutoAttackSpeedMs 900 | ? | [wiki-only] fandom [v68 table: table only, characters VoodooPet AutoAttackSpeedMs = 900] |
| attack range | "medium range" | AutoAttackRange 20 | ? | [wiki-only] fandom [v68 table: table only, characters VoodooPet AutoAttackRange = 20 (6.67 tiles)] |
| needle width | 1.67 tiles (0.67 with Numbing Needles) | not on card | ? | [wiki-only] fandom [v68 table: different, projectiles_logic VoodooPetProjectile Radius = 100 (0.67 tiles wide); VoodooPetSlowProjectile Radius 100 matches the 0.67 Numbing value; normal needle same width] |
| move speed | not given | Speed 610 | ? | [unconfirmed: tried fandom] [v68 table: table only, characters VoodooPet Speed = 610 (2.03 tiles/s)] |
| count | 1 | NumSpawns 1, MaxSpawns 1 | yes | [wiki-only] fandom + table [v68 table: confirmed, skills VoodooUlti MaxSpawns = 1] |

**How it works**
- Lobbed doll head over walls, Gris-Gris spawns at the landing spot, can spawn on and walk over water [confirmed: fandom + table CanWalkOverWater]; sim: has it (super_audit: Juju works, issue19-final).
- Walks to the nearest enemy and fires needles; follows Juju when no enemy [single-source (wiki-only): fandom]; sim: libg Minion_FindEnemies (has it; follow not measured).
- Guarded Gris-Gris: spawns with a 30 % max-HP shield losing 5 % every 0.5 s [confirmed: fandom 30 % = card 30 / 200]; sim: has it (libg reads it, issue47 / star_audit LIVE).
- Numbing Needles: needles slow 350 for 1 s [single-source (wiki-only): fandom]; sim: has it (libg reads it, issue47).
- Hypercharge Bokor: stronger Gris-Gris (+20 % HP / damage, bigger needles) [single-source (wiki-only): fandom]; sim: has it (hyper.c pet buff 20 / 20 / 250, OverchargedAutoAttackProjectile).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| terrain weapon | ground +25 % dmg, bush +2.67 tiles, water slow | passive | in a bush to out-range (9 tiles); on ground to trade; in water to slow a chaser | unknown (skill rows present, terrain pick not seen in notes) | own rule |
| Gris-Gris summon | ranged doll that hunts the nearest enemy | summon | super ready, enemy within ~5 tiles or behind a wall | has it (super_audit works) | same as Nita's bear_drop (lob a hunting pet) |
| water walking | Juju and Gris-Gris cross water | passive | escape or flank across water when hp < 50 % | has it (table CanWalkOverWater) | own rule |
| Elementalist | 3 s terrain buff | passive (gadget) | low hp: bush -> invisible, water -> speed, ground -> 30 % cut | has it (gadget_self.c) | own rule |

Rule sketches:
- bush_snipe: Juju in a bush and enemy 6.33-9 tiles away -> attack from the bush ("bush range +2.67").
- water_escape: hp < 50 % and water tile within 2 tiles and enemy melee within 4 tiles -> move onto water, attack the chaser ("water slow, path they can't take").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| HP | 3100 | 3500 (16 Sep 2026) | seemeta balance list + card 7000 | med | patch after 68.278.1 |
| super charge rate | 65 | 75 (16 Sep 2026) | seemeta balance list | low | patch after 68.278.1 |
| terrain weapon pick | unknown | ground / bush / water swap | fandom | med (if missing: no bush range) | unknown (needs a measurement) |
| move speed | 720 | 750 (seemeta) | seemeta | low | unknown (seemeta lists every normal brawler at 750) |

## 6. Planner note
super_role: summon (primary), zone (Gris-Gris guards a lane). Juju's own kit is terrain-driven: give the planner the tile type.

## 7. Gaps
- Measure in the sim: does Juju fire VoodooWeaponForest in a bush (9-tile reach) and Water on water (slow)? Cooldown reset on a terrain change.
- Throw range 5 tiles, ammo 3, Gris-Gris speed 610 / interval 0.9 s: no live number found.
- Hits to charge (7 / 8) is a 2025 wiki number.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Juju (fandom (stored copy), history to 28/10/25): terrain buffs, 2-tile blast, Gris-Gris text, star powers, gadgets, hypercharge.
2. https://seemeta.com/en/brawl-stars/balance-changes (Dec 2026): 16 Sep 2026 HP 3100 -> 3500, charge 65 -> 75; Jun 2026 Gris-Gris HP 3600 -> 4000.
3. https://seemeta.com/en/brawl-stars/brawlers/pearl (Dec 2026, multi-brawler page): HP 7000, attack 2000, Gris-Gris 1600, speed 750, range 6.33, reload 1.6 s.
4. Repo: notes/desc_audit.md, notes/issue47.md (Voodoo_unique / _2 live), notes/issue19-final.md (Juju super works), engine/native/loader/gadget_self.c, hyper.c.
5. Failed: WebSearch (budget used up).

SUMMARY | Juju | Voodoo | values confirmed=11 unconfirmed=10 | behaviours confirmed=6 single-source=4 no-source=0 | custom rules=4 (sim has=3 wrong=0 missing=0 unknown=1) | mismatches high=0 med=2 low=2 | top: HP 3100 in sim vs 3500 live since 16 Sep 2026
