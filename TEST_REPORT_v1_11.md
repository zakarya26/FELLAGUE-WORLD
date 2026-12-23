# FELLAGUE WORLD v1.11 — Polar Terrain and Placement Safety

## Changes
- POI placement no longer returns an unchecked random location after spacing attempts fail. It returns an invalid sentinel and all hut/scatter/tower placement callers skip that optional placement.
- Safe placement search increased from 30 to 96 deterministic attempts.
- Alpine terrain colour now reveals a restrained amount of exposed rock at higher elevations, while layered low-amplitude noise adds surface variation to snow and ice.
- Corrected the stale POI-size comment: the existing central footprint is 600 x 600 m.

## Validation
- `python3 -m py_compile tools/static_check.py tools/render_world_preview.py`: passed.
- `python3 tools/static_check.py`: **155 passed, 0 failed**.
- `python3 tools/render_world_preview.py`: completed; refreshed offline planning preview.
- ZIP integrity: source archive passed `unzip -t`.
- `python3 tools/verify_reorg.py`: **44 passed, 1 failed**. No missing original files, broken paths, or changed binary assets were reported. The single failure is the existing historical comparison of 13 text files that already contain intentional post-reorganisation project edits; the verifier's old baseline only permits path-only changes. This was not hidden or bypassed.
- Godot 4.8 import, parse, scene, terrain, animation, and controls tests: **not run**; neither `godot` nor `godot4` is installed in this environment.
- In-engine visual appearance, physics contact/overlap, Android performance, and device gameplay: **not verified**.

## Scope
- World remains 8,000 x 8,000 m with 25 named polar regions. No map bounds, zone grid, gameplay system, or asset library was replaced.
