extends SkeletonModifier3D

## Independent exertion breathing added on top of the current clip.
## effort 0 = none (idle clips already breathe), 1 = out of breath.

@export_range(0.0, 1.0) var effort: float = 0.0
@export var chest_bones: PackedStringArray = ["t10", "t8", "t6"]
@export var degrees_per_bone: float = 0.7

var _phase: float = 0.0

func _process_modification_with_delta(delta: float) -> void:
	var skeleton := get_skeleton()
	if skeleton == null or effort <= 0.001:
		return
	_phase = fmod(_phase + delta * TAU * lerpf(0.25, 0.8, effort), TAU)
	var angle := deg_to_rad(degrees_per_bone * effort * sin(_phase))
	for bone_name in chest_bones:
		var bone := skeleton.find_bone(bone_name)
		if bone >= 0:
			var pose := skeleton.get_bone_pose_rotation(bone)
			skeleton.set_bone_pose_rotation(bone, pose * Quaternion(Vector3.RIGHT, -angle))
