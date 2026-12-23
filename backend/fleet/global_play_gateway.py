#!/usr/bin/env python3
"""Single-button global play ingress for FELLAGUE WORLD.

The gateway validates a short-lived federation ticket, ranks eligible regions
using client-measured RTT samples, and delegates admission to a trusted regional
adapter. It never accepts a player-supplied host, port, region, or match ID.
Regional adapters must authenticate the gateway over a private authenticated
channel and reserve seats idempotently by request_id.
"""
from __future__ import annotations

import re
import secrets
import time
from typing import Callable

from backend.fleet.global_route_policy import choose_region


class GlobalPlayGateway:
    def __init__(self, identity_directory,
                 region_catalog: Callable[[], dict],
                 regional_admitters: dict[str, Callable[[dict, str], tuple[int, dict]]],
                 *, clock=time.time, max_sample_age_seconds: int = 90, match_sessions=None):
        self.identity_directory = identity_directory
        self.region_catalog = region_catalog
        self.regional_admitters = dict(regional_admitters)
        self.clock = clock
        self.match_sessions = match_sessions
        self.max_sample_age_seconds = max(5, min(int(max_sample_age_seconds), 300))

    def play(self, federation_ticket: str, rtt_samples: dict,
             *, sample_timestamp: int | float | None = None,
             request_id: str | None = None) -> tuple[int, dict]:
        if not isinstance(federation_ticket, str) or not federation_ticket:
            return 401, {"error": "missing_federation_ticket"}
        status, identity = self.identity_directory.resolve_ticket(federation_ticket)
        if status != 200:
            return 401, {"error": "invalid_federation_ticket"}
        if not isinstance(rtt_samples, dict) or not rtt_samples:
            return 503, {"error": "no_valid_region_measurements", "retryable": True}
        try:
            measured_at = float(sample_timestamp)
        except (TypeError, ValueError):
            return 400, {"error": "invalid_measurement_timestamp"}
        now = float(self.clock())
        if measured_at > now + 5 or now - measured_at > self.max_sample_age_seconds:
            return 400, {"error": "stale_region_measurements", "retryable": True}
        # Only known catalog region IDs can be scored; no player-controlled endpoint data.
        try:
            catalog = self.region_catalog()
            regions = catalog.get("regions", []) if isinstance(catalog, dict) else []
        except Exception:
            return 503, {"error": "region_catalog_unavailable", "retryable": True}
        eligible_ids = {str(item.get("id", "")) for item in regions if isinstance(item, dict)}
        safe_samples = {str(key): value for key, value in rtt_samples.items() if str(key) in eligible_ids}
        choice = choose_region(regions, safe_samples)
        selected = choice.get("selected_region")
        if not selected:
            return 503, {"error": "no_eligible_region", "retryable": True,
                         "player_server_choice_required": False}
        admitter = self.regional_admitters.get(selected)
        if admitter is None:
            return 503, {"error": "regional_admission_not_configured", "region": selected,
                         "retryable": True, "player_server_choice_required": False}
        rid = request_id or secrets.token_urlsafe(18)
        if not re.fullmatch(r"[A-Za-z0-9_-]{12,80}", rid):
            return 400, {"error": "invalid_request_id"}
        try:
            admission_status, allocation = admitter(identity, rid)
        except Exception:
            return 503, {"error": "regional_admission_unavailable", "region": selected,
                         "retryable": True}
        if admission_status not in (200, 201):
            return admission_status, {"error": "match_admission_failed", "region": selected,
                                      "regional_error": allocation.get("error", "unknown") if isinstance(allocation, dict) else "unknown",
                                      "retryable": admission_status in (429, 502, 503, 504)}
        if not isinstance(allocation, dict):
            return 502, {"error": "invalid_regional_admission_response"}
        # Do not leak the federation ticket, identity internals, or ranked server list.
        response = {key: value for key, value in allocation.items()
                    if key not in {"federation_ticket", "access_token", "ranked_candidates", "internal_host"}}
        response.update({"entry_mode": "automatic", "selected_region": selected,
                         "global_subject": identity["global_subject"],
                         "player_server_choice_required": False,
                         "request_id": rid})
        if self.match_sessions is not None:
            session_status, session = self.match_sessions.create(identity["global_subject"], response)
            if session_status != 201:
                # Admission already happened; expose a truthful degraded result so
                # the client can still join, but never claim reconnect is available.
                response["reconnect_available"] = False
                response["session_registration_error"] = "match_session_registration_unavailable"
            else:
                response.update({"session_id": session["session_id"],
                                 "reconnect_token": session["reconnect_token"],
                                 "reconnect_expires_in_seconds": session["expires_in_seconds"],
                                 "reconnect_available": True})
        return admission_status, response
