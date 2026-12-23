# Durable Fleet State — v1.86

## Storage configuration
The example fleet config now supports:

- `state_file`: atomic JSON snapshot of supervisor metadata.
- `journal_file`: append-only JSONL audit events.

Example paths are `/var/lib/fellague-fleet/state.json` and `/var/lib/fellague-fleet/events.jsonl`. Create the directory before deployment and restrict it to the fleet service account (for example directory mode `0700`, files `0600`). Use persistent local storage, not an ephemeral container filesystem. Keep backups of both files together.

## Snapshot contents
The snapshot stores schema version, save time, counters, admission flag, match metadata, journal sequence/hash, and the last 100 events. Writes use a same-directory temporary file, flush + `fsync`, atomic `os.replace`, and a best-effort directory `fsync`.

## Event journal
Every event includes a monotonically increasing sequence, timestamp, type, details, previous hash, and SHA-256 hash over canonical JSON. `verify_event_journal(path)` validates the sequence and chain. The authenticated `GET /v1/fleet/events` endpoint returns the recent in-memory events and current journal head; it does not stream the entire journal.

## Restart semantics
A fleet supervisor restart cannot prove that an old child process is alive or that it still hosts the expected match. Restored active records are therefore marked `interrupted`; they are not eligible for matchmaking. Reservations are not restored. Ports belonging to interrupted records remain unavailable because an orphaned old process might still be listening. Before operational reuse, inspect process ownership and logs, then clean up the orphan and its metadata through a controlled maintenance procedure.

## What this does not recover
This is control-plane durability, not battle-state durability. It does not serialize or restore Godot world state, player positions, health, weapons, inventory, loot, zone phase, kill feed, or match timer. The v1.85 45-second player reconnect still only works inside the original live dedicated-server process. If that process crashes, its live battle is lost. Do not advertise this release as seamless match recovery.

## Deployment checklist
1. Configure both paths on persistent storage and create the parent directory with restrictive permissions.
2. Back up the snapshot and journal as a matched pair.
3. Keep the fleet API on a private interface behind TLS/VPN and retain a 32-byte-or-longer admin key.
4. Monitor `durability.enabled`, `journal_sequence`, and the journal head in `/v1/fleet`.
5. Verify copied journals with `verify_event_journal()` before relying on them for incident review.
6. After supervisor restart, reconcile `interrupted` matches and orphaned OS processes before freeing ports.


## v1.87 integrity gate
On supervisor startup, when a durable snapshot and journal are configured, the complete journal is verified and its sequence/hash head are compared with the snapshot. A missing, malformed, truncated, or divergent journal marks `durability.integrity_ok=false`, records an integrity error, and disables matchmaking admission. Operators must preserve both files and investigate the mismatch; the service does not automatically repair or truncate audit history. The authenticated `/v1/fleet` response exposes `durability.integrity_ok` and `durability.integrity_error`. An administrator must not re-enable admission until the storage pair has been reconciled offline.
