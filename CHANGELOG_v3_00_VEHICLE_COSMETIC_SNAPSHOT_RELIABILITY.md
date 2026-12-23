# FELLAGUE WORLD v3.00 — Vehicle Cosmetic Snapshot Reliability

- Added bounded periodic retries for client cosmetic snapshots while a vehicle visual replica exists. This handles the race where the client registers its replica before the server registers the corresponding garage visual.
- Snapshot retries also cover peers that establish their multiplayer transport after the vehicle visual was registered.
- Added a per-peer server cooldown for snapshot requests, including requests for unknown vehicle IDs, limiting reliable-RPC spam.
- Added strict vehicle-ID length/empty checks before server lookup and response.
- Clear client retry state when a vehicle visual is unregistered, and clear per-peer snapshot throttling state when an authenticated peer disconnects.
- Preserved server-authoritative cosmetic ownership, whitelists, per-vehicle revisions, and reliable unicast snapshot responses.

This is a Godot-side reliability and abuse-resistance improvement. It does not claim live multiplayer validation or replace production account/session authorization.
