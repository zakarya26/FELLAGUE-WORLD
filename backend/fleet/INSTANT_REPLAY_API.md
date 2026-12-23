# Instant Replay Clip Index API — v2.55

`InstantReplayIndex` creates bounded clip manifests from authenticated match-server replay batches. It stores batch sequence/hash references rather than player coordinates or client camera instructions.

- `InstantReplayIndex(secret, pre_roll_seconds=8, post_roll_seconds=6)` configures a bounded pre/post-roll window (pre-roll max 20s, post-roll max 15s).
- `ingest_batch(payload, signature)` accepts `{match_id, sequence, captured_at, events}` signed with HMAC-SHA256. Sequence must be contiguous and timestamps cannot regress. The rolling buffer holds at most 256 batches per match.
- `request_clip(payload, signature)` accepts `{match_id, highlight_id, trigger_sequence, trigger_at, label}` signed by the trusted match server. Labels are restricted to the public highlight allowlist. Trigger sequence and timestamp must match a buffered batch.
- `get_clip(match_id, highlight_id)` returns `pending`, `ready`, `expired_pre_roll`, or `incomplete_window`. Ready clips include ordered batch references and a SHA-256 manifest hash.

The API is an index/manifest layer, not a video encoder or camera renderer. A trusted replay renderer must resolve batch references against the authoritative replay archive. Connect it behind the authenticated gateway and apply existing caster publication controls before public release.
