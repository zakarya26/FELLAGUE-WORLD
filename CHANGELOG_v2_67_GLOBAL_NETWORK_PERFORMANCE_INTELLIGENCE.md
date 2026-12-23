# FELLAGUE WORLD v2.67 — Global Network Performance Intelligence

## Added
- Durable SQLite ingestion of bounded RTT, packet-loss and jitter samples, keyed by caller-provided opaque sample IDs.
- Duplicate suppression, timestamp-window validation, finite-number checks and bounded metric validation.
- Rolling per-server and per-region summaries with freshness gating, median RTT, p95 RTT and connection-quality classification.
- Advisory server recommendations based on fresh measured p95 latency, jitter, packet loss, health and available capacity.
- Dynamic region/server identifiers; no fixed geography list and no player-facing manual server selection.

## Safety boundaries
- Recommendations are advisory only. This component does not migrate active matches or override authoritative matchmaking/failover.
- Samples are scoped to region/server and do not persist account IDs, IP addresses, device IDs or authentication tokens.
- No fresh measurements or fewer than the configured minimum samples means the server is not eligible for recommendation.

## Validation
See `TEST_REPORT_v2_67_GLOBAL_NETWORK_PERFORMANCE_INTELLIGENCE.md`.
