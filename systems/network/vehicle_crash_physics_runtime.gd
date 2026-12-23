extends Node

## Server-authoritative collision sampling and bounded component damage.
## Presentation is emitted as an event; meshes/FX remain owned by presentation scenes.

signal vehicle_crash_impact(vehicle_id: String, impact_speed: float, severity: String, component: String, world_position: Vector3)
signal vehicle_component_damaged(vehicle_id: String, component: String, health: float)
signal vehicle_disabled_by_crash(vehicle_id: String)

const MIN_IMPACT_SPEED := 5.5
const MAX_IMPACT_SPEED := 32.0
const MAX_DAMAGE_PER_IMPACT := 45.0
const IMPACT_COOLDOWN_MS := 180
const MAX_REGISTERED_VEHICLES := 128
const MAX_COMPONENT_HEALTH := 100.0
const MIN_VELOCITY_DELTA := 3.0

var _vehicles: Dictionary = {}
var _event_sequence := 0
var _last_remote_sequence := 0

func register_vehicle(vehicle_id: String, vehicle: VehicleBody3D) -> bool:
	if not NetSession.is_server or vehicle_id.is_empty() or vehicle_id.length() > 96:
		return false
	if not is_instance_valid(vehicle) or _vehicles.size() >= MAX_REGISTERED_VEHICLES or _vehicles.has(vehicle_id):
		return false
	vehicle.contact_monitor = true
	vehicle.max_contacts_reported = maxi(vehicle.max_contacts_reported, 8)
	_vehicles[vehicle_id] = {
		"node": vehicle,
		"last_velocity": vehicle.linear_velocity,
		"last_impact_ms": 0,
		"components": {"chassis": 100.0, "engine": 100.0, "suspension": 100.0, "wheel_fl": 100.0, "wheel_fr": 100.0, "wheel_rl": 100.0, "wheel_rr": 100.0},
		"disabled": false
	}
	return true

func unregister_vehicle(vehicle_id: String) -> void:
	_vehicles.erase(vehicle_id)

func get_component_health(vehicle_id: String, component: String) -> float:
	if not _vehicles.has(vehicle_id):
		return 0.0
	var components: Dictionary = _vehicles[vehicle_id].get("components", {})
	return clampf(float(components.get(component, 0.0)), 0.0, MAX_COMPONENT_HEALTH)

func _physics_process(_delta: float) -> void:
	if not NetSession.is_server:
		return
	for vehicle_id_variant: Variant in _vehicles.keys():
		var vehicle_id := str(vehicle_id_variant)
		var state: Dictionary = _vehicles[vehicle_id]
		var vehicle: VehicleBody3D = state.get("node") as VehicleBody3D
		if not is_instance_valid(vehicle):
			_vehicles.erase(vehicle_id)
			continue
		var current_velocity := vehicle.linear_velocity
		var last_velocity: Vector3 = state.get("last_velocity", current_velocity)
		var velocity_delta := (current_velocity - last_velocity).length()
		if vehicle.get_contact_count() > 0 and velocity_delta >= MIN_VELOCITY_DELTA:
			var now_ms := Time.get_ticks_msec()
			if now_ms - int(state.get("last_impact_ms", 0)) >= IMPACT_COOLDOWN_MS:
				_process_impact(vehicle_id, vehicle, state, minf(velocity_delta, MAX_IMPACT_SPEED))
				state.last_impact_ms = now_ms
		state.last_velocity = current_velocity
		_vehicles[vehicle_id] = state

func _process_impact(vehicle_id: String, vehicle: VehicleBody3D, state: Dictionary, impact_speed: float) -> void:
	if bool(state.get("disabled", false)) or impact_speed < MIN_IMPACT_SPEED:
		return
	var contact_position := vehicle.global_position
	var component := "chassis"
	if vehicle.get_contact_count() > 0:
		contact_position = vehicle.to_global(vehicle.get_contact_local_position(0))
		var local_normal: Vector3 = vehicle.get_contact_local_normal(0)
		component = _component_for_contact(local_normal)
	var severity := "light"
	if impact_speed >= 22.0:
		severity = "severe"
	elif impact_speed >= 12.0:
		severity = "heavy"
	var damage := clampf((impact_speed - MIN_IMPACT_SPEED) * 1.65, 1.0, MAX_DAMAGE_PER_IMPACT)
	var components: Dictionary = state.get("components", {})
	components[component] = maxf(0.0, float(components.get(component, 100.0)) - damage)
	if component == "chassis":
		components["engine"] = maxf(0.0, float(components.get("engine", 100.0)) - damage * 0.22)
	elif component == "suspension":
		var wheel := _nearest_wheel_component(vehicle, contact_position)
		components[wheel] = maxf(0.0, float(components.get(wheel, 100.0)) - damage * 0.45)
	state.components = components
	if float(components.get("chassis", 100.0)) <= 0.0 or float(components.get("engine", 100.0)) <= 0.0:
		state.disabled = true
		vehicle.engine_force = 0.0
		vehicle.brake = maxf(vehicle.brake, 1.0)
		vehicle_disabled_by_crash.emit(vehicle_id)
	_vehicles[vehicle_id] = state
	vehicle_component_damaged.emit(vehicle_id, component, float(components[component]))
	_event_sequence += 1
	_rpc_present_crash.rpc(vehicle_id, impact_speed, severity, component, contact_position, _event_sequence)

func _component_for_contact(local_normal: Vector3) -> String:
	var normal := local_normal.normalized()
	if normal.y > 0.72:
		return "chassis"
	if absf(normal.x) > absf(normal.z):
		return "suspension"
	return "chassis"

func _nearest_wheel_component(vehicle: VehicleBody3D, contact_position: Vector3) -> String:
	var wheels := vehicle.find_children("*", "VehicleWheel3D", true, false)
	var names := ["wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr"]
	var best_index := 0
	var best_distance := INF
	for index in range(mini(4, wheels.size())):
		var wheel := wheels[index] as VehicleWheel3D
		if wheel == null:
			continue
		var distance := wheel.global_position.distance_squared_to(contact_position)
		if distance < best_distance:
			best_distance = distance
			best_index = index
	return names[best_index]

@rpc("authority", "call_remote", "unreliable_ordered")
func _rpc_present_crash(vehicle_id: String, impact_speed: float, severity: String, component: String, world_position: Vector3, sequence: int) -> void:
	if sequence <= _last_remote_sequence or vehicle_id.is_empty() or vehicle_id.length() > 96:
		return
	if not world_position.is_finite() or impact_speed < MIN_IMPACT_SPEED or impact_speed > MAX_IMPACT_SPEED:
		return
	if severity not in ["light", "heavy", "severe"] or component not in ["chassis", "engine", "suspension", "wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr"]:
		return
	_last_remote_sequence = sequence
	vehicle_crash_impact.emit(vehicle_id, impact_speed, severity, component, world_position)
