# FELLAGUE WORLD v1.44 — Zone Crossing Fix

- Fixed an invisible movement barrier at streamed terrain-chunk edges.
- The player is no longer frozen while the next detailed terrain collision chunk is building.
- During that short streaming window, player height is held to the continuous terrain height function and vertical velocity is neutralized.
- Existing detailed chunk collision resumes automatically when it becomes available.

Validation: source patch and ZIP integrity checked. Godot runtime/device FPS test not run in this environment.
