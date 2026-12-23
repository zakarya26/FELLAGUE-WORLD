# v2.65 — Cross-Region Disaster Recovery

## Added
- Fail-closed recovery coordinator that discovers candidate checkpoints through an injected remote-replica adapter.
- Cross-region, match identity, source-server, schema, expiry, payload shape, size, and SHA-256 integrity validation before restore.
- Deterministic selection of the newest valid checkpoint generation.
- Mandatory external fencing grant before a live restore is attempted, preventing this module from independently promoting a second authoritative server.
- Durable SQLite recovery audit/idempotency records, stale-generation rejection, and retryable restore failures.
- Explicit adapter boundaries for replica discovery, fencing, and the Godot/dedicated-server live-state restore.

## Safety boundaries
- No remote region is provisioned by this code. Deployments must provide authenticated TLS-backed replica discovery and an authoritative fencing coordinator.
- A SHA-256 digest detects accidental or untrusted payload changes only when the expected digest itself is trusted; production adapters must authenticate and authorize replica responses (for example, signed envelopes/mTLS).
- This coordinator does not itself migrate sockets or guarantee zero-downtime failover. Player reconnection and live simulation adapters remain deployment responsibilities.
