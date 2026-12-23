# FELLAGUE WORLD v2.55 — Professional Instant Replay

- Added a bounded server-authoritative instant replay clip index with configurable pre-roll and post-roll windows.
- Clip requests are accepted only for signed highlight triggers that match an authenticated, buffered replay batch.
- Added contiguous sequence validation, monotonic timestamp validation, HMAC-SHA256 authentication, strict public highlight labels, duplicate-ID rejection, and per-match capacity limits.
- Clips remain pending until the post-roll window is present; missing pre-roll is explicitly marked expired and never published as ready.
- Ready manifests contain ordered replay batch sequence/hash references and a SHA-256 manifest digest. No client coordinates or private player data are exposed.
- Added API integration notes; actual video rendering remains the responsibility of the trusted replay renderer and gateway integration.
