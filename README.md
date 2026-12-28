# Football API for Python

The official Python client for the **[Football Soccer API](https://footballsoccerapi.com)**: football results since 2012, live scores, fixtures, league tables, lineups and team statistics from more than 1,300 competitions in over 170 countries.

```bash
pip install git+https://github.com/FootballSoccerAPI/footballsoccerapi-python
```

```python
from footballsoccerapi import Client

api = Client()   # reads FSAPI_KEY from the environment

for m in api.results_yesterday(country="England")["data"]:
    print(m["home_team_name"], m["home_goals"], "-", m["away_goals"], m["away_team_name"])
```

Python 3.9 or newer. Standard library only: nothing else is installed.

There are two versions in here: one file with three functions, and the full client.

---

## Guides

| Guide | What is in it |
|---|---|
| **[Premier League API](guides/premier-league.md)** | The table now and on any day, results, whole seasons, top scorers, form and head to head, fixtures |
| **[Champions League API](guides/champions-league.md)** | Finding the competition, a whole season, extra time and penalties, one club's run, top scorers |
| **[Live football scores](guides/live-scores.md)** | What is being played now, following the scores, who scored, the rest of the day |

```python
from footballsoccerapi import Client

api = Client()

# The Premier League table, 2025/26
for t in api.standings("lg_24T9Z0G", 2025)["data"]["table"]:
    print(t["position"], t["team_name"], t["points"])

# Every match being played now
for m in api.live()["data"]:
    print(m["elapsed_minutes"], m["home_team_name"], m["home_goals"], "-", m["away_goals"], m["away_team_name"])
```

The other leagues work the same way. `api.leagues(q="bundesliga")` gives the id of a competition.

---

## The simple one

One file, three functions, no classes. Copy `fsapi_simple.py` next to your script or notebook.

```python
from fsapi_simple import fsapi_get

matches = fsapi_get("/v1/matches", country="England", status="finished", limit=5)

for m in matches:
    print(m["home_team_name"], m["home_goals"], "-", m["away_goals"], m["away_team_name"])
```

That is the whole thing:

| | |
|---|---|
| `fsapi_get(path, **params)` | the data |
| `fsapi_call(path, **params)` | the data **and** the meta |
| `fsapi_walk(path, **params)` | every row, paging for you |

Use this in a notebook or a script. Use the package below for something that has to keep working.

---

## Your API key

Pass it directly, or leave it out and set `FSAPI_KEY` in the environment:

```python
api = Client("fsa_live_...")   # directly
api = Client()                 # reads FSAPI_KEY
```

```bash
FSAPI_KEY=fsa_live_... python your-script.py
```

The environment is safer, above all in a notebook: a key written into a cell ends up in a screenshot or a shared file.

A [free key](https://footballsoccerapi.com/free-key) takes a minute and needs no card. It reads yesterday, as one whole day, at 50 calls a day. [The plans](https://footballsoccerapi.com/pricing) add league tables, live scores, fixtures ahead and every season since 2012.

---

## The package

```python
from footballsoccerapi import Client

api = Client()

res = api.matches(country="England", status="finished", limit=5)

for m in res["data"]:
    print(f"{m['home_team_name']} {m['home_goals']}-{m['away_goals']} {m['away_team_name']}")
```

### Straight into pandas

The client does not import pandas and does not depend on it, but a response is plain dicts, so it
goes into a DataFrame with no adapter:

```python
import pandas as pd

rows = list(api.walk_matches(league_id="lg_24T9Z0G", season=2024))
df = pd.DataFrame(rows)

df["total_goals"] = df["home_goals"] + df["away_goals"]
df.groupby("league_name")["total_goals"].mean()
```

A field we do not hold comes back as `None` rather than vanishing from the response, so a column is
always present and pandas reads it as `NaN`. Counting those is how you check coverage before
trusting an average, see `examples/into_pandas.py`.

### Errors that explain themselves

The API never sends a bare status code, and neither does this.

```python
from footballsoccerapi import PlanRequiredError, RateLimitError

try:
    api.live()
except PlanRequiredError as e:
    print(f"Needs {e.needs_plan}, you have {e.your_plan}, {e.upgrade_url}")
except RateLimitError as e:
    print(f"Wait {e.retry_after}s")
```

Rate limits are retried once by default using the API's own figure, because guessing a backoff when
the response tells you the answer is worse for both sides. Pass `retry_on_rate_limit=False` to
handle it yourself.

A response that is not JSON raises `TransportError` saying so, rather than a confusing decode
error, that means something between you and the API answered, usually a proxy or a challenge page,
and knowing which layer failed saves an hour.

### Walking large sets

```python
for match in api.walk_matches(league_id="lg_24T9Z0G", season=2024):
    ...   # every match in the season, memory flat
```

The cursor pages by sort position rather than offset, so the ten-thousandth page is as quick as the
first and a match arriving mid-walk cannot shift the boundary and make you skip a row.

### Batching

```python
matches = api.matches_by_ids(["mt_0CXSZRJ", "mt_087EP2A", ...])
```

Fifty ids in one request instead of fifty requests; longer lists are chunked rather than refused.
Each id costs one call against your rate limit, the same as fetching them separately, what
batching saves is round trips, not quota.

### The meta comes back with the data

```python
res = api.matches(season=2024)

res["data"]                  # the matches
res["meta"]["total"]         # how many matched
res["meta"]["data_as_of"]    # when the archive was last rebuilt
```

A client that stripped the meta to hand you a bare list would be throwing away the part that stops
a figure being quoted without its base.

---

## Examples

```bash
export FSAPI_KEY="the key from your account"

python examples/simple.py          # the simple client, start to finish
python examples/premier_league.py   # the table, top scorers and next matches
python examples/champions_league.py # a season, and those settled on penalties
python examples/live_scores.py      # live scores in the terminal
python examples/quickstart.py      # recent results
python examples/walk_a_season.py   # walk a season with the cursor
python examples/into_pandas.py     # into a DataFrame (needs pandas)
```

`quickstart.py` runs on a free key. `live_scores.py` needs the Live plan. The others read a whole season, so they need the Archive plan.

---

## Ids

Ids carry their type, `mt_` for a match, `lg_` for a competition, `tm_` for a club, `vn_` for a
ground. A club id passed where a competition belongs fails loudly instead of quietly returning the
wrong thing, and raw integers are refused.

## What is in the archive

Matches from July 2012 onwards across more than 1,300 competitions, with goals, cards, corners, shots, possession, lineups, formations, referees and grounds where the competition publishes them.

Coverage varies by competition, and **every competition and season publishes its own fill rate per
field**. That is the figure to build against rather than an archive-wide average, a field can be
near complete in one competition and absent from another.

## Questions

**Is there a free football API for Python?** Yes. A [free key](https://footballsoccerapi.com/free-key) reads all of yesterday's matches in every country, with no card.

**Can I get Premier League data in Python?** Yes: tables, results since 2012, fixtures, top scorers, lineups and live scores. Start with the [Premier League guide](guides/premier-league.md).

**Does it have live scores?** Yes, on the Live plan, with `api.live()`. The [live score guide](guides/live-scores.md) follows them as they change.

**Something is wrong or missing.** For the data or your account, use the [support page](https://footballsoccerapi.com/support). For this client, open an [issue](https://github.com/FootballSoccerAPI/footballsoccerapi-python/issues).

## Documentation

- [Every endpoint](https://footballsoccerapi.com/documentation)
- [OpenAPI spec](https://footballsoccerapi.com/v1/openapi.json) and
  [Postman collection](https://footballsoccerapi.com/v1/postman.json)
- [The PHP client](https://github.com/FootballSoccerAPI/footballsoccerapi-php)
- [Status](https://footballsoccerapi.com/status) and
  [support](https://footballsoccerapi.com/support)

## Licence

MIT, see [LICENSE](LICENSE). The data is under the [API's terms](https://footballsoccerapi.com/terms).
