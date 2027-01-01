import json
import math
import struct
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
ASSET = ROOT / "assets/characters/player/body.retargeted.glb"
CLIPS = (
    "Jump_Up",
    "Rifle_Run_To_Stop",
    "Standing_Death_Forward",
    "Pistol_Kneeling_Idle",
    "Unarmed_Run_Forward",
    "Brutal_Assassination",
)
REQUIRED_BONES = (
    "Sacrum",
    "l3",
    "t6",
    "t1",
    "c1",
    "HeadSocket",
    "r_humerus",
    "r_ulna",
    "r_capitate",
    "l_humerus",
    "l_ulna",
    "l_capitate",
    "r_femur",
    "r_tibia",
    "r_talus",
    "r_proximal phalange1",
    "l_proximal phalange5",
)


def read_glb_json(path: Path) -> dict:
    data = path.read_bytes()
    if data[:4] != b"glTF" or struct.unpack_from("<I", data, 4)[0] != 2:
        raise RuntimeError("Expected glTF 2.0 binary: " + str(path))
    size, chunk_type = struct.unpack_from("<II", data, 12)
    if chunk_type != 0x4E4F534A:
        raise RuntimeError("Missing JSON chunk in " + str(path))
    return json.loads(data[20 : 20 + size])


def find_armature() -> bpy.types.Object:
    armatures = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
    if len(armatures) != 1:
        raise RuntimeError("Expected one armature, found %d" % len(armatures))
    return armatures[0]


def sample_vertices(mesh_objects: list[bpy.types.Object]) -> list[Vector]:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    result = []
    for obj in mesh_objects:
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        if mesh is None:
            continue
        result.extend(evaluated.matrix_world @ vertex.co for vertex in mesh.vertices)
        evaluated.to_mesh_clear()
    return result


def validate() -> None:
    gltf = read_glb_json(ASSET)
    if len(gltf.get("meshes", [])) != 15:
        raise RuntimeError("Expected the original 15 body meshes")
    if len(gltf.get("skins", [])) != 1 or len(gltf["skins"][0]["joints"]) != 183:
        raise RuntimeError("The original 183-joint skin was not preserved")
    clips = {animation["name"] for animation in gltf.get("animations", [])}
    if not set(CLIPS) <= clips:
        raise RuntimeError("Missing clips: " + str(sorted(set(CLIPS) - clips)))

    bpy.ops.import_scene.gltf(filepath=str(ASSET))
    armature = find_armature()
    mesh_objects = sorted(
        (obj for obj in bpy.context.scene.objects if obj.type == "MESH"),
        key=lambda obj: obj.name,
    )
    missing_bones = [name for name in REQUIRED_BONES if name not in armature.pose.bones]
    if missing_bones:
        raise RuntimeError("Missing mapped target bones: " + str(missing_bones))
    if not mesh_objects:
        raise RuntimeError("No skinned meshes imported")

    armature.animation_data_create()
    armature.animation_data.action = None
    bpy.context.scene.frame_set(0)
    rest_vertices = sample_vertices(mesh_objects)
    if not rest_vertices:
        raise RuntimeError("Could not evaluate the original character mesh")

    failures = []
    for clip_name in CLIPS:
        action = bpy.data.actions.get(clip_name + "_Armature")
        if action is None:
            raise RuntimeError("Blender did not import animation " + clip_name)
        armature.animation_data.action = action
        start, end = action.frame_range
        frame = round((start + end) * 0.5)
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()

        largest_angle = max(
            armature.pose.bones[name].matrix_basis.to_quaternion().angle
            for name in REQUIRED_BONES
        )
        if largest_angle < math.radians(2.0):
            raise RuntimeError("No meaningful mapped-bone motion in " + clip_name)

        vertices = sample_vertices(mesh_objects)
        if len(vertices) != len(rest_vertices):
            raise RuntimeError("Mesh vertex count changed while playing " + clip_name)
        displacements = [
            (current - rest).length
            for current, rest in zip(vertices, rest_vertices)
        ]
        moved_vertices = sum(distance > 1e-4 for distance in displacements)
        maximum_displacement = max(displacements, default=0.0)
        if moved_vertices == 0 or maximum_displacement < 0.005:
            raise RuntimeError("Animation did not deform the skinned mesh: " + clip_name)
        if not all(math.isfinite(value) for vertex in vertices for value in vertex):
            raise RuntimeError("Non-finite vertex position in " + clip_name)
        bounds = [max(v[i] for v in vertices) - min(v[i] for v in vertices) for i in range(3)]
        print(
            "%s: frame %d, mapped rotation %.1f deg, moved vertices %d/%d, bounds %s"
            % (
                clip_name,
                frame,
                math.degrees(largest_angle),
                moved_vertices,
                len(vertices),
                ", ".join("%.2f" % dimension for dimension in bounds),
            )
        )
        if max(bounds) > 4.0:
            failures.append(clip_name)

    if failures:
        raise RuntimeError("Character bounds exceeded 4 m: " + ", ".join(failures))
    print("character retarget deformation validation: PASSED")


validate()
