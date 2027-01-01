# FELLAGUE character animation progress

Work is on `development`. The original `assets/characters/player/body.glb` and
`head.glb` were not replaced. The playable character now loads
`body.retargeted.glb`, which retains the original 183-joint skin, 15 body
modules, and 57 clips and adds six Mixamo animations.
`.backups/character/` preserves exact copies of the original body/head plus
intermediate exports; only `body.retargeted.glb` is the active candidate.

## Implemented

- Retargeted `Jump_Up`, `Rifle_Run_To_Stop`, `Standing_Death_Forward`,
  `Pistol_Kneeling_Idle`, `Unarmed_Run_Forward`, and `Brutal_Assassination`
  from the supplied FBXs onto the original body skeleton.
- Converted global pose deltas through both rigs' rest transforms and baked
  them onto 52 matched joints, including fingers. Removed horizontal root
  travel; retained vertical pelvis motion so gameplay movement remains driven
  by the character controller.
- Reduced each added clip to 53 bone targets / 104 animation channels rather
  than exporting full-rig tracks. The active GLB is about 6.4 MiB.
- Removed the six fallback aliases. Gameplay and remote presentation select
  the actual clips for jumping, stopping, crouched pistol idle, unarmed
  running, and death. Remote movement still uses server-derived state; dead
  remote characters retain their death pose instead of disappearing instantly.
- Added Godot and Blender validation scripts plus a retarget manifest.

## Validation performed

- Godot 4.8 headless, isolated test project:
  `character_asset_validation.gd` and `animation_test.gd` passed. Both original
  and retargeted rigs have 183 bones; required bind positions match within
  0.02 m; all 63 clips load and the six retargeted clips resolve directly.
- Blender 4.0.2:
  `tools/validate_character_retarget.py` passed for all six clips. At sampled
  midpoints each deformed 20,282 of 20,332 evaluated vertices; no non-finite
  vertices or bounds above 4 m were found.
- Python backend suite: 855 passed, 20 subtests passed.
- `tools/static_check.py`: 439 passed; `git diff --check` passed.
- `tools/verify_reorg.py` was attempted but did not pass (9 failures). The
  failures concern stale historical audit assumptions, pre-existing scene and
  callback issues, and empty `.git` folders; this check is not a pass.

## Remaining limitations

- The full project Godot editor import/runtime test is blocked by existing
  parse errors in unrelated audio, networking, vehicle, and lobby scripts.
  Character tests therefore ran in an isolated Godot 4.8 project with the
  repository assets and character scenes mounted.
- No in-game visual capture, Android device test, or multiplayer session was
  available. Exact combat one-shot replication (for example, synchronized
  punch/reload/weapon-draw clips) remains incomplete; network locomotion and
  death presentation are covered.
- The original segmented body/head topology was preserved, not surgically
  welded. Existing seam handling remains double-sided rendering; the pelvis
  and head open-edge topology still needs an art/mesh repair pass.
- Existing 57 clips remain intact. New crawl, vault, cover/lean, vehicle-seat,
  swimming, and weapon-class-specific animations were not created in this
  increment.
