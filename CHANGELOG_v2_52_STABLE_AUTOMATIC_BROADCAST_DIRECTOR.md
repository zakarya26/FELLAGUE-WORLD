# FELLAGUE WORLD v2.52 — Stable Automatic Broadcast Director

## Changes
- Prevented cinematic camera focus from being recalculated on every incoming public-actor snapshot.
- Kept focus cuts on the existing bounded eight-second director interval.
- Added an 8-point public-priority hysteresis threshold so minor priority fluctuations do not cause unnecessary camera cuts.
- Preserved immediate focus recovery when the current public actor disappears or no valid focus exists.
- Continued to use only server-approved public actor snapshots and the optional `spectator_priority` presentation hint.

## Validation
- Spectator cinematic director contract tests: 10 passed.
- Full backend test suite: 459 passed, 0 failed.
- Godot 4.8 editor/runtime and Android device tests were not run in this environment.
