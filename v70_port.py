"""Port Cosmo (`Attractor`) and Vince (`Stacker`) from the v70 game tables into this build's tables (bsrl-sim issue #31).

The host runs build 68's libg, which has no rows for brawlers released after it. This writes the v70 rows of the two
brawlers, mapped to build 68's columns, at the end of the tables the host loads (`$NBHOST_APK/assets/csv_logic`), so
their ids come after every 68 row and no existing id moves. What libg 68 has no code for is not copied: it is listed in
`LEFT_TO_HOST` and implemented by the host (`engine/native/loader/newbrawl.c`).

    python -m v70_port SRC            # SRC = BSRL's dev/docs/game_data/game_csvs.csv (v70 long table) or a v70 csv_logic
    python -m v70_port SRC --dry      # print what it would write, change nothing
    python -m v70_port --undo         # put back the build 68 tables (kept as <table>.v68)
    python -m v70_port --check        # self-check on a small fake v70 table (no game files)

Once ported, `obs_v5.hero_names()` / `env_v5.heroes()` list both brawlers (they own an unlock card), so they join the
battle pool. The observation's shape does not change (identity = the brawler's 13 stats); exported policies list them.

Rules for what is copied (Randy, 2026-12-07: a behaviour from one source goes in; numbers only where confirmed, and the
game's own tables count as confirmed):
- every number comes from the v70 row as it is; a v70 column build 68 does not have is dropped (`dropped` in the report);
- a reference to a row that neither build 68 nor this port has is dropped (`unresolved`);
- skins: build 68 has no models for them, so each gets a skin row that reuses a stand-in brawler's model (`STAND_IN`).
  Only the rendered look (policy_video) changes; the battle logic does not read the model.
"""
import argparse, csv, io, os, shutil, sys

PORTED_HEROES = ("Attractor", "Stacker")   # the brawlers this port adds (characters.csv codenames: Cosmo, Vince)
# their star powers, gadgets and hypercharges (the cards and what they name; newbrawl.c does what libg 68 has no code for)
KIT_CARDS = ["Attractor_unique_1", "Attractor_unique_2", "Attractor_gadget_1", "Attractor_gadget_2", "Attractor_overcharge",
             "Stacker_unique_1", "Stacker_unique_2", "Stacker_gadget_1", "Stacker_gadget_2", "Stacker_overcharge"]
KIT_PROJ = ["AttractorGadgetPushbackProjectile", "AttractorGadgetGroundedProjectile", "StackerGadgetProjectile",
            "AttractorSuperProjectileMagnetOvercharged", "StackerOverchargedUltiProjectile"]
KIT_AREA = ["AttractorGadgetPushbackArea", "AttractorGadgetGroundedArea", "StackerGadgetDamageArea", "StackerGadgetPetAutocollectArea"]
KIT_STATUS = ["AttractorGadgetGroundedStatus", "AttractorOverchargeRoot"]
# v70 rows to copy, per table, in order. Rows referenced from these but missing here or in build 68 are dropped.
PORT = {
    "characters.csv": ["Attractor", "Stacker", "StackerOverchargedPet"],
    "skills.csv": ["AttractorWeapon", "AttractorUlti", "StackerWeapon", "StackerUlti", "StackerUltiLevel1",
                   "StackerUltiLevel2", "StackerUltiLevel3", "StackerOverchargedUlti",
                   "AttractorGadgetPushback", "AttractorGadgetGrounded", "StackerGrenadeGadgetSkill"],
    "projectiles_logic.csv": ["AttractorCarrierProjectile", "AttractorOrbiterProjectile", "AttractorOrbiterProjectile2",
                              "AttractorOrbiterProjectile3", "AttractorSuperProjectileMagnet", "StackerProjectile",
                              "StackerUltiProjectile"] + KIT_PROJ,
    "projectiles_skin.csv": ["AttractorCarrierProjectile", "AttractorOrbiterProjectile", "AttractorOrbiterProjectile2",
                             "AttractorOrbiterProjectile3", "AttractorSuperProjectileMagnet", "StackerProjectile",
                             "StackerUltiProjectile"] + KIT_PROJ,
    "area_effects_logic.csv": ["AttractorProjectileMagnetAreaStatuses"] + KIT_AREA,
    "area_effects_skin.csv": ["AttractorProjectileMagnetAreaStatuses"] + KIT_AREA,
    "status_effects_logic.csv": ["AttractorProjectileMagnetStatus", "StackerDebuffSuper", "StackerDebuffSlow"] + KIT_STATUS,
    "status_effects_skin.csv": ["AttractorProjectileMagnetStatus", "StackerDebuffSuper", "StackerDebuffSlow"] + KIT_STATUS,
    "accessories.csv": ["Attractor_Pushback", "Attractor_Grounded", "Stacker_Accessory_1", "Stacker_Accessory_2"],
    "traits.csv": ["AttractorProjectileMagnet_SteerStrength", "AttractorProjectileMagnet_SteerIgnoreTicks",
                   "AttractorProjectileMagnet_SteerHomeDistance", "AttractorProjectileMagnet_OverrideTravelType"],
    "cards.csv": ["Attractor_unlock", "Attractor_hp", "Attractor_abi", "Attractor_ulti",
                  "Stacker_unlock", "Stacker_hp", "Stacker_abi", "Stacker_ulti"] + KIT_CARDS,
}
TEXTS = ["TID_ATTRACTOR", "TID_STACKER"]   # localization/texts.csv: the display names (export_policy, the bot's name reader)
# skins: v70 skin -> build 68 skin whose model / animations it reuses (copied row, Name / Character changed)
STAND_IN = {"AttractorDefault": ("MechanicDefault", "Attractor"),     # Jessie's model for Cosmo
            "StackerDefault": ("GunSlingerDefault", "Stacker"),       # Colt's (Vince's VideoLink is ColtTutorial)
            "StackerOverchargedPetDefault": ("SpawnerPetDefault", "StackerOverchargedPet")}   # a pet's model for Bug Swarm's
# projectile skins: v70 projectile -> build 68 projectile skin whose sprites it reuses (v70's sprite files are not in 68)
PROJ_SKIN = {"AttractorCarrierProjectile": "SniperProjectile", "AttractorOrbiterProjectile": "SniperProjectile",
             "AttractorOrbiterProjectile2": "SniperProjectile", "AttractorOrbiterProjectile3": "SniperProjectile",
             "AttractorSuperProjectileMagnet": "GunslingerUltiProjectile", "StackerProjectile": "GunslingerProjectile",
             "StackerUltiProjectile": "GunslingerUltiProjectile",
             "AttractorGadgetPushbackProjectile": "BarkeepProjectile", "AttractorGadgetGroundedProjectile": "BarkeepProjectile",
             "StackerGadgetProjectile": "BarkeepProjectile", "AttractorSuperProjectileMagnetOvercharged": "GunslingerUltiProjectile",
             "StackerOverchargedUltiProjectile": "GunslingerUltiProjectile"}
# build 68 keeps these logic columns in projectiles_skin.csv (v70 has them in projectiles_logic.csv): a stand-in skin row's are
# cleared and the v70 logic row's written there (when build 68 or this port has the row they name)
SKIN_LOGIC_COLS = ("StatusEffectAlly", "StatusEffectEnemy", "StatusEffectSelfOnHit", "SpawnAreaEffectObject", "SpawnAreaEffectObject2")
# values that name a kind build 68's libg has no code for: the column is dropped and the host does the work
LEFT_TO_HOST = {
    ("characters.csv", "Attractor", "Components"): "Brawler_Attractor: Precession star power (not ported)",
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
}
# v70 columns renamed / split in build 68
SPLIT = {"TravelTypeVariables": ("TravelTypeVariable", "TravelTypeVariable2")}


def read_v70(src):
    """{table: {name: [(column, value), ...] in column order, continuation lines as further (column, value) pairs with
    the line index}} from BSRL's long table (file,row,name,column,type,value) or a csv_logic folder"""
    out = {}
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
                if r and r[0]: last = r[0]; out.setdefault(t, {})[last] = []; line = 0
                elif last is None: continue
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
            if t not in PORT or name not in PORT[t]: continue
            row = int(row); first.setdefault((t, name), row)
            out.setdefault(t, {}).setdefault(name, []).append((row - first[(t, name)], col, val))
    return out


def load68(path):
    rows = list(csv.reader(open(path, newline="", encoding="utf-8")))
    return rows[0], rows[1], rows[2:]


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
    def is_ref_col(t, c):   # a column whose build 68 values are mostly row names of some table
        vs = colvals.get((t, c), set())
        return bool(vs) and sum(v in every68 for v in vs) * 2 > len(vs)
    def bad(t, c, v):       # a part of the value build 68 cannot resolve
        return [x for x in v.split(";") if x and x not in colvals.get((t, c), ()) and x not in every68 and x not in ported
                and (is_ref_col(t, c) or c in ("Type", "BehaviorType"))]
    new, rep = {}, []
    for t, names in PORT.items():
        h, _, rows68 = load68(os.path.join(dst, t))
        there = {r[0] for r in rows68 if r and r[0]}
        if any(n in there for n in names):   # an earlier port: only the rows it lacks
            rep.append("%s: %d rows already ported, skipped" % (t, sum(n in there for n in names)))
            names = [n for n in names if n not in there]
        lines = []
        if t == "projectiles_skin.csv":
            by = {r[0]: r for r in rows68 if r and r[0]}
            logic = v70.get("projectiles_logic.csv", {})
            for n in names:
                r = list(by[PROJ_SKIN[n]]); r[0] = n; r[h.index("LogicProjectile")] = n
                for c in SKIN_LOGIC_COLS:   # the logic build 68 keeps here: the v70 row's, never the stand-in's
                    if c not in h: continue
                    v = next((v for line, c2, v in logic.get(n, []) if c2 == c and not line), "")
                    r[h.index(c)] = v if v and not [x for x in v.split(";") if x not in every68 and x not in ported] else ""
                    if v and not r[h.index(c)]: rep.append("%s %s %s = %s: unknown to 68, dropped" % (t, n, c, v))
                lines.append(r)
            new[t] = lines; continue
        for n in names:
            if n not in v70.get(t, {}): raise SystemExit("v70 source has no %s row %s" % (t, n))
            cells = {}
            for line, c, v in v70[t][n]:
                if c in SPLIT:
                    for c2, v2 in zip(SPLIT[c], v.split(";")):
                        if c2 in h: cells.setdefault(line, {})[c2] = v2
                    continue
                if (t, n, c) in LEFT_TO_HOST:
                    rep.append("%s %s %s = %s: left to the host (%s)" % (t, n, c, v, LEFT_TO_HOST[(t, n, c)])); continue
                if c not in h:
                    rep.append("%s %s %s = %s: dropped (no such column in 68)" % (t, n, c, v)); continue
                if c == "DefaultSkin" and v in STAND_IN:
                    pass
                elif c != h[0] and bad(t, c, v):
                    rep.append("%s %s %s = %s: unknown to 68 (%s), dropped" % (t, n, c, v, ";".join(bad(t, c, v)))); continue
                cells.setdefault(line, {})[c] = v
            for line in sorted(cells):
                lines.append([cells[line].get(c, "") for c in h])
        new[t] = lines
    t = "../localization/texts.csv"; p = os.path.join(dst, t)
    if os.path.exists(p):
        h, _, rows68 = load68(p)
        if any(r and r[0] in TEXTS for r in rows68): rep.append("texts.csv: already ported, skipped")
        else:
            got = v70.get(t, {})
            new[t] = [[dict((c, v) for _, c, v in got[n]).get(c, "") for c in h] for n in TEXTS if n in got]
            rep += ["texts.csv: no %s in the v70 source" % n for n in TEXTS if n not in got]
    for t, key in (("skins.csv", "Name"), ("skin_confs.csv", "Name")):
        h, _, rows68 = load68(os.path.join(dst, t))
        by = {r[0]: r for r in rows68 if r and r[0]}
        if any(sk in by for sk in STAND_IN): rep.append("%s: %d skins already ported, skipped" % (t, sum(sk in by for sk in STAND_IN)))
        lines = []
        for skin, (src_skin, ch) in STAND_IN.items():
            if skin in by: continue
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
    apk = os.environ.get("NBHOST_APK") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine", "game")
    return os.path.join(apk, "assets", "csv_logic")


def _check():
    import tempfile
    d = tempfile.mkdtemp(); v = os.path.join(d, "v70", "csv_logic"); g = os.path.join(d, "g", "csv_logic"); os.makedirs(v); os.makedirs(g)
    def wr(path, h, rows):
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, quoting=csv.QUOTE_ALL); w.writerow(h); w.writerow(["string"] * len(h)); w.writerows(rows)
    for t, names in PORT.items():   # fake v70: every ported row, one shared column set + a v70-only column
        h = ["Name", "Speed", "Projectiles", "TravelTypeVariables", "NewV70Column", "Components", "DefaultSkin", "Conf", "Character"]
        wr(os.path.join(v, t), h, [[n, "750", "StackerProjectile" if n == "StackerWeapon" else
                                    ("NotARow" if n == "AttractorUlti" else ""), "100;600;2" if "Orbiter" in n else "",
                                    "x", "Brawler_Stacker" if n == "Stacker" else "",
                                    "StackerDefault" if n == "Stacker" else "", "", ""] for n in names])
        h68 = ["Name", "Speed", "Projectiles", "TravelTypeVariable", "TravelTypeVariable2", "Components", "DefaultSkin"]
        if t == "projectiles_skin.csv":
            wr(os.path.join(g, t), ["Name", "LogicProjectile", "FileName"], [["Old68", "Old68", "a.sc"]] +
               [[x, x, "%s.sc" % x] for x in sorted(set(PROJ_SKIN.values()))]); continue
        wr(os.path.join(g, t), h68, [["Old68", "1", "Old68", "", "", "", ""]])   # Projectiles: a reference column
    for t in ("skins.csv", "skin_confs.csv"):
        wr(os.path.join(g, t), ["Name", "Conf", "Character"], [[s, s, "X"] for s, _ in STAND_IN.values()])
    for root in (v, g):   # texts.csv next to csv_logic (the asset folder's localization/)
        os.makedirs(os.path.join(root, "..", "localization"), exist_ok=True)
    wr(os.path.join(v, "..", "localization", "texts.csv"), ["TID", "EN"], [["TID_ATTRACTOR", "COSMO"], ["TID_STACKER", "VINCE"], ["TID_X", "X"]])
    wr(os.path.join(g, "..", "localization", "texts.csv"), ["TID", "EN"], [["TID_SHOTGUN_GIRL", "SHELLY"]])
    new, rep = plan(read_v70(v), g)
    assert [r[0] for r in new["skills.csv"]] == PORT["skills.csv"], new["skills.csv"]
    st = {r[0]: r for r in new["skills.csv"]}; ch = {r[0]: r for r in new["characters.csv"]}
    pj = {r[0]: r for r in new["projectiles_logic.csv"]}
    assert st["StackerWeapon"][2] == "StackerProjectile" and st["AttractorUlti"][2] == "", st   # unresolved dropped
    assert pj["AttractorOrbiterProjectile"][3:5] == ["100", "600"], pj["AttractorOrbiterProjectile"]
    assert ch["Stacker"][5] == "" and ch["Stacker"][6] == "StackerDefault", ch["Stacker"]          # left to the host
    assert any("NewV70Column" in x and "dropped" in x for x in rep) and any("left to the host" in x for x in rep)
    assert new["projectiles_skin.csv"][0] == ["AttractorCarrierProjectile", "AttractorCarrierProjectile", "SniperProjectile.sc"]
    assert new["../localization/texts.csv"] == [["TID_ATTRACTOR", "COSMO"], ["TID_STACKER", "VINCE"]], new["../localization/texts.csv"]
    assert [r[:3] for r in new["skins.csv"]] == [[s, s, "X"] for s in STAND_IN]
    assert [r[2] for r in new["skin_confs.csv"]] == [c for _, c in STAND_IN.values()]
    write(new, g)
    rows = load68(os.path.join(g, "skills.csv"))[2]
    assert [r[0] for r in rows] == ["Old68"] + PORT["skills.csv"], rows                           # appended, 68 rows first
    new2, rep2 = plan(read_v70(v), g)
    assert not any(new2.values()) and all("already ported" in x for x in rep2), (new2, rep2)       # idempotent
    assert undo(g) == len(PORT) + 3 and [r[0] for r in load68(os.path.join(g, "skills.csv"))[2]] == ["Old68"]
    shutil.rmtree(d)
    print("v70_port ok: %d tables, %d rows, %d skins" % (len(PORT), sum(map(len, PORT.values())), len(STAND_IN)))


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
