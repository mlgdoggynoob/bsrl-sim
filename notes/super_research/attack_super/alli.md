# Alli (codename Stalker), batch 4

## 1. Identity
- Live name **Alli**, codename `Stalker`, class assassin, rarity Mythic [confirmed: S2 + S3]. Released 26 Jun / Jul 2025 (S1, S2).
- HP: live 3900 / 7800 (lvl 1 / 11) [confirmed: S3 matches sim table]; sim 3900. S1 says 7600 and S2 8200 (stored copies,
  disagree with each other and with the table; no HP change found in S4 / S5 / S6).
- Move speed: live 770 base, 1020 enraged [confirmed for 770: S1 + table; 1020 wiki-only: S1]; sim Speed 770 (2.57 tiles/s).
- Playstyle: dash assassin that lurks in bushes / water, uses stealth from her super to open with a big first hit, and
  speeds up (enrage) when chasing a hurt enemy.

## 2. Main attack: Swamp Swipe
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1300 / 2600 | Damage 1300 (dash and jump) | yes | [confirmed: S1 + S3 + table] |
| dash length (ground) | "0.67 tiles" (S1, S3), scales with move speed | CastingRange 8 = 2.67 tiles, AlwaysCastAtMaxRange | unclear units | [unconfirmed: tried S1, S3; 0.67 looks like a different unit] [v68 table: different, skills StalkerWeaponDash CastingRange = 8 (2.67 tiles); units of live figure unclear; table range 2.67 tiles, AlwaysCastAtMaxRange true] |
| leap length (bush / water) | "1 tile" (S1) | StalkerWeaponJump CastingRange 11 = 3.67 tiles | unclear units | [unconfirmed: tried S1] [v68 table: different, skills StalkerWeaponJump CastingRange = 11 (3.67 tiles); units of live figure unclear] |
| reload (dash / leap) | 2.1 s / 2.8 s | RechargeTime 2100 / 2800 | yes | [confirmed: S1 + S3 + table] |
| ammo | 3 | MaxCharge 3 | yes | [confirmed: S3 + table] |
| dash / leap speed | 1970 / 2680 u/s (S1) | ChargeSpeed 4000 / 9000 | no (units?) | [wiki-only: S1] [v68 table: different, skills StalkerWeaponDash ChargeSpeed = 4000 (13.3 tiles/s); StalkerWeaponJump ChargeSpeed 9000; both differ; live units likely not table units] |
| leap landing area | not given | StalkerWeaponJumpArea Radius 450 (1.5 tiles), RequireLineOfSight | n/a | [wiki-only: table] [v68 table: table only, area_effects_logic StalkerWeaponJumpArea Radius = 450 (1.5 tiles)] |
| hits to charge super | 4 hits (32.5 % each) | UltiChargeMul 100 | unknown | [wiki-only: S1] [v68 table: not in tables; hits-to-super is a formula result; UltiChargeMul 100 matches notes, no per-hit charge column] |
| projectiles / spread | none (dash) | BehaviorType Charge | yes | [confirmed: S1 + table] |

**How it works**
- Aimed dash forward a fixed distance (AlwaysCastAtMaxRange), swiping what she passes [confirmed: texts.csv + S1]. Sim: the
  native charge moves her, env.c charge_contact_tick hits every enemy within 250 u of her path once (re-implemented); has it.
- From a bush or water she leaps instead (longer, slower reload, a landing hit) [confirmed: texts.csv + S2 + S3]. Sim:
  unknown: the swap to StalkerWeaponJump is SecondarySkill / SkillChangeType 1 and no host code for it was found.
- Dash length scales with her movement speed (so enraged dashes go further) [single-source (community): S1 + S10, two guides].
  Sim: unknown (the host lays the path from the skill's range and ChargeSpeed).
- Walls: a dash stops at walls; the leap's landing hit needs line of sight [single-source (wiki-only): table RequireLineOfSight]. Sim: native mover stops at walls; landing area unknown.
- No knockback / stun on hit [confirmed: S1 + table, no pushback column]. Sim: same.
- Gadget Feed the Gators: next attack heals 100 % of damage [confirmed: S1 + texts.csv]. Sim: missing (notes/history/issue46.md:
  "her dash damage never reaches env.c's root; no heal").

## 3. Super: Stalker
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| stealth duration | 7 s | StalkerUltiInvisible DurationTicks 140 = 7 s | yes | [confirmed: S1 + table] |
| stealth pulse | pulsing | on 40 ticks (2 s) / off 10 ticks (0.5 s) | yes | [confirmed: texts.csv + table] |
| attacks reveal? | no | Invisibility=attacks_dont_reveal | yes | [confirmed: texts.csv + S3 + table] |
| next-attack bonus | % of target's CURRENT hp, higher hp = more | DamageBoostTargetCurrentHealthPercent 25, CancelOnChargeEnd | yes | [confirmed: texts.csv + S1] |
| bonus floor | "2600 minimum, 5200 vs some targets" (S1) | host: min 500 x level scale, max the hit's own damage | partly | [unconfirmed: tried S1, S2, S3 for the formula] [v68 table: not in tables; no minimum or cap column in the status row; floor is host logic] |
| range / cast | self cast, instant | BehaviorType StatusEffect, no range | yes | [confirmed: table + S3] |
| hypercharge | bonus = 25 % of MAX hp, heals 20 % of damage | card 319 Value1 25 / Value2 20 | yes | [confirmed: S6 official Oct 2025 + table] |

**How it works**
- Self status: pulsing invisibility for 7 s; attacking does not end it [confirmed: texts.csv + S1 + table]. Sim: the status
  sets char +0x97c in its on phases and encode.c drops an invisible enemy beyond its reveal distance from the observation;
  has it (earlier notes said "env ignores it"; issue #19 added the encoder rule).
- Her next main attack after the super adds 25 % of the target's current HP (capped at the hit's damage, so at most double)
  [confirmed: texts.csv + S2 "double regular damage"]. Sim: env.c stalk_boost on the dash contact; probe in
  hyper-notes.md: 2600 -> 3900 at 5200 target HP; has it.
- The boost ends after that dash (CancelOnChargeEnd) [confirmed: table + host probe c1.md]. Sim: has it.
- The super briefly reveals enemies to her [single-source (wiki-only): S10]. Sim: unknown.
- Hypercharge: max-HP based boost and 20 % lifesteal [confirmed: S6 + texts.csv]. Sim: hyper.c hyper_stalk; has it (heal untested).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| dash attack | 2.67-tile swipe dash, hits along the path | dash | enemy within 2.7 tiles, or as a gap closer; keep 1 ammo to escape | has it | dash_escape (escape part) |
| bush / water leap | longer leap with landing hit from cover | dash from bush | in a bush or water, enemy 2.7-3.7 tiles away | unknown | own rule |
| stealth opener | 7 s pulsing stealth; first hit +25 % of target's current hp | self status + next attack | target hp > 70 %, enemy within ~6 tiles, out of their sight | has it | cloak_* (Sandy) partly; own rule for the boost |
| enrage (BloodHunt) | faster (770 -> 1020) when chasing an enemy below 50 % hp | passive | visible enemy hp < 50 % within ~8 tiles | unknown (issue47: state not exposed) | own rule |

Rule sketches:
- leap: `I am in a bush or water and an enemy is 2.7-3.7 tiles away and ammo >= 1 -> leap at it ("pounce from cover")`.
- stealth opener: `super ready and nearest enemy hp > 70 % and within 6 tiles -> super, walk in, dash ("stalk: big first hit")`.
- enrage: `visible enemy hp < 50 % within 8 tiles -> chase it ("blood hunt")`.

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Feed the Gators heal | no heal | next attack heals 100 % of damage | notes/history/issue46.md, S1, texts.csv | low (gadget) | host bug (dash damage bypasses the root's lifesteal) |
| bush / water leap | unknown whether it ever swaps to the leap | leaps from bush / water | texts.csv, S2 | med if missing | unknown |
| HP | 3900 / 7800 | S1 7600, S2 8200, S3 7800 | S1-S3 | low (sources disagree) | unknown |
None else found.

## 6. Planner note
super_role: **stealth** (approach unseen) + **finisher** in reverse (the boost is largest on a full-HP target, so open on a
fresh enemy, not a low one). Attack dash also serves escape_dash.

## 7. Gaps
- Live dash and leap distances in tiles (wiki "0.67 / 1" conflicts with 2.67 / 3.67 in the table): measure the sim's dash.
- Whether the sim swaps to StalkerWeaponJump in bushes / water, and whether enrage (Stalker_Hunt, BloodHunt Values 10000) runs.
- The exact bonus floor (S1 "2600 minimum"); the host uses libg's 0xc70898 with min 500 x scale.
- The "reveal enemies" part of the super (S10 only).

## 8. Sources
1. https://liquipedia.net/brawlstars/Alli - (stored copy) speeds 770/1020/1970/2680, dash 0.67 / leap 1, 2600 dmg, 2.1 / 2.8 s, 32.5 %/hit, 7 s stealth, HP 7600.
2. https://www.sportskeeda.com/mobile-games/alli-brawl-stars-main-attack-super - (stored copy) Mythic, HP 8200, leap in bush/water, "double damage".
3. https://metaforge.app/brawlstars/brawlers/alli - (stored copy) 3900/7800, 1300, 2.10 s, 3 ammo, HC 25 % / 20 %.
4. https://seemeta.com/en/brawl-stars/balance-changes - (2026-12-07) only Feb 2026 Cold-Blooded cooldown 14 -> 16 s.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - (stored, posted 3 Aug 2026) only a NanoPower line.
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-october-2025 - official (posted 24 Nov 2025): HC heals 20 %, max-HP instead of current.
7. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-august-2026 - (1 Sep 2026) no Alli balance line.
8. Game tables: skills.csv, status_effects_logic.csv, area_effects_logic.csv, character_components_logic.csv, localization/texts.csv.
9. Repo: engine/native/loader/env.c (stalk_boost, charge_contact_tick), superfix_status.c, hyper.c, notes/history/issue46.md, issue47.md; /mnt/project-files hyper-notes.md, .task-notes/hyper-wave4/c1.md (probe numbers).
10. https://mobilematters.gg/guides/brawl-stars/alli-best-build - (3 Jul 2025) range scales with speed, super reveals enemies (old SP / gadget numbers).

SUMMARY | Alli | Stalker | values confirmed=10 unconfirmed=6 | behaviours confirmed=8 single-source=3 no-source=0 | custom rules=4 (sim has=2 wrong=0 missing=0 unknown=2) | mismatches high=0 med=1 low=2 | top: bush/water leap swap unverified in sim; gadget lifesteal never heals
