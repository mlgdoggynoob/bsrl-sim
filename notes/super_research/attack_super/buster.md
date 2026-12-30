# Buster (codename ShieldTank), batch 1

## 1. Identity
- Live name Buster, codename ShieldTank, class tank, Mythic (12/12/23; Chromatic at launch) [confirmed: S1 + S3].
- HP: live 5000 lvl 1 (S2, S3, 2025-26 copies) = sim Hitpoints 5000 [confirmed: S2 + S3 + sim]. Fandom stored copy says
  5200 (05/09/23); the newer copies and the sim agree on 5000, so the fandom copy is likely stale.
- Move speed: live "fast", 770 [confirmed: S4 770 + sim 770].
- Playstyle: front-line tank with a short piercing light cone that hits hardest up close; his super is a moving wall
  in front of him that eats and reflects enemy projectiles, best with teammates near him (his super charges from them).

## 2. Main attack: Lens Flare
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage close range | 1380 / 2760 (27/02/24) | Damage 1380 | yes | [confirmed: S1 + S2 + S3 + sim] |
| damage far | "significantly less"; launch 660-1320 = 50 % | DamagePercentEnd 50 (from 15 % to 100 % of range) -> 690 | yes | [confirmed: S4 ratio + sim] |
| range | 5.33 tiles | CastingRange 16 = 5.33 tiles | yes | [confirmed: S4 + sim] |
| reload | 1.8 s | RechargeTime 1800 ms | yes | [confirmed: S4 + sim] |
| ammo | not stated | MaxCharge 3 | ? | [unconfirmed: tried S1, S3, S4] [v68 table: table only, skills ShieldTankWeapon MaxCharge = 3] |
| projectiles | one cone | NumBulletsInOneAttack 3, Spread 90, Radius 250 | ? (cone built of 3 wide shots) | [unconfirmed: tried S1] [v68 table: table only, skills ShieldTankWeapon NumBulletsInOneAttack = 3] |
| projectile speed | not stated | 4200 u/s = 14 tiles/s | ? | [unconfirmed: tried S1] [v68 table: table only, projectiles_logic ShieldTankProjectile Speed = 4200 (14 tiles/s)] |
| hits to charge super | 3 close-range hits (05/09/23) | UltiChargeMul 100 | ? | [wiki-only: S1] [v68 table: not in tables; no hits-to-super field; the hit count is a formula over UltiChargeMul 100 and damage (05/09/23 source)] |

**How it works**
- A cone of light straight ahead that pierces and hits every enemy in it [confirmed: S1 + S2 + sim PiercesCharacters].
  Sim: 3 wide piercing projectiles, one hit per target (DamageOnlyWithOneProj).
- Damage falls off with distance: full up to 15 % of range, down to 50 % at max range [confirmed: S1 text + S4 ratio
  + sim DamagePercentStart/End]. Sim: same.
- No knockback or status; walls block it [unconfirmed: tried S1]. Sim: plain projectile.
- Blockbuster star power: +15 % (Sep 2026: +20 %) damage per ally in his trait radius [confirmed: S1 + S5]; sim: not
  modelled (issue47.md ShieldTank_unique).
- Slo-Mo Replay gadget: next Lens Flare pulls enemies to him [single-source (wiki-only): S1]; sim: consumed, no pull (gadget.c 23000522).

## 3. Super: Montage
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| duration | 3 s | ShieldTankUlti ActiveTime 3000 ms | yes | [confirmed: S1 + S4 + sim] |
| reflected shot damage | 800 / 1200 (S4) | Damage 800, ShieldTankUltiProjectile | yes (lvl 1) | [confirmed: S3 + S4 + sim] |
| move speed while active | reduced | MovementSpeed 620 (from 770) | yes | [confirmed: S1 + sim] |
| shield placement | in front, facing direction | AttackFacing 2, CastingRange 9 = 3 tiles, Spread 120 | ? | [wiki-only: S1] [v68 table: table only, skills ShieldTankUlti CastingRange = 9 (3 tiles)] |
| reflect cooldown | small cooldown between reflections | MsBetweenAttacks 100 | ? | [wiki-only: S1] [v68 table: table only, skills ShieldTankUlti MsBetweenAttacks = 100] |
| trait (charge) radius | 3 tiles, 5 %/s per ally | AllyChargeSuper area (radius not on card) | ? | [wiki-only: S1] [v68 table: confirmed, area_effects_logic ShieldTankSuperChargeArea Radius = 850 (2.83 tiles)] |
| hypercharge | 360-degree shield, reflected shots +damage | OverchargedProjectiles; libg square test | yes | [confirmed: S3 + .task-notes c1 (3528 reflected)] |

**How it works**
- A barrier in front of him for 3 s that blocks enemy projectiles, piercing ones too, and sends back a counter-shot of
  fixed damage per blocked projectile [confirmed: S1 + S2 + S4]. Sim: shipped client code (+3372 flag, projectile
  update 0xb70d94; notes/history/broken_supers.md); hyper reflects measured, normal reflect was an audit miss later fixed [?].
- Does not block lobbed shots, Mortis's dash, or shots from enemies inside his trait radius; brawlers walk through it
  [single-source (wiki-only): S1]. Sim: unknown (not measured).
- He moves slower while it is up; attacking, stuns, pulls or knockbacks cancel it [single-source (wiki-only): S1]. Sim: speed 620 from
  the card; cancel on attack unknown.
- Counter-shots do not charge his super and do not scale with buffs [single-source (wiki-only): S1]. Sim: unknown.
- Trait: allies within 3 tiles charge his super 5 % per second each [single-source (wiki-only): S1]; sim: AllyChargeSuper 29 personal
  area gives the owner CustomValue every SC_TICKS while a teammate is inside (superfix_status.c) - has it, rate unmeasured.
- Kevlar Vest: -10 % damage and CC immunity during the super [confirmed: S1 + S2 + S3]; sim: not modelled (issue47.md).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| reflect wall | blocks + reflects projectiles 3 s | shield (directional) | facing a ranged enemy 4-9 tiles who shoots straight shots; walking a team through a lane | has it (shipped code; normal reflect audit fixed) | own rule |
| close falloff cone | 1380 up close, 690 at 5.3 tiles | aimed shot | enemy <= 2 tiles for full damage; 2+ enemies in the cone | has it | like point_blank (Shelly), for the main attack |
| ally charge trait | super charges from allies within 3 tiles | passive area | stay within 3 tiles of a teammate | has it (rate unmeasured) | own rule |
| Utility Belt heal | heal per ally in radius | gadget | team hp < 60 % and 1+ ally within 3 tiles | has it (heal area works, history/issue46.md) | heal_mate |

Rule sketches
- reflect_wall: super ready and a non-lobbing enemy 4-9 tiles in front and shooting (or team pushing a lane) -> fire
  super toward it, walk forward ("Montage: block and reflect").
- stay_close: teammate alive -> keep within 3 tiles of the nearest teammate when not fighting ("super charges from allies").
- cone_close: enemy <= 2 tiles -> attack; enemy 3-5 tiles -> attack only with 2+ in the cone ("Lens Flare falloff").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Slo-Mo Replay pull | consumed, no pull | next attack pulls | S1, gadget.c | low (gadget) | host: not implemented |
| Blockbuster bonus | not applied | +15 %, then +20 % (Sep 2026) | S1, S5 | low (star power) | host: no hook + patch after build |
| Kevlar Vest | not applied | -10 % dmg, CC immune | S1 | low (star power) | host: no hook |
| Utility Belt heal | per sim heal area (936 measured) | 450 -> 600 per ally (Sep 2026) | S2, S5 | low | patch after 68.278.1 |

## 6. Planner note
- super_role: shield (team projectile wall) plus zone. Why: the super's value is blocking a lane of straight shots for
  3 s while the team advances; reflected shots add damage.

## 7. Gaps
- Ammo 3 and the 3-projectile cone come only from the sim table.
- Whether the sim cancels Montage when he attacks or is stunned, and blocks shots from enemies inside 3 tiles: needs a scene.
- Trait charge rate in the sim vs the wiki's 5 %/s per ally: measure super charge over 10 s with one ally near.
- Shield width (Spread 120?) and distance (CastingRange 9 = 3 tiles?) are not documented live.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Buster - fandom (stored copy): attack, super, trait 3 tiles, history to 27/02/24.
2. https://www.noff.gg/brawl-stars/app/brawler/buster - noff.gg (stored copy, 2026-10-15): 5000 HP, 1380 dmg, hyper text.
3. https://gamewith.net/brawl-stars/48077 - gamewith (updated 8 Jun 2025): 5000 HP, 1380, super 800, Mythic.
4. https://mobilematters.gg/brawl-stars/brawl-stars-buster-guide-stats-super-gadgets-star-powers - launch-era guide:
   770 speed, 5.33 tiles, 1.8 s reload, 660-1320 falloff, super 3 s, reflect 800 / 1200.
5. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ - official (1 Sep 2026):
   Utility Belt 450 -> 600, Blockbuster 15 % -> 20 %.
6. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official: Brawl Arena only.
7. Repo: notes/history/broken_supers.md, notes/history/issue46.md, notes/issue47.md, gadget.c, superfix_status.c, .task-notes/hyper-wave4/c1.md.

SUMMARY | Buster | ShieldTank | values confirmed=11 unconfirmed=8 | behaviours confirmed=5 single-source=5 no-source=1 | custom rules=4 (sim has=4 wrong=0 missing=0 unknown=0) | mismatches high=0 med=0 low=4 | top: Slo-Mo Replay pull gadget consumed with no pull
