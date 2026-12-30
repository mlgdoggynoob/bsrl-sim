"""Super roles and bush play per brawler (#91 / #92): what the rule planner's role rules read (planner.RulePlanner(roles=
True)). Every playable brawler gets a profile: its class default (the game's ClassArchetype and
the super's BehaviorType), overridden field by field for the brawlers researched in notes/super_research/.

    python -m realgame.roles               # self-check (needs the game files: characters.csv / skills.csv)
    python -m realgame.roles --checklist   # writes notes/super_research/CHECKLIST.md (the per-brawler status table)
    python -m realgame.roles --audit work/super_audit.json   # who gets super_finish from that json's whole-super damage

    pf = profile("Sniper")        # {cls, roles, ambush, trigger, lurk, src, ...}
    wp = weapon("ShotgunGirl")    # the main attack's numbers for the planner's ambush duel check (#92); attack_at(wp, d)

Profile fields:
  cls      characters.csv ClassArchetype: damage_dealer, tank, assassin, support, controller, marksman, artillery
  roles    of ROLES; the rules use finisher (super at a low enemy: planner rule super), engage_dash (super_engage, and the
           ambush spring with the super ready), escape_dash (super_escape; holds the super for it). The others are
           recorded for the brawler rules below (heal_self: super_finish heals; heal_team, shield, zone, summon, stealth,
           utility: description only, the plays sit in `rules`).
  ambush   True: from a bush, wait quietly for an enemy it out-duels and spring at `trigger` tiles (engage), or at its
           super range with an engage_dash super ready (super)
  trigger  tiles: the ambush spring distance without the super (shotgun: the full-damage range; melee: reach + 1 tile)
  lurk     True: hidden in a bush, hold fire while a diver / short-range enemy that wins up close is in view (> 3 tiles)
  rules    brawler-specific planner rules this brawler runs (planner.RULES names, plus the guards planner.GUARDS that
           change a shared rule; the class default switches some on from the game tables, research adds the others;
           planner module doc "Brawler rules"):
             dash_escape     a main attack that dashes (skills.csv weapon BehaviorType Charge: Mortis, Mico, Kaze, Alli,
                             Samurai): dash away at low hp / from a much stronger enemy
             snipe_band      hold `band` tiles from the target, also stepping back from an even enemy that walks within
                             6 tiles: damage that grows with distance (Piper), or the research's keep-range band of a
                             long poke (8-Bit, Bea, Belle, Byron 7-10; Bonnie, Brock 7-9; Colt 6-9)
             point_blank     a shotgun super: fire it within `pb` tiles (the full-damage range), as a knockback at
                             low hp; rule 4 (super) beyond that only on a finish (Shelly)
             charge_cover    hold a charge super in the open vs an enemy that out-ranges me: bush / wall cover (Bull)
             avoid_brawl     stay away from a close fighter (shotgun / tank) at about even strength (Edgar, Mortis)
             dive_ranged     jump super onto a ranged enemy I nearly match (R < 0.9) at hp >= 60 % (Edgar)
             heal_mate       heal super on a hurt mate in its range, through walls (Poco; Pam's turret, Byron's vial)
             heal_panic      heal super on myself at low hp with an enemy close and no bush to hide in (Poco, Pam, Byron)
             cloak_escape    cloak super behind me at low hp with no enemy within its 4-tile reveal distance (Sandy)
             cloak_engage    cloak super ahead of the team toward an enemy we engage (Sandy, team modes)
             cloak_endgame   cloak super on the endgame hold tile (Sandy)
             barrel_zone     area super at a pinned enemy: a second enemy next to it, the gas behind it, or a walled
                             pocket, at any hp (Dynamike)
             super_finish    attack super where its damage kills (absolute hp, known stats: `sfin` when measured, else
                             POWER x `sdmg`), or as a heal at < 50 % hp (role heal_self); replaces rule 4 for the
                             brawler (Mortis; with a super_audit json every attack super of >= SFIN_MIN)
             finish_jump     a dash attack (`admg`) that kills an enemy within one dash (Mico)
             no_dive_grouped (guard) no ambush / super dive onto a full-hp enemy with another enemy within 4 tiles (Mico)
             the attack_super round (planner module doc B15-B42): plant_booster (8-Bit), pounce, stalk_open,
                             blood_hunt (Alli), oil_zone (Amber), swamp (Angelo), rat_pack (Ash), wall_lob (Barley),
                             bee_peel (Bea), mark_target (Belle), dash_heal, splash_pair (Berry), spitball (Bibi),
                             mine_retreat (Bo), overdrive (Bolt), star_dive (Bonnie), rain_cover (Brock), reflect_wall
                             (Buster), long_stun, grapple_escape, hover_charge (Buzz), tailspin (Carl), cocoon_escape,
                             cocoon_pick (Charlie), lay_post (Chuck), torrent_band (Clancy; also keeps rule 4 off within
                             0.4 x its super range), tax_dash (Colette), wall_storm (Colt)
             the attack_super round (planner module doc B43-B85): super_bail, door_escape, torpedo_heal, second_life,
             spooky_shield, push_peel, fear_diver, slow_cloud, regen_wait, jae_burst, leap_finish, realm_pick, pit_trap,
             roll_spend, mount_up, wall_leap, wall_slam, wall_crack, stun_slam, push_out, push_stun, pull_pick,
             egg_over_wall, warp_trade, door_flank, cashback, quake_pull, bush_scout, snack_stay, pierce_line,
             cross_line, hammer_cone, the band rules (charge_hover, spray_band, tip_band, split_poke, tether_band,
             shoe_poke, shot_charge) and the close rules (shotgun_close, snack_ring, quake_close, spin_chase)
           the research round in notes/super_research/attack_super/ (#113; planner module doc B86-B113):
             turret_lane     a thrown turret / base on the lane toward an enemy 5-12 tiles off, behind cover (Jessie, Mr. P)
             chain_focus     shoot the enemy next to another one: the orb bounces 6.67 tiles (Jessie)
             bounce_wall     shoot an enemy behind a wall: the suitcase hops over it (Mr. P)
             pet_drop        a lobbed hunting pet on an enemy in my super range (Nita, Juju, Larry & Lawrie)
             pet_focus       shoot the enemy fighting my summon (Nita)
             ego_flank       the Ego 3-5 tiles off the line to an enemy 6-9 tiles away (Lola)
             snake_flush     snakes on an enemy behind a wall or on two together (Najia)
             storm_trap      Fan Storm on an enemy I can follow in on (Kaze)
             cross_slash     the X 4+ tiles off on a hurt enemy or over a wall (Kenji)
             lifesteal_trade trade up close with an enemy that has fewer hit points (Kenji)
             kit_latch / kit_ride / idle_charge   latch a weak or lone enemy; ride a hurt mate or, low, a healthy one;
                             charge the super in a bush with no enemy within 5 tiles (Kit)
             stealth_escape / stealth_dive / close_burst   invisible away at low hp; invisible toward a hurt or squishy
                             target 5-12 tiles off; all blades within 2 tiles (Leon)
             seed_dive / charge_lurk   the seed on a killable or lone enemy in a clear line; hold still in a bush while an
                             enemy 4-6 tiles off charges the super (Lily)
             syrup_zone      the freeze pool on two together or under a melee diver (Lou)
             slam_line       the slam line on an enemy 5-7.33 tiles off (Lumi)
             shockwave       the self-centred shockwave on any enemy within its range (Maisie)
             beam_line       Sugar Ray through two enemies in a line (Mandy; her finish is super_finish's)
             speed_call      team speed with the mates close, into a fight or out of one (Max)
             pierce_zone     the wall-pierce zone on me vs an enemy behind a wall in my range (Meeple)
             mecha_drop      the Mecha onto an enemy within 3 tiles (Meg)
             chorus_dive     the note dash through an enemy within 5 tiles (Melodie)
             knockup_peel    knock up a diver on me or a mate (Mina)
             dive_group      a dive with a blast of `burst` tiles onto two enemies together (Moe, Nori)
             peep_strike     Peep at an enemy it kills, no enemy within 6 tiles (Nani); replaces rule 4 for her
             hypnotize       dash onto an enemy hitting a hurt mate, or onto one without 2 others near it (Ollie)
             batch pl4 (planner module doc B114-B145): supers ghost_escape / ghost_flank (Shade), hedge_block / hedge_trap
             (Sprout), turret_cover (Pam), steam_blast (Pearl), silence_grab (Otis), shield_engage (Rosa), nova_transform
             (Starr Nova), stu_burn / stu_hop (Stu), hex_tank (Willow), supply_drop (Ruffs), head_hunt (Tick), super_line
             (Rico, Sam), gravity_pull (Tara), mark_barrage (Pierce), blob_cluster (Squeak), storm_lane (Ziggy), stick_zone
             (Spike), cannon_cover (Penny), plant_legs (R-T), stage_up (Surge); main-attack targets ring_band (Trunk),
             pierce_line (Tara, Starr Nova, Rosa), coin_splash (Penny), split_hit (Spike, Surge), shadow_steal (Sirius),
             wall_hug (Shade), sticky_cover (Squeak), lantern_lob (Willow), lead_strike (Ziggy)
  drop     (BRAWLERS only) table rules (MECHANIC) the research rules out or replaces with the brawler's own rule
           (Griff: point_blank, his super hits hardest at max range; Squeak: barrel_zone -> blob_cluster); profile
           leaves them out
  band     (lo, hi) tiles for snipe_band or the brawler's band rule, else None (Piper; Maisie, Max, Meg: the research's
           kite band)
  burst    dive_group: tiles of the dive's end blast (Moe 2.67, Nori 2.33 [research]); only where set
  lane     dash_escape: prefer a straight lane for the first dash (a wall cuts the dash short: Mortis), default False
  sreach   tiles the planner takes as the super's reach when the table's super range does not say it (Mico's steered
           flight: CastingRange 0), else 0 (= the observation's super range)
  sdmg     the super's skills.csv Damage (a heal amount for Poco), admg the main attack's Damage when it dashes (else 0);
           the planner scales both by its POWER as it does hit points
  sfin     the whole super's damage on one target at power 11 measured by super_audit (audit_damage: the json in
           $ROLES_SUPER_AUDIT, or use_audit(path)), else 0 (unset: no json, the profiles as before)
  hword    the heal super's word in the planner's reasons (Encore, turret, splash); hslow True: a turret heal, its heal
           intent waits intent.HEAL_SLOW_S after the fire (it lands, then heals once a second)
  held     (BRAWLERS only) why a researched brawler has no rule yet: every play its research sketches needs a mechanic
           the sim lacks or a state the observation does not carry (Wendy); the profile still sets roles / bush play
  src      "class default" or the research note the override came from
Class defaults (from the research pilot, applied to the brawlers not researched yet):
  roles    super BehaviorType Attack -> finisher; Charge -> escape_dash for the squishy classes (marksman, artillery,
           support, controller), engage_dash for the others; anything else -> utility
  ambush   tank, assassin, and a short-range damage dealer (<= 5.5 tiles); the rest lurk instead
  trigger  a range <= 2.5 tiles (punch / swing): range + 1 tile; else half the range, clipped to 2.5-3.5 tiles (a
           shotgun's full-damage part, #92)
  rules    from the game tables (MECHANIC; on for researched brawlers too): dash_escape (the main attack dashes),
           point_blank (an attack super of >= 4 bullets with a spread that each hit, >= PB_TOTAL damage in all: Shelly,
           Griff; not Frank's / Mender's one-hit waves), barrel_zone (a lobbed attack super of >= ZONE_DMG, not a jump, no
           dropped item, no pull: Dynamike, Barley, Brock, Byron, ...; not Tara's pull, Ruffs's power-up drop), heal_mate +
           heal_panic (an aimed / lobbed super that heals: Poco's projectile, Byron's heal area, Pam's healing turret
           (super_audit.effect_tree); roles heal_team, + heal_self for Poco's wave), charge_cover (a tank's Charge super:
           Bull, El Primo, Darryl, ...), avoid_brawl (an assassin with range <= BRAWL_REACH), super_finish (an attack super
           whose measured whole damage `sfin` >= SFIN_MIN, no summon: only with a super_audit json)
           unconfirmed(name): the rules only MECHANIC switched on, not in the brawler's BRAWLERS rules (checklist: `?`)
  pb       point_blank's full-damage distance: the ambush trigger, else half the super range clipped to 2.5-3.5 tiles
Status columns of the checklist (STATUS per brawler, the rest is computed): researched (a notes/super_research file),
checked (its numbers compared with the game tables: range, super range, super damage / heal), scene (a planner
self-check scene), trained (runs that had it in the pool).
"""
import functools, os, sys
import numpy as np

ROLES = ("finisher", "engage_dash", "escape_dash", "heal_team", "heal_self", "shield", "zone", "summon", "stealth", "utility")
CLASSES = ("damage_dealer", "tank", "assassin", "support", "controller", "marksman", "artillery")
SQUISHY = ("marksman", "artillery", "support", "controller")   # a dash / jump super on these is an escape
SHORT = 5.5               # tiles: short range (planner keep_away's line; Bull 5.3)
NOTE = "notes/super_research/"
PB_TOTAL = 2000.0         # point_blank: a spread super of >= 4 bullets doing this much in all (Shelly 9 x 320; Bea's
                          # 7 x 100 slow bees are no shotgun)
ZONE_DMG = 800.0          # barrel_zone: a lobbed attack super doing at least this (Barley 800; Spike's 400 slow field is not)
BRAWL_REACH = 4.0         # avoid_brawl: an assassin with a range up to this (a punch / short dash: Edgar 2, Shade 3.7)
SFIN_MIN = 1800.0         # super_finish from a super_audit json: a whole super (one target, power 11) doing at least this.
                          # ~25 % (planner FINISH) of the median brawler's max hp (3700 x 2 = 7400): a smaller super kills
                          # only what engage's FINISH already takes with the main attack, so super_finish (which replaces
                          # rule 4) would mostly hold it. Mortis's bats (2 x 900), the researched super_finish, sit at it
AUDIT_ENV = "ROLES_SUPER_AUDIT"   # path of a super_audit.json: whole-super damage per brawler (audit_damage); unset = none
_attack = lambda f: f["beh"] == "Attack" and f.get("sdmg", 0) > 0
_heals = lambda f: f.get("sheal") or (f["beh"] == "Attack" and bool(f.get("shealx")))   # an aimed / lobbed heal super
MECHANIC = (   # brawler rules every brawler gets from the game tables (module doc "Class defaults"; research adds others)
    ("dash_escape", lambda f: f.get("adash", 0.0) > 0),                                          # the main attack dashes
    # a shotgun super: >= 4 pellets that each hit (Frank's and Mender's 4 projectiles are one wave, DamageOnlyWithOneProj:
    # 1240 / 750 a target, and Frank's stuns 2 s, StunLengthMS 2000: a stun wave is its own rule, README "Rule principle")
    ("point_blank", lambda f: _attack(f) and f.get("sbul", 0) >= 4 and f.get("sspread", 0) > 0 and not f.get("slob")
                    and not f.get("sheal") and f["sdmg"] * (1 if f.get("sone") else f["sbul"]) >= PB_TOTAL),
    # a lobbed area super; not Tara's (BlackHoleUltiSuck: PushbackStrength -150 over 4 tiles, a pull, its own family) nor
    # Ruffs's (RuffsSupplyExplosion SpawnItem RuffsBuff, CanBePickedUp: the supply drop is a power-up for his team)
    ("barrel_zone", lambda f: _attack(f) and f.get("slob") and f["sdmg"] >= ZONE_DMG and not f.get("sjump")
                    and not f.get("sspawn") and not f.get("spull") and not f.get("sdrop")),
    # a heal super: Poco's wave (projectile HealOwnPercent), or a heal area its projectile or summon brings (Byron's vial
    # SnakeOilUltiExplosion HealAndDamage, Pam's turret HealingStation AreaEffect Hot). Only aimed / lobbed (Attack)
    # supers: Berry heals by dashing through a mate (Charge, env.c type 21) and Jae's aura sits on him (AreaBuff)
    ("heal_mate", _heals), ("heal_panic", _heals),
    ("charge_cover", lambda f: f["cls"] == "tank" and f["beh"] == "Charge"),                     # a tank's charge super
    ("avoid_brawl", lambda f: f["cls"] == "assassin" and 0 < f["range"] <= BRAWL_REACH),         # a short-reach diver
    # a measured whole super (super_audit json) that finishes; not a heal-only super, not a summon's attacks over time
    ("super_finish", lambda f: f["beh"] == "Attack" and f.get("sfin", 0) >= SFIN_MIN and not f.get("sheal") and not f.get("ssum")),
)

# researched brawlers (notes/super_research/<file>): overrides of the class default. Numbers checked against the game
# tables on 2026-11-28 (range, super range, super damage: skills.csv CastingRange / 3 = tiles)
BRAWLERS = {
    "Sniper": dict(roles=("escape_dash", "utility"), ambush=False, lurk=True, rules=("snipe_band",), band=(8.5, 10.0),
                   file="piper.md",   # band: full damage in the last 15 % of her 10-tile range (piper.md, wiki)
                   why="Poppin' (8.67 tiles, ~2 s immune in the air) is her escape from divers; up close she does 20 %"),
    "ShotgunGirl": dict(roles=("finisher", "utility"), ambush=True, trigger=3.0, lurk=False, rules=("point_blank",), file="shelly.md",
                        why="bush ambush at ~3 tiles (full shotgun damage); Super Shell 7.67 tiles finishes and breaks walls"),
    "BullDude": dict(roles=("engage_dash", "escape_dash", "utility"), ambush=True, trigger=3.0, lurk=False, rules=("charge_cover",),
                     file="bull.md",
                     why="charge 11 tiles through walls engages (escape second); shells full damage ~3 tiles"),
    "Enrager": dict(roles=("engage_dash", "escape_dash"), ambush=True, trigger=3.0, lurk=False, rules=("avoid_brawl", "dive_ranged"),
                    file="edgar.md",
                    why="Vault 6.67 tiles over walls onto a low or squishy target; punch reach 2 tiles"),
    "DeadMariachi": dict(roles=("heal_team", "heal_self"), ambush=False, lurk=True, rules=("heal_mate", "heal_panic"), file="poco.md",
                         why="Encore heals himself and allies (2100, 9.33 tiles, through walls), no damage: not a finisher"),
    "Sandstorm": dict(roles=("stealth", "utility"), ambush=False, lurk=True, rules=("cloak_escape", "cloak_engage", "cloak_endgame"),
                      file="sandy.md",
                      why="Sandstorm cloaks (r 6.67 tiles, 9 s; seen within 4 tiles), no damage: not a finisher"),
    "Undertaker": dict(roles=("finisher", "heal_self"), ambush=True, trigger=3.0, lurk=False, lane=True,
                       rules=("dash_escape", "super_finish", "avoid_brawl"), file="mortis.md",
                       why="the dash (2.67 tiles) is his MAIN attack: escape / engage with it (dash_escape); a wall cuts it short;"
                           " the bats super finishes and heals him"),
    "Leaper": dict(roles=("engage_dash", "escape_dash"), ambush=True, trigger=3.5, lurk=False, sreach=10.0,
                   rules=("dash_escape", "finish_jump", "no_dive_grouped"), file="mico.md",
                   why="main attack = a 4-tile jump over walls, untouchable in the air; super = 1 s windup, then up to 6 s"
                       " of steered invulnerable flight (table range 0: sreach)"),
    "TntDude": dict(roles=("zone", "finisher"), ambush=False, lurk=True, rules=("barrel_zone",), file="dynamike.md",
                    why="barrel lobs over walls (1.3 s fuse): zone / finish; no dash, so he lurks vs divers"),
    # issue #113 / #91 round of notes/super_research/attack_super (2026-12-23): the numbers the rules use are asserted in
    # _check; the plays left out (state the observation lacks, aim offsets, gadgets) are listed in planner's module doc
    "Arcade": dict(roles=("zone", "utility"), rules=("snipe_band", "plant_booster"), band=(7.0, 10.0), file="attack_super/8_bit.md",
                   why="Damage Booster: a turret lobbed 5 tiles whose aura gives the team +35 % damage; slow 10-tile burst: keep 7-10"),
    "Stalker": dict(roles=("stealth",), rules=("dash_escape", "pounce", "stalk_open", "blood_hunt"), file="attack_super/alli.md",
                    why="her attack is a 2.67-tile dash (escape too); super = stealth whose first hit takes 25 % of a full target"),
    "FireDude": dict(roles=("zone",), rules=("oil_zone",), file="attack_super/amber.md",
                     why="oil flask lobbed 7.33 tiles: her flame lights it (burn, bushes burn); no damage of its own"),
    "InsectMan": dict(roles=("zone",), rules=("swamp",), file="attack_super/angelo.md",
                      why="poison swamp at his feet (no table range): damages close enemies, his arrows poison and cut heals"),
    "Knight": dict(roles=("summon", "finisher"), rules=("rat_pack",), file="attack_super/ash.md",
                   why="5 homing rats (thrown 5 tiles): they find an enemy behind cover or one kiting him"),
    "Barkeep": dict(rules=("barrel_zone", "wall_lob"), file="attack_super/barley.md",
                    why="bottles lob over walls (7.33 tiles); Last Call carpets a choke or a group (9.33 tiles)"),
    "BeeSniper": dict(roles=("utility",), rules=("snipe_band", "bee_peel"), band=(7.0, 10.0), file="attack_super/bea.md",
                      why="one-ammo 10-tile sniper (keep 7-10); the 7-bee fan slows a diver 3 s, weak damage: no finisher"),
    "ElectroSniper": dict(roles=("utility",), rules=("snipe_band", "mark_target"), band=(7.0, 10.0), file="attack_super/belle.md",
                          why="10-tile sniper (keep 7-10); the super marks a healthy target (+35 % damage taken), not a finisher"),
    "Painter": dict(roles=("heal_team", "escape_dash", "zone"), rules=("dash_heal", "splash_pair"), file="attack_super/berry.md",
                    why="8.33-tile dash heals the mates it passes (1520) and escapes; his lob heals a mate and hurts an enemy at once"),
    "Baseball": dict(roles=("finisher", "zone"), rules=("spitball",), file="attack_super/bibi.md",
                     why="bat brawler; the bubble super bounces off walls and pierces: her ranged chip / finish"),
    "BowDude": dict(roles=("zone", "utility"), rules=("mine_retreat",), file="attack_super/bo.md",
                    why="3 hidden mines (8.67 tiles, 1440 each, knockback): traps for a chaser, not a finisher"),
    "Rock": dict(roles=("engage_dash", "escape_dash", "zone"), rules=("overdrive",), file="attack_super/bolt.md",
                 why="Overdrive (no range: a self buff) = speed + damage cut to run in, or out at low hp, with a burning trail"),
    "CannonGirl": dict(roles=("engage_dash", "finisher"), rules=("snipe_band", "star_dive"), band=(7.0, 9.0), file="attack_super/bonnie.md",
                       why="Clyde pokes at 7-9 tiles; the 7.33-tile jump lands on a low or grouped target (then Bonnie form)"),
    "RocketGirl": dict(rules=("barrel_zone", "snipe_band", "rain_cover"), band=(7.0, 9.0), file="attack_super/brock.md",
                       why="9-tile rockets (keep 7-9); Rocket Rain lobs over walls onto cover or a group (8.33 tiles)"),
    "ShieldTank": dict(roles=("shield", "zone"), rules=("reflect_wall",), file="attack_super/buster.md",
                       why="a 3 s wall in front of him that blocks and reflects straight shots"),
    "RopeDude": dict(roles=("engage_dash", "utility"), rules=("long_stun", "grapple_escape", "hover_charge"), file="attack_super/buzz.md",
                     why="10-tile grapple onto an enemy (stun, longer from farther) or a wall (escape); super charges near enemies"),
    "SnakeOil": dict(rules=("heal_mate", "heal_panic", "barrel_zone", "snipe_band"), band=(7.0, 10.0), file="attack_super/byron.md",
                     why="10-tile darts (keep 7-10); the vial lobs 7.33 tiles: heals mates, hurts enemies in 2.67 tiles"),
    "Whirlwind": dict(rules=("tailspin",), file="attack_super/carl.md",
                      why="Tailspin: 3 s contact spin at double speed (in on a close enemy, or away at low hp)"),
    "Cocooner": dict(roles=("utility",), rules=("cocoon_escape", "cocoon_pick"), file="attack_super/charlie.md",
                     why="the cocoon takes one enemy out of the fight (9 tiles, no damage): a healthy threat, or a chaser at low hp"),
    "Jester": dict(file="attack_super/chester.md",
                   why="a random super each charge (the tables hold the Popper); the type and his bells are not in the observation"),
    "Conductor": dict(roles=("zone",), rules=("lay_post",), file="attack_super/chuck.md",
                      why="the super lobs a rail post (10 tiles); posts persist and his dash runs to them: lay them by cover early"),
    "Crab": dict(roles=("finisher", "zone"), rules=("torrent_band",), file="attack_super/clancy.md",
                 why="the super does 50 % up close, 100 % from 75 % of its 5.67 tiles: fire it from the far band"),
    "Percenter": dict(roles=("engage_dash", "finisher"), rules=("tax_dash",), file="attack_super/colette.md",
                      why="the 11-tile dash goes out and back: finishes on its damage, or hits and returns at low hp"),
    "Gunslinger": dict(rules=("snipe_band", "wall_storm"), band=(6.0, 9.0), file="attack_super/colt.md",
                       why="6-bullet volley lands at 6-9 tiles; Bullet Storm (11 tiles) pierces and breaks the walls it crosses"),
    # attack_super round (#113: notes/super_research/attack_super/<file>, section 4 rule sketches, section 6 planner note);
    # bands: the table's range / damage columns where they say it, else [?] (the research alone)
    "Duelist": dict(roles=("utility",), rules=("realm_pick", "charge_hover"), band=(4.0, 6.0), file="attack_super/cordelius.md",
                    # band: hover 4 [?] .. 6 tiles (DuelistSuperChargeArea r 1800: the proximity charge's reach)
                    why="Shadow Realm super (9 tiles, through walls, no damage): a forced 8 s 1v1; charges near enemies"),
    "Crow": dict(rules=("leap_finish", "super_bail"), file="attack_super/crow.md",
                 why="Swoop leap 8.67 tiles over walls with two dagger rings: dive a low target, or leap away at low hp"),
    "Gladiator": dict(roles=("engage_dash", "zone"), rules=("pit_trap",), file="attack_super/damian.md",
                      why="Mosh Pit: a 6-tile leap onto an enemy, then a 5 s ring that holds it in with him"),
    "BarrelBot": dict(rules=("roll_spend", "shotgun_close", "super_bail"), file="attack_super/darryl.md",
                      why="Barrel Roll 7 tiles refills itself (30 s): roll in freely, roll out at low hp; shells land up close"),
    "Reviver": dict(roles=("utility", "heal_team"), rules=("second_life", "snack_ring", "snack_stay"), file="attack_super/doug.md",
                    why="the hot dog super (no damage) revives its target once; his ring (3.33 tiles) hits enemies and heals mates"),
    "DragonRider": dict(roles=("engage_dash",), rules=("tip_band", "pierce_line", "mount_up"), band=(2.8, 4.0),
                        file="attack_super/draco.md",   # band: the lance's x2 tip (DamagePercent 200 from 700 promille of 4 tiles)
                        why="lance x2 at its tip (2.8-4 tiles), pierces; the dragon mount (10 s flamethrower) near enemies"),
    "Luchador": dict(rules=("wall_leap", "super_bail"), file="attack_super/el_primo.md",
                     why="elbow drop 9 tiles over walls (knockback, breaks cover): engage, or jump away at low hp"),
    "Mummy": dict(roles=("zone", "utility"), rules=("spray_band", "slow_cloud"), band=(3.5, 20 / 3), file="attack_super/emz.md",
                  # band: 3.5 [?] .. her range 6.67 (the spray lingers on far targets)
                  why="lingering spray best at 3.5-6.67 tiles; the super is a slowing cloud around her vs divers"),
    "Flea": dict(roles=("summon", "zone"), rules=("snipe_band", "egg_over_wall"), band=(6.0, 28 / 3), file="attack_super/eve.md",
                 # band: 6 [?] .. her range 9.33 (the egg volley's full damage needs the line to land)
                 why="long-range egg volley (keep 6-9.33 tiles); the lobbed hatchery egg (5 tiles, no damage) over a wall"),
    "KickerDude": dict(rules=("avoid_brawl", "shoe_poke"), band=(3.0, 9.33), file="attack_super/fang.md",
                       # band: 3 [?] .. 9.33 [?] (the shoe a missed kick throws)
                       why="kick up close, the shoe pokes at 3-9 tiles for charge; the chain dash's bounce is not in the sim"),
    "Chronomancer": dict(roles=("zone", "utility"), rules=("warp_trade",), file="attack_super/finx.md",
                         why="the lobbed time warp (no damage) slows enemy shots: between us and a shooter in a ranged trade"),
    "HammerDude": dict(roles=("zone", "finisher"), rules=("hammer_cone", "stun_slam", "wall_slam"), file="attack_super/frank.md",
                       why="1.3 s windup swing: only what cannot leave; the 7-tile stun cone (2 s) breaks walls"),
    "Blower": dict(roles=("utility",), rules=("push_peel", "push_out", "push_stun"), file="attack_super/gale.md",
                   why="the gust (10 tiles) pushes: a diver off me, an enemy into the gas / water, or into a wall (stun)"),
    "HookDude": dict(roles=("utility",), rules=("split_poke", "pull_pick"), band=(17 / 3, 8.0), file="attack_super/gene.md",
                     # band: his range 5.67 (the split) .. 8 [?]
                     why="the blast splits at 5.67 tiles; the magic hand (7.67 tiles, through walls) pulls a pick onto the team"),
    "Daredevil": dict(roles=("engage_dash",), rules=("shot_charge", "spin_chase", "super_bail"), band=(2.0, 4.0),
                      file="attack_super/gigi.md",   # band: 2 [?] .. 4 [?] tiles from a shooter (its shots charge her super)
                      why="blink 7.33 tiles in or out (the return hits); spins up close; enemy shots near her charge the super"),
    "Mender": dict(roles=("utility", "zone"), rules=("tether_band", "fear_diver"), band=(4.0, 22 / 3), file="attack_super/glowy.md",
                   # band: 4 [?] .. his range 7.33 (the tether breaks out of range)
                   why="the glowbeam tether damages / heals in range; the fear cone (5.67 tiles) stops a diver"),
    "DoorMan": dict(roles=("utility",), rules=("door_escape", "door_flank"), file="attack_super/gray.md",
                    why="the door cast moves him up to 6.67 tiles through walls: out at low hp, or a flank on a low target"),
    "AssaultShotgun": dict(rules=("cashback", "regen_wait"), drop=("point_blank",), file="attack_super/griff.md",
                           why="the super's notes do x2 at max range (7-9 tiles) and return: never point-blank; regen when low"),
    "CrossBomber": dict(roles=("finisher", "utility", "zone"), rules=("cross_line", "wall_crack"), file="attack_super/grom.md",
                        why="the bomb's shrapnel runs along the axes (behind walls, rows / columns); the super breaks walls"),
    "SoulCollector": dict(roles=("shield", "utility"), rules=("snipe_band", "spooky_shield"), band=(7.0, 28 / 3),
                          file="attack_super/gus.md",   # band: 7 [?] .. his range 9.33
                          why="long poke at 7-9.33 tiles; the shield super (no damage) over walls on a mate in trouble or himself"),
    "FishTank": dict(roles=("heal_self", "zone", "finisher"), rules=("torpedo_heal",), file="attack_super/hank.md",
                     why="the torpedo super (6 x 1320 around him) heals 50 % of his missing hp: low hp in the middle of enemies"),
    "Driller": dict(roles=("utility",), rules=("quake_close", "quake_pull"), file="attack_super/jacky.md",
                    why="the quake ring (3.33 tiles) hits through walls; the super pulls enemies within ~5 tiles into it"),
    "Alternator": dict(roles=("heal_team", "utility"), rules=("jae_burst",), file="attack_super/jae_yong.md",
                       why="the self-charging super swaps Work / Party: a Party burst heals mates within ~4 tiles"),
    "JetpackGirl": dict(roles=("escape_dash", "engage_dash", "utility"), sreach=12.0,
                        rules=("pierce_line", "bush_scout"), file="attack_super/janet.md",
                        # sreach: the steered flight covers 28 tiles (ChargeSpeed 1400 u/s x ActiveTime 6 s); 12 = the view
                        why="the 6 s steered flight (table range 2.33: the bomb drop) escapes or dives; the wave pierces"),
    # research round notes/super_research/attack_super/ (#113 part 2): the lobbed summons are no finishers (rule 4 fired them)
    "Mechanic": dict(roles=("summon", "zone"), rules=("turret_lane", "chain_focus"), file="attack_super/jessie.md",
                     why="Scrappy is a stationary 9-tile turret thrown 5 tiles: hold a lane; her orb bounces 6.67 tiles"),
    "Voodoo": dict(roles=("summon", "zone"), rules=("pet_drop",), file="attack_super/juju.md",
                   why="Gris-Gris is a lobbed doll that hunts the nearest enemy (as Nita's bear), no damage of its own"),
    "Geisha": dict(roles=("zone", "utility"), rules=("dash_escape", "avoid_brawl", "storm_trap"), file="attack_super/kaze.md",
                   why="Fan Storm is a lobbed 5-tile trap to fight inside, not a finisher; the main attack dashes 2.67 tiles"),
    "Samurai": dict(roles=("finisher", "utility"), rules=("dash_escape", "cross_slash", "lifesteal_trade"), file="attack_super/kenji.md",
                    why="two 1300 slashes over walls, untouchable while it runs, back at his start (no escape); lifesteal trades"),
    "Attacher": dict(roles=("engage_dash", "heal_team"), rules=("kit_latch", "kit_ride", "idle_charge"), file="attack_super/kit.md",
                     why="one 6.67-tile jump: a latch on an enemy, or a heal ride on a mate (his escape); the super fills over time"),
    "Twins": dict(roles=("summon", "zone"), rules=("pet_drop",), file="attack_super/larry_lawrie.md",
                  why="Lawrie is a lobbed shotgun twin that fights near Larry (as Nita's bear)"),
    "Ninja": dict(roles=("stealth", "utility"), trigger=2.5, rules=("stealth_escape", "stealth_dive", "close_burst"),
                  file="attack_super/leon.md",   # trigger: full blade damage within ~2 tiles (skills DamagePercent 100 -> 35)
                  why="6 s invisible (seen within 4 tiles), no damage: dive or escape unseen; blades hit hardest within 2 tiles"),
    "Ambusher": dict(roles=("engage_dash", "finisher"), rules=("avoid_brawl", "seed_dive", "charge_lurk"), file="attack_super/lily.md",
                     why="the seed (9 tiles, aimed) teleports her behind what it hits; an enemy within 6 tiles charges her super"),
    "Duplicator": dict(roles=("summon", "utility"), rules=("ego_flank",), file="attack_super/lola.md",
                       why="Ego is a lobbed copy that shoots where she shoots: put it to the side so both lines cross the enemy"),
    "IceDude": dict(roles=("zone", "utility"), rules=("syrup_zone",), file="attack_super/lou.md",
                    why="a lobbed 3.67-tile pool that freezes who stays (40 damage): on a group or under a melee diver"),
    "Morningstar": dict(rules=("slam_line",), file="attack_super/lumi.md",
                        why="three slams in a line 5-7.33 tiles ahead over walls, the last one roots (finisher + zone)"),
    "Maisie": dict(roles=("zone", "finisher"), rules=("shockwave", "snipe_band"), band=(6.0, 26 / 3), file="attack_super/maisie.md",
                   why="self-centred 3.33-tile shockwave pushes divers off and refunds itself; the rocket is slow up close"),
    "Beamer": dict(roles=("finisher", "zone"), rules=("super_finish", "beam_line"), file="attack_super/mandy.md",
                   why="Sugar Ray: a 40-tile beam through walls (2500): finish anything below 5000 hp, or two in a line"),
    "Speedy": dict(rules=("speed_call", "snipe_band"), band=(6.0, 8.0), file="attack_super/max.md",
                   why="team speed for 4 s, no damage: into or out of a fight with mates close; pokes from 6-8 tiles"),
    "Meeple": dict(roles=("utility", "zone"), rules=("pierce_zone",), file="attack_super/meeple.md",
                   why="a lobbed 3.33-tile zone where her team's shots pass walls (measured: 2520 through a wall), no damage"),
    "MechaDude": dict(roles=("summon", "zone"), ambush=False, lurk=True, rules=("mecha_drop", "snipe_band"), band=(7.0, 9.0),
                      file="attack_super/meg.md",
                      why="small Meg (9 tiles, fragile) calls the Mecha onto herself: its landing blasts within ~3 tiles"),
    "AxeJuggler": dict(roles=("engage_dash", "escape_dash"), rules=("chorus_dive",), file="attack_super/melodie.md",
                       why="three no-damage dashes that carry her note ring through enemies; a spare dash gets her out"),
    "Dancer": dict(roles=("utility",), rules=("knockup_peel",), file="attack_super/mina.md",
                   why="the super knocks up (no move, attack or super): an interrupt for a diver, not a finisher"),
    "Digger": dict(roles=("engage_dash", "escape_dash"), rules=("dive_group",), burst=8 / 3, file="attack_super/moe.md",
                   why="an invulnerable 7.33-tile dive with a 2.67-tile blast at the end: onto a group, or away"),
    "SpawnerDude": dict(roles=("summon", "zone"), rules=("turret_lane", "bounce_wall"), file="attack_super/mr_p.md",
                        why="the porter base (lobbed 5 tiles) keeps sending porters; his suitcase hops over cover"),
    "Redirecter": dict(roles=("summon", "zone"), rules=("snake_flush",), file="attack_super/najia.md",
                       why="three lobbed jars of short-lived snakes that hunt and poison: flush a wall or a pair"),
    "Controller": dict(roles=("finisher", "utility"), sreach=12.0, rules=("peep_strike",), file="attack_super/nani.md",
                       # sreach: Peep is steered (#113 nani_super), ~15 tiles [?]; capped at the 12-tile view
                       why="Peep (1800) is a steered drone: a remote finish while no enemy is near her (she stands still)"),
    "Shaman": dict(roles=("summon", "zone"), rules=("pet_drop", "pet_focus"), file="attack_super/nita.md",
                   why="the bear (lobbed, no damage on landing) hunts the nearest enemy; fight next to it"),
    "KatanaKid": dict(roles=("engage_dash", "escape_dash"), rules=("avoid_brawl", "dive_group"), burst=7 / 3, file="attack_super/nori.md",
                      why="a 6.67-tile dive, hidden and untouchable ~1.35 s, then a 2.33-tile burst: onto a group, or a dodge"),
    "Skater": dict(roles=("engage_dash", "utility"), rules=("hypnotize",), file="attack_super/ollie.md",
                   why="a 5.67-tile dash that makes enemies within 3.33 tiles walk to him 2.5 s; he cannot shoot 1.5 s after"),
    # #113 part 2 (planner side), batch pl4: notes/super_research/attack_super/<file>; the plays left out are in each
    # rule's planner doc line or the PR body (a state the observation lacks: Heat, shadows, Busters, marks, turrets)
    "Silencer": dict(roles=("utility", "finisher"), rules=("silence_grab",), file="attack_super/otis.md",
                     why="Silent Seabed (9 tiles, 680 at power 11) silences one target for 3 s: a 2v1 opener or a diver's disarm"),
    "MinigunDude": dict(roles=("heal_team", "summon"), rules=("turret_cover", "heal_mate", "heal_panic"), file="attack_super/pam.md",
                        why="healing turret (5-tile throw, 3.33-tile heal circle), placed behind cover after the first trade; no damage"),
    "Cooker": dict(roles=("finisher", "utility"), rules=("steam_blast",), file="attack_super/pearl.md",
                   why="steam blast around herself (3.33 tiles, 1550, breaks walls, knocks back); Heat is not in the observation"),
    "ArtilleryDude": dict(roles=("summon", "zone"), rules=("coin_splash", "cannon_cover"), file="attack_super/penny.md",
                          why="coins split behind the first hit; the cannon (thrown 5 tiles) lobs over walls: drop it behind cover"),
    "Bulletstorm": dict(roles=("zone", "finisher"), rules=("mark_barrage",), file="attack_super/pierce.md",
                        why="marks a 3-tile area 8.33 tiles out, then homing shots through cover: a group or a hidden enemy"),
    "Splitter": dict(roles=("zone", "utility"), rules=("plant_legs",), file="attack_super/r_t.md",
                     why="splits: the legs hold a ring at a choke; split / mark / rejoin state is not in the observation"),
    "TrickshotDude": dict(roles=("finisher", "zone"), rules=("super_line",), file="attack_super/rico.md",
                          why="12 piercing bouncing bullets over 13.33 tiles: two enemies on a line; bank shots aim at walls (policy)"),
    "Rosa": dict(roles=("shield",), trigger=3.5, rules=("shield_engage", "pierce_line"), file="attack_super/rosa.md",
                 why="Strong Stuff: -70 % damage for 4 s, fired while closing in; piercing punches 3.67 tiles; bush ambush at 3.5"),
    "Ruffs": dict(roles=("finisher", "utility"), rules=("supply_drop",), file="attack_super/ruffs.md",
                  why="the supply drop (7.67 tiles) is mostly the power-up: drop it by a mate (or me) out of contact"),
    "WeaponThrower": dict(roles=("finisher", "utility"), rules=("super_line", "super_finish"), file="attack_super/sam.md",
                          why="Busters thrown 8.67 tiles, piercing, 1400 (2800 at power 11): a line of two or a kill; Busters state unseen"),
    "Ghost": dict(roles=("engage_dash", "stealth"), rules=("ghost_escape", "ghost_flank", "wall_hug"), file="attack_super/shade.md",
                  why="super walks through walls: flank a target behind one, or leave through one at low hp; hugs hit through walls"),
    "Shadowdemon": dict(roles=("summon", "zone"), rules=("shadow_steal",), file="attack_super/sirius.md",
                        why="shadows come from hits on the strongest enemy; the super is useless with 0 stored (not observed): no finisher"),
    "Cactus": dict(roles=("zone", "finisher"), rules=("split_hit", "stick_zone"), file="attack_super/spike.md",
                   why="needles burst 4.33 tiles from the hit: catch a second enemy; the slow field (2.67 tiles) stops a chaser"),
    "Wally": dict(roles=("zone", "utility"), rules=("hedge_block", "hedge_trap"), file="attack_super/sprout.md",
                  why="the hedge wall (7.67 tiles) walls off a chaser or boxes an enemy against walls; not a finisher"),
    "StickyBomb": dict(roles=("zone", "finisher"), rules=("blob_cluster", "sticky_cover"), drop=("barrel_zone",), file="attack_super/squeak.md",
                       why="6 delayed blombs around a point over walls: a group or a cornered enemy; blobs blast through cover"),
    "MagicalGirl": dict(roles=("engage_dash", "heal_self"), rules=("nova_transform", "pierce_line"), file="attack_super/starr_nova.md",
                        why="dash 4.33 tiles into a 7 s sword form (1100 a hit, 30 % lifesteal); two piercing shots 5.67 tiles"),
    "Roller": dict(roles=("engage_dash", "escape_dash", "utility"), rules=("stu_burn", "stu_hop"), file="attack_super/stu.md",
                   why="one hit charges the 2.33-tile dash: shot, hop, shot; the fire trail burns a fleeing enemy"),
    "PowerLeveler": dict(roles=("engage_dash", "escape_dash", "utility"), rules=("split_hit", "stage_up"), file="attack_super/surge.md",
                         why="hits split behind the target; each super climbs the stage ladder (speed, range, splits): super when safe"),
    "BlackHole": dict(roles=("zone", "finisher", "utility"), rules=("gravity_pull", "pierce_line"), file="attack_super/tara.md",
                      why="the black hole pulls everything within 4 tiles, then blasts: a group, an enemy by my mate or the gas"),
    "ClusterBombDude": dict(roles=("finisher", "zone", "summon"), rules=("head_hunt",), file="attack_super/tick.md",
                            why="the homing head hunts the nearest enemy (6 tiles), over walls: a weak or walled-off target"),
    "Domain": dict(roles=("engage_dash", "zone"), rules=("ring_band",), file="attack_super/trunk.md",
                   why="the spin does full damage only 2.67-3.33 tiles out (InnerRadius 800): hold that ring; 7-tile charge engages"),
    "FutureGirl": dict(roles=("shield", "summon"), rules=(), file="attack_super/wendy.md",
                       held="the dome's damage redirect, her hit shields and spawn shield are missing in the sim (wendy.md section 4)",
                       why="the shield generator is a decoy summon in the sim until the redirect is built: no finisher"),
    "Puppeteer": dict(roles=("utility",), rules=("hex_tank", "lantern_lob"), file="attack_super/willow.md",
                      why="Hex takes a high-hp enemy for 4 s (8.33 tiles, no damage) into its team; the lantern lobs over walls"),
    "Fury": dict(roles=("zone", "finisher"), rules=("storm_lane", "lead_strike"), file="attack_super/ziggy.md",
                 why="the storm crawls 13.33 tiles over a lane of enemies; the strike lands over walls on a covered enemy"),
}
STATUS = {   # checklist columns that are not computed: checked (numbers vs game tables), scene (planner self-check), trained
    "Sniper": dict(checked=True, scene=True, trained="r51, r52"),
    "ShotgunGirl": dict(checked=True, scene=True),
    "BullDude": dict(checked=True, scene=True),
    "Enrager": dict(checked=True, scene=True),
    "DeadMariachi": dict(checked=True, scene=True),
    "Sandstorm": dict(checked=True, scene=False),
    "TntDude": dict(checked=True, scene=True),
    "Undertaker": dict(checked=True, scene=True),
    "Leaper": dict(checked=True, scene=True),
    "Arcade": dict(checked=True, scene=True),
    "Stalker": dict(checked=True, scene=True),
    "FireDude": dict(checked=True, scene=True),
    "InsectMan": dict(checked=True, scene=True),
    "Knight": dict(checked=True, scene=True),
    "Barkeep": dict(checked=True, scene=True),
    "BeeSniper": dict(checked=True, scene=True),
    "ElectroSniper": dict(checked=True, scene=True),
    "Painter": dict(checked=True, scene=True),
    "Baseball": dict(checked=True, scene=True),
    "BowDude": dict(checked=True, scene=True),
    "Rock": dict(checked=True, scene=True),
    "CannonGirl": dict(checked=True, scene=True),
    "RocketGirl": dict(checked=True, scene=True),
    "ShieldTank": dict(checked=True, scene=True),
    "RopeDude": dict(checked=True, scene=True),
    "SnakeOil": dict(checked=True, scene=True),
    "Whirlwind": dict(checked=True, scene=True),
    "Cocooner": dict(checked=True, scene=True),
    "Jester": dict(checked=False, scene=False),
    "Conductor": dict(checked=True, scene=True),
    "Crab": dict(checked=True, scene=True),
    "Percenter": dict(checked=True, scene=True),
    "Gunslinger": dict(checked=True, scene=True),
    **{n: dict(checked=True, scene=True) for n in ("Mechanic", "Voodoo", "Geisha", "Samurai", "Attacher", "Twins", "Ninja", "Ambusher",
       "Duplicator", "IceDude", "Morningstar", "Maisie", "Beamer", "Speedy", "Meeple", "MechaDude", "AxeJuggler", "Dancer", "Digger",
       "SpawnerDude", "Redirecter", "Controller", "Shaman", "KatanaKid", "Skater")},
    **{n: dict(checked=True, scene=True) for n in ("Silencer", "MinigunDude", "Cooker", "ArtilleryDude", "Bulletstorm", "TrickshotDude",
                                                    "Rosa", "Ruffs", "WeaponThrower", "Ghost", "Shadowdemon", "Cactus", "Wally", "StickyBomb",
                                                    "MagicalGirl", "Roller", "PowerLeveler", "BlackHole", "ClusterBombDude", "Domain",
                                                    "Puppeteer", "Fury")},
    "Splitter": dict(checked=False, scene=True),   # plant_legs' numbers are the research's [?] (no table radius for the ring)
    "FutureGirl": dict(checked=False, scene=False),   # held: no rule to scene
}
STATUS.update({n: dict(checked=True, scene=True) for n in (   # attack_super round: numbers in _check, a scene each in planner._check
    "Duelist", "Crow", "Gladiator", "BarrelBot", "Reviver", "DragonRider", "Luchador", "Mummy", "Flea", "KickerDude", "Chronomancer",
    "HammerDude", "Blower", "HookDude", "Daredevil", "Mender", "DoorMan", "AssaultShotgun", "CrossBomber", "SoulCollector", "FishTank",
    "Driller", "Alternator", "JetpackGirl")})


@functools.lru_cache(None)
def _rows():
    """characters / skills by name (with live_numbers' switch on: its live cells; obs_v5's identity keeps the build's)"""
    from nbpc import diversity as D
    return D.table("characters.csv"), {r["Name"]: r for r in D._rows("skills.csv")}


def facts(name):
    """game-table facts of a brawler: cls, display name, super BehaviorType, range / super range (tiles), melee"""
    ch, sk = _rows(); c = ch[name][1]
    w, u = sk.get(c.get("WeaponSkill"), {}), sk.get(c.get("UltimateSkill"), {})
    from realgame import obs_v5 as O
    st = O.brawler_stats(name); up = O.skill_projectile(u)   # a `;` list: its first row (Lumi's super)
    num = lambda r, k: float(r.get(k) or 0)
    return dict(cls=c.get("ClassArchetype") or "damage_dealer", display=(c.get("ItemName") or name).replace("_", " ").title(),
                beh=u.get("BehaviorType") or "", range=float(w.get("CastingRange") or 0) / 3.0,
                srange=float(u.get("CastingRange") or 0) / 3.0, melee=bool(st[7] > 0.5),
                adash=float(w.get("CastingRange") or 0) / 3.0 if w.get("BehaviorType") == "Charge" else 0.0,   # attack dash, tiles
                sdmg=float(u.get("Damage") or 0),
                admg=float(w.get("Damage") or 0) if w.get("BehaviorType") == "Charge" else 0.0,
                sbul=int(num(u, "NumBulletsInOneAttack")), sspread=num(u, "Spread"),        # the super's bullets, spread
                slob=up.get("Indirect") == "true", sheal=num(up, "HealOwnPercent") > 0,     # lobbed; heals (Poco's wave)
                sjump=bool(u.get("ChargeType")), sspawn=bool(u.get("SpawnedItem")),        # a jump attack; drops an item
                sfin=audit_damage().get(name, 0.0), **_tree_facts(c.get("UltimateSkill"), u))   # super_audit's whole damage


def _tree_facts(sk_name, u):
    """facts from the super's effect rows (super_audit.effect_tree: its projectiles, their areas and chains, items, summons):
    sone (a projectile with DamageOnlyWithOneProj: its bullets hit a target once), spull (an area or projectile with a
    negative PushbackStrength), sdrop (an item one can pick up), ssum (a summon), shealx ("summon": a summon whose own area
    heals, Pam's turret; "area": a heal area of the super itself, Byron's vial; else "")"""
    from checks import super_audit as A
    T = A._hd_rows(); tr = A.effect_tree(sk_name or "", u)
    num = lambda r, k: A._num(r, k)
    sa = {c.get("AreaEffect") for _, c in tr["summon"] if c.get("AreaEffect")}
    heal = [n for n, lg in tr["area"] if lg.get("Type") in A.HEAL_TYPES]   # area_effects_logic Types that heal
    return dict(sone=any(lg.get("DamageOnlyWithOneProj") == "true" for _, _, lg in tr["proj"]),
                spull=any(num(lg, "PushbackStrength") < 0 for lg in [x[2] for x in tr["proj"]] + [x[1] for x in tr["area"]]),
                sdrop=any(r.get("CanBePickedUp") == "true" for _, r in tr["item"]), ssum=bool(tr["summon"]),
                shealx="summon" if any(n in sa for n in heal) else "area" if heal else "")


@functools.lru_cache(None)
def audit_damage(path=None):
    """{brawler: whole-super damage on one target (power 11, HP units)} from a super_audit.json (python -m checks.super_audit; per
    brawler its best attempt's measured damage = the target's hp lost or the shooter's damage_dealt over the watch, skipped
    when a foreign summon was near or the super did not fire; the target stood 0.35-0.6 x its range off, DIST_F); path None =
    $ROLES_SUPER_AUDIT, unset or missing = {} (no super_finish from the tables). A kill caps it at the target's hp: a lower
    bound, so the finishes it calls hold"""
    path = path or os.environ.get(AUDIT_ENV, "")
    if not path or not os.path.exists(path): return {}
    import json
    out = {}
    for r in json.load(open(path)).get("brawlers", []):
        at = r.get("attempts") or []
        m = next((a["m"] for a in at if a.get("class") == r.get("class")), at[0]["m"] if at else {})
        if m.get("consumed") and not m.get("foreign_near") and m.get("damage", 0) > 0: out[r["name"]] = float(m["damage"])
    return out


RELOAD_DEF = 1.5          # s: an ammo bar's reload when skills.csv has no RechargeTime (about the table's median)
GAP_MIN = 0.25            # s: shortest time between two attacks with ammo (a dash attack with Cooldown 0: Mortis)


@functools.lru_cache(None)
def weapon(name):
    """the main attack of a brawler for the planner's ambush duel check (#92), from skills.csv / projectiles_logic.csv at
    power 1 (the planner scales by its POWER): dmg = Damage x bullets x volleys per attack, where bullets =
    NumBulletsInOneAttack (1 when the projectile has DamageOnlyWithOneProj: Poco's wave hits a target once) and volleys = 1 +
    (ActiveTime - 150) / MsBetweenAttacks (Colt 6, Edgar 2, Pam 9: the burst of one attack); at close range every bullet
    hits. range (tiles), reload (s per ammo bar: RechargeTime), gap (s between two attacks with ammo: Cooldown +
    ActiveTime, >= GAP_MIN), ammo (bars: MaxCharge), pct = (start %, end %, start, end promille of the range) when the
    damage changes with distance (Piper: 20 % up close to 100 % at 85 % of her range), else None"""
    ch, sk = _rows(); w = sk.get(ch[name][1].get("WeaponSkill"), {})
    from realgame import obs_v5 as O
    p = O.skill_projectile(w)
    num = lambda r, k: float(r.get(k) or 0)
    ms, at = num(w, "MsBetweenAttacks"), num(w, "ActiveTime")
    vol = 1 + (int(round(max(at - 150.0, 0.0) / ms)) if ms > 0 else 0)    # 150 ms = one volley's ActiveTime
    bul = 1 if p.get("DamageOnlyWithOneProj") == "true" else max(int(num(w, "NumBulletsInOneAttack")), 1)
    pct = tuple(num(p, k) for k in ("DamagePercentStart", "DamagePercentEnd", "DamageChangeStartPromille", "DamageChangeEndPromille"))
    return dict(dmg=num(w, "Damage") * bul * vol, range=num(w, "CastingRange") / 3.0, reload=num(w, "RechargeTime") / 1000.0 or RELOAD_DEF,
                gap=max((num(w, "Cooldown") + at) / 1000.0, GAP_MIN), ammo=max(int(num(w, "MaxCharge")), 1),
                pct=pct if pct[0] or pct[1] else None)


def attack_at(wp, d):
    """damage of one attack of weapon(name) wp at d tiles (power 1); beyond its range at its range (it closes in)"""
    if wp["pct"] is None or wp["range"] <= 0: return wp["dmg"]
    p0, p1, m0, m1 = wp["pct"]; f = 1000.0 * min(d, wp["range"]) / wp["range"]
    return wp["dmg"] * (p0 + (p1 - p0) * float(np.clip((f - m0) / max(m1 - m0, 1.0), 0.0, 1.0))) / 100.0


def default(f):
    """the class default profile of facts f (module doc), with the brawler rules the game tables show (MECHANIC)"""
    cls, beh = f["cls"], f["beh"]
    roles = ("finisher",) if beh == "Attack" else (("escape_dash",) if cls in SQUISHY else ("engage_dash",)) if beh == "Charge" else ("utility",)
    ambush = cls in ("tank", "assassin") or (cls == "damage_dealer" and f["range"] <= SHORT)
    reach = f["range"] <= 2.5                     # a punch / swing (Edgar 2 tiles): its reach + 1 tile
    trigger = (f["range"] + 1.0 if reach else float(np.clip(0.5 * f["range"], 2.5, 3.5))) if ambush else 0.0
    rules = tuple(r for r, test in MECHANIC if test(f))
    if "heal_mate" in rules:   # an Attack super that heals is no finisher unless it also hurts (Byron's vial); heal_self:
        # the super heals me as it lands (Poco's wave); the area heals reach me only where I stand in them (heal_panic)
        roles = (("finisher",) if f.get("shealx") and f["sdmg"] > 0 else ()) + (("heal_team", "heal_self") if f.get("sheal") else ("heal_team",))
    if "barrel_zone" in rules: roles = tuple(dict.fromkeys(("finisher", "zone") + roles))
    return dict(cls=cls, roles=roles, ambush=ambush, trigger=trigger, lurk=not ambush, rules=rules, band=None, lane=False,
                sreach=0.0, src="class default")


def kind(f):
    """the super's mechanic from facts f, for the checklist (README "Mechanics without a rule yet"): shotgun, heal (heal
    area / heal summon: through an area or a summon), lobbed (damage), lobbed jump, lobbed no dmg (summons / turrets / placed areas), attack, attack no dmg (pulls, stuns,
    summons: the damage is not in skills.csv), dash (Charge), else the BehaviorType (Shield, Invisibility, AreaBuff, ...)"""
    beh = f["beh"]
    if beh == "Charge": return "dash"
    if beh != "Attack": return beh or "-"
    if f.get("sheal"): return "heal"
    if f.get("shealx"): return "heal " + f["shealx"]       # heal area (Byron's vial), heal summon (Pam's turret)
    if dict(MECHANIC)["point_blank"](f): return "shotgun"
    if f.get("slob"): return "lobbed jump" if f.get("sjump") else "lobbed" if f.get("sdmg") else "lobbed no dmg"
    return "attack" if f.get("sdmg") else "attack no dmg"


@functools.lru_cache(None)
def profile(name):
    """the planner profile of a brawler (module doc): the class default with the research overrides on top"""
    f = facts(name); p = default(f); o = BRAWLERS.get(name)
    if o:
        p.update({k: v for k, v in o.items() if k in ("roles", "ambush", "trigger", "lurk", "band", "lane", "sreach", "burst")})
        p["rules"] = tuple(r for r in dict.fromkeys(p["rules"] + tuple(o.get("rules", ()))) if r not in o.get("drop", ()))   # table + research
        if not p["ambush"]: p["trigger"] = 0.0
        p["src"] = NOTE + o["file"]
    # point_blank's full-damage distance: the ambush trigger, else half the super range (a shotgun's full-damage part)
    p["pb"] = float(o["pb"]) if o and "pb" in o else p["trigger"] if p["ambush"] else float(np.clip(0.5 * f["srange"], 2.5, 3.5))
    p["roles"] = tuple(p["roles"]); p["adash"], p["sdmg"], p["admg"], p["sfin"] = f["adash"], f["sdmg"], f["admg"], f["sfin"]
    # heal rules: the super's word in the reason, and a turret's longer achieved window (intent.HEAL_SLOW_S)
    p["hword"] = "Encore" if f["sheal"] else {"summon": "turret", "area": "splash"}.get(f["shealx"], "")
    p["hslow"] = f["shealx"] == "summon" and not f["sheal"]
    return p


def use_audit(path):
    """read the whole-super damage from this super_audit.json from now on (None / "": none), as $ROLES_SUPER_AUDIT does"""
    os.environ[AUDIT_ENV] = path or ""; audit_damage.cache_clear(); profile.cache_clear()


def unconfirmed(name):
    """the profile's rules that only the game tables switched on (MECHANIC) and the brawler's research note does not back:
    a default until its research round keeps the rule (adds it to BRAWLERS rules) or replaces it (README "Rule principle")"""
    ok = set(BRAWLERS.get(name, {}).get("rules", ()))
    return tuple(r for r in profile(name)["rules"] if r not in ok)


def checklist(names):
    """the markdown status table of the brawlers `names` (module doc)"""
    yes = lambda b: "x" if b else " "
    out = ["# Brawler research checklist (#91 / #92)", "",
           "Generated by `python -m realgame.roles --checklist` from roles.py (BRAWLERS, STATUS) and the game tables: edit those, not",
           "this file. Workflow: notes/super_research/WORKFLOW.md. Class default = the profile the planner uses until the",
           "brawler is researched (roles.py module doc).", ""]
    done = [n for n in names if n in BRAWLERS]
    unc = [n for n in names if unconfirmed(n)]
    out += ["Researched %d / %d playable brawlers; %d have unconfirmed table-only rules (marked `?` in the own rules column:"
            % (len(done), len(names), len(unc)),
            "switched on by `roles.MECHANIC`, not backed by research yet). Per class:", ""]
    out += ["| class | brawlers | researched |", "|---|---|---|"]
    for c in CLASSES:
        ns = [n for n in names if facts(n)["cls"] == c]
        out.append("| %s | %d | %s |" % (c, len(ns), ", ".join(facts(n)["display"] for n in ns if n in BRAWLERS) or "-"))
    # per super mechanic: the shared role rules it gets (from roles) and the own rules its brawlers have
    kinds = {}
    for n in names: kinds.setdefault(kind(facts(n)), []).append(n)
    out += ["", "Per super mechanic (kind column; the gaps: README \"Mechanics without a rule yet\"):", "",
            "| super kind | brawlers | shared role rules | own rules (brawlers with any: confirmed / unconfirmed) |", "|---|---|---|---|"]
    for k, ns in sorted(kinds.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        rs = set().union(*(profile(n)["roles"] for n in ns))
        shared = ", ".join(r for r, on in (("super_engage", "engage_dash" in rs), ("super_escape", "escape_dash" in rs),
                                            ("super (rule 4)", "finisher" in rs)) if on) or "none"
        own = sorted(set().union(*(profile(n)["rules"] for n in ns)))
        conf = sum(bool(profile(n)["rules"]) and not unconfirmed(n) for n in ns); un = sum(bool(unconfirmed(n)) for n in ns)
        out.append("| %s | %d | %s | %s |" % (k, len(ns), shared, ("%s (%d / %d)" % (", ".join(own), conf, un)) if own else "none yet"))
    out += ["", "| brawler | codename | class | super | super kind | roles | ambush / lurk | own rules | researched | checked | scene | trained |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in CLASSES:
        for n in sorted((n for n in names if facts(n)["cls"] == c), key=lambda n: (n not in BRAWLERS, facts(n)["display"])):
            f, p, st = facts(n), profile(n), STATUS.get(n, {})
            bush = ("ambush %.1f" % p["trigger"]) if p["ambush"] else "lurk" if p["lurk"] else "-"
            rl = ", ".join(r + ("?" if r in unconfirmed(n) else "") for r in p["rules"]) or "-"
            res = "[%s](%s)" % (BRAWLERS[n]["file"], BRAWLERS[n]["file"]) if n in BRAWLERS else "[ ] class default"
            out.append("| %s | %s | %s | %s %.1f | %s | %s | %s | %s | %s | [%s] | [%s] | %s |" % (
                f["display"], n, c, f["beh"] or "-", f["srange"], kind(f), ", ".join(p["roles"]), bush, rl, res, yes(st.get("checked")),
                yes(st.get("scene")), st.get("trained", "")))
    return "\n".join(out) + "\n"


def _check():
    from realgame import env_v5 as E
    names = E.heroes()
    assert set(BRAWLERS) <= set(names) and set(STATUS) <= set(BRAWLERS), set(BRAWLERS) - set(names)
    for n in names:
        p = profile(n); assert p["cls"] in CLASSES and p["roles"] and set(p["roles"]) <= set(ROLES), (n, p)
        assert not (p["ambush"] and p["lurk"]) and (p["trigger"] > 0) == p["ambush"], (n, p)
    # the research numbers the rules lean on match the game tables (notes/super_research, "checked")
    f = {n: facts(n) for n in BRAWLERS}
    assert [f[n]["cls"] for n in ("Sniper", "ShotgunGirl", "BullDude", "Enrager", "DeadMariachi", "Sandstorm", "TntDude")] == [
        "marksman", "damage_dealer", "tank", "assassin", "support", "controller", "artillery"]   # one per class
    assert np.isclose(f["Sniper"]["range"], 10) and np.isclose(f["Sniper"]["srange"], 26 / 3) and f["Sniper"]["beh"] == "Charge"
    assert np.isclose(f["BullDude"]["srange"], 11) and np.isclose(f["Enrager"]["srange"], 20 / 3) and f["Enrager"]["range"] == 2.0
    assert f["DeadMariachi"]["beh"] == f["Sandstorm"]["beh"] == "Attack"   # BehaviorType alone would call these finishers
    assert "finisher" not in profile("DeadMariachi")["roles"] and "finisher" not in profile("Sandstorm")["roles"]
    # class defaults: Charge on a squishy class = escape, on a diver = engage; Attack = finisher
    assert default(dict(cls="marksman", beh="Charge", range=10, srange=8, melee=False))["roles"] == ("escape_dash",)
    assert default(dict(cls="assassin", beh="Charge", range=2, srange=7, melee=False)) == dict(
        cls="assassin", roles=("engage_dash",), ambush=True, trigger=3.0, lurk=False, rules=("avoid_brawl",), band=None, lane=False,
        sreach=0.0, src="class default")
    # rules from the game tables (MECHANIC): who gets each one (a new brawler or a table change shows up here)
    has = lambda r: sorted(n for n in names if r in default(facts(n))["rules"])
    assert has("point_blank") == ["AssaultShotgun", "ShotgunGirl"], has("point_blank")
    assert has("barrel_zone") == ["Barkeep", "CrossBomber", "Jester", "Morningstar", "RocketGirl", "SnakeOil", "StickyBomb", "TntDude"], \
        has("barrel_zone")   # Lumi: her super's `;` list is lobbed (obs v5.13)
    # the "to review" cases (README Round 4), out by their table rows: Frank's / Mender's 4 projectiles hit a target once
    # (DamageOnlyWithOneProj; Frank's stun StunLengthMS 2000), Tara's super pulls (BlackHoleUltiSuck PushbackStrength
    # -150), Ruffs's drops a power-up (RuffsSupplyExplosion SpawnItem RuffsBuff, CanBePickedUp)
    fr, ta, ru = facts("HammerDude"), facts("BlackHole"), facts("Ruffs")
    assert fr["sone"] and fr["sbul"] == 4 and fr["sdmg"] == 1240 and facts("Mender")["sone"] and not facts("ShotgunGirl")["sone"]
    assert ta["spull"] and not ta["sdrop"] and ru["sdrop"] and not ru["spull"] and not ru["sspawn"] and ta["slob"] and ru["slob"]
    assert not any(facts(n)["spull"] or facts(n)["sdrop"] for n in has("barrel_zone"))
    # heal supers (MECHANIC heal_mate / heal_panic): Poco's projectile, and the heals its areas / summons bring
    # (super_audit.effect_tree): Pam's turret (HealingStation AreaEffect HealingStationHeal, Hot), Byron's vial
    # (SnakeOilUltiExplosion, HealAndDamage). Not Berry (a Charge: he heals by dashing through), Jae (an AreaBuff aura)
    assert has("heal_mate") == has("heal_panic") == ["DeadMariachi", "MinigunDude", "SnakeOil"], has("heal_mate")
    assert [facts(n)["shealx"] for n in ("MinigunDude", "SnakeOil", "DeadMariachi")] == ["summon", "area", ""]
    assert facts("Painter")["shealx"] == "area" and facts("Painter")["beh"] == "Charge" and "heal_mate" not in profile("Painter")["rules"]
    assert sorted(n for n in names if facts(n)["shealx"]) == ["MinigunDude", "Painter", "SnakeOil"]
    assert default(facts("MinigunDude"))["roles"] == ("heal_team",)              # no longer a finisher (rule 4 fired the turret)
    assert default(facts("SnakeOil"))["roles"] == ("finisher", "zone", "heal_team") and "heal_team" in default(facts("DeadMariachi"))["roles"]
    assert profile("MinigunDude")["hslow"] and profile("MinigunDude")["hword"] == "turret" and profile("SnakeOil")["hword"] == "splash"
    assert profile("DeadMariachi")["hword"] == "Encore" and not profile("DeadMariachi")["hslow"] and not profile("SnakeOil")["hslow"]
    assert kind(facts("MinigunDude")) == "heal summon" and kind(facts("SnakeOil")) == "heal area"
    # super_finish from a super_audit json (audit_damage): none without one; with one, attack supers of >= SFIN_MIN
    # measured damage, not a summon's (Jessie's turret), not a heal-only super, not a missed / contaminated attempt
    assert has("super_finish") == [] and all(profile(n)["sfin"] == 0 for n in names), has("super_finish")
    import json, tempfile
    att = lambda dmg, cls="works", **m: dict(name=None, **{"class": cls}, attempts=[{"class": cls, "m": dict(consumed=cls != "not_fired", damage=dmg, **m)}])
    rows = dict(Undertaker=att(1800), BlackHole=att(1700), HammerDude=att(2480), MinigunDude=att(0, "unverified"), Gunslinger=att(5000),
                Ruffs=att(2000, foreign_near=True), TntDude=att(4400, "not_fired"), Mechanic=att(2500), DeadMariachi=att(4200, "partial"),
                ShotgunGirl=att(7400, target_dead=True))
    rows["Gunslinger"]["attempts"].insert(0, {"class": "partial", "m": dict(consumed=True, damage=100)})
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump({"meta": {}, "brawlers": [dict(r, name=n) for n, r in rows.items()]}, fh); tmp = fh.name
    try:
        assert audit_damage(tmp) == dict(Undertaker=1800, BlackHole=1700, HammerDude=2480, Gunslinger=5000, Mechanic=2500, DeadMariachi=4200,
                                         ShotgunGirl=7400)
        use_audit(tmp)
        assert has("super_finish") == ["Gunslinger", "HammerDude", "ShotgunGirl", "Undertaker"], has("super_finish")   # 1700 < SFIN_MIN
        assert profile("HammerDude")["sfin"] == 2480 and "super_finish" in unconfirmed("HammerDude") and unconfirmed("Undertaker") == ()
        assert facts("Mechanic")["ssum"] and "super_finish" not in profile("Mechanic")["rules"]   # Jessie's turret
    finally:
        use_audit(None); os.unlink(tmp)
    assert has("super_finish") == [] and profile("Undertaker")["sfin"] == 0
    assert has("charge_cover") == ["BarrelBot", "BullDude", "Domain", "Gladiator", "Luchador", "Skater"], has("charge_cover")
    assert len(has("avoid_brawl")) == 13 and {"Enrager", "Undertaker", "KickerDude"} <= set(has("avoid_brawl")), has("avoid_brawl")
    assert "BeeSniper" not in has("point_blank") and "Cactus" not in has("barrel_zone")   # 7 x 100 bees; Spike's 400 field
    assert profile("ShotgunGirl")["pb"] == 3.0 and profile("AssaultShotgun")["pb"] == 3.5 and profile("HammerDude")["pb"] == 3.0
    dashers = sorted(n for n in names if facts(n)["adash"] > 0)        # attack dashes in the tables -> dash_escape
    assert dashers == ["Geisha", "Leaper", "Samurai", "Stalker", "Undertaker"] and all("dash_escape" in profile(n)["rules"] for n in dashers), dashers
    # Mortis / Mico (mortis.md, mico.md): the dash is the main attack; Mico's super has no table range (steered flight)
    _, sk = _rows(); ch = _rows()[0]; skl = lambda n, s: sk[ch[n][1][s]]
    from realgame import obs_v5 as O
    A_pct = lambda n: tuple(O.skill_projectile(skl(n, "UltimateSkill")).get(k) for k in ("DamagePercentStart", "DamagePercentEnd"))
    assert np.isclose(f["Undertaker"]["adash"], 8 / 3) and f["Undertaker"]["beh"] == "Attack" and np.isclose(f["Undertaker"]["srange"], 10)
    assert skl("Undertaker", "UltimateSkill")["Damage"] == "900" and ch["Undertaker"][1]["Hitpoints"] == "4000"
    assert np.isclose(f["Leaper"]["adash"], 4) and f["Leaper"]["beh"] == "FlyJump" and f["Leaper"]["srange"] == 0
    assert skl("Leaper", "UltimateSkill")["ActiveTime"] == "6000" and skl("Leaper", "UltimateSkill")["CastingTime"] == "1000"
    assert profile("Leaper")["sreach"] == 10.0 and profile("Undertaker")["lane"] and profile("Undertaker")["trigger"] == 3.0
    assert profile("Sniper")["rules"] == ("snipe_band",) and profile("Sniper")["band"] == (8.5, 10.0)
    # brawler rules: every name is a planner rule or guard, every researched brawler has its own; table numbers they use
    from realgame import planner as PL
    from realgame import obs_v5 as O
    assert CLASSES == O.CLASSES and all(np.array_equal(O.brawler_class(n), np.eye(len(CLASSES))[CLASSES.index(facts(n)["cls"])]) for n in names)
    for n in names: assert set(profile(n)["rules"]) <= set(PL.RULES) | set(PL.GUARDS), (n, profile(n)["rules"])
    assert all(bool(profile(n)["rules"]) != bool(BRAWLERS[n].get("held")) for n in BRAWLERS), [n for n in BRAWLERS if not profile(n)["rules"]]
    assert set(profile("Undertaker")["rules"]) == {"dash_escape", "super_finish", "avoid_brawl"} and profile("Leaper")["rules"][0] == "dash_escape"
    assert profile("Undertaker")["sdmg"] == 900 and profile("Undertaker")["admg"] == 1000 and profile("Leaper")["admg"] == 1140
    assert profile("DeadMariachi")["sdmg"] == 2100 and profile("TntDude")["sdmg"] == 2200 and profile("Sniper")["admg"] == 0
    assert default(dict(cls="damage_dealer", beh="Attack", range=9, srange=9, melee=False))["lurk"]        # a long-range DD lurks
    assert not default(dict(cls="damage_dealer", beh="Attack", range=7.67, srange=7, melee=False))["ambush"]   # 7.67 > SHORT
    assert np.isclose(default(dict(cls="tank", beh="Attack", range=5.33, srange=5, melee=False))["trigger"], 2.665)
    assert profile("Sniper")["src"] == NOTE + "piper.md" and not profile("Sniper")["ambush"] and profile("Sniper")["lurk"]
    assert profile("ShotgunGirl")["ambush"] and profile("ShotgunGirl")["trigger"] == 3.0 and not profile("TntDude")["ambush"]
    assert unconfirmed("AssaultShotgun") == () and unconfirmed("HammerDude") == () and unconfirmed("ShotgunGirl") == () and unconfirmed("Sniper") == ()
    # table rules the research does not back yet (mico.md: no avoid_brawl; alli.md / buzz.md do not name it; chester.md backs
    # barrel_zone only for the Popper roll; damian / darryl / el_primo: no charge_cover play; gigi.md: no avoid_brawl;
    # grom.md: the zone is a second use, not barrel_zone's pinned-enemy cases; kenji.md trades up close (lifesteal_trade);
    # lumi.md's slams are a line, not barrel_zone's pinned target; ollie.md's dash engages (hypnotize), no charge_cover;
    # sam.md, shade.md: no avoid_brawl; trunk.md: the charge engages: super_engage; no charge_cover play)
    assert {n: unconfirmed(n) for n in BRAWLERS if unconfirmed(n)} == dict(
        Leaper=("avoid_brawl",), Stalker=("avoid_brawl",), RopeDude=("avoid_brawl",), Jester=("barrel_zone",), Gladiator=("charge_cover",),
        BarrelBot=("charge_cover",), Luchador=("charge_cover",), Daredevil=("avoid_brawl",), CrossBomber=("barrel_zone",),
        Samurai=("avoid_brawl",), Morningstar=("barrel_zone",), Skater=("charge_cover",), WeaponThrower=("avoid_brawl",),
        Ghost=("avoid_brawl",), Domain=("charge_cover",))
    assert unconfirmed("Leaper") == unconfirmed("Daredevil") == ("avoid_brawl",) and unconfirmed("CrossBomber") == ("barrel_zone",)
    # the attack_super round (notes/super_research/attack_super): the table numbers its rules use (ranges / super ranges in
    # tiles = CastingRange / 3, the bands' table ends, Griff's dropped point_blank, Janet's flight, Frank's swing damage)
    rs = lambda n: (round(f[n]["range"], 2), round(f[n]["srange"], 2))
    assert [rs(n) for n in ("Duelist", "Crow", "Gladiator", "BarrelBot", "Reviver", "DragonRider", "Luchador", "Mummy")] == [
        (5.33, 9.0), (8.67, 8.67), (2.67, 6.0), (6.0, 7.0), (3.33, 9.33), (4.0, 0.0), (3.0, 9.0), (6.67, 0.0)]
    assert [rs(n) for n in ("Flea", "KickerDude", "Chronomancer", "HammerDude", "Blower", "HookDude", "Daredevil", "Mender")] == [
        (9.33, 5.0), (2.67, 10.0), (8.33, 7.33), (6.0, 7.0), (8.33, 10.0), (5.67, 7.67), (3.33, 7.33), (7.33, 5.67)]
    assert [rs(n) for n in ("DoorMan", "AssaultShotgun", "CrossBomber", "SoulCollector", "FishTank", "Driller", "Alternator", "JetpackGirl")] == [
        (9.0, 6.67), (8.33, 9.0), (7.67, 8.33), (9.33, 9.33), (3.33, 0.0), (3.33, 0.0), (8.33, 0.0), (4.0, 2.33)]
    for n in ("Mummy", "Flea", "HookDude", "Mender", "SoulCollector"): assert np.isclose(BRAWLERS[n]["band"][1 if n != "HookDude" else 0], f[n]["range"]), n
    assert weapon("DragonRider")["pct"] == (200.0, 200.0, 700.0, 1000.0) and np.allclose(BRAWLERS["DragonRider"]["band"], (0.7 * 4.0, 4.0))
    assert skl("AssaultShotgun", "UltimateSkill")["CastingRange"] == "27" and A_pct("AssaultShotgun") == ("50", "100")   # x2 at max range
    assert "point_blank" in default(facts("AssaultShotgun"))["rules"] and "point_blank" not in profile("AssaultShotgun")["rules"]
    js = skl("JetpackGirl", "UltimateSkill"); assert (js["ChargeSpeed"], js["ActiveTime"]) == ("1400", "6000") and profile("JetpackGirl")["sreach"] == 12.0
    assert weapon("HammerDude")["dmg"] == 2320 and profile("BarrelBot")["trigger"] == 3.0   # one swing (2 x 1160); shells' full range
    assert [facts(n)["beh"] for n in ("DragonRider", "Mummy", "Daredevil", "DoorMan", "Alternator")] == ["MountUp", "AreaBuff", "Blink", "Portals", "AreaBuff"]
    assert all(f[n]["sdmg"] == 0 for n in ("Duelist", "Reviver", "Flea", "Chronomancer", "HookDude", "SoulCollector", "Driller"))   # no-damage supers: no finisher
    assert not any("finisher" in profile(n)["roles"] for n in ("Duelist", "Reviver", "Flea", "Chronomancer", "HookDude", "SoulCollector", "Driller"))
    # attack_super round (#113): the table numbers its rules use (CastingRange / 3 tiles, skills Damage); the lobbed summons
    # (ssum) are no finishers now (rule 4 fired them at a weak enemy)
    tab = {"Mechanic": (9, 5, 0), "Voodoo": (19 / 3, 5, 0), "Geisha": (8 / 3, 22 / 3, 650), "Samurai": (8 / 3, 22 / 3, 1300),
           "Attacher": (11 / 3, 20 / 3, 1000), "Twins": (22 / 3, 5, 0), "Ninja": (29 / 3, 0, 0), "Ambusher": (2, 9, 500),
           "Duplicator": (9, 5, 0), "IceDude": (28 / 3, 23 / 3, 40), "Morningstar": (8, 22 / 3, 1000), "Maisie": (26 / 3, 10 / 3, 0),
           "Beamer": (9, 40, 2500), "Speedy": (25 / 3, 0, 0), "Meeple": (23 / 3, 5, 0), "MechaDude": (9, 0, 0), "AxeJuggler": (8, 16 / 3, 0),
           "Dancer": (8, 7, 1000), "Digger": (5, 22 / 3, 600), "SpawnerDude": (7, 5, 0), "Redirecter": (6, 16 / 3, 750),
           "Controller": (26 / 3, 10 / 3, 1800), "Shaman": (6, 5, 0), "KatanaKid": (11 / 3, 20 / 3, 1250), "Skater": (19 / 3, 17 / 3, 0)}
    for n, (r, sr, sd) in tab.items():
        assert np.isclose(f[n]["range"], r, atol=0.01) and np.isclose(f[n]["srange"], sr, atol=0.01) and f[n]["sdmg"] == sd, (n, f[n])
    assert set(tab) <= set(BRAWLERS) - {"Sniper", "ShotgunGirl", "BullDude", "Enrager", "DeadMariachi", "Sandstorm", "Undertaker", "Leaper", "TntDude"}
    summ = [n for n in tab if f[n]["ssum"]]
    assert sorted(summ) == ["Duplicator", "Mechanic", "Redirecter", "Shaman", "SpawnerDude", "Twins", "Voodoo"], summ
    assert all("finisher" not in profile(n)["roles"] for n in summ) and all("finisher" in default(f[n])["roles"] for n in summ)
    assert [f[n]["beh"] for n in ("Ninja", "Speedy", "MechaDude", "Attacher", "Skater")] == ["Invisibility", "AreaBuff", "ChangeCharacter", "Charge", "Charge"]
    assert f["Ninja"]["cls"] == "assassin" and weapon("Ninja")["pct"][:2] == (100.0, 35.0) and profile("Ninja")["trigger"] == 2.5
    _, pj = O._tables(); assert pj["MechanicProjectile1"]["ChainTravelDistance"] == "20"   # Jessie's bounce: 2000 u = 6.67 tiles
    assert ch["Attacher"][1]["Hitpoints"] == "3100" and weapon("Ambusher")["dmg"] == 1060   # kit_latch's 2500 is research [?]
    assert profile("Digger")["burst"] == 8 / 3 and profile("KatanaKid")["burst"] == 7 / 3 and profile("Controller")["sreach"] == 12.0
    assert profile("Maisie")["band"] == (6.0, 26 / 3) and profile("MechaDude")["lurk"] and not profile("MechaDude")["ambush"]
    assert unconfirmed("Domain") == ("charge_cover",) and unconfirmed("StickyBomb") == () and "barrel_zone" in default(facts("StickyBomb"))["rules"]
    # batch pl4 (#113 part 2): the table numbers its rules use (planner constants and the observation's ranges)
    T = {n: (round(f[n]["range"], 2), round(f[n]["srange"], 2)) for n in BRAWLERS}
    assert [T[n][1] for n in ("Silencer", "MinigunDude", "ArtilleryDude", "Bulletstorm", "TrickshotDude", "Ruffs", "WeaponThrower", "Wally",
                              "StickyBomb", "Cactus", "MagicalGirl", "Roller", "PowerLeveler", "BlackHole", "Puppeteer", "Fury", "Domain")] == [
        9.0, 5.0, 5.0, 8.33, 13.33, 7.67, 8.67, 7.67, 8.33, 7.67, 4.33, 2.33, 3.33, 6.67, 8.33, 13.33, 7.0], T
    assert [T[n][0] for n in ("Rosa", "Ghost", "Puppeteer", "Fury", "ArtilleryDude", "BlackHole", "MagicalGirl", "Cactus", "PowerLeveler")] == [
        3.67, 3.67, 7.33, 7.33, 8.67, 8.0, 5.67, 7.67, 6.67], T
    assert f["Cooker"]["srange"] == 0 and f["Splitter"]["beh"] == "Split" and f["Rosa"]["beh"] == "Shield" and f["WeaponThrower"]["sdmg"] == 1400
    from checks import super_audit as A
    al = A._hd_rows()["alog"]; rad = lambda a, k="Radius": float(al[a][k]) / 300.0
    assert np.isclose(rad("CookerUltiExplosion"), PL.STEAM_R) and np.isclose(rad("BlackHoleUltiSuck"), PL.PULL_R)        # 1000, 1200
    assert np.isclose(rad("BulletstormUltiMarkArea"), PL.MARK_R) and np.allclose((rad("DomainDamageArea", "InnerRadius"), rad("DomainDamageArea")), PL.RING)
    assert float(sk["MagicalGirlWeaponTransformed"]["Damage"]) == PL.NOVA_HIT and float(al["CactusUltiExplosion"]["Radius"]) == 800
    assert al["ClusterBombPetExplosion"]["Damage"] == "99"   # tick.md's 2000 head burst is not in the tables: head_hunt goes by hp
    _check_round(f)
    assert all(set(BRAWLERS[n].get("rules", ())) <= set(profile(n)["rules"]) for n in BRAWLERS)
    nk = len({kind(facts(n)) for n in names})
    md = checklist(names); assert md.count("\n| ") == len(CLASSES) + 1 + nk + 1 + len(names) + 1, md.count("\n| ")
    assert kind(facts("ShotgunGirl")) == "shotgun" and kind(facts("TntDude")) == "lobbed" and kind(facts("Mechanic")) == "lobbed no dmg"
    assert kind(facts("DeadMariachi")) == "heal" and kind(facts("BullDude")) == "dash" and kind(facts("Rosa")) == "Shield"
    # weapon (the ambush duel check): bullets, bursts and Piper's damage over distance from the tables
    wp = {n: weapon(n) for n in ("ShotgunGirl", "Sniper", "Enrager", "Gunslinger", "DeadMariachi", "BullDude", "Undertaker")}
    assert wp["ShotgunGirl"]["dmg"] == 1500 and wp["BullDude"]["dmg"] == 2200 and wp["DeadMariachi"]["dmg"] == 760   # one wave
    assert wp["Enrager"]["dmg"] == 1080 and wp["Gunslinger"]["dmg"] == 6 * 360 and weapon("MinigunDude")["dmg"] == 9 * 300
    assert np.isclose(wp["ShotgunGirl"]["gap"], 0.4) and wp["Sniper"]["reload"] == 2.3 and wp["Undertaker"]["gap"] == GAP_MIN
    assert attack_at(wp["Sniper"], 0) == 360 and attack_at(wp["Sniper"], 8.5) == 1800 and attack_at(wp["Sniper"], 12) == 1800
    assert np.isclose(attack_at(wp["Sniper"], 3), 1800 * (20 + 80 * 300 / 850) / 100) and attack_at(wp["ShotgunGirl"], 9) == 1500
    assert all(weapon(n)["dmg"] >= 0 and weapon(n)["reload"] > 0 and weapon(n)["ammo"] >= 1 for n in names)
    n_def = sum(profile(n)["src"] == "class default" for n in names)
    print("roles ok: %d playable brawlers, %d researched, %d on class defaults" % (len(names), len(BRAWLERS), n_def))


def _check_round(f):
    """the attack_super round (notes/super_research/attack_super): the table numbers its brawler rules use (checked)"""
    c = lambda n, k, x: np.isclose(f[n][k], x)
    assert c("Arcade", "srange", 5) and c("Arcade", "range", 10) and f["Arcade"]["ssum"]            # booster lobbed 5 tiles
    assert c("Stalker", "adash", 8 / 3) and f["Stalker"]["beh"] == "StatusEffect" and f["Stalker"]["srange"] == 0   # dash, stealth
    assert c("FireDude", "srange", 22 / 3) and f["FireDude"]["slob"] and f["FireDude"]["sdmg"] == 0          # oil flask
    assert f["InsectMan"]["srange"] == 0 and c("InsectMan", "range", 10) and f["InsectMan"]["sdmg"] == 500   # swamp at his feet
    assert c("Knight", "srange", 5) and f["Knight"]["ssum"] and c("Knight", "range", 14 / 3)           # rats thrown 5 tiles
    assert c("Barkeep", "srange", 28 / 3) and c("Barkeep", "range", 22 / 3) and f["Barkeep"]["slob"]
    assert c("BeeSniper", "range", 10) and c("BeeSniper", "srange", 9) and f["BeeSniper"]["sbul"] == 7 and f["BeeSniper"]["sdmg"] == 100
    assert c("ElectroSniper", "range", 10) and c("ElectroSniper", "srange", 32 / 3) and f["ElectroSniper"]["sdmg"] == 550
    assert c("Painter", "srange", 25 / 3) and f["Painter"]["sdmg"] == 1520 and f["Painter"]["beh"] == "Charge" and c("Painter", "range", 19 / 3)
    assert c("Baseball", "srange", 40) and c("Baseball", "range", 11 / 3) and f["Baseball"]["sdmg"] == 900   # obs clips 40 to 20
    assert c("BowDude", "srange", 26 / 3) and f["BowDude"]["sdmg"] == 1440 and f["BowDude"]["sspawn"]        # 3 mines
    assert f["Rock"]["range"] == 0 and f["Rock"]["srange"] == 0 and f["Rock"]["beh"] == "StatusEffect"      # Overdrive: a self buff
    assert c("CannonGirl", "srange", 22 / 3) and c("CannonGirl", "range", 9) and f["CannonGirl"]["beh"] == "Charge"
    assert c("RocketGirl", "srange", 25 / 3) and c("RocketGirl", "range", 9) and f["RocketGirl"]["slob"]
    assert c("ShieldTank", "srange", 3) and f["ShieldTank"]["beh"] == "ProjectileShield"
    assert c("RopeDude", "srange", 10) and c("RopeDude", "range", 8 / 3) and f["RopeDude"]["sdmg"] == 0     # grapple: no damage
    assert c("SnakeOil", "range", 10) and c("SnakeOil", "srange", 22 / 3)
    assert c("Whirlwind", "srange", 7 / 3) and f["Whirlwind"]["beh"] == "Ww"
    assert c("Cocooner", "srange", 9) and f["Cocooner"]["ssum"] and f["Cocooner"]["sdmg"] == 0
    assert c("Conductor", "srange", 10) and f["Conductor"]["sspawn"] and f["Conductor"]["slob"]            # a post lobbed 10 tiles
    assert c("Crab", "srange", 17 / 3) and f["Crab"]["sdmg"] == 600
    from realgame import obs_v5 as O
    _, sk = _rows(); ch = _rows()[0]; cp = O.skill_projectile(sk[ch["Crab"][1]["UltimateSkill"]])
    assert [cp[k] for k in ("DamagePercentStart", "DamagePercentEnd", "DamageChangeEndPromille")] == ["50", "100", "750"]   # torrent_band
    assert c("Percenter", "srange", 11) and f["Percenter"]["sdmg"] == 2200 and f["Percenter"]["beh"] == "Charge"
    assert c("Gunslinger", "srange", 11) and c("Gunslinger", "range", 9)
    from realgame import planner as PL
    assert PL.TORRENT * 1000 == 750


if __name__ == "__main__":
    if "--checklist" in sys.argv:
        from realgame import env_v5 as E
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), NOTE, "CHECKLIST.md")
        with open(p, "w") as fh: fh.write(checklist(E.heroes()))
        print("wrote", p)
    elif "--audit" in sys.argv:
        from realgame import env_v5 as E
        use_audit(sys.argv[sys.argv.index("--audit") + 1]); dm = audit_damage()
        on = [n for n in E.heroes() if "super_finish" in profile(n)["rules"]]
        print("%d brawlers measured; super_finish (>= %d) on %d:" % (len(dm), SFIN_MIN, len(on)))
        for n in sorted(on, key=lambda n: -profile(n)["sfin"]):
            pf = profile(n); print("  %-16s %-12s %s" % (n, facts(n)["display"], "%d measured" % pf["sfin"] if pf["sfin"] else
                                                          "research (%s), skills.csv Damage %d" % (pf["src"], pf["sdmg"])))
    else:
        sys.exit(_check())
