# v2.92 — Advanced Vehicle Crash Physics

## Added
- Added a server-authoritative crash runtime for registered `VehicleBody3D` instances.
- Enabled bounded rigid-body contact monitoring and sampled velocity changes only while contacts are active.
- Added impact thresholds, a per-vehicle cooldown, and a hard cap on damage per impact to reduce collision spam and unstable damage spikes.
- Added component health for chassis, engine, suspension, and four wheel positions. Chassis impacts can transfer a limited amount of damage to the engine; suspension impacts can transfer limited damage to the nearest wheel.
- Added a server-side disabled state when chassis or engine health reaches zero, plus signals for downstream wreck, audio, camera, and damage presentation.
- Added sequenced, validated crash-presentation RPC events. Clients receive presentation events only; they do not calculate or apply authoritative damage.
- Bounded registration to 128 active vehicles and exposed component-health queries.

## Integration
- Register each server-spawned vehicle with `VehicleCrashPhysics.register_vehicle(vehicle_id, vehicle)` and unregister it when despawned.
- Connect `vehicle_crash_impact`, `vehicle_component_damaged`, and `vehicle_disabled_by_crash` to the existing vehicle damage, wreck, audio, and UI presentation systems.
- The runtime is registered as the `VehicleCrashPhysics` autoload.

## Validation limitations
- Automated Python backend contract suite: 734 passed.
- Godot 4.8 executable was not available in this environment; GDScript parse/import and in-engine physics behavior were not run.
- Collision response tuning, actual mesh deformation, vehicle-vs-vehicle stress tests, network latency behavior, and Android profiling remain to be validated in-engine.
