# FELLAGUE WORLD v1.37 — Named World Regions

- Updated the expanded world map to display the 25 region names instead of numeric zone IDs.
- Added a subtle light label strip and compact typography so names remain readable over each region tint on mobile screens.
- Removed the numeric prefix from the player-entered-region banner; the banner now shows the region name only.
- Kept numeric IDs internal for gameplay, terrain lookup, streaming, and safe-zone logic.

Validation: project static checker run after changes. Godot runtime rendering and device readability still require an in-engine/device check.
