# v1.99 — Global Automatic Routing Policy

## Player experience
The player presses **Play** once. No server browser, host/port entry, or manual region picker is part of the intended normal flow.

## Routing decision
`backend/fleet/global_route_policy.py` ranks configured regional candidates using client-measured RTT, regional health, match capacity, and recent connection-quality classification. It excludes placeholders, disabled/degraded/full regions, missing measurements, and invalid RTT values. RTT dominates the score; utilization and quality are tie-breakers. The output never asks the player to choose a server.

## Important deployment boundary
This is a deterministic routing policy component, not a live global ingress and not a cross-region identity implementation. The current account JWT and account database remain region-bound. A production global gateway must first authenticate the account, resolve its home identity, and route to an eligible game region that can accept that identity and report match results back to the account's home service. Until identity federation and result-service federation are deployed, the safe behavior is to keep the player in the account's home region rather than silently move them or break progression. No remote region is considered live merely because it appears in configuration.

## Production requirements still outstanding
- Deploy one globally reachable HTTPS entry point with health-aware edge routing.
- Implement globally unique account identity and secure regional token exchange.
- Federate match-result delivery to the account's home service.
- Provision and monitor actual regional dedicated-server fleets and UDP routes.
- Run end-to-end tests from multiple geographic networks.
