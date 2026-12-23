# FELLAGUE WORLD v2.15 — Real-Time Multiplayer Match Session Integration

## Delivered
- Connected the global one-tap play gateway to the durable `GlobalMatchSessions` lease store through an optional injected session service.
- Successful regional admission can now issue an opaque reconnect token and session ID alongside the initial join allocation.
- Reconnect credentials are minted afresh by the regional match adapter; live join tokens and federation credentials are not persisted in the session database.
- If durable session registration is unavailable after regional admission, the gateway returns the valid initial allocation but explicitly marks reconnect as unavailable. It does not fabricate a reconnect session.
- Existing heartbeat, reconnect, release, expiry, and supersession behavior remains available in `GlobalMatchSessions`.
- Global region selection remains automatic and dynamic; clients still cannot choose a server or override region/host/port.

## Operational contract
- Inject `GlobalMatchSessions` into `GlobalPlayGateway(match_sessions=...)` and configure its `refresh_join_credentials` callback to call the trusted regional match service over an authenticated private channel.
- The regional service remains authoritative for live match state, player membership, seat ownership, and combat state. This session directory stores routing/reconnect metadata only.
- The client must protect its reconnect token as a bearer secret. Use TLS for all client and service traffic; do not log tokens.
- A production deployment still needs shared durable storage/HA policy, rate limiting, authenticated service-to-service transport, and real regional server integration.
