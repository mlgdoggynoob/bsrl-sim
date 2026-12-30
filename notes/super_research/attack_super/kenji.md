# Kenji (codename Samurai) - attack and super research (batch 13)

## 1. Identity
- Live name **Kenji** (table display "Samurai" is a placeholder; desc_audit card texts say Kenji), codename `Samurai`,
  class assassin, rarity Legendary [wiki-only: fandom (stored copy) [2]].
- HP: sim 4000 (lvl 11: 8000); live 4000 / 8000 since 16 Dec 2025 (from 3800) [confirmed: fandom [2] + brawlplanet Dec
  2026 [3] + table].
- Move speed: sim 820 u/s (2.73 tiles/s); live "very fast" [confirmed: fandom [2] + table]. brawlplanet lists 855 (site
  scale, +35 over the table as for Shade).
- Playstyle: melee diver whose attack alternates a short damaging dash and a wide slash, healing 35 % of damage dealt;
  the super throws a fish over walls and slashes a cross there while Kenji is untouchable.

## 2. Main attack: Dash 'n' Slash
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| dash damage | 750 / 1500 | 750 (SamuraiWeaponDash) | yes | [confirmed] brawlplanet [3] + table |
| dash length | 2.7 tiles ("a few tiles") | 2.67 tiles (CastingRange 8, AlwaysCastAtMaxRange) | yes | [confirmed] brawlplanet [3] + table |
| dash speed | not given | ChargeSpeed 2700 | ? | [unconfirmed: tried fandom, brawlplanet] [v68 table: table only, skills SamuraiWeaponDash ChargeSpeed = 2700 (9 tiles/s)] |
| slash damage | "moderate" | 1000 (SamuraiWeaponSlash) | ? | [unconfirmed: tried fandom, brawlplanet, noff (failed)] [v68 table: table only, skills SamuraiWeaponSlash Damage = 1000 (2000 lvl 11)] |
| slash range | "close range" | 3.67 tiles (CastingRange 11) | ? | [unconfirmed: tried fandom, brawlplanet] [v68 table: table only, skills SamuraiWeaponSlash CastingRange = 11 (3.67 tiles)] |
| slash width | "wide arc" | Spread 300 | ? (unit) | [wiki-only: fandom [2]] [v68 table: table only, skills SamuraiWeaponSlash Spread = 300] |
| reload | 1 s (0.8 -> 1 s, 10 Dec 2024) | 1000 ms per bar | yes | [confirmed] fandom [2] + brawlplanet [3] + table |
| ammo | not given | 3 | ? | [unconfirmed: tried fandom, brawlplanet] [v68 table: table only, skills SamuraiWeaponDash MaxCharge = 3] |
| lifesteal | 35 % of damage to brawlers | trait SamuraiLifeSteal (value not on card) | ? | [wiki-only: fandom [2]] [v68 table: confirmed, traits SamuraiLifeSteal Value = 35] |
| super charge rate | cut 35 % (14 Nov 2024) | UltiChargeMul 115, UltiChargeUltiMul 65 | ? | [wiki-only: fandom [2]]; 65 = 100 - 35 looks like the cut but is unmeasured [v68 table: table only, characters Samurai UltiChargeUltiMul = 65] |

**How it works**
- Shots alternate: dash, then slash, then dash (SkillChangeType 4 / 5, SecondarySkill) [confirmed: fandom + table].
  Sim: client skill switch; dash_escape in roles.py already uses the dash.
- Dash: a short forward dash that damages enemies on its line; a nearby wall cuts it short [single-source (wiki-only): fandom].
  Sim: client Charge type 4; wall stop unknown.
- Slash: a wide close-range katana arc [single-source (wiki-only): fandom]. Sim: client melee Attack row.
- Heals 35 % of damage dealt to brawlers; damage buffs raise the heal [single-source (wiki-only): fandom]. Since 1 Sep 2026 he no longer
  heals from hitting shields [confirmed: official Aug 2026 notes [4]]. Sim: trait SamuraiLifeSteal is client data; the
  heal is unmeasured, and the shield bug may be present (build is earlier).
- Dashi Dash gadget: attacks are only dashes for 3 s [confirmed: fandom + desc_audit]. Sim: "not doable" (issue46:
  server attack chain).

## 3. Super: Slashimi
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per slash | "high" | 1300 (SamuraiUlti) | ? | [unconfirmed: tried fandom, brawlplanet] [v68 table: table only, skills SamuraiUlti Damage = 1300 (2600 lvl 11)] |
| throw range | not given | 7.33 tiles (CastingRange 22), lobbed (Indirect) | ? | [unconfirmed: tried fandom, brawlplanet] [v68 table: table only, skills SamuraiUlti CastingRange = 22 (7.33 tiles)] |
| slashes | 2, a cross | X of 2 lines at +-45 deg to the throw (superfix) | yes (count) | [confirmed] fandom [2] + notes/history/broken_supers.md |
| slash length | not given (+30 % with Studied the Blade) | 600 u each way = 4 tiles a line (host guess) | ? | [unconfirmed: tried fandom, brawlplanet] [v68 table: not in tables; 600 u is a host guess; no length field. Star power +30 % = cards Samurai_unique Value 30] |
| slash width | not given | 250 u half-width incl. victim radius (host guess) | ? | [unconfirmed: tried fandom] [v68 table: not in tables; 250 u half-width is a host guess; area row has only TimeMs and Type] |
| hits at the centre | both slashes (implied) | once per area | no | [wiki-only: fandom [2] "targets in the center for maximum damage"] [v68 table: not in tables; hits per target at the centre is server logic; no count field on the area] |
| hypercharge pull | 5 tiles, 1 s, pulls inward | SamuraiOverchargedPullInArea r1500, Pushback -50 | yes | [confirmed] fandom [2] + table (host measured 800 -> 500 u) |

**How it works**
- He throws a fish over walls; it lands and the cross slash happens there [confirmed: fandom + table Indirect projectile
  spawning SamuraiCrossSlashArea]. Sim: has it via superfix (`superfix_moves_area`; the slash is server code).
- The first slash starts at the corner nearest Kenji, the second is 90 deg anticlockwise [single-source (wiki-only): fandom]. Sim: both
  slash lines at once, no order -> small timing difference.
- While the super runs he is invulnerable and cleansed of negative effects, then returns to where he started
  [single-source (wiki-only): fandom]. Sim: the table's SamuraiHide status (root, invisibility, shield) from the cast, ended at the slash
  by superfix_status_cancel; whether the shield equals invulnerability, and the cleanse, are unmeasured.
- His dash path to the fish could be interrupted by walls on large maps; fixed 11 Nov 2026 [confirmed: official Nov 2026
  notes [5]]. Sim: the old behaviour may be present; affects large maps only.
- The cross cannot be aimed over the map edge [single-source (wiki-only): fandom]. Sim: unknown.
- Studied the Blade: slices 30 % longer [confirmed: fandom + desc_audit card]. Sim: libg reads the card (star_audit
  LIVE), but the superfix geometry is a fixed SLASH_H, so it likely has no effect [unconfirmed].

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| dash/slash chain | shots alternate: 2.67-tile damaging dash, then a 3.67-tile wide slash | dash | dash in from 2.5-3 tiles, slash right after; dash out at hp < 35 % | has it (client switch) | dash_escape for the out; own rule for the combo |
| lifesteal | heals 35 % of damage to brawlers | passive | trade hits at < 3 tiles even at 50 % hp | unknown (client trait, unmeasured) | own rule |
| cross slash | X of 2 slashes at the landing, centre hit twice | area | enemy within ~1 tile of the landing point, 4-7 tiles away, over walls | has it wrong (centre once, size a guess) | own rule |
| untouchable super | invulnerable and cleansed while the super runs | area (self) | hp < 40 % and a lethal hit incoming, or stunned/slowed | has it wrong? (shield + root; unmeasured) | super_escape-like (dodge) |
| Nigiri Nemesis | 60 % less damage from the next hit after 5 s untouched | passive | open a fight after 5 s out of combat | missing (issue47: off) | own rule |

Rule sketches:
- dash/slash: next shot is dash, enemy 2-3 tiles -> dash at it, then slash ("kenji_dash_slash").
- lifesteal: enemy within 3 tiles, hp > 40 %, enemy hp < own hp -> stay and trade ("kenji_lifesteal_trade").
- cross slash: super ready, enemy 4-7.3 tiles away, predicted to stay near its spot -> throw onto it ("kenji_cross_centre").
- Nigiri Nemesis: no damage taken for 5 s -> engage ("kenji_nemesis_open").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| cross centre damage | one hit (1300) for any target in the X | centre hit by both slashes (2600) | fandom (implied) | med | superfix guess |
| slash length / width | 600 u each way, 250 u half-width | not documented (+30 % with Studied the Blade) | history/broken_supers.md "guess" | med | superfix guess |
| Studied the Blade | likely no effect on the host's X | +30 % slice length | fandom, desc_audit | low | superfix guess (fixed size) |
| heal from shields | may heal from hitting shields | no longer, 1 Sep 2026 | official Aug 2026 notes | low | patch after 68.278.1 |
| super dash vs walls | may be cut by walls on big maps | fixed 11 Nov 2026 | official Nov 2026 notes | low | patch after 68.278.1 |
| Nigiri Nemesis | no effect | 60 % reduction | fandom, issue47 | low | host gap (no hook) |

## 6. Planner note
super_role: finisher (two 1300 slashes over walls) + escape_dash / utility (he is untouchable while it runs and comes
back to his start).

## 7. Gaps
- Live slash damage, super damage, throw range, slash length, hide duration: no source with numbers.
- Needs sim measurement: lifesteal amount; where Kenji is during and after the super (stays, moves, returns) and whether
  he can be damaged; damage at the cross centre; Studied the Blade on the host's X; dash stop at walls.

## 8. Sources
1. Repo: sim_cards/Samurai.md; notes/history/broken_supers.md; engine/native/loader/superfix_moves.c (SLASH_H 600, SLASH_W 250),
   superfix_status.c; notes/history/issue46.md, issue47.md, desc_audit.md; .task-notes/hyper-wave4/c5.md (pull measured).
2. https://brawlstars.fandom.com/wiki/Kenji - fandom (stored copy): text, 35 % lifesteal, cross order, invulnerable,
   history to 16 Dec 2025 (HP 3800 -> 4000, reload 0.8 -> 1 s, super charge -35 %, hypercharge pull 5 tiles).
3. https://www.brawlplanet.com/brawlers/kenji - brawlplanet (Dec 2026): HP 4000, 750, 2.7 tiles, 1 s, speed 855 (site scale).
4. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ - official, 1 Sep 2026: no healing from shields.
5. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026: super dash wall fix.
6. Failed: https://www.noff.gg/brawl-stars/app/brawler/kenji (client_error).

SUMMARY | Kenji | Samurai | values confirmed=5 unconfirmed=12 | behaviours confirmed=6 single-source=5 no-source=0 | custom rules=5 (sim has=1 wrong=2 missing=1 unknown=1) | mismatches high=0 med=2 low=4 | top: cross centre hit once, slash size guessed (superfix)
