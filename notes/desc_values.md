# Description values (issue #55 step 2): how the client fills <VALUEn>

Static reading of the shipped `libg.so` (v68.279, `engine/native/LIBG_SHA256`), first 2026-11-25, completed 2026-11-27 on
branch `claude/bsrl-sim-pr-csv-check-7l9ubh` (main 4656c06). Not run in the host. The Python port is `desc_values.py`
(`CODES`); `desc_audit` uses it.

## Where

- cards.csv `Value` / `Value2` / `Value3` are codes, not numbers: for a card whose Type is accessory the client reads
  each in turn and switches on it to compute the number that fills `<VALUE1>` .. `<VALUE3>`.
- Description builder: around 0x90bde8 .. 0x90e4f4 (the `<VALUE1>` / `<VALUE2>` string loads at 0x90c074 / 0x90c098). The
  card Type dispatch (table 0x1fc058) sends accessory cards to 0x90ccd0. The code switch is at 0x90d5ac: `code - 1`
  indexes the halfword jump table at 0x1fc2e0 (85 entries, above that the default 0x90e4f4), target = 0x90d548 + 4 x entry.
  The file has no section headers: virtual address = file offset in the first segment. Disassembled with
  `llvm-objcopy -I binary -O elf64-littleaarch64 libg.so raw.o; llvm-objdump -D --triple=aarch64 raw.o`.
- Registers in the switch: x23 = the AccessoryData, x22 = the brawler's CharacterData (x22 +0x260 = its weapon SkillData),
  x20 = the card's owner (for the level).

## Reading the getters

- Column getters are 16-byte stubs `adrp x8, page; ldr x0, [x0, #8]; ldr w1, [x8, #slot]; b getInt` (0xcf6a18 int,
  0xcf6a28 bool, 0xcf6a08 string). The slot word is filled at load time by name: `adrp x1, name; add x1, ...; bl 0xcf7228;
  str w0, [x8, #slot]`. Scanning every such store gives slot -> column name for 2176 slots, and so the column of every
  stub (664). Examples: 0xa933d0 CustomValue1, 0xa932c8 ActiveTicks, 0xb0dc14 skill Damage, 0xb0dc5c MsBetweenAttacks,
  0xb0d948 CastingRange, 0xab31e8 character Hitpoints (slot 0x123fdbc).
- Linked rows are pointers in the data object. The newer tables load each column by name into a struct field:
  `adrp x1, name; bl 0xe96e10; ldr x0, [x19, #table]; bl 0xac3c6c; str w0, [x19, #off]`. That gives the field maps of the
  status effects (loader 0xba34bc: +0x98 DurationTicks, +0xa0 TriggerRate, +0xab TriggerOnFirstTick, +0xb8 Damage, +0xf0
  Healing, +0xf8 SpeedBoostPercent, ...) and the area effects (0xa9553c: +0x98 StatusEffectEnemy, +0xe0 ChainAreaEffect,
  +0x124 TimeMs, +0x134 Damage, +0x13c CustomValue, +0x140 CustomValue2, ...).
- AccessoryData links, from what each case reads through them: +0x58 StatusEffectAlly, +0x60 StatusEffectEnemy, +0x70
  AreaEffect (the area fields above), +0x78 PetAreaEffect, +0x80 Skill, +0x90 the CustomObject list; libg looks it up in
  the table the case needs (0xad2af0 areas, 0xad2b60 characters, 0xad2f1c projectiles, 0xad2b7c skills).
- Read by guess [?] (not from a loader): CharacterData +0xb8 = AreaEffect (codes 39, 40, 45, 63: Janet's speaker area),
  SkillData +0xa0 = AreaEffectObject (code 71), ProjectileData +0x128 = SpawnAreaEffectObject (from #64), +0x22c =
  SteerLifeTime (from #63, Amber).
- Helpers: 0xba5510 / 0xba5574 = a status's total damage / healing: max(0, DurationTicks / TriggerRate +
  TriggerOnFirstTick) x Damage (Healing), or TriggerOnFirstTick x it when TriggerRate < 1. 0x90eb00 and the inline
  `madd` = the level scale x + (level - 1) x (x / 10). 0xa18e8c (reached through 0x90df58) prints ticks as seconds.

## The codes

| Codes | Number | Unit |
|---|---|---|
| 1-6 | \|CustomValue1..6\| | |
| 10 | CustomValue6 / 40 | |
| 11, 46 / 72 | CustomValue1 / 100, CustomValue3 / 100 | |
| 12, 16 | \|PetAreaEffect / AreaEffect Damage\| | |
| 13, 15, 20, 22 | ActivationDelay, ShieldTicks, ActiveTicks, SpeedBoostTicks | s |
| 14 | ShieldPercent | |
| 17 | AreaEffect CustomValue (ticks) | s |
| 18, 19 | ActiveTicks / CustomValue1 (shown only with CustomValue1 >= 1) | |
| 23, 86 | \|CustomObject area Damage\| (its ChainAreaEffect's when 0) | |
| 24, 25, 30, 44 | CustomValue2, 1, 3, 4 (ticks) | s |
| 26, 79, 80, 82, 84 | DurationTicks of: the CustomObject area's StatusEffectEnemy, the AreaEffect's StatusEffectEnemy, StatusEffectEnemy, StatusEffectAlly (82 and 84) | s |
| 27 | CustomValue2 / weapon MsBetweenAttacks | |
| 28 | ActiveTicks / 20 | |
| 29 | CustomObject character Hitpoints (not level-scaled) | |
| 31 | CustomValue1 / 100 + 1 | |
| 32 | CustomValue3 x 100 / weapon CastingRange | |
| 37, 42 | AreaEffect TimeMs, the CustomObject projectile's SpawnAreaEffectObject TimeMs (x 0.02 ticks) | s |
| 38 | 100 - \|100 + CustomValue3\| x \|100 + CustomValue4\| / 100 (two cuts combined) | |
| 39, 40, 45 | \|CustomObject character's AreaEffect Damage / CustomValue2 / CustomValue\| | |
| 41 | CustomObject projectile SteerLifeTime | s |
| 48 | CustomValue1 + 100 | |
| 50, 51 / 68, 54, 66 | weapon Damage at level x CustomValue1, 2, 3, 4 % | |
| 52, 53, 58 | -(MinigunDudeTowerBurstHeal / PocoRegenArea / CactusCoverHeal Damage) % of Hitpoints at level (areas named in the code) | |
| 55, 62, 63 | \|AreaEffect / CustomObject area / CustomObject character's AreaEffect Damage\| % of weapon Damage at level | |
| 56, 57, 59 / 64 | Hitpoints at level x CustomValue1, 4, \|2\| % | |
| 61, 73 | \|AreaEffect Damage\| % of Hitpoints at level | |
| 70 | CustomValue1 (with a %) | |
| 71 | CustomObject skill Damage, or its AreaEffectObject's Damage x CustomValue % when that is set, at level | |
| 74 | the weapon projectile's area status total damage at level x CustomValue1 % | |
| 77, 78 | StatusEffectEnemy total damage, StatusEffectAlly total healing, at level | |
| 81, 85 | CustomObject skill / Skill Damage at level | |
| 83 | StatusEffectAlly SpeedBoostPercent | |
| 47 | the CustomObject projectile's SilenceDurationMS / 50 (ticks; projectile +0x1d8) | s |
| 49 | CustomValue1 / the weapon's projectiles per attack (0xb0e1f0, below) | |
| 60 | the Pet's Hitpoints at level x CustomValue1 % (CharacterData +0x250 = Pet) | |
| 65 | the Pet's weapon Damage at level x CustomValue4 % | |
| 67 | the CustomObject area's StatusEffectEnemy Damage, at level when the status has ScaleWithUpgrades (+0x13a) | |
| 75, 76 | 100 - StatusEffectEnemy total damage (StatusEffectAlly total healing) x 100 / the same of the weapon projectile's status | |
| 33, 69 | no number | |

Not decoded (desc_values gives None): 21 (SpeedBoost x 100 / a CharacterData field), 34, 35, 43, 87-90. None of them is
in use by a gadget text.

Codes 47, 49, 60, 65, 67, 75 and 76 (2026-12-07, branch `claude/issue-55-star-desc-audit`), read at their cases 0x90d87c,
0x90dd78, 0x90e180, 0x90e00c, 0x90dbb8, 0x90e46c, 0x90e158. The column of each linked field comes from the loaders' name
strings: SkillData createReferences 0xb0ac80 (+0xa0 AreaEffectObject, +0xd8 SpawnedItem), CharacterData 0xab0298 (+0x250
Pet), LogicProjectileData (+0x110 StatusEffectAlly, +0x118 StatusEffectEnemy, +0x128 SpawnAreaEffectObject at 0xaf9090;
+0x1d8 SilenceDurationMS / 50 at 0xaf742c; +0x1ed DamageOnlyWithOneProj at 0xaf7650), area effects (+0x80
BulletExplosionItem at 0xa96ebc, +0x118 the Type enum at 0xa96604: Damage 0, SmokeScreen 1, Dot 2, Heal 3, Hot 4,
BulletExplosion 5, ...), status effects (+0x13a ScaleWithUpgrades at 0xba4508). The int column slots (SkillData ActiveTime
0x1241344, MsBetweenAttacks 0x1241354, AttackPattern 0x124135c, NumBulletsInOneAttack 0x1241360) from the name-to-slot
stores as before.

0xb0e1f0 (projectiles per attack of a SkillData), used by code 49: a SpawnedItem of item Types 8 / 11 / 58 / 63 -> an item
field (+0xc8, not read); else an AreaEffectObject of Type BulletExplosion with CustomValue >= 1 -> that CustomValue; else
the first projectile's SpawnAreaEffectObject with a BulletExplosionItem -> its CustomValue; else AttackPattern 11 with a
field at +0x1a4 -> 1; else max(ActiveTime, 1) / MsBetweenAttacks (1 when MsBetweenAttacks < 1) x (1 with
DamageOnlyWithOneProj, else NumBulletsInOneAttack). desc_values gives None for the two branches it does not read.
Charlie: 3 / (150 / 100 x 1) = 3 spiders.

Checks against numbers settled elsewhere: Piper's Auto Aimer 180 (50: 1800 x 5 % at power 11, gadget.c), Bea 4 bees (19:
16 / 4), Darryl 25 % (10: 1000 / 40, #63), Amber 3 flames / 5 s / 1890 (3, 41, 51; #63), Barley's potion 810/s (59),
Bibi 1000/s for 4 s (her card's own Value, #22), Angelo's drain 660 (71: 2200 x 15 % at power 11; #78 measured 660).
Janet's speaker (63): 10 % of 2000 = 200 damage per second at power 11.

## Paths

Descriptions that do not use codes embed paths such as `<!card.accessory.skill.damage.scaleToLevel>`, which name the data
directly. `desc_values.resolve_path` walks them (links and modifiers in its docstring). Component and trait paths (2026-12-07)
follow the card's or the character's Components / Traits into character_components_logic.csv (whose columns are arrays:
the unnamed lines under a row) and traits.csv, with `[i]` indexes. Left unresolved: the `arcade` root, `maxAmmo`,
`cactusMinionHealing`, `bulletExplosionTriggerCount`, and `actionsOnCancelOnDamage`. With the codes, 191 of the 195
placeholders in gadget texts resolve.

## Star powers (2026-12-07)

A star power card's Value columns are numbers, and the same builder shows them by the card's Type. Before the Type switch,
every card gets `<VALUE2>` = Value2 (0x90bf08) and `<VALUE3>` = Value3 / 50 ticks as seconds (0x90bf24). The Type enum is
the name -> number map the cards loader builds (0xaa3000 .. 0xaa9800: `berserker` 7, `prey_on_the_weak` 2, `accessory` 80,
... the numbers starfx.c and star_audit print). The dispatch (0x90bf54 .. 0x90c5e0) tests bit masks, then the halfword
tables 0x1fbf3c (Type - 11) and 0x1fc058 (Type - 2, base 0x90c024; `accessory` lands on 0x90ccd0 as above); the case fills
`<VALUE>` = `<VALUE1>` and may replace the others. Read so far (`desc_values.STAR_CASES`, the Types of enabled star powers):

| Case | `<VALUE1>` (`<VALUE2>`) | Types |
|---|---|---|
| 0x90c6a0 (default) | Value1 | 99 Types: `reduce_all_damage`, `berserker`, `steal_souls2`, ... |
| 0x90c024 | Value1 ticks as seconds | 13: `stun_trap`, `stun_wall_push`, ... |
| 0x90c66c | Value1 (Value2 ticks as seconds, 0x90c5a4) | 7: `heal_continuous`, ... |
| 0x90cfcc | Value2 (Value1) | `prey_on_the_weak` |
| 0x90c520 | Value1 x 0.01 | `reload_on_hit` |
| 0x90c6bc | Value1 at the power level (0x90eb00) | `environment_pierce_damage`, `heal_on_blink` |

The other cases (about 60 Types, each with its own code) are not read: desc_values gives None. Crow's Carrion Crow
(`prey_on_the_weak`, Value 50, Value2 30) reads "+30% damage ... to targets with 50% or less health": the swap is the
game's own text, while starfx.c applies +Value1 % at Value2 % hp (desc_audit flags it; star_check.DESC_OPEN).
