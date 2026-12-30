# Tick (codename ClusterBombDude), batch 24

Build dating: no Tick change was found in the 2026 balance lists (seemeta); the June 2026 changes of other brawlers are in
the table and the 16 Sep 2026 ones are not. Web search budget was spent before this batch; only direct fetches were possible.

## 1. Identity
- Live name Tick, codename ClusterBombDude, class Artillery (sim card), rarity Common (Trophy Road) [wiki-only: fandom (stored copy)].
- HP: sim 2400 lvl 1; brawlify (stored copy) 2200 lvl 1; wiki "lowest of any brawler" [unconfirmed: tried brawlify (old copy), fandom (no number), seemeta (no Tick card)]. [v68 table: different, characters ClusterBombDude Hitpoints = 2400 (4800 lvl 11); Live 2200 is from an old brawlify stored copy; table matches the sim 2400.]
- Move speed: sim 720; brawlify "Normal" [wiki-only: brawlify]. [v68 table: table only, characters ClusterBombDude Speed = 720]
- Playstyle: longest-range thrower; lobs 3 mines that sit and pop on contact or after a fuse; the super sends his head
  over walls to hunt and blow up the nearest enemy.

## 2. Main attack: Minimines
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per mine | 680 (since 19/2/20) | Damage 680 | yes | [confirmed] fandom + brawlify 680 = table |
| mines per attack | 3 | 1 projectile -> 3 ClusterMine items | yes | [confirmed] fandom + brawlify; sim 3 pops (issue63) |
| range | "longer than other throwers"; brawlify 8.67 (unlabelled) | CastingRange 26 = 8.67 tiles | yes | [wiki-only] brawlify (stored copy) = table [v68 table: confirmed, skills ClusterBombDudeWeapon CastingRange = 26 (8.67 tiles)] |
| reload | "incredibly slow" | RechargeTime 2400 | ? | [unconfirmed: tried fandom, brawlify] [v68 table: table only, skills ClusterBombDudeWeapon RechargeTime = 2400] |
| ammo | not given | MaxCharge 3 | ? | [unconfirmed: tried fandom, brawlify] [v68 table: table only, skills ClusterBombDudeWeapon MaxCharge = 3] |
| mine fuse | pops after 2 s if untouched | item fuse (TriggerWithDelayMs 900 on the throw) | ? | [wiki-only] fandom [v68 table: confirmed, items ClusterMine Value2 = 2000 (2 s)] |
| projectile speed | n/a | Speed 450, ConstantFlyTime, Gravity 25 | ? | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic ClusterBombProjectile Speed = 450] |
| hits to charge super | 2 full attacks (since 10/9/20) | UltiChargeMul 110 | ? | [wiki-only] fandom (stored copy) [v68 table: not in tables; Hits to charge is a formula result, not a table field; UltiChargeMul 110 matches the notes.] |

**How it works**
- One lobbed bundle flies over walls and splits into 3 mines in a fixed pattern on landing [confirmed: fandom + table Indirect, issue63 3 pops]; sim: has it (spawnfix BulletExplosion -> ClusterMine items, ring offset 15).
- A mine pops on an enemy in close range, else after its fuse (2 s) [single-source (wiki-only): fandom]; sim: has it (superfix_items.c fuse fixed in issue63: "3 ClusterMine pops, 1360").
- Mines arm after a short delay, so a point-blank throw does little [single-source (wiki-only): fandom "landing delay"]; sim: has it (item arm +0x94 800 ms, issue63).
- Mines do not block movement and can be dodged [unconfirmed: tried fandom]; sim: unknown.
- Automa-Tick Reload: reload 10 % shorter [single-source (wiki-only): fandom 10 %, brawlify 9 %]; sim: missing (issue47 recharge).
- Backup Mine gadget: 3-tile dash forward + one mine [single-source (wiki-only): fandom]; Extra Mines gadget: next attack 6 mines [confirmed: brawlify + card 6]; sim: unknown.

## 3. Super: Headfirst
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| throw range | not given | CastingRange 10 = 3.33 tiles | ? | [unconfirmed: tried fandom, brawlify] [v68 table: table only, skills ClusterBombDudeUlti CastingRange = 10 (3.33 tiles)] |
| head damage | 2000 lvl 1 | AutoAttackDamage 2000 | yes | [confirmed] brawlify = table |
| head HP | 1600 lvl 1 | ClusterBombPet Hitpoints 1600 | yes | [confirmed] brawlify = table |
| head speed | 4 tiles/s | Speed 1200 = 4 tiles/s | yes | [confirmed] brawlify = table |
| head count | 1 | NumSpawns 1, MaxSpawns 1 | yes | [wiki-only] table [v68 table: table only, skills ClusterBombDudeUlti NumSpawns = 1] |

**How it works**
- Head is lobbed over walls, waits briefly, then homes on the nearest enemy brawler and explodes on contact [single-source (wiki-only): fandom]; sim: has it (libg Minion_FindEnemies; super_audit Tick works, issue19-final).
- Explosion breaks nearby walls and bushes; a destroyed head explodes early [single-source (wiki-only): fandom]; sim: unknown (death area not on the card).
- Head does not target airborne brawlers (29/8/19) [single-source (wiki-only): fandom]; sim: unknown.
- Hypercharge: the dead head leaves a chain of minimines [single-source (wiki-only): hyper.c comment, no live text found]; sim: has it (hyper_dead_pet_owner, ClusterBombOverchargedExplosion).
- Well Oiled: heal starts sooner when idle [confirmed: fandom + card repair_self]; sim: missing (issue47).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| mine field | 3 mines that wait and pop on contact or after 2 s | area (lobbed) | enemy 5-8.67 tiles away, on a choke, on the ball / gem path, behind walls | has it (issue63) | own rule |
| homing head | head hunts the nearest enemy and explodes | summon | super ready, enemy within ~6 tiles, or enemy behind a wall; finish a low-hp enemy | has it (super_audit works) | own rule |
| head wall break | head blast breaks walls | summon | enemy camping behind walls | unknown | own rule |

Rule sketches:
- mine_lead: enemy 5-8.67 tiles away and moving -> lob mines 1-2 tiles ahead of its path ("mines where they walk").
- head_hunt: super ready and enemy within 6 tiles and (enemy hp < 2000 x level scale or behind a wall) -> super toward it ("homing head finish").
- Keep away: Tick has the lowest HP; reuse avoid_brawl for enemies within 4 tiles.

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| HP | 2400 | 2200 (brawlify stored copy, date unknown) | brawlify | low | unknown (old copy; a later buff is likely) |
| Automa-Tick Reload | absent | -10 % reload | fandom, card | low | host gap (issue47) |
| Well Oiled | absent | earlier regen | fandom, card | low | host gap (issue47) |

## 6. Planner note
super_role: finisher (homing 2000 burst) + zone (mines on objectives). Summon in form, but it acts as a guided bomb.

## 7. Gaps
- Live HP and reload: no current source (search budget spent); brawlify's copy is old.
- Measure: head wall / bush break, early pop when the head is killed, mine arm time vs live, head wait before homing.
- Super throw range 3.33 tiles is short: check the head's homing reach in the sim.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Tick (fandom (stored copy), history to 10/9/20): mines, 2 s fuse, head text, star powers, gadget.
2. https://brawlify.com/brawlers/detail/Tick (stored copy, undated): HP 2200, mine 680, head 2000 / 1600 HP / 4 tiles/s, range 8.67.
3. https://seemeta.com/en/brawl-stars/balance-changes (Dec 2026): no Tick change listed.
4. Repo: notes/history/issue63.md (ClusterMine fuse fix, 3 pops), notes/issue19-final.md, notes/issue47.md, engine/native/loader/hyper.c, spawnfix.c.
5. Failed: seemeta brawler pages (no Tick card); WebSearch (budget used up).

SUMMARY | Tick | ClusterBombDude | values confirmed=5 unconfirmed=10 | behaviours confirmed=3 single-source=7 no-source=1 | custom rules=3 (sim has=2 wrong=0 missing=0 unknown=1) | mismatches high=0 med=0 low=3 | top: HP 2400 in sim vs 2200 on an old brawlify copy
