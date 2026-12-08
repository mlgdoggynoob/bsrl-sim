# Gale (codename Blower) - attack and super research (batch 18)

## 1. Identity
- Live name **Gale**, codename `Blower`, class controller [confirmed: liquipedia [2] + table]; rarity (launched
  Chromatic, current rarity after the Chromatic removal) [unconfirmed: tried liquipedia, clutchpoints, noff].
- HP: sim 4000 (lvl 11: 8000); live 4000 / 8000 (July 2026) [confirmed: clutchpoints level table [3] + table]. The
  liquipedia stored copy still shows 3800 (2023).
- Move speed: sim 720 u/s (2.4 tiles/s, normal) [unconfirmed: table only; tried liquipedia, clutchpoints, noff]. [v68 table: table only, characters Blower Speed = 720 (2.4 tiles/s)]
- Playstyle: mid-long range controller; a wide wall of six snowballs for chip, and a wide gust that pushes enemies
  back (and stuns them against walls with Blustery Blow) to peel divers or shove enemies into gas / off objectives.

## 2. Main attack: Polar Vortex
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per snowball | 300 / 600 | 300 | yes | [confirmed] clutchpoints [3] + table |
| snowballs per shot | 6 | 6 (NumBulletsInOneAttack) | yes | [confirmed] liquipedia [2] + clutchpoints [3] + table |
| range | 8.33 tiles | 8.33 (CastingRange 25) | yes | [confirmed] liquipedia [2] + table |
| reload | 1.2 s | 1200 ms | yes | [confirmed] liquipedia [2] + table |
| ammo | not given | 3 | ? | [unconfirmed: tried liquipedia, clutchpoints, noff] [v68 table: table only, skills BlowerWeapon MaxCharge = 3] |
| projectile speed | 3000 | 3000 | yes | [confirmed] liquipedia [2] + table |
| width | 2 tiles | AttackPattern 7, no Spread, Radius 50 each | ? | [wiki-only: liquipedia [2]] [v68 table: not in tables; Wall width set by AttackPattern 7 spacing in game code; Radius 50, no Spread match quote; no width field.] |
| hits to charge super | 15-16 (2022 value) | UltiChargeMul 90 | ? | [wiki-only: liquipedia [2]] [v68 table: not in tables; Hits-to-charge is a formula result (2022 value); UltiChargeMul 90 matches quote.] |

**How it works**
- Six snowballs fly out side by side as a wall (a parallel line pattern, not a cone), straight to 8.33 tiles
  [confirmed: liquipedia "snow ball wall" [2] + clutchpoints [3] + table AttackPattern 7 / no Spread]. Sim: client
  weapon, same.
- Snowballs stop on the first enemy and on walls (no pierce / PassesEnvironment flags) [single-source: table only;
  tried liquipedia, clutchpoints].
- Freezing Snow star power: snowballs slow for 0.5 s [confirmed: liquipedia [2] + noff [4] + desc_audit card].
  Sim: missing (Blower_unique_2 attack_gives_status_effect is "off", issue47 / issue20).

## 3. Super: Gale Force!
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 800 / 1600 (600 -> 800, June 2026) | 800 | yes | [confirmed] official June 2026 [5] + clutchpoints [3] + table |
| range | 10 tiles | 10 (CastingRange 30) | yes | [confirmed] liquipedia [2] + table |
| projectile speed | 5000 | 5000 | yes | [confirmed] liquipedia [2] + table |
| width | 5 tiles | 4 projectiles, Radius 150 each, AttackPattern 7 | ? | [wiki-only: liquipedia [2]] [v68 table: not in tables; No width field; 4 projectiles, BlowerUltiProjectile Radius 150, AttackPattern 7 match quote.] |
| pushback | not given | PushbackStrength 450, PushbackType 1 | ? | [unconfirmed: table only; tried liquipedia, clutchpoints] [v68 table: table only, projectiles_logic BlowerUltiProjectile PushbackStrength = 450] |
| hits to charge (super) | 10 | UltiChargeUltiMul 83 | ? | [wiki-only: liquipedia [2]] [v68 table: not in tables; Super hits-to-charge is a formula result; UltiChargeUltiMul 83 matches quote.] |
| Blustery Blow stun | 1.25 s (noff copy: 1.2 s) | card V1 25 ticks = 1.25 s | yes | [confirmed] liquipedia [2] + desc_audit card |
| hypercharge (Blizzard) | wider, fires twice, pushes further | 4 -> 7 projectiles, ActiveTime (hyper.c type 200) | yes | [confirmed] noff [4] + clutchpoints [3] + hyper.c |

**How it works**
- A wide gust travels forward to 10 tiles and pushes every enemy it touches back, with 800 damage [confirmed:
  liquipedia [2] + clutchpoints [3] + table]. Sim: client projectile with PushbackStrength 450; the super_research
  README lists it as "push: wide aimed wave".
- The gust passes through walls and through enemies (PassesEnvironment, PiercesCharacters) [single-source: table only;
  tried liquipedia, clutchpoints, noff].
- An enemy takes the damage once even if several of the 4 parts touch it (DamageOnlyWithOneProj) [single-source: table
  only].
- Blustery Blow: enemies pushed into an obstacle are stunned 1.25 s [confirmed: liquipedia [2] + desc_audit]. Sim: has
  it (star_audit LIVE: libg reads stun_wall_push, issue20).
- Gale himself is not knocked back by his super (since 2020) [single-source (wiki-only): liquipedia [2]].

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| push wave | wide gust shoves all enemies hit back (450 strength) through walls | aimed shot (wide wave) | a diver within 3 tiles and Gale hp < 50 %; or an enemy within 10 tiles standing next to gas, water or the map edge; or enemies on a zone / ball carrier | has it (client PushbackStrength) | own rule (README "push: wide aimed wave") |
| wall-push stun | enemies pushed into a wall are stunned 1.25 s | passive (on super) | enemy within 10 tiles with a wall behind it within ~2 tiles in the push direction | has it (star_audit LIVE, issue20) | own rule |
| snowball slow | snowballs slow 0.5 s | passive (on attack) | chase a low enemy, or slow a diver | missing (issue47: no hook) | own rule |

Rule sketches:
- push wave: super ready and (enemy within 3 tiles and hp < 50 %, or enemy within 10 tiles with gas / water / edge
  within 2 tiles behind it) -> super at it ("gale_push_peel" / "gale_push_out").
- wall-push stun: super ready, enemy 2-10 tiles, a wall within 2 tiles behind it on the aim line -> super, then focus it
  ("gale_wall_stun").
- snowball slow: enemy hp < 40 % and moving away within 8 tiles -> attack it ("gale_slow_chase").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Freezing Snow slow | no effect | 0.5 s slow on hit | liquipedia [2], issue47 | low | host bug (no hook for the status) |
| Twister gadget push | WindWall repel zone r300, 600 u push, 100 ticks (guess) | pushes opponents passing through, 5 s | hyper5/e.md, liquipedia [2] | low | superfix guess (libg has no WindWall rule) |
| North Wind Wall gadget | not in the build's tables (only Trampoline / Stopper) | gadget with cooldown 26 s, redirects projectiles 20 % (11 Nov 2026) | official Nov 2026 [6] | low | patch after 68.278.1 (or unknown) |

## 6. Planner note
super_role: utility (push / peel, stun on walls), secondary escape_dash-like peel (shove a diver away when low).

## 7. Gaps
- Live ammo, push distance, move speed, current rarity: no source with numbers.
- Needs sim measurement: push distance of PushbackStrength 450 in tiles; whether the gust really passes walls in the
  host; whether DamageOnlyWithOneProj holds.

## 8. Sources
1. Repo: sim_cards/Blower.md; notes/issue47.md, issue20.md, desc_audit.md; engine/native/loader/hyper.c (type 200);
   notes/super_research/README.md; /mnt/project-files/.task-notes/hyper5/e.md (WindWall guess).
2. https://liquipedia.net/brawlstars/Gale - liquipedia (stored copy, history to 2024-02): range, reload, speeds, widths, star powers, history.
3. https://clutchpoints.com/gaming/brawl-stars-gale-guide - clutchpoints (24 Jul 2026): level table 4000 / 300 / 800, hypercharge.
4. https://noff.gg/brawl-stars/brawler/gale - noff (stored copy): Blustery Blow 1.2 s, Freezing Snow 0.5 s, hypercharge text.
5. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official (post 3 Aug 2026): super 600 -> 800.
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026: North Wind Wall gadget changes.
7. https://seemeta.com/en/brawl-stars/balance-changes - seemeta: June 2026 super 600 -> 800 only.
8. Failed: https://metaforge.app/brawlstars/brawlers/gale (client_error); no fandom page in search.

SUMMARY | Gale | Blower | values confirmed=12 unconfirmed=8 | behaviours confirmed=4 single-source=4 no-source=0 | custom rules=3 (sim has=2 wrong=0 missing=1 unknown=0) | mismatches high=0 med=0 low=3 | top: Freezing Snow slow star power has no effect in the sim
