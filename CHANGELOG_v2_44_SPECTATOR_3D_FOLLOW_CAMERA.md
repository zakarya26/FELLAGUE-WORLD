# FELLAGUE WORLD v2.44 — Spectator 3D Follow Camera

## Added
- A dedicated lightweight 3D spectator replay stage embedded in the existing spectator viewer.
- Server-approved public actor transform snapshots (`public_actors`) rendered as simple proxy actors.
- Follow-next-actor and free-orbit camera modes.
- Mouse and touch drag orbit controls for desktop and mobile layouts.
- Camera smoothing while following the selected public actor.

## Safety and stability
- The client consumes display-only transforms and never treats them as authoritative gameplay state.
- Actor count is capped at 64 per snapshot.
- Invalid IDs, malformed positions, non-finite coordinates, and out-of-bounds coordinates are ignored.
- Actors omitted from a new explicit snapshot are removed, preventing stale positions from remaining visible.
- The existing event timeline remains functional when the gateway supplies no 3D snapshots.
- The gateway must provide only spectator-approved actors and enforce the configured live delay; the client cannot bypass server visibility policy.

## Integration requirement
The replay/feed producer must include optional `public_actors` snapshots in batches to populate the 3D stage. Existing event-only batches remain supported. Godot 4.8 runtime and Android device validation are still required.
