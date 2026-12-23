#!/usr/bin/env python3
"""Bridge registered, healthy dedicated servers into global matchmaking.

Only servers with a fresh authenticated heartbeat in READY state are eligible.
A regional reservation adapter must atomically reserve a match/seat and be
idempotent for request_id; this module never fabricates a successful match.
"""
from __future__ import annotations

import math
import re
from collections import defaultdict
from typing import Callable


class GlobalMatchmakingFleet:
    def __init__(self, registry, reserve_match: Callable[[dict, dict, str], tuple[int, dict]], *,
                 max_players_per_server: int = 100, max_matches_per_server: int = 5,
                 max_rtt_ms: float = 500.0):
        if not callable(reserve_match):
            raise ValueError("reserve_match_adapter_required")
        if isinstance(max_players_per_server, bool) or not isinstance(max_players_per_server, int) or not 1 <= max_players_per_server <= 500:
            raise ValueError("invalid_player_capacity")
        if isinstance(max_matches_per_server, bool) or not isinstance(max_matches_per_server, int) or not 1 <= max_matches_per_server <= 100:
            raise ValueError("invalid_match_capacity")
        if isinstance(max_rtt_ms, bool) or not isinstance(max_rtt_ms, (int, float)) or not math.isfinite(max_rtt_ms) or max_rtt_ms <= 0:
            raise ValueError("invalid_max_rtt")
        self.registry = registry
        self.reserve_match = reserve_match
        self.max_players = max_players_per_server
        self.max_matches = max_matches_per_server
        self.max_rtt = float(max_rtt_ms)

    def _eligible(self):
        snap = self.registry.snapshot()
        result = []
        for row in snap.get("servers", []):
            if not isinstance(row, dict) or row.get("state") != "ready" or not row.get("matchmaking_eligible"):
                continue
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", str(row.get("server_id", ""))):
                continue
            players, matches = row.get("active_players"), row.get("active_matches")
            latency = row.get("latency_ms")
            if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in (players, matches)):
                continue
            if players >= self.max_players or matches >= self.max_matches:
                continue
            if isinstance(latency, bool) or not isinstance(latency, (int, float)) or not math.isfinite(latency) or latency < 0:
                continue
            result.append(dict(row))
        return result

    def region_catalog(self):
        groups = defaultdict(list)
        for server in self._eligible():
            groups[server["region"]].append(server)
        regions = []
        for region, servers in sorted(groups.items()):
            regions.append({
                "id": region, "enabled": True, "configured": True,
                "available_for_new_matches": bool(servers), "health": "healthy",
                "active_matches": sum(s["active_matches"] for s in servers),
                "max_instances": max(1, len(servers) * self.max_matches),
                "connection_quality": "good" if all(s["latency_ms"] <= 100 for s in servers) else "degraded",
                "server_count": len(servers),
            })
        return {"regions": regions}

    def regional_admitters(self):
        regions = {s["region"] for s in self._eligible()}
        return {region: self._make_admitter(region) for region in regions}

    def _make_admitter(self, region):
        def admit(identity, request_id):
            servers = [s for s in self._eligible() if s["region"] == region]
            servers.sort(key=lambda s: (s["active_matches"] / self.max_matches,
                                        s["active_players"] / self.max_players,
                                        s["latency_ms"], s["server_id"]))
            if not servers:
                return 503, {"error": "no_healthy_server_capacity"}
            # Try candidates in load order; only an adapter-confirmed reservation counts.
            retryable = {429, 502, 503, 504}
            last = (503, {"error": "no_server_capacity"})
            for server in servers:
                try:
                    status, payload = self.reserve_match(identity, server, request_id)
                except Exception:
                    status, payload = 503, {"error": "reservation_unavailable"}
                if status in (200, 201) and isinstance(payload, dict):
                    # Never return private registry data or server secrets.
                    safe = {k: v for k, v in payload.items() if k not in {
                        "server_secret", "bootstrap_token", "provider_token", "internal_host",
                        "ranked_candidates", "server_credentials"}}
                    safe.setdefault("server_id", server["server_id"])
                    return status, safe
                last = (status, payload if isinstance(payload, dict) else {"error": "invalid_reservation_response"})
                if status not in retryable:
                    return last
            return last
        return admit
