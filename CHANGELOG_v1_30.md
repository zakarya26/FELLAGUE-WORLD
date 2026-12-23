# FELLAGUE WORLD v1.30 — Character Mesh Repair

## Scope
- Working baseline: `FELLAGUE_WORLD_v1_29_VALIDATION_BASELINE.zip`.
- HUMAN v0.4 was consulted as a rig reference only; no HUMAN geometry, skeleton, or animation data was transplanted.

## Change
- Repaired the open boundary in `assets/characters/player/body.glb` mesh `FELLAGUE_HAND_R`.
- The boundary graph contained three edge-disjoint cycles (8, 6, and 4 edges) sharing junction vertices. Each cycle was capped separately, adding 18 triangles and 3 weighted centre vertices.
- Existing hand vertices, joints, and skin weights were retained. Added centre vertices inherit normalized weights from the boundary vertices.
- The hand no longer reports an open boundary in `tools/character_inspector.py`.

## Preserved
- All 57 body animation clips; animation JSON is unchanged.
- Body node hierarchy and skin definitions are unchanged.
- All other body meshes are unchanged.
- `head.glb` is unchanged. Face/head boundaries were not capped because the current inspection does not establish which are defects versus intentional openings/attachment seams.
- The pelvis opening (136 boundary vertices) remains untouched pending visual confirmation.

## Validation limits
- Static project check: 222 passed, 0 failed.
- GLB/skin/animation preservation checks: 11 passed, 0 failed.
- Godot 4.8 runtime/editor validation is not available in this environment; visual deformation testing is still required before release.
