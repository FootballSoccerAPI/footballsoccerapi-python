# Champions League API in Python

Champions League results, seasons, top scorers, fixtures and live scores in Python, from the [Football Soccer API](https://footballsoccerapi.com). Get a [key](https://footballsoccerapi.com/free-key), set it as `FSAPI_KEY`, and install the client:

```bash
pip install git+https://github.com/FootballSoccerAPI/footballsoccerapi-python
```

## Find the competition

Several competitions in the world have Champions League in their name, so take the one with the whole name. This works on the free key:

```python
from footballsoccerapi import Client

api = Client()                      # reads FSAPI_KEY
found = api.leagues(q="UEFA Champions League")["data"]
cup = next(c for c in found if c["league_name"] == "UEFA Champions League")
LEAGUE, SEASON = cup["league_id"], cup["season_last"]
print(LEAGUE, cup["match_count"], "matches, seasons from", cup["season_first"], "to", SEASON)
```

The id never changes, so you can keep it. A season goes by the year it starts in: 2025/26 is `2025`.

| You want | Call | Plan |
|---|---|---|
| [Last night's results](#last-nights-results) | `results_yesterday()` | Free |
| [A whole season](#a-whole-season) | `walk_matches()` | Archive |
| [One club's run](#one-clubs-run) | `walk_matches()` | Archive |
| [Top scorers](#top-scorers) | `league_players()` | Archive |
| [Fixtures and live](#fixtures-and-live) | `fixtures_upcoming()`, `live()` | Live |

[The plans](https://footballsoccerapi.com/pricing) say what each one opens. A call outside yours raises `PlanRequiredError`, which names the plan it needs.

## Last night's results

```python
for m in api.results_yesterday(league_id=LEAGUE)["data"]:
    print(m["home_team_name"], m["home_goals"], "-", m["away_goals"], m["away_team_name"])
```

## A whole season

```python
DONE = "finished,finished_after_extra_time,finished_after_penalties"
season = list(api.walk_matches(league_id=LEAGUE, season=2024, status=DONE, sort="kickoff_utc"))
final = season[-1]
print(len(season), "matches. The last one:", final["home_team_name"], final["home_goals"], "-", final["away_goals"], final["away_team_name"])
```

**Knockout matches can go on after 90 minutes,** and then they have a status of their own. With `status="finished"` alone you would miss them, so ask for all three as above.

`regular_time_result` is the result after 90 minutes, `extra_time_home_goals` and `extra_time_away_goals` tell about extra time, and `shootout_home_goals` and `shootout_away_goals` about penalties. They are `None` when there was none, or when it is not held. `decided_by` finds the matches that settled a tie in one way: `aggregate`, `away_goals`, `extra_time`, `penalties` or `replay`.

```python
for m in season:
    if m["match_status"] == "finished_after_penalties":
        print(m["kickoff_date"], m["home_team_name"], "v", m["away_team_name"], "penalties:", m["shootout_home_goals"], "-", m["shootout_away_goals"])
```

The early rounds of the summer are part of the season too, so the first matches of a season are qualifiers.

## One club's run

```python
club = final["home_team_name"]
for m in season:
    if club in (m["home_team_name"], m["away_team_name"]):
        print(m["kickoff_date"], m["home_team_name"], m["home_goals"], "-", m["away_goals"], m["away_team_name"])
```

## Top scorers

```python
for p in api.league_players(LEAGUE, 2024, sort="-goals", limit=10)["data"]:
    print(p["player_name"], p["team_name"], p["goals"], "goals")
```

## Fixtures and live

```python
for m in api.fixtures_upcoming(league_id=LEAGUE, days=30)["data"]:
    print(m["kickoff_date"], m["home_team_name"], "v", m["away_team_name"])

for m in api.live(league_id=LEAGUE)["data"]:
    print(m["elapsed_minutes"], m["home_team_name"], m["home_goals"], "-", m["away_goals"], m["away_team_name"])
```

Both lists are empty when nothing is near. [`examples/champions_league.py`](../examples/champions_league.py) prints a season and its last match. The same calls work for the Europa League, the Conference League and every domestic cup: only the name you look for changes.

## More

- [Premier League guide](premier-league.md) and [live score guide](live-scores.md)
- [Every endpoint](https://footballsoccerapi.com/documentation), and [the client](../README.md)
- [Support](https://footballsoccerapi.com/support) for the data or your account
