"""Randomised battles of the real game (the exam's side) and the rule-based players on it.

  env_v5       battles on the engine's host: maps, brawlers, teams, loadouts, rewards
  obs_v5       what the rule player, the planner and the host checks see of a battle (no policy is trained on it)
  ladder       the fixed battles that every player is rated on; fastsim/host.py plays a policy on the same ones
  rule_player  plays a slot by the judgment rules in judgment/
  planner, intent, roles   the older rule planner: its goals and what each brawler's super is for
  live_numbers, v70_port   newer balance numbers and newer brawlers on this game build, both off until asked for
"""
