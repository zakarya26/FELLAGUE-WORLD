# Changelog — v3.07.7 Cross-System Integration Audit

## Scope

Added an end-to-end backend integration test for the automatic global join path:

1. Global identity registration and federation-ticket issuance.
2. Authenticated game-server bootstrap registration and healthy heartbeat.
3. Dynamic region catalog construction from eligible servers.
4. RTT-based automatic region selection by the global play gateway.
5. Regional capacity selection and match reservation through the fleet adapter.
6. Client-safe gateway response filtering.
7. Durable reconnect-session registration and fresh credential issuance.

## Changes

- Added `tests/integration/test_global_join_pipeline.py` with three integration scenarios:
  - successful automatic join and reconnect;
  - stale server heartbeat excluded from matchmaking;
  - revoked global identity rejected before reservation.
- No production gameplay, authentication, fleet, or network service code was modified in this audit pass.
- No legacy production modules were deleted. The integration test uses temporary SQLite databases and in-process adapters; it does not provision external cloud resources.

## Verification

- Full pytest suite through `tools/run_tests_bounded.py --timeout 75`: **805 passed in 30.14s**, process exited normally with code 0.
- New integration tests: **3 passed in 0.32s**.
- `tools/static_check.py`: **426 passed, 0 failed**.
- `tools/audit_project_integrity_v3075.py`: **309 checks, 0 failures**, after removing generated caches.
- Godot 4.8 runtime, Android export/device, deployed-server networking, and multi-device load tests: **not run** in this environment.

## Remaining risks / next validation

- The integration path is verified in-process, not over deployed HTTPS endpoints or real cloud infrastructure.
- Production reservation adapters must enforce atomic idempotency for `request_id` across retries and server failover.
- Gateway admission can succeed while reconnect-session persistence fails; the gateway correctly reports `reconnect_available=false`, but operational monitoring and recovery policy still need deployment-level validation.
- The Godot client-to-gateway-to-match-server handoff still requires engine/runtime and real-client validation.
