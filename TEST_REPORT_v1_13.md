# FELLAGUE WORLD v1.13 — Small Frozen Hazard Lakes

## Cumulative changes
- Preserved the v1.12 project structure, 12 x 12 km world, 25-zone grid, existing terrain, props, combat, character, and mobile systems.
- Added small frozen ponds in the Lakes, Harbor, Icefield, Frost Valley, Frostbite Canyon, and Echo Gorge regions.
- Reduced pond radii to approximately 24–30 m in world space; the previous large Harbor pond was reduced as part of this pass.
- Added deterministic per-pond hazard severity/depth metadata.
- Added a world query that identifies a grounded fighter standing on unstable pond ice.
- Added gameplay effects: stronger slipping, faster warmth loss, an Arabic thin-ice warning, and exposure damage after more than two seconds on the unstable ice.
- Kept the underlying terrain collision solid. This pass does not create an actual break-through hole or a swimming/drowning system, avoiding a false fall-through and character-stuck bug.
- Increased local placement reservations around pond footprints to reduce prop overlap.

## Validation
- `python3 tools/static_check.py`: **180 passed, 0 failed**.
- `python3 -m py_compile tools/static_check.py tools/render_world_preview.py`: passed.
- `python3 tools/render_world_preview.py`: completed; this is an offline terrain planning preview, not a Godot runtime capture and does not prove lake visuals.
- ZIP integrity: checked after packaging.
- Godot 4.8 validation: not run; no Godot executable is installed in this environment.
- Runtime lake visuals, actual character physics, collision overlap, bot behaviour, and Android performance remain unverified until Godot 4.8/device testing.

## Known limits
The current hazard is a gameplay exposure effect on a solid frozen surface. Actual ice cracking animations, break-through physics, underwater movement, drowning, and lake audio are not implemented in this release.
