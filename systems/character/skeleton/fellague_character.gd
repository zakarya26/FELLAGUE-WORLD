class_name FellagueCharacter
extends CharacterBody3D

## Reusable FELLAGUE assembly: body modules, head modules, clothing and sockets.
## The model faces +Z. Every part stays an independent resource.

const BODY_SCENE: PackedScene = preload("res://assets/characters/player/body.glb")
const HEAD_SCENE: PackedScene = preload("res://assets/characters/player/head.glb")
const BreathingModifier = preload("res://systems/character/animation/breathing_modifier.gd")
const GARMENTS := {
	&"shirt": preload("res://assets/characters/clothing/shirt.glb"),
	&"pants": preload("res://assets/characters/clothing/pants.glb"),
	&"boots": preload("res://assets/characters/clothing/boots.glb"),
}
const BODY_MODULES := 15
## The supplied FBX clips use a Mixamo rig, while this character uses an anatomical
## 183-bone rig. Until the FBX clips are retargeted in the editor, these safe
## in-project clips provide working gameplay equivalents rather than broken tracks.
const ACTION_FALLBACKS := {
	&"Jump_Up": &"Jump_Ascend",
	&"Rifle_Run_To_Stop": &"Rifle_Idle",
	&"Standing_Death_Forward": &"Prone_Enter",
	&"Pistol_Kneeling_Idle": &"Pistol_Aim",
	&"Unarmed_Run_Forward": &"Sprint",
	&"Brutal_Assassination": &"Punch",
}
const SOCKETS := {
	&"right_hand": "r_capitate",
	&"left_hand": "l_capitate",
	&"back": "t6",
	&"head": "HeadSocket",
	&"hip": "Sacrum",
}
const LOOPING: Array[StringName] = [
	&"Stand_Idle", &"Walk", &"Walk_Back", &"Strafe_Left", &"Strafe_Right", &"Run", &"Sprint",
	&"Turn_Left", &"Turn_Right", &"Jump_Apex", &"Jump_Descend", &"Fall", &"Squat_Idle",
	&"Crouch", &"Crouch_Walk", &"Prone_Idle", &"Crawl_Forward", &"Crawl_Backward",
	&"Crawl_Idle", &"Crawl_Turn_Left", &"Crawl_Turn_Right", &"Aim", &"Sit",
	&"Hands_To_Waist", &"Hands_Forward_Hold", &"Rifle_Idle", &"Rifle_Walk", &"Rifle_Run", &"Skydive", &"Chute", &"Pistol_Idle", &"Pistol_Walk", &"Pistol_Run", &"Pistol_Back", &"Pistol_Left", &"Pistol_Right", &"Pistol_Aim", &"Rifle_Back", &"Rifle_Left", &"Rifle_Right",
]

signal character_assembled(body_module_count: int)
signal assembly_failed(reason: String)

@onready var visual_rig: Node3D = $VisualRig

var body_instance: Node3D
var head_instance: Node3D
var skeleton: Skeleton3D
var animation_player: AnimationPlayer
var breathing: BreathingModifier
var _garments: Dictionary = {}
var _sockets: Dictionary = {}
var _bone_indices: Dictionary = {}
const HITBOX_REQUIRED_BONES: Array[StringName] = [
	&"Sacrum", &"t1", &"HeadSocket", &"l_humerus", &"r_humerus",
	&"l_ulna", &"r_ulna", &"l_femur", &"r_femur", &"l_tibia", &"r_tibia",
	&"l_talus", &"r_talus"
]

func _ready() -> void:
	_assemble_character()

func _assemble_character() -> void:
	body_instance = BODY_SCENE.instantiate() as Node3D
	visual_rig.add_child(body_instance)
	var skeletons := body_instance.find_children("*", "Skeleton3D", true, false)
	if skeletons.is_empty():
		_fail("Skeleton3D not found")
		return
	skeleton = skeletons[0] as Skeleton3D
	if not validate_hitbox_rig():
		_fail("Character skeleton failed hitbox rig validation")
		return

	var modules := body_instance.find_children("MODULE_*", "MeshInstance3D", true, false)
	if modules.size() != BODY_MODULES:
		_fail("Body module count: %d / %d" % [modules.size(), BODY_MODULES])
		return

	for socket_name: StringName in SOCKETS:
		var bone: String = SOCKETS[socket_name]
		if skeleton.find_bone(bone) < 0:
			push_warning("Socket bone missing: " + bone)
			continue
		var attachment := BoneAttachment3D.new()
		attachment.name = "Socket_" + String(socket_name)
		skeleton.add_child(attachment)
		attachment.bone_name = bone
		_sockets[socket_name] = attachment

	if not _sockets.has(&"head"):
		_fail("HeadSocket not found")
		return
	var body_players := body_instance.find_children("*", "AnimationPlayer", true, false)
	head_instance = HEAD_SCENE.instantiate() as Node3D
	_sockets[&"head"].add_child(head_instance)
	_close_gaps()

	for garment: StringName in GARMENTS:
		equip_garment(garment)

	breathing = BreathingModifier.new()
	skeleton.add_child(breathing)

	if body_players.is_empty():
		_fail("AnimationPlayer not found")
		return
	animation_player = body_players[0] as AnimationPlayer
	animation_player.deterministic = true
	for clip in animation_player.get_animation_list():
		var looping := LOOPING.has(StringName(clip))
		animation_player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR if looping else Animation.LOOP_NONE
	play_character_animation(&"Stand_Idle", 0.0)
	character_assembled.emit(modules.size())

## The body is 15 separate pieces cut open at the joints. Single-sided skin shows
## see-through gaps when joints bend. Render both faces so the gaps stay closed.
static var _two_sided: Dictionary = {}

func _close_gaps() -> void:
	var meshes: Array = body_instance.find_children("*", "MeshInstance3D", true, false)
	meshes.append_array(head_instance.find_children("*", "MeshInstance3D", true, false))
	for node in meshes:
		var mi := node as MeshInstance3D
		if mi == null or mi.mesh == null:
			continue
		for surface in mi.mesh.get_surface_count():
			var source := mi.mesh.surface_get_material(surface) as BaseMaterial3D
			if source == null or source.cull_mode == BaseMaterial3D.CULL_DISABLED:
				continue
			if not _two_sided.has(source):
				var copy := source.duplicate() as BaseMaterial3D
				copy.cull_mode = BaseMaterial3D.CULL_DISABLED
				_two_sided[source] = copy
			mi.set_surface_override_material(surface, _two_sided[source])

func resolve_animation_name(animation_name: StringName) -> StringName:
	if animation_player == null:
		return &""
	if animation_player.has_animation(animation_name):
		return animation_name
	var fallback: StringName = StringName(ACTION_FALLBACKS.get(animation_name, &""))
	return fallback if animation_player.has_animation(fallback) else &""

func play_character_animation(animation_name: StringName, blend: float = 0.18, speed: float = 1.0) -> bool:
	var resolved := resolve_animation_name(animation_name)
	if resolved == &"":
		return false
	animation_player.play(resolved, blend, speed)
	return true

func animation_length(animation_name: StringName) -> float:
	var resolved := resolve_animation_name(animation_name)
	if resolved == &"":
		return 0.0
	return animation_player.get_animation(resolved).length

func equip_garment(garment: StringName) -> bool:
	if skeleton == null or not GARMENTS.has(garment) or _garments.has(garment):
		return false
	var source: Node = GARMENTS[garment].instantiate()
	var meshes := source.find_children("*", "MeshInstance3D", true, false)
	if meshes.is_empty():
		source.free()
		return false
	var mesh := meshes[0] as MeshInstance3D
	mesh.get_parent().remove_child(mesh)
	mesh.owner = null
	skeleton.add_child(mesh)
	mesh.skeleton = NodePath("..")
	source.free()
	_garments[garment] = mesh
	_update_covered(garment, true)
	return true

func unequip_garment(garment: StringName) -> void:
	if _garments.has(garment):
		_garments[garment].queue_free()
		_garments.erase(garment)
		_update_covered(garment, false)


## Validate the actual imported rig before it is used for visual hit tests or equipment sockets.
## The dedicated server uses the matching bind-pose calibration in network_session.gd.
func validate_hitbox_rig() -> bool:
	_bone_indices.clear()
	if skeleton == null:
		return false
	for bone_name: StringName in HITBOX_REQUIRED_BONES:
		var index := skeleton.find_bone(String(bone_name))
		if index < 0:
			push_error("Hitbox rig bone missing: " + String(bone_name))
			return false
		_bone_indices[bone_name] = index
	var head_y := skeleton.get_bone_global_rest(int(_bone_indices[&"HeadSocket"])).origin.y
	var chest_y := skeleton.get_bone_global_rest(int(_bone_indices[&"t1"])).origin.y
	var pelvis_y := skeleton.get_bone_global_rest(int(_bone_indices[&"Sacrum"])).origin.y
	var foot_y := skeleton.get_bone_global_rest(int(_bone_indices[&"l_talus"])).origin.y
	if head_y < 1.40 or head_y > 1.70 or chest_y < 1.25 or chest_y > 1.55:
		push_error("Hitbox rig torso/head bind-pose calibration is outside approved bounds")
		return false
	if pelvis_y < 0.80 or pelvis_y > 1.10 or foot_y < -0.05 or foot_y > 0.20:
		push_error("Hitbox rig pelvis/foot bind-pose calibration is outside approved bounds")
		return false
	return true

func get_bone_world_position(bone_name: StringName) -> Vector3:
	if skeleton == null:
		return global_position
	var index := int(_bone_indices.get(bone_name, -1))
	if index < 0:
		index = skeleton.find_bone(String(bone_name))
		if index < 0:
			return global_position
		_bone_indices[bone_name] = index
	return skeleton.global_transform * skeleton.get_bone_global_pose(index).origin

## Skin fully covered by a garment is hidden (no clipping, fewer triangles).
func _update_covered(garment: StringName, covered: bool) -> void:
	var parts: Array = {&"shirt": ["UPPER_ARM", "FOREARM"], &"boots": ["FOOT"], &"pants": ["THIGH", "LOWER_LEG"]}.get(garment, [])
	for part: String in parts:
		for side: String in ["L", "R"]:
			set_body_module_visible("MODULE_%s_%s" % [part, side], not covered)

func garment_mesh(garment: StringName) -> MeshInstance3D:
	return _garments.get(garment) as MeshInstance3D

func socket(socket_name: StringName) -> Node3D:
	return _sockets.get(socket_name) as Node3D

func toggle_garment(garment: StringName) -> void:
	if _garments.has(garment):
		unequip_garment(garment)
	else:
		equip_garment(garment)

## Hats, packs, weapons: add any Node3D to a named socket.
func attach_to_socket(socket_name: StringName, item: Node3D) -> bool:
	if not _sockets.has(socket_name):
		return false
	_sockets[socket_name].add_child(item)
	return true

func set_body_module_visible(module_name: StringName, shown: bool) -> bool:
	if body_instance == null:
		return false
	var module := body_instance.find_child(String(module_name), true, false) as MeshInstance3D
	if module == null:
		return false
	module.visible = shown
	return true

func _fail(reason: String) -> void:
	push_error(reason)
	assembly_failed.emit(reason)
