# FELLAGUE WORLD v2.79 — Vehicle Multiplayer Replication

## Added
- Transport-neutral server-authoritative vehicle replication service.
- Exclusive driver/passenger seat occupancy and one-vehicle-per-player enforcement.
- Driver-only input authority; passenger and non-occupant control attempts are rejected.
- Monotonic server tick and per-vehicle snapshot IDs with occupants and authoritative runtime state.
- Replay rejection is propagated without advancing the published snapshot.

## Integration boundary
This is a backend replication contract, not a live socket transport or Godot 4.8 scene/physics integration. The game networking layer must serialize these snapshots and clients should interpolate between server snapshots; clients must never authoritatively set vehicle position or damage.
