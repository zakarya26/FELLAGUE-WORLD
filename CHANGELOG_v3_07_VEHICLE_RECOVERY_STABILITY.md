# v3.07 — Vehicle Recovery & Multiplayer Stability

## Changes
- Added an explicit vehicle recovery request for the current driver; clients cannot directly alter authoritative transforms.
- Added a reliable server RPC and server-side checks for vehicle ownership, driver seat, vehicle availability, rollover state, and low speed.
- Added a per-vehicle 10-second recovery cooldown to limit repeated recovery requests.
- Recovery preserves the vehicle's yaw, restores an upright orientation, applies a small vertical clearance, and clears linear/angular velocity on supported physics bodies.
- Recovery is rejected for destroyed or immobilized vehicles and while the vehicle is moving above the configured threshold.
- Added a monotonically increasing recovery sequence to authoritative snapshots so every client can observe the confirmed recovery exactly once.
- Recovery also advances the rollover sequence and resets server-side driver controls to avoid carrying stale throttle/steering into the recovered state.

## Validation
- Focused recovery, collision/rollover, physics replication, prediction/reconciliation, and interpolation contract tests: **22 passed**.
- Full vehicle test collection was attempted; collection stopped on five legacy tests that import `backend` from an unavailable package path. No test execution result is claimed for those tests.
- Godot 4.8 runtime/parser validation and live multiplayer physics validation were not available in this environment; both remain required before release.
