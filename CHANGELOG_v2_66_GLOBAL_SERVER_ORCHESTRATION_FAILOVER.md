# v2.66 — Global Server Orchestration & Guarded Automatic Failover

- Added a durable cross-region failover controller with configurable consecutive-failure threshold and retry cooldown.
- Treats probe exceptions and non-boolean probe responses as UNKNOWN; unknown telemetry never increments failure counters.
- Requires repeated confirmed failures before attempting recovery, and ignores inactive/finished matches.
- Selects only healthy targets in a different region with available capacity, preferring lower measured latency and then greater free capacity.
- Requires the injected restore adapter to confirm recovery with a fencing token; a bare success flag is insufficient.
- Persists per-match monitoring, attempt, cooldown, and completion state in SQLite WAL with FULL synchronous durability.
- Adds `GlobalFleetOrchestrator.run_failover()` and fails closed when the global fleet snapshot is incomplete.
- No scale-down, forced live migration, or unfenced second match authority is introduced.

## Deployment boundary

This is an orchestration controller, not a hosted global fleet. Production use requires authenticated health probes, a trusted candidate-capacity provider, a distributed fencing/lease service, replicated checkpoint storage, and a restore adapter wired to `CrossRegionDisasterRecovery`. Godot 4.8 runtime, Android device, and multi-region infrastructure tests remain deployment gates.
