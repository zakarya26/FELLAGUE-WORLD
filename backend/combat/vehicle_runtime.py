"""Authoritative, deterministic vehicle runtime consuming v2.77 operation profiles.

This is a server-side movement contract, not a substitute for Godot rigid-body
physics. The server owns accepted input sequence, speed and movement limits.
"""
from __future__ import annotations

import math
import threading
from typing import Any


class VehicleRuntimeError(ValueError):
    pass


class VehicleRuntimeController:
    MAX_SPEED = 120.0
    MAX_ACCELERATION = 28.0
    MAX_BRAKE = 45.0
    MAX_STEERING = 1.0

    def __init__(self, vehicle_id: str) -> None:
        if not isinstance(vehicle_id, str) or not vehicle_id or len(vehicle_id) > 96:
            raise VehicleRuntimeError("invalid_vehicle_id")
        self.vehicle_id = vehicle_id
        self._profile: dict[str, Any] | None = None
        self._last_sequence = -1
        self._speed = 0.0
        self._steering = 0.0
        self._lock = threading.RLock()

    def apply_profile(self, profile: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(profile, dict) or profile.get("vehicle_id") != self.vehicle_id:
            raise VehicleRuntimeError("vehicle_profile_mismatch")
        revision = profile.get("source_revision")
        if not isinstance(revision, int) or isinstance(revision, bool) or revision < 0:
            raise VehicleRuntimeError("invalid_profile_revision")
        for key in ("engine_power_factor", "maximum_speed_factor", "traction_factor", "steering_factor"):
            value = profile.get(key)
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or not 0 <= value <= 1:
                raise VehicleRuntimeError("invalid_vehicle_profile")
        if not isinstance(profile.get("immobilized"), bool):
            raise VehicleRuntimeError("invalid_vehicle_profile")
        with self._lock:
            current = self._profile.get("source_revision", -1) if self._profile else -1
            if revision < current:
                raise VehicleRuntimeError("stale_vehicle_profile")
            self._profile = dict(profile)
            if profile["immobilized"]:
                self._speed = 0.0
                self._steering = 0.0
            return self.snapshot()

    def step(self, *, sequence: int, throttle: float, brake: float, steering: float, delta: float) -> dict[str, Any]:
        if not isinstance(sequence, int) or isinstance(sequence, bool) or sequence < 0:
            raise VehicleRuntimeError("invalid_input_sequence")
        for name, value in (("throttle", throttle), ("brake", brake), ("steering", steering), ("delta", delta)):
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
                raise VehicleRuntimeError("invalid_vehicle_input")
        if not 0 <= throttle <= 1 or not 0 <= brake <= 1 or not -1 <= steering <= 1 or not 0 < delta <= 0.1:
            raise VehicleRuntimeError("vehicle_input_out_of_range")
        with self._lock:
            if sequence <= self._last_sequence:
                raise VehicleRuntimeError("replayed_vehicle_input")
            self._last_sequence = sequence
            if self._profile is None:
                raise VehicleRuntimeError("vehicle_profile_unavailable")
            p = self._profile
            if p["immobilized"]:
                self._speed = self._steering = 0.0
            else:
                accel = self.MAX_ACCELERATION * p["engine_power_factor"] * throttle * p["traction_factor"]
                decel = self.MAX_BRAKE * brake
                self._speed = max(0.0, self._speed + (accel - decel) * delta)
                cap = self.MAX_SPEED * p["maximum_speed_factor"]
                self._speed = min(self._speed, cap)
                self._steering = steering * p["steering_factor"] * p["traction_factor"]
            return self.snapshot()

    def snapshot(self) -> dict[str, Any]:
        return {"vehicle_id": self.vehicle_id,
                "profile_revision": self._profile.get("source_revision", -1) if self._profile else -1,
                "input_sequence": self._last_sequence,
                "speed": round(self._speed, 5), "steering": round(self._steering, 5),
                "immobilized": bool(self._profile and self._profile["immobilized"])}
