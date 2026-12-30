# Pam (codename MinigunDude), batch 16

## 1. Identity
- Live name **Pam**, codename `MinigunDude`, class support, rarity Epic [confirmed: S1 + S6 cards.csv rarity epic].
- HP: live 5000 / 10000 (lvl 1 / 11) [confirmed: S1 matches sim table]; sim 5000 (host spawns her at the power-11 10000, notes/issue22.md).
- Move speed: live 720 ("normal") [confirmed: S2 + table]; sim Speed 720 (2.4 tiles/s).
- Playstyle: long-range sprayer that wins by sustain: shard bursts from range, a healing turret behind the team's line.

## 2. Main attack: Scrapstorm
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per shard | 300 / 600 | Damage 300 | yes | [confirmed: S1 + table] |
| range | 9 tiles | CastingRange 27 = 9 | yes | [confirmed: S1 + S2 + table] |
| reload per ammo | 1.3 s | RechargeTime 1300 | yes | [confirmed: S1 + S2 + table] |
| ammo | 3 | MaxCharge 3 | yes | [confirmed: S1 + table] |
| shards per attack | 9 | ActiveTime 950, MsBetweenAttacks 100, first shot at once (9-10 shots) | likely | [wiki-only: S2] [v68 table: not in tables; shard count is engine logic; fields match notes; shots at 0..900 ms would give 10] |
| spread | 30 degrees (S2) | Spread 60, AttackPattern 3 | unit unclear | [wiki-only: S2] [v68 table: confirmed, skills MinigunDudeWeapon Spread = 60 (AttackPattern 3); matches if the source quotes the half-angle (table Spread is the full fan in degrees, gadget_check.py); same 2:1 for 7 brawlers] |
| projectile speed | 4130 | Speed 4130 | yes | [confirmed: S2 + table] |
| shard width | n/a | Radius 50 (0.17 tiles) | n/a | [unconfirmed: tried S1, S2] [v68 table: table only, projectiles_logic MinigunDudeProjectile Radius = 50 (0.17 tiles)] |
| hits to charge super | 15 shard hits (6.825 % a hit, old) | UltiChargeMul 90 | unknown | [wiki-only: S2] [v68 table: not in tables; hits-to-super is a formula result; UltiChargeMul 90 matches notes (UltiChargeUltiMul 130)] |

**How it works**
- A burst of single shards fired one by one over about 1 s while she can keep walking (CanMoveAtSameTime), sprayed in a fan
  around the aim line [confirmed: S2 + S6 card text "sprays a large area with bursts"]. Sim: libg's own attack code (pattern 3);
  has it, shard order and fan not measured.
- Straight, no pierce, no bounce; each shard stops on the first enemy or wall [single-source (wiki-only): S2]. Sim: same client projectile code.
- No knockback, slow or other effect; at long range only some shards hit, so damage grows as she gets closer [single-source (wiki-only): S2].
  Sim: same (geometry of the fan).
- Walls block the shards, bushes do not [unconfirmed: tried S1, S2, S3; standard projectile]. Sim: client projectile code.
- Star Power Mama's Hug (each hit heals Pam and allies nearby) [confirmed: S1 + S3 + texts.csv]. Sim: missing (card off,
  notes/issue47.md: no host hook).

## 3. Super: Mama's Kiss
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| throw range | 5 tiles | CastingRange 15 = 5 | yes | [confirmed: S1 + S2 + table] |
| flask flight | lobbed, speed 1196 | Indirect, Speed 1196, ForceValidTile | yes | [confirmed: S2 + table] |
| turret HP | 3040 / 6080 at the build; 3300 / 6600 since 16 Sep 2026 | HealingStation 3040, kept at 3040 in battle (not x2) | **no** at lvl 11 | [confirmed: S4 + S5 + table; notes/issue22.md] |
| heal per second | 500 / 1000 (10 % of Pam's HP) at the build; 600 / 1200 since 16 Sep 2026 | data -10 % of owner HP (DamageScaleType 2); host 14 % of Pam's max HP every 20 ticks | **no** (sim 1400 vs 1200) | [confirmed: S4 + S5 + table] |
| heal radius | 3.33 tiles | HealingStationHeal Radius 1000 = 3.33 | yes | [confirmed: S2 + table] |
| duration | until destroyed | area TimeMs 600000; MaxSpawns 1 | yes | [wiki-only: S2] [v68 table: table only, area_effects_logic HealingStationHeal TimeMs = 600000 (600 s)] |
| turrets at once | 1 | NumSpawns 1, MaxSpawns 1 | yes | [confirmed: S6 card text + table] |
| hypercharged turret HP | 4200 at the build; 4500 since 16 Sep 2026 | OverchargedHealingStation 4200 | yes at build | [confirmed: S4 + S5 + table] |
| hypercharge overheal | decaying shield past max HP | OverHealTicks 150, MaxOverHeal 6000, x80 % | modelled | [confirmed: texts.csv + S1; host hyper.c] |

**How it works**
- Lobbed throw (goes over walls), lands on a walkable tile and becomes a stationary turret with its own HP that enemies can
  shoot [confirmed: S2 + table ForceValidTile + Minion_Building]. Sim: has it (summon spawns, super_audit summons works).
- The turret heals Pam and teammates in a 3.33-tile circle once a second while it stands; it does not heal itself or enemies
  [confirmed: S2 + S6 card text]. Sim: superfix.c superfix_summon_area + HOT_EVERY 20 ticks; has it, amount wrong (14 %).
- A new turret replaces the old one [single-source (wiki-only): S2]. Sim: MaxSpawns 1 in libg; has it (not measured here).
- No damage by default; Star Power Mama's Squeeze makes it damage enemies in range [confirmed: S1 + S3]. Sim: missing (card off).
- Gadget Pulse Modulator heals everyone in the turret's range at once [confirmed: S3 + desc_audit]. Sim: unknown (desc_audit
  lists it with no host kind).
- Hypercharge (Mama's Love): heals on deploy and overheals into a decaying shield [confirmed: texts.csv + S1]. Sim: has it
  (hyper.c oc_heal_areas + hyper_overheal; guesses on OverHealTicks as decay time).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| healing turret | 3.33-tile heal circle, 1000-1200/s at lvl 11, turret can be shot | summon (lobbed) | after the first trade: a mate or Pam below 70 % hp, turret placed 2-4 tiles behind the team behind a wall | has it wrong (heal 14 %, turret HP not scaled) | own rule |
| stand in the heal | Pam and mates fight inside the circle | area (passive) | turret alive and hp < 90 %: stay within 3 tiles of it while trading | has it | own rule |
| close-in spray | more shards hit nearer the target | aimed shot (burst) | enemy within 5-6 tiles for full bursts; beyond 7 tiles only poke | has it | own rule |
| hypercharged overheal | heals past max into a shield | summon | team at full hp before a push | has it (guessed decay) | own rule (hypercharge only) |

Rule sketches:
- turret: `super ready and (my hp < 70 % or a mate within 4 tiles < 70 %) and no turret alive -> throw turret 2-3 tiles behind me, wall between it and the enemy ("turret behind cover")`.
- heal zone: `turret alive and my hp < 90 % and enemy not within 3 tiles -> fight from inside its 3.33-tile circle ("hold the heal")`.
- spray: `enemy within 6 tiles and ammo >= 1 -> fire; enemy at 7-9 tiles -> fire only with 3 ammo ("full burst range")`.

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| turret heal | 14 % of Pam's max HP a second (1400 at P11) | 10 % at the build (1000), 12 % since 16 Sep 2026 (1200) | S4, S5, table, notes/issue22.md | med | superfix guess (owner's clip; maybe with the Super Turret gear +20 %) |
| turret HP | 3040 (power-1 table HP, never scaled) | 6080 at the build, 6600 since 16 Sep 2026 (lvl 11) | S4, S5, notes/issue22.md | med | host bug (summons keep power-1 HP) |
| Mama's Squeeze / Hug | not run | turret damage / heal on hit | S1, S3, notes/issue47.md | low | host (star powers off) |

## 6. Planner note
super_role: **heal_team** + **summon** (a stationary heal zone that the team fights around; no damage, so never a finisher).

## 7. Gaps
- Exact shard count and fan shape in the sim (9 or 10 shots from ActiveTime 950 / 100 ms): measure one burst.
- Whether the owner's clip (14 %) had the Super Turret gear; the live rate without it.
- Whether walls block shards on live (assumed yes); current hits-to-super (15 is from 2018).

## 8. Sources
1. https://metaforge.app/brawlstars/brawlers/pam - (stored copy) 5000 / 10000 HP, 300 dmg, 9 tiles, 1.3 s, 3 ammo, super 5 tiles, hypercharge text, star powers (values shown raw).
2. https://liquipedia.net/brawlstars/Pam - (stored copy) 9 shards, 30 degree spread, projectile 4130, heal radius 3.33, throw 5, 15 hits, history 2017-2023.
3. https://game8.co/games/Brawl-Stars/archives/317108 - (stored copy, page dated Aug 2021) old 4800 HP, 9 x 260, turret 2800 / 360 hps, gadget and star power texts.
4. https://seemeta.com/en/brawl-stars/balance-changes - balance log (last updated 2026-12-07): 16 Sep 2026 turret 3040 -> 3300, healing 500 -> 600, HC turret 4200 -> 4500.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - official notes posted 1 Sep 2026, changes on 16 Sep: same Pam lines.
6. Game tables of the sim build (bsrl-game assets): skills.csv, characters.csv, area_effects_logic.csv, cards.csv, localization/texts.csv.
7. Repo: notes/issue22.md, notes/issue19-final.md, notes/history/hyper_supers.md, notes/issue47.md, engine/native/loader/superfix.c, hyper.c.

SUMMARY | Pam | MinigunDude | values confirmed=13 unconfirmed=5 | behaviours confirmed=7 single-source=3 no-source=1 | custom rules=4 (sim has=3 wrong=1 missing=0 unknown=0) | mismatches high=0 med=2 low=1 | top: turret heals 14 % (1400) in sim; live 12 % since Sep 2026
