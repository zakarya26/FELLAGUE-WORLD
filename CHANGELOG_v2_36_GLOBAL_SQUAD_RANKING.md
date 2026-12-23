# FELLAGUE WORLD v2.36 — Global Squad Ranking

- Added a second authenticated federation stream for squad/team leaderboard snapshots, independent from individual player snapshots.
- Added region-key HMAC-SHA256 authentication, canonical payload signing, freshness validation, monotonic per-region timestamps, and replay rejection for squad snapshots.
- Added strict validation for squad identities, names, regional ownership, bounded team metrics, unique squad IDs, and roster size (up to four members).
- Added bounded per-member public statistics (kills, assists, damage) while stripping member and squad global identity subjects from public output.
- Added cross-region squad identity deduplication using the newest authoritative regional snapshot.
- Added deterministic global squad ranking by wins, matches, kills, or total points with pagination and stale-region reporting.
- Added API routes: `POST /internal/v1/region-squad-snapshot` and `GET /v1/global-squad-leaderboard`.
- Added tests for federation aggregation, roster privacy, authentication, replay rejection, validation, cross-region deduplication, and HTTP routes.

## Validation boundary

Local unit tests validate the federation component. Production regional exports, HTTPS deployment, secret provisioning, and live Godot client integration remain deployment/runtime tasks and have not been executed here.
