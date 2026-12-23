# FELLAGUE WORLD v1.25 — Region-Specific Facility Architecture

## New constructed assets
- Added five detailed, reusable Antarctic facility models: field laboratory, communications hub, geothermal plant, ice-processing plant, and polar greenhouse.
- Authored the models in the active project's own `tools/build_facility_assets.py` generator and exported optimized GLB scenes with merged PBR material groups.
- Added matching concrete foundation aprons and registered all five assets in the zone construction catalog.

## Regional construction upgrade
- Replaced generic repeated military-facility pairings across the 20 reinforced regions with region-appropriate combinations.
- Caves, tunnels, highlands, ridges, open plains, lakes, and ice fields now use a more varied set of science, communications, energy, food-production, and ice-processing facilities.
- Kept the original five military compounds, 25 region identities, roads, huts, towers, supply props, loot, and natural features.
- All new facilities use the existing reservation and collision-generation path; foundation sizes were matched to measured model bounds.

## External research boundary
- Reviewed public GitHub projects for Godot 4 terrain LOD, mobile terrain streaming, and modular procedural building workflows.
- No external repository, asset, plugin, or saved project was copied into this build. The findings were used only as design references; the active project's architecture remains unchanged.
