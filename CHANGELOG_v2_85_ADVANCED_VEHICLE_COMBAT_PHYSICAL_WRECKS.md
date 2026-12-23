# v2.85 — Advanced Vehicle Combat & Physical Wrecks

## Added
- Server-only, idempotent vehicle wreck finalization in the Godot vehicle replication authority.
- Reliable wreck event replication carrying the server-confirmed transform.
- Static wreck obstacles built from the source vehicle's mesh geometry and collision shapes; the intact vehicle visual is hidden after conversion.
- Per-wheel integrity (four independently damageable wheel slots), replicated in vehicle snapshots.
- Reduced throttle and steering authority as wheels become destroyed.
- New wheel-damage and wreck-created signals for effects/audio integration.
- Wreck state is included in the vehicle snapshot so clients can observe destruction state.

## Integration boundaries
- The combat system must call `apply_server_vehicle_damage(..., "wheel", wheel_index)` only after server-side hit validation.
- The authoritative destruction flow must call `finalize_vehicle_destruction(vehicle_id)` after server-side destruction criteria are met.
- The current wreck is a static collision obstacle, not a deformable rigid-body simulation. Particle effects, audio assets, and platform-specific physics tuning remain separate integration work.
- Mesh collision is generated from visible MeshInstance3D children; vehicles without mesh children cannot be converted by this helper and return failure without claiming a wreck was created.
