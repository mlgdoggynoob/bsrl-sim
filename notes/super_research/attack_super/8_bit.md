# 8-Bit (codename Arcade), batch 4

## 1. Identity
- Live name **8-Bit**, codename `Arcade`, class damage dealer [confirmed: texts.csv TID_ARCADE_SHORT_DESC + S3].
- HP: live 5200 / 10400 (lvl 1 / 11) [confirmed: S3 matches sim table]; sim 5200. Older guides give 4800 / 5000 (S1, S4: pre-buff).
- Move speed: live "very slow" [confirmed: S1 + S3]; sim Speed 580 (1.93 tiles/s, slowest band).
- Playstyle: long-range burst shooter who plants a Damage Booster turret and fights from inside its aura.
- Build check: the table has the June 2026 Buffies (Plugged In allies 15 %) and the pre-4-Aug-2026 super charge 99, so the
  sim build sits between the June 2026 update and 4 Aug 2026 (S5).

## 2. Main attack: Blaster Beams
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per beam | 340 / 680 | Damage 340 | yes | [confirmed: S3 + table] |
| beams per attack | 6 | ActiveTime 650, MsBetweenAttacks 100, 1 bullet each (sim measured 6 x 680 = 4080) | yes | [confirmed: S1 + S4 + host probe hyper5/g.md] |
| range | 10 tiles ("very long") | CastingRange 30 = 10 tiles | yes | [confirmed: S3 + table] |
| reload | 1.50 s (S3) | RechargeTime 1350 | no? | [unconfirmed: tried S3 only; no patch line found in S5 / S6 / S7] [v68 table: different, skills ArcadeWeapon RechargeTime = 1350 (1.35 s); S3 gives 1.50 s; no patch date named on the line, so source may be stale or newer] |
| ammo | 3 | MaxCharge 3 | yes | [confirmed: S3 + table] |
| spread | "slight spread" | Spread 18, AttackPattern 3 | yes (text) | [confirmed: texts.csv + S2] |
| projectile speed / width | not given | Speed 4500 (15 tiles/s), Radius 50 | n/a | [wiki-only: table] [v68 table: table only, projectiles_logic ArcadeProjectile Speed = 4500 (15 tiles/s); Radius 50] |
| move while shooting | yes | CanMoveAtSameTime | yes | [wiki-only: table] |

**How it works**
- Straight burst of 6 beams over ~0.6 s with a small random spread; each beam stops at the first enemy, no pierce
  [confirmed: texts.csv "damage any opponent they hit" + S1]. Sim: libg's Attack skill; has it (4080 at a clean spot).
- Blocked by walls (normal projectile, not Indirect) [single-source (wiki-only): table]. Sim: same code path.
- No on-hit effect (no knockback, slow, poison) [confirmed: S1 + table]. Sim: same.
- Inside his own booster each beam does +35 % [confirmed: S4 + table]. Sim: DamageBoost area -> env.c my_root percent; has it.
- Hypercharge (Buffied, June 2026): infinite ammo and he can cancel a burst with a new one [confirmed: S5 + table
  ArcadeWeaponOvercharged RechargeTime 100, AllowReactivation]. Sim: overcharged skill data used by libg; has it? (not measured).

## 3. Super: Damage Booster
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| throw range | 5 tiles (S3 "5-tile") | CastingRange 15 = 5 tiles, lobbed (Indirect, Gravity 170) | yes | [confirmed: S3 + table] |
| booster HP | 2800 lvl 1 | DamageBooster Hitpoints 2800 | yes | [confirmed: S4 + table] |
| damage boost | +35 % | area DamageBoost Damage 35 | yes | [confirmed: S4 + table] |
| aura radius | not given (SP: +50 %) | Radius 1000 = 3.33 tiles; SP row 1500 | yes (ratio) | [confirmed: S2 + S3 + table for +50 %] |
| SP Boosted Booster extra | +15 % damage | DamageBoost_larger 50 | yes | [confirmed: S2 + S3 + table] |
| lifetime | until destroyed | TimeMs 600000, Speed 0 | yes | [wiki-only: table] [v68 table: table only, area_effects_logic DamageBoost TimeMs = 600000 (600 s)] |
| count | one at a time | MaxSpawns 1 | yes | [wiki-only: table] [v68 table: confirmed, skills ArcadeUlti MaxSpawns = 1] |
| super charge rate | 80 since 4 Aug 2026 | UltiChargeMul 99 | **no** | [confirmed: S5 official + S6] |
| HC turret shot | 230 / shot (S4), "laser" | AutoAttackDamage 230, 250 ms, range 27 = 9 tiles | yes | [confirmed: S4 + table] |

**How it works**
- Lobbed over walls to a target spot up to 5 tiles away, where a stationary turret (Minion_Building) stands until killed;
  a new one replaces the old [confirmed: texts.csv + table]. Sim: libg summon; superfix_summon_area gives it its area
  (issue19-final.md); has it.
- Every friendly brawler inside 3.33 tiles deals +35 % damage, 8-Bit included [confirmed: texts.csv "all friendly
  Brawlers" + S4]. Sim: DamageBoost type 10 in superfix_status.c, applied in my_root; has it.
- The turret itself does not attack (normal) [confirmed: S1 + table, no AutoAttack columns]. Sim: same.
- Hypercharge (Aimbot): the turret shoots nearby enemies, 230 per shot, 4 bursts [confirmed: texts.csv + S4 + table]. Sim:
  DamageBoosterOvercharge fires (2484 dmg in c1.md probe); has it.
- Gadget Cheat Cartridge teleports him to the booster [confirmed: S1 + S2]. Sim: not checked here (gadget).
- SP Plugged In: +25 % self speed near the booster, allies +15 % (June 2026; 10 % since 4 Aug 2026) [confirmed: S5 + table].
  Sim: issue47 "applies a status ... no data-only hook": missing (star power, cards off by default).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| damage aura turret | +35 % damage to team inside 3.33 tiles | summon (area) | plant 2-4 tiles behind the front, at a choke or an objective; replant when destroyed | has it | own rule |
| fight inside the aura | stay within 3.33 tiles of the booster while shooting | positioning | booster alive and enemy within 10 tiles | has it (aura) | own rule (like a stay-in-zone rule) |
| long slow burst | 6 x 680 at 10 tiles, slow body | aimed shot | keep 7-10 tiles; avoid brawls | has it | snipe_band (Piper) / avoid_brawl |

Rule sketches:
- turret: `super ready and an enemy within 10 tiles and no booster alive -> throw booster 2-4 tiles behind me toward the fight ("plant booster")`.
- aura: `booster alive and I am > 3 tiles from it and enemy in range -> move back inside 3 tiles of it while shooting ("stay in boost")`.

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| super charge rate | 99 | 80 (4 Aug 2026) | S5 official, S6 | med | patch after 68.278.1 |
| Plugged In ally speed | 15 % (and the SP is not modelled) | 10 % (4 Aug 2026) | S5, S6 | low | patch after 68.278.1 |
| Boosted Booster ammo spawn | not modelled; table not checked | 5 s (was 3 s, 8 Jul 2026) | S5 | low | patch / host missing |
| reload | 1350 ms | 1.50 s (one source) | S3 | low | unknown (unconfirmed) |

## 6. Planner note
super_role: **zone** + **utility** (a team damage aura that holds ground), not a finisher. Throw it where the team fights,
then fight inside it.

## 7. Gaps
- Reload 1.35 s vs 1.50 s: no second source; check the live in-game value.
- Hypercharge rate (-15 % on 8 Jul 2026, OverchargeChargeMul 30 in table): before or after, not settled.
- Whether the booster aura reaches allies that are behind walls (no RequireLineOfSight: should); not measured.

## 8. Sources
1. https://game8.co/games/Brawl-Stars/archives/317085 - (stored copy, old) 6 x 320 lvl 1, HP 4800, very slow, gadgets.
2. https://noff.gg/brawl-stars/brawler/8-bit - (stored copy) Boosted Booster +50 % range +15 % damage, "slight spread".
3. https://metaforge.app/brawlstars/brawlers/8-bit - (stored copy) 5200/10400, 340/680, 10 tiles, 1.50 s, 3 ammo, 5-tile super.
4. https://gamewith.net/brawl-stars/48124 - (stored copy, older HP 5000) booster 2800 HP, +35 %, HC 230 per shot.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official (posted 3 Aug 2026, stored 2026-11-11): Buffies, 8 Jul and 4 Aug maintenance lines.
6. https://seemeta.com/en/brawl-stars/balance-changes - (2026-12-07) same 8-Bit lines with dates.
7. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - (1 Sep 2026) only a Brawl Arena line.
8. Game tables: skills.csv, characters.csv, area_effects_logic.csv, status_effects_logic.csv, localization/texts.csv.
9. Repo: notes/issue19-final.md, superfix_status.c, superfix.c, notes/issue47.md; /mnt/project-files .task-notes/hyper5/g.md, hyper-wave4/c1.md.
10. FAILED: lootbar.com 8-Bit guide (site error); zh.moegirl.org.cn 8-Bit (JS page, no content).

SUMMARY | 8-Bit | Arcade | values confirmed=12 unconfirmed=5 | behaviours confirmed=10 single-source=1 no-source=0 | custom rules=3 (sim has=3 wrong=0 missing=0 unknown=0) | mismatches high=0 med=1 low=3 | top: super charge rate 99 in sim, 80 live since 4 Aug 2026
