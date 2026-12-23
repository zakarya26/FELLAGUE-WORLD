# v2.34 — Match Leaderboard API

- Added `GET /v1/leaderboard` to expose ranked public account statistics for the account service's configured region.
- Supported sort metrics: `wins`, `kills`, `assists`, `damage`, `xp`, and `matches`.
- Added bounded pagination (`limit` 1–50, `offset` 0–10000) and a total-entry count.
- Added deterministic tie-breaking (selected metric, wins, kills, then normalized username).
- Added presentation-only accuracy percentage derived from server-persisted hits and shots; zero shots returns 0.0.
- Excluded account IDs, credentials, tokens, and private profile fields from leaderboard entries.
- Kept region isolation explicit. This endpoint does not claim to aggregate rankings across regions; global federation is a separate follow-up requiring a trusted cross-region aggregation service.
