extends Node3D

## FELLAGUE WORLD match: plane -> free fall -> parachute -> fight across the 25-zone map
## while the safe zone shrinks.

const Settings = preload("res://systems/optimization/settings.gd")
const World = preload("res://systems/world/world_manager/world.gd")
const MapData = preload("res://systems/world/world_generation/map_data.gd")
const TouchControls = preload("res://systems/controls/mobile/touch_controls.gd")
const Weapons = preload("res://systems/combat/weapons/weapons.gd")
const PLANE: PackedScene = preload("res://assets/vehicles/plane.glb")
const LOOT_MODELS := {
	"medkit": preload("res://assets/environment/props/medkit.glb"), "ammo_box": preload("res://assets/environment/props/ammo_box.glb"),
	"heatpack": preload("res://assets/environment/props/heatpack.glb"),
	"backpack1": preload("res://assets/equipment/backpack_small.glb"), "backpack2": preload("res://assets/equipment/backpack_large.glb"),
}
const MAX_MEDKITS := 4
const MEDKIT_HEAL := 45.0
const HEAL_COOLDOWN := 1.5
const LOOT_NAMES := {"medkit": "علاج", "ammo_box": "ذخيرة", "heatpack": "مدفأة", "backpack1": "حقيبة ظهر صغيرة", "backpack2": "حقيبة ظهر كبيرة"}
const NETWORK_LOOT_MODELS := {
	"rifle": preload("res://assets/weapons/rifle.glb"),
	"pistol": preload("res://assets/weapons/pistol.glb"),
	"shotgun": preload("res://assets/weapons/shotgun.glb"),
	"smg": preload("res://assets/weapons/smg.glb"),
	"sniper": preload("res://assets/weapons/sniper.glb"),
	"backpack_small": preload("res://assets/equipment/backpack_small.glb"),
	"backpack_large": preload("res://assets/equipment/backpack_large.glb"),
	"rifle_ammo": preload("res://assets/environment/props/ammo_box.glb"),
	"pistol_ammo": preload("res://assets/environment/props/ammo_box.glb"),
	"shotgun_shells": preload("res://assets/environment/props/ammo_box.glb"),
	"medkit": preload("res://assets/environment/props/medkit.glb"),
	"heat_injector": preload("res://assets/environment/props/heatpack.glb"),
	"rare_key": preload("res://assets/environment/props/ammo_box.glb"),
	"mech_interference_key": preload("res://assets/environment/props/ammo_box.glb")
}
const NETWORK_LOOT_NAMES := {
	"rifle": "بندقية", "pistol": "مسدس", "shotgun": "بندقية صيد", "smg": "رشاش", "sniper": "قناصة",
	"backpack_small": "حقيبة صغيرة", "backpack_large": "حقيبة كبيرة", "rifle_ammo": "ذخيرة بندقية",
	"pistol_ammo": "ذخيرة مسدس", "shotgun_shells": "خراطيش", "medkit": "علاج",
	"heat_injector": "حقنة حرارية", "rare_key": "مفتاح نادر", "mech_interference_key": "مفتاح تشويش"
}
## [radius after shrinking, hold seconds, shrink seconds, damage per second]
const INITIAL_ZONE_RADIUS := 9000.0 # Starts beyond the 12 km world boundary.
const ZONE_CENTER_SHIFT_FACTOR := 0.18
const ZONE_CENTER_SHIFT_LIMIT := 1100.0
## [radius after movement, stationary wait seconds, movement seconds, damage per second]
const PHASES := [[7000.0, 150.0, 150.0, 2.0], [4500.0, 45.0, 90.0, 4.0], [2600.0, 35.0, 75.0, 6.0], [1300.0, 25.0, 60.0, 9.0], [500.0, 15.0, 45.0, 14.0]]
const BOT_SQUAD_COUNT := 15 # 59 bots form fifteen small squads, not four oversized teams.
const BOT_SQUAD_RADIUS := 280.0
const BOT_ENEMY_SCAN_RANGE := 260.0
const PLANE_HEIGHT := 340.0
const PLANE_SPEED := 130.0
const PLANE_EDGE_MARGIN := 300.0

## One human player plus 59 AI fighters = 60 participants total.
@export_range(59, 59) var bot_count: int = 59

var player: Actor
var bots: Array[Actor] = []
var remote_players: Dictionary = {}
var _network_loot_visuals: Dictionary = {}
var _network_pickup_last_request: Dictionary = {}
var _network_state_timer: float = 0.0
var controls: TouchControls
var camera: Camera3D
var _interior_visibility_timer: float = 0.0
var pivot: Node3D
var arm: SpringArm3D
var zone_ring: MeshInstance3D
var world: World
var snow: CPUParticles3D
var ground_snow: CPUParticles3D
var environment: Environment
var plane: Node3D

var _quality: int = 1
var _sensitivity: float = 1.0
var _time: float = 0.0
var _yaw: float = 0.0
var _pitch: float = -0.15
var _aim: bool = false
var _over: bool = false
var _heal_cd: float = 0.0
var _result: String = ""
var _auto_run: bool = false
var _target: bool = false
var _map_open: bool = false
var _action: Dictionary = {}
var _prints: Array[MeshInstance3D] = []
var _print_index: int = 0
var _last_print: Vector3
var _goals: Dictionary = {}
var _stream_timer: float = 0.0
var _bot_ai_accumulator: float = 0.0
var _bot_ai_cursor: int = 0
var _climate_update_timer: float = 0.0
var _climate_elapsed: float = 0.0
var _shadow_update_timer: float = 0.0
var _footprint_update_timer: float = 0.0
var _label_timer: float = 0.0
var _current_zone: int = 0
var _banner: String = ""
var _banner_time: float = 0.0
var _fog_target: float = 0.005
var _weather_change_timer: float = 0.0
var _wind_direction: Vector2 = Vector2(0.948683, 0.316228)
var _wind_target: Vector2 = Vector2(0.948683, 0.316228)
var _wind_strength: float = 1.0
var _wind_target_strength: float = 1.0
var _plane_from: Vector2
var _plane_to: Vector2
var _plane_t: float = 0.0
var _plane_cruise_height: float = PLANE_HEIGHT
var _circles: Array = []            # [center, radius] per phase, index 0 = whole map
var _bot_plan: Dictionary = {}
var _lake_exposure: Dictionary = {} # actor -> seconds on unstable lake ice
var _lake_warning_active: bool = false
var _world_loading: bool = true
var _loading_overlay: Control
var _loading_bar: ProgressBar
var _loading_text: Label
var _clouds: Array[MeshInstance3D] = []
var _fighter_shadows: Dictionary = {} # Actor -> ground-projected shadow
var _performance_sample_timer: float = 0.0
var _performance_low_samples: int = 0
var _performance_high_samples: int = 0
var _adaptive_render_scale: float = 1.0
var _spectator_panel: PanelContainer
var _spectator_label: Label
var _spectator_peer_id: int = 0
var _spectator_candidate_ids: Array[int] = []
var _spectator_cursor: int = 0
var _elimination_feed: Label
var _elimination_feed_lines: Array[String] = []
var _replicated_safe_zone: Dictionary = {}
var _weapon_audio_cooldown: float = 0.0
var _footstep_audio_cooldown: float = 0.0
var _last_safe_zone_status: String = ""

func _ready() -> void:
	randomize()
	if not NetSession.safe_zone_snapshot_received.is_connected(_on_safe_zone_snapshot):
		NetSession.safe_zone_snapshot_received.connect(_on_safe_zone_snapshot)
	# Offline training owns local AI. In online matches all bots are simulated by
	# the dedicated server and arrive through authoritative state replication.
	if NetSession.connected and NetSession.match_started:
		bot_count = 0
	else:
		bot_count = 59
	_environment()
	world = World.new()
	world.setup(_quality)
	add_child(world)
	player = _spawn(Vector3(0, PLANE_HEIGHT, 0), Color(0.12, 0.2, 0.09))
	player.net_id = multiplayer.get_unique_id() if NetSession.connected else 1
	var human_count := NetSession.human_peer_ids.size() if NetSession.connected and NetSession.match_started else 1
	var local_index := NetSession.human_peer_ids.find(player.net_id) if NetSession.connected and NetSession.match_started else 0
	player.team_id = floori(float(maxi(local_index, 0)) / 4.0)
	player.set_frozen(true)
	player.dropped.connect(func(id: String) -> void: _drop_loot(id, player.body.global_position + player.forward() * 0.8))
	if NetSession.connected and not NetSession.is_server:
		NetSession.player_inventory_changed.connect(_on_network_inventory_changed)
		NetSession.player_loadout_changed.connect(_on_network_loadout_changed)
		_on_network_inventory_changed(multiplayer.get_unique_id(), NetSession.get_client_inventory())
		_on_network_loadout_changed(multiplayer.get_unique_id(), NetSession.get_client_loadout(multiplayer.get_unique_id()))
	for i in bot_count:
		var bot := _spawn(Vector3(0, PLANE_HEIGHT, 0), Color.from_hsv(float(i) / bot_count, 0.65, 0.5))
		bot.damage_scale = 0.62
		bot.spread_scale = 1.65
		bot.net_id = 1000 + i
		bot.team_id = floori(float(human_count + i) / 4.0)
		bot.set_frozen(true)
		bot.dropped.connect(func(id: String) -> void: _drop_loot(id, bot.body.global_position + bot.forward() * 0.8))
		bots.append(bot)
		_bot_plan[bot] = {"jump": randf_range(3.0, 28.0), "target": MapData.center(MapData.zone_ids().pick_random()) + Vector2(randf_range(-50, 50), randf_range(-50, 50)),
			"weapon": ["ak", "smg", "shotgun", "pistol", "ak", "sniper", "smg"][i % 7], "state": "plane"}
	_camera()
	_hud()
	_circle_ring()
	_weather()
	_plan_zone()
	# Start the flight as soon as the world manager exists. Terrain collision and
	# regional landmarks continue building in the background during the flight.
	world.stream_around(Vector3(0, PLANE_HEIGHT, 0))
	_begin_match()
	if NetSession.connected and NetSession.match_started:
		if not NetSession.remote_states_changed.is_connected(_on_remote_states_changed):
			NetSession.remote_states_changed.connect(_on_remote_states_changed)
		if not GameplayReplication.remote_pose_updated.is_connected(_on_remote_pose_updated):
			GameplayReplication.remote_pose_updated.connect(_on_remote_pose_updated)
		if not GameplayReplication.remote_animation_state_updated.is_connected(_on_remote_animation_state_updated):
			GameplayReplication.remote_animation_state_updated.connect(_on_remote_animation_state_updated)
		if not NetSession.loot_state_changed.is_connected(_on_network_loot_changed):
			NetSession.loot_state_changed.connect(_on_network_loot_changed)
		if not NetSession.spectator_target_changed.is_connected(_on_spectator_target_changed):
			NetSession.spectator_target_changed.connect(_on_spectator_target_changed)
		if not NetSession.elimination_received.is_connected(_on_network_elimination_received):
			NetSession.elimination_received.connect(_on_network_elimination_received)
		_on_network_loot_changed(NetSession.get_server_loot_snapshot())

func _on_network_inventory_changed(peer_id: int, inventory: Dictionary) -> void:
	if player == null or peer_id != multiplayer.get_unique_id():
		return
	player.apply_network_inventory(inventory)
	var cached_loadout := NetSession.get_client_loadout(peer_id)
	if not cached_loadout.is_empty():
		player.apply_network_loadout(cached_loadout)

func _on_network_loadout_changed(peer_id: int, loadout: Dictionary) -> void:
	if player != null and peer_id == multiplayer.get_unique_id():
		player.apply_network_loadout(loadout)
		return
	var remote: Actor = remote_players.get(peer_id) as Actor
	if remote != null and is_instance_valid(remote):
		remote.apply_network_loadout(loadout)

func _on_network_loot_changed(snapshot: Dictionary) -> void:
	if not is_instance_valid(world):
		return
	var live_ids: Dictionary = {}
	for raw_id in snapshot:
		var loot_id := int(raw_id)
		var entry: Dictionary = snapshot[raw_id]
		var item_id := str(entry.get("id", ""))
		if not NETWORK_LOOT_MODELS.has(item_id):
			continue
		live_ids[loot_id] = true
		var visual: Node3D = _network_loot_visuals.get(loot_id) as Node3D
		if visual == null or not is_instance_valid(visual):
			visual = NETWORK_LOOT_MODELS[item_id].instantiate() as Node3D
			if visual == null:
				continue
			visual.name = "NetworkLoot_%d" % loot_id
			visual.set_meta("kind", item_id)
			visual.set_meta("network_loot_id", loot_id)
			visual.add_to_group("loot")
			world.add_child(visual)
			_network_loot_visuals[loot_id] = visual
		visual.global_position = entry.get("position", Vector3.ZERO)
		visual.set_meta("quantity", int(entry.get("quantity", 1)))
	for old_id in _network_loot_visuals.keys():
		if not live_ids.has(int(old_id)):
			var stale: Node3D = _network_loot_visuals[old_id] as Node3D
			if is_instance_valid(stale):
				stale.queue_free()
			_network_loot_visuals.erase(old_id)

func _request_network_loot_pickup(loot_id: int) -> void:
	var now := Time.get_ticks_msec()
	var previous := int(_network_pickup_last_request.get(loot_id, 0))
	if now - previous < 500:
		return
	_network_pickup_last_request[loot_id] = now
	NetSession.request_loot_pickup(loot_id)

func _spawn(at: Vector3, shirt: Color) -> Actor:
	var actor := Actor.new()
	add_child(actor)
	actor.setup(at, shirt)
	actor.ground_height = world.ground_height
	actor.died.connect(_on_died)
	if _quality < 2:
		var shadow := Settings.blob_shadow()
		add_child(shadow)
		var shadow_material := (shadow.mesh as PlaneMesh).material.duplicate() as StandardMaterial3D
		shadow.material_override = shadow_material
		_fighter_shadows[actor] = shadow
	return actor


func _on_remote_states_changed(states: Dictionary) -> void:
	for peer_key in states:
		var peer_id := int(peer_key)
		if peer_id == multiplayer.get_unique_id():
			continue
		var state: Dictionary = states[peer_key]
		var remote: Actor = remote_players.get(peer_id) as Actor
		if remote == null or not is_instance_valid(remote):
			var remote_color := Color(0.72, 0.48, 0.20) if bool(state.get("is_bot", false)) else Color(0.2, 0.48, 0.82)
			remote = _spawn(state["position"], remote_color)
			remote.net_id = peer_id
			remote.team_id = int(state.get("team_id", 0))
			if bool(state.get("is_bot", false)):
				remote.give_weapon("ak")
			else:
				var remote_loadout := NetSession.get_client_loadout(peer_id)
				if not remote_loadout.is_empty():
					remote.apply_network_loadout(remote_loadout)
			remote.set_physics_process(false)
			remote_players[peer_id] = remote
		remote.team_id = int(state.get("team_id", remote.team_id))
	_refresh_spectator_candidates()
	for peer_key in remote_players.keys():
		if not states.has(peer_key):
			var stale: Actor = remote_players[peer_key]
			if is_instance_valid(stale):
				stale.queue_free()
			remote_players.erase(peer_key)


func _on_remote_pose_updated(peer_id: int, position: Vector3, yaw: float, pitch: float, alive: bool) -> void:
	var remote: Actor = remote_players.get(peer_id) as Actor
	if remote == null or not is_instance_valid(remote):
		return
	remote.body.global_position = position
	remote.body.visual_rig.rotation.y = yaw
	remote.yaw = yaw
	remote.pitch = pitch
	remote.alive = alive
	remote.body.visible = true
	if not alive and remote._clip != &"Standing_Death_Forward":
		remote._one_shot(&"Standing_Death_Forward")

func _on_remote_animation_state_updated(peer_id: int, stance: int, aiming: bool, locomotion_state: int, horizontal_speed: float, vertical_speed: float) -> void:
	var remote: Actor = remote_players.get(peer_id) as Actor
	if remote == null or not is_instance_valid(remote):
		return
	remote.apply_network_animation_state(stance, aiming, locomotion_state, horizontal_speed, vertical_speed)

func _environment() -> void:
	_quality = clampi(Settings.read("quality", 0), 0, 2)
	_sensitivity = [0.65, 1.0, 1.5][clampi(Settings.read("sensitivity", 1), 0, 2)]
	Settings.apply_performance(get_viewport(), _quality)
	_adaptive_render_scale = [0.65, 0.8, 1.0][_quality]
	get_tree().quit_on_go_back = false
	environment = Settings.environment(_quality)
	var holder := WorldEnvironment.new()
	holder.environment = environment
	add_child(holder)
	add_child(Settings.sun(_quality))
	_build_cloud_layer()

## A camera-independent cloud layer. Clouds use unshaded, fixed-white materials so
## camera rotation, sun direction and weather never tint or replace their base colour.
func _build_cloud_layer() -> void:
	var cloud_mesh := SphereMesh.new()
	cloud_mesh.radius = 1.0
	cloud_mesh.height = 2.0
	cloud_mesh.radial_segments = 12
	cloud_mesh.rings = 6
	var cloud_material := StandardMaterial3D.new()
	cloud_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	cloud_material.albedo_color = Color(0.94, 0.975, 1.0, 0.84)
	cloud_material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	cloud_material.blend_mode = BaseMaterial3D.BLEND_MODE_MIX
	cloud_material.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	cloud_material.cull_mode = BaseMaterial3D.CULL_DISABLED
	cloud_mesh.material = cloud_material
	var count: int = int([10, 16, 22][_quality])
	for i in count:
		var cloud := MeshInstance3D.new()
		cloud.name = "PolarCloud_%02d" % i
		cloud.mesh = cloud_mesh
		cloud.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		cloud.position = Vector3(randf_range(-5700.0, 5700.0), randf_range(430.0, 650.0), randf_range(-5700.0, 5700.0))
		var width := randf_range(38.0, 78.0)
		cloud.scale = Vector3(width, randf_range(3.5, 7.0), width * randf_range(0.48, 0.78))
		cloud.set_meta("drift_speed", randf_range(1.2, 4.0) * (1.0 if i % 3 else 0.65))
		cloud.set_meta("drift_z", randf_range(-0.24, 0.24))
		add_child(cloud)
		_clouds.append(cloud)

func _process(delta: float) -> void:
	_update_adaptive_resolution(delta)
	# Weather motion is independent of player movement and camera orientation.
	for cloud: MeshInstance3D in _clouds:
		if not is_instance_valid(cloud):
			continue
		cloud.position.x += float(cloud.get_meta("drift_speed")) * delta
		cloud.position.z += float(cloud.get_meta("drift_z")) * delta
		if cloud.position.x > 6250.0:
			cloud.position.x = -6250.0
		if cloud.position.z > 6250.0:
			cloud.position.z = -6250.0
		elif cloud.position.z < -6250.0:
			cloud.position.z = 6250.0
	_interior_visibility_timer -= delta
	if _interior_visibility_timer <= 0.0:
		_interior_visibility_timer = 0.12
		_update_building_visibility()


## Adjust only the 3D render scale when sustained frame rate drops. UI resolution,
## gameplay simulation, physics and character movement remain unchanged.
func _update_adaptive_resolution(delta: float) -> void:
	_performance_sample_timer += delta
	if _performance_sample_timer < 2.5:
		return
	_performance_sample_timer = 0.0
	var fps := Engine.get_frames_per_second()
	if fps > 0 and fps < 42:
		_performance_low_samples += 1
		_performance_high_samples = 0
	elif fps >= 57:
		_performance_high_samples += 1
		_performance_low_samples = 0
	else:
		_performance_low_samples = 0
		_performance_high_samples = 0
	var minimum_scale: float = [0.52, 0.62, 0.72][_quality]
	var maximum_scale: float = [0.65, 0.8, 1.0][_quality]
	var changed := false
	if _performance_low_samples >= 2 and _adaptive_render_scale > minimum_scale:
		_adaptive_render_scale = maxf(minimum_scale, _adaptive_render_scale - 0.05)
		_performance_low_samples = 0
		changed = true
	elif _performance_high_samples >= 3 and _adaptive_render_scale < maximum_scale:
		_adaptive_render_scale = minf(maximum_scale, _adaptive_render_scale + 0.025)
		_performance_high_samples = 0
		changed = true
	if changed:
		get_viewport().scaling_3d_scale = _adaptive_render_scale

## Hide only the outside GLB shell while the player is inside a room. The
## procedural interior, cover and collision remain active, so the shoulder
## camera can see the fight instead of being blocked by the roof.
func _update_building_visibility() -> void:
	if player == null or not is_instance_valid(player.body):
		return
	var player_position := player.body.global_position
	for candidate in get_tree().get_nodes_in_group("enterable_buildings"):
		var building := candidate as Node3D
		if not is_instance_valid(building):
			continue
		var dimensions: Vector3 = building.get_meta("interior_size", Vector3.ZERO)
		if dimensions == Vector3.ZERO:
			continue
		var local_position := building.to_local(player_position)
		var inside := absf(local_position.x) < dimensions.x * 0.5 - 0.2 and absf(local_position.z) < dimensions.z * 0.5 - 0.2 and local_position.y > -0.5 and local_position.y < dimensions.y + 1.0
		var exterior: Array = building.get_meta("exterior_meshes", [])
		for visual_variant in exterior:
			var visual := visual_variant as MeshInstance3D
			if is_instance_valid(visual):
				visual.visible = not inside

func _update_fighter_shadows() -> void:
	for actor_variant: Variant in _fighter_shadows.keys():
		var actor := actor_variant as Actor
		var shadow := _fighter_shadows[actor_variant] as MeshInstance3D
		if not is_instance_valid(actor) or not is_instance_valid(shadow):
			_fighter_shadows.erase(actor_variant)
			continue
		var body_position := actor.body.global_position
		if actor != player and body_position.distance_squared_to(player.body.global_position) > 250.0 * 250.0:
			shadow.visible = false
			continue
		var floor_y: float = float(actor.ground_height.call(body_position.x, body_position.z)) if actor.ground_height.is_valid() else body_position.y
		var altitude := maxf(body_position.y - floor_y, 0.0)
		shadow.global_position = Vector3(body_position.x, floor_y + 0.045, body_position.z)
		var footprint := 1.0 + minf(altitude * 0.012, 0.65)
		shadow.scale = Vector3(footprint, 1.0, footprint)
		shadow.visible = actor.alive and actor.mode != Actor.Mode.PLANE and actor.body.visible
		var paint := shadow.material_override as StandardMaterial3D
		if paint != null:
			var tint: Color = paint.albedo_color
			tint.a = clampf(0.55 - altitude * 0.0045, 0.12, 0.55)
			paint.albedo_color = tint

func _notification(what: int) -> void:
	# Android back button: close the map, otherwise return to the lobby
	if what == NOTIFICATION_WM_GO_BACK_REQUEST:
		if _map_open:
			_map_open = false
		else:
			get_tree().change_scene_to_file("res://scenes/main/lobby.tscn")

func _camera() -> void:
	pivot = Node3D.new()
	add_child(pivot)
	arm = SpringArm3D.new()
	arm.spring_length = 3.0
	arm.collision_mask = 1
	pivot.add_child(arm)
	camera = Camera3D.new()
	camera.fov = 70.0
	camera.far = 9000.0
	camera.current = true
	arm.add_child(camera)

func _hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	controls = TouchControls.new()
	layer.add_child(controls)
	controls.pressed_button.connect(_on_button)
	_create_spectator_hud(layer)
	_loading_overlay = Control.new()
	_loading_overlay.name = "WorldLoadingOverlay"
	_loading_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	layer.add_child(_loading_overlay)
	var backdrop := ColorRect.new()
	backdrop.color = Color(0.025, 0.055, 0.085, 0.96)
	backdrop.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_loading_overlay.add_child(backdrop)
	var title := Label.new()
	title.text = "FELLAGUE WORLD  •  ANTARCTICA"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 30)
	title.anchor_left = 0.06
	title.anchor_right = 0.94
	title.anchor_top = 0.39
	title.anchor_bottom = 0.48
	_loading_overlay.add_child(title)
	_loading_bar = ProgressBar.new()
	_loading_bar.min_value = 0.0
	_loading_bar.max_value = 100.0
	_loading_bar.value = 0.0
	_loading_bar.show_percentage = false
	_loading_bar.anchor_left = 0.2
	_loading_bar.anchor_right = 0.8
	_loading_bar.anchor_top = 0.52
	_loading_bar.anchor_bottom = 0.57
	_loading_overlay.add_child(_loading_bar)
	_loading_text = Label.new()
	_loading_text.text = "جاري تجهيز مناطق أنتاركتيكا..."
	_loading_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_loading_text.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_loading_text.add_theme_font_size_override("font_size", 18)
	_loading_text.anchor_left = 0.08
	_loading_text.anchor_right = 0.92
	_loading_text.anchor_top = 0.59
	_loading_text.anchor_bottom = 0.66
	_loading_overlay.add_child(_loading_text)

func _create_spectator_hud(layer: CanvasLayer) -> void:
	_spectator_panel = PanelContainer.new()
	_spectator_panel.name = "SpectatorPanel"
	_spectator_panel.visible = false
	_spectator_panel.anchor_left = 0.5
	_spectator_panel.anchor_right = 0.5
	_spectator_panel.offset_left = -230.0
	_spectator_panel.offset_right = 230.0
	_spectator_panel.offset_top = 18.0
	_style_spectator_panel()
	layer.add_child(_spectator_panel)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 12)
	_spectator_panel.add_child(row)
	var previous := Button.new()
	previous.text = "‹ السابق"
	previous.custom_minimum_size = Vector2(105, 48)
	previous.pressed.connect(func() -> void: _cycle_spectator_target(-1))
	row.add_child(previous)
	_spectator_label = Label.new()
	_spectator_label.text = "مشاهدة اللاعب"
	_spectator_label.custom_minimum_size = Vector2(170, 48)
	_spectator_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_spectator_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_spectator_label.add_theme_font_size_override("font_size", 18)
	row.add_child(_spectator_label)
	var next := Button.new()
	next.text = "التالي ›"
	next.custom_minimum_size = Vector2(105, 48)
	next.pressed.connect(func() -> void: _cycle_spectator_target(1))
	row.add_child(next)
	_elimination_feed = Label.new()
	_elimination_feed.name = "EliminationFeed"
	_elimination_feed.anchor_left = 1.0
	_elimination_feed.anchor_right = 1.0
	_elimination_feed.offset_left = -360.0
	_elimination_feed.offset_right = -18.0
	_elimination_feed.offset_top = 82.0
	_elimination_feed.offset_bottom = 190.0
	_elimination_feed.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_elimination_feed.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	_elimination_feed.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_elimination_feed.add_theme_color_override("font_color", Color(1.0, 0.88, 0.62))
	_elimination_feed.add_theme_font_size_override("font_size", 17)
	layer.add_child(_elimination_feed)

func _style_spectator_panel() -> void:
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.025, 0.07, 0.12, 0.9)
	style.border_color = Color(0.25, 0.62, 0.82, 0.9)
	style.set_border_width_all(2)
	style.set_corner_radius_all(12)
	_spectator_panel.add_theme_stylebox_override("panel", style)

func _on_spectator_target_changed(target_peer_id: int) -> void:
	_spectator_peer_id = target_peer_id
	_refresh_spectator_candidates()
	_update_spectator_label()

func _refresh_spectator_candidates() -> void:
	if not NetSession.connected:
		return
	_spectator_candidate_ids = NetSession.get_spectator_candidates()
	_spectator_candidate_ids.sort()
	if _spectator_peer_id != 0:
		_spectator_cursor = _spectator_candidate_ids.find(_spectator_peer_id)
	if _spectator_cursor < 0:
		_spectator_cursor = 0
	if _spectator_peer_id != 0 and not _spectator_candidate_ids.has(_spectator_peer_id):
		_spectator_peer_id = 0
		if not _spectator_candidate_ids.is_empty():
			NetSession.request_spectator_target(_spectator_candidate_ids[0])
	_update_spectator_label()

func _cycle_spectator_target(direction: int) -> void:
	if not NetSession.connected:
		return
	_refresh_spectator_candidates()
	if _spectator_candidate_ids.is_empty():
		_spectator_label.text = "لا يوجد لاعب حي للمشاهدة"
		return
	_spectator_cursor = posmod(_spectator_cursor + direction, _spectator_candidate_ids.size())
	NetSession.request_spectator_target(_spectator_candidate_ids[_spectator_cursor])

func _update_spectator_label() -> void:
	if not is_instance_valid(_spectator_label):
		return
	if _spectator_peer_id == 0:
		_spectator_label.text = "لا يوجد لاعب للمشاهدة"
	else:
		if _spectator_peer_id < 0:
			_spectator_label.text = "مشاهدة BOT-%02d" % abs(_spectator_peer_id)
		else:
			_spectator_label.text = "مشاهدة اللاعب #%d" % _spectator_peer_id
	if is_instance_valid(_spectator_panel):
		_spectator_panel.visible = NetSession.connected and not player.alive and not _over

func _on_network_elimination_received(event: Dictionary) -> void:
	var victim := int(event.get("victim", 0))
	var killer := int(event.get("killer", 0))
	var line := "اللاعب #%d أقصى اللاعب #%d" % [killer, victim]
	_elimination_feed_lines.push_front(line)
	while _elimination_feed_lines.size() > 4:
		_elimination_feed_lines.pop_back()
	if is_instance_valid(_elimination_feed):
		_elimination_feed.text = "\n".join(_elimination_feed_lines)
	if victim == multiplayer.get_unique_id():
		_spectator_panel.visible = true
		_refresh_spectator_candidates()

func _circle_ring() -> void:
	var mesh := CylinderMesh.new()
	mesh.top_radius = 1.0
	mesh.bottom_radius = 1.0
	mesh.height = 460.0
	mesh.radial_segments = 64
	mesh.cap_top = false
	mesh.cap_bottom = false
	var wall := Shader.new()
	wall.code = """shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
varying float height;
void vertex() { height = VERTEX.y; }
void fragment() {
	float rise = fract(height * 0.03 - TIME * 0.12);
	float band = smoothstep(0.0, 0.08, rise) * (1.0 - smoothstep(0.08, 0.6, rise));
	float edge = pow(1.0 - abs(dot(normalize(NORMAL), normalize(VIEW))), 2.0);
	float fade = 1.0 - smoothstep(130.0, 230.0, abs(height));
	ALBEDO = mix(vec3(0.16, 0.5, 1.0), vec3(0.65, 0.88, 1.0), band + edge);
	ALPHA = clamp((0.06 + band * 0.14 + edge * 0.28) * fade, 0.0, 0.5);
}"""
	var glass := ShaderMaterial.new()
	glass.shader = wall
	mesh.material = glass
	zone_ring = MeshInstance3D.new()
	zone_ring.mesh = mesh
	zone_ring.visible = false
	add_child(zone_ring)

# ------------------------------------------------------------------ safe zone
func _on_safe_zone_snapshot(snapshot: Dictionary) -> void:
	_replicated_safe_zone = snapshot.duplicate(true)
	var status := str(snapshot.get("status", ""))
	if status != _last_safe_zone_status and status == "moving":
		GameAudio.play_zone(int(_time * 10.0))
	_last_safe_zone_status = status

func _plan_zone() -> void:
	var c := Vector2(randf_range(-120.0, 120.0), randf_range(-120.0, 120.0))
	var r := INITIAL_ZONE_RADIUS
	_circles = [[c, r]]
	for phase: Array in PHASES:
		# Keep later safe circles within the playable map even though the first
		# storm boundary starts far outside it.
		var slack := minf(maxf(r - float(phase[0]), 0.0) * ZONE_CENTER_SHIFT_FACTOR, ZONE_CENTER_SHIFT_LIMIT)
		c += Vector2.from_angle(randf() * TAU) * randf() * slack
		r = phase[0]
		_circles.append([c, r])

## Current circle, the next circle and the damage, from the match clock.
func _zone_state(t: float) -> Dictionary:
	if NetSession.connected and not _replicated_safe_zone.is_empty():
		return {
			"c": _replicated_safe_zone["center"],
			"r": _replicated_safe_zone["radius"],
			"nc": _replicated_safe_zone["next_center"],
			"nr": _replicated_safe_zone["next_radius"],
			"dmg": _replicated_safe_zone["damage"],
			"zone_status": _replicated_safe_zone["status"],
			"zone_timer": _replicated_safe_zone["timer"],
		}
	var clock := t
	for k in PHASES.size():
		var from: Array = _circles[k]
		var to: Array = _circles[k + 1]
		var phase: Array = PHASES[k]
		if clock < float(phase[1]):
			return {"c": from[0], "r": from[1], "nc": to[0], "nr": to[1], "dmg": float(PHASES[k - 1][3]) if k > 0 else 0.0, "zone_status": "waiting", "zone_timer": float(phase[1]) - clock}
		clock -= float(phase[1])
		if clock < float(phase[2]):
			var f := clock / float(phase[2])
			return {"c": from[0].lerp(to[0], f), "r": lerpf(from[1], to[1], f), "nc": to[0], "nr": to[1], "dmg": float(phase[3]), "zone_status": "moving", "zone_timer": float(phase[2]) - clock}
		clock -= float(phase[2])
	var last: Array = _circles[_circles.size() - 1]
	return {"c": last[0], "r": last[1], "nc": last[0], "nr": last[1], "dmg": float(PHASES[PHASES.size() - 1][3]), "zone_status": "final", "zone_timer": 0.0}

func _begin_match() -> void:
	if not _world_loading:
		return
	_world_loading = false
	if is_instance_valid(_loading_overlay):
		_loading_overlay.queue_free()
	player.set_frozen(false)
	for bot in bots:
		bot.set_frozen(false)
	_start_plane()

# ------------------------------------------------------------------ plane
func _start_plane() -> void:
	# Make the aircraft cross the playable map from one edge to the opposite
	# edge. The previous 2.3 km chord kept the whole flight inside the first POI.
	var angle := randf() * TAU
	var through := Vector2(randf_range(-450.0, 450.0), randf_range(-450.0, 450.0))
	var direction := Vector2.from_angle(angle).normalized()
	var half_map := 6000.0 - PLANE_EDGE_MARGIN
	var back_distance := INF
	var forward_distance := INF
	if absf(direction.x) > 0.001:
		back_distance = minf(back_distance, (through.x + half_map) / direction.x if direction.x > 0.0 else (half_map - through.x) / -direction.x)
		forward_distance = minf(forward_distance, (half_map - through.x) / direction.x if direction.x > 0.0 else (through.x + half_map) / -direction.x)
	if absf(direction.y) > 0.001:
		back_distance = minf(back_distance, (through.y + half_map) / direction.y if direction.y > 0.0 else (half_map - through.y) / -direction.y)
		forward_distance = minf(forward_distance, (half_map - through.y) / direction.y if direction.y > 0.0 else (through.y + half_map) / -direction.y)
	_plane_from = through - direction * maxf(back_distance, 0.0)
	_plane_to = through + direction * maxf(forward_distance, 0.0)
	# Calculate a safe constant flight level from the actual procedural terrain.
	# Sampling the entire route prevents the aircraft clipping into unseen ridges.
	var route_length := _plane_from.distance_to(_plane_to)
	var samples := maxi(2, int(ceil(route_length / 25.0)))
	var highest_ground := -INF
	for sample_index in range(samples + 1):
		var point := _plane_from.lerp(_plane_to, float(sample_index) / float(samples))
		highest_ground = maxf(highest_ground, world.ground_height(point.x, point.y))
	_plane_cruise_height = maxf(PLANE_HEIGHT, highest_ground + 300.0)
	plane = PLANE.instantiate() as Node3D
	add_child(plane)
	_plane_t = 0.0
	player.start_plane(_plane_position())
	_yaw = atan2(-direction.x, -direction.y)       # look along the flight path
	_pitch = -0.2
	world.stream_around(_plane_position(), _plane_velocity().normalized() * 2200.0)

func _plane_position() -> Vector3:
	var p := _plane_from.lerp(_plane_to, clampf(_plane_t, 0.0, 1.0))
	return Vector3(p.x, _plane_cruise_height, p.y)

func _plane_velocity() -> Vector3:
	var d := (_plane_to - _plane_from).normalized() * PLANE_SPEED
	return Vector3(d.x, 0.0, d.y)

func _update_plane(delta: float) -> void:
	_plane_t += delta * PLANE_SPEED / _plane_from.distance_to(_plane_to)
	var at := _plane_position()
	var d := _plane_to - _plane_from
	plane.position = at
	plane.rotation.y = atan2(d.x, d.y)
	plane.visible = _plane_t <= 1.0
	if player.mode == Actor.Mode.PLANE:
		player.body.global_position = at + Vector3.DOWN * 2.0
		if _plane_t >= 1.0:
			_jump()
	for bot in bots:
		var plan: Dictionary = _bot_plan[bot]
		if plan["state"] == "plane":
			bot.body.global_position = at
			bot.start_plane(at)
			if _time >= float(plan["jump"]) or _plane_t >= 1.0:
				plan["state"] = "air"
				bot.jump_from_plane(_plane_velocity() * 0.4)
				bot.body.global_position = at + Vector3.DOWN * 2.0

func _jump() -> void:
	if player.mode == Actor.Mode.PLANE:
		player.jump_from_plane(_plane_velocity() * 0.4)
		player.landed.connect(_on_player_landed, CONNECT_ONE_SHOT)

func _on_player_landed() -> void:
	_auto_run = false
	# Fifteen small hostile squads deploy around the player's drop area instead of
	# one 59-bot pile-up. Teammates share a rally lane; rival squads land nearby
	# enough to create early engagements without removing the player's choices.
	var landing := Vector2(player.body.global_position.x, player.body.global_position.z)
	for bot: Actor in bots:
		var plan: Dictionary = _bot_plan[bot]
		var landing_target := _squad_drop_target(bot, landing)
		plan["target"] = landing_target
		plan["redirected"] = true
		if bot.mode == Actor.Mode.GROUND:
			_goals[bot] = Vector3(landing_target.x, player.body.global_position.y, landing_target.y)
			bot.set_frozen(false)

func _squad_anchor(center: Vector2, team_id: int) -> Vector2:
	var angle := float(team_id - 1) * TAU / float(BOT_SQUAD_COUNT)
	return center + Vector2.from_angle(angle) * BOT_SQUAD_RADIUS

func _squad_drop_target(bot: Actor, center: Vector2) -> Vector2:
	var anchor := _squad_anchor(center, bot.team_id)
	return anchor + Vector2(randf_range(-42.0, 42.0), randf_range(-42.0, 42.0))

# ------------------------------------------------------------------ input
func _on_button(id: String) -> void:
	if id == "lobby":
		get_tree().change_scene_to_file("res://scenes/main/lobby.tscn")
		return
	if id == "again":
		get_tree().reload_current_scene()
		return
	if id == "map":
		_map_open = not _map_open
		return
	if _over or _map_open:
		return
	match id:
		"jump_plane":
			_jump()
		"chute":
			player.open_chute()
		"use":
			_use()
		"heal":
			_heal()
		"jump":
			player.jump()
		"crouch":
			player.set_stance(Actor.Stance.STAND if player.stance == Actor.Stance.CROUCH else Actor.Stance.CROUCH)
		"prone":
			player.set_stance(Actor.Stance.CROUCH if player.stance == Actor.Stance.PRONE else Actor.Stance.PRONE)
		"reload":
			player.reload()
		"swap":
			player.swap_weapon()
		"slot0":
			player.equip(0)
		"slot1":
			player.equip(1)
		"aim":
			_aim = not _aim
			_auto_run = false
		"run":
			_auto_run = not _auto_run
			_aim = false
			if _auto_run and player.stance != Actor.Stance.STAND:
				player.set_stance(Actor.Stance.STAND)

func _use() -> void:
	if _action.has("network_loot_id"):
		_request_network_loot_pickup(int(_action["network_loot_id"]))
	elif _action.has("loot"):
		_pick_up(_action["loot"])
	elif _action.has("door"):
		_action["door"].toggle(player.body.global_position)
	elif _action.has("to"):
		_auto_run = false
		player.vault(_action["to"], _action["height"])

## The heal button: spend one carried kit to win health back.
func _heal() -> void:
	if not player.alive or _over or player.mode != Actor.Mode.GROUND:
		return
	if player.medkits <= 0 or player.health >= 100.0 or _heal_cd > 0.0:
		return
	if NetSession.connected and not NetSession.is_server and NetSession.match_started:
		NetSession.request_use_item("medkit")
		_heal_cd = HEAL_COOLDOWN
		return
	player.medkits -= 1
	player.health = minf(100.0, player.health + MEDKIT_HEAL)
	_heal_cd = HEAL_COOLDOWN

## Taking a resource, weapon or backpack is a deliberate action (the pickup button).
func _pick_up(item: Node3D) -> void:
	_collect(player, item)

## Shared by the player and the bots. False = nothing was taken (full, or no better).
func _collect(actor: Actor, item: Node3D) -> bool:
	if not is_instance_valid(item) or item.is_queued_for_deletion():
		return false
	var kind: String = item.get_meta("kind")
	match kind:
		"medkit":
			# kits are carried; the heal button spends one when health drops
			if actor.medkits >= actor.medkit_cap():
				return false
			actor.medkits += 1
		"heatpack":
			actor.warmth = minf(100.0, actor.warmth + 60.0)
		"ammo_box":
			actor.add_ammo()
		"backpack1", "backpack2":
			if not actor.give_backpack(int(kind.substr(8))):
				return false
		_:
			actor.give_weapon(kind)
	item.queue_free()
	return true

func _loot_name(kind: String) -> String:
	if NETWORK_LOOT_NAMES.has(kind):
		return NETWORK_LOOT_NAMES[kind]
	return LOOT_NAMES[kind] if LOOT_NAMES.has(kind) else String(Weapons.DEFS[kind]["name"])

func _drop_loot(kind: String, at: Vector3) -> void:
	var item: Node3D
	if LOOT_MODELS.has(kind):
		item = LOOT_MODELS[kind].instantiate() as Node3D
	else:
		item = Weapons.MODELS[kind].instantiate() as Node3D
	item.position = at + Vector3.UP * 0.4
	item.set_meta("kind", kind)
	item.add_to_group("loot")
	world.add_child(item)

func _on_died(actor: Actor) -> void:
	# Online eliminations and inventory drops are resolved by the dedicated server.
	# Do not spawn duplicate client-side loot or end only this device's match.
	if NetSession.connected:
		return
	for kind: String in actor.carried_loot():
		_drop_loot(kind, actor.body.global_position + Vector3(randf_range(-0.8, 0.8), 0.0, randf_range(-0.8, 0.8)))
	if _over:
		return
	var left := bots.filter(func(b: Actor) -> bool: return b.alive).size()
	if actor == player:
		_finish("خسرت - المركز %d" % (left + 1))
	elif left == 0:
		_finish("النصر! أنت آخر الناجين")

func _finish(text: String) -> void:
	_over = true
	_result = text
	for bot in bots:
		bot.move = Vector3.ZERO

func _key(code: Key) -> float:
	return 1.0 if Input.is_physical_key_pressed(code) else 0.0

# ------------------------------------------------------------------ frame
func _physics_process(delta: float) -> void:
	if _world_loading:
		if is_instance_valid(_loading_bar):
			_loading_bar.value = 95.0 if world.all_pois_built() else world.poi_progress() * 95.0
		if is_instance_valid(_loading_text):
			_loading_text.text = "جاري تجهيز تصادم الأرض..." if world.all_pois_built() else "جاري تجهيز مناطق أنتاركتيكا: %d / 25" % int(round(world.poi_progress() * 25.0))
		return
	_time += delta
	_weapon_audio_cooldown = maxf(0.0, _weapon_audio_cooldown - delta)
	_footstep_audio_cooldown = maxf(0.0, _footstep_audio_cooldown - delta)
	if NetSession.connected and NetSession.match_started:
		_network_state_timer += delta
		if _network_state_timer >= 0.05:
			_network_state_timer = 0.0
			NetSession.submit_local_state(player.body.global_position, player.yaw, player.pitch, player.alive, player.aiming, int(player.stance))
	if plane != null and plane.visible or player.mode == Actor.Mode.PLANE:
		_update_plane(delta)
	_stream_timer -= delta
	if _stream_timer <= 0.0:
		_stream_timer = 0.4
		var focus := player.body.global_position if player.mode != Actor.Mode.PLANE else _plane_position()
		world.stream_around(focus, _plane_velocity().normalized() * 2200.0 if player.mode == Actor.Mode.PLANE else Vector3.ZERO)
	var state := _zone_state(maxf(_time - 20.0, 0.0))
	zone_ring.visible = player.mode != Actor.Mode.PLANE
	zone_ring.position = Vector3(state["c"].x, 150.0, state["c"].y)
	zone_ring.scale = Vector3(state["r"], 1.0, state["r"])

	_player_brain(delta)
	# Spread AI work over more frames on mobile. Every bot still receives regular
	# decisions, but fewer expensive perception/raycast operations run at once.
	_bot_ai_accumulator += delta
	var current_fps := Engine.get_frames_per_second()
	var ai_interval: float = 0.08 if current_fps >= 42 else 0.10
	var ai_batch: int = 14 if current_fps >= 56 else (10 if current_fps >= 42 else 8)
	if _bot_ai_accumulator >= ai_interval and not bots.is_empty():
		var batch_count := mini(ai_batch, bots.size())
		var ai_delta := _bot_ai_accumulator * float(bots.size()) / float(batch_count)
		_bot_ai_accumulator = 0.0
		for i in batch_count:
			var index := (_bot_ai_cursor + i) % bots.size()
			_bot_brain(bots[index], ai_delta, state)
		_bot_ai_cursor = (_bot_ai_cursor + batch_count) % bots.size()
	_hold_until_ground_exists()
	_shadow_update_timer -= delta
	if _shadow_update_timer <= 0.0:
		_shadow_update_timer = 0.10
		_update_fighter_shadows()

	var fighters: Array[Actor] = [player]
	fighters.append_array(bots)
	for actor in fighters:
		if actor.mode != Actor.Mode.GROUND or actor.frozen or _over:
			continue
		var flat := Vector2(actor.body.position.x, actor.body.position.z)
		if flat.distance_to(state["c"]) > float(state["r"]):
			actor.take_damage(float(state["dmg"]) * delta + 0.6 * delta)
	_climate_elapsed += delta
	_climate_update_timer -= delta
	if _climate_update_timer <= 0.0:
		_climate_update_timer = 0.40
		_climate(_climate_elapsed)
		_climate_elapsed = 0.0
	_footprint_update_timer -= delta
	if _footprint_update_timer <= 0.0:
		_footprint_update_timer = 0.10
		_footprints()
	_label_timer -= delta
	if _label_timer <= 0.0:
		_label_timer = 0.3
		_update_labels()
	_update_hud(state)

## Standing still until the terrain under a fighter has been built.
func _hold_until_ground_exists() -> void:
	var fighters: Array[Actor] = [player]
	fighters.append_array(bots)
	for actor in fighters:
		if actor.mode != Actor.Mode.GROUND or not actor.alive:
			continue
		var grounded := world.is_ready(actor.body.global_position)
		if actor != player and not grounded:
			# AI can traverse the continuous coarse world surface outside the player's
			# high-detail collision bubble. Keep its feet on the authoritative height
			# function instead of permanently freezing remote squads.
			actor.body.global_position.y = world.ground_height(actor.body.global_position.x, actor.body.global_position.z) + 0.35
			actor.body.velocity.y = 0.0
			if actor.frozen:
				actor.set_frozen(false)
		elif actor == player and not grounded:
			# Mobile streaming builds detailed collision just ahead of the player.
			# Never freeze the player at the edge of a loaded terrain chunk: that
			# creates an invisible wall which feels like a zone boundary. Until the
			# next chunk's collision is ready, keep the capsule on the continuous
			# height field and let the player keep walking into the next region.
			if actor.frozen:
				actor.set_frozen(false)
			actor.body.global_position.y = world.ground_height(actor.body.global_position.x, actor.body.global_position.z) + 0.35
			actor.body.velocity.y = 0.0
		elif not grounded and not actor.frozen:
			actor.set_frozen(true)
		elif grounded and actor.frozen:
			actor.set_frozen(false)
			actor.body.global_position.y += 0.4

func _player_brain(delta: float) -> void:
	var look := controls.take_look() * (camera.fov / 70.0) * _sensitivity
	_yaw -= look.x * 0.005
	_pitch = clampf(_pitch - look.y * 0.004, -1.2, 0.6)
	var stick := controls.move
	stick = stick.normalized() * clampf((stick.length() - 0.1) / 0.7, 0.0, 1.0)
	var keys := Vector2(_key(KEY_D) - _key(KEY_A), _key(KEY_S) - _key(KEY_W))
	if keys != Vector2.ZERO:
		stick = keys.limit_length(1.0)
	var firing := (controls.held.has("fire") or controls.held.has("fire_left") or Input.is_physical_key_pressed(KEY_F)) and player.mode == Actor.Mode.GROUND
	if stick.y > 0.4 or absf(stick.x) > 0.8 or firing or _over:
		_auto_run = false
	if _auto_run:
		stick = Vector2(0, -1)
	player.yaw = _yaw
	player.pitch = _pitch
	player.aiming = player.armed and _aim and player.stance == Actor.Stance.STAND and player.mode == Actor.Mode.GROUND
	player.sprinting = _auto_run or stick.y < -0.93 and not player.aiming
	if firing and player.armed:
		player.shooting = 0.4
		if _weapon_audio_cooldown <= 0.0:
			GameAudio.play_weapon(int(player.net_id) + int(_time * 100.0))
			_weapon_audio_cooldown = 0.10
	var kick := player.take_kick()
	_pitch = clampf(_pitch + deg_to_rad(kick.x), -1.2, 0.6)
	_yaw -= deg_to_rad(kick.y)
	player.move = Vector3.ZERO if _over else Vector3(stick.x, 0, stick.y).rotated(Vector3.UP, _yaw)
	if player.mode == Actor.Mode.GROUND and player.alive and player.move.length() > 0.18 and _footstep_audio_cooldown <= 0.0:
		GameAudio.play_footstep(int(_time * 8.0) + player.net_id)
		_footstep_audio_cooldown = 0.30 if player.sprinting else 0.48
	# nearest pickup first, then doors and windows
	_action = {}
	if player.mode == Actor.Mode.GROUND and player.alive and not player.vaulting:
		var item := world.nearest_loot(player.body.global_position)
		if item != null:
			var kind := str(item.get_meta("kind"))
			if item.has_meta("network_loot_id"):
				_action = {"label": "التقاط " + _loot_name(kind), "network_loot_id": int(item.get_meta("network_loot_id"))}
			else:
				_action = {"label": "التقاط " + _loot_name(kind), "loot": item}
		else:
			_action = world.interaction(player.body.global_position, Vector3(0, 0, -1).rotated(Vector3.UP, _yaw))

	# shoot through the screen centre (accounts for the shoulder camera offset)
	var centre := get_viewport().get_visible_rect().size * 0.5
	var origin := camera.project_ray_origin(centre)
	var direction := camera.project_ray_normal(centre)
	origin += direction * maxf(0.0, (player.chest() - origin).dot(direction))
	_target = false
	if player.mode == Actor.Mode.GROUND and player.alive:
		_target = player.first_on_ray(origin, direction, 120.0)["victim"] != null
	if firing and not _over:
		player.fire(origin, direction)

	var focus: Vector3
	var spectator_actor: Actor = null
	if NetSession.connected and not player.alive and _spectator_peer_id != 0:
		spectator_actor = remote_players.get(_spectator_peer_id) as Actor
	if spectator_actor != null and is_instance_valid(spectator_actor) and spectator_actor.alive:
		focus = spectator_actor.body.global_position + Vector3.UP * 1.45
		pivot.position = pivot.position.lerp(focus, 1.0 - exp(-12.0 * delta))
		_yaw = float(spectator_actor.yaw)
		_pitch = clampf(float(spectator_actor.pitch), -0.7, 0.25)
		arm.spring_length = lerpf(arm.spring_length, 4.5, 1.0 - exp(-5.0 * delta))
		camera.fov = lerpf(camera.fov, 68.0, 1.0 - exp(-5.0 * delta))
		camera.h_offset = 0.0
		pivot.rotation = Vector3(_pitch, _yaw, 0.0)
	elif player.mode == Actor.Mode.PLANE:
		focus = _plane_position() + Vector3.UP * 3.0
		arm.spring_length = lerpf(arm.spring_length, 26.0, 1.0 - exp(-4.0 * delta))
		camera.fov = lerpf(camera.fov, 70.0, 1.0 - exp(-8.0 * delta))
		pivot.position = focus
	else:
		var eye: float = [1.55, 1.1, 0.6][player.stance]
		var air := player.mode != Actor.Mode.GROUND
		focus = player.body.global_position + Vector3.UP * (1.0 if air else eye)
		var follow := 1.0 - exp(-(40.0 if air else 30.0) * delta)
		pivot.position = pivot.position.lerp(focus, follow)
		var zoom: float = float(player.current_def()["fov"]) if player.armed and not air else 70.0
		camera.fov = lerpf(camera.fov, zoom if player.aiming else 70.0, 1.0 - exp(-14.0 * delta))
		var length := 3.0
		if air:
			length = 7.5
		elif player.aiming:
			length = 1.7
		arm.spring_length = lerpf(arm.spring_length, length, 1.0 - exp(-10.0 * delta))
	camera.h_offset = 0.5 if player.mode == Actor.Mode.GROUND else 0.0
	pivot.rotation = Vector3(_pitch, _yaw, 0.0)

# ------------------------------------------------------------------ bots
func _bot_brain(bot: Actor, delta: float, state: Dictionary) -> void:
	var plan: Dictionary = _bot_plan[bot]
	if plan["state"] == "plane" or not bot.alive:
		bot.move = Vector3.ZERO
		return
	var here := bot.body.global_position
	if bot.mode != Actor.Mode.GROUND:
		if player.mode == Actor.Mode.GROUND and not bool(plan.get("redirected", false)):
			plan["target"] = Vector2(player.body.global_position.x, player.body.global_position.z) + Vector2(randf_range(-115.0, 115.0), randf_range(-115.0, 115.0))
			plan["redirected"] = true
		# glide toward the chosen landing point
		var glide_vector := Vector3(plan["target"].x - here.x, 0.0, plan["target"].y - here.z)
		bot.move = glide_vector.normalized() * clampf(glide_vector.length() / 60.0, 0.2, 1.0)
		bot.yaw = atan2(glide_vector.x, glide_vector.z) + PI
		return
	if plan["state"] == "air":
		plan["state"] = "ground"
		plan["landed"] = _time
	if _over or bot.frozen:
		bot.move = Vector3.ZERO
		return
	# Keep active AI close enough to the player's high-detail terrain stream;
	# this prevents remote bots from being frozen on the distant visual-only base.
	var player_flat := Vector2(player.body.global_position.x, player.body.global_position.z)
	var bot_flat := Vector2(here.x, here.z)
	if player.mode == Actor.Mode.GROUND and bot_flat.distance_to(player_flat) > 190.0 and _time >= float(plan.get("follow_at", 0.0)):
		# Keep squads together on separate approach lanes instead of making every
		# fighter chase the exact player position and stack into one crowd.
		var rally := _squad_anchor(player_flat, bot.team_id)
		var follow := rally + Vector2(randf_range(-45.0, 45.0), randf_range(-45.0, 45.0))
		_goals[bot] = Vector3(follow.x, here.y, follow.y)
		plan["follow_at"] = _time + 3.5
	# Bots land empty-handed like the player: they hunt loot, then each other.
	if bot.health < 55.0 and bot.medkits > 0 and _time > float(plan.get("heal_at", 0.0)):
		bot.medkits -= 1
		bot.health = minf(100.0, bot.health + MEDKIT_HEAL)
		plan["heal_at"] = _time + 8.0
	var foe := _bot_foe(bot, plan, here)
	var fight := foe != null and bot.armed and (bot.ammo > 0 or bot.reserve > 0)
	var to_foe := Vector3.ZERO
	var distance := 1000.0
	if foe != null:
		to_foe = foe.body.global_position - here
		distance = to_foe.length()
	var loot: Node3D = null if fight else _bot_loot(bot, plan, here)
	var goal: Vector3 = _goals.get(bot, here)
	if loot != null:
		goal = loot.global_position
		_goals[bot] = goal
		if Vector2(here.x - goal.x, here.z - goal.z).length() < 1.7:
			_collect(bot, loot)
			plan["loot"] = null
			plan["scan"] = 0.0
	else:
		var outside: bool = Vector2(here.x, here.z).distance_to(state["c"]) > float(state["r"]) * 0.85
		if here.distance_to(goal) < 2.0 or randf() < delta * 0.12 or outside and randf() < delta * 2.0:
			var anchor: Vector2 = state["c"] if outside else Vector2(here.x, here.z)
			var spread: float = float(state["r"]) * 0.5 if outside else 45.0
			var pick := anchor + Vector2(randf_range(-1, 1), randf_range(-1, 1)) * spread
			goal = Vector3(pick.x, here.y, pick.y)
			_goals[bot] = goal
	var way := goal - here
	bot.aiming = fight and distance < 42.0
	if fight:
		# Close the gap, then strafe while firing; break contact at point-blank
		# range instead of all bots running directly through their target.
		var lateral := Vector3(-to_foe.z, 0.0, to_foe.x).normalized()
		var strafe_sign := -1.0 if bot.net_id % 2 == 0 else 1.0
		if distance > 24.0:
			way = to_foe.normalized() + lateral * (0.18 * strafe_sign)
		elif distance < 7.0:
			way = -to_foe.normalized() + lateral * (0.45 * strafe_sign)
		else:
			way = lateral * (0.72 * strafe_sign)
		bot.yaw = atan2(to_foe.x, to_foe.z) + PI
	elif way.length() > 0.1:
		bot.yaw = atan2(way.x, way.z) + PI
	way.y = 0.0
	bot.move = way.normalized() * 0.8
	if way != Vector3.ZERO and bot.body.is_on_wall():
		var found := world.interaction(here, way.normalized())
		if found.has("door") and not found["door"].is_open:
			found["door"].toggle(here)
		else:
			_goals[bot] = here + Vector3(randf_range(-25, 25), 0, randf_range(-25, 25))
			plan["loot"] = null
	if fight and _time - float(plan["landed"]) > 1.5 and distance < float(bot.current_def()["range"]) * 0.82 and randf() < delta * 2.8:
		bot.fire(bot.chest(), (foe.chest() - bot.chest()).normalized())

## Nearest fighter (the player or another bot) that this bot can see within 60 m.
## Re-evaluated a few times a second, not every frame.
func _bot_foe(bot: Actor, plan: Dictionary, here: Vector3) -> Actor:
	var cached: Variant = plan.get("foe")
	if _time < float(plan.get("foe_t", 0.0)):
		if is_instance_valid(cached) and (cached as Actor).alive and (cached as Actor).mode == Actor.Mode.GROUND:
			return cached as Actor
		return null
	plan["foe_t"] = _time + randf_range(0.3, 0.48)
	plan["foe"] = null
	var near: Array = []
	var candidates: Array = [player]
	candidates.append_array(bots)
	for other: Actor in candidates:
		if other == bot or not other.alive or other.frozen or other.mode != Actor.Mode.GROUND or other.team_id == bot.team_id:
			continue
		var d := other.body.global_position.distance_to(here)
		if d < BOT_ENEMY_SCAN_RANGE:
			near.append([d, other])
	near.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var space := get_world_3d().direct_space_state
	for k in mini(near.size(), 6):
		var other: Actor = near[k][1]
		var sight := PhysicsRayQueryParameters3D.create(bot.chest(), other.chest(), 1)
		if space.intersect_ray(sight).is_empty():
			plan["foe"] = other
			return other
	return null

func _bot_wants(bot: Actor, kind: String) -> bool:
	match kind:
		"medkit":
			return bot.medkits < 1
		"ammo_box":
			return bot.armed and bot.low_ammo()
		"heatpack":
			return bot.warmth < 55.0
		"backpack1":
			return bot.backpack < 1
		"backpack2":
			return bot.backpack < 2
	return bot.bag[0].is_empty() or bot.bag[1].is_empty()      # a weapon, while a hand slot is free

## The loot this bot is walking to: weapons first when empty-handed (wider search),
## then a second weapon, a backpack, ammo, heat and a medkit.
func _bot_loot(bot: Actor, plan: Dictionary, here: Vector3) -> Node3D:
	var raw: Variant = plan.get("loot")
	var current: Node3D = raw as Node3D if is_instance_valid(raw) else null
	if is_instance_valid(current) and not current.is_queued_for_deletion() and _time < float(plan.get("loot_until", 0.0)) \
			and _bot_wants(bot, String(current.get_meta("kind"))):
		return current
	if is_instance_valid(current) and _time >= float(plan.get("loot_until", 0.0)):
		var skip: Array = plan.get("skip", [])
		skip.append(current)          # could not reach it in time: try something else
		plan["skip"] = skip
	plan["loot"] = null
	if _time < float(plan.get("scan", 0.0)):
		return null
	plan["scan"] = _time + randf_range(1.0, 2.0)
	var skipped: Array = plan.get("skip", [])
	var best: Node3D = null
	var best_distance := 90.0 if bot.armed else 260.0
	for node in get_tree().get_nodes_in_group("loot"):
		var item := node as Node3D
		if item == null or item.is_queued_for_deletion() or skipped.has(item) or not _bot_wants(bot, String(item.get_meta("kind"))):
			continue
		var d := item.global_position.distance_to(here)
		if d < best_distance:
			best_distance = d
			best = item
	if best != null:
		plan["loot"] = best
		plan["loot_until"] = _time + 10.0 + best_distance / 3.5
	return best

# ------------------------------------------------------------------ world feedback
func _weather() -> void:
	var flake := QuadMesh.new()
	flake.size = Vector2(0.06, 0.06)
	var white := StandardMaterial3D.new()
	white.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	white.albedo_texture = Settings.soft_dot()
	white.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	white.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	flake.material = white
	snow = CPUParticles3D.new()
	snow.mesh = flake
	snow.amount = [200, 450, 900][_quality]
	# A broad, camera-following snowfall volume avoids a visible particle curtain
	# while keeping particle count fixed for each device quality tier.
	snow.lifetime = 7.0
	snow.preprocess = 3.0
	snow.local_coords = false
	snow.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	snow.emission_box_extents = Vector3(24, 7, 24)
	snow.direction = Vector3(0.3, -1, 0.1).normalized()
	snow.spread = 10.0
	snow.gravity = Vector3(0.0, -0.08, 0.0)
	snow.initial_velocity_min = 1.8
	snow.initial_velocity_max = 3.0
	add_child(snow)
	# A separate, sparse ground-hugging drift layer gives snow movement near the
	# surface without increasing the main camera-volume particle density.
	var ground_flake := QuadMesh.new()
	ground_flake.size = Vector2(0.035, 0.035)
	ground_flake.material = white
	ground_snow = CPUParticles3D.new()
	ground_snow.name = "GroundSnowDrift"
	ground_snow.mesh = ground_flake
	ground_snow.amount = [24, 42, 64][_quality]
	ground_snow.lifetime = 4.0
	ground_snow.preprocess = 1.0
	ground_snow.local_coords = false
	ground_snow.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	ground_snow.emission_box_extents = Vector3(13.0, 0.8, 13.0)
	ground_snow.direction = Vector3(1.0, -0.08, 0.0)
	ground_snow.spread = 35.0
	ground_snow.initial_velocity_min = 0.18
	ground_snow.initial_velocity_max = 0.55
	ground_snow.gravity = Vector3.ZERO
	add_child(ground_snow)
	var print_mesh := PlaneMesh.new()
	print_mesh.size = Vector2(0.13, 0.28)
	var shade := StandardMaterial3D.new()
	shade.albedo_color = Color(0.35, 0.45, 0.6, 0.55)
	shade.albedo_texture = Settings.soft_dot()
	shade.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	print_mesh.material = shade
	for i in 48:
		var mark := MeshInstance3D.new()
		mark.mesh = print_mesh
		mark.visible = false
		add_child(mark)
		_prints.append(mark)

## Cold drains warmth outdoors; shelters restore it. Ice is slippery.
func _climate(delta: float) -> void:
	_heal_cd = maxf(0.0, _heal_cd - delta)
	snow.global_position = camera.global_position + Vector3.UP * 8.0
	var ground_level: float = float(world.ground_height(player.body.global_position.x, player.body.global_position.z))
	ground_snow.global_position = Vector3(player.body.global_position.x, ground_level + 0.9, player.body.global_position.z)
	# Antarctic wind shifts gradually instead of using a static diagonal snowfall.
	# Direction and gusts update on a timer; interpolation keeps changes smooth.
	_weather_change_timer -= delta
	if _weather_change_timer <= 0.0:
		_weather_change_timer = randf_range(5.0, 9.0)
		var angle := randf_range(-0.8, 0.8)
		_wind_target = _wind_direction.rotated(angle).normalized()
		_wind_target_strength = randf_range(0.65, 1.45)
	var wind_blend := 1.0 - exp(-0.22 * delta)
	_wind_direction = _wind_direction.lerp(_wind_target, wind_blend).normalized()
	_wind_strength = lerpf(_wind_strength, _wind_target_strength, 1.0 - exp(-0.18 * delta))
	snow.direction = Vector3(_wind_direction.x, -1.0, _wind_direction.y).normalized()
	snow.initial_velocity_min = 1.5 + _wind_strength * 0.45
	snow.initial_velocity_max = 2.4 + _wind_strength * 0.75
	snow.gravity = Vector3(_wind_direction.x, -0.08, _wind_direction.y) * (0.12 + _wind_strength * 0.08)
	ground_snow.direction = Vector3(_wind_direction.x, -0.025, _wind_direction.y).normalized()
	ground_snow.gravity = Vector3(_wind_direction.x, 0.0, _wind_direction.y) * (0.025 + _wind_strength * 0.035)
	ground_snow.initial_velocity_min = 0.12 + _wind_strength * 0.08
	ground_snow.initial_velocity_max = 0.32 + _wind_strength * 0.16
	var exposed_to_wind := not world.sheltered(player.body.position)
	snow.emitting = exposed_to_wind
	ground_snow.emitting = exposed_to_wind
	environment.fog_density = lerpf(environment.fog_density, _fog_target, 1.0 - exp(-1.5 * delta))
	var fighters: Array[Actor] = [player]
	fighters.append_array(bots)
	for actor in fighters:
		if actor.mode != Actor.Mode.GROUND or actor.frozen:
			continue
		var at := actor.body.position
		var lake_hazard := world.lake_hazard_at(at)
		var on_dangerous_lake := not lake_hazard.is_empty()
		actor.grip = 1.25 if on_dangerous_lake else (2.5 if world.on_ice(at) else 40.0)
		var change := 12.0 if world.sheltered(at) else -0.8
		if on_dangerous_lake:
			change -= 3.2 * float(lake_hazard["strength"])
			_lake_exposure[actor] = float(_lake_exposure.get(actor, 0.0)) + delta * float(lake_hazard["strength"])
			if actor == player and not _lake_warning_active:
				_banner = "خطر! جليد رقيق — ابتعد عن البحيرة"
				_banner_time = 2.8
				_lake_warning_active = true
			if float(_lake_exposure[actor]) > 2.0 and not _over:
				actor.take_damage(3.5 * float(lake_hazard["strength"]) * delta)
		else:
			_lake_exposure.erase(actor)
			if actor == player:
				_lake_warning_active = false
		actor.warmth = clampf(actor.warmth + change * delta, 0.0, 100.0)
		if actor.warmth <= 0.0 and not _over:
			actor.take_damage(2.0 * delta)

func _footprints() -> void:
	var at := player.body.global_position
	if player.mode != Actor.Mode.GROUND or not player.body.is_on_floor() or world.on_ice(at) or world.sheltered(at) or at.distance_to(_last_print) < 0.55:
		return
	_last_print = at
	var mark := _prints[_print_index % _prints.size()]
	var side := 0.1 if _print_index % 2 == 0 else -0.1
	var turn := player.body.visual_rig.rotation.y
	var floor_normal := player.body.get_floor_normal()
	mark.global_position = at + Vector3(side, 0, 0).rotated(Vector3.UP, turn) + floor_normal * 0.02
	mark.global_transform.basis = Basis(Quaternion(Vector3.UP, floor_normal)) * Basis(Vector3.UP, turn)
	mark.visible = true
	_print_index += 1

## Name tags float over loot that is close enough to reach for.
func _update_labels() -> void:
	var here := player.body.global_position
	for node in get_tree().get_nodes_in_group("loot"):
		var item := node as Node3D
		var near := item.global_position.distance_to(here) < 9.0
		var label := item.get_node_or_null("Tag") as Label3D
		if near and label == null:
			label = Label3D.new()
			label.name = "Tag"
			label.text = _loot_name(item.get_meta("kind"))
			label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			label.font_size = 56
			label.pixel_size = 0.004
			label.outline_size = 12
			label.position = Vector3(0, 0.55, 0)
			item.add_child(label)
		elif not near and label != null:
			label.queue_free()

func _update_hud(state: Dictionary) -> void:
	var at := player.body.global_position
	var zone_id := MapData.zone_at(at.x, at.z)
	if zone_id != _current_zone and zone_id != 0 and player.mode == Actor.Mode.GROUND:
		_current_zone = zone_id
		_banner = str(MapData.INFO[zone_id]["name"])
		_banner_time = 3.0
		_fog_target = float(MapData.INFO[zone_id]["fog"])
	_banner_time = maxf(0.0, _banner_time - get_physics_process_delta_time())
	var phase := "ground"
	if player.mode == Actor.Mode.PLANE:
		phase = "plane"
	elif player.mode == Actor.Mode.FALL:
		phase = "fall"
	elif player.mode == Actor.Mode.CHUTE:
		phase = "chute"
	var tags: Array = []
	for bot in bots:
		var head := bot.body.global_position + Vector3.UP * 1.95
		if bot.alive and not bot.frozen and bot.mode == Actor.Mode.GROUND and not camera.is_position_behind(head) and head.distance_to(camera.global_position) < 35.0:
			tags.append([camera.unproject_position(head), bot.health / 100.0])
	var def: Dictionary = player.current_def()
	_update_spectator_label()
	controls.data = {
		"medkits": player.medkits, "heal_cd": _heal_cd / HEAL_COOLDOWN,
		"health": player.health, "warmth": player.warmth, "sheltered": world.sheltered(at), "over": _result, "tags": tags,
		"action": _action.get("label", "") if player.alive and not _over else "",
		"weapon": "%s  %d / %d" % [def["name"], player.ammo, player.reserve] if player.armed else "بلا سلاح",
		"slot": player.slot, "slots": [player.weapon_name(0), player.weapon_name(1)], "spread": player.current_spread(), "fov": camera.fov,
		"scope": player.aiming and player.armed and camera.fov < 25.0,
		"enemies": bots.filter(func(b: Actor) -> bool: return b.alive).size(), "radius": roundi(state["r"]),
		"yaw": _yaw, "target": _target, "me": Vector2(at.x, at.z), "phase": phase,
		"altitude": maxi(0, roundi(player.height_above_ground())), "zone_id": zone_id, "banner": _banner,
		"banner_alpha": clampf(_banner_time, 0.0, 1.0), "map_open": _map_open,
		"zone_c": state["c"], "zone_r": state["r"], "next_c": state["nc"], "next_r": state["nr"],
		"zone_status": state["zone_status"], "zone_timer": roundi(state["zone_timer"]),
		"plane_a": _plane_from, "plane_b": _plane_to, "plane_now": Vector2(_plane_position().x, _plane_position().z),
	}
	controls.active = {}
	if player.slot >= 0:
		controls.active["slot%d" % player.slot] = true
	if _auto_run:
		controls.active["run"] = true
	if _aim:
		controls.active["aim"] = true
