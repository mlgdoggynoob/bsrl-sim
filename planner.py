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
View.pets = my team's summon rows (teammate_summon: turret, bear, ...; no owner column, so in teams a mate's counts too).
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
  The attack_super round (notes/super_research/attack_super/<brawler>.md; numbers: the constants block, [?] = research
  only). Mode place = a point super, achieved once fired (it does no damage of its own); "behind a wall" = ent LOS.
  B15 cocoon_escape (Charlie) my super ready, hp < 0.4, an enemy within 4 tiles in the open -> cocoon it (place)
  B16 grapple_escape (Buzz) my super ready, hp < 0.35, an enemy within 1.2 x its reach -> super at a wall tile 5 tiles ..
                   my super range off on its far side, the farthest from every enemy (mode escape)
  B17 bee_peel     (Bea) my super ready, a diver within 5 tiles -> super it (the bees slow it)
  B18 mine_retreat (Bo) my super ready, hp < 0.5, an enemy walking toward me within 5 tiles -> mines halfway (place)
  B19 tailspin     (Carl) my super ready: hp < 0.3 and the nearest enemy within 5 tiles -> spin to a tile 3-6 tiles off
                   on its far side (escape); hp > 0.4 and it within 3 tiles -> super it
  B20 overdrive    (Bolt) my super ready: hp < 0.35 and an enemy within its reach + 2 -> super toward a tile 3-6 tiles off
                   on its far side (escape); hp >= 0.5 and an enemy within 6 tiles that passes the engage test -> super (place)
  B21 swamp        (Angelo) my super ready, an enemy within 3 tiles, or a known healer (profile heal_team, R < 1.5)
                   within 10 -> super at my feet (place)
  B22 tax_dash     (Colette) my super ready, an enemy within my super range with no wall between: its hit points <=
                   POWER x sdmg -> super it (finish); else me below 0.4 -> super the nearest (the dash comes back)
  B23 pounce       (Alli) >= 1 ammo bar, in a bush or on water, an enemy one dash .. one dash + 1 tile off, R < 1.5 -> engage
  B24 long_stun    (Buzz) my super ready, an enemy 6 tiles .. my super range, no wall, below 70 % -> grapple onto it (place)
  B25 stalk_open   (Alli) my super ready, an enemy within 6 tiles above 70 %, R < 1.5 -> stealth (place, my tile)
  B26 star_dive    (Bonnie) my super ready, hp > 0.5, an enemy 4 tiles .. my super range below 50 % or with another
                   within 2 tiles, never one with 2 more within 4 -> super it
  B27 dash_heal    (Berry) team, my super ready, a mate below 50 % within my super range, no wall -> dash through it (heal)
  B28 reflect_wall (Buster) my super ready, a known non-thrower of range >= 4, 4-9 tiles off with me in its range, no wall
                   -> super toward it (place)
  B29 torrent_band (Clancy) my attack super ready, an enemy 0.75-1 x my super range (its full damage) -> super it; rule 4
                   skips targets within 0.4 x my super range (half damage)
  B30 cocoon_pick  (Charlie) my super ready, an enemy in my super range, no wall, above 50 % or within 3 tiles of a mate
                   below 50 % -> cocoon it (place; the one on a hurt mate, else the most hit points)
  B31 mark_target  (Belle) my super ready, an enemy in my super range above 50 % -> super the one with the most hit points
  B32 spitball     (Bibi) my attack super ready, an enemy 4 .. min(super range, 15) tiles behind a wall (it bounces) or
                   with another enemy within 1 tile of the line through it (it pierces) -> super it
  B33 rain_cover   (Brock) my attack super ready, an enemy in my super range behind a wall -> super it
  B34 wall_storm   (Colt) my attack super ready, an enemy in my super range behind a wall whose line crosses a
                   breakable wall tile, or one with another enemy on its line -> super it
  B35 oil_zone     (Amber) my super ready, an enemy in my super range in a bush or with >= 3 of 8 neighbours blocked ->
                   oil on it (place; her flame lights it)
  B36 rat_pack     (Ash) my attack super ready, an enemy beyond my range within 8 tiles behind a wall or walking away -> super it
  B37 plant_booster (8-Bit) my super ready, an enemy within 10 tiles -> booster 2-4 tiles behind me (place)
  B38 wall_lob     (Barley) >= 2/3 ammo, an enemy in my range behind a wall, R < 1.5, no thrower -> engage (lob over)
  B39 splash_pair  (Berry) team, >= 1 ammo bar, a mate below 70 % in my range with an enemy within 1.67 tiles of it ->
                   engage that enemy (one lob heals and hurts)
  B40 blood_hunt   (Alli) an enemy below 50 % within 8 tiles, R < 1.5 -> engage it (her enrage)
  B41 hover_charge (Buzz) no super, the nearest enemy 3-7 tiles off, R < 1 -> hold a reachable tile 4-6 tiles from it
                   (his super charges near enemies)
  B42 lay_post     (Chuck) my super ready, no enemy within 6 tiles -> a post 3-6 tiles off next to a wall / bush, the
                   farthest from the enemies in view (place)
  snipe_band also holds the research's keep-range band of 8-Bit, Bea, Belle, Byron (7-10), Bonnie, Brock (7-9), Colt (6-9).
  Left out (the observation lacks the state, the play is an aim or a hold, a gadget, or a needed mechanic is missing):
  8-Bit stay in the aura (the booster is not in the rows); Alli none; Amber the piercing line and fuel (aim / the ammo
  gate); Angelo charged draws (a hold), water retreat (move_to snaps to walkable tiles); Ash Rage, the broom line;
  Barley Herbal Tonic (gadget); Bea the charged shot; Belle the chain bolt (engage already shoots the nearest);
  Berry the puddle zone (no objective / choke in the obs); Bibi the Home Run bar; Bo mine_zone (no objective), arrow
  splash (aim); Bolt speed ramp / ram / vent / hyper wall break (no speed state, engage covers the vent); Bonnie the
  form switch (the small form is not a profile); Brock splash rocket (aim), Rocket Fuel (gadget); Buster the cone and
  stay-close (engage / regroup); Buzz the close waves (engage); Byron the heal dart (a main attack on a mate: no intent
  kind); Carl the boomerang / wall throw (aim); Charlie the yo-yo return (aim); Chester all (the rolled super and the
  bells are not in the obs); Chuck the rail dash (the posts are not in the rows); Clancy the token stages, Pumping Up
  (engage's finish); Colette the %-HP shot (target choice inside engage).
  The attack_super round (#113, notes/super_research/attack_super/<brawler>.md; constants with [?] come from the research
  alone). Supers ("super at it" = anchored to that enemy; "place" = mode place, achieved once fired; landing = super_escape's):
  B43 super_bail   (after super_escape) a dash / jump / blink super, hp below low_hp's threshold, the nearest enemy within
                   BAIL_NEAR -> super at the landing, mode escape (Crow, Darryl, El Primo, Gigi); B44 door_escape: the same
                   for Gray's door cast                             "hp 30 %, ShotgunGirl 3 tiles E: leaping away 9 tiles W (super)"
  B45 torpedo_heal an enemy within TORP_D and (me below TORP_HP: mode heal on me, or 2+ that close: place) (Hank)
  B46 second_life  me below LIFE_HP with an enemy within LIFE_NEAR -> place on me; else a mate in my super range below it
                   with an enemy that near it -> place on the mate (Doug's revive)
  B47 spooky_shield a mate in my super range below SHIELD_MATE with an enemy within SHIELD_D of it -> place on it; else me
                   below SHIELD_SELF with an enemy within SHIELD_NEAR -> place on me (Gus)
  B48 push_peel    me below GALE_PEEL_HP, the nearest enemy within GALE_PEEL_D -> super at it (Gale)
  B49 fear_diver   a diver in my super range walking in (velocity toward me) or within FEAR_MATE of a mate -> super (Glowy)
  B50 slow_cloud   an enemy within CLOUD_D or a diver within CLOUD_DIVER -> place on me (Emz)
  B51 regen_wait   (before low_hp) hp below REGEN_HP, no enemy within REGEN_CLEAR -> hide in a bush <= 5 tiles, else
                   behind a wall from the nearest, else hold my tile (Griff's regeneration)
  B52 jae_burst    a mate within JAE_R below JAE_MATE -> super, mode heal on it; else me below JAE_SELF -> heal on me
  B53 leap_finish  an enemy in my super range below LEAP_FIN -> super at it (Crow: his range = his leap, super_engage never)
  B54 realm_pick   an enemy in my super range (through walls) with hit points <= mine or a marksman / artillery, no
                   other enemy within REALM_ALONE of me -> super at it (Cordelius)
  B55 pit_trap     an enemy in my super range below PIT_HP, with another within PIT_R, or walking away -> super (Damian)
  B56 roll_spend   hp > ROLL_HP, ammo >= 2/3, an enemy ROLL_MIN .. my super range below R OUT_R -> super (Darryl)
  B57 mount_up     the nearest enemy within MOUNT_D -> place on me (Draco)
  B58 wall_leap / B59 wall_slam / B60 wall_crack: an enemy behind a wall in my super range (El Primo: beyond my range,
                   hp >= WALL_HP) -> super at it, the super breaks the cover (El Primo, Frank, Grom)
  B61 stun_slam    an enemy in my super range with a second within CONE degrees, or within SLAM_ONE with a mate within
                   SLAM_MATE of it -> super (Frank)
  B62 push_out / B63 push_stun: an enemy in my super range with gas / water / the map edge (push_stun: a wall, from
                   PUSH_MIN tiles) within PUSH_BEHIND tiles behind it -> super (Gale)
  B64 pull_pick    ammo >= 2/3 or a mate within PULL_MATE, an enemy PULL_MIN .. my super range below PULL_HP or squishy
                   -> super (Gene)
  B65 egg_over_wall an enemy in my super range behind a wall or in a bush -> place on it (Eve)
  B66 warp_trade   a known shooter (range >= SHOOTER) TRADE_LO-TRADE_HI tiles off -> place midway (Finx)
  B67 door_flank   an enemy below FLANK_HP behind a wall FLANK_LO-FLANK_HI tiles off -> place at a walkable tile in my
                   super range FLANK_AT tiles from it with a clear shot (Gray)
  B68 cashback     an enemy CASH_LO .. my super range, or one with another in line -> super, lowest first (Griff)
  B69 quake_pull   ammo >= 2/3, an enemy QUAKE_LO-QUAKE_HI tiles off -> place on me (Jacky)
  B70 bush_scout   (before check_bush) hp > SCOUT_HP, no enemy, a bush 2-SCOUT_D tiles off -> place there (Janet's flight)
  Main attack / movement (engage unless said; band = engage mode band at the profile's band, snipe_band's kite rule):
  B71 snack_stay   (before regroup) team, no enemy within SNACK_CLEAR, a mate below SNACK_HP beyond my range -> regroup (Doug)
  B72 pierce_line  (after regroup) an enemy in my range with another in range within LINE_W of the line (Draco, Janet; B138)
  B73 cross_line   an enemy in my range behind a wall or with another on its row / column within CROSS_ARM (Grom)
  B74 hammer_cone  no diver within SWING_CLOSE, an enemy in my range with another in the cone or one swing
                   (roles.weapon) kills it (Frank)
  B75-B81 bands    charge_hover (no super; enemies within band hi + 2: Cordelius), spray_band (Emz), tip_band (enemies
                   within hi + 2: Draco), split_poke (enemies inside the band: Gene), tether_band (Glowy), shoe_poke (no
                   super, inside the band: Fang), shot_charge (no super, hp >= 50 %, known shooters within hi + 1: Gigi)
  B82-B85 close    shotgun_close (within the ambush trigger: Darryl), snack_ring, quake_close (walls ignored), spin_chase
                   (full ammo): the nearest enemy within my range below R OUT_R (Doug, Jacky, Gigi)
  B86-B113: the research round in notes/super_research/attack_super/ (#113; roles.py `rules` lists who has which). Each
  ends in an existing intent kind; "place" = super, mode place at a point (a summon, a zone, a self buff: achieved once
  fired); the others super / engage an enemy row. [?] thresholds are the research's (constants above)
  B86 stealth_escape (after cloak_escape) my super ready, hp below low_hp's threshold, the nearest enemy 4-6 tiles off
                   (beyond the 4 tiles it sees me invisible) -> super at a tile 1-2 tiles behind me, mode escape (Leon)
  B87 kit_ride     (after heal_panic) my super ready, a mate in my super range below 60 % -> super onto it (place); else me
                   below 40 % with a threat (low_hp's) -> super onto the healthiest mate in range (Kit)
  B88 shockwave    (after point_blank) my super ready, an enemy within my super range -> super it (Maisie)
  B89 mecha_drop   my super ready, an enemy within 3 tiles -> super it (the Mecha lands on me; Meg)
  B90 lifesteal_trade (after low_hp) hp > 40 %, >= 1 ammo bar, an enemy within 3 tiles with fewer hit points than mine
                   -> engage it (Kenji)
  B91 charge_lurk  (after ambush) in a bush, super not ready, the nearest enemy 4-6 tiles off, no finish -> hide on my tile,
                   mode quiet (it charges Lily's super)
  B92 close_burst  ammo >= 2/3, an enemy within 2 tiles of R < 1.5 -> engage it (Leon's full blade damage)
  B93 kit_latch    (after dive_ranged) my super ready, an enemy in my super range with hit points <= POWER x 2500 (x cubes),
                   or alone (no enemy within 5 tiles of it) of R < 1 -> super it, the fewest hit points first (Kit)
  B94 seed_dive    my super ready, an enemy in my super range with no wall between, hit points <= POWER x (super + 2
                   stabs), or alone of R < 1 with my hp >= 60 % -> super it (Lily's seed teleports her behind it)
  B95 stealth_dive my super ready, no enemy within 4 tiles, an enemy 5-12 tiles off below 60 % or of a squishy class, R
                   < 1.5 -> super on my tile (place; Leon)
  B96 chorus_dive  my super ready, hp >= 40 %, an enemy within 5 tiles of R < 1.5 -> super it (Melodie; the obs has no
                   note count: the research's notes >= 2 is not checked)
  B97 hypnotize    my super ready, an enemy in my super range within its reach of a mate below 40 % -> super it (peel);
                   else hp > 40 %, an enemy in my super range with < 2 other enemies within 6 tiles of it -> super it (Ollie)
  B98 knockup_peel my super ready, a KNOWN diver in my super range within 3 tiles of me or a mate -> super it (Mina)
  B99 cross_slash  (after super) my super ready, an enemy 4 tiles .. my super range off below 60 % or behind a wall ->
                   super it (Kenji)
  B100 peep_strike  my super ready, no enemy within 6 tiles, an enemy in my super range (sreach 12) whose hit points POWER
                   x sdmg (x cubes) kills -> super it; replaces rule 4 for the brawler (Nani)
  B101 beam_line    my super ready, an enemy in my super range with another within 1 tile of the beam through it -> super
                   it (Mandy; her finish is B10 super_finish)
  B102 dive_group   (after barrel_zone) my super ready, an enemy in my super range with another within the profile's burst
                   tiles of it -> super it (Moe 2.67, Nori 2.33)
  B103 syrup_zone   my super ready, an enemy in my super range with another within 3.67 tiles, else a KNOWN melee enemy
                   within 5 tiles -> super it (Lou's freeze pool)
  B104 storm_trap   my super ready, hp >= 50 %, ammo >= 2/3, an enemy in my super range of R < 1.2 -> super it, the lowest
                   first (Kaze's Fan Storm, she follows in)
  B105 snake_flush  my super ready, an enemy in my super range behind a wall or with another within 2 tiles -> super it
                   (Najia)
  B106 slam_line    my super ready, an enemy 5 tiles .. my super range off -> super it, the lowest first (Lumi)
  B107 pet_drop     my super ready, an enemy in my super range -> super (place) on it (Nita, Juju, Larry & Lawrie)
  B108 turret_lane  my super ready, no summon of my team in view at >= 30 % (teammate_summon rows: no owner column), the
                   nearest enemy beyond my super range within 12 tiles -> super (place) on a walkable tile 3 tiles .. my
                   super range off, < 60 deg off its direction, with a wall between it and the enemy if any (Jessie, Mr. P)
  B109 ego_flank    my super ready, an enemy 6-9 tiles off -> super (place) on a walkable tile in my super range 3-5 tiles
                   off the line to it, the most forward (Lola)
  B110 pierce_zone  my super ready, an enemy behind a wall in my range -> super on my tile (place; Meeple)
  B111 speed_call   (after regroup) team, my super ready, 2 mates within 4 tiles (1 in duos), and an enemy within 8 tiles
                   that passes the engage test or my and their mean hp < 40 % -> super on my tile (place; Max)
  B112 chain_focus  (after snipe_band) ammo >= 2/3, an enemy in my range of R < 1.5 with another within 6.67 tiles of it ->
                   engage it, the one nearest the others (Jessie's bounce); bounce_wall: hp >= 50 %, an enemy behind a wall
                   in my range of R < 1.5 -> engage it (Mr. P's hop); pet_focus: >= 1 ammo bar, an enemy within 6 tiles and
                   within 2 tiles of my team's summon -> engage it, the lowest first (Nita)
  B113 idle_charge  (after farm) super not ready, not in a bush, no enemy within 5 tiles -> hide in a reachable bush 1-5
                   tiles off (Kit's super fills over time)
  Snipe_band also runs Maisie's (6-8.67), Max's (6-8) and small Meg's (7-9) kite bands; super_finish Mandy's 2 x 2500.
  Batch pl4 (#113 part 2, notes/super_research/attack_super/<brawler>.md; constants with [?] are research numbers with
  no table row). Super rules (kind super; on an enemy unless a mode says otherwise):
  B114 ghost_escape (after super_escape; Shade) super ready, hp < 40 %, an enemy within 1.2 x its reach -> mode escape to
                   a walkable tile 3-6 tiles off, away from it, with a wall between it and me (the super walks through)
                                                                       "hp 30 %, BullDude 2 tiles E: walking through the wall W (super)"
  B115 hedge_block  (Sprout) super ready, hp < 50 %, an enemy within 3 tiles -> mode escape, the hedge between us
                                                                       "hp 40 %, enemy 2 tiles E: hedge between us (super)"
  B116 turret_cover (before point_blank; Pam) super ready, an enemy in view, me or a mate within 4 tiles below 70 % ->
                   behind a wall (its LOS) or out of its reach + 2: mode heal on me (heal_s); in the open: move_to a tile
                   <= 4 steps off with a wall between it and the enemy first (no such tile: the turret anyway)
                                                                       "hp 60 %, enemy 8 tiles E in the open: to cover N for the turret"
  B117 steam_blast  (Pearl, self-centred: no super range) an enemy within 3.33 tiles and (2+ in it, the target < 60 % or
                   behind a wall, or me < 50 % with a tank / assassin within 2 tiles: the knockback); Heat is not observed
                                                                       "enemy 3 tiles E at 100 %, behind a wall: blasting it open: steam blast (super)"
  B118 silence_grab (Otis) a KNOWN tank / assassin within 4 tiles in the open (disarm the diver); or (team) an enemy in
                   my super range in the open with a mate within 6 tiles of it      "enemy 7 tiles E at 100 %: a mate on it: silence it (super)"
  B119 shield_engage (after ambush; Rosa, a Shield super) the nearest enemy within 4 tiles and (hp < 80 % or 2+ enemies
                   within 6) -> super it (she closes in under -70 % damage)   "enemy 3 tiles E, hp 60 %: Strong Stuff, closing in (super)"
  B120 ghost_flank  (after super_engage; Shade) an enemy 4-10 tiles off behind a wall that passes the engage test
  B121 nova_transform (Starr Nova; her 4.33-tile dash is shorter than her range, so super_engage never fires) an enemy
                   in the dash's reach that two sword hits kill (2 x POWER x 1100), or R < 1.5 with my hp > 40 %
  B122 stu_burn     (Stu) an enemy of R < 1.5 within the dash (2.33 tiles), or fleeing (velocity away) within 2 dashes
  B123 hex_tank     (Willow) no enemy within 5 tiles of me; the enemy with the most hit points in my super range, >= 50 %,
                   with 2+ enemies within 5 tiles of it or the gas within 2         "enemy 7 tiles E at 100 %, its team by it: Hex (super)"
  B124 supply_drop  (before super; Ruffs) mode place on the nearest mate in my super range with no enemy within 4 tiles
                   of it; else (an enemy within 12 tiles, none within 4 of me) on my tile     "mate 4 tiles E out of contact: supply drop on it"
  B125 head_hunt    (Tick) an enemy within 6 tiles below 50 % or behind a wall (the head homes over walls)
  B126 super_line   (Rico, Sam) an enemy in my super range with a second within 1 tile of the aim line through it
  B127 gravity_pull (Tara) an enemy in my super range with another within the 4-tile pull, a mate within 3 tiles, or the gas within 2
  B128 mark_barrage (Pierce) an enemy in my super range with another within the 3-tile mark, or behind a wall / in a bush
  B129 blob_cluster (Squeak; replaces the table's barrel_zone) an enemy in my super range with another within 3 tiles,
                   or cornered (>= 5 of its 8 neighbour tiles blocked)
  B130 storm_lane   (Ziggy) an enemy 5 tiles .. my super range off with another within 3 tiles of that line
  B131 stick_zone   (Spike) an enemy in my super range walking at me (velocity toward me) or a diver within its dive + 1
  B132 hedge_trap   (Sprout) mode place on an enemy in my super range with >= 3 of its 8 neighbour tiles blocked
  B133 cannon_cover (Penny) an enemy 6-12 tiles off behind a wall -> mode place on the nearest tile 1-3 tiles off on my
                   side with a wall toward it, else my tile
  B134 plant_legs   (after regroup; R-T) >= 4 of my 8 neighbour tiles blocked (a choke), an enemy 3.33-8 tiles off ->
                   mode place on my tile (the legs ring holds the choke; split / rejoin state is not observed)
  B135 stu_hop      (before engage; Stu) an enemy of R < 1.5 in my range -> mode place 1.4-2.8 tiles off, within 60 deg of
                   square to it, a bush or a wall toward it first ("shot, hop, shot": one hit recharges it)
  B136 stage_up     (Surge) no enemy within 5 tiles -> mode place 0.6-1 x my super range off, away from enemies (each super
                   climbs his stage ladder)                            "no enemy within 5 tiles: super for the next stage W"
  Main-attack target rules (before engage; kind engage on the nearest qualifying enemy):
  B137 ring_band    (Trunk) a target engage would take -> mode band (2.67, 3.33): his spin's full-damage outer ring
  B138 pierce_line  (Tara, Starr Nova, Rosa) an enemy in my range with a second within 1 tile of the aim line through it
                   (in my range), one of them passing the engage test, ammo >= 2/3   "enemy 3 tiles E at 40 %: two in a line: piercing shot"
  B139 coin_splash  (Penny) as pierce_line, the second <= 5 tiles behind the first in a 20 deg cone (coins split behind)
  B140 split_hit    (Spike, from 3 tiles; Surge) as pierce_line, the front one of two enemies within 4 tiles of each other
  B141 shadow_steal (Sirius) ammo >= 2/3, the KNOWN enemy in my range of R < 1 with the most hit points (its shadow)
  B142-B145 wall_hug (Shade, walls only), sticky_cover (Squeak), lantern_lob (Willow, from 4 tiles), lead_strike (Ziggy,
                   from 4 tiles): an enemy of R < 1 in my range behind a wall or in a bush, >= 1 ammo bar (the attack
                   passes the cover)                                   "enemy 5 tiles E at 90 %: behind a wall: lobbing over"
  Guard no_dive_grouped: ambush, super_engage and dive_ranged skip a target above 90 % with another enemy within 4 tiles.
  snipe_band also takes an enemy within 6 tiles that fails the engage test but is below R 1.5 (>= 1 ammo bar): step
  back to the band while shooting.
  With roles, rule 4 (super) needs the finisher role (Poco's heal, Sandy's cloak, the lobbed summons are Attack supers;
  super_finish and peep_strike replace it for their brawlers), and an escape_dash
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

RULES = ("gas", "rotate", "super_escape", "super_bail", "door_escape", "ghost_escape", "hedge_block", "dash_escape",
         "cloak_escape", "cocoon_escape", "grapple_escape", "stealth_escape", "heal_panic", "torpedo_heal",
         "second_life", "spooky_shield", "push_peel", "fear_diver", "slow_cloud", "kit_ride", "turret_cover",
         "point_blank", "bee_peel", "mine_retreat", "tailspin", "overdrive", "swamp", "tax_dash", "shockwave",
         "mecha_drop", "steam_blast", "silence_grab", "lurk", "regen_wait", "low_hp", "lifesteal_trade", "avoid_brawl",
         "pounce", "ambush", "charge_lurk", "close_burst", "shield_engage", "charge_cover", "super_engage",
         "long_stun", "stalk_open", "ghost_flank", "nova_transform", "stu_burn", "hex_tank", "dive_ranged",
         "star_dive", "kit_latch", "seed_dive", "stealth_dive", "chorus_dive", "hypnotize", "knockup_peel",
         "heal_mate", "dash_heal", "reflect_wall", "jae_burst", "leap_finish", "realm_pick", "pit_trap", "roll_spend",
         "mount_up", "wall_leap", "stun_slam", "wall_slam", "push_out", "push_stun", "pull_pick", "egg_over_wall",
         "warp_trade", "door_flank", "cashback", "wall_crack", "quake_pull", "super_finish", "finish_jump",
         "torrent_band", "supply_drop", "head_hunt", "super_line", "gravity_pull", "mark_barrage", "blob_cluster",
         "storm_lane", "stick_zone", "hedge_trap", "cannon_cover", "super", "cocoon_pick", "mark_target", "spitball",
         "cross_slash", "peep_strike", "beam_line", "barrel_zone", "rain_cover", "wall_storm", "oil_zone", "rat_pack",
         "plant_booster", "dive_group", "syrup_zone", "storm_trap", "snake_flush", "slam_line", "pet_drop",
         "turret_lane", "ego_flank", "pierce_zone", "thrower_wall", "keep_away", "outclassed", "fight",
         "cloak_endgame", "endgame", "snack_stay", "regroup", "pierce_line", "cross_line", "hammer_cone", "speed_call",
         "plant_legs", "snipe_band", "wall_lob", "splash_pair", "blood_hunt", "charge_hover", "spray_band", "tip_band",
         "split_poke", "tether_band", "shoe_poke", "shot_charge", "shotgun_close", "snack_ring", "quake_close",
         "spin_chase", "chain_focus", "bounce_wall", "pet_focus", "ring_band", "coin_splash", "split_hit",
         "shadow_steal", "sticky_cover", "lantern_lob", "lead_strike", "wall_hug", "stu_hop", "stage_up",
         "cloak_engage", "engage", "hover_charge", "pin", "lay_post", "bush_scout", "check_bush", "farm",
         "idle_charge", "hide", "explore", "none")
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
# the attack_super round (notes/super_research/attack_super/<brawler>.md; [?] = a number only the research gives; the
# table numbers come from the profile / the observation: super range, adash, sdmg, asserted in roles._check)
LINE_W = 1.0              # tiles: an enemy this close to the line through another is "in a line" (pierce; pierce_line /
                          # super_line: tara.md, rico.md, sam.md) [?]
BOOST_SEE, BOOST_BACK = 10.0, (2.0, 4.0)   # plant_booster: an enemy within 10 tiles; the booster 2-4 tiles behind me [?] (8_bit.md)
POUNCE_X = 1.0            # pounce: an enemy from one dash (2.67) to 1 tile beyond it: the longer leap from cover [?] (alli.md)
STALK_D, STALK_HP = 6.0, 0.7   # stalk_open: the nearest enemy within 6 tiles above 70 % (the +25 % of its hp) [?] (alli.md)
HUNT_D, HUNT_HP = 8.0, 0.5     # blood_hunt: an enemy below 50 % within 8 tiles (her enrage) [?] (alli.md)
OIL_WALL = 3              # oil_zone: >= 3 of the enemy tile's 8 neighbours blocked (a wall / choke) [?] (amber.md)
SWAMP_D, HEALER_D = 3.0, 10.0  # swamp: an enemy within 3 tiles (the cloud r 2.33 + a step), a healer within 10 [?] (angelo.md)
RAT_D = 8.0               # rat_pack: the rats chase up to ~8 tiles (thrown 5) [?] (ash.md)
BEA_PEEL_D = 5.0          # bee_peel: a diver within 5 tiles [?] (bea.md)
MARK_HP = 0.5             # mark_target: never on a target below 50 % (it dies before the mark pays) [?] (belle.md)
DASH_HEAL = 0.5           # dash_heal: a mate below 50 % [?] (berry.md)
SPLASH_MATE, SPLASH_R = 0.7, 5.0 / 3   # splash_pair: a mate below 70 %, an enemy within the 1.67-tile splash [?] (berry.md)
SPIT_NEAR, SPIT_FAR = 4.0, 15.0   # spitball: 4-15 tiles (the table's 40 is clipped to 20 in the obs) [?] (bibi.md)
MINE_HP, MINE_D = 0.5, 5.0     # mine_retreat: below 50 %, a chaser within 5 tiles [?] (bo.md)
OD_ESC, OD_HP, OD_IN, OD_RUN = 0.35, 0.5, 6.0, (3.0, 6.0)   # overdrive: out below 35 %, in at >= 50 % on an enemy within
                          # 6 tiles that passes the engage test; the escape tile 3-6 tiles off [?] (bolt.md)
STAR_HP, STAR_MIN, STAR_LOW, STAR_PAIR = 0.5, 4.0, 0.5, 2.0   # star_dive: me above 50 %, 4 tiles .. the jump, a target below
                          # 50 % or with another enemy within 2 tiles, never one with 2 more within 4 [?] (bonnie.md)
REFLECT = (4.0, 9.0)      # reflect_wall: a straight-shooting enemy 4-9 tiles off with me in its range [?] (buster.md)
STUN_MIN, STUN_HP = 6.0, 0.7   # long_stun: a target 6 tiles .. the grapple, below 70 % (a long pull = a long stun) [?] (buzz.md)
GRAPPLE_HP, GRAPPLE_MIN = 0.35, 5.0   # grapple_escape: below 35 %, a wall 5 tiles .. the grapple away [?] (buzz.md)
HOVER = (4.0, 6.0)        # hover_charge: 4-6 tiles from the nearest enemy (the super charges near enemies) [?] (buzz.md)
SPIN_ESC, SPIN_FLEE, SPIN_RUN, SPIN_HP, SPIN_D = 0.3, 5.0, (3.0, 6.0), 0.4, 3.0   # tailspin: away below 30 % from an enemy within
                          # 5 tiles (3-6 tiles off), in above 40 % on one within 3 tiles [?] (carl.md)
COCOON_ESC, COCOON_D, COCOON_HP, COCOON_MATE = 0.4, 4.0, 0.5, 0.5   # cocoon_escape below 40 % at one within 4 tiles; cocoon_pick
                          # a target above 50 %, or one within 3 tiles of a mate below 50 % [?] (charlie.md)
POST_CLEAR, POST_TILES = 6.0, (3.0, 6.0)   # lay_post: no enemy within 6 tiles; a post 3-6 tiles off next to cover [?] (chuck.md)
TORRENT = 0.75            # torrent_band: full damage from 75 % of the super range (CrabUltiProjectile DamageChangeEndPromille 750)
TORRENT_NEAR = 0.4        # rule 4 not within 0.4 x the super range (half damage there) [?] (clancy.md)
TAX_HP = 0.4              # tax_dash: below 40 % the dash hits and comes back [?] (colette.md)
# the attack_super round's brawler rules (notes/super_research/attack_super/<file>.md); [?] = a number only the research
# gives (no table column has it); the tables' numbers come from the observation (range, super range) or roles.weapon
BAIL_NEAR = 4.0           # super_bail / door_escape: at low hp an enemy this close (crow / darryl / el_primo / gigi / gray) [?]
SHOOTER = 5.0             # tiles: an enemy of this range or more shoots (warp_trade, shot_charge: finx.md, gigi.md) [?]
REALM_ALONE = 4.0         # realm_pick: no other enemy this close to me (cordelius.md) [?]
LEAP_FIN = 0.35           # leap_finish: Crow leaps onto a target below 35 % (crow.md) [?]
PIT_HP, PIT_R = 0.5, 5.0  # pit_trap: a target below 50 %, or another enemy within the pit's 5-tile radius (damian.md) [?]
ROLL_HP, ROLL_MIN = 0.5, 3.0   # roll_spend: Darryl above 50 %, the target 3 tiles .. the roll's range (darryl.md) [?]
LIFE_HP, LIFE_NEAR = 0.4, 5.0  # second_life: me / a mate below 40 % with an enemy within 5 tiles (doug.md) [?]
SNACK_HP, SNACK_CLEAR = 0.8, 3.0   # snack_stay: a mate below 80 %, no enemy within 3 tiles of me (doug.md) [?]
MOUNT_D = 5.5             # mount_up: an enemy within 5.5 tiles (draco.md) [?]
WALL_HP = 0.5             # wall_leap: El Primo above 50 % (el_primo.md) [?]
CLOUD_D, CLOUD_DIVER = 4.0, 5.0   # slow_cloud: an enemy within 4 tiles, or a diver within 5 (emz.md) [?]
TRADE_LO, TRADE_HI = 5.0, 9.0     # warp_trade: a shooter 5-9 tiles off (finx.md) [?]
CONE = 32.5               # degrees: hammer_cone / stun_slam take a second enemy within half the 65-degree cone (frank.md) [?]
SWING_CLOSE = 2.0         # hammer_cone: no 1.3 s windup with a diver this close (frank.md) [?]
SLAM_ONE, SLAM_MATE = 5.0, 6.0   # stun_slam: one enemy within 5 tiles with a mate within 6 tiles of it (frank.md) [?]
GALE_PEEL_D, GALE_PEEL_HP = 3.0, 0.5   # push_peel: an enemy within 3 tiles, me below 50 % (gale.md) [?]
PUSH_BEHIND, PUSH_MIN = 2.0, 2.0   # push_out / push_stun: gas, water, the edge or a wall within 2 tiles behind it; push_stun
                          # from 2 tiles (gale.md) [?]
PULL_MIN, PULL_HP, PULL_MATE = 3.0, 0.6, 3.0   # pull_pick: 3 tiles .. the super range, below 60 % or squishy, a mate
                          # within 3 tiles of me (or my ammo >= 2/3) to follow up (gene.md) [?]
FEAR_MATE = 3.0           # fear_diver: a diver this close to a mate (glowy.md: "or to save a mate") [?]
FLANK_HP, FLANK_LO, FLANK_HI, FLANK_AT = 0.5, 6.0, 12.0, (3.0, 5.0)   # door_flank: a target below 50 % behind a wall
                          # 6-12 tiles off -> the door 3-5 tiles from it (gray.md) [?]
CASH_LO = 7.0             # cashback: 7 tiles .. the super range (the notes' damage doubles toward max range: DamagePercentStart
                          # 50 -> End 100, griff.md) [?: the 7]
REGEN_HP, REGEN_CLEAR = 0.4, 6.0   # regen_wait: below 40 % with no enemy within 6 tiles (griff.md) [?]
CROSS_W, CROSS_ARM = 0.75, 3.0     # cross_line: a second enemy on the target's row / column (0.75 tile) within 3 tiles (grom.md) [?]
SHIELD_MATE, SHIELD_D, SHIELD_SELF, SHIELD_NEAR = 0.6, 6.0, 0.5, 4.0   # spooky_shield: a mate below 60 % with an enemy
                          # within 6 tiles of it; me below 50 % with an enemy within 4 (gus.md) [?]
TORP_D, TORP_HP = 3.0, 0.5   # torpedo_heal: an enemy within 3 tiles and me below 50 % (or 2+ enemies that close) (hank.md) [?]
QUAKE_LO, QUAKE_HI = 2.0, 5.0   # quake_pull: an enemy 2-5 tiles off (the pull's reach, jacky.md) [?]
JAE_R, JAE_MATE, JAE_SELF = 4.17, 0.6, 0.5   # jae_burst: a mate within 4.17 tiles below 60 %, or me below 50 % (jae_yong.md) [?]
SCOUT_HP, SCOUT_D = 0.6, 6.0   # bush_scout: above 60 %, a bush within 6 tiles (janet.md) [?]
PIERCE_W = 1.0            # pierce_line: a second enemy within 1 tile of the aim line (janet.md; draco.md: 15 deg at 4 tiles) [?]
# brawler rules of the research round in notes/super_research/attack_super/ (B86-B113; [?] = a number only the research
# gives, not the game tables: a planner threshold, never a game number)
TURRET_FAR, TURRET_LOW = 12.0, 0.3   # turret_lane: an enemy up to 12 tiles off; recast on my summon below 30 % (jessie.md) [?]
CHAIN_D = 20 / 3          # chain_focus: Jessie's orb bounces to an enemy within 6.67 tiles (skills ChainTravelDistance 20)
PET_FOE = 2.0             # pet_focus: an enemy this close to my summon is fighting it (nita.md) [?]
PET_ME = 6.0              # pet_focus: ... and within 6 tiles of me (nita.md, Nita's range 6) [?]
EGO_SIDE = (3.0, 5.0)     # ego_flank: the Ego lands 3-5 tiles off the line to the enemy, 6-9 tiles off (lola.md) [?]
EGO_FAR = (6.0, 9.0)
FLUSH_D = 2.0             # snake_flush: two enemies within 2 tiles of each other (najia.md) [?]
TRADE_HP, TRADE_D = 0.4, 3.0   # lifesteal_trade: my hp above 40 %, an enemy within 3 tiles with fewer hit points (kenji.md) [?]
CROSS_LO = 4.0            # cross_slash: the X lands 4 tiles .. the super range off (kenji.md) [?]
KIT_KILL = 2500.0         # kit_latch: an enemy below 2500 hp at power 1 (x POWER), the latch + its damage over time (kit.md) [?]
KIT_ALONE = 5.0           # kit_latch: no other enemy within 5 tiles of the target (kit.md) [?]
RIDE_MATE, RIDE_SELF = 0.6, 0.4   # kit_ride: a mate below 60 %, or me below 40 % with a threat (kit.md) [?]
CHARGE_FREE = 5.0         # idle_charge: no enemy within 5 tiles (kit.md) [?]
STEALTH_SEE = 4.0         # tiles: enemies see Leon invisible this close (obs v5.9, env.c invis_update; leon.md)
STEALTH_FAR = 6.0         # stealth_escape: the nearest enemy 4-6 tiles off (leon.md) [?]
STEALTH_HP = 0.6          # stealth_dive: a target below 60 % (or a squishy class) 5-12 tiles off (leon.md) [?]
STEALTH_LO = 5.0
LEON_PB = 2.0             # close_burst: Leon's blades do full damage within ~2 tiles (skills DamagePercent: 100 -> 35 %; leon.md)
LILY_LURK = (4.0, 6.0)    # charge_lurk: an enemy 4-6 tiles off charges Lily's super (superfix_status.c, 6 tiles; lily.md) [?]
SEED_HP = 0.6             # seed_dive: an isolated target (no other enemy within KIT_ALONE) with my hp >= 60 % (lily.md) [?]
SQUISHY = ("marksman", "artillery", "support", "controller")   # = roles.SQUISHY (obs class columns)
SYRUP_R, SYRUP_DIVE = 11 / 3, 5.0   # syrup_zone: Lou's pool r 3.67 tiles; a melee enemy within 5 tiles (lou.md) [?]
SLAM_LO = 5.0             # slam_line: Lumi's slam line ends 5 .. 7.33 tiles ahead (lumi.md) [?]
STORM_HP, STORM_R = 0.5, 1.2   # storm_trap: Kaze follows into her storm: my hp >= 50 %, the target R < 1.2 (kaze.md) [?]
PEEL_HP = 0.6             # shockwave: below this Maisie's super is a peel (maisie.md) [?]
MECHA_D = 3.0             # mecha_drop: the Mecha lands on Meg, its blast reaches ~3.33 tiles (meg.md) [?]
BEAM_W = 1.0              # beam_line: a second enemy within 1 tile of the beam (mandy.md) [?]
SPEED_MATE, SPEED_FAR, SPEED_TEAM = 4.0, 8.0, 0.4   # speed_call: 2 mates within 4 tiles; a target within 8; team hp < 40 % (max.md) [?]
CHORUS_D, CHORUS_HP = 5.0, 0.4   # chorus_dive: an enemy within 5 tiles, my hp >= 40 % (melodie.md) [?]
KNOCK_MATE = 3.0          # knockup_peel: a diver within 3 tiles of a mate or of me (mina.md: "dashing at a teammate") [?]
PEEP_SAFE = 6.0           # peep_strike: no enemy within 6 tiles of Nani while she steers (nani.md) [?]
HYPNO_HP, HYPNO_MATE, HYPNO_CROWD = 0.4, 0.4, 6.0   # hypnotize: my hp > 40 %; peel a mate below 40 %; < 2 others within
                          # 6 tiles of the target (the 1.5 s he cannot shoot after landing; ollie.md) [?]
# batch pl4 brawler rules (#113 part 2; notes/super_research/attack_super/<brawler>.md). Table numbers: skills.csv
# CastingRange / area_effects Radius / 300 (roles._check asserts them); [?] = a research number with no table row
SIL_DIVE, SIL_MATE = 4.0, 6.0   # silence_grab: a tank / assassin within 4 tiles of me; a mate within 6 tiles of the target [?] (otis.md)
TURRET_HP = 0.7           # turret_cover: me or a mate within 4 tiles below 70 % (pam.md: "after the first trade") [?]
STEAM_R = 10 / 3          # steam_blast: CookerUltiExplosion Radius 1000; fire on 2+, a target < PB_HP, one behind a wall, or a
STEAM_PEEL = 2.0          # tank / assassin within 2 tiles of me at hp < 50 % (pearl.md: knockback peel) [?]
COIN_BEHIND, COIN_COS = 5.0, np.cos(np.radians(10.0))   # coin_splash: the far enemy <= 5 tiles behind, in a 20 deg cone [?] (penny.md)
CANNON_MIN = 6.0          # cannon_cover: an enemy 6-12 tiles off behind a wall (penny.md: 6-13; the view ends at 12) [?]
MARK_R = 3.0              # mark_barrage: BulletstormUltiMarkArea Radius 900
LEGS_R, LEGS_MAX = 10 / 3, 8.0   # plant_legs: an enemy 3.33-8 tiles off while I stand in a choke (r_t.md: legs ring 3.33) [?]
CHOKE_N = 4               # plant_legs: >= 4 of my 8 neighbour tiles blocked (a lane between walls) [?]
ROSA_SHIELD_D, SHIELD_TWO = 4.0, 6.0   # shield_engage: the nearest enemy within 4 tiles; or 2+ within 6 (rosa.md) [?]
DROP_SAFE = 4.0           # supply_drop: no enemy within 4 tiles of the drop point ("not in contact", ruffs.md) [?]
GHOST_HP, GHOST_LO, GHOST_HI = 0.4, 3.0, 6.0   # ghost_escape: below 40 %, through a wall to a tile 3-6 tiles off (shade.md) [?]
SHADE_FLANK_LO, SHADE_FLANK_HI = 4.0, 10.0   # ghost_flank: a target 4-10 tiles off behind a wall (shade.md) [?]
SPLIT_R = 4.0             # split_hit: another enemy within 4 tiles of the target (spike.md: needles 4.33; surge.md: 4) [?]
SPIKE_LO = 3.0            # split_hit (Spike): the target 3+ tiles off (the needles burst on it) [?]
HEDGE_D, HEDGE_HP, HEDGE_N = 3.0, 0.5, 3   # hedge_block: a chaser within 3 tiles at my hp < 50 %; hedge_trap: >= 3 of the
                          # target's 8 neighbour tiles blocked (next to a wall) [?] (sprout.md)
BLOB_R, BLOB_N = 3.0, 5   # blob_cluster: two enemies within 3 tiles; or one with >= 5 of 8 neighbours blocked (a corner) [?]
NOVA_HP, NOVA_HIT = 0.4, 1100.0   # nova_transform: my hp > 40 %, or a target 2 sword hits kill (MagicalGirlWeaponTransformed
                          # Damage 1100 x POWER each; starr_nova.md)
STU_FLEE = 2.0            # stu_burn: a fleeing enemy within 2 dashes (rush along its line) [?]
STAGE_SAFE = 5.0          # stage_up: no enemy within 5 tiles (surge.md) [?]
PULL_R, TARA_PULL_MATE, PULL_GAS = 4.0, 3.0, 2.0   # gravity_pull: BlackHoleUltiSuck Radius 1200 (4 tiles); a mate within 3 tiles of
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
_E = {k: 1 + O.ENT.index(k) for k in ("enemy", "teammate", "teammate_summon", "power_box", "power_cube")}   # class one-hot columns
_D8 = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy]
_BREAK = np.isin(np.arange(len(O.SEG) + 1), [_S(c) for c in ("destructible_wall", "fragile_wall", "destructible")])   # wall_storm
_WALLS = _BREAK | (np.arange(len(O.SEG) + 1) == _S("indestructible"))   # grapple_escape: a wall tile to pull to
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
        self.pets = sel("teammate_summon", okb)          # my team's summons (turret, bear, ...): mine in solo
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
        t = self._landing(v, ex, ey)
        if t is None: return None
        why = "hp %d %%, %s" % (round(100 * v.hp), self._who(v, k)) + (", 2+ enemies close" if swarm else "")
        return pick("super_escape", "super", *t, slot=k, mode="escape", threat=(float(ex), float(ey)),
                    reason="%s: jumping %s %s (super)" % (why, tiles(np.hypot(*t)), dir8(*t)))

    def _landing(self, v, ex, ey):
        """a super escape's landing tile away from the threat at (ex, ey): 0.6-1 x my super range on its far side,
        walkable, >= 3 tiles from the poison, the farthest from every enemy (a bush + 1); None without one"""
        de = np.min([np.hypot(v.ox - v.xy[j, 0], v.oy - v.xy[j, 1]) for j in v.foes], 0)   # tile -> nearest enemy
        ok = v.walk & (v.td >= 0.6 * v.srng) & (v.td <= v.srng) & (v.ox * ex + v.oy * ey < 0)   # the far side of the threat
        if v.poison.any(): ok &= v.dist_to(v.poison) >= 3.0
        return v.tile_pick(ok, -(de + 1.0 * v.bush))      # the jump passes walls: no steps, the landing tile must be walkable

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

    # ---------------------------------------------------------------- the attack_super round's brawler rules (module doc B15-B42)
    def _closing(self, v, k):
        """enemy row k walks toward me (its velocity against its offset); _leaving: away from me (velocity 0: neither)"""
        return float(v.e[k, O.VEL] * v.xy[k, 0] + v.e[k, O.VEL + 1] * v.xy[k, 1]) < 0.0

    def _leaving(self, v, k):
        return float(v.e[k, O.VEL] * v.xy[k, 0] + v.e[k, O.VEL + 1] * v.xy[k, 1]) > 0.0

    def _near_line(self, v, k, j):
        """enemy row j (not k) within LINE_W tiles of the straight line from me through row k, ahead of me"""
        ux, uy = v.xy[k] / max(v.d[k], 1e-6); t = v.xy[j, 0] * ux + v.xy[j, 1] * uy
        return bool(j != k and t > 0 and abs(v.xy[j, 0] * uy - v.xy[j, 1] * ux) <= LINE_W)

    def _line_has(self, v, ex, ey, lut):
        """the straight line from me to (ex, ey) crosses a tile whose class lut marks (_BREAK: a breakable wall)"""
        for f in np.linspace(0.1, 0.9, 9):
            i = int(np.clip(np.floor(_C + v.sub[0] + f * ex), 0, O.G - 1)); j = int(np.clip(np.floor(_C + v.sub[1] + f * ey), 0, O.G - 1))
            if lut[v.g[j, i]]: return True
        return False

    def _cell_k(self, v, k):
        """row k's grid cell (column, row), or None off the grid"""
        ci, cj = int(np.floor(_C + v.sub[0] + v.xy[k, 0])), int(np.floor(_C + v.sub[1] + v.xy[k, 1]))
        return (ci, cj) if 0 <= ci < O.G and 0 <= cj < O.G else None

    def _away_tile(self, v, ex, ey, lo, hi, reach=True):
        """a walkable tile lo-hi tiles from me on the far side of (ex, ey), the farthest from every enemy (reach: by steps)"""
        de = np.min([np.hypot(v.ox - v.xy[j, 0], v.oy - v.xy[j, 1]) for j in v.foes], 0)
        ok = v.walk & (v.td >= lo) & (v.td <= hi) & (v.ox * ex + v.oy * ey < 0)
        if reach: ok &= np.isfinite(v.steps)
        if v.poison.any(): ok &= v.dist_to(v.poison) >= 2.0
        return v.tile_pick(ok, -de)

    def _plant_booster(self, v):
        if not (self._has(v, "plant_booster") and v.sup and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= BOOST_SEE]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        t = self._away_tile(v, ex, ey, BOOST_BACK[0], min(BOOST_BACK[1], v.srng), reach=False)   # lobbed: over walls
        if t is None: return None
        return pick("plant_booster", "super", *t, mode="place", reason="%s: booster %s %s behind me (super)" % (
            self._who(v, k), tiles(np.hypot(*t)), dir8(*t)))

    def _pounce(self, v):
        if not (self._has(v, "pounce") and v.ammo >= 1.0 / 3 - 1e-3 and len(v.foes)): return None
        if not (v.inbush or v.g[_C, _C] == _S("water")): return None
        dash = float(v.prof.get("adash") or 0.0)
        ks = [k for k in v.foes if dash < v.d[k] <= dash + POUNCE_X and v.R[k] < OUT_R]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("pounce", "engage", *v.xy[k], slot=k, reason="%s: pouncing from cover (attack)" % self._who(v, k))

    def _stalk_open(self, v):
        if not (self._has(v, "stalk_open") and v.sup and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= STALK_D and v.ehp[k] > STALK_HP and v.R[k] < OUT_R]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("stalk_open", "super", *self._mytile(v), mode="place", reason="%s at %d %%: stealth, a big first hit (super)" % (
            self._who(v, k), round(100 * v.ehp[k])))

    def _blood_hunt(self, v):
        if not (self._has(v, "blood_hunt") and len(v.foes)): return None
        ks = [k for k in v.foes if v.ehp[k] < HUNT_HP and v.d[k] <= HUNT_D and v.R[k] < OUT_R]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("blood_hunt", "engage", *v.xy[k], slot=k, reason="%s at %d %%: blood hunt, chasing" % (self._who(v, k), round(100 * v.ehp[k])))

    def _oil_zone(self, v):
        if not (self._has(v, "oil_zone") and v.sup and v.srng > 0 and len(v.foes)): return None
        blk = ~_PASS[v.g]
        def why(k):
            c = self._cell_k(v, k)
            if c is None: return None
            ci, cj = c
            if v.bush[cj, ci]: return "in a bush"
            if 1 <= ci < O.G - 1 and 1 <= cj < O.G - 1 and blk[cj - 1:cj + 2, ci - 1:ci + 2].sum() - blk[cj, ci] >= OIL_WALL: return "against a wall"
            return None
        ks = [(k, why(k)) for k in v.foes if v.d[k] <= v.srng]; ks = [(k, w) for k, w in ks if w]
        if not ks: return None
        k, w = min(ks, key=lambda kw: v.d[kw[0]])
        return pick("oil_zone", "super", *v.xy[k], mode="place", reason="%s %s: oil on it, then light it (super)" % (self._who(v, k), w))

    def _healer(self, v, k):
        """a known enemy whose profile heals (roles heal_team: Poco, Pam, Byron, Berry, ...)"""
        import roles as RO
        return bool(v.known[k]) and "heal_team" in RO.profile(_name(v.e[k]))["roles"]

    def _swamp(self, v):
        if not (self._has(v, "swamp") and v.sup and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= SWAMP_D]
        if ks:
            k = min(ks, key=lambda j: v.d[j])
            return pick("swamp", "super", *self._mytile(v), mode="place", reason="%s: poison swamp at my feet (super)" % self._who(v, k))
        ks = [k for k in v.foes if v.d[k] <= HEALER_D and v.R[k] < OUT_R and self._healer(v, k)]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("swamp", "super", *self._mytile(v), mode="place", reason="healer %s: poison swamp, my arrows cut its heals (super)" % self._who(v, k))

    def _rat_pack(self, v):
        if not (self._has(v, "rat_pack") and v.sup and v.satk and len(v.foes)): return None
        ks = [k for k in v.foes if v.rng < v.d[k] <= RAT_D and (v.wall[k] or self._leaving(v, k))]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("rat_pack", "super", *v.xy[k], slot=k, reason="%s %s: rats find it (super)" % (
            self._who(v, k), "behind a wall" if v.wall[k] else "kiting me"))

    def _wall_lob(self, v):
        if not (self._has(v, "wall_lob") and v.ammo >= AMMO_MIN and len(v.foes)): return None
        ks = [k for k in v.foes if v.wall[k] and v.d[k] <= v.rng and v.R[k] < OUT_R and not (v.known[k] and v.thrown[k])]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("wall_lob", "engage", *v.xy[k], slot=k, reason="%s at %d %% behind a wall: lobbing over it" % (self._who(v, k), round(100 * v.ehp[k])))

    def _bee_peel(self, v):
        if not (self._has(v, "bee_peel") and v.sup and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if v.diver(k) and v.d[k] <= BEA_PEEL_D]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("bee_peel", "super", *v.xy[k], slot=k, reason="%s diving: bees to slow it (super)" % self._who(v, k))

    def _mark_target(self, v):
        if not (self._has(v, "mark_target") and v.sup and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= v.srng and v.ehp[k] > MARK_HP]
        if not ks: return None
        k = max(ks, key=lambda j: (v.hit_points(j), -v.d[j]))   # the most hit points: the mark's +35 % pays the most
        return pick("mark_target", "super", *v.xy[k], slot=k, reason="%s at %d %%: mark it (super)" % (self._who(v, k), round(100 * v.ehp[k])))

    def _dash_heal(self, v):
        if not (self._has(v, "dash_heal") and v.sup and v.srng > 0 and v.team > 1 and len(v.mates)): return None
        ms = [m for m in v.mates if v.d[m] <= v.srng and v.ehp[m] < DASH_HEAL and not v.wall[m]]
        if not ms: return None
        m = min(ms, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("dash_heal", "super", *v.xy[m], slot=m, mode="heal", reason="mate %s %s at %d %%: dashing through to heal (super)" % (
            tiles(v.d[m]), dir8(*v.xy[m]), round(100 * v.ehp[m])))

    def _splash_pair(self, v):
        if not (self._has(v, "splash_pair") and v.ammo >= 1.0 / 3 - 1e-3 and v.team > 1 and len(v.mates) and len(v.foes)): return None
        pr = [(k, m) for m in v.mates if v.ehp[m] < SPLASH_MATE and v.d[m] <= v.rng for k in v.foes
              if v.d[k] <= v.rng and np.hypot(*(v.xy[k] - v.xy[m])) <= SPLASH_R]
        if not pr: return None
        k, m = min(pr, key=lambda km: (v.ehp[km[1]], v.d[km[0]]))
        return pick("splash_pair", "engage", *v.xy[k], slot=k, reason="%s next to my mate at %d %%: one lob heals and hurts" % (
            self._who(v, k), round(100 * v.ehp[m])))

    def _spitball(self, v):
        if not (self._has(v, "spitball") and v.sup and v.satk and v.srng > 0 and len(v.foes)): return None
        def why(k):
            if v.wall[k]: return "behind a wall: the bubble bounces"
            if any(self._near_line(v, k, j) for j in v.foes): return "two in a line: the bubble pierces"
            return None
        ks = [(k, why(k)) for k in v.foes if SPIT_NEAR <= v.d[k] <= min(v.srng, SPIT_FAR)]; ks = [(k, w) for k, w in ks if w]
        if not ks: return None
        k, w = min(ks, key=lambda kw: v.d[kw[0]])
        return pick("spitball", "super", *v.xy[k], slot=k, reason="%s, %s (super)" % (self._who(v, k), w))

    def _mine_retreat(self, v):
        if not (self._has(v, "mine_retreat") and v.sup and v.srng > 0 and v.hp < MINE_HP and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= MINE_D and self._closing(v, k)]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        return pick("mine_retreat", "super", 0.5 * ex, 0.5 * ey, mode="place", reason="hp %d %%, %s chasing: mines between us (super)" % (
            round(100 * v.hp), self._who(v, k)))

    def _overdrive(self, v):
        if not (self._has(v, "overdrive") and v.sup and len(v.foes)): return None
        if v.hp < OD_ESC:
            th = [k for k in v.foes if v.d[k] <= v.reach[k] + 2.0]
            if th:
                k = min(th, key=lambda j: v.d[j]); ex, ey = v.xy[k]; t = self._away_tile(v, ex, ey, *OD_RUN)
                if t is not None:
                    return pick("overdrive", "super", *t, slot=k, mode="escape", threat=(float(ex), float(ey)),
                                reason="hp %d %%, %s: overdrive out %s (super)" % (round(100 * v.hp), self._who(v, k), dir8(*t)))
            return None
        agg = v.w["aggressive"] >= 1.2; ks = [k for k in v.foes if v.d[k] <= OD_IN and v.engage_ok(k, agg)]
        if v.hp < OD_HP or not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("overdrive", "super", *self._mytile(v), mode="place", reason="%s at %d %%: overdrive in (super)" % (
            self._who(v, k), round(100 * v.ehp[k])))

    def _star_dive(self, v):
        if not (self._has(v, "star_dive") and v.sup and v.srng > 0 and v.hp > STAR_HP and len(v.foes)): return None
        near = lambda k, r: sum(np.hypot(*(v.xy[j] - v.xy[k])) <= r for j in v.foes if j != k)
        ks = [k for k in v.foes if STAR_MIN <= v.d[k] <= v.srng and (v.ehp[k] < STAR_LOW or near(k, STAR_PAIR) >= 1)
              and near(k, 4.0) < 2 and not self._grouped(v, k)]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("star_dive", "super", *v.xy[k], slot=k, reason="%s at %d %%%s: jumping on it (super)" % (
            self._who(v, k), round(100 * v.ehp[k]), ", with a mate next to it" if near(k, STAR_PAIR) else ""))

    def _rain_cover(self, v):
        if not (self._has(v, "rain_cover") and v.sup and v.satk and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= v.srng and v.wall[k]]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("rain_cover", "super", *v.xy[k], slot=k, reason="%s at %d %% behind cover: rocket rain (super)" % (self._who(v, k), round(100 * v.ehp[k])))

    def _reflect_wall(self, v):
        if not (self._has(v, "reflect_wall") and v.sup and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if v.known[k] and not v.thrown[k] and not v.wall[k] and v.erng[k] >= REFLECT[0]
              and REFLECT[0] <= v.d[k] <= min(REFLECT[1], v.erng[k])]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j]); u = v.srng / v.d[k]
        return pick("reflect_wall", "super", v.xy[k, 0] * u, v.xy[k, 1] * u, mode="place", reason="%s, in its range: wall toward it (super)" % self._who(v, k))

    def _long_stun(self, v):
        if not (self._has(v, "long_stun") and v.sup and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if STUN_MIN <= v.d[k] <= v.srng and not v.wall[k] and v.ehp[k] < STUN_HP and not self._grouped(v, k)]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("long_stun", "super", *v.xy[k], mode="place", reason="%s at %d %%: long grapple, long stun (super)" % (
            self._who(v, k), round(100 * v.ehp[k])))

    def _grapple_escape(self, v):
        if not (self._has(v, "grapple_escape") and v.sup and v.srng > 0 and v.hp < GRAPPLE_HP and len(v.foes)): return None
        th = [k for k in v.foes if v.d[k] <= 1.2 * v.reach[k]]
        if not th: return None
        k = min(th, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        de = np.min([np.hypot(v.ox - v.xy[j, 0], v.oy - v.xy[j, 1]) for j in v.foes], 0)
        t = v.tile_pick(_WALLS[v.g] & (v.td >= GRAPPLE_MIN) & (v.td <= v.srng) & (v.ox * ex + v.oy * ey < 0), -de)
        if t is None: return None
        return pick("grapple_escape", "super", *t, slot=k, mode="escape", threat=(float(ex), float(ey)),
                    reason="hp %d %%, %s: grappling to the wall %s %s (super)" % (round(100 * v.hp), self._who(v, k), tiles(np.hypot(*t)), dir8(*t)))

    def _hover_charge(self, v):
        if not (self._has(v, "hover_charge") and not v.sup and len(v.foes)): return None
        k = min(v.foes, key=lambda j: v.d[j]); ex, ey = v.xy[k]; lo, hi = HOVER
        if not (lo - 1.0 <= v.d[k] <= hi + 1.0 and v.R[k] < 1.0): return None
        dk = np.hypot(v.ox - ex, v.oy - ey)
        t = v.reach_pick(v.walk & (dk >= lo) & (dk <= hi))
        if t is None: return None
        return pick("hover_charge", "hold", *t, reason="%s: hovering %s off it to charge the super" % (self._who(v, k), tiles(0.5 * (lo + hi))))

    def _tailspin(self, v):
        if not (self._has(v, "tailspin") and v.sup and len(v.foes)): return None
        k = min(v.foes, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        if v.hp < SPIN_ESC and v.d[k] <= SPIN_FLEE:
            t = self._away_tile(v, ex, ey, *SPIN_RUN)
            if t is None: return None
            return pick("tailspin", "super", *t, slot=k, mode="escape", threat=(float(ex), float(ey)),
                        reason="hp %d %%, %s: spinning away %s (super)" % (round(100 * v.hp), self._who(v, k), dir8(*t)))
        if v.hp > SPIN_HP and v.d[k] <= SPIN_D:
            return pick("tailspin", "super", ex, ey, slot=k, reason="%s at %d %%: spinning into it (super)" % (self._who(v, k), round(100 * v.ehp[k])))
        return None

    def _cocoon_escape(self, v):
        if not (self._has(v, "cocoon_escape") and v.sup and v.srng > 0 and v.hp < COCOON_ESC and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= COCOON_D and not v.wall[k]]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("cocoon_escape", "super", *v.xy[k], mode="place", reason="hp %d %%, %s: cocoon it and run (super)" % (round(100 * v.hp), self._who(v, k)))

    def _cocoon_pick(self, v):
        if not (self._has(v, "cocoon_pick") and v.sup and v.srng > 0 and len(v.foes)): return None
        hurt = [m for m in v.mates if v.ehp[m] < COCOON_MATE]
        diver = lambda k: any(np.hypot(*(v.xy[k] - v.xy[m])) <= COCOON_D - 1.0 for m in hurt)   # on a hurt mate (3 tiles)
        ks = [k for k in v.foes if v.d[k] <= v.srng and not v.wall[k] and (v.ehp[k] > COCOON_HP or diver(k))]
        if not ks: return None
        k = min(ks, key=lambda j: (not diver(j), -v.hit_points(j), v.d[j]))
        return pick("cocoon_pick", "super", *v.xy[k], mode="place", reason="%s at %d %%%s: cocoon it (super)" % (
            self._who(v, k), round(100 * v.ehp[k]), ", on my hurt mate" if diver(k) else ""))

    def _lay_post(self, v):
        if not (self._has(v, "lay_post") and v.sup and v.srng > 0): return None
        if any(v.d[k] <= POST_CLEAR for k in v.foes): return None
        m = ~_PASS[v.g] | v.bush; p = np.zeros((O.G + 2, O.G + 2), bool); p[1:-1, 1:-1] = m
        cover = np.zeros(v.g.shape, bool)
        for dx, dy in _D8: cover |= p[1 + dy:O.G + 1 + dy, 1 + dx:O.G + 1 + dx]
        ok = v.walk & (v.td >= POST_TILES[0]) & (v.td <= min(POST_TILES[1], v.srng)) & cover
        key = (-np.min([np.hypot(v.ox - v.xy[j, 0], v.oy - v.xy[j, 1]) for j in v.foes], 0)) if len(v.foes) else v.td
        t = v.tile_pick(ok, key)
        if t is None: return None
        return pick("lay_post", "super", *t, mode="place", reason="no enemy close: post %s %s by cover (super)" % (tiles(np.hypot(*t)), dir8(*t)))

    def _torrent_band(self, v):
        if not (self._has(v, "torrent_band") and v.sup and v.satk and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if TORRENT * v.srng <= v.d[k] <= v.srng]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("torrent_band", "super", *v.xy[k], slot=k, reason="%s at %d %%: in the full-damage band (super)" % (self._who(v, k), round(100 * v.ehp[k])))

    def _tax_dash(self, v):
        if not (self._has(v, "tax_dash") and v.sup and v.srng > 0 and len(v.foes)): return None
        dmg = POWER * float(v.prof.get("sdmg") or 0.0) * (1.0 + CUBE_DMG * v.cubes)   # skills.csv Damage (the sim's dash)
        lane = [k for k in v.foes if v.d[k] <= v.srng and not v.wall[k]]
        ks = [k for k in lane if v.hit_points(k) <= dmg]
        if ks:
            k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
            return pick("tax_dash", "super", *v.xy[k], slot=k, reason="%s at %d %%: dash out and back (finish)" % (self._who(v, k), round(100 * v.ehp[k])))
        if v.hp >= TAX_HP or not lane: return None
        k = min(lane, key=lambda j: v.d[j])
        return pick("tax_dash", "super", *v.xy[k], slot=k, reason="hp %d %%, %s: hit and dash back (super)" % (round(100 * v.hp), self._who(v, k)))

    def _wall_storm(self, v):
        if not (self._has(v, "wall_storm") and v.sup and v.satk and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= v.srng]
        cov = [k for k in ks if v.wall[k] and self._line_has(v, v.xy[k, 0], v.xy[k, 1], _BREAK)]
        if cov:
            k = min(cov, key=lambda j: v.d[j])
            return pick("wall_storm", "super", *v.xy[k], slot=k, reason="%s behind a breakable wall: bullet storm through it (super)" % self._who(v, k))
        ln = [k for k in ks if not v.wall[k] and any(self._near_line(v, k, j) and v.d[j] <= v.srng for j in v.foes)]
        if not ln: return None
        k = min(ln, key=lambda j: v.d[j])
        return pick("wall_storm", "super", *v.xy[k], slot=k, reason="%s, two in a line: bullet storm pierces (super)" % self._who(v, k))
    # ---------------------------------------------------------------- attack_super round (module doc B43-B85)
    def _foe_cls(self, v, k):
        """enemy row k's class (O.CLASSES name), None when unknown"""
        return O.CLASSES[v.ecls[k]] if v.ecls[k] >= 0 else None

    def _cell(self, v, x, y):
        """(row, col) grid cell of the offset (x, y), None off the grid"""
        i, j = int(np.floor(_C + v.sub[0] + x)), int(np.floor(_C + v.sub[1] + y))
        return (j, i) if 0 <= i < O.G and 0 <= j < O.G else None

    def _inline(self, v, k, reach):
        """another enemy within reach tiles on my aim line through enemy row k (beyond me, <= PIERCE_W off the line)"""
        u = v.xy[k] / max(v.d[k], 1e-6)
        return any(j != k and v.d[j] <= reach and v.xy[j] @ u > 0 and abs(v.xy[j, 0] * u[1] - v.xy[j, 1] * u[0]) <= PIERCE_W
                   for j in v.foes)

    def _cone(self, v, k, reach):
        """another enemy within reach tiles and CONE degrees of my direction to enemy row k"""
        u = v.xy[k] / max(v.d[k], 1e-6); c = np.cos(np.radians(CONE))
        return any(j != k and 0 < v.d[j] <= reach and v.xy[j] @ u >= c * v.d[j] for j in v.foes)

    def _behind(self, v, k, mask):
        """a tile of mask within PUSH_BEHIND tiles behind enemy row k, on my line through it (where a push sends it)"""
        u = v.xy[k] / max(v.d[k], 1e-6)
        for s in np.linspace(0.5, PUSH_BEHIND, 4):
            c = self._cell(v, *(v.xy[k] + s * u))
            if c is not None and mask[c]: return True
        return False

    def _bail(self, v, rule, word):
        """a dash / jump / door super away at low hp from the nearest enemy within BAIL_NEAR (super_escape's landing)"""
        if not (self._has(v, rule) and v.sup and v.srng > 0 and v.hp < self._low_thr(v) and len(v.foes)): return None
        k = min(v.foes, key=lambda j: v.d[j])
        if v.d[k] > BAIL_NEAR: return None
        ex, ey = v.xy[k]; t = self._landing(v, ex, ey)
        if t is None: return None
        return pick(rule, "super", *t, slot=k, mode="escape", threat=(float(ex), float(ey)),
                    reason="hp %d %%, %s: %s %s %s (super)" % (round(100 * v.hp), self._who(v, k), word, tiles(np.hypot(*t)), dir8(*t)))

    def _super_bail(self, v): return self._bail(v, "super_bail", "leaping away")
    def _door_escape(self, v): return self._bail(v, "door_escape", "door away")

    def _self_super(self, v, rule, why, mode="place", **kw):
        """a super on my own tile (a self-centred area / transform: mode place, achieved once fired; mode heal on me)"""
        return pick(rule, "super", *self._mytile(v), mode=mode, reason=why, **kw)

    def _torpedo_heal(self, v):
        if not (self._has(v, "torpedo_heal") and v.sup and len(v.foes)): return None
        near = [j for j in v.foes if v.d[j] <= TORP_D]
        if not near or not (v.hp < TORP_HP or len(near) >= 2): return None
        k = min(near, key=lambda j: v.d[j]); low = v.hp < TORP_HP
        return self._self_super(v, "torpedo_heal", "hp %d %%, %s%s: torpedoes%s (super)" % (
            round(100 * v.hp), self._who(v, k), ", %d enemies close" % len(near) if len(near) >= 2 else "", " + heal" if low else ""),
            mode="heal" if low else "place")

    def _second_life(self, v):
        if not (self._has(v, "second_life") and v.sup and v.srng > 0 and len(v.foes)): return None
        if v.hp < LIFE_HP and any(v.d[j] <= LIFE_NEAR for j in v.foes):
            k = min(v.foes, key=lambda j: v.d[j])
            return self._self_super(v, "second_life", "hp %d %%, %s: hot dog on me (second life)" % (round(100 * v.hp), self._who(v, k)))
        ms = [m for m in v.mates if v.d[m] <= v.srng and v.ehp[m] < LIFE_HP and self._near(v, m, LIFE_NEAR)]
        if not ms: return None
        m = min(ms, key=lambda j: v.ehp[j])
        return pick("second_life", "super", *v.xy[m], mode="place", reason="mate %s %s at %d %%, enemy close: hot dog on it (second life)" % (
            tiles(v.d[m]), dir8(*v.xy[m]), round(100 * v.ehp[m])))

    def _spooky_shield(self, v):
        if not (self._has(v, "spooky_shield") and v.sup and v.srng > 0 and len(v.foes)): return None
        ms = [m for m in v.mates if v.d[m] <= v.srng and v.ehp[m] < SHIELD_MATE and self._near(v, m, SHIELD_D)]
        if ms:
            m = min(ms, key=lambda j: v.ehp[j])
            return pick("spooky_shield", "super", *v.xy[m], mode="place", reason="mate %s %s at %d %%%s, enemy near it: shield (super)" % (
                tiles(v.d[m]), dir8(*v.xy[m]), round(100 * v.ehp[m]), " behind a wall" if v.wall[m] else ""))
        if v.hp < SHIELD_SELF and any(v.d[j] <= SHIELD_NEAR for j in v.foes):
            k = min(v.foes, key=lambda j: v.d[j])
            return self._self_super(v, "spooky_shield", "hp %d %%, %s: shield on me (super)" % (round(100 * v.hp), self._who(v, k)))
        return None

    def _push_peel(self, v):
        if not (self._has(v, "push_peel") and v.sup and v.satk and v.hp < GALE_PEEL_HP and len(v.foes)): return None
        k = min(v.foes, key=lambda j: v.d[j])
        if v.d[k] > GALE_PEEL_D: return None
        return pick("push_peel", "super", *v.xy[k], slot=k, reason="hp %d %%, %s: pushing it off (super)" % (round(100 * v.hp), self._who(v, k)))

    def _fear_diver(self, v):
        if not (self._has(v, "fear_diver") and v.sup and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if v.diver(k) and v.d[k] <= v.srng and (not self._leaving(v, k) or any(
              np.hypot(*(v.xy[m] - v.xy[k])) <= FEAR_MATE for m in v.mates))]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("fear_diver", "super", *v.xy[k], slot=k, reason="%s, a diver closing in: fear (super)" % self._who(v, k))

    def _slow_cloud(self, v):
        if not (self._has(v, "slow_cloud") and v.sup and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= CLOUD_D or (v.diver(k) and v.d[k] <= CLOUD_DIVER)]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return self._self_super(v, "slow_cloud", "%s: slowing cloud around me (super)" % self._who(v, k))

    def _regen_wait(self, v):
        if not (self._has(v, "regen_wait") and v.hp < REGEN_HP and len(v.foes)): return None
        if any(v.d[j] <= REGEN_CLEAR for j in v.foes): return None
        k = min(v.foes, key=lambda j: v.d[j]); ex, ey = v.xy[k]; st = v.steps
        why = "hp %d %%, %s: regenerating" % (round(100 * v.hp), self._who(v, k))
        t = v.tile_pick(v.bush & (v.td <= 5.0) & (st <= 6), st + 0.01 * v.td)
        if t is not None: return pick("regen_wait", "hide", *t, reason="%s in the bush %s %s" % (why, tiles(np.hypot(*t)), dir8(*t)))
        t = v.tile_pick(v.walk & (st <= 5) & self._blocked(v, ex, ey), st + 0.01 * v.td)
        if t is not None: return pick("regen_wait", "move_to", *t, reason="%s behind the wall %s %s" % (why, tiles(np.hypot(*t)), dir8(*t)))
        return pick("regen_wait", "hold", *self._mytile(v), reason=why + " here")

    def _jae_burst(self, v):
        if not (self._has(v, "jae_burst") and v.sup): return None
        ms = [m for m in v.mates if v.d[m] <= JAE_R and v.ehp[m] < JAE_MATE]
        if ms:
            m = min(ms, key=lambda j: v.ehp[j])
            return pick("jae_burst", "super", *v.xy[m], slot=m, mode="heal", reason="mate %s %s at %d %%: party burst to heal (super)" % (
                tiles(v.d[m]), dir8(*v.xy[m]), round(100 * v.ehp[m])))
        if v.hp < JAE_SELF and len(v.foes):
            return self._self_super(v, "jae_burst", "hp %d %%: party burst to heal (super)" % round(100 * v.hp), mode="heal")
        return None

    def _leap_finish(self, v):
        if not (self._has(v, "leap_finish") and v.sup and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= v.srng and v.ehp[k] < LEAP_FIN]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("leap_finish", "super", *v.xy[k], slot=k, reason="%s at %d %%: leaping on it, two dagger rings (super)" % (
            self._who(v, k), round(100 * v.ehp[k])))

    def _realm_pick(self, v):
        if not (self._has(v, "realm_pick") and v.sup and v.srng > 0 and len(v.foes)): return None
        mine = v.hp * (POWER * v.maxhp + CUBE_HP * v.cubes)
        ks = [k for k in v.foes if v.d[k] <= v.srng and (v.hit_points(k) <= mine or self._foe_cls(v, k) in ("marksman", "artillery"))
              and not any(j != k and v.d[j] <= REALM_ALONE for j in v.foes)]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("realm_pick", "super", *v.xy[k], slot=k, reason="%s at %d %%%s: 1v1 in the Shadow Realm (super)" % (
            self._who(v, k), round(100 * v.ehp[k]), " behind a wall" if v.wall[k] else ""))

    def _pit_trap(self, v):
        if not (self._has(v, "pit_trap") and v.sup and v.srng > 0 and len(v.foes)): return None
        def why(k):
            if v.ehp[k] < PIT_HP: return "at %d %%" % round(100 * v.ehp[k])
            if self._near(v, k, PIT_R): return "with another enemy"
            if self._leaving(v, k): return "backing off"
            return None
        ks = [(k, why(k)) for k in v.foes if v.d[k] <= v.srng]; ks = [(k, w) for k, w in ks if w]
        if not ks: return None
        k, w = min(ks, key=lambda kw: (v.ehp[kw[0]], v.d[kw[0]]))
        return pick("pit_trap", "super", *v.xy[k], slot=k, reason="%s %s: trapping it in the Mosh Pit (super)" % (self._who(v, k), w))

    def _roll_spend(self, v):
        if not (self._has(v, "roll_spend") and v.sup and v.srng > 0 and v.hp > ROLL_HP and v.ammo >= AMMO_MIN): return None
        ks = [k for k in v.foes if ROLL_MIN <= v.d[k] <= v.srng and v.R[k] < OUT_R and not self._grouped(v, k)]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("roll_spend", "super", *v.xy[k], slot=k, reason="%s: rolling in, the roll refills on its own (super)" % self._who(v, k))

    def _mount_up(self, v):
        if not (self._has(v, "mount_up") and v.sup and len(v.foes)): return None
        k = min(v.foes, key=lambda j: v.d[j])
        if v.d[k] > MOUNT_D: return None
        return self._self_super(v, "mount_up", "%s: mounting the dragon (super)" % self._who(v, k))

    def _wall_super(self, v, rule, word, lo=0.0, hp=0.0):
        """super at the nearest enemy behind a wall beyond lo tiles within my super range (it breaks the cover), my hp >= hp"""
        if not (self._has(v, rule) and v.sup and v.srng > 0 and v.hp >= hp and len(v.foes)): return None
        ks = [k for k in v.foes if v.wall[k] and lo < v.d[k] <= v.srng]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick(rule, "super", *v.xy[k], slot=k, reason="%s behind a wall: %s (super)" % (self._who(v, k), word))

    def _wall_leap(self, v): return self._wall_super(v, "wall_leap", "elbow drop breaks the cover", lo=v.rng, hp=WALL_HP)
    def _wall_slam(self, v): return self._wall_super(v, "wall_slam", "stunning blow through the wall")
    def _wall_crack(self, v): return self._wall_super(v, "wall_crack", "big bomb breaks the cover")

    def _stun_slam(self, v):
        if not (self._has(v, "stun_slam") and v.sup and v.satk and v.srng > 0 and len(v.foes)): return None
        def why(k):
            if self._cone(v, k, v.srng): return "2+ enemies in the cone"
            if v.d[k] <= SLAM_ONE and any(np.hypot(*(v.xy[m] - v.xy[k])) <= SLAM_MATE for m in v.mates): return "a mate to follow up"
            return None
        ks = [(k, why(k)) for k in v.foes if v.d[k] <= v.srng]; ks = [(k, w) for k, w in ks if w]
        if not ks: return None
        k, w = min(ks, key=lambda kw: v.d[kw[0]])
        return pick("stun_slam", "super", *v.xy[k], slot=k, reason="%s, %s: stun cone (super)" % (self._who(v, k), w))

    def _push_out(self, v):
        if not (self._has(v, "push_out") and v.sup and v.satk and v.srng > 0 and len(v.foes)): return None
        out = v.poison | v.edge | (v.g == _S("water"))
        ks = [k for k in v.foes if v.d[k] <= v.srng and self._behind(v, k, out)]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("push_out", "super", *v.xy[k], slot=k, reason="%s, gas / water / edge behind it: pushing it out (super)" % self._who(v, k))

    def _push_stun(self, v):
        if not (self._has(v, "push_stun") and v.sup and v.satk and v.srng > 0 and len(v.foes)): return None
        wall = _solid(~_PASS[v.g] & (v.g != _S("water")) & (v.g != _S("out_of_bounds")))
        ks = [k for k in v.foes if PUSH_MIN <= v.d[k] <= v.srng and self._behind(v, k, wall)]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("push_stun", "super", *v.xy[k], slot=k, reason="%s, a wall behind it: pushing it into the wall (super)" % self._who(v, k))

    def _pull_pick(self, v):
        if not (self._has(v, "pull_pick") and v.sup and v.srng > 0 and len(v.foes)): return None
        import roles as RO
        if not (v.ammo >= AMMO_MIN or any(v.d[m] <= PULL_MATE for m in v.mates)): return None
        ks = [k for k in v.foes if PULL_MIN <= v.d[k] <= v.srng and (v.ehp[k] < PULL_HP or self._foe_cls(v, k) in RO.SQUISHY)]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("pull_pick", "super", *v.xy[k], slot=k, reason="%s at %d %%: magic hand pull (super)" % (self._who(v, k), round(100 * v.ehp[k])))

    def _egg_over_wall(self, v):
        if not (self._has(v, "egg_over_wall") and v.sup and v.srng > 0 and len(v.foes)): return None
        def why(k):
            if v.wall[k]: return "behind a wall"
            c = self._cell(v, *v.xy[k])
            return "in a bush" if c is not None and v.bush[c] else None
        ks = [(k, why(k)) for k in v.foes if v.d[k] <= v.srng]; ks = [(k, w) for k, w in ks if w]
        if not ks: return None
        k, w = min(ks, key=lambda kw: v.d[kw[0]])
        return pick("egg_over_wall", "super", *v.xy[k], mode="place", reason="%s %s: hatchery egg on it (super)" % (self._who(v, k), w))

    def _warp_trade(self, v):
        if not (self._has(v, "warp_trade") and v.sup and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if v.known[k] and v.erng[k] >= SHOOTER and TRADE_LO <= v.d[k] <= TRADE_HI]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j]); t = v.xy[k] * min(0.5, v.srng / v.d[k])   # midway, within my super range
        return pick("warp_trade", "super", *t, mode="place", reason="%s (range %d): time warp between us, slowing its shots (super)" % (
            self._who(v, k), round(v.erng[k])))

    def _door_flank(self, v):
        if not (self._has(v, "door_flank") and v.sup and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if v.ehp[k] < FLANK_HP and v.wall[k] and FLANK_LO <= v.d[k] <= FLANK_HI]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j])); ex, ey = v.xy[k]; dk = np.hypot(v.ox - ex, v.oy - ey)
        ok = v.walk & (v.td <= v.srng) & (dk >= FLANK_AT[0]) & (dk <= FLANK_AT[1]) & ~self._blocked(v, ex, ey)   # a clear shot
        t = v.tile_pick(ok, np.abs(dk - 0.5 * sum(FLANK_AT)) + 0.01 * v.td)
        if t is None: return None
        return pick("door_flank", "super", *t, mode="place", reason="%s at %d %% behind a wall: door to %s from it (super)" % (
            self._who(v, k), round(100 * v.ehp[k]), tiles(np.hypot(t[0] - ex, t[1] - ey))))

    def _cashback(self, v):
        if not (self._has(v, "cashback") and v.sup and v.satk and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= v.srng and (v.d[k] >= CASH_LO or self._inline(v, k, v.srng))]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("cashback", "super", *v.xy[k], slot=k, reason="%s at %d %%%s: cashback at long range (super)" % (
            self._who(v, k), round(100 * v.ehp[k]), "" if v.d[k] >= CASH_LO else ", another in line"))

    def _quake_pull(self, v):
        if not (self._has(v, "quake_pull") and v.sup and v.ammo >= AMMO_MIN and len(v.foes)): return None
        ks = [k for k in v.foes if QUAKE_LO <= v.d[k] <= QUAKE_HI]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return self._self_super(v, "quake_pull", "%s: pulling it into the quake (super)" % self._who(v, k))

    def _snack_stay(self, v):
        if not (self._has(v, "snack_stay") and v.team > 1 and len(v.mates)): return None
        if any(v.d[j] <= SNACK_CLEAR for j in v.foes): return None
        ms = [m for m in v.mates if v.ehp[m] < SNACK_HP and v.rng < v.d[m] <= 12.0]
        if not ms: return None
        m = min(ms, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("snack_stay", "regroup", *v.xy[m], slot=m, reason="mate %s %s at %d %%: into my heal ring" % (
            tiles(v.d[m]), dir8(*v.xy[m]), round(100 * v.ehp[m])))

    def _band(self, v, rule, word, ks):
        """engage mode band (snipe_band's): hold the profile's band (lo, hi) tiles from a target of ks that engage would take
        (finishes first), else from the nearest of ks within hi below R OUT_R (>= 1 ammo bar)"""
        if not (v.prof.get("band") and len(ks)): return None
        lo, hi = v.prof["band"]; agg = v.w["aggressive"] >= 1.2
        ok = [k for k in ks if v.engage_ok(k, agg)]
        kite = [k for k in ks if k not in ok and v.d[k] <= hi and v.R[k] < OUT_R and v.ammo >= 1.0 / 3 - 1e-3]
        if not ok and not kite: return None
        k = min(ok, key=lambda j: (v.engage_ok(j, agg) != "finish", v.d[j])) if ok else min(kite, key=lambda j: v.d[j])
        how = ("stepping back to %s" if v.d[k] < lo else "closing to %s" if v.d[k] > hi else "holding %s") % tiles(0.5 * (lo + hi))
        return pick(rule, "engage", *v.xy[k], slot=k, mode="band", band=(float(lo), float(hi)),
                    reason="%s at %d %%: %s, %s" % (self._who(v, k), round(100 * v.ehp[k]), word, how))

    def _charge_hover(self, v):
        if not self._has(v, "charge_hover") or v.sup: return None
        return self._band(v, "charge_hover", "hovering for the super charge", [k for k in v.foes if v.d[k] <= v.prof["band"][1] + 2.0])

    def _spray_band(self, v):
        if not self._has(v, "spray_band"): return None
        return self._band(v, "spray_band", "lingering spray", list(v.foes))

    def _tip_band(self, v):
        if not self._has(v, "tip_band"): return None
        return self._band(v, "tip_band", "lance tip (x2)", [k for k in v.foes if v.d[k] <= v.prof["band"][1] + 2.0])

    def _split_poke(self, v):
        if not self._has(v, "split_poke"): return None
        lo, hi = v.prof["band"]
        return self._band(v, "split_poke", "split blast", [k for k in v.foes if lo <= v.d[k] <= hi])

    def _tether_band(self, v):
        if not self._has(v, "tether_band"): return None
        return self._band(v, "tether_band", "keeping the tether", list(v.foes))

    def _shoe_poke(self, v):
        if not self._has(v, "shoe_poke") or v.sup: return None
        lo, hi = v.prof["band"]
        return self._band(v, "shoe_poke", "shoe poke for the super", [k for k in v.foes if lo <= v.d[k] <= hi])

    def _shot_charge(self, v):
        if not self._has(v, "shot_charge") or v.sup or v.hp < 0.5: return None
        return self._band(v, "shot_charge", "charging off its shots", [k for k in v.foes if v.known[k] and v.erng[k] >= SHOOTER
                                                                          and v.d[k] <= v.prof["band"][1] + 1.0])

    def _close(self, v, rule, reach, word, ammo=1.0 / 3):
        """engage the nearest enemy within reach tiles (walls ignored) below R OUT_R, with >= ammo"""
        if not (self._has(v, rule) and len(v.foes) and v.ammo >= ammo - 1e-3): return None
        ks = [k for k in v.foes if v.d[k] <= reach + 1e-3 and v.R[k] < OUT_R]   # float32 offsets
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick(rule, "engage", *v.xy[k], slot=k, reason="%s at %d %%: %s" % (self._who(v, k), round(100 * v.ehp[k]), word))

    def _shotgun_close(self, v): return self._close(v, "shotgun_close", v.prof["trigger"] if v.prof else 0.0, "all shells land up close")
    def _snack_ring(self, v): return self._close(v, "snack_ring", v.rng, "snack ring hits it")
    def _quake_close(self, v): return self._close(v, "quake_close", v.rng, "the quake hits all around, walls too")
    def _spin_chase(self, v): return self._close(v, "spin_chase", v.rng, "spin chase", ammo=1.0)

    def _hammer_cone(self, v):
        if not (self._has(v, "hammer_cone") and len(v.foes) and v.ammo >= 1.0 / 3 - 1e-3): return None
        if any(v.diver(j) and v.d[j] <= SWING_CLOSE for j in v.foes): return None   # the 1.3 s windup: it walks out / hits first
        import roles as RO
        dmg = POWER * RO.weapon(v.me)["dmg"] * (1.0 + CUBE_DMG * v.cubes)
        def why(k):
            if self._cone(v, k, v.rng): return "2+ enemies in the swing"
            return "one swing kills" if v.hit_points(k) <= dmg else None
        ks = [(k, why(k)) for k in v.foes if v.d[k] <= v.rng]; ks = [(k, w) for k, w in ks if w]
        if not ks: return None
        k, w = min(ks, key=lambda kw: v.d[kw[0]])
        return pick("hammer_cone", "engage", *v.xy[k], slot=k, reason="%s at %d %%, %s: hammer swing" % (self._who(v, k), round(100 * v.ehp[k]), w))

    def _cross_line(self, v):
        if not (self._has(v, "cross_line") and len(v.foes) and v.ammo >= 1.0 / 3 - 1e-3): return None
        def why(k):
            if v.wall[k]: return "behind a wall"
            if any(min(abs(dx), abs(dy)) <= CROSS_W for dx, dy in (v.xy[j] - v.xy[k] for j in self._near(v, k, CROSS_ARM))):
                return "another on its row / column"
            return None
        ks = [(k, why(k)) for k in v.foes if v.d[k] <= v.rng and v.R[k] < OUT_R]; ks = [(k, w) for k, w in ks if w]
        if not ks: return None
        k, w = min(ks, key=lambda kw: v.d[kw[0]])
        return pick("cross_line", "engage", *v.xy[k], slot=k, reason="%s, %s: cross bomb shrapnel" % (self._who(v, k), w))

    def _bush_scout(self, v):
        if not (self._has(v, "bush_scout") and v.sup and v.hp > SCOUT_HP) or len(v.foes): return None
        t = v.tile_pick(v.bush & (v.td >= 2.0) & (v.td <= SCOUT_D), v.td)
        if t is None: return None
        return pick("bush_scout", "super", *t, mode="place", reason="no enemy seen, bush %s %s: flying over to scout it (super)" % (
            tiles(np.hypot(*t)), dir8(*t)))
    # ------------------------------------------------- brawler rules of notes/super_research/attack_super (B86-B113)
    def _sup_at(self, v, rule, k, how):
        """a plain super at enemy row k (anchored; achieved as intent super), the reason "<who> at <hp> %: <how>" """
        return pick(rule, "super", *v.xy[k], slot=k, reason="%s at %d %%: %s" % (self._who(v, k), round(100 * v.ehp[k]), how))

    def _place(self, v, rule, x, y, why, k=-1):
        """a super at the point (x, y) (mode place: achieved once fired; a summon, a zone, a self buff)"""
        return pick(rule, "super", x, y, slot=k, mode="place", reason=why)

    def _stealth_escape(self, v):
        if not (self._has(v, "stealth_escape") and v.sup and v.hp < self._low_thr(v) and len(v.foes)): return None
        k = min(v.foes, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        if not STEALTH_SEE < v.d[k] <= STEALTH_FAR: return None   # within 4 tiles it sees me anyway
        ok = v.walk & (v.td >= 1.0) & (v.td <= 2.0) & (v.ox * ex + v.oy * ey < 0)
        t = v.reach_pick(ok, -np.hypot(v.ox - ex, v.oy - ey)) if ok.any() else self._mytile(v)
        return pick("stealth_escape", "super", *t, slot=k, mode="escape", threat=(float(ex), float(ey)),
                    reason="hp %d %%, %s: going invisible, slipping %s" % (round(100 * v.hp), self._who(v, k), dir8(-ex, -ey)))

    def _kit_ride(self, v):
        if not (self._has(v, "kit_ride") and v.sup and v.srng > 0 and len(v.mates)): return None
        ms = [m for m in v.mates if v.d[m] <= v.srng]
        if not ms: return None
        hurt = [m for m in ms if v.ehp[m] < RIDE_MATE]
        if hurt:
            m = min(hurt, key=lambda j: (v.ehp[j], v.d[j]))
            return self._place(v, "kit_ride", *v.xy[m], "mate %s %s at %d %%: riding it to heal (super)" % (
                tiles(v.d[m]), dir8(*v.xy[m]), round(100 * v.ehp[m])), m)
        th = [k for k in v.foes if v.d[k] <= 1.2 * v.reach[k]]
        if v.hp >= RIDE_SELF or not th: return None
        m = max(ms, key=lambda j: (v.ehp[j], -v.d[j])); k = min(th, key=lambda j: v.d[j])   # the healthiest mate carries me
        return self._place(v, "kit_ride", *v.xy[m], "hp %d %%, %s: riding my mate %s %s (super)" % (
            round(100 * v.hp), self._who(v, k), tiles(v.d[m]), dir8(*v.xy[m])), m)

    def _shockwave(self, v):
        if not (self._has(v, "shockwave") and v.sup and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= v.srng]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return self._sup_at(v, "shockwave", k, ("hp %d %%: shockwave to push it off" % round(100 * v.hp)) if v.hp < PEEL_HP
                            else "shockwave (it refunds the next one)")

    def _mecha_drop(self, v):
        if not (self._has(v, "mecha_drop") and v.sup and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= MECHA_D]
        if not ks: return None
        return self._sup_at(v, "mecha_drop", min(ks, key=lambda j: v.d[j]), "Mecha landing blast (super)")

    def _lifesteal_trade(self, v):
        if not (self._has(v, "lifesteal_trade") and v.hp > TRADE_HP and v.ammo >= 1.0 / 3 - 1e-3 and len(v.foes)): return None
        mine = v.hp * (POWER * v.maxhp + CUBE_HP * v.cubes)
        ks = [k for k in v.foes if v.d[k] <= TRADE_D and v.hit_points(k) < mine]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("lifesteal_trade", "engage", *v.xy[k], slot=k, reason="%s at %d %%, fewer hit points than mine: trading (lifesteal)" % (
            self._who(v, k), round(100 * v.ehp[k])))

    def _charge_lurk(self, v):
        if not (self._has(v, "charge_lurk") and not v.sup and v.inbush and len(v.foes)): return None
        if any(v.finish(j) for j in v.foes): return None
        k = min(v.foes, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        if not LILY_LURK[0] <= v.d[k] <= LILY_LURK[1]: return None
        return pick("charge_lurk", "hide", *self._mytile(v), mode="quiet", near=LILY_LURK[0], threat=(float(ex), float(ey)),
                    reason="%s, in a bush: holding still, it charges my super" % self._who(v, k))

    def _close_burst(self, v):
        if not (self._has(v, "close_burst") and v.ammo >= AMMO_MIN and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= LEON_PB and v.R[k] < OUT_R]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("close_burst", "engage", *v.xy[k], slot=k, reason="%s at %d %%: full-damage range, all blades" % (
            self._who(v, k), round(100 * v.ehp[k])))

    def _alone(self, v, k):
        return not any(j != k and np.hypot(*(v.xy[j] - v.xy[k])) <= KIT_ALONE for j in v.foes)

    def _kit_latch(self, v):
        if not (self._has(v, "kit_latch") and v.sup and v.srng > 0 and len(v.foes)): return None
        kill = POWER * KIT_KILL * (1.0 + CUBE_DMG * v.cubes)
        ks = [k for k in v.foes if v.d[k] <= v.srng and (v.hit_points(k) <= kill or (self._alone(v, k) and v.R[k] < AGG_R))]
        if not ks: return None
        k = min(ks, key=lambda j: (v.hit_points(j), v.d[j]))
        return self._sup_at(v, "kit_latch", k, "latching on (super)" if v.hit_points(k) <= kill else "alone: latching on (super)")

    def _seed_dive(self, v):
        if not (self._has(v, "seed_dive") and v.sup and v.srng > 0 and len(v.foes)): return None
        import roles as RO
        kill = POWER * (float(v.prof.get("sdmg") or 0.0) + 2 * RO.weapon(v.me)["dmg"]) * (1.0 + CUBE_DMG * v.cubes)   # seed + 2 stabs
        ks = [k for k in v.foes if v.d[k] <= v.srng and not v.wall[k]   # an aimed seed: it has to hit to teleport
              and (v.hit_points(k) <= kill or (self._alone(v, k) and v.R[k] < AGG_R and v.hp >= SEED_HP))]
        if not ks: return None
        k = min(ks, key=lambda j: (v.hit_points(j), v.d[j]))
        return self._sup_at(v, "seed_dive", k, "seed, teleport behind it (super)")

    def _stealth_dive(self, v):
        if not (self._has(v, "stealth_dive") and v.sup and len(v.foes)): return None
        if any(v.d[j] <= STEALTH_SEE for j in v.foes): return None   # it would see me anyway
        soft = lambda k: v.ecls[k] >= 0 and O.CLASSES[v.ecls[k]] in SQUISHY
        ks = [k for k in v.foes if STEALTH_LO <= v.d[k] <= 12.0 and (v.ehp[k] < STEALTH_HP or soft(k)) and v.R[k] < OUT_R]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return self._place(v, "stealth_dive", *self._mytile(v), "%s at %d %%: going invisible to close in (super)" % (
            self._who(v, k), round(100 * v.ehp[k])), k)

    def _chorus_dive(self, v):
        if not (self._has(v, "chorus_dive") and v.sup and v.hp >= CHORUS_HP and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= CHORUS_D and v.R[k] < OUT_R]
        if not ks: return None
        return self._sup_at(v, "chorus_dive", min(ks, key=lambda j: v.d[j]), "dashing my notes through it (super)")

    def _hypnotize(self, v):
        if not (self._has(v, "hypnotize") and v.sup and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= v.srng]
        peel = [k for k in ks for m in v.mates if v.ehp[m] < HYPNO_MATE and np.hypot(*(v.xy[k] - v.xy[m])) <= v.reach[k]]
        if peel: return self._sup_at(v, "hypnotize", min(peel, key=lambda j: v.d[j]), "on my hurt mate: hypnotizing it (super)")
        if v.hp <= HYPNO_HP: return None
        ks = [k for k in ks if sum(j != k and np.hypot(*(v.xy[j] - v.xy[k])) <= HYPNO_CROWD for j in v.foes) < 2]
        if not ks: return None
        return self._sup_at(v, "hypnotize", min(ks, key=lambda j: v.d[j]), "dash in, it walks into me (super)")

    def _knockup_peel(self, v):
        if not (self._has(v, "knockup_peel") and v.sup and v.srng > 0 and len(v.foes)): return None
        near = lambda k: v.d[k] <= KNOCK_MATE or any(np.hypot(*(v.xy[k] - v.xy[m])) <= KNOCK_MATE for m in v.mates)
        ks = [k for k in v.foes if v.diver(k) and v.d[k] <= v.srng and near(k)]
        if not ks: return None
        return self._sup_at(v, "knockup_peel", min(ks, key=lambda j: v.d[j]), "a diver on us: knock-up (super)")

    def _cross_slash(self, v):
        if not (self._has(v, "cross_slash") and v.sup and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if CROSS_LO <= v.d[k] <= v.srng and (v.ehp[k] < SUPER_HP + 0.1 or v.wall[k])]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return self._sup_at(v, "cross_slash", k, "cross slash%s (super)" % (" over the wall" if v.wall[k] else ""))

    def _peep_strike(self, v):
        if not (self._has(v, "peep_strike") and v.sup and v.srng > 0 and len(v.foes)): return None
        if any(v.d[j] <= PEEP_SAFE for j in v.foes): return None   # she stands still while she steers
        dmg = POWER * float(v.prof.get("sdmg") or 0.0) * (1.0 + CUBE_DMG * v.cubes)
        ks = [k for k in v.foes if v.d[k] <= v.srng and v.hit_points(k) <= dmg]
        if not ks: return None
        return self._sup_at(v, "peep_strike", min(ks, key=lambda j: (v.ehp[j], v.d[j])), "Peep (finish)")

    def _beam_line(self, v):
        if not (self._has(v, "beam_line") and v.sup and v.srng > 0 and len(v.foes) >= 2): return None
        def lined(k):                                    # another enemy within BEAM_W of the beam from me through k
            u = v.xy[k] / max(v.d[k], 1e-6)
            return any(j != k and v.xy[j] @ u > 0 and abs(v.xy[j, 0] * u[1] - v.xy[j, 1] * u[0]) <= BEAM_W for j in v.foes)
        ks = [k for k in v.foes if v.d[k] <= v.srng and lined(k)]
        if not ks: return None
        return self._sup_at(v, "beam_line", min(ks, key=lambda j: v.d[j]), "two in a line: beam (super)")

    def _grouped_at(self, v, r):
        """enemies within my super range with another enemy within r tiles of them"""
        return [k for k in v.foes if v.d[k] <= v.srng and any(j != k and np.hypot(*(v.xy[j] - v.xy[k])) <= r for j in v.foes)]

    def _dive_group(self, v):
        if not (self._has(v, "dive_group") and v.sup and v.srng > 0 and len(v.foes) >= 2): return None
        ks = self._grouped_at(v, float(v.prof.get("burst") or 2.5))
        if not ks: return None
        return self._sup_at(v, "dive_group", min(ks, key=lambda j: v.d[j]), "two enemies together: diving on them (super)")

    def _syrup_zone(self, v):
        if not (self._has(v, "syrup_zone") and v.sup and v.srng > 0 and len(v.foes)): return None
        ks = self._grouped_at(v, SYRUP_R)
        if ks: return self._sup_at(v, "syrup_zone", min(ks, key=lambda j: v.d[j]), "two enemies together: freeze pool (super)")
        ks = [k for k in v.foes if v.known[k] and v.melee[k] and v.d[k] <= min(SYRUP_DIVE, v.srng)]
        if not ks: return None
        return self._sup_at(v, "syrup_zone", min(ks, key=lambda j: v.d[j]), "a melee diver: freeze pool under it (super)")

    def _storm_trap(self, v):
        if not (self._has(v, "storm_trap") and v.sup and v.srng > 0 and v.hp >= STORM_HP and v.ammo >= AMMO_MIN): return None
        ks = [k for k in v.foes if v.d[k] <= v.srng and v.R[k] < STORM_R]
        if not ks: return None
        return self._sup_at(v, "storm_trap", min(ks, key=lambda j: (v.ehp[j], v.d[j])), "fan storm on it, following in (super)")

    def _snake_flush(self, v):
        if not (self._has(v, "snake_flush") and v.sup and v.srng > 0 and len(v.foes)): return None
        ks = [(k, "behind a wall") for k in v.foes if v.d[k] <= v.srng and v.wall[k]] + [(k, "two together") for k in self._grouped_at(v, FLUSH_D)]
        if not ks: return None
        k, w = min(ks, key=lambda kw: v.d[kw[0]])
        return self._sup_at(v, "snake_flush", k, "%s: snakes (super)" % w)

    def _slam_line(self, v):
        if not (self._has(v, "slam_line") and v.sup and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if SLAM_LO <= v.d[k] <= v.srng]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return self._sup_at(v, "slam_line", k, "slam line%s, the last slam roots (super)" % (" over the wall" if v.wall[k] else ""))

    def _pet_drop(self, v):
        if not (self._has(v, "pet_drop") and v.sup and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= v.srng]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return self._place(v, "pet_drop", *v.xy[k], "%s%s: my pet on it (super)" % (self._who(v, k), " behind a wall" if v.wall[k] else ""), k)

    def _turret_lane(self, v):
        if not (self._has(v, "turret_lane") and v.sup and v.srng > 0 and len(v.foes)): return None
        if any(v.ehp[p] >= TURRET_LOW for p in v.pets): return None   # mine still stands (a mate's counts too: no owner column)
        ks = [k for k in v.foes if v.srng < v.d[k] <= TURRET_FAR]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        cos = (v.ox * ex + v.oy * ey) / np.maximum(v.td * v.d[k], 1e-6)
        ok = v.walk & (v.td >= 3.0) & (v.td <= v.srng) & (cos > 0.5)   # 3 tiles .. the throw, toward it (< 60 deg off)
        if not ok.any(): return None
        cover = self._blocked(v, ex, ey)                 # a wall between the landing tile and the enemy
        t = v.tile_pick(ok, -2.0 * cover - cos + 0.1 * np.abs(v.td - 4.0))   # cover first, then on the line, ~4 tiles out
        return self._place(v, "turret_lane", *t, "%s: summon %s %s%s, holding the lane (super)" % (
            self._who(v, k), tiles(np.hypot(*t)), dir8(*t), " behind cover" if cover[int(round(_C - 0.5 + v.sub[1] + t[1])), int(round(_C - 0.5 + v.sub[0] + t[0]))] else ""), k)

    def _ego_flank(self, v):
        if not (self._has(v, "ego_flank") and v.sup and v.srng > 0 and len(v.foes)): return None
        ks = [k for k in v.foes if EGO_FAR[0] <= v.d[k] <= EGO_FAR[1]]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j]); ex, ey = v.xy[k]
        side = np.abs(v.ox * ey - v.oy * ex) / v.d[k]     # tiles off the line to the enemy
        ok = v.walk & (v.td <= v.srng) & (side >= EGO_SIDE[0]) & (side <= EGO_SIDE[1]) & (v.ox * ex + v.oy * ey >= 0)
        if not ok.any(): return None
        t = v.tile_pick(ok, -(v.ox * ex + v.oy * ey) / v.d[k])   # the most forward of them: both lines cross the enemy
        return self._place(v, "ego_flank", *t, "%s: Ego %s %s to its flank (super)" % (self._who(v, k), tiles(np.hypot(*t)), dir8(*t)), k)

    def _pierce_zone(self, v):
        if not (self._has(v, "pierce_zone") and v.sup and len(v.foes)): return None
        ks = [k for k in v.foes if v.wall[k] and v.d[k] <= v.rng]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return self._place(v, "pierce_zone", *self._mytile(v), "%s behind a wall: zone on me, shooting through it (super)" % self._who(v, k), k)

    def _speed_call(self, v):
        if not (self._has(v, "speed_call") and v.sup and v.team > 1 and len(v.foes)): return None
        ms = [m for m in v.mates if v.d[m] <= SPEED_MATE]
        if len(ms) < min(2, v.team - 1): return None    # both mates in trios, the one in duos
        agg = v.w["aggressive"] >= 1.2
        ks = [k for k in v.foes if v.d[k] <= SPEED_FAR and v.engage_ok(k, agg)]
        k = min(ks, key=lambda j: v.d[j]) if ks else None
        if ks: why = "%s at %d %%, mates close: speed for the push (super)" % (self._who(v, k), round(100 * v.ehp[k]))
        elif np.mean([v.hp] + [v.ehp[m] for m in ms]) < SPEED_TEAM: why = "team hp low: speed to get out (super)"
        else: return None
        return self._place(v, "speed_call", *self._mytile(v), why)

    def _chain_focus(self, v):
        if not (self._has(v, "chain_focus") and v.ammo >= AMMO_MIN and len(v.foes) >= 2): return None
        near = lambda k: sum(np.hypot(*(v.xy[j] - v.xy[k])) for j in v.foes if j != k and np.hypot(*(v.xy[j] - v.xy[k])) <= CHAIN_D)
        ks = [k for k in v.foes if v.d[k] <= v.rng and v.R[k] < OUT_R and near(k) > 0]
        if not ks: return None
        k = min(ks, key=lambda j: (near(j), v.d[j]))
        return pick("chain_focus", "engage", *v.xy[k], slot=k, reason="%s at %d %%, next to another: bouncing shots" % (
            self._who(v, k), round(100 * v.ehp[k])))

    def _bounce_wall(self, v):
        if not (self._has(v, "bounce_wall") and v.ammo >= AMMO_MIN and v.hp >= 0.5 and len(v.foes)): return None
        ks = [k for k in v.foes if v.wall[k] and v.d[k] <= v.rng and v.R[k] < OUT_R]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("bounce_wall", "engage", *v.xy[k], slot=k, reason="%s behind a wall: bouncing over it" % self._who(v, k))

    def _pet_focus(self, v):
        if not (self._has(v, "pet_focus") and len(v.pets) and v.ammo >= 1.0 / 3 - 1e-3 and len(v.foes)): return None
        ks = [k for k in v.foes if v.d[k] <= PET_ME and any(np.hypot(*(v.xy[k] - v.xy[p])) <= PET_FOE for p in v.pets)]
        if not ks: return None
        k = min(ks, key=lambda j: (v.ehp[j], v.d[j]))
        return pick("pet_focus", "engage", *v.xy[k], slot=k, reason="%s at %d %%, on my pet: two on one" % (
            self._who(v, k), round(100 * v.ehp[k])))

    def _idle_charge(self, v):
        if not self._has(v, "idle_charge") or v.sup or v.inbush or any(v.d[j] <= CHARGE_FREE for j in v.foes): return None
        t = v.reach_pick(v.bush & (v.td >= 1.0) & (v.td <= 5.0))
        if t is None: return None
        return pick("idle_charge", "hide", *t, reason="no enemy within %s: charging the super in a bush %s %s" % (
            tiles(CHARGE_FREE), tiles(np.hypot(*t)), dir8(*t)))
    # ---------------------------------------------------------------- batch pl4 brawler rules (module doc B114-B145)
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
        if v.d[k] > ROSA_SHIELD_D or not (v.hp < COVER_HP or two): return None
        return pick("shield_engage", "super", *v.xy[k], slot=k, reason="%s%s: Strong Stuff, closing in (super)" % (
            self._who(v, k), ", 2+ enemies close" if two else ", hp %d %%" % round(100 * v.hp)))

    def _ghost_flank(self, v):
        if not self._ready(v, "ghost_flank", rng=False): return None
        agg = v.w["aggressive"] >= 1.2
        ks = [k for k in v.foes if v.wall[k] and SHADE_FLANK_LO <= v.d[k] <= SHADE_FLANK_HI and v.engage_ok(k, agg)]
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
            if v.team > 1 and self._near(v, k, TARA_PULL_MATE, v.mates): return "next to my mate"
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
        """a main attack that pierces (Draco, Janet; Tara, Starr Nova, Rosa): the nearest enemy in my range with a second
        within LINE_W of the aim line through it, my range along it; it is below R OUT_R (ammo >= 1/3) or it or the second
        passes the engage test"""
        if not (self._has(v, "pierce_line") and len(v.foes) >= 2): return None
        def ok(k):
            js = self._lined(v, k, 0.0, v.rng, LINE_W)
            return js and v.d[k] <= v.rng and ((v.R[k] < OUT_R and v.ammo >= 1.0 / 3 - 1e-3) or self._pair_ok(v, k, js))
        ks = [k for k in v.foes if ok(k)]
        if not ks: return None
        k = min(ks, key=lambda j: v.d[j])
        return pick("pierce_line", "engage", *v.xy[k], slot=k, reason="%s and another in line: piercing both" % self._who(v, k))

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
        if self._has(v, "super_finish") or self._has(v, "peep_strike"): return None   # their own finish test (absolute hp)
        ks = [k for k in v.foes if v.d[k] <= v.srng and v.ehp[k] < SUPER_HP]
        if self._has(v, "torrent_band"):                 # Clancy's super: half damage up close (torrent_band)
            ks = [k for k in ks if v.d[k] >= TORRENT_NEAR * v.srng]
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
          grid=None, sub=(0.5, 0.5), ammo=1.0, mycubes=0, sup=False, pets=()):
    """synthetic rows of one agent: foes / mates = [(dx, dy) tiles, hp, brawler name or None (unknown), wall, (new)];
    player rows are tracked (velocity 0.01) unless new = True (velocity 0, a first / false detection); boxes / cubes =
    [(dx, dy)]; grid = (25, 25) seg classes (default all floor); ammo = self 1; mycubes = my cubes held (cond); sup = my
    super is ready (self 2); pets = my team's summons [((dx, dy), hp)] (teammate_summon rows)"""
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
    for x, h in pets: row("teammate_summon", x, h)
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
    # rules from the game tables (roles.MECHANIC) on brawlers whose research has not confirmed them (`?` in the checklist):
    # Grom's lobbed bomb, El Primo's charge; Fang's short reach (fang.md backs it). Griff's spread super is no point-blank
    # shotgun (griff.md: x2 at max range; roles drop): rule 4 at a weak Piper 3 tiles off
    assert rrun(me="AssaultShotgun", sup=True, foes=[SN((3, 0), 0.4)])["rule"] == "super" and run(me="AssaultShotgun", sup=True, foes=[SN((3, 0), 0.4)])["rule"] == "super"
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
    pk = want(rrun(me="BlackHole", foes=[U((3.5, 0), 0.4), U((6.5, 0.5))]), "pierce_line", "engage", "and another in line: piercing both", sx=1)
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
    _check_round(want, rrun, run, grid, SN, ED, CO, SG)
    _check_attack_super(k, rrun, run, SN, ED, CO, SG)
    _check_research_round(k, rrun)


def _check_round(want, rrun, run, grid, SN, ED, CO, SG):
    """the attack_super round's brawler rules (module doc B15-B42): each fires on its brawler's key play, not where its
    research says it should not, and stays off with roles off (run) or for a brawler not listing it"""
    U = lambda xy, hp=1.0, wall=False: (xy, hp, None, wall)
    BU = lambda xy, hp=1.0, wall=False: (xy, hp, "BullDude", wall)
    # 8-Bit: an enemy 7 tiles E -> the booster 2-4 tiles W (mode place); his keep-range band is snipe_band's (7-10)
    pk = want(rrun(me="Arcade", sup=True, foes=[CO((7, 0), 1.0)]), "plant_booster", "super", "Gunslinger 7 tiles E: booster", sx=-1)
    assert pk["mode"] == "place" and 2.0 <= np.hypot(pk["dx"], pk["dy"]) <= 4.0, pk
    assert rrun(me="Arcade", sup=True, foes=[CO((11, 0), 1.0)])["rule"] != "plant_booster" and run(me="Arcade", sup=True, foes=[CO((7, 0), 1.0)])["rule"] != "plant_booster"
    pk = rrun(me="Arcade", foes=[CO((5, 0))]); assert pk["rule"] == "snipe_band" and pk["band"] == (7.0, 10.0), pk
    # Alli: pounce from a bush on Piper 3.2 tiles off (beyond one 2.67 dash); stealth opener on a full Piper 5 tiles off;
    # blood hunt on a Piper at 40 % 7 tiles off
    want(rrun(me="Stalker", inbush=True, foes=[SN((3.2, 0))]), "pounce", "engage", "Sniper 3 tiles E: pouncing from cover", sx=1)
    assert rrun(me="Stalker", foes=[SN((3.2, 0))])["rule"] != "pounce" and rrun(me="Stalker", inbush=True, foes=[SN((2, 0))])["rule"] != "pounce"
    pk = want(rrun(me="Stalker", sup=True, foes=[SN((5, 0))]), "stalk_open", "super", "Sniper 5 tiles E at 100 %: stealth, a big first hit")
    assert pk["mode"] == "place" and rrun(me="Stalker", sup=True, foes=[SN((5, 0), 0.5)])["rule"] != "stalk_open"
    want(rrun(me="Stalker", foes=[SN((7, 0), 0.4)]), "blood_hunt", "engage", "Sniper 7 tiles E at 40 %: blood hunt", sx=1)
    assert run(me="Stalker", foes=[SN((7, 0), 0.4)])["rule"] == "engage"
    # Amber: oil on an enemy in a bush 5 tiles E (her flame lights it); not on one in the open
    gbu = grid(bush=[(11, 14, 16, 19)])
    pk = want(rrun(me="FireDude", sup=True, foes=[U((5, 0))], grid=gbu), "oil_zone", "super", "enemy 5 tiles E in a bush: oil on it", sx=1)
    assert pk["mode"] == "place" and rrun(me="FireDude", sup=True, foes=[U((5, 0))])["rule"] != "oil_zone"
    gwl = grid(indestructible=[(10, 15, 18, 20)])         # a wall right behind an enemy 5 tiles E
    want(rrun(me="FireDude", sup=True, foes=[U((5, 0))], grid=gwl), "oil_zone", "super", "against a wall")
    # Angelo: the swamp at his feet with Edgar 2 tiles off, or vs a healer (Poco) 8 tiles off; not vs a Piper 8 tiles off
    pk = want(rrun(me="InsectMan", sup=True, foes=[ED((2, 0))]), "swamp", "super", "Enrager 2 tiles E: poison swamp at my feet")
    assert pk["mode"] == "place" and abs(pk["dx"]) < 0.6
    want(rrun(me="InsectMan", sup=True, foes=[((8, 0), 1.0, "DeadMariachi", False)]), "swamp", "super", "healer DeadMariachi 8 tiles E")
    assert rrun(me="InsectMan", sup=True, foes=[SN((8, 0))])["rule"] != "swamp"
    # Ash: rats at a Piper 6 tiles E walking away (synth rows move E), or behind a wall W; not at one walking in from W
    want(rrun(me="Knight", sup=True, foes=[SN((6, 0))]), "rat_pack", "super", "Sniper 6 tiles E kiting me: rats find it", sx=1)
    want(rrun(me="Knight", sup=True, foes=[((-6, 0), 1.0, "Sniper", True)]), "rat_pack", "super", "behind a wall: rats", sx=-1)
    assert rrun(me="Knight", sup=True, foes=[SN((-6, 0))])["rule"] != "rat_pack" and run(me="Knight", sup=True, foes=[SN((6, 0))])["rule"] != "rat_pack"
    # Barley: lob over the wall at a Piper 6 tiles E behind it; barrel_zone on two together (confirmed by barley.md)
    want(rrun(me="Barkeep", foes=[((6, 0), 1.0, "Sniper", True)]), "wall_lob", "engage", "Sniper 6 tiles E at 100 % behind a wall: lobbing over it", sx=1)
    assert rrun(me="Barkeep", foes=[SN((6, 0))])["rule"] != "wall_lob"
    assert rrun(me="Barkeep", sup=True, foes=[U((5, 0)), U((6, 1))])["rule"] == "barrel_zone"
    # Bea: bees at Edgar 4 tiles off (a diver); not at a Colt there
    want(rrun(me="BeeSniper", sup=True, foes=[ED((4, 0))]), "bee_peel", "super", "Enrager 4 tiles E diving: bees to slow it", sx=1)
    assert rrun(me="BeeSniper", sup=True, foes=[CO((4, 0), 1.0)])["rule"] != "bee_peel"   # Colt: no diver
    # Belle: mark the healthy Bull (most hit points), not the Piper at 30 %; no mark on the Piper alone
    pk = want(rrun(me="ElectroSniper", sup=True, foes=[SN((8, 0), 0.3), BU((9, 2), 0.9)]), "mark_target", "super", "BullDude 9 tiles E at 90 %: mark it")
    assert pk["slot"] == 1 and rrun(me="ElectroSniper", sup=True, foes=[SN((8, 0), 0.3)])["rule"] != "mark_target"
    # Berry: dash through a mate at 40 % 6 tiles E (mode heal), not one behind a wall; one lob on an enemy next to a hurt mate
    pk = want(rrun(me="Painter", sup=True, team=3, mates=[U((6, 0), 0.4)]), "dash_heal", "super", "mate 6 tiles E at 40 %: dashing through to heal", sx=1)
    assert pk["mode"] == "heal" and rrun(me="Painter", sup=True, team=3, mates=[U((6, 0), 0.4, True)])["rule"] != "dash_heal"
    want(rrun(me="Painter", team=3, mates=[U((3, 0), 0.6)], foes=[U((4, 1))]), "splash_pair", "engage", "next to my mate at 60 %: one lob heals and hurts", sx=1)
    assert rrun(me="Painter", team=3, mates=[U((3, 0), 0.9)], foes=[U((4, 1))])["rule"] != "splash_pair"
    # Bibi: the bubble at a Piper behind a wall 8 tiles E, or at two in a line; not at one in the open
    want(rrun(me="Baseball", sup=True, foes=[((8, 0), 1.0, "Sniper", True)]), "spitball", "super", "behind a wall: the bubble bounces", sx=1)
    want(rrun(me="Baseball", sup=True, foes=[SN((6, 0)), SN((9, 0.5))]), "spitball", "super", "two in a line: the bubble pierces", sx=1)
    assert rrun(me="Baseball", sup=True, foes=[SN((6, 0))])["rule"] != "spitball"
    # Bo: at hp 40 % Edgar walks in from 4 tiles W -> mines 2 tiles W (mode place); not one walking away
    pk = want(rrun(me="BowDude", sup=True, hp=0.4, foes=[ED((-4, 0))]), "mine_retreat", "super", "hp 40 %, Enrager 4 tiles W chasing: mines between us", sx=-1)
    assert pk["mode"] == "place" and np.isclose(pk["dx"], -2.0) and rrun(me="BowDude", sup=True, hp=0.4, foes=[ED((4, 0))])["rule"] != "mine_retreat"
    # Bolt: overdrive in on a weak Piper 5 tiles off; at hp 30 % out away from a Shelly 3 tiles E (mode escape)
    pk = want(rrun(me="Rock", sup=True, foes=[SN((5, 0), 0.4)]), "overdrive", "super", "Sniper 5 tiles E at 40 %: overdrive in")
    assert pk["mode"] == "place"
    pk = want(rrun(me="Rock", sup=True, hp=0.3, foes=[SG]), "overdrive", "super", "hp 30 %, ShotgunGirl 3 tiles E: overdrive out", sx=-1)
    assert pk["mode"] == "escape" and rrun(me="Rock", hp=0.3, foes=[SG])["rule"] == "low_hp"
    # Bonnie: the jump on a Piper at 40 % 6 tiles off, or on one with another enemy next to it; not into three
    want(rrun(me="CannonGirl", sup=True, foes=[SN((6, 0), 0.4)]), "star_dive", "super", "Sniper 6 tiles E at 40 %: jumping on it", sx=1)
    want(rrun(me="CannonGirl", sup=True, foes=[SN((6, 0)), U((6, 1.5))]), "star_dive", "super", "with a mate next to it")
    assert rrun(me="CannonGirl", sup=True, foes=[SN((6, 0), 0.4), U((6, 1.5)), U((7, -1))])["rule"] != "star_dive"
    assert rrun(me="CannonGirl", sup=True, hp=0.4, foes=[SN((6, 0), 0.4)])["rule"] != "star_dive"
    # Brock: rocket rain on a Piper behind cover 7 tiles E; not in the open
    want(rrun(me="RocketGirl", sup=True, foes=[((7, 0), 1.0, "Sniper", True)]), "rain_cover", "super", "behind cover: rocket rain", sx=1)
    assert rrun(me="RocketGirl", sup=True, foes=[SN((7, 0))])["rule"] != "rain_cover"
    # Buster: the wall toward a Piper 7 tiles E that has him in range (3 tiles out, mode place); not vs a thrower
    pk = want(rrun(me="ShieldTank", sup=True, foes=[SN((7, 0))]), "reflect_wall", "super", "Sniper 7 tiles E, in its range: wall toward it", sx=1)
    assert pk["mode"] == "place" and np.isclose(pk["dx"], 3.0) and rrun(me="ShieldTank", sup=True, foes=[((7, 0), 1.0, "TntDude", False)])["rule"] != "reflect_wall"
    # Buzz: long grapple onto a Bull at 69 % 8 tiles off (not weak: no super_engage); not at 5 tiles; at hp 30 % a
    # grapple to a wall 7-8 tiles W away from Edgar; with no super, hover 4-6 tiles from a Bull he does not out-duel
    pk = want(rrun(me="RopeDude", sup=True, hp=0.9, foes=[BU((8, 0), 0.69)]), "long_stun", "super", "BullDude 8 tiles E at 69 %: long grapple")
    assert pk["mode"] == "place" and rrun(me="RopeDude", sup=True, hp=0.9, foes=[BU((5, 0), 0.69)])["rule"] != "long_stun"
    gwa = grid(indestructible=[(10, 15, 4, 6)])           # a wall 7-8 tiles W
    pk = want(rrun(me="RopeDude", sup=True, hp=0.3, foes=[ED((3, 0))], grid=gwa), "grapple_escape", "super", "hp 30 %, Enrager 3 tiles E: grappling to the wall", sx=-1)
    assert pk["mode"] == "escape" and rrun(me="RopeDude", sup=True, hp=0.3, foes=[ED((3, 0))])["rule"] != "grapple_escape"
    pk = want(rrun(me="RopeDude", foes=[BU((6.5, 0), 0.8)]), "hover_charge", "hold", "BullDude 6 tiles E: hovering 5 tiles off it")
    assert 4.0 <= np.hypot(pk["dx"] - 6.5, pk["dy"]) <= 6.0 and rrun(me="RopeDude", sup=True, foes=[BU((6.5, 0), 0.8)])["rule"] != "hover_charge"
    # Byron keeps 7-10 tiles (snipe_band)
    pk = rrun(me="SnakeOil", foes=[CO((5, 0))]); assert pk["rule"] == "snipe_band" and pk["band"] == (7.0, 10.0), pk
    # Carl: spin into a Piper 2.5 tiles off; at hp 25 % spin away from Shelly (mode escape); at 35 % neither
    want(rrun(me="Whirlwind", sup=True, foes=[SN((2.5, 0))]), "tailspin", "super", "Sniper 2 tiles E at 100 %: spinning into it", sx=1)
    pk = want(rrun(me="Whirlwind", sup=True, hp=0.25, foes=[SG]), "tailspin", "super", "hp 25 %, ShotgunGirl 3 tiles E: spinning away", sx=-1)
    assert pk["mode"] == "escape" and rrun(me="Whirlwind", sup=True, hp=0.35, foes=[SG])["rule"] != "tailspin"
    # Charlie: at hp 30 % cocoon Edgar 3 tiles off; a full Piper 7 tiles off; the Piper at 30 % on my hurt mate first;
    # not a lone Piper at 30 %
    want(rrun(me="Cocooner", sup=True, hp=0.3, foes=[ED((3, 0))]), "cocoon_escape", "super", "hp 30 %, Enrager 3 tiles E: cocoon it and run")
    want(rrun(me="Cocooner", sup=True, foes=[SN((7, 0))]), "cocoon_pick", "super", "Sniper 7 tiles E at 100 %: cocoon it")
    pk = want(rrun(me="Cocooner", sup=True, team=3, mates=[U((5, 0), 0.3)], foes=[SN((7, 1), 0.3), U((-6, 0))]), "cocoon_pick", "super", "on my hurt mate", sx=1)
    assert rrun(me="Cocooner", sup=True, foes=[SN((7, 0), 0.3)])["rule"] != "cocoon_pick"
    # Chuck: no enemy close -> a post next to the wall 4 tiles W; not with an enemy 4 tiles off
    gpw = grid(indestructible=[(10, 15, 8, 9)])
    pk = want(rrun(me="Conductor", sup=True, grid=gpw), "lay_post", "super", "no enemy close: post", sx=-1)
    assert pk["mode"] == "place" and rrun(me="Conductor", sup=True, grid=gpw, foes=[U((4, 0))])["rule"] != "lay_post"
    # Clancy: the super at a Piper 5 tiles off (>= 0.75 x 5.67); rule 4 off for a Piper at 40 % 2 tiles off (half damage)
    want(rrun(me="Crab", sup=True, foes=[SN((5, 0))]), "torrent_band", "super", "Sniper 5 tiles E at 100 %: in the full-damage band", sx=1)
    assert rrun(me="Crab", sup=True, foes=[SN((2, 0), 0.4)])["rule"] not in ("super", "torrent_band") and run(me="Crab", sup=True, foes=[SN((2, 0), 0.4)])["rule"] == "super"
    # Colette: a Piper at 30 % 10 tiles off (1680 hp < 2 x 2200): dash finish; at hp 30 % hit and return on a Piper 6
    # tiles off; not on one behind a wall (low_hp)
    want(rrun(me="Percenter", sup=True, foes=[SN((10, 0), 0.3)]), "tax_dash", "super", "Sniper 10 tiles E at 30 %: dash out and back (finish)", sx=1)
    want(rrun(me="Percenter", sup=True, hp=0.3, foes=[SN((6, 0))]), "tax_dash", "super", "hp 30 %, Sniper 6 tiles E: hit and dash back")
    assert rrun(me="Percenter", sup=True, hp=0.3, foes=[((6, 0), 1.0, "Sniper", True)])["rule"] == "low_hp"
    # Colt: bullet storm through a breakable wall at a Piper 8 tiles E, or at two in a line; not through a solid wall
    gdw = grid(destructible_wall=[(11, 14, 15, 16)])
    want(rrun(me="Gunslinger", sup=True, grid=gdw, foes=[((8, 0), 1.0, "Sniper", True)]), "wall_storm", "super", "behind a breakable wall", sx=1)
    want(rrun(me="Gunslinger", sup=True, foes=[SN((6, 0)), SN((9, 0.5))]), "wall_storm", "super", "two in a line: bullet storm pierces", sx=1)
    assert rrun(me="Gunslinger", sup=True, grid=grid(indestructible=[(11, 14, 15, 16)]), foes=[((8, 0), 1.0, "Sniper", True)])["rule"] != "wall_storm"
    assert run(me="Gunslinger", sup=True, foes=[SN((6, 0)), SN((9, 0.5))])["rule"] != "wall_storm"


def _check_attack_super(k, rrun, run, SN, ED, CO, SG):
    """the attack_super round's brawler rules (notes/super_research/attack_super): one scene per brawler's key play that
    fires, and a state next to it where it must not (each also off with roles off)"""
    grid, want = k.grid, k.want
    U = lambda xy, hp=1.0, wall=False: (xy, hp, None, wall)          # an unknown enemy / mate (tracked: moving E)
    # Cordelius: a full Piper 7 tiles off (a marksman), nobody else near -> the realm; not with two more enemies 3 tiles
    # from me (each target has another enemy near me). Without the super he hovers 4-6 tiles from a Colt 3 tiles off (the proximity charge)
    want(rrun(me="Duelist", sup=True, foes=[SN((7, 0))]), "realm_pick", "super", "Sniper 7 tiles E at 100 %: 1v1 in the Shadow Realm", sx=1)
    assert rrun(me="Duelist", sup=True, foes=[SN((7, 0)), U((2, 2)), U((2, -2))])["rule"] != "realm_pick" and run(me="Duelist", sup=True, foes=[SN((7, 0))])["rule"] != "realm_pick"
    pk = want(rrun(me="Duelist", foes=[CO((3, 0), 1.0)]), "charge_hover", "engage", "hovering for the super charge, stepping back to 5 tiles", sx=1)
    assert pk["mode"] == "band" and pk["band"] == (4.0, 6.0) and rrun(me="Duelist", sup=True, foes=[CO((3, 0), 1.0)])["rule"] != "charge_hover"
    # Crow: a Piper 7 tiles off at 30 % -> leap on it (within his range: super_engage never takes it); not at 50 %.
    # At hp 30 % a Shelly 3 tiles E -> leap away W (super_bail, also Darryl / El Primo / Gigi); not with it 6 tiles off
    want(rrun(me="Crow", sup=True, foes=[SN((7, 0), 0.3)]), "leap_finish", "super", "Sniper 7 tiles E at 30 %: leaping on it", sx=1)
    assert rrun(me="Crow", sup=True, foes=[SN((7, 0), 0.5)])["rule"] != "leap_finish"
    pk = want(rrun(me="Crow", sup=True, hp=0.3, foes=[SG]), "super_bail", "super", "hp 30 %, ShotgunGirl 3 tiles E: leaping away", sx=-1)
    assert pk["mode"] == "escape" and 0.6 * 26 / 3 - 0.01 <= np.hypot(pk["dx"], pk["dy"]) <= 26 / 3 + 0.01
    assert rrun(me="Crow", sup=True, hp=0.3, foes=[((6, 0), 1.0, "ShotgunGirl", False)])["rule"] != "super_bail"
    for me in ("BarrelBot", "Luchador", "Daredevil"): assert rrun(me=me, sup=True, hp=0.3, foes=[SG])["rule"] == "super_bail", me
    assert run(me="Crow", sup=True, hp=0.3, foes=[SG])["rule"] != "super_bail"
    # Damian: an even enemy 5 tiles E backing off -> the Mosh Pit; one walking in (W, moving E) at full hp: not; two together: yes
    want(rrun(me="Gladiator", sup=True, foes=[U((5, 0))]), "pit_trap", "super", "enemy 5 tiles E backing off: trapping it in the Mosh Pit", sx=1)
    assert rrun(me="Gladiator", sup=True, foes=[U((-5, 0))])["rule"] != "pit_trap"
    assert "with another enemy" in rrun(me="Gladiator", sup=True, foes=[U((-5, 0)), U((-6, 1))])["reason"]
    # Darryl: roll at a Piper 5 tiles off (the roll refills); not at hp 40 %. Shells up close: a Piper 3 tiles off, not 4
    want(rrun(me="BarrelBot", sup=True, foes=[SN((5, 0))]), "roll_spend", "super", "Sniper 5 tiles E: rolling in", sx=1)
    assert rrun(me="BarrelBot", sup=True, hp=0.4, foes=[SN((5, 0))])["rule"] != "roll_spend"
    want(rrun(me="BarrelBot", foes=[SN((3, 0))]), "shotgun_close", "engage", "Sniper 3 tiles E at 100 %: all shells land up close", sx=1)
    assert rrun(me="BarrelBot", foes=[SN((4, 0))])["rule"] != "shotgun_close" and run(me="BarrelBot", foes=[SN((3, 0))])["rule"] != "shotgun_close"
    # Doug: hp 30 % with Shelly 3 tiles off -> the hot dog on himself; a mate 5 tiles off at 30 % with an enemy near it ->
    # on the mate; the ring at an enemy 2 tiles off (not 5); a hurt mate 6 tiles off -> into the ring (regroup)
    pk = want(rrun(me="Reviver", sup=True, hp=0.3, foes=[SG]), "second_life", "super", "hp 30 %, ShotgunGirl 3 tiles E: hot dog on me")
    assert pk["mode"] == "place" and abs(pk["dx"]) < 0.6 and rrun(me="Reviver", sup=True, hp=0.6, foes=[SG])["rule"] != "second_life"
    pk = rrun(me="Reviver", sup=True, team=3, mates=[U((5, 0), 0.3)], foes=[U((7, 0))]); assert pk["rule"] == "second_life" and pk["dx"] == 5, pk
    want(rrun(me="Reviver", foes=[U((2, 0))]), "snack_ring", "engage", "enemy 2 tiles E at 100 %: snack ring hits it", sx=1)
    assert rrun(me="Reviver", foes=[U((5, 0))])["rule"] != "snack_ring"
    want(rrun(me="Reviver", team=3, mates=[U((6, 0), 0.5)]), "snack_stay", "regroup", "mate 6 tiles E at 50 %: into my heal ring", sx=1)
    assert rrun(me="Reviver", team=3, mates=[U((6, 0), 0.9)])["rule"] != "snack_stay"
    # Draco: a weak enemy 2 tiles off -> back to the lance tip (2.8-4 tiles, from the table's x2 tip); two in a line ->
    # pierce; the mount with an enemy 4 tiles off (not 7)
    pk = want(rrun(me="DragonRider", foes=[U((2, 0), 0.4)]), "tip_band", "engage", "lance tip (x2), stepping back to 3 tiles", sx=1)
    assert pk["band"] == (2.8, 4.0) and run(me="DragonRider", foes=[U((2, 0), 0.4)])["rule"] == "engage"
    want(rrun(me="DragonRider", foes=[U((2, 0)), U((3.5, 0.4))]), "pierce_line", "engage", "enemy 2 tiles E and another in line: piercing both", sx=1)
    assert rrun(me="DragonRider", foes=[U((2, 0)), U((0, 3))])["rule"] == "tip_band"
    pk = want(rrun(me="DragonRider", sup=True, foes=[U((4, 0))]), "mount_up", "super", "enemy 4 tiles E: mounting the dragon")
    assert pk["mode"] == "place" and rrun(me="DragonRider", sup=True, foes=[U((7, 0))])["rule"] != "mount_up"
    # El Primo: an enemy 6 tiles E behind a wall -> the elbow drop; not in the open, not at hp 40 %
    want(rrun(me="Luchador", sup=True, foes=[U((6, 0), wall=True)]), "wall_leap", "super", "enemy 6 tiles E behind a wall: elbow drop", sx=1)
    assert rrun(me="Luchador", sup=True, foes=[U((6, 0))])["rule"] != "wall_leap" and rrun(me="Luchador", sup=True, hp=0.4, foes=[U((6, 0), wall=True)])["rule"] != "wall_leap"
    # Emz: a weak enemy 2 tiles off -> back to the spray band (3.5-6.67); the cloud vs an enemy 3 tiles off or Edgar 5 off
    want(rrun(me="Mummy", foes=[U((2, 0), 0.4)]), "spray_band", "engage", "lingering spray, stepping back to 5 tiles", sx=1)
    pk = want(rrun(me="Mummy", sup=True, foes=[U((3, 0))]), "slow_cloud", "super", "enemy 3 tiles E: slowing cloud around me")
    assert pk["mode"] == "place" and rrun(me="Mummy", sup=True, foes=[U((6, 0))])["rule"] != "slow_cloud"
    assert rrun(me="Mummy", sup=True, foes=[ED((5, 0))])["rule"] == "slow_cloud"
    # Eve: the egg on an enemy 4 tiles off behind a wall, or in a bush; not in the open. Her volley keeps 6-9.33 tiles
    # (snipe_band, as eve.md says)
    pk = want(rrun(me="Flea", sup=True, foes=[U((4, 0), wall=True)]), "egg_over_wall", "super", "enemy 4 tiles E behind a wall: hatchery egg", sx=1)
    assert pk["mode"] == "place" and rrun(me="Flea", sup=True, foes=[U((4, 0))])["rule"] != "egg_over_wall"
    assert rrun(me="Flea", sup=True, foes=[U((4, 0))], grid=grid(bush=[(11, 14, 15, 18)]))["rule"] == "egg_over_wall"
    pk = rrun(me="Flea", foes=[CO((5, 0))]); assert pk["rule"] == "snipe_band" and pk["band"] == (6.0, 28 / 3), pk
    # Fang: no super, a weak Piper 6 tiles off -> shoe poke from 3-9.33 tiles; with the super he dashes (super_engage)
    want(rrun(me="KickerDude", foes=[SN((6, 0), 0.4)]), "shoe_poke", "engage", "Sniper 6 tiles E at 40 %: shoe poke for the super", sx=1)
    assert rrun(me="KickerDude", sup=True, foes=[SN((6, 0), 0.4)])["rule"] == "super_engage"
    # Finx: Colt (range 9) 7 tiles off -> the time warp midway (3.5 tiles E); not with it 3 tiles off
    pk = want(rrun(me="Chronomancer", sup=True, foes=[CO((7, 0), 1.0)]), "warp_trade", "super", "Gunslinger 7 tiles E (range 9): time warp between us", sx=1)
    assert pk["mode"] == "place" and np.isclose(pk["dx"], 3.5) and rrun(me="Chronomancer", sup=True, foes=[CO((3, 0), 1.0)])["rule"] != "warp_trade"
    # Frank: two enemies in the swing's cone -> swing; one even enemy alone: not; Edgar 1.5 tiles off: no windup. Super:
    # two in the cone -> stun cone; one behind a wall -> through it
    want(rrun(me="HammerDude", foes=[U((4, 0)), U((5, 1))]), "hammer_cone", "engage", "enemy 4 tiles E at 100 %, 2+ enemies in the swing", sx=1)
    assert rrun(me="HammerDude", foes=[U((4, 0))])["rule"] != "hammer_cone" and rrun(me="HammerDude", foes=[U((4, 0)), U((5, 1)), ED((-1.5, 0))])["rule"] != "hammer_cone"
    want(rrun(me="HammerDude", sup=True, foes=[U((5, 0)), U((6, 1))]), "stun_slam", "super", "enemy 5 tiles E, 2+ enemies in the cone: stun cone", sx=1)
    assert rrun(me="HammerDude", sup=True, foes=[U((5, 0))])["rule"] not in ("stun_slam", "wall_slam")
    want(rrun(me="HammerDude", sup=True, foes=[U((5, 0), wall=True)]), "wall_slam", "super", "enemy 5 tiles E behind a wall: stunning blow", sx=1)
    # Gale: hp 40 %, Edgar 2 tiles off -> push it off; gas 2 tiles behind an enemy 6 tiles E -> push it in; a wall behind ->
    # into the wall (stun); none of them in the open at full hp
    want(rrun(me="Blower", sup=True, hp=0.4, foes=[ED((2, 0))]), "push_peel", "super", "hp 40 %, Enrager 2 tiles E: pushing it off", sx=1)
    want(rrun(me="Blower", sup=True, grid=grid(poison=[(0, 25, 20, 25)]), foes=[U((6, 0))]), "push_out", "super", "enemy 6 tiles E, gas / water / edge behind it", sx=1)
    want(rrun(me="Blower", sup=True, grid=grid(indestructible=[(10, 15, 20, 22)]), foes=[U((6, 0))]), "push_stun", "super", "enemy 6 tiles E, a wall behind it", sx=1)
    assert rrun(me="Blower", sup=True, foes=[U((6, 0))])["rule"] not in ("push_peel", "push_out", "push_stun")
    # Gene: a weak enemy 7 tiles off -> the split blast band (5.67-8); the pull on a full Piper (squishy) 6 tiles off, not a
    # full Bull
    want(rrun(me="HookDude", foes=[U((7, 0), 0.4)]), "split_poke", "engage", "enemy 7 tiles E at 40 %: split blast, holding 7 tiles", sx=1)
    assert rrun(me="HookDude", foes=[U((3, 0), 0.4)])["rule"] != "split_poke"
    want(rrun(me="HookDude", sup=True, foes=[SN((6, 0))]), "pull_pick", "super", "Sniper 6 tiles E at 100 %: magic hand pull", sx=1)
    assert rrun(me="HookDude", sup=True, foes=[((6, 0), 1.0, "BullDude", False)])["rule"] != "pull_pick"
    # Gigi: no super, Colt 3 tiles off -> stay 2-4 tiles from the shooter; an unknown enemy 2 tiles off at full ammo -> spin
    want(rrun(me="Daredevil", foes=[CO((3, 0), 1.0)]), "shot_charge", "engage", "Gunslinger 3 tiles E at 100 %: charging off its shots", sx=1)
    want(rrun(me="Daredevil", foes=[U((2, 0))]), "spin_chase", "engage", "enemy 2 tiles E at 100 %: spin chase", sx=1)
    assert rrun(me="Daredevil", ammo=0.6, foes=[U((2, 0))])["rule"] != "spin_chase"
    # Glowy: a weak enemy 2 tiles off -> the tether band (4-7.33); Edgar walking in 4 tiles W -> fear; walking away: not
    want(rrun(me="Mender", foes=[U((2, 0), 0.4)]), "tether_band", "engage", "keeping the tether, stepping back to 6 tiles", sx=1)
    want(rrun(me="Mender", sup=True, foes=[ED((-4, 0))]), "fear_diver", "super", "Enrager 4 tiles W, a diver closing in: fear", sx=-1)
    assert rrun(me="Mender", sup=True, foes=[ED((4, 0))])["rule"] != "fear_diver"
    # Gray: hp 30 %, Shelly 3 tiles E -> a door away W; a weak enemy 9 tiles E behind a wall -> a door 3-5 tiles from it
    pk = want(rrun(me="DoorMan", sup=True, hp=0.3, foes=[SG]), "door_escape", "super", "hp 30 %, ShotgunGirl 3 tiles E: door away", sx=-1)
    assert pk["mode"] == "escape" and np.hypot(pk["dx"], pk["dy"]) <= 20 / 3 + 0.01
    pk = want(rrun(me="DoorMan", sup=True, foes=[U((9, 0), 0.4, True)]), "door_flank", "super", "enemy 9 tiles E at 40 % behind a wall: door to 4 tiles", sx=1)
    assert pk["mode"] == "place" and np.hypot(pk["dx"], pk["dy"]) <= 20 / 3 + 0.01 and rrun(me="DoorMan", sup=True, foes=[U((9, 0), 0.4)])["rule"] != "door_flank"
    # Griff: an enemy 8 tiles off -> the super at max range; not 4 tiles off. Hp 30 % with the nearest enemy 9 tiles off ->
    # regenerate (a bush, else here); with it 5 tiles off low_hp runs
    want(rrun(me="AssaultShotgun", sup=True, foes=[U((8, 0))]), "cashback", "super", "enemy 8 tiles E at 100 %: cashback at long range", sx=1)
    assert rrun(me="AssaultShotgun", sup=True, foes=[U((4, 0))])["rule"] != "cashback"
    want(rrun(me="AssaultShotgun", hp=0.3, foes=[U((9, 0))]), "regen_wait", "hold", "hp 30 %, enemy 9 tiles E: regenerating here")
    assert rrun(me="AssaultShotgun", hp=0.3, foes=[U((9, 0))], grid=grid(bush=[(11, 14, 9, 11)]))["kind"] == "hide"
    assert rrun(me="AssaultShotgun", hp=0.3, foes=[U((5, 0))])["rule"] == "low_hp"
    # Grom: two enemies on one column 5 tiles E -> the cross bomb; apart: not. The super through a wall
    want(rrun(me="CrossBomber", foes=[U((5, 0)), U((5, 2.5))]), "cross_line", "engage", "enemy 5 tiles E, another on its row / column", sx=1)
    assert rrun(me="CrossBomber", foes=[U((5, 0)), U((7, 2))])["rule"] != "cross_line"
    want(rrun(me="CrossBomber", sup=True, foes=[U((6, 0), wall=True)]), "wall_crack", "super", "enemy 6 tiles E behind a wall: big bomb", sx=1)
    # Gus: a mate 5 tiles off at 40 % behind a wall with an enemy near it -> the shield on it; himself at hp 40 % with Edgar
    # 3 tiles off. His poke keeps 7-9.33 tiles (snipe_band, as gus.md says)
    pk = want(rrun(me="SoulCollector", sup=True, team=3, mates=[U((5, 0), 0.4, True)], foes=[U((8, 0))]), "spooky_shield", "super",
              "mate 5 tiles E at 40 % behind a wall, enemy near it: shield", sx=1)
    assert pk["mode"] == "place" and rrun(me="SoulCollector", sup=True, team=3, mates=[U((5, 0), 0.8, True)], foes=[U((8, 0))])["rule"] != "spooky_shield"
    assert rrun(me="SoulCollector", sup=True, hp=0.4, foes=[ED((3, 0))])["reason"].endswith("shield on me (super)")
    assert rrun(me="SoulCollector", foes=[CO((5, 0))])["rule"] == "snipe_band"
    # Hank: hp 40 %, an enemy 2 tiles off -> torpedoes + heal (mode heal on me); two enemies close at full hp -> torpedoes
    pk = want(rrun(me="FishTank", sup=True, hp=0.4, foes=[U((2, 0))]), "torpedo_heal", "super", "hp 40 %, enemy 2 tiles E: torpedoes + heal")
    assert pk["mode"] == "heal" and pk["slot"] == -1 and rrun(me="FishTank", sup=True, foes=[U((2, 0)), U((0, 2))])["mode"] == "place"
    assert rrun(me="FishTank", sup=True, hp=0.4, foes=[U((5, 0))])["rule"] != "torpedo_heal"
    # Jacky: the pull at an enemy 4 tiles off; the quake through a wall 2 tiles off
    want(rrun(me="Driller", sup=True, foes=[U((4, 0))]), "quake_pull", "super", "enemy 4 tiles E: pulling it into the quake")
    assert rrun(me="Driller", sup=True, foes=[U((7, 0))])["rule"] != "quake_pull"
    want(rrun(me="Driller", foes=[U((2, 0), wall=True)]), "quake_close", "engage", "enemy 2 tiles E at 100 %: the quake hits all around, walls too", sx=1)
    # Jae-Yong: a mate 3 tiles off at 40 % -> the burst, mode heal on it; a mate 6 tiles off: not
    pk = want(rrun(me="Alternator", sup=True, team=3, mates=[U((3, 0), 0.4)]), "jae_burst", "super", "mate 3 tiles E at 40 %: party burst to heal", sx=1)
    assert pk["mode"] == "heal" and pk["slot"] == 0 and rrun(me="Alternator", sup=True, team=3, mates=[U((6, 0), 0.4)])["rule"] != "jae_burst"
    # Janet: no enemy, bushes 3 tiles E -> fly over them; at hp 50 %: not. Two enemies in line -> pierce; the flight
    # escapes Edgar (super_escape, sreach 12)
    pk = want(rrun(me="JetpackGirl", sup=True, grid=grid(bush=[(11, 14, 15, 18)])), "bush_scout", "super", "no enemy seen, bush 3 tiles E: flying over", sx=1)
    assert pk["mode"] == "place" and rrun(me="JetpackGirl", sup=True, hp=0.5, grid=grid(bush=[(11, 14, 15, 18)]))["rule"] != "bush_scout"
    assert rrun(me="JetpackGirl", foes=[U((2, 0)), U((3.5, 0.5))])["rule"] == "pierce_line"
    pk = rrun(me="JetpackGirl", sup=True, hp=0.4, foes=[ED((3, 0))]); assert pk["rule"] == "super_escape" and pk["dx"] < -7, pk


def _check_research_round(k, rrun):
    """the brawler rules of the notes/super_research/attack_super round (B86-B113): each fires on its brawler's key play
    (with roles), not on a near miss, and never with roles off"""
    run, grid, want = k.run, k.grid, k.want
    def on(rule, kind, sub=None, sx=0, sy=0, **kw):   # fires with roles, not without
        pk = want(rrun(**kw), rule, kind, sub, sx, sy); assert run(**kw)["rule"] != rule, (rule, kw); return pk
    U = lambda xy, hp=1.0, wall=False: (xy, hp, None, wall)
    SN = lambda xy, hp=1.0: (xy, hp, "Sniper", False)
    CO = lambda xy, hp=0.4: (xy, hp, "Gunslinger", False)
    Lo = [U((4, 0), 0.3)]
    # the lobbed summons and zones are no finishers with roles: rule 4 fired them at a weak enemy
    for me in ("Mechanic", "Shaman", "SpawnerDude", "Voodoo", "Twins", "Duplicator", "Redirecter", "IceDude", "Meeple"):
        assert run(me=me, sup=True, foes=Lo)["rule"] == "super" and rrun(me=me, sup=True, foes=Lo)["rule"] != "super", me
    # Jessie vs a Piper 8 tiles E: Scrappy 3-5 tiles toward her, behind the wall when one is there; not while my turret
    # stands (a summon row above 30 %), again once it is low
    pk = on("turret_lane", "super", "Sniper 8 tiles E: summon", sx=1, me="Mechanic", sup=True, foes=[SN((8, 0))])
    assert pk["mode"] == "place" and 3.0 <= np.hypot(pk["dx"], pk["dy"]) <= 5.01, pk
    gw = grid(indestructible=[(8, 17, 17, 18)])          # a wall 5 tiles E
    assert "behind cover" in rrun(me="Mechanic", sup=True, foes=[SN((8, 0))], grid=gw)["reason"]
    assert rrun(me="Mechanic", sup=True, foes=[SN((8, 0))], pets=[((2, 0), 0.9)])["rule"] != "turret_lane"
    assert rrun(me="Mechanic", sup=True, foes=[SN((8, 0))], pets=[((2, 0), 0.2)])["rule"] == "turret_lane"
    assert rrun(me="Mechanic", sup=True, foes=[SN((4, 0))])["rule"] != "turret_lane"           # within the throw: no lane
    # Jessie chain_focus: two full enemies 2-3 tiles apart (no fight to third-party), one 6 tiles E -> shoot it (the orb bounces); one alone: not
    on("chain_focus", "engage", "next to another: bouncing shots", sx=1, me="Mechanic", foes=[U((6, 0)), U((8, 2))])
    assert rrun(me="Mechanic", foes=[U((6, 0))])["rule"] != "chain_focus"
    # Mr. P: the base the same way; his suitcase over a wall at an enemy 5 tiles E
    on("turret_lane", "super", "holding the lane", me="SpawnerDude", sup=True, foes=[SN((8, 0))])
    on("bounce_wall", "engage", "behind a wall: bouncing over it", sx=1, me="SpawnerDude", foes=[U((5, 0), wall=True)])
    assert rrun(me="SpawnerDude", foes=[U((5, 0))])["rule"] != "bounce_wall"
    # Nita / Juju / Larry & Lawrie: the pet on an enemy within the throw (5 tiles), behind a wall too; not at 7 tiles
    pk = on("pet_drop", "super", "enemy 4 tiles E: my pet on it", sx=1, me="Shaman", sup=True, foes=[U((4, 0))])
    assert pk["mode"] == "place" and pk["slot"] == 0
    for me in ("Voodoo", "Twins"): assert rrun(me=me, sup=True, foes=[U((4, 0), wall=True)])["rule"] == "pet_drop", me
    assert rrun(me="Shaman", sup=True, foes=[U((7, 0))])["rule"] != "pet_drop"
    # Nita pet_focus: the enemy next to my bear -> shoot it; no bear: not
    on("pet_focus", "engage", "on my pet: two on one", me="Shaman", pets=[((3, 0), 1.0)], foes=[U((4, 1))])
    assert rrun(me="Shaman", foes=[U((4, 1))])["rule"] != "pet_focus"
    # Lola ego_flank: an enemy 8 tiles E -> the Ego 3-5 tiles off the line, toward it; at 4 tiles not
    pk = on("ego_flank", "super", "Ego", me="Duplicator", sup=True, foes=[U((8, 0))])
    assert pk["mode"] == "place" and 3.0 <= abs(pk["dy"]) <= 5.0 and pk["dx"] >= 0 and np.hypot(pk["dx"], pk["dy"]) <= 5.01, pk
    assert rrun(me="Duplicator", sup=True, foes=[U((4, 0))])["rule"] != "ego_flank"
    # Najia snake_flush: behind a wall 4 tiles E, or two together; one in the open: not
    on("snake_flush", "super", "behind a wall: snakes", sx=1, me="Redirecter", sup=True, foes=[U((4, 0), wall=True)])
    assert rrun(me="Redirecter", sup=True, foes=[U((4, 0)), U((5, 1))])["rule"] == "snake_flush"
    assert rrun(me="Redirecter", sup=True, foes=[U((4, 0))])["rule"] != "snake_flush"
    # Kaze storm_trap: an enemy 6 tiles E at 60 % -> Fan Storm (no rule 4: zone, no finisher); not at hp 40 %
    on("storm_trap", "super", "fan storm on it", sx=1, me="Geisha", sup=True, foes=[U((6, 0), 0.6)])
    assert rrun(me="Geisha", sup=True, hp=0.4, foes=[U((6, 0), 0.6)])["rule"] != "storm_trap"
    # Kenji cross_slash: an enemy 6 tiles E at 55 % (rule 4 waits for 50 %); 3 tiles off: not. lifesteal_trade: a Piper 2
    # tiles off at 50 % (2800 hit points vs my 8000) -> trade; at hp 30 %: dash out (dash_escape)
    on("cross_slash", "super", "cross slash (super)", sx=1, me="Samurai", sup=True, foes=[U((6, 0), 0.55)])
    assert rrun(me="Samurai", sup=True, foes=[U((3, 0), 0.55)])["rule"] != "cross_slash"
    on("lifesteal_trade", "engage", "fewer hit points than mine: trading", sx=1, me="Samurai", foes=[SN((2, 0), 0.5)])
    assert rrun(me="Samurai", hp=0.3, foes=[SN((2, 0), 0.5)])["rule"] == "dash_escape"
    # Kit: latch a lone Piper 5 tiles E (R 0.9); not with a second enemy next to her; ride a mate at 40 %, or at hp 30 % a
    # healthy mate; in the open, no enemy near, super charging: the bush 3 tiles W
    on("kit_latch", "super", "alone: latching on", sx=1, me="Attacher", sup=True, foes=[SN((5, 0))])
    assert rrun(me="Attacher", sup=True, foes=[SN((5, 0)), U((6, 1))])["rule"] != "kit_latch"
    pk = rrun(me="Attacher", sup=True, foes=[SN((5, 0), 0.8), U((6, 1))]); assert pk["reason"].endswith("80 %: latching on (super)"), pk   # 4480 hp, R 0.72
    pk = on("kit_ride", "super", "mate 4 tiles E at 40 %: riding it", sx=1, me="Attacher", sup=True, team=3, mates=[U((4, 0), 0.4)])
    assert pk["mode"] == "place" and pk["slot"] == 0
    on("kit_ride", "super", "hp 30 %", me="Attacher", sup=True, hp=0.3, team=3, mates=[U((4, 0))], foes=[U((0, -3))])
    gb3 = grid(bush=[(11, 14, 8, 10)])
    on("idle_charge", "hide", "charging the super in a bush 3 tiles W", sx=-1, me="Attacher", grid=gb3)
    assert rrun(me="Attacher", sup=True, grid=gb3)["rule"] != "idle_charge" and rrun(me="Attacher", grid=gb3, foes=[U((4, 0))])["rule"] != "idle_charge"
    # Leon: invisible away at hp 30 % from an enemy 5 tiles N (S, 1-2 tiles); not within its 4-tile sight; invisible toward
    # a Piper 8 tiles E (squishy); not with an enemy 3 tiles off; all blades at an enemy 1.5 tiles off, not 3
    pk = on("stealth_escape", "super", "going invisible, slipping S", sy=1, me="Ninja", sup=True, hp=0.3, foes=[U((0, -5))])
    assert pk["mode"] == "escape" and 1.0 <= np.hypot(pk["dx"], pk["dy"]) <= 2.01
    assert rrun(me="Ninja", sup=True, hp=0.3, foes=[U((0, -3))])["rule"] != "stealth_escape"
    pk = on("stealth_dive", "super", "Sniper 8 tiles E at 100 %: going invisible", me="Ninja", sup=True, foes=[SN((8, 0))])
    assert pk["mode"] == "place" and abs(pk["dx"]) < 0.6 and rrun(me="Ninja", sup=True, foes=[SN((8, 0)), U((0, 3))])["rule"] != "stealth_dive"
    on("close_burst", "engage", "full-damage range", sx=1, me="Ninja", foes=[U((1.5, 0))])
    assert rrun(me="Ninja", ammo=0.3, foes=[U((1.5, 0))])["rule"] != "close_burst" and rrun(me="Ninja", foes=[U((3, 0))])["rule"] != "close_burst"
    # Lily: the seed on a Piper 7 tiles E at 50 % (2800 hp: seed + 2 stabs kill); not through a wall; in a bush, super not
    # ready, an enemy 5 tiles off: hold still (quiet)
    on("seed_dive", "super", "seed, teleport behind it", sx=1, me="Ambusher", sup=True, hp=0.7, foes=[SN((7, 0), 0.5)])
    assert rrun(me="Ambusher", sup=True, hp=0.7, foes=[((7, 0), 0.5, "Sniper", True)])["rule"] != "seed_dive"
    pk = on("charge_lurk", "hide", "holding still, it charges my super", me="Ambusher", inbush=True, foes=[U((5, 0))])
    assert pk["mode"] == "quiet" and rrun(me="Ambusher", inbush=True, sup=True, foes=[U((5, 0))])["rule"] != "charge_lurk"
    # Lou syrup_zone: two together 6-7 tiles E; a Mortis 4 tiles E (melee diver); one enemy in the open: not
    on("syrup_zone", "super", "two enemies together: freeze pool", sx=1, me="IceDude", sup=True, foes=[U((6, 0)), U((7, 2))])
    on("syrup_zone", "super", "a melee diver", me="IceDude", sup=True, foes=[((4, 0), 1.0, "Undertaker", False)])
    assert rrun(me="IceDude", sup=True, foes=[U((6, 0))])["rule"] != "syrup_zone"
    # Lumi slam_line: an enemy 6 tiles E behind a wall; 3 tiles off: not
    on("slam_line", "super", "slam line over the wall", sx=1, me="Morningstar", sup=True, foes=[U((6, 0), wall=True)])
    assert rrun(me="Morningstar", sup=True, foes=[U((3, 0))])["rule"] != "slam_line"
    # Maisie: the shockwave on an enemy 2 tiles E (a peel at hp 40 %); 5 tiles off: not; her rocket band 6-8.67 tiles
    on("shockwave", "super", "shockwave (it refunds", sx=1, me="Maisie", sup=True, foes=[U((2, 0))])
    assert "to push it off" in rrun(me="Maisie", sup=True, hp=0.4, foes=[U((2, 0))])["reason"]
    assert rrun(me="Maisie", sup=True, foes=[U((5, 0))])["rule"] != "shockwave"
    assert "stepping back to 7 tiles" in rrun(me="Maisie", foes=[CO((4, 0))])["reason"]
    # Mandy: the beam through two in a line (5 and 9 tiles E); not two apart; a Piper 10 tiles off at 80 % (4480 hp < 2 x 2500)
    on("beam_line", "super", "two in a line: beam", sx=1, me="Beamer", sup=True, foes=[U((5, 0)), U((9, 0.5))])
    assert rrun(me="Beamer", sup=True, foes=[U((5, 0)), U((5, 5))])["rule"] != "beam_line"
    assert rrun(me="Beamer", sup=True, foes=[SN((10, 0), 0.8)])["rule"] == "super_finish"
    # Max speed_call: both mates within 4 tiles, a weak enemy 7 tiles E; solo: not; her kite band 6-8 tiles
    pk = on("speed_call", "super", "mates close: speed for the push", me="Speedy", sup=True, team=3, mates=[U((-2, 0)), U((0, 2))],
            foes=[U((7, 0), 0.4)])
    assert pk["mode"] == "place" and rrun(me="Speedy", sup=True, foes=[U((7, 0), 0.4)])["rule"] != "speed_call"
    assert "stepping back to 7 tiles" in rrun(me="Speedy", foes=[CO((4, 0))])["reason"]
    # Meeple pierce_zone: an enemy behind a wall 5 tiles E -> the zone on me; in the open: not
    pk = on("pierce_zone", "super", "behind a wall: zone on me", me="Meeple", sup=True, foes=[U((5, 0), wall=True)])
    assert pk["mode"] == "place" and abs(pk["dx"]) < 0.6 and rrun(me="Meeple", sup=True, foes=[U((5, 0))])["rule"] != "pierce_zone"
    # Meg: the Mecha onto an enemy 2 tiles E; 5 tiles off: not; small Meg keeps 7-9 tiles
    on("mecha_drop", "super", "Mecha landing blast", sx=1, me="MechaDude", sup=True, foes=[U((2, 0))])
    assert rrun(me="MechaDude", sup=True, foes=[U((5, 0))])["rule"] != "mecha_drop"
    assert "stepping back to 8 tiles" in rrun(me="MechaDude", foes=[CO((4, 0))])["reason"]
    # Melodie chorus_dive: an enemy 4 tiles E; at hp 30 %: not
    on("chorus_dive", "super", "dashing my notes through it", sx=1, me="AxeJuggler", sup=True, foes=[U((4, 0))])
    assert rrun(me="AxeJuggler", sup=True, hp=0.3, foes=[U((4, 0))])["rule"] != "chorus_dive"
    # Mina knockup_peel: a Mortis 1.4 tiles from my mate, 6 tiles E -> knock it up; a Colt there (no diver): not
    on("knockup_peel", "super", "a diver on us: knock-up", sx=1, me="Dancer", sup=True, team=3, mates=[U((5, 0), 0.8)],
       foes=[((6, 1), 1.0, "Undertaker", False)])
    assert rrun(me="Dancer", sup=True, team=3, mates=[U((5, 0), 0.8)], foes=[CO((6, 1), 1.0)])["rule"] != "knockup_peel"
    # Moe / Nori dive_group: two together 6-7 tiles E; one alone: not
    for me in ("Digger", "KatanaKid"):
        on("dive_group", "super", "two enemies together: diving on them", sx=1, me=me, sup=True, foes=[U((6, 0)), U((7, 1))])
        assert rrun(me=me, sup=True, foes=[U((6, 0))])["rule"] != "dive_group", me
    # Nani peep_strike: a Piper 9 tiles E at 50 % (2800 hp < 2 x 1800); not with an enemy 4 tiles off; rule 4 off for her
    on("peep_strike", "super", "Peep (finish)", sx=1, me="Controller", sup=True, foes=[SN((9, 0), 0.5)])
    assert rrun(me="Controller", sup=True, foes=[SN((9, 0), 0.5), U((0, 4))])["rule"] != "peep_strike"
    assert rrun(me="Controller", sup=True, foes=[U((3, 0), 0.4)])["rule"] != "super"
    # Ollie hypnotize: an enemy 4 tiles E; not with 2 more around it; peel an enemy next to a mate at 30 % at hp 38 %
    on("hypnotize", "super", "dash in, it walks into me", sx=1, me="Skater", sup=True, foes=[U((4, 0))])
    assert rrun(me="Skater", sup=True, foes=[U((4, 0)), U((6, 1)), U((5, -2))])["rule"] != "hypnotize"
    assert "on my hurt mate" in rrun(me="Skater", sup=True, hp=0.38, team=3, mates=[U((3, 3), 0.3)], foes=[U((4, 2))])["reason"]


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
