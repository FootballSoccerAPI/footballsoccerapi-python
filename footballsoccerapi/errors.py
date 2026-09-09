"""Errors that explain themselves.

The API never sends a bare status code — a refusal names the plan it needs, a
rate limit says how long to wait, a bad id says which one. Raising a plain
exception would throw all of that away and leave the caller holding a number,
having to re-read a response they no longer have.
"""

from __future__ import annotations

from typing import Any, Dict, Optional


class ApiError(Exception):
    """Anything the API refused."""

    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        request_id: Optional[str] = None,
        body: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.request_id = request_id
        self.body = body or {}


class PlanRequiredError(ApiError):
    """The endpoint exists; your plan does not reach it."""

    @property
    def your_plan(self) -> Optional[str]:
        return self.body.get("your_plan")

    @property
    def needs_plan(self) -> Optional[str]:
        return self.body.get("needs_plan")

    @property
    def upgrade_url(self) -> Optional[str]:
        return self.body.get("upgrade_url")


class RateLimitError(ApiError):
    """Too many calls this minute.

    ``retry_after`` comes from the response rather than being guessed, so you
    can wait exactly as long as you need to instead of backing off blindly.
    """

    def __init__(self, *args: Any, retry_after: int = 1, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.retry_after = retry_after


class NotFoundError(ApiError):
    """No such match, club, competition or ground."""


class TransportError(ApiError):
    """Something other than the API answered — a proxy, or a challenge page."""
