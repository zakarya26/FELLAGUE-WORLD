# FELLAGUE WORLD v2.35 — Global Leaderboard Federation

- Added a global leaderboard aggregator that combines authenticated regional snapshots without merging regional account databases.
- Added region-specific HMAC-SHA256 snapshot authentication and canonical JSON signing.
- Added freshness windows, future-clock tolerance, monotonic per-region snapshot timestamps, and replay rejection.
- Added validation for global identity subjects, region ownership, metric bounds, accuracy counters, and duplicate subjects.
- Added cross-region identity deduplication and deterministic ranking tie-breaks.
- Public output omits global subjects and account IDs and identifies stale regions excluded from the board.
- Documented federation and deployment boundaries in `backend/auth/MATCH_RESULTS_API.md`.

## Validation boundary

The aggregator is unit-tested locally. Live regional snapshot export, secret provisioning, HTTPS transport, and full Godot-to-global-ranking integration have not been executed in this environment.
