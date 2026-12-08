# Grom (codename CrossBomber), batch 24

Build dating: the table holds Grom's April 2026 attack nerf (1140 -> 1040) and the June 2026 changes of Sprout / Lawrie /
Gris-Gris, but not Juju's 16 Sep 2026 HP buff (seemeta balance list), so build 68.278.1 sits between June and mid-Sep 2026.
Web search budget ran out at the start of this batch: only direct fetches of fandom (stored copy) and seemeta were possible.

## 1. Identity
- Live name Grom, codename CrossBomber, class Artillery (sim card), rarity Epic [wiki-only: fandom (stored copy)].
- HP: sim 3000 lvl 1; live "moderately low", no number [unconfirmed: tried fandom (no number), brawlify (client_error), seemeta (no Grom card)]. [v68 table: table only, characters CrossBomber Hitpoints = 3000 (6000 lvl 11)]
- Move speed: sim 720 [unconfirmed: tried fandom, seemeta]; +15 % with Foot Patrol while super is charged [confirmed: fandom 15 % = card value 15]. [v68 table: table only, characters CrossBomber Speed = 720 (2.4 tiles/s)]
- Playstyle: long-range thrower; the lobbed walkie-talkie bursts into a fixed "+" of piercing shrapnel, the super into a
  bigger + that knocks back and breaks walls.

## 2. Main attack: Bud Go Boom!
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1040 / 2080 (1140 -> 1040, Apr 2026) | Damage 1040 | yes | [confirmed] seemeta balance list = table |
| range | not given | CastingRange 23 = 7.67 tiles | ? | [unconfirmed: tried fandom, seemeta, brawlify] [v68 table: table only, skills CrossBomberWeapon CastingRange = 23 (7.67 tiles)] |
| reload | not given | RechargeTime 2000 | ? | [unconfirmed: tried fandom, seemeta, brawlify] [v68 table: table only, skills CrossBomberWeapon RechargeTime = 2000] |
| ammo | not given | MaxCharge 3 | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, skills CrossBomberWeapon MaxCharge = 3] |
| projectiles per shot | 1 bomb -> 4 shrapnel in a + | 1 projectile (split via area, not on card) | yes | [wiki-only] fandom; sim split = spawnfix BulletExplosion [v68 table: confirmed, area_effects_logic CrossBomberClusterExplosion CustomValue = 4] |
| spread | 0 | Spread 0 | yes | [confirmed] single throw, fandom + table |
| projectile speed | same flight time at any distance (since 01/03/22) | Speed 840, ConstantFlyTime=true | yes | [confirmed] fandom history = table flag |
| width / radius | not given | Radius 0 (area not on card) | ? | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic CrossBomberProjectile Radius = 0] |
| hits to charge super | 6 hits (since 25/01/22) | UltiChargeMul 82 | ? | [wiki-only] fandom (stored copy, history ends 2022) [v68 table: not in tables; Hits-to-charge is a formula result (2022 copy); UltiChargeMul 82 matches quote.] |

**How it works**
- Lobbed over walls (Indirect), lands after a constant flight time [confirmed: fandom + table Indirect / ConstantFlyTime]; sim: same (libg projectile).
- On landing it bursts into 4 piercing shrapnel in a + aligned to the map axes (does not rotate with aim) [single-source (wiki-only): fandom]; sim: spawnfix.c re-implements BulletExplosion, ring starts at the flight angle plus BulletAngleOffset, so the + may rotate with aim (sim: unknown, needs a measurement).
- An enemy can be hit by only one shrapnel piece [single-source (wiki-only): fandom]; sim: unknown.
- X-Factor star power: shrapnel up to +35 % damage at max distance [confirmed: seemeta Apr 2026 30 -> 35 % = card 35]; sim: missing (issue47 grow_damage_shrapnel not implemented).
- Fired while moving; 300 ms between queued shots [single-source (wiki-only): table only]; sim: same.
- Radio Check gadget: next attack throws 3 bombs in quick succession [confirmed: fandom + desc_audit card]; sim: missing (gadget.c "Grom's burst not in libg", not done).
- Watchtower gadget: tower that reveals bushes in a large radius, decays over time [confirmed: fandom + card Radius 3000 Vision]; sim: has it (gadget_summon_vision, issue46_b34 check).

## 3. Super: Grom Bomb
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | "huge", no number | Damage 1600 | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, skills CrossBomberUlti Damage = 1600 (3200 lvl 11)] |
| super range | 5.67 tiles (cut from 8.33 on 01/03/22) | CastingRange 25 = 8.33 tiles | no? | [wiki-only] fandom (stored copy, 2022) [v68 table: different, skills CrossBomberUlti CastingRange = 25 (8.33 tiles); 2022 stored copy; ulti shrapnel BulletExplosionBulletDistance 17 = 5.67 tiles, maybe the source's figure.] |
| pieces | 4 in a + | 1 projectile + area split | yes | [wiki-only] fandom [v68 table: confirmed, area_effects_logic CrossBomberUltiClusterExplosion CustomValue = 4] |
| projectile speed | constant flight time | Speed 800 (no ConstantFlyTime flag) | ? | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic CrossBomberUltiProjectile Speed = 800; notes' sim value was wrong; Notes say no ConstantFlyTime flag; table has ConstantFlyTime=true (Indirect, Gravity 75).] |
| knockback | yes | not on card | ? | [wiki-only] fandom |

**How it works**
- Lobbed over walls, bursts into a larger + of piercing shrapnel [single-source (wiki-only): fandom]; sim: same path (spawnfix BulletExplosion).
- Knocks enemies back [single-source (wiki-only): fandom]; sim: unknown (push lives in the area row, not on the card).
- Destroys walls; shrapnel cannot pass walls it broke [single-source (wiki-only): fandom]; sim: has it for the hypercharged X burst (hyper-notes: "Grom X burst breaks diagonal walls"), normal super: unknown.
- Foot Patrol: +15 % speed while the super is full, lost on use [confirmed: fandom + card]; sim: missing (issue47 speed_ulti).
- Hypercharge adds a second X-shaped burst (BulletAngleOffset 45) [single-source (wiki-only): spawnfix.c comment, no live text found]; sim: has it.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| + shrapnel split | landing bomb sends 4 piercing pieces along the axes | aimed shot (lobbed) | enemy behind a wall within 7.67 tiles, or 2+ enemies on one row / column of the landing spot | has it (spawnfix BulletExplosion; axis alignment unknown) | own rule |
| X-Factor | shrapnel +35 % at max distance | passive | aim so the enemy is at the tip of a shrapnel arm | missing (issue47) | own rule |
| wall-breaking super | big + burst breaks walls and knocks back | aimed shot (lobbed) | enemy camping behind a wall within 8.33 tiles; open a lane for the team | has it partly (hyper X burst; normal unknown) | own rule |
| Foot Patrol | +15 % speed while super full | passive | super charged: reposition / chase | missing (issue47) | own rule |
| Radio Check | 3 bombs at once | aimed shot (gadget) | enemy low hp in range, burst kill | missing (gadget.c) | own rule |

Rule sketches:
- cross_line: enemy within 7.67 tiles and (behind wall or on the same row/column as another enemy) -> lob to put both on a shrapnel arm ("cross splash hits behind cover").
- wall_crack: super ready and enemy within 8.33 tiles with a wall between -> super on the wall next to the enemy ("break cover, knock back").
- (X-Factor, Foot Patrol, Radio Check: no rule until the sim has them.)

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| super range | 8.33 tiles | 5.67 tiles (2022; no later change found) | fandom (stored copy) | med | unknown (CastingRange vs lob reach, or a later buff the stored wiki lacks) |
| X-Factor | absent | +35 % at max distance | seemeta, fandom | med | host gap (issue47) |
| Foot Patrol | absent | +15 % speed | fandom, card | low | host gap (issue47) |
| Radio Check | absent | 3 bombs | fandom, card | low | host gap (gadget.c) |

## 6. Planner note
super_role: finisher (high damage over walls) + utility (wall break, knockback). Zone is a second use (deny a choke).

## 7. Gaps
- HP 3000, speed 720, range 7.67, reload 2.0 s, super damage 1600: no live number found (search budget spent).
- Super range 8.33 vs wiki 5.67: measure the max landing distance of the super in the sim.
- Measure whether the + stays on the map axes or turns with the aim; whether one enemy can take two shrapnel pieces.
- Normal super: does it break walls and push in the sim?

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Grom (fandom (stored copy), history to 27/04/22): attack / super text, 6 hits, super range 5.67, star powers, gadgets.
2. https://seemeta.com/en/brawl-stars/balance-changes (Dec 2026): Apr 2026 attack 1140 -> 1040, X-Factor 30 -> 35 %.
3. Repo: notes/desc_audit.md (cards), notes/issue47.md (star powers not implemented), engine/native/loader/spawnfix.c, gadget.c, gadget_self.c; /mnt/project-files/hyper-notes.md (X burst walls).
4. Failed: https://brawlify.com/brawlers/detail/Grom (client_error); seemeta brawler pages (no Grom card); WebSearch (budget used up).

SUMMARY | Grom | CrossBomber | values confirmed=3 unconfirmed=11 | behaviours confirmed=5 single-source=7 no-source=0 | custom rules=5 (sim has=2 wrong=0 missing=3 unknown=0) | mismatches high=0 med=2 low=2 | top: super range 8.33 tiles in sim vs 5.67 on the wiki
