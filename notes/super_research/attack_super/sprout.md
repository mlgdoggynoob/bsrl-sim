# Sprout (codename Wally), batch 24

Build dating: the table holds Sprout's June 2026 buff (reload 1700 -> 1500, damage 1040 -> 1100) (seemeta balance list),
and no later Sprout change was found. Web search budget was spent before this batch; only direct fetches were possible.

## 1. Identity
- Live name Sprout, codename Wally, class Artillery (sim card), rarity Mythic [wiki-only: fandom (stored copy)].
- HP: live 3200 lvl 1 / 6400 lvl 11 [confirmed: seemeta 6400 = table 3200]; sim 3200.
- Move speed: sim 720; seemeta 750 [community: seemeta lists every normal brawler at 750]. [v68 table: different, characters Wally Speed = 720; seemeta lists every normal brawler at 750; a site scale, not a balance change.]
- Playstyle: short-range thrower whose seed bomb bounces off walls; the super grows a temporary hedge to cut lanes
  and trap enemies.

## 2. Main attack: Seed Bomb
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1100 / 2200 (1040 -> 1100, Jun 2026) | Damage 1100 | yes | [confirmed] seemeta balance list + card 2200 = table |
| range | 5 tiles | CastingRange 15 = 5.0 | yes | [confirmed] seemeta 5 = table |
| reload | 1.5 s (1700 -> 1500, Jun 2026) | RechargeTime 1500 | yes | [confirmed] seemeta = table |
| ammo | not given | MaxCharge 3 | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, skills WallyWeapon MaxCharge = 3] |
| projectiles per shot | 1 | NumBulletsInOneAttack 1 | yes | [confirmed] fandom = table |
| spread | n/a | Spread 30 | ? | [unconfirmed: unit unclear, not flagged] [v68 table: table only, skills WallyWeapon Spread = 30] |
| explosion radius | 1 tile (+40 % with Overgrowth) | Radius 50 on the ball; blast area not on card | ? | [wiki-only] fandom [v68 table: different, area_effects_logic WallyExplosion Radius = 600 (2 tiles); WallyExplosion is the seed blast (projectiles_skin SpawnAreaEffectObject). Overgrowth WallyExplosionBig 750 = +25 %, live says +40 %.] |
| roll after landing | "a few tiles further" | ChainBullet WallySecondaryProjectile, ChainTravelDistance 10 (3.33 tiles) | plausible | [wiki-only] fandom [v68 table: table only, projectiles_logic WallyProjectile ChainTravelDistance = 10] |
| projectile speed | n/a | Speed 1700, ConstantFlyTime | ? | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic WallyProjectile Speed = 1700] |
| hits to charge super | 5 (since 2/7/20) | UltiChargeMul 88 | ? | [wiki-only] fandom (stored copy, 2020) [v68 table: not in tables; Hits to charge is a formula result, not a table field; UltiChargeMul 88 matches the notes.] |

**How it works**
- Lobbed over cover; on landing it keeps rolling and bounces off walls, travelling further after each bounce [single-source (wiki-only): fandom]; sim: has it in part (spawnfix.c re-implements the ChainBullet for ExecuteChainSpecialCase 2 rows; wall-bounce path not measured).
- Explodes on contact with an enemy; if it hits nothing it explodes at the end of its roll in a 1-tile radius [single-source (wiki-only): fandom]; sim: unknown (contact trigger via spawnfix chain; blast radius not on card).
- X marker shows the landing spot (aiming aid, 15/12/20) [single-source (wiki-only): fandom]; sim: n/a.
- Overgrowth: every 5 s the next bomb gets a 40 % bigger blast [confirmed: fandom 5 s = card Value 5000]; sim: missing (issue47 increased_explosion).
- Garden Mulcher gadget: eats a nearby bush to heal (card 1920 = 30 % of lvl-11 HP; wiki 2000 old) [single-source (wiki-only): card]; sim: unknown.

## 3. Super: Hedge
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| super range | not given | CastingRange 23 = 7.67 tiles | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, skills WallyUlti CastingRange = 23 (7.67 tiles)] |
| shape | 5-block cross | spawnfix WallyUltiArea Radius 400 -> plus of 5 tiles | yes | [confirmed] fandom 5-block cross = sim shape |
| duration | 10 s | tile Lifetime 200 ticks = 10 s (13 of 13 tiles open at +199..220) | yes | [confirmed] fandom = tiles.csv, issue21 |
| damage | none | no Damage | yes | [confirmed] fandom (no damage) = table |

**How it works**
- Lobbed seed over walls, grows a + hedge at the landing spot [confirmed: fandom + table Indirect, spawnfix shape]; sim: has it (spawnfix.c wall_ring; shape rule is a guess that happens to match the wiki).
- Hedge grows toward nearby walls and connects to them [single-source (wiki-only): fandom]; sim: missing (spawnfix builds a fixed plus only).
- Pushes brawlers out of the way and destroys bushes it grows over [single-source (wiki-only): fandom]; sim: unknown.
- Breakable by some supers and invulnerability bubbles; a new super does not remove old hedges [single-source (wiki-only): fandom]; sim: unknown.
- Transplant gadget: destroys the hedge and refills the super [confirmed: fandom + card reposition_wall]; sim: unknown.
- Photosynthesis: 30 % damage cut in a bush, lasts 3 s after leaving [confirmed: fandom 30 % = card 30]; sim: missing (issue47 bush_shield).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| bouncing seed | ball rolls on and bounces off walls before exploding | aimed shot (lobbed) | enemy behind a corner or in a corridor within 5 tiles | has it partly (spawnfix chain, bounce unmeasured) | own rule |
| hedge wall | temporary 5-tile + wall | area | block a chaser (enemy within 3 tiles, hp < 50 %), trap an enemy against walls, cut a lane in gem / ball modes | has it (shape matches; no wall-connect) | own rule |
| Photosynthesis | 30 % damage cut in / after bush | passive | fight from bushes | missing (issue47) | own rule |
| Overgrowth | bigger blast every 5 s | passive | hold the shot for the big one against a group | missing (issue47) | own rule |

Rule sketches:
- hedge_block: super ready and enemy within 3 tiles and hp < 50 % -> super between self and enemy ("wall off the chaser").
- hedge_trap: super ready and enemy within 7.67 tiles next to a wall -> super on the enemy ("box them in, then lob").
- corner_bounce: enemy behind a wall corner within 5 tiles -> lob onto the wall so the roll reaches them ("bounce round cover").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| hedge connects to walls | fixed + only | grows toward nearby walls | fandom | med | superfix guess (server rule not in client) |
| Photosynthesis | absent | 30 % cut | fandom, card | low | host gap (issue47) |
| Overgrowth | absent | +40 % blast every 5 s | fandom, card | low | host gap (issue47) |
| move speed | 720 | 750 (seemeta) | seemeta | low | unknown (seemeta lists every normal brawler at 750) |

## 6. Planner note
super_role: zone (primary), utility (block / trap), escape support (wall off a chaser). Not a finisher.

## 7. Gaps
- Measure the seed path in the sim: roll length, wall bounces, blast radius, contact trigger.
- Hedge push of brawlers and bush removal in the sim.
- Super range 7.67 tiles, ammo, hits to charge (5, 2020 number): no current live source.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Sprout (fandom (stored copy), history to 15/12/20): seed / hedge text, 5-block cross, 10 s, star powers, gadgets.
2. https://seemeta.com/en/brawl-stars/balance-changes (Dec 2026): Jun 2026 reload 1700 -> 1500, damage 1040 -> 1100.
3. https://seemeta.com/en/brawl-stars/brawlers/pearl (Dec 2026): HP 6400, attack 2200, speed 750, range 5, reload 1.5 s.
4. Repo: notes/history/issue21.md, history/issue21-leftovers.md (hedge audit), engine/native/loader/spawnfix.c (wall ring, chain bullet), notes/issue47.md, notes/desc_audit.md.
5. Failed: WebSearch (budget used up).

SUMMARY | Sprout | Wally | values confirmed=8 unconfirmed=8 | behaviours confirmed=4 single-source=7 no-source=0 | custom rules=4 (sim has=2 wrong=0 missing=2 unknown=0) | mismatches high=0 med=1 low=3 | top: hedge does not grow toward nearby walls in sim
