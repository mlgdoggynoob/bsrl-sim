# Larry & Lawrie (codename Twins), batch 24

The table's display name "Twins" is the internal name; the live brawler is Larry & Lawrie (card texts in desc_audit name
Lawrie). Build dating: the table holds the June 2026 Lawrie buff (damage 150 -> 200, HP 3000 -> 3300) (seemeta balance
list). Web search budget was spent before this batch; only direct fetches were possible.

## 1. Identity
- Live name Larry & Lawrie, codename Twins, class Artillery (sim card), rarity Epic [wiki-only: fandom (stored copy)].
- HP (Larry): live 3000 lvl 1 / 6000 lvl 11 [confirmed: seemeta 6000 = table 3000; the stored wiki's 2800 (14/11/24) is older].
- Move speed: sim 770; seemeta 800, wiki "fast" [community: seemeta lists normal brawlers 30 above the table]. [v68 table: different, characters Twins Speed = 770 (2.57 tiles/s); seemeta lists normal brawlers ~30 above the table (own scale); likely not a real change]
- Playstyle: long-range thrower whose ticket bundle explodes twice; the super calls Lawrie, a shotgun twin who fights on
  his own near Larry.

## 2. Main attack: Ticket Dispenser
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 700 / 1400 per blast | Damage 700 | yes | [confirmed] fandom 700 + seemeta 1400 = table |
| range | 7.33 tiles | CastingRange 22 = 7.33 | yes | [confirmed] fandom + seemeta = table |
| reload | 2.2 s | RechargeTime 2200 | yes | [confirmed] seemeta = table |
| ammo | not given | MaxCharge 3 | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, skills TwinsWeaponThrower MaxCharge = 3] |
| time between shots | 0.3 s (25/03/24) | MsBetweenAttacks 300 | yes | [confirmed] fandom = table |
| projectiles per shot | 1 bundle, 2 blasts | NumBulletsInOneAttack 1 (blasts in area rows, not on card) | yes | [wiki-only] fandom [v68 table: confirmed, skills TwinsWeaponThrower NumBulletsInOneAttack = 1] |
| blast radii | 1.5 tiles, then 2.67 tiles 0.6 s later | not on card | ? | [wiki-only] fandom [v68 table: confirmed, area_effects_logic TwinsThrowerExplosion Radius = 450 (1.5 tiles); Explosion2 Radius 800 (2.67 tiles); TimeMs 600] |
| projectile speed | lands sooner when thrown closer | Speed 2000, no ConstantFlyTime | yes | [confirmed] fandom text = table flag |
| hits to charge super | 8 (since 07/02/24) | UltiChargeMul 72 | ? | [wiki-only] fandom [v68 table: not in tables; hits-to-super is a formula result; UltiChargeMul 72 matches notes] |

**How it works**
- Lobbed over obstacles, explodes twice at the landing spot: small blast, then a bigger one 0.6 s later; an enemy in both takes 2 hits [single-source (wiki-only): fandom]; sim: unknown (second blast is an area chain, not on the card; spawnfix/superfix_items chain areas exist but not measured for Twins).
- Order: Swap gadget: Larry and Lawrie trade weapons until another gadget or a death [confirmed: fandom + card swap_skill_with_pet]; sim: unknown.
- Order: Fall Back gadget: twins dash to swap places, each heals 25 % [confirmed: fandom 25 % = card CustomValue3 25]; sim: has it wrong (dash moves, heal not modelled, issue46_b34).

## 3. Super: Call For Backup (Lawrie)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| throw range | not given | CastingRange 15 = 5.0 tiles | ? | [unconfirmed: tried fandom, seemeta] [v68 table: table only, skills TwinsUlti CastingRange = 15 (5.0 tiles)] |
| Lawrie HP | 3300 (3000 -> 3300, Jun 2026) | TwinsPet Hitpoints 3300 | yes | [confirmed] seemeta balance list = table |
| Lawrie damage per plug | 200 / 400 (150 -> 200, Jun 2026) | TwinsWeaponShotgun Damage 200 | yes | [confirmed] seemeta list + card 400 = table |
| plugs per wave | 3 and 5, alternating | NumBulletsInOneAttack 3, AttackPattern 16 | ? | [wiki-only] fandom [v68 table: confirmed, skills TwinsWeaponShotgun NumBulletsInOneAttack = 3] |
| Lawrie range | short (shotgun) | CastingRange 20 = 6.67, AutoAttackRange 20 | ? | [unconfirmed: tried fandom] [v68 table: table only, skills TwinsWeaponShotgun CastingRange = 20 (6.67 tiles)] |
| Lawrie reload | n/a | RechargeTime 1800, 3 ammo | ? | [unconfirmed: tried fandom] [v68 table: table only, skills TwinsWeaponShotgun RechargeTime = 1800] |
| Lawrie speed | n/a | Speed 770 (= Larry) | ? | [unconfirmed: tried fandom] [v68 table: table only, characters TwinsPet Speed = 770 (2.57 tiles/s)] |

**How it works**
- Larry throws a signal over walls; Lawrie spawns there (next to Larry when auto-aimed); a new super replaces him [single-source (wiki-only): fandom]; sim: has it (super_audit: Larry & Lawrie works, issue19-final).
- Lawrie seeks the nearest enemy, even in a bush, moves erratically and stays near Larry; follows Larry when no target [single-source (wiki-only): fandom]; sim: libg Type=Minion_Twin AI (has it; bush targeting not measured).
- Lawrie fires a 3-plug wave first, then alternates 3 / 5-plug cone waves; most plugs hit up close [single-source (wiki-only): fandom]; sim: unknown (table shows only the 3-bullet skill).
- Protocol: Protect: 30 % of Larry's damage goes to Lawrie within 8 tiles [confirmed: fandom 30 % = card 30]; sim: missing (issue47 transfer_damage_to_pet).
- Protocol: Assist: each Lawrie hit reloads 30 % of an ammo bar within 8 tiles [confirmed: fandom 30 % = card 30]; sim: missing (issue47 ammo_from_pet_damage).
- Hypercharge (The Three-Bot Problem): a second Lawrie with +2000 HP, both can be out [single-source (wiki-only): fandom]; sim: has it (hyper.c swaps in TwinsHyperUlti; numbers not measured).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| double blast | bundle hits twice (1.5 then 2.67 tiles) | area (lobbed) | enemy standing still or in a corner within 7.33 tiles; behind walls | unknown | own rule |
| Lawrie summon | shotgun twin that fights near Larry | summon | super ready, enemy within ~5 tiles, or to hold a zone | has it (super_audit works) | same as Nita's bear_drop (lob a hunting pet) |
| Fall Back swap | twins swap places and heal 25 % | dash | Larry hp < 40 % with Lawrie away from enemies | has it wrong (no heal) | own rule |
| Protect / Assist | damage share / ammo from Lawrie hits within 8 tiles | passive | fight within 8 tiles of Lawrie | missing (issue47) | own rule |

Rule sketches:
- twin_zone: super ready and enemy within 5 tiles or on an objective -> super at the enemy ("Lawrie holds the lane").
- fall_back_swap: hp < 40 % and Lawrie alive and Lawrie farther from enemies than self -> gadget swap ("swap out and heal").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| Fall Back heal | dash only | +25 % heal both | fandom, card | med | host gap (issue46_b34, partial gadget) |
| Protect / Assist | absent | 30 % share / 30 % ammo | fandom, card | med | host gap (issue47) |
| Lawrie 5-plug wave | 3 bullets only on the card | 3 / 5 alternating | fandom | low | unknown (AttackPattern 16 may alternate; measure) |
| move speed | 770 | 800 (seemeta) | seemeta | low | unknown (seemeta offset +30 on all brawlers) |

## 6. Planner note
super_role: summon (primary), zone (Lawrie on an objective). Gadget Fall Back is an escape_dash with heal, when the sim models it.

## 7. Gaps
- Measure in the sim: the second blast (0.6 s, 2.67 tiles), Lawrie's 3 / 5 waves, Lawrie's leash to Larry, bush targeting.
- Super throw range 5 tiles, Lawrie range / reload: no live number.
- Hypercharge second Lawrie +2000 HP: check hyper.c against the wiki.

## 8. Sources
1. https://brawlstars.fandom.com/wiki/Larry_%26_Lawrie (fandom (stored copy), history to 28/10/25): attack / super text, radii, 0.3 s, 8 hits, star powers, gadgets, hypercharge.
2. https://seemeta.com/en/brawl-stars/balance-changes (Dec 2026): Jun 2026 Lawrie damage 150 -> 200, HP 3000 -> 3300; Feb 2026 hypercharge charge.
3. https://seemeta.com/en/brawl-stars/brawlers/pearl (Dec 2026): HP 6000, attack 1400, Lawrie 400, speed 800, range 7.33, reload 2.2 s.
4. Repo: notes/desc_audit.md (Twins cards), notes/issue47.md, notes/history/issue46_b34.md, notes/issue19-final.md, engine/native/loader/hyper.c, gadget.c.
5. Failed: WebSearch (budget used up).

SUMMARY | Larry & Lawrie | Twins | values confirmed=8 unconfirmed=10 | behaviours confirmed=4 single-source=5 no-source=0 | custom rules=4 (sim has=1 wrong=1 missing=1 unknown=1) | mismatches high=0 med=2 low=2 | top: Fall Back heal and Protect / Assist star powers missing in sim
