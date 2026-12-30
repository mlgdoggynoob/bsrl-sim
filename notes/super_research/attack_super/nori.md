# Nori (codename KatanaKid; table display name "Katanakid" is a placeholder): main attack and super

Nori was released in the 3 Aug 2026 update ("RELEASE NOTES JUNE 2026", Legendary Assassin), so the tables hold his launch
numbers. His 1 Sep 2026 nerfs (HP, slash damage, Sushi Snack), the 16 Sep 2026 maintenance (charge time, hypercharge rate)
and the 11 Nov 2026 fish nerf all came after build 68.278.1.

## 1. Identity
- Live name Nori (character row ItemName katanakid, icon hero_icon_nori, VO Nori_*); codename KatanaKid; class Assassin; rarity Legendary [confirmed: official June 2026 notes + seemeta].
- HP: live 3500 lvl 1 / 7000 lvl 11 (1 Sep 2026: "Health reduced from 3,800 to 3,500"); sim 3800. Mismatch [confirmed: official + seemeta].
- Move speed: live 855 (seemeta, unit as theirs); sim 820 u/s = 2.73 tiles/s ("very fast" tier). [community: seemeta only] [v68 table: different, characters KatanaKid Speed = 820 (2.73 tiles/s); seemeta's own ~+4 % speed scale (820 x 1.04 = 853); likely not a real change]
- Playstyle: melee slasher with a hold-to-charge rod cast that pulls him to walls or brawlers; a dive super whose area grows with the fish he caught.
- Table: LockedForChronos=true, but his unlock card is enabled, so he is in the sim pool (.task-notes working notes).

## 2. Main attack: Fishing Fury
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| slash damage | 1000 / 2000 (since 1 Sep 2026) | 1100 (KatanaKidWeaponSlash) | no | [confirmed] official Aug 2026 notes ("1100 to 1000") + seemeta table |
| slash range | not given | 11 / 3 = 3.67 tiles, Spread 260 (wide arc) | ? | [unconfirmed: tried seemeta, esports.gg, official] [v68 table: table only, skills KatanaKidWeaponSlash CastingRange / Spread = 11 (3.67 tiles), Spread 260] |
| reload | 0.1 s | RechargeTime 100, MaxCharge 1, Cooldown 300 ms | yes | [confirmed] seemeta + table |
| charged cast damage | not given | 720 (KatanaKidWeaponRanged / FullChargeRanged) | ? | [unconfirmed: tried seemeta, esports.gg, official] [v68 table: table only, skills KatanaKidWeaponRanged / KatanaKidWeaponFullChargeRanged Damage = 720 (1440 lvl 11)] |
| charged cast range | "longer charge casts farther"; seemeta range 8.33 tiles | CastingRange 8 -> MaxCastingRange 24 = 2.67 -> 8 tiles | close | [community] seemeta (8.33) vs table 8.0 [v68 table: different, skills KatanaKidWeaponRanged MaxCastingRange = 24 (8 tiles); CastingRange 8 (2.67 tiles) min; seemeta 8.33 = 25, may be its rounding or a later change] |
| charge time | +25 % on 16 Sep 2026 | component Brawler_KatanaKid Values 10 / 4 (unit unknown) | after build | [wiki-only] official maintenance note (no base number) [v68 table: table only, character_components_logic Brawler_KatanaKid Values = 10 / 4 / 300 / 720] |
| cast projectile | not given | KatanaKidProjectile speed 4000 u/s, Radius 130, UniqueProperty 18 | ? | [unconfirmed: tried official, esports.gg] [v68 table: table only, projectiles_logic KatanaKidProjectile Speed / Radius / UniqueProperty = 4000 (13.3 tiles/s), 130, 18] |
| fish per hit | main-attack hits catch fish | trait Nano_Nori_Fish +1 (NanoPower only); character UniqueProperty 81, values 20 / 100 | unknown | [confirmed] official June 2026 notes; sim counter unknown |

How it works
- Tap: a wide melee slash forward, can move while slashing. [confirmed] official ("slashes forward") + table (Spread 260, CanMoveAtSameTime). Sim: libg attack code.
- Hold: charging casts the rod (a fast thin projectile); a longer charge casts farther. [confirmed] official + table (UseHoldAim, skill swap to KatanaKidWeaponRanged / FullChargeRanged via Brawler_KatanaKid). Sim: missing (no hold-aim or skill-swap path in the host or env: grep finds no UseHoldAim / SkillChangeType handling; the bot only taps).
- The cast pulls Nori to the wall or brawler it hits, dashing through brawlers and damaging them; at max charge he jumps over walls. [confirmed] official + esports.gg. Sim: missing (needs the cast above; UniqueProperty 18 has no host code).
- Main-attack hits on brawlers catch fish (used by the super and Sushi Snack). [confirmed] official + esports.gg. Sim: unknown (gadget.c: "fish count not in the host").
- Walls block the slash; breaks nothing. [unconfirmed: tried official, esports.gg]. Sim: libg default.

## 3. Super: Catch of the Day
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1250 / 2500 | 1250 (KatanaKidUlti, KatanaKidUltiDamage) | yes | [confirmed] seemeta + table |
| range (dive length) | not given | CastingRange 20 = 6.67 tiles, ChargeType 11 (jump), ChargeSpeed 5000 | ? | [unconfirmed: tried seemeta, esports.gg, official] [v68 table: table only, skills KatanaKidUlti CastingRange / ChargeType / ChargeSpeed = 20 (6.67 tiles), 11, 5000] |
| radius | not given | 700 = 2.33 tiles | ? | [unconfirmed: tried same] [v68 table: table only, area_effects_logic KatanaKidUltiDamage Radius = 700 (2.33 tiles)] |
| delay before the hit | "after a short delay" | warning area 800 ms, then damage area 600 ms | plausible | [wiki-only] official text; number table only [v68 table: table only, area_effects_logic KatanaKidUltiWarning / KatanaKidUltiDamage TimeMs = 800 / 600] |
| hidden time | not given | KatanaKidHide 27 ticks = 1.35 s: 100 % shield, CC immune, attack immune, full invisibility, no control | ? | [unconfirmed: tried official, esports.gg] [v68 table: table only, status_effects_logic KatanaKidHide DurationTicks = 27 (1.35 s)] |
| size per fish | +5 % | trait KatanaKidUltiAreaSizeBoost 5 (stackable) | yes | [confirmed] official + table |
| damage per fish | +4 % at launch, 3 % since 11 Nov 2026 | not in a column (server / component) | after build | [confirmed] official June + Nov 2026 notes |
| hypercharge | rate 50 -> 28 (16 Sep 2026); none listed at launch | no KatanaKid_overcharge card (super_audit hyper_owner None); OverchargeChargeMul 30 | missing | [wiki-only] official Sep maintenance [v68 table: different, characters KatanaKid OverchargeChargeMul = 30; no KatanaKid_overcharge card in v68; hypercharge and rates come from 16 Sep 2026 notes, after the build] |

How it works
- Nori jumps to the aim point, goes under water (hidden, untouchable, no control), then bursts out and hits the area after a short delay. [confirmed] official text + table (KatanaKidUltiWarning -> KatanaKidHide self status -> chain KatanaKidUltiDamage). Sim: has the landing area (env.c charge_end spawns AreaEffect2AtEndOfCharge, comment names Nori); the hide status comes from libg's StatusEffect area apply, unmeasured.
- The jump goes straight over walls. [unconfirmed: tried official]. Sim: jumps (ChargeType 11) go straight over walls (notes/history/issue46_b34.md).
- The super uses up all fish; each fish adds 5 % size and 4 % (now 3 %) damage. [confirmed] official. Sim: unknown, likely missing (no fish count in the host).
- During the jump the sim also hits every enemy within 250 u of his path for the skill Damage (env.c charge_contact_tick skips only types 16 and 22). Live: damage only at the burst [wiki-only: official text]. Sim: has wrong (possible double hit near the landing point); needs measurement.
- Aug 4 2026 fix: the super is no longer cancelled if cast while dashing. [confirmed] official. Sim: unknown.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status + evidence | same as another rule? |
|---|---|---|---|---|---|
| tap slash | fast wide melee hit every ~0.3 s | aimed shot (melee) | target <= 3.5 tiles | has (table; 1100 vs live 1000) | own rule (no shotgun falloff) |
| charged rod pull | cast up to 8 tiles, pull to the wall / brawler hit, damage through | dash (hold aim) | gap-close to a target 4-8 tiles; escape by casting at a far wall; full charge to jump a wall | missing: no hold-aim in host / env | close to dash_escape but aimed at a wall or brawler: own rule |
| fish stacks | hits store fish; super spends them | stacking | super when fish high or target low | unknown: fish count not in host (gadget.c) | own rule |
| dive super | hidden and invulnerable ~1.35 s, then 2.33-tile burst | area (jump) | dodge a burst (hp < 40 %, big damage incoming) or land on 2+ enemies within 6.7 tiles | has wrong: end area right, jump path also deals contact damage (env.c) | super_engage-like but also a defensive dodge: own rule |
| His Mother's Son | +20 % speed 1 s on a main-attack hit | star power | chase after a hit | missing: card off (desc_audit KatanaKid_unique_2) | own rule |
| Big Haul | super hit catches 3 fish | star power | super into groups | missing: card off | part of the fish rule |
| Fish net | 800 dmg + 1.25 s root, first brawler hit | gadget (shot) | target 4-7 tiles, before a slash dash | has: gadget kind SHOT (desc_audit KatanaKid_FishNet) | own rule |

Rule sketches
- nori_slash: target <= 3.5 tiles -> slash ("nori: melee range").
- nori_rod_pull: target 4-8 tiles, hp advantage -> hold cast at target ("nori: pull in"); hp < 35 % and a wall 5-8 tiles away from enemies -> cast at the wall ("nori: rod escape").
- nori_dive_dodge: super ready, hp < 40 %, enemy burst expected (enemy super ready within 5 tiles) -> super away ("nori: hide under water").
- nori_dive_group: super ready, 2+ enemies within 2.3 tiles of a point <= 6.7 tiles away, or fish >= 5 -> super there ("nori: big catch").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| charged rod cast / pull / wall jump | absent (tap slash only) | core of the kit | official June 2026 notes; host grep | high | host gap (hold-aim skill swap not modelled) |
| HP | 3800 | 3500 | official Aug 2026 notes (1 Sep) | med | patch after 68.278.1 |
| slash damage | 1100 | 1000 | official Aug 2026 notes (1 Sep) | med | patch after 68.278.1 |
| jump contact damage | Damage to enemies within 250 u of the jump path | burst only | env.c charge_contact_tick | med | host bug (superfix guess) |
| fish stacking (size / damage) | not modelled | +5 % size, +3 % damage per fish | official; gadget.c | med | host gap |
| hypercharge | none | exists (rate 50 -> 28, 16 Sep 2026) | official Sep maintenance | low | patch after 68.278.1 |
| max charge time | build value | +25 % (16 Sep 2026) | official | low | patch after 68.278.1 (and hold aim absent) |
| damage per fish | 4 % (if any) | 3 % (11 Nov 2026) | official Nov 2026 | low | patch after 68.278.1 |
| Sushi Snack cooldown, gadget | not usable | 18 s (from 12 s) | official; gadget.c | low | host gap + patch after build |
| move speed | 820 | 855 (seemeta) | seemeta | low | unknown (site scale?) |

## 6. Planner note
super_role: engage_dash (primary), escape_dash (the hidden dive dodges damage). Why: a 6.7-tile jump that ends in a 2.33-tile burst; the 1.35 s invulnerable hide also works as a defensive dodge. roles.py gives Charge on an assassin engage_dash; avoid_brawl applies (range 3.67 <= 4) though he is himself a brawler up close.

## 7. Gaps
- Live numbers for slash range, charged cast damage / range / charge time, dive range, radius, hide time: no source gave them; table only.
- Measure in the sim: does the jump hit enemies on its path; is KatanaKidHide applied (invulnerable, invisible); is any fish counter kept by libg's Brawler_KatanaKid component.
- Whether live Nori had a hypercharge at the 3 Aug release (release notes list none; the 16 Sep note changes a rate).

## 8. Sources
1. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official, 3 Aug 2026: Nori's kit, gadgets, star powers, Aug 4 fixes.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official, 1 Sep 2026 + 16 Sep maintenance: HP, slash, Sushi Snack, charge time, hypercharge rate.
3. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026: damage per fish 4 % -> 3 %.
4. https://seemeta.com/en/brawl-stars/brawlers/nori - community (Dec 2026): stats by level, speed 855, range 8.33, reload 0.1 s.
5. https://seemeta.com/en/brawl-stars/balance-changes - community: Sep 2026 changes.
6. https://esports.gg/news/mobile/nori-brawl-stars-guide/ - guide (stored copy, ~Jul 2026): attack / super mechanics, fish +5 % / +4 %.
7. Failed: https://www.noff.gg/brawl-stars/brawler/nori, https://www.lootbar.com/blog/en/brawl-stars-nori-guide-lb.html (client_error); no fandom page found by search.
8. Local: csv_logic (characters, skills, projectiles_logic, area_effects_logic, status_effects_logic, character_components_logic, traits, accessories); bsrl-sim env.c (charge_contact_tick, charge_end), gadget.c header, notes/desc_audit.md, notes/history/issue46_b34.md, notes/issue47.md, super_audit.py.

SUMMARY | Nori | KatanaKid | values confirmed=7 unconfirmed=11 | behaviours confirmed=0 single-source=0 no-source=0 | custom rules=7 (sim has=2 wrong=1 missing=3 unknown=1) | mismatches high=1 med=4 low=5 | top: charged rod cast (pull, wall jump) absent; sim Nori only taps the slash
