# FELLAGUE WORLD v1.20 — Continuous Antarctic Realism

## Cumulative changes
- Started from the current v1.19 road-network project; no external or Library project was used.
- Preserved the 12 x 12 km world, 25 named regions, terrain chunk streaming, combat, 59 bots, character, weapons, weather, hazards, mobile controls, and v1.19 POI roads.
- Corrected POI clearance semantics. `poi_gap()` is distance outside the circular POI perimeter; comparing it to `POI_HALF + 60` had excluded rocks across a very large square-like region. Both zone props and terrain features now use only a 60 m outer clearance margin.
- Replaced square pad flattening with a noise-warped radial blend: the central compound core remains buildable and the ground fades gradually into natural terrain. The full-map base remains continuous and now samples at 75 m instead of 100 m.
- Added four detailed, multi-material facility GLBs (arched research hangar, polar barracks, radar station, cryogenic fuel depot) and placed them in the Frozen Core, Ice Citadel, Polar Outpost, Frozen Harbor, and Glacier Fortress layouts. Same-material parts are merged to keep each facility to 7–8 mesh parts.
- Added facility footprint reservations before later scatter passes to reduce prop/facility overlap.
- Added a world-loading gate: the match plane does not start until all 25 POIs are built and the central LOD0 ground chunk has a collider. A loading overlay reports POI build progress. This moves POI creation out of active gameplay and reduces facility pop-in during the match.
- Removed the visible 5 x 5 cell grid and square POI outlines from the offline planning preview; POIs are shown as landmarks on one continuous landscape.
- Updated project registries, scene hierarchy, world-system documentation, and the historical reorganisation proof. Intentional cumulative text changes are pinned by SHA-256 so later unreviewed changes fail the audit.

## Validation
- `python3 tools/static_check.py`: **202 passed, 0 failed**.
- `python3 -m py_compile tools/build_facility_assets.py tools/static_check.py tools/render_world_preview.py tools/character_inspector.py tools/verify_reorg.py tools/cap_open_rings.py tools/gen_docs.py`: passed.
- `python3 tools/build_facility_assets.py`: generated and re-opened all four GLBs with trimesh. Each facility has 7–8 merged material meshes and 1,804–5,680 triangles.
- `python3 tools/render_world_preview.py`: completed; refreshed `WORLD_OVERVIEW_PREVIEW.png`. This is an offline concept preview, not a Godot runtime screenshot.
- `python3 tools/gen_docs.py`: refreshed project tree, script registry, asset registry, scene hierarchy, and dependency documentation; 53 module edges, 0 dependency cycles.
- `python3 tools/verify_reorg.py`: **47 passed, 0 failed**. Fifteen intentionally evolved text files are hash-pinned in `documentation/reorg/approved_evolution_v1_20.json`.
- `unzip -t` on the exported archive: passed. The ZIP was extracted to a clean directory; the extracted project passed `tools/static_check.py` (**202/0**) and `tools/verify_reorg.py` (**47/0**), plus Python compilation.
- Godot 4.8 executable is not installed in this environment; Godot import, GDScript parsing, scene runtime, physics/collision, visual LOD transitions, and Android performance tests could not be run.

## Remaining release gates
- Godot 4.8 project import and parser validation.
- Runtime traversal through all 25 POIs, including facility doorways and collision boundaries.
- Confirm no visible LOD seams, terrain holes, or loading pop-in at ground level and during aircraft movement.
- Android device profiling for frame pacing, memory, thermal throttling, and long-session stability.

No claim of final AAA runtime quality or glitch-free mobile performance is made until these runtime/device gates pass.
