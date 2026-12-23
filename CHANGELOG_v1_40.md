# FELLAGUE WORLD v1.40 — Polar Visual Stability & Ambient Motion

- Replaced the previous saturated global colour grade with a fixed Antarctic-blue sky/fog palette and disabled global adjustment grading, preserving authored material albedo independently of camera/player transforms.
- Added quality-scaled, unshaded white cloud meshes with per-cloud horizontal drift. Their motion is processed independently of player movement and camera rotation.
- Added a second low-density, quality-scaled ground-level snow drift emitter. Main snowfall and ground drift both follow smoothly interpolated wind direction/strength and pause in sheltered areas.
- Corrected low/medium-quality fighter blob shadows: each shadow now follows the fighter in world space, samples the terrain height, and changes footprint/opacity with jump altitude.
- Preserved the existing world manager, terrain streaming/LOD, collision, POIs, movement, combat, UI and region map.
- Static validation: 238 passed, 0 failed. Godot 4.8 runtime validation could not run because no Godot executable is installed in the environment; Android device testing was not available.
