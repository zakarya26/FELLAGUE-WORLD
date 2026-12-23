# FELLAGUE WORLD v1.36 — Storm Zone Flow

- Moved the initial storm boundary outside the playable 12 km world (9000 m radius), so the match begins with the whole map inside the safe area.
- Kept the existing phase cadence: stationary warning/wait period, timed inward movement, then a stationary hold before the next movement.
- Bounded each later safe-circle centre shift to avoid random phases being pushed outside the playable world.
- Added an Arabic HUD countdown that distinguishes the waiting period from active zone movement.
- Preserved the existing outside-zone damage rules and minimap safe/next-circle display.

Validation: static project checker run after changes; see the generated test report. Godot runtime/device validation was not available in this environment.
