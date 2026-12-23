# Vehicle Repair & Maintenance — v2.94

## Repair rules

| Rule | Field repair | Service station |
|---|---:|---:|
| Maximum health restored per action | 25 | 100 |
| Requires repair kit | Yes | No |
| Maximum vehicle speed | 0.75 m/s | 0.75 m/s |
| Player proximity | 3.25 m | 8 m |
| Cooldown | 1.2 s | 1.2 s |
| Destroyed vehicle recovery | Not allowed | Allowed |

A server-confirmed combat event locks repair for 12 seconds. The lock is stored server-side and cannot be set by a client. Field repair-kit counts are also stored server-side and must be synchronized from the authoritative inventory system.

## Component identifiers

- Mechanical: `body`, `engine`, `fuel_tank`
- Wheels: `wheel_fl`, `wheel_fr`, `wheel_rl`, `wheel_rr`
- Structural: `hood`, `door_fl`, `door_fr`, `door_rl`, `door_rr`, `trunk`, `windshield`, `window_fl`, `window_fr`, `window_rl`, `window_rr`, `headlight_fl`, `headlight_fr`, `taillight_fl`, `taillight_fr`

## Required scene wiring

1. Register the same vehicle ID on server and clients. Supply the vehicle root to `VehicleRepairRuntime`.
2. Register player actor nodes only on the server. Keep player IDs bound to authenticated match identities.
3. Register workshop/service station nodes on the server after validating their scene placement.
4. Feed the server-owned repair-kit count from the inventory service; never pass inventory truth from a client RPC.
5. Call `mark_vehicle_in_combat` from the authoritative damage pipeline.
6. Connect repair signals to HUD feedback and inventory persistence.

The runtime currently maintains its own mechanical component health dictionary. Integrate it with the authoritative vehicle-damage service before enabling production repairs; do not treat this bridge as proof that all existing damage producers already update the same state.
