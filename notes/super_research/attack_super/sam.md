# Sam (codename WeaponThrower) - attack and super research (batch 13)

## 1. Identity
- Live name **Sam**, codename `WeaponThrower`, class assassin, rarity Epic [community: gamewith [2]].
- HP: sim 5700 (lvl 11: 11400); live 5700 / 11400 [confirmed: clutchpoints Jul 2026 [3] + brawlplanet Nov 2026 [4] +
  table]. No change after the build found (Aug and Nov 2026 official notes do not name him [5][6]).
- Move speed: sim 770 u/s (2.57 tiles/s); live "fast" [confirmed: gamewith [2] + table]. Without his Knuckle Busters
  he is faster: 970 in the 2023 launch guide [wiki-only: mobilematters [7]]; not on the sim card. [v68 table: not in tables; no speed field for the no-Busters state; Value1 25 might mean +25 % (962), unproven]
- Playstyle: a two-state bruiser. With Busters: slow, heavy two-punch pierce. He throws the Busters as his super (a long
  piercing line), fights faster and weaker without them, then recalls them through walls for a second hit.

## 2. Main attack: Heavy Haymakers (with Busters) / bare fists (without)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage, with Busters | 800 / 1600 per punch | 800 (WeaponThrowerWeapon) | yes | [confirmed] clutchpoints [3] + gamewith [2] + brawlplanet [4] + table |
| damage, without Busters | 500 / 1000 | 500 (WeaponThrowerWeapon2) | yes | [confirmed] clutchpoints [3] + table (2023 guide said 400: older) |
| punches per attack | 2 | TwoGuns, NumBulletsInOneAttack 1 | yes | [confirmed] gamewith "2 x 800" [2] + clutchpoints [3] + table |
| range | 3 tiles | 3.0 tiles (CastingRange 9), both states | yes (with) | [confirmed] brawlplanet [4] + mobilematters [7] + table |
| range without Busters | "slightly less" | same CastingRange 9; slower projectile 3261, HideFaster | ? | [wiki-only: clutchpoints [3]] [v68 table: table only, skills WeaponThrowerWeapon2 CastingRange = 9 (3 tiles); WeaponThrowerProjectile2 Speed 3261] |
| reload, with Busters | 1.6 s | 1600 ms per bar | yes | [confirmed] brawlplanet [4] + mobilematters [7] + table |
| reload, without Busters | "faster" | 900 ms per bar | ? | [wiki-only: clutchpoints [3]] (no number) [v68 table: table only, skills WeaponThrowerWeapon2 RechargeTime = 900 (0.9 s)] |
| ammo | not given | 3 (both states) | ? | [unconfirmed: tried clutchpoints, mobilematters, gamewith] [v68 table: table only, skills WeaponThrowerWeapon MaxCharge = 3; WeaponThrowerWeapon2 MaxCharge 3] |
| projectile speed | not given | 5000 (with), 3261 (without) | ? | [unconfirmed: tried clutchpoints, mobilematters] [v68 table: table only, projectiles_logic WeaponThrowerProjectile Speed = 5000; WeaponThrowerProjectile2 Speed 3261] |
| projectile radius | not given | 150 | ? | [unconfirmed: tried clutchpoints, mobilematters] [v68 table: table only, projectiles_logic WeaponThrowerProjectile Radius = 150; WeaponThrowerProjectile2 Radius 150] |
| spread | "cone" | Spread 100 / 50, AttackPattern 2 | ? (unit) | [wiki-only: clutchpoints [3]] [v68 table: table only, skills WeaponThrowerWeapon Spread = 100; WeaponThrowerWeapon2 Spread 50; AttackPattern 2] |

**How it works**
- Two short-range punches in a cone; they pierce and can hit several enemies [confirmed: clutchpoints + mobilematters +
  table PiercesCharacters]. Sim: client attack, same.
- One target takes damage from only one of the two punches (DamageOnlyWithOneProj on the with-Busters row) [single-source:
  table only; guides say "2 x 800" without saying per target]. Sim: does what the table says; needs a measurement.
- After the super throw his weapon switches to the bare-fist attack (SkillChangeType 1 -> WeaponThrowerWeapon2): faster,
  weaker, slightly shorter [confirmed: clutchpoints + mobilematters for the switch]. Sim: weapon swap via the skill row's
  SecondarySkill is client code; unknown whether the host runs it (Draco's weapon swap was a known host gap).
- He moves faster without the Busters [single-source (wiki-only): mobilematters [7]]. Sim: not on the card; unknown.
- Walls block the punches (no PassesEnvironment on the attack rows) [single-source: table only].

## 3. Super: Knuckle Busters (throw, then recall)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| throw damage | 1400 / 2800 | 1400 (WeaponThrowerUlti) | yes | [confirmed] clutchpoints [3] + gamewith [2] + table |
| throw range | "long" | 8.67 tiles (CastingRange 26) | ? | [unconfirmed: tried clutchpoints, gamewith, mobilematters] [v68 table: table only, skills WeaponThrowerUlti CastingRange = 26 (8.67 tiles)] |
| throw projectile speed / width | not given | 2900 / radius 250 | ? | [unconfirmed: tried clutchpoints, mobilematters] [v68 table: table only, projectiles_logic WeaponThrowerUltiProjectile Speed = 2900; Radius 250] |
| recall damage | 700 / 1400 | 700 (WeaponThrowerUlti2) | yes | [confirmed] clutchpoints [3] + mobilematters [7] + table |
| recall speed / width | not given | 3600 (4400 hypercharged) / radius 100 | ? | [unconfirmed: tried clutchpoints] [v68 table: table only, projectiles_logic WeaponThrowerUltiProjectile2 Speed = 3600; overcharged 4400; Radius 100] |
| pickup trigger | walk over them | item TriggerRangeSubTiles 3, CanBePickedUp | yes | [wiki-only: mobilematters [7]] + table [v68 table: table only, items WeaponThrowerWeapon TriggerRangeSubTiles = 3; CanBePickedUp true] |
| super at match start | full | ? | ? | [confirmed] mobilematters [7] + clutchpoints [3]; sim unknown |
| Hearty Recovery heal | 20 % of missing HP on recall | card Value 20 (off in sim) | yes (number) | [confirmed] gamewith [2] + desc_audit card text (mobilematters 2023 said 30 %) |

**How it works**
- Throw: a straight piercing line that damages every enemy it passes, then lands as an item on the ground [confirmed:
  gamewith + clutchpoints + table PiercesCharacters / SpawnItem]. Sim: client Attack row + spawned item; damage path ok.
- Throwing gives him a short speed boost [confirmed: mobilematters + clutchpoints; no number]. Sim: unknown.
- Recall (the next super, BehaviorType RecallWeapon): the Busters fly back to him, piercing enemies and passing through
  walls, for 700 [confirmed: clutchpoints + table PassesEnvironment, PiercesCharacters]. Sim: super_audit flags
  RecallWeapon as "main effect not visible": unknown whether the host recalls.
- He can also walk over the Busters to pick them up without a super [single-source (wiki-only): mobilematters [7]]. Sim: item
  CanBePickedUp; unknown.
- While he holds the Busters his super bar stays full, so he starts with the throw ready [confirmed: mobilematters +
  clutchpoints]. Sim: unknown.
- Hypercharge Hyper Fist: faster Busters; a hypercharged hit fully charges the super [single-source (wiki-only): clutchpoints [3]].

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| two-state weapon | with Busters: 800 x2, 1.6 s; without: 500, 0.9 s, faster walk | passive (state) | throw only when the throw kills or opens a fight; without Busters stay close (< 3 tiles) | unknown (swap is client code) | own rule |
| piercing throw | long line, 1400, pierces | aimed shot | 2+ enemies on a line within 8.67 tiles, or a low-hp enemy (< 1400) | has it (table damage) | super_engage-like but own (line) |
| recall line | Busters fly back through walls, 700, pierce | aimed shot (fixed path) | an enemy between Sam and the Busters, or before he needs his heavy punches | unknown | own rule |
| pickup by walking | regain Busters without a super | passive | Busters within 2-3 tiles and no recall line worth taking | unknown | own rule |
| Hearty Recovery | heal 20 % missing HP on recall | passive | recall at hp < 50 % | missing (issue47: off) | heal_self-like, own trigger |

Rule sketches:
- two-state: has_busters and enemy within 3 tiles -> punch; no busters and enemy > 3 tiles -> walk to pick up ("sam_get_busters").
- piercing throw: has_busters, super ready, enemies on one line within 8.67 tiles >= 2 or target hp < 1400 -> throw ("sam_throw_line").
- recall line: busters on ground and an enemy within 1 tile of the segment Sam-Busters -> recall ("sam_recall_hit").
- pickup: busters on ground within 3 tiles and no enemy on the recall line -> walk to them ("sam_pickup").
- Hearty Recovery: busters on ground and hp < 50 % -> recall ("sam_recall_heal").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Hearty Recovery | no effect | heals 20 % missing HP on recall | gamewith, desc_audit, issue47 | low | host gap (no hook) |
| Remote Recharge | no effect | Busters near enemies charge the super | gamewith, desc_audit, issue47 | low | host gap (no hook) |

No balance change after build 68.278.1 found (official Aug and Nov 2026 notes do not name Sam).

## 6. Planner note
super_role: finisher (1400 piercing line, 2800 at lvl 11) + utility (the recall is a second, wall-ignoring hit and gives
his heavy punches back).

## 7. Gaps
- Live throw range, projectile speeds, ammo, bare-fist reload number, speed without Busters (970 is a 2023 number).
- Needs sim measurement: does the weapon switch to WeaponThrowerWeapon2 after the throw; does the recall run (RecallWeapon)
  and hit on the way; can he pick the Busters up by walking; does one target take one or two punches
  (DamageOnlyWithOneProj); is the super full while he holds the Busters; speed with / without Busters.

## 8. Sources
1. Repo: sim_cards/WeaponThrower.md; notes/issue47.md, desc_audit.md; super_audit.py (RecallWeapon note).
2. https://gamewith.net/brawl-stars/48099 - gamewith (stored copy, updated 8 Jun 2025): 2 x 800, super 1400, Epic, star powers.
3. https://clutchpoints.com/gaming/brawl-stars-sam-guide - clutchpoints (30 Jul 2026): level table 5700 / 800 / 500 / 1400 / 700, pierce, recall through walls, hypercharge.
4. https://www.brawlplanet.com/brawlers/sam - brawlplanet (stored copy, Nov 2026): 5700, 800, 3 tiles, 1.6 s, speed 800 (site scale).
5. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ - official, 1 Sep 2026: Sam not named.
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-november-2026/ - official, 11 Nov 2026: Sam not named.
7. https://mobilematters.gg/brawl-stars/brawl-stars-guide-sam-super-gadgets-star-powers-stats - mobilematters (7 Mar 2023): no-Busters speed 970, recall 700, pickup by walking, super full at start.
8. Failed: https://www.noff.gg/brawl-stars/app/brawler/sam (client_error); https://vpesports.com/brawlstars/brawlers/sam/ (redirect to another host, not followed); no fandom page came up in search.

SUMMARY | Sam | WeaponThrower | values confirmed=9 unconfirmed=10 | behaviours confirmed=6 single-source=5 no-source=0 | custom rules=5 (sim has=1 wrong=0 missing=1 unknown=3) | mismatches high=0 med=0 low=2 | top: star powers Hearty Recovery / Remote Recharge have no effect (low)
