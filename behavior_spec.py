"""Expected behaviour of every playable brawler's main attack and super, as test rows for behavior_check (issue #96).

Each row is one behaviour that matters for how the brawler plays, taken from the attack / super research
(notes/super_research/attack_super/, PR #112; the nine earlier brawlers from notes/super_research/<name>.md), in a vocabulary
a scripted scene can measure (EFFECTS). Randy's rule for the research: a behaviour that even one source names is included
(source "single-source"), numbers need confirming; rows carry no numbers. A behaviour the research says the sim lacks is
still a row: the sim's job is to match the live game, so that row fails today and is listed in XFAIL with the reason.

    B(live name, attack kind, rows, unprobed)      one brawler (SPEC key: characters.csv codename)
    T(phase, effect, behaviour, source, sim, why)  one row: phase "attack" / "super"; sim = what the research says the sim does
                                                   ("has", or "wrong" / "missing" / "unknown" with the research's words in why)
    U(phase, effect, behaviour, source, why)       T with sim "unknown"; W(...) the same with sim "wrong"
attack kind: "melee" (no projectile, close range), "thrown" (lobbed over walls) or "ranged"; behavior_check compares it with
obs_v5.brawler_stats' melee / thrown columns (the policy's view of the brawler: an observation-contract check, no host).
unprobed: play-relevant behaviours of the attack / super the scenes cannot see (teammates, steering, a second press,
pierce, walls, invisibility, shields); listed so the gap is visible, not counted as tests.

XFAIL: (codename, test id) -> why the sim fails it today (from the research's mismatch when it named one, else what the
scene saw). behavior_check reports such a test as xfail while it fails and as XPASS (an error, like a strict xfail)
once it passes, so a fix shows up and its marker gets removed. Test ids: "<phase>.<effect>" and "obs.kind".

python -m behavior_spec     self-check (vocabulary, ids, XFAIL keys, every playable brawler covered when the tables are there)
"""
import collections

EFFECTS = {   # effect -> what the scene must see (behavior_check.judge)
    "damage": "the enemy it is aimed at loses HP",
    "move": "the brawler itself travels >= 1 tile (dash, jump, charge, teleport)",
    "push": "the enemy hit is knocked away",
    "pull": "the enemy hit ends nearer the brawler",
    "heal": "the brawler heals itself",
    "summon": "a character of its own appears (pet, turret, clone, spawned unit)",
    "area": "an area effect of its own appears (puddle, cloud, field, ring)",
    "stun": "the enemy hit, trying to walk, barely moves",
    "slow": "the enemy hit, trying to walk, walks slower",
    "change": "the brawler turns into another form (mount, mech, split)",
}
PHASES = ("attack", "super")
KINDS = ("melee", "thrown", "ranged")
SOURCES = ("confirmed", "single-source")
SIM = ("has", "wrong", "missing", "unknown")

Brawler = collections.namedtuple("Brawler", "name kind tests unprobed")
Test = collections.namedtuple("Test", "phase effect behavior source sim why")


def B(name, kind, tests, unprobed=()):
    return Brawler(name, kind, tuple(tests), tuple(unprobed))


def T(phase, effect, behavior, source, sim="has", why=""):
    return Test(phase, effect, behavior, source, sim, why)


def U(phase, effect, behavior, source, why):
    """a row whose sim side the research could not tell"""
    return T(phase, effect, behavior, source, sim="unknown", why=why)


def W(phase, effect, behavior, source, why):
    """a row the research says the sim gets wrong"""
    return T(phase, effect, behavior, source, sim="wrong", why=why)


def tid(t):
    return "%s.%s" % (t.phase, t.effect)


def tests():
    """[(codename, test id, Test or None for obs.kind)] in SPEC order"""
    out = []
    for c, b in SPEC.items():
        out.append((c, "obs.kind", None))
        out += [(c, tid(t), t) for t in b.tests]
    return out


def test(codename, test_id):
    """the Test row (None for obs.kind)"""
    return next((t for t in SPEC[codename].tests if tid(t) == test_id), None)


# why of a sim-unknown row, shared by the brawlers whose research note predates the sim checks
OLD_NOTE = "old-format note has no sim check"
OLD_NOTE_HOST = "old-format note: no number confirmed in the sim, no battle host check"
OLDER_NOTE = "older research note does not cover the sim"
JUMP_ATTACK = "jump attack not measured in the sim (super_audit only keeps a long watch for it)"


def rolled(effect, what="one of the super's random kinds", them=False):
    """an unprobed line for an effect only some of Chester's random supers have"""
    return "%s: %s (a scene can't count on rolling %s; chester_check)" % (effect, what, "them" if them else "it")


SPEC = {
    "Arcade": B("8-Bit", "ranged", [
        T("attack", "damage", "burst of beams hurts the first enemy hit", "confirmed"),
        T("super", "area", "booster gives a damage-boost aura around it", "confirmed"),
        T("super", "summon", "throws a damage booster turret that stands until destroyed", "confirmed"),
    ], unprobed=[
        "booster aura boosts 8-Bit's and allies' damage",
        "booster is lobbed over walls",
        "booster itself does not attack (only when hypercharged)",
    ]),
    "FrogWizard": B("Thunder Frogs", "thrown", [   # bsrl-sim #31: in the tables once `python -m v70_port` ran (newbrawl_nov.c)
        T("attack", "damage", "a lobbed frog hurts enemies where it lands", "confirmed"),
        T("attack", "area", "the frog's landing area appears", "confirmed"),
        T("super", "move", "Frogzilla jumps to the aimed spot", "confirmed"),
        T("super", "damage", "the super's landing hurts enemies, more at its centre", "confirmed"),
    ], unprobed=[
        "after the second frog lands, a triangle between the two frogs and the brawler hurts enemies, the sides most (newbrawl_check2)",
        "the frogs hop back with the ammo after the triangle (newbrawl_check2)",
        "the super has three jumps, the third the longest; it ends on a timer (timer not modelled)",
        "frogs are lobbed over walls",
    ]),
    "CardDealer": B("Ruby", "ranged", [   # bsrl-sim #31: in the tables once `python -m v70_port` ran (newbrawl_nov.c)
        T("attack", "damage", "two cards in a figure eight hurt the enemies they pass", "confirmed"),
        T("super", "area", "the lobbed super leaves a zone where it lands", "confirmed"),
        T("super", "damage", "the zone and its cards hurt enemies for a share of their max HP", "confirmed"),
    ], unprobed=[
        "an enemy hit by both cards takes extra damage (newbrawl_check2)",
        "the zone grounds enemies: no dash, jump or charge inside (newbrawl_check2)",
        "her card heals Rey on her team; moving the same way as him speeds both (newbrawl_check2)",
        "the cards' path and its crossings are a guess from the table (TravelType 16 has no client code)",
    ]),
    "Stalker": B("Alli", "melee", [
        T("attack", "damage", "dash swipe hurts enemies along the path", "confirmed"),
        T("attack", "move", "attack dashes her forward a fixed distance", "confirmed"),
    ], unprobed=[
        "from a bush or water the attack is a longer leap with a landing hit (sim unknown)",
        "super: pulsing invisibility, attacking does not reveal her",
        "next attack after super adds a share of the target's current HP (second press)",
        "dash length scales with her move speed (sim unknown)",
        "super briefly reveals enemies to her (single source, sim unknown)",
    ]),
    "FireDude": B("Amber", "ranged", [
        T("attack", "damage", "flame stream hurts the enemy it hits", "confirmed"),
        T("super", "area", "lobbed flask leaves an oil puddle on the ground", "confirmed"),
    ], unprobed=[
        "oil burns enemies only once lit by her flames (second press)",
        "flames pierce every enemy in the stream",
        "hold to fire from a fuel bar",
        "flask lobbed over walls",
        "lit oil burns bushes (sim missing)",
    ]),
    "InsectMan": B("Angelo", "ranged", [
        U("attack", "damage", "arrow hurts the first enemy hit", "confirmed", "charge weapon: whether the sim's fire action can hold a charge is unknown"),
        T("super", "damage", "poison cloud hurts enemies inside it over time", "single-source"),
        T("super", "area", "drops a poison swamp around himself", "single-source"),
    ], unprobed=[
        "hold to charge the arrow; damage grows with charge time",
        "arrows fired inside his swamp poison and cut healing",
        "walks over water",
    ]),
    "Knight": B("Ash", "ranged", [
        T("attack", "damage", "broom shockwave hurts enemies in front of him", "confirmed"),
        T("super", "damage", "rats explode on contact and hurt the enemy", "confirmed"),
        T("super", "summon", "throws robot rats that run at the nearest enemy", "confirmed"),
    ], unprobed=[
        "Rage meter (from hits, rats, damage taken) raises attack damage and speed, empties out of combat (ash_check)",
        "shockwave pierces enemies",
        "rats are lobbed over walls",
        "super charges from damage taken (tank trait)",
    ]),
    "Barkeep": B("Barley", "thrown", [
        T("attack", "damage", "lobbed bottle splash hurts the enemy", "confirmed"),
        T("attack", "area", "bottle leaves a damaging puddle", "confirmed"),
        T("super", "damage", "rain of fiery bottles hurts enemies in the area", "confirmed"),
        T("super", "area", "fiery bottles leave burning puddles over a wide band", "confirmed"),
    ], unprobed=[
        "attack and super lob over walls",
        "can move while throwing the super",
    ]),
    "BeeSniper": B("Bea", "ranged", [
        T("attack", "damage", "bee shot hurts the first enemy hit", "single-source"),
        U("super", "damage", "drone-bees hurt enemies they hit", "confirmed", "one probe saw the bees stop ~200 u out and vanish; super_audit says it works"),
        U("super", "slow", "each bee hit slows the enemy", "confirmed", "slow added via the hit's status, but the bees may not travel (one probe)"),
    ], unprobed=[
        "a hit supercharges the next shot (second press)",
        "obs reads her attack as melee with projectile speed 0",
        "super bees spread into a widening fan",
    ]),
    "ElectroSniper": B("Belle", "ranged", [
        T("attack", "damage", "electric bolt hurts the first enemy hit", "single-source"),
        T("super", "damage", "spotter shot hurts the enemy it hits", "confirmed"),
    ], unprobed=[
        "bolt chains to nearby enemies (needs a second enemy; sim unknown)",
        "super marks the enemy: it takes more damage from all sources (sim unknown)",
    ]),
    "Painter": B("Berry", "thrown", [
        T("attack", "damage", "lobbed scoop splash hurts the enemy", "confirmed"),
        T("attack", "area", "scoop leaves an ice cream puddle that hurts enemies", "confirmed"),
        T("super", "damage", "spinning dash hurts enemies on the path", "confirmed"),
        T("super", "area", "dash leaves a trail of ice cream puddles", "confirmed"),
        T("super", "move", "super dashes her to full length in a line", "confirmed"),
    ], unprobed=[
        "attack puddles heal teammates (berry_check); the splash's own heal on impact (doug_check)",
        "super dash heals teammates it passes",
        "attack lobbed over walls",
    ]),
    "Baseball": B("Bibi", "melee", [
        T("attack", "damage", "bat swing hurts enemies in a wide arc", "single-source"),
        T("super", "damage", "bubble-gum ball hurts the enemy it hits", "confirmed"),
    ], unprobed=[
        "super ball bounces off walls, pierces and re-hits the same enemy",
        "super ball stops on payload track tiles in the sim (host bug)",
        "Home Run bar fills only after all ammo is full",
        "full Home Run bar knockback (needs the bar filled first)",
    ]),
    "BowDude": B("Bo", "ranged", [
        T("attack", "damage", "fan of arrows hurts the enemy hit", "confirmed"),
        T("super", "damage", "a mine explodes when an enemy comes near", "confirmed"),
        T("super", "area", "lobbed box scatters hidden mines on the ground", "confirmed"),
    ], unprobed=[
        "arrows explode on impact for a small splash (sim unmeasured)",
        "mines are invisible to enemies",
        "super box lobbed over walls",
        "mine blast breaks walls (table only)",
        "mine blast knockback (the scene walks the target onto the mines, so push is not read)",
    ]),
    "Rock": B("Bolt", "melee", [
        U("attack", "damage", "ramming or venting heat hurts the enemy", "confirmed", "probably missing: attack audit unverified, Brawler_Rock tick is a bare ret"),
        T("super", "damage", "lightning trail burns enemies who touch it", "confirmed"),
        T("super", "area", "super leaves a burning lightning trail behind him", "confirmed"),
    ], unprobed=[
        "speed builds while moving and ram damage scales with it (sim flat speed)",
        "vent is an area burst that also speeds him up (sim likely missing)",
        "super gives damage reduction and top speed",
        "super charges only while moving",
    ]),
    "CannonGirl": B("Bonnie", "ranged", [
        T("attack", "damage", "Clyde's tooth shot hurts the first enemy hit", "confirmed"),
        W("super", "damage", "landing hits enemies around her", "single-source", "landing radius 0.67 tiles in sim vs 2.33 tiles live (superfix guess)"),
        T("super", "change", "on landing she turns into small Bonnie form", "single-source"),
        W("super", "move", "Clyde launches Bonnie in an arc to the target point", "single-source", "flight follows the pathfinder around walls, not a straight arc over walls"),
    ], unprobed=[
        "launch flies over walls",
        "Bonnie form super auto-charges and hops back into Clyde (sim adds a damage hit)",
        "Bonnie form attack: short-range 3-shell burst (sim unknown)",
    ]),
    "RocketGirl": B("Brock", "ranged", [
        T("attack", "damage", "rocket hurts the enemy it hits", "confirmed"),
        T("super", "damage", "rain of rockets hurts enemies around the target point", "confirmed"),
    ], unprobed=[
        "rocket explodes for splash around impact (sim unknown)",
        "super rockets are lobbed over walls",
        "super rockets destroy walls and bushes (sim unknown)",
        "rocket rain may follow his movement (sim unknown)",
    ]),
    "BullDude": B("Bull", "ranged", [
        U("attack", "damage", "five shotgun shells hurt the target", "confirmed", OLD_NOTE_HOST),
        U("super", "damage", "charge hurts enemies in its path", "confirmed", OLD_NOTE_HOST),
        U("super", "move", "Bull charges a long way in the aimed direction", "confirmed", OLD_NOTE_HOST),
        U("super", "push", "enemies in the charge path are knocked back", "single-source", OLD_NOTE_HOST),
        U("super", "slow", "enemies near the end of the charge are slowed", "confirmed", OLD_NOTE_HOST),
    ], unprobed=[
        "super destroys walls and obstacles in its path",
        "shotgun full damage only at point blank (all shells hit)",
        "a stun cancels the charge, knockback does not",
        "charge crosses water but cannot end in it",
        "super charges from damage taken (tank trait)",
    ]),
    "ShieldTank": B("Buster", "ranged", [
        T("attack", "damage", "light cone hurts the target", "confirmed"),
    ], unprobed=[
        "super: frontal barrier 3 s blocks and reflects enemy projectiles",
        "super hurts enemies only by reflected shots (needs enemy fire)",
        "attack cone pierces every enemy in it",
        "attack damage falls off with distance",
        "Buster moves slower while the barrier is up; attacking cancels it",
        "super charges from allies within 3 tiles",
    ]),
    "RopeDude": B("Buzz", "ranged", [
        T("attack", "damage", "sound waves hurt the target", "confirmed"),
        T("super", "move", "torpedo hits the enemy and pulls Buzz to it", "confirmed"),
        W("super", "stun", "enemies near the landing are stunned", "confirmed", "stun radius 2 tiles not 2.33, minimum stun 0.5 s not 0.6 s (superfix guesses)"),
    ], unprobed=[
        "super grapples to a wall it hits (escape)",
        "pull follows a moving hooked enemy (sim pulls to the hit point)",
        "longer pull gives a longer stun",
        "super does no damage; a miss does nothing",
        "attack waves pierce enemies",
        "super charges from enemies within 6 tiles",
    ]),
    "SnakeOil": B("Byron", "ranged", [
        T("attack", "damage", "dart poisons the target over time", "confirmed"),
        T("super", "damage", "vial burst hurts enemies where it lands", "confirmed"),
    ], unprobed=[
        "dart hits the first character; heals a teammate over time",
        "super vial is lobbed over walls",
        "super burst heals teammates in the area",
        "dart poison and heal stack",
    ]),
    "Tracker": B("Rey", "ranged", [   # bsrl-sim #31: in the tables once `python -m v70_port` ran (newbrawl_nov.c)
        T("attack", "damage", "his shot hurts the first enemy hit", "confirmed"),
        T("super", "damage", "after the channel, homing shots hurt every visible enemy in range", "confirmed"),
    ], unprobed=[
        "aiming on an enemy for 1.1 s fills its mark: the shot deals up to double (newbrawl_check2)",
        "the super channel shields him 30 % and marks every enemy in sight; pressing again fires early (newbrawl_check2)",
        "he cannot attack while the super channels (single source)",
        "his shot heals Ruby on his team; moving the same way as her speeds both (newbrawl_check2)",
    ]),
    "Whirlwind": B("Carl", "ranged", [
        T("attack", "damage", "pickaxe hurts the target", "confirmed"),
        T("super", "damage", "spin hurts enemies Carl touches", "confirmed"),
    ], unprobed=[
        "super: Carl steers the spin at double speed for 3 s",
        "pickaxe pierces and hits going out and coming back",
        "pickaxe return passes walls; a wall turns it early",
        "stun, knockback or pull ends the spin (sim unknown)",
    ]),
    "Cocooner": B("Charlie", "ranged", [
        T("attack", "damage", "yo-yo hurts the first enemy hit", "confirmed"),
        U("super", "stun", "enemy hit is wrapped in a cocoon and cannot act", "confirmed", "whether the victim is really disabled inside the cocoon is not measured"),
        T("super", "summon", "super spawns a cocoon character with its own HP", "confirmed"),
    ], unprobed=[
        "yo-yo returns piercing and through walls, can hit again",
        "cocoon blocks shots; the victim's team must break it",
        "cocoon decays by itself in about 5 s",
        "super does no damage",
    ]),
    "Jester": B("Chester", "ranged", [
        T("attack", "damage", "bells hurt the target", "confirmed"),
        T("super", "damage", "rolled candy super hurts the target", "confirmed"),
    ], unprobed=[
        "super is a random one of five candies each charge, never the same twice in a row (chester_check)",
        "Candy Popper is lobbed over walls and breaks walls (chester_check)",
        "Salmiakki: piercing cone that poisons (chester_check)",
        "attack cycles 1, 2, 3, 4 bells per shot (chester_check)",
        "sim obs marks Chester melee (two-projectile weapon list)",
        rolled("push", "Candy Popper, one of the super's random kinds"),
        rolled("area", "Candy Popper's explosion and Pop Rocks' zone, random kinds", them=True),
        rolled("stun"), rolled("heal"), rolled("slow"),
    ]),
    "Conductor": B("Chuck", "ranged", [
        T("attack", "damage", "steam cloud hurts the target", "confirmed"),
        T("super", "damage", "thrown Post hurts enemies where it lands", "confirmed"),
    ], unprobed=[
        "super with a Post in sight dashes Chuck along the rail (sim missing)",
        "super places up to 3 Posts",
        "Post landing knockback removed live Sep 2026 (sim still pushes)",
        "attack steam pierces every enemy in its path",
        "live: match starts with a full super and 4 super charges",
    ]),
    "Crab": B("Clancy", "ranged", [
        T("attack", "damage", "bullets hurt the target", "confirmed"),
        T("super", "damage", "bullet torrent hurts the target", "confirmed"),
    ], unprobed=[
        "three stages powered by tokens from hits of the attack and the super (clancy_check)",
        "stage 2 super reaches further, stage 3 hits harder (clancy_check)",
        "stage 3 attack adds two diagonal bullets (clancy_check)",
        "super damage is higher at far range than up close (clancy_check)",
    ]),
    "Percenter": B("Colette", "ranged", [
        T("attack", "damage", "shot hurts the target", "confirmed"),
        W("super", "damage", "dash hurts enemies on its path", "confirmed", "sim deals flat 4400 once per enemy; live 22 % of max HP per pass, out and back"),
        T("super", "move", "Colette dashes out and back to her start", "confirmed"),
    ], unprobed=[
        "attack takes a share of the target's current HP",
        "super hits each enemy going out and again coming back (sim once)",
        "super damage is a share of the target's max HP",
        "super dash crosses water",
    ]),
    "Gunslinger": B("Colt", "ranged", [
        T("attack", "damage", "six bullets hurt the target", "confirmed"),
        T("super", "damage", "bullet storm hurts the target", "confirmed"),
    ], unprobed=[
        "super bullets pierce enemies",
        "super bullets break the walls they hit (sim unknown)",
        "knockback, pull or stun cancels the super",
    ]),
    "Duelist": B("Cordelius", "ranged", [
        T("attack", "damage", "two mushrooms hurt the target", "confirmed"),
    ], unprobed=[
        "super mushroom flies through walls; a hit takes both to the Shadow Realm 8 s",
        "in the realm both are cut off from everyone else (sim unknown)",
        "Cordelius moves and reloads faster in the realm (sim unknown)",
        "super does no damage; a miss does nothing",
        "super charges from enemies within 6 tiles",
    ]),
    "Attractor": B("Cosmo", "ranged", [   # bsrl-sim #31: in the tables once `python -m v70_port` ran (newbrawl.c)
        T("attack", "damage", "three orbiting projectiles hurt the enemy they reach", "confirmed"),
        T("super", "damage", "magnet shot hurts the enemy it hits", "confirmed"),
        T("super", "area", "the enemy hit carries a magnet area that follows it", "confirmed"),
    ], unprobed=[
        "orbiters spread and hit harder the farther they fly, 25 % near to 100 % (newbrawl_check)",
        "magnet makes Cosmo's and his teammates' shots home onto the marked enemy (newbrawl_check)",
        "the carrier shot passes walls and enemies; the orbiters stop at the first one",
        "Ammo Attractor's 2 ammo back on a super hit, Precession, gadgets (not ported)",
    ]),
    "Crow": B("Crow", "ranged", [
        T("attack", "damage", "daggers poison and hurt the target", "confirmed"),
        T("super", "damage", "dagger rings at take-off and landing hurt enemies", "confirmed"),
        T("super", "move", "Crow leaps to the aimed point", "single-source"),
    ], unprobed=[
        "daggers cut the target's healing by half",
        "leap goes over walls",
        "immune to damage in the air except over time (sim unknown)",
        "super daggers poison like the main attack (sim unknown)",
    ]),
    "Gladiator": B("Damian", "melee", [
        T("attack", "damage", "short piercing punches hurt the enemy", "confirmed"),
        T("super", "damage", "speaker ring bounce damages enemies touching it", "confirmed"),
        T("super", "area", "landing makes a speaker ring zone that traps enemies", "confirmed"),
        T("super", "move", "leaps to the aimed spot", "confirmed"),
    ], unprobed=[
        "3rd hit after 2 punches is a fire kick: knockback and burn (sim swap unknown)",
        "burning target explodes and spreads fire to nearby enemies (sim probably missing)",
        "ring bounces enemies back to the centre; nobody can cross it",
        "speakers can be shot (sim: no speaker HP; a speaker does break after a bounce, damian_check)",
        "untargetable while airborne during the leap",
        "super charges only from damage taken",
    ]),
    "BarrelBot": B("Darryl", "ranged", [
        T("attack", "damage", "two shotgun blasts of shells hurt the enemy", "confirmed"),
        T("super", "damage", "roll damages enemies it rolls through", "confirmed"),
        T("super", "move", "rolls in a straight line at max range", "confirmed"),
        T("super", "push", "roll knocks back enemies it hits", "confirmed"),
    ], unprobed=[
        "super refills by itself over about 30 s",
        "roll bounces off walls (sim unknown)",
        "roll crosses water and breaks decorations (sim unknown)",
        "shells stop on the first enemy, more land up close",
    ]),
    "Reviver": B("Doug", "melee", [
        T("attack", "damage", "ring around Doug hurts enemies inside", "confirmed"),
    ], unprobed=[
        "attack ring heals teammates inside for half its damage, the heal charges his super (doug_check)",
        "super: hot dog homes to a teammate, who comes back at full HP if killed within 2 s (doug_check)",
        "super on himself buffs Doug with the revive (sim: the hot dog cannot target Doug)",
        "super flies over walls",
        "attack is not aimed and can be used while moving",
    ]),
    "DragonRider": B("Draco", "ranged", [
        T("attack", "damage", "lance thrust hurts the enemy", "confirmed"),
    ], unprobed=[
        "lance pierces every enemy on its line",
        "lance tip (outer part of range) deals double damage (draco_check)",
        "mounted: hold-to-fire flame cone, damage per volley (draco_check: 4 x 70 at power 1, the table's; live +45 % since Nov 2026)",
        "mounted: faster and takes less damage (draco_check: the table's 20 %, live 25 % since Nov 2026)",
        "mount lasts 10 s, a recast restarts it (draco_check)",
        "mount refunds half the lance ammo (sim: full)",
        "super charges from damage taken, full from 2.4x max HP (draco_check)",
        "mounts the dragon (same character; status_check scene 5 checks the mount and weapon swap)",
    ]),
    "TntDude": B("Dynamike", "thrown", [
        U("attack", "damage", "two dynamite sticks explode on the enemy", "single-source", OLDER_NOTE),
        U("super", "damage", "barrel blast damages enemies in its radius", "single-source", OLDER_NOTE),
        U("super", "push", "barrel blast knocks survivors back", "single-source", OLDER_NOTE),
    ], unprobed=[
        "sticks and barrel are lobbed over walls",
        "sticks and barrel explode after a fuse delay from the throw",
        "barrel blast destroys walls, bushes and boxes",
        "sticks spread wider the farther he throws",
        "super hit on 2 enemies recharges a whole super",
    ]),
    "Enrager": B("Edgar", "melee", [
        U("attack", "damage", "two quick scarf punches hurt the enemy", "single-source", OLDER_NOTE),
        U("attack", "heal", "each punch heals Edgar part of the damage", "single-source", OLDER_NOTE),
        U("super", "move", "jumps to the aimed landing point", "single-source", OLDER_NOTE),
    ], unprobed=[
        "jump passes over walls and water",
        "immune to direct damage while airborne",
        "speed boost for a while after landing",
        "super charges by itself over about 30 s",
        "punches pierce",
    ]),
    "Luchador": B("El Primo", "melee", [
        T("attack", "damage", "flurry of punches hurts the enemy", "confirmed"),
        T("super", "damage", "landing damages enemies around him", "confirmed"),
        T("super", "move", "leaps to the aimed point", "confirmed"),
        T("super", "push", "landing knocks back enemies around him", "confirmed"),
    ], unprobed=[
        "punches pierce and hit every enemy in their lane",
        "leap goes over walls and water",
        "landing destroys obstacles around him (sim radius is a guess)",
        "super also charges from damage taken (sim unknown)",
    ]),
    "Mummy": B("Emz", "ranged", [
        T("attack", "damage", "slow spray cloud hurts the enemy", "confirmed"),
        T("super", "damage", "cloud damages enemies inside every second", "confirmed"),
        T("super", "area", "cloud zone around Emz that moves with her", "confirmed"),
        U("super", "slow", "cloud slows enemies inside", "confirmed", "slow is a status of the area via libg, not measured"),
    ], unprobed=[
        "spray pierces and lingers near the end of its range",
        "spray does more damage far away (more ticks), little up close",
        "each target is hit by only one of the 5 spray projectiles",
        "she keeps moving and attacking while the cloud runs",
    ]),
    "Flea": B("Eve", "ranged", [
        T("attack", "damage", "three eggs in a row hurt the enemy", "confirmed"),
        T("super", "summon", "lobbed big egg lands as a unit with its own HP", "confirmed"),
    ], unprobed=[
        "super egg is lobbed over walls",
        "egg hatches hatchlings after 5 s that chase and poison enemies (sim unknown)",
        "hatchlings per super: sim 3, live 4",
        "egg destroyed before hatching spawns nothing (sim unknown)",
        "eggs grow bigger and stronger, biggest last",
        "Eve moves and attacks on water",
    ]),
    "KickerDude": B("Fang", "melee", [
        T("attack", "damage", "short kick hurts the enemy", "confirmed"),
        T("super", "damage", "dash kicks the enemy it reaches", "confirmed"),
        T("super", "move", "dashes forward the full range", "confirmed"),
    ], unprobed=[
        "kick that misses throws the shoe further for a quarter damage",
        "super kick chains to up to 4 enemies within 7 tiles (sim missing)",
        "super dash stops at walls",
        "sim super hits every enemy near the dash lane, live only the kick target",
    ]),
    "Chronomancer": B("Finx", "ranged", [
        T("attack", "damage", "three straight shots hurt the enemy", "confirmed"),
        T("super", "area", "lobbed time field zone stays on the ground", "confirmed"),
    ], unprobed=[
        "time field slows enemy shots and speeds own shots (sim unmeasured)",
        "Finx's shots through the field deal extra damage",
        "super is lobbed over walls",
        "obs marks his attack as melee with no projectile speed (bug)",
        "side shots deal half the centre shot's damage",
    ]),
    "HammerDude": B("Frank", "ranged", [
        T("attack", "damage", "hammer shockwave cone hurts the enemy", "confirmed"),
        T("super", "damage", "bigger shockwave damages enemies in the cone", "confirmed"),
        T("super", "stun", "enemies hit by the super are stunned", "confirmed"),
    ], unprobed=[
        "long windup standing still before each swing",
        "stun or knockback during the windup cancels the swing (sim unknown)",
        "shockwaves pierce and hit every enemy in the cone",
        "super destroys walls and bushes it passes",
        "super also charges from damage taken",
    ]),
    "Blower": B("Gale", "ranged", [
        T("attack", "damage", "wall of snowballs hurts the enemy", "confirmed"),
        T("super", "damage", "wide gust damages enemies it touches", "confirmed"),
        T("super", "push", "gust pushes enemies back", "confirmed"),
    ], unprobed=[
        "snowballs fly side by side as a wall, not a cone",
        "gust passes through walls and enemies",
        "an enemy takes gust damage once even if several parts touch it",
        "Gale is not pushed back by his own gust",
    ]),
    "HookDude": B("Gene", "ranged", [
        T("attack", "damage", "slow ball hurts the enemy on a direct hit", "confirmed"),
        U("super", "pull", "magic hand pulls the grabbed enemy back to Gene", "confirmed", "client GrapplesEnemy flag only, no host code for Gene; needs a measurement"),
    ], unprobed=[
        "ball that misses splits into 6 pieces flying on in a cone",
        "magic hand passes through walls and obstacles",
        "pulled enemy breaks obstacles on the way back",
        "super deals no damage by itself",
    ]),
    "Daredevil": B("Gigi", "melee", [
        T("attack", "damage", "spin hits enemies in a circle around her", "confirmed"),
        T("super", "damage", "super hits enemies near the spot she leaves when she blinks back", "confirmed"),
        T("super", "move", "blinks to the aimed spot after a short charge-up", "confirmed"),
    ], unprobed=[
        "super recast within a 3 s window returns her to the start and does the hit, after it the super is spent (gigi_check)",
        "blink goes over walls",
        "each spin gives her a stacking speed boost (gigi_check: faster walk while spinning)",
        "hit rate of the spin speeds up as ammo drains",
        "trait: enemy shots passing near her charge her super (gigi_check measures it: none, open; no host code spawns her area)",
    ]),
    "Mender": B("Glowy", "ranged", [
        T("attack", "damage", "beam hit damages the enemy and tethers it", "confirmed"),
        T("super", "damage", "wide cone of piercing shots damages each enemy once", "confirmed"),
        T("super", "slow", "enemies hit (not facing him) are slowed", "single-source"),
    ], unprobed=[
        "enemy tether deals damage over time (glowy_check)",
        "teammate tether heals over time, the beam does not hurt teammates (glowy_check)",
        "tether breaks out of range or behind a wall for a while (glowy_check)",
        "super fears enemies facing him: they run away and cannot attack",
        "super shots pierce enemies",
    ]),
    "DoorMan": B("Gray", "ranged", [
        T("attack", "damage", "single thin fast shot damages the enemy", "confirmed"),
        T("super", "move", "casting the doors moves Gray to the far door at once", "single-source"),
    ], unprobed=[
        "teammates stepping on a door come out at the other door (gray_check)",
        "door move crosses walls",
        "doors have stand delay, reuse cooldown and first-use delay (gray_check: 1 s, 1 s on, 3 s, 5 s; fandom's numbers)",
        "enemies standing on a door turn it on but are not moved (gray_check; fandom's tip: not in Solo Showdown, open)",
        "New Perspective heals 20 % of max hp at each door use, the cast too (gray_check)",
    ]),
    "AssaultShotgun": B("Griff", "ranged", [
        T("attack", "damage", "three salvos of coins in a cone damage the enemy", "confirmed"),
        T("super", "damage", "fan of banknotes damages the enemy", "confirmed"),
    ], unprobed=[
        "super notes pierce and fly back to Griff, can hit an enemy twice",
        "super damage grows with distance (half at point blank)",
        "observation marks Griff melee with projectile speed 0 (host bug)",
        "coins stop on the first enemy and on walls",
    ]),
    "CrossBomber": B("Grom", "thrown", [
        T("attack", "damage", "lobbed bomb damages the enemy where it lands", "confirmed"),
        T("super", "damage", "lobbed big bomb damages the enemy", "single-source"),
        U("super", "push", "super knocks enemies back", "single-source", "push lives in the area row, not on the card; not measured"),
    ], unprobed=[
        "attack and super lob over walls",
        "bomb bursts into a + of piercing shrapnel (sim may rotate it with aim)",
        "an enemy takes only one shrapnel piece",
        "super destroys walls (normal super in sim: unknown)",
        "super range: sim longer than the old wiki value",
    ]),
    "SoulCollector": B("Gus", "ranged", [
        T("attack", "damage", "single long-range balloon damages the enemy", "confirmed"),
        U("super", "push", "super landing pushes nearby enemies away", "confirmed", "pushback object on the card; push size not measured"),
    ], unprobed=[
        "super gives a teammate (or Gus on a tap) a decaying shield",
        "super flies over walls",
        "hits fill a meter that drops a spirit; walking over it heals (sim partial)",
        "uncollected spirits stay on the map (cap 3 live vs 10 in sim)",
    ]),
    "FishTank": B("Hank", "melee", [
        U("attack", "damage", "balloon pops as an area blast in front of him", "confirmed", "how the bot's one-step fire holds or releases the charge is not documented; needs a probe"),
        T("super", "damage", "six torpedoes fly out in a star and damage enemies", "confirmed"),
    ], unprobed=[
        "hold to grow the balloon for full damage (charging up)",
        "blast reaches through walls",
        "knockback, pull or stun cancels the charge",
        "torpedo star does not turn with Hank in the sim (live unknown)",
        "close enemies can take several torpedoes",
        "super heals Hank (the super round's pre-damage missed him, so heal is untestable there)",
    ]),
    "Driller": B("Jacky", "melee", [
        T("attack", "damage", "ground ring around her damages enemies inside", "confirmed"),
        T("super", "pull", "super pulls nearby enemies toward her", "confirmed"),
    ], unprobed=[
        "attack hits enemies behind walls",
        "enemies already very close are knocked back slightly by the super",
        "pull goes to where she stood at activation (sim area may follow her)",
        "pull radius: sim larger than the old wiki value",
        "her ammo does not reload during the super",
    ]),
    "Alternator": B("Jae-Yong", "ranged", [
        T("attack", "damage", "wide piercing shot damages the enemy", "confirmed"),
        U("attack", "area", "work-mode shot leaves a speed trail on the ground", "confirmed", "likely has it (superfix rebuilds the trail areas); not measured"),
        T("super", "heal", "switching to party mode heals him and mates nearby", "confirmed"),
    ], unprobed=[
        "super swaps attack and next super between work and party modes (sim probably never swaps)",
        "party-mode shot heals mates it passes through",
        "work-mode super burst speeds him and mates up",
        "shot pierces every character",
        "super charges by itself over time",
    ]),
    "JetpackGirl": B("Janet", "ranged", [
        T("attack", "damage", "piercing shockwave damages the enemy", "confirmed"),
        T("super", "damage", "bombs dropped during the flight damage enemies", "confirmed"),
        U("super", "move", "she flies at boosted speed for several seconds", "single-source", "notes say she walks under joystick during super; no flight code found for her"),
    ], unprobed=[
        "immune to damage while flying (sim unknown)",
        "flies over walls and water (sim unknown)",
        "flight is steered with the joystick",
        "held aim narrows the spread and extends the range (focus)",
        "attack shots pierce enemies",
    ]),
    "Mechanic": B("Jessie", "ranged", [
        T("attack", "damage", "orb shot damages the enemy", "confirmed"),
        T("super", "damage", "turret auto-shoots the nearest enemy", "confirmed"),
        T("super", "summon", "thrown turret lands and stays as a stationary unit", "confirmed"),
    ], unprobed=[
        "orb bounces to the nearest other enemy, up to three in total, less each bounce",
        "bounces find enemies behind walls and in bushes",
        "turret is lobbed over walls",
        "turret ignores enemies in bushes or invisible",
        "a new turret replaces the old one",
    ]),
    "Voodoo": B("Juju", "thrown", [
        T("attack", "damage", "lobbed toy explodes in an area and damages the enemy", "confirmed"),
        T("super", "damage", "Gris-Gris walks to the nearest enemy and fires needles", "single-source"),
        T("super", "summon", "Gris-Gris spawns where the doll head lands", "confirmed"),
    ], unprobed=[
        "terrain picks the attack: ground more damage, bush longer range, water slows (sim unknown)",
        "attack and super lob over walls",
        "attack cooldown resets on terrain change",
        "Gris-Gris can spawn on and walk over water",
        "Gris-Gris follows Juju when no enemy",
    ]),
    "Geisha": B("Kaze", "melee", [
        T("attack", "damage", "dash strike hurts the enemy in front", "confirmed"),
        T("attack", "move", "attack is a short dash before the strike", "confirmed"),
        T("super", "damage", "storm damages enemies at its edge", "confirmed"),
        T("super", "area", "lobbed fan opens a storm ring on the ground", "confirmed"),
    ], unprobed=[
        "hitting the Strike Spot deals double damage and moves the spot (sim unknown)",
        "storm blinds enemies inside, they cannot see out (sim missing)",
        "storm centre is safe, only the edge ring hurts",
        "fan is lobbed over walls",
        "sim dash may also hit enemies on its path as well as the end strike (unmeasured)",
        "Ninja form (knives, marking dash super) needs the form-switch gadget",
    ]),
    "Samurai": B("Kenji", "melee", [
        T("attack", "damage", "dash and slash hurt the enemy in front", "confirmed"),
        U("attack", "heal", "heals himself for a share of the damage dealt", "single-source", "lifesteal trait is client data; the heal is unmeasured"),
        T("attack", "move", "every other attack is a short forward dash", "confirmed"),
        W("super", "damage", "cross slash at the landing spot hurts enemies there", "confirmed", "centre hit once, not by both slashes; slash length and width are host guesses"),
        U("super", "move", "Kenji dashes to the fish, then returns to his start", "confirmed", "where Kenji is during and after the super is unmeasured"),
    ], unprobed=[
        "attacks alternate dash then wide slash (second press)",
        "fish is lobbed over walls",
        "invulnerable and cleansed while the super runs (sim shield unmeasured)",
        "a wall cuts the attack dash short (sim unknown)",
    ]),
    "Attacher": B("Kit", "melee", [
        T("attack", "damage", "claw cone hurts the enemy in front", "confirmed"),
        T("super", "damage", "landing on an enemy hurts it, then damage ticks while riding", "confirmed"),
        T("super", "move", "Kit leaps to the aimed spot", "confirmed"),
        W("super", "stun", "landing on an enemy stuns it", "confirmed", "normal super does not stun enemies (superfix stuns only when hypercharged)"),
    ], unprobed=[
        "super on a teammate: rides 8 s and heals them (sim 20 s, flat heal)",
        "yarn balls lob over walls while riding a teammate",
        "super charges by itself over time",
        "while attached the super is a short second jump (sim unknown)",
    ]),
    "Twins": B("Larry & Lawrie", "thrown", [
        T("attack", "damage", "ticket bundle explodes on the enemy", "confirmed"),
        T("super", "damage", "Lawrie shoots the nearest enemy with shotgun waves", "single-source"),
        T("super", "summon", "signal spawns Lawrie, a twin with his own HP", "confirmed"),
    ], unprobed=[
        "bundle explodes twice, small blast then a bigger one (sim unknown)",
        "bundle and signal are lobbed over walls",
        "Lawrie alternates 3- and 5-plug waves (sim may fire 3 only)",
        "Lawrie stays near Larry and follows him with no target",
        "a new super replaces the old Lawrie",
    ]),
    "Ninja": B("Leon", "ranged", [
        T("attack", "damage", "spinner blades hurt the enemy hit", "confirmed"),
    ], unprobed=[
        "super: invisible 6 s, seen by enemies only within 4 tiles",
        "attacking ends the invisibility",
        "taking damage briefly reveals him (sim missing)",
        "sim rewards and native bots ignore his invisibility",
        "blades do full damage up close and fall off with distance",
        "blades sweep a cone one after another",
    ]),
    "Ambusher": B("Lily", "ranged", [
        T("attack", "damage", "short wide stab hurts the enemy in front", "confirmed"),
        T("super", "damage", "seed hit hurts the enemy", "confirmed"),
        U("super", "move", "on a hit Lily teleports behind the enemy", "confirmed", "teleport unmeasured (likely libg projectile-hit code; audit checks damage only)"),
    ], unprobed=[
        "stab pierces several enemies",
        "super charges by itself while an enemy is near (sim rate a guess)",
        "seed that misses flies to max range and does nothing",
    ]),
    "Duplicator": B("Lola", "ranged", [
        T("attack", "damage", "burst of jewels hurts the enemy", "confirmed"),
        T("super", "summon", "lobbed Ego lands as a copy with its own HP", "confirmed"),
    ], unprobed=[
        "Ego mirrors her moves and fires when she fires (sim unmeasured)",
        "Ego deals less damage within a few tiles of Lola (sim unknown)",
        "Ego is lobbed over walls",
        "Ego may stop at walls in the sim (live fix after the build)",
    ]),
    "IceDude": B("Lou", "ranged", [
        T("attack", "damage", "snow cones hurt the enemy", "confirmed"),
        T("super", "damage", "enemies in the pool take small damage", "confirmed"),
        T("super", "area", "lobbed can leaves a slippery syrup pool", "confirmed"),
    ], unprobed=[
        "each cone fills a freeze meter; 7 cones freeze the target (needs several attacks)",
        "standing in the pool freezes enemies after about 7 s (longer than the probe)",
        "enemies slip and slide in the pool (sim missing)",
        "can is lobbed over walls",
        "freeze meter is cleared after 3 s in the sim, live decays slowly",
    ]),
    "Morningstar": B("Lumi", "ranged", [
        T("attack", "damage", "thrown morning star hurts enemies it passes", "confirmed"),
        T("super", "damage", "three growing slams in a line hurt enemies", "confirmed"),
        T("super", "stun", "last slam roots enemies inside it", "confirmed"),
    ], unprobed=[
        "stars pierce enemies and stay on the ground",
        "second press recalls both stars, hitting enemies on the way back",
        "no ammo back until the stars are recalled",
        "slams pass through walls",
    ]),
    "Maisie": B("Maisie", "ranged", [
        T("attack", "damage", "rocket hurts the enemy hit", "confirmed"),
        T("super", "damage", "shockwave around Maisie hurts enemies inside", "confirmed"),
        T("super", "push", "shockwave knocks enemies away from her", "confirmed"),
    ], unprobed=[
        "rocket starts slow and speeds up with distance",
        "stun or knockback during the super windup cancels it (sim unknown)",
        "shockwave goes through walls",
        "a super hit refunds much of the next super (sim unmeasured)",
    ]),
    "Beamer": B("Mandy", "ranged", [
        T("attack", "damage", "candy shot hurts the enemy hit", "confirmed"),
        T("super", "damage", "long beam hurts every enemy on the line", "confirmed"),
    ], unprobed=[
        "standing still builds Focus, which extends attack range (sim unknown)",
        "focused candies fly faster (live after the build; sim missing)",
        "beam pierces enemies and passes walls to max range",
        "super has a windup before the beam",
    ]),
    "Speedy": B("Max", "ranged", [
        T("attack", "damage", "stream of bullets hurts the enemy", "confirmed"),
        T("super", "area", "speed-boost area around Max", "confirmed"),
    ], unprobed=[
        "super speeds up Max and nearby teammates for 4 s",
        "teammates keep the boost after leaving the area",
        "super charges while she moves",
        "super deals no damage",
    ]),
    "Meeple": B("Meeple", "ranged", [
        T("attack", "damage", "shot hurts the enemy hit", "confirmed"),
        T("super", "area", "lobbed super leaves a zone where team shots pierce walls", "confirmed"),
    ], unprobed=[
        "shot homes slightly toward the nearest enemy",
        "shots from inside the zone pass walls (meeple_check)",
        "super is lobbed over walls",
        "super deals no damage by itself",
    ]),
    "MechaDude": B("Meg", "ranged", [
        T("attack", "damage", "bolts hurt the enemy", "confirmed"),
        T("super", "damage", "Mecha swing hurts enemies in front", "confirmed"),
    ], unprobed=[
        "she starts in the Mecha; when it breaks she pops out as small Meg",
        "small Meg's super turns her into the Mecha (needs the Mecha broken first)",
        "Mecha entry explosion damages and pushes nearby enemies (small form only)",
        "Mecha swing is wide and pierces",
        "charged Mecha super is lost when the Mecha breaks",
        "small Meg's super channel is cancelled by stun or knockback",
    ]),
    "AxeJuggler": B("Melodie", "ranged", [
        T("attack", "damage", "shot hurts the enemy hit", "confirmed"),
        T("super", "move", "super dashes her forward", "confirmed"),
    ], unprobed=[
        "a hit adds a note that orbits her and hurts enemies it passes (up to 3)",
        "a miss removes one orbiting note (sim unknown)",
        "super gives three separate dashes (sim count unknown; second press)",
        "dashes deal no damage; notes do",
        "notes vanish after a few seconds (sim unknown)",
    ]),
    "Leaper": B("Mico", "melee", [
        U("attack", "damage", "jump lands and hits every enemy around the landing spot", "confirmed", JUMP_ATTACK),
        U("attack", "move", "attack jumps him to the aimed spot", "confirmed", JUMP_ATTACK),
        U("super", "damage", "super landing damages enemies around him", "single-source", "landing not measured; super range is 0 in the table"),
        U("super", "move", "after a short delay he flies out of frame and lands elsewhere", "confirmed", "sim models FlyJump as walking to the target after the cast; reach unmeasured"),
        U("super", "push", "super landing knocks enemies back", "single-source", "landing knockback not measured in the sim"),
    ], unprobed=[
        "immune to damage while airborne (attack jump and super flight)",
        "attack jump crosses walls and water",
        "super landing is steered for up to 6 s (steering)",
        "super is cancelled by stun, pull or knockback during its 1 s delay",
        "each jump costs one ammo bar with a slow reload",
    ]),
    "Dancer": B("Mina", "ranged", [
        T("attack", "damage", "combo step shot damages the enemy", "confirmed"),
        T("super", "damage", "hurricane damages enemies it passes", "confirmed"),
        U("super", "stun", "hurricane knocks enemies into the air so they cannot move", "confirmed", "whether the host plays the knock-up (PushbackType 4) is unknown"),
    ], unprobed=[
        "attack is a 3-step combo, each step shorter and stronger (repeated presses)",
        "combo resets to step 1 if she waits too long",
        "step 3 wide fan pierces, each enemy hit once",
        "knock-up cancels supers that are winding up",
        "hurricane passes through enemies, hitting each once",
    ]),
    "Digger": B("Moe", "ranged", [
        T("attack", "damage", "thrown stone damages the enemy it hits", "confirmed"),
        W("super", "damage", "dive hits enemies on its path and around where he surfaces", "confirmed", "no path damage (env.c skips type 22 contact hits); only the surfacing area hits"),
        T("super", "change", "after surfacing he turns into the Driller form", "single-source"),
        T("super", "move", "dives underground toward the aim and surfaces there", "confirmed"),
        T("super", "push", "surfacing knocks nearby enemies back", "confirmed"),
    ], unprobed=[
        "untouchable while underground",
        "dive goes straight through obstacles (sim routes round walls)",
        "stone splits into 4 rocks on a hit, wall or max range",
        "surfacing hit reaches enemies behind walls",
        "Driller super bails out back to normal form (second press)",
        "Driller drill is a short piercing attack that drains ammo",
    ]),
    "Undertaker": B("Mortis", "melee", [
        U("attack", "damage", "dash damages every enemy it passes through", "confirmed", "dash hit width not checked in the sim"),
        U("attack", "move", "attack dashes him forward in the aimed direction", "confirmed", "dash and long dash need a sim check"),
        U("super", "damage", "bats damage enemy brawlers along their path", "confirmed", "super damage needs a sim check against the tables"),
    ], unprobed=[
        "dash pierces and a wall cuts it short",
        "dash 2 tiles longer after not attacking for a while (charging up)",
        "bats pass through walls",
        "bats heal only on enemy brawlers hit; nothing on a miss or a box",
        "super heals Mortis by the damage it deals (seen in 1 of 4 runs: pre-damaged Mortis hit for 1800 and healed 0 in the others; needs a longer watch)",
    ]),
    "SpawnerDude": B("Mr. P", "ranged", [
        T("attack", "damage", "suitcase hits the enemy, then explodes after a short bounce", "confirmed"),
        T("super", "summon", "base lands and sends out a robo-porter", "confirmed"),
    ], unprobed=[
        "suitcase bounces over walls and explodes behind cover",
        "base is lobbed over walls",
        "a new porter comes 4 s after the last one dies",
        "one base at a time; a new super replaces it",
        "porter's robots hurt enemies (they attack after the super round's watch ends; summon is tested)",
    ]),
    "Redirecter": B("Najia", "ranged", [
        T("attack", "damage", "jar hits damage the enemy", "confirmed"),
        U("super", "damage", "snakes strike enemy brawlers and poison them", "confirmed", "snake strike not measured; explode-only-on-strike change not verified"),
        T("super", "summon", "three jars release snakes that hunt enemies", "confirmed"),
    ], unprobed=[
        "jar pierces enemies",
        "second press releases the snake toward a new aim (redirect)",
        "hits poison and the poison stacks (damage over time)",
        "super jars are lobbed over walls",
        "snakes find enemies hidden in bushes",
        "snakes lose HP each second and expire",
    ]),
    "Controller": B("Nani", "ranged", [
        T("attack", "damage", "converging orbs damage the enemy", "confirmed"),
        T("super", "damage", "Peep explodes on contact and damages the area", "confirmed"),
        T("super", "push", "Peep's explosion knocks enemies back", "single-source"),
    ], unprobed=[
        "orbs converge: all three hit only near the aimed distance",
        "Peep is steered by the player's joystick, straight without it; a steered Peep hits an enemy off the line (nani_check)",
        "Peep's explosion breaks walls",
        "Nani stands still while steering Peep (nani_check)",
    ]),
    "Shaman": B("Nita", "ranged", [
        T("attack", "damage", "shockwave damages the enemy", "confirmed"),
        T("super", "damage", "bear swipes damage the enemy", "confirmed"),
        T("super", "summon", "thrown bear spawns and hunts the nearest enemy", "confirmed"),
    ], unprobed=[
        "shockwave pierces every enemy in its line",
        "bear is lobbed over walls",
        "bear hits charge Nita's next super",
        "bear finds and reveals enemies in bushes",
        "bear returns to Nita when no enemies remain",
    ]),
    "KatanaKid": B("Nori", "melee", [
        T("attack", "damage", "wide slash damages the enemy in front", "confirmed"),
        W("super", "damage", "bursts out of the water and hits the area after a delay", "confirmed", "jump path also deals contact damage (env.c); live hits only at the burst"),
        T("super", "move", "super jumps him to the aimed spot", "confirmed"),
    ], unprobed=[
        "hold to charge a rod cast that pulls him to a wall or brawler (sim missing)",
        "max-charge cast jumps him over walls (charging up)",
        "hidden and untouchable under water during the super",
        "main-attack hits catch fish that grow the super's size and damage",
        "super jump goes straight over walls",
    ]),
    "Skater": B("Ollie", "ranged", [
        T("attack", "damage", "twin soundwaves damage the enemy", "confirmed"),
        T("super", "damage", "landing blast damages enemies around him", "confirmed"),
        T("super", "move", "super dashes him forward before the landing", "confirmed"),
    ], unprobed=[
        "super hypnotizes nearby enemies: they walk toward him for 2.5 s",
        "cannot attack during the landing wind-up (sim can still shoot)",
        "soundwaves pierce enemies",
        "enemies escape the taunt by leaving the ring during the landing",
    ]),
    "Silencer": B("Otis", "ranged", [
        T("attack", "damage", "ink drop burst damages the enemy", "confirmed"),
        T("super", "damage", "starfish grab damages the enemy hit", "confirmed"),
    ], unprobed=[
        "starfish silences the grabbed enemy: it cannot attack for 3 s (sim unverified)",
        "only the near part of the burst lands at long range",
    ]),
    "MinigunDude": B("Pam", "ranged", [
        T("attack", "damage", "shard spray damages the enemy", "confirmed"),
        T("super", "heal", "turret heals Pam while she stands in its circle", "confirmed"),
        T("super", "summon", "healing turret lands and stands with its own HP", "confirmed"),
    ], unprobed=[
        "turret is lobbed over walls",
        "turret heals teammates in its circle",
        "shards spray in a fan; more land up close",
        "one turret at a time; a new one replaces it",
    ]),
    "Cooker": B("Pearl", "ranged", [
        T("attack", "damage", "cookie burst damages the enemy", "confirmed"),
        T("super", "damage", "blast around her damages nearby enemies", "confirmed"),
        T("super", "push", "blast knocks enemies back", "confirmed"),
    ], unprobed=[
        "Heat bar fills over time and raises attack and super damage; each cookie spends Heat (sim has it: pearl_check)",
        "super spends all Heat (sim has it: pearl_check)",
        "super breaks walls and bushes in its radius",
        "super is a self-centred blast with no aim",
    ]),
    "ArtilleryDude": B("Penny", "ranged", [
        T("attack", "damage", "money pouch hurts the first enemy hit", "confirmed"),
        W("super", "summon", "drops a cannon turret with its own HP", "confirmed", "cannon HP 3400 in sim (data hp, never scaled); live 6800 at lvl 11"),
    ], unprobed=[
        "pouch bursts into coins that pierce enemies behind the target",
        "cannon is lobbed over walls",
        "cannonballs fly over walls",
        "a new cannon replaces the old one",
        "cannon turret shoots enemies (it fires after the super round's watch ends; summon is tested)",
        "turret shells leave fire on the ground (it fires after the super round's watch ends)",
    ]),
    "Bulletstorm": B("Pierce", "ranged", [
        T("attack", "damage", "long straight shot hurts the first enemy hit", "confirmed"),
        T("super", "damage", "marked enemies get a homing shot each", "confirmed"),
        T("super", "area", "lobbed marker marks every enemy in an area", "confirmed"),
    ], unprobed=[
        "attack hits drop shells; pickup refills ammo and fires an auto shot (sim unknown)",
        "no timed reload: ammo only from shells or emptying the clip (sim unmeasured)",
        "last ammo in the clip is a bigger critical shot",
        "marked shots home and pass walls",
        "super hits drop shells too",
    ]),
    "Sniper": B("Piper", "ranged", [
        U("attack", "damage", "long narrow bullet hurts the first enemy hit", "confirmed", OLD_NOTE),
        U("super", "move", "jumps to the aimed spot", "confirmed", OLD_NOTE),
    ], unprobed=[
        "attack damage grows with distance (weak up close)",
        "airborne during the jump, immune to direct damage",
        "grenades drop at the take-off point, not the landing",
        "grenades destroy walls",
        "quick-fired jump lands where she took off",
        "grenades dropped at the take-off spot hurt enemies near it (the scene's target stands at the landing)",
        "grenades at the take-off spot knock enemies back (target stands elsewhere)",
    ]),
    "DeadMariachi": B("Poco", "ranged", [
        U("attack", "damage", "wide wave of notes hurts enemies in the cone", "confirmed", OLD_NOTE),
    ], unprobed=[
        "super heals every ally in its cone",
        "super does not damage enemies (only with Screeching Solo)",
        "super wave passes walls and brawlers",
        "attack pierces and hits every enemy in the cone",
        "attack heals allies it passes (older wiki / 2026 rework)",
        "super heals Poco and allies (the super round's pre-damage missed him, so heal is untestable there)",
    ]),
    "Splitter": B("R-T", "ranged", [
        T("attack", "damage", "long shot hurts and marks the first enemy hit", "confirmed"),
    ], unprobed=[
        "mark adds bonus damage to the next hit from anyone (sim not checked)",
        "while split the attack is an aimless ring around head and legs, through walls",
        "second super teleports the head to the legs and heals (second press)",
        "if either part is knocked out R-T is out (sim partial)",
        "legs take reduced damage (sim unknown)",
        "splits into head and legs (shows as a SplitterLegs summon here; charge_check checks the split)",
    ]),
    "TrickshotDude": B("Rico", "ranged", [
        T("attack", "damage", "stream of bullets hurts the first enemy hit", "confirmed"),
        T("super", "damage", "long bullet stream hurts every enemy in its path", "confirmed"),
    ], unprobed=[
        "bullets bounce off walls and gain range",
        "super bullets pierce enemies",
        "super bullets bounce off walls too",
        "super is fired while moving",
    ]),
    "Rosa": B("Rosa", "melee", [
        T("attack", "damage", "three quick punches hurt enemies in front", "confirmed"),
    ], unprobed=[
        "super: shield cutting incoming damage by most of it, keeps moving and attacking",
        "super does no damage, no movement, no area",
        "punches pierce, hitting every enemy in the cone",
        "super charges from damage taken (sim unknown)",
    ]),
    "Ruffs": B("Ruffs", "ranged", [
        T("attack", "damage", "two parallel lasers hurt the first enemy hit", "confirmed"),
        T("super", "damage", "supply crate lands and hurts enemies in a circle", "confirmed"),
        T("super", "push", "crate landing knocks enemies back", "confirmed"),
    ], unprobed=[
        "lasers bounce off walls and gain range",
        "supply drop is lobbed over walls",
        "crate leaves a power-up: more damage and max HP until death (sim effect unknown)",
        "only Ruffs and allies can take the power-up (sim unknown)",
    ]),
    "WeaponThrower": B("Sam", "melee", [
        T("attack", "damage", "two short punches hurt enemies in front", "confirmed"),
        T("super", "damage", "thrown Knuckle Busters hurt every enemy they pass", "confirmed"),
    ], unprobed=[
        "thrown Busters lie on the ground until recalled or picked up",
        "next super recalls the Busters through walls, hurting enemies (sim unknown)",
        "without Busters the punches are faster and weaker (sim swap unknown)",
        "punches and throw pierce enemies",
        "throw gives a short speed boost (sim unknown)",
        "super bar stays full while he holds the Busters (sim unknown)",
    ]),
    "Sandstorm": B("Sandy", "ranged", [
        U("attack", "damage", "cone of pebbles hurts enemies in front", "single-source", OLD_NOTE),
        U("super", "area", "thrown sandstorm leaves a stealth zone", "confirmed", "zone values in game tables; sim behaviour not checked (old-format note)"),
    ], unprobed=[
        "zone hides Sandy and allies; enemies see them only up close",
        "super does no damage",
        "pebbles pierce enemies, one cluster per enemy",
        "whether the cloak holds after he fires (needs a sim check)",
    ]),
    "Ghost": B("Shade", "melee", [
        T("attack", "damage", "two-arm sweep hurts enemies in a wide arc", "confirmed"),
        T("super", "move", "super dashes him forward a short way", "confirmed"),
    ], unprobed=[
        "enemy at the centre of the sweep takes double damage",
        "attack hits through walls",
        "super form walks through walls (sim unknown)",
        "super form moves faster",
        "super does no damage",
    ]),
    "ShotgunGirl": B("Shelly", "ranged", [
        U("attack", "damage", "shotgun shells hurt the enemy in front", "confirmed", OLD_NOTE),
        U("super", "damage", "big shell burst hurts enemies in the cone", "confirmed", OLD_NOTE),
        U("super", "push", "super knocks surviving enemies back", "confirmed", OLD_NOTE),
    ], unprobed=[
        "damage falls fast with distance (more shells land up close)",
        "super pierces enemies",
        "super breaks walls and bushes",
        "super knockback cancels an enemy super being cast",
        "super hitting two enemies recharges it",
    ]),
    "Shadowdemon": B("Sirius", "ranged", [
        T("attack", "damage", "lobbed bomb and straight strike hurt the enemy", "confirmed"),
    ], unprobed=[
        "super summons stored shadows of brawlers hit (every 4th hit; needs setup)",
        "super with no stored shadows does nothing live; sim does not disable it",
        "second press commands shadows to follow or guard an area",
        "Starr Bomb is lobbed over walls and splashes",
        "obs and planner facts wrongly mark Sirius as melee",
    ]),
    "Cactus": B("Spike", "ranged", [
        T("attack", "damage", "cactus bursts into needles that hurt the enemy hit", "confirmed"),
        U("super", "damage", "spike zone damages enemies standing in it", "confirmed", "per-tick damage of a hero Dot area is not measured in the notes"),
        T("super", "area", "lobbed grenade leaves a spike patch on the ground", "confirmed"),
        T("super", "slow", "enemies inside the spike patch are slowed", "confirmed"),
    ], unprobed=[
        "needles fly out in a star and hit enemies beside or behind the target",
        "super is lobbed over walls",
        "cactus is blocked by walls; whether a wall stop bursts in the sim is unknown",
    ]),
    "Wally": B("Sprout", "thrown", [
        U("attack", "damage", "seed bomb explodes on an enemy and hurts it", "confirmed", "contact trigger via spawnfix chain; blast radius not on card"),
        U("super", "push", "growing hedge pushes enemies out of the way", "single-source", "hedge push of brawlers not measured in the sim"),
    ], unprobed=[
        "super grows a temporary + hedge wall at the landing spot",
        "hedge grows toward nearby walls (sim missing: fixed plus only)",
        "seed rolls on and bounces off walls before exploding (sim unmeasured)",
        "seed and hedge seed are lobbed over walls",
        "hedge destroys bushes it grows over (sim unknown)",
    ]),
    "StickyBomb": B("Squeak", "ranged", [
        T("attack", "damage", "sticky blob blows up on the enemy after a short fuse", "confirmed"),
        T("super", "damage", "lobbed big blob scatters blombs that blow up on the enemy", "confirmed"),
    ], unprobed=[
        "blob sticks to enemy, wall or ground; blast goes through walls",
        "second blob on a carrier blows the first one at once",
        "stuck blob moves with its carrier",
        "blombs stuck on ground or walls: sim fuse unverified",
        "super is lobbed over walls",
    ]),
    "MagicalGirl": B("Starr Nova", "ranged", [
        T("attack", "damage", "two hair shots hurt the enemy in line", "confirmed"),
        T("super", "damage", "dash hurts enemies on its path", "confirmed"),
        T("super", "change", "after the dash she transforms into a sword form", "confirmed"),
        T("super", "heal", "lifesteal heals her from damage dealt while transformed", "confirmed"),
        T("super", "move", "super dashes her toward the aim", "confirmed"),
    ], unprobed=[
        "hair shots pierce every enemy on their line",
        "sword form: wide close-range swing, no projectile",
        "+25 % move speed while transformed",
        "using the super again in form resets the timer (sim unknown)",
        "obs_v5 marks her melee with projectile speed 0 (obs bug)",
    ]),
    "Roller": B("Stu", "ranged", [
        T("attack", "damage", "two fireworks hurt the first enemy hit", "confirmed"),
        T("super", "damage", "fire trail burns enemies who touch it", "confirmed"),
        T("super", "area", "dash leaves a trail of fire patches", "confirmed"),
        T("super", "move", "super is a short fixed-length dash", "confirmed"),
    ], unprobed=[
        "one attack hit fully charges the super",
        "dash has no knockback live; sim pushes enemies 600 u (wrong)",
        "dash itself deals no contact damage",
        "dash is stopped by walls",
    ]),
    "PowerLeveler": B("Surge", "ranged", [
        T("attack", "damage", "juice shot hurts the enemy hit", "confirmed"),
        T("super", "damage", "jump landing hurts nearby enemies", "confirmed"),
        T("super", "move", "super jumps him toward the aim", "confirmed"),
        T("super", "push", "landing knocks enemies back", "confirmed"),
    ], unprobed=[
        "shot splits into 2 at right angles on an enemy hit, not at its range end (host, surge_check)",
        "each super raises a stage: speed, range, 6 splits (host, surge_check)",
        "stages are lost on death (host, surge_check)",
        "immune to direct damage while airborne (sim unknown)",
    ]),
    "BlackHole": B("Tara", "ranged", [
        T("attack", "damage", "tarot cards hurt the enemy hit", "confirmed"),
        T("super", "damage", "gravity well explodes and hurts enemies", "confirmed"),
        T("super", "area", "lobbed gravity well sits at the landing spot", "confirmed"),
        U("super", "pull", "gravity well pulls enemies toward its centre", "confirmed", "pull area not shown measured; libg area type gate may refuse it"),
    ], unprobed=[
        "three cards in a fan pierce through enemies",
        "super is lobbed over walls",
        "super explosion breaks walls",
        "cards charge the super per enemy hit (sim unknown)",
    ]),
    "ClusterBombDude": B("Tick", "thrown", [
        T("attack", "damage", "mines pop and hurt the enemy", "confirmed"),
        T("attack", "area", "mines sit on the ground and pop on contact or after a fuse", "single-source"),
        T("super", "damage", "head explodes on the enemy it reaches", "confirmed"),
        T("super", "summon", "super throws his head as a homing unit with its own HP", "confirmed"),
    ], unprobed=[
        "mine bundle and head are lobbed over walls",
        "mines arm after a short delay, so point blank does little",
        "head blast breaks walls and bushes (sim unknown)",
        "destroyed head explodes early (sim unknown)",
        "head ignores airborne brawlers (sim unknown)",
    ]),
    "Domain": B("Trunk", "melee", [
        T("attack", "damage", "spin around him hurts enemies in the circle", "confirmed"),
        U("attack", "area", "each spin drops an ant patch on the ground", "confirmed", "libg chain area not measured"),
        T("super", "damage", "charge hurts enemies it touches", "confirmed"),
        T("super", "area", "charge lays an ant trail behind him", "confirmed"),
        T("super", "move", "super is a long straight charge", "confirmed"),
    ], unprobed=[
        "spin does full damage on the outer ring, less inside (sim 75 % vs live 70 %)",
        "standing on own ants gives him speed and damage",
        "charge bounces off walls (sim unknown)",
        "short 50 % shield at charge start (table only)",
        "spin lands after a short windup; he can move while attacking",
    ]),
    "FutureGirl": B("Wendy", "ranged", [
        T("attack", "damage", "blow dryer blast hurts the first enemy hit", "confirmed"),
        W("super", "area", "generator projects a shield dome around it", "confirmed", "dome area exists but its damage reduction has no effect (redirect not applied)"),
        T("super", "summon", "lobbed generator stands with its own HP", "confirmed"),
    ], unprobed=[
        "hitting an enemy gives Wendy a shield (sim missing)",
        "blast passing a teammate shields it (sim missing)",
        "dome cuts damage taken by Wendy and allies inside (sim missing)",
        "generator is lobbed over walls",
        "generator HP not scaled with level in the sim",
    ]),
    "Stacker": B("Vince", "ranged", [   # bsrl-sim #31: in the tables once `python -m v70_port` ran (newbrawl.c)
        T("attack", "damage", "coffee shot hurts the first enemy hit", "confirmed"),
        T("super", "damage", "piercing super projectile hurts the enemy it hits", "confirmed"),
    ], unprobed=[
        "caterpillars spawn near him; hit or walked over, each becomes a moth (newbrawl_check)",
        "a knock-out loses half his moths (newbrawl_check)",
        "5 / 10 / 20 moths: the super fires 3 / 5 / 7 projectiles, +20 damage each per moth (newbrawl_check)",
        "the super marks the enemy: his main attack deals more to it for 10 s (newbrawl_check)",
        "stage 2 super hits reload ammo, stage 3 projectiles bounce, stage 4 slows (single source)",
        "the super passes walls",
    ]),
    "Puppeteer": B("Willow", "thrown", [
        U("attack", "damage", "lantern splash poisons the enemy for a few ticks", "confirmed", "per-tick poison damage not measured in the sim"),
    ], unprobed=[
        "lantern is lobbed over walls",
        "hexed enemy is healed to full on hit",
        "her own body stands still and can be hit while hexing",
        "control ends early when the target drops below 30 % HP",
        "Hex shot is blocked by walls and must hit a brawler",
        "Hex: takes control of the hit enemy for a while (not a form change)",
    ]),
    "Fury": B("Ziggy", "thrown", [
        T("attack", "damage", "lightning strike hurts the enemy at the aimed spot", "confirmed"),
        U("super", "damage", "storm hurts enemies it passes over", "confirmed", "env.c skips a NULL-owner attach; whether the area still damages is unknown"),
        U("super", "area", "super sends a big storm zone down the lane", "confirmed", "storm area attach skipped in env.c; needs a measurement"),
    ], unprobed=[
        "strike lands after a short delay at the spot, over walls",
        "storm passes through walls and brawlers",
        "storm crawls at half speed while an enemy is inside (sim unknown)",
        "storm always goes to max range",
        "a hit makes the next strike critical (sim unknown without star power)",
    ]),
}


R_OBS_SIRIUS = ('obs_v5.brawler_stats (v5.13) reads its weapon\'s first projectile row as thrown (a lob); the research calls the '
                'attack ranged: one of the two needs a look')
R_OBS_PUNCH = ('its punch is a short-lived projectile in the tables, so the melee column (no projectile) is 0; plays as melee (range column says short)')
def gap(research, scene):
    """an XFAIL reason for a sim gap the research named: its words, then what this check's scene saw"""
    return "research: %s; scene: %s" % (research, scene)


XFAIL = {
    # the scene, not the sim: the sim throws a main attack at full range (env.c fire 1), the frog lands 2600 u out, and the
    # scene's corridor puts the target at 2100 u (super_audit DIST_MAX); newbrawl_check2 checks the landing hit at 2600 u
    ("FrogWizard", "attack.damage"): "the frog lands at full range (2600 u), past the scene's 2100 u target",
    # obs.kind: since v5.13 (#117) the ";" Projectiles list reads by its first row, which for Sirius is a lob
    ("Shadowdemon", "obs.kind"): R_OBS_SIRIUS,
    # obs.kind: melee brawlers whose attack is a projectile row
    **{(c, "obs.kind"): R_OBS_PUNCH for c in ("Gladiator", "Enrager", "Luchador", "KickerDude", "Rosa", "WeaponThrower")},
    # sim gaps the research named (its words) and what this check's scene saw
    ("Rock", "attack.damage"): gap("ramming or venting heat probably missing (Brawler_Rock tick is a bare ret)", "nothing seen"),
    ("CannonGirl", "super.damage"): gap("landing radius 0.67 tiles in the sim vs 2.33 live", "landing area seen, no damage"),
    ("BullDude", "super.slow"): gap("no slow number confirmed in the sim", "target walked 682 u/s after the hit (free 805)"),
    ("Enrager", "attack.heal"): gap("older note does not cover the sim", "pre-damaged Edgar dealt 2160 damage, healed 0"),
    ("HookDude", "super.pull"): gap("no host code for Gene's grab, only a client flag", "hand projectile, target not pulled"),
    ("CrossBomber", "super.push"): gap("push lives in the area row, not measured", "6800 damage, no knockback"),
    ("SoulCollector", "super.push"): gap("pushback object on the card, size not measured", "projectile, no knockback"),
    ("Alternator", "attack.area"): gap("likely has the trail, not measured", "speed shot hit, no trail area seen"),
    ("JetpackGirl", "super.move"): gap("no flight code found for Janet", "bombs dropped, Janet did not travel"),
    ("Samurai", "super.move"): gap("Kenji's position during the super is unmeasured", "slash hit, no dash seen"),
    ("Attacher", "super.stun"): gap("the normal super does not stun (the sim stuns only when hypercharged)", "target walked 805 u/s"),
    ("Ambusher", "super.move"): gap("teleport unmeasured (audit checks damage only)", "hit for 1000, no teleport"),
    ("Dancer", "super.stun"): gap("whether the host plays the knock-up (PushbackType 4) is unknown", "target walked 360 u/s"),
    ("Wally", "super.push"): gap("hedge push of brawlers not measured", "hedge area seen, target not pushed"),
    # the research says the sim has these, but this check's scene did not see them (sim gap or scene limit: look first)
    ("Rock", "super.damage"): "scene: lightning trail area seen, the target took no damage",
    ("SnakeOil", "attack.damage"): "scene: dart fired, the target lost no HP within the watch (poison ticks may start later)",
    ("Flea", "attack.damage"): "scene: all three eggs fired twice, the target lost no HP",
    ("AxeJuggler", "attack.damage"): "scene: shot fired twice, the target lost no HP",
    ("Morningstar", "super.stun"): "scene: slam hit, then the target walked 805 u/s (no root)",
    ("MagicalGirl", "super.change"): "scene: dash hit for 600, no change of form seen",
}


def _check():
    ids = {(c, i) for c, i, _ in tests()}
    assert len(ids) == len(tests()), "a brawler has two rows with the same phase and effect"
    for c, b in SPEC.items():
        assert b.kind in KINDS, (c, b.kind)
        assert any(tid(t) == "attack.damage" for t in b.tests), (c, "every main attack hurts")
        for t in b.tests:
            assert t.phase in PHASES and t.effect in EFFECTS and t.source in SOURCES and t.sim in SIM, (c, t)
            assert t.behavior and len(t.behavior) <= 100, (c, t.behavior)
            assert t.sim == "has" or t.why, (c, tid(t), "a sim gap needs the research's words")
    for k, why in XFAIL.items():
        assert k in ids, ("XFAIL key without a test", k)
        assert why.strip(), ("XFAIL without a reason", k)
    try:   # every playable brawler covered (needs the game tables: source env.sh)
        import env_v5
        heroes = set(env_v5.heroes())
    except Exception as e:   # no tables in this checkout
        print("behavior_spec: playable list not checked (%s)" % type(e).__name__)
    else:
        import v70_port   # the v70 brawlers (Cosmo, Vince, Thunder Frogs, Rey, Ruby): rows here, in the tables only once the port ran
        assert heroes == set(SPEC) - (set(v70_port.PORTED_HEROES) - heroes), ("SPEC vs env_v5.heroes()", sorted(heroes ^ set(SPEC)))
    n = len(tests())
    print("behavior_spec ok: %d brawlers, %d tests (%d obs.kind), %d expected-fail, %d unprobed behaviours"
          % (len(SPEC), n, len(SPEC), len(XFAIL), sum(len(b.unprobed) for b in SPEC.values())))


if __name__ == "__main__":
    _check()
