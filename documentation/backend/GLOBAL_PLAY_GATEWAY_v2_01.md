# FELLAGUE WORLD v2.01 — Global one-tap play gateway

## Player flow
The client presents one action: **Play**. It silently gathers fresh RTT samples for configured global ingress endpoints, sends the federation ticket and samples to the global gateway, and receives a regional match allocation. The client does not select a region, server, host, port, or match ID.

## Gateway contract
`backend/fleet/global_play_gateway.py` provides `GlobalPlayGateway.play(...)`:

- Resolves the short-lived federation ticket against the global identity directory.
- Rejects missing, stale, or future-dated latency measurements.
- Scores only regions returned by the trusted catalog and only uses client RTT values as measurements, never client-supplied endpoint data.
- Selects the lowest-latency eligible region using the shared route policy.
- Delegates admission to a trusted regional adapter. The adapter receives the verified identity claims and an idempotency `request_id`.
- Fails closed if a region has no adapter, is unavailable, or refuses admission.
- Does not return a server browser or expose federation/access tokens and ranked candidate lists.

## Deployment integration required
This release adds the gateway orchestration contract and its tested decision logic. It does **not** claim that global admission is live by itself. Production deployment must:

1. Run the gateway behind HTTPS and authenticate its regional-adapter traffic using mTLS or an equivalent private service identity.
2. Connect `region_catalog` to the trusted global directory/fleet telemetry source.
3. Implement one `regional_admitters[region_id]` adapter per deployed region. Each adapter must securely exchange admission credentials with its regional fleet and make reservations idempotent by `request_id`.
4. Configure the client to measure latency silently against the configured ingress endpoints and submit only region IDs and RTT measurements with a fresh timestamp.
5. Keep each region's match state and player account data isolated. Do not migrate an active match when routing new players.

No sample hostnames, production secrets, or fake region availability are included. A missing region adapter produces a retryable error, not a false successful allocation.

## API response shape
Successful response fields are supplied by the regional adapter (for example `match_id`, `join_token`, `host`, `port`) plus `entry_mode=automatic`, `selected_region`, `global_subject`, and `request_id`. The gateway strips credential and internal-routing fields before returning the response.
