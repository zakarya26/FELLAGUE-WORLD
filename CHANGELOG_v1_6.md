# CHANGELOG v1.6 — Daylight depth and warning cleanup

## Implemented on the v1.5 project
- Removed the unused `bounds` local in `scripts/core/game.gd` (the first warning shown in the user's Godot 4.8 screenshot).
- Renamed the airborne bot's local `way` vector to `glide_vector` to remove the confusing local declaration warning shown in the screenshot; movement math is unchanged.
- Reduced ambient fill from 0.52 to 0.44 so direct daylight gives snow, ice and rock more readable shape instead of flattening the terrain.
- Reduced distance fog density from 0.005 to 0.0022 to preserve distant mountain and glacier contrast.
- Increased sun energy slightly from 1.05 to 1.12 for a clearer daytime read.
- Scaled directional shadow distance by quality: disabled on Low (shadows are already disabled there), 90 m on Medium, and 180 m on High. This avoids the previous 25 m shadow cutoff on High while keeping mobile quality tiers distinct.

## Preserved
- All existing gameplay systems, scenes, assets, world dimensions, zone IDs/layouts, chunk streaming and collision behavior.
- No external or Library project files were used.

## Validation limits
- Static project validation: 144 passed, 0 failed.
- ZIP integrity verified after packaging.
- Godot 4.8 is not installed in this environment. Engine parsing, scene launch, visual comparison and Android performance are not claimed as tested; please open this package in Godot 4.8 for the runtime check.
