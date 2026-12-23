# Spectator Feed & Match Replay — Service Contract

Use `SpectatorReplayService(database_path, match_server_secret, spectator_delay_seconds=30)` after authenticating all player/admin requests at the API gateway. The match-server secret must be unique and at least 32 bytes; never expose it to clients.

- `register_match(match_id, created_at=None, tournament_id=None)` — trusted gateway registers a match before streaming.
- `ingest_batch(payload, signature)` — trusted match server submits exactly `{match_id, sequence, captured_at, events}` signed by `sign_match_payload`. Sequence numbers must start at zero and be contiguous. Each batch is capped at 48 KiB and 128 events.
- `get_spectator_feed(match_id, now=None, after_sequence=-1, limit=50)` — returns only batches older than the configured delay while live; after completion the feed can catch up.
- `finalize_match(payload, signature)` — trusted server signs exactly `{match_id, completed_at, final_sequence, final_hash}`. Final head must match the stored chain.
- `get_replay(match_id, after_sequence=-1, limit=100)` — replay is unavailable until trusted finalization; supports pagination.
- `verify_replay_chain(match_id)` — validates contiguous sequence, SHA-256 content hashes, previous-hash links and stored head.

The feed is a delayed event transport, not a full Godot spectator client. API gateway must enforce tournament/public visibility, authentication, rate limits and privacy filtering. Never include hidden enemy positions, anti-cheat internals, account tokens or private party data in events. Production deployment still needs durable storage/retention policy, encrypted transport, backup, and Godot spectator/replay UI integration.
