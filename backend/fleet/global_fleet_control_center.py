#!/usr/bin/env python3
"""Read-only global fleet control-plane aggregation.

The center aggregates observations from the configured health and recovery
services. It is region-count agnostic and never chooses a player's server or
moves a match between regions.
"""
from __future__ import annotations
import time
from collections import Counter, defaultdict


class GlobalFleetControlCenter:
    def __init__(self, health_monitor, recovery_controller=None, *, clock=time.time):
        if health_monitor is None or not callable(getattr(health_monitor, "snapshot", None)):
            raise ValueError("health_monitor_snapshot_adapter_required")
        self.health = health_monitor
        self.recovery = recovery_controller
        self.clock = clock

    def snapshot(self) -> dict:
        servers = self.health.snapshot()
        if not isinstance(servers, list):
            raise RuntimeError("invalid_health_snapshot")
        regions = defaultdict(list)
        statuses = Counter()
        for row in servers:
            if not isinstance(row, dict):
                continue
            region = row.get("region")
            server_id = row.get("server_id")
            status = row.get("status", "unknown")
            if not isinstance(region, str) or not region or not isinstance(server_id, str) or not server_id:
                continue
            safe = {k: row.get(k) for k in (
                "server_id", "region", "status", "heartbeat_age_seconds",
                "latency_ms", "cpu_percent", "memory_percent",
                "active_matches", "active_players", "last_seen")}
            regions[region].append(safe)
            statuses[status] += 1
        region_rows = []
        for region in sorted(regions):
            members = regions[region]
            counts = Counter(x["status"] for x in members)
            region_rows.append({"region": region, "server_count": len(members),
                                "status_counts": dict(sorted(counts.items())),
                                "active_matches": sum(int(x.get("active_matches") or 0) for x in members),
                                "active_players": sum(int(x.get("active_players") or 0) for x in members)})
        incidents_fn = getattr(self.health, "open_incidents", None)
        incidents = incidents_fn() if callable(incidents_fn) else []
        attempts_fn = getattr(self.recovery, "attempts", None)
        attempts = attempts_fn() if callable(attempts_fn) else []
        recovery_counts = Counter(x.get("state", "unknown") for x in attempts if isinstance(x, dict))
        return {"generated_at": float(self.clock()), "region_count": len(region_rows),
                "server_count": sum(len(v) for v in regions.values()),
                "status_counts": dict(sorted(statuses.items())),
                "open_incident_count": len(incidents) if isinstance(incidents, list) else 0,
                "recovery_state_counts": dict(sorted(recovery_counts.items())),
                "regions": region_rows,
                "servers": [regions[name][idx] for name in sorted(regions) for idx in range(len(regions[name]))]}
