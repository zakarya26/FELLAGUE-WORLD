extends SceneTree

const BODY_ASSETS := [
	"res://assets/characters/player/body.glb",
	"res://assets/characters/player/body.retargeted.glb",
]
const REQUIRED_BONES := [
	"Root", "Sacrum", "t1", "HeadSocket", "r_humerus", "r_ulna",
	"r_femur", "r_tibia", "l_talus",
]
const REST_TOLERANCE := 0.02

func _initialize() -> void:
	call_deferred("_validate_assets")

func _validate_assets() -> void:
	var failures: Array[String] = []
	var skeletons: Array[Skeleton3D] = []
	var instances: Array[Node] = []
	for asset_path in BODY_ASSETS:
		var packed := load(asset_path) as PackedScene
		if packed == null:
			failures.append("could not load " + asset_path)
			continue
		var instance := packed.instantiate()
		root.add_child(instance)
		await process_frame
		instances.append(instance)
		var matches := instance.find_children("*", "Skeleton3D", true, false)
		if matches.size() != 1:
			failures.append("%s has %d skeletons" % [asset_path, matches.size()])
		else:
			skeletons.append(matches[0] as Skeleton3D)

	if skeletons.size() == BODY_ASSETS.size():
		var original := skeletons[0]
		var retargeted := skeletons[1]
		if original.get_bone_count() != 183 or retargeted.get_bone_count() != 183:
			failures.append("expected both original and retargeted rigs to have 183 bones")
		for bone_name in REQUIRED_BONES:
			var original_index := original.find_bone(bone_name)
			var retargeted_index := retargeted.find_bone(bone_name)
			if original_index < 0 or retargeted_index < 0:
				failures.append("required bone missing: " + bone_name)
				continue
			var original_rest := original.get_bone_global_rest(original_index)
			var retargeted_rest := retargeted.get_bone_global_rest(retargeted_index)
			if original_rest.origin.distance_to(retargeted_rest.origin) > REST_TOLERANCE:
				failures.append(
					"%s bind position changed: original=%s retargeted=%s"
					% [bone_name, original_rest.origin, retargeted_rest.origin]
				)

	for instance in instances:
		instance.queue_free()
	for failure in failures:
		push_error(failure)
	print("character asset validation: ", "PASSED" if failures.is_empty() else "FAILED")
	quit(0 if failures.is_empty() else 1)
