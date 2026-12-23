"""Deterministic operational consequences derived from authoritative vehicle health.

This is a gameplay policy layer, not a physics engine. The authoritative server
feeds it the latest VehicleDamageService state and applies the returned limits
to its vehicle controller before publishing the revisioned profile.
"""
from __future__ import annotations

import math
from typing import Any


class VehicleOperationError(ValueError):
    pass


class VehicleOperationModel:
    """Convert component health into bounded handling and hazard parameters."""

    HEALTH_LIMITS = {
        "body_health": 1000.0,
        "engine_health": 400.0,
        "fuel_tank_health": 250.0,
    }
    WHEELS = ("front_left", "front_right", "rear_left", "rear_right")

    @classmethod
    def derive(cls, state: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(state, dict):
            raise VehicleOperationError("invalid_vehicle_state")
        normalized: dict[str, float] = {}
        for key, maximum in cls.HEALTH_LIMITS.items():
            value = state.get(key)
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or not 0 <= value <= maximum:
                raise VehicleOperationError("invalid_vehicle_health")
            normalized[key] = float(value)
        wheels = state.get("wheel_health")
        if not isinstance(wheels, dict) or set(wheels) != set(cls.WHEELS):
            raise VehicleOperationError("invalid_wheel_health")
        wheel_ratio: dict[str, float] = {}
        for wheel in cls.WHEELS:
            value = wheels[wheel]
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or not 0 <= value <= 180:
                raise VehicleOperationError("invalid_wheel_health")
            wheel_ratio[wheel] = float(value) / 180.0

        engine = normalized["engine_health"] / 400.0
        body = normalized["body_health"] / 1000.0
        fuel = normalized["fuel_tank_health"] / 250.0
        # A damaged engine progressively limits acceleration and top speed.
        engine_factor = 0.25 + 0.75 * engine
        # Individual wheel condition contributes to grip; front axle damage
        # also degrades steering response.
        average_grip = sum(wheel_ratio.values()) / 4.0
        front_grip = (wheel_ratio["front_left"] + wheel_ratio["front_right"]) / 2.0
        rear_grip = (wheel_ratio["rear_left"] + wheel_ratio["rear_right"]) / 2.0
        destroyed = bool(state.get("destroyed", False))
        if destroyed != (normalized["body_health"] <= 0 or normalized["engine_health"] <= 0):
            raise VehicleOperationError("inconsistent_destroyed_state")
        return {
            "vehicle_id": state.get("vehicle_id", ""),
            "source_revision": state.get("revision", 0),
            "engine_power_factor": 0.0 if destroyed else round(engine_factor, 4),
            "maximum_speed_factor": 0.0 if destroyed else round(engine_factor * (0.85 + 0.15 * body), 4),
            "traction_factor": 0.0 if destroyed else round(0.35 + 0.65 * average_grip, 4),
            "steering_factor": 0.0 if destroyed else round(0.4 + 0.6 * front_grip, 4),
            "front_axle_grip": round(front_grip, 4),
            "rear_axle_grip": round(rear_grip, 4),
            "fuel_leak_severity": round(1.0 - fuel, 4),
            "fire_risk": "critical" if fuel <= 0.15 else "high" if fuel <= 0.4 else "low",
            "body_integrity": round(body, 4),
            "immobilized": destroyed,
            "destroyed": destroyed,
        }
