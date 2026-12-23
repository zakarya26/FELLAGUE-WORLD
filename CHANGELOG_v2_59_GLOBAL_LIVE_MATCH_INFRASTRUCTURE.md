# v2.59 — Global Live Match Infrastructure

- Added a unified live-match infrastructure snapshot across a dynamic number of regions.
- Aggregates healthy, degraded, stale/overloaded server counts and live match/player load.
- Exposes per-region admission readiness using configurable per-server match/player ceilings.
- Adds an explicit guarded recovery-cycle entry point; recovery remains delegated to an injected adapter.
- No player-facing server selection is introduced.

## Operational boundary
This is control-plane coordination and readiness reporting. Production heartbeat authentication,
real server provisioning, process restart, state transfer, and Android/Godot end-to-end validation
must be supplied and verified in the deployment environment.
