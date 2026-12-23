# FELLAGUE WORLD v1.63 — Adaptive mobile rendering

## Implemented
- Added sustained-frame-rate sampling at 2.5-second intervals.
- When frame rate remains below 42 FPS for two samples, the 3D render scale steps down by 0.05.
- When frame rate remains at or above 57 FPS for three samples, the 3D render scale steps up by 0.025.
- Resolution scaling is bounded by the selected quality preset: Low 0.52–0.65, Medium 0.62–0.80, High 0.72–1.00.
- Only the 3D viewport render scale changes. UI layout, gameplay speed, physics and simulation are not modified.
- Clamped saved quality and sensitivity values to valid ranges before using preset arrays.

## Preserved
- Existing map, 25 regions, buildings, aircraft, parachute, combat, bot squads, inventory and controls.
- GL Compatibility renderer and existing mobile quality presets.

## Validation status
- Source-level checks are run during packaging.
- Godot editor import/parser and Android device FPS/thermal tests remain unverified unless explicitly run on the target runtime/device.
