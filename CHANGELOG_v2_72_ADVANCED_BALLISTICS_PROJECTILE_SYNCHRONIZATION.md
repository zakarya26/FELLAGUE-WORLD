# v2.72 — Advanced Weapon Ballistics & Projectile Synchronization

## Added
- Server-owned projectile trajectories for AK/rifle, SMG, shotgun, sniper, and pistol weapon profiles.
- Weapon-specific projectile speed and hit-radius parameters with gravity applied to the trajectory.
- Bounded trajectory sampling (maximum 128 segments) and server-side terrain blocking along the curved projectile path (rather than a straight-ray shortcut).
- Target-motion prediction from the latest two accepted server history samples, with velocity clamped to the authoritative movement-speed limit.
- Earliest-impact selection when multiple targets intersect the same projectile path.
- Shot events now include server-derived projectile flight time and impact distance for presentation/diagnostics.
- Damage remains an immediate server decision after bounded trajectory evaluation; this is not yet a persistent time-stepped projectile entity.
- Per-match metrics for projectile simulations, terrain-blocked paths, and projectile hits.

## Authority and fairness
- Clients still submit only weapon ID and request sequence; they cannot submit projectile positions, impact timestamps, or hit results.
- Weapon cadence, ammunition, trajectory, terrain collision, target validation, damage, and elimination remain server-authoritative.
- Projectile path sampling and target-history use are bounded to limit server work and reject unavailable historical target states.

## Remaining validation
- Godot 4.8 parser/runtime validation is required; the current environment does not provide the Godot executable.
- Live ENet multi-client tests under latency, jitter, and packet loss remain required.
- Android performance profiling and weapon-specific trajectory/hit-radius calibration remain required.
- Client-side projectile visuals and interpolation are not claimed as complete by this backend simulation change.
