# Otis (codename Silencer), batch 20

## 1. Identity
- Live name **Otis**, codename `Silencer`, class controller, rarity Mythic [confirmed: S6 cards.csv mega_epic + S2 "Mythic Controller"].
- HP: live 3600 / 7200 (lvl 1 / 11) [confirmed: S2 + table]; sim Hitpoints 3600 (host spawns brawlers at power-11 hp). S1 (stored copy, released 2022-07-04) lists 6400, an older value.
- Move speed: live 720 ("normal") [confirmed: S1 + table]; sim Speed 720 (2.4 tiles/s).
- Playstyle: long-range poke with a 3-drop ink burst; the super shuts one enemy's attacks off for 3 s, the opening for a team kill.

## 2. Main attack: Inky Art
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per drop | 500 / 1000 | Damage 500 | yes | [confirmed: S2 + table] (S1 stored copy 920 at lvl 11 = old 460) |
| range | 9 tiles | CastingRange 27 = 9 | yes | [confirmed: S1 + S2 + table] |
| reload per ammo | 1.5 s | RechargeTime 1500 | yes | [confirmed: S1 + S2 + table] |
| ammo | 3 | MaxCharge 3 | yes | [confirmed: S2 + table] |
| drops per attack | 3 (4 with Ink Refills) | ActiveTime 400, MsBetweenAttacks 120, first at once | likely (floor 400/120 = 3, as Pam's 950/100 = 9) | [wiki-only: S1] [v68 table: not in tables; drop count is engine logic; fields match notes; shots at 0/120/240/360 ms would give 4, floor 400/120 gives 3] |
| spread | n/a | Spread 22, AttackPattern 1 | unit unclear | [unconfirmed: tried S1, S2] [v68 table: table only, skills SilencerWeapon Spread / AttackPattern = 22, 1] |
| projectile speed | 3600 | Speed 3600 | yes | [confirmed: S1 + table] |
| drop width | 0.67 tiles | Radius 100 (diameter 0.67 tiles) | yes | [confirmed: S1 + table] |
| hits to charge super | 13 drop hits (8.25 % a hit) | UltiChargeMul 62 | unknown | [wiki-only: S1] [v68 table: not in tables; hits-to-super is a formula result; UltiChargeMul 62 matches notes] |

**How it works**
- A short burst of 3 ink drops fired one after another (about 120 ms apart) in a narrow fan along the aim line; he can walk
  while shooting (CanMoveAtSameTime) [confirmed: S6 card text "burst of ink drops" + table]. Sim: libg's own attack code
  (AttackPattern 1); has it, fan shape not measured.
- Straight projectiles, no pierce, no bounce; each drop stops on the first enemy or wall [unconfirmed: tried S1, S2; standard
  projectile]. Sim: same client projectile code.
- No knockback, slow or other on-hit effect; at max range only some drops connect, so close targets take the full burst
  [single-source (wiki-only): S1 width + damage x3]. Sim: same geometry.
- Gadget Phat Splatter: next attack is one big ink ball (Radius 200) that leaves a 2-tile ink puddle (SilencerBigProjectileExplosion,
  Radius 600, 3.8 s DoT) [confirmed: S1 + S6 + desc_audit]. Sim: listed in gadget.c's next-attack set (issue #46); not measured here.
- Star Power Ink Refills (+1 drop) [confirmed: S1 + S6 texts]. Sim: missing (card off, notes/issue47.md: no host hook).

## 3. Super: Silent Seabed
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| super range | 9 tiles | CastingRange 27 = 9 | yes | [confirmed: S1 + S2 + table] |
| damage | 340 / 680 | Damage 340 | yes | [confirmed: S1 + S2 + table] |
| projectile speed | 3200 | Speed 3200 | yes | [confirmed: S1 + table] |
| width | 1.33 tiles | Radius 200 (diameter 1.33) | yes | [confirmed: S1 + table] |
| silence duration | 3 s (4 s with Stencil Glue) | SilencerHugger Lifetime 60 ticks = 3 s | yes | [confirmed: S1 + table] |
| hypercharge stun | 1 s (S2 text) | SilencerUltiOvercharged FullStun 30 ticks = 1.5 s; card Value 1 | text vs status differ | [unconfirmed: tried S1, S2, S6] [v68 table: confirmed, cards Silencer_overcharge Value = 1 (1 s, desc VALUE1)] |
| hits to charge super (super hits) | 12 | UltiChargeUltiMul 90 | unknown | [wiki-only: S1] [v68 table: not in tables; hits-to-super is a formula result; UltiChargeUltiMul 90 matches notes] |

**How it works**
- A straight, wide starfish (Cil) thrown at the aim point; it grabs the first enemy hit and sits on them for 3 s; while it
  is on them they cannot attack (main attack, and per guides super and gadget too) [confirmed: S1 + S6 card text; super/gadget
  part wiki-only: S3]. Sim: libg makes and attaches the SilencerHugger item (b74bf4 / b74c00); whether libg blocks the
  victim's attacks while it is attached is **unknown** (no host code or note on it; superfix_cc's silence covers the super only).
- Damage on the grab: 340 / 680 [confirmed]. Sim: has it since superfix_items.c superfix_hugger (the client path dealt no
  damage; host now runs the damage root) [notes in superfix_items.c].
- On a miss the starfish ends at range; gadget Dormant Star makes the next one stay on the ground as a trap (SilencerHuggerMine,
  trigger 3 sub-tiles) [confirmed: S1 + S6 + table]. Sim: unknown (gadget ulti_change, not checked).
- Blocked by walls, no pierce [unconfirmed: tried S1, S2; standard projectile]. Sim: client code.
- Hypercharge Silent Stunner: the super also stuns on impact [confirmed: S2 + S6 text]. Sim: unknown (OverchargedProjectiles
  row exists; no host code names SilencerUltiOvercharged).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| silence grab | target cannot attack for 3 s, 680 dmg | aimed shot (wide, straight) | enemy within 9 tiles, no wall on the line, a mate within 6 tiles of it, or a tank / assassin diving at Otis within 4 tiles | has it wrong / unknown (damage fixed by host; attack lock not verified) | own rule |
| burst at close range | full 3-drop burst lands only near | aimed shot (burst) | enemy within 6 tiles: fire freely; 7-9 tiles: fire with 2+ ammo | has it | own rule |
| hyper stun | +1-1.5 s stun on grab | aimed shot | hypercharged and enemy within 7 tiles | unknown | own rule (hyper only) |

Rule sketches:
- silence: `super ready and enemy within 8 tiles and clear line and (mate within 6 tiles of it or enemy within 4 tiles of me) -> throw starfish at it ("silence and collapse")`.
- anti-dive: `enemy tank / assassin within 4 tiles and super ready -> starfish it, then kite back ("disarm the diver")`.
- burst: `enemy within 6 tiles -> fire; enemy 7-9 tiles -> fire only with ammo >= 2 ("full burst range")`.

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| attack lock while grabbed | unknown (only the item attach is client code) | target cannot attack for 3 s | S1, S6, superfix_items.c | med (if missing, the super is just 680 dmg) | unknown: needs a host measurement |
| hypercharge stun length | status 30 ticks (1.5 s), if applied at all | text "1 s" (card Value 1) | S2, S6 | low | unknown (text vs data) |
| Ink Refills / Stencil Glue | not run | +1 drop / +33 % silence | S1, notes/issue47.md | low | host (star powers off) |

## 6. Planner note
super_role: **utility** (a disarm: silence one target for 3 s) with a small **finisher** part (680 dmg). Use it to win a 2v1 or stop a diver, not to kill.

## 7. Gaps
- Whether the sim's hugger actually stops the target's main attack, super and gadget for 60 ticks: one host probe (target shoots while grabbed).
- Live balance history for Otis (HP 3200 -> 3600, damage 460 -> 500): dates not found; search budget ran out.
- Exact drop count and fan width in the sim (3 expected); hypercharge stun 1 s vs 1.5 s.

## 8. Sources
1. https://liquipedia.net/brawlstars/Otis - (stored copy) 920 x3 dmg, 9 tiles, width 0.67, reload 1.5 s, speed 3600, super 680, width 1.33, speed 3200, silence 3 s, 13 / 12 hits, release 2022-07-04; empty history.
2. https://metaforge.app/brawlstars/brawlers/otis - (stored copy, datamined) Mythic, 3600 / 7200 HP, 500 / 1000, 1.5 s, 3 ammo, super 340, hypercharge stun 1 s.
3. https://mobilematters.gg/brawl-stars/otis-brawler-explained-stats-super-gadgets-star-powers - search result only, not fetched (budget); not used for numbers.
4. https://seemeta.com/en/brawl-stars/balance-changes - no Otis entries (fetched 2026-12-08).
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - (stored copy) no Otis lines.
6. Game tables of the sim build (bsrl-game assets): skills.csv, characters.csv, projectiles_logic.csv, items.csv, status_effects_logic.csv, cards.csv, area_effects_logic.csv, localization/texts.csv.
7. Repo: engine/native/loader/superfix_items.c (superfix_hugger), superfix_cc.c, superfix_status.c, notes/issue47.md, notes/history/issue46.md.

SUMMARY | Otis | Silencer | values confirmed=14 unconfirmed=5 | behaviours confirmed=7 single-source=1 no-source=2 | custom rules=3 (sim has=1 wrong=1 missing=0 unknown=1) | mismatches high=0 med=1 low=2 | top: sim attack lock while grabbed is unverified; live disarms 3 s
