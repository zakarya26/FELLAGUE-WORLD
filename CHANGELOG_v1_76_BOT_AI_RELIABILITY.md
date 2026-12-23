# FELLAGUE WORLD v1.76 — Bot AI Reliability Fix

## Implemented
- Fixed a real server AI reference error in the active cover decision: the bot update loop now reads `cover_until` from `active_cover_record`, the dictionary it just loaded for that bot.
- Kept cover expiration, target-change invalidation, terrain-aware steering, terrain line-of-sight checks, and authoritative elimination on the server.
- Added a dedicated regression audit that specifically catches the stale undefined `bot_record` reference that escaped the previous static checks.

## Why this matters
The previous v1.75 bot update loop referenced `bot_record` in the cover-follow condition even though that local variable exists only inside `_nearest_bot_enemy`. That could prevent the server script from compiling or running correctly. This revision corrects the reference and adds a regression check.

## Validation
- v1.76 bot AI reliability audit: 8/8 PASS.
- v1.75 tactical AI audit: rerun separately; see package test output.
- ZIP integrity: checked after packaging.
- Godot 4.8 parser/runtime: NOT RUN (Godot executable is not available in this environment).
- Dedicated server and multi-client runtime: NOT RUN.

## Known limitations retained
- Bots still do not have building-wall/door collision-aware pathfinding or true indoor navigation.
- Cover and line-of-sight still sample terrain only.
- No production load test with 59 bots has been performed.
