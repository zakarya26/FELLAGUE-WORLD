# Test Report — v2.81 Advanced Vehicle Physics & Combat Integration

## Automated checks

- Contract tests cover collision-aware `VehicleBody3D` and `CharacterBody3D` branches.
- Contract tests verify the driver input watchdog timestamp is refreshed on accepted input.
- Contract tests verify bounded server-only vehicle damage and replicated health/immobilization state.

## Runtime validation

- Godot 4.8 executable was not available; scene import, GDScript parsing, physics simulation and multiplayer device tests were not executed.
- The generic `Node3D` fallback is intentionally not represented as collision-accurate physics.
