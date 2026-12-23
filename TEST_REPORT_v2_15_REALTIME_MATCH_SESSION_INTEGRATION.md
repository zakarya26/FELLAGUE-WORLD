# Test Report — FELLAGUE WORLD v2.15

- Command: `python -m unittest discover -s tests/backend -v`
- Result: **211 tests passed, 0 failures, 0 errors**.
- New coverage: successful global gateway admission creates a durable reconnect session; reconnect uses freshly minted regional credentials; session-store failure is reported honestly without claiming reconnect availability.
- Python syntax: `python -m compileall -q backend tests/backend` passed.
- Configuration JSON: `python -m json.tool backend/fleet/fleet_config.example.json` passed.
- Archive integrity: `unzip -t` passed after packaging.

Existing legacy fleet-manager tests emit SQLite `ResourceWarning` messages about unclosed connections; they did not fail the test suite. Godot runtime and live cloud deployment were not run in this environment.
