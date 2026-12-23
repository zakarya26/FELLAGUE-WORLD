# FELLAGUE WORLD v2.84 — Vehicle Destruction & Passenger Survival

- Added a server-authoritative vehicle wreck event with vehicle revision and event-ID replay protection.
- Added per-occupant evacuation outcomes. A passenger is marked evacuated only when the server supplies a validated safe exit position; otherwise evacuation remains pending rather than placing the player inside wreck geometry.
- Added blast target resolution using server-confirmed positions and line-of-sight results, with linear distance falloff and bounded radius/damage inputs.
- Added duplicate-target, duplicate-occupant, malformed vector, non-finite value and event-ID collision validation.
- Exported the new service from `backend.combat`.

## Integration requirements and limitations

- The Godot server adapter must consume the destruction event, find clear/navmesh-valid exit positions, detach occupants, and replicate the wreck/ejection state.
- The adapter must provide authoritative target positions and server raycast line-of-sight results. This module does not perform raycasts, player-health mutation, ragdoll physics, visual explosions, or network transport.
- Godot 4.8 runtime and multi-device online tests were not available in this environment. Python tests cover the transport-neutral service contract only.
