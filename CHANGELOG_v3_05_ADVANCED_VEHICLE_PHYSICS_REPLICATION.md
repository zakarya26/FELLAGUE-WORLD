# v3.05 — Advanced Vehicle Physics Replication

## Changes
- Authoritative vehicle snapshots now carry bounded linear and angular velocity vectors in addition to transform and scalar speed.
- Snapshots expose a server-derived flipped/orientation state for consistent client presentation and recovery logic.
- Client replicas retain the latest confirmed physics vectors and emit `vehicle_physics_state_received` for presentation, diagnostics, and downstream effects.
- Snapshot validation rejects missing, non-finite, or implausibly large replicated velocity vectors and malformed flip-state values.
- Physics extraction is type-aware: `VehicleBody3D` uses its native linear/angular velocity; `CharacterBody3D` contributes its authoritative velocity; compatibility `Node3D` vehicles report zero velocity vectors.
- The server remains the sole authority for vehicle physics. Client replicas receive confirmed state only; this change does not let clients author collision outcomes or physics state.

## Validation
- Contract tests cover snapshot payloads, replica state delivery, finite/bounded vector validation, and server-authoritative extraction.
- Godot runtime validation is still required in the project's pinned Godot version before release.
