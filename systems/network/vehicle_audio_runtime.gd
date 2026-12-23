extends Node

## Client-side 3D vehicle audio presentation. It never changes authoritative gameplay state.
## Audio streams are assigned by vehicle/content setup; no placeholder assets are fabricated.

signal vehicle_audio_state_changed(vehicle_id: String, engine_active: bool, skid_active: bool)

const MAX_COLLISION_VOICES := 12
const COLLISION_COOLDOWN := 0.18
const MIN_ENGINE_PITCH := 0.72
const MAX_ENGINE_PITCH := 1.65
const MAX_ENGINE_SPEED := 55.0

@export var default_engine_stream: AudioStream
@export var default_tire_skid_stream: AudioStream
@export var default_collision_stream: AudioStream
@export_range(0.0, 1.0, 0.05) var engine_volume := 0.55
@export_range(0.0, 1.0, 0.05) var skid_volume := 0.42
@export_range(0.0, 1.0, 0.05) var collision_volume := 0.75
@export_range(10.0, 200.0, 5.0) var audio_max_distance := 85.0

var _vehicles: Dictionary = {}
var _collision_voice_count := 0
var _last_collision_ms: Dictionary = {}

func _ready() -> void:
	if VehicleReplication.has_signal("vehicle_wreck_created"):
		if not VehicleReplication.vehicle_wreck_created.is_connected(_on_vehicle_wreck_created):
			VehicleReplication.vehicle_wreck_created.connect(_on_vehicle_wreck_created)
	if VehicleReplication.has_signal("vehicle_damaged"):
		if not VehicleReplication.vehicle_damaged.is_connected(_on_vehicle_damaged):
			VehicleReplication.vehicle_damaged.connect(_on_vehicle_damaged)

## Call after a vehicle replica is spawned. Optional streams override exported defaults.
func register_vehicle_audio(vehicle_id: String, vehicle_node: Node3D,
		engine_stream: AudioStream = null, skid_stream: AudioStream = null) -> bool:
	if vehicle_id.is_empty() or not is_instance_valid(vehicle_node):
		return false
	unregister_vehicle_audio(vehicle_id)
	var engine := AudioStreamPlayer3D.new()
	engine.name = "VehicleEngineAudio"
	engine.stream = engine_stream if engine_stream != null else default_engine_stream
	engine.volume_db = linear_to_db(maxf(0.001, engine_volume))
	engine.max_distance = audio_max_distance
	engine.unit_size = 8.0
	vehicle_node.add_child(engine)
	var skid := AudioStreamPlayer3D.new()
	skid.name = "VehicleTireSkidAudio"
	skid.stream = skid_stream if skid_stream != null else default_tire_skid_stream
	skid.volume_db = linear_to_db(maxf(0.001, skid_volume))
	skid.max_distance = audio_max_distance * 0.75
	skid.unit_size = 6.0
	vehicle_node.add_child(skid)
	_vehicles[vehicle_id] = {
		"node": weakref(vehicle_node), "engine": engine, "skid": skid,
		"speed": 0.0, "throttle": 0.0, "skid_amount": 0.0,
		"health_ratio": 1.0, "wrecked": false
	}
	return true

func unregister_vehicle_audio(vehicle_id: String) -> void:
	var state: Variant = _vehicles.get(vehicle_id)
	if state is Dictionary:
		for key in ["engine", "skid"]:
			var player: Variant = state.get(key)
			if is_instance_valid(player):
				player.stop()
				player.queue_free()
	_vehicles.erase(vehicle_id)

## Feed authoritative/replicated kinematics each physics tick; values are presentation-only.
func update_vehicle_audio(vehicle_id: String, speed_mps: float, throttle: float,
		skid_amount: float = 0.0, health_ratio: float = 1.0) -> void:
	if not _vehicles.has(vehicle_id):
		return
	var state: Dictionary = _vehicles[vehicle_id]
	if state.wrecked:
		return
	state.speed = maxf(0.0, speed_mps) if is_finite(speed_mps) else 0.0
	state.throttle = clampf(throttle, 0.0, 1.0) if is_finite(throttle) else 0.0
	state.skid_amount = clampf(skid_amount, 0.0, 1.0) if is_finite(skid_amount) else 0.0
	state.health_ratio = clampf(health_ratio, 0.0, 1.0) if is_finite(health_ratio) else 1.0
	var engine: AudioStreamPlayer3D = state.engine
	var skid: AudioStreamPlayer3D = state.skid
	var moving_or_throttled := state.speed > 0.35 or state.throttle > 0.04
	if engine.stream != null and moving_or_throttled:
		if not engine.playing:
			engine.play()
		var speed_factor := clampf(state.speed / MAX_ENGINE_SPEED, 0.0, 1.0)
		engine.pitch_scale = clampf(MIN_ENGINE_PITCH + speed_factor * 0.72 + state.throttle * 0.18, MIN_ENGINE_PITCH, MAX_ENGINE_PITCH)
		engine.volume_db = linear_to_db(maxf(0.001, engine_volume * (0.48 + state.throttle * 0.52) * (0.55 + state.health_ratio * 0.45)))
	elif engine.playing:
		engine.stop()
	var skid_active := state.skid_amount > 0.12 and state.speed > 2.0 and skid.stream != null
	if skid_active:
		if not skid.playing:
			skid.play()
		skid.volume_db = linear_to_db(maxf(0.001, skid_volume * state.skid_amount))
		skid.pitch_scale = clampf(0.85 + state.speed / 70.0, 0.8, 1.35)
	elif skid.playing:
		skid.stop()
	vehicle_audio_state_changed.emit(vehicle_id, engine.playing, skid_active)

## Invoke from the local collision presentation callback, never to apply damage.
func present_vehicle_collision(vehicle_id: String, impact_speed: float, world_position: Vector3) -> void:
	if not is_finite(impact_speed) or impact_speed < 2.5 or _collision_voice_count >= MAX_COLLISION_VOICES:
		return
	var now := Time.get_ticks_msec()
	if now - int(_last_collision_ms.get(vehicle_id, -100000)) < int(COLLISION_COOLDOWN * 1000.0):
		return
	_last_collision_ms[vehicle_id] = now
	if default_collision_stream == null:
		return
	var player := AudioStreamPlayer3D.new()
	player.stream = default_collision_stream
	player.volume_db = linear_to_db(maxf(0.001, collision_volume * clampf(impact_speed / 18.0, 0.2, 1.0)))
	player.pitch_scale = clampf(1.12 - impact_speed / 100.0, 0.72, 1.08)
	player.max_distance = audio_max_distance
	player.unit_size = 7.0
	add_child(player)
	player.global_position = world_position
	_collision_voice_count += 1
	player.finished.connect(_on_collision_voice_finished.bind(player))
	player.play()

func _on_collision_voice_finished(player: AudioStreamPlayer3D) -> void:
	_collision_voice_count = maxi(0, _collision_voice_count - 1)
	if is_instance_valid(player):
		player.queue_free()

func _on_vehicle_wreck_created(vehicle_id: String) -> void:
	if _vehicles.has(vehicle_id):
		var state: Dictionary = _vehicles[vehicle_id]
		state.wrecked = true
		var engine: AudioStreamPlayer3D = state.engine
		var skid: AudioStreamPlayer3D = state.skid
		engine.stop()
		skid.stop()
		vehicle_audio_state_changed.emit(vehicle_id, false, false)

func _on_vehicle_damaged(vehicle_id: String, health: float, _hit_zone: String) -> void:
	if _vehicles.has(vehicle_id):
		var state: Dictionary = _vehicles[vehicle_id]
		state.health_ratio = clampf(health, 0.0, 1.0)
