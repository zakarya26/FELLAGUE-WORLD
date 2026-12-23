extends Node

## Server-authoritative structural part health with deterministic client-side mesh presentation.
## Mesh deformation is intentionally conservative for mobile: transforms only, no runtime mesh duplication.

signal structural_part_damaged(vehicle_id: String, part_id: String, health: float)
signal structural_part_destroyed(vehicle_id: String, part_id: String)

const MAX_REGISTERED_VEHICLES := 128
const MAX_PARTS_PER_VEHICLE := 24
const MAX_DAMAGE_PER_HIT := 60.0
const MIN_HEALTH := 0.0
const MAX_HEALTH := 100.0
const GLASS_BREAK_THRESHOLD := 35.0
const VALID_PARTS := [
	"hood", "door_fl", "door_fr", "door_rl", "door_rr", "trunk",
	"windshield", "window_fl", "window_fr", "window_rl", "window_rr",
	"headlight_fl", "headlight_fr", "taillight_fl", "taillight_fr"
]
const GLASS_PARTS := ["windshield", "window_fl", "window_fr", "window_rl", "window_rr"]

var _vehicles: Dictionary = {}
var _event_sequence := 0
var _last_remote_sequence := 0

func register_vehicle(vehicle_id: String, root: Node3D, part_nodes: Dictionary) -> bool:
	if vehicle_id.is_empty() or vehicle_id.length() > 96 or not is_instance_valid(root):
		return false
	if _vehicles.size() >= MAX_REGISTERED_VEHICLES or _vehicles.has(vehicle_id):
		return false
	if part_nodes.size() > MAX_PARTS_PER_VEHICLE:
		return false
	var parts: Dictionary = {}
	for part_variant: Variant in part_nodes.keys():
		var part_id := str(part_variant)
		var mesh := part_nodes[part_variant] as MeshInstance3D
		var is_broken_glass := part_id.ends_with("_broken") and part_id.trim_suffix("_broken") in GLASS_PARTS
		if part_id not in VALID_PARTS and not is_broken_glass:
			return false
		if not is_instance_valid(mesh):
			return false
		parts[part_id] = {"node": mesh, "base_transform": mesh.transform}
		if part_id.ends_with("_broken"):
			mesh.visible = false
	_vehicles[vehicle_id] = {"root": root, "parts": parts, "health": {}}
	for part_id: String in VALID_PARTS:
		if parts.has(part_id):
			_vehicles[vehicle_id].health[part_id] = MAX_HEALTH
	return true

func unregister_vehicle(vehicle_id: String) -> void:
	_vehicles.erase(vehicle_id)

func get_part_health(vehicle_id: String, part_id: String) -> float:
	if not _vehicles.has(vehicle_id):
		return 0.0
	var health: Dictionary = _vehicles[vehicle_id].get("health", {})
	return clampf(float(health.get(part_id, 0.0)), MIN_HEALTH, MAX_HEALTH)

func apply_structural_damage(vehicle_id: String, part_id: String, damage: float) -> bool:
	if not NetSession.is_server or not _vehicles.has(vehicle_id):
		return false
	if part_id not in VALID_PARTS or not is_finite(damage) or damage <= 0.0:
		return false
	var state: Dictionary = _vehicles[vehicle_id]
	var health: Dictionary = state.get("health", {})
	if not health.has(part_id):
		return false
	var next_health := maxf(MIN_HEALTH, float(health[part_id]) - minf(damage, MAX_DAMAGE_PER_HIT))
	health[part_id] = next_health
	state.health = health
	_vehicles[vehicle_id] = state
	_apply_part_presentation(vehicle_id, part_id, next_health)
	structural_part_damaged.emit(vehicle_id, part_id, next_health)
	if next_health <= MIN_HEALTH:
		structural_part_destroyed.emit(vehicle_id, part_id)
	_event_sequence += 1
	_rpc_sync_structural_part.rpc(vehicle_id, part_id, next_health, _event_sequence)
	return true

## Server-only repair hook used by VehicleRepairRuntime. Restores presentation and replicates.
func restore_structural_part(vehicle_id: String, part_id: String, amount: float) -> bool:
	if not NetSession.is_server or not _vehicles.has(vehicle_id):
		return false
	if part_id not in VALID_PARTS or not is_finite(amount) or amount <= 0.0 or amount > 100.0:
		return false
	var state: Dictionary = _vehicles[vehicle_id]
	var health: Dictionary = state.get("health", {})
	if not health.has(part_id):
		return false
	var next_health := minf(MAX_HEALTH, float(health[part_id]) + amount)
	if is_equal_approx(next_health, float(health[part_id])):
		return false
	health[part_id] = next_health
	state.health = health
	_vehicles[vehicle_id] = state
	_apply_part_presentation(vehicle_id, part_id, next_health)
	structural_part_damaged.emit(vehicle_id, part_id, next_health)
	_event_sequence += 1
	_rpc_sync_structural_part.rpc(vehicle_id, part_id, next_health, _event_sequence)
	return true

func _apply_part_presentation(vehicle_id: String, part_id: String, health: float) -> void:
	if not _vehicles.has(vehicle_id):
		return
	var parts: Dictionary = _vehicles[vehicle_id].get("parts", {})
	if not parts.has(part_id):
		return
	var part_data: Dictionary = parts[part_id]
	var mesh := part_data.get("node") as MeshInstance3D
	if not is_instance_valid(mesh):
		return
	var base_transform: Transform3D = part_data.get("base_transform", mesh.transform)
	var damage_ratio := 1.0 - clampf(health / MAX_HEALTH, 0.0, 1.0)
	var compression := damage_ratio * 0.22
	var deformed := base_transform
	deformed.basis = base_transform.basis.scaled(Vector3(1.0, 1.0 - compression, 1.0))
	if part_id == "hood":
		deformed.origin.y -= damage_ratio * 0.09
	elif part_id.begins_with("door_"):
		deformed.basis = deformed.basis.rotated(Vector3.UP, damage_ratio * 0.18)
	elif part_id == "trunk":
		deformed.origin.y -= damage_ratio * 0.07
	mesh.transform = deformed
	if part_id in GLASS_PARTS and health <= GLASS_BREAK_THRESHOLD:
		mesh.visible = false
		var broken_id := part_id + "_broken"
		if parts.has(broken_id):
			var broken_mesh := parts[broken_id].get("node") as MeshInstance3D
			if is_instance_valid(broken_mesh):
				broken_mesh.visible = true

@rpc("authority", "call_remote", "unreliable_ordered")
func _rpc_sync_structural_part(vehicle_id: String, part_id: String, health: float, sequence: int) -> void:
	if sequence <= _last_remote_sequence or vehicle_id.is_empty() or vehicle_id.length() > 96:
		return
	if part_id not in VALID_PARTS or not is_finite(health) or health < MIN_HEALTH or health > MAX_HEALTH:
		return
	if not _vehicles.has(vehicle_id):
		return
	_last_remote_sequence = sequence
	var state: Dictionary = _vehicles[vehicle_id]
	var health_state: Dictionary = state.get("health", {})
	if not health_state.has(part_id):
		return
	health_state[part_id] = health
	state.health = health_state
	_vehicles[vehicle_id] = state
	_apply_part_presentation(vehicle_id, part_id, health)
	structural_part_damaged.emit(vehicle_id, part_id, health)
	if health <= MIN_HEALTH:
		structural_part_destroyed.emit(vehicle_id, part_id)
