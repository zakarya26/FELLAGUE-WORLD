# v1.93 — FLEET CAPACITY PLANNING & GUARDED SCALING

## Added
- Per-region demand-based capacity recommendations using real human-player reservations.
- Configurable target occupancy per match and minimum active match floor.
- Dashboard snapshot reports desired match count, scale-up recommendation, and idle scale-down candidates.
- MENA and Europe remain independently planned; no cross-region balancing is performed.

## Safety guarantees
- This release deliberately does not terminate idle matches automatically.
- Existing players are never migrated to another match or region by capacity planning.
- Recommendations are telemetry only; actual instance creation remains demand-driven through authenticated matchmaking and existing host/region admission controls.
- Match and port limits remain enforced by the existing per-region configuration.

## Validation boundary
- Backend unit tests validate planning calculations and verify that planning does not launch or stop processes by itself.
- A real Godot 4.8 headless launch and live MENA/Europe load test are still required before production deployment.
