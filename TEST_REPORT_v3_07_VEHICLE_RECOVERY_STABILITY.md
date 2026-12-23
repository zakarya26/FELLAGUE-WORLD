# Test Report — v3.07 Vehicle Recovery & Multiplayer Stability

## Focused validation
Command:
`pytest -q tests/backend/test_vehicle_recovery_v307_contract.py tests/backend/test_vehicle_collision_rollover_v306_contract.py tests/backend/test_vehicle_physics_replication_v305_contract.py tests/backend/test_vehicle_prediction_reconciliation_v304_contract.py tests/backend/test_vehicle_replica_interpolation_v302_contract.py`

Result: **22 passed**.

## Broader collection
Command:
`pytest -q tests/backend/test_vehicle*.py`

Result: collection stopped with 5 import errors because legacy tests cannot resolve the `backend` package from their current test path. This is an existing test-environment/path issue; those tests are not counted as passed or failed.

## Runtime limitation
Godot 4.8 was not available. GDScript parsing, physics behavior, floor-clearance behavior, and multiplayer recovery replication still require in-engine validation with a dedicated server and at least two clients.
