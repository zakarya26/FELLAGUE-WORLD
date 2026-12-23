# v1.86 — Durable Fleet State & Recovery Audit

## Added
- Added atomic, fsync-backed fleet supervisor state snapshots with temporary-file replacement.
- Added an append-only JSONL operational event journal with a SHA-256 hash chain and sequence numbers.
- Added journal verification through `verify_event_journal()` and an authenticated `/v1/fleet/events` admin endpoint.
- Persisted fleet counters, match metadata, admission state, and recent event history.
- Added explicit `interrupted` status when the fleet supervisor restarts and cannot prove ownership/liveness of a previously managed process.
- Exposed persistence configuration and journal sequence/head in the fleet dashboard and API.
- Added restart/corrupt-state regression tests.

## Safety behavior
- Old OS processes are never falsely marked alive after supervisor restart.
- Player reservations are intentionally not restored after supervisor restart; this prevents clients from being sent to a stale or unverified process.
- `interrupted` match ports remain reserved in metadata because the old process may still be alive after the supervisor itself crashes. Operators must inspect/terminate orphaned processes before reusing those ports.

## Important limitation
This release durably records fleet control-plane metadata and audit events. It does **not** persist the live Godot world, player transforms, combat state, loot, inventory, or match simulation. A dedicated-server process crash still cannot resume the same live battle. True match-state recovery requires a versioned server-side snapshot format, durable gameplay event journal, and safe restore/reconciliation inside the dedicated server; that work is not claimed as complete here.
