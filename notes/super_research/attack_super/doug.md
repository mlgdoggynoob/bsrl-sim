# Doug (codename Reviver), batch 15

## 1. Identity
- Live name Doug, codename Reviver, class support, rarity Mythic [confirmed: S1 + S2].
- HP: live 5200 lvl 1 / 10400 lvl 11 vs sim Hitpoints 5200 [confirmed: S1 + S4 + sim]. Older 2025 copy says 5000 (S2).
- Move speed: live "Fast" [confirmed: S1 + S2]; sim Speed 770 = 2.57 tiles/s (the usual "fast" value) [unconfirmed number: tried S1, S2, S4]. [v68 table: table only, characters Reviver Speed = 770 (2.57 tiles/s)]
- Playstyle: short-range brawler who pulses a ring around himself that damages enemies and heals teammates, and throws a
  hot dog that lets the buffed brawler (or Doug himself) come back to life if defeated in the next few seconds.

## 2. Main attack: Snack Attack
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage (enemies) | 1200 / 2400 | ReviverDamageArea Damage 1200 | yes | [confirmed: S1 + S4 + S5 + sim] |
| heal (allies) | 600 / 1200 | area CustomValue 50 (= 50 % of damage) | yes | [confirmed: S1 + S5 + sim] |
| radius / range | 3.33 tiles around Doug | Radius 1000 = 3.33 tiles; CastingRange 10 = 3.33 | yes | [confirmed: S4 + S5 + sim] |
| reload | 1.5 s | RechargeTime 1500 | yes | [confirmed: S4 + S5 + sim] |
| ammo | 3 | MaxCharge 3 | yes | [confirmed: S4 + sim] |
| windup | not stated | Cooldown 250, ActiveTime 150, area TimeMs 300 | ? | [unconfirmed: tried S1, S2, S5] [v68 table: table only, skills ReviverWeapon Cooldown = 250; ActiveTime 150; ReviverDamageArea TimeMs 300] |
| hits to charge super | 5 enemy hits from empty (Oct 2026 copy) | UltiChargeMul 70 | ? | [community: S5] [v68 table: not in tables; Hits-to-charge is a formula result; UltiChargeMul 70 matches notes.] |

**How it works**
- Not aimed: an instant ring centred on Doug (radius 3.33 tiles) that hits every enemy and every teammate inside it
  [confirmed: S5 + sim card area on self, CastingRange = Radius]. Sim: HealAndDamage area from the shipped client code.
- Enemies take the full damage, teammates are healed half of it; no falloff by distance [confirmed: S1 + S5 + sim
  CustomValue 50]. Sim: same (area Type HealAndDamage).
- Can be used while moving (CanMoveAtSameTime) [single-source (wiki-only): sim card; no live source checked it].
- Walls: whether the ring hits through walls is not stated [unconfirmed: tried S1, S2, S5]. Sim: area effect, presumably
  ignores walls like other self areas (sim: unknown).
- Trait (June 2025 rework): healing teammates also charges his super [confirmed: S6 official]. Sim: unknown (no host
  code found; libg may count heal for charge).
- Self Service star power: the attack also heals Doug (card 20 %) [confirmed: S1 + desc_audit Reviver_unique_2 20];
  sim: not handed out (notes/issue47.md: heal_self_scaled has no host hook).
- Gadgets Double Sausage / Extra Mustard: next attack only heals x2 / only damages x2 [confirmed: S1 + desc_audit];
  sim: has them (gadget.c "Doug x2"; notes/history/issue46.md measured double-damage area 7200).

## 3. Super: Second Serving
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| range | 9.33 tiles ("very long") | CastingRange 28 = 9.33 tiles | yes | [confirmed: S4 + S5 + sim] |
| projectile speed | not stated | 4500 u/s = 15 tiles/s | ? | [unconfirmed: tried S1, S4, S5] [v68 table: table only, projectiles_logic ReviverUltiProjectile Speed = 4500 (15 tiles/s)] |
| width | not stated | Radius 200 | ? | [unconfirmed: tried S4, S5] [v68 table: table only, projectiles_logic ReviverUltiProjectile Radius = 200] |
| passes walls | yes | PassesEnvironment true | yes | [confirmed: S5 + sim] |
| homing | "extreme homing towards teammates" | TravelType 4, SteerStrength 7, HomeDistance 4, SteerLifeTime 11 | partly (target side differs, see 5) | [confirmed: S6 official + sim] |
| buff (mark) window | 5 s | UniqueProperty 14, CustomUniquePropertyValue 40 (meaning unknown) | ? | [community: S5] [v68 table: not in tables; No 5 s/100-tick field in Reviver rows; 40 meaning unknown (2 s if ticks).] |
| revive health | 100 % | card Reviver_ulti Value 100 | yes | [confirmed: S1 + S4 + sim card value] |
| revive delay | "short delay" | not on card | ? | [unconfirmed: tried S1, S2, S4, S5] [v68 table: not in tables; Searched Reviver skills, projectiles, cards, traits: no revive-delay field.] |
| damage | none | none | yes | [confirmed: S1 + sim] |

**How it works**
- Aimed homing hot dog that flies over walls and lands on a teammate; tapping it on himself buffs Doug [confirmed: S1 +
  S5 + S6]. Sim: the projectile flies (super_audit "works"), but the host's steer code turns it toward the nearest
  ENEMY within HomeDistance x 100 u (engine/patches/hyper_supers_fix.patch), not a teammate: wrong side.
- The buffed brawler, if defeated within the window (5 s per S5), comes back at 100 % health after a short delay
  [confirmed: S1 + S2 + S4]. Sim: unknown, no host code found for the revive (grep "reviv" in loader/patches: none);
  if libg does not run UniqueProperty 14, a Doug in showdown gets no second life.
- Fast Food star power: a successful revive heals Doug to full (rework June 2025) [confirmed: S6 + S4 + desc_audit
  Reviver_unique 100 %]; sim: not handed out (issue47.md).
- Hypercharge Free Toppings: Snack Attack is mirrored around the buffed ally [confirmed: S1 + S4 + S5]. Sim: the
  hypercharged projectile homes and heals (notes/history/hyper_supers.md "Doug's (heal, works)"), the mirrored attack is not
  modelled ("Doug: needs ally; no data", .task-notes hyper wave notes).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| heal-damage ring | 1200 dmg to enemies, 600 heal to mates within 3.33 tiles | area (self-centred) | enemy within 3.3 tiles, or mate within 3.3 tiles below 80 % hp | has it (shipped area) | own rule (point-blank area; not Shelly's aimed cone) |
| second life | buffed brawler revives at 100 % if killed in ~5 s | aimed shot (homing, over walls) | self or mate below 40 % hp in a fight, or before diving; showdown: on self when an enemy is within 4 tiles | unknown (no revive code found) | own rule |
| heal charges super | healing mates fills his super | passive | stay within 3.3 tiles of hurt mates | unknown | own rule |
| double heal / double damage | next ring heals x2 only / damages x2 only | stacking (next attack) | double heal: 2+ mates under 50 % within 3.3 tiles; double damage: enemy under 2400 hp within 3.3 tiles | has it | own rule |

Rule sketches
- snack_ring: enemy <= 3.3 tiles or (mate <= 3.3 tiles and mate hp < 80 %) -> attack ("Snack Attack ring hits / heals").
- second_life: super ready and (self hp < 40 % and enemy <= 5 tiles, or mate <= 9.3 tiles and mate hp < 40 % in a
  fight) -> super on that brawler ("revive insurance").
- stay_close: mate hurt and > 3.3 tiles away, no enemy <= 3 tiles -> move toward mate ("heal charges super").
- double_snack: gadget ready and (2+ hurt mates <= 3.3 tiles -> heal gadget; enemy hp < 2400 <= 3.3 tiles -> damage gadget).

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| super homing target | steers toward nearest enemy | homes toward teammates | S6, hyper_supers_fix.patch | med | host bug (generic steer code) |
| revive on death | no host code found | revive at 100 % after a short delay | S1, S4, grep | high if absent (needs a measurement) | unknown |
| hyper mirrored ring | not modelled | ring mirrored around buffed ally | S1, S5, hyper notes | low | host: no data |
| Self Service / Fast Food | not handed out | live | S1, issue47.md | low | host: no hook |
| Brawl Arena scaling | n/a | June/Nov 2026 Arena-only changes | S7, S8 | low | other mode, ignore |

## 6. Planner note
- super_role: utility (revive insurance on self or a mate) + heal_team via the main attack. Why: the super deals no
  damage and only matters when its target is about to die; the ring is a close heal_team / brawl tool.

## 7. Gaps
- Whether the sim revives a buffed brawler at all (UniqueProperty 14): measure by killing a buffed Doug in a scene.
- The mark window (5 s, one source) vs CustomUniquePropertyValue 40, and the revive delay.
- Whether the ring hits through walls; whether heals charge his super in the sim.
- Hits to charge super (5 per one source) vs UltiChargeMul 70.

## 8. Sources
1. https://www.noff.gg/brawl-stars/brawler/doug - noff.gg (stored copy, 19 Oct 2026): 5200 HP, 1200 dmg, 600 heal, kit texts, hyper.
2. https://gamewith.net/brawl-stars/48073 - gamewith (8 Jun 2025): Mythic, 5000 HP (old), fast, very long super range.
3. https://www.exitlag.com/blog/doug-brawl-stars-guide/ - exitlag (Mar 2025): wrong names and kit; not used.
4. https://metaforge.app/brawlstars/brawlers/doug - metaforge (stored copy): 5200 / 10400 HP, 3.33 tiles, 1.5 s, 3 ammo, super 9.33 tiles.
5. https://www.theclick.gg/?p=77978 - theclick (5 Dec 2026): ring radius 3.33, heal 1200 lvl 11, 5 s window, passes walls, 5 hits to charge.
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-june-2025/ - official (June 2025): rework (trait, homing, Fast Food).
7. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026 - official: Arena-only health scaling 450 -> 550.
8. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ - official (Nov 2026): Arena-only damage scaling.
9. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ and .../release-notes-april-2026/ - official: no Doug balance lines.
10. Repo: sim_cards/Reviver.md, notes/desc_audit.md, notes/history/issue46.md, notes/issue47.md, notes/history/hyper_supers.md,
    engine/patches/hyper_supers_fix.patch, engine/native/loader/gadget.c, .task-notes hyper wave notes.

SUMMARY | Doug | Reviver | values confirmed=13 unconfirmed=7 | behaviours confirmed=9 single-source=1 no-source=1 | custom rules=4 (sim has=2 wrong=0 missing=0 unknown=2) | mismatches high=1 med=1 low=3 | top: hot dog homes on enemies in sim; revive not found in host
