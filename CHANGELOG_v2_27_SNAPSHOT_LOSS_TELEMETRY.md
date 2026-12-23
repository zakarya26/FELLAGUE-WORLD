# FELLAGUE WORLD v2.27 — Snapshot Loss Telemetry

## Changes
- Added client-side detection of gaps in monotonically sequenced authoritative gameplay snapshots.
- Counted missing snapshot sequence numbers separately from stale/out-of-order snapshots.
- Exposed read-only replication diagnostics for received, missing, stale, and last-gap counts, plus current buffered peer count and latest sequence/time.
- Reset telemetry with the replication buffer when a match is allocated or cleared.
- Kept remote pose interpolation and server authority unchanged; missing snapshots are not fabricated or treated as authoritative state.

## Validation scope
Contract tests verify gap accounting, separate stale accounting, diagnostics exposure, and match-reset behavior. Runtime packet-loss behavior still requires multiplayer testing with Godot 4.8 and a network impairment setup.
