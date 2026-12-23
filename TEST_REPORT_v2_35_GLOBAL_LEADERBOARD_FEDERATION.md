# Test Report — v2.35 Global Leaderboard Federation

Date: 2026-12-22

## Automated validation

- Backend unittest discovery: **331 tests passed**.
- New global leaderboard tests: **10 tests passed**.
- Python bytecode compilation (`backend/` and `tests/`): passed.
- JSON syntax validation: **10/10 files passed**.
- HTTP smoke test for internal regional snapshot submission: passed (200).
- HTTP smoke test for public global leaderboard retrieval: passed (200).
- HMAC authentication, stale/future timestamp rejection, replay rejection, duplicate identity handling, region isolation, and public identifier redaction: covered by unit tests.

## Not validated in this environment

- Godot 4.8 runtime integration: not run (Godot executable unavailable).
- Live regional services, production secret provisioning, scheduled regional exports, HTTPS/reverse-proxy configuration, and real multi-region traffic: not run.
- The new global aggregator is a backend service component; regional publishers must be configured and deployed before the public board contains live worldwide data.

Existing ResourceWarnings from unrelated SQLite connection lifecycle tests were observed during full-suite execution; all tests passed.
