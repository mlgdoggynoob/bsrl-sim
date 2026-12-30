"""desc_audit: the game's own description of each enabled gadget card and star power card against what the host implements
(issue #55 step 1). Offline: reads the game CSVs and texts.csv only, no battle, no torch.

One row per card (gadgets: super_audit.all_gadgets, in card order; star powers: cards.csv MetaType 4, Target set, not
Disabled): brawler, card name and data id, kind, description TID (the card's TID + "_DESC", or its OverrideDescription) and
its EN text with the <VALUEn> placeholders kept, cards.csv Value / Value2 / Value3, the accessories.csv row, and the
CustomObject projectile / area / item rows it uses.
  kind    a gadget's super_audit.gadget_kind (the Python mirror of gadget.c's classify functions; None = the host does not run
          it), also for a super_audit.MASKED row (masked: the kind it classifies as, left unusable); a star power's "live"
          (star_audit.LIVE: the game's own native reader runs it), "host" (star_check.LIVE: engine/native/loader/starfx.c
          re-implements it), "trait" (star_check.LIVE: libg attaches its trait at spawn, star_check confirmed the effect) or "off"
  flags   on rows with a kind (masked gadgets too, so the table shows why they are masked); the others are listed unflagged
    effect  the text names an effect (heal, shield, speed, stun, slow, push, invisible; EFFECT_WORDS) that the host's effect
            set for the kind lacks, or says it deals damage while the host only heals. The host's set comes from the kind
            plus the data it spawns: area -> its area_effects_logic Type / Damage / PushbackStrength / StunTicks; shot,
            auto_aim, repeat -> damage plus the projectile's PushbackStrength / StunLengthMS / HealOwnPercent / ConsumableShield
            (repeat with TargetFriends, Barley's potion: heal in place of damage), and for a shot whose skill has
            SummonedCharacters / a SpawnedItem also status / item (gadget.c arm_shot: the summon, its area and the item run
            the game's own data; issue #64); heal_now -> heal; super -> super charge
            (Buzz's buoy also stun: the text is about his super's stun); item -> the item (Gale's WindWall also push:
            gadget.c's repel zone, REPEL); next / status (issue #46: libg's own next-attack branch, the statuses in
            superfix's store) -> status; shield -> shield; summon (gadget.c SUMMON, issue #46 batch 3b) -> status (the summon,
            its area and its HP loss run the game's own data), plus damage for an attacking summon (a FindEnemies pet or a
            Mirage clone with an auto attack or a weapon, or a summon whose area is Dot / Damage with Damage: Janet's speaker,
            superfix.c's summon Dot); the summon's area counts as the row's area for the trait flags,
            and a FindEnemies pet carries "homing"; dash / charge (gadget.c DASH and CHARGE, issue #46 batch 4) -> move, plus
            the effects of the areas they spawn (a dash row's AreaEffect, the charge skill's AreaEffectObject / AreaEffectObject2;
            a DamageDrain area with Damage is damage), shield (an ActivationSelfStatusEffects status with ShieldPercent: Max),
            reload (the skill's Reload flag, Shelly; dash SubType 3, Clancy); dash SubType 1 (Bonnie) -> damage and push.
            Status effects and items run the game's own data ("status" / "item" cover any text effect: not compared).
            "heal" does not match "health" ("slowly loses its health" is no heal).
    aim     the text says closest / nearest / automatic target (AIM_WORDS) and the kind fires along the policy's aim
            (shot, repeat, and skill_area with an AimableArea skill). auto_aim and the repeat_shot rows with SubType 1 (one shot
            per target in Range) or 5 (Mico: at the nearest enemy in Range) pick the target themselves (REP_TARGETED).
    range   the accessory has RequireEnemyInRange or a Range, which only auto_aim and the REP_TARGETED repeat rows read
    count   the text describes one shot (ONE_WORDS) and the kind fires several, or the text says several (MULTI_WORDS) and
            the kind fires one. Counts: shot NumBulletsInOneAttack (+ BURST: Rico's container's bullets), auto_aim 1, repeat ActiveTicks // CustomValue1 shots (1..20)
            x |CustomValue3| projectiles each for SubType 4 / 5; a SubType 1 row fires one shot per target (any number), so
            its text's "a shot" / "shots" is not compared.
    split   the text says it splits / breaks into several (SPLIT_TXT) and the projectile row has no ChainBullet(s) / ChainsToEnemies /
            spawned character or item (a chained projectile's areas count too)
    homing  the text says homes / follows / seeks / tracks (HOMING_TXT) and the projectile is not IsHomingMissile /
            IsFriendlyHomingMissile, spawns no seeker character, and the skill has no AreaEffectFollowType
    speed   the text says faster / speed boost (SPEED_TXT) and nothing the host spawns carries speed data: the accessory's or the
            projectile's / area's status effect (the game's own data), or a skill MovementSpeed / ChargeSpeed
    terrain the text says destroys / breaks / goes through walls, terrain, obstacles (TERRAIN_TXT) and no projectile / area / skill
            has PiercesEnvironment, PassesEnvironment, IgnoreCloseWalls, DestroysEnvironment or MeleeAttackPiercesEnvironment
    The four behaviour flags read host_traits() (text with <placeholders> stripped) and, like the others, apply to rows with a kind.
    number  a count the text gives as a number (desc_values: "<VALUE1> bees", "<!...chainbullets> smaller bullets") next to a
            shot noun (COUNT_NOUNS) differs from the shots the kind fires (host_count). Only shot / repeat / auto_aim rows; a
            SubType 1 repeat row (one shot per target) is not compared. Also: a row the host gives a shield (host_shield: an
            area row's ShieldPercent for ShieldTicks, Tick; gadget_self.c SHIELD, Hank and Lou) whose text shows another
            percent, or another number of seconds (beyond SHIELD_TOL_S). The shield's numbers are the row's host_numbers.
  Star powers: a "live" one runs the game's own reader (nothing of ours to compare) and an "off" one is not handed out: neither
  is flagged. A "host" / "trait" one (star_check.LIVE, what env_v5.with_star_powers hands out besides star_audit.LIVE) is compared
  with the host's model of it (star_host: STAR_FX by the card's Type for starfx.c's effects, STAR_TRAIT for the trait cards;
  host effects, and the numbers the host uses with their units, from the card's Values and starfx.c's #defines):
    effect  the text's effects (STAR_WORDS: heal, shield, speed, reload, stun, slow, damage_dealt, damage_taken, super) differ
            from the host's, either way
    number  a number the text shows (desc_values, resolved) is not one the host uses (seconds against seconds, else by value)
  star_check (--check too) fails on a flagged one.
  numbers every placeholder of the text with the number the game shows at power 11 (desc_values: <!path> from the data, a
          gadget's <VALUEn> code from libg's description builder, a star power's <VALUEn> by its Type's case there; None = not
          decoded). The table's text has them filled in.

Live numbers (--live DIR: super_audit_gadget.json / super_audit_gadget_2.json from `python -m checks.super_audit --gadget
[--gadget-slot 1]`): each resolved number the text ties to something the audit measures (`claims`) against that row's best
attempt. damage "<n> damage" -> the target's HP lost, within TOL; "each" or a kind that fires several -> from n to
count x n; "up to <n>" -> more than 0 and at most count x n; "per second" -> the target's own HP lost (not the damage
summed over every enemy in an area), at most n x (the watched seconds + 1: a hit at the spawn; the attempt's watch_ticks, else
super_audit.WATCH) and at least one second's worth. heal "heals <n>" -> the shooter's HP gain (the same bounds); a heal can't exceed the pre-hit (the
target's shot before the fire), so with pre_hit < n it is "capped": the amount itself is not confirmed. count "<n> spiders /
sandbags / shadows" -> the summons seen; "<n> bullets / bees" -> at least n projectiles. Seconds and percents are not
measured. Result per claim: ok, low, high, capped or unchecked (with why); low / high rows exit 1.

python -m checks.desc_audit            summary and flagged rows; writes notes/desc_audit.md
python -m checks.desc_audit --check    flag rules on made-up rows, plus sanity asserts on the real data when the game data is there
python -m checks.desc_audit --live DIR the numbers against the live gadget audits in DIR; writes DIR/desc_numbers.md / .json
flagged(live_only=True, type="gadget") returns the flagged rows (dicts, "flags" a list) for gadget_check; type="star" for
star_check."""
import argparse, os, re, sys

# text -> effect category. Each keyword is a regex on the lower-cased EN text.
EFFECT_WORDS = {
    "heal": r"\bheal(?!th)|restor|regenerat",    # "heals", "healing", "restores", "regenerates"; not "health" (issue #64)
    "shield": r"\bshield",
    "speed": r"speed boost|movement speed|faster|\bspeed\b|\bhaste",
    "stun": r"\bstun",
    "slow": r"\bslow",
    "push": r"push|knock",                       # "pushing them back", "knocks back"
    "invisible": r"invisib|\bhide|\bhidden",
}
NEGATED = r"\b(?:stops?|stopping|prevents?|blocks?|reduc\w*|cuts?|no|cannot|can't)\s+(?:\w+\s+){0,2}?(?:heal\w*|regenerat\w*)"   # "stops them healing": the text takes healing away
DAMAGE_RE = r"deal\w*\W+(?:\S+\W+){0,3}?damage"  # "dealing <VALUE2> damage"; not "damage taken"
AIM_WORDS = r"closest enemy|nearest|closest target|automatic|auto-?aim"   # the game picks the target
ONE_WORDS = r"\b(?:a|one|single|an)\s+(?:\w+\s+)?(?:shot|projectile|bullet|missile)\b"   # "a defensive shot"
MULTI_WORDS = r"\b(?:shots|projectiles|bullets|bees|volley|missiles|rounds|barrage)\b|<value1>\s+\w*\s*(?:shots|bullets)"
SPLIT_WORDS = r"splits? into.*?\s(?:bullets|projectiles|shots)\b"   # "splits into <n> smaller bullets": one shot that splits on hit, not several
SPLIT_TXT = r"\bsplits?\b|\bbounces? into|breaks? (?:up )?into|fragments?"   # the text says the shot splits into several; host data: ChainBullet(s) / spawned projectile or character
HOMING_TXT = r"\bhom(?:es?|ing)\b|\bfollows?\b|\bseeks?\b|\btracks?\b|\bchases?\b"   # "follows the closest target", "homing missile"; host data: IsHomingMissile / spawned seeker pets
SPEED_TXT = r"\bfaster\b|speed boost|(?:increased|more|extra|higher) (?:movement |projectile )?speed|\bspeeds? up\b|\bhaste"   # needs speed data: a status effect (the game's own) or a projectile Speed override
TERRAIN_TXT = r"destroy\w*\s+(?:the\s+|all\s+)?(?:walls?|terrain|environment|obstacles?)|break\w*\s+(?:through\s+)?(?:walls?|terrain|obstacles?|environments?)|through (?:walls|obstacles)|over walls"   # wall-breaking / wall-passing; host data: DestroysEnvironment / PiercesEnvironment / IgnoreCloseWalls
WILD = {"status", "item"}                        # host data whose effects the game runs: any text effect passes
AIM_KINDS = ("shot", "repeat")                   # fire along the policy's aim (gadget.c shot_fire / rep_fire), but REP_TARGETED
REP_TARGETED = ("1", "5")                        # repeat_shot SubTypes that aim at targets within Range themselves (gadget.c rep_fire)
REPEL = {"Blower_Stopper"}                       # item gadgets with gadget.c's repel zone around the item (env_repel_zone): push
FLAGS = ("effect", "aim", "range", "count", "split", "homing", "speed", "terrain", "number")
TOL = (0.8, 1.25)                                # live numbers: measured / card within this is ok (falloff, rounding, a missed tick)
COUNT_NOUNS = {   # "<n> <noun>": what the live audit counts
    "summon": r"spiders?|sandbags?|shadows?|hatchlings?|turrets?|totems?|clones?|minions?",
    "shot": r"shots?|bullets?|bees|flames|darts|missiles?|projectiles?|sticks|needles|rockets?|bombs?|kunais?|arrows?|blades?|buds",
}


def _num(x):
    try: return float((x or "0").split(";")[0] or 0)
    except ValueError: return 0.0


def text_effects(text):
    t = re.sub(NEGATED, " ", (text or "").lower())
    out = {k for k, rx in EFFECT_WORDS.items() if re.search(rx, t)}
    if re.search(DAMAGE_RE, t): out.add("damage")
    return out


WAVES = {"Gunslinger_Reload": 2}   # gadget.c g_waves: SHOT gadgets that fire more than one wave (issue #55)
BURST = {"TrickshotDude_ShootAround": 8}   # libg + spawnfix.c BulletExplosion: the container's bullets when destroyed (its explosion's CustomValue)
_true = lambda a, k: ((a or {}).get(k) or "").lower() == "true"
_rep_targeted = lambda a: (a or {}).get("Type") == "repeat_shot" and (a or {}).get("SubType") in REP_TARGETED


def host_effects(kind, area=None, projs=(), skill=None, acc=None, summon=None, self_st=()):
    """the effect categories the host's kind produces, from the data rows it spawns (dicts of CSV columns; self_st: a charge
    skill's ActivationSelfStatusEffects rows)"""
    ex = set()
    if kind in ("shot", "auto_aim") or kind == "repeat" and not _true(acc, "TargetFriends"): ex.add("damage")
    if kind == "repeat" and _true(acc, "TargetFriends"): ex.add("heal")   # gadget.c rep_fire: Hitpoints x |CustomValue2| % to the potion's area
    if kind in ("dash", "charge"):   # gadget.c DASH / CHARGE (issue #46 batch 4)
        ex.add("move")
        if any(_num(st.get("ShieldPercent")) > 0 for st in self_st): ex.add("shield")
        if "reload" in ((skill or {}).get("BooleanAttributes") or "").lower().split(";"): ex.add("reload")
        if kind == "dash" and (acc or {}).get("SubType") == "3" and _num((acc or {}).get("CustomValue3")) > 0: ex.add("reload")
        if kind == "dash" and (acc or {}).get("SubType") == "1":   # Bonnie's Crash Test: CustomValue4 % damage, CustomValue3 knockback
            if _num((acc or {}).get("CustomValue4")) > 0: ex.add("damage")
            if _num((acc or {}).get("CustomValue3")) > 0: ex.add("push")
    if kind in ("skill_area", "area", "dash", "charge") and area:
        al = area or {}; ty = al.get("Type") or ""
        if _num(al.get("Damage")) > 0 and (ty == "Damage" or ty == "DamageDrain" and kind == "charge"): ex.add("damage")
        if ty in ("Heal", "Hot", "HealRegen", "HealAndDamage", "HotAndDot"): ex.add("heal")
        if ty == "Stun": ex.add("stun")              # KickerDude_Sweep: Type Stun, the stun time in CustomValue
        if ty in ("HealAndDamage", "HotAndDot") and _num(al.get("Damage")) > 0: ex.add("damage")
        if _num(al.get("PushbackStrength")) > 0: ex.add("push")
        if _num(al.get("StunTicks")) > 0 or ty == "HpBasedStun": ex.add("stun")
        if ty in ("StatusEffect", "Cleanse") or al.get("StatusEffectEnemy") or al.get("StatusEffectAlly") or al.get("StatusEffectSelf"): ex.add("status")
    for p in projs:
        if _num(p.get("PushbackStrength")) > 0: ex.add("push")
        if _num(p.get("StunLengthMS")) > 0: ex.add("stun")
        if _num(p.get("HealOwnPercent")) > 0 or _num(p.get("LifeStealPercent")) > 0: ex.add("heal")
        if _num(p.get("ConsumableShield")) > 0: ex.add("shield")
        # the projectile skin's on-hit status effects and spawned areas run the game's own data (merged in by rows())
        if any(p.get(k) for k in ("SpawnCharacter", "OnEnemyHitActions", "StatusEffectEnemy", "StatusEffectAlly", "SpawnAreaEffectObject", "StatusEffectSelfOnHit")): ex.add("status")
    if skill and _num(skill.get("ConsumableShieldValue")) > 0: ex.add("shield")
    if kind == "shot" and (skill or {}).get("SummonedCharacters"): ex.add("status")   # gadget.c arm_shot: the summon and its area
    if kind == "shot" and (skill or {}).get("SpawnedItem"): ex.add("item")            # run the game's own data (issue #64)
    if kind == "area" and _num((acc or {}).get("ShieldPercent")) > 0 and _num((acc or {}).get("ShieldTicks")) > 0: ex.add("shield")   # gadget.c area_fire
    if kind == "item": ex.add("item")
    if kind == "item" and (acc or {}).get("Name") in REPEL: ex.add("push")
    if kind == "heal_now": ex.add("heal")
    if kind == "super": ex.add("super")
    if kind == "super" and (acc or {}).get("Type") == "ulti_change": ex.add("stun")   # Buzz's buoy: the text is about his super's stun,
                                                                                     # which the host's grapple runs (and skips once)
    if kind in ("next", "status"): ex.add("status")   # gadget.c NEXT (libg's own SubType branch on the row's data, the row's
                                                     # StatusEffectEnemy) and gadget_self.c's statuses: the game's own data (issue #46)
    if kind == "shield": ex.add("shield")             # gadget_self.c SHIELD: the row's ShieldPercent for ShieldTicks
    if kind == "summon":   # gadget.c SUMMON (issue #46 batch 3b): the summon runs the game's own data (its area, AI, HP loss)
        ex.add("status")
        if _summon_attacks(summon or {}): ex.add("damage")
        if (area or {}).get("Type") in ("Dot", "Damage") and _num((area or {}).get("Damage")) > 0: ex.add("damage")   # its area hits
    return ex


def _summon_attacks(c):
    """a characters.csv summon that attacks: a walking pet (FindEnemies) or a clone (Mirage) with an auto attack or a weapon"""
    return (c.get("Type") or "") in ("Minion_FindEnemies", "Minion_Mirage") and (_num(c.get("AutoAttackDamage")) > 0 or bool(c.get("WeaponSkill")))


def host_count(kind, acc=None, skill=None):
    """shots fired per use (None: not a shot kind; a SubType 1 repeat row: at most this many, one per target)"""
    if kind == "shot": return (max(1, min(16, int(_num((skill or {}).get("NumBulletsInOneAttack")) or 1))) * WAVES.get((acc or {}).get("Name"), 1)
                               + BURST.get((acc or {}).get("Name"), 0))
    if kind == "auto_aim": return 1   # gadget.c auto_aim_fire: one shot at the nearest enemy (issue #54)
    if kind == "repeat":   # gadget.c rep_fire: ActiveTicks // CustomValue1 shots (1..REP_MAX 20), SubType 4 / 5 x |CustomValue3| (<= 16)
        a = acc or {}; cv1 = _num(a.get("CustomValue1")); n = max(1, min(20, int(_num(a.get("ActiveTicks")) // cv1))) if cv1 > 0 else 1
        if a.get("Type") == "repeat_shot" and a.get("SubType") in ("4", "5"): n *= max(1, min(16, int(abs(_num(a.get("CustomValue3"))))))
        return n
    return None


def host_traits(kind, area=None, projs=(), skill=None, acc=None, summon=None):
    """behaviour data the host's kind spawns, as a set of "split" / "homing" / "speed" / "terrain" (from the projectile, area and
    skill rows; status effects and items are the game's own data, so they carry "speed" and "split")"""
    tr = set(); t = lambda d, k: (d.get(k) or "").lower() == "true"
    for p in projs:
        if p.get("ChainBullet") or _num(p.get("ChainBullets")) > 0 or t(p, "ChainsToEnemies") or p.get("SpawnCharacter") or p.get("SpawnItem"): tr.add("split")
        if t(p, "IsHomingMissile") or t(p, "IsFriendlyHomingMissile") or p.get("SpawnCharacter") or _num(p.get("SteerStrength")) > 0: tr.add("homing")   # SteerStrength: Gene's homing hand
        if t(p, "PiercesEnvironment") or t(p, "PiercesEnvironmentLikeButter") or t(p, "PassesEnvironment") or t(p, "IgnoreCloseWalls"): tr.add("terrain")
        if any(p.get(k) for k in ("StatusEffectEnemy", "StatusEffectAlly", "StatusEffectSelfOnHit")): tr.add("speed")
    if (acc or {}).get("StatusEffectSelf") or (acc or {}).get("StatusEffectEnemy"): tr.add("speed")   # the accessory's own status effect (TntDude_Spin)
    a = area or {}
    if t(a, "DestroysEnvironment") or t(a, "DestroysDecorations"): tr.add("terrain")
    if a.get("ChainAreaEffect") or a.get("SpawnItem"): tr.add("split")
    if any(a.get(k) for k in ("StatusEffectEnemy", "StatusEffectAlly", "StatusEffectSelf")) or (a.get("Type") or "") in ("StatusEffect", "Cleanse"): tr.add("speed")
    s = skill or {}
    if t(s, "MeleeAttackPiercesEnvironment"): tr.add("terrain")
    if s.get("AreaEffectFollowType"): tr.add("homing")
    if _num(s.get("MovementSpeed")) > 0 or _num(s.get("ChargeSpeed")) > 0: tr.add("speed")
    if kind in ("status", "item"): tr.add("speed")
    if kind == "summon" and (summon or {}).get("Type") == "Minion_FindEnemies": tr.add("homing")   # the pet seeks its target (libg's AI)
    return tr


def behaviour_flags(text, traits):
    """split / homing / speed / terrain: the text claims the behaviour and the host data (traits) lacks it"""
    low = re.sub(r"<[^>]*>", " ", (text or "").lower()); fl = []
    for name, rx in (("split", SPLIT_TXT), ("homing", HOMING_TXT), ("speed", SPEED_TXT), ("terrain", TERRAIN_TXT)):
        if re.search(rx, low) and name not in traits: fl.append(name)
    return fl


def flags_for(kind, text, acc=None, skill=None, hfx=None, aimable=False, traits=None):
    """flags of one implemented row (kind not None). hfx: host_effects(); acc: accessories.csv row; skill: the shot's skill;
    traits: host_traits() (None skips the behaviour flags)"""
    fl = []; te = text_effects(text); hfx = hfx or set(); low = (text or "").lower()
    miss = {e for e in te if e != "damage" and e not in hfx} if not (hfx & WILD) else set()
    if miss or ("damage" in te and "damage" not in hfx and "status" not in hfx and hfx and "heal" in hfx): fl.append("effect")
    a = acc or {}; targeted = kind == "auto_aim" or kind == "repeat" and _rep_targeted(a)   # these read Range / RequireEnemyInRange
    if re.search(AIM_WORDS, low) and not targeted and (kind in AIM_KINDS or (kind == "skill_area" and aimable)): fl.append("aim")
    if not targeted and (_true(a, "RequireEnemyInRange") or _num(a.get("Range")) > 0): fl.append("range")
    n = host_count(kind, a, skill); low = re.sub(SPLIT_WORDS, "", low)
    if n is not None and not (kind == "repeat" and a.get("Type") == "repeat_shot" and a.get("SubType") == "1"):   # one per target
        if re.search(ONE_WORDS, low) and n > 1 or re.search(MULTI_WORDS, low) and n == 1: fl.append("count")
    if traits is not None: fl += behaviour_flags(text, traits)
    return fl


# ------------------------------------------------------------------ numbers (desc_values)
_TAG = re.compile(r"</?c[0-9a-f]*>", re.I)


def claims(text, nums):
    """the resolved numbers the text ties to something measurable: [{"what": damage / damage_rate / heal / heal_rate /
    count_summon / count_shot, "value", "ph", "each"}]. A number followed by % or given in seconds is not a claim."""
    out = []
    for x in nums:
        v = x.get("value")
        if v is None or x.get("unit") == "s": continue
        aft = _TAG.sub("", text[x["at"] + len(x["ph"]):x["at"] + len(x["ph"]) + 60]).lower()
        bef = _TAG.sub("", text[max(0, x["at"] - 60):x["at"]]).lower()
        if re.match(r"\s*%", aft) or re.match(r"\s*(?:seconds?|secs?)\b", aft): continue
        rate = bool(re.match(r"[^.,]{0,25}?\b(?:per|a|every) second", aft))
        each = bool(re.search(r"\beach\b[^.]*$", bef) or re.match(r"[^.]{0,25}\beach\b", aft))
        upto = bool(re.search(r"\bup to\W*$", bef))   # "dealing up to <n> damage": a maximum (falloff by distance)
        if re.match(r"\s*(?:extra\s+|more\s+|bonus\s+)?damage\b", aft):
            out.append({"what": "damage_rate" if rate else "damage", "value": v, "ph": x["ph"], "each": each, **({"upto": True} if upto else {})}); continue
        if re.search(r"\b(?:heal(?!th)\w*|recover\w*|restor\w*|regain\w*|regenerat\w*)\b(?:\W+\w+){0,4}\W*$", bef) and not re.match(r"\s*(?:%|times)", aft):   # not "health by <n>"
            out.append({"what": "heal_rate" if rate else "heal", "value": v, "ph": x["ph"], "each": each}); continue
        if re.search(r"\b(?:splits?|breaks?|bursts?)\s+into\s*$", bef): continue   # "splits into <n> smaller bullets": one shot that splits
        for what, rx in COUNT_NOUNS.items():
            if re.match(r"\s*(?:\w+\s+){0,2}?(?:%s)\b" % rx, aft):
                out.append({"what": "count_" + what, "value": v, "ph": x["ph"], "each": False}); break
    return out


def number_flag(kind, text, nums, acc=None, skill=None):
    """the text's shot count (a count_shot claim) differs from host_count (shot / repeat / auto_aim; not a SubType 1 repeat row)"""
    a = acc or {}
    if kind not in ("shot", "repeat", "auto_aim") or kind == "repeat" and a.get("Type") == "repeat_shot" and a.get("SubType") == "1": return False
    n = host_count(kind, a, skill)
    return any(c["what"] == "count_shot" and n is not None and int(c["value"]) != n for c in claims(text, nums))


def host_shield(kind, acc=None):
    """the shield the host gives the brawler (percent of damage taken away, seconds) or None: an area row's own ShieldPercent
    for ShieldTicks from the fire (gadget.c area_fire -> superfix_status_shield, capped at 100; Tick), gadget_self.c SHIELD
    (Hank, Lou): the same two columns of the accessory row (getters 0xa93368 / 0xa93378)"""
    a = acc or {}; pct, ticks = _num(a.get("ShieldPercent")), _num(a.get("ShieldTicks"))
    if kind in ("area", "shield") and pct > 0 and ticks > 0: return min(pct, 100.0), ticks / 20.0
    return None


SHIELD_TOL_S = 0.05   # one tick: Tick's ShieldTicks 21 cover its 20-tick ActivationDelay (the text's "for 1 seconds") and the burst


def shield_flag(text, nums, sh):
    """a resolved shield number of the text differs from the host's shield sh = (percent, seconds): a number followed by "%"
    against the percent (a row with a shield names no other percent), a number in seconds against the seconds +- one tick"""
    if not sh: return False
    for x in nums:
        v = x.get("value")
        if v is None: continue
        aft = _TAG.sub("", text[x["at"] + len(x["ph"]):x["at"] + len(x["ph"]) + 20]).lower()
        if x.get("unit") == "s" or re.match(r"\s*(?:seconds?|secs?)\b", aft):
            if abs(float(v) - sh[1]) > SHIELD_TOL_S + 1e-9: return True
        elif re.match(r"\s*%", aft) and abs(float(v) - sh[0]) > 1e-6: return True
    return False


# ------------------------------------------------------------------ star powers the host runs itself
# text -> effect category for star power texts (their own words: "regains", "reload speed", "damage he takes")
STAR_WORDS = {
    "heal": r"\bheal(?!th)|restor|regenerat|\bregain|\brecover",
    "shield": r"\bshield",
    "speed": r"movement speed|\b(?:runs?|moves?|walks?)\b[^.]{0,30}\bfaster|(?<!reload )\bspeed boost",   # not "reload speed"
    "reload": r"\breload",
    "stun": r"\bstun", "slow": r"\bslow",
    "damage_dealt": DAMAGE_RE + r"|(?:increas\w*|boost\w*) (?:his |her |their )?damage|(?:more|extra|additional) damage|\bburn|counterattack"   # El Fuego: "burn for n damage"
                    r"|\bgain\w*\W+(?:\S+\W+){0,2}?damage|damage (?:\S+ ){0,6}is increased",   # Rosa's "punches gain +n damage", Mr. P's "explosion damage ... is increased"
    "damage_taken": r"damage (?:\w+ ){0,2}(?:takes?|receives?)\b|damage taken|reduc\w*\s+(?:\w+\s+){0,3}damage|takes?\s+(?:\S+\s+){0,2}less damage"   # Divine Soles: "Reduce n damage"
                    r"|damage reduction|incoming damage",
    "ammo_loss": r"removes?\s+(?:\S+\s+){0,2}ammo",
    "super": r"super charge|charges? (?:his |her |their )?super",
}
# starfx.c's effects (picked by the card's Type, star_check.CARDS): what the host does and the numbers it reads from the card's
# Value columns, as (Value index, unit, role) with the host's conversion: a damage-taken cut is the text's "shield" for Bull
# (the text: "a shield that reduces all damage he takes"); heal_continuous's V2 is ticks (20 a second); reload_on_hit gives
# V1 x 10 of a 1000 ammo bar (V1 / 100 ammo). role: a regex the text around the number must match (ROLE)
STAR_FX = {
    "reduce_all_damage": ({"damage_taken"}, ((1, "%", "damage"),)),
    "low_health_shield": ({"damage_taken", "shield"}, ((1, "%", "hp"), (2, "%", "damage"))),
    "reduce_damage_full_health": ({"damage_taken"}, ((1, "%", "damage"),)),
    "prey_on_the_weak": ({"damage_dealt"}, ((1, "%", "damage"), (2, "%", "hp"))),
    "berserker": ({"reload"}, ((1, "%", "hp"),)),
    "heal_continuous": ({"heal"}, ((1, "%", "hp"), (2, "ticks", "time"))),
    "steal_souls": ({"heal"}, ((1, "%", "hp"),)),
    "steal_souls2": ({"damage_dealt"}, ((1, "%", "damage"), (2, "s", "time"))),
    "reload_on_hit": ({"reload"}, ((1, "ammo/100", "ammo"),)),
    "start_power_tokens": (set(), ((1, "", "tokens"),)),   # Clancy's Recon: V1 tokens at the start (superfix_cc.c crab_tok)
    "takedown_reload": ({"reload"}, ()),                   # Clancy's Pumping Up: all of his ammo on a takedown (the text has no number)
    "heal_on_blink": ({"heal"}, ((1, "lvl", "heal"),)),     # Gigi's A Helping Hand: V1 at power 11 healed at her blink (starfx_blink)
    "portal_healing": ({"heal"}, ((1, "%", "hp"),)),        # Gray's New Perspective: V1 % of max hp at a pass through his doors (starfx_portal)
    "environment_pierce_damage": ({"damage_dealt"}, ((1, "lvl", "damage"),)),   # Meeple's Do Not Pass Go: V1 at power 11 more through walls (starfx_pierce_bonus)
    "super_area_recharge_buff": ({"reload"}, ((1, "%", "ammo"),)),   # Meeple's Rule Bending: V1 % faster reload in her zone (cheat_zone)
    "shield_while_ulti": ({"damage_taken"}, ((1, "%", "damage"),)),   # Nani's Tempered Steel: V1 % less damage taken while Peep flies
    "ulti_consume_heat": (set(), ((1, "%", "heat"),)),      # Pearl's Heat Retention: her super keeps V1 % of her Heat (starfx_heat_keep)
    "heat_shield": ({"damage_taken"}, ((1, "%", "heat"), (2, "%", "damage"))),   # Pearl's Heat Shield: V2 % less damage taken over V1 % Heat
    # sp1 (starfx.c; sp1_check)
    "ulti_defense": ({"damage_taken"}, ((2, "%", "damage"),)),          # Carl's Protective Pirouette: V2 % less damage taken in his super
    "speed_full_ammo": ({"speed"}, ()),                                 # Bibi's Home Run: the status row's SpeedBoostPercent with a full bar (STAR_STATUS)
    "shield_homerun": ({"shield"}, ((1, "%", "damage"),)),              # Bibi's Batting Stance: V1 % less damage taken with a full bar
    "shield_while_charged_shots": ({"shield"}, ((1, "%", "shield"),)),  # Bea's Honeycomb: V1 % less damage taken while charged
    "electro_shield": ({"shield"}, ((1, "%", "shield"),)),              # Belle's Positive Feedback: V1 % less damage taken after a hit
    "cripple": ({"damage_dealt"}, ((1, "%", "damage"),)),               # Crow's Extra Toxic: his victims deal V1 % less (status CrowCrippleSP)
    "suppress_heals": ({"heal"}, ((1, "%", "heal"), (2, "ticks", "time"))),   # Byron's Malaise: V1 % less healing for V2 ticks
    "attack_range": (set(), ((1, "", "range"),)),                       # Colt's Magnum Special: V1 range units farther, as much faster
    # sp2 (starfx.c; "st:<column>": a number of the card's StatusEffect row, status_effects_logic.csv, which starfx.c applies)
    "barrel_defense": ({"damage_taken"}, (("st:ShieldPercent", "%", "damage"), ("st:DurationTicks", "ticks", "time"))),   # Darryl's Steel Hoops
    "super_reload": ({"reload"}, ((1, "ticks", "time"),)),   # Darryl's Rolling Reload: double reload for V1 ticks from his super
    "fire_dot_ulti": ({"damage_dealt"}, (("st:Damage", "lvl", "damage"),)),   # El Primo's El Fuego: LuchadorFire on the enemies his super hits
    "speed_after_ulti": ({"speed"}, (("st:SpeedBoostPercent", "%", "speed"), ("st:DurationTicks", "ticks", "time"))),   # Meteor Rush
    "increase_dmg_consecutive_dot": ({"damage_dealt"}, ((1, "%", "damage"),)),   # Emz's Bad Karma: V1 % more per hit in a row
    "charge_ulti_on_kill": (set(), ((1, "%", "super"),)),   # Fang's Fresh Kicks: V1 % of his super back on a super takedown (the text: "recharged")
    "reduce_damage_periodically": ({"damage_taken"}, ((1, "ticks", "time"), (2, "%", "hp"), (3, "%", "damage"))),   # Fang's Divine Soles
    "attack_gives_status_effect": ({"slow"}, (("st:DurationTicks", "ticks", "time"),)),   # Gale's Freezing Snow: the snowball's slow
    "speed_ulti": ({"speed"}, (("st:SpeedBoostPercent", "%", "speed"),)),   # Grom's Foot Patrol: while his super is full
    "grow_damage_shrapnel": ({"damage_dealt"}, ((1, "%", "damage"),)),   # Grom's X-Factor: up to V1 % more by the shrapnel's flight
    # sp3 (2026-12-23, sp3_check):
    "wall_shield": ({"damage_taken"}, ((1, "%", "damage"),)),   # Hank's Take Cover: V1 % less damage taken near a wall
    "samurai_shield": ({"damage_taken"}, ((1, "s", "time"),)),   # Kenji's Nigiri Nemesis: after V1 s untouched, SamuraiShield's 60 % off the next hit
    "transfer_damage_to_pet": ({"damage_taken"}, ((2, "%", "damage"),)),   # Larry's Protect: V2 % of a hit to Lawrie within V1 x 100 u
    "ammo_from_pet_damage": ({"reload"}, ((2, "%", "ammo"),)),   # Larry's Assist: V2 % of a bar for a Lawrie attack within V1 x 100 u
    "reflect_damage_aoe": ({"damage_dealt"}, ((1, "%", "damage"),)),   # Jacky's Counter Crush: V1 % of the hp she loses to enemies within 1200
    "speed_invisible": ({"speed"}, ()),            # Leon's Smoke Trails: starfx.c SPEED_INVIS_PCT (the card's status), STAR_CONST below
    "heal_invisible": ({"heal"}, ((1, "%hp", "hp"),)),   # Leon's Invisiheal: V1 % of his max hp (power 11) a second while invisible
    "storm_steal_ammo_and_longer_transform_status_effect": ({"ammo_loss"}, ()),   # Kaze's storm: starfx.c STORM_AMMO_PCT of an enemy's ammo
    # sp4 (starfx.c; sp4_check; an index that is a name without "st:": starfx.c's own #define)
    "last_shot_damage": ({"damage_dealt"}, ((2, "%", "damage"),)),   # Lola's Improvise: V2 % more from her last round (starfx_shot_damage)
    "downgrade_shield": ({"shield"}, ((1, "%", "shield"), (2, "ticks", "time"))),   # Meg's Force Field: V1 % less damage taken for V2 ticks after the eject
    "heal_ulti": ({"heal"}, ((1, "lvl", "heal"),)),        # Meg's Heavy Metal: V1 at power 11 healed per enemy hit of the mech's super
    "shield_while_charged_up": ({"shield"}, ((1, "%", "shield"),)),   # Mandy's Hard Candy: V1 % less damage taken while Focused
    # Lily's Vigilance: starfx.c VIGIL_PCT % faster with an enemy within VIGIL_R ("super": the text's "Super charge radius" names
    # that range, the host gives no super charge)
    "enemy_area_increase_speed": ({"speed", "super"}, (("VIGIL_PCT", "%", "speed"),)),
    "freeze_damage": (set(), ()),   # Lou's Hypothermia: up to HYPO_PCT % less damage dealt by a frozen brawler (the text's <VALUE1> is not decoded)
    # sp5 (starfx.c; sp5_check; a (None, NAME, role) entry: starfx.c's own #define NAME, a percent)
    "reduce_all_damage_splitter": ({"damage_taken"}, ((1, "%", "damage"),)),   # R-T's Recording: V1 % less damage taken while split, head and legs
    "damage_buff_super": ({"damage_dealt"}, ((1, "%", "damage"),)),   # Rosa's Thorny Gloves: her punches V1 % more during her super ([?] V1 as a percent)
    "explosion_damage_increase": ({"damage_dealt"}, ((1, "ms", "time"), (2, "%", "damage"))),   # Mr. P's Handle With Care: every V1 ms the next explosion V2 % more
    "wall_speed": ({"speed"}, ((None, "WALL_SPEED_PCT", "speed"),)),   # Ollie's Kick, Push: starfx.c WALL_SPEED_PCT % faster by a wall (the card's status)
    "consumable_shield_charge": ({"shield"}, ((1, "", "shield"), (2, "ticks", "time"))),   # Ollie's Renegade: a V1 shield decaying over V2 ticks after his dash
    # sp6 (starfx.c; sp6_check)
    "heal_on_charge": ({"heal"}, ((1, "%", "hp"),)),        # Stu's Gaso-Heal: V1 % of max hp at his super's dash (starfx_charge)
    "bush_shield": ({"shield"}, ((1, "%", "damage"), (2, "ticks", "time"))),   # Sprout's Photosynthesis: V1 % less damage taken in a bush and V2 ticks after
    "reload_debuff": ({"reload"}, ((1, "%", "ammo"), (2, "ticks", "time"))),   # Willow's Love Is Blind: V1 % slower reload for V2 ticks after her damage
    "ulti_area_status": ({"slow"}, ()),                     # Ziggy's Thunderstruck: the card's status (FurySlowdown) on a storm's hit
    "melee_dead_center_reward": ({"speed"}, ()),            # Shade's Spooky Speedster: the card's status (GhostDeadCenterReward) at a dead-centre hit
}
STAR_STATUS = {"speed_full_ammo": ("BaseballStarPowerSpeedBoost", "SpeedBoostPercent", "%", "speed")}   # card Type -> its status row's number
STAR_CONST = {"speed_invisible": (("SPEED_INVIS_PCT", "%", "speed"),)}   # numbers of a STAR_FX effect that are starfx.c #defines
ROLE = {"damage": r"damage", "hp": r"health|hit points", "time": r"seconds?|sec\b", "ammo": r"ammo|reload", "speed": r"faster|speed",
        "super": r"super", "tokens": r"tokens?", "heal": r"heals?", "heat": r"heat", "range": r"range", "shield": r"shield"}
STAR_TRAIT = {   # the star_check.LIVE cards with no Type of their own (trait_star_power): what the host or libg's trait does
    "TrickshotDude_unique_2": {"speed"},   # starfx.c K_SPEED_LOWHP (its numbers: starfx_consts())
    "Gunslinger_unique": {"speed"},        # libg's trait ColtSpeedSp (status GunslingerStarPowerMovementSpeed); star_check's number
    "PowerLeveler_unique_2": {"super"},    # libg's trait InstantChargeSuperPercentAtStart; star_check's number
}
STARFX_C = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine", "native", "loader", "starfx.c")


def starfx_consts():
    """the #define numbers of starfx.c (SPEED_LOWHP_BELOW_PCT, SPEED_LOWHP_PCT, ...): the host's own constants (with live_numbers off)"""
    try: src = open(STARFX_C, encoding="utf-8").read()
    except OSError: return {}
    return {m.group(1): int(m.group(2)) for m in re.finditer(r"^#define\s+(\w+)\s+(?:\(live_numbers_on\(\) \? \w+ : )?(-?\d+)\b", src, re.M)}


def star_text_effects(text):
    t = re.sub(NEGATED, " ", re.sub(r"<[^>]*>", " n ", _TAG.sub("", text or "")).lower())   # placeholders hold dots: a word
    return {k for k, rx in STAR_WORDS.items() if re.search(rx, t)}


def star_host(name, ctype, values, status=None):
    """a star_check.LIVE card -> (the effects the host runs, its numbers [(value, unit "%" / "s" / "", role)]); None: not one
    the host runs itself. values: the card's Value .. Value3 as numbers; status: its StatusEffect row (a dict) for the "st:" numbers"""
    from checks import star_check as SC
    if name not in SC.LIVE: return None
    if name in STAR_TRAIT:
        if name == "TrickshotDude_unique_2":
            k = starfx_consts(); return STAR_TRAIT[name], [(k.get("SPEED_LOWHP_BELOW_PCT"), "%", "hp"), (k.get("SPEED_LOWHP_PCT"), "%", "speed")]
        return STAR_TRAIT[name], [(SC.GENERIC[name][1], "%", "super" if "super" in STAR_TRAIT[name] else "speed")]
    fx = STAR_FX.get(ctype)
    if not fx: return set(), []
    from checks import desc_values as DV
    conv = {"ms": lambda v: (v / 1000.0, "s"), "lvl": lambda v: (DV.lvl(v), ""), "": lambda v: (v, ""), "%": lambda v: (v, "%"), "s": lambda v: (v, "s"), "ticks": lambda v: (v / 20.0, "s"), "ammo/100": lambda v: (v / 100.0, ""),
            "%hp": lambda v: (DV.lvl(_hitpoints(SC.CARDS[name][2])) * v // 100, "")}   # % of the brawler's power-11 hp
    st = status or {}
    k = starfx_consts()   # an index that is a name without "st:": starfx.c's own #define (a status effect's or area's number)
    out = [(k.get(u), "%", r) if i is None   # (None, NAME, role): starfx.c's #define NAME, a percent
           else conv[u](values[i - 1] if isinstance(i, int) else _num(st.get(i[3:])) if i.startswith("st:") else k.get(i)) + (r,)
           for i, u, r in fx[1]]
    if ctype in STAR_STATUS:   # a number of the card's status row that starfx.c reads (the text's <!card.statuseffect.*>)
        row, col, u, r = STAR_STATUS[ctype]
        try: out.append((_num(next(x for x in _rows_of("status_effects_logic.csv") if x["Name"] == row).get(col)), u, r))
        except (OSError, StopIteration): pass
    if ctype in STAR_CONST:   # numbers that are starfx.c #defines
        out += [(k.get(c), u, r) for c, u, r in STAR_CONST[ctype]]
    return set(fx[0]), out


def _rows_of(name):
    from nbpc import diversity as D
    return D._rows(name)


def _hitpoints(brawler):
    """characters.csv Hitpoints of a brawler (power 1)"""
    from nbpc import diversity as D
    return int(next(r for r in D._rows("characters.csv") if r.get("Name") == brawler)["Hitpoints"])


def _clause(text, nums, k):
    """the words around the k-th placeholder: from the end of the one before it (or the sentence start) to the start of the
    one after it (or the sentence end), tags and placeholders cut out"""
    x = nums[k]; a = nums[k - 1]["at"] + len(nums[k - 1]["ph"]) if k > 0 else 0; b = nums[k + 1]["at"] if k + 1 < len(nums) else len(text)
    lo = max(text.rfind(".", a, x["at"]) + 1, a); hi = text.find(".", x["at"] + len(x["ph"]), b); hi = b if hi < 0 else hi
    return re.sub(r"<[^>]*>", " ", text[lo:x["at"]] + " " + text[x["at"] + len(x["ph"]):hi]).lower()


def star_flags(text, nums, hfx, hnums):
    """flags of a star power the host runs itself: effect (the text's effects and the host's differ, either way), number (a
    number the text shows that is not one the host uses in that place: same value, seconds against seconds, and the host
    number's role (ROLE) in the words around the placeholder, _clause)"""
    fl = []
    if star_text_effects(text) != set(hfx): fl.append("effect")
    for k, x in enumerate(nums):
        v = x.get("value")
        if v is None: continue
        aft = _TAG.sub("", text[x["at"] + len(x["ph"]):x["at"] + len(x["ph"]) + 20]).lower()
        u = "s" if x.get("unit") == "s" or re.match(r"\s*(?:seconds?|secs?)\b", aft) else ""
        cl = _clause(text, nums, k)
        if not any(hv is not None and abs(float(hv) - float(v)) < 1e-6 and (hu == "s") == (u == "s") and re.search(ROLE[r], cl)
                   for hv, hu, r in hnums):
            fl.append("number"); break
    return fl


def judge(c, m, n_shots=None, watch=None):
    """one claim against one attempt's measurements m -> (status, measured, why)"""
    from checks import super_audit as S
    lo, hi = TOL; v = float(c["value"]); w = c["what"]
    ws = (m.get("watch_ticks") or watch or S.WATCH) / 20.0
    if w in ("damage", "damage_rate"):
        got = float(m.get("damage") or 0)
        if m.get("foreign_near"): return "unchecked", got, "a foreign summon was near: its damage may count"
        if w == "damage_rate":
            if m.get("thp0") is not None and m.get("thp_min") is not None:   # issue #81: per enemy (the target's own HP lost); the
                got = float(m["thp0"] - m["thp_min"])                       # shooter's damage dealt sums every enemy in the area
            top = v * (int(ws) + 1)   # a hit at the spawn, then one each second of the watch
            if got > hi * top: return "high", got, f"{got:g} in {ws:g} s is more than {v:g}/s for the whole watch"
            if got < lo * v * min(1.0, ws): return "low", got, f"{got:g} is less than one second's {v:g}"
            return "ok", got, f"{got:g} in {ws:g} s, at most {v:g}/s"
        top = v * (n_shots or 1) if (c.get("each") or c.get("upto") or (n_shots or 1) > 1) else v
        if c.get("upto") and 0 < got <= hi * top: return "ok", got, f"{got:g}, at most {top:g}"
        if got < lo * v: return "low", got, f"{got:g} < {lo:g} x {v:g}"
        if got > hi * top: return "high", got, f"{got:g} > {hi:g} x {top:g}"
        return "ok", got, f"{got:g} for {v:g}" + (f" (up to {top:g})" if top != v else "")
    if w in ("heal", "heal_rate"):
        got = float(m.get("heal") or 0); pre = float(m.get("pre_hit") or 0); top = v * ws if w == "heal_rate" else v
        if got > hi * top: return "high", got, f"healed {got:g} > {hi:g} x {top:g}"
        if pre < lo * v: return ("capped" if got >= lo * pre and pre > 0 else "unchecked"), got, \
            f"healed {got:g}, but the pre-hit was only {pre:g}: the {v:g} is not confirmed"
        if got < lo * v: return "low", got, f"healed {got:g} < {lo:g} x {v:g} (pre-hit {pre:g})"
        return "ok", got, f"healed {got:g} for {v:g}"
    if w == "count_summon":
        got = len(m.get("summons") or [])
        return ("ok" if got == int(v) else "low" if got < v else "high"), got, f"{got} summons for {int(v)}"
    if w == "count_shot":
        got = len(m.get("projectiles") or [])
        return ("ok" if got >= int(v) else "low"), got, f"{got} projectiles for {int(v)}"
    return "unchecked", None, "not measured"


def live_numbers(d):
    """every gadget row's claims against super_audit_gadget(_2).json in folder d -> list of result dicts"""
    import json
    rs = {(r["brawler"], r["card"]): r for r in rows() if r["type"] == "gadget"}; out = []
    for stem in ("super_audit_gadget", "super_audit_gadget_2"):
        p = os.path.join(d, stem + ".json")
        if not os.path.exists(p): continue
        for b in json.load(open(p)).get("brawlers", []):
            r = rs.get((b["name"], b.get("skill"))); at = b.get("attempts") or []
            if not r: continue
            cl = claims(r["text"], r["numbers"])
            if not cl: continue
            best = next((a for a in at if a.get("class") == b.get("class")), at[0] if at else None)
            m = (best or {}).get("m") or {}
            for c in cl:
                if not best or b.get("class") in ("not_fired", "crash", "not_run"):
                    st, got, why = "unchecked", None, f"class {b.get('class')}"
                else:
                    st, got, why = judge(c, m, r["host_count"], b.get("watch"))
                out.append({"brawler": r["brawler"], "card": r["card"], "file": stem, "class": b.get("class"), **c, "status": st, "measured": got, "why": why})
    return out


def live_markdown(res, d):
    L = ["# desc_audit --live: card numbers vs the live gadget audits", "", f"Generated by `python -m checks.desc_audit --live {d}`. Numbers at power 11 (desc_values); "
         f"tolerance {TOL[0]:g}..{TOL[1]:g}.", "", "| brawler | card | audit | claim | card number | measured | result | why |", "|---|---|---|---|---|---|---|---|"]
    for x in sorted(res, key=lambda x: (x["status"] not in ("low", "high"), x["brawler"])):
        L.append(f"| {x['brawler']} | {x['card']} | {x['file']} ({x['class']}) | {x['what']}{' each' if x['each'] else ''} | {x['value']:g} | "
                 f"{'' if x['measured'] is None else format(x['measured'], 'g')} | {x['status']} | {x['why']} |")
    return "\n".join(L) + "\n"


def _rows(f):
    from nbpc import diversity as D
    return [r for r in D._rows(f) if r.get(next(iter(r)))]


def _pick(d, **kw):
    return {k: v for k, v in d.items() if v}


def _desc(tx, r):
    """a cards.csv row -> (its description TID, the EN text)"""
    tid = r.get("OverrideDescription") or ((r.get("TID") or "") + "_DESC"); return tid, tx.get(tid, "")


def _area_row(T, nm):
    """an area name -> its area_effects_logic row (through area_effects_skin's Logic), {}"""
    return T["alog"].get(T["askin"].get(nm, {}).get("Logic") or nm, {})


def _proj_cols(T, p):
    """a projectile name -> its projectiles_skin columns with the projectiles_logic row they name in LogicProjectile (else
    the row of the same name) over them"""
    return {**T["pskin"].get(p, {}), **T["plog"].get(T["pskin"].get(p, {}).get("LogicProjectile") or p, {})}


def _gadget_data(S, T, a, kind):
    """the data rows the host's kind spawns for accessories row a -> (skill, area, projectiles, summon, the charge skill's
    other areas, its ActivationSelfStatusEffects rows)"""
    obj = (a.get("CustomObject") or "").split(";")[0]
    sk = T["skill"].get(a.get("Skill") or "", {}) if a.get("Skill") else {}
    area = _area_row(T, a.get("AreaEffect") or "")
    projs = []
    if obj in T["pskin"] or obj in T["plog"]: projs = [_proj_cols(T, obj)]
    if kind == "shot": projs = [_proj_cols(T, p) for p in (sk.get("Projectiles") or "").split(";") if p][:1]
    if kind == "skill_area": area = _area_row(T, sk.get("AreaEffectObject") or "")
    summon = T["char"].get(obj, {}) if kind == "summon" else None
    areas2, self_st = [], []
    if kind == "charge":   # gadget.c CHARGE: the skill (Skill, or activate_skill's CustomObject), its take-off / landing areas
        sk = S.charge_skill(a) or {}; srow = S._status_named()
        for k in ("AreaEffectObject", "AreaEffectObject2"):
            ao = sk.get(k) or ""
            if ao: areas2.append(_area_row(T, ao))
        area = areas2[0] if areas2 else {}
        self_st = [srow.get(x, {}) for x in (sk.get("ActivationSelfStatusEffects") or "").split(";") if x]
    if kind == "summon": area = _area_row(T, summon.get("AreaEffect") or "")   # the summon's own area (superfix_summon_area)
    return sk, area, projs, summon, areas2, self_st


def _gadget_host(T, kind, a, sk, area, projs, summon, areas2, self_st):
    """(host_effects (None without a kind), host_traits) of a gadget row's data, with the charge skill's landing area, a
    chained projectile (Griff's piggy bank) and the areas the projectiles spawn on landing"""
    hfx = host_effects(kind, area, projs, sk, a, summon, self_st) if kind else None
    tr = host_traits(kind, area, projs, sk, a, summon)
    for ar in areas2[1:]: hfx |= host_effects(kind, ar); tr |= host_traits(kind, ar)
    pq = list(projs)
    for p in projs:   # a chained projectile (Griff's piggy bank) spawns its own areas
        if p.get("ChainBullet") in T["plog"] or p.get("ChainBullet") in T["pskin"]: pq.append(_proj_cols(T, p["ChainBullet"]))
    tr |= host_traits(kind, None, pq[len(projs):])
    for p in pq:   # the areas the projectile spawns on landing
        for k in ("SpawnAreaEffectObject", "SpawnAreaEffectObject2"):
            ao = p.get(k) or ""
            if ao: tr |= host_traits(kind, _area_row(T, ao))
    return hfx, tr


def _gadget_row(S, V, T, tx, cards, acc, b, cid, an, kind):
    """one gadget card's row (b: the brawler, cid: its card data id, an: its accessories row name, kind: gadget_kind)"""
    a = acc.get(an, {}); masked = an in S.MASKED
    if masked and a: kind = S.gadget_kind(a, masked=False)
    r = cards[("5", an)][1] if ("5", an) in cards else next((c for (m, n), (i, c) in cards.items() if i == cid), {})
    tid, text = _desc(tx, r)
    obj = (a.get("CustomObject") or "").split(";")[0]
    sk, area, projs, summon, areas2, self_st = _gadget_data(S, T, a, kind)
    it = T["item"].get(obj, {}) if kind == "item" else {}
    hfx, tr = _gadget_host(T, kind, a, sk, area, projs, summon, areas2, self_st)
    fl = flags_for(kind, text, a, sk, hfx, sk.get("BehaviorType") == "AimableArea", tr) if kind else []
    nums = V.values(an, text); sh = host_shield(kind, a)
    if kind and (number_flag(kind, text, nums, a, sk) or shield_flag(text, nums, sh)): fl.append("number")
    return {"type": "gadget", "brawler": b, "card": an, "id": cid, "kind": kind, "masked": masked, "tid": tid, "text": text,
            "numbers": nums, "filled": V.fill(an, text),
            "values": [r.get("Value", ""), r.get("Value2", ""), r.get("Value3", "")], "accessory": _pick(a),
            "data": {"projectile": _pick(projs[0]) if projs else {}, "area": _pick(area), "item": _pick(it), "skill": _pick(sk)},
            "host_effects": sorted(hfx or ()), "host_numbers": ["%s%% shield" % V.fmt(sh[0]), "%ss" % V.fmt(sh[1])] if sh else [],
            "host_count": host_count(kind, a, sk) if kind else None, "flags": fl}


def _status_row(name):
    """a status_effects_logic.csv row by Name ({} for none)"""
    if not name: return {}
    from nbpc import diversity as D
    return next((x for x in D._rows("status_effects_logic.csv") if x.get("Name") == name), {})


def _star_row(SA, V, tx, r, cid):
    """one star power card's row (r: its cards.csv row, cid: its card data id)"""
    tid, text = _desc(tx, r); nums = V.values(r["Name"], text)
    vals = [r.get("Value", ""), r.get("Value2", ""), r.get("Value3", "")]
    host = star_host(r["Name"], r.get("Type", ""), [_num(v) for v in vals], _status_row(r.get("StatusEffect")))
    kind = "live" if r["Name"] in SA.LIVE else ("trait" if r["Name"] in STAR_TRAIT and r["Name"] != "TrickshotDude_unique_2" else "host") if host else "off"
    hfx, hnums = host or (set(), [])
    return {"type": "star", "brawler": r["Target"], "card": r["Name"], "id": cid, "kind": kind, "masked": False,
            "tid": tid, "text": text, "numbers": nums, "filled": V.fill(r["Name"], text), "values": vals,
            "accessory": {}, "data": {"type": r.get("Type", ""), "projectiles": r.get("Projectiles", "")},
            "host_effects": sorted(hfx), "host_numbers": [V.fmt(v) + u for v, u, _ in hnums], "host_count": None,
            "flags": star_flags(text, nums, hfx, hnums) if host else []}


def rows():
    """all card rows (dicts), gadgets (`_gadget_row`) then star powers (`_star_row`)"""
    from checks import super_audit as S, star_audit as SA, desc_values as V
    from nbpc import diversity as D
    T = S._tables(); tx = S._texts()
    acc = {r["Name"]: r for r in _rows("accessories.csv")}
    named = [r for r in D._rows("cards.csv") if r[next(iter(r))]]   # card data ids count the named cards.csv rows
    cards = {(r.get("MetaType"), r["Name"]): (23 * 1000000 + k, r) for k, r in enumerate(named)}
    out = [_gadget_row(S, V, T, tx, cards, acc, b, cid, an, kind) for b, gs in S.all_gadgets().items() for cid, an, kind in gs]
    for k, r in enumerate(named):
        cid = 23 * 1000000 + k
        if r.get("MetaType") == "4" and r.get("Target") and (r.get("Disabled") or "").lower() != "true":
            out.append(_star_row(SA, V, tx, r, cid))
    return out


def flagged(live_only=True, type="gadget"):
    """the rows with at least one flag (live_only: gadgets the host runs, not masked, and the star powers star_check.LIVE
    hands out; type: "gadget", "star" or None for both)"""
    return [r for r in rows() if r["flags"] and (type is None or r["type"] == type)
            and (not live_only or r["kind"] not in (None, "off") and not r["masked"])]


def markdown(rs):
    from checks import desc_values as V
    L = ["# desc_audit: card descriptions vs the host", "", "Generated by `python -m checks.desc_audit` (do not edit by hand). Flags: " + ", ".join(FLAGS) + ".", "",
         "Text: the EN description with the numbers the game shows at power %d filled in (desc_values; a placeholder left in the text is not decoded). Numbers: each placeholder's value and source. "
         "Host effects of a host / trait star power: in brackets the numbers the host uses." % V.LEVEL, "",
         "| brawler | card | kind | flags | text | numbers | Value / 2 / 3 | host effects | host count | accessory | data |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    cell = lambda x: str(x).replace("|", "\\|").replace("\n", " ")
    for r in rs:
        acc = ", ".join(f"{k}={v}" for k, v in r["accessory"].items() if k in ("Type", "SubType", "Range", "RequireEnemyInRange", "CustomObject", "CustomValue1", "CustomValue2", "CustomValue3", "CustomValue4", "AreaEffect", "Skill", "ActiveTicks"))
        d = "; ".join(f"{k}: " + ", ".join(f"{a}={b}" for a, b in v.items() if a in ("Type", "Damage", "Radius", "PushbackStrength", "StunLengthMS", "StunTicks", "HealOwnPercent", "NumBulletsInOneAttack", "BehaviorType", "Projectiles", "AreaEffectObject")) if isinstance(v, dict) and v else f"{k}: {v}" for k, v in r["data"].items() if v)
        nums = "; ".join(f"{V.fmt(x['value'])}{x['unit']} ({x['src'] if x['value'] is not None else x['why']})" for x in r.get("numbers", []))
        L.append("| " + " | ".join(cell(x) for x in (r["brawler"], f"{r['card']} ({r['id']})", r["kind"] + (" (masked)" if r["masked"] else "") if r["kind"] else r["kind"], " ".join(r["flags"]), f"{r['tid']}: {r.get('filled', r['text'])}",
                 nums, "/".join(v or "-" for v in r["values"]), " ".join(r["host_effects"]) + (" (%s)" % ", ".join(r["host_numbers"]) if r.get("host_numbers") else ""), r["host_count"] if r["host_count"] is not None else "", acc, d)) + " |")
    return "\n".join(L) + "\n"


def _check():
    ok = lambda kind, text, **kw: flags_for(kind, text, **kw)
    # a skin projectile reads the logic row its LogicProjectile names
    T = {"pskin": {"SkinP": {"LogicProjectile": "LogicP", "FileName": "f"}}, "plog": {"LogicP": {"Speed": "3000"}}}
    assert _proj_cols(T, "SkinP") == {"LogicProjectile": "LogicP", "FileName": "f", "Speed": "3000"}
    assert _proj_cols(T, "LogicP") == {"Speed": "3000"}
    # effect: a heal text on a damage shot; damage text on a heal
    assert "effect" in ok("shot", "Throws a healing potion", hfx=host_effects("shot"))
    assert "effect" not in ok("shot", "Fires a shot dealing <VALUE1> damage", hfx=host_effects("shot"))
    assert "effect" in ok("heal_now", "Deals <VALUE1> damage to enemies", hfx=host_effects("heal_now"))
    assert "effect" not in ok("heal_now", "Heals 60% of the damage taken", hfx=host_effects("heal_now"))
    assert "heal" not in text_effects("slows all enemies hit and stops them healing momentarily")   # Wendy's grenade
    assert "effect" not in ok("area", "Slows enemies", hfx=host_effects("area", {"Type": "StatusEffect"}))
    assert host_effects("summon", {"Type": "Dot", "Damage": "100"}) == {"status", "damage"}   # Janet's speaker: its Dot area
    assert host_effects("summon", {"Type": "StatusEffect"}) == {"status"}                     # Bea's pot: a slow, no damage
    assert "effect" in ok("area", "Stuns enemies", hfx=host_effects("area", {"Type": "Damage", "Damage": "100"}))
    # aim
    assert "aim" in ok("repeat", "Pops a shot at the closest enemy", hfx={"damage"}, acc={"CustomValue1": "5"})
    assert "aim" not in ok("area", "Hits the closest enemy", hfx={"damage"})
    # range
    assert "range" in ok("shot", "x", acc={"RequireEnemyInRange": "true"}, hfx=set())
    assert "range" not in ok("shot", "x", acc={}, hfx=set())
    # count
    assert "count" in ok("repeat", "Pops a defensive shot", acc={"CustomValue1": "5", "ActiveTicks": "20"}, hfx={"damage"})   # 4 shots
    assert "count" not in ok("repeat", "Fires a homing missile at all enemies", acc={"Type": "repeat_shot", "SubType": "1", "CustomValue1": "5", "ActiveTicks": "100"}, hfx={"damage"})
    assert host_count("repeat", {"Type": "repeat_shot", "SubType": "4", "CustomValue1": "1", "ActiveTicks": "1", "CustomValue3": "3"}) == 3
    assert host_count("repeat", {"CustomValue1": "4", "ActiveTicks": "16"}) == 4 and host_count("repeat", {"CustomValue1": "1", "ActiveTicks": "99"}) == 20
    assert "count" in ok("shot", "Fires shots in a row", skill={"NumBulletsInOneAttack": "1"}, hfx={"damage"})
    assert "count" not in ok("shot", "Fires a shot", skill={"NumBulletsInOneAttack": "1"}, hfx={"damage"})
    assert "count" not in ok("shot", "Fires a big bullet that splits into <VALUE1> smaller bullets", skill={}, hfx={"damage"})
    assert "count" not in ok("repeat", "Sprays a barrage of shots", acc={"Type": "spin_shoot", "CustomValue1": "1", "ActiveTicks": "15"}, hfx={"damage"})
    # a TargetFriends repeat row heals (Barley's potion); any other repeat row deals damage
    tf = {"Type": "repeat_shot", "SubType": "1", "TargetFriends": "true", "CustomValue1": "5", "ActiveTicks": "30", "Range": "10"}
    assert host_effects("repeat", acc=tf) == {"heal"} and host_effects("repeat", acc={}) == {"damage"}
    assert not ok("repeat", "Throws a healing potion at nearby allies", acc=tf, hfx=host_effects("repeat", acc=tf))
    assert "effect" in ok("repeat", "Heals allies", acc={}, hfx=host_effects("repeat", acc={}))
    assert "push" in host_effects("item", acc={"Name": "Blower_Stopper"}) and "push" not in host_effects("item", acc={"Name": "x"})
    assert "stun" in host_effects("area", {"Type": "Stun"})
    assert host_effects("charge", skill={"BooleanAttributes": "Reload"}) == {"move", "reload"} and host_effects("dash", acc={"SubType": "3", "CustomValue3": "100"}) == {"move", "reload"}
    assert host_effects("charge", {"Type": "DamageDrain", "Damage": "2200"}) == {"move", "damage"} and "shield" in host_effects("charge", self_st=[{"ShieldPercent": "100"}])
    assert host_effects("dash", {"Type": "Stun"}) == {"move", "stun"}
    assert host_effects("shot", skill={"SpawnedItem": "I"}) == {"damage", "item"} and "status" in host_effects("shot", skill={"SummonedCharacters": "C"})
    # behaviour flags
    bf = lambda text, *tr: behaviour_flags(text, set(tr))
    assert bf("Fires a bullet that splits into 3 smaller bullets") == ["split"] and not bf("Fires a bullet that splits into 3", "split")
    assert bf("Shoots a homing missile") == ["homing"] and bf("Spiders follow the closest target") == ["homing"] and not bf("Homing missile", "homing")
    assert bf("Moves 30% faster for 3 seconds") == ["speed"] and not bf("Moves faster", "speed") and not bf("Slows by <!x.speedreducepercent>%")
    assert bf("Destroys walls and deals damage") == ["terrain"] and not bf("Destroys walls", "terrain") and bf("Goes through walls") == ["terrain"]
    assert bf("Throws a bomb") == []
    assert host_traits("shot", projs=[{"ChainBullet": "X"}]) == {"split"} and "homing" in host_traits("shot", projs=[{"IsHomingMissile": "true"}])
    assert "terrain" in host_traits("shot", projs=[{"PassesEnvironment": "true"}]) and "speed" in host_traits("repeat", acc={"StatusEffectSelf": "Boost"})
    assert "homing" in host_traits("repeat", projs=[{"SteerStrength": "4"}])
    assert "split" in ok("shot", "Splits into bullets", hfx=set(), traits=set()) and "split" not in ok("shot", "Splits into bullets", hfx=set())
    # numbers: which placeholders are claims, and the live judgement
    ph = lambda t, *vals: [{"ph": m.group(0), "at": m.start(), "value": v, "unit": u} for m, (v, u) in zip(re.finditer(r"<VALUE\d>", t), vals)]
    t = "Janet deploys a speaker that deals <c00cc00><VALUE1></c> damage per second to all enemies"
    assert claims(t, ph(t, (200, ""))) == [{"what": "damage_rate", "value": 200, "ph": "<VALUE1>", "each": False}]
    t = "Ruffs throws down <VALUE1> sandbags as cover. Each one has <VALUE2>% of Ruffs' max health."
    assert [c["what"] for c in claims(t, ph(t, (3, ""), (40, "")))] == ["count_summon"]
    t = "Each dynamite deals <VALUE1> damage. Lasts <VALUE2> seconds and heals <VALUE3> health"
    cl = claims(t, ph(t, (2400, ""), (3, "s"), (1600, "")))
    assert [(c["what"], c["each"]) for c in cl] == [("damage", True), ("heal", False)], cl
    t = "Bea unleashes <VALUE1> angry bees"; assert claims(t, ph(t, (4, "")))[0]["what"] == "count_shot"
    assert number_flag("repeat", t, ph(t, (4, "")), {"CustomValue1": "4", "ActiveTicks": "16"}) is False
    assert number_flag("repeat", t, ph(t, (4, "")), {"CustomValue1": "4", "ActiveTicks": "8"}) is True    # the host fires 2
    dmg = {"what": "damage", "value": 2480, "each": False}
    assert judge(dmg, {"damage": 2480})[0] == "ok" and judge(dmg, {"damage": 1240})[0] == "low" and judge(dmg, {"damage": 4000})[0] == "high"
    assert judge({**dmg, "each": True}, {"damage": 4000}, n_shots=2)[0] == "ok"
    rate = {"what": "damage_rate", "value": 200, "each": False}
    assert judge(rate, {"damage": 1640, "watch_ticks": 81})[0] == "high" and judge(rate, {"damage": 700, "watch_ticks": 80})[0] == "ok"
    assert judge(rate, {"damage": 1640, "thp0": 7800, "thp_min": 6800, "watch_ticks": 81})[0] == "ok"   # #81: two enemies in Janet's area
    heal = {"what": "heal", "value": 3200, "each": False}
    assert judge(heal, {"heal": 600, "pre_hit": 600})[0] == "capped" and judge(heal, {"heal": 3200, "pre_hit": 4000})[0] == "ok"
    assert judge(heal, {"heal": 1000, "pre_hit": 4000})[0] == "low" and judge(heal, {"heal": 0, "pre_hit": 0})[0] == "unchecked"
    assert judge({"what": "count_summon", "value": 3}, {"summons": ["a", "b", "c"]})[0] == "ok"
    # a shield's numbers (#58): percent and seconds against the row's ShieldPercent / ShieldTicks
    assert host_shield("area", {"ShieldPercent": "50", "ShieldTicks": "21"}) == (50.0, 1.05) and host_shield("shot", {"ShieldPercent": "50", "ShieldTicks": "21"}) is None
    t = "Tick gains a <VALUE3>% shield for <VALUE1> seconds."; ph3 = [{"ph": "<VALUE3>", "at": 13, "value": 50, "unit": ""}, {"ph": "<VALUE1>", "at": t.index("<VALUE1>"), "value": 1, "unit": "s"}]
    assert not shield_flag(t, ph3, (50.0, 1.05)) and shield_flag(t, ph3, (40.0, 1.05)) and shield_flag(t, ph3, (50.0, 2.0))
    # star powers the host runs itself: their own text words, and the flags against the host's model
    assert star_text_effects("When Bull falls below <VALUE1>% health, his reload speed doubles!") == {"reload"}
    assert star_text_effects("Rico runs <!card.component[0].values[2]>% faster when his health falls below 40%.") == {"speed"}
    assert star_text_effects("Every 2 seconds, Griff regains up to 15% of his missing health.") == {"heal"}
    assert star_text_effects("he gains a shield that reduces all damage he takes by <VALUE2>%.") == {"shield", "damage_taken"}
    assert star_text_effects("Crow deals <c00cc00>+<VALUE1>%</c> damage with his attack") == {"damage_dealt"}
    t = "Every <!card.value2.ticksasseconds> seconds, Griff regains up to <!card.value1>% of his missing health."
    nm = [{"ph": "<!card.value2.ticksasseconds>", "at": 6, "value": 2, "unit": "s"}, {"ph": "<!card.value1>", "at": t.index("<!card.value1>"), "value": 15, "unit": ""}]
    assert star_flags(t, nm, {"heal"}, [(15, "%", "hp"), (2.0, "s", "time")]) == []
    assert star_flags(t, nm, {"heal"}, [(15, "%", "hp"), (40, "s", "time")]) == ["number"]          # V2 read as seconds, not ticks
    assert star_flags(t, nm, {"heal"}, [(2, "%", "hp"), (15, "%", "hp")]) == ["number"]             # the 2 s is no percent
    assert star_flags(t, nm, {"damage_dealt"}, [(15, "%", "hp"), (2.0, "s", "time")]) == ["effect"]
    t = "Crow deals +<VALUE1>% damage with his attack and Super to targets with <VALUE2>% or less health."
    nm = [{"ph": "<VALUE1>", "at": t.index("<VALUE1>"), "value": 30, "unit": ""}, {"ph": "<VALUE2>", "at": t.index("<VALUE2>"), "value": 50, "unit": ""}]
    assert star_flags(t, nm, {"damage_dealt"}, [(30, "%", "damage"), (50, "%", "hp")]) == []
    assert star_flags(t, nm, {"damage_dealt"}, [(50, "%", "damage"), (30, "%", "hp")]) == ["number"]   # the roles swapped
    assert star_flags("Moves 20% faster", [], {"speed", "reload"}, []) == ["effect"]   # the host does more than the text
    try:
        rs = rows()
    except Exception as e:
        print(f"desc_audit: flag rules ok; game data not available ({type(e).__name__}), real-data checks skipped"); return
    g = [r for r in rs if r["type"] == "gadget"]
    assert g and len({r["card"] for r in g}) == len(g)
    pi = next(r for r in g if r["card"] == "Sniper_HandGun")
    # Piper's Auto Aimer (issue #54): one shot at the closest enemy within Range, main attack Damage x CustomValue1 %, its push
    assert "closest enemy" in pi["text"] and pi["kind"] == "auto_aim" and not pi["flags"] and pi["host_count"] == 1, pi
    assert {"damage", "push"} <= set(pi["host_effects"]), pi["host_effects"]
    assert "aim" in ok("repeat", "Pops a shot at the closest enemy", hfx={"damage"}, acc={"Range": "7"}) and "range" in ok("repeat", "x", acc={"Range": "7"}, hfx=set())
    for sub in ("1", "5"):   # these pick their targets within Range themselves
        a5 = {"Type": "repeat_shot", "SubType": sub, "Range": "9", "RequireEnemyInRange": "true", "CustomValue1": "5", "ActiveTicks": "5"}
        assert not {"aim", "range"} & set(ok("repeat", "Screams towards the nearest enemy", acc=a5, hfx={"damage"})), sub
    assert not ok("auto_aim", "Pops a defensive shot at the closest enemy", acc={"Range": "7", "RequireEnemyInRange": "true"}, hfx={"damage", "push"})
    # the repeat_shot / spin_shoot volleys (#54 redo) and Gale's WindWall: their texts match what the host does
    for c in ("Barkeep_HealPotion", "HookDude_Homing", "TntDude_Spin", "Leaper_Shotgun", "Blower_Stopper", "BarrelBot_Spin",
              "BeeSniper_ExtraBee", "FireDude_FlameShield", "KickerDude_Mines"):   # the last four since issue #63
        r = next(r for r in g if r["card"] == c); assert not r["masked"] and r["kind"] in ("repeat", "item") and not r["flags"], (c, r["flags"])
    for c in ("BowDude_Totem", "Speedy_Rewind", "HammerDude_Pull", "AssaultShotgun_Bomb", "Ninja_InvisibleArea", "Gladiator_Amp",
              "MagicalGirl_FlyArea"):   # issue #64: unmasked, their texts match the host
        r = next(r for r in g if r["card"] == c); assert not r["masked"] and r["kind"] == "shot" and not r["flags"], (c, r["flags"])
    assert "item" in next(r for r in g if r["card"] == "Gladiator_Amp")["host_effects"]
    assert "status" in next(r for r in g if r["card"] == "BowDude_Totem")["host_effects"] and "heal" not in text_effects("loses its health")
    assert "heal" in next(r for r in g if r["card"] == "Barkeep_HealPotion")["host_effects"]
    assert "push" in next(r for r in g if r["card"] == "Blower_Stopper")["host_effects"]
    for c in ("TrickshotDude_BounceHeal", "TntDude_Spin", "Mummy_Acid", "AssaultShotgun_Bomb"):   # real splitting / speed / wall data
        assert not {"split", "homing", "speed", "terrain"} & set(next(r for r in g if r["card"] == c)["flags"]), c
    for c in ("KickerDude_Sweep", "BarrelBot_Spin", "TrickshotDude_BounceHeal"):   # rules that once flagged them wrongly
        assert not next(r for r in g if r["card"] == c)["flags"], c
    assert all(not r["flags"] for r in rs if r["kind"] in (None, "off"))
    by = {r["card"]: r for r in g}
    for c, want in (("Sniper_HandGun", [("damage", 180)]), ("BeeSniper_ExtraBee", [("count_shot", 4), ("damage", 1200)]), ("HammerDude_Pull", [("damage", 2480)]),
                    ("JetpackGirl_DamageTower", [("damage_rate", 200)]), ("Ruffs_Cover", [("count_summon", 3)]), ("Gladiator_Amp", [("heal", 3200)]),
                    ("Barkeep_HealPotion", [("heal_rate", 810)])):
        got = [(x["what"], x["value"]) for x in claims(by[c]["text"], by[c]["numbers"])]
        assert got == want, (c, got)
    assert "<VALUE" not in by["JetpackGirl_DamageTower"]["filled"] and "200 damage per second" in by["JetpackGirl_DamageTower"]["filled"]
    assert by["ClusterBombDude_Explosion"]["host_numbers"] == ["50% shield", "1.05s"] and "number" not in by["ClusterBombDude_Explosion"]["flags"]
    from checks import star_check as SC
    sp = {r["card"]: r for r in rs if r["type"] == "star"}
    assert {c for c, r in sp.items() if r["kind"] in ("host", "trait")} == set(SC.LIVE), "star_check.LIVE rows"
    assert sp["AssaultShotgun_unique_2"]["host_numbers"] == ["15%", "2s"] and sp["TrickshotDude_unique_2"]["host_numbers"] == ["40%", "35%"]
    assert [x["value"] for x in sp["TrickshotDude_unique_2"]["numbers"]] == [35, 40] and [x["value"] for x in sp["Gunslinger_unique"]["numbers"]] == [13]
    assert sp["BullDude_unique"]["host_effects"] == ["reload"] and sp["Gunslinger_unique"]["kind"] == "trait"
    assert all(not r["flags"] for r in sp.values() if r["kind"] in ("live", "off"))
    # Crow's Carrion Crow: the text shows Value2 / Value1 (+30 % damage at 50 % hp), starfx.c runs +Value1 % at Value2 % hp
    assert [r["card"] for r in flagged(type="star")] == ["Crow_unique_2"] and sp["Crow_unique_2"]["flags"] == ["number"]
    print(f"desc_audit: ok ({len(rs)} rows, {len(flagged())} gadgets and {len(flagged(type='star'))} star powers flagged, "
          f"{sum(x['value'] is not None for r in g for x in r['numbers'])} of {sum(len(r['numbers']) for r in g)} gadget numbers resolved)")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true")
    ap.add_argument("--live", default="", help="folder of super_audit_gadget.json / super_audit_gadget_2.json: the card numbers against them")
    a = ap.parse_args()
    if a.check: return _check()
    if a.live:
        import json
        res = live_numbers(a.live); bad = [x for x in res if x["status"] in ("low", "high")]
        if not res: print(f"no gadget audit json with numbered claims in {a.live}"); return 1
        cnt = {k: sum(x["status"] == k for x in res) for k in ("ok", "low", "high", "capped", "unchecked")}
        print(f"{len(res)} claims: " + ", ".join(f"{v} {k}" for k, v in cnt.items()))
        for x in bad: print(f"  {x['brawler']:15} {x['card']:28} {x['what']:12} card {x['value']:g}  measured {x['measured']:g}  {x['status']}: {x['why']}")
        open(os.path.join(a.live, "desc_numbers.md"), "w").write(live_markdown(res, a.live))
        json.dump(res, open(os.path.join(a.live, "desc_numbers.json"), "w"), indent=1)
        print("wrote", os.path.join(a.live, "desc_numbers.md"))
        return 1 if bad else 0
    rs = rows(); fl = [r for r in rs if r["flags"]]
    gd = [r for r in rs if r["type"] == "gadget"]; st = [r for r in rs if r["type"] == "star"]
    print(f"{len(gd)} gadget rows ({sum(r['kind'] is not None for r in gd)} implemented), {len(st)} star rows ({sum(r['kind'] == 'live' for r in st)} live, "
          f"{sum(r['kind'] in ('host', 'trait') for r in st)} host / trait); {len(fl)} flagged")
    for r in fl: print(f"  {r['brawler']:15} {r['card']:28} {r['kind']:10} {' '.join(r['flags'])}" + ("   (masked)" if r["masked"] else ""))
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "notes", "desc_audit.md")
    open(p, "w", encoding="utf-8").write(markdown(rs)); print("wrote", p)


if __name__ == "__main__":
    sys.exit(main())
