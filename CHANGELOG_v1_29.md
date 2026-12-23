# FELLAGUE WORLD v1.29 — Validation Integrity & Cumulative Baseline

## Engineering update
- Repaired the cumulative preservation audit so it verifies against the latest approved evolution manifest instead of a stale v1.23 hash set.
- Added a versioned v1.29 approval manifest that pins the currently approved cumulative source changes, including the v1.28 polar colour pass.
- Updated the README's test-report reference to the current release.
- No gameplay, world geometry, regional layouts, assets, terrain, weather, collisions, controls, or performance settings were changed in this maintenance release.

## Validation
- Static project validation: 222 passed, 0 failed.
- Cumulative preservation audit: 47 passed, 0 failed; all 65 original inventory entries retained.
- Python tooling syntax compilation: passed.
- GLB load and finite-bounds audit: 41/41 assets passed.
- Godot 4.8 import/runtime, shader compilation, Android GPU performance, and real-device gameplay were not run in this environment.
