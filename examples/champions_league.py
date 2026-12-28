"""A Champions League season: how many matches and goals, those settled on penalties, and the last one.

    FSAPI_KEY=your_key python examples/champions_league.py 2024     # 2024/25
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from footballsoccerapi import Client, PlanRequiredError  # noqa: E402

api = Client()
season = int(sys.argv[1]) if len(sys.argv) > 1 else 2024

# Several competitions have Champions League in their name, so this takes the one with the whole name.
name = "UEFA Champions League"
league = next(c for c in api.leagues(q=name)["data"] if c["league_name"] == name)
# Knockout matches that went on after 90 minutes have a status of their own.
DONE = "finished,finished_after_extra_time,finished_after_penalties"

try:
    matches = list(api.walk_matches(league_id=league["league_id"], season=season, status=DONE, sort="kickoff_utc"))
except PlanRequiredError as e:
    sys.exit(f"That needs the {e.needs_plan} plan: {e.upgrade_url}")
if not matches:
    sys.exit(f"No match of {season} is held.")

goals = sum(m["home_goals"] + m["away_goals"] for m in matches)
print(f"{name} {season}/{(season + 1) % 100:02}: {len(matches)} matches with the qualifiers, {goals / len(matches):.2f} goals a match")

for m in matches:
    if m["match_status"] == "finished_after_penalties":
        print(f"On penalties, {m['kickoff_date']}: {m['home_team_name']} {m['shootout_home_goals']}-{m['shootout_away_goals']} {m['away_team_name']}")

m = matches[-1]
print(f"The last match, {m['kickoff_date']}: {m['home_team_name']} {m['home_goals']}-{m['away_goals']} {m['away_team_name']}")
