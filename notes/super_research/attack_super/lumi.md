# Lumi (codename Morningstar) - attack and super research (batch 6)

## 1. Identity
- Live name **Lumi**, codename `Morningstar`, class damage_dealer; rarity not found [unconfirmed: tried mobilematters,
  sportskeeda; fandom page failed to load].
- HP: sim 3500 (lvl 11: 7000); live 3500 lvl 1 (3100 -> 3500, 12 May 2026) [confirmed: official notes + table].
- Move speed: sim 720 u/s; live not given [unconfirmed: tried mobilematters, sportskeeda]. [v68 table: table only, characters Morningstar Speed = 720 (2.4 tiles/s)]
- Playstyle: throws two morning stars that lie on the ground until she recalls them (the recall hits harder); the super is
  three slams in a line, each bigger, the last one roots.
- Build dating: the table's Ice gadget (3 s, radius 600) already has the 3 Aug 2026 change, and the recall is still 900
  (cut 1 Sep 2026), so build 68.278.1 sits between those dates for Lumi's rows.

## 2. Main attack: two morning stars (throw + recall)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| throw damage | 600 / 1200 | 600 (MorningstarWeapon) | yes | [confirmed] mobilematters + table [2] |
| recall damage | 900 / 1800 until build; **800 / 1600 since 1 Sep 2026** | 900 (MorningstarWeaponRecall) | no (post-build) | [confirmed] official notes Sep 2026 [5] |
| range | 8.0 tiles (26 -> 24 units, Jun 2025) | 8.0 tiles (CastingRange 24) | yes | [confirmed] official Jun 2025 notes + table [3] |
| ammo | 2 stars | MaxCharge 2 | yes | [confirmed] sportskeeda + mobilematters + table |
| reload | none: stars come back by recall | no RechargeTime; SecondarySkill recall | yes | [wiki-only: sportskeeda "stay until recalled"] |
| throw speed | 3500 (3200 -> 3500, 12 May 2026) | 3500 | yes | [confirmed] official notes + table [4] |
| recall speed | not given | 4000 | ? | [unconfirmed: tried mobilematters, sportskeeda] [v68 table: table only, projectiles_logic MorningstarProjectileRecall Speed = 4000 (13.33 tiles/s)] |
| projectile radius | not given | 170 (throw and recall) | ? | [unconfirmed: tried mobilematters] [v68 table: table only, projectiles_logic MorningstarProjectile Radius = 170] |
| unload speed | ~9 % slower (Oct 2025) | Cooldown 150, MsBetweenAttacks 250 | ? | [wiki-only: official Oct 2025 notes, no number in table terms] [v68 table: not in tables; relative change; v68 has only the current values, no pre-Oct-2025 row to compare] |

**How it works**
- Each star is a straight throw that pierces every enemy on its way and then lands where it stops (grounded item)
  [confirmed: mobilematters (pierce) + sportskeeda (stays on the ground) + table PiercesCharacters / SpawnItem]. Sim: has it
  (client skill; unmeasured).
- With stars on the ground the attack button becomes the recall: both stars fly back to her together, piercing and
  hitting everything between [confirmed: sportskeeda + mobilematters + table SkillChangeType 6 / RecallWeapon]. Sim: client
  RecallWeapon code; unmeasured.
- The recall passes walls (PassesEnvironment on the recall projectile) [single-source: table only; tried both guides].
- No ammo without a recall: a thrown star must come back before it can be thrown again [single-source (wiki-only): sportskeeda].
- Gadgets act on the grounded stars: Hit the Lights (fire area, 360 dps, 3.9 s) and Grim & Frostbitten (slippery,
  3 s, radius 600) [confirmed: mobilematters + desc_audit + official Aug 2026 notes]. Sim: fire has damage; ice area left
  without damage (notes/history/broken_supers.md) -> has it.
- Star power Half-Time: recalled stars slow [confirmed: mobilematters + card text]. Sim: `return_projectile_status_effect`
  has no host hook (notes/issue47.md) -> missing.

## 3. Super: Blast Beat
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| blast damage 1 / 2 / 3 | 1000 / 1200 / 1400 (lvl 11 2000 / 2400 / 2800) | 1000, DamageModifier 20 | yes | [confirmed] mobilematters + table [2] |
| range | not given | 7.33 tiles (CastingRange 22), AlwaysCastAtMaxRange | ? | [unconfirmed: tried mobilematters, sportskeeda] [v68 table: table only, skills MorningstarUlti CastingRange = 22 (7.33 tiles)] |
| blasts | 3, each with a bigger area | 3 projectiles (AttackPattern 11) | yes | [confirmed] mobilematters + sportskeeda + table |
| blast timing | not given | 300 ms apart, ActiveTime 950 | ? | [unconfirmed: tried both guides] [v68 table: table only, skills MorningstarUlti MsBetweenAttacks = 300] |
| blast radii | grow 1 -> 3, no numbers | projectile Radius 0; area radii not on card | ? | [unconfirmed: tried both guides] [v68 table: table only, area_effects_logic MorningstarUltiArea1/2/3 Radius = 270 / 400 / 550 (0.9 / 1.33 / 1.83 tiles)] |
| last blast root | roots / stuns enemies in it | Morningstar root status (SpeedReducePercent 100) | yes | [confirmed] mobilematters + sportskeeda + superfix_status.c |
| root duration | not given | not on card | ? | [unconfirmed: tried both guides] [v68 table: table only, status_effects_logic MorningstarSuperRoot DurationTicks = 20 (1 s)] |
| through walls | not given | PassesEnvironment, AllowAimOutsideMap | ? | [unconfirmed: table only] |

**How it works**
- Three slams land in a line in front of her at set distances (the aim sets direction; the projectile changes range per
  slam, ChangingProjectileCustomRange), damage and area growing each time [confirmed: mobilematters + sportskeeda].
  Sim: has it (client pattern 11 picks a different projectile per attack, hyper.c note).
- Final slam roots enemies inside it [confirmed: two guides]. Sim: has a root status for Morningstar (superfix_status.c).
- Blasts ignore walls (PassesEnvironment) and the aim path is hidden from enemies (HideAimPath) [single-source: table only].
- Star power 42% Burnt: slam areas burn [confirmed: mobilematters + card text]. Sim: `changing_projectile_additional_area`
  no host hook -> missing.
- Hypercharge Drum Solo: the last slam has an extra blast on each side [confirmed: official Jun 2025 notes + hyper.c].
  Sim: re-implemented in hyper.c (side and spacing are a guess: "[?] the side and the unit").

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| throw-and-recall | stars land; recall pulls them back through enemies for more damage | aimed shot (two-way) | throw past an enemy 4-8 tiles away, recall when the enemy stands between her and the stars | unknown (client recall, unmeasured) | own rule |
| no reload while stars out | ammo only returns by recall | passive | both stars thrown and enemy closing -> recall before fighting | has it (table) | own rule |
| growing slam line + root | 3 slams in a line, last one roots | area | enemy 5-7.3 tiles away in front, or enemy hp < 2400 lvl 11 | has it (root status; geometry unmeasured) | own rule (finisher + CC) |
| slams through walls | blasts ignore walls | area | enemy behind a wall 5-7.3 tiles away | unknown | own rule |

Rule sketches:
- throw-and-recall: stars on the ground and an enemy within 1 tile of the line from stars to Lumi -> recall ("lumi_recall_line").
- no reload while stars out: no stars in hand and enemy within 5 tiles -> recall now, then throw ("lumi_rearm").
- growing slam line + root: super ready, enemy 5-7.3 tiles ahead -> super, then throw at the rooted enemy ("lumi_root_combo").
- slams through walls: enemy behind cover 5-7.3 tiles away -> super over the wall ("lumi_wall_slam").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| recall damage | 900 | 800 | official notes 1 Sep 2026 | med | patch after 68.278.1 |
| Half-Time / 42% Burnt star powers | no effect | slow on recall / burning slam areas | mobilematters, card text | low | host gap (no hook) |
| hypercharged side blasts | placed by guess (side, spacing) | an extra blast on both sides | official Jun 2025 notes, hyper.c | low | superfix guess |

## 6. Planner note
super_role: finisher (1000 / 1200 / 1400 slams) + utility (root on the last slam sets up recall hits); some zone.

## 7. Gaps
- Live move speed, super range, blast radii and timing, root duration, recall speed: no source with numbers.
- Needs sim measurement: the recall path damage and pierce, stars landing at walls, slam positions along the line, root
  duration, whether slams pass walls.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Lumi - FAILED (client error twice).
2. https://mobilematters.gg/guides/brawl-stars/brawl-stars-lumi-brawler-guide - 27 Mar 2025: throw 600, recall 900, slams 1000/1200/1400, root, gadgets, star powers.
3. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-june-2025/ - range 26 -> 24, HP 2800 -> 2600, hypercharge text, Ice DoT removed.
4. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ - 12 May 2026: throw speed 3200 -> 3500, HP 3100 -> 3500.
5. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ - 1 Sep 2026: recall 900 -> 800.
6. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-june-2026/ - 3 Aug 2026: Ice gadget 3.9 s -> 3 s, 700 -> 600.
7. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-october-2025 - unload ~9 % slower; Feb/Mar 2026 notes: HP 5800 -> 6200 lvl 11.
8. https://sportskeeda.com/mobile-games/lumi-brawl-stars-main-attack-super-gadget-star-power - two stars, stay until recall, 3 slams, last stuns.
9. Repo: notes/history/hyper_supers.md, history/broken_supers.md, issue47.md, desc_audit.md; engine/native/loader/hyper.c, superfix_status.c.
10. Failed: noff.gg Lumi pages (client error).

SUMMARY | Lumi | Morningstar | values confirmed=8 unconfirmed=9 | behaviours confirmed=8 single-source=3 no-source=0 | custom rules=4 (sim has=2 wrong=0 missing=0 unknown=2) | mismatches high=0 med=1 low=2 | top: recall damage 900 in sim, 800 live since Sep 2026
