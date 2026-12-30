# Max (codename Speedy), batch 1

## 1. Identity
- Live name Max, codename Speedy, class support (Mythic in older guide copies; not re-checked) [wiki-only: S3].
- HP: live 3300 lvl 1 (S4 lists 3300; S2 lists 6600 at lvl 11 = 3300 lvl 1) vs sim Hitpoints 3500 [confirmed live 3300:
  S2 + S4, both 2025 copies]. Mismatch, see section 5.
- Move speed: live "very fast" [confirmed: S1 + S4]; sim Speed 820 = 2.73 tiles/s [unconfirmed number: tried S1, S2, S4]. [v68 table: table only, characters Speedy Speed = 820 (2.73 tiles/s)]
- Playstyle: fastest brawler; pokes with a long stream of small bullets, runs to charge her super and hands the team a
  speed boost to engage, rotate or escape.

## 2. Main attack: Faster Blaster
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per bullet | 320 / 640 | Damage 320 | yes | [confirmed: S2 + S4 + sim] |
| bullets per attack | 4, staggered | NumBulletsInOneAttack 1, MsBetweenAttacks 100, ActiveTime 450, AttackPattern 6 | probably (4 or 5 waves) | [confirmed live 4: S1 + S4; sim count unconfirmed] |
| ammo | 4 | MaxCharge 4 | yes | [confirmed: S1 + S2 + sim] |
| range | "long", like Tara | CastingRange 25 = 8.33 tiles | ? | [unconfirmed: tried S1, S3, S4] [v68 table: table only, skills SpeedyWeapon CastingRange = 25 (8.33 tiles)] |
| reload | "very fast" | RechargeTime 1300 ms | ? | [unconfirmed: tried S1, S4] [v68 table: table only, skills SpeedyWeapon RechargeTime = 1300] |
| attack duration | 0.55 s | ActiveTime 450 ms | close | [wiki-only: S1 (2021 copy)] [v68 table: different, skills SpeedyWeapon ActiveTime = 450; 2021 wiki copy; table 450 ms, not 550] |
| spread | "slight" | Spread 30 | ? | [unconfirmed: tried S1] [v68 table: table only, skills SpeedyWeapon Spread = 30] |
| projectile speed | not stated | 4000 u/s = 13.3 tiles/s | ? | [unconfirmed: tried S1] [v68 table: table only, projectiles_logic SpeedyProjectile Speed = 4000 (13.3 tiles/s)] |
| width | not stated | Radius 50 | ? | [unconfirmed: tried S1] [v68 table: table only, projectiles_logic SpeedyProjectile Radius = 50] |
| hits to charge super | 12 (2020) | UltiChargeMul 92 | ? | [wiki-only: S1, stale] [v68 table: not in tables; hits-to-super is a formula result (2020 value); UltiChargeMul 92 matches notes] |

**How it works**
- Rapid stream of small bullets in a straight line with slight spread, one bullet every ~100 ms [confirmed: S1 + sim card].
  Sim: shipped weapon code.
- No pierce, no falloff, no effect on hit [single-source (wiki-only): S1]. Sim: card has no pierce or falloff columns: same.
- Walls block bullets [unconfirmed: tried S1]. Sim: plain projectile.
- Run n' Gun star power: reloads faster while moving (~11 %, more with super) [single-source (wiki-only): S1]; sim: libg reads it
  (notes/issue47.md, Speedy_unique_2 "live").
- Super Charged star power (now): hitting with the main attack extends her super by 0.25 s [single-source (wiki-only): S5]; sim: not
  measured, not handed out (issue47.md, Speedy_unique component_sp).
- Hypercharged main attack: hits give nearby teammates super charge (July 8: 8 % -> 7 %; Sep 2026: 7 % -> 6 %)
  [confirmed: S5 + S6]; sim: GiveUlti area gives teammates 300/4000 = 7.5 % (superfix_status.c [?]).

## 3. Super: Let's Go!
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| boost duration | 4 s | SpeedyUlti ActiveTime 4000 ms | yes | [confirmed: S1 + S2 + S4 + sim] |
| speed boost | +300 speed points (2021 copy) | status amount not on card (area CustomValue 80) | ? | [wiki-only: S1] [v68 table: confirmed, status_effects_logic SpeedyUltiAreaSpeedBoost SpeedBoostAbsolute = 300] |
| radius | not stated | SpeedyUltiArea Radius 1200 = 4 tiles | ? | [unconfirmed: tried S1, S2, S4] [v68 table: table only, area_effects_logic SpeedyUltiArea Radius = 1200 (4 tiles)] |
| area lifetime | 1 s | TimeMs 850 ms | close | [wiki-only: S1] [v68 table: confirmed, area_effects_logic SpeedyUltiArea TimeMs = 850] |
| damage / heal | none | none | yes | [confirmed: S1 + sim] |
| charge rate | Aug 4 2026: 92 -> 80; Sep 2026: -8 % | UltiChargeMul 92 | no (post-build) | [confirmed: S5 + S6 + sim 92] |
| hypercharge | energy drink to each teammate: speed + 25 % super charge | ChargeSuper +1000 of 4000 | yes | [confirmed: S2 + notes/issue19-final.md] |

**How it works**
- Instant area at Max: she and teammates inside get a speed boost for 4 s; teammates keep it after leaving the area
  [confirmed: S1 + S2]. Sim: AreaBuff area applies speed statuses; env.c mover reads them (superfix_status_speed;
  .task-notes c4 "Max works ... speed statuses").
- No damage, no shield on the normal super [confirmed: S1 + sim card].
- Super charges while she moves (trait; ~32-68 s of running in old copies) as well as from hits [single-source (wiki-only): S1, S3];
  sim: character Traits=SpeedyChargeUltiOnMove, run by libg like other traits (Colt's trait A/B in issue47.md) - assumed
  has it, rate not measured.
- Hypercharge throws a homing drink at every teammate (speed + 25 % super charge) [confirmed: S2 + sim superfix.c
  max_drinks, measured 0 -> 1000].
- Phase Shifter gadget dash 3.33 tiles with immunity [single-source (wiki-only): S1]; sim moved 1000 u = 3.33 tiles, 0 damage taken
  (notes/history/issue46_b34.md) [confirmed: S1 + sim].

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| team speed boost | speed for her + mates in 4 tiles, 4 s | area (self-centred) | 2+ mates within 4 tiles and (engaging a target <= 8 tiles, or escaping at team hp < 40 %, or gas/rotation) | has it (amount unmeasured) | own rule |
| charge by moving | super fills while running | passive | keep moving when no target in 8.3 tiles; never stand still | has it (libg trait; rate unmeasured) | own rule (Bolt has the same trait: share it) |
| reload while moving | faster reload while moving | passive (star power) | strafe while shooting | has it (libg) | own rule |
| bullet stream poke | 4 x 320 at 8.3 tiles | aimed shot | enemy 5-8 tiles, kite at range | has it | similar to snipe_band but shorter band (6-8 tiles) |
| Phase Shifter dash | 3.33-tile immune dash | dash | dodge a burst when hp < 40 % | has it | dash_escape |

Rule sketches
- speed_call: super ready and (2+ mates <= 4 tiles) and (team engages target <= 8 tiles or team hp avg < 40 %) -> fire
  super ("Let's Go: team speed for 4 s").
- keep_running: no enemy <= 8.3 tiles -> keep moving toward objective, never idle ("super charges while moving").
- kite_band: enemy 5-8 tiles -> shoot while side-stepping; enemy < 4 tiles -> back off ("Faster Blaster poke").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| super charge rate | UltiChargeMul 92 | 80 (Aug 4 2026), then -8 % (Sep 2026) | S5, S6 | med | patch after 68.278.1 |
| HP lvl 1 | 3500 | 3300 (2025 copies) | S2, S4 | low | unknown (no 2026 Max HP change found) |
| hyper main-attack charge | 7.5 % [?] | 7 % (Jul 8) -> 6 % (Sep) | S5, S6 | low | superfix guess + later patch |
| Super Charged SP (+0.25 s per hit) | not modelled | live | S5, issue47.md | low | host: no hook |

## 6. Planner note
- super_role: utility (team speed; engage_dash / escape for the whole team). Why: no damage, the value is moving the
  team faster for 4 s into or out of a fight.

## 7. Gaps
- The speed boost size (old wiki +300 points) and the sim's status amount: measure Max's speed with and without the super.
- How many bullets the sim fires per attack (4 or 5 waves at 100 ms in a 450 ms window): count projectiles.
- Max HP 3500 vs 3300: no patch note found; check a 2026 stat source.
- Super charge from moving: measure the sim's rate per tile run.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Max - fandom (stored copy, history ends 2021): attack, super, gadgets.
2. https://www.noff.gg/brawl-stars/brawler/max - noff.gg (stored copy): 6600 HP lvl 11, 640 damage, 4 ammo, hypercharge.
3. https://brawlstars.fandom.com/zh/wiki/Max - fandom zh (stored copy, old): 4 ammo, ~32 s charge by moving.
4. https://gamewith.net/brawl-stars/48089 - gamewith (updated 8 Jun 2025): HP 3300, 4 x 320, super 4 s, hyper +24 % speed.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official (3 Aug 2026):
   charge 92 -> 80 (Aug 4), hyper 8 % -> 7 % (Jul 8), Buffie texts.
6. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ - official (1 Sep 2026): charge -8 %.
7. https://game8.co/games/Brawl-Stars/archives/317122 - game8 (stored copy): 4 x 300 (old), super 4 s.
8. Repo: notes/issue19-final.md, notes/history/issue46_b34.md, notes/issue47.md, superfix_status.c, .task-notes c4.md.

SUMMARY | Max | Speedy | values confirmed=8 unconfirmed=11 | behaviours confirmed=6 single-source=4 no-source=1 | custom rules=5 (sim has=5 wrong=0 missing=0 unknown=0) | mismatches high=0 med=1 low=3 | top: super charge rate 92 in sim, live cut to 80 then -8 %
