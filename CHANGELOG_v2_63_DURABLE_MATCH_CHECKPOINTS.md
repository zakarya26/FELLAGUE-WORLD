# v2.63 — Durable Match State Checkpoint System

## Changes
- Added atomic, monotonic checkpoint generations per match/server using SQLite `BEGIN IMMEDIATE` transactions.
- Retain a bounded rolling history (default 3 checkpoints) instead of discarding the previous good checkpoint immediately.
- Add optional idempotency keys so retrying a checkpoint write cannot create duplicate generations.
- Validate checkpoint integrity and schema before restore; if the newest stored checkpoint is corrupt or unsupported, try the next retained valid checkpoint.
- Never fall back after the live restore adapter rejects a checkpoint; that requires explicit operational handling rather than silently restoring older match state.
- Add a health query exposing retained checkpoint count, latest generation/time, and earliest expiry.
- Add an in-place SQLite schema migration for existing v2.62 checkpoint databases.
- Preserve WAL mode, `synchronous=FULL`, bounded payload size, identity binding, and expiry cleanup.

## Scope and limitations
- This provides durable local SQLite checkpoint history on the host running the service.
- It does not by itself replicate checkpoints to another machine, guarantee survival of host/disk loss, capture a live Godot world, or prove a live cross-process restore. Those require configured capture/restore adapters and external replicated storage/backup operations.
- Godot 4.8 runtime, dedicated-server crash/restart, multi-process contention, Android reconnect, and production storage failover tests remain required.
