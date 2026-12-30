# Bea (codename BeeSniper), batch 21

## 1. Identity
- Live name Bea (TID_BEE_SNIPER), codename BeeSniper, class marksman (since 28/02/23) [confirmed: S1 + table
  ClassArchetype]; rarity not on the stored copy [unconfirmed: tried S1].
- HP: sim Hitpoints 2800 lvl 1 (5600 lvl 11); fandom copy 2500 (25/03/24) [unconfirmed: tried S1-S6; a later raise to [v68 table: different, characters BeeSniper Hitpoints = 2800 (5600 lvl 11); 2500 is a 25/03/24 fandom copy, likely stale before a raise]
  2800 is in no source I could open, the copy is stale].
- Move speed: sim Speed 720 = 2.4 tiles/s ("normal") [unconfirmed: tried S1]. [v68 table: table only, characters BeeSniper Speed = 720 (2.4 tiles/s)]
- Playstyle: one-ammo sniper: land a shot to supercharge the next one (2.75x), keep 8-10 tiles away, and slow divers
  with the bee swarm.

## 2. Main attack: Big Sting
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | "moderately low" | Damage 800 lvl 1 (1600 lvl 11) | ? | [unconfirmed: tried S1] [v68 table: table only, skills BeeSniperWeapon Damage = 800 (1600 lvl 11)] |
| supercharged damage | 2000 (15/05/23, pre power-scaling change), "+150 %" | DamageModifier 275 -> 2200 lvl 1 (4400 lvl 11) | conflict (2.5x vs 2.75x) | [wiki-only: S1, stale] [v68 table: different, skills BeeSniperWeapon DamageModifier = 275 (2200 lvl 1); live 2.5x is a 15/05/23 copy, stale; table gives 2.75x] |
| range | "long" | CastingRange 30 = 10 tiles | ? | [unconfirmed: tried S1] [v68 table: table only, skills BeeSniperWeapon CastingRange = 30 (10 tiles)] |
| reload | one ammo, fast reload, long cooldown | RechargeTime 900, MaxCharge 1, Cooldown 50 | yes (1 bar) | [confirmed: S1 text + table] |
| projectile speed | +5 % (07/04/20), no number | 3255 u/s = 10.9 tiles/s (both rows) | ? | [unconfirmed: tried S1] [v68 table: table only, projectiles_logic BeeSniperProjectile Speed = 3255 (10.85 tiles/s)] |
| width | not stated | Radius 150 (half tile) | ? | [unconfirmed: tried S1] [v68 table: table only, projectiles_logic BeeSniperProjectile Radius = 150 (0.5 tiles)] |
| projectiles per shot | 1 | NumBulletsInOneAttack 1 | yes | [confirmed: S1 + table] |
| charged shots stored | 1 | ChargedShotCount 1 | yes | [confirmed: S1 + table] |
| hits to charge super | 4 (06/06/23) | UltiChargeMul 130 | ? | [wiki-only: S1] [v68 table: not in tables; hits-to-super is a formula result; UltiChargeMul 130 matches notes] |

**How it works**
- One straight, fast, single-target bee shot to 10 tiles; walls block it [single-source (wiki-only): S1 text; tiles from table].
  Sim: shipped projectile; BUT obs_v5.brawler_stats reads `Projectiles` as one name, finds no row for
  "BeeSniperProjectile;BeeSniperChargedProjectile" and marks Bea melee = 1 with projectile speed 0 (sim card facts
  melee true) [confirmed: repo obs_v5.py 567-574 + card]. The attack is ranged: an observation mismatch.
- A hit on a brawler loads the next shot (yellow bar): the next shot uses BeeSniperChargedProjectile and deals 2.75x
  [single-source (wiki-only): S1 for the rule; 2.75x from table only]. Sim: shipped code (UniqueProperty 27 on the charged row);
  measured damage not found in the notes (sim: unknown).
- A miss with the charged shot wastes it; dying while charged loses it; two charged hits in a row are impossible
  [single-source (wiki-only): S1]. Sim: unknown.
- Insta Beaload (re-charge once after a charged miss) and Honeycomb (30 % shield while charged) star powers
  [single-source (wiki-only): S1; table card 30]. Sim: missing (notes/issue47.md BeeSniper_unique / _unique_2).
- Rattled Hive gadget: 4 spiralling bees, 400-1200 each growing with distance, over walls [confirmed: S1 + desc_values
  4 bees / 1200 + table BeeSniperCirclingProjectile DamagePercentStart 35 -> 100]. Sim: masked (bees spawn at the map
  origin, gadget.c / history/issue63.md).
- Honey Molasses gadget: hive with a 4-tile slow puddle (-350 u/s) [confirmed: S1 + table Radius 1200, issue46_b34
  measured 373 u/s]. Sim: has it.

## 3. Super: Iron Hive
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| bees | 7 | NumBulletsInOneAttack 7 | yes | [confirmed: S1 + table] |
| damage per bee | 130 lvl 1 since 16 Sep 2026 (was 100) | Damage 100 | no | [confirmed: S2 official, "from" = table] |
| range | not stated | CastingRange 27 = 9 tiles | ? | [unconfirmed: tried S1] [v68 table: table only, skills BeeSniperUlti CastingRange = 27 (9 tiles)] |
| spread | bees fan out after 2.67 tiles | Spread 30, TravelType 3 | yes (shape) | [wiki-only: S1; spread unit unclear] [v68 table: not in tables; no 800 u / 2.67 tile fan distance column found; Spread 30, TravelType 3 match notes] |
| slow | 3 s | BeeSniperUltiProjectileSlow -350 u/s, 60 ticks = 3 s | yes (time) | [confirmed: S1 + table] |
| projectile speed / width | not stated | 2500 u/s, Radius 150 | ? | [unconfirmed: tried S1] [v68 table: table only, projectiles_logic BeeSniperUltiProjectile Speed / Radius = 2500 (8.33 tiles/s); 150] |
| hypercharge split | not on S1 | BeaOverchargedUltiProjectile ChainBullets 2, ChainSpread 20 (7 -> 7 + 14) | ? | [unconfirmed: tried S1; table + c1 notes] [v68 table: table only, projectiles_logic BeaOverchargedUltiProjectile ChainBullets / ChainSpread = 2; 20] |

**How it works**
- Seven drone-bees fly out together, then spread into a wide fan after 2.67 tiles, so the cone widens with range
  [single-source (wiki-only): S1; table TravelType 3]. Sim: history/issue19.md (open) saw the bees spawn ~200 u in front of Bea, not move and
  vanish after ~6 ticks in one live probe; super_audit later classes the super as working (sim: has it wrong? unverified).
- Each bee that hits deals small damage and slows by 350 u/s for 3 s; one enemy can take several bees
  [confirmed: S1 + table]. Sim: slow status added through the projectile hit's status add (history/issue19.md).
- Walls block the bees (no PassesEnvironment on the row) [single-source: table only, tried S1]. Sim: shipped code.
- Hypercharge: each bee splits into 2 more at max distance and on contact (ExecuteChainSpecialCase 2) [single-source (wiki-only):
  repo notes only]. Sim: has it (spawnfix.c reason-3 chain; hyper damage 1470 after the re-hit fix, .task-notes).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| supercharged shot | next shot 2.75x after a hit | stacking (hit -> charge) | charged and an enemy 6-10 tiles in the open: take only sure shots; uncharged: poke freely | unknown (not measured) | own rule |
| keep range | one ammo, low HP | aimed shot | keep 7-10 tiles; never trade under 5 tiles | has it (range 10 tiles in table) | same as snipe_band (Piper: keep 7-10 tiles) |
| slowing bee fan | 7 bees, -350 u/s 3 s | aimed shot (cone) | enemy diving within 5 tiles -> slow it and back off; or 2+ enemies grouped 4-9 tiles | has it (status), bee travel unverified | own rule (close to super_escape) |
| Honeycomb shield while charged | 30 % less damage | passive | always while charged | missing (issue47) | own rule |

Rule sketches
- charged_patience: Bea's shot charged and enemy > 7 tiles moving sideways -> wait for a still target or a closer one
  before firing ("don't waste the charged shot").
- bee_peel: super ready and an enemy within 5 tiles coming at Bea -> super at it, then move away ("slow the diver").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| obs: main attack read as melee, projectile speed 0 | melee 1, speed 0 | 10-tile ranged shot | repo obs_v5.py, sim card | med | host/obs bug (two names in Projectiles) |
| super damage per bee | 100 lvl 1 | 130 lvl 1 | S2 (16 Sep 2026) | med | patch after 68.278.1 |
| super bees may not travel | stood ~200 u out, gone in ~6 ticks (one probe) | fly 9 tiles and fan out | notes/history/issue19.md, S1 | med (unverified now) | host bug |
| Rattled Hive gadget | masked: bees at map origin | 4 bees around Bea | history/issue63.md | low (gadget) | host bug |
| Rattled Hive cooldown | 24 s | 20 s | S2 (16 Sep 2026) | low | patch after 68.278.1 |
| Insta Beaload / Honeycomb | not applied | applied when equipped | issue47.md | low (off by default) | host: no hook |

## 6. Planner note
- super_role: utility (slow) and escape: the bee fan slows divers for 3 s so she can back off; weak damage, not a finisher.

## 7. Gaps
- Live damage numbers (800 / 2200 lvl 1) and the 2.75x vs wiki 2.5x supercharge factor.
- Whether the super bees now travel the full 9 tiles in the sim (re-run the issue19 probe), and charged-shot damage in sim.
- HP 2500 -> 2800 raise: no source found for when.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Bea - fandom (stored copy; history ends 11/06/24): attack, super, gadgets, star powers, history.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official, 1 Sep 2026:
   Super damage 100 -> 130, Rattle Hive cooldown 24 s -> 20 s.
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official, 3 Aug 2026: no Bea lines.
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 - official, 31 Mar 2026: no Bea lines.
5. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026: no Bea lines.
6. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ - official, 12 May 2026: skin / rotation only.
7. FAILED (body "Loading..."): october-2025, june-2025, september-2025 notes.
8. Game tables /home/user/bsrl-game/assets/csv_logic and the sim card; repo obs_v5.py, notes/history/issue19.md, history/issue63.md,
   history/issue46_b34.md, issue47.md, desc_values.md; .task-notes/hyper-wave4/c1.md and cmsg_...RUT3z4 working-notes.

SUMMARY | Bea | BeeSniper | values confirmed=7 unconfirmed=13 | behaviours confirmed=4 single-source=6 no-source=0 | custom rules=4 (sim has=2 wrong=0 missing=1 unknown=1) | mismatches high=0 med=3 low=3 | top: obs marks Bea melee with projectile speed 0; super 100 -> 130
