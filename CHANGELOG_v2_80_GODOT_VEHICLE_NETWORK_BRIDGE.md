# FELLAGUE WORLD v2.80 — Godot Vehicle Network Bridge

- Added `FellagueVehicleNetworkReplication` as a Godot autoload, providing an ENet RPC bridge for server-registered vehicle nodes.
- Server validates exclusive seat occupancy, driver seat authority, input bounds, and monotonic per-driver input sequences.
- Server integrates bounded throttle/brake/steering inputs and broadcasts versioned transform, speed, and occupant snapshots at 20 Hz.
- Clients receive presentation snapshots only; client-supplied transforms are never accepted.
- Disconnected peers are released from vehicle occupancy through the network-session disconnect lifecycle.
- Added static contract tests for autoload registration, RPC authority boundaries, replay rejection, and disconnect cleanup.

## Scope
This is the first Godot transport/runtime bridge, not a claim of complete production vehicle physics. Vehicle scenes must call `register_server_vehicle()` on the authoritative server and bind `vehicle_snapshot_received` to their visual interpolation layer. Damage profiles, collision resolution, seat animations, and live multi-device soak testing remain follow-up integration work. Godot 4.8 runtime validation requires the engine executable and was not run in this environment.
- Added a 250 ms driver-input watchdog that returns throttle, brake, and steering to neutral when the input stream stops.
