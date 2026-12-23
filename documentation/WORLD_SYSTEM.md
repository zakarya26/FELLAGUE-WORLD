# FELLAGUE WORLD: world and terrain system (v1.20)

World: 12000 x 12000 m (144 km²), 25 named Antarctic regions arranged as 2400 m planning cells. The cells are data/POI organization only: the playable landscape is one continuous terrain surface, not 25 visible square tiles. No trees anywhere.

## Continuous world and terrain
- `systems/world/world_generation/world_config.gd`: world size, 100 m terrain chunks, LOD radii, skirts, and per-frame build budgets.
- `systems/world/world_generation/map_data.gd`: 25 region identities and biome parameters; each major POI has a 460 m radial compound footprint.
- `systems/terrain/terrain_generation/terrain_height.gd`: deterministic height function for rolling snowfields, long alpine mountain chains, sharp ridges, deeply carved glacial valleys, exposed rock, wind-aligned sastrugi, crevasse channels, ice-sheet undulation, and the continuous perimeter mountain wall.
- POI ground is not a square plateau. A noise-warped radial blend keeps the central facility core level and fades it through a tighter 280–620 m shoulder into the surrounding natural landform.
- `systems/terrain/terrain_manager/terrain_manager.gd`: one full-map visual base sampled at 75 m keeps the entire 12 x 12 km world visible; higher-detail chunks overlay it near the player.
- `systems/terrain/terrain_manager/terrain_chunk.gd`: 100 x 100 m chunks, LOD0 3 m cells with collision and nearby features, LOD1 6 m cells, LOD2 12.5 m cells. Skirts conceal transitions between LODs.
- `systems/terrain/terrain_generation/terrain_features.gd`: deterministic boulders, ice shards, glacier slabs, and multi-peak serac clusters with matching collision volumes; wilderness rocks and ice features are excluded throughout the full 620 m radial construction blend, preventing props from appearing on the graded build shoulder; POIs remain circular, not square clearings.

## Regions and facilities
- `systems/world/world_zones/zone.gd` builds persistent POIs; all 25 region nodes remain in the world and are prioritized by route proximity. POIs are not unloaded when the player moves away.
- Match start is gated by `pois_ready`: the plane does not begin until all 25 POIs are built and the central LOD0 ground chunk has a real collider. A loading overlay shows POI progress, moving construction out of active gameplay.
- Military/logistics landmarks now include detailed multi-material GLBs: arched research hangar, polar barracks, radar station, and cryogenic fuel depot. They are placed in the Frozen Core, Ice Citadel, Polar Outpost, Frozen Harbor, and Glacier Fortress layouts, with reservation clearances to reduce overlap.
- Existing roads remain visual surfaces; terrain remains the single authoritative walkable ground collider.
- There are no tree props and no primitive cube placeholder buildings. The serac cluster is a multi-material low-poly glacial formation, not a primitive cube placeholder.

## Mobile streaming and collision
- The full-map base is visual-only. Streamed LOD0 chunks provide the walkable collision surface around the player.
- LOD1/LOD2 and the continuous base keep distant terrain visible while avoiding full-detail collision everywhere.
- Chunks build in small time slices under the quality-specific frame budget and unload only when far behind the player. Persistent POI nodes do not unload.
- The player is held until the terrain chunk beneath them has solid collision.

## Validation boundary
`python3 tools/static_check.py` checks structure, references, POI clearances, and mobile streaming invariants. GLB assets are independently parsed with trimesh. These checks do not replace Godot 4.8 import/runtime, physics, visual, or Android device testing; those must pass before the release is called complete.

## v1.21 Antarctic realism pass
- A broad alpine backbone noise field connects the major mountain regions; existing ridged and crag layers remain as secondary silhouette detail.
- Valley carving is deeper and more continuous in canyon and valley biomes.
- Crevasse channels and ice-sheet swell scale with regional ice coverage and fade around POI compounds.
- Wind-aligned sastrugi are deliberately low relief to avoid noisy player movement or unnecessary collision.
- Serac clusters are spawned only on suitable ice surfaces and use a conservative cylindrical collision volume.


## v1.22 construction-zone clearance correction
- Wilderness feature placement now checks distance from the POI centre and suppresses natural rocks, shards, seracs, and glacier props through the complete 620 m radial construction blend.
- This closes the previous 520–620 m band where terrain was being graded toward the facility pad but wilderness props could still spawn.
- The change affects only procedural wilderness feature placement; POI buildings, roads, region identities, and gameplay systems remain intact.
