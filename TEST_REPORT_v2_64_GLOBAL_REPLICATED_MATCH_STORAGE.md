# v2.64 Test Report — Global Replicated Match Storage

## New focused coverage
- Durable enqueue and per-replica health accounting.
- Missing checkpoint and corrupted local payload rejection.
- Valid digest acknowledgement required before marking a replica successful.
- Transport failures and invalid acknowledgements remain retryable.
- Duplicate enqueue is idempotent.
- Successfully replicated outbox entries are not dispatched again.

Focused command:
`PYTHONPATH=. python -m unittest tests.backend.test_match_checkpoint_replication tests.backend.test_match_state_persistence -v`

Result: **28 tests passed, 0 failed** (8 new replication tests plus 20 existing checkpoint tests).

Full backend command:
`PYTHONPATH=. python -m unittest discover -s tests/backend -p 'test_*.py'`

Result: **528 tests passed, 0 failed**.

## Validation limits
- Backend unit tests only. No production remote replica endpoint or multi-host network was available.
- The transport adapter must provide authentication, TLS, durable idempotent writes, and correct acknowledgement semantics.
- A successful local queue operation is not proof that a remote copy exists; check per-replica health and deployment telemetry.
