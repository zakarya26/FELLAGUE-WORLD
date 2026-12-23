# v2.94 — Advanced Vehicle Repair & Maintenance

## Added
- Added `VehicleRepairRuntime` as a Godot autoload for server-authoritative field repairs and registered service stations.
- Added bounded registries for 128 vehicles, 256 player actors, and 64 repair stations.
- Added component repair support for body, engine, fuel tank, and four independent wheels.
- Added structural-part restoration through `VehicleStructuralDamage.restore_structural_part`, restoring the corresponding mesh/glass presentation and using the existing sequenced structural replication path.
- Added field-kit repair cap (25 health points per action) and station repair cap (100 points per action).
- Added server-owned repair-kit counts. The inventory system must update counts through `set_player_repair_kit_count`; a client-supplied boolean is never trusted.
- Added validation for server authority, finite repair amounts, supported component IDs, player/vehicle proximity, stationary vehicles, action cooldowns, and combat lockout.
- Added a recovery rule: vehicles whose body or engine is depleted can only be repaired at a registered service station.
- Added revisioned reliable replication for component repairs and repair/rejection signals for UI and inventory integration.

## Integration
- Register vehicle roots with `VehicleRepairRuntime.register_vehicle(vehicle_id, vehicle_root)` on server and clients.
- Register trusted server-side player actors with `register_player_actor` and update repair-kit counts from the authoritative inventory system using `set_player_repair_kit_count`.
- Register service-station `Node3D` nodes with `register_repair_station` on the server.
- Call `mark_vehicle_in_combat` from the server-confirmed damage pipeline.
- Submit repairs through `request_repair(vehicle_id, player_id, component_id, amount)`. Consume/refresh inventory through the authoritative inventory integration; `repair_kit_consumed` is emitted after a successful field repair.
- Supported component IDs: `body`, `engine`, `fuel_tank`, `wheel_fl`, `wheel_fr`, `wheel_rl`, `wheel_rr`, plus the structural part IDs supported by `VehicleStructuralDamage`.

## Validation limitations
- Python contract tests validate the new runtime's declared authority gates, limits, repair rules, integration hooks, and replication contracts.
- Full Python backend suite: 746 passed with `PYTHONPATH=.`.
- Godot 4.8 editor/import, multiplayer runtime, inventory callback wiring, physics-distance checks, and Android device tests have not been executed in this environment.
