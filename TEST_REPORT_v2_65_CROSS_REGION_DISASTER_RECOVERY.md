# v2.65 Test Report — Cross-Region Disaster Recovery

## Focused coverage
- Valid cross-region restore and newest-generation selection.
- Reject same-region, wrong-match, expired, unsupported-schema, and digest-corrupt replicas.
- Require a granted fencing token before invoking the restore adapter.
- Retryable restore and discovery failures.
- Idempotent successful recovery and stale-generation rejection.

Focused command:
`PYTHONPATH=. python -m unittest tests.backend.test_cross_region_disaster_recovery tests.backend.test_match_checkpoint_replication tests.backend.test_match_state_persistence -v`

Result: **41 tests passed, 0 failed** (13 new cross-region tests plus 28 prior checkpoint/replication tests).

Full backend command:
`PYTHONPATH=. python -m unittest discover -s tests/backend -p 'test_*.py'`

## Validation limits
- Unit tests use injected in-process adapters; no independent cloud regions, real network transport, or production fencing service were available.
- Production readiness requires authenticated remote replica reads, authoritative distributed fencing/lease semantics, monitoring, operational runbooks, and multi-region fault-injection tests.
- Godot 4.8 and Android runtime integration were not exercised by this backend test run.
