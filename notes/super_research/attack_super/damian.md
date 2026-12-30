# Damian (codename Gladiator), batch 10

## 1. Identity
- Live name Damian (table display name "Gladiator" is the placeholder; card texts in desc_audit.md say Damian), codename
  Gladiator, class tank, rarity Mythic, released 5 May 2026 [confirmed: S1 official + S6].
- HP: live 5600 lvl 1 / 11200 lvl 11 = sim Hitpoints 5600 [confirmed: S6 + sim table]. No HP change in 2026 notes found.
- Move speed: live 770 (924 hypercharged) = sim Speed 770 [confirmed: S6 + sim table].
- Playstyle: close-range bruiser; two punches load an explosive knockback kick, then a leap that traps enemies in a
  speaker ring (Mosh Pit). Super charges only from damage taken (trait).

## 2. Main attack: Power Trio
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| punch damage (hits 1-2) | 700 -> 800 lvl 1 on 11 Nov 2026 (1400 -> 1600 lvl 11) | GladiatorWeapon Damage 700 | no (patch after build) | [confirmed: S5 official + S6 + sim] |
| fire punch (3rd hit) | 1200 -> 1000 (13 May), 1000 -> 800 (4 Aug), 800 -> 880 (11 Nov 2026) | GladiatorWeaponFirePunch Damage 1000 | no | [confirmed: S1 + S3 + S5 official] |
| fire explosion | 700 -> 500 (28 Apr); "1000 -> 800" (4 Aug, unit unclear) | GladiatorFireExplosion Damage 500, Radius 800 | ? | [unconfirmed: S1 vs S3 conflict] [v68 table: confirmed, area_effects_logic GladiatorFireExplosion Damage = 500] |
| explosion delay | 1 s at launch, +100 % on 13 May 2026 | GladiatorFire status 30 ticks = 1.5 s | about yes | [wiki-only: S6 + S1 (relative only)] [v68 table: different, status_effects_logic GladiatorFire DurationTicks = 30 (1.5 s); 13 May 2026 change; table 1.5 s matches neither 1 s nor 2 s.] |
| range | "close" | CastingRange 8 = 2.67 tiles | ? | [unconfirmed: tried S6, S7] [v68 table: table only, skills GladiatorWeapon CastingRange = 8 (2.67 tiles)] |
| reload | not stated | RechargeTime 1200 | ? | [unconfirmed: tried S6, S7] [v68 table: table only, skills GladiatorWeapon RechargeTime = 1200] |
| ammo | not stated | MaxCharge 3 | ? | [unconfirmed: tried S6] [v68 table: table only, skills GladiatorWeapon MaxCharge = 3] |
| width | not stated | Radius 300, ScaleStart 20 -> ScaleEnd 100 (grows) | ? | [unconfirmed: tried S6] [v68 table: table only, projectiles_logic GladiatorProjectile Radius = 300 (ScaleStart 20, ScaleEnd 100)] |
| projectile speed | not stated | 5000 | ? | [unconfirmed: tried S6] [v68 table: table only, projectiles_logic GladiatorProjectile Speed = 5000 (16.7 tiles/s)] |
| kick knockback | ~2 tiles | GladiatorProjectileFire PushbackStrength 200 | ? | [wiki-only: S6] [v68 table: not in tables; Knockback distance is host logic; table holds strength 200 only (host 6x rule would give 4 tiles).] |
| super charge | trait: from damage taken only (~2.4x max HP); explosions' charge cut 50 % (28 Apr) and "greatly" (13 May) | UltiChargeMul 60; GladiatorFireExplosion SuperChargeScalePercent 46 | ? | [confirmed: S1 official (trait text) + S6] |

**How it works**
- Hits 1 and 2: short piercing punches, a projectile that grows from 20 % to 100 % size [confirmed: S1 text + sim
  PiercesCharacters]. Sim: rows present; ChargeType 8 / ChargeSpeed 20 (a tiny lunge) is in the row, effect unknown.
- After 2 punches in a row the next attack is the Fire Punch kick: knockback and sets the target on fire; the loaded kick
  is lost after ~5 s [confirmed: S1 official text; 5 s wiki-only: S6]. Sim: the swap is SkillChangeType 1 / 5 with
  SecondarySkill, driven by the Brawler_Gladiator component (Values 8); bar_fix.c leaves his bar out to avoid a client
  fault. Whether the sim swaps to the fire punch after 2 hits: unknown.
- Fire: after a delay the burning target explodes (Radius 800 = 2.67 tiles), damaging and igniting nearby enemies, which
  explode in turn (chain) [confirmed: S1 text + S6]. Sim: the GladiatorFire status carries Traits
  Gladiator_SpawnFireAreaOnExpire / ...ExplosionOnExpire; no loader file reads them (grep), so the explosion chain is
  probably missing [unconfirmed: needs a measurement].
- Crowdkill star power: kick into a wall stuns 0.5 s [confirmed: S1 + desc_audit card]. Sim: missing (issue47: no hook).
- Walls block punches [unconfirmed: tried S6]. Sim: no PiercesEnvironment, blocked.

## 3. Super: Mosh Pit
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| jump distance | 26 -> 18 (28 Apr 2026) | CastingRange 18 = 6.0 tiles | yes | [confirmed: S1 + sim] |
| jump speed | 3000 -> 2400 (11 Nov 2026) | ChargeSpeed 3000 | no (patch after build) | [confirmed: S5 official + sim] |
| arena radius | not stated | Radius 1500 = 5 tiles (InnerRadius 1500) | ? | [unconfirmed: tried S6, S7] [v68 table: table only, area_effects_logic GladiatorUltiArenaAreaEffect Radius = 1500 (5 tiles), InnerRadius 1500] |
| arena duration | 5 s | TimeMs 5000 | yes | [confirmed: S6 + sim] |
| speakers | 10 | CustomValue 10 | yes | [confirmed: S6 + sim] |
| speaker HP | 2000 -> 1500 (4 Aug 2026) | CustomValue2 2000 | no | [confirmed: S3 official + sim] |
| speaker bounce damage | 700 -> 600 (28 Apr), 600 -> 800, then 800 -> 400 (4 Aug 2026) | EdgeCrossing zone: knockback only, 0 damage | no | [confirmed: S1 + S3 official] |
| bounce knockback | pushed back toward the centre | PushbackStrength 70 (host: 420 u) | yes in kind | [confirmed: S1 + S6 + sim] |
| hypercharge fire | Dot 400 -> 600 / s lvl 1, whole pit | GladiatorOverchargedUltiAreaEffect Damage 600, 4000 ms, r1500 | yes (600) / duration 4 s vs "full 5 s" | [confirmed: S3 + sim; 5 s wiki-only: S6] |

**How it works**
- Leap (6 tiles, 1 s airborne, ignores direct hits) to a spot, landing makes a ring of 10 speakers [confirmed: S1 +
  S6 + sim]. Sim: native charge (env.c) plus the end-of-charge area GladiatorUltiArenaAreaEffect.
- Enemies inside cannot walk out: touching the ring bounces them back to the centre and deals speaker damage; enemies
  outside cannot walk in [confirmed: S1 "knocked back when hitting speakers, dealing ... Damage" + S6]. Sim: has the
  bounce (host re-implementation: libg's area apply skips type 56, env.c EdgeCrossing zone knocks back at the edge every
  10 ticks), wrong on damage: the zone deals none.
- Since the June/Aug 2026 update a speaker breaks after bouncing an enemy brawler, and speakers have 1500 HP (can be shot)
  [confirmed: S3 official]. Sim: missing (the ring is an invisible zone; "nobody crosses").
- Damian's landing itself deals no damage [single-source (wiki-only): S6]. Sim: no landing damage, same.
- Hypercharge: the pit floor burns 600 / s lvl 1 [confirmed: S3 + sim]. Sim: has it via env.c charge_end_event
  (Brawler_Gladiator spawns AreaEffects[1]; task notes hyper-wave4 "dmg 0 -> 1260").
- Vulgar Display of Punch star power: entering the pit loads the fire punch [confirmed: S1 + desc_audit]. Sim: missing
  (issue47).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| 3-hit combo (fire kick) | 3rd hit after 2 punches: knockback + burn | stacking | keep the kick loaded (punch spawnables / anything) before a duel; kick a target toward a wall or into his pit | unknown (swap not measured) | own rule |
| burn explosion chain | burning target explodes after ~1.5 s, spreads to enemies within 2.67 tiles | stacking (on hit) | kick the enemy standing next to others | likely missing (traits unread) | own rule |
| Mosh Pit trap | 5 s ring, 5 tiles radius, nobody crosses, bounce damage | dash (leap) + area | enemy within 6 tiles that is retreating or low hp; trap 2+ enemies with him inside | has it wrong (no damage, unbreakable) | own rule (closest: super_engage) |
| damage-taken super charge | super only charges from damage received | passive | take trades while hp > 50 % to build the pit | unknown | own rule |
| hypercharge fire floor | 600 / s in the pit | area | hypercharge when 2+ enemies will be trapped | has it | own rule |

Rule sketches
- combo_load: kick not loaded and no enemy within 4 tiles -> punch the nearest spawnable / box / wall target ("load the
  fire kick before the duel").
- kick_into_wall: kick loaded and enemy within 2.67 tiles and a wall within 2 tiles behind it -> attack ("knockback into
  wall, burn spreads").
- pit_trap: super ready and enemy within 6 tiles and (enemy hp < 50 % or enemy moving away or 2+ enemies within 5 tiles
  of the spot) -> super onto the enemy ("trap it in the Mosh Pit").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| speaker bounce damage | 0 | 400 lvl 1 since 4 Aug 2026 (was 600 / 800) | S1, S3, env.c EdgeCrossing | high (the super's only damage) | host re-impl leaves damage out (superfix guess) |
| speakers breakable (1500 HP, break after a bounce) | ring is an unbreakable zone | breaks after a bounce or when shot | S3 | med | host re-impl gap + patch (Aug 2026) |
| fire punch damage | 1000 | 880 (800 on 4 Aug, 880 on 11 Nov 2026) | S3, S5 | med | patch after 68.278.1 (Aug 4 values not in the table) |
| punch damage | 700 | 800 (11 Nov 2026) | S5 | med | patch after 68.278.1 |
| burn explosion chain | probably not run | explodes and spreads | S1, S6, loader grep | med (unmeasured) | host: status Traits have no reader (unknown) |
| speaker HP | 2000 | 1500 (4 Aug 2026) | S3 | low | patch after 68.278.1 |
| super jump speed | 3000 | 2400 (11 Nov 2026) | S5 | low | patch after 68.278.1 |
| Crowdkill / Vulgar Display star powers | not applied | applied | S1, notes/issue47.md | low | host: no hook |

## 6. Planner note
- super_role: engage_dash + zone. Why: a 6-tile leap onto an enemy that then holds them inside a 5 s ring with him; it
  is an all-in engage, not an escape.

## 7. Gaps
- Does the sim swap to the fire punch after 2 punches? Measure: 3 attacks into a dummy, check the 3rd projectile is
  GladiatorProjectileFire with knockback.
- Does the burning target explode (and chain) in the sim? Measure 2 dummies 1 tile apart, kick one, watch both.
- Live arena radius, attack range, reload, ammo: no live number found (fandom page failed).
- Explosion damage: table 500 vs the 4 Aug note "1000 -> 800" (unclear level / unit).

## 8. Sources
1. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-april-2026/ - official, 12 May 2026: launch text, Apr 28 and May 13 balance.
2. https://brawlstars.fandom.com/wiki/Damian - FAILED (client_error).
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official, 3 Aug 2026 (Aug 4 maintenance and undated Changes): fire punch, explosion, speakers, hypercharge.
4. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ - official, 1 Sep 2026: skin only.
5. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026 - official, 11 Nov 2026: jump speed, punch, fire punch.
6. https://www.fdaytalk.com/best-damian-build-brawl-stars/ - guide, 11 May 2026 (pre-May-13 values): HP, speed, per-level damage, mechanics.
7. https://pinkcrow.net/brawl-stars/damian-brawler-from-brawl-stars/ - guide, 1 May 2026 (pre-release, unreliable); noff.gg and gamingonphone.com FAILED / empty.
8. /home/user/bsrl-sim env.c (EdgeCrossing zone, charge_end_event), bar_fix.c, notes/history/broken_supers.md, issue47.md,
   desc_audit.md; game tables csv_logic (skills, projectiles_logic, area_effects_logic, status_effects_logic,
   character_components_logic); sim card Gladiator.md.

SUMMARY | Damian | Gladiator | values confirmed=15 unconfirmed=9 | behaviours confirmed=9 single-source=1 no-source=1 | custom rules=5 (sim has=1 wrong=1 missing=1 unknown=2) | mismatches high=1 med=4 low=3 | top: Mosh Pit speaker bounce deals no damage in sim (live 400)
