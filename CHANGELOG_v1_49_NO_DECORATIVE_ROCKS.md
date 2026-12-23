# FELLAGUE WORLD v1.49 — Remove Decorative Rocks

- Removed all authored decorative rock instances from the 25 authored regions.
- Disabled procedural rock/boulder spawning in wilderness terrain chunks.
- Removed rock scatter requests from every zone layout while preserving buildings, loot, crates, barrels, walls, towers, caves, lakes, and other gameplay props.
- Kept ice formations (ice shards, glaciers, and seracs) unchanged.
- Kept the mountain terrain's natural exposed-rock surface shading; this is part of the terrain material, not scattered rock objects.
- Retained the rock model asset in the project to avoid destructive asset deletion; it is no longer referenced by gameplay scenes or spawning scripts.

Validation: ZIP integrity and source-reference checks passed. Godot runtime/editor validation was not available in this environment.
