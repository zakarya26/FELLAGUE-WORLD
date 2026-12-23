# v1.91 — ADVANCED PLAYER CONNECTION & MATCH SERVER QUALITY

## Added
- Extended the authenticated `POST /v1/matchmaking/telemetry` payload with optional `packet_loss_percent` (0–100) and `jitter_ms` (0–5000), while preserving compatibility with v1.90 clients that send only `rtt_ms`.
- Telemetry remains bound to the signed account region and an active player assignment; clients cannot submit an account ID, region override, or match ID.
- Per-player connection classification: `good`, `degraded`, or `poor`, using bounded RTT, packet-loss, and jitter measurements.
- Regional dashboard aggregates: average packet loss, average jitter, poor-quality player count, and a regional connection-quality state.
- All metrics use the existing 90-second freshness window; stale reports are excluded.
- Invalid, out-of-range, unauthenticated, unassigned, and cross-region submissions remain rejected.

## Client integration
POST JSON such as `{ "rtt_ms": 48, "packet_loss_percent": 0.5, "jitter_ms": 8 }` to `/v1/matchmaking/telemetry` with the assigned player's bearer token. Packet loss and jitter must be measured from actual network samples by the client; do not fabricate values. Existing clients may continue sending `{ "rtt_ms": 48 }`.

## Safety and scope
- Quality metrics are monitoring signals only. They do not forcibly migrate players, change account regions, or guarantee a better route.
- MENA and Europe remain isolated; no cross-region player transfer is introduced.
- Real network path quality requires live deployment and measurement; unit tests use deterministic synthetic samples.
