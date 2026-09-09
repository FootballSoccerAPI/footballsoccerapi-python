"""The simple client, start to finish.

No classes, nothing installed. If you want to know whether this API has what
you need, this is the shortest way to find out.

    FSAPI_KEY=your_key python examples/simple.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fsapi_simple import fsapi_call, fsapi_get  # noqa: E402

# ---- recent results ----

matches = fsapi_get(
    "/v1/matches", country="England", status="finished", limit=5, sort="-kickoff_utc"
)

print("Most recent five in England")
print("-" * 62)

for m in matches:
    print(f"{m['kickoff_date']}  {m['home_team_name']:<22} "
          f"{m['home_goals']}-{m['away_goals']} {m['away_team_name']:<22}")

# ---- a whole competition-season in one call ----

season = fsapi_get("/v1/leagues/lg_24T9Z0G/seasons/2024/stats")

print(f"\n{season['league_name']} {season['season']}")
print("-" * 62)
print(f"  {'matches':<22} {season['matches']:,}")
print(f"  {'goals a game':<22} {season['goals_per_match']}")
print(f"  {'home wins':<22} {season['home_win_pct']}%")
print(f"  {'draws':<22} {season['draw_pct']}%")
print(f"  {'average travel':<22} {season['average_travel_km']} km")

if season.get("common_scorelines"):
    top = season["common_scorelines"][0]
    print(f"  {'commonest score':<22} {top['score']} ({top['share_pct']}%)")

# ---- and how old the archive is ----

res = fsapi_call("/v1/matches", limit=1)
print(f"\nArchive as of {res['meta'].get('data_as_of', 'unknown')}")
