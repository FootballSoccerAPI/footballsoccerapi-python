"""Recent results.

Runs on a free key, which reads yesterday.

    FSAPI_KEY=your_key python examples/quickstart.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from footballsoccerapi import Client  # noqa: E402

api = Client()   # reads FSAPI_KEY from the environment

res = api.matches(country="England", status="finished", limit=5, sort="-kickoff_utc")

print(f"{res['meta'].get('total', 0):,} matches match those filters. The five most recent:\n")

for m in res["data"]:
    print(f"{m['kickoff_date']}  {m['home_team_name']} {m['home_goals']}-"
          f"{m['away_goals']} {m['away_team_name']}  ({m['league_name']})")

# Every response says how old it is. Worth reading rather than assuming live.
print(f"\nArchive as of {res['meta'].get('data_as_of')}")
