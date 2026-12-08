# Willow (codename Puppeteer), batch 21

## 1. Identity
- Live name Willow (table display "Willow", TID_PUPPETEER), codename Puppeteer, class controller (table ClassArchetype;
  the fandom copy names no class), rarity Mythic [wiki-only: S1].
- HP: sim Hitpoints 3300 lvl 1 (6600 lvl 11; the hyper probe saw 6600, .task-notes c5). Live: 3300 -> 3600 in the
  16 Sep 2026 balance changes [confirmed: S2 official, its "from" value equals the table]. Fandom copy still 2800 (05/09/23): stale.
- Move speed: sim Speed 720 = 2.4 tiles/s ("normal") [unconfirmed: tried S1, no speed given]. [v68 table: table only, characters Puppeteer Speed = 720 (2.4 tiles/s)]
- Playstyle: mid-range thrower who lobs poison lanterns over walls, then takes over a high-HP enemy with Hex and walks
  it into its own team (or into gas / water) while her real body hides.

## 2. Main attack: Lantern's Curse
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per tick | not stated on S1 | PuppeteerPoison status Damage 400 (lvl 1, ScaleWithUpgrades) = 800 lvl 11 | ? | [unconfirmed: tried S1, S2-S6] [v68 table: table only, status_effects_logic PuppeteerPoison Damage = 400 (800 lvl 11)] |
| ticks | 3 ticks over 3 s (S1) | DurationTicks 40, TriggerRate 20, TriggerOnFirstTick: ticks at 0 / 1 / 2 s | yes (3 ticks; S1's "3 s" vs 2 s span) | [confirmed: S1 + table] |
| first tick instant | yes since 30/03/23 | TriggerOnFirstTick TRUE | yes | [confirmed: S1 + table] |
| range | not stated | CastingRange 22 = 7.33 tiles | ? | [unconfirmed: tried S1] [v68 table: table only, skills PuppeteerWeapon CastingRange = 22 (7.33 tiles)] |
| reload | 1800 ms since 16 Sep 2026 (was 2000) | RechargeTime 2000 | no | [confirmed: S2 official] |
| ammo | not stated | MaxCharge 3 | ? | [unconfirmed: tried S1] [v68 table: table only, skills PuppeteerWeapon MaxCharge = 3] |
| splash radius | 2 tiles | PuppeteerPoison area Radius 600 = 2 tiles | yes | [confirmed: S1 + table] |
| puddle life | damages only on impact | area TimeMs 100 | yes | [confirmed: S1 + table] |
| projectile speed | "travels slowly" | 1750 u/s = 5.8 tiles/s, Indirect, Gravity 240 | yes (slow, lobbed) | [confirmed: S1 + table] |
| hits to charge super | 12 (30/03/23) | UltiChargeMul 85 | ? | [wiki-only: S1] [v68 table: not in tables; hits-to-super is a formula result; UltiChargeMul 85 matches notes] |

**How it works**
- Lobbed lantern (Indirect projectile) that flies over walls and lands at the aim point, shattering into a 2-tile
  splash [confirmed: S1 + table Indirect / Radius 600]. Sim: shipped projectile code, `thrown` = 1 in obs_v5.
- Every enemy in the splash gets a stacking poison status: 3 ticks, the first at once, then once a second; the ground
  does not keep damaging [confirmed: S1 + table TimeMs 100, TriggerOnFirstTick]. Sim: status store (superfix_status.c)
  applies stacking damage statuses; per-tick damage not measured here (sim: unknown).
- Poison ticks charge her super (status UltiChargePercent 100) [single-source (wiki-only): table only; S1 does not say]. Sim: unknown.
- The splash breaks decorations (area DestroysDecorations; S1 history "main attacks not breaking skulls" fixed 03/04/23)
  [single-source (wiki-only): S1 history + table]. Sim: shipped area code.
- No knockback, slow or heal cut on the normal attack [confirmed: S1 + table]. Sim: same.
- Love Is Blind star power: poisoned enemies reload 30 % slower [single-source (wiki-only): S1]. Sim: missing (notes/issue47.md
  Puppeteer_unique "no data-only hook").
- Spellbound gadget: next lantern deals its poison at once plus a bonus (480 per S1 history; card text 600)
  [single-source (wiki-only): S1, numbers conflict]. Sim: gadget card exists (desc_audit row 23000563), effect not checked.

## 3. Super: Hex
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| range | 8.33 tiles (06/06/23) | CastingRange 25 = 8.33 tiles | yes | [confirmed: S1 + table] |
| control time | 4 s | PuppeteerUltiProjectile CustomUniquePropertyValue 80 ticks = 4 s (UniqueProperty 12) | yes (read as ticks) | [confirmed: S1 + table] |
| early end | target below 30 % HP, or Willow defeated | not on card | ? | [wiki-only: S1] [v68 table: confirmed, cards Puppeteer_ulti Value2 = 30] |
| Willow's shield while controlling | 25 % (06/06/23) | not on card | ? | [wiki-only: S1] [v68 table: not in tables; no damage-reduction field for Willow in statuses, traits or characters; Puppeteer_ulti Value 50 is the desc's seconds field] |
| target heal on hit | to full HP | not on card | ? | [wiki-only: S1] |
| projectile speed / width | not stated | 4130 u/s, Radius 150 (half tile) | ? | [unconfirmed: tried S1] [v68 table: table only, projectiles_logic PuppeteerUltiProjectile Speed = 4130; Radius 150 (0.5 tiles)] |
| damage | none (1500 to spawnables) | Damage empty | yes for brawlers | [confirmed: S1 + table] |
| Obsession speed (star power) | +33 % for the controlled enemy | PuppeteerStarPowerTargetSpeedBoost 33 %, 80 ticks | yes | [confirmed: S1 + table] |

**How it works**
- Straight single tadpole shot; must hit an enemy brawler; walls block it (no PassesEnvironment) [single-source (wiki-only): S1 for the
  shot; wall rule from table only]. Sim: shipped projectile, super_audit class "works" (.task-notes c5).
- On hit: the target is healed to full and Willow drives it for 4 s: she moves it and fires its main attack, not its
  super or gadgets; controlled enemies do not charge their super [single-source (wiki-only): S1]. Sim: the client's possession link
  (char +0x1e4, timer +3284) is kept (superfix_moves.c 606); how the policy's inputs reach the controlled body is
  unknown (sim: unknown, needs a measurement).
- Willow's own body stands still and can be hit by third parties; she takes 25 % less damage; her death or the target
  dropping below 30 % HP ends the control [single-source (wiki-only): S1]. Sim: hyper probe "NC 6600 -> 3600 under fire while hex"
  (.task-notes c5), so her body is hittable; the 25 % shield not checked (sim: unknown).
- Hypercharge: her body takes no damage while hexing (probe: HC 6600 -> 6600 under fire) [single-source (wiki-only): repo probe only;
  S1 has no hypercharge]. Sim: has it.
- Mode rules: a controlled carrier cannot score in Brawl Ball; power cubes stay with the target in Showdown [single-source (wiki-only): S1].
  Sim: unknown.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| lobbed poison over walls | 3-tick stacking poison, 2-tile splash | aimed shot (thrown) | enemy 4-7.3 tiles away behind a wall or in a bush | has it (shipped code, Indirect) | own rule (thrower poke) |
| Hex mind control | take over an enemy for 4 s, heal it full | aimed shot | high-HP enemy (tank) >= 50 % HP within 8.3 tiles, near its mates or near gas / water; Willow herself out of sight | has it per super_audit; input path unknown | own rule |
| controlled-body play | walk the hexed enemy into its team, fire its attack at them; never let it drop under 30 % | summon-like control | during the 4 s | unknown | own rule |
| hide own body | her body is helpless while hexing | passive | before firing Hex: Willow in a bush or behind a wall, no enemy within 5 tiles | partial (body hittable in sim; shield unknown) | close to charge_cover, but different trigger |
| Love Is Blind reload cut | -30 % reload on poisoned enemies | passive | always | missing (issue47) | own rule |

Rule sketches
- lantern_lob: enemy 4-7.3 tiles, no clear line (wall between) or in a bush, ammo >= 1 -> lob at the enemy ("poison over the wall").
- hex_tank: super ready, enemy with the highest HP within 8.3 tiles and its HP >= 50 %, 2+ of its mates within 5 tiles of it,
  no other enemy within 5 tiles of Willow -> fire super ("Hex the tank into its team").
- hex_drive: while controlling -> move the hexed body toward its nearest mate and fire its attack; if its HP < 35 %, steer
  it into gas / water instead ("use the borrowed body").
- hex_hide: super ready and planning Hex -> first step into a bush or behind a wall ("hide the body before Hex").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| main attack reload | 2000 ms | 1800 ms | S2 (16 Sep 2026) | med | patch after 68.278.1 |
| health | 3300 lvl 1 | 3600 lvl 1 | S2 (16 Sep 2026) | med | patch after 68.278.1 |
| Love Is Blind / Obsession star powers | not applied | applied when equipped | notes/issue47.md | low (off by default) | host: no hook |

## 6. Planner note
- super_role: utility (mind control; acts like a temporary summon of the enemy's own brawler) plus zone denial from the
  poison lob. Why: Hex deals no damage; its value is removing an enemy from its team and turning it against them.

## 7. Gaps
- Per-tick poison damage live (400 lvl 1 / 800 lvl 11 from the table only); the 3 s vs 2 s span of the ticks.
- Whether the sim routes the policy's moves and shots to the hexed body (high if it does not: Hex would do nothing for
  the bot), and whether the target heals to full.
- The 25 % shield and the 30 %-HP early end in the sim: measure Willow's damage taken and control length.
- Range 7.33 tiles, ammo 3 and super charge (12 hits) are table / wiki only.
- Live 2025-2026 history before Sep 2026 (the 2800 -> 3300 HP raise is not in any source I could open).

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Willow - fandom (stored copy; history ends 23/04/24): attack, Hex rules, gadgets,
   star powers, history.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official, 1 Sep 2026
   (stored copy): Willow reload 2000 -> 1800, health 3300 -> 3600 (16 Sep maintenance).
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official, 3 Aug 2026: no Willow lines.
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 - official, 31 Mar 2026: no Willow lines.
5. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026: no Willow lines.
6. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ - official, 12 May 2026: Willow bug fixes only (Hex, Spellbound).
7. FAILED (body "Loading..."): release-notes-october-2025, release-notes-june-2025, release-notes-september-2025.
8. Game tables /home/user/bsrl-game/assets/csv_logic (skills, projectiles_logic, area_effects_logic, status_effects_logic,
   characters) and the sim card; repo notes/issue47.md, notes/desc_audit.md, superfix_moves.c, /mnt/project-files/.task-notes/hyper-wave4/c5.md.

SUMMARY | Willow | Puppeteer | values confirmed=11 unconfirmed=10 | behaviours confirmed=3 single-source=9 no-source=0 | custom rules=5 (sim has=2 wrong=0 missing=1 unknown=2) | mismatches high=0 med=2 low=1 | top: reload 2000 -> 1800 and HP 3300 -> 3600 (16 Sep 2026) not in table
