# FELLAGUE WORLD v1.56 — Remove all rocks and stones

- Removed exposed-rock terrain classification: terrain surfaces now classify as snow or ice only.
- Removed the bare-rock color blend from terrain vertex coloring, so mountain faces and high ridges remain snow-covered.
- Added rock, snow_rock, stone, boulder and pebble to the forbidden world-prop list so zone placement cannot spawn them.
- Kept terrain elevation and mountain geometry intact; this change removes rock visuals/props, not mountains or cliffs.
- Wilderness decorative feature planner already returns an empty list, so it continues to spawn no scattered props.

Validation: source-level checks and ZIP integrity check. Godot runtime/editor validation was not available in this environment.
