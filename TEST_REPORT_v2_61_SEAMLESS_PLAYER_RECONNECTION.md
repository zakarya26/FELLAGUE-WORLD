# v2.61 Test Report

Scope: durable global match-session reconnect token rotation.

New regression coverage:
- successful reconnect rotates the secret and invalidates the old secret;
- failed credential refresh does not consume the existing secret;
- replaying an already-used secret is rejected;
- the returned replacement secret can be used for the next reconnect.

Full backend suite:
`python -m unittest discover -s tests/backend -p 'test_*.py' -v`

Result: **507 tests passed, 0 failed** (executed in the development container).

Limitations: this validates backend logic and local SQLite behavior. It does not claim production-server failover, Godot 4.8 runtime integration, secure Android token storage, or physical-device/network-condition validation.
