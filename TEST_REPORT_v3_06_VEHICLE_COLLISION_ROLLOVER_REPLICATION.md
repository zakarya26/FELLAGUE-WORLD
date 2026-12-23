# Test Report — v3.06 Vehicle Collision & Rollover Replication

## Focused automated tests
Command:
`pytest -q tests/backend/test_vehicle_collision_rollover_v306_contract.py tests/backend/test_vehicle_physics_replication_v305_contract.py tests/backend/test_vehicle_prediction_reconciliation_v304_contract.py tests/backend/test_vehicle_replica_interpolation_v302_contract.py`

Result: **17 passed**.

Coverage includes server-only collision detection, contact gating, impact threshold/cooldown, rollover transition sequencing, snapshot metadata and validation, one-time client event emission, and separation of cosmetic replication from authoritative damage.

## Limitations
- Full backend test collection stopped on an import error (`ModuleNotFoundError: backend`) in a legacy test module; this is an environment/package-path issue and is not counted as a pass.
- Godot 4 executable was unavailable, so GDScript parser/runtime validation and live multi-peer physics verification were not performed.
