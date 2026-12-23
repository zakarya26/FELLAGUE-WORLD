# FELLAGUE WORLD v1.21 — Antarctic Landform Realism

## Scope
This release deepens the natural Antarctic landforms while preserving the existing cumulative game project. It does not add trees or primitive cube buildings.

## Added
- Long-range alpine mountain backbone.
- More pronounced glacial valley and canyon erosion.
- Deterministic crevasse channels and subtle ice-sheet undulation.
- Wind-aligned sastrugi on suitable open snowfields.
- Blue crevasse shading and wind-scoured snow albedo.
- Multi-peak serac cluster asset with terrain feature integration and collision volume.

## Preserved
- 12 x 12 km continuous map and 25 regions.
- Persistent POIs, build-zone terrain blending, and loading gate.
- v1.19 road network and v1.20 military facility assets.
- 59 bots, player/combat, weapons, mobile controls, weather and hazards.

- Intentional cumulative text changes are pinned in `documentation/reorg/approved_evolution_v1_21.json`; the prior v1.20 approval record is retained as history.

## Validation results
- `python3 tools/static_check.py`: **208 passed, 0 failed**.
- `python3 tools/verify_reorg.py`: **47 passed, 0 failed**.
- `python3 -m py_compile tools/*.py`: passed.
- All **36 GLB assets** reopened with trimesh; non-empty geometry and finite bounds confirmed. New serac asset: 8 meshes, 513 triangles.
- Offline world preview regenerated successfully.
- Godot 4.8 import/runtime and Android device tests were not executable in this environment.

## Validation boundary
Static checks, Python compilation, GLB reopening/geometry checks, ZIP integrity, clean extraction, and repeat checks are required. Godot 4.8 import/runtime, in-game collision, visual streaming transitions, Android frame pacing, memory, thermals, and long-session stability remain unverified until tested on the engine and target device.
