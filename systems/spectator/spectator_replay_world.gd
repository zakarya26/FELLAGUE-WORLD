extends Node3D
class_name FellagueSpectatorReplayWorld

## Reconstructs ONLY server-approved public actor transforms. It is not a live game world.
## The gateway must omit hidden opponents and any actor not currently visible to spectators.

const MAX_ACTORS := 64
const WORLD_LIMIT := 100000.0
const MAP_HALF_EXTENT := 6000.0
const FOLLOW_DISTANCE := 8.0
const FOLLOW_HEIGHT := 3.2
const CINEMATIC_MIN_DISTANCE := 11.0
const CINEMATIC_MAX_DISTANCE := 34.0
const CINEMATIC_DISTANCE_PER_METER := 0.72
const CAMERA_ZOOM_MIN := 5.0
const CAMERA_ZOOM_MAX := 90.0
const CAMERA_ZOOM_STEP := 2.5

var _actors: Dictionary = {}
var _actor_order: Array[String] = []
var _follow_id := ""
var _camera_mode := "follow"
var _yaw := 0.0
var _pitch := -0.18
var _camera: Camera3D
var _camera_pivot: Node3D
var _dragging := false
var _last_pointer := Vector2.ZERO
var _target_position := Vector3.ZERO
var _has_target := false
var _actor_priority: Dictionary = {}
var _director_elapsed := 0.0
var _director_enabled := false
var _cinematic_focus := Vector3.ZERO
var _performance_profile := "balanced"
var _process_accumulator := 0.0
var _process_interval := 0.0
var _camera_zoom := FOLLOW_DISTANCE
var _free_anchor := Vector3.ZERO
var _camera_preset := "follow"

func _ready() -> void:
	_build_stage()

func _build_stage() -> void:
	var environment := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = ProceduralSkyMaterial.new()
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.55, 0.65, 0.78)
	env.ambient_light_energy = 0.8
	environment.environment = env
	add_child(environment)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48.0, -28.0, 0.0)
	add_child(sun)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(240.0, 240.0)
	ground.mesh = plane
	var ground_material := StandardMaterial3D.new()
	ground_material.albedo_color = Color(0.58, 0.68, 0.72)
	ground_material.roughness = 1.0
	ground.material_override = ground_material
	add_child(ground)
	var pivot := Node3D.new()
	pivot.name = "SpectatorCameraPivot"
	add_child(pivot)
	_camera_pivot = pivot
	_camera = Camera3D.new()
	_camera.position = Vector3(0.0, FOLLOW_HEIGHT, FOLLOW_DISTANCE)
	_camera.fov = 62.0
	pivot.add_child(_camera)
	_camera.current = true

func set_performance_profile(profile: String) -> void:
	if profile not in ["balanced", "data_saver"]:
		return
	_performance_profile = profile
	_process_interval = 0.0 if profile == "balanced" else 1.0 / 24.0

func apply_public_snapshot(public_actors: Array) -> void:
	## Expected actor: {actor_id, position:[x,y,z], yaw_degrees, label?}
	## Snapshot data is display-only; the server remains authoritative for gameplay.
	var accepted := 0
	var seen: Dictionary = {}
	for raw: Variant in public_actors:
		if accepted >= MAX_ACTORS:
			break
		if not raw is Dictionary:
			continue
		var actor: Dictionary = raw
		var actor_id := str(actor.get("actor_id", ""))
		var coords: Variant = actor.get("position", [])
		if actor_id.is_empty() or actor_id.length() > 80 or not coords is Array or coords.size() != 3:
			continue
		var x := float(coords[0])
		var y := float(coords[1])
		var z := float(coords[2])
		if not is_finite(x) or not is_finite(y) or not is_finite(z):
			continue
		if absf(x) > WORLD_LIMIT or absf(y) > WORLD_LIMIT or absf(z) > WORLD_LIMIT:
			continue
		var node := _get_or_create_actor(actor_id, str(actor.get("label", "Player")))
		if node == null:
			continue
		node.visible = true
		node.position = Vector3(x, y, z)
		node.rotation.y = deg_to_rad(clampf(float(actor.get("yaw_degrees", 0.0)), -36000.0, 36000.0))
		seen[actor_id] = true
		_actor_priority[actor_id] = clampf(float(actor.get("spectator_priority", 0.0)), 0.0, 100.0)
		accepted += 1
	for existing_id: String in _actor_order.duplicate():
		if not seen.has(existing_id):
			var stale: Node3D = _actors[existing_id]
			stale.queue_free()
			_actors.erase(existing_id)
			_actor_priority.erase(existing_id)
			_actor_order.erase(existing_id)
	if not _follow_id.is_empty() and not _actors.has(_follow_id):
		_follow_id = ""
	if _follow_id.is_empty() and not _actor_order.is_empty():
		_follow_id = _actor_order[0]
	if not _follow_id.is_empty() and _actors.has(_follow_id):
		_target_position = (_actors[_follow_id] as Node3D).position
		_has_target = true
	# Do not retarget on every network snapshot: the director owns its bounded
	# cut interval, preventing camera flicker when priorities fluctuate.
	if _director_enabled and (_follow_id.is_empty() or not _actors.has(_follow_id)):
		_director_select_focus()

func _get_or_create_actor(actor_id: String, display_name: String) -> Node3D:
	if _actors.has(actor_id):
		return _actors[actor_id] as Node3D
	if _actors.size() >= MAX_ACTORS:
		return null
	var root := Node3D.new()
	root.name = "PublicActor_%d" % absi(actor_id.hash())
	var body := MeshInstance3D.new()
	var capsule := CapsuleMesh.new()
	capsule.radius = 0.42
	capsule.height = 1.8
	body.mesh = capsule
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.18, 0.42, 0.68)
	material.roughness = 0.8
	body.material_override = material
	body.position.y = 0.9
	root.add_child(body)
	var label := Label3D.new()
	label.text = display_name.substr(0, 24)
	label.position.y = 2.1
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.font_size = 28
	root.add_child(label)
	add_child(root)
	_actors[actor_id] = root
	_actor_order.append(actor_id)
	return root

func follow_next_actor() -> String:
	if _actor_order.is_empty():
		return ""
	var index := _actor_order.find(_follow_id)
	index = (index + 1) % _actor_order.size()
	_follow_id = _actor_order[index]
	_camera_mode = "follow"
	return _follow_id

func set_follow_actor(actor_id: String) -> bool:
	## A spectator may follow only an actor present in the latest approved public snapshot.
	if not _actors.has(actor_id):
		return false
	_follow_id = actor_id
	_target_position = (_actors[actor_id] as Node3D).position
	_has_target = true
	_camera_mode = "follow"
	_camera_preset = "follow"
	_director_enabled = false
	return true

func get_public_actor_ids() -> Array[String]:
	return _actor_order.duplicate()

func set_camera_preset(preset: String) -> bool:
	if preset not in ["follow", "free", "overhead", "broadcast", "cinematic"]:
		return false
	_camera_preset = preset
	_director_enabled = preset == "cinematic"
	_camera_mode = "cinematic" if preset == "cinematic" else ("follow" if preset == "follow" else "free")
	_director_elapsed = 0.0
	if preset == "follow":
		_camera_zoom = FOLLOW_DISTANCE
		_camera.position = Vector3(0.0, FOLLOW_HEIGHT, _camera_zoom)
		_camera.rotation = Vector3.ZERO
	elif preset == "free":
		_free_anchor = _camera_pivot.position
	elif preset == "overhead":
		_camera_zoom = clampf(_camera_zoom, 24.0, CAMERA_ZOOM_MAX)
		_camera.position = Vector3(0.0, _camera_zoom, 0.1)
		_camera.rotation = Vector3(-PI * 0.5, 0.0, 0.0)
	elif preset == "broadcast":
		_camera_zoom = clampf(_camera_zoom, 18.0, 55.0)
		_camera.position = Vector3(0.0, _camera_zoom * 0.42, _camera_zoom)
		_camera.rotation = Vector3(-0.16, 0.0, 0.0)
	if preset == "cinematic":
		_director_select_focus()
	return true

func adjust_camera_zoom(direction: float) -> void:
	if is_zero_approx(direction):
		return
	_camera_zoom = clampf(_camera_zoom + signf(direction) * CAMERA_ZOOM_STEP, CAMERA_ZOOM_MIN, CAMERA_ZOOM_MAX)
	if _camera_preset == "overhead":
		_camera.position = Vector3(0.0, _camera_zoom, 0.1)
	elif _camera_preset == "broadcast":
		_camera.position = Vector3(0.0, _camera_zoom * 0.42, _camera_zoom)
	else:
		_camera.position = Vector3(0.0, FOLLOW_HEIGHT, _camera_zoom)

func set_camera_mode(mode: String) -> void:
	if mode in ["follow", "free", "cinematic"]:
		_camera_mode = mode
		_director_enabled = mode == "cinematic"
		_director_elapsed = 0.0
		if mode == "follow" or mode == "free":
			_camera.position = Vector3(0.0, FOLLOW_HEIGHT, FOLLOW_DISTANCE)
		if _director_enabled:
			_director_select_focus()

func get_public_map_points() -> Array[Vector2]:
	## Returns only already-approved public actors, normalized to the replay map bounds.
	var points: Array[Vector2] = []
	for actor_id: String in _actor_order:
		if not _actors.has(actor_id):
			continue
		var position: Vector3 = (_actors[actor_id] as Node3D).position
		points.append(Vector2(clampf(position.x / MAP_HALF_EXTENT, -1.0, 1.0), clampf(position.z / MAP_HALF_EXTENT, -1.0, 1.0)))
	return points

func _director_select_focus() -> void:
	if _actor_order.is_empty():
		return
	var selected := _follow_id
	var best_priority := -1.0
	for actor_id: String in _actor_order:
		var priority := float(_actor_priority.get(actor_id, 0.0))
		if priority > best_priority:
			best_priority = priority
			selected = actor_id
	# Hysteresis: retain the current shot unless another public actor is
	# meaningfully more interesting. This avoids cuts caused by tiny score noise.
	if not _follow_id.is_empty() and _actors.has(_follow_id):
		var current_priority := float(_actor_priority.get(_follow_id, 0.0))
		if best_priority - current_priority < 8.0:
			selected = _follow_id
	if not selected.is_empty() and _actors.has(selected):
		_follow_id = selected
		_target_position = (_actors[selected] as Node3D).position
		_has_target = true

func get_camera_mode() -> String:
	return _camera_mode

func _process(delta: float) -> void:
	if _process_interval > 0.0:
		_process_accumulator += delta
		if _process_accumulator < _process_interval:
			return
		delta = _process_accumulator
		_process_accumulator = 0.0
	if not is_instance_valid(_camera_pivot) or not is_instance_valid(_camera):
		return
	if _camera_mode == "follow" and _has_target:
		_camera_pivot.position = _camera_pivot.position.lerp(_target_position, clampf(delta * 5.0, 0.0, 1.0))
	elif _camera_mode == "cinematic" and _has_target:
		_director_elapsed += delta
		var shot_distance := CINEMATIC_MIN_DISTANCE
		if _actor_order.size() > 1:
			var focus_position := (_actors[_follow_id] as Node3D).position
			var second_id := _second_priority_actor(_follow_id)
			if not second_id.is_empty():
				var second_position := (_actors[second_id] as Node3D).position
				var separation := focus_position.distance_to(second_position)
				_cinematic_focus = focus_position.lerp(second_position, 0.5)
				# Widen only enough to keep both public actors in frame.
				shot_distance = clampf(CINEMATIC_MIN_DISTANCE + separation * CINEMATIC_DISTANCE_PER_METER, CINEMATIC_MIN_DISTANCE, CINEMATIC_MAX_DISTANCE)
			else:
				_cinematic_focus = focus_position
		else:
			_cinematic_focus = _target_position
		_camera_pivot.position = _camera_pivot.position.lerp(_cinematic_focus, clampf(delta * 2.8, 0.0, 1.0))
		var desired_camera := Vector3(0.0, shot_distance * 0.30, shot_distance)
		_camera.position = _camera.position.lerp(desired_camera, clampf(delta * 1.5, 0.0, 1.0))
		if _director_elapsed >= 8.0:
			_director_elapsed = 0.0
			_director_select_focus()
	_camera_pivot.rotation.y = lerp_angle(_camera_pivot.rotation.y, _yaw, clampf(delta * 8.0, 0.0, 1.0))
	_camera_pivot.rotation.x = lerpf(_camera_pivot.rotation.x, _pitch, clampf(delta * 8.0, 0.0, 1.0))

func handle_viewport_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_dragging = event.pressed
			_last_pointer = event.position
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_UP:
			adjust_camera_zoom(-1.0)
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			adjust_camera_zoom(1.0)
	elif event is InputEventScreenTouch:
		_dragging = event.pressed
		_last_pointer = event.position
	elif event is InputEventMouseMotion and _dragging:
		_orbit(event.position - _last_pointer)
		_last_pointer = event.position
	elif event is InputEventScreenDrag and _dragging:
		_orbit(event.position - _last_pointer)
		_last_pointer = event.position

func _second_priority_actor(exclude_id: String) -> String:
	var selected := ""
	var best_priority := -1.0
	for actor_id: String in _actor_order:
		if actor_id == exclude_id:
			continue
		var priority := float(_actor_priority.get(actor_id, 0.0))
		if priority > best_priority:
			best_priority = priority
			selected = actor_id
	return selected

func _orbit(delta: Vector2) -> void:
	_yaw -= delta.x * 0.006
	_pitch = clampf(_pitch - delta.y * 0.004, -1.05, 0.35)
	if _camera_mode == "free":
		_camera_pivot.rotation.y = _yaw
		_camera_pivot.rotation.x = _pitch
