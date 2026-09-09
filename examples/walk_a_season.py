"""Walking a whole season with the cursor.

The cursor pages by sort position rather than offset, so this stays quick to
the end and a match arriving mid-walk cannot shift the boundary and make you
skip a row. Use it rather than counting pages yourself.

    FSAPI_KEY=your_key python examples/walk_a_season.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from footballsoccerapi import Client  # noqa: E402

api = Client()

matches = goals = home_wins = 0

for m in api.walk_matches(league_id="lg_24T9Z0G", season=2024, status="finished"):
    matches += 1
    goals += (m.get("home_goals") or 0) + (m.get("away_goals") or 0)
    if m.get("full_time_result") == "home":
        home_wins += 1

print(f"{matches} matches, {goals} goals")
print(f"{goals / max(1, matches):.2f} a game, home won {home_wins / max(1, matches) * 100:.1f}%")

# The same answer in one call, if the summary was all you wanted. Worth
# knowing before writing the loop.
one = api.league_season_stats("lg_24T9Z0G", 2024)["data"]
print(f"\nOr in one request: {one['goals_per_match']} a game, home {one['home_win_pct']}%")
