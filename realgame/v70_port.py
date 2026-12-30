"""Port the brawlers newer than this build from the v70 game tables into this build's tables (bsrl-sim issue #31): Cosmo
(`Attractor`), Vince (`Stacker`), Thunder Frogs (`FrogWizard`), Rey (`Tracker`) and Ruby (`CardDealer`).

The host runs build 68's libg, which has no rows for brawlers released after it. This writes the v70 rows of these
brawlers, mapped to build 68's columns, at the end of the tables the host loads (`$NBHOST_APK/assets/csv_logic`), so
their ids come after every 68 row and no existing id moves. What libg 68 has no code for is not copied: it is listed in
`LEFT_TO_HOST` and implemented by the host (`engine/native/loader/newbrawl.c` for Cosmo and Vince, `newbrawl_nov.c` for
Thunder Frogs, Rey and Ruby). Cosmo's and Vince's star powers, gadgets and hypercharges come along (`KIT_*`: their cards
and the rows those name).

    python -m realgame.v70_port SRC            # SRC = BSRL's dev/docs/game_data/game_csvs.csv (v70 long table) or a v70 csv_logic
    python -m realgame.v70_port SRC --dry      # print what it would write, change nothing
    python -m realgame.v70_port --undo         # put back the build 68 tables (kept as <table>.v68)
    python -m realgame.v70_port --check        # self-check on a small fake v70 table (no game files)

Once ported, `obs_v5.hero_names()` / `env_v5.heroes()` list them (they own an unlock card), so they join the battle pool.
The observation's shape does not change (identity = the brawler's 13 stats); exported policies list them. A row already in
the tables is skipped, so a port run on tables that hold an earlier port adds only what is missing.

Rules for what is copied (Randy, 2026-12-07: a behaviour from one source goes in; numbers only where confirmed, and the
game's own tables count as confirmed):
- every number comes from the v70 row as it is; a v70 column build 68 does not have is dropped (`dropped` in the report);
- a word that v70 writes where build 68 writes a number (`ENUM_COLS`: AttackPattern, ChargeType, SkillChangeType, ...) is
  turned into 68's number through the rows both builds have (`enum_map`); a word no shared row shows is dropped;
- a reference to a row that neither build 68 nor this port has is dropped (`unresolved`);
- `VALUE_FIX` changes a few values for the host's code (each with its reason), `COLUMN_MAP` maps a v70 column to 68's;
- skins: build 68 has no models for them, so each gets a skin row that reuses a stand-in brawler's model (`STAND_IN`).
  Only the rendered look changes; the battle logic does not read the model. A projectile's skin row is a
  stand-in's look, but the logic build 68 keeps there (`SKIN_LOGIC_COLS`: the area it spawns, its statuses) comes from the
  v70 logic row, never from the stand-in.
"""
import argparse, csv, io, os, re, shutil, sys

PORTED_HEROES = ("Attractor", "Stacker", "FrogWizard", "Tracker", "CardDealer")   # characters.csv codenames: Cosmo, Vince,
#                                                                                 Thunder Frogs, Rey, Ruby
# v70 rows to copy, per table, in order. Rows referenced from these but missing here or in build 68 are dropped.
# Cosmo's and Vince's star powers, gadgets and hypercharges: the cards and what they name (newbrawl.c does what libg 68 lacks)
KIT_CARDS = ["Attractor_unique_1", "Attractor_unique_2", "Attractor_gadget_1", "Attractor_gadget_2", "Attractor_overcharge",
             "Stacker_unique_1", "Stacker_unique_2", "Stacker_gadget_1", "Stacker_gadget_2", "Stacker_overcharge"]
KIT_PROJ = ["AttractorGadgetPushbackProjectile", "AttractorGadgetGroundedProjectile", "StackerGadgetProjectile",
            "AttractorSuperProjectileMagnetOvercharged", "StackerOverchargedUltiProjectile"]
KIT_AREA = ["AttractorGadgetPushbackArea", "AttractorGadgetGroundedArea", "StackerGadgetDamageArea", "StackerGadgetPetAutocollectArea"]
KIT_STATUS = ["AttractorGadgetGroundedStatus", "AttractorOverchargeRoot"]
PORT = {
    "characters.csv": ["Attractor", "Stacker", "FrogWizard", "Tracker", "CardDealer", "StackerOverchargedPet"],
    "skills.csv": ["AttractorWeapon", "AttractorUlti", "StackerWeapon", "StackerUlti", "StackerUltiLevel1",
                   "StackerUltiLevel2", "StackerUltiLevel3",
                   "FrogWizardWeapon1", "FrogWizardWeapon2", "FrogWizardUlti1", "FrogWizardUlti2", "FrogWizardUlti3",
                   "TrackerWeapon", "TrackerUlti", "CardDealerWeapon", "CardDealerUlti",
                   "StackerOverchargedUlti", "AttractorGadgetPushback", "AttractorGadgetGrounded", "StackerGrenadeGadgetSkill"],
    "projectiles_logic.csv": ["AttractorCarrierProjectile", "AttractorOrbiterProjectile", "AttractorOrbiterProjectile2",
                              "AttractorOrbiterProjectile3", "AttractorSuperProjectileMagnet", "StackerProjectile",
                              "StackerUltiProjectile",
                              "FrogWizardProjectile1", "FrogWizardProjectile2", "TrackerProjectile",
                              "TrackerUltiMarkedProjectile", "CardDealerProjectile", "CardDealerProjectile2",
                              "CardDealerUltiProjectile", "CardDealerUltiExplosionProjectile"] + KIT_PROJ,
    "projectiles_skin.csv": ["AttractorCarrierProjectile", "AttractorOrbiterProjectile", "AttractorOrbiterProjectile2",
                             "AttractorOrbiterProjectile3", "AttractorSuperProjectileMagnet", "StackerProjectile",
                             "StackerUltiProjectile",
                             "FrogWizardProjectile1", "FrogWizardProjectile2", "TrackerProjectile",
                             "TrackerUltiMarkedProjectile", "CardDealerProjectile", "CardDealerProjectile2",
                             "CardDealerUltiProjectile", "CardDealerUltiExplosionProjectile"] + KIT_PROJ,
    "area_effects_logic.csv": ["AttractorProjectileMagnetAreaStatuses", "FrogWizardWeaponArea", "FrogWizardUltiArea",
                               "CardDealerSuperArea"] + KIT_AREA,
    "area_effects_skin.csv": ["AttractorProjectileMagnetAreaStatuses", "FrogWizardWeaponArea", "FrogWizardUltiArea",
                              "CardDealerSuperArea"] + KIT_AREA,
    "status_effects_logic.csv": ["AttractorProjectileMagnetStatus", "StackerDebuffSuper", "StackerDebuffSlow",
                                 "TrackerUltiChannel", "TrackerCardDealerSynergySpeedBoost"] + KIT_STATUS,
    "status_effects_skin.csv": ["AttractorProjectileMagnetStatus", "StackerDebuffSuper", "StackerDebuffSlow",
                                "TrackerUltiChannel", "TrackerCardDealerSynergySpeedBoost"] + KIT_STATUS,
    "accessories.csv": ["Attractor_Pushback", "Attractor_Grounded", "Stacker_Accessory_1", "Stacker_Accessory_2"],
    "traits.csv": ["AttractorProjectileMagnet_SteerStrength", "AttractorProjectileMagnet_SteerIgnoreTicks",
                   "AttractorProjectileMagnet_SteerHomeDistance", "AttractorProjectileMagnet_OverrideTravelType"],
    "cards.csv": ["Attractor_unlock", "Attractor_hp", "Attractor_abi", "Attractor_ulti",
                  "Stacker_unlock", "Stacker_hp", "Stacker_abi", "Stacker_ulti",
                  "FrogWizard_unlock", "FrogWizard_hp", "FrogWizard_abi", "FrogWizard_ulti",
                  "Tracker_unlock", "Tracker_hp", "Tracker_abi", "Tracker_ulti",
                  "CardDealer_unlock", "CardDealer_hp", "CardDealer_abi", "CardDealer_ulti"] + KIT_CARDS,
}
# localization/texts.csv: the display names (env_v5.hero_table, the bot's name reader)
TEXTS = ["TID_ATTRACTOR", "TID_STACKER", "TID_FROG_WIZARD", "TID_TRACKER", "TID_CARD_DEALER"]
# skins: v70 skin -> build 68 skin whose model / animations it reuses (copied row, Name / Character changed)
STAND_IN = {"AttractorDefault": ("MechanicDefault", "Attractor"),     # Jessie's model for Cosmo
            "StackerDefault": ("GunSlingerDefault", "Stacker"),       # Colt's (Vince's VideoLink is ColtTutorial)
            "FrogWizardDefault": ("BarkeepDefault", "FrogWizard"),    # Barley's (both artillery)
            "TrackerDefault": ("SniperDefault", "Tracker"),           # Piper's (both marksmen)
            "CardDealerDefault": ("BlackholeDefault", "CardDealer"),  # Tara's (Ruby's VideoLink is TaraTutorial)
            "StackerOverchargedPetDefault": ("SpawnerPetDefault", "StackerOverchargedPet")}   # a pet's model for Bug Swarm's
# projectile skins: v70 projectile -> build 68 projectile skin whose sprites it reuses (v70's sprite files are not in 68)
PROJ_SKIN = {"AttractorCarrierProjectile": "SniperProjectile", "AttractorOrbiterProjectile": "SniperProjectile",
             "AttractorOrbiterProjectile2": "SniperProjectile", "AttractorOrbiterProjectile3": "SniperProjectile",
             "AttractorSuperProjectileMagnet": "GunslingerUltiProjectile", "StackerProjectile": "GunslingerProjectile",
             "StackerUltiProjectile": "GunslingerUltiProjectile",
             "FrogWizardProjectile1": "BarkeepProjectile", "FrogWizardProjectile2": "BarkeepProjectile",
             "TrackerProjectile": "SniperProjectile", "TrackerUltiMarkedProjectile": "SniperProjectile",
             "CardDealerProjectile": "BlackHoleProjectile", "CardDealerProjectile2": "BlackHoleProjectile",
             "CardDealerUltiProjectile": "BlackHoleUltiProjectile", "CardDealerUltiExplosionProjectile": "BlackHoleProjectile",
             "AttractorGadgetPushbackProjectile": "BarkeepProjectile", "AttractorGadgetGroundedProjectile": "BarkeepProjectile",
             "StackerGadgetProjectile": "BarkeepProjectile", "AttractorSuperProjectileMagnetOvercharged": "GunslingerUltiProjectile",
             "StackerOverchargedUltiProjectile": "GunslingerUltiProjectile"}
# build 68 keeps these logic columns in projectiles_skin.csv (v70 moved them to projectiles_logic.csv): a stand-in skin row's
# are cleared and the v70 logic row's are written there (if build 68 or this port has the row they name)
SKIN_LOGIC_COLS = ("StatusEffectAlly", "StatusEffectEnemy", "StatusEffectSelfOnHit", "SpawnAreaEffectObject",
                   "SpawnAreaEffectObject2", "SpawnAreaEffectObjectsAdditional", "SpawnItem", "SpawnAreaEffectTrail")
# values that name a kind build 68's libg has no code for: the column is dropped and the host does the work
LEFT_TO_HOST = {
    ("characters.csv", "Attractor", "Components"): "Brawler_Attractor: Precession star power (newbrawl.c)",
    ("characters.csv", "Stacker", "Components"): "Brawler_Stacker: caterpillar spawns, moths, super stages (newbrawl.c)",
    ("characters.csv", "Stacker", "AreaEffect"): "StackerAmmoSpawnArea: only shows Vince the spawn ring (radius used by newbrawl.c)",
    ("characters.csv", "Stacker", "Pet"): "StackerPet: newbrawl.c keeps the caterpillars itself (Untargetable)",
    ("accessories.csv", "Stacker_Accessory_2", "Type"): "spawn_area_effect: ported with no Type (gadget.c's AREA kind), "
        "newbrawl.c turns the caterpillars in its area into moths",
    ("projectiles_logic.csv", "AttractorSuperProjectileMagnetOvercharged", "OnEnemyHitActions"):
        "AttachAreaEffect_Target: newbrawl.c attaches the magnet, as the normal super's",
    ("projectiles_logic.csv", "AttractorSuperProjectileMagnet", "OnEnemyHitActions"):
        "AttachAreaEffect_Target: newbrawl.c attaches the magnet area to the enemy hit",
    ("projectiles_logic.csv", "StackerProjectile", "OnAllyHitActions"): "Stacker_CollectPet: newbrawl.c collects",
    # Thunder Frogs (newbrawl_nov.c)
    ("characters.csv", "FrogWizard", "Components"): "Brawler_FrogWizard: the triangle between the two landed frogs and "
        "the brawler, the frogs' return with the ammo (newbrawl_nov.c)",
    ("skills.csv", "FrogWizardWeapon1", "SpawnedItem"): "the landed frog: newbrawl_nov.c keeps its spot",
    ("skills.csv", "FrogWizardWeapon2", "SpawnedItem"): "the landed frog: newbrawl_nov.c keeps its spot",
    ("skills.csv", "FrogWizardWeapon1", "NumSpawns"): "the landed frogs: newbrawl_nov.c",
    ("skills.csv", "FrogWizardWeapon2", "NumSpawns"): "the landed frogs: newbrawl_nov.c",
    ("skills.csv", "FrogWizardWeapon1", "MaxSpawns"): "the landed frogs: newbrawl_nov.c",
    ("skills.csv", "FrogWizardWeapon2", "MaxSpawns"): "the landed frogs: newbrawl_nov.c",
    ("projectiles_logic.csv", "FrogWizardProjectile1", "SpawnItem"): "the landed frog: newbrawl_nov.c keeps its spot",
    ("projectiles_logic.csv", "FrogWizardProjectile2", "SpawnItem"): "the landed frog: newbrawl_nov.c keeps its spot",
    ("skills.csv", "FrogWizardUlti1", "OverchargedAreaEffectObject2"): "hypercharged super (not ported)",
    ("skills.csv", "FrogWizardUlti2", "OverchargedAreaEffectObject2"): "hypercharged super (not ported)",
    ("skills.csv", "FrogWizardUlti3", "OverchargedAreaEffectObject2"): "hypercharged super (not ported)",
    # Rey (newbrawl_nov.c)
    ("characters.csv", "Tracker", "Components"): "Brawler_Tracker (mark meter, super channel and its shots) and "
        "Brawler_TrackerSynergy (Ruby): newbrawl_nov.c",
    ("projectiles_logic.csv", "TrackerProjectile", "OnAllyHitActions"): "TrackerHealPartnerAction: newbrawl_nov.c heals Ruby",
    # Ruby (newbrawl_nov.c)
    ("characters.csv", "CardDealer", "Components"): "Brawler_CardDealerSynergy (Rey): newbrawl_nov.c",
    ("characters.csv", "CardDealer", "Traits"): "CardDealerUltiBulletExplosionTrait: newbrawl_nov.c turns each burst",
    ("projectiles_logic.csv", "CardDealerProjectile", "TravelType"): "16, the figure eight: newbrawl_nov.c's path",
    ("projectiles_logic.csv", "CardDealerProjectile2", "TravelType"): "16, the figure eight: newbrawl_nov.c's path",
    ("projectiles_logic.csv", "CardDealerProjectile", "TravelTypeVariables"): "its figure eight: newbrawl_nov.c",
    ("projectiles_logic.csv", "CardDealerProjectile2", "TravelTypeVariables"): "its figure eight: newbrawl_nov.c",
    ("projectiles_logic.csv", "CardDealerProjectile", "OnAllyHitActions"): "CardDealerHealPartnerAction: newbrawl_nov.c heals Rey",
    ("projectiles_logic.csv", "CardDealerProjectile2", "OnAllyHitActions"): "CardDealerHealPartnerAction: newbrawl_nov.c heals Rey",
    ("projectiles_logic.csv", "CardDealerUltiProjectile", "SpawnAreaEffectObject2"):
        "CardDealerUltiBulletExplosionArea: newbrawl_nov.c fires the card bursts",
    ("projectiles_logic.csv", "CardDealerUltiExplosionProjectile", "StatusEffectEnemy"):
        "CardDealerUltiDotDebuff (15 % of max HP): newbrawl_nov.c",
    ("area_effects_logic.csv", "CardDealerSuperArea", "StatusEffectEnemy"):
        "CardDealerSuperZoneStatus (15 % of max HP, grounded): newbrawl_nov.c",
    ("skills.csv", "CardDealerUlti", "OverchargedProjectiles"): "hypercharged super (not ported)",
}
# v70 columns renamed / split in build 68
SPLIT = {"TravelTypeVariables": ("TravelTypeVariable", "TravelTypeVariable2")}
# v70 columns build 68 has under another meaning: (table, v70 column) -> (68 column, value from the v70 row's cells)
COLUMN_MAP = {
    # v70 BorderWidth = the outer ring that takes Damage, InnerRadiusDamagePercent inside it; build 68 keeps the inner
    # circle's radius (InnerRadius): Radius - BorderWidth (FrogWizardUltiArea 800 - 250 = 550: 1950 at the centre)
    ("area_effects_logic.csv", "BorderWidth"): ("InnerRadius", lambda c: str(int(c["Radius"]) - int(c["BorderWidth"]))),
}
# values changed for the host's code: (table, row, column) -> (value, reason). An empty value drops the column.
VALUE_FIX = {
    ("skills.csv", "FrogWizardWeapon1", "RechargeTime"): ("1000000", "no reload: the frogs bring the ammo back (newbrawl_nov.c)"),
    ("skills.csv", "FrogWizardWeapon2", "RechargeTime"): ("1000000", "no reload: the frogs bring the ammo back (newbrawl_nov.c)"),
    ("projectiles_logic.csv", "CardDealerProjectile", "SteerStrength"): ("1", "steered: libg then flies it on newbrawl_nov.c's "
        "path (hyper.c on_travel), HomeDistance 0 so it homes on nothing"),
    ("projectiles_logic.csv", "CardDealerProjectile2", "SteerStrength"): ("1", "steered: as CardDealerProjectile"),
    ("projectiles_logic.csv", "CardDealerProjectile", "SteerLifeTime"): ("17", "a steered flight ends at SteerLifeTime: "
        "CastingRange 2900 u at Speed 3600 u/s is 16.1 ticks"),
    ("projectiles_logic.csv", "CardDealerProjectile2", "SteerLifeTime"): ("17", "as CardDealerProjectile"),
}
# columns where v70 writes a word and build 68 a number (the same enum)
ENUM_COLS = {"skills.csv": ("AutoAttackTargetingType", "AttackFacing", "AttackPattern", "ChargeType", "SkillChangeType",
                            "HealSelfOnActivationType", "InterruptType"),
             "characters.csv": ("UniqueProperty",)}   # IS_ATTRACTOR, IS_TRACKER, ...: words no build 68 row has, so dropped
_INT = re.compile(r"^-?\d+$")


def read_v70(src):
    """{table: {name: [(line, column, value), ...] in column order, continuation lines with their line index}} from BSRL's
    long table (file,row,name,column,type,value) or a csv_logic folder; key ENUMS: {(table, column): {name: word}} for
    every row of the ENUM_COLS columns (the shared rows give enum_map its pairs)"""
    out = {"ENUMS": {}}
    def enum(t, name, col, val):
        if col in ENUM_COLS.get(t, ()) and val and not _INT.match(val): out["ENUMS"].setdefault((t, col), {}).setdefault(name, val)
    if os.path.isdir(src):
        tx = os.path.join(src, "..", "localization", "texts.csv")
        if os.path.exists(tx):
            rows = list(csv.reader(open(tx, newline="", encoding="utf-8"))); h = rows[0]
            for r in rows[2:]:
                if r and r[0] in TEXTS: out.setdefault("../localization/texts.csv", {})[r[0]] = [(0, c, v) for c, v in zip(h, r) if v]
        for t in PORT:
            p = os.path.join(src, t)
            if not os.path.exists(p): continue
            rows = list(csv.reader(open(p, newline="", encoding="utf-8"))); h = rows[0]; last = None
            for r in rows[2:]:
                if r and r[0]:
                    last = r[0]; line = 0
                    for c, v in zip(h, r): enum(t, last, c, v)
                    if last not in PORT[t]: continue
                    out.setdefault(t, {})[last] = []
                elif last is None or last not in PORT[t]: continue
                else: line += 1
                out[t][last] += [(line, c, v) for c, v in zip(h, r) if v and not (line and c == h[0])]
        return out
    first = {}
    with open(src, newline="", encoding="utf-8") as f:
        rd = csv.reader(f); next(rd)
        for file, row, name, col, typ, val in rd:
            if file == "localization/texts.csv" and name in TEXTS:
                out.setdefault("../localization/texts.csv", {}).setdefault(name, []).append((0, col, val)); continue
            if not file.startswith("csv_logic/"): continue
            t = file[10:]
            if t not in PORT: continue
            enum(t, name, col, val)
            if name not in PORT[t]: continue
            row = int(row); first.setdefault((t, name), row)
            out.setdefault(t, {}).setdefault(name, []).append((row - first[(t, name)], col, val))
    return out


def load68(path):
    rows = list(csv.reader(open(path, newline="", encoding="utf-8")))
    return rows[0], rows[1], rows[2:]


def enum_map(v70, dst):
    """{(table, column): {v70 word: build 68 number}} from the rows both builds have (a word two numbers share: the most common)"""
    out = {}
    for (t, c), words in v70.get("ENUMS", {}).items():
        p = os.path.join(dst, t)
        if not os.path.exists(p): continue
        h, _, rows = load68(p)
        if c not in h: continue
        i = h.index(c); cnt = {}
        for r in rows:
            if r and r[0] in words and i < len(r) and _INT.match(r[i] or ""):
                cnt.setdefault(words[r[0]], {}).setdefault(r[i], 0); cnt[words[r[0]]][r[i]] += 1
        out[(t, c)] = {w: max(n, key=n.get) for w, n in cnt.items()}
    return out


def plan(v70, dst):
    """-> ({table: [new csv lines]}, report lines). Raises if a v70 row the port names is missing."""
    have, colvals = {}, {}   # build 68 row names per table; per (table, column) the values build 68 uses
    for t in set(PORT) | {"skins.csv", "skin_confs.csv"}:
        p = os.path.join(dst, t)
        if not os.path.exists(p): continue
        h, _, rows = load68(p); have[t] = {r[0] for r in rows if r and r[0]}
        for r in rows:
            for c, v in zip(h, r):
                if v: colvals.setdefault((t, c), set()).update(v.split(";"))
    ported = {n for t in PORT for n in PORT[t]} | set(STAND_IN)
    every68 = set().union(*have.values()) if have else set()
    every68 |= _all_names(dst)
    enums = enum_map(v70, dst)
    def is_ref_col(t, c):   # a column whose build 68 values are mostly row names of some table
        vs = colvals.get((t, c), set())
        return bool(vs) and sum(v in every68 for v in vs) * 2 > len(vs)
    def bad(t, c, v):       # a part of the value build 68 cannot resolve
        return [x for x in v.split(";") if x and x not in colvals.get((t, c), ()) and x not in every68 and x not in ported
                and (is_ref_col(t, c) or c in ("Type", "BehaviorType"))]
    def cell(t, n, c, v, h, rep):
        """the value to write for v70 (t, n, c) = v in 68's columns h, or None (dropped; why in rep)"""
        if (t, n, c) in LEFT_TO_HOST:
            rep.append("%s %s %s = %s: left to the host (%s)" % (t, n, c, v, LEFT_TO_HOST[(t, n, c)])); return None
        if c not in h:
            rep.append("%s %s %s = %s: dropped (no such column in 68)" % (t, n, c, v)); return None
        if (t, c) in enums and not _INT.match(v):
            if v not in enums[(t, c)]:
                rep.append("%s %s %s = %s: no build 68 number for this word, dropped" % (t, n, c, v)); return None
            return enums[(t, c)][v]
        if c == "DefaultSkin" and v in STAND_IN: return v
        if c != h[0] and bad(t, c, v):
            rep.append("%s %s %s = %s: unknown to 68 (%s), dropped" % (t, n, c, v, ";".join(bad(t, c, v)))); return None
        return v
    new, rep = {}, []
    for t, names in PORT.items():
        h, _, rows68 = load68(os.path.join(dst, t))
        todo = [n for n in names if n not in have.get(t, ())]
        if len(todo) < len(names): rep.append("%s: %d rows already ported, skipped" % (t, len(names) - len(todo)))
        lines = []
        if t == "projectiles_skin.csv":
            by = {r[0]: r for r in rows68 if r and r[0]}
            logic = v70.get("projectiles_logic.csv", {})
            for n in todo:
                r = list(by[PROJ_SKIN[n]]) + [""] * max(0, len(h) - len(by[PROJ_SKIN[n]]))
                r[0] = n; r[h.index("LogicProjectile")] = n
                lv = {c: v for line, c, v in logic.get(n, []) if not line}
                for c in SKIN_LOGIC_COLS:   # the stand-in's logic out, the v70 row's in
                    if c not in h: continue
                    r[h.index(c)] = ""
                    if c in lv:
                        v = cell("projectiles_logic.csv", n, c, lv[c], h, rep)
                        if v is not None: r[h.index(c)] = v
                lines.append(r)
            new[t] = lines; continue
        for n in todo:
            if n not in v70.get(t, {}): raise SystemExit("v70 source has no %s row %s" % (t, n))
            cells, byline = {}, {}
            for line, c, v in v70[t][n]: byline.setdefault(line, {})[c] = v
            for line, c, v in v70[t][n]:
                if (t, c) in COLUMN_MAP:
                    c2, fn = COLUMN_MAP[(t, c)]
                    try: cells.setdefault(line, {})[c2] = fn(byline[line]); rep.append("%s %s %s = %s: as %s %s" % (t, n, c, v, c2, cells[line][c2]))
                    except (KeyError, ValueError): rep.append("%s %s %s = %s: dropped (no %s)" % (t, n, c, v, c2))
                    continue
                if c in SPLIT:
                    for c2, v2 in zip(SPLIT[c], v.split(";")):
                        if c2 in h and (t, n, c) not in LEFT_TO_HOST: cells.setdefault(line, {})[c2] = v2
                    if (t, n, c) in LEFT_TO_HOST: rep.append("%s %s %s = %s: left to the host (%s)" % (t, n, c, v, LEFT_TO_HOST[(t, n, c)]))
                    continue
                if t == "projectiles_logic.csv" and c in SKIN_LOGIC_COLS and c not in h: continue   # into the skin row
                v2 = cell(t, n, c, v, h, rep)
                if v2 is not None: cells.setdefault(line, {})[c] = v2
            for (t2, n2, c2), (v2, why) in VALUE_FIX.items():
                if (t2, n2) == (t, n) and c2 in h:
                    cells.setdefault(0, {}); old = cells[0].get(c2, "")
                    if v2: cells[0][c2] = v2
                    else: cells[0].pop(c2, None)
                    rep.append("%s %s %s = %s -> %s: %s" % (t, n, c2, old or "(none)", v2 or "(none)", why))
            for line in sorted(cells):
                lines.append([cells[line].get(c, "") for c in h])
        new[t] = lines
    t = "../localization/texts.csv"; p = os.path.join(dst, t)
    if os.path.exists(p):
        h, _, rows68 = load68(p)
        old = {r[0] for r in rows68 if r and r[0] in TEXTS}
        if old: rep.append("texts.csv: %d rows already ported, skipped" % len(old))
        got = v70.get(t, {})
        new[t] = [[dict((c, v) for _, c, v in got[n]).get(c, "") for c in h] for n in TEXTS if n in got and n not in old]
        rep += ["texts.csv: no %s in the v70 source" % n for n in TEXTS if n not in got]
    for t, key in (("skins.csv", "Name"), ("skin_confs.csv", "Name")):
        h, _, rows68 = load68(os.path.join(dst, t))
        by = {r[0]: r for r in rows68 if r and r[0]}
        todo = [s for s in STAND_IN if s not in by]
        if len(todo) < len(STAND_IN): rep.append("%s: %d rows already ported, skipped" % (t, len(STAND_IN) - len(todo)))
        lines = []
        for skin in todo:
            src_skin, ch = STAND_IN[skin]
            r = list(by[src_skin]); r[0] = skin
            if t == "skins.csv": r[h.index("Conf")] = skin
            else: r[h.index("Character")] = ch
            lines.append(r)
        new[t] = lines
    return new, rep


def _all_names(dst):
    """row names of every build 68 table (logic and client), for reference checks"""
    out = set()
    for d in (dst, os.path.join(os.path.dirname(dst), "csv_client")):
        if not os.path.isdir(d): continue
        for t in os.listdir(d):
            if t.endswith(".csv") and not t.endswith(".v68"):
                try: out |= {r[0] for r in load68(os.path.join(d, t))[2] if r and r[0]}
                except (UnicodeDecodeError, csv.Error, IndexError): pass
    return out


def write(new, dst):
    for t, lines in new.items():
        if not lines: continue
        p = os.path.join(dst, t)
        if not os.path.exists(p + ".v68"): shutil.copy2(p, p + ".v68")
        raw = open(p, "rb").read().decode("utf-8")
        nl = "\r\n" if "\r\n" in raw else "\n"
        buf = io.StringIO(); w = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator=nl)
        for r in lines: w.writerow(r)
        with open(p, "a", encoding="utf-8", newline="") as f:
            if raw and not raw.endswith(("\n", "\r")): f.write(nl)
            f.write(buf.getvalue())


def undo(dst):
    n = 0
    for t in set(PORT) | {"skins.csv", "skin_confs.csv", "../localization/texts.csv"}:
        p = os.path.join(dst, t)
        if os.path.exists(p + ".v68"): shutil.move(p + ".v68", p); n += 1
    return n


def dst_dir():
    apk = os.environ.get("NBHOST_APK") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine", "game")
    return os.path.join(apk, "assets", "csv_logic")


def _check():
    import tempfile
    d = tempfile.mkdtemp(); v = os.path.join(d, "v70", "csv_logic"); g = os.path.join(d, "g", "csv_logic"); os.makedirs(v); os.makedirs(g)
    def wr(path, h, rows):
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, quoting=csv.QUOTE_ALL); w.writerow(h); w.writerow(["string"] * len(h)); w.writerows(rows)
    for t, names in PORT.items():   # fake v70: every ported row, one shared column set + a v70-only column
        h = ["Name", "Speed", "Projectiles", "TravelTypeVariables", "NewV70Column", "Components", "DefaultSkin", "Conf",
             "Character", "SkillChangeType", "Radius", "BorderWidth", "SpawnAreaEffectObject", "RechargeTime"]
        rows = [[n, "750", "StackerProjectile" if n == "StackerWeapon" else ("NotARow" if n == "AttractorUlti" else ""),
                 "100;600;2" if "Orbiter" in n else ("125;2;1500" if n == "CardDealerProjectile" else ""), "x",
                 "Brawler_Stacker" if n == "Stacker" else "", "StackerDefault" if n == "Stacker" else "", "", "",
                 "Manual" if n == "StackerUlti" else ("Bogus" if n == "TrackerUlti" else ""),
                 "800" if n == "FrogWizardUltiArea" else "", "250" if n == "FrogWizardUltiArea" else "",
                 "CardDealerSuperArea" if n == "CardDealerUltiProjectile" else "",
                 "" if n != "FrogWizardWeapon1" else "0"] for n in names]
        if t == "skills.csv": rows.append(["Old68", "", "", "", "", "", "", "", "", "Manual", "", "", "", ""])   # a shared row: Manual = 1
        wr(os.path.join(v, t), h, rows)
        h68 = ["Name", "Speed", "Projectiles", "TravelTypeVariable", "TravelTypeVariable2", "Components", "DefaultSkin",
               "SkillChangeType", "Radius", "InnerRadius", "RechargeTime"]
        if t == "projectiles_skin.csv":
            wr(os.path.join(g, t), ["Name", "LogicProjectile", "FileName", "SpawnAreaEffectObject", "StatusEffectEnemy"],
               [["Old68", "Old68", "a.sc", "", ""]] + [[x, x, "%s.sc" % x, "StandInArea", "StandInStatus"] for x in sorted(set(PROJ_SKIN.values()))])
            continue
        wr(os.path.join(g, t), h68, [["Old68", "1", "Old68", "", "", "", "", "1", "", "", ""]])   # Projectiles: a reference column
    for t in ("skins.csv", "skin_confs.csv"):
        wr(os.path.join(g, t), ["Name", "Conf", "Character"], [[s, s, "X"] for s, _ in STAND_IN.values()])
    for root in (v, g):   # texts.csv next to csv_logic (the asset folder's localization/)
        os.makedirs(os.path.join(root, "..", "localization"), exist_ok=True)
    wr(os.path.join(v, "..", "localization", "texts.csv"), ["TID", "EN"], [[x, x[4:]] for x in TEXTS] + [["TID_X", "X"]])
    wr(os.path.join(g, "..", "localization", "texts.csv"), ["TID", "EN"], [["TID_SHOTGUN_GIRL", "SHELLY"]])
    new, rep = plan(read_v70(v), g)
    assert [r[0] for r in new["skills.csv"]] == PORT["skills.csv"], new["skills.csv"]
    st = {r[0]: r for r in new["skills.csv"]}; ch = {r[0]: r for r in new["characters.csv"]}
    pj = {r[0]: r for r in new["projectiles_logic.csv"]}; ar = {r[0]: r for r in new["area_effects_logic.csv"]}
    sk = {r[0]: r for r in new["projectiles_skin.csv"]}
    assert st["StackerWeapon"][2] == "StackerProjectile" and st["AttractorUlti"][2] == "", st   # unresolved dropped
    assert pj["AttractorOrbiterProjectile"][3:5] == ["100", "600"], pj["AttractorOrbiterProjectile"]
    assert pj["CardDealerProjectile"][3:5] == ["", ""], pj["CardDealerProjectile"]               # its path: left to the host
    assert ch["Stacker"][5] == "" and ch["Stacker"][6] == "StackerDefault", ch["Stacker"]          # left to the host
    assert st["StackerUlti"][7] == "1" and st["TrackerUlti"][7] == "", st["StackerUlti"]          # word -> 68 number; unknown dropped
    assert any("Bogus" in x and "no build 68 number" in x for x in rep)
    assert ar["FrogWizardUltiArea"][8:10] == ["800", "550"], ar["FrogWizardUltiArea"]            # BorderWidth -> InnerRadius
    assert st["FrogWizardWeapon1"][10] == "1000000" and st["FrogWizardWeapon2"][10] == "1000000"   # VALUE_FIX, with or without a v70 value
    assert sk["CardDealerUltiProjectile"][3:5] == ["CardDealerSuperArea", ""], sk["CardDealerUltiProjectile"]   # logic from v70, not the stand-in
    assert sk["AttractorCarrierProjectile"] == ["AttractorCarrierProjectile", "AttractorCarrierProjectile", "SniperProjectile.sc", "", ""]
    assert any("NewV70Column" in x and "dropped" in x for x in rep) and any("left to the host" in x for x in rep)
    assert new["../localization/texts.csv"] == [[x, x[4:]] for x in TEXTS], new["../localization/texts.csv"]
    assert [r[:3] for r in new["skins.csv"]] == [[s, s, "X"] for s in STAND_IN]
    assert [r[2] for r in new["skin_confs.csv"]] == [c for _, c in STAND_IN.values()]
    write(new, g)
    rows = load68(os.path.join(g, "skills.csv"))[2]
    assert [r[0] for r in rows] == ["Old68"] + PORT["skills.csv"], rows                           # appended, 68 rows first
    new2, rep2 = plan(read_v70(v), g)
    assert not any(new2.values()) and all("already ported" in x for x in rep2), (new2, rep2)       # idempotent
    # an earlier port (Cosmo / Vince only): the rest is added, the rows there are not written twice
    p = os.path.join(g, "skills.csv"); h, ty, rows = load68(p); keep = [r for r in rows if not r[0].startswith(("FrogWizard", "Tracker"))]
    with open(p, "w", newline="", encoding="utf-8") as f: csv.writer(f, quoting=csv.QUOTE_ALL).writerows([h, ty] + keep)
    new3, _ = plan(read_v70(v), g)
    assert [r[0] for r in new3["skills.csv"]] == [n for n in PORT["skills.csv"] if n.startswith(("FrogWizard", "Tracker"))], new3["skills.csv"]
    assert not new3["characters.csv"] and not new3["skins.csv"], new3["characters.csv"]
    assert undo(g) == len(PORT) + 3 and [r[0] for r in load68(os.path.join(g, "skills.csv"))[2]] == ["Old68"]
    shutil.rmtree(d)
    print("v70_port ok: %d tables, %d rows, %d skins, %d brawlers" % (len(PORT), sum(map(len, PORT.values())), len(STAND_IN), len(PORTED_HEROES)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("src", nargs="?"); ap.add_argument("--dry", action="store_true")
    ap.add_argument("--undo", action="store_true"); ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check: _check(); sys.exit(0)
    dst = dst_dir()
    if a.undo: print("restored %d tables in %s" % (undo(dst), dst)); sys.exit(0)
    if not a.src: ap.error("SRC is needed (v70 game_csvs.csv or csv_logic folder)")
    new, rep = plan(read_v70(a.src), dst)
    for x in rep: print(x)
    for t, lines in new.items(): print("%s: +%d rows" % (t, len(lines)))
    if not a.dry: write(new, dst); print("written to", dst)
