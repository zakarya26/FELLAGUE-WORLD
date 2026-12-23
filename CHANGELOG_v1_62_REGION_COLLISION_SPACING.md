# FELLAGUE WORLD v1.62 — Regional compound spacing

## Fixed
- Authored regional facilities are now instantiated and registered before procedural POI placement.
- Each authored building reserves a 48-unit planner clearance radius (in the POI planner's local coordinate space) before random facilities, huts, and scatter are positioned.
- This prevents later procedural structures from being placed directly on top of large authored hangars, laboratories, radar stations, and communications buildings.
- The four-stage incremental build remains intact: authored identity, base layout, regional reinforcement, then loot.

## Preserved
- All 25 authored region scenes and their imported GLB facilities.
- Existing combat, aircraft, bots, inventory, weapons, terrain, and no-rock world rules.
- Mobile-friendly staged POI construction; no all-at-once world rebuild was introduced.

## Validation
- Static project audit and regional architecture validator are run for this package.
- Godot 4.8 parser/runtime and Android device tests remain unverified when the engine/device is unavailable.
