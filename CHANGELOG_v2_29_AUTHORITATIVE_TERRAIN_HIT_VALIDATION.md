# FELLAGUE WORLD v2.29 — Authoritative Terrain Hit Validation

## Changes
- Added a server-side terrain line-of-sight check to authoritative player shot evaluation.
- The check evaluates the rewound shooter origin and rewound target center used by lag-compensated hit detection.
- Targets screened by terrain are excluded before hit-distance selection, preventing shots from registering through intervening terrain.
- Kept weapon cadence, ammunition, target selection, damage, and combat event publication under server authority.
- Added a contract test to ensure terrain obstruction is checked before a target can be accepted as a hit.

## Validation scope
- Backend unit/contract suite: 300 passed, 0 failures, 0 errors.
- Python backend compilation and JSON configuration validation: see v2.29 test report.
- Godot 4.8 runtime, collision-world obstruction (buildings/structures), and real network matches remain unverified in this environment.

## Known limitation
This change blocks terrain-obstructed shots using the project's terrain-height model. It does not yet perform physics raycasts against building meshes or other scene collision objects; that requires runtime integration and validation in Godot 4.8.
