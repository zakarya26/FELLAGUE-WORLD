# FELLAGUE WORLD v1.42 — Open Exploration & Squad Combat

## Gameplay changes
- Removed the invisible POI-build gate from region traversal. A region's optional landmark decoration no longer freezes the player at its boundary; player movement waits only for real streamed terrain collision.
- AI fighters outside the player's detailed terrain bubble are kept on the authoritative terrain-height function instead of being permanently frozen on the distant visual-only world surface.
- Added explicit team IDs: the player is team 0 and the 59 bots are distributed across four AI squads.
- Friendly-fire protection now exists in both target selection and the final damage application path.
- AI target scans now inspect up to eight nearby visible fighters, excluding squadmates.
- Improved bot combat engagement timing, effective firing distance and accuracy so bot-vs-bot encounters are more likely to resolve into actual fights.
- Bots redirect toward the player's landing area and periodically regroup around the player, keeping encounters near the active detailed terrain stream while the player explores the 25 regions.
- Slowed the safe-zone schedule substantially: the whole-map opening lasts four minutes before the first contraction, with longer subsequent waits and movements to give players time to explore.

## Preserved
- Existing authored region scenes, imported GLB assets, terrain generation, weapons, loot, doors, parachute, plane, UI and match flow.
- No existing gameplay systems or assets were intentionally removed.
