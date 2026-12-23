# v2.13 — Global game-server bootstrap and registration

- Added one-time, expiring bootstrap credentials for provisioned server identities.
- Added authenticated game-server registration and per-server heartbeat secrets.
- Added dynamic region registration, health leases, bounded telemetry, and readiness eligibility.
- Added a small JSON HTTP service for health, registration, heartbeat, and internal server snapshots.
- Stale servers are marked unhealthy and excluded from matchmaking eligibility.
- No player-facing region/server picker and no automatic migration of active matches were introduced.
- Added security and deployment documentation; TLS must be provided by a reverse proxy.
