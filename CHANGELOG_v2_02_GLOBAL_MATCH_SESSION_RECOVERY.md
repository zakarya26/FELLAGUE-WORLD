# v2.02 — Global Match Session & Reconnection

- Added SQLite-backed global match-session leases that survive gateway process restarts.
- Added opaque reconnect tokens stored only as SHA-256 hashes.
- Added heartbeat, reconnect, release, expiry, and superseded-session handling.
- Reconnect requests obtain fresh short-lived join credentials from a configured regional adapter; live credentials are never persisted.
- Added tests for persistence, expiry, renewal, token handling, release, supersession, and fail-closed adapter behavior.
- Does not claim restoration of dedicated-server world/combat state.
