# v2.37 — Global Seasons & Competitive Rewards

## Added
- Added a persistent global season lifecycle with scheduled, active, and finalized states.
- Added signed regional season snapshots using per-region HMAC-SHA256 keys.
- Added timestamp validation, replay protection, duplicate identity rejection, and metric bounds.
- Added global standings with cross-region identity deduplication and deterministic tie-breaking.
- Added configurable, non-overlapping rank reward tiers.
- Added idempotent reward issuance backed by a `(season_id, global_subject)` uniqueness constraint.
- Added reward history lookup without exposing opaque global identities in public standings.

## Integration notes
`backend/fleet/global_seasons.py` is a backend service component. The current archive does not claim that the component is deployed to live cloud regions or mounted in the public HTTP router. Production rollout requires authenticated admin/internal routes, a secure per-region key store, region snapshot producers, and a reward-delivery adapter to the account inventory service. Reward rows are recorded here; this module does not independently grant in-game items.

## Compatibility
The existing global player and squad leaderboard modules remain unchanged. Season ranking is an additional layer and does not replace permanent lifetime statistics.
