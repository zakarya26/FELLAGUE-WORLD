# Test report — v2.50

- Focused backend tests: **24 passed, 0 failed** across broadcast publishing and caster control-room services.
- Verified disabled commentary is rejected at the signed publishing boundary.
- Verified disabled highlights are rejected while scoreboard publication remains available.
- Existing signature, sequencing, timestamp, public-data, delay, and audit/control-room tests remain passing.
- Full backend/static checker and Godot 4.8 runtime/editor validation were not run in this focused iteration.
