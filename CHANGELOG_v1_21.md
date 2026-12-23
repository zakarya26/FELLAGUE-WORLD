# CHANGELOG v1.21 — Antarctic landform realism

## Cumulative development
- Continued directly from the supplied v1.20 project; no external or Library project was used.
- Preserved the 12 x 12 km continuous world, all 25 named regions, POI loading gate, persistent facilities, road networks, 59-bot setup, player/combat systems, mobile controls, weather, hazards, and all prior assets.
- Added a broad alpine backbone noise field to create longer connected Antarctic mountain ranges behind the existing sharp ridge/crag layers.
- Deepened deterministic glacial trough carving so valleys and canyon regions read as eroded ice corridors rather than shallow noise depressions.
- Added ice-sheet undulation and branching crevasse channels, weighted by regional ice coverage and faded around build compounds to protect facility ground.
- Added low-relief, wind-aligned sastrugi to open snowfields; kept the height contribution restrained for mobile traversal.
- Added blue-toned crevasse albedo and subtle wind-scoured snow colour variation.
- Created a multi-peak, multi-material serac cluster GLB and integrated it into suitable icy terrain feature placement with a matching physics volume.
- Updated the offline world overview to show stronger alpine chains, glacial troughs, crevasse fields, and wind-shaped snow. It remains a concept preview, not a Godot runtime capture.

## Validation
- Static project audit and script hygiene checks are run for this release.
- Python compilation is run for all project tooling.
- Every GLB is reopened with trimesh and checked for finite bounds and non-empty geometry.
- The final ZIP is tested and extracted to a clean directory; checks are repeated against the extracted copy.
- Godot 4.8 runtime and Android device profiling are not available in this environment. No claim is made that frame pacing, collision behaviour, or visual LOD transitions have been verified in-game.
