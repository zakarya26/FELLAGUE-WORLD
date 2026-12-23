extends Node

## Lightweight client/server presentation adapter for vehicle combat effects.
## Gameplay damage remains exclusively in authoritative combat services.

signal camera_shake_requested(world_position: Vector3, strength: float)
signal vehicle_fire_visual_changed(vehicle_id: String, active: bool)

const MAX_EXPLOSION_POOL := 8
const MAX_ACTIVE_FUEL_FIRES := 64
const EXPLOSION_LIFETIME := 1.35
const FIRE_LIFETIME := 1.1

@export var explosion_audio: AudioStream
@export var fuel_fire_audio: AudioStream
@export_range(0.0, 1.0, 0.05) var explosion_volume := 0.8
@export_range(0.0, 1.0, 0.05) var fuel_fire_volume := 0.35

var _explosion_pool: Array[Node3D] = []
var _fuel_fire_nodes: Dictionary = {}
var _fuel_audio_nodes: Dictionary = {}
var _vehicle_nodes: Dictionary = {}

func _ready() -> void:
	if not VehicleReplication.vehicle_explosion_presented.is_connected(_on_explosion_presented):
		VehicleReplication.vehicle_explosion_presented.connect(_on_explosion_presented)
	if not VehicleReplication.vehicle_fuel_leak_changed.is_connected(_on_fuel_leak_changed):
		VehicleReplication.vehicle_fuel_leak_changed.connect(_on_fuel_leak_changed)
	for index in range(MAX_EXPLOSION_POOL):
		var effect := _make_explosion_effect()
		add_child(effect)
		effect.visible = false
		_explosion_pool.append(effect)

## Called by vehicle spawning code on each peer after the local replica is ready.
func register_vehicle_visual(vehicle_id: String, vehicle_node: Node3D) -> void:
	if vehicle_id.is_empty() or not is_instance_valid(vehicle_node):
		return
	_vehicle_nodes[vehicle_id] = weakref(vehicle_node)

func unregister_vehicle_visual(vehicle_id: String) -> void:
	_stop_fuel_fire(vehicle_id)
	_vehicle_nodes.erase(vehicle_id)

func _on_explosion_presented(event_id: String, vehicle_id: String, world_position: Vector3, radius: float, intensity: float) -> void:
	if event_id.is_empty() or not is_finite(radius) or not is_finite(intensity):
		return
	var effect := _acquire_explosion_effect()
	if effect != null:
		effect.global_position = world_position
		effect.visible = true
		var particles := effect.get_node_or_null("Burst") as CPUParticles3D
		if particles != null:
			var particle_material := particles.process_material as ParticleProcessMaterial
			if particle_material != null:
				particle_material.emission_sphere_radius = maxf(0.2, radius * 0.12)
			particles.amount = clampi(int(24.0 + radius * 2.0), 24, 64)
			particles.initial_velocity_min = 3.0 + 5.0 * intensity
			particles.initial_velocity_max = 7.0 + 9.0 * intensity
			particles.restart()
			particles.emitting = true
		var smoke := effect.get_node_or_null("Smoke") as CPUParticles3D
		if smoke != null:
			smoke.restart()
			smoke.emitting = true
		_play_3d_audio(explosion_audio, world_position, explosion_volume)
		camera_shake_requested.emit(world_position, clampf(intensity, 0.0, 1.0))

func _on_fuel_leak_changed(vehicle_id: String, leaking: bool, _fuel_level: float) -> void:
	if leaking:
		_start_fuel_fire(vehicle_id)
	else:
		_stop_fuel_fire(vehicle_id)

func _start_fuel_fire(vehicle_id: String) -> void:
	if _fuel_fire_nodes.has(vehicle_id) or _fuel_fire_nodes.size() >= MAX_ACTIVE_FUEL_FIRES:
		return
	var vehicle_ref: Variant = _vehicle_nodes.get(vehicle_id)
	if vehicle_ref == null:
		return
	var vehicle: Node3D = vehicle_ref.get_ref()
	if not is_instance_valid(vehicle):
		_vehicle_nodes.erase(vehicle_id)
		return
	var fire := CPUParticles3D.new()
	fire.name = "FuelLeakFire"
	_configure_particle_visual(fire, Color(1.0, 0.42, 0.08, 0.9), Vector2(0.32, 0.32))
	fire.amount = 12
	fire.lifetime = FIRE_LIFETIME
	fire.emitting = true
	fire.explosiveness = 0.0
	fire.direction = Vector3.UP
	fire.spread = 28.0
	fire.gravity = Vector3(0.0, 1.8, 0.0)
	fire.initial_velocity_min = 0.25
	fire.initial_velocity_max = 1.2
	fire.scale_amount_min = 0.12
	fire.scale_amount_max = 0.3
	var material := ParticleProcessMaterial.new()
	material.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	material.emission_sphere_radius = 0.22
	fire.process_material = material
	vehicle.add_child(fire)
	_fuel_fire_nodes[vehicle_id] = fire
	var audio := AudioStreamPlayer3D.new()
	audio.name = "FuelLeakAudio"
	audio.stream = fuel_fire_audio
	audio.volume_db = linear_to_db(maxf(0.001, fuel_fire_volume))
	if fuel_fire_audio != null:
		vehicle.add_child(audio)
		audio.play()
		_fuel_audio_nodes[vehicle_id] = audio
	vehicle_fire_visual_changed.emit(vehicle_id, true)

func _stop_fuel_fire(vehicle_id: String) -> void:
	var fire: Variant = _fuel_fire_nodes.get(vehicle_id)
	if is_instance_valid(fire):
		fire.queue_free()
	_fuel_fire_nodes.erase(vehicle_id)
	var audio: Variant = _fuel_audio_nodes.get(vehicle_id)
	if is_instance_valid(audio):
		audio.stop()
		audio.queue_free()
	_fuel_audio_nodes.erase(vehicle_id)
	vehicle_fire_visual_changed.emit(vehicle_id, false)

func _make_explosion_effect() -> Node3D:
	var root := Node3D.new()
	root.name = "PooledVehicleExplosion"
	var burst := CPUParticles3D.new()
	burst.name = "Burst"
	_configure_particle_visual(burst, Color(1.0, 0.58, 0.2, 0.95), Vector2(0.42, 0.42))
	burst.one_shot = true
	burst.explosiveness = 1.0
	burst.lifetime = EXPLOSION_LIFETIME
	burst.amount = 48
	burst.emitting = false
	burst.direction = Vector3.UP
	burst.spread = 180.0
	burst.gravity = Vector3(0.0, -3.0, 0.0)
	burst.initial_velocity_min = 4.0
	burst.initial_velocity_max = 12.0
	burst.scale_amount_min = 0.12
	burst.scale_amount_max = 0.45
	var burst_material := ParticleProcessMaterial.new()
	burst_material.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	burst_material.emission_sphere_radius = 0.35
	burst.process_material = burst_material
	root.add_child(burst)
	var smoke := CPUParticles3D.new()
	smoke.name = "Smoke"
	_configure_particle_visual(smoke, Color(0.16, 0.17, 0.18, 0.58), Vector2(0.9, 0.9))
	smoke.one_shot = true
	smoke.explosiveness = 0.35
	smoke.lifetime = 2.4
	smoke.amount = 28
	smoke.emitting = false
	smoke.direction = Vector3.UP
	smoke.spread = 38.0
	smoke.gravity = Vector3(0.0, 0.8, 0.0)
	smoke.initial_velocity_min = 0.6
	smoke.initial_velocity_max = 2.2
	smoke.scale_amount_min = 0.35
	smoke.scale_amount_max = 1.0
	var smoke_material := ParticleProcessMaterial.new()
	smoke_material.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	smoke_material.emission_sphere_radius = 0.3
	smoke.process_material = smoke_material
	root.add_child(smoke)
	return root

func _acquire_explosion_effect() -> Node3D:
	for effect in _explosion_pool:
		var burst := effect.get_node_or_null("Burst") as CPUParticles3D
		if burst != null and not burst.emitting:
			effect.visible = true
			return effect
	return null

func _play_3d_audio(stream: AudioStream, world_position: Vector3, volume: float) -> void:
	if stream == null:
		return
	var player := AudioStreamPlayer3D.new()
	player.stream = stream
	player.volume_db = linear_to_db(maxf(0.001, volume))
	player.max_distance = 90.0
	add_child(player)
	player.global_position = world_position
	player.finished.connect(player.queue_free)
	player.play()

func _configure_particle_visual(particles: CPUParticles3D, tint: Color, quad_size: Vector2) -> void:
	var quad := QuadMesh.new()
	quad.size = quad_size
	particles.mesh = quad
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.albedo_color = tint
	quad.material = material
