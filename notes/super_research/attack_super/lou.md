# Lou (codename IceDude): main attack and super

Build window (batch 19): Lou's Feb 2026 changes (HP 7000 at lvl 11, super freeze 7.1 s) and his June 2026 projectile size
60 are in the table; the Nov 2026 gadget / star power rework is not.

## 1. Identity
- Live name Lou; codename IceDude; class Controller; rarity Mythic (cards.csv IceDude_unlock mega_epic, the same value as Mr. P, whom fandom lists as Mythic) [unconfirmed: tried fandom (no rarity in stored copy), seemeta].
- HP: live 3500 lvl 1 / 7000 lvl 11 (official Feb 2026: 6800 -> 7000; seemeta); sim 3500. Match [confirmed].
- Move speed: seemeta 750; sim 720. [unconfirmed: one source; fandom gives none] (seemeta lists 750 for every brawler checked). [v68 table: different, characters IceDude Speed = 720 (2.4 tiles/s); seemeta lists 750 for normal-speed brawlers (own scale); likely not a real change]
- Playstyle: long-range controller; steady snow-cone fire fills a freeze meter that stuns, and a slippery syrup zone that
  slowly freezes and damages whoever stands in it.

## 2. Main attack: Brain Freeze
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per cone | 440 / 880 | 440 | yes | [confirmed] seemeta + table (fandom 400 is a 2020 copy) |
| range | 9.33 tiles | 28 / 3 = 9.33 | yes | [confirmed] seemeta + table |
| reload | 1.1 s | 1100 ms | yes | [confirmed] seemeta + table |
| ammo | 3 | MaxCharge 3 | yes | [unconfirmed: tried fandom, seemeta; table only] [v68 table: table only, skills IceDudeWeapon MaxCharge = 3] |
| cones per attack | 3 in quick succession (0.45 s) | ActiveTime 350, MsBetweenAttacks 100, TwoGuns (a burst like Colt's 650 -> 6) | yes | [confirmed] fandom + table pattern |
| projectile size | 60 (June 2026, from 50) | Radius 60 | yes | [confirmed] official June 2026 notes + seemeta + table |
| projectile speed | not given | 4000 u/s | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, projectiles_logic IceDudeProjectile Speed = 4000 (13.33 tiles/s)] |
| freeze per cone | 14.3 % | PartialStunPromille 143 | yes | [confirmed] fandom + table |
| freeze stun length | 1 s (fandom 2020) / card text constant 1.5 s | sim FREEZE_TICKS 30 = 1.5 s | ? | [unconfirmed: fandom stored copy disagrees with the client's text constant] [v68 table: not in tables; no StunLengthMS/StunTicks on IceDudeProjectile or Lou rows; FREEZE_TICKS is a sim constant] |
| freeze decay | starts after 2.5 s (Feb 2026, was 2 s), then -5 %/s | FREEZE_KEEP 60 ticks (3 s) then meter -> 0 | NO | [confirmed] official Feb 2026 (delay); -5 %/s [wiki-only] fandom [v68 table: not in tables; no freeze-decay field in Lou rows or globals; FREEZE_KEEP is a sim constant] |
| hits to charge super | not given | UltiChargeMul 110 | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, characters IceDude UltiChargeMul = 110] |

How it works
- Straight snow cones, 3 per attack, each a separate hit; no pierce. [confirmed] fandom + table (no pierce flag). Sim: has it (libg).
- Every cone adds 14.3 % to the target's freeze meter; at 100 % (7 cones) the target is frozen in place (stunned). [confirmed] fandom + table. Sim: has it (superfix_cc.c freeze_add, PartialStunPromille; issue46, hyper5/b.md "Lou works").
- The meter decays if no freeze is added for 2.5 s, 5 % per second. [confirmed delay: official Feb 2026; rate wiki-only]. Sim: wrong shape: meter is cleared to 0 after 3 s without freeze (FREEZE_KEEP 60, marked [?]).
- Blocked by walls; can move while shooting. [unconfirmed: fandom silent on walls]; movement [confirmed] table CanMoveAtSameTime. Sim: libg default.
- Hypothermia star power: enemies lose up to 50 % damage by how frozen they are. [confirmed] texts.csv + seemeta + table IceDudeHypothermia (DamageReducePercent 50, ServerOnly). Sim: missing (IceDude_unique_2 off, issue47).

## 3. Super: Can-Do
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| throw range | not given | CastingRange 23 = 7.67 tiles, lobbed (Indirect) | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, skills IceDudeUlti CastingRange = 23 (7.67 tiles)] |
| area radius | not given | IceDudeUltiArea Radius 1100 = 3.67 tiles | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, area_effects_logic IceDudeUltiArea Radius = 1100 (3.67 tiles)] |
| duration | not given | TimeMs 10000 = 10 s | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, area_effects_logic IceDudeUltiArea TimeMs = 10000 (10 s)] |
| damage | 40 / 80 (interval not given) | skill Damage 40; sim deals it once a second | ? | [confirmed amount] seemeta + table; interval [unconfirmed] [v68 table: confirmed, skills IceDudeUlti Damage = 40 (80 lvl 11)] |
| time in area to freeze | 7.1 s (Feb 2026, from 8.3 s) | CustomValue2 7 promille/tick -> 143 ticks = 7.15 s | yes | [confirmed] official Feb 2026 + table (1000 / 7 x 50 ms) |
| slide | enemies slip when changing direction | CustomValue 90 | ? | [wiki-only] fandom + texts.csv [v68 table: table only, area_effects_logic IceDudeUltiArea CustomValue = 90] |
| hypercharge | super instantly freezes enemies in the area | OC area CustomValue2 6 + invisible area CustomValue2 1000 | yes | [wiki-only] in-game text (quoted in superfix_cc.c) + table [v68 table: table only, area_effects_logic IceDudeOverchargedUltiAreaInvisible CustomValue2 = 1000] |

How it works
- A lobbed can (over walls) that leaves a 3.67-tile slippery syrup pool for 10 s; enemies on it slip and slide when they turn; Lou and allies are unaffected. [wiki-only] fandom + texts.csv ("icy, slippery area"). Sim: slide missing (history/broken_supers.md: "the slide (CustomValue 90) ... not done"). [v68 table: table only, area_effects_logic IceDudeUltiArea Radius = 1100 (3.67 tiles)]
- Enemies standing in it build freeze (full in 7.1 s) and take small damage. [confirmed] official Feb 2026 + texts.csv + table. Sim: has it (superfix.c slippery_tick re-runs the area as a Damage area every 20 ticks [?]; superfix_cc.c adds CustomValue2 per tick).
- Supercool star power: area freezes 8 % faster. [confirmed] texts.csv + table Value 8. Sim: missing (IceDude_unique off).
- Hypercharge: instant freeze in the area (invisible 100 ms area, CustomValue2 1000). [wiki-only] in-game text. Sim: has it (hyper5/b.md: OC invisible area freezes). [v68 table: table only, area_effects_logic IceDudeOverchargedUltiAreaInvisible CustomValue2 = 1000]
- Gadgets in this build: Ice Block (invulnerable 1 s) and Cryo Syrup (+50 % freeze to enemies in the super). Live from Nov 2026: Ice Block 2 s; Avalanche (lobbed snowball, damage + 40 % freeze). [confirmed] official Nov 2026 + seemeta + table. Sim: build rows only.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status + evidence | same as another rule? |
|---|---|---|---|---|---|
| freeze meter | 7 cones on one target = freeze stun | stacking (aimed shot) | keep firing at one target within 9.33 tiles; switch only if it leaves range | has (superfix_cc freeze_add); decay shape wrong | own rule |
| frozen follow-up | burst a frozen target | aimed shot | target frozen and within 9.33 tiles -> spend all ammo | has (stun is a real stun) | own rule |
| slippery zone | 3.67-tile pool, slide, freeze in 7.1 s, small damage | area (lobbed) | on a choke / objective or on 2+ enemies within 7.67 tiles; on a melee diver | has damage + freeze; slide missing | zone-like (Emz cloud is self-centred): own rule |
| Hypothermia | frozen-ness cuts enemy damage up to 50 % | passive | duel a high-damage enemy after 3-4 cones | missing (card off) | own rule |
| hyper instant freeze | super freezes everyone in the pool | area | 2+ enemies within 3.67 tiles of the aim point | has | own rule |

Rule sketches
- lou_freeze_focus: target within 9.33 tiles and target freeze meter > 0 -> keep attacking the same target ("lou: fill freeze meter").
- lou_frozen_burst: target frozen and within 9.33 tiles -> attack with every ammo ("lou: punish freeze").
- lou_syrup: super ready and (2+ enemies within 3.67 tiles of a point within 7.67 tiles, or a melee enemy within 5 tiles, or enemy on objective) -> super on that point ("lou: slippery freeze zone").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| super slide (slippery movement) | not done | enemies slip when turning | history/broken_supers.md, fandom, texts.csv | med (zone control is the point of the super) | superfix gap (server logic missing) |
| freeze decay | cleared after 3 s idle | decays 5 %/s after 2.5 s | official Feb 2026, fandom | low-med | superfix guess (FREEZE_KEEP [?]) |
| freeze stun length | 1.5 s | 1 s per fandom 2020 copy; client text constant 1.5 s | fandom, superfix_cc.c | low (unconfirmed) | unknown: check live |
| super damage interval | every 1 s | not given | superfix.c SLIP_EVERY [?] | low | superfix guess |
| Supercool / Hypothermia | off | live | desc_audit, issue47 | med (Hypothermia changes duels) | host: card kinds not implemented |
| gadgets (Ice Block 1 s, Cryo Syrup) | build versions | Ice Block 2 s, Avalanche (Nov 2026) | official Nov 2026 | low | patch after 68.278.1 |
| hypercharged area freeze rate | CustomValue2 6 (8.3 s) | not stated (normal moved to 7.1 s in Feb 2026) | table vs official Feb 2026 | low (hyper also freezes at once) | unknown |

## 6. Planner note
super_role: zone (primary), utility (crowd control: freeze build-up and slide). Why: a lobbed, 10-second area that denies ground and freezes anyone who stays.

## 7. Gaps
- Live freeze stun length (1 s or 1.5 s) and decay rate; super radius, duration, damage interval live.
- Whether the sim's freeze meter from cones and from the pool add together like live (one meter): measure 4 cones + 3 s in the pool.
- Throw range live; hits to super (UltiChargeMul 110).

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Lou - fandom (stored copy, history to 22/12/20): 3 cones, 14.3 % per cone, 1 s freeze, decay 5 %/s after 2 s, slippery effect.
2. https://seemeta.com/en/brawl-stars/brawlers/lou - seemeta (read 2026-12-08): HP 3500/7000, 440/880, super 40/80, 9.33 tiles, 1.1 s, speed 750, gadgets and star powers.
3. https://seemeta.com/en/brawl-stars/balance-changes - seemeta: Feb 2026 and June 2026 Lou changes.
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 - official (31 Mar 2026): HP 6800 -> 7000, super freeze 8.3 -> 7.1 s, decay delay 2 -> 2.5 s.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official (3 Aug 2026 page): projectile size 50 -> 60.
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official (11 Nov 2026): Avalanche 50 -> 40 % freeze, Ice Block 2 s rework, Cold Snap.
7. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official (1 Sep 2026): no Lou change.
8. Local: /home/user/bsrl-game/assets/csv_logic (characters, skills, projectiles, area_effects_logic, status_effects_logic, cards), localization/texts.csv; bsrl-sim notes/history/broken_supers.md, notes/history/issue46.md, notes/issue47.md, notes/desc_audit.md, engine/native/loader/superfix.c, superfix_cc.c; /mnt/project-files/.task-notes/hyper5/b.md, hyper-wave4/c4.md.

SUMMARY | Lou | IceDude | values confirmed=10 unconfirmed=11 | behaviours confirmed=0 single-source=0 no-source=0 | custom rules=5 (sim has=4 wrong=0 missing=1 unknown=0) | mismatches high=0 med=3 low=4 | top: super's slippery slide not implemented; freeze and damage work
