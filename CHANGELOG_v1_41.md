# FELLAGUE WORLD v1.41 — Authored regional compounds

## Implemented
- Added 25 hand-authored Godot region scenes under `scenes/regions/authored/`.
- Each region scene places real imported GLB facility and environment models at fixed, authored coordinates. These are scene instances of the existing mesh assets, not primitive stand-ins.
- Connected the 25 scenes to the existing `Zone` lifecycle. Each authored compound is positioned at its region centre and aligned to the terrain height.
- Kept the original terrain, POI layout, loot, doors, gameplay systems, and region identity structures intact. The authored compounds supplement the existing POIs rather than deleting or replacing their systems.

## Validation
- `python3 tools/static_check.py`: 238 passed, 0 failed.
- Godot editor/runtime validation: not run; Godot is not installed in this environment.
- Blender authoring/export: not run; Blender is not installed in this environment.

## Known limitation
- This is the first authored-world pass, not a claim that all 25 regions are finished handcrafted environments. The new static scene compounds use real imported GLB models, but detailed custom terrain sculpting, interior dressing, and collision/interaction pass for these added outer compounds remain future work. Existing original gameplay POIs retain their current collision and interaction handling.
