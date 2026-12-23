# FELLAGUE WORLD v2.81 — Advanced Vehicle Physics & Combat Integration

- Added server-side physics integration for `VehicleBody3D`, driving engine force, brake and steering on the authoritative simulation.
- Added collision-aware `CharacterBody3D` support through `move_and_slide()` for simplified vehicle rigs.
- Preserved the generic `Node3D` movement path as an explicitly non-physical compatibility fallback.
- Moved vehicle integration to `_physics_process()` and bounded simulation delta to 100 ms.
- Fixed the v2.80 input watchdog timestamp: accepted driver input now refreshes `last_input_ms`, so the 250 ms neutral-input timeout measures actual input age.
- Added server-only bounded vehicle damage API for validated combat hit results, health replication, hit-zone reporting, and immobilization when health is depleted or engine damage crosses the critical threshold.
- Disabled vehicles reject new occupants and driver inputs; immobilized vehicles apply braking and neutral steering.
- Vehicle snapshots now include health, immobilization and last hit zone.

## Integration requirements and limitations

- Production wheeled vehicle scenes should use `VehicleBody3D` with correctly configured `VehicleWheel3D` nodes, collision shapes, mass and suspension. Existing generic `Node3D` registrations remain compatible but have no collision response.
- The combat hit-validation system must call `apply_server_vehicle_damage()` only after it has independently validated the hit on the server. This API does not perform hit detection itself.
- Client-side snapshot interpolation, wheel/seat animation, physical debris, fuel fire visuals and multi-device online soak tests remain integration work.
- Godot 4.8 runtime/editor validation was not run because a Godot executable is unavailable in this environment. Automated Python contract tests do not replace engine validation.
