# v1.98 — Automatic Play Entry

- Added authenticated `POST /v1/play`; client sends no region, host, port, or match ID.
- Matchmaking selects/reuses a healthy, least-loaded match automatically within the authenticated account region.
- Updated the Godot matchmaking client to use `/v1/play`.
- Updated the lobby: removed manual server IP/DNS entry and direct-server fallback; online action is now `ابدأ اللعب أونلاين`.
- Kept the region selector only for the current region-bound account identity model, not for choosing individual servers.
- Updated worldwide routing docs to require a real global ingress and explicitly retained cross-region account federation as future work.
