# Brawler research -> planner profile (#91 / #92)

How a brawler goes from "class default" to its own planner profile. The status of every playable brawler is in
[CHECKLIST.md](CHECKLIST.md) (generated: `python -m realgame.roles --checklist`). The pilot (one brawler per class) is in
[README.md](README.md).

## What a profile is
`roles.profile(codename)`: roles (finisher / engage_dash / escape_dash / heal / ...), ambush + trigger distance, lurk.
Unresearched brawlers get their class default (roles.py module doc: from the game's ClassArchetype and the super's
BehaviorType). The planner's role rules read it: super_escape, lurk, ambush, super_engage, and the
finisher gate on rule 4. They are off unless the planner is made with `planner.RulePlanner(roles=True)`; no script does that now
(the old trainer's flag did), only the self-checks.

## Steps per brawler (tick the CHECKLIST columns as you go)
1. **Pick.** Every playable brawler gets researched (README "Rule principle"). The class default only covers a brawler
   until then.
2. **Research** (`researched`). One subagent per brawler: Sonnet 5.5, **high** effort (pilot: about 15 % more tokens than
   medium for twice the sources and a real conflicts section). Prompt = [BRIEF.md](BRIEF.md) + the codename + its facts:
   `python -c "from realgame import roles; print(roles.facts('Sniper'))"`. Output `notes/super_research/<name>.md`.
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
   "Piper vs Edgar lurks"). `python -m realgame.planner && python -m realgame.roles && python -m realgame.roles --checklist`.

The checklist's `trained` column names runs of the trainer that was removed on Dec 29; nothing fills it now.

## What is left (from CHECKLIST.md, Dec 23)
- All 106 playable brawlers are researched and all but Wendy have rules. A new brawler starts at step 1.
- Table rules not confirmed by the brawler's own research (`?`): Chester, Lumi, Darryl, El Primo, Damian, Ollie, Trunk, Alli, Buzz, Gigi,
  Mico, Sam, Kenji, Shade, Grom.
- Numbers not checked against the tables: R-T, Chester, Wendy. No planner scene: Chester, Sandy, Wendy.
- super_finish needs a whole super's damage: skills.csv `Damage` is per bullet / per hit. It switches on from the tables only with a
  `super_audit` json (`$ROLES_SUPER_AUDIT`); without one only brawlers that name it in `BRAWLERS` have it.
