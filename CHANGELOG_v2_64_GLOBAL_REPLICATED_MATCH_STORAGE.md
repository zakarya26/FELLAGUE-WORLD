# v2.64 — Global Replicated Match Storage Outbox

## Changes
- Added a durable SQLite outbox for copying validated match checkpoints to explicitly configured external replicas.
- Added replica-scoped, idempotent enqueue keyed by `(checkpoint_id, replica_id)`.
- Added immutable replication envelopes containing match/server identity, schema version, generation, expiry, payload, and SHA-256 payload digest.
- Added envelope integrity verification before dispatch and strict acknowledgement validation: a replica is marked successful only when it confirms storage and returns the exact envelope digest.
- Added retryable delivery states and attempt/error tracking for transport failures or invalid acknowledgements.
- Added per-replica health counts for pending, retrying, and successfully replicated checkpoints.
- Kept local checkpoint writes independent from remote availability; queued deliveries survive process restarts in the same durable database.

## Operational contract
- The transport is an adapter supplied by deployment. It must authenticate and encrypt transport, enforce replica authorization, persist idempotently using the checkpoint ID, verify the envelope digest, and return `{ "stored": true, "envelope_sha256": "..." }` only after durable commit.
- Delivery is at-least-once. A remote adapter must treat the checkpoint ID as an idempotency key.
- Configure replicas across independent hosts/failure domains. A replica ID alone does not create a remote server or provide geographic redundancy.

## Scope and limitations
- This release implements the durable replication queue and adapter contract, not a production cloud-storage provider or a live multi-region deployment.
- No remote endpoint, credentials, TLS configuration, cross-host restore, or disaster-recovery failover is provisioned by this code alone.
- Godot 4.8 runtime capture, Android reconnect, production network partitions, remote replica durability, and full host/disk-loss recovery remain deployment/integration tests.
