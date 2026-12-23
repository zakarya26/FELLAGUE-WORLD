#!/usr/bin/env python3
"""Global multi-region orchestration for independent regional fleet supervisors.

Scaling is opt-in and scale-down is intentionally disabled: active human matches
are never stopped or migrated by this controller.
"""
from __future__ import annotations
import threading
import time


class GlobalFleetOrchestrator:
    def __init__(self, regional_supervisors: dict, *, policy=None, clock=time.time):
        if not isinstance(regional_supervisors, dict) or not regional_supervisors:
            raise ValueError("regional_supervisors_required")
        for region, supervisor in regional_supervisors.items():
            if not isinstance(region, str) or not region or not callable(getattr(supervisor, "snapshot", None)):
                raise ValueError("invalid_regional_supervisor")
        self.supervisors = dict(regional_supervisors)
        self.policy = dict(policy or {})
        self.clock = clock
        self.lock = threading.RLock()
        self._last_scale_up = {}
        self._events = []

    def tick(self):
        """Refresh every configured region and optionally add capacity from human demand."""
        outcomes = []
        with self.lock:
            for region, supervisor in self.supervisors.items():
                try:
                    supervisor.refresh()
                    snap = supervisor.snapshot()
                    region_data = snap.get("regions", {}).get(region, {})
                    planning = region_data.get("capacity_planning", {})
                    action = "observed"
                    if (self.policy.get("auto_scale_up_enabled") is True
                            and planning.get("scale_up_recommended") is True):
                        cooldown = max(10, int(self.policy.get("scale_up_cooldown_seconds", 60)))
                        now = float(self.clock())
                        if now - self._last_scale_up.get(region, 0) >= cooldown:
                            code, result = supervisor.allocate(region)
                            action = "scaled_up" if code == 201 else "scale_up_blocked"
                            self._last_scale_up[region] = now
                            self._events.append({"at": now, "region": region, "action": action,
                                                 "detail": result.get("error", "match_started")})
                    outcomes.append({"region": region, "status": "ok", "action": action,
                                     "active_matches": region_data.get("active_matches", 0),
                                     "reserved_human_players": region_data.get("reserved_human_players", 0)})
                except Exception as exc:
                    outcomes.append({"region": region, "status": "error", "error": type(exc).__name__})
            self._events = self._events[-200:]
        return {"region_count": len(self.supervisors), "regions": outcomes,
                "scale_up_enabled": self.policy.get("auto_scale_up_enabled") is True,
                "scale_down_enabled": False, "cross_region_migration": False,
                "sampled_at": float(self.clock())}

    def snapshot(self):
        regions = {}
        matches = []
        errors = []
        for region, supervisor in self.supervisors.items():
            try:
                data = supervisor.snapshot()
                region_summary = data.get("regions", {}).get(region, {})
                regions[region] = region_summary
                for match in data.get("matches", []):
                    if match.get("region") == region:
                        # Expose only operational metadata; no environment or player tokens.
                        matches.append({k: match.get(k) for k in (
                            "match_id", "region", "host", "port", "pid", "state",
                            "started_at", "last_seen", "restart_count", "process_alive",
                            "reserved_players", "performance")})
            except Exception as exc:
                errors.append({"region": region, "error": type(exc).__name__})
        return {"regions": regions, "matches": matches, "region_count": len(regions),
                "match_count": len(matches), "errors": errors,
                "policy": {"auto_scale_up_enabled": self.policy.get("auto_scale_up_enabled") is True,
                           "scale_down_enabled": False, "cross_region_migration": False},
                "recent_orchestration_events": list(self._events), "sampled_at": float(self.clock())}

    def run_failover(self, controller, health_probe, candidate_provider, failover_adapter):
        """Delegate guarded match failover using the current fleet snapshot.

        The controller persists suspicion/cooldown state. The adapter must perform
        checkpoint validation, distributed fencing and authoritative restore.
        """
        tick = getattr(controller, "tick", None)
        if not callable(tick):
            return {"error": "failover_controller_unavailable", "results": []}
        snapshot = self.snapshot()
        if snapshot.get("errors"):
            # A partial fleet view is not proof that a region or match is down.
            return {"error": "fleet_snapshot_incomplete", "retryable": True,
                    "results": [], "unavailable_regions": snapshot["errors"]}
        return tick(snapshot.get("matches", []), health_probe, candidate_provider, failover_adapter)

    def _target(self, region, server_id):
        supervisor = self.supervisors.get(region)
        if supervisor is None:
            return None
        record = getattr(supervisor, "matches", {}).get(server_id)
        if record is None or record.region != region:
            return None
        return supervisor

    def pause_server(self, *, region, server_id):
        supervisor = self._target(region, server_id)
        return bool(supervisor and supervisor.pause(server_id) is True)

    def resume_server(self, *, region, server_id):
        supervisor = self._target(region, server_id)
        return bool(supervisor and supervisor.resume(server_id) is True)

    def drain_server(self, *, region, server_id):
        supervisor = self._target(region, server_id)
        return bool(supervisor and supervisor.drain(server_id) is True)

    def restart_server(self, *, region, server_id):
        supervisor = self._target(region, server_id)
        return bool(supervisor and supervisor.restart(server_id) is True)
