# Belle (codename ElectroSniper), batch 21

## 1. Identity
- Live name Belle (TID_ELECTRO_SNIPER), codename ElectroSniper, class marksman (table ClassArchetype; S1 names none),
  rarity Chromatic in the stored copy [wiki-only: S1].
- HP: sim Hitpoints 2900 lvl 1 = 5800 lvl 11; live 5800 since 31 Mar 2026 ("HP 5,600 to 5,800") [confirmed: S4 official + table].
- Move speed: sim Speed 720 = 2.4 tiles/s ("normal") [unconfirmed: tried S1]. [v68 table: table only, characters ElectroSniper Speed = 720 (2.4 tiles/s)]
- Playstyle: long-range marksman whose bolt chains between grouped enemies; marks one priority target with her super so
  the whole team deals +35 % to it until it dies.

## 2. Main attack: Shocker
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1140 lvl 1 since 16 Sep 2026 (was 1040) | Damage 1040 (2080 lvl 11) | no | [confirmed: S2 official, "from" = table] |
| range | 10 tiles (19/05/21) | CastingRange 30 = 10 tiles | yes | [confirmed: S1 + table] |
| attack cooldown | 0.5 s | Cooldown 500 | yes | [confirmed: S1 + table] |
| reload | "quick" | RechargeTime 1400 | ? | [unconfirmed: tried S1] [v68 table: table only, skills ElectroSniperWeapon RechargeTime = 1400 (1.4 s)] |
| ammo | not stated | MaxCharge 3 | ? | [unconfirmed: tried S1] [v68 table: table only, skills ElectroSniperWeapon MaxCharge = 3] |
| bounces | up to 3 (16/06/21) | CustomUniquePropertyValue 3 (UniqueProperty 3) | yes | [confirmed: S1 + table] |
| bounce range | 3 tiles | ChainTravelDistance 15 (unit unclear) | ? | [wiki-only: S1] [v68 table: different, projectiles_logic ElectroSniperProjectile ChainTravelDistance = 15; units unknown: 15 thirds = 5 tiles, super_audit's x10 = 0.5 tiles; neither gives 3] |
| bounce damage | half of the first hit | not on card | ? | [wiki-only: S1] [v68 table: not in tables; no damage percent column on the chain projectile rows] |
| projectile speed / width | not stated | 4000 u/s = 13.3 tiles/s, Radius 101 | ? | [unconfirmed: tried S1] [v68 table: table only, projectiles_logic ElectroSniperProjectile Speed / Radius = 4000 (13.3 tiles/s); 101] |
| super charge | each bounce charges, later ones half | UltiChargeMul 84 | ? | [wiki-only: S1] [v68 table: not in tables; UltiChargeMul 84 matches notes; no per-bounce charge column found] |

**How it works**
- Straight fast bolt to 10 tiles; on hitting an enemy it jumps to the nearest other enemy within ~3 tiles, up to 3
  times, each jump after a short delay [single-source (wiki-only): S1; count from table]. Sim: the chain row
  ElectroSniperSecondaryProjectile_001 (TravelType 10, homing) is in the table; sim: unknown whether it chains (no note).
- Bounces deal half damage and charge the super at half rate [single-source (wiki-only): S1]. Sim: unknown.
- Walls stop the bolt (only the Bounce gadget row has IsBouncing) [confirmed: S1 gadget text "next bolt bounces from
  walls" + table]. Sim: notes/history/issue64.md "her shots stop at a wall" for the gadget row (partial).
- Positive Feedback star power: 20 % shield for 3 s after a hit [single-source (wiki-only): S1]. Sim: missing (issue47 ElectroSniper_unique).
- Nest Egg gadget: hidden trap, blast + 3 s slow (-350 u/s) [confirmed: S1 + table ElectroSniperTrapExplosionSlow 60 ticks].
  Sim: has it (gadget.c ITEM, damage = main attack x 30 %; desc_audit card text 624).

## 3. Super: Spotter
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1100 lvl 11 since 31 Mar 2026 (was 1000) | Damage 550 lvl 1 = 1100 lvl 11 | yes | [confirmed: S4 official + table] |
| range | 10.67 tiles (16/06/21) | CastingRange 32 = 10.67 tiles | yes | [confirmed: S1 + table] |
| mark: damage taken | +35 % from all sources | ElectroSniperCurse DamageReceivedBoostPercent 35 | yes | [confirmed: S1 + table] |
| mark duration | until the target dies or a new mark | DurationTicks 99999, RemoveOtherInstances | yes | [confirmed: S1 + table] |
| projectile speed / width | not stated | 4000 u/s, Radius 150 | ? | [unconfirmed: tried S1] [v68 table: table only, projectiles_logic ElectroSniperUltiProjectile Speed / Radius = 4000 (13.3 tiles/s); 150] |
| hypercharge | homing super (table) ; charges faster since 31 Mar 2026 | ElectroSniperOverchargedUltiProjectile TravelType 4, SteerStrength 8 | ? | [wiki-only: S4 for the charge; homing from table] [v68 table: table only, projectiles_logic ElectroSniperOverchargedUltiProjectile TravelType / SteerStrength = 4; 8] |
| Grounded (star power) | marked enemy cannot reload 3 s | not on card (card 1000 / 100) | ? | [wiki-only: S1] [v68 table: not in tables; Value2 feeds the seconds text but is not decoded; as ticks it would be 5 s] |

**How it works**
- One straight, fast, single-target shot to 10.67 tiles; walls block it; low damage [confirmed: S1 + table].
  Sim: super_audit "works" (damage), track-spot dip only in full runs (hyper-notes.md).
- On hit the enemy is marked: it takes 35 % more damage from every source (her team too) until it dies or she marks
  someone else [confirmed: S1 + table]. Sim: env.c's damage root reads DamageReceivedBoost from the status store
  (superfix_status.c 23), but no note shows the mark being added by her super hit (sim: unknown, needs a measurement).
- Hypercharge: the super homes onto targets [single-source (wiki-only): table only]. Sim: has it (hyper.c steering of TravelType 4,
  notes/history/hyper_supers.md "Belle ... works").
- Grounded star power stops the marked target reloading [single-source (wiki-only): S1]. Sim: missing (issue47 ElectroSniper_unique_2).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| chain bolt | jumps to up to 3 more enemies within ~3 tiles | aimed shot | 2+ enemies within 3 tiles of each other, 6-10 tiles away: shoot the closest of the group | unknown | own rule |
| mark (+35 % damage taken) | lasts until the target dies or is replaced | aimed shot | the enemy tank or the enemy her team is focusing, HP > 50 %; never waste it on a target about to die | unknown (mod read, apply not checked) | own rule |
| keep range | low HP sniper | aimed shot | keep 7-10 tiles | has it (range 10 tiles) | same as snipe_band (Piper: keep 7-10 tiles) |
| Positive Feedback shield | -20 % damage 3 s after a hit | passive | trade while shots land | missing (issue47) | own rule |

Rule sketches
- chain_target: 2+ enemies whose mutual distance <= 3 tiles and the nearest of them 6-10 tiles away -> attack the nearest ("bolt chains through the group").
- mark_priority: super ready, enemy with the highest HP within 10.67 tiles and HP > 50 %, or the enemy a mate is
  attacking -> super at it ("mark: +35 % damage taken").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| main attack damage | 1040 lvl 1 | 1140 lvl 1 | S2 (16 Sep 2026) | med | patch after 68.278.1 |
| Positive Feedback / Grounded | not applied | applied when equipped | issue47.md | low (off by default) | host: no hook |
| Bounce gadget bolt | stops at a wall in the full run | bounces off walls | history/issue64.md | low (gadget) | host bug |
| 1st NanoPower bounce range 50 -> 120 % | table value unknown | 120 % | S3 (3-4 Aug 2026) | low | patch at the build edge (not checked) |

## 6. Planner note
- super_role: utility (mark: team damage amp on one target) and a weak finisher (1100 damage at lvl 11). Why: the
  value is the lasting +35 % on a priority target, not the hit itself.

## 7. Gaps
- Whether the sim applies ElectroSniperCurse on a super hit and chains the main attack (measure damage on a marked
  target, and a second enemy's HP near the first after one bolt).
- Bounce range unit (ChainTravelDistance 15), reload 1400 ms and ammo 3 are table only.
- Whether the 31 Mar 2026 hypercharge charge change is in OverchargeChargeMul 45.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Belle - fandom (stored copy; history ends 25/08/21, very old): attack, bounce
   rules, super mark, gadget, star powers.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official, 1 Sep 2026:
   main attack damage 1040 -> 1140.
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official, 3 Aug 2026:
   1st NanoPower bounce range 50 % -> 120 %.
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 - official, 31 Mar 2026:
   super damage 1000 -> 1100, HP 5600 -> 5800, hypercharge needs one less attack / super.
5. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026: no Belle lines.
6. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ - official, 12 May 2026: no Belle lines.
7. FAILED (body "Loading..."): october-2025, june-2025, september-2025 notes.
8. Game tables /home/user/bsrl-game/assets/csv_logic and the sim card; repo superfix_status.c, hyper.c, gadget.c,
   notes/history/hyper_supers.md, issue47.md, history/issue64.md, desc_audit.md; /mnt/project-files/hyper-notes.md.

SUMMARY | Belle | ElectroSniper | values confirmed=9 unconfirmed=11 | behaviours confirmed=4 single-source=5 no-source=0 | custom rules=4 (sim has=1 wrong=0 missing=1 unknown=2) | mismatches high=0 med=1 low=3 | top: main attack damage 1040 -> 1140 (16 Sep 2026) not in table
