"""Server-authoritative vehicle wreck, occupant evacuation and blast resolution.

This transport-neutral contract consumes positions/visibility already confirmed by
server physics. It does not perform Godot raycasts, scene transitions or rigid-body
simulation; adapters must provide those authoritative facts.
"""
from __future__ import annotations

import math
import threading
from typing import Any, Iterable


class VehicleDestructionError(ValueError):
    pass


class VehicleDestructionService:
    SNAPSHOT_VERSION = 1
    MAX_EVENTS = 1_000_000
    MAX_RADIUS = 100.0
    MAX_DAMAGE = 500.0

    def __init__(self) -> None:
        self._destroyed: dict[str, dict[str, Any]] = {}
        self._events: dict[str, dict[str, Any]] = {}
        self._lock = threading.RLock()

    @staticmethod
    def _id(value: Any, code: str) -> None:
        if not isinstance(value, str) or not value or len(value) > 128:
            raise VehicleDestructionError(code)

    @staticmethod
    def _vector(value: Any, code: str = "invalid_position") -> tuple[float, float, float]:
        if not isinstance(value, (list, tuple)) or len(value) != 3:
            raise VehicleDestructionError(code)
        if any(not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) for v in value):
            raise VehicleDestructionError(code)
        return float(value[0]), float(value[1]), float(value[2])

    def destroy(self, *, event_id: str, vehicle_id: str, revision: int,
                occupants: Iterable[dict[str, Any]], blast_origin: Any,
                blast_radius: float, maximum_damage: float,
                server_confirmed: bool, server_physics_confirmed: bool) -> dict[str, Any]:
        if not server_confirmed or not server_physics_confirmed:
            raise VehicleDestructionError("destruction_not_server_confirmed")
        self._id(event_id, "invalid_event_id")
        self._id(vehicle_id, "invalid_vehicle_id")
        if not isinstance(revision, int) or isinstance(revision, bool) or revision < 0:
            raise VehicleDestructionError("invalid_vehicle_revision")
        origin = self._vector(blast_origin, "invalid_blast_origin")
        for name, value, upper in (("blast_radius", blast_radius, self.MAX_RADIUS),
                                   ("maximum_damage", maximum_damage, self.MAX_DAMAGE)):
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or not 0 < value <= upper:
                raise VehicleDestructionError(f"invalid_{name}")
        if not isinstance(occupants, (list, tuple)) or len(occupants) > 4:
            raise VehicleDestructionError("invalid_occupants")

        normalized: list[dict[str, Any]] = []
        seen_players: set[str] = set()
        for row in occupants:
            if not isinstance(row, dict):
                raise VehicleDestructionError("invalid_occupant")
            player_id = row.get("player_id")
            self._id(player_id, "invalid_player_id")
            seat = row.get("seat")
            if not isinstance(seat, int) or isinstance(seat, bool) or not 0 <= seat < 4:
                raise VehicleDestructionError("invalid_occupant_seat")
            if player_id in seen_players:
                raise VehicleDestructionError("duplicate_occupant")
            seen_players.add(player_id)
            # Exit position is supplied only after the server confirms a clear,
            # navigable point. Missing/blocked exits remain pending, never guessed.
            exit_position = row.get("safe_exit_position")
            if exit_position is not None:
                exit_position = self._vector(exit_position, "invalid_safe_exit_position")
            normalized.append({"player_id": player_id, "seat": seat,
                               "safe_exit_position": list(exit_position) if exit_position else None,
                               "evacuation_status": "evacuated" if exit_position else "pending_safe_exit"})

        with self._lock:
            if event_id in self._events:
                old = self._events[event_id]
                if old["vehicle_id"] != vehicle_id:
                    raise VehicleDestructionError("event_id_reused_for_different_vehicle")
                return {**old, "duplicate": True}
            if vehicle_id in self._destroyed:
                raise VehicleDestructionError("vehicle_already_destroyed")
            if len(self._events) >= self.MAX_EVENTS:
                raise VehicleDestructionError("event_capacity_reached")
            result = {"event_id": event_id, "vehicle_id": vehicle_id,
                      "vehicle_revision": revision, "destroyed": True,
                      "occupants": normalized, "blast": {"origin": list(origin),
                      "radius": float(blast_radius), "maximum_damage": float(maximum_damage)},
                      "duplicate": False}
            self._destroyed[vehicle_id] = result
            self._events[event_id] = result
            return {**result, "occupants": [dict(x) for x in normalized]}

    def resolve_blast_targets(self, *, event_id: str, targets: Iterable[dict[str, Any]],
                              server_physics_confirmed: bool) -> list[dict[str, Any]]:
        if not server_physics_confirmed:
            raise VehicleDestructionError("blast_targets_not_server_confirmed")
        if not isinstance(event_id, str) or event_id not in self._events:
            raise VehicleDestructionError("unknown_destruction_event")
        if not isinstance(targets, (list, tuple)) or len(targets) > 512:
            raise VehicleDestructionError("invalid_blast_targets")
        event = self._events[event_id]
        origin = tuple(event["blast"]["origin"])
        radius = event["blast"]["radius"]
        maximum = event["blast"]["maximum_damage"]
        results = []
        seen: set[str] = set()
        for row in targets:
            if not isinstance(row, dict):
                raise VehicleDestructionError("invalid_blast_target")
            player_id = row.get("player_id")
            self._id(player_id, "invalid_player_id")
            if player_id in seen:
                raise VehicleDestructionError("duplicate_blast_target")
            seen.add(player_id)
            position = self._vector(row.get("position"), "invalid_target_position")
            visible = row.get("line_of_sight_clear")
            if not isinstance(visible, bool):
                raise VehicleDestructionError("line_of_sight_not_server_confirmed")
            distance = math.sqrt(sum((position[i] - origin[i]) ** 2 for i in range(3)))
            damage = 0.0 if not visible or distance >= radius else maximum * (1.0 - distance / radius)
            results.append({"player_id": player_id, "distance": round(distance, 4),
                            "damage": round(damage, 4), "blocked": not visible or distance >= radius})
        return results

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {"version": self.SNAPSHOT_VERSION,
                    "destroyed_vehicles": [dict(self._destroyed[k]) for k in sorted(self._destroyed)],
                    "events": [dict(self._events[k]) for k in sorted(self._events)]}
