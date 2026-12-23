"""Server-authoritative radial damage to destructible environment objects.

Distances and cover factors must come from the trusted server physics query;
client-provided blast results are never accepted as authoritative input.
"""
from __future__ import annotations

import math
import threading
from typing import Any, Iterable

from backend.combat.destructible_environment import DestructibleEnvironment, ImpactError


class ExplosionError(ValueError):
    pass


class EnvironmentExplosionService:
    """Resolve a confirmed blast against a bounded set of server-query targets."""

    MAX_TARGETS = 10_000
    MAX_RADIUS = 250.0
    MAX_BASE_DAMAGE = 500.0
    MAX_COVER_FACTOR = 1.0

    def __init__(self, environment: DestructibleEnvironment) -> None:
        self._environment = environment
        self._results: dict[str, dict[str, Any]] = {}
        self._lock = threading.RLock()

    def apply_explosion(
        self,
        *,
        explosion_id: str,
        base_damage: float,
        radius: float,
        targets: Iterable[dict[str, Any]],
        server_confirmed: bool = False,
        server_physics_confirmed: bool = False,
    ) -> dict[str, Any]:
        if not server_confirmed or not server_physics_confirmed:
            raise ExplosionError("explosion_not_server_confirmed")
        if not isinstance(explosion_id, str) or not explosion_id or len(explosion_id) > 128:
            raise ExplosionError("invalid_explosion_id")
        if not isinstance(base_damage, (int, float)) or not math.isfinite(base_damage) or not 0 < base_damage <= self.MAX_BASE_DAMAGE:
            raise ExplosionError("invalid_base_damage")
        if not isinstance(radius, (int, float)) or not math.isfinite(radius) or not 0 < radius <= self.MAX_RADIUS:
            raise ExplosionError("invalid_radius")
        if isinstance(targets, (str, bytes, dict)):
            raise ExplosionError("invalid_targets")
        try:
            rows = list(targets)
        except TypeError as exc:
            raise ExplosionError("invalid_targets") from exc
        if len(rows) > self.MAX_TARGETS:
            raise ExplosionError("too_many_targets")

        # Validate the complete server physics result before mutating any object.
        normalized: list[tuple[str, float, float]] = []
        seen: set[str] = set()
        for row in rows:
            if not isinstance(row, dict):
                raise ExplosionError("invalid_target")
            object_id = row.get("object_id")
            distance = row.get("distance")
            cover = row.get("cover_factor", 1.0)
            if not isinstance(object_id, str) or not object_id or len(object_id) > 96 or object_id in seen:
                raise ExplosionError("invalid_or_duplicate_target")
            if not isinstance(distance, (int, float)) or not math.isfinite(distance) or distance < 0:
                raise ExplosionError("invalid_target_distance")
            if not isinstance(cover, (int, float)) or not math.isfinite(cover) or not 0 <= cover <= self.MAX_COVER_FACTOR:
                raise ExplosionError("invalid_cover_factor")
            # Ensure every target exists before any damage is applied.
            try:
                self._environment.get_object(object_id)
            except ImpactError as exc:
                raise ExplosionError("unknown_environment_object") from exc
            seen.add(object_id)
            normalized.append((object_id, float(distance), float(cover)))

        with self._lock:
            cached = self._results.get(explosion_id)
            if cached is not None:
                return {**cached, "duplicate": True}

            impacts = []
            for object_id, distance, cover in normalized:
                if distance >= radius or cover <= 0:
                    raw_damage = 0.0
                else:
                    # Smooth quadratic falloff; cover is supplied by server LOS/occlusion.
                    falloff = (1.0 - distance / radius) ** 2
                    raw_damage = min(self.MAX_BASE_DAMAGE, float(base_damage) * falloff * cover)
                if raw_damage <= 0:
                    impacts.append({"object_id": object_id, "damage_applied": 0.0, "destroyed": False, "out_of_effect": True})
                    continue
                result = self._environment.apply_impact(
                    event_id=f"explosion:{explosion_id}:{object_id}",
                    object_id=object_id,
                    weapon_damage=max(0.00001, raw_damage),
                    penetration_power=0.0,
                    server_confirmed=True,
                )
                impacts.append({
                    "object_id": object_id,
                    "damage_applied": result["damage_applied"],
                    "durability_after": result["durability_after"],
                    "revision": result["revision"],
                    "destroyed": result["destroyed"],
                    "out_of_effect": False,
                })
            summary = {
                "explosion_id": explosion_id,
                "affected_count": sum(1 for item in impacts if not item["out_of_effect"]),
                "destroyed_count": sum(1 for item in impacts if item["destroyed"]),
                "impacts": impacts,
                "duplicate": False,
            }
            self._results[explosion_id] = summary
            return dict(summary)
