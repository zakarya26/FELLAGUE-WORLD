# v2.93 — Vehicle Structural Damage & Visual Deformation

## Added
- Added a bounded structural-damage runtime for up to 128 registered vehicles and 16 mesh parts per vehicle.
- Added server-authoritative health for hood, four doors, trunk, windshield, four side windows, and four light assemblies.
- Added per-hit damage caps and validation for part identifiers, finite damage values, and health ranges.
- Added deterministic, low-cost transform deformation for hood, doors, and trunk; the runtime does not duplicate or rebuild meshes at runtime.
- Added optional paired `*_broken` glass meshes. Intact glass is hidden and its broken counterpart shown after health reaches the configured threshold.
- Added sequenced RPC replication so clients update presentation from server-approved part health rather than applying damage locally.
- Added damage/destroyed signals for integration with existing vehicle effects, repair, UI, and wreck systems.

## Integration
- Register each vehicle on server and clients using `VehicleStructuralDamage.register_vehicle(vehicle_id, root, part_nodes)`.
- `part_nodes` is a dictionary mapping supported part IDs (for example `hood`, `door_fl`, `windshield`) to `MeshInstance3D` nodes. Optional broken glass nodes use names such as `windshield_broken`.
- Apply damage only on the server with `VehicleStructuralDamage.apply_structural_damage(vehicle_id, part_id, damage)`.
- Unregister vehicles when despawned. Connect the damage and destroyed signals to existing repair, wreck, audio, and UI systems.
- The runtime is registered as the `VehicleStructuralDamage` autoload.

## Validation limitations
- Python contract tests validate authority, bounds, part validation, deformation hooks, glass behavior, and sequenced replication.
- Godot 4.8 editor/import and runtime tests must still be run in the engine. Actual deformation quality depends on the vehicle's mesh pivots and authored part separation.
- No production claim is made for physically bending arbitrary meshes: this version uses conservative part transforms. True vertex-level deformation requires authored deformable meshes or a dedicated deformation shader.
