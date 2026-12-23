# FELLAGUE WORLD v2.28 — Snapshot Loss Recovery

## Changes
- Added a bounded, temporary increase to the client interpolation buffer after observed authoritative snapshot sequence gaps.
- Added recovery hysteresis: four consecutive clean snapshots clear the active loss-event pressure instead of immediately oscillating the interpolation delay.
- Exposed active consecutive loss events, clean snapshots since loss, and completed recovery-event counters through read-only replication diagnostics.
- Reset all recovery counters with the replication buffer when match state is cleared.
- Kept the server authoritative: no missing snapshots are fabricated, and no client-side state is promoted to authoritative gameplay state.

## Validation scope
- Contract tests verify bounded loss-aware interpolation, clean-snapshot recovery hysteresis, diagnostics, and match reset behavior.
- Runtime packet-loss and latency simulation still requires Godot 4.8 and a network impairment environment.
