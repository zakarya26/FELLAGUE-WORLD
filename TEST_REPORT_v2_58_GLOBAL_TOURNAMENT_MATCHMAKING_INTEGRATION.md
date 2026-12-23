# Test Report — v2.58

Full backend suite: `python -m unittest discover -s tests/backend -p 'test_*.py'`.

Result: **492 tests passed, 0 failures**.

New focused coverage: active bracket pairing dispatch, dynamic healthy-region routing, stable idempotency key, duplicate dispatch suppression, retryable capacity failures, dispatch status read model, invalid/missing tournament handling, and filtering of server secrets/internal host fields. Existing global fleet admission and signed tournament-result tests also passed.

Scope note: tests exercise Python control-plane contracts with deterministic test adapters. They do not establish production cloud provisioning, real Internet reachability, player RTT optimization for tournament dispatch, or Godot/Android UI integration.
