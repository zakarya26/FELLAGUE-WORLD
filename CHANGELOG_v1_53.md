# FELLAGUE WORLD v1.53 — Enterable Buildings

## Added
- Added a shared lightweight interior builder for every authored landmark across the 25 region scenes.
- Added enterable interiors to procedurally generated polar habitats and facilities.
- Added walkable floor surfaces and physical interior walls with a real doorway.
- Added interactive hinged doors using the existing door interaction system.
- Added high-sill side windows with firing gaps for indoor combat and tactical cover.
- Added compact interior furniture/cover themed for hangars, barracks, radar/comms rooms, labs, plants and habitats.
- Added camera visibility handling: while the player is inside a building, its exterior GLB shell is hidden so the interior remains visible; the exterior returns when the player exits.

## Preserved
- Existing combat, weapons, bots, loot/inventory, aircraft, parachute, terrain streaming, zone and all 25 authored region scenes.
- Existing exterior GLB assets and the established world layouts.

## Validation
- Static project audit confirms all 25 authored region scenes remain present and their landmark nodes receive the interior builder.
- Procedural facility and habitat creation paths now attach the same interior system.
- Godot runtime/import validation was not available in this environment; doors, collision alignment, camera visibility and indoor combat still require an in-engine play test.
