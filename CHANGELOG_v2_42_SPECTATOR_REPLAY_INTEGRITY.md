# FELLAGUE WORLD v2.42 — Spectator Feed & Replay Integrity

- Added a server-authenticated, delayed spectator event feed.
- Added strict match-server HMAC validation, contiguous sequence enforcement and payload/event size limits.
- Added replay batches with SHA-256 hash chaining and signed finalization.
- Replay playback is withheld until the trusted match server finalizes the match.
- Added paginated feed/replay reads and chain verification.
- Documented gateway visibility, privacy, authentication and production deployment requirements.

This is backend service functionality. It does not claim a finished Godot spectator UI, live video streaming, production deployment, or real-world match validation.
