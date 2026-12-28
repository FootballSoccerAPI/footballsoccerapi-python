# Live football scores in Python

Live scores of football matches from all over the world, with the minute, in a few lines of Python, from the [Football Soccer API](https://footballsoccerapi.com). Get a [key](https://footballsoccerapi.com/free-key), set it as `FSAPI_KEY`, and install the client:

```bash
pip install git+https://github.com/FootballSoccerAPI/footballsoccerapi-python
```

Live scores need the [Live plan](https://footballsoccerapi.com/pricing).

## What is being played now

```python
from footballsoccerapi import Client

api = Client()                      # reads FSAPI_KEY
now = api.live()

for m in now["data"]:
    print(f"{m['elapsed_minutes'] or 0:>3}'  {m['league_name']}: {m['home_team_name']} {m['home_goals']}-{m['away_goals']} {m['away_team_name']}")
print(now["meta"]["seconds_behind"], "seconds since the last change")
```

One country with `api.live(country="England")`, or one competition with `api.live(league_id="lg_24T9Z0G")`, which is the Premier League.

`match_status` says where a match is, such as `in_play_second_half`. At the break it is `half_time`, so show that and not the minute.

## Follow the scores

Ask again after `poll_seconds`, which every answer gives, and say only what changed:

```python
import time

seen = {}
while True:
    now = api.live()
    for m in now["data"]:
        score = (m["home_goals"], m["away_goals"])
        if m["match_id"] in seen and seen[m["match_id"]] != score:
            print("Goal:", m["home_team_name"], m["home_goals"], "-", m["away_goals"], m["away_team_name"])
        seen[m["match_id"]] = score
    time.sleep(now["meta"]["poll_seconds"])
```

A score can also go back when a goal is taken away. That shows here as a change like any other, so compare with what you had before you call it a goal.

A match leaves the list when it is over. Its result is then in `api.results_today()`.

## Who scored

```python
playing = api.live()["data"] or api.results_yesterday(limit=1)["data"]
if playing:
    match = api.match_events(playing[0]["match_id"])["data"]
    for e in match["events"] or []:         # None when no events are held
        print(e["minute"], e["type"], e["team_name"])
```

`type` is `goal`, `penalty_goal`, `own_goal`, `yellow_card`, `red_card` or `substitution`. Not every competition publishes them. Then `events` is `None`, which does not mean that nothing happened. `events_held` says how much there is: `full`, `goals_and_red_cards`, `substitutions_only` or `none`.

## The rest of the day

```python
for m in api.fixtures_today(country="England")["data"]:
    print(m["league_name"], m["home_team_name"], "v", m["away_team_name"])

for m in api.results_today(country="England")["data"]:
    print(m["league_name"], m["home_team_name"], m["home_goals"], "-", m["away_goals"], m["away_team_name"])
```

[`examples/live_scores.py`](../examples/live_scores.py) follows the scores in your terminal.

## Good to know

- **Keep the key on your server.** A key in a web page or an app can be copied by anyone who opens it. Ask from a server of your own.
- **One call covers every match.** Asking for each match by itself costs a call each time, and the list already has them all.
- **With webhooks** you hear of a goal, a card or a kickoff without asking. The [live scores page](https://footballsoccerapi.com/documentation/live) says more.

## More

- [Premier League guide](premier-league.md) and [Champions League guide](champions-league.md)
- [Every endpoint](https://footballsoccerapi.com/documentation), and [the client](../README.md)
- [Support](https://footballsoccerapi.com/support) for the data or your account
