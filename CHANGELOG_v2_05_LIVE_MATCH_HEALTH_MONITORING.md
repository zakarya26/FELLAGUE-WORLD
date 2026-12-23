# v2.05 — Live Match Health Monitoring

- Added persistent, data-driven heartbeat monitoring for arbitrary region/server IDs.
- Classifies servers as healthy, degraded, or overloaded from latency, CPU and memory metrics.
- Detects stale heartbeat leases at snapshot time.
- Opens stable, deduplicated incidents while degradation persists and resolves them after a healthy heartbeat.
- Exposes snapshots and open incidents for an external fleet/recovery controller.
- No fixed region catalogue; monitoring accepts any valid region identifier.

This is a backend monitoring component. Heartbeat delivery must be authenticated and wired to actual dedicated servers by the deployment control plane. It does not perform network probes, restart processes, or trigger recovery automatically.
