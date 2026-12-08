# Carl (codename Whirlwind) - attack and super research (batch 3)

Build is about Aug 2026: the table has the 8 Jul 2026 pickaxe buff (740 -> 820).

## 1. Identity
- Live name Carl, codename Whirlwind, class damage_dealer in the table (fandom: Fighter), rarity Super Rare [confirmed: fandom + table super_rare].
- HP lvl 1: sim 4200; live 4200 (noff, Oct 2026 copy); gamewith Jun 2025 4000 [confirmed: noff + table].
- Speed: sim 720 (normal); live "normal" [confirmed: noff + table].
- Playstyle: mid-range boomerang thrower (hits going out and coming back) who spins into enemies with his super.

## 2. Main attack: Pickaxe
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage each way | 820 / 1640 (740 -> 820 on 8 Jul 2026) | 820 | yes | [confirmed] official Jun 2026 notes + table |
| range | "long" | CastingRange 25 = 8.33 tiles | n/a | [wiki-only] table [v68 table: table only, skills WhirlwindWeapon CastingRange = 25 (8.33 tiles)] |
| ammo | one pickaxe; back when it returns | MaxCharge 1, NoExternalAmmoReload | yes | [confirmed] fandom + table |
| reload | "slow"; 0.5 s cooldown between throws | RechargeTime 2000, Cooldown 500 | yes (cooldown) | [confirmed] fandom + table |
| projectile speed | n/a (+25 %, +8 % in 2019) | 3000 u/s out and back | n/a | [wiki-only] table [v68 table: table only, projectiles_logic WhirlwindProjectile Speed = 3000 (10 tiles/s)] |
| width | n/a | Radius 250 | n/a | [wiki-only] table [v68 table: table only, projectiles_logic WhirlwindProjectile Radius = 250 (0.83 tile)] |
| pierce | yes, both ways | PiercesCharacters, return PassesEnvironment | yes | [confirmed] fandom + table |
| Power Throw (SP) | +10 % speed | Whirlwind_unique Value 312 | yes (~10.4 %) | [confirmed] noff + gamewith + table |

**How it works**
- Boomerang: flies out to max range (or a wall), turns and flies back to Carl, hitting each enemy once each way [confirmed: fandom + table BoomerangType / ChainBullet WhirlwindProjectile2]. Sim: has it (libg projectile + chain; hyper_supers_all lists the chain).
- Hits a wall on the way out: turns early, so he can throw again sooner [single-source (wiki-only): fandom]. Sim: unknown (libg travel; not measured).
- The return leg passes walls; the throw does not go over walls [confirmed: fandom + table PassesEnvironment on WhirlwindProjectile2 only]. Sim: same (table).
- Ammo comes back only when the pickaxe reaches him (NoExternalAmmoReload) [confirmed: fandom + table]. Sim: libg, same.
- A bug that gave +10 % pickaxe speed with his star power was fixed 28 Apr 2026 [confirmed: official Apr 2026 notes]. Sim: build later; unknown.

## 3. Super: Tailspin
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per swing | 500 / 1000 | 500 | yes | [confirmed] noff + gamewith + table |
| duration | 3 s | ActiveTime 3000 | yes | [confirmed] fandom + noff + table |
| hit interval | every 0.25 s (fandom 2020 copy) | MsBetweenAttacks 600 per target (WW_R loop) | no? | [unconfirmed: fandom copy is from 2020] [v68 table: different, skills WhirlwindUlti MsBetweenAttacks = 600 (0.6 s); live from a 2020 fandom copy; table 600 ms] |
| hit radius | "short radius" | none in data; sim guess WW_R 300 (1 tile) | unknown | [unconfirmed: tried fandom, noff, gamewith] [v68 table: not in tables; no hit radius column on WhirlwindUlti; WW_R 300 is a sim guess] |
| speed boost | +100 % | client changes speed while active | unknown | [wiki-only] fandom (2020) [v68 table: not in tables; no MovementSpeed or speed field on WhirlwindUlti; behaviour Ww (client/host logic)] |
| cast ring | n/a | CastingRange 7 (cast indicator), AlwaysCastAtMaxRange | n/a | [wiki-only] table [v68 table: table only, skills WhirlwindUlti CastingRange = 7 (2.33 tiles)] |
| Protective Pirouette (SP) | -35 % damage in super | Whirlwind_unique_2 Value2 35 | yes | [confirmed] noff + gamewith + table |
| hypercharge trail | flame trail, burns | WhirlwindUltiTrailFire 370 / 1 s, 4 s, Radius 270 | n/a | [wiki-only] table + official text [v68 table: table only, status_effects_logic WhirlwindUltiTrailFire Damage = 370] |

**How it works**
- He spins while moving at double speed for 3 s, hitting every enemy he touches; no main attack meanwhile [single-source (wiki-only): fandom 2020 copy]. Sim: has it (superfix_moves.c ww_tick: enemies within 300 u, once per 600 ms per target).
- Any stun, knockback or pull ends the spin at once [single-source (wiki-only): fandom]. Sim: unknown.
- He can start the spin while the pickaxe is still flying [single-source (wiki-only): fandom]. Sim: unknown.
- His own super hits do not charge his super [single-source (community): repo superfix_moves.c design]. Sim: has it (charge kept).
- Hypercharge: a burning trail behind the spin (370 / s lvl 1, 4 s) [confirmed: official text + table]. Sim: has it (libg type-285 tick, 4200 measured).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| boomerang double hit | hits out and back, 820 each | aimed shot | enemy at 4-8 tiles; step so the return crosses them too | has it | own rule |
| wall bounce-back | throw into a near wall: pickaxe returns early | aimed shot | wall within 3 tiles on the throw line, ammo 1 | unknown | own rule |
| single ammo | no ammo until it returns | passive | don't throw max range when enemy is close | has it | own rule |
| Tailspin | 3 s contact spin, +100 % speed | dash (area around self) | enemies within ~3 tiles, hp > 40 %; or escape | has it (radius 300 guess, 600 ms) | super_engage / super_escape |
| Protective Pirouette | -35 % damage while spinning | passive | spin into crowds | missing (issue47 ulti_defense) | own rule |
| Heat Ejector / Flying Hook | next throw drops fire rocks / pulls Carl | gadget | chase or flee | unknown | own rule |

Rule sketches:
- boomerang_line: enemy 4-8.3 tiles, ammo 1 -> throw, then walk so the return line crosses them ("double hit").
- wall_quick_throw: enemy within 3 tiles, wall within 3 tiles behind it -> throw at the wall ("fast return").
- tailspin_engage: super ready, enemy within 3 tiles, hp > 40 % -> spin toward them (super_engage).
- tailspin_escape: super ready, hp < 30 %, enemies within 5 tiles -> spin away (super_escape).

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| spin hit radius | 300 u (1 tile) guess | "short radius" (unknown number) | notes/issue22.md, fandom | med | superfix guess |
| spin hit rate | once per 600 ms per target (5 hits in 3 s) | every 0.25 s (fandom 2020 copy) | fandom (old) | med | superfix guess or old wiki |
| Protective Pirouette | not run | -35 % in super | noff, gamewith | low | host gap (issue47) |
| CC ends spin | unknown | stun / knockback / pull end it | fandom | low | unknown |

## 6. Planner note
super_role: engage_dash (contact spin) + escape_dash (double speed for 3 s).

## 7. Gaps
- Live spin hit rate and radius (needs a clip or a sim probe against a dummy at 0.25-1.5 tiles).
- Spin speed bonus in the sim (client code) vs +100 %.
- Whether a wall hit on the way out returns the pickaxe early in the sim.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Carl - fandom (stored copy, history ends 16/6/20): boomerang rules, super 3 s, 0.25 s, +100 % speed, CC cancels.
2. https://www.noff.gg/brawl-stars/brawler/carl - HP 4200, 740 / 500, SP 10 % / 35 %, hyper +20 % (stored copy, Oct 2026).
3. https://gamewith.net/brawl-stars/48120 - HP 4000, 740, super 500 3 s (8 Jun 2025).
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - pickaxe 740 -> 820 (8 Jul 2026).
5. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-april-2026/ - star power speed bug fix (28 Apr 2026).
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - no Carl change (11 Nov 2026).
7. https://seemeta.com/en/brawl-stars/balance-changes - Carl 740 -> 820.
8. Repo: sim card, superfix_moves.c (Ww, WW_R), notes/issue22.md, notes/issue47.md, hyper_unmodelled.patch, notes/desc_audit.md; game tables.

SUMMARY | Carl | Whirlwind | values confirmed=11 unconfirmed=8 | behaviours confirmed=5 single-source=5 no-source=0 | custom rules=6 (sim has=3 wrong=0 missing=1 unknown=2) | mismatches high=0 med=2 low=2 | top: spin hit rate (600 ms per target) and 1-tile radius are guesses
