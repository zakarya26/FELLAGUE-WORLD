# Live Match Health Monitoring — v2.05

`backend/fleet/live_match_health.py` stores the latest server heartbeat in SQLite (WAL + FULL synchronous mode). `heartbeat()` validates metrics and updates a server record. Regions and server IDs are data-driven and are not restricted to a predefined list.

## Metrics and classification
- `latency_ms`: degraded at 180 ms; overloaded at 350 ms.
- `cpu_percent`: overloaded at 90%.
- `memory_percent`: overloaded at 92%.
- A heartbeat older than the configured timeout (default 30 seconds) is reported as `stale` by `snapshot()`.
- Thresholds and timeout can be set in the constructor.

## Integration
Call `heartbeat()` from an authenticated regional control-plane endpoint after validating the reporting server identity. `snapshot()` provides current fleet health; `open_incidents()` provides incidents for an external alerting/recovery controller. A degraded/overloaded incident remains stable while the server remains unhealthy and is resolved by a subsequent healthy heartbeat.

## Boundaries
This module does not authenticate network requests itself, probe hosts, know whether a process is truly dead, restart dedicated servers, or invoke `LiveMatchRecovery`. Production deployment must connect authenticated server telemetry and incident consumers. Stale status is computed from heartbeat age; it is not a claim that a physical server has been independently verified offline.
