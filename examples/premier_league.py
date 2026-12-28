"""The Premier League in one script: the table, the top scorers and the next matches.

    FSAPI_KEY=your_key python examples/premier_league.py          # the newest season
    FSAPI_KEY=your_key python examples/premier_league.py 2024     # 2024/25
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from footballsoccerapi import Client, PlanRequiredError  # noqa: E402

LEAGUE = "lg_24T9Z0G"

api = Client()
season = int(sys.argv[1]) if len(sys.argv) > 1 else api.leagues(q="Premier League", country="England")["data"][0]["season_last"]

try:
    print(f"Premier League {season}/{(season + 1) % 100:02}\n")
    for t in api.standings(LEAGUE, season)["data"]["table"]:
        print(f"{t['position']:>3} {t['team_name']:<26} {t['played']:>3} {t['goal_difference']:>+4} {t['points']:>4}")

    print("\nTop scorers")
    for p in api.league_players(LEAGUE, season, sort="-goals", limit=5)["data"]:
        print(f"{p['goals']:>3} {p['player_name']}, {p['team_name']}")

    print("\nThe next ten days")
    for m in api.fixtures_upcoming(league_id=LEAGUE, days=10)["data"]:
        print(f"{m['kickoff_date']}  {m['home_team_name']} v {m['away_team_name']}")
except PlanRequiredError as e:
    print(f"That needs the {e.needs_plan} plan: {e.upgrade_url}")
