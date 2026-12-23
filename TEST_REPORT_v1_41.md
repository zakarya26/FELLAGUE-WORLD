# FELLAGUE WORLD v1.41 — Authored regional scenes report

## Changes
- 25 authored `.tscn` resources created in `scenes/regions/authored/`.
- Each resource contains 8 fixed-position instances of imported GLB facility/prop meshes.
- `systems/world/world_zones/zone.gd` preloads and instantiates the matching authored scene for each of the 25 regions.
- Existing procedural POI, terrain, loot, doors, bots, and gameplay logic was retained.

## Checks actually run
- `python3 tools/static_check.py`: **238 passed, 0 failed**.
- Godot 4.8 editor/import/runtime test: **not run**; executable unavailable.
- Blender validation/export: **not run**; executable unavailable.

## Limitations
- The new compounds are static visual model compositions. Their new outer-scene meshes do not yet have dedicated collision or interior interaction setup. Existing gameplay POIs continue to use their existing collision/interaction code.
- This is an initial pass toward authored regions, not completion of bespoke terrain sculpting or finished interiors.
