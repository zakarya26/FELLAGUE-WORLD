# FELLAGUE WORLD v1.12 — Cumulative Polar World Upgrade

## Cumulative changes
- Added per-object local-space clearance reservations for POI placement. Existing fixed huts, cave entrances, lakes, central facilities, and fixed watchtowers reserve their space before subsequent scatter passes.
- Scatter placement now compares candidate spacing against both the new object's requested spacing and existing reserved clearance. If a safe point is not found within 96 deterministic attempts, the optional object is skipped.
- Expanded military outpost/citadel dressing with additional supply crates, barrels, and storage props.
- Increased rock and ice-shard dressing in cave and tunnel regions.
- Kept the existing terrain system, assets, gameplay systems, 8,000 x 8,000 m world, 25-region grid, and 600 x 600 m POI footprint.

## Validation
- `python3 tools/static_check.py`: **160 passed, 0 failed**.
- `python3 -m py_compile tools/static_check.py tools/render_world_preview.py`: passed.
- `python3 tools/render_world_preview.py`: completed; refreshed `WORLD_OVERVIEW_PREVIEW.png`. This is an offline planning preview, not a Godot runtime capture.
- ZIP integrity: passed (`unzip -t`).
- Godot validation runner: attempted; stopped because no `godot` executable is installed. Godot 4.8 import, parse, scene, physics, terrain, animation, and controls tests are **not run**.
- Exact mesh collision overlap, character movement, Android performance, and device gameplay remain **unverified**.

## Honest limits
Clearance reservations reduce avoidable POI placement conflicts, but do not replace exact runtime physics checks against imported mesh bounds/collision shapes. No claim is made that in-engine collision, character traversal, or mobile performance has been proven in this environment.
