# Static FBX audit — FELLAGUE WORLD v1.54

All six supplied files were checked as binary FBX assets. The FBX headers identify version 7700. String inspection finds the Mixamo namespace and 66 distinct `mixamorig:` bone labels in each file. This confirms a consistent Mixamo-style source rig at the static metadata level; it does not prove visual playback or retarget quality.

| Source clip | Bytes | Mixamo labels | SHA-256 (prefix) |
|---|---:|---:|---|
| brutal_assassination.fbx | 2,170,304 | 66 | `049e903c86780a76` |
| jump_up.fbx | 1,779,264 | 66 | `00d8d710693188e0` |
| pistol_kneeling_idle.fbx | 2,039,472 | 66 | `451950f357403072` |
| rifle_run_to_stop.fbx | 1,902,096 | 66 | `d0af4d845fc8c294` |
| standing_death_forward_01.fbx | 2,043,584 | 66 | `c29f01bba77b8623` |
| unarmed_run_forward.fbx | 1,800,576 | 66 | `679f612febc5c081` |

## Target rig comparison

The playable FELLAGUE `body.glb` contains one skin with 183 joint nodes and 57 existing animation clips. Its skeleton uses anatomical names such as `Sacrum`, `l5`, `t6`, `l_humerus`, and `l_ulna`, which do not match the Mixamo labels. A direct track copy is therefore unsafe.

## Dynamic verification status

Godot/Blender is not installed in the build environment, so the FBX clips could not be previewed or run through an actual retarget. The project test has been extended to verify that the existing 57 clips remain available, the six action names resolve to valid fallback clips, and the six FBX sources are present. Run `godot --headless --path . -s res://tests/animation/animation_test.gd` in Godot 4.8 to execute that test.
