# Kit (codename Attacher), batch 15

## 1. Identity
- Live name Kit, codename Attacher, class support, rarity Legendary [confirmed: S1 + S2].
- HP: live 3100 lvl 1 / 6200 lvl 11 vs sim Hitpoints 3100 [confirmed: S1 + sim]. 2025 copies say 3000 (S2, S3).
- Move speed: live "Very fast" [confirmed: S1 + S2]; sim Speed 820 = 2.73 tiles/s [unconfirmed number: tried S1, S2, S4]. [v68 table: table only, characters Attacher Speed = 820 (2.73 tiles/s)]
- Playstyle: fast melee cat; claws enemies up close, then jumps on an enemy (stun + damage) or rides a teammate,
  healing them and lobbing yarn balls from their back. His super also charges by itself over time.

## 2. Main attack: Claws (and Yarn Balls while attached)
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| claw damage | 1000 / 2000 | Damage 1000 | yes | [confirmed: S1 + S2 + S5 + sim] |
| claw range | 3.67 tiles | CastingRange 11 = 3.67 | yes | [confirmed: S1 + S4 + sim] |
| claw reload | 0.8 s | RechargeTime 800 | yes | [confirmed: S1 + S5 + sim] |
| ammo | 3 | MaxCharge 3 | yes | [confirmed: S1 + S4 + sim] |
| claw shape | short cone | Spread 150, no projectile | ? (spread unit unclear) | [confirmed shape: S1 + S2] |
| yarn damage | 1600 / 3200 | AttacherWeaponAlternate Damage 1600 | yes | [confirmed: S2 + S5 + sim] |
| yarn reload | 2 s ("slow") | RechargeTime 2000 | yes | [confirmed: S2 + S5 + sim] |
| yarn range | "long"; longer when hypercharged | CastingRange 22 = 7.33 tiles; hyper 30 = 10 tiles | probably | [confirmed longer hyper range: S6 official + sim; number unconfirmed: tried S2, S4, S5] [v68 table: table only, skills AttacherWeaponAlternate CastingRange = 22 (7.33 tiles)] |
| yarn fuse | 0.8 s (Feb 2026 change) | TriggerWithDelayMs 800 | yes | [confirmed: S5 + sim] |
| yarn flight | lobbed over cover | Indirect, Gravity 430, Speed 1900 | yes | [confirmed: S5 + sim] |
| hits to charge super | not stated (also charges over time) | UltiChargeMul 80 | ? | [unconfirmed: tried S1, S4, S5] [v68 table: table only, characters Attacher UltiChargeMul = 80] |

**How it works**
- Claws: instant melee cone in front of Kit, 3.67 tiles, fast 0.8 s reload [confirmed: S1 + S4 + sim]. Sim: shipped weapon.
- Attached to a teammate, his weapon becomes Yarn Balls: lobbed over walls, explode after a 0.8 s fuse [confirmed: S5
  + sim]. Sim: superfix swaps the weapon to SecondarySkill while riding (hyper_unmodelled.patch, superfix_cc_weapon).
- Feb 2026: strikes while linked to an ally got a wider spread to make hits easier [single-source (wiki-only): S7 official, translated
  from Portuguese; which attack it means is unclear]. Sim: AttacherWeaponAlternate Spread 0 (sim: unknown).
- Trait: his super charges by itself over time [confirmed: S4 + S5]. Sim: auto-charge path exists (Attacher 200;
  .task-notes "auto charge also recharges ... Kit").
- Cardboard Box gadget: 3 s invisible, super charges 100 % faster while still [confirmed: S1 + S4 + desc_audit]; sim:
  invisibility yes, faster charge no (notes/history/issue46.md "partial").
- Cheeseburger gadget: heals Kit and the carried ally 30 % [confirmed: S2 + S4 + desc_audit]; sim: Kit only
  (gadget.c "the attached ally is not healed").

## 3. Super: Carry Me
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| jump range | 6.67 tiles | AttacherUlti CastingRange 20 = 6.67 | yes | [confirmed: S1 + sim] |
| jump speed | not stated | ChargeSpeed 6000 | ? | [unconfirmed: tried S1, S4, S5] [v68 table: table only, skills AttacherUlti ChargeSpeed = 6000 (20 tiles/s)] |
| landing damage | 1000 / 2000 | Damage 1000 | yes | [confirmed: S1 + S2 + sim] |
| enemy stun | 1.5 s (Feb 2026, was 2 s) | none on a normal super (Kit rides 40 ticks) | no | [confirmed: S7 official + S5] |
| enemy DoT ticks | at 1 s and 2 s (to Nov 2026), then 0.75 s and 1.5 s | AttacherUltiDot 125 every 20 ticks, 40 ticks | yes until Nov 2026 | [confirmed: S8 official + sim] |
| ally ride time | 8 s (Feb 2026, was 10 s); +5 s Overly Attached | card Value 20 read as 20 s | no | [confirmed: S7 official + S5] |
| ally heal | 15 % of ally max hp per s (Feb 2026) | KIT_HEAL 125 per 20 ticks [?] | no | [wiki-only: S7 official] [v68 table: not in tables; no ally-heal field in AttacherUlti, AttacherUltiDot (enemy DoT 125) or cards; KIT_HEAL is a sim constant] |
| hyper ally heal | 25 % max hp per s | 125 x 150 % [?] | no | [wiki-only: S7 official] [v68 table: not in tables; no hyper heal field; Attacher_overcharge card Value 1 only; 125 x 150 % is a sim guess] |
| hyper enemy stun | Kit stuns the enemy and stays free | 40-tick stun, Kit free | close (time 2 s vs 1.5 s) | [confirmed: S6 official + sim] |
| grab radius | not stated | KIT_GRAB_R 400 u [?] | ? | [unconfirmed: tried S1, S4, S5] [v68 table: not in tables; KIT_GRAB_R is a sim constant; no grab radius in AttacherUlti or Attacher rows] |

**How it works**
- Leap (charge type 19) to the aimed spot, damaging on contact; he latches onto the brawler he lands on [confirmed:
  S1 + S2 + sim card]. Sim: native charge + superfix grabs the nearest character within 400 u [?] (hyper_unmodelled.patch).
- On an enemy: the enemy is stunned 1.5 s and takes damage ticks while Kit rides it [confirmed: S7 + S5]. Sim: DoT and
  ride yes, NO stun on the normal super (stun only when hypercharged): has it wrong.
- On a teammate: Kit rides for 8 s, heals them 15 % of max hp per second and throws yarn balls [confirmed: S7 + S5].
  Sim: ride 20 s and a flat 125 heal per second (guesses), weapon swap yes.
- While attached, the super becomes a short second jump (AttacherUltiAlternate, 2 tiles, charge type 5) [single-source (wiki-only): sim
  card; no live source checked]. Sim: unknown.
- Hypercharge Making Biscuits: on an enemy, stun without attaching; on a mate, more heal and longer yarn range
  [confirmed: S6 + S1]. Sim: modelled (stun 40 ticks, heal x 1.5 [?], range 30).
- Power Hungry / Overly Attached star powers not handed out (issue47.md: no host hook) [confirmed texts: S1 + S2].

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| enemy latch | 1000 + DoT, 1.5 s stun, Kit rides | dash + stacking | enemy <= 6.7 tiles with hp < 2 x (1000 + DoT) or isolated, mates near to follow up | has it wrong (no stun) | own rule (engage_dash plus stun) |
| ally ride | rides a mate 8 s, heals 15 %/s, yarn balls | dash onto mate | mate <= 6.7 tiles below 60 % hp, or Kit low (< 40 %) and a tank mate nearby | has it wrong (20 s, flat heal) | own rule |
| yarn lob | 1600 lobbed over walls, 0.8 s fuse | aimed shot (lobbed) | while riding; enemy 3-7 tiles, behind walls | has it | own rule (lob like a thrower) |
| auto-charging super | super fills over time; faster still in the box | passive | hide in a bush / box when no enemy within 5 tiles | has it (box speed-up missing) | own rule |
| claw cone | 1000 melee cone, 0.8 s reload | aimed shot (melee) | enemy <= 3.6 tiles | has it | point_blank-like but main attack; own rule |

Rule sketches
- kit_latch: super ready, enemy <= 6.7 tiles, (enemy hp < 2500 lvl 1 or no other enemy within 5 tiles of it) -> super on
  enemy ("stun and ride").
- kit_ride: super ready, mate <= 6.7 tiles with hp < 60 % or self hp < 40 % and a mate nearby -> super on mate ("heal and
  hide on a carrier").
- yarn_lob: riding and enemy 3-7.3 tiles (walls allowed) -> attack ("lobbed yarn").
- box_charge: no enemy <= 5 tiles and super < 100 % -> stay still in a bush or use the box ("charge while still").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| normal super on enemy | no stun, Kit rides 2 s | enemy stunned 1.5 s | S7, S5, hyper_unmodelled.patch | high | superfix guess |
| ally ride time | 20 s (card Value read as seconds) | 8 s | S7, S5 | high | superfix guess (wrong reading of Value 20) |
| ally heal | flat 125 per s [?] | 15 % of ally max hp per s | S7 | high | superfix guess |
| hyper ally heal | 125 x 150 % [?] | 25 % max hp per s | S7 | med | superfix guess |
| hyper stun time | 40 ticks (2 s) | 1.5 s (Feb 2026 stun) | S7 | low | superfix guess |
| DoT tick times | 1 s and 2 s | 0.75 s and 1.5 s | S8 (Nov 2026) | low | patch after 68.278.1 |
| Cheeseburger ally heal / box charge | not modelled | live | gadget.c, history/issue46.md | low | host: no model |

## 6. Planner note
- super_role: engage_dash (stun latch) + heal_team (ally ride) + escape_dash (jump onto a mate). Why: one button that
  is a stun dive on enemies and a heal-and-hide on teammates.

## 7. Gaps
- Live yarn range in tiles; the Feb 2026 "wider spread while linked" (which attack); jump speed.
- Live damage per DoT tick (sim 125 lvl 1); measure the sim's total damage of a normal super (audit saw 2500 at an unknown level).
- How the sim's auto-charge rate compares with live; the second-jump super while attached.

## 8. Sources
1. https://metaforge.app/brawlstars/brawlers/kit - metaforge (stored copy, 12 Oct 2026): 3100 / 6200 HP, claws 1000, 3.67 tiles, 0.8 s, 3 ammo, super 6.67 tiles 1000, kit texts.
2. https://gamewith.net/brawl-stars/48060 - gamewith (8 Jun 2025): 3000 HP (old), claws 1000, yarn 1600 slow reload long range.
3. https://theriagames.com/guide/brawl-stars-kit/ - theriagames (4 Jun 2025): super charges passively, 3000 HP.
4. https://pinkcrow.net/brawl-stars/kit-brawler/ - pinkcrow (6 Oct 2026): 3.67 tiles, 0.8 s, 3 ammo, box 100 %.
5. https://www.theclick.gg/brawl-stars-kit-guide/ - theclick (7 Dec 2026): ally 8 s / 13 s, enemy stun 1.5 s, ticks 0.75 / 1.5 s, yarn 3200 lvl 11, 2 s, fuse 0.8 s, lobbed.
6. https://supercell.com/en/games/brawlstars/blog/game-updates/release-notes-june-2025/ - official (June 2025): hypercharge text.
7. https://supercell.com/en/games/brawlstars/pt/blog/release-notes/notas-de-lancamento-fevereiro-de-2026/ - official (Feb 2026, Portuguese): stun 2 -> 1.5 s, ally heal duration 10 -> 8 s, heal 10 -> 15 %/s, hyper 20 -> 25 %/s, wider spread while linked.
8. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ - official (Nov 2026): DoT at 0.75 / 1.5 s.
9. https://supercell.com/brawlstars/en/blog/release-notes/release-notes-august-2026/ - official: only a Kit bug fix.
10. Repo: sim_cards/Attacher.md, notes/desc_audit.md, notes/history/issue46.md, notes/issue47.md, engine/patches/hyper_unmodelled.patch,
    engine/native/loader/gadget.c, game table status_effects_logic.csv (AttacherUltiDot), cards.csv (Attacher_ulti 20 / 30).

SUMMARY | Kit | Attacher | values confirmed=19 unconfirmed=6 | behaviours confirmed=10 single-source=2 no-source=0 | custom rules=5 (sim has=3 wrong=2 missing=0 unknown=0) | mismatches high=3 med=1 low=3 | top: normal super does not stun enemies; ally ride 20 s vs 8 s
