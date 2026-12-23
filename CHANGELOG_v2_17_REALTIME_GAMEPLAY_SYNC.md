# v2.17 — REAL-TIME GAMEPLAY NETWORK SYNCHRONIZATION

- Added authoritative, monotonically ticked match-frame publication and cursor-based replication reads.
- Added authenticated player-input intent queue with strict allowlist, type/range checks, replay rejection and rate limiting.
- Restricted frame publication and input consumption to trusted game-server adapters.
- Added bounded payloads and replication batch sizes.
- Added backend tests and integration/deployment contract documentation.
- No live transport or Godot runtime integration is claimed in this release.
