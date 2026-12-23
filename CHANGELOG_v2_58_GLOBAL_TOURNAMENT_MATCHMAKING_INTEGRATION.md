# v2.58 — Global Tournament Matchmaking Integration

- Added an internal dispatcher that reads only ready, two-clan pending bracket pairings from an active tournament.
- Routes pairings across the currently healthy global fleet without a player choosing a region or server.
- Uses deterministic per-bracket-match request IDs and a durable SQLite dispatch ledger to make retries idempotent.
- Treats only adapter-confirmed reservations as queued; unavailable capacity remains retryable and is never reported as a successful match.
- Filters server credentials, provider tokens, internal hosts, and ranked candidate details from returned allocations.
- Added a dispatch status read model for trusted tournament operations.

Scope: this is the matchmaking control-plane integration. Production region ping optimization still requires real player/client RTT measurements; tournament dispatch uses healthy fleet availability/load ordering. The dispatcher does not create real cloud servers or prove live network connectivity by itself.
