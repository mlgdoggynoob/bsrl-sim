# Chester (codename Jester), batch 4

## 1. Identity
- Live name **Chester**, codename `Jester`, class damage dealer, rarity Legendary [confirmed: texts.csv + S3 + S4].
- HP: live 3800 / 7600 (lvl 1 / 11; 7400 -> 7600 Feb 2026) [confirmed: S1 official-log aggregator + sim table]; sim 3800.
- Move speed: live "fast" [confirmed: S3 + S4]; sim Speed 770 (2.57 tiles/s).
- Playstyle: mid-range poke with an escalating 1-2-3-4 bell sequence, plus a random super from five candy types.
- Build check: table has Feb 2026 damage 670 (1340), Apr 2026 charge 90 and the June 2026 explosion 1600 (S1, S2).

## 2. Main attack: Cap and Bells
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per bell | 670 / 1340 (1280 -> 1340 Feb 2026) | Damage 670 | yes | [confirmed: S1 + table] |
| bells per shot | 1, then 2, 3, 4, repeating | NumBulletsInOneAttack 4, AttackPattern 14 | yes (text) | [confirmed: texts.csv TID_JESTER_WEAPON_DESC + S5] |
| range | "medium / long", no tiles | CastingRange 25 = 8.33 tiles | n/a | [unconfirmed: tried S3, S4, S5, S6] [v68 table: table only, skills JesterWeapon CastingRange = 25 (8.33 tiles)] |
| reload | 1.9 s | RechargeTime 1900 | yes | [confirmed: S4 + table] |
| ammo | 3 | MaxCharge 3 | yes | [wiki-only: table; S4 says 3-shot cycle] [v68 table: confirmed, skills JesterWeapon MaxCharge = 3] |
| cone spread | wider with more bells | Spread 30 | yes (text) | [confirmed: S4 + S6] |
| projectile speed / width | not given | Speed 3300 (11 tiles/s), Radius 100 | n/a | [wiki-only: table] [v68 table: table only, projectiles_logic JesterProjectile Speed = 3300 (11 tiles/s)] |
| SP Single Bell'O'Mania | first bell 200 % (S5) | card value 150 | **no?** | [unconfirmed: tried S5 only] [v68 table: different, cards Jester_unique Value = 150; desc: first bell does VALUE1 % damage = 150 %; no later patch named] |

**How it works**
- Straight projectiles; the count cycles 1 -> 2 -> 3 -> 4 bells per shot, the bigger shots fanned in a cone; each bell stops
  at the first enemy, blocked by walls [confirmed: texts.csv + S4 + S5]. Sim: libg Attack with AttackPattern 14; has it
  (sequence not measured here).
- The first bell of the sequence uses JesterProjectileSP (the star power's bell) [single-source (wiki-only): table]. Sim: SP off by default.
- No on-hit effect [confirmed: S4 + table]. Sim: same.
- Observation side: the weapon lists two projectiles ("JesterProjectile;JesterProjectileSP"), so obs_v5.brawler_stats finds
  no projectile row and marks Chester **melee = 1** with projectile speed 0 (facts.melee = true in the sim card)
  [confirmed: repo obs_v5.py:571 + card]. Same for 6 other weapons (BeeSniper, AssaultShotgun, Flea, Chronomancer,
  Shadowdemon, MagicalGirl).

## 3. Super: Jack in the Box (random type each charge)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| Candy Popper damage | 1600 (1880 -> 1600 June 2026, units as posted) | JesterUltiExploding Damage 1600 | yes | [confirmed: S2 official + table] |
| Candy Popper range / radius | not given | 19 = 6.33 tiles, lobbed; JesterUltiExplosion Radius 800 (2.67 tiles) | n/a | [wiki-only: table] [v68 table: table only, skills JesterUltiExploding CastingRange = 19 (6.33 tiles)] |
| Candy Popper walls / knockback | destroys environment, knocks back | DestroysEnvironment true, PushbackStrength 150 | yes | [confirmed: texts.csv + S6 + table] |
| Jawbreaker | 200 dmg, 1 s stun, long range | Damage 200, StunLengthMS 1000, 26 = 8.67 tiles | yes | [confirmed: S3 + S4 + table] |
| Salmiakki poison | 2030 total over ~6-7 s, cone | 5 piercing bullets, 290 per s x 7 ticks, 17 = 5.67 tiles | yes | [confirmed: S3 + S4 + table] |
| Pop Rocks | 160 per tick, slows, 10 s, around Chester | Dot 160, Radius 1100 (3.67 tiles), TimeMs 10000, slow -350 | yes | [confirmed: S3 + S4 + table] |
| Strong Mint | heals 2400 over ~3 s | BehaviorType Heal, Damage 2400 | yes | [confirmed: S3 + S4 + table] |
| super charge rate | 90 (100 -> 90 Apr 2026) | UltiChargeMul 90 | yes | [confirmed: S1 + table] |
| selection | random each charge, never the same twice in a row (gadget) | SkillChangeType 1, SecondarySkill1-4 | unknown | [community: S4 + S6] |

**How it works**
- Each full charge rolls one of five supers; Sneak Peek (SP) shows the next one; Spicy Dice re-rolls to a different one
  [confirmed: texts.csv + S4 + S6]. Sim: no host code for the roll found (grep Jester / random_ulti in loader: none); the
  swap is a SecondarySkill chain whose picker is likely server-side: unknown, possibly always Candy Popper.
- Candy Popper: lobbed over walls, explodes on landing, breaks walls, knocks back [confirmed: texts.csv + S6]. Sim: the
  explosion area is not linked from the projectile row (no column); whether the host spawns it: unknown.
- Jawbreaker: straight shot, stuns the first enemy hit 1 s [confirmed: S4 + table]. Sim: superfix_cc.c StunLengthMS; has it.
- Salmiakki: 5-bullet piercing cone; one poison per target (DamageOnlyWithOneProj), 290 / s [confirmed: S3 + table].
  Sim: poison statuses via superfix_status; has it? (not measured).
- Pop Rocks: dropped at Chester, 3.67-tile slowing damage zone for 10 s [confirmed: texts.csv + S4 + table]. Sim: Dot area; unknown.
- Strong Mint: self heal 2400 over time [confirmed: S3 + texts.csv]. Sim: libg Heal behaviour; unknown.
- Hypercharge: one throw that explodes, leaves a poison cloud and a slowing area [confirmed: texts.csv + S2]. Sim: the
  overcharged super instance swap works (task notes: "works: Jester").

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| bell sequence | shots grow 1 -> 4 bells | aimed shot (pattern) | save the 3- and 4-bell shots for targets at 4-8 tiles | has it (unmeasured) | own rule |
| random super | the super type changes each charge | super (varies) | pick the rule by type: Popper = barrel_zone, Jawbreaker = stun a diver, Salmiakki = cone at 3-5 tiles, Pop Rocks = hold a choke, Mint = heal_panic | unknown | barrel_zone / heal_panic per type |
| Candy Popper wall break | removes cover + knockback | lobbed area | enemy behind a wall within 6.33 tiles | unknown | barrel_zone |
| Jawbreaker stun | 1 s stun | aimed shot | enemy assassin within 8.67 tiles diving me | has it | own rule |

Rule sketches:
- bell sequence: `next shot has >= 3 bells and enemy within 4-8 tiles -> fire; else wait or poke at max range ("full bells")`.
- Jawbreaker: `super type = stun and an enemy assassin within 4 tiles -> fire at it ("stop the diver")`.

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| obs melee flag / projectile speed | melee 1, proj speed 0 (two-projectile list) | 8.33-tile shooter | obs_v5.py:571, card facts | med (planner treats him as melee: keep_away) | host bug (obs, ";" list) |
| super roll | unknown, maybe always Candy Popper | random of 5 | texts.csv, S4 | high (unconfirmed: sim not measured) | superfix missing (server picker) |
| Single Bell'O'Mania | 150 % | 200 % (one stored source) | S5 | low | unknown |

## 6. Planner note
super_role: **finisher** + **zone** (Popper / Pop Rocks), with **heal_self** (Mint) and **utility** (stun). The role should
follow the rolled type if the sim rolls it.

## 7. Gaps
- Whether the sim rolls a new super type each charge, and whether the Candy Popper explosion area (800 u, wall break) spawns.
- Attack range in tiles (no live number), the bell sequence in the sim (measure 1/2/3/4 bells).
- Whether the June 2026 1880 -> 1600 numbers are lvl 1 or lvl 11 (the table value 1600 matches as written).

## 8. Sources
1. https://seemeta.com/en/brawl-stars/balance-changes - (2026-12-07) Feb 2026 damage 1280 -> 1340, HP 7400 -> 7600; 28 Apr 2026 charge 100 -> 90; June 2026 explosion 1880 -> 1600.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official (posted 3 Aug 2026): explosion and Hyper explosion 1880 -> 1600, Candy Beans.
3. https://gamewith.net/brawl-stars/48062 - (stored copy, old) bells 640 lvl 1, Popper 1880, Jawbreaker 200, Salmiakki 2030, Pop Rocks 160, Mint 2400.
4. https://mobilematters.gg/brawl-stars/brawl-stars-chester-guide-stats-super-gadgets-star-powers - (stored, old) 1.9 s, random super, 1 s stun, 7 s poison, Pop Rocks 10 s, Mint 3 s.
5. https://www.noff.gg/brawl-stars/brawler/chester - (stored copy) 1-2-3-4 bell text, SP first bell 200 %.
6. https://www.pocketgamer.com/brawl-stars/chester-guide/ - (8 Mar 2023) cone growth, random supers.
7. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - (1 Sep 2026) no Chester line.
8. Game tables: skills.csv, projectiles_logic.csv, area_effects_logic.csv, status_effects_logic.csv, localization/texts.csv.
9. Repo: obs_v5.py (brawler_stats), roles.py (facts), superfix_cc.c, notes/issue47.md, hyper.c; .task-notes working notes ("works: Jester").
10. FAILED: https://metaforge.app/brawlstars/brawlers/chester (site error).

SUMMARY | Chester | Jester | values confirmed=11 unconfirmed=6 | behaviours confirmed=10 single-source=1 no-source=0 | custom rules=4 (sim has=2 wrong=0 missing=0 unknown=2) | mismatches high=1 med=1 low=1 | top: obs marks Chester melee; super type roll likely missing in sim
