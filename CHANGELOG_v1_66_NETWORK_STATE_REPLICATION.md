# FELLAGUE WORLD v1.66 — Network State Replication Baseline

## Implemented
- Added a 20 Hz server-to-client state snapshot channel for connected human peers.
- Clients submit position, yaw, pitch and alive state while an allocated online match is active.
- Server checks peer membership, clamps angular values, and limits accepted displacement and vertical movement per sample.
- Client receives a sanitized peer-state dictionary and the match scene creates/removes visible remote fighter actors.
- Online match bot count now uses the server-allocated missing-slot count; offline training remains a separate 59-bot local mode.

## Important boundary
This is an early replication and movement-rate-validation layer, not production authoritative gameplay. The server currently validates client-submitted positions without running the full world collision/character simulation. It does not yet authoritatively validate firing, hit detection, health, inventory, loot, parachute state, zone damage, or bot AI. Do not expose this as a secure competitive multiplayer release.
