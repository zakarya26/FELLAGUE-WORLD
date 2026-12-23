extends Node
class_name FellagueVehicleNetworkReplication

## Server-authoritative vehicle controls, physics integration and replication.
## Prefer VehicleBody3D + VehicleWheel3D for wheeled vehicles. CharacterBody3D
## is supported for simplified collision-aware vehicles. Generic Node3D remains
## a compatibility fallback and does not provide physical collision response.

signal vehicle_snapshot_received(vehicle_id: String, snapshot: Dictionary)
## Confirmed server physics state for diagnostics, effects and replica presentation.
signal vehicle_physics_state_received(vehicle_id: String, linear_velocity: Vector3, angular_velocity: Vector3, is_flipped: bool)
## Confirmed server-side impact event; clients use this for effects, never damage authority.
signal vehicle_collision_replicated(vehicle_id: String, event_id: int, impact_strength: float, impact_normal: Vector3)
## Emitted only when the authoritative rollover state changes.
signal vehicle_rollover_state_changed(vehicle_id: String, is_flipped: bool, event_sequence: int)
## Emitted after the server accepts a controlled vehicle recovery.
signal vehicle_recovery_confirmed(vehicle_id: String, recovery_sequence: int)
## Server acknowledgement for the local driver's accepted input stream.
signal vehicle_input_acknowledged(vehicle_id: String, acknowledged_sequence: int)
signal vehicle_occupancy_changed(vehicle_id: String, occupants: Array)
signal vehicle_request_rejected(reason: String)
signal vehicle_damaged(vehicle_id: String, health: float, hit_zone: String)
signal vehicle_wheel_damaged(vehicle_id: String, wheel_index: int, integrity: float)
signal vehicle_wreck_created(vehicle_id: String)
## Presentation hook for pooled 3D particles, one-shot audio and camera shake.
signal vehicle_explosion_presented(event_id: String, vehicle_id: String, world_position: Vector3, radius: float, intensity: float)
signal vehicle_fuel_leak_changed(vehicle_id: String, leaking: bool, fuel_level: float)
## Emitted on the server after a seated passenger fire request passes validation.
signal passenger_fire_authorized(peer_id: int, vehicle_id: String, seat_index: int, sequence: int, aim_direction: Vector3)

const MAX_VEHICLES := 256
const MAX_ID_LENGTH := 96
const MAX_SPEED := 33.333
const MAX_ACCELERATION := 7.0
const MAX_BRAKE := 11.0
const MAX_STEERING_RATE := 1.8
const SNAPSHOT_INTERVAL := 0.05
const REPLICA_INTERPOLATION_RATE := 14.0
const REPLICA_TELEPORT_DISTANCE := 35.0
const INPUT_WATCHDOG_MS := 250
const MAX_PREDICTED_INPUTS := 128
const PREDICTION_STEP_SECONDS := 1.0 / 60.0
const RECONCILIATION_SNAP_DISTANCE := 8.0
const MAX_REPLICATED_LINEAR_SPEED := 120.0
const MAX_REPLICATED_ANGULAR_SPEED := 30.0
const DEFAULT_VEHICLE_HEALTH := 100.0
const DEFAULT_FUEL_CAPACITY := 100.0
const MAX_EXPLOSION_RADIUS := 18.0
const MAX_FUEL_LEAK_RATE := 8.0
const MIN_REPLICATED_IMPACT_SPEED := 4.0
const MAX_REPLICATED_IMPACT_STRENGTH := 90.0
const VEHICLE_COLLISION_COOLDOWN_MS := 350
const VEHICLE_RECOVERY_COOLDOWN_MS := 10000
const VEHICLE_RECOVERY_MAX_SPEED := 2.5
const VEHICLE_RECOVERY_LIFT := 1.25

var _vehicles: Dictionary = {}
var _player_vehicle: Dictionary = {}
## Locally instantiated player character nodes, keyed by authoritative peer ID.
var _peer_characters: Dictionary = {}
var _snapshot_sequence := 0
var _snapshot_timer := 0.0
var _processed_explosion_events: Dictionary = {}
var _explosion_sequence := 0
## Client-only input history for the locally controlled vehicle.
var _pending_driver_inputs: Dictionary = {}
var _last_driver_ack: Dictionary = {}
var _predicted_vehicle_speed: Dictionary = {}

func _process(delta: float) -> void:
	if NetSession.is_server or delta <= 0.0:
		return
	var blend := 1.0 - exp(-minf(delta, 0.1) * REPLICA_INTERPOLATION_RATE)
	for vehicle_id: Variant in _vehicles.keys():
		var replica: Dictionary = _vehicles[vehicle_id]
		var occupants: Array = replica.get("seats", [])
		if occupants.size() == 4 and int(occupants[0]) == multiplayer.get_unique_id():
			continue # The local driver's predicted transform is reconciled by ACKs.
		if not bool(replica.get("has_replica_target", false)):
			continue
		var node: Node3D = replica.get("node")
		if not is_instance_valid(node):
			continue
		var target: Transform3D = replica.get("target_transform", node.global_transform)
		if node.global_position.distance_to(target.origin) >= REPLICA_TELEPORT_DISTANCE:
			node.global_transform = target
		else:
			node.global_transform = node.global_transform.interpolate_with(target, blend)

func _physics_process(delta: float) -> void:
	if not NetSession.is_server or not NetSession.match_started:
		return
	var safe_delta := minf(delta, 0.1)
	for vehicle_id: Variant in _vehicles.keys():
		_integrate_vehicle(str(vehicle_id), safe_delta)
		_detect_vehicle_collision_and_rollover(str(vehicle_id))
		_tick_vehicle_fuel(str(vehicle_id), safe_delta)
	_snapshot_timer += safe_delta
	if _snapshot_timer >= SNAPSHOT_INTERVAL:
		_snapshot_timer = fmod(_snapshot_timer, SNAPSHOT_INTERVAL)
		_broadcast_snapshots()

## Called by authoritative server world spawning code after the vehicle exists.
func register_server_vehicle(vehicle_id: String, vehicle_node: Node3D) -> bool:
	if not NetSession.is_server or not _valid_id(vehicle_id) or not is_instance_valid(vehicle_node):
		return false
	if _vehicles.has(vehicle_id) or _vehicles.size() >= MAX_VEHICLES:
		return false
	_vehicles[vehicle_id] = {
		"node": vehicle_node, "seats": [0, 0, 0, 0], "speed": 0.0,
		"steering": 0.0, "last_input_sequence": {}, "snapshot_id": 0, "last_network_sequence": 0,
		"last_throttle": 0.0, "last_brake": 0.0, "last_input_ms": Time.get_ticks_msec(), "last_fire_sequence": {}, "last_fire_ms": {},
		"health": DEFAULT_VEHICLE_HEALTH, "max_health": DEFAULT_VEHICLE_HEALTH,
		"wheel_integrity": [100.0, 100.0, 100.0, 100.0], "destroyed": false, "wreck_node": null,
		"immobilized": false, "last_hit_zone": "",
		"fuel_level": DEFAULT_FUEL_CAPACITY, "fuel_tank_integrity": 100.0,
		"fuel_leak_rate": 0.0, "explosion_event_id": "",
		"target_transform": vehicle_node.global_transform, "has_replica_target": false,
		"previous_physics_velocity": _vehicle_linear_velocity(vehicle_node), "last_collision_ms": 0,
		"collision_event_id": 0, "impact_strength": 0.0, "impact_normal": Vector3.UP,
		"rollover_sequence": 0, "recovery_sequence": 0, "last_recovery_ms": -VEHICLE_RECOVERY_COOLDOWN_MS, "last_flipped_state": vehicle_node.global_transform.basis.y.dot(Vector3.UP) < -0.2
	}
	return true

## Register the locally instantiated character for a network peer. Call this on
## every peer after the player character has spawned. Seat anchors are optional:
## vehicles may expose Seats/Seat_0 .. Seats/Seat_3 Node3D children.
func register_peer_character(peer_id: int, character: Node3D) -> bool:
	if peer_id <= 0 or not is_instance_valid(character):
		return false
	_peer_characters[peer_id] = character
	if NetSession.is_server and _player_vehicle.has(peer_id):
		_attach_occupant(_player_vehicle[peer_id], peer_id)
	return true

func unregister_peer_character(peer_id: int) -> void:
	_peer_characters.erase(peer_id)

## Register a client-side visual replica. It never grants simulation authority.
func register_replica_vehicle(vehicle_id: String, vehicle_node: Node3D) -> bool:
	if NetSession.is_server or not _valid_id(vehicle_id) or not is_instance_valid(vehicle_node):
		return false
	if _vehicles.has(vehicle_id) or _vehicles.size() >= MAX_VEHICLES:
		return false
	_vehicles[vehicle_id] = {"node": vehicle_node, "seats": [0, 0, 0, 0],
		"speed": 0.0, "steering": 0.0, "last_input_sequence": {},
		"snapshot_id": 0, "last_network_sequence": 0, "last_throttle": 0.0, "last_brake": 0.0,
		"last_input_ms": 0, "last_fire_sequence": {}, "last_fire_ms": {}, "health": DEFAULT_VEHICLE_HEALTH,
		"max_health": DEFAULT_VEHICLE_HEALTH, "wheel_integrity": [100.0, 100.0, 100.0, 100.0],
		"destroyed": false, "wreck_node": null, "immobilized": false, "last_hit_zone": "",
		"fuel_level": DEFAULT_FUEL_CAPACITY, "fuel_tank_integrity": 100.0,
		"fuel_leak_rate": 0.0, "explosion_event_id": "",
		"target_transform": vehicle_node.global_transform, "has_replica_target": false,
		"collision_event_id": 0, "rollover_sequence": 0, "recovery_sequence": 0, "is_flipped": false}
	return true

func request_enter(vehicle_id: String, seat: int = 0) -> void:
	if NetSession.is_server:
		_server_enter(multiplayer.get_unique_id(), vehicle_id, seat)
	else:
		_rpc_request_enter.rpc_id(1, vehicle_id, seat)

func request_leave() -> void:
	if NetSession.is_server:
		_server_leave(multiplayer.get_unique_id())
	else:
		_rpc_request_leave.rpc_id(1)

## Requests a server-validated upright recovery for the vehicle currently driven.
func request_vehicle_recovery() -> void:
	var peer_id := multiplayer.get_unique_id()
	if not _player_vehicle.has(peer_id):
		vehicle_request_rejected.emit("driver_required_for_vehicle_recovery")
		return
	var vehicle_id: String = _player_vehicle[peer_id]
	if NetSession.is_server:
		_server_recover_vehicle(peer_id, vehicle_id)
	else:
		_rpc_request_vehicle_recovery.rpc_id(1, vehicle_id)

func submit_driver_input(sequence: int, throttle: float, brake: float, steering: float) -> void:
	if NetSession.is_server:
		_server_driver_input(multiplayer.get_unique_id(), sequence, throttle, brake, steering)
	else:
		_predict_local_driver_input(sequence, throttle, brake, steering)
		_rpc_submit_driver_input.rpc_id(1, sequence, throttle, brake, steering)

## Predicts only the local driver's presentation transform. The server remains
## authoritative; pending inputs are replayed after each authoritative correction.
func _predict_local_driver_input(sequence: int, throttle: float, brake: float, steering: float) -> void:
	if sequence < 0 or not _valid_input(sequence, throttle, brake, steering):
		return
	var local_peer := multiplayer.get_unique_id()
	for vehicle_id: Variant in _vehicles.keys():
		var data: Dictionary = _vehicles[vehicle_id]
		var seats: Array = data.get("seats", [])
		if seats.size() != 4 or int(seats[0]) != local_peer:
			continue
		var node: Node3D = data.get("node")
		if not is_instance_valid(node) or node is VehicleBody3D:
			return # Native VehicleBody3D prediction requires local physics ownership.
		var history: Array = _pending_driver_inputs.get(str(vehicle_id), [])
		if not history.is_empty() and sequence <= int(history[-1].sequence):
			return
		history.append({"sequence": sequence, "throttle": throttle, "brake": brake, "steering": steering})
		while history.size() > MAX_PREDICTED_INPUTS:
			history.pop_front()
		_pending_driver_inputs[str(vehicle_id)] = history
		_apply_predicted_vehicle_input(node, throttle, brake, steering)
		return

func _apply_predicted_vehicle_input(node: Node3D, throttle: float, brake: float, steering: float) -> void:
	var node_key := str(node.get_instance_id())
	var speed := clampf(float(_predicted_vehicle_speed.get(node_key, 0.0)), 0.0, MAX_SPEED)
	speed = clampf(speed + (MAX_ACCELERATION * throttle - MAX_BRAKE * brake) * PREDICTION_STEP_SECONDS, 0.0, MAX_SPEED)
	node.rotate_y(steering * MAX_STEERING_RATE * PREDICTION_STEP_SECONDS * clampf(speed / 8.0, 0.0, 1.0))
	node.global_position += -node.global_transform.basis.z * speed * PREDICTION_STEP_SECONDS
	_predicted_vehicle_speed[node_key] = speed

## Passenger-only fire intent. The weapon/combat authority must perform hit
## detection, ammo checks and damage after receiving passenger_fire_authorized.
func request_passenger_fire(sequence: int, aim_direction: Vector3) -> void:
	if NetSession.is_server:
		_server_passenger_fire(multiplayer.get_unique_id(), sequence, aim_direction)
	else:
		_rpc_request_passenger_fire.rpc_id(1, sequence, aim_direction)

## Combat authority calls this only after validating a real server-side hit.
func apply_server_vehicle_damage(vehicle_id: String, damage: float, hit_zone: String = "body", wheel_index: int = 0) -> bool:
	if not NetSession.is_server or not _vehicles.has(vehicle_id):
		return false
	if not is_finite(damage) or damage <= 0.0 or damage > 500.0:
		return false
	if hit_zone not in ["body", "engine", "wheel", "fuel"]:
		return false
	var data: Dictionary = _vehicles[vehicle_id]
	if bool(data.immobilized):
		return false
	data.health = maxf(0.0, float(data.health) - damage)
	data.last_hit_zone = hit_zone
	if hit_zone == "wheel":
		if wheel_index < 0 or wheel_index >= 4:
			return false
		data.wheel_integrity[wheel_index] = maxf(0.0, float(data.wheel_integrity[wheel_index]) - damage)
		vehicle_wheel_damaged.emit(vehicle_id, wheel_index, float(data.wheel_integrity[wheel_index]))
	elif hit_zone == "fuel":
		data.fuel_tank_integrity = maxf(0.0, float(data.fuel_tank_integrity) - damage)
		data.fuel_leak_rate = minf(MAX_FUEL_LEAK_RATE, (1.0 - float(data.fuel_tank_integrity) / 100.0) * MAX_FUEL_LEAK_RATE)
		if float(data.fuel_leak_rate) > 0.0:
			vehicle_fuel_leak_changed.emit(vehicle_id, true, float(data.fuel_level))
	if data.health <= 0.0 or hit_zone == "engine" and float(data.health) <= 25.0:
		data.immobilized = true
		data.last_throttle = 0.0
		data.last_brake = 1.0
		data.steering = 0.0
	_vehicles[vehicle_id] = data
	vehicle_damaged.emit(vehicle_id, float(data.health), hit_zone)
	_publish_vehicle(vehicle_id)
	return true

@rpc("any_peer", "reliable", "call_remote")
func _rpc_request_enter(vehicle_id: String, seat: int) -> void:
	if NetSession.is_server:
		_server_enter(multiplayer.get_remote_sender_id(), vehicle_id, seat)

@rpc("any_peer", "reliable", "call_remote")
func _rpc_request_leave() -> void:
	if NetSession.is_server:
		_server_leave(multiplayer.get_remote_sender_id())

@rpc("any_peer", "reliable", "call_remote")
func _rpc_request_vehicle_recovery(vehicle_id: String) -> void:
	if NetSession.is_server:
		_server_recover_vehicle(multiplayer.get_remote_sender_id(), vehicle_id)

func _server_recover_vehicle(peer_id: int, vehicle_id: String) -> bool:
	if not NetSession.is_server or peer_id <= 0 or not _valid_id(vehicle_id):
		_reject(peer_id, "invalid_vehicle_recovery_request")
		return false
	if not _player_vehicle.has(peer_id) or str(_player_vehicle[peer_id]) != vehicle_id or not _vehicles.has(vehicle_id):
		_reject(peer_id, "vehicle_recovery_driver_required")
		return false
	var data: Dictionary = _vehicles[vehicle_id]
	var node: Node3D = data.get("node")
	if not is_instance_valid(node) or int(data.seats[0]) != peer_id or bool(data.get("destroyed", false)) or bool(data.get("immobilized", false)):
		_reject(peer_id, "vehicle_unavailable_for_recovery")
		return false
	var now_ms := Time.get_ticks_msec()
	if now_ms - int(data.get("last_recovery_ms", -VEHICLE_RECOVERY_COOLDOWN_MS)) < VEHICLE_RECOVERY_COOLDOWN_MS:
		_reject(peer_id, "vehicle_recovery_cooldown")
		return false
	var speed := _vehicle_linear_velocity(node).length()
	var flipped := node.global_transform.basis.y.dot(Vector3.UP) < -0.2
	if not flipped or speed > VEHICLE_RECOVERY_MAX_SPEED:
		_reject(peer_id, "vehicle_recovery_requires_stationary_flipped_vehicle")
		return false
	var forward := -node.global_transform.basis.z
	var yaw := atan2(-forward.x, -forward.z)
	var recovered_transform := Transform3D(Basis(Vector3.UP, yaw), node.global_position + Vector3.UP * VEHICLE_RECOVERY_LIFT)
	node.global_transform = recovered_transform
	if node is VehicleBody3D:
		var body := node as VehicleBody3D
		body.linear_velocity = Vector3.ZERO
		body.angular_velocity = Vector3.ZERO
	elif node is CharacterBody3D:
		(node as CharacterBody3D).velocity = Vector3.ZERO
	data.last_recovery_ms = now_ms
	data.last_flipped_state = false
	data.rollover_sequence = int(data.get("rollover_sequence", 0)) + 1
	data.recovery_sequence = int(data.get("recovery_sequence", 0)) + 1
	data.previous_physics_velocity = Vector3.ZERO
	data.last_throttle = 0.0
	data.last_brake = 0.0
	data.steering = 0.0
	_vehicles[vehicle_id] = data
	vehicle_recovery_confirmed.emit(vehicle_id, int(data.recovery_sequence))
	_publish_vehicle(vehicle_id)
	return true

@rpc("any_peer", "unreliable_ordered", "call_remote")
func _rpc_submit_driver_input(sequence: int, throttle: float, brake: float, steering: float) -> void:
	if NetSession.is_server:
		_server_driver_input(multiplayer.get_remote_sender_id(), sequence, throttle, brake, steering)

@rpc("any_peer", "unreliable_ordered", "call_remote")
func _rpc_request_passenger_fire(sequence: int, aim_direction: Vector3) -> void:
	if NetSession.is_server:
		_server_passenger_fire(multiplayer.get_remote_sender_id(), sequence, aim_direction)

func _server_passenger_fire(peer_id: int, sequence: int, aim_direction: Vector3) -> void:
	if not NetSession.is_server or peer_id <= 0 or sequence < 0 or not _player_vehicle.has(peer_id):
		_reject(peer_id, "passenger_fire_not_authorized")
		return
	if not is_finite(aim_direction.x) or not is_finite(aim_direction.y) or not is_finite(aim_direction.z) or aim_direction.length_squared() < 0.81 or aim_direction.length_squared() > 1.21:
		_reject(peer_id, "invalid_passenger_aim")
		return
	var vehicle_id: String = _player_vehicle[peer_id]
	var data: Dictionary = _vehicles.get(vehicle_id, {})
	if data.is_empty() or bool(data.get("immobilized", true)):
		_reject(peer_id, "vehicle_unavailable_for_passenger_fire")
		return
	var seat_index := data.seats.find(peer_id)
	if seat_index <= 0 or seat_index >= 4:
		_reject(peer_id, "passenger_seat_required")
		return
	var last_sequence := int(data.last_fire_sequence.get(peer_id, -1))
	var now_ms := Time.get_ticks_msec()
	var last_fire_ms := int(data.last_fire_ms.get(peer_id, now_ms - 1000))
	if sequence <= last_sequence or now_ms - last_fire_ms < 60:
		_reject(peer_id, "passenger_fire_rate_or_replay_rejected")
		return
	data.last_fire_sequence[peer_id] = sequence
	data.last_fire_ms[peer_id] = now_ms
	_vehicles[vehicle_id] = data
	passenger_fire_authorized.emit(peer_id, vehicle_id, seat_index, sequence, aim_direction.normalized())

func _server_enter(peer_id: int, vehicle_id: String, seat: int) -> void:
	if not NetSession.is_server or peer_id <= 0 or not _valid_id(vehicle_id) or seat < 0 or seat >= 4:
		_reject(peer_id, "invalid_vehicle_entry")
		return
	if not _vehicles.has(vehicle_id) or _player_vehicle.has(peer_id):
		_reject(peer_id, "vehicle_unavailable_or_player_occupied")
		return
	var data: Dictionary = _vehicles[vehicle_id]
	if bool(data.immobilized) or int(data.seats[seat]) != 0:
		_reject(peer_id, "vehicle_seat_occupied_or_disabled")
		return
	data.seats[seat] = peer_id
	_player_vehicle[peer_id] = vehicle_id
	_vehicles[vehicle_id] = data
	_attach_occupant(vehicle_id, peer_id)
	_publish_vehicle(vehicle_id)

func _server_leave(peer_id: int) -> void:
	if not _player_vehicle.has(peer_id):
		_reject(peer_id, "player_not_in_vehicle")
		return
	var vehicle_id: String = _player_vehicle[peer_id]
	var data: Dictionary = _vehicles[vehicle_id]
	_detach_occupant(vehicle_id, peer_id)
	for index in range(4):
		if int(data.seats[index]) == peer_id:
			data.seats[index] = 0
	data.last_input_sequence.erase(peer_id)
	if peer_id == multiplayer.get_unique_id():
		_pending_driver_inputs.erase(vehicle_id)
		_last_driver_ack.erase(vehicle_id)
	if int(data.seats[0]) == 0:
		data.last_throttle = 0.0
		data.last_brake = 0.0
		data.steering = 0.0
	_vehicles[vehicle_id] = data
	_player_vehicle.erase(peer_id)
	_publish_vehicle(vehicle_id)

func _server_driver_input(peer_id: int, sequence: int, throttle: float, brake: float, steering: float) -> void:
	if not _player_vehicle.has(peer_id) or not _valid_input(sequence, throttle, brake, steering):
		_reject(peer_id, "invalid_vehicle_input")
		return
	var vehicle_id: String = _player_vehicle[peer_id]
	var data: Dictionary = _vehicles[vehicle_id]
	if int(data.seats[0]) != peer_id or bool(data.immobilized):
		_reject(peer_id, "driver_authority_required")
		return
	var last_sequence := int(data.last_input_sequence.get(peer_id, -1))
	if sequence <= last_sequence:
		_reject(peer_id, "replayed_vehicle_input")
		return
	data.last_input_sequence[peer_id] = sequence
	data.last_throttle = throttle
	data.last_brake = brake
	data.steering = steering
	data.last_input_ms = Time.get_ticks_msec()
	_vehicles[vehicle_id] = data

func _valid_input(sequence: int, throttle: float, brake: float, steering: float) -> bool:
	return sequence >= 0 and is_finite(throttle) and is_finite(brake) and is_finite(steering) and throttle >= 0.0 and throttle <= 1.0 and brake >= 0.0 and brake <= 1.0 and steering >= -1.0 and steering <= 1.0

func _integrate_vehicle(vehicle_id: String, delta: float) -> void:
	var data: Dictionary = _vehicles[vehicle_id]
	var node: Node3D = data.node
	if not is_instance_valid(node):
		return
	if Time.get_ticks_msec() - int(data.last_input_ms) > INPUT_WATCHDOG_MS:
		data.last_throttle = 0.0
		data.last_brake = 0.0
		data.steering = 0.0
	var throttle := 0.0 if bool(data.immobilized) else float(data.last_throttle)
	var brake := 1.0 if bool(data.immobilized) else float(data.last_brake)
	var steering := 0.0 if bool(data.immobilized) else float(data.steering)
	var wheels: Array = data.get("wheel_integrity", [100.0, 100.0, 100.0, 100.0])
	var damaged_wheels := 0
	for wheel_integrity: Variant in wheels:
		if float(wheel_integrity) <= 0.0:
			damaged_wheels += 1
	throttle *= 1.0 - float(damaged_wheels) * 0.18
	steering *= 1.0 - float(damaged_wheels) * 0.22
	if node is VehicleBody3D:
		var vehicle := node as VehicleBody3D
		var handling := VehicleHandlingRuntime.apply_vehicle_handling(vehicle, wheels)
		vehicle.engine_force = throttle * MAX_ACCELERATION * 1000.0 * float(handling.acceleration)
		vehicle.brake = brake * MAX_BRAKE * 100.0
		vehicle.steering = steering * 0.45 * float(handling.steering)
		data.speed = vehicle.linear_velocity.length()
		data.surface_type = str(handling.surface)
	elif node is CharacterBody3D:
		var body := node as CharacterBody3D
		var speed := float(data.speed)
		speed = clampf(speed + (MAX_ACCELERATION * throttle - MAX_BRAKE * brake) * delta, 0.0, MAX_SPEED)
		body.rotate_y(steering * MAX_STEERING_RATE * delta * clampf(speed / 8.0, 0.0, 1.0))
		body.velocity = -body.global_transform.basis.z * speed
		body.move_and_slide()
		data.speed = speed
	else:
		var fallback_speed := float(data.speed)
		fallback_speed = clampf(fallback_speed + (MAX_ACCELERATION * throttle - MAX_BRAKE * brake) * delta, 0.0, MAX_SPEED)
		node.rotate_y(steering * MAX_STEERING_RATE * delta * clampf(fallback_speed / 8.0, 0.0, 1.0))
		node.global_position += -node.global_transform.basis.z * fallback_speed * delta
		data.speed = fallback_speed
	_vehicles[vehicle_id] = data

## Fuel consumption and leakage are simulated only by the authoritative server.
func _tick_vehicle_fuel(vehicle_id: String, delta: float) -> void:
	if not NetSession.is_server or not _vehicles.has(vehicle_id):
		return
	var data: Dictionary = _vehicles[vehicle_id]
	if bool(data.get("destroyed", false)):
		return
	var leak_rate := clampf(float(data.get("fuel_leak_rate", 0.0)), 0.0, MAX_FUEL_LEAK_RATE)
	var consumption := (0.025 + float(data.get("last_throttle", 0.0)) * 0.12) * delta
	var previous_fuel := float(data.get("fuel_level", DEFAULT_FUEL_CAPACITY))
	var fuel := maxf(0.0, previous_fuel - (consumption + leak_rate * delta))
	data.fuel_level = fuel
	if previous_fuel > 0.0 and fuel <= 0.0:
		data.immobilized = true
		data.last_throttle = 0.0
		data.last_brake = 1.0
		data.steering = 0.0
		vehicle_fuel_leak_changed.emit(vehicle_id, false, fuel)
	_vehicles[vehicle_id] = data

## Stable event IDs make explosion presentation idempotent on each peer.
func _create_explosion_event(vehicle_id: String, world_position: Vector3) -> void:
	if not NetSession.is_server or not _vehicles.has(vehicle_id):
		return
	var data: Dictionary = _vehicles[vehicle_id]
	if not str(data.get("explosion_event_id", "")).is_empty():
		return
	_explosion_sequence += 1
	var event_id := "%s:explosion:%d" % [vehicle_id, _explosion_sequence]
	data.explosion_event_id = event_id
	_vehicles[vehicle_id] = data
	var event := {"event_id": event_id, "vehicle_id": vehicle_id,
		"position": world_position, "radius": MAX_EXPLOSION_RADIUS, "intensity": 1.0}
	_accept_explosion_event(event)
	_rpc_vehicle_explosion.rpc(event)

func _accept_explosion_event(event: Dictionary) -> void:
	var event_id := str(event.get("event_id", ""))
	var vehicle_id := str(event.get("vehicle_id", ""))
	var position: Variant = event.get("position")
	var radius := float(event.get("radius", 0.0))
	var intensity := float(event.get("intensity", 0.0))
	if event_id.is_empty() or not _valid_id(vehicle_id) or not (position is Vector3):
		return
	if not is_finite(radius) or radius <= 0.0 or radius > MAX_EXPLOSION_RADIUS or not is_finite(intensity) or intensity < 0.0 or intensity > 1.0:
		return
	if _processed_explosion_events.has(event_id):
		return
	_processed_explosion_events[event_id] = true
	if _processed_explosion_events.size() > 2048:
		_processed_explosion_events.erase(_processed_explosion_events.keys()[0])
	vehicle_explosion_presented.emit(event_id, vehicle_id, position, radius, intensity)

@rpc("authority", "reliable", "call_remote")
func _rpc_vehicle_explosion(event: Dictionary) -> void:
	if NetSession.is_server:
		return
	_accept_explosion_event(event)

func _broadcast_snapshots() -> void:
	for vehicle_id: Variant in _vehicles.keys():
		var data: Dictionary = _vehicles[vehicle_id]
		var node: Node3D = data.node
		if is_instance_valid(node):
			_publish_vehicle(str(vehicle_id), false)

## Detects impacts on the authoritative physics instance and replicates a compact
## event. Client replicas never infer collision damage from remote presentation.
func _detect_vehicle_collision_and_rollover(vehicle_id: String) -> void:
	if not NetSession.is_server or not _vehicles.has(vehicle_id):
		return
	var data: Dictionary = _vehicles[vehicle_id]
	var node: Node3D = data.get("node")
	if not is_instance_valid(node):
		return
	var current_velocity := _vehicle_linear_velocity(node)
	var previous_velocity: Vector3 = data.get("previous_physics_velocity", current_velocity)
	var velocity_delta := current_velocity - previous_velocity
	var impact_strength := clampf(velocity_delta.length(), 0.0, MAX_REPLICATED_IMPACT_STRENGTH)
	var impact_normal := Vector3.UP
	var has_contact := false
	if node is VehicleBody3D:
		var body := node as VehicleBody3D
		has_contact = body.get_contact_count() > 0
		if has_contact:
			impact_normal = (body.global_transform.basis * body.get_contact_local_normal(0)).normalized()
	elif node is CharacterBody3D:
		var body := node as CharacterBody3D
		has_contact = body.get_slide_collision_count() > 0
		if has_contact:
			impact_normal = body.get_slide_collision(0).get_normal().normalized()
	var now_ms := Time.get_ticks_msec()
	if has_contact and impact_strength >= MIN_REPLICATED_IMPACT_SPEED and now_ms - int(data.get("last_collision_ms", 0)) >= VEHICLE_COLLISION_COOLDOWN_MS:
		data.collision_event_id = int(data.get("collision_event_id", 0)) + 1
		data.impact_strength = impact_strength
		data.impact_normal = impact_normal if impact_normal.length_squared() > 0.5 else Vector3.UP
		data.last_collision_ms = now_ms
	var flipped := node.global_transform.basis.y.dot(Vector3.UP) < -0.2
	var was_flipped := bool(data.get("last_flipped_state", false))
	if flipped != was_flipped:
		data.rollover_sequence = int(data.get("rollover_sequence", 0)) + 1
		data.last_flipped_state = flipped
	data.previous_physics_velocity = current_velocity
	_vehicles[vehicle_id] = data

func _publish_vehicle(vehicle_id: String, increment_snapshot: bool = true) -> void:
	if not _vehicles.has(vehicle_id):
		return
	var data: Dictionary = _vehicles[vehicle_id]
	var node: Node3D = data.node
	if not is_instance_valid(node):
		return
	if increment_snapshot:
		data.snapshot_id = int(data.snapshot_id) + 1
	_snapshot_sequence += 1
	data.last_network_sequence = int(data.get("last_network_sequence", 0)) + 1
	var linear_velocity := _vehicle_linear_velocity(node)
	var angular_velocity := _vehicle_angular_velocity(node)
	var packet := {"sequence": _snapshot_sequence, "vehicle_sequence": int(data.last_network_sequence), "snapshot_id": int(data.snapshot_id),
		"position": node.global_position, "rotation": node.global_rotation,
		"linear_velocity": linear_velocity, "angular_velocity": angular_velocity,
		"is_flipped": node.global_transform.basis.y.dot(Vector3.UP) < -0.2,
		"collision_event_id": int(data.get("collision_event_id", 0)),
		"impact_strength": float(data.get("impact_strength", 0.0)),
		"impact_normal": data.get("impact_normal", Vector3.UP),
		"rollover_sequence": int(data.get("rollover_sequence", 0)),
		"recovery_sequence": int(data.get("recovery_sequence", 0)),
		"driver_peer_id": int(data.seats[0]),
		"driver_input_ack": int(data.last_input_sequence.get(int(data.seats[0]), -1)) if int(data.seats[0]) > 0 else -1,
		"speed": float(data.speed), "health": float(data.health),
		"immobilized": bool(data.immobilized), "hit_zone": str(data.last_hit_zone),
		"wheel_integrity": data.get("wheel_integrity", [100.0, 100.0, 100.0, 100.0]).duplicate(),
		"destroyed": bool(data.get("destroyed", false)), "occupants": data.seats.duplicate(),
		"fuel_level": float(data.get("fuel_level", DEFAULT_FUEL_CAPACITY)),
		"fuel_leak_rate": float(data.get("fuel_leak_rate", 0.0))}
	_vehicles[vehicle_id] = data
	_rpc_receive_vehicle_snapshot.rpc(vehicle_id, packet)
	vehicle_snapshot_received.emit(vehicle_id, packet)

## Finalize a wreck only on the authoritative server. The wreck is a static
## collision obstacle; clients receive only the confirmed transform/event.
func finalize_vehicle_destruction(vehicle_id: String) -> bool:
	if not NetSession.is_server or not _vehicles.has(vehicle_id):
		return false
	var data: Dictionary = _vehicles[vehicle_id]
	if bool(data.get("destroyed", false)):
		return false
	var source: Node3D = data.node
	if not is_instance_valid(source):
		return false
	var wreck := _create_wreck_obstacle(source)
	if wreck == null:
		return false
	data.destroyed = true
	data.immobilized = true
	data.last_throttle = 0.0
	data.last_brake = 1.0
	data.steering = 0.0
	data.wreck_node = wreck
	_vehicles[vehicle_id] = data
	for peer_id: Variant in data.seats.duplicate():
		if int(peer_id) > 0:
			_server_leave(int(peer_id))
	data = _vehicles.get(vehicle_id, data)
	data.destroyed = true
	data.immobilized = true
	data.wreck_node = wreck
	_vehicles[vehicle_id] = data
	source.visible = false
	source.set_physics_process(false)
	if source is CollisionObject3D:
		(source as CollisionObject3D).collision_layer = 0
		(source as CollisionObject3D).collision_mask = 0
	_rpc_create_vehicle_wreck.rpc(vehicle_id, source.global_transform)
	_create_explosion_event(vehicle_id, source.global_position)
	vehicle_wreck_created.emit(vehicle_id)
	_publish_vehicle(vehicle_id)
	return true

func _create_wreck_obstacle(source: Node3D) -> StaticBody3D:
	var wreck := StaticBody3D.new()
	wreck.name = "Wreck_%s" % source.name
	wreck.collision_layer = source.collision_layer
	wreck.collision_mask = source.collision_mask
	var copied := 0
	for child in source.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := child as MeshInstance3D
		if mesh_node == null or mesh_node.mesh == null:
			continue
		var mesh_copy := MeshInstance3D.new()
		mesh_copy.mesh = mesh_node.mesh
		mesh_copy.material_override = mesh_node.material_override
		mesh_copy.transform = source.global_transform.affine_inverse() * mesh_node.global_transform
		wreck.add_child(mesh_copy)
		var shape := mesh_node.mesh.create_trimesh_shape()
		if shape != null:
			var collision := CollisionShape3D.new()
			collision.shape = shape
			collision.transform = mesh_copy.transform
			wreck.add_child(collision)
		copied += 1
	if copied == 0:
		wreck.free()
		return null
	wreck.global_transform = source.global_transform
	get_tree().current_scene.add_child(wreck)
	return wreck

@rpc("authority", "reliable", "call_remote")
func _rpc_create_vehicle_wreck(vehicle_id: String, wreck_transform: Transform3D) -> void:
	if NetSession.is_server or not _valid_id(vehicle_id) or not _vehicles.has(vehicle_id):
		return
	var data: Dictionary = _vehicles[vehicle_id]
	if bool(data.get("destroyed", false)):
		return
	var source: Node3D = data.node
	if not is_instance_valid(source):
		return
	var wreck := _create_wreck_obstacle(source)
	if wreck == null:
		return
	wreck.global_transform = wreck_transform
	data.destroyed = true
	data.immobilized = true
	data.wreck_node = wreck
	_vehicles[vehicle_id] = data
	source.visible = false
	source.set_physics_process(false)
	if source is CollisionObject3D:
		(source as CollisionObject3D).collision_layer = 0
		(source as CollisionObject3D).collision_mask = 0
	vehicle_wreck_created.emit(vehicle_id)

@rpc("authority", "unreliable_ordered", "call_remote")
func _rpc_receive_vehicle_snapshot(vehicle_id: String, packet: Dictionary) -> void:
	if NetSession.is_server or not _valid_id(vehicle_id):
		return
	if not _valid_vehicle_snapshot(packet):
		return
	if not _vehicles.has(vehicle_id):
		return
	var replica: Dictionary = _vehicles[vehicle_id]
	var incoming_sequence := int(packet.vehicle_sequence)
	if incoming_sequence <= int(replica.get("last_network_sequence", 0)):
		return
	var replica_node: Node3D = replica.node
	if not is_instance_valid(replica_node):
		return
	replica.last_network_sequence = incoming_sequence
	var driver_peer_id := int(packet.get("driver_peer_id", 0))
	var acknowledged_sequence := int(packet.get("driver_input_ack", -1))
	var is_local_driver := driver_peer_id == multiplayer.get_unique_id()
	if is_local_driver and acknowledged_sequence >= 0:
		_reconcile_local_driver(vehicle_id, replica_node, packet, acknowledged_sequence)
		vehicle_input_acknowledged.emit(vehicle_id, acknowledged_sequence)
	var incoming_transform := Transform3D(Basis.from_euler(packet.rotation), packet.position)
	if not is_local_driver:
		if not bool(replica.get("has_replica_target", false)):
			replica_node.global_position = packet.position
			replica_node.global_rotation = packet.rotation
			replica.target_transform = incoming_transform
		else:
			# Remote replicas interpolate; only the owning driver is reconciled locally.
			replica.target_transform = incoming_transform
	replica.has_replica_target = true
	replica.speed = float(packet.get("speed", 0.0))
	replica.health = float(packet.get("health", DEFAULT_VEHICLE_HEALTH))
	replica.immobilized = bool(packet.get("immobilized", false))
	replica.wheel_integrity = packet.get("wheel_integrity", [100.0, 100.0, 100.0, 100.0]).duplicate()
	replica.destroyed = bool(packet.get("destroyed", false))
	replica.fuel_level = clampf(float(packet.get("fuel_level", DEFAULT_FUEL_CAPACITY)), 0.0, DEFAULT_FUEL_CAPACITY)
	replica.fuel_leak_rate = clampf(float(packet.get("fuel_leak_rate", 0.0)), 0.0, MAX_FUEL_LEAK_RATE)
	replica.linear_velocity = packet.linear_velocity
	replica.angular_velocity = packet.angular_velocity
	var incoming_flipped := bool(packet.get("is_flipped", false))
	var previous_collision_id := int(replica.get("collision_event_id", 0))
	var incoming_collision_id := int(packet.get("collision_event_id", 0))
	if incoming_collision_id > previous_collision_id:
		replica.collision_event_id = incoming_collision_id
		vehicle_collision_replicated.emit(vehicle_id, incoming_collision_id, float(packet.impact_strength), packet.impact_normal)
	var previous_recovery_sequence := int(replica.get("recovery_sequence", 0))
	var incoming_recovery_sequence := int(packet.get("recovery_sequence", 0))
	if incoming_recovery_sequence > previous_recovery_sequence:
		replica.recovery_sequence = incoming_recovery_sequence
		vehicle_recovery_confirmed.emit(vehicle_id, incoming_recovery_sequence)
	var previous_rollover_sequence := int(replica.get("rollover_sequence", 0))
	var incoming_rollover_sequence := int(packet.get("rollover_sequence", 0))
	if incoming_rollover_sequence > previous_rollover_sequence:
		replica.rollover_sequence = incoming_rollover_sequence
		vehicle_rollover_state_changed.emit(vehicle_id, incoming_flipped, incoming_rollover_sequence)
	replica.is_flipped = incoming_flipped
	replica.seats = packet.get("occupants", [0, 0, 0, 0]).duplicate()
	_vehicles[vehicle_id] = replica
	vehicle_snapshot_received.emit(vehicle_id, packet)
	vehicle_physics_state_received.emit(vehicle_id, packet.linear_velocity, packet.angular_velocity, bool(packet.get("is_flipped", false)))
	_apply_remote_occupants(vehicle_id, packet.get("occupants", []))
	vehicle_occupancy_changed.emit(vehicle_id, packet.get("occupants", []))



func _reconcile_local_driver(vehicle_id: String, node: Node3D, packet: Dictionary, acknowledged_sequence: int) -> void:
	var last_ack := int(_last_driver_ack.get(vehicle_id, -1))
	if acknowledged_sequence < last_ack:
		return
	_last_driver_ack[vehicle_id] = acknowledged_sequence
	var history: Array = _pending_driver_inputs.get(vehicle_id, [])
	var remaining: Array = []
	for input: Variant in history:
		if int(input.sequence) > acknowledged_sequence:
			remaining.append(input)
	_pending_driver_inputs[vehicle_id] = remaining
	var authoritative := Transform3D(Basis.from_euler(packet.rotation), packet.position)
	if node.global_position.distance_to(authoritative.origin) > RECONCILIATION_SNAP_DISTANCE:
		node.global_transform = authoritative
	else:
		# Correct drift immediately before replaying unacknowledged local commands.
		node.global_transform = authoritative
	for input: Variant in remaining:
		_apply_predicted_vehicle_input(node, float(input.throttle), float(input.brake), float(input.steering))


func _vehicle_linear_velocity(node: Node3D) -> Vector3:
	if node is VehicleBody3D:
		return (node as VehicleBody3D).linear_velocity
	if node is CharacterBody3D:
		return (node as CharacterBody3D).velocity
	return Vector3.ZERO

func _vehicle_angular_velocity(node: Node3D) -> Vector3:
	if node is VehicleBody3D:
		return (node as VehicleBody3D).angular_velocity
	return Vector3.ZERO

func _valid_replicated_velocity(value: Variant, maximum: float) -> bool:
	if not (value is Vector3):
		return false
	var velocity: Vector3 = value
	return is_finite(velocity.x) and is_finite(velocity.y) and is_finite(velocity.z) and velocity.length() <= maximum

func _valid_vehicle_snapshot(packet: Dictionary) -> bool:
	if not packet.has("vehicle_sequence") or int(packet.get("vehicle_sequence", 0)) <= 0:
		return false
	if not packet.has("driver_peer_id") or not packet.has("driver_input_ack"):
		return false
	if int(packet.driver_peer_id) < 0 or int(packet.driver_input_ack) < -1:
		return false
	if not (packet.get("position") is Vector3) or not (packet.get("rotation") is Vector3):
		return false
	var position: Vector3 = packet.position
	var rotation: Vector3 = packet.rotation
	if not is_finite(position.x) or not is_finite(position.y) or not is_finite(position.z):
		return false
	if not is_finite(rotation.x) or not is_finite(rotation.y) or not is_finite(rotation.z):
		return false
	for key in ["speed", "health", "fuel_level", "fuel_leak_rate"]:
		if not packet.has(key) or not is_finite(float(packet[key])):
			return false
	if not packet.has("linear_velocity") or not _valid_replicated_velocity(packet.linear_velocity, MAX_REPLICATED_LINEAR_SPEED):
		return false
	if not packet.has("angular_velocity") or not _valid_replicated_velocity(packet.angular_velocity, MAX_REPLICATED_ANGULAR_SPEED):
		return false
	if not packet.has("is_flipped") or not (packet.is_flipped is bool):
		return false
	if not packet.has("collision_event_id") or int(packet.collision_event_id) < 0:
		return false
	if not packet.has("rollover_sequence") or int(packet.rollover_sequence) < 0:
		return false
	if not packet.has("recovery_sequence") or int(packet.recovery_sequence) < 0:
		return false
	if not packet.has("impact_strength") or not is_finite(float(packet.impact_strength)) or float(packet.impact_strength) < 0.0 or float(packet.impact_strength) > MAX_REPLICATED_IMPACT_STRENGTH:
		return false
	if not packet.has("impact_normal") or not _valid_replicated_velocity(packet.impact_normal, 1.1):
		return false
	if float(packet.speed) < 0.0 or float(packet.speed) > MAX_SPEED * 1.5:
		return false
	if float(packet.health) < 0.0 or float(packet.health) > DEFAULT_VEHICLE_HEALTH:
		return false
	if float(packet.fuel_level) < 0.0 or float(packet.fuel_level) > DEFAULT_FUEL_CAPACITY:
		return false
	if float(packet.fuel_leak_rate) < 0.0 or float(packet.fuel_leak_rate) > MAX_FUEL_LEAK_RATE:
		return false
	var wheels: Variant = packet.get("wheel_integrity", [])
	var occupants: Variant = packet.get("occupants", [])
	if not (wheels is Array) or wheels.size() != 4 or not (occupants is Array) or occupants.size() != 4:
		return false
	for integrity: Variant in wheels:
		if not is_finite(float(integrity)) or float(integrity) < 0.0 or float(integrity) > 100.0:
			return false
	for occupant: Variant in occupants:
		if int(occupant) < 0:
			return false
	return true

@rpc("authority", "reliable", "call_remote")
func _rpc_reject_vehicle_request(reason: String) -> void:
	vehicle_request_rejected.emit(reason)

func _reject(peer_id: int, reason: String) -> void:
	if peer_id > 0 and multiplayer.multiplayer_peer != null:
		_rpc_reject_vehicle_request.rpc_id(peer_id, reason)

## Seat attachment is presentation/character ownership glue. The server remains
## authoritative for occupancy; this never accepts a client transform.
func _attach_occupant(vehicle_id: String, peer_id: int) -> void:
	if not _vehicles.has(vehicle_id) or not _peer_characters.has(peer_id):
		return
	var data: Dictionary = _vehicles[vehicle_id]
	var vehicle: Node3D = data.node
	var character: Node3D = _peer_characters[peer_id]
	if not is_instance_valid(vehicle) or not is_instance_valid(character):
		return
	var seat_index := data.seats.find(peer_id)
	if seat_index < 0:
		return
	var anchor := vehicle.get_node_or_null("Seats/Seat_%d" % seat_index) as Node3D
	var target := anchor if anchor != null else vehicle
	if character.get_parent() != target:
		character.reparent(target, true)
	if anchor == null:
		character.position = _fallback_seat_offset(seat_index)
		character.rotation = Vector3.ZERO
	else:
		character.position = Vector3.ZERO
		character.rotation = Vector3.ZERO

func _detach_occupant(vehicle_id: String, peer_id: int) -> void:
	if not _peer_characters.has(peer_id):
		return
	var character: Node3D = _peer_characters[peer_id]
	if not is_instance_valid(character):
		return
	var world_root := get_tree().current_scene
	if world_root != null and character.get_parent() != world_root:
		character.reparent(world_root, true)
	if _vehicles.has(vehicle_id):
		var vehicle: Node3D = _vehicles[vehicle_id].node
		if is_instance_valid(vehicle):
			character.global_position = vehicle.global_position + vehicle.global_transform.basis.x * 2.2 + Vector3.UP * 0.25

func _apply_remote_occupants(vehicle_id: String, occupants: Array) -> void:
	if occupants.size() != 4:
		return
	for seat_index in range(4):
		var peer_id := int(occupants[seat_index])
		if peer_id > 0:
			_attach_occupant(vehicle_id, peer_id)

func _fallback_seat_offset(seat_index: int) -> Vector3:
	match seat_index:
		0: return Vector3(0.65, 0.65, 0.0)
		1: return Vector3(-0.65, 0.65, 0.0)
		2: return Vector3(0.65, 0.65, -1.1)
		_: return Vector3(-0.65, 0.65, -1.1)

func _valid_id(value: String) -> bool:
	return not value.is_empty() and value.length() <= MAX_ID_LENGTH

func remove_peer(peer_id: int) -> void:
	if NetSession.is_server and _player_vehicle.has(peer_id):
		_server_leave(peer_id)
