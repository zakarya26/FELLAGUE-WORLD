# FELLAGUE WORLD v1.43 — Mobile Performance & Progressive Regions

## Performance fixes
- Reduced streamed terrain overlay radius substantially; the continuous 12 km world base still renders the distant landform.
- Reduced per-frame terrain mesh build budgets for low/medium/high quality tiers.
- Default graphics quality is now Low on fresh installs; players can raise it in the lobby settings.
- Staggered all 59 bot decision updates to approximately 8 Hz while retaining normal character physics.
- Skip distant bot blob-shadow ground-height calculations.

## Loading and exploration fixes
- The match now starts when the spawn-area terrain collider and its own landmark are ready, instead of waiting for all 25 regions.
- Remaining regional compounds build progressively only when they approach the player's/plane's route.
- Distant regions remain available and are not deleted; they are built when approached.

## Preserved
- 25 region identities and authored scenes, 59 bots, weapons, loot, doors, plane, parachute, safe zone, and existing gameplay flow.
