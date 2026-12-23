# Test Report — v2.33 Combat Statistics Integrity

- Backend unit/contract suite: **317/317 passed** (`python -m unittest discover -s tests/backend -p 'test_*.py'`).
- Static project check: **345 passed, 0 failed** (`python tools/static_check.py`).
- Python compilation: passed (`python -m compileall -q backend tests`).
- ZIP integrity: passed after packaging.
- Godot 4.8 runtime validation: not run in this environment.
- Live dedicated-server / multi-client internet match validation: not run in this environment.

Coverage includes authoritative shot/hit/damage counting contracts, reconnect counter transfer, account metric persistence, invalid hit/shot rejection, and idempotent match-result storage.
