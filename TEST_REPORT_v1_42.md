# FELLAGUE WORLD v1.42 — Validation Report

## Checks actually run
- `python3 tools/static_check.py`: **238 passed, 0 failed**.
- ZIP archive integrity: checked after packaging.
- Source-level assertions: team assignment, friendly-fire guards, expanded bot scan, player-only terrain gate, bot ground-height fallback, and safe-zone timing were inspected in source.

## Not run
- Godot 4.8 editor import, GDScript parser, scene load and runtime play test: no Godot executable is installed in this environment.
- Android device performance / touch test: not available.
- Blender open/export test: Blender executable is not available.

## Known scope
- The 25 authored region `.tscn` scenes and existing imported GLB assets remain the visual foundation. This update does not claim that all buildings have finished walkable interiors or bespoke sculpted terrain.
- The AI ground-height fallback is a gameplay support approximation outside the player's detailed terrain collision bubble; it is not a replacement for full-detail terrain collision for the human player.
