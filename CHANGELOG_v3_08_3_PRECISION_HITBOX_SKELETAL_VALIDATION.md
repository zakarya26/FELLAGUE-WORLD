# FELLAGUE WORLD v3.08.3 — Precision Hitbox Calibration & Skeletal Validation

## Implemented
- Replaced broad server hit spheres with anatomical capsule segments calibrated from the shipped `body.glb` bind pose.
- Added head, torso, pelvis, upper/lower arm, upper/lower leg volumes; each volume is reconstructed by the server from historical root position, yaw, and stance scale.
- Used segment-to-segment closest-point evaluation for swept projectile tests, preserving per-zone damage multipliers and server authority.
- Added a SHA-256-pinned calibration manifest for the 183-joint character skin, including measured joint origins and explicit calibration limitations.
- Added a GLB audit tool that fails if the rig hash, skin joint count, or required calibration bones change.
- Added runtime skeleton validation for required anatomical bones and approved bind-pose height ranges.
- Cached bone indices and made visual bone lookups safe when a rig bone is absent; actor attachment and fit queries now use the safe accessor.

## Calibration boundary
The server uses rig-calibrated bind-pose capsules, not live per-bone skeletal animation on the dedicated server. Historical stance height scaling remains an approximation. Full animation-pose rewind, per-bone historical hitboxes, and visual calibration across standing/crouching/prone/jump animations require Godot runtime and multi-client validation before being claimed complete.

## Validation
- Focused combat/weapon/animation/hitbox contract tests: 30 passed.
- Skeletal GLB calibration audit: passed (GLB v2, 183 joints, SHA-256 matched, 13 calibration bones present).
- GDScript static check: 426 passed, 0 failed.
- Full backend suite: bounded invocation exceeded the available execution window; no full-suite pass is claimed.
- Godot 4.8 parser/runtime: not run; executable unavailable in this environment.
- Live multi-client hit registration and mobile latency calibration: not run.
