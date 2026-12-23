# FELLAGUE WORLD v1.51 — Polar Architecture Pass

## First architecture pass
- Added `assets/environment/shelters/polar_habitat.glb`: a compact insulated Antarctic field-habitat with a restrained blue-grey/white palette, dark structural trim, glazed windows, safety-orange entrance, and roof ventilation details.
- Switched authored/runtime settlement huts to the new polar habitat while retaining the original hut asset for compatibility and lobby use.
- Kept the existing door interaction anchor and hut footprint so door and building placement logic remain unchanged.
- Corrected two regional labels from `ARCTIC` to `POLAR`, since the world is Antarctic.

## Preserved
- Combat, AI, aircraft, parachute, loot/inventory systems, zone logic, terrain streaming, and existing military facility assets.
- The reserved/manual-placement policy for crates, barrels, containers, rocks, and ice shards.

## Validation
- ZIP contents and GLB structure checked with Python/trimesh.
- Godot editor/runtime validation has not been run in this environment; test the new habitat and its door interaction in Godot before merging into the main build.
