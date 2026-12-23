#!/usr/bin/env python3
"""Fail-closed preflight checks for same-region live-match recovery.

The caller supplies authenticated control-plane observations. This module does
not claim to migrate a running Godot process or reconnect clients by itself.
"""
from __future__ import annotations


class LiveMatchRecoveryPreflight:
    def __init__(self, *, max_checkpoint_age_seconds: int = 45,
                 max_players_per_server: int = 500, clock=None):
        import time
        self.max_age = max(1, min(int(max_checkpoint_age_seconds), 3600))
        self.max_players = max(1, int(max_players_per_server))
        self.clock = clock or time.time

    @staticmethod
    def _identity(value):
        return isinstance(value, str) and 1 <= len(value) <= 128

    def validate(self, *, match_id: str, region: str, source_server_id: str,
                 target: dict, checkpoint: dict, expected_players: int) -> tuple[bool, str]:
        if not all(self._identity(v) for v in (match_id, region, source_server_id)):
            return False, "invalid_recovery_identity"
        if not isinstance(target, dict) or not self._identity(target.get("server_id")):
            return False, "invalid_replacement_server"
        if target.get("server_id") == source_server_id:
            return False, "replacement_must_differ_from_source"
        if target.get("region") != region:
            return False, "cross_region_recovery_forbidden"
        if target.get("status") != "healthy":
            return False, "replacement_not_healthy"
        if not isinstance(expected_players, int) or isinstance(expected_players, bool) or not 1 <= expected_players <= self.max_players:
            return False, "invalid_expected_player_count"
        capacity = target.get("available_player_capacity")
        if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < expected_players:
            return False, "replacement_capacity_insufficient"
        if not isinstance(checkpoint, dict):
            return False, "checkpoint_unavailable"
        if checkpoint.get("match_id") != match_id or checkpoint.get("server_id") != source_server_id:
            return False, "checkpoint_identity_mismatch"
        created_at = checkpoint.get("created_at")
        if not isinstance(created_at, (int, float)) or isinstance(created_at, bool):
            return False, "checkpoint_timestamp_invalid"
        age = self.clock() - float(created_at)
        if age < 0:
            return False, "checkpoint_timestamp_in_future"
        if age > self.max_age:
            return False, "checkpoint_too_old"
        if checkpoint.get("complete") is not True or not self._identity(checkpoint.get("checkpoint_id")):
            return False, "checkpoint_incomplete"
        return True, "ready"
