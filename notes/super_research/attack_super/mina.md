# Mina (codename Dancer), batch 5

## 1. Identity
- Live name Mina (table display name "Dancer" is a placeholder; card texts in desc_audit say "Mina"), codename Dancer,
  class Damage Dealer, released Sep 2025 (Mina Boxes 18 Sep, Starr Road 28 Sep) [confirmed: liquipedia + esports.gg].
  Rarity [unconfirmed: tried liquipedia, esports.gg, gamingonphone].
- HP: live 3600 lvl 1 / 7200 lvl 11 (3700 -> 3600 on 16 Dec 2025); sim 3600 -> match [confirmed: liquipedia + table].
- Move speed: live 770 (fast), sim 770 -> match [confirmed: liquipedia + table].
- Playstyle: capoeira combo fighter; a three-step attack chain that gets shorter and stronger each step, and a
  hurricane super that knocks enemies into the air and cancels their supers.

## 2. Main attack: Capoeira Combo (Sandal -> Tambourine -> Wind)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| step 1 Sandal damage | 800 / 1600 | 800 | yes | [confirmed: liquipedia + gamingonphone + table] |
| step 1 range | 8 tiles | 24 -> 8 tiles | yes | [confirmed: liquipedia + table] |
| step 2 Tambourine damage | 1000 / 2000 (was 1400 / 2800) | 1000 | yes | [confirmed: liquipedia + official Oct 2025 notes + table] |
| step 2 range | 6 tiles | 18 -> 6 tiles | yes | [confirmed: liquipedia + table] |
| step 3 Wind damage (per target) | 1800 / 3600 (2000 -> 1800 in Jun 2026) | 1800, 3 projectiles, DamageOnlyWithOneProj | yes | [confirmed: official Jun 2026 notes + seemeta + table] |
| step 3 range | 4.67 tiles | 14 -> 4.67 tiles | yes | [confirmed: liquipedia + table] |
| step 3 spread | 65 degrees | Spread 130 | ? | [unconfirmed: unit unclear] [v68 table: confirmed, skills DancerWeaponTriple Spread = 130 (65 deg if Spread = 2 x degrees); matches if the source quotes the half-angle (table Spread is the full fan in degrees, gadget_check.py); same 2:1 for 7 brawlers] |
| step 3 windup | ? | CastingTime 500 ms | ? | [unconfirmed: tried liquipedia, esports.gg, gamingonphone] [v68 table: table only, skills DancerWeaponTriple CastingTime = 500] |
| reload | 1400 ms | 1400 | yes | [confirmed: liquipedia + table] |
| ammo | 3 | 3 | n/a | [unconfirmed: table only] [v68 table: table only, skills DancerWeaponSingle MaxCharge = 3] |
| projectile speed | 3000 | 3000 | yes | [confirmed: liquipedia + table] |
| projectile radius 1 / 2 / 3 | narrow / medium / wide | 150 / 200 / 150 x3 | yes (shape) | [confirmed: liquipedia descriptions + table] |
| super charge per hit | 14.4 / 18 / 36 % (before the Oct-Nov 2025 cuts) | UltiChargeMul 72 | ? | [unconfirmed: liquipedia values predate two charge nerfs] [v68 table: not in tables; per-hit charge percent is a formula result (pre-nerf values); UltiChargeMul 72 matches notes] |

**How it works**
- Each attack moves the combo one step (1 -> 2 -> 3 -> 1); if she does not attack again within the window shown by an
  extra bar, the combo resets to step 1 [confirmed: liquipedia + gamingonphone + esports.gg]. Window length
  [unconfirmed: no source gives seconds]. Sim: the rows chain by SkillChangeType 5; whether the host advances and resets
  the combo is unknown (not measured).
- Step 1 long narrow shot, step 2 medium, step 3 short wide fan of 3 projectiles [confirmed: liquipedia + table].
- Step 3 pierces enemies but each target takes damage once (DamageOnlyWithOneProj) [single-source (wiki-only): table only].
- Step 3 has a 0.5 s cast time before it fires (CastingTime 500) [single-source: table only].
- Projectiles are blocked by walls [unconfirmed: no source says; no pierce-environment flag].
- Star Power Zum Zum Zum: step 3 heals 50 % of damage dealt (not on pets/spawnables) [confirmed: liquipedia +
  desc_audit text]. Sim: missing (Dancer_unique_1 has no usable number, issue47).

## 3. Super: Furacao 3000
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 1000 / 2000 | 1000 | yes | [confirmed: liquipedia + table] |
| range | 7 tiles | 21 -> 7 tiles | yes | [confirmed: liquipedia + table] |
| projectile speed | 2200 | 2200 | yes | [confirmed: liquipedia + table] |
| hurricane radius | ? (large) | 400 (1.33 tiles) | ? | [unconfirmed: tried liquipedia, esports.gg] [v68 table: table only, projectiles_logic DancerProjectileUlti Radius = 400 (1.33 tiles)] |
| knock-up | yes, launches enemies | PushbackStrength -60, PushbackType 4 | likely | [wiki-only: guides describe it, table value meaning unchecked] [v68 table: table only, projectiles_logic DancerProjectileUlti PushbackStrength / PushbackType = -60; 4] |
| pierce | ? | PiercesCharacters, one hit per target | ? | [unconfirmed: table only] |
| hypercharged | 3 hurricanes in a cone that bounce | DancerOverchargedUlti | yes (sim notes: works) | [confirmed: official Oct 2025 notes + liquipedia] |

**How it works**
- A slow wide hurricane that travels 7 tiles, damages and knocks enemies into the air [confirmed: liquipedia +
  gamingonphone + esports.gg]. Sim: native projectile with PushbackType 4; whether the host plays the knock-up is unknown.
- Airborne enemies cannot move, attack or use abilities; it cancels supers that are winding up (e.g. Frank's)
  [confirmed: esports.gg + gamingonphone]. Knock-up duration [unconfirmed: no source]. Sim: unknown.
- Passes through enemies, hitting each once [single-source: table only].
- Star Power Blown Away: the super also roots (0.5 s) [confirmed: liquipedia + esports.gg + desc_audit]. Sim: missing
  (Dancer_unique_2, issue47).
- Gadget Capo-What?: next super recharges at once if it hits; Windmill: wind wall that blocks projectiles (1 s since
  Jun 2026) [confirmed: liquipedia + official notes + desc_audit].
- Hypercharge: three bouncing hurricanes in a cone [confirmed: official + liquipedia]. Sim: hypercharged skill casts
  (.task-notes: "works: ... Dancer").

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as |
|---|---|---|---|---|---|
| combo chain | steps 1-2-3 get shorter and stronger; resets if too slow | stacking | open with step 1 at 6-8 tiles, keep the chain going while closing in so step 3 lands at <= 4.67 tiles | unknown (not measured) | own rule |
| knock-up super | airborne: no move, attack or super; cancels wind-ups | aimed shot | enemy channelling a super or diving within 7 tiles; set up a teammate's burst | unknown | own rule (interrupt) |
| step 3 lifesteal (SP) | heals 50 % of step 3 damage | stacking | HP < 60 % with an enemy within 4.67 tiles and combo at step 2 | missing (issue47) | own rule |
| Capo-What? (gadget) | super recharged if it hits | aimed shot | gadget ready + super ready + target inside 7 tiles in the open | unknown | own rule |

Rule sketches
- combo chain: combo step 2 done and enemy within 4.67 tiles and combo timer running -> attack (step 3, "finish the combo");
  combo step 1 and enemy > 6 tiles -> step 1 poke only ("Sandal poke").
- knock-up super: super ready and an enemy within 7 tiles is casting a super or dashing at a teammate -> super ("cancel it").
- lifesteal: SP on and HP < 60 % and step 3 next and enemy <= 4.67 tiles -> step 3 ("heal off Wind").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Zum Zum Zum / Blown Away | not applied | heal 50 % / 0.5 s root | issue47 + liquipedia | low (star powers off) | host missing |
none other found (every table number checked matches the live values).

## 6. Planner note
- super_role: utility (interrupt / crowd control) and engage_dash-like setup for the combo; not a finisher.

## 7. Gaps
- Measure in the sim: does the combo advance and reset (Single -> Double -> Triple)? Does PushbackType 4 lift enemies
  and stop their actions? How long?
- Live combo window, knock-up duration, hurricane width and rarity: no source found.

## 8. Sources
1. https://liquipedia.net/brawlstars/Mina : numbers and history to 16 Dec 2025 (stored copy).
2. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-october-2025 : Oct-Nov 2025 Mina nerfs, hypercharge rework.
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 : Windmill 2 -> 1.5 s.
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ : step 3 2000 -> 1800, Windmill 1 s.
5. https://seemeta.com/en/brawl-stars/balance-changes : 2026 list, agrees with 3-4.
6. https://esports.gg/guides/mobile/mina-brawl-stars-guide-best-build/ : combo bar, super cancels Frank.
7. https://gamingonphone.com/guides/brawl-stars-mina-guide-gameplay-tips-and-tricks : combo reset, airborne enemies can't act (Oct 2025).
8. https://brawlstars.fandom.com/wiki/Mina : FAILED (client error).
9. Repo: sim card Dancer.md; notes/issue47.md; notes/desc_audit.md; .task-notes working-notes (hyper works).

SUMMARY | Mina | Dancer | values confirmed=13 unconfirmed=7 | behaviours confirmed=8 single-source=3 no-source=1 | custom rules=4 (sim has=0 wrong=0 missing=1 unknown=3) | mismatches high=0 med=0 low=1 | top: none; only star powers missing, combo and knock-up unmeasured
