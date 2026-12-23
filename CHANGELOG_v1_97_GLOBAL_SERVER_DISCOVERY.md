# FELLAGUE WORLD v1.97 — Global Server Discovery

## Added
- Public `GET /v1/regions` endpoint exposing a dynamically sized region catalog.
- Catalog entries include configured public host/port, enabled/configured state, admission availability, circuit-breaker health, active matches, reserved human players, capacity limit, and connection-quality summary.
- Placeholder hosts are withheld and reported unavailable; disabled or circuit-open regions cannot receive new-match recommendations.
- Region catalog omits all server secrets and internal environment variables.
- Client-side RTT measurement remains the selection mechanism; manual region choice and region-bound reservations are preserved.

## Safety and scope
- Discovery reports this fleet supervisor's configured region registry; it is not a global probing network and does not prove remote endpoint reachability. A deployment may expose this endpoint through a trusted global directory/reverse proxy.
- No cross-region player migration, match termination, or automatic failover of existing sessions was added.
- Public catalog uses `Cache-Control: no-store` so availability changes are not held by intermediary caches.
