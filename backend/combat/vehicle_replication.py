"""Server-authoritative vehicle occupancy and state replication.

This transport-neutral layer validates driver ownership and seat occupancy,
then publishes versioned snapshots for clients to interpolate locally. It does
not claim to provide a socket transport or Godot physics integration.
"""
from __future__ import annotations

import threading
from typing import Any

from .vehicle_runtime import VehicleRuntimeController, VehicleRuntimeError


class VehicleReplicationError(ValueError):
    pass


class VehicleReplicationService:
    SNAPSHOT_VERSION = 1
    MAX_VEHICLES = 20_000
    MAX_SEATS = 4

    def __init__(self) -> None:
        self._vehicles: dict[str, dict[str, Any]] = {}
        self._player_vehicle: dict[str, str] = {}
        self._server_tick = 0
        self._lock = threading.RLock()

    @staticmethod
    def _id(value: Any, code: str) -> None:
        if not isinstance(value, str) or not value or len(value) > 96:
            raise VehicleReplicationError(code)

    def register(self, vehicle_id: str, runtime: VehicleRuntimeController) -> dict[str, Any]:
        self._id(vehicle_id, "invalid_vehicle_id")
        if not isinstance(runtime, VehicleRuntimeController) or runtime.vehicle_id != vehicle_id:
            raise VehicleReplicationError("runtime_vehicle_mismatch")
        with self._lock:
            if vehicle_id in self._vehicles:
                raise VehicleReplicationError("vehicle_already_registered")
            if len(self._vehicles) >= self.MAX_VEHICLES:
                raise VehicleReplicationError("vehicle_capacity_reached")
            self._vehicles[vehicle_id] = {"runtime": runtime, "seats": [None] * self.MAX_SEATS,
                                          "snapshot_id": 0, "last_state": runtime.snapshot()}
            return self.snapshot(vehicle_id)

    def enter(self, *, player_id: str, vehicle_id: str, seat: int) -> dict[str, Any]:
        self._id(player_id, "invalid_player_id")
        self._id(vehicle_id, "invalid_vehicle_id")
        if not isinstance(seat, int) or isinstance(seat, bool) or not 0 <= seat < self.MAX_SEATS:
            raise VehicleReplicationError("invalid_vehicle_seat")
        with self._lock:
            vehicle = self._vehicles.get(vehicle_id)
            if vehicle is None:
                raise VehicleReplicationError("unknown_vehicle")
            if player_id in self._player_vehicle:
                raise VehicleReplicationError("player_already_in_vehicle")
            if vehicle["seats"][seat] is not None:
                raise VehicleReplicationError("vehicle_seat_occupied")
            vehicle["seats"][seat] = player_id
            self._player_vehicle[player_id] = vehicle_id
            self._server_tick += 1
            return self.snapshot(vehicle_id)

    def leave(self, *, player_id: str) -> dict[str, Any]:
        self._id(player_id, "invalid_player_id")
        with self._lock:
            vehicle_id = self._player_vehicle.get(player_id)
            if vehicle_id is None:
                raise VehicleReplicationError("player_not_in_vehicle")
            vehicle = self._vehicles[vehicle_id]
            seat = vehicle["seats"].index(player_id)
            vehicle["seats"][seat] = None
            del self._player_vehicle[player_id]
            self._server_tick += 1
            return self.snapshot(vehicle_id)

    def submit_driver_input(self, *, player_id: str, vehicle_id: str, sequence: int,
                            throttle: float, brake: float, steering: float, delta: float) -> dict[str, Any]:
        self._id(player_id, "invalid_player_id")
        self._id(vehicle_id, "invalid_vehicle_id")
        with self._lock:
            vehicle = self._vehicles.get(vehicle_id)
            if vehicle is None:
                raise VehicleReplicationError("unknown_vehicle")
            if vehicle["seats"][0] != player_id:
                raise VehicleReplicationError("driver_authority_required")
            try:
                state = vehicle["runtime"].step(sequence=sequence, throttle=throttle,
                    brake=brake, steering=steering, delta=delta)
            except VehicleRuntimeError as exc:
                raise VehicleReplicationError(str(exc)) from exc
            self._server_tick += 1
            vehicle["last_state"] = state
            vehicle["snapshot_id"] += 1
            return self.snapshot(vehicle_id)

    def snapshot(self, vehicle_id: str) -> dict[str, Any]:
        with self._lock:
            vehicle = self._vehicles.get(vehicle_id)
            if vehicle is None:
                raise VehicleReplicationError("unknown_vehicle")
            return {"version": self.SNAPSHOT_VERSION, "vehicle_id": vehicle_id,
                    "server_tick": self._server_tick, "snapshot_id": vehicle["snapshot_id"],
                    "occupants": list(vehicle["seats"]),
                    "state": dict(vehicle["last_state"])}

    def snapshot_all(self) -> dict[str, Any]:
        with self._lock:
            return {"version": self.SNAPSHOT_VERSION, "server_tick": self._server_tick,
                    "vehicles": [self.snapshot(vid) for vid in sorted(self._vehicles)]}
