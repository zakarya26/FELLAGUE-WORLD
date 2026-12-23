# Match State Persistence — v2.03

## Scope
`backend/fleet/match_state_persistence.py` adds a durable checkpoint store for authoritative match servers. A checkpoint is bound to both `match_id` and `server_id`, carries a schema version, a SHA-256 integrity digest, creation time and bounded retention expiry.

## API
- `save_checkpoint(match_id, server_id, state)` validates identity and JSON data, caps serialized payloads at 8 MiB, and commits a complete checkpoint in a SQLite transaction using WAL and FULL synchronous mode. A new checkpoint supersedes the previous active checkpoint for the same match/server pair.
- `capture_and_save(...)` invokes an injected authoritative `capture_state(context)` adapter before storing its snapshot.
- `restore_latest(...)` expires stale entries, checks identity, schema version, digest and payload shape, then invokes the injected `restore_state(state, context)` adapter.
- `prune()` removes expired and superseded checkpoint rows.

## Security and consistency
The checkpoint store accepts only JSON-serializable state and does not store reconnect tokens, join tokens, access tokens, passwords or federation credentials. The SHA-256 digest detects accidental or unauthorized payload changes; it is an integrity check, not an authenticity signature. Keep the SQLite database on protected server storage and restrict write access to trusted server processes.

## Integration boundary
This backend component does **not** automatically capture a running Godot scene, physics state, replication state, or player inventory. The authoritative dedicated game server must implement and inject `capture_state` and `restore_state`, serialize all gameplay-critical state, validate it, and restore it safely before accepting players. If those adapters are absent, operations return retryable errors rather than pretending recovery succeeded. Cross-server migration is deliberately not permitted by default: restore requires the exact match and server identity.
