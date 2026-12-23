# FELLAGUE WORLD v1.27 — Dynamic Antarctic Wind & Snowfall

## Visual and weather refinement
- Reworked the camera-following snowfall volume to cover a wider local view with a longer particle lifetime, reducing the impression of a thin particle sheet.
- Added slowly shifting wind direction and gust strength. Snow drift direction, velocity, and lateral gravity now respond smoothly to the wind field rather than remaining on one fixed diagonal.
- Kept the existing low/medium/high particle budgets (200/450/900) unchanged; the weather refinement does not increase particle count.
- Preserved shelter-based snowfall suppression and the existing regional fog/climate targets.

## Validation
- `python3 tools/static_check.py`: 222 passed, 0 failed.
- `python3 tools/verify_reorg.py`: 47 passed, 0 failed; all 65 original inventory entries retained.
- `python3 -m py_compile tools/*.py`: passed.
- Godot 4.8 import/runtime and Android GPU/CPU performance were not run because no Godot executable or target device is available in this environment.

## Scope and preservation
- Built cumulatively from the selected v1.26 project archive.
- Changed the match weather controller and static validation; no external project assets or repositories were imported.
- Terrain geometry, collisions, LOD, streaming, POIs, weapons, and gameplay systems were left unchanged.
