# FELLAGUE WORLD v2.10 — Global Live Server Orchestration

## Scope
`GlobalFleetOrchestrator` coordinates an arbitrary mapping of independently operated regional `FleetSupervisor` instances. Each region remains isolated. It refreshes supervisors, aggregates safe operational snapshots, and can optionally add capacity in a region when its human-reservation capacity planner recommends it.

## Scale policy
- Scale-up is **disabled by default**. Enable only with `policy.auto_scale_up_enabled=true` after validating provider capacity, quotas, startup health checks, and billing limits.
- Scale-up uses the regional supervisor's existing `allocate(region)` admission checks and a per-region cooldown (`scale_up_cooldown_seconds`, minimum 10 seconds).
- Scale-down is intentionally disabled. The orchestrator never stops a match to reduce cost.
- Cross-region migration is disabled. Existing region-bound player sessions are not moved.
- Human reservations drive capacity recommendations; bots are not used as a scaling signal.

## Administrative actions
The orchestrator implements the v2.08/v2.09 allowlisted adapter contract. `server_id` is the regional match ID. Pause prevents new admission while preserving the process; resume requires a live process; drain stops new admission while existing players finish; restart is refused while any player reservation exists. Every target is checked against the named region.

## Integration
Construct one configured `FleetSupervisor` per region, then pass `{region_id: supervisor}` to `GlobalFleetOrchestrator`. The same orchestrator can be passed as the fleet adapter to `FleetAdminService`. Run `tick()` from a supervised scheduler and expose `snapshot()` only through the authenticated admin API. Keep regional supervisor processes and provider credentials private.

## Production requirements and limitations
This module coordinates configured supervisors; it does not provision cloud VMs/containers, configure DNS/firewalls, or create real worldwide regions. Provider-specific launchers, per-region credentials, TLS reverse proxy, secrets management, monitoring/alerting, quotas, and deployment automation remain operator responsibilities. A successful local unit test is not proof of live fleet availability. Validate Godot 4.8 dedicated-server startup and network gameplay in staging before enabling scale-up.
