# Test Report — v2.32 Assist Attribution Integrity

- Backend unit/contract suite: **314/314 passed** (`python -m unittest discover -s tests/backend -p 'test_*.py'`).
- Static project check: **345 passed, 0 failed** (`python tools/static_check.py`).
- Python compilation: pending final packaging check.
- Godot 4.8 runtime validation: not run in this environment.
- Live dedicated-server / multi-client internet match validation: not run in this environment.

Contract coverage verifies server-only contribution recording, minimum damage and recency thresholds, exclusion of killer/victim, authoritative event/result propagation, and account-service assist persistence/idempotency.
