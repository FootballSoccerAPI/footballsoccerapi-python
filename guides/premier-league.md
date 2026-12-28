# Premier League API in Python

The Premier League table, results, fixtures, top scorers and live scores in a few lines of Python, from the [Football Soccer API](https://footballsoccerapi.com). Get a [key](https://footballsoccerapi.com/free-key), set it as `FSAPI_KEY`, and install the client:

```bash
pip install git+https://github.com/FootballSoccerAPI/footballsoccerapi-python
```

The Premier League is `lg_24T9Z0G`, and a season goes by the year it starts in, so 2026/27 is `2026`:

```python
from footballsoccerapi import Client

api = Client()                      # reads FSAPI_KEY
LEAGUE, SEASON = "lg_24T9Z0G", 2026
```

| You want | Call | Plan |
|---|---|---|
| [Yesterday's results](#yesterdays-results) | `results_yesterday()` | Free |
| [The table](#the-premier-league-table) | `standings()` | Archive |
| [Results and whole seasons](#results-and-whole-seasons) | `results()`, `walk_matches()` | Archive |
| [Top scorers](#top-scorers) | `league_players()` | Archive |
| [One club](#one-club) | `team_form()`, `head_to_head()` | Archive |
| [Fixtures](#fixtures) and [live scores](live-scores.md) | `fixtures_upcoming()`, `live()` | Live |

[The plans](https://footballsoccerapi.com/pricing) say what each one opens. A call outside yours raises `PlanRequiredError`, which names the plan it needs.

## Yesterday's results

Works on the free key. On a day without a match the list is empty.

```python
for m in api.results_yesterday(league_id=LEAGUE)["data"]:
    print(m["home_team_name"], m["home_goals"], "-", m["away_goals"], m["away_team_name"])
```

## The Premier League table

```python
table = api.standings(LEAGUE, SEASON)["data"]["table"]
for t in table:
    print(f"{t['position']:>2} {t['team_name']:<26} {t['played']:>2} {t['goal_difference']:>+4} {t['points']:>3}")
```

The table as it stood on any day, or with home matches only:

```python
new_year = api.standings(LEAGUE, 2025, as_of="2026-01-01")["data"]["table"]
at_home = api.standings(LEAGUE, 2025, venue="home")["data"]["table"]
print("Top at New Year:", new_year[0]["team_name"], "and best at home:", at_home[0]["team_name"])
```

## Results and whole seasons

```python
august = api.results("2025-08-01", "2025-08-31", league_id=LEAGUE)["data"]
print(len(august), "matches in August 2025")

goals = matches = 0
for m in api.walk_matches(league_id=LEAGUE, season=2024, status="finished"):
    goals += m["home_goals"] + m["away_goals"]
    matches += 1
print(matches, "matches,", round(goals / matches, 2), "goals a match")
```

`walk_matches()` asks for page after page, a hundred matches each.

## Top scorers

```python
for p in api.league_players(LEAGUE, SEASON, sort="-goals", limit=10)["data"]:
    print(p["player_name"], p["team_name"], p["goals"], "goals in", p["minutes"], "minutes")
```

`sort` also takes `-assists`, `-shots`, `-key_passes`, `-tackles`, `-saves`, `-yellow_cards` and others, and `min_minutes=900` leaves out who hardly played.

## One club

```python
club = next(t for t in api.teams(q="Arsenal", country="England")["data"] if t["team_name"] == "Arsenal")
form = api.team_form(club["team_id"], last=6)["data"]
print(club["team_name"], form["form"], form["summary"]["points"], "points from six")

rival = next(t for t in api.teams(q="Chelsea", country="England")["data"] if t["team_name"] == "Chelsea")
for m in api.head_to_head(club["team_id"], rival["team_id"], limit=5)["data"]["matches"]:
    print(m["kickoff_date"], m["venue"], m["goals_for"], "-", m["goals_against"])
```

Both speak from the side of the first club: `goals_for` are its goals.

## Fixtures

```python
for m in api.fixtures_upcoming(league_id=LEAGUE, days=14)["data"]:
    print(m["kickoff_date"], m["home_team_name"], "v", m["away_team_name"])
```

Up to 30 days ahead.

[`examples/premier_league.py`](../examples/premier_league.py) puts the table, the top scorers and the next matches in one script.

## More

- [Champions League guide](champions-league.md) and [live score guide](live-scores.md)
- [Every endpoint](https://footballsoccerapi.com/documentation), and [the client](../README.md)
- [Support](https://footballsoccerapi.com/support) for the data or your account
