# FELLAGUE WORLD v2.16 — Authoritative Multiplayer State & Player Reconnection

- Added a durable SQLite authoritative-match snapshot store with monotonic revisions and compare-and-swap updates.
- State commits require an explicit trusted-server authorization flag; stale revisions, oversized payloads, invalid JSON values and finished matches are rejected.
- Added server-authorized player disconnect handling and time-limited reconnection preserving the original team and slot.
- Reconnect credentials are stored as SHA-256 digests, compared in constant time, and rotated after successful use to prevent replay.
- Match completion releases player reconnect credentials and blocks further state commits.

## Integration boundary
This is a backend building block. A trusted regional game-server adapter must authenticate the server and call the methods only after validating authoritative gameplay. The flag is an in-process trust boundary, not a substitute for network authentication. No live cloud match or Godot runtime was launched in this build.
