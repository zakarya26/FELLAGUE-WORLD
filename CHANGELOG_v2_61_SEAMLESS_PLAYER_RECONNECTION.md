# v2.61 — Seamless Player Reconnection

- Added single-use reconnect-secret rotation after the regional match adapter successfully mints fresh join credentials.
- The prior reconnect secret is invalidated atomically with a conditional SQLite update, preventing replay and ensuring only one concurrent request can claim a lease rotation.
- Credential refresh failures leave the existing reconnect secret valid for a retry.
- The response returns the newly rotated reconnect secret; clients must securely replace their stored token after a successful reconnect.
- Existing lease expiry, release, heartbeat, and durable-session behavior remain in place.

This is a backend session-control improvement. It does not itself guarantee uninterrupted gameplay or migrate live simulation state; the Godot client must persist the rotated secret securely and the regional match adapter must restore authoritative player state.
