# v2.78 — Authoritative Vehicle Runtime Contract

- Added `VehicleRuntimeController` to consume v2.77 revisioned operational profiles.
- Added bounded server-side throttle, brake, steering, acceleration, and maximum-speed calculations.
- Damaged engine, wheel traction, and steering factors now directly constrain the runtime movement contract.
- Destroyed vehicles are immobilized and cannot accept propulsion or steering movement.
- Rejects stale profile revisions, malformed inputs, out-of-range delta/input values, and replayed input sequences.
- Runtime snapshots expose vehicle ID, applied damage-profile revision, last accepted input sequence, speed, steering, and immobilization state.

## Integration boundary

This is deterministic backend movement policy. It is not a Godot `VehicleBody3D`/rigid-body implementation and does not claim in-game physics, collision replication, Android performance, or production multiplayer deployment. The authoritative match server must own this controller and replicate accepted runtime snapshots; Godot 4.8 should render/interpolate those server states.
