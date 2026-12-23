"""Rule modules: one per judgment rule file (a brawler: `<live name>.py` in snake case, a shared topic: `shared_<topic>.py`)
plus base.py (the fallback behaviours). Each module registers its rules on import (judgment.core.rule); rule_player
imports them all."""
