"""Deterministic global region ranking for the FELLAGUE WORLD ingress layer.

This module ranks candidate regions only. It does not migrate account identity,
move active matches, or claim that a remote gateway is reachable.
"""
from __future__ import annotations

from math import isfinite


def rank_regions(regions: list[dict], rtt_samples_ms: dict[str, float], *,
                 max_rtt_ms: float = 500.0) -> list[dict]:
    """Rank live candidates by measured RTT, then capacity and health.

    Regions without a fresh, valid client-side RTT sample are excluded rather
    than guessed. Placeholders, disabled regions, unhealthy regions, and full
    fleets are never selected.
    """
    try:
        max_rtt = float(max_rtt_ms)
    except (TypeError, ValueError):
        return []
    if not isfinite(max_rtt) or max_rtt <= 0:
        return []

    ranked: list[dict] = []
    seen: set[str] = set()
    for region in regions:
        if not isinstance(region, dict):
            continue
        region_id = str(region.get("id", "")).strip()
        if not region_id or region_id in seen:
            continue
        seen.add(region_id)
        if not region.get("enabled", True) or not region.get("configured", False):
            continue
        if not region.get("available_for_new_matches", False):
            continue
        if str(region.get("health", "healthy")) not in ("healthy", "no_data"):
            continue
        try:
            rtt = float(rtt_samples_ms.get(region_id))
            active = max(0, int(region.get("active_matches", 0)))
            maximum = int(region.get("max_instances", 0))
        except (TypeError, ValueError, OverflowError):
            continue
        if not isfinite(rtt) or not 0 <= rtt <= max_rtt or maximum <= 0 or active >= maximum:
            continue
        utilization = active / maximum
        quality = str(region.get("connection_quality", "no_data"))
        quality_penalty = {"good": 0.0, "no_data": 5.0, "degraded": 25.0}.get(quality, 50.0)
        # RTT dominates; utilization and measured regional quality break ties.
        score = rtt + utilization * 20.0 + quality_penalty
        ranked.append({"region": region_id, "rtt_ms": round(rtt, 2),
                       "utilization": round(utilization, 3),
                       "score": round(score, 2)})
    return sorted(ranked, key=lambda item: (item["score"], item["rtt_ms"], item["region"]))


def choose_region(regions: list[dict], rtt_samples_ms: dict[str, float], *,
                  max_rtt_ms: float = 500.0) -> dict:
    ranked = rank_regions(regions, rtt_samples_ms, max_rtt_ms=max_rtt_ms)
    if not ranked:
        return {"selected_region": None, "reason": "no_eligible_measured_region",
                "player_server_choice_required": False, "ranked_candidates": []}
    return {"selected_region": ranked[0]["region"], "reason": "lowest_latency_with_capacity_and_health",
            "player_server_choice_required": False, "ranked_candidates": ranked}
