# Glowy (codename Mender; announced as Glowbert), batch 15

## 1. Identity
- Live name Glowy (official patch notes and the in-game card texts; guides use the announced name "Glowbert"),
  codename Mender (the table's display name is the placeholder), class support, rarity Mythic [confirmed: S1 + S2 + S5].
- Released about 23 Jan 2026 (early access) [community: S2, S3]. [v68 table: not in tables; Release date; no release-date field in the game tables.]
- HP: live 3900 lvl 1 / 7800 lvl 11 vs sim Hitpoints 3900 [confirmed: S1 + sim]. Release-era copies say 3400 / 6800 (S2, S3).
- Move speed: live "Fast" [wiki-only: S1]; sim Speed 770 = 2.57 tiles/s [unconfirmed number: tried S1, S2, S3]. [v68 table: table only, characters Mender Speed = 770 (2.57 tiles/s)]
- Playstyle: beam tethers one enemy (damage over time) and one teammate (heal over time) at once; close-range super
  scares enemies that face him (fear) and slows the rest.

## 2. Main attack: Glowbeam
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| hit damage | 280 / 560 | Damage 280 | yes | [confirmed: S1 + sim] (250 / 500 at release, S3) |
| range | 7.33 tiles (Apr 2026: 20 -> 22) | CastingRange 22 = 7.33 | yes | [confirmed: S4 official + S1 + sim] |
| reload | 1.7 s | RechargeTime 1700 | yes | [confirmed: S1 + sim] |
| ammo | 3 | MaxCharge 3 | yes | [confirmed: S1 + sim] |
| projectile speed | not stated | 5000 u/s = 16.7 tiles/s | ? | [unconfirmed: tried S1, S2, S3] [v68 table: table only, projectiles_logic MenderProjectile Speed = 5000 (16.7 tiles/s)] |
| width | not stated | Radius 150 | ? | [unconfirmed: tried S1, S3] [v68 table: table only, projectiles_logic MenderProjectile Radius = 150] |
| tether damage | 500 / 1000 per s (release copy) | tether statuses carry no damage; component Brawler_Mender Values 90 / 110 / 4 | ? | [community: S2 + S3] [v68 table: not in tables; Tether statuses (DurationTicks 30) hold no damage; per-second rate is game code. Component values match quote.] |
| tether heal | ~90 % of the damage rate (450 / 900 per s) | component Value 90 | probably (90 = 90 %) | [confirmed ratio: S3 + table Value 90] |
| tether count | 1 enemy + 1 teammate | MenderWeaponEnemyTether / AllyTether, DurationTicks 30 | yes | [confirmed: S1 + S2 + S3] |
| hits to charge super | healing charges 1.2x faster than equal damage | UltiChargeMul 50 | ? | [community: S3] [v68 table: not in tables; 1.2x is a formula ratio; UltiChargeMul 50 matches; notes miss ChargeUltiFromHealing 100 (heal-charge field).] |

**How it works**
- Fires a fast straight beam; on a hit it does the hit damage and leaves a tether on that brawler [confirmed: S1 + S2].
  Sim: the hit projectile is shipped code; the tether is unknown and probably missing (status rows hold no damage or
  heal, no host code for tethers; gadget.c lists More Lumens as unmodelled for want of a "tether model").
- Enemy tether: damage over time (~10 ticks per s); teammate tether: heal over time [confirmed: S2 + S3]; one of each
  at a time; a new tether of the same kind replaces the old one [single-source (wiki-only): S1].
- A tether breaks if the target gets too far or stays out of sight (behind a wall about 2 s) [confirmed: S2 + S3]. Sim: unknown.
- Healing through the tether charges his super [confirmed: S2 + S3]. Sim: unknown.
- Parasitism star power: heals Glowy 50 % of tether damage; Biotic Ecosystem: enemy -20 % damage, mate +20 % while both
  tethers hold [confirmed: S1 + S3 + table statuses 20 %]; sim: not handed out (issue47.md).
- More Lumens gadget: doubles tether rates for 2.5 s [confirmed: S1 + desc_audit]; sim: not modelled (gadget.c).
  Slippery Savior dash-heal: sim has it (moved 1300 u, healed 2500, notes/history/issue46_b34.md).

## 3. Super: Creep From The Deep
| stat | live (lvl 1 / lvl 11) | sim table | match? | tag + source |
|---|---|---|---|---|
| damage | 4 x 750 / 4 x 1500 (one hit per target) | Damage 750, 4 projectiles, DamageOnlyWithOneProj | yes | [confirmed: S1 + S3 + sim] |
| range | 5.67 tiles | CastingRange 17 = 5.67 | yes | [confirmed: S1 + sim] |
| spread | "wide cone" | Spread 220 | ? (unit unclear) | [confirmed shape: S2 + S3] |
| projectile speed / width | not stated | 5000 u/s, Radius 300, pierces characters | ? | [unconfirmed: tried S1, S2, S3] [v68 table: table only, projectiles_logic MenderUltiProjectile Speed = 5000] |
| windup | not stated | CastingTime 175 ms | ? | [unconfirmed: tried S1, S3] [v68 table: table only, skills MenderUlti CastingTime = 175] |
| fear | 2 s, only on enemies facing him | MenderUltiFear 40 ticks | yes | [confirmed: S3 + S2 + sim] |
| slow | slowed (amount not stated) | MenderUltiSlow 40 % for 40 ticks | ? | [wiki-only: S1] [v68 table: table only, status_effects_logic MenderUltiSlow SpeedReducePercent = 40] |
| hyper extra damage taken | 19 % (card text) | DamageReceivedBoostPercent 25 | no | [wiki-only: S1; sim follows data] [v68 table: different, status_effects_logic MenderUltiOverchargedDamageReceiveBoost DamageReceivedBoostPercent = 25; Card text shows <VALUE1> = Mender_overcharge Value 19 (the attack-pattern id); applied status is 25 %.] |

**How it works**
- A short-range wide cone of 4 piercing shots; each enemy is damaged once [confirmed: S1 + S2 + sim card].
- Enemies facing Glowy when hit are feared 2 s: they run away and cannot attack, use a super or hypercharge
  [confirmed: S2 + S3]. Sim: has it (status_check scene 8: the feared target moves away and stops firing; notes/history/issue19-leftovers.md).
- Enemies not facing him are only slowed [single-source (community): S3]. Sim: the slow status is on the projectile for all hits (sim: unknown for the facing split of the slow).
- The fear ends early if Glowy dies [single-source (community): S3]. Sim: unknown.
- Hypercharge You Need A Friend: the super surrounds Glowy (full circle) and fears everyone hit, who take extra damage
  [confirmed: S1 + sim hyper.c pattern 19 + issue notes]. Sim: works (hyper wave 4: fear + slow + 25 %).

## 4. Custom rules
| mechanic | what it does | delivery | when good players use it | sim status | same as another rule? |
|---|---|---|---|---|---|
| enemy tether DoT | ~500 dps lvl 1 while in range and sight | aimed shot then stacking | enemy 4-7.3 tiles, keep line of sight, stay in range | unknown, probably missing | own rule |
| ally tether heal | ~450 hps lvl 1 on one mate | aimed shot on mate | mate within 7.3 tiles below 80 % hp | unknown, probably missing | heal_mate (aimed heal on a mate) |
| facing fear | 2 s fear on enemies facing him | aimed cone | enemy <= 5.6 tiles moving at him (diver / tank), or to save a mate | has it | own rule |
| tether break | tether lost out of range or behind a wall ~2 s | passive | do not let the tethered target break sight; re-tether | unknown | own rule |
| dash heal gadget | dash, 2500 heal lvl 11 to self and mates | dash | escape when hp < 40 % with mates near | has it | dash_escape |

Rule sketches
- tether_keep: enemy tethered -> keep it <= 7 tiles and in sight, kite ("tether damage").
- tether_mate: no ally tether and mate <= 7.3 tiles with hp < 80 % -> shoot the mate ("tether heal").
- fear_diver: super ready, enemy <= 5.6 tiles closing on Glowy or a mate -> super at it ("fear the diver").

## 5. Sim mismatches
| item | sim | live | source | severity | likely cause |
|---|---|---|---|---|---|
| tether damage / heal over time | no tether model found (hit only) | ~500 dps / ~450 hps lvl 1 | S2, S3, gadget.c, status rows | high (needs a measurement) | unknown (server or component logic not run) |
| hyper extra damage taken | 25 % (data) | 19 % (card text) | S1, .task-notes hyper-wave4 | low | unknown (text may show a pattern number) |
| Parasitism / Biotic Ecosystem / More Lumens | not modelled | live | issue47.md, gadget.c | low | host: no hook |

## 6. Planner note
- super_role: utility (fear = crowd control) + zone (wide slow cone). Why: the super's main value is stopping a diver for
  2 s and peeling for mates; its damage is small.

## 7. Gaps
- Does the sim's Glowy tether at all? Measure an enemy's hp over 3 s after one hit and a mate's heal.
- Live tether rates at the current build (release copy says 500 dps / 450 hps lvl 1), break distance.
- Whether the sim slows enemies that do not face him, and whether fear ends on Glowy's death.
- Live HP history (3400 at release, 3900 now): no patch line found.

## 8. Sources
1. https://metaforge.app/brawlstars/brawlers/glowy - metaforge (stored copy): name Glowy, Mythic, 3900 / 7800 HP, 280 dmg, 7.33 tiles, 1.7 s, 3 ammo, super 4 x 750 5.67 tiles, kit texts, hyper 19 %.
2. https://gamingonphone.com/guides/brawl-stars-glowbert-guide-attacks-star-power-gadgets-gears-and-more - gamingonphone (27 Feb 2026): Glowbert, tether rules, fear facing rule, 6800 HP lvl 11.
3. https://pinkcrow.net/brawl-stars/glowbert-brawler/ - pinkcrow (Jan 2026): tether 250 + 500 dps / 450 hps lvl 1, break ~2 s behind walls, fear 2 s, facing rule.
4. https://supercell.com/en/games/brawlstars/blog/release-notes/release-notes-april-2026/ - official (Apr 2026): range 20 -> 22.
5. https://supercell.com/en/games/brawlstars/pt/blog/release-notes/notas-de-lancamento-fevereiro-de-2026/ - official (Feb / 30 Mar 2026): range 24 -> 20, Arena-only health.
6. https://supercell.com/brawlstars/en/blog/game-updates/release-notes-november-2026/ and .../release-notes-august-2026/ - official: no Glowy balance lines.
7. Repo: sim_cards/Mender.md, notes/desc_audit.md, notes/history/issue19-leftovers.md, notes/history/issue46_b34.md, notes/issue47.md,
   status_check.py, engine/native/loader/gadget.c, hyper.c, game tables character_components_logic.csv and status_effects_logic.csv.

SUMMARY | Glowy | Mender | values confirmed=12 unconfirmed=11 | behaviours confirmed=9 single-source=2 no-source=0 | custom rules=5 (sim has=2 wrong=0 missing=0 unknown=3) | mismatches high=1 med=0 low=2 | top: tether damage/heal over time probably not modelled; sim shows hit only
