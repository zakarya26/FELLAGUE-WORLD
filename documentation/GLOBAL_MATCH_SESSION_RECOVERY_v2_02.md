# Global match-session recovery — v2.02

The global gateway can persist a reconnect lease independently of the in-memory fleet supervisor. `backend/fleet/global_match_sessions.py` stores the global subject, match/region routing metadata, expiry, and a SHA-256 hash of a random reconnect token in SQLite. The raw reconnect token is returned only at session creation; only its hash is persisted. Live join credentials are deliberately excluded from storage.

## Lifecycle

1. After a successful global admission, the trusted backend calls `GlobalMatchSessions.create(global_subject, allocation)` and securely delivers the returned `reconnect_token` to that authenticated client.
2. The client periodically calls `heartbeat(reconnect_token)` before the lease expires.
3. After a network interruption, the client calls `reconnect(reconnect_token)`. The service looks up the original match and invokes the configured `refresh_join_credentials(session)` adapter to obtain a fresh short-lived `join_token` from the authoritative regional match service.
4. The client calls `release(reconnect_token)` when leaving normally. New sessions for the same global subject supersede the prior active session.

## Important boundaries

- This is durable session-routing metadata, not a snapshot of the game world. The dedicated match process remains authoritative for player position, inventory, combat state, and whether the match is still recoverable.
- If the regional match is gone or cannot issue fresh credentials, reconnect fails closed with a retryable service error; no fake successful reconnect is returned.
- The reconnect token is a bearer secret. Deliver it only over HTTPS, keep it out of logs/analytics, and protect the SQLite file with restrictive filesystem permissions and encrypted backups.
- Deployments must configure a real `refresh_join_credentials` adapter authenticated to each regional match service. The module does not invent hosts, ports, or credentials.
- Fleet supervisor restart persistence is improved for the session lease, but restoration of the actual dedicated-server world state requires separate server-side checkpoint/snapshot support.
