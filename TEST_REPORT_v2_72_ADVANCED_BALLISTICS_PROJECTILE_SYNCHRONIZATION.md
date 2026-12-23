# Test Report — v2.72 Advanced Weapon Ballistics & Projectile Synchronization

## Automated results
- Added 9 source-level integration contract tests covering weapon projectile profiles, gravity, bounded path sampling, curved-path terrain blocking, server-history velocity prediction, server-derived impact data, and per-match metrics.
- Updated the previous terrain-obstruction contract to validate curved projectile-path collision rather than the superseded straight-ray hit test.
- Full Python test suite: **613 passed, 0 failed**.
- ZIP archive integrity check: passed.

## Not yet verified
- Godot 4.8 parser/runtime execution. No Godot executable is available in this environment.
- Live ENet multiplayer with multiple clients.
- Network soak tests under latency, jitter, and packet loss.
- Android CPU/battery profiling and weapon-by-weapon calibration.
- Client-side projectile visual rendering and interpolation.

## Scope note
The server now computes projectile trajectories and authoritative impact decisions when a shot request is accepted. Damage is still resolved immediately by the server after this bounded trajectory evaluation; this change does not implement a persistent, time-stepped projectile entity or client-side projectile visuals.
