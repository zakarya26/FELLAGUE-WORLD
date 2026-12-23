# v2.71 — Advanced Hit Registration & Lag Compensation

## Added
- Hardened server-owned historical pose lookup with explicit validity metadata.
- Rejects rewind queries that fall too far before the oldest retained sample or rely on stale latest history.
- Interpolates position, yaw (using shortest-angle interpolation), and pitch between authoritative samples.
- Keeps the shooter shot resolvable when shooter history is unavailable by falling back to the current server-approved shooter pose without rewind.
- Skips targets whose historical pose cannot be validated, rather than silently evaluating against an arbitrarily clamped history edge.
- Adds server-side counters for unavailable historical samples and successful rewind evaluations.

## Authority and fairness
- Rewind time continues to be derived only from server-measured RTT; clients cannot submit timestamps or hit results.
- Hit, terrain line-of-sight, team, damage, and elimination decisions remain server-authoritative.
- Historical lookup gaps are bounded to avoid granting hits against stale target positions.

## Remaining validation
- Godot 4.8 parser/runtime validation.
- Live ENet multi-client tests under latency, jitter, and packet loss.
- Android device testing and weapon-by-weapon hitbox calibration.
