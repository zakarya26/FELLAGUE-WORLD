# v3.06 — Vehicle Collision & Rollover Replication

## Changes
- Added server-only contact-gated impact detection for `VehicleBody3D` and `CharacterBody3D` vehicles.
- Added impact velocity-delta thresholding and per-vehicle cooldown to avoid duplicate collision events from persistent contacts.
- Added monotonically increasing collision event IDs, bounded impact strength, and normalized world-space impact normals to authoritative snapshots.
- Added sequenced rollover-state transitions; clients receive state changes rather than attempting to simulate or infer authoritative rollovers.
- Added client presentation signals for newly observed collision and rollover events. These signals do not apply damage or grant simulation authority.
- Added strict snapshot validation for collision and rollover metadata.
- Preserved server-authoritative vehicle damage and physics ownership.

## Validation
- Focused v3.06 collision/rollover contract tests plus v3.05, v3.04, and v3.02 vehicle network contract tests: **17 passed**.
- Full backend collection was attempted but stopped during collection because the environment could not import the project `backend` package from a legacy test path.
- Godot 4 runtime/parser validation was not available in this environment. A live multiplayer collision test remains required.
