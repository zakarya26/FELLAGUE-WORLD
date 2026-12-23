# Global replicated match storage — v2.64

`backend/fleet/match_checkpoint_replication.py` adds a durable outbox between the local checkpoint store and deployment-managed remote replicas.

## Integration outline

1. Save a checkpoint with `MatchStatePersistence.save_checkpoint(...)`.
2. Enqueue its returned `checkpoint_id` for each configured replica with `MatchCheckpointReplication.enqueue_checkpoint(checkpoint_id, replica_id)`.
3. A background worker calls `deliver_pending(replica_id, put_replica, limit=...)`.
4. `put_replica(replica_id, envelope, idempotency_key)` sends the envelope through an authenticated, encrypted transport to a replica service.
5. The replica service validates identity/schema/expiry and payload SHA-256, stores idempotently using `idempotency_key`, then returns the stored envelope digest.
6. Monitor `health(replica_id)` and alert on persistent retry backlog.

## Delivery semantics

- Local queue writes are durable in SQLite WAL with `synchronous=FULL`.
- Dispatch is at-least-once; remote writes must be idempotent.
- The queue validates its own envelope digest and validates the acknowledgement digest before marking success.
- Failed transport calls and bad acknowledgements remain retryable.
- Queueing and delivery are deliberately separate, so a remote outage does not block the authoritative local checkpoint operation.

## Security and production requirements

The adapter is a trust boundary. Do not expose it directly to clients. Use mutually authenticated TLS or equivalent service authentication, per-replica authorization, secret rotation, request size limits, rate limits, and audit logs. The digest detects corruption but is not an authentication mechanism. Configure physically independent replica hosts and test restore from the replica before claiming disaster-recovery readiness.
