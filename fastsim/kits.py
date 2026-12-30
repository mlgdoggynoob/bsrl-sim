"""Every playable brawler's kit as rows of numbers for fastsim.c, read from the game's own tables.

    T = tables()        # {"br": (names, array), "sk": ..., "pj": ..., "ar": ..., "st": ..., "un": ..., "it": ..., "gd": ...}
    python -m fastsim.kits      # coverage: what each super / gadget became, what is left out

A skill (attack, super, gadget shot) points at projectile, area, status, unit and item rows by index (-1 = none); fastsim.c
follows them as the game does: shot -> hit -> area -> status, chain shots, traps, summons. Column order = COLS, which the C
enum repeats (Lib checks the counts). Numbers are the table's, x2 for power level 11. What the tables do not say (what a
UniqueProperty does) is in the C code by its number, for the ones that change a fight."""
import functools, math, os
import numpy as np

COLS = dict(
    br="SPEED HP CRAD SCH SCHU OCH WPN ULT OWPN OULT GD1 GD2 UP SPB DMB SHB LOWSP".split() + ["D%d" % i for i in range(20)],
    sk="KIND DMG PCT NB SPREAD PAT RANGE WAVES WGAP CD CAST RELOAD AMMO PJ PJ2 AR AR2 ITEM NITEM RITEM UNIT NUNIT MAXUNIT CHSPD CHTYPE CHPUSH SELFST HITST MAXR DUR MSPD MOVE FOLLOW CHARGED STEP KICK".split(),
    pj="SPD RAD LOB PC PASS BREAK DS DE C0 C1 PUSH STUN PSTUN ONE DOT CFT DELAY HEAL LIFE STE STS A1 A2 CHAIN NCH CHSP CHDIST CHCASE TOENEMY ITEM UNIT HOMS HOMD HOMI HOML BOOM BOUNCE BADD GRAP UP UPV TRAIL CSH CST SC0 SC1 SLOWT PRE A2P".split(),
    ar="TYPE RAD T DMG PUSH BREAK STE STS TICK DELAY1 CHAIN BULLET NB BRANGE ITEM DEAD INNER CV LOS ITEMR INP ANG SAME".split(),
    st="DUR RATE DMG HEAL SLOWA SLOWP SPDA SPDP SHIELD DMGB INVIS CTRL RECV CHG FIRST".split(),
    un="KIND SPD HP CRAD ASPD ADMG RANGE PJ NBS SPREAD AURA DEATH DECAY LIFE PET PDELAY".split(),
    it="TRIG AR ARM WAIT LIFE".split(),
    gd="KIND CD SK A B C PJ AR ITEM UNIT N".split())
AREA = {t: i for i, t in enumerate("Effect Damage Dot StatusEffect BulletExplosion Pushback DelayedDamage HealAndDamage Hot DamageBoost SmokeScreen WallSpawn HotAndDot Stun".split())}
SKILL = {t: i for i, t in enumerate("Attack Charge Area AreaBuff Shield Invisibility Ww FlyJump Blink Melee StatusEffect ChangeCharacter RapidFireArea None".split())}
AIR = {2, 3, 6, 9, 11, 16, 18, 19, 20, 22}     # ChargeTypes that fly over walls and cannot be hit (host env.c, gadget.c)
# reload (ms) of the attacks whose table row does not hold it: the ammo comes back by a rule of its own (Lumi and Pierce pick it
# up, Angelo and Nori hold the button). Guesses at the pace a player reaches
# a v70 game's tables write words where build 68 has these numbers: the ones the sim reads, from the rows both builds have
# (notes/super_research, env.c, gadget.c). Any other word is OTHER: a pattern or charge with no rule of its own here
OTHER = 99
WORDS = dict(AttackPattern=dict(Swipe=1, Sweep=2, SwipeMinigun=3, VFormation=6, FullSpreadFromStart=7, DiceFive=9, ChangingProjectile=11, HoldToFocus=13, Sequence=14, SequenceIncreaseSpread=16, HoldToBuildUpDamage=17, Trident=20, SidesToCenter=22, CenterWithParallelSides=23),
             ChargeType=dict(Normal=1, JumpKnives=2, Jump=3, Slash=4, Dodge=5, JumpBomb=6, Bounce=7, Chain=8, Slam=9, RoundTripPercent=10, LeapJump=11, FireTackle=12, Cannon=16, Conductor=17, JumpAttack=18, Attach=19, MosquitoFlight=20, Underground=22, Ghost=25, BounceShredder=27),
             UniqueProperty=dict(IS_FISHTANK=14, IS_INSECTMAN=54))
RELOADS = dict(MorningstarWeapon=1300, KatanaKidWeaponSlash=600, BulletstormWeapon=1700, InsectManWeapon=1000)
NUMBERS = "build"     # or "current": fastsim.use_numbers()
FAMILY = ("shots", "dash", "jump", "area", "summon", "buff", "hide", "trap")     # what a super is, for the policy's view of a brawler


@functools.lru_cache(None)
def raw():
    """the tables by row name, build 68's or a v70 game's (read as build 68 would write them)"""
    from nbpc import diversity as D
    if NUMBERS == "current":
        from fastsim import numbers
        J = numbers.read(); rows, has = lambda f: J[f], J.__contains__
    else: rows, has = lambda f: D._rows(f, live=False), lambda f: os.path.exists(os.path.join(D.ASSETS, "csv_logic", f))
    R = lambda f: {r["Name"]: dict(r) for r in rows(f) if r.get("Name")}; items = R("items.csv" if has("items.csv") else "items_logic.csv")
    if "Bomb" not in items and "PiperdefBomb" in items: items["Bomb"] = items["PiperdefBomb"]      # v70's name for what Piper's super drops
    T = dict(ch=R("characters.csv"), sk=R("skills.csv"), pl=R("projectiles_logic.csv"), ps=R("projectiles_skin.csv"), al=R("area_effects_logic.csv"),
                as_=R("area_effects_skin.csv"), st=R("status_effects_logic.csv"), it=items, ac=R("accessories.csv"), ca=R("cards.csv"), act=R("character_actions.csv" if has("character_actions.csv") else "actions.csv"))
    for t, cols in (("sk", ("AttackPattern", "ChargeType")), ("ch", ("UniqueProperty",))):
        for r in T[t].values():
            for c in cols:
                if r.get(c) and not r[c].lstrip("-").isdigit(): r[c] = str(WORDS[c].get(r[c], OTHER))
    for r in T["al"].values():
        if r.get("BorderWidth"): r["InnerRadius"] = str(int(r["Radius"]) - int(r["BorderWidth"]))      # v70 gives the ring's width, build 68 the hole's radius
    return T


def n(r, k, d=0.0):
    try: return float(r.get(k) or d)
    except ValueError: return d


yes = lambda r, k: (r.get(k) or "").lower() == "true"
first = lambda v: (v or "").split(";")[0]
ticks = lambda ms: ms / 50.0


class Build:
    """row stores filled on demand: idx = self.pj(name) adds the row (and what it points at) once"""
    def __init__(self):
        self.R = raw(); self.t = {k: [] for k in COLS}; self.ix = {k: {} for k in COLS}

    def row(self, kind, key, fill):
        """index of row `key`, built by fill() -> dict on first use (reserved first, so cycles end)"""
        if key in self.ix[kind]: return self.ix[kind][key]
        i = self.ix[kind][key] = len(self.t[kind]); self.t[kind].append(None); d = fill(); assert not set(d) - set(COLS[kind]), set(d) - set(COLS[kind])
        neg = {"PJ", "PJ2", "AR", "AR2", "ITEM", "UNIT", "SELFST", "HITST", "STE", "STS", "A1", "A2", "CHAIN", "BULLET", "TRAIL", "AURA", "DEATH", "PET", "SK", "GD1", "GD2", "ULT", "WPN", "OWPN", "OULT"}
        self.t[kind][i] = [float(d.get(c, -1 if c in neg else 0)) for c in COLS[kind]]; return i

    # ---- statuses, areas, projectiles, items, units
    def st(self, name):
        r = self.R["st"].get(name)
        if not r: return -1
        def f():
            if name == "MenderWeaponEnemyTether": return dict(DUR=24, RATE=4, DMG=440, CHG=50)      # Glowy's beam holds on (host superfix_status.c mender_tick: 220 every 4 ticks)
            b = r.get("BooleanAttributes") or ""; ctrl = 0 if not yes(r, "IsDebuff") else 2 if "Fear" in b else 3 if yes(r, "Taunt") else 1 if n(r, "SpeedReducePercent") >= 100 or "Stun" in name else 0
            return dict(DUR=min(n(r, "DurationTicks"), 1200), RATE=n(r, "TriggerRate"), DMG=n(r, "Damage") * 2, HEAL=n(r, "Healing") * 2, SLOWA=n(r, "SpeedReduceAbsolute"), SLOWP=n(r, "SpeedReducePercent"),
                        SPDA=n(r, "SpeedBoostAbsolute"), SPDP=n(r, "SpeedBoostPercent"), SHIELD=n(r, "ShieldPercent"), DMGB=n(r, "DamageBoostPercent"), INVIS={"full": 2, "": 0}.get(r.get("Invisibility") or "", 1),
                        CTRL=ctrl, RECV=n(r, "DamageReceivedBoostPercent"), CHG=n(r, "UltiChargePercent", 100), FIRST=yes(r, "TriggerOnFirstTick"))
        return self.row("st", name, f)

    def ar(self, name):
        r = self.R["al"].get(name)
        if r is None and name in self.R["as_"]: r = self.R["al"].get(self.R["as_"][name].get("Logic") or self.R["as_"][name].get("LogicAreaEffect") or "")
        if not r: return -1
        def f():
            t = r.get("Type") or "Effect"; dm = n(r, "Damage")   # 0 or a percent (<= 100, DamageScaleType) = the skill's own damage
            d = dict(TYPE=AREA.get(t, 0), RAD=n(r, "Radius"), T=max(1, ticks(n(r, "TimeMs"))), DMG=dm * 2 if dm > 100 else 0, PUSH=n(r, "PushbackStrength"), BREAK=yes(r, "DestroysEnvironment"), STE=self.st(r.get("StatusEffectEnemy")),
                     STS=self.st(r.get("StatusEffectSelf")), TICK=max(1, n(r, "StatusEffectTickInterval", 2)), DELAY1=yes(r, "DelayFirstTick"), CHAIN=self.ar(r["ChainAreaEffect"]) if r.get("ChainAreaEffect") else -1,
                     DEAD=n(r, "PushbackDeadzone"), INNER=n(r, "InnerRadius") if t in ("Dot", "Damage") else 0, LOS=yes(r, "RequireLineOfSight"), CV=n(r, "CustomValue"), INP=n(r, "InnerRadiusDamagePercent") / 100, ANG=n(r, "BulletAngleOffset"), SAME=n(r, "SameAreaEffectCanNotDamageMs") / 50)
            if t == "BulletExplosion":
                d.update(NB=n(r, "CustomValue"), BRANGE=n(r, "BulletExplosionBulletDistance") * 100)
                if r.get("BulletExplosionBullet"): d["BULLET"] = self.pj(first(r["BulletExplosionBullet"]))
                if r.get("BulletExplosionItem"): d.update(ITEM=self.it(r["BulletExplosionItem"]), ITEMR=n(r, "BulletExplosionBulletDistance") * 100 * (1 + n(r, "ExpandOnDistance") / 150))
            if t == "DelayedDamage": d["CV"] = ticks(n(r, "CustomValue"))
            if t == "CrossSlashGround": d.update(TYPE=AREA["DelayedDamage"], RAD=500, CV=14)      # Kenji: two slashes across the spot
            if name == "BulletstormUltiMarkArea": d.update(TYPE=AREA["Damage"], DMG=2800)          # Pierce: the marks draw his shells
            if name == "CactusUltiExplosion": d["DMG"] /= 2      # measured: 800 a second
            if t == "Hot": d["CV"] = 10        # Pam's station: 10 % of max HP is DamageScaleType 2's reading of -10
            if t == "DamageBoost": d["CV"] = dm
            return d
        return self.row("ar", name, f)

    def it(self, name):
        r = self.R["it"].get(name)
        if not r: return -1
        def f():
            t = n(r, "TriggerRangeSubTiles"); a = r.get("TriggerAreaEffect")
            v2 = n(r, "Value2") / 50; life = name in ("ClusterMine", "Bomb", "OverchargedBomb"); fuse = name.startswith("StickyBomb")     # Value = arming time, Value2 = the delay after it was stepped on, or (Tick's mines, Piper's bombs) after arming
            return dict(TRIG=0 if fuse or "Bomb" in name and life else t if t > 50 else max(t, 1) * 100, AR=self.ar(a) if a else -1, ARM=n(r, "Value") / 50 if n(r, "Value") >= 100 else 5, WAIT=0 if life or fuse else v2, LIFE=1 if fuse else v2 if life else 0)
        return self.row("it", name, f)

    def un(self, name):
        r = self.R["ch"].get(name)
        if not r: return -1
        def f():
            ty = r.get("Type") or ""; k = 3 if "Cocoon" in name else 0 if ty == "Minion_Building" else 2 if r.get("AutoAttackProjectile") or r.get("WeaponSkill") else 1
            w = self.R["sk"].get(r.get("WeaponSkill") or "", {}); p = first(r.get("AutoAttackProjectile") or w.get("Projectiles")); dm = n(r, "AutoAttackDamage") or n(w, "Damage")
            sp = n(r, "AutoAttackSpeedMs") or max(n(w, "RechargeTime") / 1.5, 400)
            return dict(KIND=k, SPD=n(r, "Speed") / 19.2, HP=n(r, "Hitpoints") * 2, CRAD=n(r, "CollisionRadius", 120), ASPD=max(2, ticks(sp)), ADMG=dm * 2, RANGE=max(n(r, "AutoAttackRange"), 3) * 100 if not w else n(w, "CastingRange") * 100, PJ=self.pj(p) if p else -1,
                        NBS=max(1, n(r, "AutoAttackBulletsPerShot") or n(w, "NumBulletsInOneAttack")), SPREAD=(n(r, "AutoAttackProjectileSpread") or n(w, "Spread")) * .375, AURA=self.ar(r["AreaEffect"]) if r.get("AreaEffect") else -1,
                        DEATH=self.ar(r["DeathAreaEffect"]) if r.get("DeathAreaEffect") else -1, DECAY=n(r, "HealthPromilleLostPerSecond") / 20000, LIFE=n(r, "LifeTimeTicks"), PET=self.un(r["Pet"]) if r.get("Pet") and k == 0 else -1, PDELAY=n(r, "PetAutoSpawnDelay") * 20)
        return self.row("un", name, f)

    def pj(self, name):
        s = self.R["ps"].get(name, {}); r = self.R["pl"].get(s.get("LogicProjectile") or name) or self.R["pl"].get(name)
        if not r: return -1
        s = {**r, **s}      # v70 keeps a shot's areas, statuses, item and chain in the logic row
        def f():
            hit = [self.R_action(a) for a in (r.get("OnEnemyHitActions") or "").split(";") if a]; ste = self.st(s.get("StatusEffectEnemy")) if s.get("StatusEffectEnemy") else next((x for x in hit if x >= 0), -1)
            a2 = s.get("SpawnAreaEffectObject2") or ""
            return dict(SPD=n(r, "Speed") / 20, RAD=n(r, "Radius"), LOB=yes(r, "Indirect"), PC=yes(r, "PiercesCharacters"), PASS=yes(r, "PassesEnvironment"), BREAK=yes(r, "PiercesEnvironment"), DS=n(r, "DamagePercentStart") if n(r, "DamagePercentEnd") else 100,
                        DE=n(r, "DamagePercentEnd") or 100, C0=n(r, "DamageChangeStartPromille") / 1000, C1=n(r, "DamageChangeEndPromille", 1000) / 1000, PUSH=n(r, "PushbackStrength"), STUN=ticks(n(r, "StunLengthMS")), PSTUN=n(r, "PartialStunPromille") / 1000,
                        ONE=yes(r, "DamageOnlyWithOneProj"), DOT=20 if n(r, "DamagesConstantlyTickDelay") < 0 else n(r, "DamagesConstantlyTickDelay"), CFT=yes(r, "ConstantFlyTime"), DELAY=ticks(n(r, "TriggerWithDelayMs")), PRE=ticks(n(r, "PreExplosionTimeMs")), A2P=n(r, "AreaEffect2DamagePercent", 100) / 100, HEAL=n(r, "HealOwnPercent"), LIFE=n(r, "LifeStealPercent"), STE=ste,
                        STS=self.st(s["StatusEffectSelfOnHit"]) if s.get("StatusEffectSelfOnHit") else -1, A1=self.ar(first(s.get("SpawnAreaEffectObject"))), A2=self.ar(a2) if a2 else -1, CHAIN=self.pj(s["ChainBullet"]) if s.get("ChainBullet") else -1,
                        NCH=n(r, "ChainBullets") or (1 if s.get("ChainBullet") else 0), CHSP=n(r, "ChainSpread") * .375, CHDIST=(n(r, "ChainTravelDistance") or 10) * 100, CHCASE=n(r, "ExecuteChainSpecialCase"), TOENEMY=n(r, "ChainsToEnemies"), ITEM=self.it(s["SpawnItem"]) if s.get("SpawnItem") else -1,
                        UNIT=self.un(r["SpawnCharacter"]) if r.get("SpawnCharacter") else -1, HOMS=n(r, "SteerStrength") if n(r, "HomeDistance") else 0, HOMD=n(r, "HomeDistance") * 300, HOMI=n(r, "SteerIgnoreTicks"), HOML=n(r, "SteerLifeTime"), BOOM=n(r, "BoomerangType") if s.get("ChainBullet") else 0,
                        BOUNCE=n(r, "MaxDistanceBounces") or (99 if yes(r, "IsBouncing") else 0), BADD=n(r, "DistanceAddFromBounce"), GRAP=yes(r, "GrapplesEnemy"), UP=n(r, "UniqueProperty"), UPV=n(r, "CustomUniquePropertyValue"), CSH=n(r, "ConsumableShield") * 2, CST=n(r, "ConsumableShieldTicks"),
                        SC0=n(r, "ScaleStart", 100) / 100, SC1=n(r, "ScaleEnd", 100) / 100, SLOWT=n(r, "TravelType") == 1)
        return self.row("pj", name, f)

    def R_action(self, a):
        return self.st(first(self.R["act"].get(a, {}).get("StatusEffects")))

    # ---- skills and brawlers
    def sk(self, name, hyper=False, dmg=None):
        """a skill row; hyper: with the Overcharged* columns in place of the normal ones"""
        s = self.R["sk"].get(name)
        if not s: return -1
        def f():
            oc = lambda k, ko=None: (s.get(ko or "Overcharged" + k) if hyper else None) or s.get(k); bt = s.get("BehaviorType") or "None"; pj = [p for p in (oc("Projectiles") or "").split(";") if p]; a, a2 = oc("AreaEffectObject"), oc("AreaEffectObject2"); follow = s.get("AreaEffectFollowType") or ""
            k = SKILL.get(bt, SKILL["Attack"] if pj else SKILL["None"])
            if k == 0 and not pj: k = SKILL["Area"] if a else SKILL["Melee"]
            if bt == "Portals": k = SKILL["Blink"]
            if bt == "ProjectileShield": k = SKILL["Shield"]
            ms = max(n(s, "MsBetweenAttacks"), 50); act = n(s, "ActiveTime"); wav = max(1, math.ceil((act - 50) / ms - .3)) if k in (0, 9) and name not in ("AttacherWeapon", "KatanaKidWeaponSlash", "MechaDudeBigUlti") else 1; un = first(oc("SummonedCharacters")); it = oc("SpawnedItem"); item = self.R["it"].get(it or "", {}); box = (it or "").endswith(("BoxOfMines", "BoxOfBombs", "BoxOfOverchargedMines"))
            d = dict(KIND=k, DMG=(n(s, "Damage") if dmg is None else dmg) * 2, PCT=n(s, "PercentDamage"), NB=max(1, n(s, "NumBulletsInOneAttack")), SPREAD=n(s, "Spread") * .375, PAT=n(s, "AttackPattern"), RANGE=min(max(n(s, "CastingRange") * 100, 300), 6000), WAVES=min(wav, 24),
                     WGAP=max(1, round(ms / 50)), CD=max(1, ticks(n(s, "Cooldown"))), CAST=ticks(n(s, "CastingTime")) or (0 if yes(s, "ExecuteFirstAttackImmediately") or k else round(ms / 50)), RELOAD=RELOADS.get(name, max(n(s, "RechargeTime"), 200)) / 48, AMMO=max(1, n(s, "MaxCharge", 3)), PJ=self.pj(pj[0]) if pj else -1,
                     PJ2=self.pj(pj[1]) if len(pj) > 1 and self.pj(pj[1]) >= 0 and "SP" not in pj[1][-6:] and "Sp1" not in pj[1] and s.get("AttackPattern") != "23" else -1, AR=self.ar(a) if a else -1, AR2=self.ar(a2) if a2 else -1, UNIT=self.un(un) if un and bt == "Attack" else -1, NUNIT=max(1, n(s, "NumSpawns")), MAXUNIT=max(1, n(s, "MaxSpawns")),
                     CHSPD=n(s, "ChargeSpeed") / 20, CHTYPE=n(s, "ChargeType"), CHPUSH=n(s, "OverchargedChargePushback") if hyper and s.get("OverchargedChargePushback") else n(s, "ChargePushback"), SELFST=self.st(first(oc("ActivationSelfStatusEffects"))), HITST=self.st(first(s.get("OnChargeHitSelfStatusEffect"))),
                     MAXR=yes(s, "AlwaysCastAtMaxRange"), DUR=ticks(act), MSPD=n(s, "MovementSpeed") / 19.2, MOVE=yes(s, "CanMoveAtSameTime"), FOLLOW=follow == "follow", CHARGED=n(s, "DamageModifier") / 100 if s.get("ChargedShotCount") else 0, STEP=0 if s.get("ChargedShotCount") else n(s, "DamageModifier") / 100, KICK={"14": 1, "23": 2}.get(s.get("AttackPattern"), 0))
            if box: d.update(ITEM=self.it("Mine" if "Mine" in it else "OverchargedBomb" if "Over" in it else "Bomb"), NITEM=n(item, "Value"), RITEM=max(n(item, "Value2") * 50, 700 if "Mine" in it else 0))
            if s.get("SpawnItemTriggerType") == "3": d["ITEM"] = -2      # the shot leaves its item only when charged (Gus), or it is a mark (Otis)
            return d
        return self.row("sk", name + ("+" if hyper else "") + ("" if dmg is None else str(dmg)), f)

    def gadget(self, card, main):
        """a gadget card -> gd row: 1 skill (attack / dash / area), 2 dash, 3 heal, 4 area at me, 5 shot at the nearest enemy, 6 next attack's projectile, 7 spawn, 8 shield, 9 speed; 0 = not copied"""
        c = self.R["ca"].get(card, {}); a = self.R["ac"].get(c.get("Skill") or "")
        if not a: return -1
        def f():
            t, sub, sk, obj = a.get("Type") or "", a.get("SubType") or "", a.get("Skill"), first(a.get("CustomObject")); s = self.R["sk"].get(sk or "", {}); w = self.R["sk"].get(self.R["ch"][main].get("WeaponSkill"), {}); v = [n(a, "CustomValue%d" % i) for i in range(1, 6)]
            cd = n(a, "Cooldown") or n(s, "BonusSkillCooldown") / 50 or n(s, "Cooldown") / 50 or 360; cd = cd if cd >= 100 else 360; d = dict(KIND=0, CD=cd)
            if t == "" and a.get("AreaEffect"): d.update(KIND=4, AR=self.ar(first(a["AreaEffect"])), A=n(w, "Damage") * 2)
            elif t == "" and s and self.sk(sk) >= 0: d.update(KIND=1, SK=self.sk(sk))
            elif t == "activate_skill" and obj in self.R["sk"]: d.update(KIND=1, SK=self.sk(obj))
            elif t == "dash": d.update(KIND=2, A=v[0], B=v[1] / 20)
            elif t in ("heal", "heal_attached_and_self", "consume_bush", "heal_damage_taken"): d.update(KIND=3, A=v[0] if 0 < v[0] <= 100 else 25, B=max(1, n(a, "ActiveTicks") / 20))
            elif t in ("repeat_shot", "spin_shoot") and self.pj(obj) >= 0: d.update(KIND=5, PJ=self.pj(obj), A=(v[0] if 0 < v[0] <= 100 else 50) * n(w, "Damage") * 2 / 100, B=(n(a, "Range") or 8) * 300, N=1 if t == "repeat_shot" else 8, C=t == "repeat_shot")
            elif t == "next_attack_change": d.update(KIND=6, PJ=self.pj(obj) if obj else -1, A=1.0)
            elif t == "spawn" and obj in self.R["ch"]: d.update(KIND=7, UNIT=self.un(obj))
            elif t == "spawn" and obj in self.R["it"]: d.update(KIND=7, ITEM=self.it(obj), A=n(w, "Damage") * 2 * (v[0] or 100) / 100)
            elif t in ("consumable_shield", "give_status_effect", "shield_based_on_move_speed", "return_damage", "take_damage"): d.update(KIND=8, A=v[0] * 2 if v[0] > 300 else 3000, B=60)
            elif t in ("movement_speed", "invisible"): d.update(KIND=9, A=25, B=60)
            return d
        return self.row("gd", card, f)

    def brawler(self, name):
        c = self.R["ch"][name]
        if name == "MechaDude": c = {**c, **{k: v for k, v in self.R["ch"]["MechaDudeBig"].items() if k in ("Speed", "Hitpoints", "WeaponSkill", "UltimateSkill", "CollisionRadius", "UltiChargeMul", "UltiChargeUltiMul") and v}}      # Meg spawns in her mech
        w, u = self.R["sk"].get(c.get("WeaponSkill"), {}), self.R["sk"].get(c.get("UltimateSkill"), {}); W, U = self.sk(c.get("WeaponSkill")), self.sk(c.get("UltimateSkill"))
        ow = self.sk(w["OverchargedVersion"]) if w.get("OverchargedVersion") in self.R["sk"] else self.sk(c.get("WeaponSkill"), True); ou = self.sk(c["OverchargedUltimateSkill"]) if c.get("OverchargedUltimateSkill") in self.R["sk"] else self.sk(u["OverchargedVersion"]) if u.get("OverchargedVersion") in self.R["sk"] else self.sk(c.get("UltimateSkill"), True)
        g = [k for k, r in self.R["ca"].items() if r.get("Target") == name and r.get("Type") == "accessory" and r.get("Disabled") != "true"][:2]; gi = [self.gadget(k, name) for k in g] + [-1, -1]
        S = lambda i, k: self.t["sk"][i][COLS["sk"].index(k)]; P = lambda i, k: self.t["pj"][i][COLS["pj"].index(k)] if i >= 0 else 0.0
        wp, up = int(S(W, "PJ")), int(S(U, "PJ")); wa, ua = int(S(W, "AR")), int(S(U, "AR")); A = lambda i, k: self.t["ar"][i][COLS["ar"].index(k)] if i >= 0 else 0.0
        burst = (S(W, "DMG") or A(wa, "DMG")) * S(W, "NB") * S(W, "WAVES") * (.5 if S(W, "NB") > 2 else 1); rng = S(W, "RANGE") if S(W, "KIND") != 2 else A(wa, "RAD")
        k = int(S(U, "KIND")); fam = 4 if S(U, "UNIT") >= 0 or (up >= 0 and P(up, "UNIT") >= 0) else 7 if S(U, "NITEM") > 1 and k == 0 else 0 if k in (0, 9) else (2 if S(U, "CHTYPE") in AIR else 1) if k == 1 else 3 if k in (2, 3) else 2 if k in (7, 8) else 6 if k == 5 else 5
        d = [rng / 3000, n(c, "Speed") / 800, S(W, "RELOAD") / 60, (P(wp, "SPD") or 0) / 200, P(wp, "LOB"), S(W, "KIND") in (2, 9, 12) or (0 < rng < 1000), min(burst / 6000, 2), n(c, "Hitpoints") * 2 / 10000, S(W, "SPREAD") / 60, S(W, "NB") / 5, max(S(U, "RANGE") if k in (0, 1, 7, 8) else A(ua, "RAD"), 0) / 3000,
             min((S(U, "DMG") or A(ua, "DMG")) * S(U, "NB") * min(S(U, "WAVES"), 6) / 8000, 2)] + [float(i == fam) for i in range(8)]
        def f():
            return dict(SPEED=n(c, "Speed"), HP=n(c, "Hitpoints") * 2, CRAD=n(c, "CollisionRadius", 120), SCH=n(c, "UltiChargeMul") / 800000, SCHU=n(c, "UltiChargeUltiMul") / 800000, OCH=n(c, "OverchargeChargeMul") / 800000, WPN=W, ULT=U, OWPN=ow, OULT=ou, GD1=gi[0], GD2=gi[1],
                        UP=n(c, "UniqueProperty"), SPB=n(c, "OverchargeSpeedPercent"), DMB=n(c, "OverchargeDamagePercent"), SHB=n(c, "OverchargeShieldPercent"), LOWSP=0, **{"D%d" % i: float(x) for i, x in enumerate(d)})
        return self.row("br", name, f)


def new_heroes(T):
    """brawlers of tables T with a hero's kit and an enabled unlock card, in table order"""
    open_ = {r.get("Target") for r in T["ca"].values() if r.get("Type") == "unlock" and not yes(r, "Disabled")}
    return [n for n, r in T["ch"].items() if r.get("Type") == "Hero" and n in open_ and r.get("WeaponSkill") in T["sk"] and r.get("UltimateSkill") in T["sk"]]


@functools.lru_cache(None)
def tables():
    from realgame import env_v5 as E
    b = Build(); names = tuple(E.heroes())
    if NUMBERS == "current":      # brawlers newer than the build, those whose attack and super can be read
        for x in new_heroes(b.R): names += (x,) * (x not in names)
    for x in names: b.brawler(x)
    return {k: (tuple(b.ix[k]), np.ascontiguousarray(b.t[k], np.float32).reshape(-1, len(COLS[k]))) for k in COLS}


def main():
    import collections
    T = tables(); print({k: v[1].shape for k, v in T.items()}); nm, B = T["br"]; c = lambda k, x: COLS[k].index(x)
    inv = {v: k for k, v in SKILL.items()}; sk = T["sk"][1]; print("attacks", collections.Counter(inv[int(sk[int(b[c("br", "WPN")]), 0])] for b in B)); print("supers", collections.Counter(FAMILY[int(np.argmax(b[c("br", "D12"):c("br", "D12") + 8]))] for b in B))
    print("gadgets by kind (0 = not copied)", sorted(collections.Counter(int(k) for k in T["gd"][1][:, 0]).items()))
    print("supers with no effect copied:", [m for m, b in zip(nm, B) if inv[int(sk[int(b[c("br", "ULT")]), 0])] in ("None", "ChangeCharacter")])


if __name__ == "__main__": main()
