# v2.86 — Vehicle Explosion & Fuel Effects

## Added
- Server-originated, reliable vehicle explosion presentation events with stable event IDs.
- Per-peer explosion event validation and deduplication, with a bounded recent-event cache.
- A presentation signal carrying world position, radius and intensity so pooled 3D particles, one-shot audio and camera feedback can be connected without spawning heavyweight effects on every client.
- Authoritative fuel tank integrity, leak-rate calculation, passive fuel consumption and leak-driven fuel depletion.
- Fuel level and leak rate replicated in vehicle snapshots and clamped when received by clients.
- Empty fuel immobilizes the vehicle on the server.

## Integration boundaries
- `vehicle_explosion_presented` is the integration hook for actual particle and audio scenes; no sound or particle assets are fabricated by this backend change.
- Explosion damage to players or nearby vehicles must be applied by the authoritative combat/damage systems after their own range and line-of-sight validation. This event is presentation-only.
- Fuel leak visuals/audio should subscribe to `vehicle_fuel_leak_changed`; the event does not create unpooled emitters.
- Godot 4.8 runtime and multi-device network validation remain required.
