# Gus (codename SoulCollector), batch 15

## 1. Identity
- Live name Gus, codename SoulCollector, class support, rarity Super Rare [wiki-only: S3].
- HP: live 3300 lvl 1 / 6600 lvl 11 vs sim Hitpoints 3300 [confirmed: S4 + S5 + sim]. 2022-2025 copies say 3200 (S3, S6).
- Move speed: live "Normal" [confirmed: S3 + S4]; sim Speed 720 = 2.4 tiles/s [unconfirmed number: tried S3, S4, S5]. [v68 table: table only, characters SoulCollector Speed = 720 (2.4 tiles/s)]
- Playstyle: long-range poke; hits fill a spirit meter and drop healing spirits for the team; the super shields a
  teammate (or Gus) through walls and knocks nearby enemies back.

## 2. Main attack: Loony Balloons
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1080 / 2160 | Damage 1080 | yes | [confirmed: S4 + S5 + sim] (1120 in 2025 copies S3) |
| range | 9.33 tiles | CastingRange 28 = 9.33 | yes | [confirmed: S4 + S5 + sim] |
| reload | 1.5 s | RechargeTime 1500 | yes | [confirmed: S4 + S5 + sim] |
| ammo | 3 | MaxCharge 3 | yes | [confirmed: S4 + sim] |
| projectiles per shot | 1 | NumBulletsInOneAttack 1 | yes | [confirmed: S5 + sim] |
| projectile speed | not stated | 4000 u/s = 13.3 tiles/s | ? | [unconfirmed: tried S3, S4, S5] [v68 table: table only, projectiles_logic SoulCollectorProjectile Speed = 4000 (13.3 tiles/s)] |
| width | not stated | Radius 150 | ? | [unconfirmed: tried S3, S5] [v68 table: table only, projectiles_logic SoulCollectorProjectile Radius = 150] |
| spirit heal | 800 / 1600 | SoulCollectorSoul Value 800 | yes | [confirmed: S5 + sim] |
| hits per spirit | 3 hits fill the meter (2022) | not on card (SpawnItemTriggerType 3) | ? | [wiki-only: S7] [v68 table: confirmed, characters SoulCollector UniquePropertyValue1 = 3] |
| max spirits on map | 3 (Nov 2026; 10 before) | MaxSpawns 10 | no (post-build) | [confirmed: S8 official + sim] |
| hits to charge super | 5 hits from empty (Nov 2026 copy) | UltiChargeMul 94 | ? | [community: S5] [v68 table: not in tables; hit count is a charge-formula result, not a field; UltiChargeMul 94 matches notes; Nov 2026 -8% is post-v68] |

**How it works**
- Single straight balloon, long range, no pierce, no falloff [confirmed: S4 + S5 + sim card]. Sim: plain projectile.
- Hits on enemy brawlers fill the spirit meter; when full, the next hit drops a spirit near the target [confirmed:
  S5 + S7 + sim SpawnItem on the projectile]. Sim: partial (attack audit "Gus item" partial, .task-notes main notes).
- A spirit is picked up by walking over it and heals Gus or a teammate (capped by missing health) [confirmed: S4 + S5 +
  sim CanBePickedUp]. Sim: item from shipped code; heal pickup not separately measured (sim: unknown).
- Walls block the balloon [unconfirmed: tried S3, S4, S5]. Sim: no PassesEnvironment on the weapon projectile.
- Health Bonanza star power: spirit healing +100 % (Sep 2026: 75 %, Nov 2026: 50 %) [confirmed: S4 + S9 + S8];
  sim: not handed out (issue47.md item_healing_increased).
- Kooky Popper gadget: explodes uncollected spirits, 2160 dmg lvl 11 [confirmed: S5 + desc_audit 2160]; sim: gadget
  row present (desc_audit); Soul Switcher not modelled (gadget.c: spirit storage not found).

## 3. Super: Spooky Boy
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| shield | 2600 / 5200 | ConsumableShield 2600 | yes | [confirmed: S3 + S5 + sim] |
| shield life | decays 10 % every 0.5 s (2022) | ConsumableShieldTicks 200 = 10 s | ? | [wiki-only: S7] [v68 table: different, projectiles_logic SoulCollectorUltiProjectile ConsumableShieldTicks = 200 (10 s); 2022 rate implies ~5 s linear decay vs 200 ticks; decay curve may differ, old copy] |
| range | 9.33 tiles ("very long") | CastingRange 28 = 9.33 | yes | [confirmed: S3 + S4 + sim] |
| projectile speed | not stated | 3600 u/s = 12 tiles/s | ? | [unconfirmed: tried S3, S4, S5] [v68 table: table only, projectiles_logic SoulCollectorUltiProjectile Speed = 3600 (12 tiles/s)] |
| width | not stated | Radius 200 | ? | [unconfirmed: tried S4, S5] [v68 table: table only, projectiles_logic SoulCollectorUltiProjectile Radius = 200] |
| passes walls | yes | PassesEnvironment true | yes | [confirmed: S5 + sim] |
| pushback | pushes nearby enemies back, no number | CustomObject SoulCollectorPushback | ? | [confirmed effect: S3 + S4; size unconfirmed] |
| super charge rate | -8 % (Nov 2026) | UltiChargeMul 94 | no (post-build) | [confirmed: S8 official] |

**How it works**
- Aimed projectile that flies over walls and gives the teammate it hits a decaying shield; a tap shields Gus himself
  [confirmed: S5 + S7]. Sim: projectile + ConsumableShield from shipped code (super audit "works").
- On landing it pushes nearby enemies away [confirmed: S3 + S4]. Sim: pushback object on the card; push size not
  measured (sim: unknown).
- The shield does not heal missing health; it absorbs damage and decays [confirmed: S5 + S7].
- Spirit Animal star power: the shielded brawler deals +25 % damage for 5 s [confirmed: S3 + S4 + S9]; sim: not handed
  out (issue47.md ulti_damage_buff).
- Hypercharge Spooky Pop: on impact drops spirits in all directions that damage enemies and heal teammates [confirmed:
  S4 + S5]; sim: re-implemented in hyper.c (10 spirits, GusOverchargedDmgProjectile 900, measured 1890 dmg on one
  enemy; .task-notes hyper-wave4 c3) with a guessed hit radius SPIRIT_HIT_R 270 [?].
- Homing: the host lists "Gus's super" among steering projectiles that turn toward enemies (hyper_supers_fix.patch);
  the normal super card shows no TravelType, so this probably applies to the hypercharged projectile only [unconfirmed live homing: tried S3, S4, S5] (sim: unknown).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| spirit drop and pickup | hits make healing spirits (800 lvl 1) | stacking (meter) + item | keep poking at 7-9 tiles; walk a hurt mate or self (< 70 % hp) over a spirit | has it partly (audit "partial") | own rule |
| wall-passing shield | 2600 decaying shield on a mate or self | aimed shot (over walls) | mate under fire (hp < 60 %, enemy <= 6 tiles of mate) or self when an enemy is within 4 tiles | has it | shield (same as other shield supers only if self-cast; own rule for mates) |
| landing knockback | pushes enemies off the target | area at landing | an assassin within 2 tiles of the mate or Gus | unknown (size not measured) | own rule |
| long poke | 1080 at 9.33 tiles | aimed shot | enemy 7-9.3 tiles | has it | snipe_band (band 7-9.3 tiles) |

Rule sketches
- spirit_collect: spirit within 3 tiles and (self hp < 70 % or a mate < 70 % nearer the spirit) -> move to / lead mate to
  spirit ("spirit heal").
- spooky_save: super ready and mate <= 9.3 tiles with hp < 60 % and enemy <= 6 tiles of that mate -> super on mate
  ("shield + knockback the diver").
- spooky_self: super ready, self hp < 50 %, enemy <= 4 tiles -> super on self ("shield and push off").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| max spirits on map | MaxSpawns 10 | 3 | S8 (Nov 2026) | med | patch after 68.278.1 |
| super charge rate | UltiChargeMul 94 | -8 % | S8 (Nov 2026) | low | patch after 68.278.1 |
| spirit item | audit "partial" | spirits drop and heal | .task-notes main notes, S5 | med | unknown (needs a measurement) |
| Health Bonanza / Spirit Animal | not handed out | live (with Sep/Nov 2026 changes) | issue47.md, S8, S9 | low | host: no hook |
| hyper spirit hit radius | 270 u [?] | not stated | hyper_desc_match.patch | low | superfix guess |

## 6. Planner note
- super_role: shield (on a mate or self) + utility (knockback). Why: the super deals no damage; its value is saving a
  mate through walls and pushing the diver off.

## 7. Gaps
- Hits to fill the spirit meter (3 in a 2022 copy) and how the sim counts them; why the attack audit marks the item partial.
- Shield decay rate vs ConsumableShieldTicks 200; pushback distance; whether the normal super homes.
- Spirit lifetime on the ground.

## 8. Sources
1. https://www.noff.gg/brawl-stars/brawler/gus - noff.gg (stored copy): kit texts only, no stats.
2. https://www.exitlag.com/blog/gus-brawl-stars-abilities-tips-best-maps/ - exitlag (no date): qualitative only.
3. https://gamewith.net/brawl-stars/48118 - gamewith (8 Jun 2025): Super Rare, 3200 HP, 1120 dmg (old), shield 2600, normal speed.
4. https://metaforge.app/brawlstars/brawlers/gus - metaforge (stored copy): 3300 / 6600 HP, 1080 / 2160, 9.33 tiles, 1.5 s, 3 ammo, kit texts.
5. https://www.theclick.gg/?p=76578 - theclick (7 Dec 2026): 6600 HP, 2160 dmg, spirit heal 1600, max 3 spirits, shield 5200, passes walls, 5 hits.
6. https://mobilematters.gg/brawl-stars/brawl-stars-gus-guide-super-gadgets-star-powers-stats - mobilematters (23 Sep 2022): old HP / dmg table.
7. Same as 6: 3 hits fill the meter, shield decays 10 % per 0.5 s, self-cast by tap (2022).
8. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ - official (Nov 2026): spirits 10 -> 3, charge -8 %, SP / gadget nerfs.
9. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ - official (Sep 2026): Buffies, Health Bonanza 100 -> 75 %.
10. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-june-2025/ - official (June 2025): hyper charge rate 40 -> 35.
11. Repo: sim_cards/SoulCollector.md, notes/desc_audit.md, notes/issue47.md, engine/patches/hyper_desc_match.patch,
    engine/patches/hyper_supers_fix.patch, engine/native/loader/gadget.c, .task-notes hyper-wave4 c2/c3.

SUMMARY | Gus | SoulCollector | values confirmed=14 unconfirmed=9 | behaviours confirmed=10 single-source=0 no-source=2 | custom rules=4 (sim has=3 wrong=0 missing=0 unknown=1) | mismatches high=0 med=2 low=3 | top: sim allows 10 spirits on map, live cut to 3 (Nov 2026)
