# v2.89 — Advanced Vehicle Handling & Driving Feel

## Added
- Added the `VehicleHandlingRuntime` Godot 4.8 autoload for server-side wheeled-vehicle handling.
- Added authored surface profiles for asphalt, snow, ice, and mud using collision-body groups (`surface_asphalt`, `surface_snow`, `surface_ice`, `surface_mud`).
- VehicleWheel3D friction slip is adjusted from the detected surface and each wheel's integrity.
- VehicleBody3D steering and acceleration now receive surface- and wheel-damage-aware handling multipliers during authoritative server physics integration.
- Added a replicated-state diagnostic field for the detected surface type; it does not grant clients authority over physics.

## Authoring contract
- Add one of the documented `surface_*` groups to the ground collision body.
- Use four VehicleWheel3D nodes under each VehicleBody3D for four-wheel damage mapping. Wheel order must match the vehicle's wheel-integrity order (front-left, front-right, rear-left, rear-right).
- Keep the server as the sole authority for vehicle simulation and damage.

## Validation limitations
- Source-level tests can validate wiring and contracts only.
- Godot 4.8 editor import, live physics behavior on asphalt/snow/ice/mud, wheel ordering, multiplayer replication, and Android profiling must still be run in-engine.
