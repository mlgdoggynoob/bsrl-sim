# Gray (codename DoorMan): main attack and super

Build window of the sim's tables (this batch): Gray's 1280 damage (3 Aug 2026) is in, the 1 Sep 2026 changes are not:
68.278.1 is from Aug 2026.

## 1. Identity
- Live name Gray; codename DoorMan; class Support; rarity Mythic [community: fandom stored copy].
- HP: sim 3400 lvl 1; mobilematters (2022) and gamewith (June 2025) say 3300. No HP change found in the official notes of
  Oct 2025 - Nov 2026 read here. [unconfirmed: tried fandom, mobilematters, gamewith, noff (failed), 6 official notes] [v68 table: different, characters DoorMan Hitpoints = 3400; Live 3300 from 2022 / June 2025 copies, older than the v68 build; table 3400 lvl 1.]
- Move speed: live "normal" (gamewith); sim 720 (the normal tier). [community] gamewith. [v68 table: table only, characters DoorMan Speed = 720 (2.4 tiles/s)]
- Playstyle: long-range single-shot poke; the Super drops a pair of doors that move him and his team across the map.

## 2. Main attack: Finger Pistol
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1280 / 2560 (1160 before 3 Aug 2026) | 1280 | yes | [confirmed] official June 2026 notes + table |
| range | 8.6 tiles (2022) / "long" | 27 / 3 = 9.0 tiles | close | [unconfirmed: mobilematters 2022 only] [v68 table: different, skills DoorManWeapon CastingRange = 27 (9.0 tiles); Live 8.6 tiles is a 2022 copy; current text only 'long'.] |
| reload | 1.4 s | RechargeTime 1400 | yes | [confirmed] mobilematters + table |
| ammo | not given | 3 | ? | [unconfirmed: tried fandom, mobilematters, gamewith] [v68 table: table only, skills DoorManWeapon MaxCharge = 3] |
| projectiles per shot | 1 | NumBulletsInOneAttack 1, Spread 0 | yes | [confirmed] fandom (single dotted line) + table |
| projectile speed | not given | 3804 u/s = 12.7 tiles/s | ? | [unconfirmed: tried fandom, mobilematters] [v68 table: table only, projectiles_logic DoorManProjectile Speed = 3804 (12.7 tiles/s)] |
| projectile radius | thin line | Radius 50 (0.33-tile wide) | yes | [wiki-only] fandom [v68 table: table only, projectiles_logic DoorManProjectile Radius = 50] |
| attack time | 0.75 s to complete | ActiveTime 150 ms, Cooldown 500 ms | ? | [wiki-only] fandom [v68 table: not in tables; No attack-time field; ActiveTime 150 + Cooldown 500 + MsBetweenAttacks 100 = 750 ms fits, unverified formula.] |
| hits to charge super | not given | UltiChargeMul 100 | ? | [unconfirmed: tried fandom, gamewith] [v68 table: table only, characters DoorMan UltiChargeMul = 100] |

How it works
- One straight, thin, fast shot; no pierce, no bounce; it marks the ground where it lands (bang on a hit, a cross on a miss). [wiki-only] fandom. Sim: libg plain projectile from the table.
- Blocked by walls, does not break them (the Walking Cane gadget shot goes through and breaks them). [wiki-only] fandom. Sim: libg default; the gadget is a separate row.
- Can move while attacking. [unconfirmed: tried fandom]. Sim: table CanMoveAtSameTime.
- No falloff, no status effect. [confirmed] fandom (none described) + table (no DamagePercent / status columns).

## 3. Super: Dimensional Doors
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| doors per cast | 2 (one at Gray, one at the aim point) | Portals handler drops 2 Portal items | yes | [confirmed] fandom + mobilematters + superfix_moves.c |
| super range | max range, no number | CastingRange 20 = 6.67 tiles | ? | [unconfirmed: tried fandom, gamewith ("normal"), mobilematters] [v68 table: table only, skills DoorManUlti CastingRange = 20 (6.67 tiles)] |
| door trigger radius | standing on it | TriggerRangeSubTiles 3 -> 300 u + character radius | ? | [unconfirmed: tried fandom] [v68 table: table only, items Portal TriggerRangeSubTiles = 3] |
| pairs alive | 1 per normal super (+1 hypercharged pair) | cap 2 portals of a kind, oldest pair destroyed | yes | [confirmed] fandom + superfix_moves.c / hyper5 notes |
| lifetime | until his next super / round end | until the next cast | yes | [wiki-only] fandom |
| first use delay | allies wait 5 s after creation | none | no | [wiki-only] fandom [v68 table: not in tables; No delay field in Portal / DoorManUlti rows (Lifetime, DisappearingTime empty); game or server logic.] |
| reuse cooldown | 3 s after it deactivates (5 s cycle) | none ("[?] no cooldown: the data has none") | no | [wiki-only] fandom [v68 table: not in tables; No cooldown field in Portal / OverChargedPortal / DoorManUlti rows.] |
| standing delay | 1 s on the door | instant on entering | no | [wiki-only] fandom [v68 table: not in tables; No standing-delay field in Portal or DoorManUlti rows.] |
| New Perspective heal | 20 % max HP per door use | card off | missing | [confirmed] fandom + desc_audit text (DoorMan_unique_2 20) |
| hypercharge shield | 1000, decays 50 per 0.75 s, refreshed on reuse | hyper.c 1000 for 60 ticks (duration a guess) | close | [confirmed] fandom + hyper5 notes (card 2 / 1000 / 300) |
| hypercharge speed | +20 % | OverchargeSpeedPercent 20 | yes | [confirmed] fandom + table |

How it works
- Casting drops one door under Gray and one at the aim point; Gray himself is moved to the far door at once when he places them (allies are not moved by the cast since 28/02/23). [wiki-only] fandom (the 28/02/23 nerf "no longer instantly teleports allies" implies Gray still moves). Sim: wrong: a door that opens under him does not move him; he must step off and back on (superfix_moves.c, .task-notes/hyper-wave4/c3.md).
- Allies (and Gray) who step onto a door are moved to the other door, then a leave / arrive effect plays. [confirmed] fandom + mobilematters + superfix_moves.c portal_tick. Sim: has it (re-implemented: libg leaves the walk-in to the server).
- Enemies: fandom's main text says any brawler, enemies too, can trigger a door after 1 s; a fandom tip says not in Showdown; gamewith says the doors are "for him and his teammates". [unconfirmed: sources conflict]. Sim: team only.
- A door is used again only after the user leaves it and after the cooldown. [wiki-only] fandom. Sim: re-entry rule yes, cooldown no.
- Allied summons can use the doors (New Perspective heals them). [wiki-only] fandom. Sim: unknown (portal_tick checks characters of the team).
- Fake Injury: at full HP the next hit is halved. [confirmed] fandom + desc_audit text. Sim: has it (starfx.c, "first hit 0.50 x").

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status + evidence | same as another rule? |
|---|---|---|---|---|---|
| self-teleport on cast | Gray jumps up to 6.67 tiles, through walls | summon + instant move | escape when hp < 40 % and an enemy within 4 tiles; flank behind a wall | wrong: no move on cast (superfix_moves.c) | effect like dash_escape / super_engage but over walls: own rule |
| team doors | allies walk in, come out at the far door | summon (items) | after placing, path a low ally or a carrier through; in showdown duos, a mate's escape route | has (no delays, no cooldown) | own rule |
| door cooldown / delays | 1 s stand, 3 s reuse, 5 s first use | rule of the summon | (timing) | missing | part of team doors |
| Fake Injury | full-HP first hit -50 % | passive | poke from full HP; prefer trading when hp = max | has (starfx.c) | own rule (passive, no action) |
| New Perspective | +20 % max HP per door use | passive | walk through own doors to heal when hp < 70 % and no enemy at the far door | missing (card off) | heal_self-like, item delivery: own rule |
| hypercharged doors shield | 1000 shield per pass | hypercharge | hyper before a push through doors | has (hyper.c, guessed duration) | own rule |

Rule sketches
- gray_door_escape: super ready, hp < 40 %, enemy within 4 tiles -> cast to the farthest safe point (max 6.67 tiles, past a wall if one) ("gray: door escape"). Needs the sim to move him on cast.
- gray_door_flank: super ready, target hp < 50 % behind a wall, 6-12 tiles away -> door to 3-5 tiles from it, then shoot ("gray: door flank").
- gray_door_heal: New Perspective, own doors alive, hp < 70 %, no enemy within 3 tiles of the far door -> walk through ("gray: door heal").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Gray not moved on cast | stays at the near door | moved to the far door at once | fandom | high | superfix re-implementation gap |
| door delays / cooldown | none | 1 s stand, 3 s reuse, 5 s first use | fandom | med | superfix guess ("no cooldown") |
| enemy use | team only | conflicting sources | fandom vs gamewith | low (unconfirmed) | unknown |
| HP | 3400 | 3300 (2022, Jun 2025 guides) | mobilematters, gamewith | low | patch after the guides, not found |
| New Perspective | off | live | desc_audit | low (build choice) | host: card kind not implemented |
| hypercharge shield decay | 1000 for 60 ticks | 1000, -50 per 0.75 s | fandom | low | superfix guess |

## 6. Planner note
super_role: escape_dash (primary, once the sim moves him on cast), engage_dash, utility (team doors). Why: the cast is an instant wall-crossing reposition for Gray, and the doors stay for the team.

## 7. Gaps
- Whether Gray really moves on cast in the live game: only fandom says it outright; a video or a second guide would settle it.
- Whether enemies can use the doors (sources conflict).
- Range (9.0 vs 8.6 tiles), HP (3400 vs 3300), super range 6.67 tiles: no 2026 source with numbers.
- Super charge per hit: measure in the sim.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Gray - fandom (stored copy, history to 28/10/25): doors, delays, cooldown, Gray's own move, star powers, hypercharge.
2. https://mobilematters.gg/brawl-stars/brawl-stars-gray-guide-stats-super-gadgets-star-powers - guide (2022-12-16): HP 3300, 1160, 8.6 tiles, 1.4 s.
3. https://gamewith.net/brawl-stars/48076 - guide (2025-06-08): HP 3300, 1160, "for him and his teammates".
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official (3 Aug 2026): damage 1160 -> 1280.
5. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official (11 Nov 2026): Brawl Arena-only damage scaling (not relevant).
6. Official notes Oct 2025, Feb 2026, Apr 2026, Aug 2026 (supercell.com): no Gray change.
7. https://www.noff.gg/brawl-stars/app/brawler/gray - failed (site error).
8. Local: /home/user/bsrl-game/assets/csv_logic (characters, skills, projectiles, items, area_effects); bsrl-sim engine/native/loader/superfix_moves.c (portals), hyper.c (portal shield), starfx.c (Fake Injury), notes/issue47.md, notes/desc_audit.md; /mnt/project-files/.task-notes/hyper5/c.md, hyper-wave4/c3.md, hyper-notes.md.

SUMMARY | Gray | DoorMan | values confirmed=8 unconfirmed=12 | behaviours confirmed=0 single-source=0 no-source=0 | custom rules=6 (sim has=3 wrong=1 missing=2 unknown=0) | mismatches high=1 med=1 low=4 | top: Gray is not teleported to the far door when he casts
