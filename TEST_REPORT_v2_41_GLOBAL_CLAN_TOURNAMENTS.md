# v2.41 Validation Report

- Full backend Python unittest discovery: **386 passed, 0 failed**.
- Focused clan tournament + clan wars + clan core suites: **34 passed, 0 failed**.
- `compileall` for the new tournament service: passed.
- SQLite integration checks cover registration permissions, duplicate registration, minimum entrant count, bracket generation, byes, signed result handling, tie rejection, champion completion and external match replay protection.

Warnings: the full suite emitted `ResourceWarning` messages for unclosed SQLite connections in existing test code; the suite still completed successfully.

Not run: Godot 4.8 editor/runtime, Android device validation, production HTTP routing, real dedicated-server tournament matches, cloud-region deployment, or spectator/broadcast tests. These must not be inferred from the Python unit-test results.
