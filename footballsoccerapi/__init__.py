"""Client for footballsoccerapi.com.

    from footballsoccerapi import Client

    api = Client()                       # reads FSAPI_KEY from the environment
    res = api.matches(country="England", limit=5)

    for m in res["data"]:
        print(m["home_team_name"], m["home_goals"], "-", m["away_goals"], m["away_team_name"])
"""

from .client import Client, DEFAULT_BASE
from .errors import (
    ApiError,
    NotFoundError,
    PlanRequiredError,
    RateLimitError,
    TransportError,
)

__version__ = "1.0.0"

__all__ = [
    "Client",
    "DEFAULT_BASE",
    "ApiError",
    "NotFoundError",
    "PlanRequiredError",
    "RateLimitError",
    "TransportError",
]
