# Changelog

## 1.0.1

- An answer that breaks off part way raises `TransportError`, like any other lost connection. Before, Python's own `IncompleteRead` came through.
- `fsapi_simple.py` handles it too.

## 1.0.0

- The first release.
- A call refused for too many calls is tried once more after a short wait. Before, it could go on for ever.
- A day's calls that are spent raise `RateLimitError` at once. Before, the script slept until the next day.
- A connection that goes quiet part way raises `TransportError`.
- `walk_matches()` asks for 100 rows at a time, the most the API gives.
- New: `results_yesterday()`, `results_latest()`, `fixtures_upcoming()` and `teams()`.
