# FELLAGUE WORLD v1.43 — Mobile Performance Validation

## Checks actually run
- `python3 tools/static_check.py`: **238 passed, 0 failed**.
- Reviewed progressive region readiness: match start now waits for the spawn-area terrain collider and region 1 only; other regions are built when near the current route.
- Reviewed terrain streaming settings: reduced LOD overlay radii while retaining the continuous 12 km world base.
- Reviewed AI scheduling: bot decisions are staggered to approximately 8 Hz; actor physics remains active each physics frame.
- ZIP archive integrity: checked after packaging.

## Not run
- Godot 4.8 editor import, GDScript parser, scene load and runtime play test: no Godot executable is installed in this environment.
- Android device FPS, memory and thermal test: not available.
- Blender open/export test: Blender executable is not available.

## Notes
- Fresh installs default to Low graphics quality. Players can still select Medium or High from the lobby.
- The 59-bot match, 25 region scenes, imported GLB assets, weapons, loot, doors, plane, parachute and safe-zone systems are retained.
- This is a source-level performance pass. Actual improvement on the user's phone must be confirmed in-device.
