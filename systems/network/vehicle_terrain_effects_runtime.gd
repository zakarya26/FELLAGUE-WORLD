extends Node

## Server-authoritative cosmetic tire tracks plus bounded terrain-rut metadata.
## Track meshes are local presentation only; they never alter collision or damage.

signal tire_track_presented(vehicle_id: String, wheel_index: int, surface: String)
signal vehicle_landing_impact(vehicle_id: String, impact_speed: float)
signal vehicle_rollover_changed(vehicle_id: String, overturned: bool)
signal vehicle_recovery_completed(vehicle_id: String)

const MAX_TRACK_SEGMENTS := 256
const MAX_RUT_CELLS := 512
const TRACK_MIN_DISTANCE := 0.28
const TRACK_MAX_DISTANCE := 4.0
const TRACK_INTERVAL := 0.12
const RUT_CELL_SIZE := 2.0
const LANDING_MIN_SPEED := 4.0
const RECOVERY_MAX_SPEED := 1.5
const RECOVERY_COOLDOWN_MS := 5000
const TRACK_WIDTH := 0.12
const TRACK_THICKNESS := 0.018

const TRACK_COLORS := {
	"snow": Color(0.48, 0.57, 0.67, 0.72),
	"mud": Color(0.19, 0.16, 0.12, 0.78)
}

var _vehicles: Dictionary = {}
var _track_nodes: Array[MeshInstance3D] = []
var _rut_cells: Dictionary = {}
var _track_materials: Dictionary = {}
var _next_track_sequence := 0
var _last_received_sequence := 0

func _physics_process(delta: float) -> void:
	if not NetSession.is_server:
		return
	for vehicle_id: Variant in _vehicles.keys():
		var data: Dictionary = _vehicles[vehicle_id]
		var vehicle: VehicleBody3D = data.get("node") as VehicleBody3D
		if not is_instance_valid(vehicle):
			_vehicles.erase(vehicle_id)
			continue
		data.track_timer = float(data.get("track_timer", 0.0)) + minf(delta, 0.1)
		_monitor_vehicle_attitude(str(vehicle_id), vehicle, data)
		if float(data.track_timer) >= TRACK_INTERVAL:
			data.track_timer = fmod(float(data.track_timer), TRACK_INTERVAL)
			_sample_vehicle_tracks(str(vehicle_id), vehicle, data)
		_vehicles[vehicle_id] = data

func register_vehicle(vehicle_id: String, vehicle: VehicleBody3D) -> bool:
	if not NetSession.is_server or vehicle_id.is_empty() or vehicle_id.length() > 96 or not is_instance_valid(vehicle):
		return false
	if _vehicles.has(vehicle_id):
		return false
	_vehicles[vehicle_id] = {
		"node": vehicle,
		"track_timer": 0.0,
		"wheel_positions": {},
		"last_vertical_speed": vehicle.linear_velocity.y,
		"overturned": false,
		"last_recovery_ms": 0
	}
	return true

func unregister_vehicle(vehicle_id: String) -> void:
	_vehicles.erase(vehicle_id)

## Explicit recovery is server-only and allowed only for a nearly stationary overturned vehicle.
func request_vehicle_recovery(vehicle_id: String) -> bool:
	if not NetSession.is_server or not _vehicles.has(vehicle_id):
		return false
	var data: Dictionary = _vehicles[vehicle_id]
	var vehicle: VehicleBody3D = data.get("node") as VehicleBody3D
	if not is_instance_valid(vehicle) or not bool(data.get("overturned", false)):
		return false
	if Vector2(vehicle.linear_velocity.x, vehicle.linear_velocity.z).length() > RECOVERY_MAX_SPEED:
		return false
	var now_ms := Time.get_ticks_msec()
	if now_ms - int(data.get("last_recovery_ms", 0)) < RECOVERY_COOLDOWN_MS:
		return false
	var yaw := vehicle.global_rotation.y
	vehicle.global_rotation = Vector3(0.0, yaw, 0.0)
	vehicle.global_position += Vector3.UP * 0.65
	vehicle.linear_velocity = Vector3.ZERO
	vehicle.angular_velocity = Vector3.ZERO
	data.overturned = false
	data.last_recovery_ms = now_ms
	_vehicles[vehicle_id] = data
	vehicle_rollover_changed.emit(vehicle_id, false)
	vehicle_recovery_completed.emit(vehicle_id)
	return true

func get_rut_metadata_near(world_position: Vector3) -> Dictionary:
	var key := _rut_key(world_position)
	var metadata: Dictionary = _rut_cells.get(key, {})
	return metadata.duplicate(true)

func _sample_vehicle_tracks(vehicle_id: String, vehicle: VehicleBody3D, data: Dictionary) -> void:
	var wheels := vehicle.find_children("*", "VehicleWheel3D", true, false)
	for index in range(mini(4, wheels.size())):
		var wheel := wheels[index] as VehicleWheel3D
		if wheel == null or not wheel.is_in_contact():
			continue
		var surface := _wheel_surface(wheel)
		if surface not in ["snow", "mud"]:
			continue
		var contact := wheel.get_contact_point()
		var has_previous := data.wheel_positions.has(index)
		var previous: Vector3 = data.wheel_positions.get(index, contact)
		data.wheel_positions[index] = contact
		if not has_previous:
			continue
		var distance := previous.distance_to(contact)
		if distance < TRACK_MIN_DISTANCE or distance > TRACK_MAX_DISTANCE:
			continue
		_next_track_sequence += 1
		var sequence := _next_track_sequence
		_rpc_present_track.rpc(vehicle_id, index, previous, contact, surface, sequence)
		_record_rut(contact, surface, distance)

func _wheel_surface(wheel: VehicleWheel3D) -> String:
	var collider := wheel.get_contact_body()
	if collider == null:
		return "asphalt"
	for surface in ["snow", "mud", "ice", "asphalt"]:
		if collider.is_in_group("surface_" + surface):
			return surface
	return "asphalt"

func _record_rut(position: Vector3, surface: String, distance: float) -> void:
	var key := _rut_key(position)
	var rut: Dictionary = _rut_cells.get(key, {"surface": surface, "depth": 0.0, "passes": 0})
	if str(rut.surface) != surface:
		return
	var depth_cap := 0.055 if surface == "snow" else 0.035
	rut.depth = minf(depth_cap, float(rut.depth) + distance * (0.0018 if surface == "snow" else 0.0012))
	rut.passes = mini(1000000, int(rut.passes) + 1)
	_rut_cells[key] = rut
	while _rut_cells.size() > MAX_RUT_CELLS:
		_rut_cells.erase(_rut_cells.keys()[0])

func _rut_key(position: Vector3) -> Vector2i:
	return Vector2i(floori(position.x / RUT_CELL_SIZE), floori(position.z / RUT_CELL_SIZE))

func _monitor_vehicle_attitude(vehicle_id: String, vehicle: VehicleBody3D, data: Dictionary) -> void:
	var up_dot := vehicle.global_transform.basis.y.normalized().dot(Vector3.UP)
	var overturned := up_dot < 0.25
	if overturned != bool(data.get("overturned", false)):
		data.overturned = overturned
		vehicle_rollover_changed.emit(vehicle_id, overturned)
	var vertical_speed := vehicle.linear_velocity.y
	var previous_vertical_speed := float(data.get("last_vertical_speed", vertical_speed))
	if previous_vertical_speed < -LANDING_MIN_SPEED and absf(vertical_speed) < absf(previous_vertical_speed) * 0.45:
		vehicle_landing_impact.emit(vehicle_id, absf(previous_vertical_speed))
	data.last_vertical_speed = vertical_speed

@rpc("authority", "call_remote", "unreliable_ordered")
func _rpc_present_track(vehicle_id: String, wheel_index: int, from_position: Vector3, to_position: Vector3, surface: String, sequence: int) -> void:
	if sequence <= _last_received_sequence or wheel_index < 0 or wheel_index >= 4 or surface not in ["snow", "mud"]:
		return
	if not _valid_track_segment(from_position, to_position):
		return
	_last_received_sequence = sequence
	_create_track_visual(from_position, to_position, surface)
	tire_track_presented.emit(vehicle_id, wheel_index, surface)

func _valid_track_segment(from_position: Vector3, to_position: Vector3) -> bool:
	if not from_position.is_finite() or not to_position.is_finite():
		return false
	var distance := from_position.distance_to(to_position)
	return distance >= TRACK_MIN_DISTANCE and distance <= TRACK_MAX_DISTANCE

func _create_track_visual(from_position: Vector3, to_position: Vector3, surface: String) -> void:
	var scene := get_tree().current_scene
	if scene == null:
		return
	if _track_nodes.size() >= MAX_TRACK_SEGMENTS:
		var oldest := _track_nodes.pop_front()
		if is_instance_valid(oldest):
			oldest.queue_free()
	var direction := to_position - from_position
	var midpoint := (from_position + to_position) * 0.5
	var mark := MeshInstance3D.new()
	mark.name = "TireTrackMark"
	var box := BoxMesh.new()
	box.size = Vector3(TRACK_WIDTH, TRACK_THICKNESS, maxf(0.2, direction.length()))
	mark.mesh = box
	if not _track_materials.has(surface):
		var material := StandardMaterial3D.new()
		material.albedo_color = TRACK_COLORS[surface]
		material.roughness = 1.0
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_track_materials[surface] = material
	mark.material_override = _track_materials[surface]
	mark.global_position = midpoint + Vector3.UP * 0.012
	if direction.length_squared() > 0.0001:
		mark.look_at(midpoint + direction, Vector3.UP)
	scene.add_child(mark)
	_track_nodes.append(mark)
