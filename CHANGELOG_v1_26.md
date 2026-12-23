# FELLAGUE WORLD v1.26 — Antarctic Surface Visual Pass

## Visual quality
- Added a shared world-space Antarctic surface shader for both the continuous 12 km world base and streamed terrain chunks.
- Added restrained procedural snow grain, broad surface variation, and wind-aligned streaks without adding texture assets, geometry, or draw calls.
- Tuned the material response to keep snow matte and let blue ice retain a controlled, subtle sheen.
- Balanced the polar daylight: cooler natural sky, more even ambient fill, reduced sun intensity/exposure, restrained saturation/contrast, and lighter distance fog for clearer terrain silhouettes.

## Performance and compatibility intent
- The shader uses a small fixed number of world-space noise evaluations and no texture lookups.
- Existing terrain LOD, collision generation, chunk budgets, and world streaming logic remain unchanged.
- Actual GPU cost on Android and visual appearance in Godot still require runtime/device verification; this release does not claim those tests were run.

## Validation
- `python3 tools/static_check.py`: 218 passed, 0 failed.
- `python3 tools/verify_reorg.py`: 47 passed, 0 failed; 65 original inventory entries retained.
- `python3 -m py_compile tools/*.py`: passed.
- Godot 4.8 import/runtime and Android rendering/performance were not run because a Godot executable/device is unavailable in this environment.
