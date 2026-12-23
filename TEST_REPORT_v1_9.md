# FELLAGUE WORLD v1.9 — World Expansion Validation

## Change scope
- Expanded the playable world from 2,000 x 2,000 m (4 km²) to 8,000 x 8,000 m (64 km²).
- Kept the existing 5 x 5 layout and all 25 named regions; each region now spans 1,600 x 1,600 m.
- Kept each named point-of-interest footprint compact (200 x 200 m) so the larger regions retain substantial open polar wilderness between combat locations.
- Expanded terrain chunk bounds to cover the new world plus its existing one-chunk border ring.
- Updated minimap/world-size descriptions, terrain sampling tests, static validation expectations, and architecture documentation.
- Terrain remains streamed around the player with the existing LOD/collision budgets; no full-map mesh is created at once.

## Validation
- `python3 tools/static_check.py`: **144 passed, 0 failed**.
- `python3 tools/verify_reorg.py`: **44 passed, 1 failed**. The single failure is the expected comparison against historical pre-reorganisation source files; it flags 12 text files as differing beyond path-only repairs because this change intentionally updates world dimensions and related documentation/tests. No missing source paths or static-check failures were reported.
- Godot 4.8 headless import/runtime/terrain tests: **not run**; Godot executable is not available in this environment.
- Android device performance and gameplay scale: **not verified**.

## Important limitation
This is a data/configuration and procedural-world scale expansion. The existing 25 regional POI layouts are retained and remain compact; this change does not claim that every square metre is hand-built or that all 25 POIs have been newly art-authored.
