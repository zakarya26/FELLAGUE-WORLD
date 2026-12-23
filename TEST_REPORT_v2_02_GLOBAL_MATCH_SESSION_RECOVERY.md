# Test report — v2.02 Global Match Session Recovery

Executed on 2026-12-22:

- Command: `python -m unittest discover -s tests/backend -v`
- Result: **108 tests passed, 0 failures, 0 errors**.
- New session-recovery tests: 12 passed.
- `python -m py_compile backend/fleet/global_match_sessions.py`: passed.
- SQLite persistence, reconnect lease expiry/renewal, restart survival, token hashing, join-token non-persistence, release, supersession, and fail-closed credential refresh behavior covered.

Scope limitation: these are backend unit/integration tests in the local Python environment. They do not verify a deployed regional adapter, live Internet connectivity, Godot 4.8 runtime behavior, or restoration of dedicated-server world/combat state.
