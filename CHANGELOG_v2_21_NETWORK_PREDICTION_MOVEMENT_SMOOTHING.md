# FELLAGUE WORLD v2.21 — NETWORK PREDICTION & PLAYER MOVEMENT SMOOTHING

## Changes
- Connected the existing `GameplayReplication` interpolation output to the live remote-actor presentation path in `scripts/core/game.gd`; remote actors are no longer teleported to each incoming network snapshot.
- Added adaptive interpolation delay: starts at 85 ms and increases with measured jitter, capped at 180 ms.
- Added bounded velocity-based extrapolation for short snapshot gaps (maximum 45 ms and 14 world units/second).
- Added a discontinuity reset for unusually large snapshot jumps so stale velocity is not carried across a teleport/spawn correction.
- Kept snapshot buffers bounded to 8 samples per peer and 64 peers; disconnected peers are removed from presentation buffers.
- Kept local movement responsive through the existing client-side local physics simulation. Server-side movement validation remains authoritative; this release does not add full input-command prediction/reconciliation with acknowledged server ticks.
- Matchmaking, automatic global region/server selection, server authority, and combat/damage authority are unchanged.

## Validation
- Backend and static-contract test suite: 261 passed.
- Python compilation, JSON validation, and ZIP integrity checks are recorded in the accompanying test report.
- Godot 4.8 runtime/parser and real multi-device network play were not available in this environment; the GDScript changes therefore still require an engine/runtime test.
