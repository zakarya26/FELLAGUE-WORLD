# FELLAGUE WORLD v1.54 — Animation integration

## Added source clips
The six supplied FBX files are preserved under `assets/animation_sources/`:

- `jump_up.fbx`
- `rifle_run_to_stop.fbx`
- `standing_death_forward_01.fbx`
- `pistol_kneeling_idle.fbx`
- `unarmed_run_forward.fbx`
- `brutal_assassination.fbx`

## Runtime wiring
The player/bot actor now requests the six action names at the relevant gameplay points:

- Jump ascent → `Jump_Up`
- Rifle run deceleration → `Rifle_Run_To_Stop`
- Death → `Standing_Death_Forward`
- Pistol crouch idle → `Pistol_Kneeling_Idle`
- Unarmed sprint → `Unarmed_Run_Forward`
- Melee strike → `Brutal_Assassination`

## Compatibility limitation (important)
The supplied FBX files use a Mixamo-named skeleton (for example `mixamorig:Hips`, `mixamorig:Spine`, `mixamorig:LeftArm`). The playable FELLAGUE body uses a different anatomical skeleton (for example `Sacrum`, `l5`, `t6`, `l_humerus`, `l_ulna`) with 183 joints. Directly playing the FBX clips on the FELLAGUE skeleton would produce missing tracks or incorrect deformation.

To keep the game playable and avoid broken animation tracks, `FellagueCharacter.play_character_animation()` currently resolves each new action name to the closest already-imported FELLAGUE clip:

| Requested action | Current safe fallback |
|---|---|
| Jump_Up | Jump_Ascend |
| Rifle_Run_To_Stop | Rifle_Idle |
| Standing_Death_Forward | Prone_Enter |
| Pistol_Kneeling_Idle | Pistol_Aim |
| Unarmed_Run_Forward | Sprint |
| Brutal_Assassination | Punch |

This is a functional compatibility layer, **not a completed FBX retarget**. The original FBX motion data is included and retained for the next retarget pass. The source clips have not been visually previewed in Godot/Blender in this environment.

## Validation
`tests/animation/animation_test.gd` now checks that all original 57 clips remain available, each of the six action aliases resolves to a valid clip, and all six source FBX files are present.
