# FELLAGUE WORLD v2.18 — GODOT 4.8 MULTIPLAYER CLIENT INTEGRATION

- Added `GameplayReplication` Godot autoload as the client presentation bridge for the existing authoritative ENet state stream.
- Added bounded per-peer snapshot buffers and 100 ms interpolation delay for remote player poses.
- Added shortest-path yaw interpolation and a capped 50 ms extrapolation window.
- Added bounded peer/snapshot memory limits and a local-pose submission helper that delegates to `NetSession.submit_local_state`.
- Kept movement acceptance, combat, health, damage, inventory, and match results under server authority.
- Added static integration-contract tests for the Godot autoload and authoritative network-session bridge.

## Validation limits

Python backend tests and static GDScript integration-contract checks do not parse or execute GDScript. Godot 4.8 runtime validation and multi-device ENet gameplay testing were not available in this environment. This release provides integration source code, not a claim of verified live multiplayer deployment.
