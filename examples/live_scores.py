"""Live scores in the terminal. Prints every match in play, then each change of score. Stop it with Ctrl+C.

    FSAPI_KEY=your_key python examples/live_scores.py             # every country
    FSAPI_KEY=your_key python examples/live_scores.py England

Needs the Live plan.
"""

import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from footballsoccerapi import Client, PlanRequiredError  # noqa: E402

api = Client()
country = sys.argv[1] if len(sys.argv) > 1 else None
seen = {}

try:
    while True:
        now = api.live(country=country)
        for m in now["data"]:
            score = (m["home_goals"], m["away_goals"])
            if seen.get(m["match_id"]) != score:
                mark = "*" if m["match_id"] in seen else " "
                print(f"{mark} {m['elapsed_minutes'] or 0:>3}'  {m['home_team_name']} {score[0]}-{score[1]} {m['away_team_name']}  ({m['country_name']}, {m['league_name']})")
            seen[m["match_id"]] = score
        time.sleep(now["meta"].get("poll_seconds") or 10)
except PlanRequiredError as e:
    print(f"That needs the {e.needs_plan} plan: {e.upgrade_url}")
except KeyboardInterrupt:
    print("Stopped.")
