# Brawler research -> planner profile -> training (#91 / #92)

How a brawler goes from "class default" to its own planner profile. The status of every playable brawler is in
[CHECKLIST.md](CHECKLIST.md) (generated: `python -m roles --checklist`). The pilot (one brawler per class) is in
[README.md](README.md).

## What a profile is
`roles.profile(codename)`: roles (finisher / engage_dash / escape_dash / heal / ...), ambush + trigger distance, lurk.
Unresearched brawlers get their class default (roles.py module doc: from the game's ClassArchetype and the super's
BehaviorType). The planner's role rules (`--plan-roles 1`) read it: super_escape, lurk, ambush, super_engage, and the
finisher gate on rule 4.

## Steps per brawler (tick the CHECKLIST columns as you go)
1. **Pick.** Every playable brawler gets researched (README "Rule principle"), in rounds of 6-8: brawlers in, or about
   to join, the training pool first; then the control brawlers (Gene, Tara, Frank, Buzz, Gale, Lou, Charlie, Willow);
   then the rest by class. The class default only covers a brawler until its round.
2. **Research** (`researched`). One subagent per brawler: Sonnet 5.5, **high** effort (pilot: about 15 % more tokens than
   medium for twice the sources and a real conflicts section). Prompt = [BRIEF.md](BRIEF.md) + the codename + its facts:
   `python -c "import roles; print(roles.facts('Sniper'))"`. Output `notes/super_research/<name>.md`.
   - Reddit blocks cloud IPs (its own 403): search snippets only, no mirrors. Fandom: the `api.php` wikitext route.
   - Do not research the bush-reveal duration per brawler: no source has it; it is a sim measurement (#92).
3. **Review the file.** Codename right; every number tagged; mirror / unopened sources marked; claims the brief asked
   for are there (super role table, ambush / lurk table, rule sketch).
4. **Check the numbers** (`checked`). Compare range, super range, super damage / heal with the game tables
   (`roles.facts`, skills.csv); the tables win every conflict. Add an assert for the numbers a rule uses to
   `roles._check`.
5. **Profile and own rules.** Add the brawler to `roles.BRAWLERS` (only the fields that differ from its class default, with `file` and
   a one-line `why`) and to `roles.STATUS`. A play the shared role rules don't cover gets a **brawler rule**: a
   `planner._<name>` method gated by `self._has(v, "<name>")`, its name in `RULES` (its priority) and in the brawler's
   `rules` (Piper: `snipe_band`). It must end in an existing intent kind (+ a mode scored in env_v5 if "achieved"
   needs its own test); a new kind is an OBS bump. Plays that the game tables can detect switch on in `roles.default`
   for every brawler that has them (`roles.MECHANIC`: dash_escape, point_blank, barrel_zone, heal_mate / heal_panic,
   charge_cover, avoid_brawl), as a default until the research is in. A brawler keeps a shared rule only if its
   research shows the same effect, the same delivery (aimed shot / area / stacking attacks / passive) and the same
   conditions; otherwise it gets its own rule (Lou's stacking freeze is not Buzz's aimed stun). Every unique mechanic,
   main attack included, gets a rule (Piper: `snipe_band`). A research round clears a brawler's `?` (checklist,
   `roles.unconfirmed`): add the confirmed table rule to its `BRAWLERS` rules, or replace it with the brawler's own rule.
6. **Scene** (`scene`). A synthetic planner self-check scene for the brawler's key play in `planner._check` (e.g.
   "Piper vs Edgar lurks"). `python -m planner && python -m roles && python -m roles --checklist`.
7. **Train** (`trained`). A run with the brawler in the pool and `--plan-roles 1`; record the run in `roles.STATUS`.

## Measuring a run
- `python scorecard.py <run>`: the rule census and follow rate per rule (super_escape, lurk, ambush, super_engage show
  up by name), `evalp_plan` vs `eval` on the same seeds.
- Intent ends per kind: a super escape that lands is `super` achieved; a lurk / ambush wait broken by a shot is `hide`
  invalid.
- `policy_video --overlay 1` (or `--play-plan`) to watch the picks with their reasons.

## r53 (Piper fine-tune with the role rules)
r52's command plus `--plan-roles 1` (needs `--intent-scale > 0` and `--p-plan > 0` or `--eval-plan 1`, as r52 has).
For Piper the role rules that fire are super_escape (her jump away from divers), lurk (hold fire in a bush vs divers),
the finisher gate (she has no attack super: no change) and keep_away measuring a dash's reach. Ambush and super_engage
need close-range brawlers in the pool.

## Rules still to write
In this order (gaps: README "Mechanics without a rule yet"; the checklist's "Per super mechanic" table shows them):
1. Fix the default role of the Attack supers with no table damage (finisher today, so rule 4 fires Pam's turret):
   check `area_effects.csv` / summons first, then `summon` / `utility` where they deal no damage.
2. One rule per effect *and* delivery, never one shared "control" rule: pull (Gene aimed, Tara area), stun (Frank
   cone, Buzz aimed), freeze (Lou stacking attack), slow (Emz area), push (Gale), cocoon (Charlie), mind control
   (Willow); then summons / turrets, shields, invisibility, area buffs, thrower cover, healing main attacks. The table
   columns (`SpawnCharacter`, `PushbackStrength`, `StunLengthMS`, `super_audit.effect_tree`) find the candidates; the
   research decides whether two brawlers really share a rule.
3. Then every other brawler's own rules from its research round (the one-off supers Meg, Draco, Carl, Artie, Gray,
   Bolt, Alli, Sprout are no special case).
4. Two sim measurements unlock more table rules: `super_audit` whole-super damage / heal (super_finish for every attack
   super; the heals in area effects: Byron, Pam) and the bush-reveal duration after a shot (#92: `w["sees"]`, `hid_vs`).
- Every researched brawler has its own rules now (README "Round 3"; the left-out plays are listed there). 35 of 106
  brawlers have own rules, most from the tables (README "Round 4"); the other 97 still need their research round.
- super_finish stays Mortis-only: skills.csv `Damage` is per bullet / per hit, so a whole super's damage needs a
  `super_audit` measurement per brawler before the absolute-hp finish can switch on from the tables.
- The #92 duel check from skills.csv DPS (today the ambush gate is the strength ratio R with a first-strike margin).
