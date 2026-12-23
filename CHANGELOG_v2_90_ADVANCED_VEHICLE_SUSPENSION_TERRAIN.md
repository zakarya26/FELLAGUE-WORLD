# v2.90 — Advanced Vehicle Suspension & Terrain Interaction

## Added
- Added per-wheel terrain response for asphalt, snow, ice, and mud.
- Each contacting `VehicleWheel3D` now receives a surface-specific friction, suspension stiffness, compression damping, relaxation damping, suspension travel, and maximum suspension force.
- Wheel integrity scales friction, suspension stiffness/damping, and safe suspension load capacity; a damaged wheel therefore changes both grip and ride response.
- Kept dominant-surface reporting deterministic for server diagnostics and existing replicated state.
- Preserved the server-authoritative `VehicleBody3D` physics path; clients do not gain simulation authority.

## Authoring contract
- Tag ground collision bodies with exactly one of `surface_asphalt`, `surface_snow`, `surface_ice`, or `surface_mud`.
- Use four `VehicleWheel3D` nodes and keep their order aligned with wheel integrity: front-left, front-right, rear-left, rear-right.
- Tune the profile constants against the actual vehicle mass, wheel radius, and suspension geometry in Godot 4.8 before release.

## Validation limitations
- Automated checks validate source contracts and integration only.
- Godot 4.8 editor import, physical ride tests over authored terrain, vehicle rollover/landing behavior, multiplayer server-client behavior, and Android frame-time profiling remain to be run in-engine.
