extends Node

## Server-authoritative field repair and service-station runtime.
## Player/vehicle/station nodes must be registered from trusted server gameplay code.

signal vehicle_component_repaired(vehicle_id: String, component_id: String, health: float, revision: int)
signal repair_rejected(vehicle_id: String, player_id: String, reason: String)
signal repair_kit_consumed(player_id: String)

const MAX_VEHICLES := 128
const MAX_PLAYERS := 256
const MAX_STATIONS := 64
const MAX_REPAIR_PER_ACTION := 100.0
const FIELD_REPAIR_CAP := 25.0
const FIELD_REPAIR_RANGE := 3.25
const STATION_REPAIR_RANGE := 8.0
const MAX_REPAIR_SPEED := 0.75
const REPAIR_COOLDOWN_MS := 1200
const COMBAT_LOCK_MS := 12000
const COMPONENT_CAPACITY := {
	"body": 1000.0,
	"engine": 400.0,
	"fuel_tank": 250.0,
	"wheel_fl": 180.0,
	"wheel_fr": 180.0,
	"wheel_rl": 180.0,
	"wheel_rr": 180.0
}
const STRUCTURAL_PARTS := [
	"hood", "door_fl", "door_fr", "door_rl", "door_rr", "trunk",
	"windshield", "window_fl", "window_fr", "window_rl", "window_rr",
	"headlight_fl", "headlight_fr", "taillight_fl", "taillight_fr"
]

var _vehicles: Dictionary = {}
var _players: Dictionary = {}
var _repair_kit_counts: Dictionary = {}
var _stations: Dictionary = {}
var _last_action_ms: Dictionary = {}
var _combat_lock_until: Dictionary = {}
var _revision := 0
var _last_remote_revision := 0

func register_vehicle(vehicle_id: String, root: Node3D) -> bool:
	if vehicle_id.is_empty() or vehicle_id.length() > 96 or not is_instance_valid(root):
		return false
	if _vehicles.size() >= MAX_VEHICLES or _vehicles.has(vehicle_id):
		return false
	var health: Dictionary = {}
	for component_id: String in COMPONENT_CAPACITY:
		health[component_id] = float(COMPONENT_CAPACITY[component_id])
	_vehicles[vehicle_id] = {"root": root, "health": health, "revision": 0}
	return true

func unregister_vehicle(vehicle_id: String) -> void:
	_vehicles.erase(vehicle_id)
	_combat_lock_until.erase(vehicle_id)
	for key: String in _last_action_ms.keys():
		if key.begins_with(vehicle_id + ":"):
			_last_action_ms.erase(key)

func register_player_actor(player_id: String, actor: Node3D) -> bool:
	if not NetSession.is_server:
		return false
	if player_id.is_empty() or player_id.length() > 96 or not is_instance_valid(actor):
		return false
	if _players.size() >= MAX_PLAYERS and not _players.has(player_id):
		return false
	_players[player_id] = actor
	_repair_kit_counts[player_id] = int(_repair_kit_counts.get(player_id, 0))
	return true

## Inventory system calls this on the server after its own authoritative inventory update.
func set_player_repair_kit_count(player_id: String, count: int) -> bool:
	if not NetSession.is_server or not _players.has(player_id) or count < 0 or count > 20:
		return false
	_repair_kit_counts[player_id] = count
	return true

func unregister_player_actor(player_id: String) -> void:
	_players.erase(player_id)
	_repair_kit_counts.erase(player_id)

func register_repair_station(station_id: String, station: Node3D) -> bool:
	if not NetSession.is_server:
		return false
	if station_id.is_empty() or station_id.length() > 96 or not is_instance_valid(station):
		return false
	if _stations.size() >= MAX_STATIONS or _stations.has(station_id):
		return false
	_stations[station_id] = station
	return true

func unregister_repair_station(station_id: String) -> void:
	_stations.erase(station_id)

## Call from server-confirmed combat damage handling; clients cannot set this lock.
func mark_vehicle_in_combat(vehicle_id: String) -> void:
	if NetSession.is_server and _vehicles.has(vehicle_id):
		_combat_lock_until[vehicle_id] = Time.get_ticks_msec() + COMBAT_LOCK_MS

func get_component_health(vehicle_id: String, component_id: String) -> float:
	if not _vehicles.has(vehicle_id):
		return 0.0
	return float(_vehicles[vehicle_id].health.get(component_id, 0.0))

## A field kit repairs at most 25 points. A registered station repairs up to 100.
## A destroyed vehicle can only be recovered at a registered station.
func request_repair(vehicle_id: String, player_id: String, component_id: String, requested_amount: float) -> bool:
	if not NetSession.is_server:
		return _reject(vehicle_id, player_id, "server_only")
	if not _vehicles.has(vehicle_id) or not _players.has(player_id):
		return _reject(vehicle_id, player_id, "unknown_vehicle_or_player")
	if not is_finite(requested_amount) or requested_amount <= 0.0 or requested_amount > MAX_REPAIR_PER_ACTION:
		return _reject(vehicle_id, player_id, "invalid_repair_amount")
	if not COMPONENT_CAPACITY.has(component_id) and component_id not in STRUCTURAL_PARTS:
		return _reject(vehicle_id, player_id, "unsupported_component")
	var vehicle_state: Dictionary = _vehicles[vehicle_id]
	var vehicle_root := vehicle_state.root as Node3D
	var player_actor := _players[player_id] as Node3D
	if not is_instance_valid(vehicle_root) or not is_instance_valid(player_actor):
		return _reject(vehicle_id, player_id, "actor_unavailable")
	if _vehicle_speed(vehicle_root) > MAX_REPAIR_SPEED:
		return _reject(vehicle_id, player_id, "vehicle_must_be_stationary")
	var station_id := _nearby_station_id(vehicle_root, player_actor)
	var at_station := not station_id.is_empty()
	if player_actor.global_position.distance_to(vehicle_root.global_position) > (STATION_REPAIR_RANGE if at_station else FIELD_REPAIR_RANGE):
		return _reject(vehicle_id, player_id, "player_too_far")
	if int(_combat_lock_until.get(vehicle_id, 0)) > Time.get_ticks_msec():
		return _reject(vehicle_id, player_id, "vehicle_in_combat")
	if not at_station and int(_repair_kit_counts.get(player_id, 0)) <= 0:
		return _reject(vehicle_id, player_id, "repair_kit_required")
	var action_key := vehicle_id + ":" + player_id
	var now := Time.get_ticks_msec()
	if now - int(_last_action_ms.get(action_key, -REPAIR_COOLDOWN_MS)) < REPAIR_COOLDOWN_MS:
		return _reject(vehicle_id, player_id, "repair_cooldown")
	var destroyed := _is_vehicle_destroyed(vehicle_state)
	if destroyed and not at_station:
		return _reject(vehicle_id, player_id, "wreck_requires_recovery_station")
	var repair_cap := MAX_REPAIR_PER_ACTION if at_station else FIELD_REPAIR_CAP
	var applied := minf(requested_amount, repair_cap)
	var next_health := 0.0
	if COMPONENT_CAPACITY.has(component_id):
		var health: Dictionary = vehicle_state.health
		var capacity := float(COMPONENT_CAPACITY[component_id])
		next_health = minf(capacity, float(health.get(component_id, capacity)) + applied)
		if is_equal_approx(next_health, float(health.get(component_id, capacity))):
			return _reject(vehicle_id, player_id, "component_already_repaired")
		health[component_id] = next_health
		vehicle_state.health = health
	else:
		if not VehicleStructuralDamage.restore_structural_part(vehicle_id, component_id, applied):
			return _reject(vehicle_id, player_id, "structural_repair_unavailable")
		next_health = VehicleStructuralDamage.get_part_health(vehicle_id, component_id)
	vehicle_state.revision = int(vehicle_state.revision) + 1
	_vehicles[vehicle_id] = vehicle_state
	_last_action_ms[action_key] = now
	_revision += 1
	if not at_station:
		_repair_kit_counts[player_id] = maxi(0, int(_repair_kit_counts.get(player_id, 0)) - 1)
		repair_kit_consumed.emit(player_id)
	vehicle_component_repaired.emit(vehicle_id, component_id, next_health, int(vehicle_state.revision))
	_rpc_sync_component_repair.rpc(vehicle_id, component_id, next_health, int(vehicle_state.revision), _revision)
	return true

func _vehicle_speed(root: Node3D) -> float:
	if root is VehicleBody3D:
		return (root as VehicleBody3D).linear_velocity.length()
	if root is RigidBody3D:
		return (root as RigidBody3D).linear_velocity.length()
	return 0.0

func _nearby_station_id(vehicle_root: Node3D, player_actor: Node3D) -> String:
	for station_id: String in _stations:
		var station := _stations[station_id] as Node3D
		if is_instance_valid(station) and station.global_position.distance_to(vehicle_root.global_position) <= STATION_REPAIR_RANGE and station.global_position.distance_to(player_actor.global_position) <= STATION_REPAIR_RANGE:
			return station_id
	return ""

func _is_vehicle_destroyed(state: Dictionary) -> bool:
	var health: Dictionary = state.get("health", {})
	return float(health.get("body", 1.0)) <= 0.0 or float(health.get("engine", 1.0)) <= 0.0

func _reject(vehicle_id: String, player_id: String, reason: String) -> bool:
	repair_rejected.emit(vehicle_id, player_id, reason)
	return false

@rpc("authority", "call_remote", "reliable")
func _rpc_sync_component_repair(vehicle_id: String, component_id: String, health: float, vehicle_revision: int, global_revision: int) -> void:
	if NetSession.is_server or global_revision <= _last_remote_revision:
		return
	if vehicle_id.is_empty() or vehicle_id.length() > 96 or not _vehicles.has(vehicle_id):
		return
	if not COMPONENT_CAPACITY.has(component_id) or not is_finite(health) or health < 0.0 or health > float(COMPONENT_CAPACITY[component_id]):
		return
	var state: Dictionary = _vehicles[vehicle_id]
	if vehicle_revision <= int(state.get("revision", 0)):
		return
	var health_state: Dictionary = state.get("health", {})
	health_state[component_id] = health
	state.health = health_state
	state.revision = vehicle_revision
	_vehicles[vehicle_id] = state
	_last_remote_revision = global_revision
	vehicle_component_repaired.emit(vehicle_id, component_id, health, vehicle_revision)
