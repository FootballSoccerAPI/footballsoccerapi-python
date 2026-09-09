"""Straight into a DataFrame.

The client has no dependencies and does not import pandas — but a response is
plain dicts, so it goes into one without any adapter or helper. This is what
most people will actually do with it, so it is worth showing rather than
leaving to be worked out.

    pip install pandas
    FSAPI_KEY=your_key python examples/into_pandas.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd  # noqa: E402

from footballsoccerapi import Client  # noqa: E402

api = Client()

# A whole season, streamed rather than held twice.
rows = list(api.walk_matches(league_id="lg_24T9Z0G", season=2024, status="finished"))

df = pd.DataFrame(rows)
df["total_goals"] = df["home_goals"] + df["away_goals"]

print(f"{len(df)} matches\n")
print("goals per match by month")
print("-" * 40)

by_month = (
    df.assign(month=pd.to_datetime(df["kickoff_date"]).dt.to_period("M"))
      .groupby("month")["total_goals"]
      .agg(["count", "mean"])
      .round(2)
)
print(by_month)

print("\nhome advantage by month")
print("-" * 40)
print(
    df.assign(month=pd.to_datetime(df["kickoff_date"]).dt.to_period("M"),
              home_win=(df["full_time_result"] == "home"))
      .groupby("month")["home_win"]
      .mean()
      .mul(100)
      .round(1)
)

# A field we do not hold comes back as None rather than vanishing, so a column
# is always there and pandas reads it as NaN. Counting them is how you check
# coverage before trusting an average.
print(f"\nmatches with a kickoff price: {df['kickoff_book_pct'].notna().sum()} of {len(df)}")
