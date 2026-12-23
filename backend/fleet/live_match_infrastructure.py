#!/usr/bin/env python3
"""Unified live-match fleet view and guarded recovery orchestration.

This control-plane coordinator combines authenticated health observations with
optional recovery dispatch. It reports readiness/capacity; it does not create,
restart, or migrate game-server processes on its own.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any


class LiveMatchInfrastructureCoordinator:
    """Expose dynamic fleet readiness and invoke an injected recovery adapter."""

    def __init__(self, health_monitor, *, auto_recovery=None,
                 max_matches_per_server: int = 100,
                 max_players_per_server: int = 500):
        self.health = health_monitor
        self.auto_recovery = auto_recovery
        self.max_matches = max(1, int(max_matches_per_server))
        self.max_players = max(1, int(max_players_per_server))

    def snapshot(self) -> dict[str, Any]:
        rows = self.health.snapshot()
        regions: dict[str, dict[str, Any]] = defaultdict(lambda: {
            "servers": 0, "healthy_servers": 0, "degraded_servers": 0,
            "unavailable_servers": 0, "active_matches": 0,
            "active_players": 0, "accepting_new_matches": False,
        })
        for row in rows:
            region = row.get("region")
            if not isinstance(region, str) or not region:
                continue
            item = regions[region]
            item["servers"] += 1
            status = row.get("status")
            if status == "healthy":
                item["healthy_servers"] += 1
            elif status == "degraded":
                item["degraded_servers"] += 1
            else:
                item["unavailable_servers"] += 1
            matches = row.get("active_matches", 0)
            players = row.get("active_players", 0)
            if isinstance(matches, int) and matches >= 0:
                item["active_matches"] += matches
            if isinstance(players, int) and players >= 0:
                item["active_players"] += players
        for region_id, item in regions.items():
            item["accepting_new_matches"] = any(
                row.get("region") == region_id and row.get("status") == "healthy"
                and row.get("active_matches", 0) < self.max_matches
                and row.get("active_players", 0) < self.max_players
                for row in rows
            )
        region_rows = [{"region": key, **value} for key, value in sorted(regions.items())]
        ready = sum(1 for row in rows if row.get("status") == "healthy"
                    and row.get("active_matches", 0) < self.max_matches
                    and row.get("active_players", 0) < self.max_players)
        return {
            "status": "ready" if ready else "no_healthy_capacity",
            "server_count": len(rows), "ready_server_count": ready,
            "region_count": len(region_rows), "regions": region_rows,
            "recovery_adapter_configured": self.auto_recovery is not None,
        }

    def run_recovery_cycle(self) -> dict[str, Any]:
        if self.auto_recovery is None:
            return {"dispatched": 0, "skipped": 0,
                    "errors": [{"error": "recovery_adapter_unavailable"}]}
        return self.auto_recovery.evaluate()
