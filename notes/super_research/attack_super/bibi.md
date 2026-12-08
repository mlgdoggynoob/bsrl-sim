# Bibi (codename Baseball), batch 9

## 1. Identity
- Live name Bibi, codename Baseball, class tank, rarity Epic [confirmed: S1 + S3].
- HP: live 5000 lvl 1 / 10000 lvl 11 = sim Hitpoints 5000 [confirmed: S3 + sim table]. (Fandom stored copy still says
  4200: a 2021 value, stale.)
- Move speed: sim 820 (very fast, 2.73 tiles/s); fandom 820 since 7/4/20 [confirmed: S1 + sim table]. seemeta lists 855
  (its own scale, about +4 % on every brawler: Bo 720 -> 750, Chuck 770 -> 800), so not a mismatch.
- Playstyle: fast melee tank that swings a bat in a wide arc; when her Home Run bar is full the next swing knocks
  enemies back; the super is a long bouncing bubble that pierces and re-hits.

## 2. Main attack: Three Strikes
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per swing | 1400 / 2800 | Damage 1400 | yes | [confirmed: S3 + sim] |
| range | 3.67 tiles | CastingRange 11 = 3.67 tiles | yes | [confirmed: S3 + sim] |
| reload | 0.8 s | RechargeTime 800 | yes | [confirmed: S3 + sim] |
| ammo | 3 | MaxCharge 3 | yes | [confirmed: S1 + sim] |
| projectiles | none (melee swing) | no Projectiles, melee | yes | [confirmed: S1 + sim card] |
| arc | 150 degrees | Spread 300 | ? | [wiki-only: S1] (spread units unclear) [v68 table: confirmed, skills BaseballWeapon Spread = 300; matches if the source quotes the half-angle (table Spread is the full fan in degrees, gadget_check.py); same 2:1 for 7 brawlers] |
| attack time | 1.3 s for the swing | ActiveTime 700, MsBetweenAttacks 600 | differs? | [wiki-only: S1, 2019 text] [v68 table: different, skills BaseballWeapon ActiveTime = 700 (0.7 s); MsBetweenAttacks 600; 700+600 = 1300 only as a sum; live text is from 2019] |
| knockback strength | "knocks back" (no number) | ChargePushback 200 (host formula 6 x 200 = 1200 u) | ? | [unconfirmed: tried S1, S3] [v68 table: table only, skills BaseballWeapon ChargePushback = 200] |
| Home Run bar fill | 2 s after all 3 ammo are full | bar type 0xb (bar_fix.c) | ? | [wiki-only: S1] [v68 table: not in tables; no 2 s / 40-tick bar-fill field found; Brawler_Baseball component only has Values=100; bar logic is client/host code] |
| super charge rate | 90 (was 100, 30 Mar 2026) | UltiChargeMul 90 | yes | [confirmed: S4 + sim] |
| hypercharge rate | 40 (was 50, 30 Mar 2026) | not on card | ? | [wiki-only: S4] [v68 table: confirmed, characters Baseball OverchargeChargeMul = 40] |

**How it works**
- A short melee swing in a wide 150-degree arc in front of her; she can move while swinging [single-source (wiki-only): S1]. Sim: shipped
  weapon code (melee, CanMoveAtSameTime true).
- Home Run bar: fills (2 s) once all three ammo bars are full; the next swing then knocks every hit enemy back, with the
  same damage [single-source (wiki-only): S1]. Sim: the bar exists (bar_fix.c mirrors the client's type 0xb for UniqueProperty 0x45); the
  knockback is shaky: the attack audit listed "Bibi push" as partial (.task-notes hyper5/att.md) [unconfirmed: needs a
  host probe].
- Hits slightly easier at very close range (11/6/19 buff) [single-source (wiki-only): S1]. Sim: unknown.
- Hits the same frame for all enemies in the arc; no pierce limit, no falloff, no status [single-source (wiki-only): S1]. Sim: same data.
- Walls: a melee swing; does not break walls [unconfirmed: tried S1].
- Hypercharge bug fix (13 May 2026): Bibi no longer triggers 3 hits from 1 ammo while hypercharged [confirmed: S5
  official]. Before the build, so the build has the fix (sim: unknown).

## 3. Super: Spitball
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per hit | 900 / 1800 | Damage 900 | yes | [confirmed: S1 + S3 + sim] |
| projectile speed | ? | 3000 u/s = 10 tiles/s | ? | [unconfirmed: tried S1, S3] [v68 table: table only, projectiles_logic BaseballUltiProjectile Speed = 3000 (10 tiles/s)] |
| ball radius | ? | Radius 250 (0.83 tile) | ? | [unconfirmed: tried S1, S3] [v68 table: table only, projectiles_logic BaseballUltiProjectile Radius = 250 (0.83 tile)] |
| lifetime | 5 s | CastingRange 120 = 40 tiles of travel (= 4 s at 10 tiles/s) | close | [wiki-only: S1] [v68 table: different, skills BaseballUlti CastingRange = 120 (40 tiles = 4 s at 3000 u/s); no lifetime field on the projectile; 4 s is derived from range and speed] |
| re-hit delay on one target | "can hit the same target multiple times" | DamagesConstantlyTickDelay 10 ticks (500 ms) | ? | [wiki-only: S1] [v68 table: table only, projectiles_logic BaseballUltiProjectile DamagesConstantlyTickDelay = 10 (500 ms)] |
| pierce | yes | PiercesCharacters true | yes | [confirmed: S1 + sim] |
| bounce off walls | yes | IsBouncing true | yes | [confirmed: S1 + sim] |

**How it works**
- A straight bubble-gum ball that flies far, bounces off walls, passes through enemies and can hit the same enemy again
  on a later pass; it vanishes after 5 s; a second super does not cancel the first ball [single-source (wiki-only): S1]. Sim: projectile
  flags match (IsBouncing, PiercesCharacters, DamagesConstantlyTickDelay); super_audit marks it works [confirmed: S1 + sim].
- Host bug: on this host the ball ends on PayloadTrack tiles (a shooter standing on a track column: the ball never moves);
  the real game likely flies over them (.task-notes hyper5/f.md, super_audit.py track_spots) [unconfirmed: host finding,
  not checked live]. Survival651 has a track loop, so this hits the sim's own map.
- No knockback, no slow, no wall breaking [single-source (wiki-only): S1]. Sim: card has none.
- In Brawl Ball the super no longer uses the Home Run bar (2019) [single-source (wiki-only): S1]. Sim: n/a for showdown.
- Hypercharge: the ball splits when it hits an enemy ("Bibi's bouncing ball splits when hitting an enemy", card text)
  [confirmed: the game's own card text (desc_audit) + host hyper-desc check]. Sim: spawnfix.c reason-3 chain (merged f7e7980), hyper-desc split ok.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| Home Run knockback | full-bar swing knocks the target away | aimed shot (melee, charged bar) | enemy <= 3.7 tiles with bar full; push a diver off, or push a low enemy into gas / away from its team | has it wrong? (bar exists, audit "push partial") | own rule |
| wide melee arc | 150-degree swing, 3.67 tiles | aimed shot | enemy within 3.5 tiles; strafe while swinging | has it (shipped code) | own rule (melee version of point_blank) |
| bouncing piercing bubble | long ball, bounces, re-hits | aimed shot (super) | enemies in a corridor or behind walls; 2+ enemies on a line; finish low enemies at range | has it, except PayloadTrack tiles (host bug) | own rule |
| Home Run speed (star power) | +12 % speed while bar is full | passive | always when equipped | missing (issue47.md Baseball_unique) | own rule |
| Batting Stance (star power) | 20 % damage cut while bar is full | passive | keep the bar full while walking in | missing (issue47.md Baseball_unique_2) | own rule |

Rule sketches
- home_run_push: Home Run bar full and enemy <= 3.5 tiles (diver, or low hp near gas) -> swing at it ("Home Run knockback").
- hold_full_bar: 3 ammo, bar full, no enemy <= 3.7 tiles -> do not swing at air, walk in ("keep Home Run ready").
- bubble_corridor: super ready and enemy 4-15 tiles, path has walls to bank off or 2+ enemies on the line -> fire super
  ("Spitball bounces and pierces").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| super ball on PayloadTrack tiles | ball ends on the track tile | flies over (likely) | hyper5/f.md, super_audit.py | med | host bug |
| Home Run knockback | partial in the attack audit | knocks back on every full-bar swing | S1, hyper5/att.md | med | host bug / unknown |
| Home Run / Batting Stance star powers | not applied | +12 % speed / 20 % shield on full bar | S3, issue47.md | low | host: no hook |
| Home Run star power +damage (Buffie 20 -> 15 %) | not applied | applied | S5 | low | host: no hook |
| attack time | ActiveTime 700 ms | 1.3 s (2019 wiki text) | S1 | low | wiki stale (unknown) |

## 6. Planner note
- super_role: finisher (long-range piercing poke that re-hits), secondary zone (bouncing in narrow corridors). Why: the
  bubble is her only ranged damage; she closes in with the bat, so the super is for chip and kills at range.

## 7. Gaps
- Knockback distance on a full-bar swing (ChargePushback 200) and whether the host applies it every time: measure.
- Bubble speed, radius, 5 s lifetime vs the 40-tile CastingRange: measure ball lifetime on host.
- Re-hit interval (DamagesConstantlyTickDelay 10 = 500 ms?): measure hits on a static target.
- Hypercharge rate 40 not on the card; Vitamin Booster's next-attack lifesteal (60 -> 50 %) not checked in gadget.c.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Bibi - fandom (stored copy, history to 7/4/21): arc, Home Run bar, bubble text.
2. /home/user/bsrl-sim: sim card, bar_fix.c, spawnfix.c, notes/issue47.md, issue22.md, super_audit.py; .task-notes
   hyper5/f.md and att.md.
3. https://seemeta.com/en/brawl-stars/brawlers/darryl (page lists Bibi) - 2026-12-07: 5000/10000 HP, 1400/2800,
   900/1800, 3.67 tiles, 0.8 s, star powers.
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 - official, 31 Mar 2026:
   super charge 100 -> 90, hypercharge rate 50 -> 40, Vitamin Booster cooldown 15 -> 20 s.
5. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ - official, 12 May 2026: Home Run
   +damage 20 -> 15 %, Vitamin Booster 60 -> 50 %, 3-hits-per-ammo hypercharge fix.
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026:
   skins only for Bibi.
7. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official, 1 Sep 2026: Home
   Run star power stacks with speed boosts again (no numbers).
8. https://www.noff.gg, https://metaforge.app, https://liquipedia.net Bibi pages - FAILED (client_error).

SUMMARY | Bibi | Baseball | values confirmed=12 unconfirmed=9 | behaviours confirmed=3 single-source=6 no-source=2 | custom rules=5 (sim has=2 wrong=1 missing=2 unknown=0) | mismatches high=0 med=2 low=3 | top: super ball stops on PayloadTrack tiles (host bug)
