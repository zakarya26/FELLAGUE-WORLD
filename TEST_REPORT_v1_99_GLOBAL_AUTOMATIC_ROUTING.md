# Test Report — v1.99 Global Automatic Routing Policy

- Backend unit/integration suite: **72 tests passed** (`python -m unittest discover -s tests/backend -v`).
- Added six tests for latency-based global region ranking, health/configuration/capacity filtering, missing/invalid latency rejection, duplicate IDs, latency ceiling, and utilization tie-breaking.
- Python bytecode compilation passed for the new routing policy and fleet manager.
- `backend/fleet/fleet_config.example.json` parsed successfully.
- ZIP archive integrity checked after packaging.

## Not verified / deployment prerequisites

- The new module ranks candidates but is not yet wired as a production global ingress. It does not create a cross-region match or migrate account identity.
- Account tokens and match-result persistence remain region-bound. Global identity federation and result federation are required before a player can be routed to a gameplay region different from their account home region.
- No real regional hosts, DNS, HTTPS ingress, UDP fleet, or geographically distributed clients were available for end-to-end tests.
- Godot 4.8 runtime validation was not performed because the engine executable is unavailable in this environment.
