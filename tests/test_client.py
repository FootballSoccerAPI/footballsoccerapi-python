"""No key and no network: a small made-up API answers on this machine."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

import pytest

from footballsoccerapi import ApiError, Client, NotFoundError, PlanRequiredError, RateLimitError, TransportError


class Fake:
    """Gives back the answers it was told, in turn, and keeps the calls it got."""

    def __init__(self):
        fake = self
        self.answers, self.calls = [], []

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                fake.calls.append((self.path, {k.lower(): v for k, v in self.headers.items()}))
                status, body, headers = fake.answers[min(len(fake.calls), len(fake.answers)) - 1]
                raw = body.encode() if isinstance(body, str) else json.dumps(body).encode()
                self.send_response(status)
                for k, v in headers.items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, args=(0.01,), daemon=True).start()

    def say(self, *answers):
        self.answers, self.calls = list(answers), []


def ok(data, **meta):
    return 200, {"data": data, "meta": meta}, {}


def no(status, code, headers=None, **more):
    return status, {"error": {"code": code, "message": "Made-up reason.", **more}, "meta": {"request_id": "req_1"}}, headers or {}


@pytest.fixture
def fake():
    f = Fake()
    yield f
    f.server.shutdown()
    f.server.server_close()


@pytest.fixture
def api(fake):
    return Client("test-key", base_url=fake.url)


def test_data_and_meta_come_back_and_the_key_is_in_the_header(fake, api):
    fake.say(ok([{"match_id": "mt_1"}], total=1))
    r = api.matches(country="England", season=None, full=True)
    path, headers = fake.calls[0]
    assert r["data"][0]["match_id"] == "mt_1" and r["meta"]["total"] == 1 and api.last_meta["total"] == 1
    assert path == "/v1/matches?country=England&full=true"
    assert headers["x-api-key"] == "test-key" and headers["user-agent"].startswith("footballsoccerapi-python/")


@pytest.mark.parametrize("name, args, path", [
    ("match", ["mt_1"], "/v1/matches/mt_1"), ("match_statistics", ["mt_1"], "/v1/matches/mt_1/statistics"), ("match_lineups", ["mt_1"], "/v1/matches/mt_1/lineups"),
    ("results_yesterday", [], "/v1/results/yesterday"), ("results_latest", [], "/v1/results/latest"), ("fixtures_upcoming", [], "/v1/fixtures/upcoming"),
    ("teams", [], "/v1/teams"), ("team", ["tm_1"], "/v1/teams/tm_1"), ("team_form", ["tm_1"], "/v1/teams/tm_1/form"), ("team_stats", ["tm_1"], "/v1/teams/tm_1/stats"),
    ("team_match_stats", ["tm_1"], "/v1/teams/tm_1/match-stats"), ("head_to_head", ["tm_1", "tm_2"], "/v1/teams/tm_1/head-to-head/tm_2"),
    ("distance", ["tm_1", "tm_2"], "/v1/teams/tm_1/distance/tm_2"), ("leagues", [], "/v1/leagues"), ("league_season_stats", ["lg_1", 2025], "/v1/leagues/lg_1/seasons/2025/stats"),
    ("standings", ["lg_1", 2025], "/v1/standings/lg_1/2025"), ("countries", [], "/v1/countries"), ("grounds", [], "/v1/grounds"), ("live", [], "/v1/live"),
    ("live_match", ["mt_1"], "/v1/live/mt_1"), ("match_events", ["mt_1"], "/v1/matches/mt_1/events"), ("results_today", [], "/v1/results/today"), ("results", ["2026-08-01", "2026-08-31"], "/v1/results?date_from=2026-08-01&date_to=2026-08-31"),
    ("fixtures_today", [], "/v1/fixtures/today"), ("league", ["lg_1"], "/v1/leagues/lg_1"), ("league_players", ["lg_1", 2025], "/v1/leagues/lg_1/seasons/2025/players"), ("team_matches", ["tm_1"], "/v1/teams/tm_1/matches"),
])
def test_every_method_calls_its_own_endpoint(fake, api, name, args, path):
    fake.say(ok([]))
    getattr(api, name)(*args)
    assert fake.calls[0][0] == path


def test_a_walk_goes_through_every_page(fake, api):
    fake.say(ok([{"n": 1}, {"n": 2}], next_cursor="abc"), ok([{"n": 3}], next_cursor=None))
    assert [m["n"] for m in api.walk_matches(season=2025)] == [1, 2, 3]
    assert parse_qs(urlsplit(fake.calls[1][0]).query) == {"season": ["2025"], "limit": ["100"], "cursor": ["abc"]}


def test_a_walk_never_goes_round_for_ever(fake, api):
    fake.say(ok([{"n": 1}], next_cursor="same"))
    with pytest.raises(TransportError) as e:
        list(api.walk_matches())
    assert e.value.code == "same_page" and len(fake.calls) == 2


def test_sixty_ids_go_as_two_calls(fake, api):
    fake.say(ok([{"x": 1}]))
    assert len(api.matches_by_ids(f"mt_{i}" for i in range(60))) == 2 and len(fake.calls) == 2


def test_refusals_say_why(fake, api):
    fake.say(no(403, "plan_required", needs_plan="live", your_plan="free", upgrade_url="https://footballsoccerapi.com/pricing"))
    with pytest.raises(PlanRequiredError) as e:
        api.live()
    assert (e.value.needs_plan, e.value.your_plan, e.value.status, e.value.request_id) == ("live", "free", 403, "req_1")
    fake.say(no(404, "not_found"))
    with pytest.raises(NotFoundError):
        api.match("mt_0")
    fake.say(no(401, "unknown_key"))
    with pytest.raises(ApiError, match="Made-up reason"):
        api.countries()


def test_too_many_calls(fake, api):
    fake.say(no(429, "rate_limited", {"Retry-After": "1"}), ok({"fine": 1}))
    assert api.countries()["data"] == {"fine": 1} and len(fake.calls) == 2
    fake.say(no(429, "rate_limited", {"Retry-After": "1"}))
    with pytest.raises(RateLimitError):
        api.countries()
    assert len(fake.calls) == 2
    fake.say(no(429, "day_spent", {"Retry-After": "30000"}))
    with pytest.raises(RateLimitError) as e:
        api.countries()
    assert e.value.retry_after == 30000 and len(fake.calls) == 1


def test_something_else_answered_or_nothing_did(fake, api):
    fake.say((502, "<html>", {}))
    with pytest.raises(TransportError):
        api.countries()
    fake.say((200, "<html>", {}))
    with pytest.raises(TransportError):
        api.countries()
    with pytest.raises(TransportError):
        Client("k", base_url="http://127.0.0.1:1").countries()


def test_a_missing_key_is_said_plainly(monkeypatch):
    monkeypatch.delenv("FSAPI_KEY", raising=False)
    with pytest.raises(ValueError, match="free key"):
        Client()


def test_the_table_on_a_day_and_at_home(fake, api):
    fake.say(ok({"table": []}))
    api.standings("lg_1", 2025, as_of="2026-01-01", venue="home")
    assert fake.calls[0][0] == "/v1/standings/lg_1/2025?as_of=2026-01-01&venue=home"
