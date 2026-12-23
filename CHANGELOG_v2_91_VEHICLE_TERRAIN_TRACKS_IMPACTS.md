# v2.91 — Vehicle Terrain Tracks & Impact Runtime

## Added
- Added server-authoritative sampling of each contacting wheel on snow and mud.
- Added bounded, low-cost 3D tire-track presentation segments, with oldest-mark eviction and monotonic event-sequence validation.
- Added bounded per-cell rut metadata for snow and mud. Rut depth is capped and queryable for future terrain-mesh integration; it does not currently deform collision or the terrain mesh.
- Added landing-impact and rollover state signals for downstream audio, camera, damage, and UI systems.
- Added a server-only vehicle recovery request for overturned vehicles moving below the configured safety threshold, with a cooldown.
- Kept tire marks cosmetic and did not let clients alter vehicle physics, terrain collision, or combat outcomes.

## Integration
- Register each server `VehicleBody3D` with `VehicleTerrainEffects.register_vehicle(vehicle_id, vehicle)` after authoritative vehicle spawn.
- Call `unregister_vehicle(vehicle_id)` when the vehicle is removed.
- Connect `vehicle_landing_impact`, `vehicle_rollover_changed`, `tire_track_presented`, and `vehicle_recovery_completed` to presentation/gameplay systems as appropriate.
- Ground collision bodies must retain the existing `surface_snow` and `surface_mud` groups for tire-track rendering.

## Validation limitations
- Automated tests validate source contracts and bounds only.
- Actual terrain-mesh deformation, wheel sinking into geometry, obstacle-specific collision tuning, rollover tuning, Godot 4.8 runtime, multiplayer visual replication, and Android profiling remain to be validated in-engine.
