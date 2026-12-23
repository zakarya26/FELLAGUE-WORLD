# FELLAGUE WORLD v2.82 — Vehicle Seat Runtime & Replica Binding

- Added an explicit client-side vehicle replica registration path. It stores presentation state only and cannot register an authoritative server vehicle or submit authoritative transforms.
- Added peer-character registration keyed by network peer ID, allowing the vehicle runtime to bind spawned player character nodes to replicated seat occupancy.
- Added optional `Seats/Seat_0` through `Seats/Seat_3` Node3D anchors, with deterministic fallback offsets for older vehicle scenes.
- Server-accepted entry attaches the registered character; server-accepted exit detaches it to the current scene and places it beside the vehicle.
- Client vehicle snapshots now update registered replica transforms and replicated health/occupancy state, then apply occupant bindings.
- Added static contract tests for replica authority boundaries, four-seat binding, entry/exit lifecycle and snapshot application.

## Integration requirements and limitations

- Player spawning code must call `register_peer_character(peer_id, character)` on each peer. Vehicle spawning code must call `register_server_vehicle()` on the server and `register_replica_vehicle()` on clients.
- Vehicle scenes should provide `Seats/Seat_0` .. `Seats/Seat_3` anchors for production-quality seating. Fallback offsets are functional placeholders, not authored seat positions.
- This stage applies received transforms directly; buffered interpolation, animation synchronization, passenger weapon socket integration and Godot 4.8 runtime/device testing remain outstanding.
- No claim is made that live online multiplayer or in-engine physics was exercised in this environment.
