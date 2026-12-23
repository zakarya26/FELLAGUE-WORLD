# Test report — v2.49

- Backend unit tests: **451 passed, 0 failed**.
- Static checker: **365 passed, 0 failed**.
- Python bytecode compilation (`compileall`): passed.
- SQLite control-room tests cover safe defaults, primary assignment, role denial, strict boolean validation, persistence/audit, and malformed IDs.

Godot 4.8 runtime/editor validation, production HTTP gateway integration, TLS, identity-provider wiring, and multi-region deployment were not executed in this environment and remain deployment/integration work. The suite emitted some existing `ResourceWarning` messages for database connections in other project modules; all tests still passed.
