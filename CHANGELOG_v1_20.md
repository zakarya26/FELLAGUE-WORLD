# CHANGELOG v1.20

## v1.20 — Continuous Antarctic terrain and military facilities
- Fixed the oversized POI rock-exclusion check: it now clears only a 60 m margin outside each circular compound perimeter instead of clearing a broad square-like area around every landmark.
- Replaced square construction-pad distance with a radial footprint and noise-warped flattening blend; the core remains buildable while the terrain shoulder fades naturally into the surrounding Antarctica.
- Increased the continuous full-map base sampling from 100 m to 75 m, retaining one always-visible 12 x 12 km landform beneath streamed high-detail chunks.
- Added four compact, multi-material GLB facilities: arched research hangar, polar barracks, radar station, and cryogenic fuel depot.
- Integrated these facilities into the Frozen Core, Ice Citadel, Polar Outpost, Frozen Harbor, and Glacier Fortress layouts, with reservation clearances and roads serving the main compounds.
- Kept all 25 POIs persistent; terrain chunks may stream by distance, but POI nodes are not unloaded.
- Preserved the 59-bot setup, character, weapons, combat, weather, hazards, controls, and all prior assets/systems.
