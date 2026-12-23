# v1.89 — Regional Auto-Healing & Guarded Failover

## Added
- Per-region circuit breakers for MENA and Europe.
- Configurable consecutive-failure threshold and half-open probe cooldown.
- Repeated launch failures, process crashes, and failed restarts contribute to regional degradation.
- A region that is degraded temporarily rejects new match allocations and reports healthy alternative regions.
- A successful half-open allocation/restart closes the circuit and clears the failure streak.
- Fleet snapshot now exposes each region's health state, failure count, opening time, and last error.
- Dashboard heading updated to v1.89.

## Safety and player continuity
- Existing matches are never moved between regions by this feature.
- Account tokens are region-bound; silently moving a player from MENA to Europe would violate the current token/authentication boundary. The API therefore reports alternatives but does not claim cross-region player migration.
- Existing per-match bounded restart/backoff remains the auto-heal mechanism.
- Circuit breaker can be disabled in configuration; defaults are 3 consecutive failures and a 30-second probe cooldown.

## Configuration
`regional_failover.enabled`, `failure_threshold`, and `probe_cooldown_seconds` are documented in `backend/fleet/fleet_config.example.json`.
