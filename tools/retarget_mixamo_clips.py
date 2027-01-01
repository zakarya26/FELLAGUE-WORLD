import json
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "assets/animation_sources"
BODY_SRC = ROOT / "assets/characters/player/body.glb"
OUTPUT = ROOT / "assets/characters/player/body.retargeted.glb"
MANIFEST = ROOT / "systems/character/animation/mixamo_retarget_manifest.json"

CLIP_MAP = {
    "jump_up.fbx": "Jump_Up",
    "rifle_run_to_stop.fbx": "Rifle_Run_To_Stop",
    "standing_death_forward_01.fbx": "Standing_Death_Forward",
    "pistol_kneeling_idle.fbx": "Pistol_Kneeling_Idle",
    "unarmed_run_forward.fbx": "Unarmed_Run_Forward",
    "brutal_assassination.fbx": "Brutal_Assassination",
}

BONE_MAP = {
    "mixamorig:Hips": ("Sacrum", "PELVIS"),
    "mixamorig:Spine": ("l3", "SPINE"),
    "mixamorig:Spine1": ("t6", "SPINE"),
    "mixamorig:Spine2": ("t1", "SPINE"),
    "mixamorig:Neck": ("c1", "NECK"),
    "mixamorig:Head": ("HeadSocket", "HEAD"),
    "mixamorig:RightShoulder": ("r_clavicle", "SHOULDER"),
    "mixamorig:RightArm": ("r_humerus", "ARM"),
    "mixamorig:RightForeArm": ("r_ulna", "FOREARM"),
    "mixamorig:RightHand": ("r_capitate", "HAND"),
    "mixamorig:LeftShoulder": ("l_clavicle", "SHOULDER"),
    "mixamorig:LeftArm": ("l_humerus", "ARM"),
    "mixamorig:LeftForeArm": ("l_ulna", "FOREARM"),
    "mixamorig:LeftHand": ("l_capitate", "HAND"),
    "mixamorig:RightUpLeg": ("r_femur", "LEG"),
    "mixamorig:RightLeg": ("r_tibia", "LEG"),
    "mixamorig:RightFoot": ("r_talus", "FOOT"),
    "mixamorig:RightToeBase": ("r_metatarsal 1", "FOOT"),
    "mixamorig:LeftUpLeg": ("l_femur", "LEG"),
    "mixamorig:LeftLeg": ("l_tibia", "LEG"),
    "mixamorig:LeftFoot": ("l_talus", "FOOT"),
    "mixamorig:LeftToeBase": ("l_metatarsal 1", "FOOT"),
}

FINGER_LAYOUT = {
    "Thumb": ("1", ("metacarpal1", "proximal phalange1", "distal phalange1")),
    "Index": ("2", ("metacarpal2", "proximal phalange2", "intermediate phalange2")),
    "Middle": ("3", ("metacarpal3", "proximal phalange3", "intermediate phalange3")),
    "Ring": ("4", ("metacarpal4", "proximal phalange4", "intermediate phalange4")),
    "Pinky": ("5", ("metacarpal5", "proximal phalange5", "intermediate phalange5")),
}
for source_side, target_side in (("Left", "l"), ("Right", "r")):
    for finger_name, (_, target_bones) in FINGER_LAYOUT.items():
        for segment, target_bone in enumerate(target_bones, start=1):
            BONE_MAP[
                f"mixamorig:{source_side}Hand{finger_name}{segment}"
            ] = (f"{target_side}_{target_bone}", "FINGER")


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in (bpy.data.meshes, bpy.data.armatures, bpy.data.actions):
        for datablock in list(collection):
            if datablock.users == 0:
                collection.remove(datablock)


def find_armature() -> bpy.types.Object:
    armatures = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
    if len(armatures) != 1:
        raise RuntimeError("Expected one target armature")
    return armatures[0]


def clear_pose(target: bpy.types.Object) -> None:
    for pose_bone in target.pose.bones:
        pose_bone.matrix_basis.identity()
        pose_bone.rotation_mode = "QUATERNION"
        for constraint in list(pose_bone.constraints):
            pose_bone.constraints.remove(constraint)


def longest_action_for_source(actions: list[bpy.types.Action]) -> bpy.types.Action:
    if not actions:
        raise RuntimeError("FBX imported no animation action")
    return max(actions, key=lambda action: action.frame_range[1] - action.frame_range[0])


def remove_source_objects(source_objects: set[bpy.types.Object]) -> None:
    for obj in source_objects:
        bpy.data.objects.remove(obj, do_unlink=True)


def retarget_pose_bone(
    source: bpy.types.Object,
    target: bpy.types.Object,
    source_bone: str,
    target_data_bone: bpy.types.Bone,
    parent_pose: Matrix,
    target_world_to_armature: Matrix,
    pelvis_bob: Vector,
) -> Matrix:
    source_data_bone = source.data.bones[source_bone]
    source_pose_bone = source.pose.bones[source_bone]
    parent_rest = (
        target_data_bone.parent.matrix_local
        if target_data_bone.parent
        else Matrix.Identity(4)
    )
    desired_base = parent_pose @ parent_rest.inverted() @ target_data_bone.matrix_local

    source_rest_world = source.matrix_world @ source_data_bone.matrix_local
    source_pose_world = source.matrix_world @ source_pose_bone.matrix
    target_rest_world = target.matrix_world @ target_data_bone.matrix_local
    source_delta_world = (
        source_pose_world.to_quaternion()
        @ source_rest_world.to_quaternion().inverted()
    )
    desired_world_rotation = source_delta_world @ target_rest_world.to_quaternion()
    desired = (
        target_world_to_armature.to_quaternion() @ desired_world_rotation
    ).normalized().to_matrix().to_4x4()
    desired.translation = desired_base.translation + pelvis_bob
    target.pose.bones[target_data_bone.name].matrix_basis = desired_base.inverted() @ desired
    return desired


clear_scene()
bpy.ops.import_scene.gltf(filepath=str(BODY_SRC))
target = find_armature()
target_objects = set(bpy.context.scene.objects)
original_actions = {action.name for action in bpy.data.actions}
target_height = max(bone.head_local.z for bone in target.data.bones) - min(
    bone.head_local.z for bone in target.data.bones
)
ordered_target_bones = sorted(
    target.data.bones,
    key=lambda bone: sum(1 for _ in bone.parent_recursive),
)

retargeted = {}

for source_path in sorted(SOURCE_DIR.glob("*.fbx")):
    if source_path.name not in CLIP_MAP:
        continue
    before_actions = set(bpy.data.actions)
    bpy.ops.import_scene.fbx(
        filepath=str(source_path),
        automatic_bone_orientation=False,
        use_anim=True,
    )
    imported_actions = [action for action in bpy.data.actions if action not in before_actions]
    source_armatures = [
        obj for obj in bpy.context.scene.objects
        if obj.type == "ARMATURE" and obj != target
    ]
    if not source_armatures:
        raise RuntimeError("No Mixamo armature in " + source_path.name)
    source = source_armatures[0]
    action = longest_action_for_source(imported_actions)
    source.animation_data_create().action = action
    start, end = (int(round(action.frame_range[0])), int(round(action.frame_range[1])))
    bpy.context.scene.frame_set(start)
    root_source_bone = source.pose.bones.get("mixamorig:Hips")
    if root_source_bone is None:
        raise RuntimeError("Missing Mixamo hips bone in " + source_path.name)
    hips_translation_origin = root_source_bone.matrix_basis.translation.copy()

    source_height = max(bone.head_local.z for bone in source.data.bones) - min(
        bone.head_local.z for bone in source.data.bones
    )
    if source_height <= 0 or target_height <= 0:
        raise RuntimeError("Could not determine a positive rig height")
    translation_scale = target_height / source_height
    target_to_source_bone = {
        target_name: source_name
        for source_name, (target_name, _) in BONE_MAP.items()
    }
    source_hips_rest_world = (
        source.matrix_world @ source.data.bones["mixamorig:Hips"].matrix_local
    ).to_quaternion()
    target_world_to_armature = target.matrix_world.to_quaternion().inverted().to_matrix()

    clip_name = CLIP_MAP[source_path.name]
    retarget_action = bpy.data.actions.new(clip_name)
    target.animation_data_create().action = retarget_action
    clear_pose(target)

    for frame in range(start, end + 1):
        bpy.context.scene.frame_set(frame)
        hips_delta = root_source_bone.matrix_basis.translation - hips_translation_origin
        source_hips_delta = target_world_to_armature @ (
            source_hips_rest_world @ hips_delta
        )
        vertical_bob = Vector(
            (0.0, 0.0, source_hips_delta.z * translation_scale)
        )

        target_pose_matrices = {}
        for target_data_bone in ordered_target_bones:
            if target_data_bone.parent:
                parent_pose = target_pose_matrices[target_data_bone.parent.name]
                parent_rest = target_data_bone.parent.matrix_local
            else:
                parent_pose = Matrix.Identity(4)
                parent_rest = Matrix.Identity(4)
            desired_base = (
                parent_pose
                @ parent_rest.inverted()
                @ target_data_bone.matrix_local
            )
            source_bone_name = target_to_source_bone.get(target_data_bone.name)
            if source_bone_name is None:
                target.pose.bones[target_data_bone.name].matrix_basis.identity()
                target_pose_matrices[target_data_bone.name] = desired_base
                continue
            desired_pose = retarget_pose_bone(
                source,
                target,
                source_bone_name,
                target_data_bone,
                parent_pose,
                target_world_to_armature,
                vertical_bob if target_data_bone.name == "Sacrum" else Vector((0, 0, 0)),
            )
            target_pose_matrices[target_data_bone.name] = desired_pose
            target_pose_bone = target.pose.bones[target_data_bone.name]
            target_pose_bone.keyframe_insert(data_path="location", frame=frame)
            target_pose_bone.keyframe_insert(
                data_path="rotation_quaternion",
                frame=frame,
            )

    retarget_action.name = clip_name
    retargeted[clip_name] = {
        "source": source_path.name,
        "source_action": action.name,
        "source_frame_range": [start, end],
        "bone_map": {source_name: target_name for source_name, (target_name, _) in BONE_MAP.items()},
        "translation_scale": round(translation_scale, 6),
        "root_motion": "horizontal travel removed; vertical pelvis motion retained",
        "method": "world-space pose deltas retargeted through source/target rest matrices and baked on the original armature",
    }

    source_objects = set(bpy.context.scene.objects) - target_objects
    remove_source_objects(source_objects)
    clear_pose(target)
    for imported_action in imported_actions:
        if imported_action != retarget_action and imported_action.users == 0:
            bpy.data.actions.remove(imported_action)

MANIFEST.parent.mkdir(parents=True, exist_ok=True)
MANIFEST.write_text(json.dumps({
    "schema": 1,
    "target_rig": "FELLAGUE 183-joint original body.glb",
    "target_joint_count": len(target.data.bones),
    "clips": retargeted,
}, indent=2) + "\n", encoding="utf-8")

bpy.context.scene.frame_set(1)
target.animation_data.action = None
clear_pose(target)
for clip_name in retargeted:
    action = bpy.data.actions[clip_name]
    track = target.animation_data.nla_tracks.new()
    track.name = clip_name
    track.mute = True
    track.strips.new(clip_name, int(action.frame_range[0]), action)
bpy.context.scene.frame_set(1)
kept_actions = set(original_actions)
kept_actions.update(retargeted.keys())
for action in list(bpy.data.actions):
    if action.name not in kept_actions:
        bpy.data.actions.remove(action)

# Preserve all surface boundaries during joint bending. The original model uses
# separate anatomical modules at the joints; disabling material back-face
# culling keeps the authored seams from becoming see-through at extreme poses.
for mesh_object in [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]:
    for slot in mesh_object.material_slots:
        if slot.material is not None:
            slot.material.use_backface_culling = False

bpy.ops.export_scene.gltf(
    filepath=str(OUTPUT),
    export_format="GLB",
    export_animations=True,
    export_animation_mode="ACTIONS",
    export_frame_range=False,
    export_force_sampling=False,
    export_skins=True,
    export_all_influences=True,
    export_rest_position_armature=False,
    export_yup=True,
)
print("RETARGETED_OUTPUT", OUTPUT)
