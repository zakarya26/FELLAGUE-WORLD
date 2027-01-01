import bpy
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.armatures, bpy.data.actions):
        for datablock in list(datablocks):
            if datablock.users == 0:
                datablocks.remove(datablock)


def armatures() -> list[tuple[str, int, list[str]]]:
    result = []
    for armature in bpy.data.objects:
        if armature.type == "ARMATURE":
            bones = [bone.name for bone in armature.data.bones]
            result.append((armature.name, len(bones), bones))
    return result


clear_scene()
bpy.ops.import_scene.gltf(filepath=str(ROOT / "assets/characters/player/body.glb"))
print("=== ORIGINAL BODY GLB ===")
for name, count, bones in armatures():
    print(name, count)
    print("BONES:", ",".join(bones))

print("=== SUPPLIED MIXAMO FBX CLIPS ===")
for source in sorted((ROOT / "assets/animation_sources").glob("*.fbx")):
    clear_scene()
    bpy.ops.import_scene.fbx(filepath=str(source), automatic_bone_orientation=False)
    print(source.name)
    for name, count, bones in armatures():
        print("  ARMATURE", name, count)
        print("  BONES", ",".join(bones))
    for action in bpy.data.actions:
        print("  ACTION", action.name, action.frame_range)
