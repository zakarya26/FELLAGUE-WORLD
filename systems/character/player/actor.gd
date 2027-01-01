class_name Actor
extends Node3D

## One fighter (player or bot). A brain writes the intent fields; this node moves,
## animates and shoots. Shooting is split so a server can own it later:
## fire() asks, resolve_shot() decides, apply_hit() is the only place damage is dealt.

signal died(actor: Actor)
signal scored(killed: bool)
signal hurt
signal landed
signal dropped(weapon_id: String)

const Weapons = preload("res://systems/combat/weapons/weapons.gd")
const Settings = preload("res://systems/optimization/settings.gd")
const CHARACTER_SCENE: PackedScene = preload("res://scenes/characters/player/fellague_character.tscn")
const PARACHUTE: PackedScene = preload("res://assets/characters/equipment/parachute.glb")
const HOLSTER: PackedScene = preload("res://assets/weapons/holster.glb")
## Backpack tiers: none, small, large. Depth = how far behind the t8 bone the pack sits;
## GUN_DEPTH = how far behind it a slung gun hangs (clear of the pack).
const PACK_MODELS: Array = [null, preload("res://assets/equipment/backpack_small.glb"), preload("res://assets/equipment/backpack_large.glb")]
const PACK_DEPTH := [0.0, 0.21, 0.25]
const GUN_DEPTH := [0.15, 0.40, 0.48]
const PACK_MEDKITS := [2, 4, 6]
const PACK_AMMO := [1.0, 1.5, 2.0]
enum Stance { STAND, CROUCH, PRONE }
enum Mode { GROUND, PLANE, FALL, CHUTE }
## bones that must rest on the ground while lying down: [bone, radius]
## Hand bone -> gun, measured from the Aim / Pistol_Aim clips so the barrel points
## forward there and follows the hand in every other clip (walk, run, reload, draw).
const GRIP_RIFLE := Basis(Vector3(0.113, -0.217, -0.970), Vector3(-0.987, 0.087, -0.134), Vector3(0.113, 0.972, -0.205))
const GRIP_PISTOL := Basis(Vector3(0.075, -0.380, -0.922), Vector3(-0.994, 0.047, -0.100), Vector3(0.081, 0.924, -0.374))
const FIT_BONES := [["HeadSocket", 0.11], ["t1", 0.13], ["Sacrum", 0.12], ["l_talus", 0.06], ["r_talus", 0.06],
	["l_tibia", 0.06], ["r_tibia", 0.06], ["l_lunate", 0.045], ["r_lunate", 0.045]]

var move: Vector3 = Vector3.ZERO
var yaw: float = 0.0
var sprinting: bool = false
var aiming: bool = false
var stance: Stance = Stance.STAND

var net_id: int = 0
## 0 = human player; 1..4 = AI squads. Same-team fighters never damage each other.
var team_id: int = 0
var health: float = 100.0
var medkits: int = 0                 # carried healing kits, used with the heal button
var alive: bool = true
var damage_scale: float = 1.0
var spread_scale: float = 1.0
var grip: float = 55.0
var pitch: float = 0.0
var shooting: float = 0.0
var warmth: float = 100.0
var vaulting: bool = false
var body: FellagueCharacter
var guns: Array = [null, null]
var mode: Mode = Mode.GROUND
var air_velocity: Vector3 = Vector3.ZERO
var ground_height: Callable
var frozen: bool = false
var holster: Node3D
var _chute: Node3D
var kick: Vector2 = Vector2.ZERO        # camera recoil to apply (degrees: pitch, yaw)
var _network_correction_remaining: Vector3 = Vector3.ZERO
var _network_correction_active: bool = false

var backpack: int = 0                  # 0 none, 1 small, 2 large
var _pack: Node3D
var slot: int = -1                      # equipped slot, -1 = unarmed
var bag: Array = [{}, {}]               # per slot: {id, ammo, reserve}

var gun: Node3D:
	get:
		return guns[slot] if slot >= 0 else null
var armed: bool:
	get:
		return slot >= 0
var ammo: int:
	get:
		return int(bag[slot]["ammo"]) if slot >= 0 else 0
var reserve: int:
	get:
		return int(bag[slot]["reserve"]) if slot >= 0 else 0

var _lock: float = 0.0
var _fire_wait: float = 0.0
var _draw_wait: float = 0.0
var _bloom: float = 0.0
var _shot_number: int = 0
var _clip: StringName = &""
var _network_animation_clip: StringName = &""
var _network_stop_until_msec: int = 0
var _reloading: bool = false
var _vault_from: Vector3
var _vault_to: Vector3
var _vault_height: float = 0.0
var _vault_time: float = 0.0

func setup(start: Vector3, shirt: Color) -> void:
	if NetSession.connected and not NetSession.is_server:
		net_id = multiplayer.get_unique_id()
		if not NetSession.combat_event_received.is_connected(_on_network_combat_event):
			NetSession.combat_event_received.connect(_on_network_combat_event)
		if not NetSession.local_state_reconciled.is_connected(_on_network_state_reconciled):
			NetSession.local_state_reconciled.connect(_on_network_state_reconciled)
		if not NetSession.authoritative_player_state_restored.is_connected(_on_authoritative_player_state_restored):
			NetSession.authoritative_player_state_restored.connect(_on_authoritative_player_state_restored)
	body = CHARACTER_SCENE.instantiate() as FellagueCharacter
	body.position = start
	add_child(body)
	body.collision_layer = 2
	body.collision_mask = 3
	body.floor_max_angle = deg_to_rad(50.0)
	body.floor_snap_length = 0.5
	add_to_group("fighters")
	body.set_meta("actor", self)
	if NetSession.connected and not NetSession.is_server and net_id == multiplayer.get_unique_id():
		var restored_state := NetSession.get_client_player_state()
		if not restored_state.is_empty():
			_apply_authoritative_player_restore({"state": restored_state, "combat": {}, "inventory": NetSession.get_client_inventory(), "loadout": NetSession.get_client_loadout(net_id)})
	var collision := body.get_node("CollisionShape3D") as CollisionShape3D
	collision.shape = collision.shape.duplicate()
	var cloth := StandardMaterial3D.new()
	cloth.albedo_color = shirt
	cloth.cull_mode = BaseMaterial3D.CULL_DISABLED
	if body.garment_mesh(&"shirt") != null:
		body.garment_mesh(&"shirt").material_override = cloth
	holster = HOLSTER.instantiate() as Node3D
	add_child(holster)

func _on_authoritative_player_state_restored(snapshot: Dictionary) -> void:
	if net_id != multiplayer.get_unique_id() or body == null or not is_instance_valid(body):
		return
	_apply_authoritative_player_restore(snapshot)

func _apply_authoritative_player_restore(snapshot: Dictionary) -> void:
	if body == null or not is_instance_valid(body):
		return
	var state: Dictionary = snapshot.get("state", {})
	var combat: Dictionary = snapshot.get("combat", {})
	var restored_position: Variant = state.get("position", null)
	if restored_position is Vector3 and is_finite(restored_position.x) and is_finite(restored_position.y) and is_finite(restored_position.z):
		body.global_position = restored_position
		yaw = float(state.get("yaw", yaw))
		pitch = clampf(float(state.get("pitch", pitch)), -PI * 0.49, PI * 0.49)
		body.rotation.y = yaw
		team_id = int(combat.get("team_id", state.get("team_id", team_id)))
		health = clampf(float(combat.get("health", health)), 0.0, 100.0)
		alive = bool(combat.get("alive", state.get("alive", alive)))
	var restored_inventory: Variant = snapshot.get("inventory", {})
	if restored_inventory is Dictionary:
		apply_network_inventory(restored_inventory)
	var restored_loadout: Variant = snapshot.get("loadout", {})
	if restored_loadout is Dictionary:
		apply_network_loadout(restored_loadout)
	var ammo_by_weapon: Dictionary = combat.get("ammo", {})
	var reserve_by_weapon: Dictionary = combat.get("reserve", {})
	for index in bag.size():
		var weapon_id := str(bag[index].get("id", ""))
		if weapon_id.is_empty():
			continue
		bag[index]["ammo"] = maxi(0, int(ammo_by_weapon.get(weapon_id, bag[index].get("ammo", 0))))
		var ammo_item := "rifle_ammo"
		match weapon_id:
			"pistol": ammo_item = "pistol_ammo"
			"shotgun": ammo_item = "shotgun_shells"
		bag[index]["reserve"] = maxi(0, int(reserve_by_weapon.get(weapon_id, restored_inventory.get(ammo_item, bag[index].get("reserve", 0)))))
	_network_correction_remaining = Vector3.ZERO
	_network_correction_active = false

func _on_network_combat_event(event: Dictionary) -> void:
	var event_type := String(event.get("type", ""))
	if event_type == "heal" and int(event.get("player", -1)) == net_id:
		health = clampf(float(event.get("health", health)), 0.0, 100.0)
	if int(event.get("shooter", -1)) == net_id and event.has("weapon"):
		var weapon_id := String(event.get("weapon", ""))
		for index in bag.size():
			if String(bag[index].get("id", "")) == weapon_id:
				if event.has("ammo"):
					bag[index]["ammo"] = int(event["ammo"])
				if event.has("reserve"):
					bag[index]["reserve"] = int(event["reserve"])
				if event_type == "reload_started" and index == slot:
					_begin_reload_animation()
				break
	if int(event.get("victim", -1)) == net_id:
		var authoritative_health := clampf(float(event.get("health", health)), 0.0, 100.0)
		if authoritative_health < health:
			take_damage(health - authoritative_health)

# ------------------------------------------------------------ inventory
## Rebuild the local presentation from the server-owned inventory snapshot.
## This never creates or drops server items; it only updates this client's visuals/HUD.
func apply_network_inventory(inventory: Dictionary) -> void:
	if not NetSession.connected or NetSession.is_server:
		return
	medkits = int(inventory.get("medkit", 0))
	var desired_ids: Array[String] = []
	for pair in [["rifle", "ak"], ["smg", "smg"], ["shotgun", "shotgun"], ["sniper", "sniper"], ["pistol", "pistol"]]:
		if int(inventory.get(pair[0], 0)) > 0 and desired_ids.size() < 2:
			desired_ids.append(String(pair[1]))
	var next_bag: Array = [{}, {}]
	var next_guns: Array = [null, null]
	for index in desired_ids.size():
		var weapon_id := desired_ids[index]
		var previous_index := -1
		for old_index in bag.size():
			if String(bag[old_index].get("id", "")) == weapon_id:
				previous_index = old_index
				break
		var definition: Dictionary = Weapons.DEFS[weapon_id]
		var old_ammo := int(bag[previous_index].get("ammo", definition["mag"])) if previous_index >= 0 else int(definition["mag"])
		var ammo_item := "rifle_ammo"
		match weapon_id:
			"pistol": ammo_item = "pistol_ammo"
			"shotgun": ammo_item = "shotgun_shells"
		var reserve_count := int(inventory.get(ammo_item, 0))
		next_bag[index] = {"id": weapon_id, "ammo": mini(old_ammo, int(definition["mag"])), "reserve": reserve_count}
		if previous_index >= 0 and guns[previous_index] != null and is_instance_valid(guns[previous_index]):
			next_guns[index] = guns[previous_index]
		else:
			next_guns[index] = Weapons.MODELS[weapon_id].instantiate()
			add_child(next_guns[index])
	for old_index in guns.size():
		var old_gun: Node3D = guns[old_index] as Node3D
		if old_gun != null and is_instance_valid(old_gun) and not next_guns.has(old_gun):
			old_gun.queue_free()
	bag = next_bag
	guns = next_guns
	if slot >= 0 and (slot >= bag.size() or bag[slot].is_empty()):
		slot = -1

func apply_network_loadout(loadout: Dictionary) -> void:
	if not NetSession.connected or NetSession.is_server:
		return
	var backpack_id := str(loadout.get("backpack", "backpack_small"))
	var new_backpack := 2 if backpack_id == "backpack_large" else 1
	if backpack != new_backpack:
		backpack = new_backpack
		if _pack != null and is_instance_valid(_pack):
			_pack.queue_free()
		_pack = PACK_MODELS[backpack].instantiate() as Node3D
		add_child(_pack)
	var wanted_weapon := str(loadout.get("weapon", ""))
	if wanted_weapon == "rifle":
		wanted_weapon = "ak"
	var wanted_slot := -1
	for index in bag.size():
		if String(bag[index].get("id", "")) == wanted_weapon and wanted_weapon != "":
			wanted_slot = index
			break
	# Remote actors receive the authoritative loadout but not the owner's private
	# inventory snapshot. Create a presentation-only weapon entry when necessary.
	if wanted_weapon != "" and wanted_slot < 0 and Weapons.DEFS.has(wanted_weapon) and Weapons.MODELS.has(wanted_weapon):
		var target_slot := 0
		var old_gun: Node3D = guns[target_slot] as Node3D
		if old_gun != null and is_instance_valid(old_gun):
			old_gun.queue_free()
		bag[target_slot] = {"id": wanted_weapon, "ammo": int(Weapons.DEFS[wanted_weapon].get("mag", 0)), "reserve": 0}
		guns[target_slot] = Weapons.MODELS[wanted_weapon].instantiate() as Node3D
		add_child(guns[target_slot])
		wanted_slot = target_slot
	if wanted_slot != slot:
		slot = wanted_slot
		_reloading = false
		_draw_wait = 0.3 if slot >= 0 else 0.0

func current_def() -> Dictionary:
	return Weapons.DEFS[bag[slot]["id"]] if slot >= 0 else {}

func weapon_name(index: int) -> String:
	return Weapons.DEFS[bag[index]["id"]]["name"] if not bag[index].is_empty() else ""

func medkit_cap() -> int:
	return int(PACK_MEDKITS[backpack])

func ammo_factor() -> float:
	return float(PACK_AMMO[backpack])

## Any weapon fits either hand slot. A full inventory swaps the weapon in hand (or slot 0).
func give_weapon(id: String) -> void:
	var def: Dictionary = Weapons.DEFS[id]
	for i in 2:
		if bag[i].get("id", "") == id:
			bag[i]["reserve"] = mini(int(bag[i]["reserve"]) + int(def["mag"]) * 2, int(float(def["reserve"]) * ammo_factor()))
			return
	var target := -1
	for i in 2:
		if bag[i].is_empty():
			target = i
			break
	if target < 0:
		target = slot if slot >= 0 else 0
		dropped.emit(String(bag[target]["id"]))     # the old weapon goes to the ground
		if guns[target] != null:
			guns[target].queue_free()
			guns[target] = null
	bag[target] = {"id": id, "ammo": def["mag"], "reserve": def["reserve"]}
	guns[target] = Weapons.MODELS[id].instantiate()
	add_child(guns[target])
	if slot == target:
		slot = -1
	if slot < 0:
		equip(target, true)

## Returns false when the pack on the back is already as good or better.
func give_backpack(level: int) -> bool:
	if level <= backpack:
		return false
	if backpack > 0:
		dropped.emit("backpack%d" % backpack)
	backpack = level
	if _pack != null:
		_pack.queue_free()
	_pack = (PACK_MODELS[level] as PackedScene).instantiate() as Node3D
	add_child(_pack)
	return true

func add_ammo() -> void:
	for entry: Dictionary in bag:
		if not entry.is_empty():
			var def: Dictionary = Weapons.DEFS[entry["id"]]
			entry["reserve"] = mini(int(entry["reserve"]) + int(def["mag"]), int(float(def["reserve"]) * ammo_factor()))

func low_ammo() -> bool:
	for entry: Dictionary in bag:
		if not entry.is_empty() and int(entry["reserve"]) < int(Weapons.DEFS[entry["id"]]["mag"]) * 2:
			return true
	return false

## Everything this fighter would leave on the ground when killed.
func carried_loot() -> Array:
	var out: Array = []
	for entry: Dictionary in bag:
		if not entry.is_empty():
			out.append(String(entry["id"]))
	if backpack > 0:
		out.append("backpack%d" % backpack)
	return out

func equip(index: int, silent: bool = false) -> void:
	if not alive or bag[index].is_empty() or index == slot:
		return
	if NetSession.connected and not NetSession.is_server and NetSession.match_started:
		var requested_id := String(bag[index]["id"])
		NetSession.request_equip_item("rifle" if requested_id == "ak" else requested_id)
		return
	slot = index
	_reloading = false
	_draw_wait = 0.3
	if not silent:
		_one_shot(&"Draw_Pistol" if current_def()["pose"] == "Pistol_" else &"Draw_Rifle")

func swap_weapon() -> void:
	if slot < 0:
		# bare-handed: draw whatever is carried, primary first
		for index in 2:
			if not bag[index].is_empty():
				equip(index)
				return
	elif not bag[1 - slot].is_empty():
		_lock = 0.0          # a swap cancels a reload in progress
		equip(1 - slot)

func reload() -> void:
	var def := current_def()
	if not alive or slot < 0 or _lock > 0.0 or ammo >= int(def["mag"]) or reserve <= 0:
		return
	if NetSession.connected and not NetSession.is_server and NetSession.match_started:
		NetSession.request_authoritative_reload(String(bag[slot]["id"]))
		return
	_begin_reload_animation()

func _begin_reload_animation() -> void:
	if slot < 0 or _reloading:
		return
	var def := current_def()
	_reloading = true
	var clip: StringName = &"Pistol_Reload" if def["pose"] == "Pistol_" else &"Reload"
	_one_shot(clip, float(def["reload"]))

func forward() -> Vector3:
	return Vector3(sin(body.visual_rig.rotation.y), 0.0, cos(body.visual_rig.rotation.y))

func chest() -> Vector3:
	var height: float = [1.25, 0.85, 0.3][stance]
	return body.global_position + Vector3.UP * height

## Spread now, in degrees: aiming and standing still are tight; moving and firing open it up.
func current_spread() -> float:
	if slot < 0:
		return 0.0
	var def := current_def()
	var base: float = def["ads"] if aiming else def["hip"]
	var moving := Vector2(body.velocity.x, body.velocity.z).length() > 0.8
	# Multiplayer stance spread bonuses stay disabled until the server also owns
	# authoritative posture/hitbox replication. Movement penalties are server-enforced.
	var stance_factor := 0.7 if stance != Stance.STAND and not NetSession.connected else 1.0
	return base * (1.0 + _bloom) * (1.5 if moving else 1.0) * stance_factor * spread_scale

func set_stance(next: Stance) -> void:
	if not alive or not body.is_on_floor():
		return
	var height: float = [1.65, 1.15, 0.56][next]
	if height > [1.65, 1.15, 0.56][stance]:
		var query := PhysicsRayQueryParameters3D.create(
			body.global_position + Vector3.UP * 0.3, body.global_position + Vector3.UP * height, 1)
		if not get_world_3d().direct_space_state.intersect_ray(query).is_empty():
			return
	stance = next
	var collision := body.get_node("CollisionShape3D") as CollisionShape3D
	var capsule := collision.shape as CapsuleShape3D
	capsule.radius = 0.26
	capsule.height = height
	collision.position.y = height * 0.5

func jump() -> void:
	if vaulting:
		return
	if stance != Stance.STAND:
		set_stance(Stance.STAND)
	elif alive and body.is_on_floor():
		body.velocity.y = 4.6

## Continuous climb through a window or over a low wall (never a teleport).

## Continuous climb through a window or over a low wall (never a teleport).
func vault(to: Vector3, height: float) -> void:
	if not alive or vaulting or _lock > 0.0 or stance != Stance.STAND or not body.is_on_floor():
		return
	# the landing spot must be free
	var probe := CapsuleShape3D.new()
	probe.radius = 0.22
	probe.height = 1.4
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = probe
	query.transform = Transform3D(Basis.IDENTITY, to + Vector3.UP * 0.9)
	query.collision_mask = 1
	if not get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty():
		return
	vaulting = true
	_vault_from = body.global_position
	_vault_to = to
	_vault_height = height
	_vault_time = 0.0
	body.velocity = Vector3.ZERO
	var way := to - _vault_from
	body.visual_rig.rotation.y = atan2(way.x, way.z)
	_clip = &"Vault"
	body.animation_player.speed_scale = 1.0
	body.animation_player.stop(true)
	body.play_character_animation(&"Vault", 0.08)

func _vault_step(delta: float) -> void:
	_vault_time = minf(1.0, _vault_time + delta / 0.9)
	var at := _vault_from.lerp(_vault_to, smoothstep(0.0, 1.0, _vault_time))
	at.y += sin(PI * _vault_time) * _vault_height
	body.global_position = at
	if _vault_time >= 1.0:
		vaulting = false

## bone from, bone to, radius, damage multiplier
const HITBOXES := [
	["HeadSocket", "HeadSocket", 0.12, 2.0], ["t1", "Sacrum", 0.17, 1.0], ["l_humerus", "r_humerus", 0.09, 1.0],
	["l_femur", "l_tibia", 0.085, 0.75], ["l_tibia", "l_talus", 0.07, 0.6], ["r_femur", "r_tibia", 0.085, 0.75],
	["r_tibia", "r_talus", 0.07, 0.6], ["l_humerus", "l_ulna", 0.065, 0.6], ["l_ulna", "l_lunate", 0.05, 0.6],
	["r_humerus", "r_ulna", 0.065, 0.6], ["r_ulna", "r_lunate", 0.05, 0.6],
]

func _bone(bone_name: String) -> Vector3:
	if body == null or not is_instance_valid(body):
		return global_position
	var at := body.get_bone_world_position(StringName(bone_name))
	return at + Vector3.UP * 0.05 if bone_name == "HeadSocket" else at

## Exact test against the animated body. Returns (distance, multiplier); distance -1 = miss.
func ray_hit(origin: Vector3, direction: Vector3, grow: float = 0.0) -> Vector2:
	var best := Vector2(-1.0, 0.0)
	var end := origin + direction * 100.0
	for box: Array in HITBOXES:
		var from := _bone(box[0])
		var to := _bone(box[1])
		var on_ray: Vector3
		var gap: float
		if from.distance_to(to) < 0.01:
			on_ray = Geometry3D.get_closest_point_to_segment(from, origin, end)
			gap = on_ray.distance_to(from)
		else:
			var pair := Geometry3D.get_closest_points_between_segments(origin, end, from, to)
			on_ray = pair[0]
			gap = pair[0].distance_to(pair[1])
		var distance := origin.distance_to(on_ray)
		if gap <= float(box[2]) + grow and (best.x < 0.0 or distance < best.x):
			best = Vector2(distance, box[3])
	return best

## The first fighter on the ray that is not hidden behind the world.
func first_on_ray(origin: Vector3, direction: Vector3, reach: float, grow: float = 0.0) -> Dictionary:
	var query := PhysicsRayQueryParameters3D.create(origin, origin + direction * reach, 1)
	var wall := get_world_3d().direct_space_state.intersect_ray(query)
	var end: Vector3 = wall.get("position", origin + direction * reach)
	var best := origin.distance_to(end)
	var victim: Actor = null
	var multiplier := 1.0
	for node in get_tree().get_nodes_in_group("fighters"):
		var other := node as Actor
		if other == self or not other.alive or other.team_id == team_id:
			continue
		var hit := other.ray_hit(origin, direction, grow)
		if hit.x >= 0.0 and hit.x < best:
			best = hit.x
			victim = other
			multiplier = hit.y
	if victim != null:
		end = origin + direction * best
	return {"victim": victim, "multiplier": multiplier, "end": end}

## Trigger. Returns true when a shot (or punch) actually left.
func fire(origin: Vector3, direction: Vector3) -> bool:
	if not alive or vaulting or mode != Mode.GROUND or _lock > 0.0 or _fire_wait > 0.0 or _draw_wait > 0.0:
		return false
	if slot < 0:
		return _punch()
	var def := current_def()
	if ammo <= 0:
		reload()
		return false
	bag[slot]["ammo"] = ammo - 1
	_fire_wait = float(def["rate"])
	shooting = 0.4
	_shot_number += 1
	var spread := current_spread()
	_bloom = minf(_bloom + 0.12, 1.0)
	kick = Vector2(float(def["recoil"]) * randf_range(0.8, 1.2), float(def["recoil"]) * randf_range(-0.35, 0.35))
	var muzzle := gun.global_position + gun.global_transform.basis * Vector3(0.0, 0.052, float(def["muzzle"]))
	_muzzle_effects(muzzle, float(def["sound"]))
	if NetSession.connected and not NetSession.is_server and NetSession.match_started:
		NetSession.request_authoritative_shot(String(def["id"]) if def.has("id") else String(bag[slot]["id"]))
		_tracer(muzzle, muzzle + direction * float(def["range"]))
		return true
	var total: Dictionary = {}
	for pellet in int(def["pellets"]):
		var shot := Weapons.spread_direction(direction, spread, Weapons.shot_seed(net_id, _shot_number, pellet))
		var hit := resolve_shot(origin, shot, def)
		_tracer(muzzle, hit["end"])
		var victim: Actor = hit["victim"]
		if victim != null:
			total[victim] = float(total.get(victim, 0.0)) + float(hit["damage"])
	for victim: Actor in total:
		apply_hit(victim, float(total[victim]))
	return true

## The rule for one projectile. Pure aside from the physics query, so a server can run it.
func resolve_shot(origin: Vector3, direction: Vector3, def: Dictionary) -> Dictionary:
	var found := first_on_ray(origin, direction, float(def["range"]))
	var distance := origin.distance_to(found["end"])
	var amount := Weapons.damage_at(def, distance) * float(found["multiplier"]) * damage_scale
	if float(found["multiplier"]) > 1.0:
		amount *= float(def["head"]) / 2.0
	return {"victim": found["victim"], "end": found["end"], "damage": amount}

## The only place health is taken away (the server's job in an online game).
func apply_hit(victim: Actor, amount: float) -> void:
	if victim.alive and victim.team_id != team_id:
		victim.take_damage(amount)
		scored.emit(not victim.alive)

func _punch() -> bool:
	body.visual_rig.rotation.y = yaw + PI
	_fire_wait = 0.65
	_one_shot(&"Brutal_Assassination")
	var found := first_on_ray(chest(), forward(), 1.3, 0.2)
	if found["victim"] != null:
		apply_hit(found["victim"], 25.0 * damage_scale)
	return true

static var _shot_stream: AudioStreamWAV

static func shot_stream() -> AudioStreamWAV:
	if _shot_stream == null:
		var samples := 5500
		var data := PackedByteArray()
		data.resize(samples * 2)
		var low := 0.0
		for i in samples:
			low = lerpf(low, randf_range(-1.0, 1.0), 0.45)
			data.encode_s16(i * 2, int(clampf(low * exp(-i / 800.0) * 1.6, -1.0, 1.0) * 26000.0))
		_shot_stream = AudioStreamWAV.new()
		_shot_stream.format = AudioStreamWAV.FORMAT_16_BITS
		_shot_stream.mix_rate = 22050
		_shot_stream.data = data
	return _shot_stream

func _muzzle_effects(at: Vector3, tone: float) -> void:
	var flash := OmniLight3D.new()
	flash.light_color = Color(1.0, 0.7, 0.3)
	flash.light_energy = 3.0
	flash.omni_range = 4.0
	add_child(flash)
	flash.global_position = at
	get_tree().create_timer(0.05).timeout.connect(flash.queue_free)
	var burst := QuadMesh.new()
	var spark := randf_range(0.28, 0.42) * (0.6 + tone * 0.3)
	burst.size = Vector2(spark, spark)
	var muzzle_material: StandardMaterial3D = StandardMaterial3D.new()
	muzzle_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	muzzle_material.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	muzzle_material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	muzzle_material.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	muzzle_material.albedo_texture = Settings.soft_dot()
	muzzle_material.albedo_color = Color(1.0, 0.72, 0.32, 1.0)
	burst.material = muzzle_material
	var sprite := MeshInstance3D.new()
	sprite.mesh = burst
	sprite.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(sprite)
	sprite.global_position = at
	get_tree().create_timer(0.05).timeout.connect(sprite.queue_free)
	var sound := AudioStreamPlayer3D.new()
	sound.stream = shot_stream()
	sound.pitch_scale = tone
	sound.unit_size = 8.0
	sound.max_polyphony = 2
	add_child(sound)
	sound.global_position = at
	sound.finished.connect(sound.queue_free)
	sound.play()

func _tracer(from: Vector3, to: Vector3) -> void:
	if from.distance_to(to) < 0.5:
		return
	var mesh := BoxMesh.new()
	mesh.size = Vector3(0.016, 0.016, from.distance_to(to))
	var glow := StandardMaterial3D.new()
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glow.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	glow.albedo_color = Color(1.0, 0.8, 0.3)
	glow.cull_mode = BaseMaterial3D.CULL_DISABLED
	mesh.material = glow
	var line := MeshInstance3D.new()
	line.mesh = mesh
	add_child(line)
	line.look_at_from_position((from + to) * 0.5, to)
	get_tree().create_timer(0.05).timeout.connect(line.queue_free)

func take_damage(amount: float) -> void:
	if not alive:
		return
	health = maxf(0.0, health - amount)
	hurt.emit()
	if health <= 0.0:
		alive = false
		for g: Node3D in guns:
			if g != null:
				g.visible = false
		if _pack != null:
			_pack.visible = false
		body.collision_layer = 0
		body.collision_mask = 1
		_one_shot(&"Standing_Death_Forward")
		died.emit(self)

func take_kick() -> Vector2:
	var result := kick
	kick = Vector2.ZERO
	return result

func _one_shot(clip: StringName, duration: float = -1.0) -> void:
	var length := body.animation_length(clip)
	_lock = length if duration < 0.0 else duration
	_clip = clip
	body.animation_player.speed_scale = 1.0 if duration < 0.0 or length <= 0.0 else length / duration
	body.animation_player.stop(true)
	body.play_character_animation(clip, 0.08)

func _play(clip: StringName, rate: float = 1.0) -> void:
	body.animation_player.speed_scale = rate
	if _clip != clip:
		_clip = clip
		body.play_character_animation(clip, 0.15)


## Apply only the coarse animation state derived and replicated by the server.
## Clients never submit clip names or animation timing to influence hit validation.
func apply_network_animation_state(remote_stance: int, remote_aiming: bool, locomotion_state: int, horizontal_speed: float, vertical_speed: float) -> void:
	if body == null or not is_instance_valid(body) or body.animation_player == null or net_id == multiplayer.get_unique_id() or not alive:
		return
	stance = clampi(remote_stance, Stance.STAND, Stance.PRONE)
	aiming = remote_aiming
	var safe_speed := clampf(horizontal_speed, 0.0, 12.0)
	if _network_animation_clip == &"Rifle_Run_To_Stop" and safe_speed <= 0.55 and Time.get_ticks_msec() < _network_stop_until_msec:
		return
	_network_stop_until_msec = 0
	var clip: StringName = &"Stand_Idle"
	var prefix := String(current_def().get("pose", "Rifle_")) if slot >= 0 else ""
	if locomotion_state == 2:
		clip = &"Jump_Descend" if vertical_speed < -1.5 else &"Jump_Up"
	elif stance == Stance.PRONE:
		clip = &"Crawl_Forward" if safe_speed > 0.55 else &"Prone_Idle"
	elif stance == Stance.CROUCH:
		clip = &"Crouch_Walk" if safe_speed > 0.55 else (&"Pistol_Kneeling_Idle" if slot >= 0 and prefix == "Pistol_" else &"Crouch")
	elif safe_speed <= 0.55:
		if slot >= 0 and prefix == "Rifle_" and _network_animation_clip == &"Rifle_Run":
			clip = &"Rifle_Run_To_Stop"
		else:
			clip = (&"Aim" if aiming else &"Stand_Idle") if slot < 0 else (StringName(prefix + "Idle") if not aiming else (&"Pistol_Aim" if prefix == "Pistol_" else &"Aim"))
	elif safe_speed >= 5.0:
		clip = &"Unarmed_Run_Forward" if slot < 0 else StringName(prefix + "Run")
	elif safe_speed >= 2.0:
		clip = &"Run" if slot < 0 else StringName(prefix + "Run")
	else:
		clip = &"Walk" if slot < 0 else StringName(prefix + "Walk")
	if clip != _network_animation_clip:
		_network_animation_clip = clip
		body.play_character_animation(clip, 0.12)
		if clip == &"Rifle_Run_To_Stop":
			_network_stop_until_msec = Time.get_ticks_msec() + roundi(body.animation_length(clip) * 1000.0)
	body.animation_player.speed_scale = clampf(safe_speed / 3.5, 0.75, 1.35) if locomotion_state == 1 else 1.0

func _physics_process(delta: float) -> void:
	if body == null:
		return
	_fire_wait -= delta
	_draw_wait = maxf(0.0, _draw_wait - delta)
	_bloom = maxf(0.0, _bloom - delta * 1.6)
	shooting = maxf(0.0, shooting - delta)
	if _lock > 0.0:
		_lock -= delta
		if _lock <= 0.0 and _reloading:
			_reloading = false
			if not (NetSession.connected and not NetSession.is_server and NetSession.match_started):
				var def := current_def()
				var count := mini(int(def["mag"]) - ammo, reserve)
				bag[slot]["ammo"] = ammo + count
				bag[slot]["reserve"] = reserve - count
	if not alive:
		move = Vector3.ZERO
		vaulting = false
	if mode != Mode.GROUND:
		if mode != Mode.PLANE:
			_air_step(delta)
		return
	if vaulting:
		_vault_step(delta)
		return
	var speed := 6.2
	if stance == Stance.CROUCH:
		speed = 1.7
	elif stance == Stance.PRONE:
		speed = 0.6
	elif aiming:
		speed = 2.8
	elif move.length() < 0.45:
		speed = 1.6
	elif shooting > 0.0:
		speed = 3.8
	elif sprinting:
		speed = 9.2
	if slot >= 0 and stance == Stance.STAND:
		speed *= float(current_def()["move"])
	var wanted := move.normalized() * speed if move.length() > 0.1 else Vector3.ZERO
	body.velocity.x = move_toward(body.velocity.x, wanted.x, grip * delta)
	body.velocity.z = move_toward(body.velocity.z, wanted.z, grip * delta)
	if not body.is_on_floor():
		body.velocity.y -= 9.8 * delta
	body.move_and_slide()
	if NetSession.connected and not NetSession.is_server and NetSession.match_started and net_id == multiplayer.get_unique_id():
		_apply_network_reconciliation(delta)
		NetSession.submit_local_state(body.global_position, yaw, pitch, alive, aiming, int(stance))
	# safety net: if anything ever lets a fighter slip under the terrain, put them back on top
	if ground_height.is_valid():
		var floor_y: float = ground_height.call(body.global_position.x, body.global_position.z)
		if body.global_position.y < floor_y - 3.5:
			body.global_position.y = floor_y + 0.5
			body.velocity.y = 0.0

	if alive:
		# 360 degrees: run toward the stick; face the camera only while aiming or shooting
		var combat := aiming or shooting > 0.0
		var target := body.visual_rig.rotation.y
		if combat:
			target = yaw + PI
		elif wanted != Vector3.ZERO:
			target = atan2(wanted.x, wanted.z)
		body.visual_rig.rotation.y = lerp_angle(body.visual_rig.rotation.y, target, 1.0 - exp(-20.0 * delta))
		if _lock <= 0.0:
			_animate(wanted.length())
		_place_guns(combat)
		_ground_fit(delta)

## Apply server correction over a short bounded interval to avoid visible rubber-banding.
## Large discrepancies are treated as a hard resync because smoothing them would preserve
## an invalid client position for too long.
func _on_network_state_reconciled(_authoritative_position: Vector3, position_error: Vector3, _acknowledged_input_sequence: int) -> void:
	if body == null or not is_instance_valid(body) or net_id != multiplayer.get_unique_id():
		return
	var correction := position_error
	if correction.length() <= 0.12:
		return
	if correction.length() > 5.0:
		body.global_position += correction
		_network_correction_remaining = Vector3.ZERO
		_network_correction_active = false
		return
	_network_correction_remaining = correction
	_network_correction_active = true

func _apply_network_reconciliation(delta: float) -> void:
	if not _network_correction_active or delta <= 0.0:
		return
	var remaining := _network_correction_remaining.length()
	if remaining <= 0.015:
		_network_correction_remaining = Vector3.ZERO
		_network_correction_active = false
		return
	var max_step := minf(0.32, remaining * clampf(delta / 0.12, 0.0, 1.0))
	var step := _network_correction_remaining.normalized() * max_step
	body.global_position += step
	_network_correction_remaining -= step

## Torso axes from the animated bones: x = left, y = up, z = forward.
func _torso_axes() -> Basis:
	var up := (_bone("t1") - _bone("Sacrum")).normalized()
	var left := (_bone("l_humerus") - _bone("r_humerus")).normalized()
	var forward_axis := left.cross(up).normalized()
	left = up.cross(forward_axis).normalized()
	return Basis(left, up, forward_axis)

## Held guns follow the right hand bone. Carried guns hang on the back with the muzzle
## pointing down (one toward each leg, crossing like an X); a pistol rides in the hip
## holster; the backpack sits between the back and the guns.
func _place_guns(combat: bool) -> void:
	var torso := _torso_axes()
	var left := torso.x
	var up := torso.y
	var forward_axis := torso.z
	var hip := _bone("Sacrum")
	var hand := body.socket(&"right_hand")
	var holster_used := false
	var has_pistol := false
	for entry: Dictionary in bag:
		if not entry.is_empty() and Weapons.DEFS[entry["id"]]["pose"] == "Pistol_":
			has_pistol = true
	holster.visible = alive and has_pistol
	holster.global_transform = Transform3D(torso, hip - left * 0.2 + up * 0.0)
	if _pack != null:
		_pack.visible = alive
		var out := -forward_axis
		_pack.global_transform = Transform3D(Basis(up.cross(out), up, out), _bone("t8") + out * float(PACK_DEPTH[backpack]) - up * 0.02)
	for i in 2:
		var g := guns[i] as Node3D
		if g == null:
			continue
		g.visible = alive
		var def: Dictionary = Weapons.DEFS[bag[i]["id"]]
		if i == slot and _draw_wait <= 0.0 and not vaulting and mode == Mode.GROUND and hand != null:
			# in the hand: the gun takes the hand bone's orientation, so it moves with every animation
			var grip_basis: Basis = GRIP_PISTOL if def["pose"] == "Pistol_" else GRIP_RIFLE
			var aim: Basis = hand.global_transform.basis.orthonormalized() * grip_basis.orthonormalized()
			if combat:
				# the arms are not pitched by the camera, so tilt the gun around the hand
				var side := Basis(Vector3.UP, body.visual_rig.global_rotation.y) * Vector3.RIGHT
				aim = Basis(side, -pitch) * aim
			g.global_transform = Transform3D(aim, hand.global_position - aim * (def["grip"] as Vector3))
		elif def["pose"] == "Pistol_" and not holster_used:
			holster_used = true
			var z2 := -up
			var y2 := forward_axis
			g.global_transform = Transform3D(Basis(y2.cross(z2), y2, z2), hip - left * 0.2 + up * 0.03)
		else:
			# slung on the back, muzzle down toward the ground, sights facing out
			var half := maxf(float(def["back_len"]) * 0.5, 0.1)
			var steep := clampf(0.5 / half, 0.35, 0.95)
			var lean := left * (1.0 if i == 0 else -1.0)
			var z := (-up * steep + lean * sqrt(1.0 - steep * steep)).normalized()
			var y := (-forward_axis - z * (-forward_axis).dot(z)).normalized()
			var depth := float(GUN_DEPTH[backpack]) + 0.035 * float(i)
			var centre := _bone("t8") - forward_axis * depth + up * 0.02
			g.global_transform = Transform3D(Basis(y.cross(z), y, z), centre - z * float(def["back_mid"]))

## Lying down: rest on the real ground instead of trusting the baked height.
func _ground_fit(delta: float) -> void:
	var target := 0.0
	if stance == Stance.PRONE or _clip == &"Prone_Enter" or _clip == &"Prone_Exit":
		var lift := -10.0
		var space := get_world_3d().direct_space_state
		for entry: Array in FIT_BONES:
			var at := _bone(entry[0])
			var query := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.6, at + Vector3.DOWN * 1.5, 1)
			var hit := space.intersect_ray(query)
			if hit.is_empty():
				continue
			lift = maxf(lift, float(hit["position"].y) + float(entry[1]) - (at.y - body.visual_rig.position.y))
		if lift > -9.0:
			target = clampf(lift, -0.15, 0.45)
	body.visual_rig.position.y = lerpf(body.visual_rig.position.y, target, 1.0 - exp(-18.0 * delta))

# ------------------------------------------------------------------ air
func set_frozen(value: bool) -> void:
	frozen = value
	set_physics_process(not value)
	body.visible = not value
	if _pack != null:
		_pack.visible = not value
	for g: Node3D in guns:
		if g != null:
			g.visible = not value

func start_plane(at: Vector3) -> void:
	mode = Mode.PLANE
	body.global_position = at
	body.velocity = Vector3.ZERO
	body.collision_layer = 0
	body.collision_mask = 0
	body.visible = false
	if _pack != null:
		_pack.visible = false
	for g: Node3D in guns:
		if g != null:
			g.visible = false
	holster.visible = false

func jump_from_plane(velocity: Vector3) -> void:
	mode = Mode.FALL
	air_velocity = velocity
	body.visible = true
	body.collision_layer = 2
	_clip = &""

func open_chute() -> void:
	if mode != Mode.FALL:
		return
	mode = Mode.CHUTE
	_chute = PARACHUTE.instantiate() as Node3D
	body.visual_rig.add_child(_chute)
	_clip = &""

func height_above_ground() -> float:
	var at := body.global_position
	return at.y - (ground_height.call(at.x, at.z) if ground_height.is_valid() else 0.0)

func _air_step(delta: float) -> void:
	var steer := Vector3(move.x, 0.0, move.z)
	var wanted: Vector3
	var drop: float
	if mode == Mode.FALL:
		var dive := steer.length() > 0.6
		wanted = steer * (30.0 if dive else 20.0)
		drop = -52.0 if dive else -40.0
	else:
		# Faster parachute descent: the aircraft flies high, so keep deployment
		# time reasonable while retaining full horizontal steering control.
		wanted = steer * 16.0 + forward() * 4.0
		drop = -16.0
	air_velocity.x = move_toward(air_velocity.x, wanted.x, 16.0 * delta)
	air_velocity.z = move_toward(air_velocity.z, wanted.z, 16.0 * delta)
	air_velocity.y = move_toward(air_velocity.y, drop, 30.0 * delta)
	var before := body.global_position
	body.global_position = before + air_velocity * delta
	var flat := Vector2(air_velocity.x, air_velocity.z)
	if flat.length() > 1.0:
		body.visual_rig.rotation.y = lerp_angle(body.visual_rig.rotation.y, atan2(flat.x, flat.y), 1.0 - exp(-6.0 * delta))
	if _chute != null:
		_chute.rotation.z = lerpf(_chute.rotation.z, -steer.x * 0.25, 1.0 - exp(-4.0 * delta))
	_play(&"Skydive" if mode == Mode.FALL else &"Chute")
	_place_guns(false)
	var query := PhysicsRayQueryParameters3D.create(before + Vector3.UP * 0.5, body.global_position + Vector3.DOWN * 0.1, 1)
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	var floor_y: float = ground_height.call(body.global_position.x, body.global_position.z) if ground_height.is_valid() else -1000.0
	if not hit.is_empty():
		_land(hit["position"])
	elif body.global_position.y <= floor_y + 0.05:
		_land(Vector3(body.global_position.x, floor_y + 0.05, body.global_position.z))
	elif mode == Mode.FALL and body.global_position.y - floor_y < 110.0:
		open_chute()

func _land(at: Vector3) -> void:
	body.global_position = at
	body.velocity = Vector3.ZERO
	air_velocity = Vector3.ZERO
	mode = Mode.GROUND
	body.collision_mask = 3
	if _chute != null:
		_chute.queue_free()
		_chute = null
	_one_shot(&"Jump_Land")
	landed.emit()

func _animate(speed: float) -> void:
	var moving := speed > 0.1
	var prefix := "Rifle_"
	if slot >= 0:
		prefix = String(current_def()["pose"])
	if not body.is_on_floor():
		_play(&"Jump_Up" if body.velocity.y > -1.5 else &"Jump_Descend")
	elif stance == Stance.PRONE:
		_play(&"Crawl_Forward" if moving else &"Prone_Idle", speed / 0.35 if moving else 1.0)
	elif stance == Stance.CROUCH:
		var crouch_clip: StringName = &"Crouch_Walk" if moving else (&"Pistol_Kneeling_Idle" if slot >= 0 and prefix == "Pistol_" else &"Crouch")
		_play(crouch_clip, speed / 1.0 if moving else 1.0)
	elif not moving:
		if slot >= 0 and prefix == "Rifle_" and _clip == &"Rifle_Run":
			_one_shot(&"Rifle_Run_To_Stop")
		elif aiming or shooting > 0.0:
			_play(&"Pistol_Aim" if prefix == "Pistol_" else &"Aim")
		else:
			_play(StringName(prefix + "Idle") if slot >= 0 else &"Stand_Idle")
	else:
		# direction of travel relative to where the body faces (+x is its left)
		var local := Vector3(body.velocity.x, 0.0, body.velocity.z).rotated(Vector3.UP, -body.visual_rig.rotation.y)
		if slot >= 0 and local.z < -absf(local.x) * 0.8:
			_play(StringName(prefix + "Back"), speed / 1.8)
		elif slot >= 0 and absf(local.x) > absf(local.z) * 1.2:
			_play(StringName(prefix + ("Left" if local.x > 0.0 else "Right")), speed / 1.8)
		elif speed > 5.0:
			_play(StringName(prefix + "Run") if slot >= 0 else &"Unarmed_Run_Forward", speed / (3.6 if slot >= 0 else 5.0))
		elif speed > 2.0:
			_play(StringName(prefix + "Run") if slot >= 0 else &"Run", speed / 3.4)
		else:
			_play(StringName(prefix + "Walk") if slot >= 0 else &"Walk", speed / 1.35)
