"""Server-authoritative vehicle damage state for FELLAGUE WORLD.

This module records deterministic component damage only. It does not simulate
rigid-body physics, apply player damage, or replicate state to game clients.
Those integrations must consume the revisioned snapshots/events on the server.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import math
import threading
from typing import Any


class VehicleDamageError(ValueError):
    pass


COMPONENTS = {
    "body": (1000.0, 1.0),
    "engine": (400.0, 1.35),
    "fuel_tank": (250.0, 1.5),
    "wheel": (180.0, 1.8),
}
WHEELS = frozenset({"front_left", "front_right", "rear_left", "rear_right"})


@dataclass
class VehicleState:
    vehicle_id: str
    body_health: float = 1000.0
    engine_health: float = 400.0
    fuel_tank_health: float = 250.0
    wheel_health: dict[str, float] = field(default_factory=lambda: {wheel: 180.0 for wheel in sorted(WHEELS)})
    revision: int = 0
    destroyed: bool = False


class VehicleDamageService:
    """Thread-safe vehicle component health with authority gates and replay safety."""

    SNAPSHOT_VERSION = 1
    MAX_DAMAGE = 1000.0
    MAX_VEHICLES = 20_000
    MAX_EVENTS = 1_000_000

    def __init__(self) -> None:
        self._vehicles: dict[str, VehicleState] = {}
        self._events: dict[str, dict[str, Any]] = {}
        self._lock = threading.RLock()

    def register_vehicle(self, vehicle_id: str) -> dict[str, Any]:
        self._validate_id(vehicle_id, "invalid_vehicle_id", 96)
        with self._lock:
            if len(self._vehicles) >= self.MAX_VEHICLES:
                raise VehicleDamageError("vehicle_capacity_reached")
            if vehicle_id in self._vehicles:
                raise VehicleDamageError("vehicle_already_registered")
            state = VehicleState(vehicle_id)
            self._vehicles[vehicle_id] = state
            return self._view(state)

    def apply_damage(
        self, *, event_id: str, vehicle_id: str, component: str,
        damage: float, wheel: str | None = None,
        server_confirmed: bool = False, server_physics_confirmed: bool = False,
        expected_revision: int | None = None,
    ) -> dict[str, Any]:
        if not server_confirmed or not server_physics_confirmed:
            raise VehicleDamageError("vehicle_damage_not_server_confirmed")
        self._validate_id(event_id, "invalid_event_id", 128)
        self._validate_id(vehicle_id, "invalid_vehicle_id", 96)
        if component not in COMPONENTS:
            raise VehicleDamageError("unsupported_component")
        if component == "wheel":
            if wheel not in WHEELS:
                raise VehicleDamageError("invalid_wheel")
        elif wheel is not None:
            raise VehicleDamageError("wheel_only_valid_for_wheel_component")
        if not isinstance(damage, (int, float)) or isinstance(damage, bool) or not math.isfinite(damage) or not 0 < damage <= self.MAX_DAMAGE:
            raise VehicleDamageError("invalid_damage")
        if expected_revision is not None and (not isinstance(expected_revision, int) or isinstance(expected_revision, bool) or expected_revision < 0):
            raise VehicleDamageError("invalid_expected_revision")

        with self._lock:
            previous = self._events.get(event_id)
            if previous is not None:
                if previous["vehicle_id"] != vehicle_id:
                    raise VehicleDamageError("event_id_reused_for_different_vehicle")
                return {**previous, "duplicate": True}
            state = self._vehicles.get(vehicle_id)
            if state is None:
                raise VehicleDamageError("unknown_vehicle")
            if expected_revision is not None and expected_revision != state.revision:
                raise VehicleDamageError("stale_vehicle_revision")

            key = "wheel_health" if component == "wheel" else f"{component}_health"
            before = state.wheel_health[wheel] if component == "wheel" else getattr(state, key)
            capacity, scale = COMPONENTS[component]
            applied = 0.0 if state.destroyed else min(before, float(damage) * scale)
            after = max(0.0, before - applied)
            if component == "wheel":
                state.wheel_health[wheel] = after
            else:
                setattr(state, key, after)
            if applied > 0:
                state.revision += 1
            # A vehicle is wrecked when its body or engine is depleted.
            state.destroyed = state.body_health <= 0.0 or state.engine_health <= 0.0
            result = {
                "event_id": event_id, "vehicle_id": vehicle_id,
                "component": component, "wheel": wheel,
                "damage_applied": round(applied, 5),
                "component_health_before": round(before, 5),
                "component_health_after": round(after, 5),
                "component_capacity": capacity, "revision": state.revision,
                "destroyed": state.destroyed, "duplicate": False,
            }
            self._events[event_id] = result
            return dict(result)

    def get_vehicle(self, vehicle_id: str) -> dict[str, Any]:
        self._validate_id(vehicle_id, "invalid_vehicle_id", 96)
        with self._lock:
            state = self._vehicles.get(vehicle_id)
            if state is None:
                raise VehicleDamageError("unknown_vehicle")
            return self._view(state)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {"version": self.SNAPSHOT_VERSION,
                    "vehicles": [asdict(v) for v in sorted(self._vehicles.values(), key=lambda x: x.vehicle_id)],
                    "processed_events": [dict(v) for _, v in sorted(self._events.items())]}

    @classmethod
    def from_snapshot(cls, payload: dict[str, Any]) -> "VehicleDamageService":
        if not isinstance(payload, dict) or payload.get("version") != cls.SNAPSHOT_VERSION:
            raise VehicleDamageError("unsupported_snapshot")
        vehicles, events = payload.get("vehicles"), payload.get("processed_events")
        if not isinstance(vehicles, list) or not isinstance(events, list) or len(vehicles) > cls.MAX_VEHICLES or len(events) > cls.MAX_EVENTS:
            raise VehicleDamageError("invalid_snapshot_shape")
        restored = cls()
        for row in vehicles:
            if not isinstance(row, dict):
                raise VehicleDamageError("invalid_snapshot_vehicle")
            vid = row.get("vehicle_id")
            cls._validate_snapshot_id(vid, "invalid_snapshot_vehicle")
            if vid in restored._vehicles:
                raise VehicleDamageError("duplicate_snapshot_vehicle")
            values = {"body_health": row.get("body_health"), "engine_health": row.get("engine_health"), "fuel_tank_health": row.get("fuel_tank_health")}
            limits = {"body_health": 1000.0, "engine_health": 400.0, "fuel_tank_health": 250.0}
            for name, value in values.items():
                if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or not 0 <= value <= limits[name]:
                    raise VehicleDamageError("invalid_snapshot_vehicle")
            wheels = row.get("wheel_health")
            if not isinstance(wheels, dict) or set(wheels) != WHEELS:
                raise VehicleDamageError("invalid_snapshot_wheels")
            for value in wheels.values():
                if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or not 0 <= value <= 180:
                    raise VehicleDamageError("invalid_snapshot_wheels")
            revision, destroyed = row.get("revision"), row.get("destroyed")
            if not isinstance(revision, int) or isinstance(revision, bool) or revision < 0 or not isinstance(destroyed, bool) or destroyed != (values["body_health"] <= 0 or values["engine_health"] <= 0):
                raise VehicleDamageError("invalid_snapshot_vehicle")
            restored._vehicles[vid] = VehicleState(vid, float(values["body_health"]), float(values["engine_health"]), float(values["fuel_tank_health"]), {k: float(v) for k, v in wheels.items()}, revision, destroyed)
        for event in events:
            if not isinstance(event, dict) or not isinstance(event.get("event_id"), str) or event.get("vehicle_id") not in restored._vehicles:
                raise VehicleDamageError("invalid_snapshot_event")
            if event["event_id"] in restored._events:
                raise VehicleDamageError("duplicate_snapshot_event")
            restored._events[event["event_id"]] = dict(event)
        return restored

    @staticmethod
    def _validate_id(value: Any, error: str, limit: int) -> None:
        if not isinstance(value, str) or not value or len(value) > limit:
            raise VehicleDamageError(error)

    @staticmethod
    def _validate_snapshot_id(value: Any, error: str) -> None:
        if not isinstance(value, str) or not value or len(value) > 96:
            raise VehicleDamageError(error)

    @staticmethod
    def _view(state: VehicleState) -> dict[str, Any]:
        return {"vehicle_id": state.vehicle_id, "body_health": state.body_health,
                "engine_health": state.engine_health, "fuel_tank_health": state.fuel_tank_health,
                "wheel_health": dict(state.wheel_health), "revision": state.revision,
                "destroyed": state.destroyed}
