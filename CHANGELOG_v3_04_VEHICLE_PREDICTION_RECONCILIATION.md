# v3.04 — Vehicle Prediction & Reconciliation

## Changes
- Added a bounded (128-command) client-side input history for the locally controlled driver.
- Added lightweight local transform prediction for non-`VehicleBody3D` compatibility vehicles. Native `VehicleBody3D` prediction is intentionally not enabled because it requires an explicit local physics-ownership and rollback design.
- Uses authoritative driver acknowledgements to discard confirmed commands, reset to the server transform/speed, and replay only unacknowledged commands.
- Keeps remote replicas on the existing snapshot interpolation path and prevents that interpolation loop from fighting the local driver's prediction.
- Clears the local driver's pending command history when leaving the vehicle.
- Preserves server-side validation, input sequence ordering, watchdog behavior, and authoritative physics simulation.

## Scope and limitations
This is a bounded client-side prediction/reconciliation foundation, not full deterministic rollback. The lightweight predictor uses a fixed 60 Hz presentation step and does not reproduce collision, suspension, terrain, or `VehicleBody3D` physics. Those remain server-authoritative. Full Godot runtime and live-network validation are still required before release.
