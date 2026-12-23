# v3.07.8 — Combat-to-Progression Winner Integrity

## Scope
Close a cross-system correctness gap between authoritative match completion in `systems/network/network_session.gd` and regional account progression in `backend/auth/auth_server.py`.

## Changes
- Dedicated-server match result rows now include an explicit boolean `won` value derived from the authoritative `winner_peer_id`; clients do not provide this field directly.
- The account service validates `won` as a JSON boolean and rejects `won=true` unless placement is 1.
- XP win bonus and account `wins` totals now use the explicit winner flag for new server reports, rather than inferring a win solely from placement 1.
- `(match_id, account_id)` idempotency comparisons include `won`, so a retry with changed winner status is rejected as a conflicting result.
- Existing SQLite databases receive a non-destructive `won` column migration. Historical placement-1 records are backfilled as wins to preserve existing progression.
- Legacy internal callers that omit `won` retain the previous placement-1 behavior during compatibility transition.
- API documentation updated with the new result contract.

## Correctness rationale
When the last remaining fighter is eliminated without a surviving winner, the elimination ledger can assign that final eliminated fighter placement 1 while the match completion path has `winner_peer_id == 0`. Placement alone must not grant a win or win XP bonus in that case. Explicit server-derived winner state separates placement from victory.

## Validation
- Full backend suite: 810 passed.
- Focused account API and elimination contract suite: 28 passed.
- GDScript static checker: 426 passed, 0 failed.
- Project integrity audit: 309 checks, 0 failures.
- Python bytecode/cache artifacts: none retained in the packaged project.
- Godot 4.8 runtime and live dedicated-server multiplayer/API flow: not executed in this environment; remain required before production verification.
