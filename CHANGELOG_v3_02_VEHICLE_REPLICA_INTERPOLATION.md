# FELLAGUE WORLD v3.02 — Vehicle Replica Interpolation

- Client-side vehicle replicas now retain the newest accepted authoritative transform as an interpolation target instead of snapping to every network snapshot.
- Added frame-rate-independent exponential transform blending for remote vehicle presentation; server simulation and authority remain unchanged.
- The first accepted snapshot initializes the replica immediately, avoiding a visible glide from its spawn placeholder.
- Large positional discontinuities use a direct transform snap rather than interpolating across the map, preventing long visual drift after teleports or major corrections.
- Stale and duplicate per-vehicle snapshots remain rejected before target updates.

Validation is limited to source-contract tests. This does not establish Godot runtime, Android device, packet-loss, or live multiplayer validation.
