# CHANGELOG v1.4

## Project reorganisation (this release)
- 54 files moved into the module layout (`systems/`, `scripts/core/`, `scenes/main|world|characters`, `assets/characters|weapons|vehicles|environment`). None renamed, none deleted, none copied.
- Every affected `res://` path repaired (17 files). Proof: `tools/verify_reorg.py` rebuilds each original text file from the new one and compares hashes; all 47 unchanged files and every model, image and animation are byte-identical.
- `body.glb` (57 animations) untouched.
- `world_config.gd` and `map_data.gd` moved to `world/world_generation` so that no module depends on one that depends back on it (no cycles).
- New: `README.md`, `CHANGELOG.md`, `documentation/` (7 documents + history), `tests/` (4 Godot tests + runner, not yet run), `tools/verify_reorg.py`, `tools/gen_docs.py`.
- `tools/static_check.py` no longer depends on folder names.

## World and terrain (earlier in v1.4)
- 2000 x 2000 m world, 25 zones; modular terrain with chunk streaming, 2 levels of detail, skirts and trimesh collision.
- Mountains, valleys, plains, glare ice, snow ripples, boulders, ice shards, glacier slabs.
- All trees removed, with a runtime and a static guard.
- Safe zone, plane and minimap scaled to the new size; fall-through safety net; walkable slope 50 degrees.

## Not done in v1.4 (see PROJECT_ARCHITECTURE.md)
Multiplayer, navigation mesh, audio system, occlusion culling, cave interiors, lake reflections, clouds, splitting `actor.gd`.
