# TEST REPORT v1.5 — Polar terrain visual pass

## Results
- Static project validation: **139 passed, 0 failed** (`python3 tools/static_check.py`).
- Historical v1.4 reorganisation proof: **45 passed, 0 failed** when run against the untouched original ZIP baseline. The verifier is intentionally not used as a post-edit diff checker because this release deliberately changes three existing scripts and the world-system documentation.
- Original binary assets: **all 31 asset files unchanged** (verified by SHA-256 against `FELLAGUE_WORLD_v1_4_CLEAN.zip`).
- Zone table: **all 25 zone IDs preserved**.
- Original ZIP: unchanged.

## Changes checked statically
- Deterministic secondary mountain crag noise is initialized and bounded by mountain strength and wilderness mask.
- Snow, ice and rock vertex palettes are differentiated.
- Terrain material uses lower specular response and higher roughness.
- Daylight exposure and sun energy are rebalanced.
- Existing world size, zone grid, chunk streaming and collision constraints pass static checks.

## Not tested in this environment
Godot 4.8 is unavailable. No engine import, GDScript parser run, scene launch, screenshot comparison, gameplay session, Android FPS or thermal test is claimed. These must be checked in Godot 4.8 and on the target phone before calling the visual pass complete.
