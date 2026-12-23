# FELLAGUE WORLD v1.38 — Regional Establishment

- Added a staged regional identity construction pass for all 25 named regions.
- Each region now builds a named 3D entrance arch using its own regional tint, with terrain-following supports and a readable `Label3D` nameplate.
- Added four compact, non-blocking perimeter beacons around each regional POI footprint to make territory edges easier to recognize in the world.
- Kept the continuous terrain, region grid, existing POI layouts, facility foundations, loot, combat, and safe-zone systems intact.
- Split the new regional construction into its own gradual build slice to avoid creating all new geometry in a single frame.

Validation: project static checker reports 233 passed, 0 failed; ZIP integrity checked after packaging. Godot editor/runtime rendering and Android performance were not available for verification.
