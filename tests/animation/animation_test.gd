extends SceneTree

## The character must keep its 57 original clips and use six real retargeted clips.
## godot --headless --path . -s res://tests/animation/animation_test.gd

const EXPECTED := ["Stand_Idle", "Walk", "Walk_Back", "Strafe_Left", "Strafe_Right", "Run", "Sprint", "Turn_Left", "Turn_Right", "Jump_Start", "Jump_Ascend", "Jump_Apex", "Jump_Descend", "Jump_Land", "Jump_Hard_Land", "Jump", "Vault", "Skydive", "Chute", "Fall", "Squat_Down", "Squat_Idle", "Squat_Up", "Crouch", "Crouch_Walk", "Prone_Enter", "Prone_Idle", "Prone_Exit", "Crawl_Forward", "Crawl_Backward", "Crawl_Idle", "Crawl_Turn_Left", "Crawl_Turn_Right", "Rifle_Idle", "Rifle_Walk", "Rifle_Run", "Rifle_Back", "Rifle_Left", "Rifle_Right", "Pistol_Idle", "Pistol_Walk", "Pistol_Run", "Pistol_Back", "Pistol_Left", "Pistol_Right", "Pistol_Aim", "Pistol_Reload", "Draw_Rifle", "Draw_Pistol", "Aim", "Fire", "Reload", "Punch", "Sit", "Hands_To_Waist", "Hands_Forward_Transition", "Hands_Forward_Hold"]

const ACTION_ALIASES := ["Jump_Up", "Rifle_Run_To_Stop", "Standing_Death_Forward", "Pistol_Kneeling_Idle", "Unarmed_Run_Forward", "Brutal_Assassination"]
const SOURCE_FBX := [
	"res://assets/animation_sources/jump_up.fbx",
	"res://assets/animation_sources/rifle_run_to_stop.fbx",
	"res://assets/animation_sources/standing_death_forward_01.fbx",
	"res://assets/animation_sources/pistol_kneeling_idle.fbx",
	"res://assets/animation_sources/unarmed_run_forward.fbx",
	"res://assets/animation_sources/brutal_assassination.fbx",
]

var _frames: int = 0
var _character: Node

func _initialize() -> void:
	_character = (load("res://scenes/characters/player/fellague_character.tscn") as PackedScene).instantiate()
	root.add_child(_character)

func _process(_delta: float) -> bool:
	_frames += 1
	if _frames < 5:
		return false
	var failures: Array[String] = []
	var body_instance := _character.get("body_instance") as Node3D
	if body_instance == null:
		failures.append("character body instance not assembled")
		quit(1)
		return true
	var player := _character.get("animation_player") as AnimationPlayer
	if player == null:
		failures.append("body animation player not assembled")
	else:
		var names := Array(player.get_animation_list())
		var wanted := EXPECTED.duplicate()
		var missing := wanted.filter(func(n): return not names.has(n))
		if missing.size() > 0:
			failures.append("missing animations: " + str(missing))
		print("animations in player: ", names.size())
		if _character.has_method("play_character_animation"):
			for clip in EXPECTED:
				if not _character.play_character_animation(StringName(clip), 0.0):
					failures.append("cannot play " + clip)
			for action in ACTION_ALIASES:
				var action_name := StringName(action)
				if not player.has_animation(action_name):
					failures.append("retargeted animation missing: " + action)
					continue
				if _character.resolve_animation_name(action_name) != action_name:
					failures.append("retargeted animation resolves through a fallback: " + action)
				var animation := player.get_animation(action_name)
				if animation.length <= 0.0:
					failures.append("retargeted animation has no duration: " + action)
				if action in ["Pistol_Kneeling_Idle", "Unarmed_Run_Forward"] and animation.loop_mode != Animation.LOOP_LINEAR:
					failures.append("looping movement animation is not configured to loop: " + action)
				var has_pelvis_track := false
				var has_arm_track := false
				for track in animation.get_track_count():
					var track_path := str(animation.track_get_path(track))
					has_pelvis_track = has_pelvis_track or track_path.contains("Sacrum")
					has_arm_track = has_arm_track or track_path.contains("r_humerus")
				if not has_pelvis_track or not has_arm_track:
					failures.append("retargeted skeleton tracks missing for " + action)
				if not _character.play_character_animation(action_name, 0.0):
					failures.append("cannot play retargeted animation: " + action)
	for source_path in SOURCE_FBX:
		if not FileAccess.file_exists(source_path):
			failures.append("missing source FBX: " + source_path)
	var skeleton := _character.get("skeleton") as Skeleton3D
	if skeleton == null:
		failures.append("body skeleton not assembled")
	elif skeleton.get_bone_count() != 183:
		failures.append("expected 183 body bones, found %d" % skeleton.get_bone_count())
	for failure in failures:
		print("FAIL ", failure)
	print("animation test: ", "PASSED" if failures.is_empty() else "FAILED")
	quit(0 if failures.is_empty() else 1)
	return true
