# FELLAGUE WORLD — Risk Audit Remediation v3.07.3

**Baseline:** `v3.07.2_RISK_AUDIT_AND_STATIC_FIX`  
**Build:** `v3.07.3_CLOUD_IDEMPOTENCY_SPEC_BINDING`  
**Date:** 2026-12-23

## Scope

This patch closes the code-level portion of finding **R2 — cloud provisioning idempotency must bind a request key to the complete validated specification**.

## Change

File: `backend/fleet/cloud_provider.py`

- Canonicalize the complete validated provisioning specification using sorted, compact JSON.
- Persist its SHA-256 digest with each provisioning request.
- A repeated request ID with the same complete specification returns the existing result without creating another provider instance.
- Reusing a request ID with any changed field (`region`, `server_class`, `image_id`, `cpu`, `memory_mb`, or `max_human_players`) returns HTTP 409 `idempotency_key_conflict`.
- Existing SQLite databases are migrated additively with a nullable `spec_hash` column.
- Legacy rows without a stored specification digest fail closed with HTTP 409 `idempotency_key_spec_unverifiable`; the service does not guess that a replay is safe and does not provision a duplicate instance.

## Regression coverage

File: `tests/backend/test_cloud_provider.py`

Added coverage for:
- Same request ID with changed server class, image, CPU, memory, or player capacity.
- Legacy database rows that cannot prove which complete specification was originally provisioned.
- No second provider create call on conflicts.

Focused result: **12 passed**.

Repository static check: **426 passed, 0 failed**.

## Full-suite status

The verbose full-suite run reached **100%** and every displayed test item reported `PASSED`, but the pytest process did not terminate within the execution timeout, so a clean full-suite process exit is **not certified**. Test collection reports 802 items. This shutdown/timeout behavior remains an operational test-runner issue to isolate; it is not represented as a successful clean full-suite run.

## Remaining open findings

- **R1:** Client-submitted movement still needs authoritative server simulation and adversarial collision/movement validation.
- **R3:** Authentication throttling remains process-local and requires shared distributed limiting plus trusted-proxy policy.
- **R4:** Godot 4.8 runtime, dedicated server, two-client, latency/loss, and soak validation remain outstanding.
- **R5:** Fleet administration still requires production identity, private-network, TLS, rotation, and audit controls.
- **R6:** HTTP services still need bounded concurrency, timeouts, graceful shutdown, and slow-client/load validation.
- **R7:** Vehicle prediction remains subject to native Godot physics and multiplayer runtime verification.

## Release assessment

This is a targeted remediation, not production certification. Do not mark the game or backend production-ready until the open P1 findings are addressed and the Godot/network runtime test matrix has evidence.
