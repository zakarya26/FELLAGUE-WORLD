# FELLAGUE WORLD v2.14 — Global Matchmaking Live Fleet Integration

## Purpose
Connect the global one-tap play gateway to the authenticated game-server registry. Regions are discovered from currently healthy registered servers; no fixed region list is embedded. Players still do not choose a region, server, host, or port.

## Integration
`backend/fleet/global_matchmaking_fleet.py` exposes `GlobalMatchmakingFleet`:

- `region_catalog()` builds a dynamic region catalog from the registry snapshot.
- `regional_admitters()` creates one regional admission callable for every region with eligible capacity.
- Each admission callable filters to fresh `ready` servers, orders them by match utilization, player utilization, then reported server latency, and asks the trusted `reserve_match(identity, server, request_id)` adapter to atomically reserve a real match.
- A success is returned only when the reservation adapter returns HTTP-style status 200 or 201 and a dictionary payload. Retryable capacity/service failures may try the next eligible server. Other failures are returned without claiming success.
- The same `request_id` is passed to each reservation attempt. The regional reservation service MUST enforce idempotency for that ID across retries and server candidates.

Example wiring (inside the trusted backend process):

```python
fleet = GlobalMatchmakingFleet(registry, reserve_match_adapter)
gateway = GlobalPlayGateway(
    identity_directory,
    fleet.region_catalog,
    fleet.regional_admitters(),
)
```

If servers are added after gateway construction, refresh/rebuild the regional-admitter mapping in the service's controlled configuration lifecycle; do not accept region/server endpoints from a player request.

## Eligibility and capacity

- Registry `ready` state and a fresh authenticated heartbeat are mandatory.
- Draining, starting, stopped, unhealthy, and stale-heartbeat servers are excluded.
- Servers at configured player or match capacity are excluded.
- Defaults are 100 players and 5 matches per server; operators must set values to match the actual game-server build and measured resource limits.
- The region catalog is data-driven and supports arbitrary region IDs accepted by the registry; there is no MENA/Europe-only fallback.
- This integration does not migrate active players or move an active match to another region.

## Required production adapter contract
The `reserve_match` adapter is a trusted server-side integration to the actual regional match allocator. It must:

1. Authenticate the caller using private service credentials/mTLS or an equivalent authenticated channel.
2. Atomically reserve capacity and create/assign a real match on the selected server.
3. Enforce idempotency for `request_id` so retries cannot create duplicate matches.
4. Return a real match ID and short-lived join credential only after successful reservation.
5. Never trust client-supplied server IDs, hostnames, ports, region IDs, or player counts.
6. Apply game-specific capacity and party/squad constraints in the allocator.

The module deliberately does not invent a match when the adapter is missing or unavailable.

## Security and deployment notes

- Keep the registry, gateway, and regional allocator on authenticated private service paths; expose public ingress only through TLS termination and rate limiting.
- Never send registry server secrets or cloud-provider credentials to clients. The bridge strips known secret/internal fields from successful allocator responses.
- Keep the global identity ticket validation in `GlobalPlayGateway` and preserve short-lived join-token semantics.
- Configure capacity limits from production load tests. The defaults are conservative integration placeholders, not validated player limits.

## Validation boundary
The v2.14 automated tests use a local SQLite registry and deterministic reservation callbacks. They verify eligibility, dynamic region discovery, capacity filtering, stale heartbeat exclusion, server selection, failure behavior, and secret filtering. They do not prove public Internet reachability, provider provisioning, real match creation, anti-cheat, or production latency. No cloud servers were provisioned by this build.
