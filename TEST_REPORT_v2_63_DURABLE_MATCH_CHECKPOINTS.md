# v2.63 Test Report — Durable Match State Checkpoints

New regression coverage includes:
- monotonic generation numbering and checkpoint health reporting;
- idempotent write retries;
- fallback to the previous retained checkpoint when the newest stored payload fails integrity validation;
- bounded checkpoint history;
- invalid idempotency-key rejection;
- additive migration of the v2.62 SQLite schema.

Focused suite: `PYTHONPATH=. python -m unittest tests.backend.test_match_state_persistence -v`
Result: **20 tests passed, 0 failed**.

Full backend suite: `PYTHONPATH=. python -m unittest discover -s tests/backend -p 'test_*.py'`
Result: **520 tests passed, 0 failed**.

Runtime limitations: backend tests only. No Godot 4.8 executable or production multi-host storage environment was exercised. Local SQLite durability is not equivalent to replicated disaster recovery.
