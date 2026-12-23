# FELLAGUE WORLD v1.39 — Readable Named Region Map

- Improved the expanded world map so each of the 25 cells displays its actual region name on two centred lines instead of relying on internal numeric zone IDs.
- Increased responsive label sizing, added high-contrast name panels, and clarified the 5 x 5 cell boundaries.
- Preserved the existing region IDs, region positions, terrain, POIs, gameplay systems, and minimap footprint.
- Validation: `python3 tools/static_check.py` — 233 passed, 0 failed. Godot runtime rendering and device readability were not tested in this environment.
