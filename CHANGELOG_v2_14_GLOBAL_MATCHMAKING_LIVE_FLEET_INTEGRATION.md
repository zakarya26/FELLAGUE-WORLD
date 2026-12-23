# v2.14 — GLOBAL MATCHMAKING LIVE FLEET INTEGRATION

- Added `GlobalMatchmakingFleet` bridge between authenticated server registration and global one-tap matchmaking.
- Builds a dynamic region catalog from healthy, heartbeat-fresh registered servers.
- Filters servers by ready state and configurable player/match capacity.
- Chooses a server by match utilization, player utilization, then reported latency.
- Delegates actual match creation/reservation to an injected trusted adapter and forwards the idempotency request ID.
- Fails closed when no healthy capacity exists or the reservation adapter fails; no fabricated match success.
- Filters known server/provider secrets and internal routing fields from returned payloads.
- Added seven backend tests for dynamic regions, readiness, capacity, stale heartbeat, server selection, and failure handling.
- No player-facing manual region/server selection and no active-match migration added.
