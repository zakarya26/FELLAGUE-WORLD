# Test Report — v2.97

## Automated results
- Full backend suite: **763 passed** (`PYTHONPATH=. pytest -q tests/backend`).
- Python backend compile check: passed.
- ZIP integrity check: passed after packaging.

## Automated coverage
- Authenticated inventory endpoint rejects missing/invalid tokens.
- Internal vehicle grants require the service key.
- Identical grants are idempotent and vehicle IDs cannot be reassigned to another account.
- Inventory returns only the caller's owned vehicles and includes persisted cosmetic selections.
- Cosmetic writes validate allowlists and verify ownership.
- Another account cannot read or modify a vehicle's cosmetics.
- Regional token isolation is enforced.
- Godot API client/lobby wiring and restoration of saved cosmetic selectors are contract-checked.

## Validation limits
- Python backend/API tests can be run in this environment.
- Godot 4.8 parsing/runtime and Android UI/rendering were not executable here.
- Regional API deployment, TLS, live fleet integration, and cross-region replication are not claimed as tested.
