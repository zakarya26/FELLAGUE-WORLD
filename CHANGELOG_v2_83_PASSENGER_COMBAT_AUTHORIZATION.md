# FELLAGUE WORLD v2.83 — Passenger Combat Authorization

- Added a passenger fire-intent request path over the existing Godot multiplayer authority boundary.
- The server validates that the sender occupies a passenger seat (1–3); the driver cannot use this path.
- Added finite, near-unit aim-vector validation, monotonically increasing per-peer shot sequences, and a 60 ms server-side request throttle.
- Successful requests emit `passenger_fire_authorized` with peer, vehicle, seat, sequence and normalized aim direction for the authoritative weapon/combat system to consume.
- The bridge deliberately does not perform raycasts, consume ammunition, select weapons, or apply player/vehicle damage. Those remain responsibilities of the authoritative combat pipeline.

## Integration requirements and limitations

- Connect `passenger_fire_authorized` to the server-side weapon controller; validate equipped weapon, ammunition, fire cadence, muzzle origin and line of sight there before resolving hits.
- Passenger muzzle origins should be authored as per-seat weapon sockets in vehicle scenes; this stage carries aim intent only.
- Driver-side weapon policy is unchanged and must be handled by the existing player combat controller.
- Godot 4.8 runtime and multi-device online testing were not available here. Python contract tests validate source-level invariants only.
