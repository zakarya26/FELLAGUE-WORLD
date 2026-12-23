# v2.39 — Global Clans Core

- Added persistent clan creation with globally unique names and tags.
- Added single-clan membership, one-time hashed invitations, and seven-day invite expiry.
- Added leader/officer invitation permissions and leader-only role management.
- Added safe leave behavior: a leader must transfer leadership before leaving a non-empty clan; a solo leader leaving deletes the empty clan.
- Added a global clan leaderboard endpoint at the service layer, with deterministic tie ordering and bounded page size.
- Membership and invite state are stored in SQLite with foreign-key enforcement and transactional writes.
- The service expects authenticated account IDs from its API boundary; it does not trust client-provided roles or scores.
- Clan wars, tournament scheduling, cross-region score federation, and Godot UI integration remain future work.

Validation: see `tests/backend/test_clan_service.py`. Godot 4.8 runtime and live multi-region deployment were not executed in this environment.
