# Emz (codename Mummy): main attack and super

Build window of the sim's tables (this batch): Leon 3300 HP (12 May 2026) and Gray 1280 damage (3 Aug 2026) are in,
the 1 Sep 2026 changes are not: 68.278.1 is from Aug 2026.

## 1. Identity
- Live name Emz; codename Mummy; class Controller (since 28/02/23, liquipedia); rarity Epic [community: fandom stored copy].
- HP: live 3900 lvl 1 / 7800 lvl 11 (seemeta, 2026-12); sim 3900. Match [confirmed] (fandom's 3600 is a stale copy).
- Move speed: seemeta lists 750; sim 720 (normal). [unconfirmed: one source; fandom and liquipedia give no number] [v68 table: different, characters Mummy Speed = 720 (2.4 tiles/s); seemeta uses its own scale (~+4 %, see El Primo 770 vs 800).]
- Playstyle: mid-range zoner; a slow, wide spray that lingers and ticks, strongest against enemies that stay in it; Super is
  a damaging, slowing cloud around her for 5 s.

## 2. Main attack: Spray
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per tick | 560 / 1120 | 560 (MummyWeapon Damage) | yes | [confirmed] seemeta + table (liquipedia 1040, fandom 520 are older) |
| range | 6.67 tiles | 20 / 3 = 6.67 | yes | [confirmed] liquipedia + seemeta + table |
| reload | 2.0 s | 2000 ms | yes | [confirmed] fandom + liquipedia + seemeta + table |
| ammo | not given | 3 | ? | [unconfirmed: tried fandom, liquipedia, seemeta] [v68 table: table only, skills MummyWeapon MaxCharge = 3] |
| projectiles per shot | one cloud (5 projectiles, one damages each target) | NumBulletsInOneAttack 5, DamageOnlyWithOneProj | yes | [confirmed] table + gadget.c note (Acid Spray dealt 5x until fixed) |
| spread | 40 deg | Spread 80 | not flagged (units) | [wiki-only] liquipedia [v68 table: confirmed, skills MummyWeapon Spread = 80; matches if the source quotes the half-angle (table Spread is the full fan in degrees, gadget_check.py); same 2:1 for 7 brawlers] |
| projectile speed | 1500 | 1500 u/s = 5 tiles/s | yes | [confirmed] liquipedia + table |
| width | 1.33 tiles | Radius 200 (1.33-tile wide), ScaleStart 35 -> ScaleEnd 125 % | yes | [confirmed] liquipedia + table |
| tick interval | every 0.5 s | DamagesConstantlyTickDelay 7 (unit unclear: 7 ticks = 350 ms?) | ? | [wiki-only] fandom; sim needs measurement [v68 table: different, projectiles_logic MummyProjectile DamagesConstantlyTickDelay = 7 (350 ms at 20 ticks/s); Unit of the column unconfirmed; needs a measurement.] |
| ticks by distance | near 1, middle 3, far end 2 | not a column (follows from speed + lingering) | ? | [wiki-only] fandom [v68 table: not in tables; Ticks per distance is a result of speed, TravelType 1 and tick delay, not a column.] |
| hits to charge super | about 10 ticks (was 8) | UltiChargeMul 72 | not comparable | [confirmed] official notes Feb 2026 |

How it works
- A slow cloud of spray that travels out, pierces enemies and lingers near the end of its range, damaging every target inside on each tick. [confirmed] fandom + table (PiercesCharacters, TravelType 1, DamagesConstantlyTickDelay). Sim: has it (libg runs the projectile flags; Emz attack deals damage in the superfix audit, .task-notes/hyper5/f.md).
- Damage per attack grows with distance because far targets sit in the cloud for more ticks; a target hugging her takes about one tick. [wiki-only] fandom. Sim: should follow from the same flags; not measured.
- Each target is hit by one projectile of the 5-projectile volley only. [confirmed] table DamageOnlyWithOneProj + bsrl-sim gadget.c (same rule applied to her Acid Spray gadget). Sim: has it for the main attack (libg).
- Blocked by walls (only the Acid Spray gadget goes through). [confirmed] fandom + official June 2026 bug fix ("main attack damaging enemies through walls" with a NanoPower). Sim: libg default.
- Can move while attacking. [unconfirmed: tried fandom]. Sim: table CanMoveAtSameTime.
- Bad Karma star power: each tick on the same target +25 %. [confirmed] fandom + desc_audit card text. Sim: missing (Mummy_unique "off", values not decoded).

## 3. Super: Caustic Charisma
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| radius | 5.67 tiles | MummyUltiArea Radius 1700 = 5.67 | yes | [confirmed] liquipedia + table |
| duration | 5 s | TimeMs 5000 | yes | [confirmed] liquipedia + table |
| damage | 240 / 480 per second | Damage 240, Type Dot | yes | [confirmed] fandom + liquipedia + seemeta + table |
| slow | "slows enemies" (no number) | MummyUltiAreaSlow: -350 u/s absolute (720 -> 370), 21 ticks, refreshed every 2 ticks | ? | [unconfirmed: tried fandom, liquipedia, seemeta] [v68 table: table only, status_effects_logic MummyUltiAreaSlow SpeedReduceAbsolute = 350; DurationTicks 21; area StatusEffectTickInterval 2] |
| aim / range | none, centred on Emz | no CastingRange | yes | [confirmed] fandom + table |
| Hype heal | 624 /s per enemy inside (lvl 11) | card off | missing | [wiki-only] seemeta (fandom 576 older) [v68 table: confirmed, cards Mummy_unique_2 Value = 8 (% of max HP: 7800 x 8 % = 624 lvl 11)] |
| hypercharge | stuns enemies pushed against a wall (fixed 11 Nov 2026) | MummyOverchargedProjectile rows | ? | [wiki-only] official Nov 2026 bug fix |

How it works
- A cloud around Emz that moves with her, damages enemies inside every second and slows them. [confirmed] fandom + liquipedia + table. Sim: has the damage (superfix.c rebuilds AreaBuff areas and makes them follow the owner); the slow is a status of the Dot area through libg's area enemy call, likely applied by the mover (status_movement), not measured.
- She keeps attacking and moving while it runs. [wiki-only] fandom. Sim: table CanMoveAtSameTime.
- Cannot be interrupted by stuns, pulls or knockback once cast. [wiki-only] fandom. Sim: unknown (the area lives 5 s regardless; nothing cancels it).
- Hype: she heals per enemy brawler inside (not pets). [wiki-only] fandom + seemeta. Sim: missing (Mummy_unique_2 "off").

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status + evidence | same as another rule? |
|---|---|---|---|---|---|
| lingering spray, best at mid/far range | more ticks on far targets | aimed shot, area | keep the target at 3.5-6.67 tiles; back off from anyone within 2.5 tiles | has (libg flags), tick rate unmeasured | close to snipe_band but a 3.5-6.67 band: own rule |
| volley hits once | 5 projectiles, one damage per target | aimed shot | (no decision) | has (libg) | own rule (no action) |
| slow + damage aura | 5.67-tile cloud for 5 s around her | area (self-centred) | enemies within 4 tiles, esp. melee / assassins diving her; hold vs throwers | has damage; slow likely, unmeasured | own rule (README "slow: area around me") |
| Bad Karma | +25 % per consecutive tick | stacking passive | keep enemies inside the spray | missing (card off) | own rule |
| Hype | heal per enemy in the super | passive | super when 2+ enemies near and hp < 60 % | missing (card off) | heal_self-like, area delivery: own rule |
| super not interruptible | stuns do not cancel the cloud | super property | cast before a stun-heavy enemy closes | unknown | own rule |

Rule sketches
- emz_spray_band: target 3.5-6.67 tiles -> attack; target < 2.5 tiles and no super -> step back to 4 tiles ("emz: lingering spray band").
- emz_cloud: super ready and (enemy within 4 tiles, or a melee / assassin within 5 tiles) -> super, then kite at 3-5 tiles so it stays inside ("emz: slow aura").
- emz_hype: Hype equipped, super ready, 2+ enemies within 5 tiles, hp < 60 % -> super ("emz: heal from cloud").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Bad Karma / Hype star powers | off | live | desc_audit, fandom | med (Hype changes when she can fight up close) | host: card kinds not implemented |
| move speed | 720 | 750 (seemeta only) | seemeta | low | unknown (one source; may be a site scale) |
| tick interval | DamagesConstantlyTickDelay 7 (unit unclear) | 0.5 s | fandom | low (unconfirmed) | units / unknown: measure |
| super slow applied | not measured | slows | fandom, liquipedia | med if missing | unknown |

## 6. Planner note
super_role: zone (primary), utility (slow to stop a dive). Why: the super is a self-centred damage-and-slow field, best used to deny space around her.

## 7. Gaps
- Slow amount live (table gives -350 u/s absolute); whether the sim applies MummyUltiAreaSlow to enemies: measure speed of an enemy in the cloud.
- Tick interval of the spray in the sim (350 ms or 500 ms) and total damage at 2 / 4 / 6 tiles.
- Super charge per tick (official "about 10 hits") vs sim UltiChargeMul 72: count ticks to a full super.
- Move speed 720 vs 750: no second source.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Emz - fandom (stored copy, history to 01/03/22): mechanics, ticks by distance, 0.5 s tick.
2. https://liquipedia.net/brawlstars/Emz - liquipedia (stored copy, history to 24/10/23): range, width, spread, speed, super radius / duration / damage.
3. https://seemeta.com/en/brawl-stars/brawlers/emz - seemeta (read 2026-12-07): HP 3900, 560, speed 750, Hype 624.
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 - official (31 Mar 2026): super charge about 10 hits (from 8); gadget changes.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official (3 Aug 2026): wall bug fix.
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official (11 Nov 2026): hypercharged super wall-stun fix.
7. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/, .../release-notes-august-2026 - official: Brawl Arena-only Emz changes (not relevant).
8. Local: /home/user/bsrl-game/assets/csv_logic (characters, skills, projectiles, area_effects, status_effects); bsrl-sim notes/desc_audit.md, notes/issue47.md, engine/native/loader/superfix.c, gadget.c, superfix_status.c; /mnt/project-files/.task-notes/hyper5/f.md.

SUMMARY | Emz | Mummy | values confirmed=11 unconfirmed=7 | behaviours confirmed=0 single-source=0 no-source=0 | custom rules=6 (sim has=3 wrong=0 missing=2 unknown=1) | mismatches high=0 med=2 low=2 | top: Bad Karma and Hype star powers are off in the sim
