# Angelo (codename InsectMan), batch 21

## 1. Identity
- Live name Angelo (TID_INSECTMAN), codename InsectMan, class marksman (table ClassArchetype; S1 only compares him to
  marksmen), rarity Epic [wiki-only: S1].
- HP: sim Hitpoints 3100 lvl 1 (6200 lvl 11); S1 says only "low health" [unconfirmed: tried S1, S2-S6]. [v68 table: table only, characters InsectMan Hitpoints = 3100 (6200 lvl 11)]
- Move speed: sim Speed 820 = 2.73 tiles/s; live "very fast" [confirmed: S1 category + table].
- Trait: walks over water (characters CanWalkOverWater, notes/history/issue6-split-extras.md) [confirmed: S1 + table].
- Playstyle: long-range charge-up archer: holds the attack to load a 10-tile arrow, drops a poison swamp on himself and
  fires poisoned arrows from inside it; hovers over water to stay out of reach.

## 2. Main attack: Take Aim
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage at full charge | 2000 (25/06/24, was 2200) / about 4000 | Damage 2000 | yes | [confirmed: S1 + table] |
| tap (no charge) damage | "low" | CustomValue 50 (meaning not decoded) | ? | [unconfirmed: tried S1] [v68 table: table only, skills InsectManWeapon CustomValue = 50] |
| charge time | 2.5 s (S1); -10 % on 11 Nov 2026 (about 2.25 s) | AttackPattern 17, no time column found | ? | [wiki-only: S1; change confirmed: S5 official] [v68 table: not in tables; CastingTime empty, AttackPattern 17; no charge-time column holds 2.5 s or 2.25 s] |
| range | "very long" | CastingRange 30 = 10 tiles | ? | [unconfirmed: tried S1] [v68 table: table only, skills InsectManWeapon CastingRange = 30 (10 tiles)] |
| reload / ammo | single charge, no ammo bars | RechargeTime 100, MaxCharge 1, Cooldown 500, NoExternalAmmoReload | yes (no ammo economy) | [wiki-only: S1 text + table] [v68 table: confirmed, skills InsectManWeapon MaxCharge = 1] |
| projectiles per shot | 1 | NumBulletsInOneAttack 1 | yes | [confirmed: S1 + table] |
| projectile speed / width | not stated | 4000 u/s = 13.3 tiles/s, Radius 100 | ? | [unconfirmed: tried S1] [v68 table: table only, projectiles_logic MosquitoProjectile Speed = 4000 (13.3 tiles/s); Radius 100] |
| hits to charge super | 3 at full charge (25/06/24, was 2) | UltiChargeMul 70 | ? | [wiki-only: S1] [v68 table: not in tables; hits-to-super is a formula result; UltiChargeMul 70 matches notes] |
| poisoned arrow DoT | 4 ticks over 3 s, each 12.5 % of the hit | MosquitoProjectilePoison CustomUniquePropertyValue 50 (= 4 x 12.5 %), MosquitoPoison 80 ticks, rate 20 | yes | [confirmed: S1 + table] |
| poisoned arrow heal cut | not stated | SuppressHealing 40 % for 80 ticks (4 s) | ? | [unconfirmed: tried S1] [v68 table: table only, projectiles_logic MosquitoProjectilePoison SuppressHealing / SuppressHealingTicks = 40; 80 (4 s)] |

**How it works**
- Hold to charge, release to shoot one straight arrow; damage grows with charge time up to 2000 (lvl 1); a tap fires a
  weak arrow [single-source (wiki-only): S1]. Sim: the table has the charge pattern (AttackPattern 17); whether the policy's fire action
  can hold a charge is unknown (sim: unknown, needs a measurement).
- Arrow stops at the first enemy and is blocked by walls (no pierce flags in the table) [single-source (wiki-only): table; S1's Master
  Fletcher gadget "makes the next arrow pierce enemies and walls", so the normal one does not]. Sim: shipped projectile.
- Inside his own super area the weapon swaps to InsectManWeaponPoison: arrows add a poison DoT and a 40 % heal cut
  [confirmed: S1 + table SecondarySkill / SwitchSkill area]. Sim: has it (superfix_cc_switch, status_check 17, notes/issue19-final.md).
- Poison ticks do not charge the super (31/10/24) [single-source (wiki-only): S1]. Sim: unknown.
- Master Fletcher gadget (pierce enemies and walls): sim masked, "armed, never consumed, no pierce" (gadget.c 1257,
  notes/history/issue46.md) [single-source (wiki-only): S1].
- Stinging Flight gadget: 6-tile flight, 1 s airtime, 660 drain within 2.33 tiles [confirmed: S1 + desc_values 660 +
  issue46_b34 measured 1800 u]. Sim: has the flight and damage; drain heal-back missing (issue46_b34).

## 3. Super: Welcome To The Swamp
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| radius | not stated | InsectManUltiDamageArea Radius 700 = 2.33 tiles | ? | [unconfirmed: tried S1] [v68 table: table only, area_effects_logic InsectManUltiDamageArea Radius = 700 (2.33 tiles)] |
| duration | 8 s | TimeMs 8000 | yes | [confirmed: S1 + table] |
| damage | "up to 8 hits" | Dot Damage 500 lvl 1 (1000 lvl 11) per tick | yes for count (8 s / 8 hits) | [wiki-only: S1 count; damage table only] [v68 table: table only, area_effects_logic InsectManUltiDamageArea Damage = 500 (1000 lvl 11)] |
| range | at his feet | no CastingRange (obs srange 0) | yes | [confirmed: S1 + table] |
| arrow swap area | same size, owner only | InsectManUltiSwitchSkillArea Radius 700, IsPersonal | yes | [confirmed: S1 + table] |
| Empower heal (star power) | 600 HP/s in the area, cap 5400 | not on card | ? | [wiki-only: S1] [v68 table: not in tables; super_area_heal Value 10, unit not decoded; no 600 or 5400 found] |
| hypercharge | clouds follow Angelo, damage stacks | hyper type 203, area follows Angelo | yes | [confirmed: S1 + hyper.c 379] |

**How it works**
- Instant self-centred poison cloud, 2.33 tiles, 8 s; enemies inside take a tick each second [single-source (wiki-only): S1 text; radius
  table only]. Sim: AreaEffectObject at the brawler (supers.patch), super_audit works.
- While Angelo stands inside, his arrows are poisoned (see attack) [confirmed: S1 + table]. Sim: has it.
- The cloud does not block shots or movement; it only deals damage [single-source (wiki-only): S1]. Sim: shipped Dot area.
- Hypercharge: every cloud made during it follows Angelo, and their damage stacks [confirmed: S1 + hyper.c type 203].
  Sim: has it (.task-notes/hyper-wave4/c1.md "works").
- Sep 2025 fix: hypercharged poisoned arrows lost their DoT when he walked away [single-source (wiki-only): S7 meta text only]. Sim: unknown.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| charge-up arrow | damage grows with hold time to 2000 | aimed shot (charge) | enemy 6-10 tiles, Angelo not under fire: hold full charge; enemy < 4 tiles: tap | unknown (hold not checked) | own rule |
| poison swamp + poisoned arrows | 8 s cloud at his feet; arrows from inside poison and cut heals 40 % | area at self + weapon swap | enemies within 2-3 tiles, or before a long fight vs a healer (Byron, Pam, Poco); stay inside after | has it (status_check 17) | own rule (closest: barrel_zone, but it buffs his attack) |
| heal cut on poisoned arrows | -40 % healing 4 s | aimed shot | target is a healer or about to heal | has it in table; sim reading of SuppressHealing unknown | own rule |
| water walking | stands on water | passive | retreat onto water when chased by melee; hp < 50 % | has it (CanWalkOverWater) | own rule |
| hypercharged following clouds | clouds move with him, stack | area at self | hypercharge ready, enemies within 3 tiles | has it (hyper.c 203) | own rule |

Rule sketches
- full_draw: nearest enemy 6-10 tiles, no enemy within 4 tiles -> hold the attack to full charge, then release ("full-charge arrow").
- tap_shot: enemy within 4 tiles -> tap fire ("no time to charge").
- swamp_fight: super ready, 1+ enemy within 3 tiles or a healer within 10 tiles -> super at feet, then fight from inside ("poison swamp").
- water_retreat: hp < 50 % and a melee enemy within 4 tiles and water within 3 tiles -> move onto water ("hover over water").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| charge time | table value (2.5 s per S1) | 10 % faster since 11 Nov 2026 | S5 | low | patch after 68.278.1 |
| Master Fletcher pierce | armed, never pierces | pierces enemies and walls | S1, gadget.c | low (gadget) | host bug / masked |
| Stinging Flight drain heal | no heal-back | heals Angelo | S1, notes/history/issue46_b34.md | low (gadget) | host: server code missing |
| Empower / Flow star powers | not applied | applied when equipped | notes/issue47.md | low (off by default) | host: no hook |
| obs reload feature | RechargeTime 100 reads as near-instant reload | one arrow per 2.5 s charge | obs_v5.brawler_stats | low | units (charge weapon) |

## 6. Planner note
- super_role: zone (self area that damages and powers up his attack) with a heal_self flavour only under Empower. Why:
  the cloud denies 2.33 tiles around him and makes his arrows poison for 8 s.

## 7. Gaps
- Whether the sim lets the policy hold a charge (if fire always taps, Angelo deals far less than live: high if so).
- Tap damage (CustomValue 50 may be the 50 % floor), the radius 2.33 tiles and the per-tick 500 are table only.
- Whether the sim applies SuppressHealing (heal cut) from MosquitoProjectilePoison.
- Live HP (3100 lvl 1 from table only); the June 2026 NanoPower charge-speed line (40 -> 50 %) is not a base stat.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Angelo - fandom (stored copy; history ends 31/10/24): attack, super, gadgets,
   star powers, hypercharge, history.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official, 1 Sep 2026: no Angelo balance lines.
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official, 3 Aug 2026: only
   "3rd NanoPower - main attack charge speed 40 % > 50 %".
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 - official, 31 Mar 2026: no Angelo lines.
5. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026:
   "Main Attack time to fully charge reduced by 10 %".
6. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ - official, 12 May 2026: no Angelo lines.
7. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-september-2025/ - official, 28 Sep 2025:
   body failed to load; meta text names the hypercharge DoT fix. FAILED: october-2025, june-2025 bodies.
8. Game tables /home/user/bsrl-game/assets/csv_logic and the sim card; repo status_check.py (17), superfix_cc.c,
   hyper.c 379, gadget.c 1257, notes/issue19-final.md, history/issue46_b34.md, issue47.md, desc_values.md; .task-notes/hyper-wave4/c1.md.

SUMMARY | Angelo | InsectMan | values confirmed=9 unconfirmed=12 | behaviours confirmed=4 single-source=7 no-source=0 | custom rules=5 (sim has=3 wrong=0 missing=0 unknown=2) | mismatches high=0 med=0 low=5 | top: charge time 10 % faster since 11 Nov 2026 not in table
