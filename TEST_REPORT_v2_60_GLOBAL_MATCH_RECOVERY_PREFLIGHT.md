# Test Report — v2.60

Focused command: `python -m unittest tests.backend.test_live_match_recovery_preflight`

Coverage: valid same-region recovery; cross-region rejection; unhealthy target rejection;
insufficient capacity; stale checkpoint; checkpoint source mismatch; incomplete checkpoint;
and source/target identity separation.

These are deterministic unit tests, not production fleet or Godot/Android integration tests.

Full backend regression: `python -m unittest discover -s tests/backend` — 504 tests passed.
The run emitted non-fatal SQLite ResourceWarnings in existing tests; no test failures occurred.
