"""The client for footballsoccerapi.com.

Standard library only. No requests, no httpx, nothing to keep in step with
anything else, it will still import in five years.

Every method returns the decoded response with its meta intact, because the
meta is where the API says how old the data is and how many rows matched.
Stripping it to hand back a bare list would throw away the part that stops a
figure being quoted without its base.
"""

from __future__ import annotations

import http.client
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Iterable, Iterator, List, Optional

from .errors import (
    ApiError,
    NotFoundError,
    PlanRequiredError,
    RateLimitError,
    TransportError,
)

VERSION = "1.1.0"
DEFAULT_BASE = "https://api.footballsoccerapi.com"


class Client:
    """Talks to the API.

    >>> api = Client("fsa_live_...")
    >>> res = api.matches(country="England", limit=5)
    >>> res["data"][0]["home_team_name"]
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = DEFAULT_BASE,
        retry_on_rate_limit: bool = True,
        timeout: int = 20,
    ) -> None:
        # Falling back to the environment means a notebook can be shared
        # without the key going with it.
        key = api_key or os.environ.get("FSAPI_KEY", "")

        if not key:
            raise ValueError(
                "An API key is required and none was given. Pass it directly, or set "
                "FSAPI_KEY in the environment. A free key takes a minute and needs no "
                "card: https://footballsoccerapi.com/free-key"
            )

        self.key = key
        self.base = base_url.rstrip("/")
        self.retry_on_rate_limit = retry_on_rate_limit
        self.timeout = timeout
        self.last_meta: Dict[str, Any] = {}

    # ------------------------------------------------------------------ core

    def request(self, path: str, **params: Any) -> Dict[str, Any]:
        """One request. Returns ``{"data": ..., "meta": {...}}``."""
        return self._ask(path, params, self.retry_on_rate_limit)

    def _ask(self, path: str, params: Dict[str, Any], retry: bool) -> Dict[str, Any]:
        clean = {
            k: ("true" if v is True else "false" if v is False else v)
            for k, v in params.items()
            if v is not None and v != ""
        }

        url = self.base + "/" + path.lstrip("/")
        if clean:
            url += "?" + urllib.parse.urlencode(clean)

        req = urllib.request.Request(
            url,
            headers={
                "X-API-Key": self.key,
                "Accept": "application/json",
                "User-Agent": f"footballsoccerapi-python/{VERSION}",
            },
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as res:
                payload = json.loads(res.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return self._refused(err, path, params, retry)
        except (OSError, http.client.HTTPException) as err:  # no connection, or one that stopped part way
            raise TransportError(0, "connection_failed",
                                 f"Could not reach the API: {getattr(err, 'reason', err)}") from err
        except ValueError as err:
            # Not JSON means something in front of the API answered rather than
            # the API itself. Saying so sends you to the right layer.
            raise TransportError(
                0, "unexpected_response",
                "The API replied without a JSON body. Something between you and it may "
                "have intercepted the request."
            ) from err

        self.last_meta = payload.get("meta", {})
        return {"data": payload.get("data"), "meta": self.last_meta}

    def _refused(self, err: urllib.error.HTTPError, path: str,
                 params: Dict[str, Any], retry: bool) -> Dict[str, Any]:
        status = err.code

        try:
            payload = json.loads(err.read().decode("utf-8"))
        except Exception:
            raise TransportError(
                status, "unexpected_response",
                f"The API returned {status} without a JSON body. Something between you "
                "and it may have intercepted the request."
            ) from err

        detail = payload.get("error", {}) or {}
        message = detail.get("message", f"Request failed with {status}")
        code = detail.get("code", "unknown")
        request_id = (payload.get("meta") or {}).get("request_id")

        if status == 429:
            after = err.headers.get("Retry-After", "")
            wait = max(1, int(after)) if after.isdigit() else 1

            # Tried once more after a short wait, using the API's own figure.
            # A day's calls that are spent ask for hours, so that is not waited for.
            if retry and wait <= 60:
                time.sleep(wait)
                return self._ask(path, params, False)

            raise RateLimitError(status, code, message, request_id, detail,
                                 retry_after=wait)

        if status == 403 and "needs_plan" in detail:
            raise PlanRequiredError(status, code, message, request_id, detail)
        if status == 404:
            raise NotFoundError(status, code, message, request_id, detail)

        raise ApiError(status, code, message, request_id, detail)

    # --------------------------------------------------------------- matches

    def matches(self, **filters: Any) -> Dict[str, Any]:
        return self.request("/v1/matches", **filters)

    def match(self, match_id: str) -> Dict[str, Any]:
        return self.request(f"/v1/matches/{match_id}")

    def matches_by_ids(self, match_ids: Iterable[str], **filters: Any) -> List[Dict[str, Any]]:
        """Several matches in one request.

        Chunked to fifty because that is the limit, so a longer list is handled
        rather than refused. Each id costs one call against your rate limit:
        what batching saves is round trips, not quota.
        """
        ids = list(match_ids)
        out: List[Dict[str, Any]] = []

        for i in range(0, len(ids), 50):
            chunk = ids[i:i + 50]
            res = self.matches(ids="-".join(chunk), limit=50, **filters)
            out.extend(res["data"] or [])

        return out

    def match_statistics(self, match_id: str) -> Dict[str, Any]:
        return self.request(f"/v1/matches/{match_id}/statistics")

    def match_lineups(self, match_id: str) -> Dict[str, Any]:
        return self.request(f"/v1/matches/{match_id}/lineups")

    def match_events(self, match_id: str) -> Dict[str, Any]:
        """Goals, cards and substitutions, minute by minute."""
        return self.request(f"/v1/matches/{match_id}/events")

    def walk_matches(self, **filters: Any) -> Iterator[Dict[str, Any]]:
        """Every match matching the filters, one at a time.

        Uses the cursor rather than page numbers. A cursor pages by sort
        position, so the ten-thousandth page is as quick as the first and a
        match arriving mid-walk cannot shift the boundary and make you skip a
        row, which counting pages yourself will eventually do.
        """
        cursor: Optional[str] = None
        filters.setdefault("limit", 100)

        while True:
            res = self.matches(cursor=cursor, **filters)

            for row in res["data"] or []:
                yield row

            following = res["meta"].get("next_cursor")
            if not following:
                return
            if following == cursor:
                raise TransportError(0, "same_page", "The API gave the same page twice, so the walk was stopped.")
            cursor = following

    def results_yesterday(self, **params: Any) -> Dict[str, Any]:
        """Every result of yesterday. The main call of a free key."""
        return self.request("/v1/results/yesterday", **params)

    def results_today(self, **params: Any) -> Dict[str, Any]:
        """Today's results so far."""
        return self.request("/v1/results/today", **params)

    def results(self, date_from: Optional[str] = None, date_to: Optional[str] = None, **params: Any) -> Dict[str, Any]:
        """Results between two days, both included, as YYYY-MM-DD."""
        return self.request("/v1/results", date_from=date_from, date_to=date_to, **params)

    def results_latest(self, **params: Any) -> Dict[str, Any]:
        """The latest results your plan reads."""
        return self.request("/v1/results/latest", **params)

    def fixtures_today(self, **params: Any) -> Dict[str, Any]:
        """What is played today."""
        return self.request("/v1/fixtures/today", **params)

    def fixtures_upcoming(self, **params: Any) -> Dict[str, Any]:
        """What is still to be played, in the next ``days``, up to 30."""
        return self.request("/v1/fixtures/upcoming", **params)

    # ----------------------------------------------------------------- clubs

    def teams(self, **params: Any) -> Dict[str, Any]:
        """Find a club by name, in any spelling."""
        return self.request("/v1/teams", **params)

    def team(self, team_id: str) -> Dict[str, Any]:
        return self.request(f"/v1/teams/{team_id}")

    def team_matches(self, team_id: str, **params: Any) -> Dict[str, Any]:
        """A club's matches, seen from its side: ``opponent_name``, ``goals_for`` and ``goals_against``."""
        return self.request(f"/v1/teams/{team_id}/matches", **params)

    def team_form(self, team_id: str, **params: Any) -> Dict[str, Any]:
        return self.request(f"/v1/teams/{team_id}/form", **params)

    def team_stats(self, team_id: str, **params: Any) -> Dict[str, Any]:
        return self.request(f"/v1/teams/{team_id}/stats", **params)

    def team_match_stats(self, team_id: str, **params: Any) -> Dict[str, Any]:
        """Shots, possession, corners, cards, and every formation used."""
        return self.request(f"/v1/teams/{team_id}/match-stats", **params)

    def head_to_head(self, team_id: str, opponent_id: str, **params: Any) -> Dict[str, Any]:
        return self.request(f"/v1/teams/{team_id}/head-to-head/{opponent_id}", **params)

    def distance(self, team_id: str, opponent_id: str) -> Dict[str, Any]:
        """How far one club travels to another, as the crow flies."""
        return self.request(f"/v1/teams/{team_id}/distance/{opponent_id}")

    # ---------------------------------------------------- competitions, more

    def leagues(self, **params: Any) -> Dict[str, Any]:
        return self.request("/v1/leagues", **params)

    def league(self, league_id: str) -> Dict[str, Any]:
        """One competition, with its seasons."""
        return self.request(f"/v1/leagues/{league_id}")

    def league_players(self, league_id: str, season: int, **params: Any) -> Dict[str, Any]:
        """Top scorers, or the most of anything else with ``sort``, such as ``-assists``."""
        return self.request(f"/v1/leagues/{league_id}/seasons/{season}/players", **params)

    def league_season_stats(self, league_id: str, season: int) -> Dict[str, Any]:
        """A competition-season summarised in one call."""
        return self.request(f"/v1/leagues/{league_id}/seasons/{season}/stats")

    def standings(self, league_id: str, season: int, **params: Any) -> Dict[str, Any]:
        """The table. ``as_of`` gives it as it stood on a day, and ``venue`` counts home or away matches only."""
        return self.request(f"/v1/standings/{league_id}/{season}", **params)

    def countries(self, **params: Any) -> Dict[str, Any]:
        return self.request("/v1/countries", **params)

    def grounds(self, **params: Any) -> Dict[str, Any]:
        """Grounds, with capacity and playing surface."""
        return self.request("/v1/grounds", **params)

    def live(self, **params: Any) -> Dict[str, Any]:
        """In play now. The meta says how far behind the feed is, and when to ask again."""
        return self.request("/v1/live", **params)

    def live_match(self, match_id: str) -> Dict[str, Any]:
        """One match in play."""
        return self.request(f"/v1/live/{match_id}")
