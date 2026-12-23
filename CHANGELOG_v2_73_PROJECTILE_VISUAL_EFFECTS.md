# FELLAGUE WORLD v2.73 — Projectile Visual Effects

## Added
- Added `ProjectileVisuals`, a client-side Godot 4 presentation node.
- Added short-lived tracer meshes, muzzle flashes, and local impact markers.
- Added finite-vector and minimum-length validation before creating effects.
- Added lifetime cleanup and a configurable cap on active effects to bound scene-node and memory growth.
- Added `clear_effects()` and `active_effect_count()` for scene lifecycle management and diagnostics.

## Authority and networking boundary
This component is presentation-only. It does not decide whether a shot is valid, perform collision queries, apply damage, consume ammunition, or replicate authoritative state. Callers should invoke it only from confirmed/authorized combat events and provide already-resolved world-space positions. Replication transport and actual weapon/controller hookup remain integration work.

## Compatibility
Written for the project's Godot 4.x GDScript conventions. The script was not parsed by a Godot executable in this environment; run a Godot 4.8 headless project parse and Android device profiling before release.
