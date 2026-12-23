# FELLAGUE WORLD v1.10 — Expanded Battle Royale World

## Implemented in this release
- Kept the existing 8,000 x 8,000 m playable bounds (64 km²) and all 25 named regions.
- Expanded each region's point-of-interest layout positions threefold, from a compact 200 x 200 m centre cluster to a distributed footprint up to approximately 600 x 600 m. Individual huts, towers, crates, weapons, caves and other existing assets retain their authored model scale.
- Expanded POI terrain blending and wilderness-prop clearance to avoid rocks/ice shards spawning through the larger compounds.
- Increased procedural mountain relief (2.0x regional mountain amplitude), secondary crag contribution and valley carving.
- Added `WORLD_OVERVIEW_PREVIEW.png`, generated from the project's region table and terrain profile. It is an offline planning visualization, not a captured Godot frame.

## Validation
- `python3 tools/static_check.py`: **149 passed, 0 failed**.
- `python3 tools/verify_reorg.py`: **44 passed, 1 failed**. The remaining failure is the known historical-source comparison: 12 files differ beyond path-only repairs because they contain intentional project changes; no missing paths were reported.
- Python preview renderer: completed successfully.
- Godot 4.8 import/parse/runtime/terrain tests: **not run** because the Godot executable is unavailable in this environment.
- Android performance and actual in-game visual appearance: **not verified**.

## Known limitation
This update expands the footprints and terrain relief of the existing procedural locations. It does not hand-author every building or every square metre of the 64 km² map. Open wilderness remains intentional between the 25 combat locations.
