"""Client for footballsoccerapi.com.

    from footballsoccerapi import Client

    api = Client()                       # reads FSAPI_KEY from the environment
    res = api.matches(country="England", limit=5)

    for m in res["data"]:
        print(m["home_team_name"], m["home_goals"], "-", m["away_goals"], m["away_team_name"])
"""

from .client import DEFAULT_BASE, VERSION as __version__, Client
from .errors import (
    ApiError,
    NotFoundError,
    PlanRequiredError,
    RateLimitError,
    TransportError,
)

__all__ = [
    "Client",
    "DEFAULT_BASE",
    "ApiError",
    "NotFoundError",
    "PlanRequiredError",
    "RateLimitError",
    "TransportError",
    "__version__",
]
