"""Rule planner (behaviour design 4.5, intents_v2 2): one intent per agent and second from what the policy sees, with a
readable reason; "none" (free play) when no rule fits. Numpy only, deterministic (no RNG), no host.

    python -m planner        # self-check (synthetic observations, no game)

    pl = RulePlanner()
    pk = pl.decide(self8, ent, grid, cond, sub)   # one agent's observation rows -> pick {rule, kind, dx, dy, slot, obj, reason}
    c = pl.plan(env, s, p, b, w, o, cond)         # env_v5.Env hook: the pick with a world target (intent.new candidate +
                                                  # rule / reason); kind "none" = free play (also when a target is not matched)
    preempts(old_rule, old_xy, new_rule, new_xy)  # may a planner tick replace a held planner intent (hysteresis)?
    path(walk, a, b)                              # 8-neighbour A* tile path (overlay.path's rules); steps(pas, a): BFS steps

Input = exactly the policy's rows of one agent: self8 (obs_v5 "self"), ent (N_ENT, F_ENT), grid (25 x 25 seg classes, my
tile at [12, 12]), cond (N_COND: own stats, sliders, team size, HUD) + sub = my position inside my tile (0-1, x / y; the
camera tile offsets obs_v5._cam carry it live too). Offsets dx, dy in tiles (x right, y down). Grid classes count only
where a 4-neighbour has the same class (_solid: one wrong seg tile is not gas / a bush / the map edge).

Strength (intents_v2 2.1): S = hp fraction x (POWER x base hp + 400 c) x (1 + 0.1 c), c = cubes held (each cube: +400
max HP, +10 % damage). The HP fraction the observation carries is hp / max hp with the cubes' HP in max hp (host: the
character's +0x3c8, raised by 400 per cube; live: the HP bar), so fraction x (POWER base + 400 c) = hit points now.
Mine: base = cond 8 x 10000, c = cond 26 x 10. An enemy: base from its known stats (ent ID0 + 8), else mine; c =
View.ecubes = the row's cube column (obs_v5.CUB) when its count is known (CUB + 1), else my own count as the prior;
decide(ecubes=...) overrides both.
R = S_enemy / S_me. Engage test (rule engage, team focus, fight's third party): within 12 tiles and either a FINISH (it
is below 25 % and in my range: whatever its cubes, no other gate) or R < 0.7, or R < 1.0 in my range with aggressive >=
1.2; and ammo >= 2/3 (self 1); and not "healing": hp < 0.8 with no enemy in my range blocks a new engage.
Reach of an enemy = known: max(range, super range), cap 12 tiles; unknown: my range.
Rules, first match wins (PRI = order; thresholds from the slider weights in cond, so plans follow the play style):
  1  gas           poison within 2 tiles (or under me) -> move_to the nearest reachable walkable tile >= 3 tiles from the
                   poison, on the side away from the poison centroid   "gas 1 tile away: moving E out of it"
  2  rotate        poison within 5 tiles (not 2 teams left: endgame holds there) -> move_to a reachable walkable tile 5-7
                   tiles from the poison, away from its centroid, not within reach + 1 of a stronger enemy (R >= 1)
                                                                       "gas 4 tiles E: rotating W early"
  3  low_hp        hp < 0.35 + 0.1 x (retreat - 1) and an enemy within 1.2 x its reach -> hide in a bush 1-4 tiles away
                   that is farther from it, else away from it          "hp 30 %, enemy 4 tiles N: disengaging S"
  4  super         my super ready, an attack super (cond 9), an enemy in my super range (cond 12) below 50 % (the
                   observation has no super damage: a likely finish) -> super it, the lowest hp first
                                                                       "enemy 4 tiles S at 30 %: super"
  5  thrower_wall  a KNOWN thrower (ent col ID0+6) within its range + 1 with a wall between us (col LOS), me no thrower
                   -> engage it (around the wall) when hp >= 0.6 and (aggressive >= 1.2 or it is < 50 %), else away
                   from it (out of its range)                          "thrower TntDude 6 tiles NE behind a wall: leaving its range SW"
  6  keep_away     kite >= 0.5, a KNOWN short-range enemy (range <= 5.5 tiles, or melee and <= 8) within its range + 2,
                   my range >= 1.5 x its range -> away from it         "Undertaker (melee, range 3) 4 tiles E: keeping my distance W"
  7  outclassed    an enemy with R >= 1.5 within its reach + 2 (not a finish) -> away from it
                                                                       "ShotgunGirl 5 tiles E, 6 cubes vs my 1 (x2.5 my strength): staying away W"
  8  fight         two enemies within 4 tiles of each other, both >= 4 tiles from me, their centre <= 10 tiles, one
                   below 90 % (they are trading) -> third_party >= 1.2, the weaker of the two (lowest strength) < 40 %
                   and passing the ammo gate (or a finish): engage it, else away from their centre
                                                                       "two fighting 6 tiles N, one at 30 %: third-partying"
  9  endgame       teams left = 2 (cond HUD) and poison in view -> hold a reachable walkable tile 3-4 tiles from the
                   poison, the one farthest from the nearest enemy (- 0.5 x my steps to it)
                                                                       "endgame (2 left), enemy 5 tiles E: holding the gas edge 3 tiles W"
  10 regroup       team size > 1 and the nearest mate in view farther than 4 + 2 x (1 - leash) tiles (3-6)
                                                                       "mate 7 tiles E: regrouping"
  11 engage        team size > 1 and my nearest mate within 12 tiles: the enemy nearest to that mate if it passes the
                   engage test (focus fire, a 2v1); else the nearest enemy that passes it (finishes first)
                                                                       "enemy 5 tiles E at 40 %: engaging"
  12 pin           a weaker enemy (R < 0.8) within 2 tiles of the poison and 8 of me -> hold a reachable tile 2 tiles
                   from it on its safe side (away from the poison centroid): it must cross me or stay in the gas
                                                                       "enemy 6 tiles N by the gas at 50 %: cutting it off, holding 4 tiles N"
  13 check_bush    no enemy in view, ammo >= 2/3, bush_control >= 0.8, no bush check in the last CB_EVERY = 8 s ->
                   the nearest bush tile 1.5 tiles .. my range away (shoot into it)
                                                                       "no enemy seen, bush 3 tiles W in range: checking it"
  14 farm          the cube, else (collect >= 0.5, no enemy within 6 tiles of me) the box with the lowest score =
                   distance + 3 x (enemies within 6 tiles of it) - 2 x (it is nearer a seen map edge than I am, while
                   >= 6 teams are left: edges early); skipped: objects within 1.5 tiles of poison (invalid farm targets)
                   and objects whose nearest enemy is nearer to it than I am and stronger (R >= 1)
                                                                       "cube 3 tiles S: picking up"
  15 hide          bush_camp >= 1.2, no enemy in view, not in a bush, a reachable bush 1-5 tiles away -> hide there
                                                                       "no enemy seen, bush 3 tiles W: hiding"
  16 explore       no enemy, no box in view, the map edge (out_of_bounds) in view -> move_to a reachable walkable tile ~6
                   tiles away from it                                  "map edge 5 tiles W: exploring E"
  17 none          free play                                           "no plan fits: free play"
Rules 5 / 6 need the enemy's brawler (ID_KNOWN = 1) and skip unknown enemies; the rest fall back to the unknown readings.
Role rules (#91 / #92; RulePlanner(roles=True), trainer --plan-roles 1; off: they never fire and the rules above are as
listed). They read my profile (roles.profile of my brawler, found from my cond stats: roles, ambush, trigger, lurk) and
sit in RULES as: gas, rotate, super_escape, (brawler rules), lurk, low_hp, ambush, super_engage, super, ... A diver = a KNOWN enemy that
is melee, short range (<= 5.5 tiles) or has a dash / jump super (ent ID0 + 10); its dive reach = max(range, super range
for a dash super), cap 12.
  My super range = the observation's, or the profile's sreach when larger (Mico's flight has no table range).
  R1 super_escape  role escape_dash, my super ready, a threat (a diver within its dive reach + 1, or R >= 1 within its
                   reach) and (hp < ESC_HP, or it within ESC_CLOSE, or 2+ enemies within 4 tiles) -> super at a landing
                   tile 0.6-1 x my super range on the far side of the threat (walkable, >= 3 tiles from the poison), the
                   one farthest from every enemy (a bush + 1 tile); intent super, mode escape (achieved: fired, >= 1 s
                   later 3 tiles farther from the threat or out of its sight)
                                                                       "hp 40 %, Enrager 3 tiles E: jumping 8 tiles W (super)"
  R2 lurk          profile lurk, I am in a bush, a diver my range out-ranges (>= 1.5 x) 3-10 tiles off, no finish in
                   range -> hide on my tile, mode quiet (a main attack = invalid; achieved: still hidden when it comes
                   within 3 tiles, leaves my sight or the time runs out)
                                                                       "Enrager 6 tiles E, in a bush: holding fire"
  R3 ambush        profile ambush, in a bush, hp >= 0.5, ammo >= 2/3, the nearest enemy I out-duel within the spring
                   distance + 5 (spring = trigger, or my super range with an engage_dash super ready) -> beyond the spring
                   distance: hide quiet until it comes within it; within: engage it (super it with the dash)
                   Duel check (close range, first strike; duel()): at my trigger distance, each side's time to kill the
                   other with its main attack (roles.weapon: Damage x bullets x volleys, Piper's damage over distance, x
                   POWER x (1 + 0.1 cubes)), the k-th attack at max((k - 1) x gap, (k - ammo bars) x reload), against the
                   other's hit points now (cubes included); mine starts at once (my opening attack from the bush), the
                   target's DUEL_REACT later. Out-duel = mine < DUEL_M x its; an unknown enemy takes my own brawler as
                   the prior (full ammo) and the stricter DUEL_M_UNK
                                                                       "Sniper 6 tiles E, in a bush: waiting for 3 tiles"
                                                                       "Sniper 3 tiles E: springing the ambush"
  R4 super_engage  role engage_dash, my super ready, an enemy beyond my range within my super range that is below 25 %
                   or passes the engage test (weak) -> super it        "Sniper 7 tiles E at 40 %: jumping in (super)"
  Brawler rules (a profile's `rules`: on only for the brawlers that list them; roles.py module doc). Some switch on
  from the game tables for every brawler with the mechanic (roles.MECHANIC: dash_escape, point_blank, barrel_zone,
  heal_mate / heal_panic, charge_cover, avoid_brawl; super_finish with a super_audit json), the others come from the
  research notes:
  B1 dash_escape   (after super_escape) a main attack that dashes, >= 1 ammo bar, and the low_hp case (hp below its
                   threshold, an enemy within 1.2 x its reach) or an enemy of R >= 1.5 within its reach + 2 -> move_to a
                   walkable reachable tile 1.5-2.5 dashes away, not toward it (> ~70 deg off), the farthest from every enemy (a bush + 1; profile
                   lane: a straight walkable first dash + 2, as a wall cuts Mortis's dash short)
                                                                       "hp 30 %, ShotgunGirl 3 tiles E: dashing W (attack)"
  B2 snipe_band    (before engage) a target engage would take (the engage test), not a diver within 5 tiles -> engage
                   it, mode band: hold band (lo, hi) tiles from it (intent: phi = the distance outside the band)
                                                                       "Gunslinger 5 tiles E at 40 %: stepping back to 9 tiles to snipe"
  B3 cloak_escape  (after dash_escape) my super ready, hp below low_hp's threshold, the nearest enemy 4.5-8 tiles off
                   (none within the cloak's 4-tile reveal distance), no known thrower within its range + 1 -> super at a
                   walkable tile 1-2 tiles behind me (mode escape: out of its sight or 3 tiles farther)
                                                                       "hp 30 %, Gunslinger 6 tiles N: dropping the sandstorm, slipping S"
  B4 heal_panic    my super ready, the low_hp case and no bush for low_hp to hide in -> super, mode heal on the mate in
                   my super range with the lowest hp, else on me (achieved: fired, then its hp rises >= 10 % in a step;
                   a turret (profile hslow, Pam): heal_s = intent.HEAL_SLOW_S, the window after the fire). The reason
                   names the profile's hword (Encore, turret, splash)
                                                                       "hp 30 %, Undertaker 3 tiles N, no bush: Encore to heal"
  B5 point_blank   my attack super ready, the nearest enemy within the profile's pb (Shelly 3 tiles, full damage) below
                   60 % or R < 1.2, or me below the low_hp threshold (the knockback) -> super it; rule 4 then fires for
                   this brawler only within pb, or beyond it on a finish (< 25 %)  "Sniper 2 tiles E at 40 %: point-blank super"
  B6 avoid_brawl   (before ambush) a KNOWN close fighter (class tank, or a shotgun damage dealer: >= 3 bullets with a
                   spread, range <= 8 tiles; obs v5.11 class columns) of R 0.9-1.5
                   within its range + 2, not a finish -> away from it
                                                                       "BullDude 4 tiles E, a close fighter (x1.4 my strength): staying away W"
  B7 charge_cover  my super ready (held), hp < 0.8, a KNOWN enemy that out-ranges me 1.5 x with no wall between us, I am
                   within its range, not a finish -> hide in a bush <= 5 tiles (<= 6 steps), else move_to a walkable tile
                   <= 5 steps off with a wall between it and the enemy, else nothing
                                                                       "Sniper 8 tiles N in the open: holding the charge, bush 2 tiles W"
  B8 dive_ranged   (after super_engage) my super ready, hp >= 0.6, a KNOWN enemy of range >= 4 tiles beyond my range
                   within my super range, R < 0.9 or below 40 % -> super it   "Sniper 5 tiles E at 80 % (range 10): jumping on it (super)"
  B9 heal_mate     team size > 1, my super ready, a mate within my super range below 60 % (or two below 80 %) -> super,
                   mode heal on the lowest (the wave passes walls; Byron's vial / Pam's turret land on it; heal_s as
                   heal_panic)                                         "mate 6 tiles E at 35 %: Encore to heal"
  B10 super_finish my attack super ready, an enemy within my super range whose hit points (hp x (POWER x max hp + 400
                   cubes), known stats, else mine) the super's whole damage x (1 + 0.1 my cubes) kills (the profile's
                   measured sfin, else POWER x sdmg), and (ammo < 1 bar or beyond one dash) -> super it, lowest first;
                   else, role heal_self (Mortis), me below 50 % and no enemy within 3 tiles of R >= 1 -> super the
                   nearest (its damage heals me). Replaces rule 4 for the brawler
                                                                       "Sniper 8 tiles E at 15 %: bats (finish)"
  B11 finish_jump  >= 1 ammo bar, an enemy within one dash (adash) whose hit points POWER x admg kills -> engage it
                                                                       "Sniper 3 tiles E at 25 %: jump (finish)"
  B12 barrel_zone  (after super) my attack super ready, an enemy in my super range with a second enemy within 2.67 tiles,
                   within 3 tiles of the poison, or in a walled pocket (>= 6 of its 8 neighbour tiles blocked) -> super
                   it at any hp                                        "Gunslinger 5 tiles N at 70 %, next to the gas: area super"
  B13 cloak_endgame (before endgame) my super ready, endgame's case -> super at endgame's hold tile (mode place: achieved
                   once fired)                                         "endgame (2 left): sandstorm on the gas edge 3 tiles W"
  B14 cloak_engage (before engage) team size > 1, my super ready, a mate within 4 tiles, an enemy 6-10 tiles off that
                   passes the engage test -> super (mode place) 5-6 tiles toward it
                                                                       "Gunslinger 8 tiles E, mate 2 tiles W: sandstorm ahead"
  Batch pl4 (#113 part 2, notes/super_research/attack_super/<brawler>.md; constants with [?] are research numbers with
  no table row). Super rules (kind super; on an enemy unless a mode says otherwise):
  B15 ghost_escape (after super_escape; Shade) super ready, hp < 40 %, an enemy within 1.2 x its reach -> mode escape to
                   a walkable tile 3-6 tiles off, away from it, with a wall between it and me (the super walks through)
                                                                       "hp 30 %, BullDude 2 tiles E: walking through the wall W (super)"
  B16 hedge_block  (Sprout) super ready, hp < 50 %, an enemy within 3 tiles -> mode escape, the hedge between us
                                                                       "hp 40 %, enemy 2 tiles E: hedge between us (super)"
  B17 turret_cover (before point_blank; Pam) super ready, an enemy in view, me or a mate within 4 tiles below 70 % ->
                   behind a wall (its LOS) or out of its reach + 2: mode heal on me (heal_s); in the open: move_to a tile
                   <= 4 steps off with a wall between it and the enemy first (no such tile: the turret anyway)
                                                                       "hp 60 %, enemy 8 tiles E in the open: to cover N for the turret"
  B18 steam_blast  (Pearl, self-centred: no super range) an enemy within 3.33 tiles and (2+ in it, the target < 60 % or
                   behind a wall, or me < 50 % with a tank / assassin within 2 tiles: the knockback); Heat is not observed
                                                                       "enemy 3 tiles E at 100 %, behind a wall: blasting it open: steam blast (super)"
  B19 silence_grab (Otis) a KNOWN tank / assassin within 4 tiles in the open (disarm the diver); or (team) an enemy in
                   my super range in the open with a mate within 6 tiles of it      "enemy 7 tiles E at 100 %: a mate on it: silence it (super)"
  B20 shield_engage (after ambush; Rosa, a Shield super) the nearest enemy within 4 tiles and (hp < 80 % or 2+ enemies
                   within 6) -> super it (she closes in under -70 % damage)   "enemy 3 tiles E, hp 60 %: Strong Stuff, closing in (super)"
  B21 ghost_flank  (after super_engage; Shade) an enemy 4-10 tiles off behind a wall that passes the engage test
  B22 nova_transform (Starr Nova; her 4.33-tile dash is shorter than her range, so super_engage never fires) an enemy
                   in the dash's reach that two sword hits kill (2 x POWER x 1100), or R < 1.5 with my hp > 40 %
  B23 stu_burn     (Stu) an enemy of R < 1.5 within the dash (2.33 tiles), or fleeing (velocity away) within 2 dashes
  B24 hex_tank     (Willow) no enemy within 5 tiles of me; the enemy with the most hit points in my super range, >= 50 %,
                   with 2+ enemies within 5 tiles of it or the gas within 2         "enemy 7 tiles E at 100 %, its team by it: Hex (super)"
  B25 supply_drop  (before super; Ruffs) mode place on the nearest mate in my super range with no enemy within 4 tiles
                   of it; else (an enemy within 12 tiles, none within 4 of me) on my tile     "mate 4 tiles E out of contact: supply drop on it"
  B26 head_hunt    (Tick) an enemy within 6 tiles below 50 % or behind a wall (the head homes over walls)
  B27 super_line   (Rico, Sam) an enemy in my super range with a second within 1 tile of the aim line through it
  B28 gravity_pull (Tara) an enemy in my super range with another within the 4-tile pull, a mate within 3 tiles, or the gas within 2
  B29 mark_barrage (Pierce) an enemy in my super range with another within the 3-tile mark, or behind a wall / in a bush
  B30 blob_cluster (Squeak; replaces the table's barrel_zone) an enemy in my super range with another within 3 tiles,
                   or cornered (>= 5 of its 8 neighbour tiles blocked)
  B31 storm_lane   (Ziggy) an enemy 5 tiles .. my super range off with another within 3 tiles of that line
  B32 stick_zone   (Spike) an enemy in my super range walking at me (velocity toward me) or a diver within its dive + 1
  B33 hedge_trap   (Sprout) mode place on an enemy in my super range with >= 3 of its 8 neighbour tiles blocked
  B34 cannon_cover (Penny) an enemy 6-12 tiles off behind a wall -> mode place on the nearest tile 1-3 tiles off on my
                   side with a wall toward it, else my tile
  B35 plant_legs   (after regroup; R-T) >= 4 of my 8 neighbour tiles blocked (a choke), an enemy 3.33-8 tiles off ->
                   mode place on my tile (the legs ring holds the choke; split / rejoin state is not observed)
  B36 stu_hop      (before engage; Stu) an enemy of R < 1.5 in my range -> mode place 1.4-2.8 tiles off, within 60 deg of
                   square to it, a bush or a wall toward it first ("shot, hop, shot": one hit recharges it)
  B37 stage_up     (Surge) no enemy within 5 tiles -> mode place 0.6-1 x my super range off, away from enemies (each super
                   climbs his stage ladder)                            "no enemy within 5 tiles: super for the next stage W"
  Main-attack target rules (before engage; kind engage on the nearest qualifying enemy):
  B38 ring_band    (Trunk) a target engage would take -> mode band (2.67, 3.33): his spin's full-damage outer ring
  B39 pierce_line  (Tara, Starr Nova, Rosa) an enemy in my range with a second within 1 tile of the aim line through it
                   (in my range), one of them passing the engage test, ammo >= 2/3   "enemy 3 tiles E at 40 %: two in a line: piercing shot"
  B40 coin_splash  (Penny) as pierce_line, the second <= 5 tiles behind the first in a 20 deg cone (coins split behind)
  B41 split_hit    (Spike, from 3 tiles; Surge) as pierce_line, the front one of two enemies within 4 tiles of each other
  B42 shadow_steal (Sirius) ammo >= 2/3, the KNOWN enemy in my range of R < 1 with the most hit points (its shadow)
  B43-46 wall_hug (Shade, walls only), sticky_cover (Squeak), lantern_lob (Willow, from 4 tiles), lead_strike (Ziggy,
                   from 4 tiles): an enemy of R < 1 in my range behind a wall or in a bush, >= 1 ammo bar (the attack
                   passes the cover)                                   "enemy 5 tiles E at 90 %: behind a wall: lobbing over"
  Guard no_dive_grouped: ambush, super_engage and dive_ranged skip a target above 90 % with another enemy within 4 tiles.
  snipe_band also takes an enemy within 6 tiles that fails the engage test but is below R 1.5 (>= 1 ammo bar): step
  back to the band while shooting.
  With roles, rule 4 (super) needs the finisher role (Poco's heal, Sandy's cloak are Attack supers), and an escape_dash
  brawler keeps its super while a diver is within 10 tiles unless the target is below 25 %; rule 6 (keep_away) measures a
  diver's distance against its dive reach + 2 (Edgar's 6.67-tile jump), not its range + 2.
Wall-aware targets: View.steps = BFS steps from my tile over the passable tiles of the grid (walkable, poison and
UNKNOWN pass; a wall / water / map-edge tile blocks only next to another one (4-neighbour, as _solid: seg noise); 8
neighbours without corner cutting, overlay.path's rule). Every move_to / hold / hide tile is picked among the tiles
reachable that way (gas / rotate / endgame by steps, not straight distance); with none reachable the rule falls back to
the straight-line pick. avoid keeps the threat as its target; its reason names the straight-away direction while that
way is open (a walkable tile ~3 tiles off within 5 steps), else that of the reachable tile <= 4 tiles off farthest from it.
Noisy obs (RulePlanner(noisy=True), trainer --noise 1, live): a row counts only when confirmed: velocity != 0 (tracked
for >= 2 decisions; a new detection, e.g. a false one, has velocity 0: obs_v5 noisy path, live alike) or, for players,
its identity known. Clean obs (noisy=False): every row counts (static boxes / cubes have velocity 0 there).
"Away from" = avoid(that point, R 8) when it is closer than R - 1 = 7 tiles (avoid is achieved at R: farther would pay its
bonus for nothing), else move_to a reachable walkable tile ~4 tiles straight away from it.
Hook (plan): the pick's offset + my true position -> the world target; anchored targets snap to the true object as live
re-anchors to the nearest detection (design 4.2): engage / super -> the nearest enemy I see within MATCH tiles, regroup -> the
nearest mate on my screen, farm -> the nearest box / cube of my fair state2 row within 1.5 tiles, hide / check_bush -> the nearest
true bush tile within 1.5 tiles, move_to / hold -> the nearest truly walkable tile within 1.5 tiles (else the tile as
seen). Not matched -> kind "none" with the reason + " (target not matched)".
Preemption (design 4.4, Env.intents at a planner tick while a planner intent is held; random intents are never
preempted): a higher-priority rule replaces it if it is the gas rule or its target is > HYST tiles from the held one;
the same rule re-targets when its target moved > HYST tiles; lower rules and none never replace it.

Fine-tuning a checkpoint on these intents (intents_v2 2.6 / 3.3 step 2; the 4-core settings of notes/cloud_runs.md,
CK = the checkpoint, e.g. the best r51 one; OMP_NUM_THREADS=2 as there; --bc-updates as in r51: the resumed count skips BC):
    python -m train_fast --run ft_plan --resume CK --hours 6 --n 4 --rollout 8192 --chunks 128 --bc-updates 20 \\
      --eval-min 120 --eval-episodes 8 --evalb-episodes 8 --league-every 10 --overlap-update 0 \\
      --gadgets 0 --hyper 1 --star-powers 1 --gears 1 \\
      --intent-scale 0.25 --p-plan 0.5 --p-rand-intent 0.3 --vlive 1 --eval-plan 1
    python scorecard.py ft_plan     # evalp_plan vs eval (same seeds): rank, follow rate per kind, rule census
"""
import functools, heapq, sys
import numpy as np
import obs_v5 as O, intent as I

RULES = ("gas", "rotate", "super_escape", "ghost_escape", "hedge_block", "dash_escape", "cloak_escape", "heal_panic",
         "turret_cover", "point_blank", "steam_blast", "silence_grab", "lurk", "low_hp", "avoid_brawl", "ambush", "shield_engage",
         "charge_cover", "super_engage", "ghost_flank", "nova_transform", "stu_burn", "hex_tank", "dive_ranged", "heal_mate",
         "super_finish", "finish_jump", "supply_drop", "head_hunt", "super_line", "gravity_pull", "mark_barrage", "blob_cluster",
         "storm_lane", "stick_zone", "hedge_trap", "cannon_cover", "super", "barrel_zone", "thrower_wall", "keep_away",
         "outclassed", "fight", "cloak_endgame", "endgame", "regroup", "plant_legs", "snipe_band", "ring_band", "pierce_line",
         "coin_splash", "split_hit", "shadow_steal", "sticky_cover", "lantern_lob", "lead_strike", "wall_hug", "stu_hop",
         "stage_up", "cloak_engage", "engage", "pin", "check_bush", "farm", "hide", "explore", "none")
GUARDS = ("no_dive_grouped",)   # brawler guards: a profile `rules` name that changes shared rules, never picks itself
PRI = {r: k for k, r in enumerate(RULES)}
TILE = 300.0
HYST = 2.0                # tiles: preemption / re-target only for a target change larger than this (design 4.4)
MATCH = 2.0               # tiles: a seen player matches the true one this close (1 tile of detector jitter + 2 decisions
                          # of latency at ~0.5 tile each)
SNAP = 1.5                # tiles: boxes / cubes / bushes / walkable tiles re-anchor this close (design 4.2: 1.5 tiles)
AVOID_MAX = I.SPEC["avoid"]["r"] - 1   # 7 tiles: avoid only what is closer (intent.candidates' rule too)
POWER = 2.0               # sim players are power 11: max HP = 2 x characters.csv Hitpoints (+ the cubes; live_check 10)
CUBE_HP, CUBE_DMG = 400.0, 0.1   # per cube held: +400 max HP, +10 % damage (items.csv BattleRoyaleBuff Value2 / Value)
WEAK, AGG_R, OUT_R, PIN_R = 0.7, 1.0, 1.5, 0.8   # strength ratios (intents_v2 2.1 / 2.4): engage below WEAK (AGG_R when
                          # aggressive and in range), outclassed from OUT_R, pin below PIN_R
FINISH = 0.25             # an enemy below 25 % in my range is engaged whatever its cubes (it drops c / 3 + 1 of them and
                          # dies before its damage bonus matters)
AMMO_MIN = 2.0 / 3 - 1e-3  # engage with >= 2 of 3 ammo bars (self 1); float32 slack
HEAL_HP = 0.8             # below this, with no enemy in my range, no new engage (reset and heal first)
SUPER_HP = 0.5            # super on an enemy in my super range below this (no super damage in the obs: a likely finish)
ESC_HP, ESC_CLOSE = 0.6, 3.0   # super_escape: jump below 60 % hp, or with the threat within 3 tiles (research: Piper jumps
                          # before the dive lands, notes/super_research/piper.md)
LURK_EXIT, LURK_MAX = 3.0, 10.0   # lurk: a diver 3-10 tiles off (closer: about the bush reveal distance, the usual rules)
AMB_HP, AMB_WAIT = 0.5, 5.0   # ambush: hp >= 50 %, wait while the target is within the spring distance + 5 tiles
DUEL_M, DUEL_M_UNK, DUEL_REACT = 0.8, 0.6, 0.3   # ambush duel check: my kill time below 0.8 x the target's (a margin for
                          # what the model leaves out: supers, heals, misses); an unknown enemy (my stats as the prior):
                          # below 0.6 x; the target fires its first attack 0.3 s after mine (it has to see me and turn)
PB_HP, PB_R = 0.6, 1.2   # point_blank: super a target below 60 % or one I out-duel within the full-damage range (shelly.md)
COVER_HP = 0.8            # charge_cover: below this, no charge across open ground at a longer-range enemy (bull.md)
BRAWL_RNG, BRAWL_R = 8.0, 0.9   # avoid_brawl: a shotgun's range <= 8 tiles (Shelly 7.67) and from R 0.9 (a
                          # shotgun / tank wins the even fight against a punch or a dash: edgar.md, mortis.md)
DIVE_RNG, DIVE_R, DIVE_HP = 4.0, 0.9, 0.6   # dive_ranged: an enemy with range >= 4 tiles, R < 0.9, my hp >= 60 % (edgar.md)
HEAL_MATE, HEAL_TWO = 0.6, 0.8   # heal_mate: a mate below 60 %, or two below 80 % (poco.md)
CLOAK_SEE = 4.0           # tiles: enemies see through Sandy's cloak this close (sandy.md, status_check: 1200 units)
CLOAK_FAR = 8.0           # cloak_escape: the nearest enemy 4.5-8 tiles off (farther: low_hp's walk is enough)
BARREL_R, BARREL_GAS = 8 / 3, 3.0   # barrel_zone: blast radius 2.67 tiles; the knockback pushes 3 tiles (dynamike.md)
FIN_SUP_HP = 0.5          # super_finish: below this my super is also a heal (Mortis's bats heal by the damage dealt)
GROUP_D = 4.0             # no_dive_grouped: another enemy this close to the target
# batch pl4 brawler rules (#113 part 2; notes/super_research/attack_super/<brawler>.md). Table numbers: skills.csv
# CastingRange / area_effects Radius / 300 (roles._check asserts them); [?] = a research number with no table row
LINE_W = 1.0              # pierce_line / super_line: a second enemy within 1 tile of the aim line [?] (tara.md, rico.md, sam.md)
SIL_DIVE, SIL_MATE = 4.0, 6.0   # silence_grab: a tank / assassin within 4 tiles of me; a mate within 6 tiles of the target [?] (otis.md)
TURRET_HP = 0.7           # turret_cover: me or a mate within 4 tiles below 70 % (pam.md: "after the first trade") [?]
STEAM_R = 10 / 3          # steam_blast: CookerUltiExplosion Radius 1000; fire on 2+, a target < PB_HP, one behind a wall, or a
STEAM_PEEL = 2.0          # tank / assassin within 2 tiles of me at hp < 50 % (pearl.md: knockback peel) [?]
COIN_BEHIND, COIN_COS = 5.0, np.cos(np.radians(10.0))   # coin_splash: the far enemy <= 5 tiles behind, in a 20 deg cone [?] (penny.md)
CANNON_MIN = 6.0          # cannon_cover: an enemy 6-12 tiles off behind a wall (penny.md: 6-13; the view ends at 12) [?]
MARK_R = 3.0              # mark_barrage: BulletstormUltiMarkArea Radius 900
LEGS_R, LEGS_MAX = 10 / 3, 8.0   # plant_legs: an enemy 3.33-8 tiles off while I stand in a choke (r_t.md: legs ring 3.33) [?]
CHOKE_N = 4               # plant_legs: >= 4 of my 8 neighbour tiles blocked (a lane between walls) [?]
SHIELD_D, SHIELD_TWO = 4.0, 6.0   # shield_engage: the nearest enemy within 4 tiles; or 2+ within 6 (rosa.md) [?]
DROP_SAFE = 4.0           # supply_drop: no enemy within 4 tiles of the drop point ("not in contact", ruffs.md) [?]
GHOST_HP, GHOST_LO, GHOST_HI = 0.4, 3.0, 6.0   # ghost_escape: below 40 %, through a wall to a tile 3-6 tiles off (shade.md) [?]
FLANK_LO, FLANK_HI = 4.0, 10.0   # ghost_flank: a target 4-10 tiles off behind a wall (shade.md) [?]
SPLIT_R = 4.0             # split_hit: another enemy within 4 tiles of the target (spike.md: needles 4.33; surge.md: 4) [?]
SPIKE_LO = 3.0            # split_hit (Spike): the target 3+ tiles off (the needles burst on it) [?]
HEDGE_D, HEDGE_HP, HEDGE_N = 3.0, 0.5, 3   # hedge_block: a chaser within 3 tiles at my hp < 50 %; hedge_trap: >= 3 of the
                          # target's 8 neighbour tiles blocked (next to a wall) [?] (sprout.md)
BLOB_R, BLOB_N = 3.0, 5   # blob_cluster: two enemies within 3 tiles; or one with >= 5 of 8 neighbours blocked (a corner) [?]
NOVA_HP, NOVA_HIT = 0.4, 1100.0   # nova_transform: my hp > 40 %, or a target 2 sword hits kill (MagicalGirlWeaponTransformed
                          # Damage 1100 x POWER each; starr_nova.md)
STU_FLEE = 2.0            # stu_burn: a fleeing enemy within 2 dashes (rush along its line) [?]
STAGE_SAFE = 5.0          # stage_up: no enemy within 5 tiles (surge.md) [?]
PULL_R, PULL_MATE, PULL_GAS = 4.0, 3.0, 2.0   # gravity_pull: BlackHoleUltiSuck Radius 1200 (4 tiles); a mate within 3 tiles of
                          # the target, the gas within 2 (tara.md) [?]
HEAD_REACH = 6.0          # head_hunt: the homing head hunts an enemy within 6 tiles (tick.md) [?]; its 2000 burst is not in the
                          # tables (ClusterBombPetExplosion Damage 99), so it goes on a target below SUPER_HP or behind a wall
RING = (8 / 3, 10 / 3)    # ring_band: DomainDamageArea InnerRadius 800 - Radius 1000 (75 % inside the inner radius)
HEX_HP, HEX_NEAR, HEX_GAS = 0.5, 5.0, 2.0   # hex_tank: a target >= 50 %, 2+ of its mates within 5 tiles of it or the gas within 2,
                          # no other enemy within 5 tiles of me (willow.md) [?]
COVER_LO = 4.0            # lantern_lob / lead_strike: a covered enemy 4 tiles .. my range off (willow.md, ziggy.md) [?]
STORM_LO, STORM_W = 5.0, 3.0   # storm_lane: 2+ enemies within 3 tiles of the line 5 .. 13.33 tiles out (ziggy.md) [?]
CB_EVERY = 8.0            # s: at most one bush check this often (a check_bush intent lasts <= 2 s; the rest of the time
                          # farm / hide / explore run)
_C = 12                   # my grid cell (row and column)
_S = O.SEG.index
_WALK = np.isin(np.arange(len(O.SEG) + 1), [_S(c) for c in ("floor", "bush", "slow_tile", "fast_tile", "ice")])   # = env_v5._WALK
_PASS = _WALK | np.isin(np.arange(len(O.SEG) + 1), [_S("poison"), O.UNKNOWN])   # walk through gas / unseen tiles, not wall / water
_T0 = int(O.COND_SLIDERS[9]) + 1          # cond: team size one-hot (3) after the first 10 sliders, then cubes, left
_CUBES, _LEFT = _T0 + 3, _T0 + 4
_SL = {k: int(i) for k, i in zip(O.SLIDERS, O.COND_SLIDERS)}
_E = {k: 1 + O.ENT.index(k) for k in ("enemy", "teammate", "power_box", "power_cube")}   # class one-hot columns
_D8 = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy]
_JJ, _II = np.mgrid[0:O.G, 0:O.G]
_OX0, _OY0 = _II - _C + 0.5, _JJ - _C + 0.5    # tile centre - my tile's corner (View: - sub = tile centre - me)
_SOL3 = np.array([_S("poison"), _S("bush"), _S("out_of_bounds")])[:, None, None]   # View: poison, bush, edge
_OFF2 = ((_II.ravel()[:, None] - _II.ravel()) ** 2 + (_JJ.ravel()[:, None] - _JJ.ravel()) ** 2).astype(np.int16)   # (G G, G G)
                          # squared tile offset between two tiles (View.dist_to)
for _a in (_JJ, _II, _OX0, _OY0, _OFF2): _a.setflags(write=False)


def dir8(dx, dy):
    """compass word of an offset (x right, y down: N = up on the screen)"""
    a = np.degrees(np.arctan2(-dy, dx)) % 360.0
    return ("E", "NE", "N", "NW", "W", "SW", "S", "SE")[int((a + 22.5) // 45) % 8]


def tiles(d):
    d = max(int(round(float(d))), 1)
    return "%d tile%s" % (d, "" if d == 1 else "s")


def _solid(m):
    """m and at least one 4-neighbour also m (a single wrong seg tile does not count)"""
    p = np.zeros((m.shape[0] + 2, m.shape[1] + 2), m.dtype); p[1:-1, 1:-1] = m   # = np.pad(m, 1), without its overhead
    return m & (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])


def strength(hpf, base, cubes):
    """effective HP x damage factor (module doc): hp fraction x (POWER base + 400 c) x (1 + 0.1 c)"""
    return hpf * (POWER * base + CUBE_HP * cubes) * (1.0 + CUBE_DMG * cubes)


def kill_time(dmg, hp, ammo, wp):
    """s until attacks of dmg each (the first at t = 0, ammo bars in hand, roles.weapon wp's gap / reload) deal hp: the
    k-th attack at max((k - 1) x gap, (k - ammo) x reload); inf with no damage"""
    if hp <= 0: return 0.0
    if dmg <= 0: return np.inf
    k = int(np.ceil(hp / dmg - 1e-4))                   # float32 hp fractions: 6000.0001 is 2 hits of 3000
    return max((k - 1) * wp["gap"], (k - ammo) * wp["reload"], 0.0)


def duel(me, foe, hp_me, hp_foe, c_me, c_foe, d, ammo):
    """the ambush's close-range duel with first strike (module doc R3) at d tiles: (my kill time, the target's) in s.
    me / foe = brawler names (foe None: my own as the prior), hp_* = hit points now, c_* = cubes held, ammo = my bars"""
    import roles as RO
    wm = RO.weapon(me); wf = RO.weapon(foe or me)
    t_me = kill_time(POWER * RO.attack_at(wm, d) * (1.0 + CUBE_DMG * c_me), hp_foe, ammo, wm)
    t_foe = DUEL_REACT + kill_time(POWER * RO.attack_at(wf, d) * (1.0 + CUBE_DMG * c_foe), hp_me, wf["ammo"], wf)
    return t_me, t_foe


def steps(pas, a):
    """(H, W) BFS steps from tile a = (x, y) over pas (H, W) bool, 8 neighbours, a diagonal only when both side tiles
    pass (no corner cutting; overlay.path's moves at cost 1 each); inf where unreachable. a itself always counts"""
    H, W = pas.shape; pas = pas.copy(); pas[a[1], a[0]] = True
    pp = np.zeros((H + 2, W + 2), bool); pp[1:-1, 1:-1] = pas
    sh = lambda m, dx, dy: m[1 - dy:1 - dy + H, 1 - dx:1 - dx + W]   # out[y, x] = m[y - dy, x - dx]
    mv = np.stack([pas & sh(pp, 0, dy) & sh(pp, dx, 0) if dx and dy else pas for dx, dy in _D8]).reshape(8, H * W)
    idx = _shift_idx(H, W); a0 = int(a[1]) * W + int(a[0])
    d = np.full(H * W, np.inf); seen = np.zeros(H * W, bool); seen[a0] = True; d[a0] = 0
    front = np.zeros(H * W + 1, bool); front[a0] = True; k = 0   # front[-1] = False: the off-grid source of every shift
    while True:                                          # one ring a pass: all 8 moves at once through idx
        nxt = (front[idx] & mv).any(0); nxt &= ~seen
        if not nxt.any(): break
        k += 1; seen |= nxt; d[nxt] = k; front[:-1] = nxt
    return d.reshape(H, W)


@functools.lru_cache(8)
def _shift_idx(H, W):
    """(8, H x W) indices into a flat (H x W + 1,) front: move _D8[i] reaches [y, x] from [y - dy, x - dx], the last
    element (always False) where that tile is off the grid"""
    yy, xx = np.mgrid[0:H, 0:W]; out = []
    for dx, dy in _D8:
        sy, sx = yy - dy, xx - dx
        out.append(np.where((sy >= 0) & (sy < H) & (sx >= 0) & (sx < W), sy * W + sx, H * W).ravel())
    o = np.stack(out); o.setflags(write=False); return o


def path(walk, a, b):
    """8-neighbour A* on walk (H, W) bool from tile a = (tx, ty) to b; diagonals only when both side tiles are walkable;
    [] when b cannot be reached (the same search as overlay.path, so a drawn path and a planner target agree)"""
    Hh, Ww = walk.shape; a = (int(a[0]), int(a[1])); b = (int(b[0]), int(b[1]))
    ok = lambda t: 0 <= t[0] < Ww and 0 <= t[1] < Hh and bool(walk[t[1], t[0]])
    if not ok(b): return []
    hfn = lambda t: max(abs(t[0] - b[0]), abs(t[1] - b[1])) + 0.414 * min(abs(t[0] - b[0]), abs(t[1] - b[1]))
    g = {a: 0.0}; prev = {}; q = [(hfn(a), a)]          # the start tile may be unwalkable (a bush edge, the gas): searched from
    while q:
        _, t = heapq.heappop(q)
        if t == b:
            out = [t]
            while t in prev: t = prev[t]; out.append(t)
            return out[::-1]
        for ddx, ddy in _D8:
            n = (t[0] + ddx, t[1] + ddy)
            if not ok(n): continue
            if ddx and ddy and not (ok((t[0] + ddx, t[1])) and ok((t[0], t[1] + ddy))): continue
            c = g[t] + (1.414 if ddx and ddy else 1.0)
            if c < g.get(n, np.inf):
                g[n] = c; prev[n] = t; heapq.heappush(q, (c + hfn(n), n))
    return []


def _name(row):
    """the brawler whose stats a known row carries (obs_v5.id_lut name; live: the countdown name)"""
    names, lut = O.id_lut(); d = ((lut[:-1] - row[O.ID0:O.ID0 + 13].astype(np.float32)) ** 2).sum(1)
    return names[int(d.argmin())]


@functools.lru_cache(4096)
def _me_name(st):
    """my brawler from my cond stats (cond[:13] = brawler_stats; bytes key)"""
    names, lut = O.id_lut(); d = ((lut[:-1] - np.frombuffer(st, np.float32)) ** 2).sum(1)
    return names[int(d.argmin())]


class View:
    """one agent's observation rows, read for the rules. ecubes (N_ENT,) = cubes held per row (None = the prior)"""

    def __init__(self, self8, ent, grid, cond, sub=(0.5, 0.5), noisy=True, ecubes=None, since_cb=None):
        self.hp, self.ammo, self.inbush = float(self8[0]), float(self8[1]), bool(self8[5] > 0.5)
        self.sup = bool(self8[2] > 0.5)
        c = np.asarray(cond, np.float64); self.c = c
        self.srng, self.satk = c[12] * 10.0, bool(c[9] > 0.5)   # own super range (tiles), the super is an attack
        self.w = {k: float(c[i]) for k, i in _SL.items()}
        self.rng = max(c[0] * 10.0, 2.0)          # own range in tiles (floor 2 = env_v5's 600 units)
        self.thrower, self.maxhp = bool(c[6] > 0.5), c[8] * 10000.0
        self.team = int(np.argmax(c[_T0:_T0 + 3])) + 1; self.left = c[_LEFT] * 10.0; self.cubes = c[_CUBES] * 10.0
        e = np.asarray(ent, np.float64); on = e[:, 0] > 0.5; cls = 1 + np.argmax(e[:, 1:1 + len(O.ENT)], 1)
        rows = lambda k: np.flatnonzero(on & (cls == _E[k]))
        self.e = e
        # noisy obs: a row counts once confirmed: tracked (velocity != 0: matched to the last decision's detection; a new
        # one, e.g. a false detection, has velocity 0) or, players, identity known. Clean obs (noisy False): every row
        trk = (e[:, O.VEL] != 0) | (e[:, O.VEL + 1] != 0)
        ok = np.ones(len(e), bool) if not noisy else trk | (e[:, O.ID_KNOWN] > 0.5)
        okb = np.ones(len(e), bool) if not noisy else trk
        sel = lambda k, m: (lambda r: r[m[r]])(rows(k))
        self.foes, self.mates, self.boxes, self.cubes_at = sel("enemy", ok), sel("teammate", ok), sel("power_box", okb), sel("power_cube", okb)
        self.xy = e[:, O.XY:O.XY + 2] * 10.0; self.d = np.hypot(self.xy[:, 0], self.xy[:, 1])
        self.ehp, self.known = e[:, O.HP], e[:, O.ID_KNOWN] > 0.5
        self.erng, self.esup = e[:, O.ID0] * 10.0, e[:, O.ID0 + 12] * 10.0
        self.thrown, self.melee, self.emax = e[:, O.ID0 + 6] > 0.5, e[:, O.ID0 + 7] > 0.5, e[:, O.ID0 + 8] * 10000.0
        self.edash = e[:, O.ID0 + 10] > 0.5              # a dash / jump super (BehaviorType Charge)
        cl = e[:, O.CLS:O.F_ENT]; self.ecls = np.where(cl.max(1) > 0.5, cl.argmax(1), -1)   # O.CLASSES index, -1 unknown (v5.11)
        self.prof = self.me = None                       # my roles.profile and brawler name (RulePlanner(roles=True))
        self.wall = e[:, O.LOS] > 0.5
        self.reach = np.where(self.known, np.minimum(np.maximum(self.erng, self.esup), 12.0), self.rng)   # known: range / super
        # strength (module doc); enemy cubes: the row's count when read (OBS v5.10), else the prior = my own count
        self.ecubes = (np.where(e[:, O.CUB + 1] > 0.5, e[:, O.CUB] * 10.0, self.cubes) if ecubes is None
                       else np.asarray(ecubes, np.float64))
        self.smine = strength(self.hp, self.maxhp, self.cubes)
        self.S = strength(self.ehp, np.where(self.known, self.emax, self.maxhp), self.ecubes)
        self.R = self.S / max(self.smine, 1.0)
        g = np.asarray(grid); self.g = g
        self.ox, self.oy = _OX0 - float(sub[0]), _OY0 - float(sub[1])   # tile centre - me, tiles
        self.td = np.hypot(self.ox, self.oy)
        self.walk = _WALK[g] & (g != _S("poison"))
        m = g[None] == _SOL3; p = np.zeros((3, g.shape[0] + 2, g.shape[1] + 2), bool); p[:, 1:-1, 1:-1] = m   # _solid of each
        self.poison, self.bush, self.edge = m & (p[:, :-2, 1:-1] | p[:, 2:, 1:-1] | p[:, 1:-1, :-2] | p[:, 1:-1, 2:])
        self._steps = None; self._dist = {}               # lazy BFS steps, dist_to results by mask content
        self.since_cb = np.inf if since_cb is None else float(since_cb)   # s since my last bush check
        self.sub = (float(sub[0]), float(sub[1]))

    @property
    def steps(self):
        """(G, G) BFS steps from my tile (module doc: wall-aware targets), computed on first use"""
        if self._steps is None: self._steps = steps(~_solid(~_PASS[self.g]), (_C, _C))
        return self._steps

    def name(self, k):
        """an enemy row as text: its brawler when known"""
        return _name(self.e[k]) if self.known[k] else "enemy"

    def dist_to(self, mask):
        """(G, G) tiles from every tile centre to the nearest tile of mask (inf without one); read-only, computed once per
        mask content (the rules ask for the poison's several times a decision)"""
        mask = np.asarray(mask); key = (mask.shape, mask.dtype.str, mask.tobytes())
        out = self._dist.get(key)
        if out is not None: return out
        if not mask.any(): out = np.full(self.g.shape, np.inf)
        else:
            p = np.ones((mask.shape[0] + 2, mask.shape[1] + 2), bool); p[1:-1, 1:-1] = mask   # = np.pad(.., constant True)
            # the nearest tile of mask from outside it is on its rim
            rim = mask & ~(p[:-2, :-2] & p[:-2, 1:-1] & p[:-2, 2:] & p[1:-1, :-2] & p[1:-1, 2:] & p[2:, :-2] & p[2:, 1:-1] & p[2:, 2:])
            # hypot only for the rim tiles at the smallest integer tile offset of each tile: offsets one apart in squared
            # length differ by >= 1/70 tile in length, far above the float error, so that min is the min over the whole rim
            ti, ri = np.flatnonzero(~mask), np.flatnonzero(rim)
            if not len(ri): np.zeros((mask.size, 0)).min(-1)   # no rim (mask all True): the ValueError of the full min
            d2 = _OFF2[ri][:, ti]; rr, tt = np.nonzero(d2 == d2.min(0)); t, r = ti[tt], ri[rr]   # (rim, tile)
            ox, oy = self.ox.ravel(), self.oy.ravel(); hm = np.full(d2.shape, np.inf)
            hm[rr, tt] = np.hypot(ox[t] - ox[r], oy[t] - oy[r])
            out = np.zeros(mask.size); out[ti] = hm.min(0)
            out = out.reshape(mask.shape)
        out.setflags(write=False); self._dist[key] = out; return out

    def tile_pick(self, ok, key):
        """(dx, dy) of the tile with the smallest key among ok, or None"""
        if not ok.any(): return None
        k = np.where(ok, key, np.inf); j = np.unravel_index(int(np.argmin(k)), k.shape)
        return float(self.ox[j]), float(self.oy[j])

    def reach_pick(self, ok, key=None):
        """tile_pick among the reachable tiles of ok by key (None: steps, ties to the nearer tile); with none of ok
        reachable, among all of ok (None: straight distance), the straight-line pick"""
        st = self.steps; r = ok & np.isfinite(st)
        if r.any(): return self.tile_pick(r, st + 0.01 * self.td if key is None else key)   # 0.01 x td < 1 step
        return self.tile_pick(ok, self.td if key is None else key)

    def diver(self, k):
        """a KNOWN enemy that wins up close: melee, short range or a dash / jump super (module doc: role rules)"""
        return bool(self.known[k] and (self.melee[k] or self.erng[k] <= 5.5 or self.edash[k]))

    def close_fighter(self, k):
        """a KNOWN tank, or a shotgun damage dealer (>= 3 bullets with a spread, range <= 8 tiles): wins the even close fight"""
        c = O.CLASSES[self.ecls[k]] if self.ecls[k] >= 0 else None
        shot = self.e[k, O.ID0 + 5] * 10 >= 3 and self.e[k, O.ID0 + 4] > 0 and self.erng[k] <= BRAWL_RNG
        return bool(self.known[k] and not self.thrown[k] and (c == "tank" or (c == "damage_dealer" and shot)))

    def dive(self, k):
        """its dive reach in tiles: max(range, super range for a dash super), cap 12"""
        return float(min(max(self.erng[k], self.esup[k] if self.edash[k] else 0.0), 12.0))

    def finish(self, k):
        return self.ehp[k] < FINISH and self.d[k] <= self.rng

    def hit_points(self, k):
        """row k's hit points now: hp fraction x (POWER x max hp + 400 cubes), max hp known or else mine (module doc)"""
        return float(self.ehp[k] * (POWER * (self.emax[k] if self.known[k] else self.maxhp) + CUBE_HP * self.ecubes[k]))

    def engage_ok(self, k, aggressive):
        """the engage test (module doc) of enemy row k -> None | "finish" | "weak" | "aggressive" """
        if self.d[k] > 12.0: return None                 # intent.candidates' engage reach
        if self.finish(k): return "finish"
        if self.ammo < AMMO_MIN: return None
        if self.hp < HEAL_HP and not any(self.d[j] <= self.rng for j in self.foes): return None   # healing: no new fight
        if self.R[k] < WEAK: return "weak"
        if self.R[k] < AGG_R and self.d[k] <= self.rng and aggressive: return "aggressive"
        return None


def pick(rule, kind, dx=0.0, dy=0.0, slot=-1, obj=None, reason="", **mode):
    """mode (role rules): mode "escape" (super at a point) / "quiet" (hide), threat = (dx, dy) of the enemy it is about,
    near = tiles (quiet: achieved when the threat comes this close)"""
    return {"rule": rule, "kind": kind, "dx": float(dx), "dy": float(dy), "slot": int(slot), "obj": obj, "reason": reason, **mode}


class RulePlanner:
    """decide(): the rules on one agent's observation rows; plan(): the env_v5.Env hook (world target, anchors).
    noisy = the observation has detector noise (trainer --noise 1, live): rows count once confirmed (module doc)"""

    def __init__(self, noisy=True, roles=False):
        self.noisy, self.roles = bool(noisy), bool(roles)

    def decide(self, self8, ent, grid, cond, sub=(0.5, 0.5), ecubes=None, since_cb=None):
        """since_cb = seconds since this agent's last check_bush intent started (None = never; Env: s.it[p]["cb_n"])"""
        v = View(self8, ent, grid, cond, sub, self.noisy, ecubes, since_cb)
        if self.roles:
            import roles as RO
            v.me = _me_name(np.asarray(cond, np.float32)[:13].tobytes()); v.prof = RO.profile(v.me)
            v.srng = max(v.srng, float(v.prof.get("sreach") or 0.0))   # Mico's steered flight: no table super range
        for r in RULES[:-1]:
            out = getattr(self, "_" + r)(v)
            if out is not None: return out
        return pick("none", "none", reason="no plan fits: free play")

    # ---------------------------------------------------------------- helpers
    def _away(self, v, rule, x, y, why):
        """leave the point (x, y): avoid it (R 8) when closer than AVOID_MAX (the reason names the best reachable escape
        tile's direction), else move_to a reachable walkable tile ~4 tiles away"""
        d = float(np.hypot(x, y)); ux, uy = (-x / d, -y / d) if d > 1e-6 else (1.0, 0.0)
        if d < AVOID_MAX:                                # escape direction: straight away while that way is open
            st = v.steps; open_ = v.walk & (np.hypot(v.ox - 3 * ux, v.oy - 3 * uy) <= 1.0) & (st <= 5)
            ex, ey = ux, uy
            if not open_.any():                          # walled: the reachable tile <= 4 tiles off, farthest from it
                de = np.hypot(v.ox - x, v.oy - y)
                esc = v.tile_pick(v.walk & (st <= 6) & (v.td >= 1.0) & (v.td <= 4.0) & (de > d), -de + 0.01 * st)
                if esc is not None: ex, ey = esc
            return pick(rule, "avoid", x, y, reason="%s %s" % (why, dir8(ex, ey)))
        tx, ty = 4 * ux, 4 * uy; near = np.hypot(v.ox - tx, v.oy - ty)
        t = v.reach_pick(v.walk & (near <= 2.0), near)
        tx, ty = t if t is not None else (tx, ty)
        return pick(rule, "move_to", tx, ty, reason="%s %s" % (why, dir8(tx, ty)))

    def _who(self, v, k):
        ex, ey = v.xy[k]; return "%s %s %s" % (v.name(k), tiles(v.d[k]), dir8(ex, ey))

    def _cubes_vs(self, v, k):
        """", 6 cubes vs my 1" when either side holds cubes (with the prior both are mine), else "" """
        ec, mc = int(round(v.ecubes[k])), int(round(v.cubes))
        return ", %d cubes vs my %d" % (ec, mc) if ec or mc else ""

    def _from_gas(self, v, lo, hi, avoid=()):
        """a reachable walkable tile lo..hi tiles from the poison on the side away from its centroid (steps key);
        avoid = [(x, y, r)] discs left out unless nothing else is left"""
        pd = v.dist_to(v.poison); cx, cy = v.ox[v.poison].mean(), v.oy[v.poison].mean()
        ok = v.walk & (pd >= lo) & (pd <= hi); away = ok & (v.ox * cx + v.oy * cy < 0)
        safe = np.ones_like(ok)
        for x, y, r in avoid: safe &= np.hypot(v.ox - x, v.oy - y) > r
        for m in (away & safe, ok & safe, away, ok):
            if m.any(): return v.reach_pick(m), (cx, cy)
        return None, (cx, cy)

    # ---------------------------------------------------------------- the rules (RULES order)
    def _gas(self, v):
        if not v.poison.any(): return None
        dme = float(v.td[v.poison].min())
        if dme > 2.0: return None
        t, (cx, cy) = self._from_gas(v, 3.0, np.inf)
        if t is None:                                    # nothing safe in view: straight away from the poison
            n = np.hypot(cx, cy)
            if n < 0.5: return None
            t = (-5 * cx / n, -5 * cy / n)
        where = "in the gas" if v.g[_C, _C] == _S("poison") else "gas %s away" % tiles(max(dme, 1.0))
        return pick("gas", "move_to", *t, reason="%s: moving %s out of it" % (where, dir8(*t)))

    def _rotate(self, v):
        if not v.poison.any() or 1.5 < v.left < 2.5: return None   # 2 teams left: endgame holds the gas edge instead
        dme = float(v.td[v.poison].min())
        if dme > 5.0: return None                        # gas (<= 2) has already fired when it is closer
        strong = [(v.xy[k, 0], v.xy[k, 1], v.reach[k] + 1.0) for k in v.foes if v.R[k] >= 1.0]
        t, (cx, cy) = self._from_gas(v, 5.0, 7.0, strong)   # 5-7 tiles: past rotate's own trigger, a short walk
        if t is None or np.hypot(*t) < 0.75: return None
        return pick("rotate", "move_to", *t, reason="gas %s %s: rotating %s early" % (tiles(dme), dir8(cx, cy), dir8(*t)))

    def _low_thr(self, v):
        return float(np.clip(0.35 + 0.1 * (v.w["retreat"] - 1.0), 0.25, 0.45))   # retreat style: earlier / later

    def _low_hp(self, v):
        thr = self._low_thr(v)
        if v.hp >= thr or not len(v.foes): return None
        th = [k for k in v.foes if v.d[k] <= 1.2 * v.reach[k]]
        if not th: return None
        k = min(th, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        who = self._who(v, k) + (" (reach %s)" % tiles(v.reach[k]) if v.known[k] else "")
        why = "hp %d %%, %s" % (round(100 * v.hp), who)
        de = np.hypot(v.ox - ex, v.oy - ey)
        t = v.reach_pick(v.bush & (v.td >= 1.0) & (v.td <= 4.0) & (de >= v.d[k] + 1.0), v.td)
        if t is not None:
            return pick("low_hp", "hide", *t, reason="%s: hiding in a bush %s %s" % (why, tiles(np.hypot(*t)), dir8(*t)))
        return self._away(v, "low_hp", ex, ey, why + ": disengaging")

    def _role(self, v, r):
        return self.roles and v.prof is not None and r in v.prof["roles"]

    def _mytile(self, v):
        return float(v.ox[_C, _C]), float(v.oy[_C, _C])

    def _super_escape(self, v):
        if not (self._role(v, "escape_dash") and v.sup and v.srng > 0 and len(v.foes)): return None
        th = [k for k in v.foes if (v.diver(k) and v.d[k] <= v.dive(k) + 1.0) or (v.R[k] >= 1.0 and v.d[k] <= v.reach[k])]
        if not th: return None
        k = min(th, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        swarm = sum(v.d[j] <= 4.0 for j in v.foes) >= 2
        if not (v.hp < ESC_HP or v.d[k] <= ESC_CLOSE or swarm): return None
        de = np.min([np.hypot(v.ox - v.xy[j, 0], v.oy - v.xy[j, 1]) for j in v.foes], 0)   # tile -> nearest enemy
        ok = v.walk & (v.td >= 0.6 * v.srng) & (v.td <= v.srng) & (v.ox * ex + v.oy * ey < 0)   # the far side of the threat
        if v.poison.any(): ok &= v.dist_to(v.poison) >= 3.0
        t = v.tile_pick(ok, -(de + 1.0 * v.bush))          # the jump passes walls: no steps, the landing tile must be walkable
        if t is None: return None
        why = "hp %d %%, %s" % (round(100 * v.hp), self._who(v, k)) + (", 2+ enemies close" if swarm else "")
        return pick("super_escape", "super", *t, slot=k, mode="escape", threat=(float(ex), float(ey)),
                    reason="%s: jumping %s %s (super)" % (why, tiles(np.hypot(*t)), dir8(*t)))

    def _has(self, v, rule):
        return self.roles and v.prof is not None and rule in v.prof["rules"]

    def _dash_escape(self, v):
        if not (self._has(v, "dash_escape") and len(v.foes) and v.ammo >= 1.0 / 3 - 1e-3): return None
        thr = self._low_thr(v)
        th = [k for k in v.foes if (v.hp < thr and v.d[k] <= 1.2 * v.reach[k]) or (v.R[k] >= OUT_R and v.d[k] <= v.reach[k] + 2.0)]
        if not th: return None
        k = min(th, key=lambda j: v.d[j]); ex, ey = v.xy[k]; dash = float(v.prof.get("adash") or 2.67)
        de = np.min([np.hypot(v.ox - v.xy[j, 0], v.oy - v.xy[j, 1]) for j in v.foes], 0)
        away = (v.ox * ex + v.oy * ey) < 0.3 * v.td * v.d[k]   # not toward it (> ~70 deg off its direction): walls allowed for
        ok = v.walk & (v.td >= 1.5 * dash) & (v.td <= max(2.5 * dash, 4.0)) & away & np.isfinite(v.steps)   # a side escape
        if v.poison.any(): ok &= v.dist_to(v.poison) >= 2.0
        key = de + 1.0 * v.bush
        if v.prof.get("lane"): key = key + 2.0 * self._lane(v, dash)   # a wall cuts the dash short (Mortis)
        t = v.tile_pick(ok, -key)
        if t is None: return None
        why = "hp %d %%, %s" % (round(100 * v.hp), self._who(v, k)) if v.hp < thr else self._who(v, k) + " (x%.1f my strength)" % v.R[k]
        return pick("dash_escape", "move_to", *t, reason="%s: dashing %s (attack)" % (why, dir8(*t)))

    def _lane(self, v, dash):
        """(G, G) True where the straight line from me toward the tile is walkable for the first dash (dash tiles)"""
        n = np.maximum(v.td, 1e-6); ok = np.ones(v.g.shape, bool)
        for f in np.linspace(0.15, 1.0, 6):
            s = np.minimum(f * dash / n, 1.0)            # a point f x dash along the line (not past the tile)
            ii = np.clip(np.floor(_C + v.sub[0] + v.ox * s).astype(int), 0, O.G - 1)
            jj = np.clip(np.floor(_C + v.sub[1] + v.oy * s).astype(int), 0, O.G - 1)
            ok &= v.walk[jj, ii] | (v.g[jj, ii] == _S("poison"))
        return ok

    def _snipe_band(self, v):
        if not (self._has(v, "snipe_band") and v.prof.get("band") and len(v.foes)): return None
        if any(v.diver(j) and v.d[j] <= 5.0 for j in v.foes): return None   # keep_away / lurk / super_escape handle it
        agg = v.w["aggressive"] >= 1.2; ok = [k for k in v.foes if v.engage_ok(k, agg)]
        kite = [k for k in v.foes if k not in ok and v.d[k] <= 6.0 and v.R[k] < OUT_R and v.ammo >= 1.0 / 3 - 1e-3]   # piper.md
        if not ok and not kite: return None                                       # max_range_kite: too close to trade
        lo, hi = v.prof["band"]; mid = 0.5 * (lo + hi)
        k = min(ok, key=lambda j: (v.engage_ok(j, agg) != "finish", v.d[j])) if ok else min(kite, key=lambda j: v.d[j])
        how = ("stepping back to %s to snipe" if v.d[k] < lo else "closing to %s to snipe" if v.d[k] > hi else "sniping from %s") % tiles(mid)
        if not ok: how = "too close: " + how
        return pick("snipe_band", "engage", *v.xy[k], slot=k, mode="band", band=(float(lo), float(hi)),
                    reason="%s at %d %%: %s" % (self._who(v, k), round(100 * v.ehp[k]), how))

    # ---------------------------------------------------------------- brawler rules (module doc B3-B14; roles.py `rules`)
    def _grouped(self, v, k):
        """guard no_dive_grouped: k is above 90 % with another enemy within GROUP_D tiles of it"""
        return self._has(v, "no_dive_grouped") and v.ehp[k] >= 0.9 and any(
            j != k and np.hypot(*(v.xy[j] - v.xy[k])) <= GROUP_D for j in v.foes)

    def _blocked(self, v, ex, ey):
        """(G, G) True where the straight line from the tile to the point (ex, ey) crosses a projectile-blocking tile"""
        out = np.zeros(v.g.shape, bool)
        for f in np.linspace(0.1, 0.9, 9):
            ii = np.clip(np.floor(_C + v.sub[0] + v.ox + f * (ex - v.ox)).astype(int), 0, O.G - 1)
            jj = np.clip(np.floor(_C + v.sub[1] + v.oy + f * (ey - v.oy)).astype(int), 0, O.G - 1)
            out |= O._BLOCK_PJ[v.g[jj, ii]]
        return out

    def _cloak_escape(self, v):
        if not (self._has(v, "cloak_escape") and v.sup and v.hp < self._low_thr(v) and len(v.foes)): return None
        k = min(v.foes, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        if not CLOAK_SEE + 0.5 <= v.d[k] <= CLOAK_FAR: return None   # within 4 tiles it sees me anyway; farther: walk
        if any(v.known[j] and v.thrown[j] and v.d[j] <= v.erng[j] + 1.0 for j in v.foes): return None   # splash hits the cloud
        ok = v.walk & (v.td >= 1.0) & (v.td <= 2.0) & (v.ox * ex + v.oy * ey < 0)   # behind me
        t = v.reach_pick(ok, -np.hypot(v.ox - ex, v.oy - ey)) if ok.any() else self._mytile(v)
        return pick("cloak_escape", "super", *t, slot=k, mode="escape", threat=(float(ex), float(ey)),
                    reason="hp %d %%, %s: dropping the sandstorm, slipping %s" % (round(100 * v.hp), self._who(v, k), dir8(-ex, -ey)))

    def _heal_panic(self, v):
        if not (self._has(v, "heal_panic") and v.sup and v.srng > 0 and v.hp < self._low_thr(v) and len(v.foes)): return None
        th = [k for k in v.foes if v.d[k] <= 1.2 * v.reach[k]]
        if not th: return None
        k = min(th, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        if (v.bush & (v.td >= 1.0) & (v.td <= 4.0) & (np.hypot(v.ox - ex, v.oy - ey) >= v.d[k] + 1.0)).any(): return None   # low_hp hides
        ms = [m for m in v.mates if v.d[m] <= v.srng]
        why = "hp %d %%, %s, no bush" % (round(100 * v.hp), self._who(v, k)); hw, hs = self._heal_word(v)
        if ms:
            m = min(ms, key=lambda j: v.ehp[j])
            return pick("heal_panic", "super", *v.xy[m], slot=m, mode="heal", reason=why + ": %s over my mate %s %s" % (hw, tiles(v.d[m]), dir8(*v.xy[m])), **hs)
        return pick("heal_panic", "super", *self._mytile(v), mode="heal", reason=why + ": %s to heal" % hw, **hs)

    def _heal_word(self, v):
        """the heal super's word for the reasons (roles hword: Encore, turret, splash) and the pick's extra: a turret heals
        once it lands, then once a second (heal_s = intent.HEAL_SLOW_S, the achieved window after the fire)"""
        return v.prof.get("hword") or "Encore", (dict(heal_s=I.HEAL_SLOW_S) if v.prof.get("hslow") else {})

    def _point_blank(self, v):
        if not (self._has(v, "point_blank") and v.sup and v.satk and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= v.prof["pb"]]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        if v.ehp[k] < PB_HP or v.R[k] < PB_R:
            return pick("point_blank", "super", *v.xy[k], slot=k, reason="%s at %d %%: point-blank super" % (self._who(v, k), round(100 * v.ehp[k])))
        if v.hp < self._low_thr(v):
            return pick("point_blank", "super", *v.xy[k], slot=k, reason="hp %d %%, %s: super knockback" % (round(100 * v.hp), self._who(v, k)))
        return None

    def _avoid_brawl(self, v):
        if not self._has(v, "avoid_brawl"): return None
        th = [k for k in v.foes if v.close_fighter(k) and BRAWL_R <= v.R[k] < OUT_R and v.d[k] <= v.erng[k] + 2.0 and not v.finish(k)]
        if not th: return None
        k = min(th, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        return self._away(v, "avoid_brawl", ex, ey, "%s, a close fighter (x%.1f my strength): staying away" % (self._who(v, k), v.R[k]))

    def _charge_cover(self, v):
        if not (self._has(v, "charge_cover") and v.sup and v.hp < COVER_HP and len(v.foes)): return None
        th = [k for k in v.foes if v.known[k] and not v.wall[k] and v.erng[k] >= 1.5 * v.rng and v.d[k] <= v.erng[k] and v.ehp[k] >= FINISH]
        if not th: return None
        k = min(th, key=lambda j: v.d[j]); ex, ey = v.xy[k]; st = v.steps
        why = "%s in the open: holding the charge" % self._who(v, k)
        t = v.tile_pick(v.bush & (v.td >= 1.0) & (v.td <= 5.0) & (st <= 6), st + 0.01 * v.td)
        if t is not None: return pick("charge_cover", "hide", *t, reason="%s, bush %s %s" % (why, tiles(np.hypot(*t)), dir8(*t)))
        t = v.tile_pick(v.walk & (v.td >= 1.0) & (st <= 5) & self._blocked(v, ex, ey), st + 0.01 * v.td)
        if t is None: return None
        return pick("charge_cover", "move_to", *t, reason="%s, behind the wall %s %s" % (why, tiles(np.hypot(*t)), dir8(*t)))

    def _dive_ranged(self, v):
        if not (self._has(v, "dive_ranged") and v.sup and v.srng > v.rng and v.hp >= DIVE_HP): return None
        ks = [k for k in v.foes if v.known[k] and v.erng[k] >= DIVE_RNG and v.rng < v.d[k] <= v.srng
              and (v.R[k] < DIVE_R or v.ehp[k] < 0.4) and not self._grouped(v, k)]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("dive_ranged", "super", *v.xy[k], slot=k, reason="%s at %d %% (range %d): jumping on it (super)" % (
            self._who(v, k), round(100 * v.ehp[k]), round(v.erng[k])))

    def _heal_mate(self, v):
        if not (self._has(v, "heal_mate") and v.sup and v.srng > 0 and v.team > 1 and len(v.mates)): return None
        ms = [m for m in v.mates if v.d[m] <= v.srng]
        hurt = [m for m in ms if v.ehp[m] < HEAL_MATE] or ([m for m in ms if v.ehp[m] < HEAL_TWO] if sum(v.ehp[m] < HEAL_TWO for m in ms) >= 2 else [])
        if not hurt: return None
        m = min(hurt, key=lambda j: (v.ehp[j], v.d[j])); hw, hs = self._heal_word(v)
        return pick("heal_mate", "super", *v.xy[m], slot=m, mode="heal", reason="mate %s %s at %d %%%s: %s to heal" % (
            tiles(v.d[m]), dir8(*v.xy[m]), round(100 * v.ehp[m]), " behind a wall" if v.wall[m] else "", hw), **hs)

    def _super_finish(self, v):
        if not (self._has(v, "super_finish") and v.sup and v.satk and v.srng > 0 and len(v.foes)): return None
        whole = float(v.prof.get("sfin") or 0.0) or POWER * float(v.prof.get("sdmg") or 0.0)   # measured (power 11), else the table's
        dmg = whole * (1.0 + CUBE_DMG * v.cubes); dash = float(v.prof.get("adash") or 0.0)
        ks = [k for k in v.foes if v.d[k] <= v.srng and v.hit_points(k) <= dmg and (v.ammo < 1.0 / 3 - 1e-3 or v.d[k] > dash)]
        if ks:
            k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
            return pick("super_finish", "super", *v.xy[k], slot=k, reason="%s at %d %%: %s (finish)" % (
                self._who(v, k), round(100 * v.ehp[k]), "bats" if self._role(v, "heal_self") else "super"))
        if not self._role(v, "heal_self") or v.hp >= FIN_SUP_HP or any(v.d[j] <= 3.0 and v.R[j] >= 1.0 for j in v.foes): return None
        ks = [k for k in v.foes if v.d[k] <= v.srng]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("super_finish", "super", *v.xy[k], slot=k, reason="hp %d %%, %s: bats (heal)" % (round(100 * v.hp), self._who(v, k)))

    def _finish_jump(self, v):
        if not (self._has(v, "finish_jump") and v.ammo >= 1.0 / 3 - 1e-3 and len(v.foes)): return None
        dmg = POWER * float(v.prof.get("admg") or 0.0) * (1.0 + CUBE_DMG * v.cubes); dash = float(v.prof.get("adash") or 0.0)
        ks = [k for k in v.foes if v.d[k] <= dash and v.hit_points(k) <= dmg]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("finish_jump", "engage", *v.xy[k], slot=k, reason="%s at %d %%: jump (finish)" % (self._who(v, k), round(100 * v.ehp[k])))

    def _barrel_zone(self, v):
        if not (self._has(v, "barrel_zone") and v.sup and v.satk and v.srng > 0 and len(v.foes)): return None
        pd = v.dist_to(v.poison) if v.poison.any() else None
        blk = ~_PASS[v.g]                                # wall / water / map edge
        def why(k):
            if any(j != k and np.hypot(*(v.xy[j] - v.xy[k])) <= BARREL_R for j in v.foes): return "two enemies together"
            ci, cj = int(np.floor(_C + v.sub[0] + v.xy[k, 0])), int(np.floor(_C + v.sub[1] + v.xy[k, 1]))
            if pd is not None and 0 <= ci < O.G and 0 <= cj < O.G and pd[cj, ci] <= BARREL_GAS: return "next to the gas"
            if 1 <= ci < O.G - 1 and 1 <= cj < O.G - 1 and blk[cj - 1:cj + 2, ci - 1:ci + 2].sum() - blk[cj, ci] >= 6: return "in a walled pocket"
            return None
        ks = [(k, why(k)) for k in v.foes if v.d[k] <= v.srng]
        ks = [(k, w) for k, w in ks if w]
        if not ks: return None
        k, w = min(ks, key=lambda kw: v.d[kw[0]])
        return pick("barrel_zone", "super", *v.xy[k], slot=k, reason="%s at %d %%, %s: area super" % (self._who(v, k), round(100 * v.ehp[k]), w))

    def _cloak_endgame(self, v):
        if not (self._has(v, "cloak_endgame") and v.sup): return None
        pk = self._endgame(v)
        if pk is None: return None
        return pick("cloak_endgame", "super", pk["dx"], pk["dy"], mode="place",
                    reason=pk["reason"].replace("holding the gas edge", "sandstorm on the gas edge"))

    def _cloak_engage(self, v):
        if not (self._has(v, "cloak_engage") and v.sup and v.team > 1 and len(v.mates) and len(v.foes)): return None
        if min(v.d[m] for m in v.mates) > 4.0: return None
        agg = v.w["aggressive"] >= 1.2; ks = [k for k in v.foes if 6.0 <= v.d[k] <= 10.0 and v.engage_ok(k, agg)]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j]); ex, ey = v.xy[k]; u = 5.5 / v.d[k]
        near = np.hypot(v.ox - ex * u, v.oy - ey * u); t = v.tile_pick(v.walk & (near <= 1.5), near)
        t = t if t is not None else (ex * u, ey * u); m = min(v.mates, key=lambda j: v.d[j])
        return pick("cloak_engage", "super", *t, mode="place", reason="%s, mate %s %s: sandstorm ahead" % (
            self._who(v, k), tiles(v.d[m]), dir8(*v.xy[m])))

    # ---------------------------------------------------------------- batch pl4 brawler rules (module doc B15-B46)
    def _etile(self, v, k):
        """(row, col) grid cell of row k, or None off the grid"""
        ci, cj = int(np.floor(_C + v.sub[0] + v.xy[k, 0])), int(np.floor(_C + v.sub[1] + v.xy[k, 1]))
        return (cj, ci) if 0 <= ci < O.G and 0 <= cj < O.G else None

    def _walled(self, v, k):
        """how many of row k's 8 neighbour tiles block (wall / water / map edge; barrel_zone's pocket test)"""
        t = self._etile(v, k)
        if t is None or not (1 <= t[0] < O.G - 1 and 1 <= t[1] < O.G - 1): return 0
        blk = ~_PASS[v.g]; return int(blk[t[0] - 1:t[0] + 2, t[1] - 1:t[1] + 2].sum() - blk[t])

    def _covered(self, v, k):
        """row k behind a wall (LOS column) or standing in a bush: '' if neither"""
        t = self._etile(v, k)
        return "behind a wall" if v.wall[k] else "in a bush" if t is not None and v.bush[t] else ""

    def _near(self, v, k, r, rows=None):
        """the other enemy rows (or rows) within r tiles of row k"""
        return [j for j in (v.foes if rows is None else rows) if j != k and np.hypot(*(v.xy[j] - v.xy[k])) <= r]

    def _lined(self, v, k, lo, hi, w, behind=False):
        """the other enemies within w tiles of my aim line through row k, lo..hi tiles along it (behind: past k too)"""
        u = v.xy[k] / max(v.d[k], 1e-6); out = []
        for j in v.foes:
            if j == k: continue
            t = float(v.xy[j] @ u); off = abs(float(v.xy[j, 0] * u[1] - v.xy[j, 1] * u[0]))
            if lo <= t <= hi and off <= w and (not behind or t > v.d[k]): out.append(j)
        return out

    def _gas_d(self, v, k):
        """tiles from row k to the poison (inf without poison in view)"""
        t = self._etile(v, k)
        return float(v.dist_to(v.poison)[t]) if t is not None and v.poison.any() else np.inf

    def _ready(self, v, rule, atk=False, rng=True):
        """my brawler runs `rule`, my super is ready (atk: an attack super, rng: with a super range) and an enemy is in view"""
        return self._has(v, rule) and v.sup and (v.satk or not atk) and (v.srng > 0 or not rng) and len(v.foes) > 0

    def _hunt(self, v, rule, ks, what):
        """super the weakest of ks (lowest hp, then nearest) with the reason what"""
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick(rule, "super", *v.xy[k], slot=k, reason="%s at %d %%: %s" % (self._who(v, k), round(100 * v.ehp[k]), what(k) if callable(what) else what))

    def _ghost_escape(self, v):
        if not (self._ready(v, "ghost_escape", rng=False) and v.hp < GHOST_HP): return None
        th = [k for k in v.foes if v.d[k] <= 1.2 * v.reach[k]]
        if not th: return None
        k = min(th, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        de = np.min([np.hypot(v.ox - v.xy[j, 0], v.oy - v.xy[j, 1]) for j in v.foes], 0)
        ok = v.walk & (v.td >= GHOST_LO) & (v.td <= GHOST_HI) & (v.ox * ex + v.oy * ey < 0) & self._blocked(v, 0.0, 0.0)
        t = v.tile_pick(ok, -(de + 1.0 * v.bush))        # incorporeal: through the wall, no steps
        if t is None: return None
        return pick("ghost_escape", "super", *t, slot=k, mode="escape", threat=(float(ex), float(ey)),
                    reason="hp %d %%, %s: walking through the wall %s (super)" % (round(100 * v.hp), self._who(v, k), dir8(*t)))

    def _hedge_block(self, v):
        if not (self._ready(v, "hedge_block") and v.hp < HEDGE_HP): return None
        ks = [k for k in v.foes if v.d[k] <= HEDGE_D]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j]); ex, ey = v.xy[k]; f = min(1.5, 0.5 * v.d[k]) / max(v.d[k], 1e-6)
        return pick("hedge_block", "super", ex * f, ey * f, slot=k, mode="escape", threat=(float(ex), float(ey)),
                    reason="hp %d %%, %s: hedge between us (super)" % (round(100 * v.hp), self._who(v, k)))

    def _turret_cover(self, v):
        if not (self._ready(v, "turret_cover")): return None
        hm = [m for m in v.mates if v.d[m] <= 4.0 and v.ehp[m] < TURRET_HP]
        if v.hp >= TURRET_HP and not hm: return None
        k = min(v.foes, key=lambda j: v.d[j]); ex, ey = v.xy[k]; hw, hs = self._heal_word(v)
        why = ("hp %d %%" % round(100 * v.hp)) if v.hp < TURRET_HP else "mate %s at %d %%" % (dir8(*v.xy[hm[0]]), round(100 * v.ehp[hm[0]]))
        if v.wall[k] or v.d[k] > v.reach[k] + 2.0:       # covered (or out of its reach): the turret by me
            return pick("turret_cover", "super", *self._mytile(v), mode="heal", reason="%s, %s %s: %s behind cover" % (
                why, self._who(v, k), "behind a wall" if v.wall[k] else "far", hw), **hs)
        st = v.steps; t = v.tile_pick(v.walk & (v.td >= 1.0) & (st <= 4) & self._blocked(v, ex, ey), st + 0.01 * v.td)
        if t is None: return pick("turret_cover", "super", *self._mytile(v), mode="heal", reason="%s, %s, no cover: %s" % (why, self._who(v, k), hw), **hs)
        return pick("turret_cover", "move_to", *t, reason="%s, %s in the open: to cover %s for the %s" % (why, self._who(v, k), dir8(*t), hw))

    def _steam_blast(self, v):
        if not self._ready(v, "steam_blast", rng=False): return None
        ks = [k for k in v.foes if v.d[k] <= STEAM_R]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        peel = [j for j in ks if v.d[j] <= STEAM_PEEL and v.ecls[j] >= 0 and O.CLASSES[v.ecls[j]] in ("tank", "assassin")]
        w = ("%d enemies in the blast" % len(ks) if len(ks) >= 2 else "behind a wall: blasting it open" if v.wall[k]
             else "point-blank" if v.ehp[k] < PB_HP else "knocking it off" if v.hp < 0.5 and peel else "")
        if not w: return None
        if w == "knocking it off": k = min(peel, key=lambda j: v.d[j])
        return pick("steam_blast", "super", *v.xy[k], slot=k, reason="%s at %d %%, %s: steam blast (super)" % (self._who(v, k), round(100 * v.ehp[k]), w))

    def _silence_grab(self, v):
        if not self._ready(v, "silence_grab"): return None
        dv = [k for k in v.foes if v.d[k] <= SIL_DIVE and not v.wall[k] and v.ecls[k] >= 0 and O.CLASSES[v.ecls[k]] in ("tank", "assassin")]
        if dv: return self._hunt(v, "silence_grab", dv, "diving: starfish to disarm it (super)")
        if v.team < 2 or not len(v.mates): return None
        ks = [k for k in v.foes if v.d[k] <= v.srng and not v.wall[k] and self._near(v, k, SIL_MATE, v.mates)]
        return self._hunt(v, "silence_grab", ks, "a mate on it: silence it (super)")

    def _shield_engage(self, v):
        if not self._ready(v, "shield_engage", rng=False): return None
        k = min(v.foes, key=lambda j: v.d[j])
        two = sum(v.d[j] <= SHIELD_TWO for j in v.foes) >= 2
        if v.d[k] > SHIELD_D or not (v.hp < COVER_HP or two): return None
        return pick("shield_engage", "super", *v.xy[k], slot=k, reason="%s%s: Strong Stuff, closing in (super)" % (
            self._who(v, k), ", 2+ enemies close" if two else ", hp %d %%" % round(100 * v.hp)))

    def _ghost_flank(self, v):
        if not self._ready(v, "ghost_flank", rng=False): return None
        agg = v.w["aggressive"] >= 1.2
        ks = [k for k in v.foes if v.wall[k] and FLANK_LO <= v.d[k] <= FLANK_HI and v.engage_ok(k, agg)]
        return self._hunt(v, "ghost_flank", ks, "behind a wall: walking through it (super)")

    def _nova_transform(self, v):
        if not self._ready(v, "nova_transform"): return None
        kill = 2 * POWER * NOVA_HIT * (1.0 + CUBE_DMG * v.cubes)
        ks = [k for k in v.foes if v.d[k] <= v.srng and (v.hit_points(k) <= kill or (v.hp > NOVA_HP and v.R[k] < OUT_R))]
        return self._hunt(v, "nova_transform", ks, lambda k: "two sword hits (super)" if v.hit_points(k) <= kill else "transforming in (super)")

    def _stu_burn(self, v):
        if not self._ready(v, "stu_burn"): return None
        flee = lambda k: float(v.e[k, O.VEL] * v.xy[k, 0] + v.e[k, O.VEL + 1] * v.xy[k, 1]) > 0   # moving away from me
        ks = [k for k in v.foes if v.R[k] < OUT_R and (v.d[k] <= v.srng or (v.d[k] <= STU_FLEE * v.srng and flee(k)))]
        return self._hunt(v, "stu_burn", ks, lambda k: "fleeing: dashing after it (fire trail)" if v.d[k] > v.srng else "dashing through it (fire trail)")

    def _hex_tank(self, v):
        if not self._ready(v, "hex_tank"): return None
        ks = [k for k in v.foes if v.d[k] <= v.srng and v.ehp[k] >= HEX_HP and (len(self._near(v, k, HEX_NEAR)) >= 2 or self._gas_d(v, k) <= HEX_GAS)]
        if not ks or any(v.d[j] <= HEX_NEAR for j in v.foes): return None   # my body stands helpless while I steer
        k = max(ks, key=lambda j: v.hit_points(j))
        why = "its team by it" if len(self._near(v, k, HEX_NEAR)) >= 2 else "by the gas"
        return pick("hex_tank", "super", *v.xy[k], slot=k, reason="%s at %d %%, %s: Hex (super)" % (self._who(v, k), round(100 * v.ehp[k]), why))

    def _supply_drop(self, v):
        if not self._ready(v, "supply_drop", atk=True): return None
        safe = lambda x, y: all(np.hypot(v.xy[j, 0] - x, v.xy[j, 1] - y) > DROP_SAFE for j in v.foes)
        ms = [m for m in v.mates if v.d[m] <= v.srng and safe(*v.xy[m])]
        if ms:
            m = min(ms, key=lambda j: v.d[j])
            return pick("supply_drop", "super", *v.xy[m], mode="place", reason="mate %s %s out of contact: supply drop on it" % (tiles(v.d[m]), dir8(*v.xy[m])))
        if not safe(0.0, 0.0) or min(v.d[j] for j in v.foes) > 12.0: return None
        k = min(v.foes, key=lambda j: v.d[j])
        return pick("supply_drop", "super", *self._mytile(v), mode="place", reason="%s: supply drop on me before the fight" % self._who(v, k))

    def _head_hunt(self, v):
        if not self._ready(v, "head_hunt", atk=True): return None
        ks = [k for k in v.foes if v.d[k] <= HEAD_REACH and (v.ehp[k] < SUPER_HP or v.wall[k])]
        return self._hunt(v, "head_hunt", ks, lambda k: "behind a wall: homing head (super)" if v.wall[k] else "homing head (super)")

    def _super_line(self, v):
        if not self._ready(v, "super_line", atk=True): return None
        ks = [k for k in v.foes if v.d[k] <= v.srng and self._lined(v, k, 0.0, v.srng, LINE_W)]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("super_line", "super", *v.xy[k], slot=k, reason="%s, %d on the line: piercing super" % (self._who(v, k), 1 + len(self._lined(v, k, 0.0, v.srng, LINE_W))))

    def _gravity_pull(self, v):
        if not self._ready(v, "gravity_pull", atk=True): return None
        def why(k):
            if self._near(v, k, PULL_R): return "%d enemies in the pull" % (1 + len(self._near(v, k, PULL_R)))
            if v.team > 1 and self._near(v, k, PULL_MATE, v.mates): return "next to my mate"
            return "pulling it into the gas" if self._gas_d(v, k) <= PULL_GAS else ""
        ks = [k for k in v.foes if v.d[k] <= v.srng and why(k)]
        return self._hunt(v, "gravity_pull", ks, lambda k: why(k) + " (super)")

    def _mark_barrage(self, v):
        if not self._ready(v, "mark_barrage", atk=True): return None
        why = lambda k: ("%d enemies in the mark" % (1 + len(self._near(v, k, MARK_R)))) if self._near(v, k, MARK_R) else self._covered(v, k)
        ks = [k for k in v.foes if v.d[k] <= v.srng and why(k)]
        return self._hunt(v, "mark_barrage", ks, lambda k: why(k) + ": marked barrage (super)")

    def _blob_cluster(self, v):
        if not self._ready(v, "blob_cluster", atk=True): return None
        why = lambda k: "two enemies together" if self._near(v, k, BLOB_R) else "cornered" if self._walled(v, k) >= BLOB_N else ""
        ks = [k for k in v.foes if v.d[k] <= v.srng and why(k)]
        return self._hunt(v, "blob_cluster", ks, lambda k: why(k) + ": blomb cluster (super)")

    def _storm_lane(self, v):
        if not self._ready(v, "storm_lane", atk=True): return None
        ks = [k for k in v.foes if STORM_LO <= v.d[k] <= v.srng and self._lined(v, k, STORM_LO, v.srng, STORM_W)]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("storm_lane", "super", *v.xy[k], slot=k, reason="%s, a lane of enemies: storm down it (super)" % self._who(v, k))

    def _stick_zone(self, v):
        if not self._ready(v, "stick_zone", atk=True): return None
        come = lambda k: float(v.e[k, O.VEL] * v.xy[k, 0] + v.e[k, O.VEL + 1] * v.xy[k, 1]) < 0   # moving toward me
        ks = [k for k in v.foes if v.d[k] <= v.srng and (come(k) or (v.diver(k) and v.d[k] <= v.dive(k) + 1.0))]
        return self._hunt(v, "stick_zone", ks, "coming at me: slow field on it (super)")

    def _hedge_trap(self, v):
        if not self._ready(v, "hedge_trap"): return None
        ks = [k for k in v.foes if v.d[k] <= v.srng and self._walled(v, k) >= HEDGE_N]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("hedge_trap", "super", *v.xy[k], mode="place", reason="%s by a wall: hedge to box it in" % self._who(v, k))

    def _cannon_cover(self, v):
        if not self._ready(v, "cannon_cover"): return None
        ks = [k for k in v.foes if v.wall[k] and CANNON_MIN <= v.d[k] <= 12.0]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        ok = v.walk & (v.td >= 1.0) & (v.td <= min(3.0, v.srng)) & self._blocked(v, ex, ey) & (v.ox * ex + v.oy * ey <= 0)
        t = v.tile_pick(ok, v.td)
        where = "behind my cover %s" % dir8(*t) if t is not None else "by me"
        return pick("cannon_cover", "super", *(t if t is not None else self._mytile(v)), mode="place", reason="%s behind a wall: cannon %s" % (self._who(v, k), where))

    def _plant_legs(self, v):
        if not (self._ready(v, "plant_legs", rng=False) and self._walled_me(v) >= CHOKE_N): return None
        ks = [k for k in v.foes if LEGS_R <= v.d[k] <= LEGS_MAX]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("plant_legs", "super", *self._mytile(v), mode="place", reason="%s, in a choke: legs hold it (super)" % self._who(v, k))

    def _walled_me(self, v):
        blk = ~_PASS[v.g]; return int(blk[_C - 1:_C + 2, _C - 1:_C + 2].sum() - blk[_C, _C])

    def _aim(self, v, rule, ks, what, **mode):
        """engage the nearest of ks (a main-attack target choice) with the reason what"""
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick(rule, "engage", *v.xy[k], slot=k, reason="%s at %d %%: %s" % (self._who(v, k), round(100 * v.ehp[k]), what(k) if callable(what) else what), **mode)

    def _ring_band(self, v):
        if not (self._has(v, "ring_band") and len(v.foes)): return None
        agg = v.w["aggressive"] >= 1.2; ks = [k for k in v.foes if v.engage_ok(k, agg)]
        return self._aim(v, "ring_band", ks, "spinning from %s (outer ring)" % tiles(sum(RING) / 2), mode="band", band=(float(RING[0]), float(RING[1])))

    def _pair_ok(self, v, k, js):
        """main-attack target rules: k or one of js passes the engage test, and k is in my range"""
        agg = v.w["aggressive"] >= 1.2
        return v.d[k] <= v.rng and v.ammo >= AMMO_MIN and any(v.engage_ok(j, agg) for j in [k] + js)

    def _pierce_line(self, v):
        if not self._has(v, "pierce_line"): return None
        ks = [k for k in v.foes if self._pair_ok(v, k, self._lined(v, k, 0.0, v.rng, LINE_W))]
        return self._aim(v, "pierce_line", [k for k in ks if self._lined(v, k, 0.0, v.rng, LINE_W)], "two in a line: piercing shot")

    def _coin_splash(self, v):
        if not self._has(v, "coin_splash"): return None
        def behind(k):
            u = v.xy[k] / max(v.d[k], 1e-6)
            return [j for j in v.foes if j != k and 0 < np.hypot(*(v.xy[j] - v.xy[k])) <= COIN_BEHIND
                    and float((v.xy[j] - v.xy[k]) @ u) >= COIN_COS * np.hypot(*(v.xy[j] - v.xy[k]))]
        return self._aim(v, "coin_splash", [k for k in v.foes if behind(k) and self._pair_ok(v, k, behind(k))], "one behind it: coins split onto it")

    def _split_hit(self, v):
        if not self._has(v, "split_hit"): return None
        lo = SPIKE_LO if v.me == "Cactus" else 0.0
        ks = [k for k in v.foes if v.d[k] >= lo and self._near(v, k, SPLIT_R) and self._pair_ok(v, k, self._near(v, k, SPLIT_R))]
        ks = [k for k in ks if all(v.d[k] <= v.d[j] for j in self._near(v, k, SPLIT_R))]   # the front one
        return self._aim(v, "split_hit", ks, "another behind it: the split hits both")

    def _shadow_steal(self, v):
        if not (self._has(v, "shadow_steal") and v.ammo >= AMMO_MIN): return None
        ks = [k for k in v.foes if v.known[k] and v.d[k] <= v.rng and v.R[k] < AGG_R]
        if not ks: return None
        k = max(ks, key=lambda j: v.hit_points(j))
        return pick("shadow_steal", "engage", *v.xy[k], slot=k, reason="%s at %d %%, the strongest in range: stealing a shadow" % (self._who(v, k), round(100 * v.ehp[k])))

    def _cover(self, v, rule, lo, walls, what):
        """a covered enemy (behind a wall; or in a bush unless walls) lo .. my range off, not stronger than me, >= 1 ammo bar
        -> engage it: the attack passes the cover (wall_hug, sticky_cover, lantern_lob, lead_strike)"""
        if not (self._has(v, rule) and v.ammo >= 1.0 / 3 - 1e-3): return None
        cv = lambda k: v.wall[k] if walls else bool(self._covered(v, k))
        ks = [k for k in v.foes if lo <= v.d[k] <= v.rng and v.R[k] < AGG_R and cv(k)]
        return self._aim(v, rule, ks, lambda k: "%s: %s" % (self._covered(v, k), what))

    def _wall_hug(self, v): return self._cover(v, "wall_hug", 0.0, True, "hugging through it")
    def _sticky_cover(self, v): return self._cover(v, "sticky_cover", 0.0, False, "the blob blasts through")
    def _lantern_lob(self, v): return self._cover(v, "lantern_lob", COVER_LO, False, "lobbing over")
    def _lead_strike(self, v): return self._cover(v, "lead_strike", COVER_LO, False, "strike on it")

    def _stu_hop(self, v):
        if not self._ready(v, "stu_hop"): return None
        ks = [k for k in v.foes if v.d[k] <= v.rng and v.R[k] < OUT_R]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        side = np.abs(v.ox * ex + v.oy * ey) <= 0.5 * v.td * v.d[k]   # within 60 deg of square to it
        ok = v.walk & (v.td >= 0.6 * v.srng) & (v.td <= v.srng + 0.5) & side
        t = v.tile_pick(ok, -(1.0 * v.bush + 1.0 * self._blocked(v, ex, ey)) + 0.01 * v.td)
        if t is None: return None
        return pick("stu_hop", "super", *t, mode="place", reason="%s: hop %s, then shoot (super)" % (self._who(v, k), dir8(*t)))

    def _stage_up(self, v):
        if not (self._has(v, "stage_up") and v.sup and v.srng > 0): return None
        if any(v.d[j] <= STAGE_SAFE for j in v.foes): return None
        de = np.min([np.hypot(v.ox - v.xy[j, 0], v.oy - v.xy[j, 1]) for j in v.foes], 0) if len(v.foes) else np.zeros(v.g.shape)
        ok = v.walk & (v.td >= 0.6 * v.srng) & (v.td <= v.srng) & np.isfinite(v.steps)
        t = v.tile_pick(ok, -de + 0.01 * v.td)
        if t is None: return None
        return pick("stage_up", "super", *t, mode="place", reason="no enemy within %s: super for the next stage %s" % (tiles(STAGE_SAFE), dir8(*t)))

    def _lurk(self, v):
        if not (self.roles and v.prof is not None and v.prof["lurk"] and v.inbush and len(v.foes)): return None
        if any(v.finish(j) for j in v.foes): return None
        th = [k for k in v.foes if v.diver(k) and LURK_EXIT < v.d[k] <= LURK_MAX and v.rng >= 1.5 * v.erng[k]]
        if not th: return None
        k = min(th, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        return pick("lurk", "hide", *self._mytile(v), mode="quiet", near=LURK_EXIT, threat=(float(ex), float(ey)),
                    reason="%s, in a bush: holding fire" % self._who(v, k))

    def _ambush(self, v):
        if not (self.roles and v.prof is not None and v.prof["ambush"] and v.inbush and len(v.foes)): return None
        if v.hp < AMB_HP or v.ammo < AMMO_MIN: return None
        dash = self._role(v, "engage_dash") and v.sup and v.srng > 0
        spring = max(v.prof["trigger"], v.srng if dash else 0.0)
        ok = [k for k in v.foes if v.d[k] <= spring + AMB_WAIT and self._outduel(v, k) and not self._grouped(v, k)]
        if not ok: return None
        k = min(ok, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        if v.d[k] > spring:
            return pick("ambush", "hide", *self._mytile(v), mode="quiet", near=spring, threat=(float(ex), float(ey)),
                        reason="%s, in a bush: waiting for %s (ambush)" % (self._who(v, k), tiles(spring)))
        if dash: return pick("ambush", "super", ex, ey, slot=k, reason="%s: springing the ambush (super)" % self._who(v, k))
        return pick("ambush", "engage", ex, ey, slot=k, reason="%s: springing the ambush" % self._who(v, k))

    def _outduel(self, v, k):
        """the ambush's duel check (module doc R3) of enemy row k at my trigger distance"""
        import roles as RO
        bars = max(int(v.ammo * RO.weapon(v.me)["ammo"] + 1e-3), 1)   # self 1 = ammo / max ammo
        t_me, t_foe = duel(v.me, _name(v.e[k]) if v.known[k] else None, v.hp * (POWER * v.maxhp + CUBE_HP * v.cubes),
                           v.hit_points(k), v.cubes, v.ecubes[k], v.prof["trigger"], bars)
        return t_me < (DUEL_M if v.known[k] else DUEL_M_UNK) * t_foe

    def _super_engage(self, v):
        if not (self._role(v, "engage_dash") and v.sup and v.srng > v.rng): return None
        agg = v.w["aggressive"] >= 1.2
        ks = [k for k in v.foes if v.rng < v.d[k] <= v.srng and (v.ehp[k] < FINISH or v.engage_ok(k, agg) == "weak") and not self._grouped(v, k)]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("super_engage", "super", *v.xy[k], slot=k, reason="%s at %d %%: jumping in (super)" % (
            self._who(v, k), round(100 * v.ehp[k])))

    def _super(self, v):
        if not (v.sup and v.satk and v.srng > 0): return None
        if self.roles and v.prof is not None and not self._role(v, "finisher"): return None   # a heal / cloak Attack super
        if self._has(v, "super_finish"): return None      # its own finish test (absolute hp)
        ks = [k for k in v.foes if v.d[k] <= v.srng and v.ehp[k] < SUPER_HP]
        if self._has(v, "point_blank"):                  # a shotgun super: full damage only within pb
            ks = [k for k in ks if v.d[k] <= v.prof["pb"] or v.ehp[k] < FINISH]
        if self._role(v, "escape_dash") and any(v.diver(j) and v.d[j] <= 10.0 for j in v.foes):
            ks = [k for k in ks if v.ehp[k] < FINISH]    # keep the escape for the diver (piper.md: hold_super)
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("super", "super", *v.xy[k], slot=k, reason="%s %s %s at %d %%: super" % (
            v.name(k), tiles(v.d[k]), dir8(*v.xy[k]), round(100 * v.ehp[k])))

    def _check_bush(self, v):
        if v.since_cb < CB_EVERY or len(v.foes) or v.ammo < AMMO_MIN or v.w["bush_control"] < 0.8: return None
        t = v.tile_pick(v.bush & (v.td >= 1.5) & (v.td <= v.rng), v.td)
        if t is None: return None
        return pick("check_bush", "check_bush", *t, reason="no enemy seen, bush %s %s in range: checking it" % (tiles(np.hypot(*t)), dir8(*t)))

    def _thrower_wall(self, v):
        if v.thrower: return None                        # a thrower answers over the wall itself
        th = [k for k in v.foes if v.known[k] and v.thrown[k] and v.wall[k] and v.d[k] <= v.erng[k] + 1.0]
        if not th: return None
        k = min(th, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        why = "thrower %s behind a wall" % self._who(v, k)
        if v.hp >= 0.6 and (v.w["aggressive"] >= 1.2 or v.ehp[k] < 0.5):
            return pick("thrower_wall", "engage", ex, ey, slot=k, reason=why + ": going around it to engage")
        return self._away(v, "thrower_wall", ex, ey, why + ": leaving its range")

    def _keep_away(self, v):
        if v.w["kite"] < 0.5: return None
        close = lambda k: v.erng[k] <= 5.5 or (v.melee[k] and v.erng[k] <= 8.0)   # Bull 5.3, Mortis 2.7 tiles
        lim = (lambda k: v.dive(k)) if self.roles else (lambda k: v.erng[k])   # roles: a dash's reach (Edgar 6.67 tiles)
        th = [k for k in v.foes if v.known[k] and close(k) and v.d[k] <= lim(k) + 2.0 and v.rng >= 1.5 * v.erng[k]]
        if not th: return None
        k = min(th, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        why = "%s (%srange %s) %s %s" % (v.name(k), "melee, " if v.melee[k] else "", int(round(v.erng[k])), tiles(v.d[k]), dir8(ex, ey))
        return self._away(v, "keep_away", ex, ey, why + ": keeping my distance")

    def _outclassed(self, v):
        th = [k for k in v.foes if v.R[k] >= OUT_R and v.d[k] <= v.reach[k] + 2.0 and not v.finish(k)]
        if not th: return None
        k = min(th, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        why = self._who(v, k) + (self._cubes_vs(v, k) or ", %d %% vs my %d %%" % (round(100 * v.ehp[k]), round(100 * v.hp)))
        return self._away(v, "outclassed", ex, ey, why + " (x%.1f my strength): staying away" % v.R[k])

    def _fight(self, v):
        f = [k for k in v.foes if v.d[k] >= 4.0]
        best = None
        for a in range(len(f)):
            for b in range(a + 1, len(f)):
                i, j = f[a], f[b]
                if np.hypot(*(v.xy[i] - v.xy[j])) <= 4.0 and min(v.ehp[i], v.ehp[j]) < 0.9:
                    c = (v.xy[i] + v.xy[j]) / 2; dc = float(np.hypot(*c))
                    if dc <= 10.0 and (best is None or dc < best[0]): best = (dc, i, j, c)   # farther: not my business
        if best is None: return None
        dc, i, j, c = best; lo = i if v.S[i] <= v.S[j] else j   # the weaker fighter by strength (cubes count)
        gate = v.finish(lo) or (v.ammo >= AMMO_MIN and v.R[lo] < OUT_R)
        if v.w["third_party"] >= 1.2 and v.ehp[lo] < 0.4 and gate:
            return pick("fight", "engage", *v.xy[lo], slot=lo, reason="two fighting %s %s, one at %d %%: third-partying" % (
                tiles(dc), dir8(*c), round(100 * v.ehp[lo])))
        return self._away(v, "fight", c[0], c[1], "2 players fighting %s %s: going" % (tiles(dc), dir8(*c)))

    def _endgame(self, v):
        if not 1.5 < v.left < 2.5 or not v.poison.any(): return None   # 2 teams left (1: nobody to hold against)
        pd = v.dist_to(v.poison)
        ok = v.walk & (pd >= 3.0) & (pd <= 4.0)          # >= 3 tiles inside the poison edge (intents_v2 2.3)
        st = v.steps; near = ok & (st <= 6)              # a spot I reach in the hold's 5 s
        if not near.any(): near, st = ok & (v.td <= 6.0), v.td   # nothing reachable: the straight-line choice
        if not near.any(): return None
        if len(v.foes):
            k = min(v.foes, key=lambda j: v.d[j]); ex, ey = v.xy[k]
            t = v.tile_pick(near, -(np.hypot(v.ox - ex, v.oy - ey) - 0.5 * st))
            why = "endgame (%d left), %s" % (round(v.left), self._who(v, k))
        else:
            t = v.tile_pick(near, st); why = "endgame (%d left)" % round(v.left)
        at = "here" if np.hypot(*t) < 0.75 else "%s %s" % (tiles(np.hypot(*t)), dir8(*t))
        return pick("endgame", "hold", *t, reason="%s: holding the gas edge %s" % (why, at))

    def _regroup(self, v):
        if v.team < 2 or not len(v.mates): return None
        thr = float(np.clip(4.0 + 2.0 * (1.0 - v.w["leash"]), 3.0, 6.0))   # leash style: tighter / looser
        k = min(v.mates, key=lambda j: v.d[j])
        if v.d[k] <= thr: return None
        return pick("regroup", "regroup", *v.xy[k], slot=k, reason="mate %s %s: regrouping" % (tiles(v.d[k]), dir8(*v.xy[k])))

    def _engage(self, v):
        agg = v.w["aggressive"] >= 1.2; how = {k: v.engage_ok(k, agg) for k in v.foes}
        ok = [k for k in v.foes if how[k]]
        if not ok: return None
        k, focus = min(ok, key=lambda j: (how[j] != "finish", v.d[j])), False   # solo: finishes first, then the nearest
        if v.team > 1 and len(v.mates):                  # team focus (intents_v2 2.5): my nearest mate's nearest enemy
            m = min(v.mates, key=lambda j: v.d[j]); dm = lambda j: np.hypot(*(v.xy[j] - v.xy[m]))
            f = min(v.foes, key=dm)
            if v.d[m] <= 12.0 and how[f]: k, focus = f, True
        ex, ey = v.xy[k]
        why = "%s at %d %%" % (self._who(v, k), round(100 * v.ehp[k]))
        if how[k] == "finish": why += self._cubes_vs(v, k) + ", in my range: finishing"
        else:
            if how[k] == "weak" and v.known[k]:
                hpk = v.ehp[k] * (POWER * v.emax[k] + CUBE_HP * v.ecubes[k]); hpm = v.hp * (POWER * v.maxhp + CUBE_HP * v.cubes)
                why += " (%d vs my %d hp%s)" % (round(hpk, -2), round(hpm, -2), self._cubes_vs(v, k))
            elif how[k] == "aggressive": why += ", in my range, aggressive"
            why += " next to my mate: focusing" if focus else ": engaging"
        return pick("engage", "engage", ex, ey, slot=k, reason=why)

    def _pin(self, v):
        if not v.poison.any(): return None
        pd = lambda k: np.hypot(v.ox[v.poison] - v.xy[k, 0], v.oy[v.poison] - v.xy[k, 1]).min()
        th = [k for k in v.foes if v.R[k] < PIN_R and v.d[k] <= 8.0 and pd(k) <= 2.0]
        if not th: return None
        k = min(th, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        cx, cy = v.ox[v.poison].mean(), v.oy[v.poison].mean(); n = float(np.hypot(ex - cx, ey - cy))
        if n < 1e-6: return None
        px, py = ex + 2.0 * (ex - cx) / n, ey + 2.0 * (ey - cy) / n   # its safe side: 2 tiles from it, away from the gas
        near = np.hypot(v.ox - px, v.oy - py)
        t = v.reach_pick(v.walk & (near <= 1.5), near)
        if t is None: return None
        return pick("pin", "hold", *t, reason="%s by the gas at %d %%: cutting it off, holding %s %s" % (
            self._who(v, k), round(100 * v.ehp[k]), tiles(np.hypot(*t)), dir8(*t)))

    def _farm(self, v):
        def fine(k):                                     # not in the gas (an invalid farm target), not a stronger enemy's
            if v.poison.any() and np.hypot(v.ox[v.poison] - v.xy[k, 0], v.oy[v.poison] - v.xy[k, 1]).min() <= 1.5: return False
            de = [np.hypot(*(v.xy[j] - v.xy[k])) for j in v.foes]
            return not de or not (min(de) < v.d[k] and v.R[v.foes[int(np.argmin(de))]] >= 1.0)
        edme = float(v.td[v.edge].min()) if v.edge.any() else None
        def score(k):                                    # distance + 3 per enemy near it - 2 toward the edge (early game)
            s = v.d[k] + 3.0 * sum(np.hypot(*(v.xy[j] - v.xy[k])) <= 6.0 for j in v.foes)
            if edme is not None and v.left >= 5.5 and np.hypot(v.ox[v.edge] - v.xy[k, 0], v.oy[v.edge] - v.xy[k, 1]).min() < edme: s -= 2.0
            return s
        def best(ks):
            k = min(ks, key=lambda j: (score(j), v.d[j])); n = min(ks, key=lambda j: v.d[j])
            return k, "" if k == n or v.d[k] <= v.d[n] else " (safer than the nearest)"
        cubes = [k for k in v.cubes_at if fine(k)]
        if cubes:
            k, tag = best(cubes)
            return pick("farm", "farm", *v.xy[k], slot=k, obj="cube", reason="cube %s %s%s: picking up" % (tiles(v.d[k]), dir8(*v.xy[k]), tag))
        boxes = [k for k in v.boxes if fine(k)]
        if not boxes or v.w["collect"] < 0.5 or any(v.d[k] <= 6.0 for k in v.foes): return None
        k, tag = best(boxes)
        return pick("farm", "farm", *v.xy[k], slot=k, obj="box", reason="box %s %s%s, no enemy near: farming" % (tiles(v.d[k]), dir8(*v.xy[k]), tag))

    def _hide(self, v):
        if v.w["bush_camp"] < 1.2 or len(v.foes) or v.inbush: return None
        t = v.reach_pick(v.bush & (v.td >= 1.0) & (v.td <= 5.0), v.td)
        if t is None: return None
        return pick("hide", "hide", *t, reason="no enemy seen, bush %s %s: hiding" % (tiles(np.hypot(*t)), dir8(*t)))

    def _explore(self, v):
        if len(v.foes) or len(v.boxes) or v.edge.sum() < 3: return None
        cx, cy = v.ox[v.edge].mean(), v.oy[v.edge].mean(); n = float(np.hypot(cx, cy))
        if n < 1e-6: return None
        tx, ty = -6 * cx / n, -6 * cy / n; near = np.hypot(v.ox - tx, v.oy - ty)
        t = v.reach_pick(v.walk & (near <= 2.0), near)
        t = t if t is not None else (tx, ty)
        return pick("explore", "move_to", *t, reason="map edge %s %s: exploring %s" % (tiles(v.td[v.edge].min()), dir8(cx, cy), dir8(*t)))

    # ---------------------------------------------------------------- env_v5.Env hook
    def plan(self, env, s, p, b, w, o, cond):
        """Env._choose / the preemption check: the pick of agent p (row b of this poll's observation o / cond rows) as an
        intent.new candidate {kind, q, pt, obj, rule, reason} on true world positions (w = Env._world); kind "none" = free
        play. o is the frame the policy acts on (noise + latency included)."""
        if o is None or cond is None:
            return dict(kind="none", rule="none", reason="no observation: free play")
        meta = getattr(env, "last_meta", None)
        sub = ((float(meta[b, 0]) % TILE) / TILE, (float(meta[b, 1]) % TILE) / TILE) if meta is not None and b < len(meta) else (0.5, 0.5)
        st = (getattr(s, "it", None) or {}).get(p) or {}
        since = (st["n"] - st["cb_n"]) / max(1, 20 // getattr(env, "ticks", 2)) if "cb_n" in st else None   # decisions -> s
        pk = self.decide(o["self"][b], o["ent"][b], o["grid"][b], cond[b], sub, since_cb=since)
        return self.resolve(env, s, p, b, w, pk)

    def resolve(self, env, s, p, b, w, pk):
        """a pick -> a world-target candidate (module doc: anchors snap to the true object)"""
        c = dict(kind=pk["kind"], q=-1, pt=None, obj=pk["obj"], rule=pk["rule"], reason=pk["reason"])
        if pk["kind"] == "none": return c
        mx, my = float(w["x"][p]), float(w["y"][p]); x, y = mx + pk["dx"] * TILE, my + pk["dy"] * TILE
        miss = lambda: dict(c, kind="none", reason=pk["reason"] + " (target not matched)")
        if pk.get("mode") == "place": c.update(mode="place", pt=(x, y)); return c   # cloak: a point super
        if pk.get("mode") == "heal":                     # heal super: on a mate on my screen, or on me (slot -1)
            c["mode"] = "heal"
            if pk.get("heal_s"): c["heal_s"] = pk["heal_s"]   # a turret: a longer achieved window (intent.HEAL_SLOW_S)
            if pk["slot"] < 0: c["pt"] = (mx, my); return c
            oth = w["up"].copy(); oth[p] = False; ok = oth & (w["team"] == w["team"][p]) & w["screen"][p]
            d = np.where(ok, np.hypot(w["x"] - x, w["y"] - y) / TILE, np.inf)
            if d.min() > MATCH: return miss()
            c["q"] = int(np.argmin(d)); return c
        if pk.get("mode") in ("escape", "quiet"):        # role rules: the threat -> its true player (as an engage target)
            oth = w["up"].copy(); oth[p] = False; tx_, ty_ = mx + pk["threat"][0] * TILE, my + pk["threat"][1] * TILE
            d = np.where(oth & (w["team"] != w["team"][p]) & w["sees"][p], np.hypot(w["x"] - tx_, w["y"] - ty_) / TILE, np.inf)
            if d.min() > MATCH: return miss()
            c.update(mode=pk["mode"], threat=int(np.argmin(d)), near=pk.get("near"))
            if pk["mode"] == "escape": c["pt"] = (x, y); return c   # the landing point (over walls: as aimed)
        if pk["kind"] in ("engage", "regroup", "super"):
            oth = w["up"].copy(); oth[p] = False; mate = w["team"] == w["team"][p]
            ok = oth & (mate & w["screen"][p] if pk["kind"] == "regroup" else ~mate & w["sees"][p])
            d = np.where(ok, np.hypot(w["x"] - x, w["y"] - y) / TILE, np.inf)
            if d.min() > MATCH: return miss()
            c["q"] = int(np.argmin(d))
            if pk.get("mode") == "band": c.update(mode="band", band=pk["band"])   # snipe_band: engage within the band
            return c
        if pk["kind"] == "farm":
            sc = env._scene(s, p, b, w); xy = np.asarray(sc["boxes" if pk["obj"] == "box" else "cubes"], np.float64).reshape(-1, 2)
            d = np.hypot(xy[:, 0] - x, xy[:, 1] - y) / TILE if len(xy) else np.zeros(0)
            if not len(d) or d.min() > SNAP: return miss()
            c["pt"] = (float(xy[int(np.argmin(d)), 0]), float(xy[int(np.argmin(d)), 1])); return c
        if pk["kind"] == "avoid":
            c["pt"] = (x, y); return c
        bushy = pk["kind"] in ("hide", "check_bush")
        mask = s.sl["bush"] if bushy else s.sl["walk"]   # hide / check_bush: a true bush; move_to / hold: walkable
        H, W = mask.shape; tx, ty = int(np.clip(x // TILE, 0, W - 1)), int(np.clip(y // TILE, 0, H - 1))
        if not mask[ty, tx]:
            n = int(np.ceil(SNAP)); y0, x0 = max(ty - n, 0), max(tx - n, 0)
            jj, ii = np.nonzero(mask[y0:ty + n + 1, x0:tx + n + 1]); jj, ii = jj + y0, ii + x0
            dd = np.hypot(ii - tx, jj - ty)
            if len(dd) and dd.min() <= SNAP: k = int(np.argmin(dd)); tx, ty = int(ii[k]), int(jj[k])
            elif bushy: return miss()
        c["pt"] = ((tx + 0.5) * TILE, (ty + 0.5) * TILE)
        return c


def preempts(old_rule, old_xy, new_rule, new_xy):
    """may a planner pick (new_rule, target new_xy in tiles) replace the held planner intent (old_rule, old_xy)? Random
    intents (old_rule None) and a none pick never; a higher-priority rule if it is gas or moves the target > HYST; the
    same rule if its target moved > HYST (re-target); lower rules never"""
    if old_rule is None or new_rule in (None, "none"): return False
    far = float(np.hypot(new_xy[0] - old_xy[0], new_xy[1] - old_xy[1])) > HYST
    if new_rule == old_rule: return far
    return PRI[new_rule] < PRI[old_rule] and (new_rule == "gas" or far)


# ------------------------------------------------------------------ self-check
def synth(foes=(), mates=(), boxes=(), cubes=(), hp=1.0, inbush=False, me="Sniper", sliders=None, team=1, left=None,
          grid=None, sub=(0.5, 0.5), ammo=1.0, mycubes=0, sup=False):
    """synthetic rows of one agent: foes / mates = [(dx, dy) tiles, hp, brawler name or None (unknown), wall, (new)];
    player rows are tracked (velocity 0.01) unless new = True (velocity 0, a first / false detection); boxes / cubes =
    [(dx, dy)]; grid = (25, 25) seg classes (default all floor); ammo = self 1; mycubes = my cubes held (cond); sup = my
    super is ready (self 2)"""
    self8 = np.zeros(O.N_SELF, np.float32); self8[0], self8[1], self8[2], self8[5] = hp, ammo, float(sup), float(inbush)
    ent = np.zeros((O.N_ENT, O.F_ENT), np.float32); k = 0
    def row(cls, xy, h=1.0, name=None, wall=False, new=False):
        nonlocal k
        ent[k, 0] = 1; ent[k, 1 + O.ENT.index(cls)] = 1; ent[k, O.XY:O.XY + 2] = np.asarray(xy) / 10.0; ent[k, O.HP] = h
        if not new: ent[k, O.VEL] = 0.01                 # tracked (a noisy-obs row seen at the last decision too)
        if name: ent[k, O.ID0:O.ID0 + 13] = O.brawler_stats(name); ent[k, O.ID_KNOWN] = 1; ent[k, O.CLS:O.F_ENT] = O.brawler_class(name)
        ent[k, O.LOS] = float(wall); k += 1
    for f in foes: row("enemy", *f)
    for m in mates: row("teammate", *m)
    k = O.N_ENT - 14                                    # boxes / cubes in the later blocks
    for x in boxes: row("power_box", x)
    for x in cubes: row("power_cube", x)
    g = np.full((O.G, O.G), _S("floor"), np.uint8) if grid is None else grid
    w = np.ones(len(O.SLIDERS), np.float32)
    for n, val in (sliders or {}).items(): w[O.SLIDERS.index(n)] = val
    cond = O.cond(me, w, team, mycubes, left)
    return self8, ent, g, cond


def _check():
    """the self-check: the shared rules on synthetic observations, the role / brawler rules, the priority order"""
    k = _check_kit(); fx = _check_rules(k); _check_roles(k, fx); _check_order(k, fx)


def _check_kit():
    """the self-check's helpers: P (roles off), Fl (the floor class), run(**synth args) -> P's pick, grid(**class
    blocks), want(pick, rule, kind, ...) asserts a pick and records its reason in seen"""
    P = RulePlanner(); Fl = _S("floor")
    def run(**kw):
        sub, ec, cb = kw.pop("sub", (0.5, 0.5)), kw.pop("ecubes", None), kw.pop("since_cb", 0.0)   # default: a bush just checked
        if ec is not None: ec = np.r_[ec, np.zeros(O.N_ENT - len(ec))]   # cubes of the first rows (the foes), the rest 0
        return P.decide(*synth(**kw), sub=sub, ecubes=ec, since_cb=cb)
    def grid(**cls):                                     # grid(poison=[(r0, r1, c0, c1)], bush=...): class blocks (rows, cols)
        g = np.full((O.G, O.G), Fl, np.uint8)
        for n, blocks in cls.items():
            for r0, r1, c0, c1 in blocks: g[r0:r1, c0:c1] = _S(n)
        return g
    seen = {}
    def want(pk, rule, kind, sub=None, sx=0, sy=0):
        assert pk["rule"] == rule and pk["kind"] == kind, (rule, kind, pk)
        assert sub is None or sub in pk["reason"], (sub, pk["reason"])
        if sx: assert np.sign(pk["dx"]) == sx, (rule, pk)
        if sy: assert np.sign(pk["dy"]) == sy, (rule, pk)
        seen[rule] = pk["reason"]; return pk
    from types import SimpleNamespace
    return SimpleNamespace(P=P, Fl=Fl, run=run, grid=grid, want=want, seen=seen)


def _check_rules(k):
    """strength, path / steps and the shared rules 1-15 (roles off) -> the grids / foes _check_order reuses"""
    P, Fl, run, grid, want, seen = k.P, k.Fl, k.run, k.grid, k.want, k.seen
    # strength: same brawler, 4 cubes vs 0, both full: (5600 + 1600) x 1.4 / 5600 = 1.8; the cube HP is in max hp
    assert np.isclose(strength(1.0, 2800, 4) / strength(1.0, 2800, 0), 7200 * 1.4 / 5600)
    # path / steps: around a wall, no corner cutting; unreachable = [] / inf; both agree on what is reachable
    walk = np.ones((6, 6), bool); walk[1:5, 2] = False
    p = path(walk, (0, 2), (4, 2))
    assert p[0] == (0, 2) and p[-1] == (4, 2) and all(walk[y, x] for x, y in p), p
    for (x0, y0), (x1, y1) in zip(p, p[1:]):
        assert max(abs(x1 - x0), abs(y1 - y0)) == 1 and (x0 == x1 or y0 == y1 or (walk[y0, x1] and walk[y1, x0])), p
    walk2 = walk.copy(); walk2[:, 2] = False
    assert path(walk2, (0, 2), (4, 2)) == [] and path(walk, (0, 0), (2, 2)) == []
    st, st2 = steps(walk, (0, 2)), steps(walk2, (0, 2))
    assert st[2, 4] == len(p) - 1 and np.isinf(st2[2, 4]) and np.isinf(st[2, 2])
    assert all(np.isfinite(st[y, x]) == bool(path(walk, (0, 2), (x, y))) for y in range(6) for x in range(6))
    diag = np.ones((3, 3), bool); diag[0, 1] = diag[1, 0] = False; assert np.isinf(steps(diag, (0, 0))[1, 1])   # no corner cut
    # 1 gas: a poison band 2 tiles right (cols 14-24) -> west, >= 3 tiles from it; under me: "in the gas"
    gg = grid(poison=[(0, 25, 14, 25)])
    pk = want(run(grid=gg), "gas", "move_to", "gas 2 tiles away: moving W", sx=-1)
    assert min(np.hypot(pk["dx"] - (c - _C), pk["dy"] - (r - _C)) for r in range(25) for c in range(14, 25)) >= 3
    want(run(grid=grid(poison=[(0, 25, 11, 25)])), "gas", "move_to", "in the gas: moving W", sx=-1)
    assert run(grid=grid(poison=[(0, 25, 16, 25)]))["rule"] != "gas"                     # 4 tiles away: no
    g1 = grid(); g1[_C, _C + 1] = _S("poison"); assert run(grid=g1)["rule"] == "none"       # one wrong seg tile is no gas
    # wall-aware: a wall 2 tiles thick right behind me (cols 10-11, rows 6-18): the gas exit goes around it, not through
    gw = grid(poison=[(0, 25, 14, 25)], indestructible=[(6, 19, 10, 12)])
    pk = want(run(grid=gw), "gas", "move_to", "moving")
    tx, ty = _C + int(np.floor(pk["dx"])), _C + int(np.floor(pk["dy"]))
    wk = _WALK[gw] & (gw != _S("poison")); pw = path(_PASS[gw], (_C, _C), (tx, ty))
    assert wk[ty, tx] and pw and len(pw) - 1 <= 8 and abs(pk["dy"]) >= 6, (pk, pw)        # around the wall end, ~7 steps
    assert not (tx <= 9 and 6 <= ty <= 18)                                                 # not the straight pick behind it
    # 2 rotate: poison 4 tiles E -> 5-7 tiles from it, W; not at 2 teams left (endgame); away from a stronger enemy
    gr = grid(poison=[(0, 25, 16, 25)])
    pk = want(run(grid=gr), "rotate", "move_to", "gas 4 tiles E: rotating W early", sx=-1)
    assert 5 <= 16 - (_C + pk["dx"]) <= 7, pk                                           # poison from col 16
    assert run(grid=gr, left=2)["rule"] != "rotate" and run(grid=grid(poison=[(0, 25, 19, 25)]))["rule"] != "rotate"   # 7 tiles: no
    pk = want(run(grid=gr, me="Undertaker", hp=0.6, foes=[((-3, 0), 1.0, None, False)]), "rotate", "move_to")   # R 1.7, reach 2.7
    assert np.hypot(pk["dx"] + 3, pk["dy"]) > 3.7 - 1e-9 and pk["dx"] < 0, pk
    # 3 low hp: unknown enemy 4 tiles N (my range 10): a bush south -> hide; none -> avoid it (S); known reach
    want(run(hp=0.3, foes=[((0, -4), 1.0, None, False)], grid=grid(bush=[(14, 16, 11, 13)])), "low_hp", "hide", "hp 30 %, enemy 4 tiles N: hiding in a bush", sy=1)
    pk = want(run(hp=0.3, foes=[((0, -4), 1.0, None, False)]), "low_hp", "avoid", "disengaging S", sy=-1)   # avoid: target = the enemy
    assert run(hp=0.3, foes=[((0, -11), 1.0, None, False)], me="Undertaker")["rule"] != "low_hp"   # unknown: 1.2 x my range (2.7)
    want(run(hp=0.3, foes=[((0, -9), 1.0, "Gunslinger", False)], me="Undertaker"), "low_hp", "move_to", "Gunslinger 9 tiles N (reach 11 tiles): disengaging S", sy=1)   # known reach, far: walk away
    assert run(hp=0.3, sliders={"retreat": 0}, foes=[((0, -4), 1.0, None, False)])["rule"] != "low_hp"   # retreat 0: threshold 0.25
    gs = grid(indestructible=[(13, 15, 9, 16)])          # a wall right below me: the escape from an enemy N bends E / W
    assert run(hp=0.3, foes=[((0, -4), 1.0, None, False)], grid=gs)["reason"][-1] in "EW", run(hp=0.3, foes=[((0, -4), 1.0, None, False)], grid=gs)
    # 4 thrower behind a wall (known): leave its range / engage at high hp and aggressive; unknown or no wall: skip
    T = ((5, -3), 1.0, "TntDude", True)
    want(run(hp=0.5, foes=[T]), "thrower_wall", "avoid", "thrower TntDude 6 tiles NE behind a wall: leaving its range SW", sx=1)
    want(run(foes=[T], sliders={"aggressive": 1.5}), "thrower_wall", "engage", "going around it to engage")
    assert run(hp=0.5, foes=[((5, -3), 1.0, None, True)])["rule"] != "thrower_wall"        # ID_KNOWN 0: skipped
    assert run(hp=0.5, foes=[((5, -3), 1.0, "TntDude", False)])["rule"] != "thrower_wall"   # no wall
    assert run(hp=0.5, foes=[T], me="Barkeep")["rule"] != "thrower_wall"                   # I am a thrower too
    # 5 keep away from a known close-range enemy (me Piper, range 10)
    want(run(foes=[((4, 0), 1.0, "Undertaker", False)]), "keep_away", "avoid", "Undertaker (melee, range 3) 4 tiles E: keeping my distance W")
    assert run(foes=[((4, 0), 1.0, None, False)])["rule"] != "keep_away"                    # unknown: skipped
    assert run(foes=[((4, 0), 1.0, "Undertaker", False)], sliders={"kite": 0.2})["rule"] != "keep_away"
    assert run(foes=[((4, 0), 1.0, "Undertaker", False)], me="Luchador")["rule"] != "keep_away"   # not outranging it
    # 6 outclassed: Shelly with 6 cubes vs my 1, both full: (7800 + 2400) x 1.6 / ((5600 + 400) x 1.1) = 2.5 -> away
    pk = want(run(foes=[((5, 0), 1.0, "ShotgunGirl", False)], mycubes=1, ecubes=[6]), "outclassed", "avoid",
              "ShotgunGirl 5 tiles E, 6 cubes vs my 1 (x2.5 my strength): staying away W")
    assert run(foes=[((5, 0), 1.0, "ShotgunGirl", False)], mycubes=1)["rule"] != "outclassed"   # the prior: same cubes, x1.4
    sv, en, g0, cd = synth(foes=[((5, 0), 1.0, "ShotgunGirl", False)], mycubes=1); en[0, O.CUB:O.CUB + 2] = [0.6, 1]
    assert P.decide(sv, en, g0, cd) == pk                                                    # v5.10: the row's read count
    en[0, O.CUB + 1] = 0; assert P.decide(sv, en, g0, cd)["rule"] != "outclassed"             # not read: the prior
    assert run(foes=[((5, 0), 1.0, None, False)], mycubes=3)["rule"] == "none"             # prior: equal cubes cancel (x1.0)
    want(run(hp=0.6, foes=[((8, 0), 1.0, None, False)]), "outclassed", "move_to", "enemy 8 tiles E, 100 % vs my 60 % (x1.7 my strength): staying away W")
    assert run(hp=0.6, foes=[((13, 0), 1.0, None, False)])["rule"] != "outclassed"         # beyond its reach (my 10) + 2
    # 7 fight: two enemies 3 tiles apart, 6 tiles N, one at 30 %: third party at >= 1.2, else go the other way
    F2 = [((-1.5, -6), 0.3, None, False), ((1.5, -6), 0.8, None, False)]
    want(run(foes=F2, sliders={"third_party": 1.5}), "fight", "engage", "two fighting 6 tiles N, one at 30 %: third-partying")
    assert run(foes=F2, sliders={"third_party": 1.5})["dx"] < 0                             # the low one
    want(run(foes=F2), "fight", "avoid", "2 players fighting 6 tiles N: going S")
    assert run(foes=[((-1.5, -6), 1.0, None, False), ((1.5, -6), 1.0, None, False)])["rule"] != "fight"   # nobody hurt: not a fight
    FS = [((-1.5, -6), 0.35, "BullDude", False), ((1.5, -6), 0.38, "Sniper", False)]       # lowest strength, not lowest %
    assert run(foes=FS, sliders={"third_party": 1.5, "kite": 0})["dx"] > 0                 # kite 0: no keep_away from Bull
    assert run(foes=F2, sliders={"third_party": 1.5}, ammo=1 / 3)["kind"] == "avoid"       # ammo gate on the third party
    # 8 endgame: 2 left, poison 4+ tiles W, an enemy E -> hold 3-4 tiles from the poison
    ge = grid(poison=[(0, 25, 0, 8)])
    pk = want(run(left=2, grid=ge, foes=[((5, 0), 1.0, None, False)], sliders={"aggressive": 0}), "endgame", "hold", "endgame (2 left), enemy 5 tiles E: holding the gas edge")
    assert 3.0 <= _C + pk["dx"] - 7 <= 4.0 + 1e-9, pk
    assert run(left=3, grid=ge)["rule"] != "endgame" and run(left=1, grid=ge)["rule"] != "endgame"
    # 9 regroup: trio, mate 7 tiles E (leash 1: > 4 tiles)
    want(run(team=3, mates=[((7, 0), 1.0, None, False)]), "regroup", "regroup", "mate 7 tiles E: regrouping", sx=1)
    assert run(team=3, mates=[((3, 0), 1.0, None, False)])["rule"] != "regroup" and run(mates=[((7, 0), 1.0, None, False)])["rule"] != "regroup"
    assert run(team=3, mates=[((5, 0), 1.0, None, False)], sliders={"leash": 0})["rule"] != "regroup"   # leash 0: > 6 tiles
    # 10 engage: weaker by strength (unknown: the fraction; known: hit points from the stats) / aggressive in range
    want(run(foes=[((5, 0), 0.4, None, False)]), "engage", "engage", "enemy 5 tiles E at 40 %: engaging", sx=1)
    assert run(foes=[((5, 0), 0.9, None, False)])["rule"] == "none"
    assert run(foes=[((5, 0), 0.4, None, False, True)])["rule"] == "none"                  # a new unknown detection: not yet
    assert run(foes=[((5, 0), 0.4, "Gunslinger", False, True)])["rule"] == "engage"        # known: counts at once
    want(run(foes=[((5, 0), 0.9, "Sniper", False)], hp=1.0, me="BullDude"), "engage", "engage", "(5000 vs my 10000 hp)")   # 90 % of a weaker brawler
    assert run(foes=[((5, 0), 0.5, "BullDude", False)], hp=0.8, me="Sniper")["rule"] != "engage"   # 50 % of a tank: no
    want(run(foes=[((5, 0), 0.9, None, False)], sliders={"aggressive": 1.5}), "engage", "engage", "in my range, aggressive")
    assert run(foes=[((5, 0), 1.0, None, False)], sliders={"aggressive": 1.5})["rule"] == "none"   # an even fight: no
    # finish: Shelly with 10 cubes at 20 % in my range (x0.8, not weak) and me at 1 of 3 ammo: engaged anyway; 30 %: no
    want(run(foes=[((5, 0), 0.2, "ShotgunGirl", False)], ecubes=[10], ammo=1 / 3), "engage", "engage",
         "ShotgunGirl 5 tiles E at 20 %, 10 cubes vs my 0, in my range: finishing")
    assert run(foes=[((5, 0), 0.3, "ShotgunGirl", False)], ecubes=[10])["rule"] != "engage"
    assert run(foes=[((11, 0), 0.2, "ShotgunGirl", False)], ecubes=[10])["rule"] != "engage"   # out of my range: no finish
    # ammo gate: 2 of 3 bars needed
    assert run(foes=[((5, 0), 0.4, None, False)], ammo=0.5)["rule"] == "none" and run(foes=[((5, 0), 0.4, None, False)], ammo=2 / 3)["rule"] == "engage"
    # heal reset: hp 70 %, a weak enemy out of my range: no new engage; in my range: engage; a finish in range: yes
    assert run(hp=0.7, foes=[((11, 0), 0.25, None, False)])["rule"] == "none"
    assert run(hp=0.7, foes=[((8, 0), 0.3, None, False)])["rule"] == "engage"
    assert run(hp=0.7, foes=[((8, 0), 0.2, None, False), ((0, 11), 0.25, None, False)])["reason"].endswith("finishing")
    # team focus: trio, mate 3 tiles E; enemy A 4 tiles W (nearest me), B next to the mate: B (2v1); B too strong: A
    TF = dict(team=3, mates=[((3, 0), 1.0, None, False)])
    want(run(foes=[((-4, 0), 0.4, None, False), ((6, 1), 0.5, None, False)], **TF), "engage", "engage", "next to my mate: focusing", sx=1)
    assert run(foes=[((-4, 0), 0.4, None, False), ((6, 1), 0.9, None, False)], **TF)["dx"] < 0
    # 11 pin: an enemy at 50 % 6 tiles N, 1 tile from the poison (rows 0-5); me at 1 of 3 ammo (no engage): hold 2 tiles S of it
    gp = grid(poison=[(0, 6, 0, 25)])
    pk = want(run(grid=gp, foes=[((0, -6), 0.5, None, False)], ammo=1 / 3), "pin", "hold", "enemy 6 tiles N by the gas at 50 %: cutting it off, holding 4 tiles N")
    assert abs(pk["dx"]) < 1 and -4.5 <= pk["dy"] <= -3.5, pk
    assert run(grid=gp, foes=[((0, -6), 0.5, None, False)])["rule"] == "engage"           # it can be engaged: engage first
    assert run(grid=gp, foes=[((0, -6), 0.75, None, False)])["rule"] == "pin"              # x0.75: not weak enough to engage
    assert run(grid=gp, foes=[((0, -6), 0.85, None, False)])["rule"] != "pin"
    # 12 farm: a cube; a box with no enemy near; collect < 0.5: no box
    want(run(cubes=[(0, 3)], boxes=[(2, 0)]), "farm", "farm", "cube 3 tiles S: picking up", sy=1)
    pk = want(run(boxes=[(-4, 0)]), "farm", "farm", "box 4 tiles W, no enemy near: farming", sx=-1); assert pk["obj"] == "box"
    assert run(boxes=[(-4, 0)], sliders={"collect": 0.3})["rule"] != "farm"
    assert run(cubes=[(0, -5)], grid=grid(poison=[(0, 7, 0, 25)]))["rule"] != "farm"       # a cube 1 tile from poison: skipped
    # weighting: an even enemy (x1.0) 9 tiles E: the cube 4 tiles E next to it scores 7, the one 5 W 5 -> W; a cube it is
    # nearer to and it is not weaker: skipped; the box toward the seen map edge early (10 left): W
    E9 = [((9, 0), 1.0, None, False)]
    pk = want(run(foes=E9, cubes=[(4, 0), (-5, 0)]), "farm", "farm", "cube 5 tiles W (safer than the nearest): picking up", sx=-1)
    assert run(foes=E9, cubes=[(6, 0)])["rule"] == "none" and run(foes=[((9, 0), 0.9, None, False)], cubes=[(6, 0)])["rule"] == "farm"
    gx2 = grid(out_of_bounds=[(0, 25, 0, 4)])
    assert run(grid=gx2, boxes=[(4, 0), (-5, 0)])["dx"] < 0 and run(grid=gx2, boxes=[(4, 0), (-5, 0)], left=5)["dx"] > 0
    assert run(foes=[((-1.5, -11), 0.3, None, False), ((1.5, -11), 0.8, None, False)])["rule"] != "fight"   # 11 tiles: not mine
    s8, e, g, c = synth(cubes=[(0, 3)]); e[:, O.VEL] = 0                                  # new detections (e.g. false ones)
    assert P.decide(s8, e, g, c)["rule"] == "none" and RulePlanner(noisy=False).decide(s8, e, g, c)["rule"] == "farm"   # clean: all count
    # 13 hide: bush camper, no enemy, bush 3 tiles W; not while in a bush; not below 1.2; not a bush walled off
    gb = grid(bush=[(11, 14, 8, 10)])
    want(run(grid=gb, sliders={"bush_camp": 1.5}), "hide", "hide", "no enemy seen, bush 3 tiles W: hiding", sx=-1)
    assert run(grid=gb, sliders={"bush_camp": 1.5}, inbush=True)["rule"] == "none" and run(grid=gb)["rule"] == "none"
    gbw = grid(bush=[(11, 14, 8, 10), (11, 14, 15, 17)], indestructible=[(0, 25, 10, 12)])   # W bush behind a wall: the E one
    assert run(grid=gbw, sliders={"bush_camp": 1.5})["dx"] > 0
    # super: ready, an attack super (Shelly, super range 7.7), an enemy in it below 50 % -> super it (lowest hp first)
    want(run(me="ShotgunGirl", sup=True, foes=[((5, 0), 0.4, None, False), ((0, 4), 0.3, None, False)]), "super", "super",
         "enemy 4 tiles S at 30 %: super", sy=1)
    assert run(me="ShotgunGirl", foes=[((5, 0), 0.4, None, False)])["rule"] != "super"                  # not ready
    assert run(me="ShotgunGirl", sup=True, foes=[((5, 0), 0.6, None, False)])["rule"] != "super"        # not low
    assert run(me="ShotgunGirl", sup=True, foes=[((9, 0), 0.3, None, False)])["rule"] != "super"        # out of super range
    assert run(sup=True, foes=[((5, 0), 0.3, None, False)])["rule"] != "super"                          # Piper: no attack super
    # check_bush: no enemy, a bush in my range, not checked in the last CB_EVERY s -> shoot into it (the nearest tile)
    want(run(grid=gb, since_cb=None), "check_bush", "check_bush", "no enemy seen, bush 3 tiles W in range: checking it", sx=-1)
    assert run(grid=gb, since_cb=CB_EVERY - 1)["rule"] == "none" and run(grid=gb, since_cb=None, ammo=1 / 3)["rule"] == "none"
    assert run(grid=gb, since_cb=None, sliders={"bush_control": 0.5})["rule"] == "none"
    assert run(grid=gb, since_cb=None, foes=[((-9, 0), 1.0, None, False)])["rule"] != "check_bush"
    # 14 explore: the map edge 6 tiles W in view, nothing else -> east
    gx = grid(out_of_bounds=[(0, 25, 0, 7)])
    want(run(grid=gx), "explore", "move_to", "map edge 6 tiles W: exploring E", sx=1)
    assert run(grid=gx, boxes=[(3, 3)])["rule"] == "farm" and run(grid=gx, foes=[((6, 0), 1.0, None, False)])["rule"] == "none"
    # 15 fallback
    want(run(), "none", "none", "no plan fits: free play")
    return dict(gg=gg, gr=gr, T=T, F2=F2, ge=ge, gp=gp, gb=gb, gx=gx)


def _check_roles(k, fx):
    """the role rules and the brawler rules (RulePlanner(roles=True)); each stays off with roles off"""
    P, Fl, run, grid, want, seen = k.P, k.Fl, k.run, k.grid, k.want, k.seen; ge = fx["ge"]
    # role rules (roles=True; #91 / #92 scenes): off, none of them fires (every check above ran with roles off)
    import roles as RO
    PR = RulePlanner(roles=True)
    def rrun(**kw):
        cb, ec = kw.pop("since_cb", 0.0), kw.pop("ecubes", None)
        if ec is not None: ec = np.r_[ec, np.zeros(O.N_ENT - len(ec))]
        return PR.decide(*synth(**kw), since_cb=cb, ecubes=ec)
    ED = lambda xy, hp=1.0: (xy, hp, "Enrager", False)
    # super_escape: Piper, jump ready, Edgar 3 tiles E at hp 40 % -> jump W, 0.6-1 x 8.67 tiles; not at full hp with it 6
    # tiles off (keep_away walks), not without the super, not with roles off
    pk = want(rrun(sup=True, hp=0.4, foes=[ED((3, 0))]), "super_escape", "super", "hp 40 %, Enrager 3 tiles E: jumping", sx=-1)
    assert pk["mode"] == "escape" and np.allclose(pk["threat"], (3, 0)) and 5.2 <= np.hypot(pk["dx"], pk["dy"]) <= 26 / 3 + 0.01, pk
    assert rrun(sup=True, foes=[ED((6, 0))])["rule"] == "keep_away" and rrun(hp=0.4, foes=[ED((3, 0))])["rule"] != "super_escape"
    assert run(sup=True, hp=0.4, foes=[ED((3, 0))])["rule"] == "keep_away"
    pk = rrun(sup=True, hp=0.9, foes=[ED((2, 0)), ((0, 3), 1.0, None, False)]); assert pk["rule"] == "super_escape", pk   # close
    gpo = grid(poison=[(0, 25, 0, 5)]); pk = rrun(sup=True, hp=0.4, foes=[ED((3, 0))], grid=gpo)   # landing >= 3 tiles from the gas
    assert pk["rule"] == "gas" or (pk["rule"] == "super_escape" and pk["dx"] >= -5), pk
    # lurk: Piper / Dynamike hidden in a bush, Edgar 6 tiles E -> hold fire on my tile; not once it is within 3 tiles, not
    # vs a long-range enemy, not out of a bush, not when a finish is in range
    pk = want(rrun(inbush=True, foes=[ED((6, 0))]), "lurk", "hide", "Enrager 6 tiles E, in a bush: holding fire")
    assert pk["mode"] == "quiet" and pk["near"] == LURK_EXIT and abs(pk["dx"]) < 0.6 and abs(pk["dy"]) < 0.6
    assert rrun(me="TntDude", inbush=True, foes=[ED((6, 0))])["rule"] == "lurk"                    # Dynamike never ambushes him
    assert rrun(inbush=True, foes=[ED((2, 0))])["rule"] != "lurk" and rrun(foes=[ED((6, 0))])["rule"] != "lurk"
    assert rrun(inbush=True, foes=[((6, 0), 1.0, "Sniper", False)])["rule"] != "lurk"
    assert rrun(inbush=True, foes=[ED((6, 0)), ((8, 0), 0.2, None, False)])["rule"] != "lurk"
    assert rrun(inbush=True, hp=0.3, foes=[ED((5, 0))])["rule"] == "lurk"                         # before low_hp: stay hidden
    # ambush: Shelly in a bush vs Piper 6 tiles E -> wait quietly for 3 tiles; at 2.5 tiles spring (engage); not vs Bull
    # (his 2 shells kill her first), not at low hp; Edgar with the jump ready springs at 6.67 tiles with the super
    SN = lambda xy, hp=1.0: (xy, hp, "Sniper", False)
    pk = want(rrun(me="ShotgunGirl", inbush=True, foes=[SN((6, 0))]), "ambush", "hide", "Sniper 6 tiles E, in a bush: waiting for 3 tiles")
    assert pk["mode"] == "quiet" and pk["near"] == 3.0 and np.allclose(pk["threat"], (6, 0))
    want(rrun(me="ShotgunGirl", inbush=True, foes=[SN((2.5, 0))]), "ambush", "engage", "springing the ambush", sx=1)
    assert rrun(me="ShotgunGirl", inbush=True, foes=[((6, 0), 1.0, "BullDude", False)])["rule"] != "ambush"
    assert rrun(me="ShotgunGirl", inbush=True, hp=0.4, foes=[SN((6, 0))])["rule"] != "ambush"
    # the duel check decides where the strength ratio R would not: Bull at 80 % (R 1.03) needs 2 shells (0.4 s + 0.3 s to
    # react), Shelly 3 (0.8 s): no ambush; Shelly at 55 % vs a full Piper (R 1.31) kills in 2 shells (0.4 s) before
    # Piper's 3 close-range shots (1.6 s): ambush. An unknown enemy (Shelly as the prior, margin 0.6): not at full hp, at 50 %
    BU = lambda hp: [((6, 0), hp, "BullDude", False)]
    v = View(*synth(me="ShotgunGirl", inbush=True, foes=BU(0.8))); assert 1.0 < v.R[0] < 1.2, v.R[0]
    assert duel("ShotgunGirl", "BullDude", 7800, 8000, 0, 0, 3.0, 3) == (0.8, 0.7)
    assert rrun(me="ShotgunGirl", inbush=True, foes=BU(0.8))["rule"] != "ambush"
    assert rrun(me="ShotgunGirl", inbush=True, foes=BU(0.6))["rule"] == "ambush"                    # 2 shells: 0.4 s
    v = View(*synth(me="ShotgunGirl", inbush=True, hp=0.55, foes=[SN((6, 0))])); assert v.R[0] > 1.3, v.R[0]
    assert rrun(me="ShotgunGirl", inbush=True, hp=0.55, foes=[SN((6, 0))])["rule"] == "ambush"
    t_me, t_foe = duel("ShotgunGirl", "Sniper", 0.55 * 7800, 5600, 0, 0, 3.0, 3); assert t_me == 0.4 and np.isclose(t_foe, 1.6), (t_me, t_foe)
    assert rrun(me="ShotgunGirl", inbush=True, foes=[((6, 0), 1.0, None, False)])["rule"] != "ambush"
    assert rrun(me="ShotgunGirl", inbush=True, foes=[((6, 0), 0.5, None, False)])["rule"] == "ambush"
    assert rrun(me="ShotgunGirl", inbush=True, ecubes=[4], foes=[((6, 0), 1.0, "Sniper", False)])["rule"] == "ambush"   # cubes in its hp
    assert rrun(me="ShotgunGirl", inbush=True, ecubes=[6], foes=BU(0.6))["rule"] != "ambush"     # 6 cubes: 8400 hp, +60 % damage
    pk = rrun(me="Enrager", inbush=True, sup=True, foes=[SN((6, 0))]); assert (pk["rule"], pk["kind"]) == ("ambush", "super"), pk
    assert rrun(me="Enrager", inbush=True, foes=[SN((6, 0))])["kind"] == "hide"                    # no jump: wait for 3 tiles
    # super_engage: Bull, charge ready, Piper 8 tiles E at 40 % (beyond his 5.3 range, within the 11-tile charge)
    want(rrun(me="BullDude", sup=True, foes=[SN((8, 0), 0.4)]), "super_engage", "super", "Sniper 8 tiles E at 40 %: jumping in (super)", sx=1)
    assert rrun(me="BullDude", sup=True, foes=[SN((4, 0), 0.4)])["rule"] != "super_engage"         # in range: engage
    assert rrun(me="BullDude", foes=[SN((8, 0), 0.4)])["rule"] != "super_engage"
    # rule 4 with roles: Poco's heal / Sandy's cloak are no finishers; Shelly's is
    Lo = [((4, 0), 0.3, None, False)]
    assert run(me="DeadMariachi", sup=True, foes=Lo)["rule"] == "super" and rrun(me="DeadMariachi", sup=True, foes=Lo)["rule"] != "super"
    assert rrun(me="Sandstorm", sup=True, foes=Lo)["rule"] != "super" and run(me="ShotgunGirl", sup=True, foes=Lo)["rule"] == "super"
    assert rrun(me="ShotgunGirl", sup=True, foes=Lo)["rule"] != "super"           # point_blank: 4 tiles is past full damage
    assert rrun(me="ShotgunGirl", sup=True, foes=[((4, 0), 0.2, None, False)])["rule"] == "super"   # a finish: fire
    # an escape_dash brawler with an attack super keeps it while a diver is near (Shelly made one for the test)
    keep = RO.BRAWLERS["ShotgunGirl"]["roles"]; RO.BRAWLERS["ShotgunGirl"]["roles"] = ("finisher", "escape_dash"); RO.profile.cache_clear()
    try:
        assert rrun(me="ShotgunGirl", sup=True, foes=Lo + [ED((9, 0))])["rule"] != "super"
        assert rrun(me="ShotgunGirl", sup=True, foes=[((4, 0), 0.2, None, False), ED((9, 0))])["rule"] == "super"   # a finish: fire
    finally: RO.BRAWLERS["ShotgunGirl"]["roles"] = keep; RO.profile.cache_clear()
    # keep_away measures a dash's reach: Edgar 7 tiles off (jump 6.67) is a threat with roles, not without
    assert rrun(foes=[ED((7, 0))])["rule"] == "keep_away" and run(foes=[ED((7, 0))])["rule"] != "keep_away"
    # brawler rules: Piper's snipe_band (8.5-10 tiles) on a weak Colt 5 tiles off -> engage it from the band; Mortis's
    # dash_escape at low hp (his attack dashes 2.67 tiles); neither without roles, nor for a brawler not listing it
    CO = lambda xy, hp=0.4: (xy, hp, "Gunslinger", False)
    pk = want(rrun(foes=[CO((5, 0))]), "snipe_band", "engage", "Gunslinger 5 tiles E at 40 %: stepping back to 9 tiles to snipe", sx=1)
    assert pk["mode"] == "band" and pk["band"] == (8.5, 10.0)
    assert "sniping from 9 tiles" in rrun(foes=[CO((9, 0))])["reason"] and run(foes=[CO((5, 0))])["rule"] == "engage"
    assert rrun(foes=[CO((5, 0)), ED((4, 0), 0.9)])["rule"] != "snipe_band" and rrun(me="ShotgunGirl", foes=[CO((5, 0))])["rule"] != "snipe_band"
    SG = ((3, 0), 1.0, "ShotgunGirl", False)
    want(rrun(me="Undertaker", hp=0.3, foes=[SG]), "dash_escape", "move_to", "hp 30 %, ShotgunGirl 3 tiles E: dashing", sx=-1)
    assert rrun(me="Undertaker", hp=0.3, ammo=0.0, foes=[SG])["rule"] == "low_hp" and run(me="Undertaker", hp=0.3, foes=[SG])["rule"] == "low_hp"
    assert rrun(me="BullDude", hp=0.3, foes=[SG])["rule"] == "low_hp"
    # Mortis: ambush at 3 tiles (dash 2.67); dash_escape prefers a straight first dash (a wall W of him: he dashes
    # another way). Mico: his flight super (no table range: sreach 10) escapes an Edgar at low hp
    assert rrun(me="Undertaker", inbush=True, foes=[SN((5, 0))])["reason"].endswith("waiting for 3 tiles (ambush)")
    gw = grid(indestructible=[(0, 25, 10, 12)])          # a wall 1-2 tiles W of me
    pk = rrun(me="Undertaker", hp=0.3, foes=[((3, 0), 1.0, "ShotgunGirl", False)], grid=gw)
    assert pk["rule"] == "dash_escape" and pk["dx"] > -1.5, pk   # not through the wall
    pk = rrun(me="Leaper", sup=True, hp=0.4, foes=[ED((3, 0))]); assert pk["rule"] == "super_escape" and pk["dx"] < 0, pk
    v = View(*synth(grid=grid(indestructible=[(10, 15, 10, 12)]))); L = PR._lane(v, 8 / 3)   # a wall block 1-2 tiles W
    at = lambda x, y: bool(L[_C + y, _C + x])
    assert not at(-6, 0) and not at(-6, -2) and at(6, 0) and at(0, -6) and at(0, 6), L[6:19, 6:19].astype(int)
    assert run(me="Leaper", sup=True, hp=0.4, foes=[ED((3, 0))])["rule"] != "super_escape"
    # brawler rules of the researched brawlers (roles.BRAWLERS `rules`); each also stays off with roles off
    # Shelly point_blank: a weak Piper 2 tiles off -> super; at hp 30 % a full Bull 2 tiles off -> super knockback
    want(rrun(me="ShotgunGirl", sup=True, foes=[SN((2, 0), 0.4)]), "point_blank", "super", "Sniper 2 tiles E at 40 %: point-blank super", sx=1)
    want(rrun(me="ShotgunGirl", sup=True, hp=0.3, foes=[((2, 0), 1.0, "BullDude", False)]), "point_blank", "super", "hp 30 %, BullDude 2 tiles E: super knockback")
    assert rrun(me="ShotgunGirl", foes=[SN((2, 0), 0.4)])["rule"] != "point_blank" and run(me="ShotgunGirl", sup=True, foes=[SN((2, 0), 0.4)])["rule"] != "point_blank"
    # Edgar / Mortis avoid_brawl: a full Bull 4 tiles off (x1.4) -> away W; not a Piper (range 10, a dive target);
    # Mortis vs a full Shelly (x1.0)
    want(rrun(me="Enrager", foes=[((4, 0), 1.0, "BullDude", False)]), "avoid_brawl", "avoid", "BullDude 4 tiles E, a close fighter (x1.4 my strength): staying away W")
    assert rrun(me="Undertaker", foes=[((5, 0), 1.0, "ShotgunGirl", False)])["rule"] == "avoid_brawl"
    assert rrun(me="Enrager", foes=[((4, 0), 1.0, "Shaman", False)])["rule"] != "avoid_brawl"   # Nita: not a tank / shotgun
    assert rrun(me="Enrager", foes=[SN((4, 0))])["rule"] != "avoid_brawl" and run(me="Enrager", foes=[((4, 0), 1.0, "BullDude", False)])["rule"] != "avoid_brawl"
    # Bull charge_cover: charge held at hp 60 %, Piper 8 tiles E in the open -> the bush 2-3 tiles W; no bush: behind a
    # wall; at hp 90 % he charges her instead (super_engage, she is weak: R 0.6)
    gcb = grid(bush=[(11, 14, 9, 11)])
    want(rrun(me="BullDude", sup=True, hp=0.6, foes=[SN((8, 0))], grid=gcb), "charge_cover", "hide", "Sniper 8 tiles E in the open: holding the charge, bush", sx=-1)
    gcw = grid(indestructible=[(7, 11, 14, 15)])          # a wall 2 tiles E, 2-5 tiles N: cover from the NW
    pk = want(rrun(me="BullDude", sup=True, hp=0.6, foes=[SN((8, 0))], grid=gcw), "charge_cover", "move_to", "behind the wall")
    vw = View(*synth(me="BullDude", grid=gcw)); assert PR._blocked(vw, 8.0, 0.0)[int(_C + 0.5 + pk["dy"]), int(_C + 0.5 + pk["dx"])], pk
    assert rrun(me="BullDude", sup=True, hp=0.9, foes=[SN((8, 0))])["rule"] == "super_engage" and rrun(me="BullDude", hp=0.6, foes=[SN((8, 0))])["rule"] != "charge_cover"
    # Edgar dive_ranged: jump ready, a full Piper 5 tiles E (R 0.76: not weak for super_engage) -> super; not at hp 50 %
    want(rrun(me="Enrager", sup=True, foes=[SN((5, 0))]), "dive_ranged", "super", "Sniper 5 tiles E at 100 % (range 10): jumping on it (super)", sx=1)
    assert rrun(me="Enrager", sup=True, hp=0.5, foes=[SN((5, 0))])["rule"] != "dive_ranged" and run(me="Enrager", sup=True, foes=[SN((5, 0))])["rule"] != "dive_ranged"
    # Poco heal_mate: a mate 6 tiles E at 35 % (behind a wall) -> super, mode heal; two mates at 70 %; not one at 70 %
    pk = want(rrun(me="DeadMariachi", sup=True, team=3, mates=[((6, 0), 0.35, None, True)]), "heal_mate", "super", "mate 6 tiles E at 35 % behind a wall: Encore to heal", sx=1)
    assert pk["mode"] == "heal" and pk["slot"] == 0
    assert rrun(me="DeadMariachi", sup=True, team=3, mates=[((3, 0), 0.7, None, False), ((0, 3), 0.7, None, False)])["rule"] == "heal_mate"
    assert rrun(me="DeadMariachi", sup=True, team=3, mates=[((3, 0), 0.7, None, False)])["rule"] != "heal_mate"
    # Poco heal_panic: hp 30 %, Mortis 3 tiles N, no bush -> super on me (mode heal, slot -1); a bush S: low_hp hides
    pk = want(rrun(me="DeadMariachi", sup=True, hp=0.3, foes=[((0, -3), 1.0, "Undertaker", False)]), "heal_panic", "super", "hp 30 %, Undertaker 3 tiles N, no bush: Encore to heal")
    assert pk["mode"] == "heal" and pk["slot"] == -1 and abs(pk["dx"]) < 0.6
    assert rrun(me="DeadMariachi", sup=True, hp=0.3, foes=[((0, -3), 1.0, "Undertaker", False)], grid=grid(bush=[(14, 16, 11, 14)]))["rule"] == "low_hp"
    # heal supers from their areas / summons (roles.MECHANIC): Pam's turret on a mate 4 tiles E at 35 % (its window
    # heal_s: it lands, then heals once a second), on herself at hp 30 % with Mortis close; Byron's vial on a mate at 40 %
    pk = want(rrun(me="MinigunDude", sup=True, team=3, mates=[((4, 0), 0.35, None, False)]), "heal_mate", "super", "mate 4 tiles E at 35 %: turret to heal", sx=1)
    assert pk["mode"] == "heal" and pk["slot"] == 0 and pk["heal_s"] == I.HEAL_SLOW_S
    assert rrun(me="MinigunDude", sup=True, team=3, mates=[((7, 0), 0.35, None, False)])["rule"] != "heal_mate"   # beyond 5 tiles
    pk = want(rrun(me="MinigunDude", sup=True, hp=0.3, foes=[((0, -3), 1.0, "Undertaker", False)]), "heal_panic", "super", "no bush: turret to heal")
    assert pk["slot"] == -1 and pk["heal_s"] == I.HEAL_SLOW_S and run(me="MinigunDude", sup=True, foes=[((4, 0), 0.3, None, False)])["rule"] == "super"
    assert rrun(me="MinigunDude", sup=True, foes=[((4, 0), 0.3, None, False)])["rule"] != "super"     # the turret is no finisher
    pk = want(rrun(me="SnakeOil", sup=True, team=3, mates=[((6, 0), 0.4, None, True)]), "heal_mate", "super", "mate 6 tiles E at 40 % behind a wall: splash to heal", sx=1)
    assert pk["mode"] == "heal" and "heal_s" not in pk and rrun(me="SnakeOil", sup=True, foes=[((5, 0), 1.0, None, False), ((6, 1), 1.0, None, False)])["rule"] == "barrel_zone"
    # the "to review" cases out by their table rows (roles._check): Frank's stun wave is no point-blank shotgun (rule 4 at
    # a weak enemy), Tara's pull and Ruffs's drop no barrel super
    assert rrun(me="HammerDude", sup=True, foes=[SN((2, 0), 0.4)])["rule"] == "super"
    for me in ("BlackHole", "Ruffs"): assert rrun(me=me, sup=True, foes=[((5, 0), 1.0, None, False), ((6, 1), 1.0, None, False)])["rule"] != "barrel_zone"
    # super_finish from a super_audit json (roles.use_audit): Frank's measured 2480 kills a Piper 6 tiles E at 15 % (840 hp)
    # -> super; at 45 % (2520 hp) it does not (and rule 4 stays off for him); without the json rule 4 fires at 45 %
    import json, os, tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump({"brawlers": [{"name": "HammerDude", "class": "works", "attempts": [{"class": "works", "m": {"consumed": True, "damage": 2480}}]}]}, fh)
    try:
        RO.use_audit(fh.name)
        want(rrun(me="HammerDude", sup=True, foes=[SN((6, 0), 0.15)]), "super_finish", "super", "Sniper 6 tiles E at 15 %: super (finish)", sx=1)
        assert rrun(me="HammerDude", sup=True, foes=[SN((6, 0), 0.45)])["rule"] not in ("super", "super_finish")
    finally:
        RO.use_audit(None); os.unlink(fh.name)
    assert rrun(me="HammerDude", sup=True, foes=[SN((6, 0), 0.45)])["rule"] == "super"
    # Sandy cloak_escape: hp 30 %, Colt 6 tiles N -> the sandstorm 1-2 tiles S (mode escape); not with it 3 tiles off, not
    # with a thrower in range (its splash hits the cloud)
    pk = want(rrun(me="Sandstorm", sup=True, hp=0.3, foes=[CO((0, -6), 1.0)]), "cloak_escape", "super", "hp 30 %, Gunslinger 6 tiles N: dropping the sandstorm, slipping S", sy=1)
    assert pk["mode"] == "escape" and 1.0 <= np.hypot(pk["dx"], pk["dy"]) <= 2.0 and np.allclose(pk["threat"], (0, -6))
    assert rrun(me="Sandstorm", sup=True, hp=0.3, foes=[CO((0, -3), 1.0)])["rule"] != "cloak_escape"
    assert rrun(me="Sandstorm", sup=True, hp=0.3, foes=[CO((0, -6), 1.0), ((5, 0), 1.0, "TntDude", False)])["rule"] != "cloak_escape"
    # Sandy cloak_endgame (endgame's tile, mode place) and cloak_engage (team: 5-6 tiles toward a weak enemy, mode place)
    pk = want(rrun(me="Sandstorm", sup=True, left=2, grid=ge, foes=[((5, 0), 1.0, None, False)], sliders={"aggressive": 0}),
              "cloak_endgame", "super", "endgame (2 left), enemy 5 tiles E: sandstorm on the gas edge")
    assert pk["mode"] == "place" and rrun(me="Sandstorm", left=2, grid=ge, foes=[((5, 0), 1.0, None, False)], sliders={"aggressive": 0})["rule"] == "endgame"
    pk = want(rrun(me="Sandstorm", sup=True, team=3, mates=[((-2, 0), 1.0, None, False)], foes=[((8, 0), 0.4, None, False)]),
              "cloak_engage", "super", "enemy 8 tiles E, mate 2 tiles W: sandstorm ahead", sx=1)
    assert pk["mode"] == "place" and 4.0 <= pk["dx"] <= 7.0
    # Mortis super_finish: Piper 8 tiles E at 15 % (840 hp vs 2 x 900) -> bats; at hp 40 % a Piper 8 tiles off -> bats
    # for the heal; rule 4's 50 % test is off for him (Piper at 45 % = 2520 hp survives the bats)
    want(rrun(me="Undertaker", sup=True, foes=[SN((8, 0), 0.15)]), "super_finish", "super", "Sniper 8 tiles E at 15 %: bats (finish)", sx=1)
    want(rrun(me="Undertaker", sup=True, hp=0.4, foes=[SN((8, 0), 0.6)]), "super_finish", "super", "hp 40 %, Sniper 8 tiles E: bats (heal)")
    assert rrun(me="Undertaker", sup=True, foes=[SN((8, 0), 0.45)])["rule"] not in ("super", "super_finish") and run(me="Undertaker", sup=True, foes=[SN((8, 0), 0.45)])["rule"] == "super"
    # Mico finish_jump: a Piper 3 tiles E at 30 % (1680 hp vs 2 x 1140) -> engage it with the jump; no ammo: not
    want(rrun(me="Leaper", foes=[SN((3, 0), 0.3)]), "finish_jump", "engage", "Sniper 3 tiles E at 30 %: jump (finish)", sx=1)
    assert rrun(me="Leaper", ammo=0.0, foes=[SN((3, 0), 0.3)])["rule"] != "finish_jump" and rrun(me="Leaper", foes=[SN((3, 0), 0.6)])["rule"] != "finish_jump"
    # Mico no_dive_grouped: in a bush, a full Piper 5 tiles off waits for the ambush; with a second enemy next to her: not
    assert rrun(me="Leaper", inbush=True, foes=[SN((5, 0))])["rule"] == "ambush"
    assert rrun(me="Leaper", inbush=True, foes=[SN((5, 0)), ((5, 2), 1.0, None, False)])["rule"] != "ambush"
    # Dynamike barrel_zone: two full enemies together 5-6 tiles E; one next to the gas; one in a walled pocket; not alone
    want(rrun(me="TntDude", sup=True, foes=[((5, 0), 1.0, None, False), ((6, 1), 1.0, None, False)]), "barrel_zone", "super", "two enemies together: area super", sx=1)
    want(rrun(me="TntDude", sup=True, grid=grid(poison=[(0, 5, 0, 25)]), foes=[((0, -6), 1.0, None, False)]), "barrel_zone", "super", "next to the gas: area super", sy=-1)
    gpk = grid(indestructible=[(11, 14, 16, 19)]); gpk[12, 17] = Fl     # enemy 5 tiles E boxed in
    want(rrun(me="TntDude", sup=True, grid=gpk, foes=[((5, 0), 1.0, None, False)]), "barrel_zone", "super", "in a walled pocket: area super")
    assert rrun(me="TntDude", sup=True, foes=[((5, 0), 1.0, None, False)])["rule"] != "barrel_zone"
    assert run(me="TntDude", sup=True, foes=[((5, 0), 1.0, None, False), ((6, 1), 1.0, None, False)])["rule"] != "barrel_zone"
    # rules from the game tables on brawlers not researched yet (roles.MECHANIC): Griff's spread super (pb 3.5 tiles),
    # Grom's lobbed bomb, El Primo's charge, Fang's short reach
    want(rrun(me="AssaultShotgun", sup=True, foes=[SN((3, 0), 0.4)]), "point_blank", "super", "Sniper 3 tiles E at 40 %: point-blank super", sx=1)
    assert rrun(me="AssaultShotgun", sup=True, foes=[SN((5, 0), 0.4)])["rule"] != "point_blank"
    want(rrun(me="CrossBomber", sup=True, foes=[((5, 0), 1.0, None, False), ((6, 1), 1.0, None, False)]), "barrel_zone", "super",
         "two enemies together: area super", sx=1)
    want(rrun(me="Luchador", sup=True, hp=0.6, foes=[SN((8, 0))], grid=gcb), "charge_cover", "hide", "Sniper 8 tiles E in the open: holding the charge, bush", sx=-1)
    pk = rrun(me="KickerDude", foes=[((4, 0), 1.0, "BullDude", False)]); assert pk["rule"] == "avoid_brawl" and pk["kind"] == "avoid", pk
    assert run(me="KickerDude", foes=[((4, 0), 1.0, "BullDude", False)])["rule"] != "avoid_brawl"
    # Piper snipe_band also kites an even Colt that walked within 6 tiles (no engage test): back to the band
    want(rrun(foes=[CO((5, 0), 1.0)]), "snipe_band", "engage", "Gunslinger 5 tiles E at 100 %: too close: stepping back to 9 tiles to snipe")

    # batch pl4 brawler rules (#113 part 2; notes/super_research/attack_super): each fires on its key scene and not on a
    # near miss; roles off, none of them fires
    U = lambda xy, hp=1.0, wall=False: (xy, hp, None, wall)       # an unknown enemy (tracked, moving +x)
    def no(rule, **kw): pk = rrun(**kw); assert pk["rule"] != rule, (rule, pk); assert run(**kw)["rule"] != rule, rule
    # Otis silence_grab: a Bull diving 3 tiles off -> starfish it; a mate next to an enemy 7 tiles off -> silence it
    want(rrun(me="Silencer", sup=True, foes=[((3, 0), 1.0, "BullDude", False)]), "silence_grab", "super", "BullDude 3 tiles E at 100 %: diving: starfish", sx=1)
    want(rrun(me="Silencer", sup=True, team=3, mates=[U((5, 1))], foes=[U((7, 0))]), "silence_grab", "super", "a mate on it: silence it")
    no("silence_grab", me="Silencer", sup=True, foes=[U((7, 0))])
    # Pam turret_cover: hp 60 %, enemy behind a wall -> turret on me (mode heal, a turret's window); in the open -> to cover
    pk = want(rrun(me="MinigunDude", sup=True, hp=0.6, foes=[U((6, 0), wall=True)]), "turret_cover", "super", "behind a wall: turret behind cover")
    assert pk["mode"] == "heal" and pk["slot"] == -1 and pk["heal_s"] == I.HEAL_SLOW_S, pk
    pk = want(rrun(me="MinigunDude", sup=True, hp=0.6, foes=[U((8, 0))], grid=gcw), "turret_cover", "move_to", "in the open: to cover")
    assert PR._blocked(vw, 8.0, 0.0)[int(_C + 0.5 + pk["dy"]), int(_C + 0.5 + pk["dx"])], pk
    assert rrun(me="MinigunDude", sup=True, team=3, mates=[U((2, 0), 0.6)], foes=[U((6, 0), wall=True)])["rule"] == "turret_cover"
    no("turret_cover", me="MinigunDude", sup=True, foes=[U((6, 0), wall=True)])
    # Pearl steam_blast (3.33 tiles around her): two enemies in it; one behind a wall; not one full enemy in the open
    want(rrun(me="Cooker", sup=True, foes=[U((2, 0)), U((0, 3))]), "steam_blast", "super", "2 enemies in the blast: steam blast")
    want(rrun(me="Cooker", sup=True, foes=[U((3, 0), wall=True)]), "steam_blast", "super", "behind a wall: blasting it open", sx=1)
    no("steam_blast", me="Cooker", sup=True, foes=[U((2, 0))])
    # Penny coin_splash: a weak enemy 4 tiles E with another 3 tiles behind it -> shoot the front one; cannon_cover: an
    # enemy 8 tiles off behind a wall -> the cannon behind my cover (mode place)
    pk = want(rrun(me="ArtilleryDude", foes=[U((3.5, 0), 0.4), U((6.5, 0.3))]), "coin_splash", "engage", "one behind it: coins split", sx=1)
    assert pk["slot"] == 0 and rrun(me="ArtilleryDude", foes=[U((3.5, 0), 0.4), U((3.5, 3))])["rule"] != "coin_splash"
    pk = want(rrun(me="ArtilleryDude", sup=True, foes=[U((8, 0), wall=True)]), "cannon_cover", "super", "behind a wall: cannon by me")
    assert pk["mode"] == "place"; no("cannon_cover", me="ArtilleryDude", sup=True, foes=[U((8, 0))])
    # Pierce mark_barrage: two enemies within the 3-tile mark; an enemy behind a wall; not one in the open
    want(rrun(me="Bulletstorm", sup=True, foes=[U((6, 0)), U((7, 2))]), "mark_barrage", "super", "2 enemies in the mark: marked barrage")
    want(rrun(me="Bulletstorm", sup=True, foes=[U((6, 0), wall=True)]), "mark_barrage", "super", "behind a wall: marked barrage")
    no("mark_barrage", me="Bulletstorm", sup=True, foes=[U((6, 0))])
    # R-T plant_legs: in a lane between walls, an enemy 6 tiles up it -> split there (mode place); not in the open
    gln = grid(indestructible=[(0, 25, 11, 12), (0, 25, 13, 14)])
    pk = want(rrun(me="Splitter", sup=True, grid=gln, foes=[U((0, -6))]), "plant_legs", "super", "in a choke: legs hold it")
    assert pk["mode"] == "place"; no("plant_legs", me="Splitter", sup=True, foes=[U((0, -6))])
    # Rico / Sam super_line: two enemies on one line; not one alone. Sam super_finish: 2 x 1400 kills a Piper at 20 %
    # (1120 hp), not at 60 % (3360 hp; rule 4 stays off for him)
    want(rrun(me="TrickshotDude", sup=True, foes=[U((5, 0)), U((10, 0.5))]), "super_line", "super", "2 on the line: piercing super", sx=1)
    want(rrun(me="WeaponThrower", sup=True, foes=[U((4, 0)), U((7, 0))]), "super_line", "super", "2 on the line", sx=1)
    no("super_line", me="TrickshotDude", sup=True, foes=[U((5, 0))])
    want(rrun(me="WeaponThrower", sup=True, foes=[SN((6, 0), 0.2)]), "super_finish", "super", "Sniper 6 tiles E at 20 %: super (finish)")
    assert rrun(me="WeaponThrower", sup=True, foes=[SN((6, 0), 0.6)])["rule"] not in ("super", "super_finish")
    # Rosa shield_engage: hp 60 %, an enemy 3 tiles off -> Strong Stuff; two enemies close at full hp too; not one at full hp
    want(rrun(me="Rosa", sup=True, hp=0.6, foes=[U((3, 0))]), "shield_engage", "super", "enemy 3 tiles E, hp 60 %: Strong Stuff", sx=1)
    want(rrun(me="Rosa", sup=True, foes=[U((3, 0)), U((0, 5))]), "shield_engage", "super", "2+ enemies close: Strong Stuff")
    no("shield_engage", me="Rosa", sup=True, foes=[U((3, 0))])
    assert RO.profile("Rosa")["trigger"] == 3.5 and RO.profile("Rosa")["ambush"]
    # pierce_line (Tara, Starr Nova, Rosa): a weak enemy with a second one on the line behind -> shoot along it
    pk = want(rrun(me="BlackHole", foes=[U((3.5, 0), 0.4), U((6.5, 0.5))]), "pierce_line", "engage", "two in a line: piercing shot", sx=1)
    assert pk["slot"] == 0 and rrun(me="Rosa", foes=[U((2, 0), 0.4), U((3.5, 0.2))])["rule"] == "pierce_line"
    assert rrun(me="MagicalGirl", foes=[U((3, 0), 0.4), U((5, -0.5))])["rule"] == "pierce_line"
    no("pierce_line", me="BlackHole", foes=[U((3.5, 0), 0.4), U((3.5, 4))])
    # Ruffs supply_drop: on a mate with no enemy within 4 tiles of it (mode place); solo, on me before a fight; not with an
    # enemy 3 tiles off
    pk = want(rrun(me="Ruffs", sup=True, team=3, mates=[U((4, 0))], foes=[U((0, -9))]), "supply_drop", "super", "mate 4 tiles E out of contact", sx=1)
    assert pk["mode"] == "place" and "supply drop on me" in rrun(me="Ruffs", sup=True, foes=[U((8, 0))])["reason"]
    no("supply_drop", me="Ruffs", sup=True, foes=[U((3, 0))])
    # Shade: ghost_escape (hp 30 %, a Bull 2 tiles E, a wall W: through it, mode escape); ghost_flank (a weak enemy 6 tiles
    # E behind a wall); wall_hug (an even enemy 3 tiles off behind a wall: hit through it); none in the open
    gwW = grid(indestructible=[(6, 19, 10, 11)])
    pk = want(rrun(me="Ghost", sup=True, hp=0.3, grid=gwW, foes=[((2, 0), 1.0, "BullDude", False)]), "ghost_escape", "super",
              "hp 30 %, BullDude 2 tiles E: walking through the wall", sx=-1)
    assert pk["mode"] == "escape" and pk["dx"] <= -3 and rrun(me="Ghost", sup=True, hp=0.3, foes=[((2, 0), 1.0, "BullDude", False)])["rule"] != "ghost_escape"
    want(rrun(me="Ghost", sup=True, foes=[U((6, 0), 0.4, True)]), "ghost_flank", "super", "behind a wall: walking through it", sx=1)
    no("ghost_flank", me="Ghost", sup=True, foes=[U((6, 0), 0.4)])
    want(rrun(me="Ghost", foes=[U((3, 0), 0.9, True)]), "wall_hug", "engage", "behind a wall: hugging through it", sx=1)
    no("wall_hug", me="Ghost", foes=[U((3, 0), 0.9)])
    # Sirius shadow_steal: two Pipers in range -> the one with more hit points; not unknown enemies (no brawler to copy)
    pk = want(rrun(me="Shadowdemon", foes=[SN((3.5, 0), 0.5), SN((5, 2), 0.8)]), "shadow_steal", "engage", "the strongest in range: stealing a shadow")
    assert pk["slot"] == 1; no("shadow_steal", me="Shadowdemon", foes=[U((5, 0), 0.5)])
    # split_hit (Spike, Surge): a weak enemy with another 2 tiles behind -> the front one; Spike not within 3 tiles
    pk = want(rrun(me="Cactus", foes=[U((3.5, 0), 0.4), U((5.5, 1))]), "split_hit", "engage", "another behind it: the split hits both", sx=1)
    assert pk["slot"] == 0 and rrun(me="Cactus", foes=[U((2, 0), 0.4), U((4, 0))])["rule"] != "split_hit"
    assert rrun(me="PowerLeveler", foes=[U((2, 0), 0.4), U((4, 0))])["rule"] == "split_hit"
    # Spike stick_zone: an enemy walking at me (from the W, moving E) -> slow field; not one walking away (E, moving E)
    want(rrun(me="Cactus", sup=True, foes=[U((-5, 0))]), "stick_zone", "super", "coming at me: slow field on it", sx=-1)
    no("stick_zone", me="Cactus", sup=True, foes=[U((5, 0))])
    # Sprout hedge_block (hp 40 %, a chaser 2 tiles E: the hedge between us, mode escape); hedge_trap (an enemy in a
    # walled pocket: box it in, mode place); neither at full hp in the open
    pk = want(rrun(me="Wally", sup=True, hp=0.4, foes=[U((2, 0))]), "hedge_block", "super", "hp 40 %, enemy 2 tiles E: hedge between us", sx=1)
    assert pk["mode"] == "escape" and 0 < pk["dx"] < 2; no("hedge_block", me="Wally", sup=True, hp=0.8, foes=[U((2, 0))])
    pk = want(rrun(me="Wally", sup=True, grid=gpk, foes=[U((5, 0))]), "hedge_trap", "super", "by a wall: hedge to box it in", sx=1)
    assert pk["mode"] == "place"; no("hedge_trap", me="Wally", sup=True, foes=[U((5, 0))])
    # Squeak: blob_cluster replaces the table's barrel_zone (two together; cornered); sticky_cover (a blob through a wall)
    assert "barrel_zone" not in RO.profile("StickyBomb")["rules"] and RO.unconfirmed("StickyBomb") == ()
    want(rrun(me="StickyBomb", sup=True, foes=[U((5, 0)), U((6, 1))]), "blob_cluster", "super", "two enemies together: blomb cluster", sx=1)
    want(rrun(me="StickyBomb", sup=True, grid=gpk, foes=[U((5, 0))]), "blob_cluster", "super", "cornered: blomb cluster")
    no("blob_cluster", me="StickyBomb", sup=True, foes=[U((5, 0))])
    want(rrun(me="StickyBomb", foes=[U((5, 0), 0.9, True)]), "sticky_cover", "engage", "behind a wall: the blob blasts through", sx=1)
    no("sticky_cover", me="StickyBomb", foes=[U((5, 0), 0.9)])
    # Starr Nova nova_transform: dash 4.33 tiles onto an even enemy at hp > 40 %; at hp 40 % only a target two sword hits
    # (2 x 2 x 1100) kill (25 % of 8000 = 2000)
    want(rrun(me="MagicalGirl", sup=True, foes=[U((3, 0))]), "nova_transform", "super", "transforming in (super)", sx=1)
    want(rrun(me="MagicalGirl", sup=True, hp=0.4, foes=[U((3, 0), 0.25)]), "nova_transform", "super", "two sword hits (super)", sx=1)
    no("nova_transform", me="MagicalGirl", sup=True, hp=0.4, foes=[U((3, 0), 0.6)])
    # Stu: stu_burn (dash through an enemy 2 tiles off; after one fleeing 4 tiles E); stu_hop (one 6 tiles W: hop sideways)
    want(rrun(me="Roller", sup=True, foes=[U((2, 0), 0.9)]), "stu_burn", "super", "dashing through it (fire trail)", sx=1)
    want(rrun(me="Roller", sup=True, foes=[U((4, 0), 0.9)]), "stu_burn", "super", "fleeing: dashing after it")
    pk = want(rrun(me="Roller", sup=True, foes=[U((-6, 0), 0.9)]), "stu_hop", "super", "hop")
    assert pk["mode"] == "place" and abs(pk["dy"]) > abs(pk["dx"]) and np.hypot(pk["dx"], pk["dy"]) <= 7 / 3 + 0.5, pk
    no("stu_burn", me="Roller", sup=True, foes=[U((-4, 0), 0.9)])
    # Surge stage_up: no enemy within 5 tiles -> super for the stage (mode place); not with one 4 tiles off
    pk = want(rrun(me="PowerLeveler", sup=True, foes=[U((9, 0))]), "stage_up", "super", "super for the next stage", sx=-1)
    assert pk["mode"] == "place" and rrun(me="PowerLeveler", sup=True)["rule"] == "stage_up"; no("stage_up", me="PowerLeveler", sup=True, foes=[U((4, 0), 0.9)])
    # Tara gravity_pull: two enemies within the 4-tile pull; an enemy next to my mate; not one alone
    want(rrun(me="BlackHole", sup=True, foes=[U((5, 0)), U((6, 1))]), "gravity_pull", "super", "2 enemies in the pull (super)", sx=1)
    want(rrun(me="BlackHole", sup=True, team=3, mates=[U((5, 1))], foes=[U((6, 0))]), "gravity_pull", "super", "next to my mate (super)")
    no("gravity_pull", me="BlackHole", sup=True, foes=[U((5, 0))])
    # Tick head_hunt: a weak enemy 5 tiles off, or a full one behind a wall; not a full one in the open, nor one 7 tiles off
    want(rrun(me="ClusterBombDude", sup=True, foes=[U((5, 0), 0.4)]), "head_hunt", "super", "homing head (super)", sx=1)
    want(rrun(me="ClusterBombDude", sup=True, foes=[U((5, 0), 1.0, True)]), "head_hunt", "super", "behind a wall: homing head")
    no("head_hunt", me="ClusterBombDude", sup=True, foes=[U((5, 0))]); no("head_hunt", me="ClusterBombDude", sup=True, foes=[U((7, 0), 0.4)])
    # Trunk ring_band: a weak enemy -> engage it from the outer ring (mode band 2.67-3.33 tiles)
    pk = want(rrun(me="Domain", foes=[U((5, 0), 0.4)]), "ring_band", "engage", "spinning from 3 tiles (outer ring)", sx=1)
    assert pk["mode"] == "band" and np.allclose(pk["band"], (8 / 3, 10 / 3)) and run(me="Domain", foes=[U((5, 0), 0.4)])["rule"] == "engage"
    # Willow hex_tank: a full enemy 7 tiles off with two of its team by it, none near me -> Hex; not with one by it;
    # lantern_lob: an enemy 5 tiles off behind a wall -> lob over it; not one 3 tiles off
    want(rrun(me="Puppeteer", sup=True, foes=[U((7, 0)), U((8, 2)), U((9, -2))]), "hex_tank", "super", "its team by it: Hex", sx=1)
    no("hex_tank", me="Puppeteer", sup=True, foes=[U((7, 0)), U((8, 2))])
    want(rrun(me="Puppeteer", foes=[U((5, 0), 0.9, True)]), "lantern_lob", "engage", "behind a wall: lobbing over", sx=1)
    no("lantern_lob", me="Puppeteer", foes=[U((3, 0), 0.9, True)])
    # Ziggy storm_lane: two enemies down one lane 6-10 tiles out -> the storm; lead_strike: an enemy in a bush 6 tiles off
    want(rrun(me="Fury", sup=True, foes=[U((6, 0)), U((10, 1))]), "storm_lane", "super", "a lane of enemies: storm down it", sx=1)
    no("storm_lane", me="Fury", sup=True, foes=[U((6, 0)), U((6, 6))])
    gzb = grid(bush=[(11, 14, 17, 20)])
    want(rrun(me="Fury", foes=[U((6, 0), 0.9)], grid=gzb), "lead_strike", "engage", "in a bush: strike on it", sx=1)
    no("lead_strike", me="Fury", foes=[U((6, 0), 0.9)])

def _check_order(k, fx):
    """every rule fired once; priority order (a state built for rule k that also matches a later rule picks k), the
    sub-tile offsets, preemption hysteresis; prints the reasons"""
    P, Fl, run, grid, want, seen = k.P, k.Fl, k.run, k.grid, k.want, k.seen
    gg, gr, T, F2, ge, gp, gb, gx = (fx[n] for n in ("gg", "gr", "T", "F2", "ge", "gp", "gb", "gx"))
    assert set(seen) == set(RULES), set(RULES) - set(seen)
    # priority order: each state built for rule k also matching a later rule picks k
    rich = dict(team=3, mates=[((7, 0), 1.0, None, False)], cubes=[(0, 3)], sliders={"bush_camp": 1.5})
    order = [("gas", dict(grid=gg, hp=0.3, foes=[((0, -4), 1.0, None, False)])),
             ("rotate", dict(grid=gr, hp=0.3, foes=[((0, -4), 1.0, None, False)])),
             ("low_hp", dict(hp=0.3, me="ShotgunGirl", sup=True, foes=[T, ((0, -4), 0.3, None, False)])),
             ("super", dict(me="ShotgunGirl", sup=True, hp=0.5, foes=[((4, 0), 0.4, "Undertaker", False), ((0, 4), 0.4, None, False)])),
             ("thrower_wall", dict(hp=0.5, foes=[T, ((4, 0), 1.0, "Undertaker", False)])),
             ("keep_away", dict(foes=[((4, 0), 1.0, "Undertaker", False), ((8, 0), 1.0, None, False)] + F2, hp=0.6)),
             ("outclassed", dict(hp=0.6, foes=[((8, 0), 1.0, None, False)] + F2)),
             ("fight", dict(foes=F2, left=2, grid=ge)), ("endgame", dict(left=2, grid=ge, **rich)),
             ("regroup", dict(foes=[((5, 0), 0.4, None, False)], **rich)), ("engage", dict(foes=[((5, 0), 0.4, None, False)], cubes=[(0, 3)], grid=gp)),
             ("pin", dict(grid=gp, foes=[((0, -6), 0.75, None, False)], cubes=[(3, 0)])),
             ("check_bush", dict(cubes=[(0, 3)], grid=gb, sliders={"bush_camp": 1.5}, since_cb=None)),
             ("farm", dict(cubes=[(0, 3)], grid=gb, sliders={"bush_camp": 1.5})), ("hide", dict(grid=np.where(gx == Fl, gb, gx), sliders={"bush_camp": 1.5})),
             ("explore", dict(grid=gx))]
    for rule, kw in order:
        pk = run(**kw); assert pk["rule"] == rule, (rule, pk)
    # the sub-tile position shifts tile offsets (my tile centre = 0.5 - sub)
    pk = run(boxes=[(-4, 0)], sub=(0.9, 0.5)); assert np.isclose(pk["dx"], -4.0)
    pk = run(grid=gb, sliders={"bush_camp": 1.5}, sub=(0.9, 0.5)); assert np.isclose(pk["dx"], -3.4), pk   # entity rows: exact offsets
    # preemption / hysteresis
    assert preempts("farm", (0, 0), "gas", (1, 0)) and not preempts(None, (0, 0), "gas", (5, 0))   # random intents: never
    assert preempts("farm", (0, 0), "low_hp", (5, 0)) and not preempts("farm", (0, 0), "low_hp", (1, 1))   # higher: target > 2 tiles
    assert not preempts("low_hp", (0, 0), "farm", (9, 9)) and not preempts("farm", (0, 0), "none", (9, 9))  # lower / none: never
    assert preempts("engage", (0, 0), "engage", (3, 0)) and not preempts("engage", (0, 0), "engage", (1.5, 1))   # re-target
    assert preempts("farm", (0, 0), "rotate", (5, 0)) and not preempts("rotate", (0, 0), "pin", (5, 0))
    print("planner ok: %d rules fire on their states in priority order, identity rules skip unknown enemies, strength / "
          "ammo / heal gates, wall-aware targets, fallback none, preemption hysteresis %.0f tiles" % (len(RULES), HYST))
    for r in RULES: print("  %-12s %s" % (r, seen[r]))


if __name__ == "__main__":
    sys.exit(_check())
