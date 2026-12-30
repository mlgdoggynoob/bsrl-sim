# Starr Nova (codename MagicalGirl), batch 14

The table's display name "Stella" is a placeholder; the live name is Starr Nova (card texts TID_MAGICAL_GIRL_* in
notes/desc_audit.md, and official April 2026 notes). Released with the April 2026 update (13 May 2026 maintenance).
Build note: this table holds Starr Nova's 8 Jul 2026 changes (attack 540 -> 480) but NOT her 4 Aug 2026 ones (HP 4000 ->
3700, reload 1400 -> 1600, star power 5 % -> 4 %), so for her the build predates 4 Aug 2026.

## 1. Identity
- Live name Starr Nova, codename MagicalGirl, class Assassin, rarity Mythic [confirmed: official Apr 2026 notes + seemeta].
- HP: live 3700 lvl 1 / 7400 lvl 11; sim 4000 [confirmed: official 4 Aug 2026 "4000 > 3700", seemeta, brawlplanet] -> mismatch.
- Move speed: sim 820; seemeta / brawlplanet list 855 [community: those sites list normal 720 brawlers as 750, so 855 fits 820]. [v68 table: different, characters MagicalGirl Speed = 820; Site scale: these sites list normal 720 brawlers as 750; 820 x 750/720 = 854, so likely the same speed.]
- Playstyle: fast assassin who pokes with two piercing hair shots, then dashes in and transforms for 7 s into a
  short-range sword form with +25 % speed and 30 % lifesteal.

## 2. Main attack: Nova Hair, Go!
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per projectile | 480 / 960 | Damage 480 | yes | [confirmed] official 8 Jul 2026 (540 -> 480), seemeta 960 |
| projectiles per attack | 2 (two waves) | 2 rows MagicalGirlProjectile;2, ActiveTime 400, MsBetweenAttacks 250, TwoGuns | yes | [confirmed] official Apr 2026 "2 projectiles" + gamingonphone "two waves" = table |
| range | 5.67 tiles | CastingRange 17 = 5.67 | yes | [confirmed] seemeta + brawlplanet = table |
| reload | 1.6 s | RechargeTime 1400 | no | [confirmed] official 4 Aug 2026 "1400 > 1600", seemeta, brawlplanet |
| ammo | 3 | MaxCharge 3 | ? | [unconfirmed: tried seemeta, brawlplanet, mumuplayer] [v68 table: table only, skills MagicalGirlWeapon MaxCharge = 3] |
| spread | "slight horizontal spread" | Spread 0 (two guns) | n/a | [wiki-only] mumuplayer [v68 table: table only, skills MagicalGirlWeapon Spread = 0] |
| projectile speed | n/a | Speed 15000 (50 tiles/s, near instant) | ? | [unconfirmed: tried seemeta, mumuplayer, gamingonphone] [v68 table: table only, projectiles_logic MagicalGirlProjectile Speed = 15000 (50 tiles/s)] |
| width / radius | n/a | Radius 250 (wide) | ? | [unconfirmed: same] [v68 table: table only, projectiles_logic MagicalGirlProjectile Radius = 250] |
| hits to charge super | 10 hits | UltiChargeMul 84 | ? | [wiki-only] official 8 Jul 2026 "10 hits to charge Super" (one source) [v68 table: not in tables; Hits to charge is a formula result, not a table field; UltiChargeMul 84 matches the notes.] |

**How it works**
- Two hair shots, one after the other (about 250 ms apart), straight line [confirmed: official + gamingonphone + table];
  sim: same (libg weapon, table rows).
- Both shots pierce every enemy on their line [confirmed: gamingonphone + mumuplayer + table PiercesCharacters];
  sim: same (table).
- Ranged, not melee [confirmed: table range 5.67 + every source]; sim battle is right, but obs_v5.brawler_stats marks
  her melee with projectile speed 0 (it looks up the Projectiles string "MagicalGirlProjectile;MagicalGirlProjectile2"
  as one key, finds nothing, so melee = not p) -> observation mismatch.
- Walls block the shots (no Indirect, no bounce) [single-source (wiki-only): table; no source says otherwise]; sim: same.
- While transformed the weapon swaps to MagicalGirlWeaponTransformed (see Super) [confirmed: official "main attack
  changes shape" + table SecondarySkill]; sim: has it (MountUp swap, notes/history/issue19-leftovers.md measured the
  transformed weapon's reload).
- Mystical Starr Technique star power: the shots also heal teammates (384 at lvl 11) and charge super by healing
  [confirmed: seemeta + official card text]; sim: missing (notes/issue47.md MagicalGirl_unique_2, no host hook).

## 3. Super: Nova Crystal, Transform!
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| dash damage | 300 / 600 | Damage 300 | yes | [confirmed] seemeta 300 / 600 + mumuplayer 300 = table |
| dash range | n/a | CastingRange 13 = 4.33 tiles, ChargeSpeed 2300 | ? | [unconfirmed: tried mumuplayer, gamingonphone, brawlplanet] [v68 table: table only, skills MagicalGirlUlti CastingRange = 13 (4.33 tiles)] |
| transformation time | 7 s | MountUp CustomValue 140 ticks = 7 s | yes | [confirmed] official Apr 2026 "lasts 7 sec" = table |
| speed boost | +25 % | MagicalGirlUltiStatus SpeedBoostPercent 25 | yes | [confirmed] mumuplayer + table |
| lifesteal | 30 % of damage dealt | LifeSteal 30 | yes | [confirmed] mumuplayer + table (sim measured 180 of 600) |
| sword damage | 1100 / 2200 | MagicalGirlWeaponTransformed Damage 1100 | yes | [confirmed] official Jun 2026 notes (Ramen Rebellion: 1000 -> 1100) = table |
| sword range | n/a | CastingRange 11 = 3.67 tiles | ? | [unconfirmed: tried mumuplayer, gamingonphone] [v68 table: table only, skills MagicalGirlWeaponTransformed CastingRange = 11 (3.67 tiles)] |
| sword arc | 135 degrees | Spread 300 (unit unclear) | n/a | [wiki-only] mumuplayer [v68 table: not in tables; Spread 300 is there but its unit is unknown (Shelly 60, Bull 90), so 135 degrees cannot be checked.] |
| sword reload | n/a | RechargeTime 700, 3 bars | ? | [unconfirmed: tried mumuplayer, gamingonphone] [v68 table: table only, skills MagicalGirlWeaponTransformed RechargeTime = 700] |

**How it works**
- A short dash toward the aim that hits enemies on the path for 300 [confirmed: official + mumuplayer + table Charge];
  sim: has it (env.c charge contact, x2 at power 11; notes/history/issue19-leftovers.md "super dealt 600").
- After the dash she is transformed for 7 s: +25 % speed, 30 % lifesteal on all damage, sword weapon [confirmed:
  official + mumuplayer + table]; sim: has it (superfix_status.c runs the MountUp tick, superfix_cc.c swaps the weapon;
  lifesteal measured).
- Sword: a wide close-range swing (about 3.67 tiles, 135 degree arc), no projectile [single-source (wiki-only): mumuplayer + table has
  no Projectiles]; sim: has the table weapon (shape not measured).
- Using the super again while transformed resets the 7 s timer [single-source (wiki-only): mumuplayer]; sim: unknown.
- Whether the dash passes walls: unknown [unconfirmed: tried mumuplayer, gamingonphone]; sim: native charge path.
- Power Level: Maximum star power: each hit on a brawler while transformed +4 % damage, max +20 % (table 5 % / 30 %)
  [confirmed: official 4 Aug 2026 + seemeta]; sim: missing (notes/issue47.md MagicalGirl_unique_1).
- Hypercharge: invulnerable while dashing and near-unlimited ammo while transformed [confirmed: brawlplanet + table
  MagicalGirlShieldOvercharged 100 % shield, CancelOnChargeEnd; MagicalGirlUltiStatusOvercharged reload -90 %]; sim: has
  both (reload measured in notes/history/issue19-leftovers.md; shield ends at dash end, .task-notes hyper-wave4/c1.md).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| piercing double shot | two wide piercing shots, 5.67 tiles | aimed shot | 2+ enemies in a line within 5.67 tiles | has it (table); obs says melee (wrong) | own rule |
| transform (sword form) | 7 s melee form, +25 % speed, 30 % lifesteal, 1100 swings | dash + stance | enemy within 4.33 + 3.67 tiles, own HP > 40 %, or enemy below about 2 sword hits | has it (MountUp, measured) | own rule (super_engage covers the dash, not the 7 s form) |
| lifesteal sustain | heals 30 % of damage dealt while transformed | passive (in form) | stay in melee while transformed instead of retreating | has it (measured 180 of 600) | own rule |
| Power Level: Maximum | +4 % per brawler hit in form, max +20 % | stacking | long fights in form | missing (issue47) | own rule |
| Mystical Starr Technique | shots heal teammates | aimed shot | teammate low and in line | missing (issue47) | own rule |

Rule sketches:
- nova_line: attack ready, 2+ enemies within 1 tile of the aim line and within 5.67 tiles -> attack along it ("piercing pair").
- nova_transform: super ready, enemy within 4.33 tiles (dash) and HP > 40 % or enemy HP < 2 x 2200 -> super toward it ("transform and brawl").
- nova_stay_in: transformed (7 s window), enemy within 3.67 tiles -> attack, do not retreat unless HP < 25 % ("lifesteal keeps me up").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| obs_v5 melee flag / projectile speed | melee, speed 0 | ranged 5.67 tiles, very fast projectile | obs_v5.brawler_stats code + table | med | host bug (obs parse of the ';' projectile list) |
| HP | 4000 | 3700 lvl 1 | official 4 Aug 2026 | med | patch after 68.278.1 (table lacks her 4 Aug changes) |
| attack reload | 1400 ms | 1600 ms | official 4 Aug 2026, seemeta, brawlplanet | med | patch after 68.278.1 |
| Power Level: Maximum | absent (table 5 % / 30 %) | 4 % / 20 % | official 4 Aug 2026, seemeta | low | host gap (issue47) + patch after build |
| Mystical Starr Technique | absent | heals teammates | seemeta, official card | low | host gap (issue47) |
| Floaty Time duration | 10 s | 7 s | official 4 Aug 2026 | low | patch after 68.278.1 |

## 6. Planner note
super_role: engage_dash (dash in, then a 7 s sword brawl with lifesteal); secondary heal_self (30 % lifesteal while
transformed). Not an escape: the form is melee.

## 7. Gaps
- Dash range 4.33 tiles, sword range 3.67 tiles and arc, sword reload 700: no live number; measure in the sim.
- Hits to charge (official: 10) vs UltiChargeMul 84: measure shots to super.
- Whether the dash goes over walls, and whether re-using the super in form resets the timer in the sim.
- Ammo 3 not stated anywhere I could read.

## 8. Sources
1. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ (12 May 2026, stored copy): release, attack 2 projectiles, super dash + 7 s form, star powers.
2. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ (3 Aug 2026, stored copy): 8 Jul attack 540 -> 480, 10 hits; 4 Aug HP 4000 -> 3700, reload 1400 -> 1600, star power 5 -> 4 % (30 -> 20 %), Floaty Time 10 -> 7 s; Ramen Rebellion sword 1000 -> 1100.
3. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ (1 Sep 2026): no Starr Nova lines.
4. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ (11 Nov 2026, stored copy): Brawl Arena only.
5. https://seemeta.com/en/brawl-stars/brawlers/starr-nova (Dec 2026): 3700 / 7400 HP, 480 / 960, super 300 / 600, 5.67 tiles, 1.6 s, speed 855, star powers.
6. https://www.brawlplanet.com/brawlers/starr_nova (Dec 2026): 3700, 480, 5.7 tiles, 1.6 s, hypercharge text.
7. https://www.mumuplayer.com/blog/brawl-stars-starr-nova-guide.html (5 Jun 2026): pierce, dash 300, 7 s, +25 % speed, 30 % lifesteal, 135 degree sword.
8. https://gamingonphone.com/guides/brawl-stars-starr-nova-guide-attacks-star-power-gadgets-hypercharge-gears-and-more/ (22 May 2026): two waves, piercing.
9. Repo: notes/history/issue19-leftovers.md, notes/issue47.md, superfix_status.c, superfix_cc.c, obs_v5.py brawler_stats, game tables (skills, status_effects, character_components).
10. Failed: noff.gg (client_error), lootbar.com (client_error).

SUMMARY | Starr Nova | MagicalGirl | values confirmed=11 unconfirmed=10 | behaviours confirmed=9 single-source=3 no-source=1 | custom rules=5 (sim has=3 wrong=0 missing=2 unknown=0) | mismatches high=0 med=3 low=3 | top: obs_v5 marks her melee with speed 0; she fires piercing 5.67-tile shots
