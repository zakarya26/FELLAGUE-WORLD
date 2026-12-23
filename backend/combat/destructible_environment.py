"""Server-authoritative, deterministic damage state for destructible props.

This module deliberately does not handle player health or weapon/ammo state.
Only validated server-confirmed impacts may mutate registered environment objects.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math
import threading
from typing import Any


@dataclass(frozen=True)
class MaterialProfile:
    max_durability: float
    damage_scale: float
    penetration_resistance: float
    destructible: bool = True


MATERIALS: dict[str, MaterialProfile] = {
    "glass": MaterialProfile(35.0, 1.8, 0.15),
    "wood": MaterialProfile(180.0, 1.0, 0.45),
    "ice": MaterialProfile(120.0, 1.15, 0.35),
    "metal": MaterialProfile(500.0, 0.55, 1.8),
    "concrete": MaterialProfile(900.0, 0.3, 3.5),
    "reinforced_concrete": MaterialProfile(1_000_000.0, 0.0, 10.0, False),
}


@dataclass
class EnvironmentObject:
    object_id: str
    material: str
    durability: float
    revision: int = 0
    destroyed: bool = False


class ImpactError(ValueError):
    pass


class DestructibleEnvironment:
    """Thread-safe environment state with idempotent impact processing."""

    SNAPSHOT_VERSION = 1

    def __init__(self) -> None:
        self._objects: dict[str, EnvironmentObject] = {}
        self._processed_events: dict[str, dict[str, Any]] = {}
        self._lock = threading.RLock()

    def register_object(self, object_id: str, material: str) -> dict[str, Any]:
        if not isinstance(object_id, str) or not object_id or len(object_id) > 96:
            raise ImpactError("invalid_object_id")
        profile = MATERIALS.get(material)
        if profile is None:
            raise ImpactError("unsupported_material")
        with self._lock:
            if object_id in self._objects:
                raise ImpactError("object_already_registered")
            obj = EnvironmentObject(object_id, material, profile.max_durability)
            self._objects[object_id] = obj
            return self._object_view(obj)

    def apply_impact(
        self,
        *,
        event_id: str,
        object_id: str,
        weapon_damage: float,
        penetration_power: float = 0.0,
        server_confirmed: bool = False,
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        """Apply one confirmed impact; duplicate event IDs return original result."""
        if not server_confirmed:
            raise ImpactError("impact_not_server_confirmed")
        if not isinstance(event_id, str) or not event_id or len(event_id) > 128:
            raise ImpactError("invalid_event_id")
        if not math.isfinite(weapon_damage) or weapon_damage <= 0 or weapon_damage > 500:
            raise ImpactError("invalid_weapon_damage")
        if not math.isfinite(penetration_power) or penetration_power < 0 or penetration_power > 100:
            raise ImpactError("invalid_penetration_power")

        with self._lock:
            prior = self._processed_events.get(event_id)
            if prior is not None:
                return {**prior, "duplicate": True}
            obj = self._objects.get(object_id)
            if obj is None:
                raise ImpactError("unknown_environment_object")
            if expected_revision is not None and expected_revision != obj.revision:
                raise ImpactError("stale_object_revision")

            profile = MATERIALS[obj.material]
            before = obj.durability
            resistance_factor = 1.0 / (1.0 + profile.penetration_resistance / max(penetration_power, 0.25))
            applied = 0.0 if not profile.destructible or obj.destroyed else min(
                before, weapon_damage * profile.damage_scale * resistance_factor
            )
            obj.durability = max(0.0, before - applied)
            if applied > 0:
                obj.revision += 1
            obj.destroyed = profile.destructible and obj.durability <= 0.0
            result = {
                "event_id": event_id,
                "object_id": object_id,
                "material": obj.material,
                "damage_applied": round(applied, 5),
                "durability_before": round(before, 5),
                "durability_after": round(obj.durability, 5),
                "revision": obj.revision,
                "destroyed": obj.destroyed,
                "duplicate": False,
            }
            self._processed_events[event_id] = result
            return dict(result)

    def get_object(self, object_id: str) -> dict[str, Any]:
        with self._lock:
            obj = self._objects.get(object_id)
            if obj is None:
                raise ImpactError("unknown_environment_object")
            return self._object_view(obj)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "version": self.SNAPSHOT_VERSION,
                "objects": [asdict(obj) for obj in sorted(self._objects.values(), key=lambda x: x.object_id)],
                "processed_events": [dict(v) for _, v in sorted(self._processed_events.items())],
            }

    @classmethod
    def from_snapshot(cls, payload: dict[str, Any]) -> "DestructibleEnvironment":
        if not isinstance(payload, dict) or payload.get("version") != cls.SNAPSHOT_VERSION:
            raise ImpactError("unsupported_snapshot")
        objects = payload.get("objects")
        events = payload.get("processed_events")
        if not isinstance(objects, list) or not isinstance(events, list) or len(objects) > 100_000 or len(events) > 1_000_000:
            raise ImpactError("invalid_snapshot_shape")
        restored = cls()
        for raw in objects:
            if not isinstance(raw, dict):
                raise ImpactError("invalid_snapshot_object")
            object_id, material = raw.get("object_id"), raw.get("material")
            profile = MATERIALS.get(material)
            durability, revision = raw.get("durability"), raw.get("revision")
            if (not isinstance(object_id, str) or not object_id or profile is None
                    or not isinstance(durability, (int, float)) or not math.isfinite(durability)
                    or durability < 0 or durability > profile.max_durability
                    or not isinstance(revision, int) or revision < 0):
                raise ImpactError("invalid_snapshot_object")
            if object_id in restored._objects:
                raise ImpactError("duplicate_snapshot_object")
            destroyed = raw.get("destroyed")
            if not isinstance(destroyed, bool) or destroyed != (profile.destructible and durability <= 0):
                raise ImpactError("inconsistent_destroyed_state")
            restored._objects[object_id] = EnvironmentObject(object_id, material, float(durability), revision, destroyed)
        for event in events:
            if not isinstance(event, dict) or not isinstance(event.get("event_id"), str) or event.get("object_id") not in restored._objects:
                raise ImpactError("invalid_snapshot_event")
            if event["event_id"] in restored._processed_events:
                raise ImpactError("duplicate_snapshot_event")
            restored._processed_events[event["event_id"]] = dict(event)
        return restored

    @staticmethod
    def _object_view(obj: EnvironmentObject) -> dict[str, Any]:
        return {"object_id": obj.object_id, "material": obj.material, "durability": obj.durability,
                "revision": obj.revision, "destroyed": obj.destroyed}
