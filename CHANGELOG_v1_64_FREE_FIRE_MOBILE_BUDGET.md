# FELLAGUE WORLD v1.64 — Mobile performance budget

## Changes
- Distributed bot decision work into smaller batches selected from the measured frame rate: 14 bots per batch at 56+ FPS, 10 at 42–55 FPS, and 8 below 42 FPS.
- Preserved the full 59-bot match and the existing squad, combat, loot, movement, and drop systems. The AI scheduler changes how work is spread across frames; it does not remove participants.
- Throttled fighter blob-shadow updates to 10 times per second rather than every physics frame.
- Throttled climate/environment and warmth/hazard calculations to 2.5 updates per second while accumulating elapsed time, preserving time-based effects.
- Throttled footprint checks to 10 times per second.

## Validation
- Source-level checks: passed (balanced GDScript block structure and expected scheduler hooks present).
- ZIP integrity: passed.
- Godot editor/import/runtime test: not run in this environment. FPS and thermal performance must be measured on target Android devices before claiming Free Fire-level performance.

## Performance target
The design target remains stable 30 FPS on supported low-end Android devices and 45–60 FPS on mid/high-end devices. This is a target, not a measured benchmark.
