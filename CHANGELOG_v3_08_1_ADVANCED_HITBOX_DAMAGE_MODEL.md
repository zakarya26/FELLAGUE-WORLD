# FELLAGUE WORLD v3.08.1 — Advanced Hitbox & Damage Model

## Scope
This patch advances the server-authoritative player hit registration from a single broad target sphere to bounded anatomical hit volumes.

## Implemented
- Added server-owned hit volumes for head, torso, pelvis, left/right arms, and left/right legs.
- Evaluates each authoritative projectile segment against the target's historical root position and yaw.
- Applies bounded projectile tolerance and selects the intersected volume using normalized distance.
- Records stance in server-owned movement history and applies posture-dependent vertical hitbox scaling for standing, crouching, and prone states.
- Aggregates shotgun pellet counts by hit zone per victim.
- Applies server-side damage multipliers: head 2.00x, torso 1.00x, pelvis 0.85x, arms 0.75x, legs 0.70x.
- Keeps health capping, damage contribution accounting, elimination, terrain blocking, team checks, and lag-compensation authority on the server.
- Replicates per-zone pellet summaries and hit-zone damage metadata to clients for consistent feedback/UI.
- Client RPC still accepts no hit-zone, body-part, or damage claims.

## Validation
- Focused combat/hitbox contract tests: 42 passed.
- GDScript static checks: 426 passed, 0 failed.
- Project integrity audit: 310 checks, 0 failures after generated test caches were removed.
- Godot 4.8 parser/runtime and live multi-client hitbox calibration were not run in this environment.

## Calibration note
The initial hit-volume dimensions and multipliers are conservative gameplay defaults. Final tuning must be verified against the actual character skeleton/animation rig in Godot 4.8 and on representative Android devices before release.
