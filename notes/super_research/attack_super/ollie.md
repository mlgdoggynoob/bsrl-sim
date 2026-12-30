# Ollie (codename Skater), batch 10

## 1. Identity
- Live name Ollie, codename Skater, class tank, rarity Mythic [confirmed: S1 + S2].
- HP: launch 5600 lvl 1 / 11200 lvl 11 (S1 Feb 2025, S2 Jun 2025); sim Hitpoints 5400 [unconfirmed: the 5600 -> 5400 change [v68 table: different, characters Skater Hitpoints = 5400 (10800 lvl 11); live 5600 is launch value (Feb/Jun 2025 sources); the 5600 -> 5400 nerf patch not found]
  was not found in S3-S6; the table is the game's own, so likely a nerf before Aug 2026].
- Move speed: live "fast" [confirmed: S1 + S2 (words only)]; sim Speed 770 = 2.57 tiles/s [unconfirmed: no number found]. [v68 table: table only, characters Skater Speed = 770 (2.57 tiles/s)]
- Playstyle: mid-range skater tank; piercing twin soundwaves, then a dash that lands and hypnotizes (taunts) everyone near
  him for 2.5 s so they walk into him.

## 2. Main attack: Bring the Ruckus
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1000 at launch; 2000 -> 1800 lvl 11 (12 Nov 2025); 900 -> 1000 lvl 1 (16 Sep 2026) | Damage 900 | no (patch after build) | [confirmed: S4 + S5 official + sim] |
| projectiles | 2 soundwaves, one damage per target | NumBulletsInOneAttack 2, DamageOnlyWithOneProj | ? | [unconfirmed: tried S1, S2 (count not listed)] [v68 table: table only, skills SkaterWeapon NumBulletsInOneAttack = 2] |
| spread | not stated | Spread 27 | ? | [unconfirmed: tried S1, S2] [v68 table: table only, skills SkaterWeapon Spread = 27] |
| range | "normal" | CastingRange 19 = 6.33 tiles | ? | [unconfirmed: tried S1, S2] [v68 table: table only, skills SkaterWeapon CastingRange = 19 (6.33 tiles)] |
| reload | "normal" | RechargeTime 1800 | ? | [unconfirmed: tried S1, S2] [v68 table: table only, skills SkaterWeapon RechargeTime = 1800] |
| ammo | not stated | MaxCharge 3 | ? | [unconfirmed: tried S2] [v68 table: table only, skills SkaterWeapon MaxCharge = 3] |
| projectile speed | not stated | Speed 3000 | ? | [unconfirmed: tried S1] [v68 table: table only, projectiles_logic SkaterProjectile Speed = 3000 (10 tiles/s)] |
| width | not stated | Radius 100 | ? | [unconfirmed: tried S1] [v68 table: table only, projectiles_logic SkaterProjectile Radius = 100] |
| pierce | yes, through enemies | PiercesCharacters true | yes | [confirmed: S1 + S2 + sim] |

**How it works**
- Two soundwaves fired straight ahead in a narrow V; a target hit by both takes the damage once [confirmed: S1 "go
  through enemies" + sim rows; the once-only rule is sim table only]. Sim: shipped code.
- Pierces enemies, blocked by walls [single-source (wiki-only): S1 pierce; walls unconfirmed: tried S1, S2]. Sim: no PiercesEnvironment.
- No falloff or status on the plain attack [confirmed: S1 + sim row]. Sim: same.
- Moves while shooting (CanMoveAtSameTime) [single-source: sim table only].
- All Eyez On Me gadget: next attack taunts every enemy hit for 1 s (cooldown 18 s since 12 Nov 2025) [confirmed: S2 +
  S4 + table SkaterGadgetProjectileTaunt 20 ticks]. Sim: has it (status_check / gadget_check: "Ollie taunt 20 ticks").
- Kick, Push star power: +20 % speed near walls [confirmed: S1 + S2 + table SkaterStarPowerSpeedBoost 20]. Sim: missing
  (issue47: wall_speed, no hook).

## 3. Super: Hypnotize
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| dash range | not stated | CastingRange 17 = 5.67 tiles, ChargeSpeed 2300 | ? | [unconfirmed: tried S1, S2] [v68 table: table only, skills SkaterUlti CastingRange / ChargeSpeed = 17 (5.67 tiles), 2300] |
| landing wind-up | "charges a music blast", cannot attack | SkaterUltiLanding 1500 ms + self AmmoReducePercent 50 (30 ticks) | yes in kind | [confirmed: S1 + S2 text + sim table] |
| taunt radius | "enemies around him" | SkaterUltiTaunt Radius 1000 = 3.33 tiles | ? | [unconfirmed: tried S1, S2] [v68 table: table only, area_effects_logic SkaterUltiTaunt Radius = 1000 (3.33 tiles)] |
| taunt duration | 2.5 s | DurationTicks 50 = 2.5 s | yes | [confirmed: S1 + S2 + sim] |
| damage | 800 / 1600 | status Damage 800 | yes | [confirmed: S1 + S2 + sim] |
| hypercharge | dashes like the super (no jump since Nov 2025), charge rate 25 | SkaterOverchargedUlti CastingRange 20 = 6.67 tiles, speed 4000; taunt r1500, 840 | ? | [confirmed: S4 official (dash) + sim; numbers sim only] |
| Renegade shield | 4000 -> 3000 decaying over 4 s (Nov 2025) | not applied | no | [confirmed: S2 + S4] |

**How it works**
- Dash forward up to 5.67 tiles, then a 1.5 s landing in which he charges a blast and cannot attack; at its end every
  enemy within 3.33 tiles takes 800 and is hypnotized for 2.5 s: it walks toward Ollie and cannot be controlled
  [confirmed: S1 + S2 + sim table chain SkaterUltiLanding -> SkaterUltiTaunt]. Sim: has it: native charge, the end area,
  then the chain area; superfix_status.c re-implements taunt (the client never reads the Taunt byte): the taunted
  character walks to the source and its attacks are blocked (a guess); status_check scene 7 passes.
- Enemies can avoid the taunt by leaving the 3.33-tile ring during the 1.5 s landing [single-source (wiki-only): S4 dev note "escape his
  Super"]. Sim: same timing (taunt chained at the end of the landing).
- "Cannot attack while charging": the table's self status AmmoReducePercent 50 for 1.5 s [confirmed: S1 + sim table].
  Sim: wrong: notes/issue19-final.md lists AmmoReducePercent as "stored with no effect", so the sim Ollie can still shoot
  during the landing.
- Taunt ends if Ollie dies (CancelOnSourceDeath) [single-source: sim table only]. Sim: superfix gives the newest live taunt
  and its source; unknown whether it ends on death.
- Super charge: the taunt status has UltiChargePercent 100 (charges from its damage) [single-source: sim table only].
- Renegade star power: decaying shield after the dash [confirmed: S2 + S4]. Sim: missing (issue47: no hook).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| hypnotize (taunt) | 2.5 s: enemies in 3.33 tiles walk to him, cannot act | dash + area | dash onto 1-2 enemies, landing spot <= 2 tiles from them so they cannot leave the ring in 1.5 s; target an enemy carrying the ball / gems | has it (host re-impl, scene 7) | own rule (closest: super_engage) |
| landing no-attack window | 1.5 s he cannot shoot after the dash | dash (weakness) | do not dash in when 2+ enemies with burst are at 2-6 tiles of the spot | has it wrong (ammo reduce not applied) | own rule |
| piercing twin waves | 2 waves pierce, 6.33 tiles | aimed shot | lined-up enemies at 3-6 tiles; finish hypnotized targets walking in | has it (shipped) | own rule |
| Kick, Push | +20 % speed near walls | passive | path along walls when chasing / retreating | missing (issue47) | own rule |
| Renegade shield | 3000 decaying shield after the dash | passive | dash in when hp < 60 % only with this star power | missing (issue47) | own rule |

Rule sketches
- hypno_dash: super ready and 1+ enemy within 5.5 tiles and landing spot <= 2 tiles from it and (hp > 40 % or Renegade) ->
  super onto it, then attack the taunted enemies ("hypnotized enemies walk into him").
- hypno_peel: super ready and enemy within 5.5 tiles is attacking a teammate with hp < 40 % -> super onto it ("taunt peels").
- wave_line: enemy 3-6.3 tiles and ammo >= 1 -> attack, prefer aims through 2 enemies ("piercing soundwaves").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| main attack damage | 900 lvl 1 | 1000 (16 Sep 2026) | S5 | med | patch after 68.278.1 |
| no attack during landing | can shoot (AmmoReducePercent unread) | cannot attack while charging | S1, S2, notes/issue19-final.md | med | host bug (status column with no effect) |
| HP | 5400 | 5600 at launch (2025 guides); no change line found | S1, S2 | low | unknown (table likely current) |
| Renegade / Kick, Push | not applied | applied | S4, notes/issue47.md | low (star powers) | host: no hook |

## 6. Planner note
- super_role: engage_dash + utility (crowd control). Why: a 5.67-tile dash that forces nearby enemies to walk into him
  for 2.5 s; good to start fights and to peel divers off teammates, poor as an escape (1.5 s rooted-in-place landing).

## 7. Gaps
- Live range / reload / projectile count: no tile or ms values found (fandom page failed); sim table only.
- HP 5400 vs 5600: no dated change found; check official notes Dec 2025 - Jul 2026.
- Measure: Ollie fires during the 1.5 s landing in the sim (expected not allowed live).
- Whether taunt ends when Ollie dies in the sim (CancelOnSourceDeath).

## 8. Sources
1. https://mobilematters.gg/guides/brawl-stars/brawl-stars-ollie-guide - guide, 26 Feb 2025: HP/damage per level, super 800 / 2.5 s, kit text.
2. https://gamewith.net/brawl-stars/52627 - GameWith, 8 Jun 2025 (stored copy): HP 5600, 850 shown, super 800 / 2.5 s, star powers, gadgets.
3. https://brawlstars.fandom.com/wiki/Ollie - FAILED (client_error); metaforge.app FAILED.
4. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-october-2025 - official (Nov 12 2025 maintenance): damage 2000 -> 1800, gadget 15 -> 18 s, hypercharge dash, Renegade 4000 -> 3000.
5. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ - official, 1 Sep 2026 (Sep 16 maintenance): damage 900 -> 1000.
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026 - official, 11 Nov 2026: Arena-only scaling line.
7. /home/user/bsrl-sim notes/history/issue19-leftovers.md, issue19-final.md, history/issue46.md, issue47.md, status_check.py,
   superfix_status.c, task notes (super_audit hyper "works"); game tables csv_logic; sim card Skater.md.

SUMMARY | Ollie | Skater | values confirmed=8 unconfirmed=12 | behaviours confirmed=7 single-source=5 no-source=0 | custom rules=5 (sim has=2 wrong=1 missing=2 unknown=0) | mismatches high=0 med=2 low=2 | top: main attack 900 in sim vs 1000 live since 16 Sep 2026
