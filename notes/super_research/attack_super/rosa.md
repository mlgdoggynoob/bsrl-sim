# Rosa (codename Rosa), batch 1

## 1. Identity
- Live name Rosa, codename Rosa, class tank (Rare in older wiki copies; rarity not re-checked) [wiki-only: S1].
- HP: live 5400 lvl 1 (16/12/25 buff from 5000) = sim Hitpoints 5400 [confirmed: S1 + sim table]. Lvl 11 = 10800 by the brief's rule.
- Move speed: live "fast", same as El Primo [wiki-only: S1]; sim Speed 770 = 2.57 tiles/s [unconfirmed: tried S1, no number]. [v68 table: table only, characters Rosa Speed = 770 (2.57 tiles/s)]
- Playstyle: bush-hugging brawler that closes in behind cover, turns on Strong Stuff (70 % less damage) and out-trades
  at 3-4 tiles with fast piercing punch volleys.

## 2. Main attack: Hands of Stone
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage per punch | 500 / 1000 (24/06/25 buff from 460) | Damage 500 | yes | [confirmed: S1 + sim] |
| punches per attack | 3 | NumBulletsInOneAttack 3, TwoGuns | yes | [confirmed: S1 + sim] |
| range | "short" | CastingRange 11 = 3.67 tiles | ? | [unconfirmed: tried S1, S6 (no tile value)] [v68 table: table only, skills RosaWeapon CastingRange = 11 (3.67 tiles)] |
| reload | "very fast" | RechargeTime 1000 ms | ? | [unconfirmed: tried S1] [v68 table: table only, skills RosaWeapon RechargeTime = 1000 (1 s)] |
| ammo | not stated | MaxCharge 3 | ? | [unconfirmed: tried S1] [v68 table: table only, skills RosaWeapon MaxCharge = 3] |
| attack duration | 1.1 s for the full attack | ActiveTime 800 ms, MsBetweenAttacks 250 | differs | [wiki-only: S1] [v68 table: different, skills RosaWeapon ActiveTime = 800 (0.8 s); MsBetweenAttacks 250; no patch named; live may count windup or recovery beyond ActiveTime] |
| spread | not stated | Spread 130 | ? | [unconfirmed: tried S1] [v68 table: table only, skills RosaWeapon Spread = 130] |
| projectile speed | not stated | 5000 u/s = 16.7 tiles/s | ? | [unconfirmed: tried S1] [v68 table: table only, projectiles_logic RosaProjectile Speed = 5000 (16.67 tiles/s)] |
| width | not stated | Radius 150 (half a tile) | ? | [unconfirmed: tried S1] [v68 table: table only, projectiles_logic RosaProjectile Radius = 150 (0.5 tile)] |
| hits to charge super | 12 (11/01/24 nerf from 9) | UltiChargeMul 68 | ? | [wiki-only: S1] [v68 table: not in tables; hits-to-super is a formula result; UltiChargeMul 68 matches notes] |

**How it works**
- Three quick punches straight ahead in a short wide cone; each punch is a short-range projectile [confirmed: S1 + sim
  card (3 bullets, Spread 130, short lifetime)]. Sim: same (shipped weapon code).
- Punches pierce enemies, hitting every brawler in the path [single-source (wiki-only): S1]; sim: PiercesCharacters=true, so a group
  in the cone takes each punch [confirmed as data agreement].
- One target takes damage from only one projectile of a pair (DamageOnlyWithOneProj, TwoGuns) [single-source: sim data
  only, tried S1]. Sim: shipped code.
- No falloff, no knockback, no status [single-source (wiki-only): S1]. Sim: card has no falloff columns, same.
- Walls block the punches; they do not break walls [unconfirmed: tried S1]. Sim: projectile with no PiercesEnvironment.
- Thorny Gloves star power: +30 % per punch during the super (card Value 30; wiki text "+300" at lvl 11, history 270)
  [single-source (wiki-only): S1, numbers conflict]. Sim: not modelled (notes/issue47.md: Rosa_unique_2 damage_buff_super "no number
  to use without a guess").

## 3. Super: Strong Stuff
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage reduction | 70 % | 70 % (probe: Colt 4320 -> 1296) | yes | [confirmed: S1 + sim probe, hyper-notes.md] |
| duration | 4 s (31/03/26 notes: 3 s -> 4 s) | RosaUlti ActiveTime 4000 ms | yes | [confirmed: S3 + sim] |
| range / radius | self only | CastingRange none | yes | [confirmed: S1 + sim] |
| move while active | yes | CanMoveAtSameTime true | yes | [confirmed: S1 + sim] |
| hyper slow radius | 4.33 tiles, slow while super lasts | RosaOverchargedUltiArea ended with the super (hyper.c 178) | partial | [wiki-only: S1] [v68 table: confirmed, area_effects_logic RosaOverchargedUltiArea Radius = 1300 (4.33 tiles)] |
| hyper stat buffs | +20 % speed, +5 % shield (28/10/25) | not on card | ? | [wiki-only: S1] [v68 table: confirmed, characters Rosa OverchargeSpeedPercent = 20; OverchargeShieldPercent 5] |

**How it works**
- Instant self buff: a vine skin that cuts all incoming damage by 70 % for 4 s; she keeps moving and attacking
  [confirmed: S1 text + S3 duration + sim probe]. Sim: BehaviorType Shield, measured 70 % (hyper-notes.md "Rosa works").
- The fandom stored copy still says 3 s: that is stale; the 31/03/26 notes raised it to 4 s, which the sim's 4000 ms
  already has [confirmed: S3]. The lead in the brief is resolved: no mismatch.
- No damage, no movement, no area in the normal super [confirmed: S1 + sim card].
- Super charge: wiki says a 15/08/23 trait charges her super from damage taken (2.4x max HP for a full bar), with hits
  also listed (12) [single-source (wiki-only): S1]; sim: the character row has no Traits column for it, so how the sim charges it is
  unknown (needs a measurement).
- Hypercharge (Grasping Roots): enemies near her are slowed while the super runs [single-source (wiki-only): S1]; sim: hyper.c type 178
  keeps the slowing area for exactly the super's length.

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| Strong Stuff shield | -70 % damage taken for 4 s | self buff (shield) | enemy within 4 tiles and Rosa hp < 80 %, or about to walk into 2+ enemies; save it to cross open ground into bush | has it (probe 70 %, ActiveTime 4000) | own rule (closest: super_engage, but no dash) |
| piercing punch cone | 3 punches, pierce, 3.67 tiles | aimed shot | enemies within 3.5 tiles, best when 2+ lined up | has it (shipped code) | own rule: like point_blank but for the main attack |
| bush play | Grow Light makes 3x3 bush, Plant Life heals in bush | gadget / passive | ambush from bush; retreat into bush at hp < 50 % | Grow Light missing (gadget.c leaves out WallSpawn); Plant Life missing (issue47) | own rule |
| Thorny Gloves | +30 % punch damage during super | passive | always fire during super | missing (issue47.md) | own rule |

Rule sketches
- shield_engage: super ready and nearest enemy <= 4 tiles and (hp < 80 % or 2+ enemies <= 6 tiles) -> fire super, then
  advance and punch ("Strong Stuff: 70 % less damage for 4 s").
- punch_line: enemy <= 3.5 tiles and ammo >= 1 -> attack at the target, prefer aims that cross 2 enemies ("piercing punches").
- bush_ambush: enemy approaching within 6 tiles and Rosa in a bush -> wait until <= 3.5 tiles, then super + punch ("bush ambush").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Thorny Gloves (+30 % during super) | not applied | applied when equipped | S1, notes/issue47.md | low (star power off by default) | host: no hook |
| Grow Light bushes | not spawned | 3x3 bushes | S1, gadget.c | low (gadget) | host: no bush ring |
| attack duration | 800 ms | 1.1 s (wiki) | S1 | low | units / wiki rounding (unknown) |
| super duration (brief lead) | 4000 ms | 4 s since 31/03/26 | S3 | none (wiki stale) | n/a |

## 6. Planner note
- super_role: shield (and engage, as she must close to 3.7 tiles to hurt anything). Why: the super is a pure 70 %
  damage-reduction buff with no movement; it wins trades only if she uses it while closing in.

## 7. Gaps
- Range 3.67 tiles, reload 1000 ms, ammo 3 come only from the sim table; no live tile/ms values found.
- How the sim charges her super (damage-taken trait vs hits): measure super charge after taking 1000 damage vs after 1 hit.
- Hypercharge slow percent and radius in the sim (RosaOverchargedUltiArea) not checked against the wiki's 4.33 tiles.
- Whether the 800 ms vs 1.1 s attack time matters: measure the time from fire to the third punch.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Rosa - fandom (stored copy): stats, attack/super text, history to 16/12/25.
2. /home/user/bsrl-sim notes: hyper-notes.md (probe 70 %), notes/issue47.md, gadget.c, hyper.c (type 178), sim card.
3. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-february-2026 - official notes dated
   31 Mar 2026 (stored copy): "Super duration increased from 3s to 4s".
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-june-2026/ - official (stored copy,
   3 Aug 2026): no Rosa balance lines.
5. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ - official (1 Sep 2026): no Rosa lines.
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-october-2025 - official (24 Nov 2025):
   Plant Life 300 -> 400 HP/s only.

SUMMARY | Rosa | Rosa | values confirmed=7 unconfirmed=12 | behaviours confirmed=5 single-source=5 no-source=1 | custom rules=4 (sim has=2 wrong=0 missing=2 unknown=0) | mismatches high=0 med=0 low=3 | top: Thorny Gloves +30 % punch damage during super not modelled
