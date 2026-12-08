# Cordelius (codename Duelist): main attack and super

Build window: the table already has the Oct/Nov 2025 Comboshrooms nerf (20 %) and the 800 mushroom damage behind the
official "2nd mushroom 2080 -> 1920" line; no Cordelius balance change from 2026 was found (Feb, Mar, Jun, Aug, Sep notes).

## 1. Identity
- Live name Cordelius; codename Duelist; class Assassin; rarity Legendary (from Chromatic, 12/12/23). [wiki-only] fandom (stored copy).
- HP: live "Moderate" (fandom, no number); sim 3500 lvl 1 / 7000 lvl 11. [unconfirmed: tried fandom, noff, seemeta (card cut off)] [v68 table: table only, characters Duelist Hitpoints = 3500 (7000 at lvl 11)]
- Move speed: live "Very fast" (fandom); sim 820 u/s = 2.73 tiles/s (the "very fast" tier). [wiki-only] fandom, qualitative. [v68 table: table only, characters Duelist Speed = 820 (2.73 tiles/s)]
- Playstyle: mid-range duelist; two quick mushrooms per shot; the Super takes one enemy into an 8 s one-on-one in the Shadow Realm, where Cordelius is faster and reloads faster.

## 2. Main attack: Mushrooms
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| mushrooms per ammo | 2, in quick succession | ActiveTime 450, MsBetweenAttacks 200, first at once (2 shots) | yes | [confirmed] fandom + noff + table |
| damage per mushroom | 800 / 1600 (fandom's 700 is from 23/04/24) | 800 | yes | [confirmed] official Oct 2025 "2nd mushroom 2080 -> 1920" (= 1600 x 1.2 at lvl 11) + table; noff Mushroom Kingdom "800" |
| range | not given | CastingRange 16 = 5.33 tiles | ? | [unconfirmed: tried fandom, noff, seemeta] [v68 table: table only, skills DuelistWeapon CastingRange = 16 (5.33 tiles)] |
| reload | not given | 1200 ms | ? | [unconfirmed: tried fandom, noff] [v68 table: table only, skills DuelistWeapon RechargeTime = 1200] |
| ammo | not given | 3 | ? | [unconfirmed: tried fandom, noff] [v68 table: table only, skills DuelistWeapon MaxCharge = 3] |
| delay between mushrooms | "quick succession" | 200 ms | ? | [wiki-only] fandom (qualitative) [v68 table: table only, skills DuelistWeapon MsBetweenAttacks = 200] |
| projectile speed / width | not given | 3800 u/s, Radius 100 | ? | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic DuelistProjectile Speed = 3800 (12.67 tiles/s)] |
| Comboshrooms (2nd on same target) | +20 % (from 30 %, Oct 2025) | Duelist_unique Value 20, libg reads it | yes | [confirmed] official Oct 2025 + table |
| super charge (trait) | 6 tiles, 6.75 %/s per enemy, 15 s for one | DuelistSuperChargeArea r 1800, 270 of 4000 per s | yes | [confirmed] fandom + table |

How it works
- Two straight mushrooms, 200 ms apart, no pierce; each stops on the first enemy. [wiki-only] fandom (straight line, two). Sim: libg's attack code. [v68 table: confirmed, skills DuelistWeapon ActiveTime / MsBetweenAttacks = 450 / 200 (2 shots)]
- With Comboshrooms the second mushroom does +20 % if it hits the same target as the first. [confirmed] official + noff + table. Sim: has it (star_audit.LIVE, issue #20).
- Blocked by walls. [unconfirmed: tried fandom (not stated)]. Sim: libg default projectile.
- Trait: the Super charges while enemies are within 6 tiles, also invisible or bush enemies, not while he is in the Shadow Realm. [confirmed] fandom + table EnemyChargeSuper area. Sim: has it (superfix_status.c EnemyChargeSuper 26; the realm exception [unconfirmed: not measured]).

## 3. Super: This Is My Domain (Shadow Mushroom)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| range | not given | CastingRange 27 = 9 tiles | ? | [unconfirmed: tried fandom, noff] [v68 table: table only, skills DuelistUlti CastingRange = 27 (9 tiles)] |
| projectile speed / width | not given | 3800 u/s, Radius 200 | ? | [unconfirmed: tried fandom] [v68 table: table only, projectiles_logic DuelistUltiProjectile Speed = 3800 (12.67 tiles/s)] |
| damage | none | none | yes | [confirmed] fandom + table |
| Shadow Realm duration | 8 s | CustomUniquePropertyValue 160 ticks = 8 s | yes | [confirmed] fandom + noff + table |
| his speed in the realm | +10 % (from 20 %, 12 Nov 2025) | no column (server code) | ? | [confirmed] official Oct/Nov 2025 notes; sim value unknown |
| his reload in the realm | +20 % faster (from 30 %, 12 Nov 2025) | no column | ? | [confirmed] official; sim value unknown |
| hypercharge slow | "slows his targets" (no number) | host REALM_SLOW 30 % [?] for the realm ticks | ? | [unconfirmed: tried fandom, noff (no number)] [v68 table: not in tables; REALM_SLOW 30 % is a sim guess; card Type overcharge_default Value 6, no slow column] |
| hypercharge stats | +24 % speed, +25 % dmg, +5 % shield (fandom 2024) | Overcharge Speed 20, Damage 5, Shield 5 | no | [wiki-only] fandom (pre-28/10/25 copy) [v68 table: different, characters Duelist OverchargeSpeedPercent = 20; fandom copy predates 28 Oct 2025; OverchargeDamagePercent 5 vs live 25, Shield 5 matches] |

How it works
- One large mushroom that flies through walls (and past the map edge); on hitting an enemy brawler it takes Cordelius and that brawler to the Shadow Realm; a miss does nothing. [confirmed] fandom + table PassesEnvironment / IgnoreLevelBorder / UniqueProperty 13. Sim: libg's hit code (0xb750cc..) calls the realm entry 0xb58214 for both (hyper.c comment); has it.
- In the realm the two are cut off from everyone else for 8 s: no one else can hit them and they hit no one else; on the map both look invisible to the enemy, allies see their movement. [wiki-only] fandom. Sim: unknown (no host code reads realm state; isolation and the obs are not measured). [v68 table: confirmed, projectiles_logic DuelistUltiProjectile CustomUniquePropertyValue = 160 (8 s)]
- Neither can use Super, gadgets or hypercharge in the realm; the enemy can still attack; neither charges a super there. [wiki-only] fandom (15/08/23, 27/02/24). Sim: unknown.
- Ends early if either dies; if a third party kills one, the other stays until the timer ends. [wiki-only] fandom. Sim: unknown.
- Cordelius is faster and reloads faster in the realm (now +10 % / +20 %). [confirmed] official + noff (older 20/30). Sim: unknown (no data column, no host code found).
- Hypercharged: the realm target is slowed. [community] noff + fandom. Sim: has it with a guessed 30 % (hyper.c hyper_realm_enter, REALM_SLOW).
- Mushroom Kingdom star power: 3 mushrooms in the realm, heal or damage on pickup. [community] noff + fandom. Sim: libg reads it (star_audit.LIVE). [v68 table: confirmed, cards Duelist_unique_2 Value = 3]

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status + evidence | same as another rule? |
|---|---|---|---|---|---|
| Shadow Realm duel | 8 s isolation of one target with him | aimed shot (through walls) | target alone-able and weaker in a duel: hp < 60 % or a long-range brawler, within 9 tiles; or to pull a carry out of a team fight | unknown: libg entry runs, isolation not measured | own rule |
| realm buffs | +10 % speed, +20 % reload in the realm | passive in realm | (automatic: fight inside) | unknown: no column or host code | own rule |
| shoot through walls | super ignores walls | aimed shot | target behind a wall within 9 tiles | has: table PassesEnvironment | own rule |
| proximity super charge | 6.75 %/s per enemy within 6 tiles | passive (area) | hover 4-6 tiles from enemies | has: superfix_status.c | same as Buzz's proximity charge (same area type, radius, rate) |
| Comboshrooms | 2nd mushroom +20 % on the same target | aimed shot | fire at a single target, not into a crowd | has: libg | own rule (build choice) |

Rule sketches
- cordelius_realm_pick: super ready, target within 9 tiles (walls ignored), target hp <= own hp or target class sniper/thrower, no third enemy within 4 tiles of me -> super ("cordelius: 1v1 in the realm").
- cordelius_realm_fight: in the realm -> keep 3-5 tiles, fire both mushrooms at the one target ("cordelius: realm duel").
- cordelius_hover: super not full, enemy 4-6 tiles -> keep distance ("cordelius: proximity charge").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| realm speed / reload buff | not found in data or host | +10 % / +20 % | official notes Oct/Nov 2025 | med | unknown (server code; needs a measurement) |
| hypercharged realm slow | 30 % (guess) | slow, amount unknown | noff, fandom | low | superfix guess |
| hypercharge stats | 20 / 5 / 5 % | 24 / 25 / 5 % (2024 copy) | fandom | low | unknown (source likely stale, 28/10/25 change) |

## 6. Planner note
super_role: utility (primary: isolate one enemy for a duel) and finisher (pull a low enemy away from help). Why: the super deals no damage and moves no one on the map; its value is a forced 1v1 with buffs.

## 7. Gaps
- Range, reload, HP: no live number in any source tried; table only.
- Realm isolation in the sim (can others hit them? does the obs hide them?), the no-super/no-gadget rule, the early end, and the realm buffs: measure with status_check-like scenes.
- Whether the sim stops the trait charge while in the realm.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Cordelius - fandom (stored copy): 2 mushrooms, 700 (Apr 2024), realm 8 s and rules, trait 6 tiles, history to 25/06/24.
2. https://www.noff.gg/brawl-stars/app/brawler/cordelius - noff (stored copy): realm 8 s, +20 % / +30 % (older), Mushroom Kingdom 800, Comboshrooms 30 % (older).
3. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-october-2025 - official (24 Nov 2025): realm speed 20 -> 10 %, reload 30 -> 20 % (12 Nov), Comboshrooms 30 -> 20 %, 2nd mushroom 2080 -> 1920.
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026, .../release-notes-june-2026/, .../release-notes-august-2026 - official: no Cordelius balance line.
5. https://seemeta.com/en/brawl-stars/balance-changes - seemeta: no Cordelius entry Feb-Sep 2026.
6. https://seemeta.com/en/brawl-stars/brawlers/cordelius - failed (card cut off in both parts).
7. Local: /home/user/bsrl-game/assets/csv_logic (skills, projectiles_logic, area_effects_logic, characters); bsrl-sim engine/native/loader/hyper.c (realm slow), superfix_status.c; notes/issue47.md, notes/issue20.md, notes/desc_audit.md; /mnt/project-files/.task-notes/hyper5/b.md.

SUMMARY | Cordelius | Duelist | values confirmed=8 unconfirmed=12 | behaviours confirmed=0 single-source=0 no-source=0 | custom rules=5 (sim has=3 wrong=0 missing=0 unknown=2) | mismatches high=0 med=1 low=2 | top: realm speed/reload buff not found in the sim
