# FELLAGUE WORLD v2.22 — NETWORK SNAPSHOT RECONCILIATION

## Changes
- Added a monotonically increasing server-owned sequence number to authoritative movement snapshots.
- Added a server monotonic timestamp to each snapshot; metadata travels separately from the legacy `remote_states_changed` signal to preserve existing consumers.
- Added client-side rejection of duplicate, stale, or out-of-order snapshots before they enter remote-player interpolation buffers.
- Reset interpolation buffers and snapshot ordering state when a new match is allocated.
- Made interpolation delay adaptive to measured RTT and jitter, bounded between 75 ms and 200 ms.
- Disabled movement extrapolation for dead-player snapshots; living-player extrapolation remains capped at 45 ms and 14 m/s.
- Kept server authority for movement validation, combat, damage, and match state. Global matchmaking and automatic region/server selection are unchanged.

## Scope
This improves reconciliation and presentation of remote authoritative snapshots. It does not yet implement full client-input prediction with acknowledged input replay or a server correction/rollback protocol for the local player's controller.
