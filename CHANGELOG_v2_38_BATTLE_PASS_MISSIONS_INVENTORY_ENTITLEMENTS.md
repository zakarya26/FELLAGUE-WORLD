# v2.38 — Battle Pass, Daily/Weekly Missions & Inventory Entitlements

## Delivered
- Server-authoritative seasonal pass tiers with configurable free and premium reward tracks.
- Idempotent XP grants keyed by trusted backend event IDs; conflicting replays are rejected.
- Tier unlock calculation and single-claim enforcement.
- Premium-track activation entry point that requires a verified purchase reference from a trusted platform-receipt adapter.
- Daily and weekly mission definitions with bounded progress, active windows, metric validation, idempotent progress events, and single-claim XP rewards.
- Inventory entitlement ledger for claimed cosmetic/reward codes, plus an account-scoped entitlement listing API.
- SQLite persistence and transactional writes for progress, claims, and entitlements.

## Trust boundaries / integration notes
- These are backend service methods, not public HTTP routes. Wire them behind authenticated account routes and trusted internal match-result/mission-event producers.
- Never accept XP, mission progress, account IDs, or purchase verification claims directly from an untrusted client.
- `activate_premium` must only be called after Apple/Google/platform receipt verification by a trusted purchase adapter; this repository component does not verify store receipts itself.
- `inventory_entitlements` is the durable grant ledger. The existing Godot inventory runtime still needs a server-backed synchronization adapter to materialize entitlement reward codes into the player's visible cosmetic inventory.
- Reward codes are catalog identifiers, not item definitions. Validate configured codes against the production cosmetic catalog before deployment.

## Validation
- Added six focused tests covering XP idempotency/conflicts, tier unlocks, free/premium claims, inventory entitlement creation, daily/weekly mission progress, duplicate event handling, mission claim idempotency, and invalid input rejection.
- Full backend test suite and static compilation results are recorded in `TEST_REPORT_v2_38_BATTLE_PASS_MISSIONS_INVENTORY_ENTITLEMENTS.md`.
- Godot 4.8 runtime, platform billing, and live multi-region deployment are not claimed as tested by the Python suite.
