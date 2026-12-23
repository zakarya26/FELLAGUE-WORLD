# FELLAGUE WORLD v2.75 — Advanced Explosions & Environmental Destruction

## Added
- Added a server-authoritative radial blast resolver for registered destructible environment props.
- Added quadratic distance falloff and server-provided line-of-sight/cover attenuation.
- Added bounded blast radius, damage, and target counts with strict finite-number validation.
- Added full target-list validation before mutations, duplicate-target rejection, and per-explosion idempotency.
- Reused v2.74 material resistance, durability, destruction thresholds, and impact revisions.
- Kept player health, vehicle damage, physics impulses, debris rendering, and client replication outside this environment-only service.

## Authority boundary
- Both match-server confirmation and trusted server-physics confirmation are mandatory.
- `distance` and `cover_factor` must be produced by server collision/occlusion queries; client-provided values must never be passed through as trusted data.
- This Python service does not itself perform a Godot raycast or synchronize destroyed meshes.

## Validation
- New tests cover falloff/material response, cover attenuation, radius cutoff, authority gates, idempotency, pre-mutation validation, invalid radii, and duplicate targets.
