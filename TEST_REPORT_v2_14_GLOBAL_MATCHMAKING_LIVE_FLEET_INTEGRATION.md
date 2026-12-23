# Test Report — v2.14

Command: `python -m unittest discover -s tests/backend -v`

Result: **209 tests passed, 0 failures, 0 errors**.

Additional checks:
- `python -m py_compile backend/fleet/global_matchmaking_fleet.py` — passed.
- `python -m json.tool backend/fleet/fleet_config.example.json` — passed.
- ZIP integrity check — run during packaging.

The test suite emits a pre-existing SQLite `ResourceWarning` in legacy match-state persistence coverage; the affected test passes. No Godot runtime or real cloud fleet test was performed. Reservation behavior is validated with deterministic local adapters, not a production regional allocator.
