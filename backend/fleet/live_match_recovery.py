#!/usr/bin/env python3
"""Orchestrate same-region recovery of a live match from a durable checkpoint.

A regional control-plane adapter must authorize the failed source, allocate a
replacement in the same region, and provide the target server's restore adapter.
This module never moves players between regions or fabricates a successful restore.
"""
from __future__ import annotations

from typing import Callable


class LiveMatchRecovery:
    def __init__(self, checkpoint_store, *, authorize_recovery: Callable[[dict], bool] | None = None,
                 allocate_replacement: Callable[[dict], dict] | None = None,
                 restore_on_target: Callable[[dict, dict], bool] | None = None):
        self.checkpoint_store = checkpoint_store
        self.authorize_recovery = authorize_recovery
        self.allocate_replacement = allocate_replacement
        self.restore_on_target = restore_on_target

    def recover(self, *, match_id: str, region: str, source_server_id: str,
                recovery_id: str) -> tuple[int, dict]:
        values = (match_id, region, source_server_id, recovery_id)
        if any(not isinstance(v, str) or not v or len(v) > 128 for v in values):
            return 400, {"error": "invalid_recovery_identity"}
        if self.authorize_recovery is None or self.allocate_replacement is None or self.restore_on_target is None:
            return 503, {"error": "recovery_adapter_unavailable", "retryable": True}
        request = {"match_id": match_id, "region": region,
                   "source_server_id": source_server_id, "recovery_id": recovery_id}
        try:
            if self.authorize_recovery(request) is not True:
                return 403, {"error": "recovery_not_authorized"}
            target = self.allocate_replacement(request)
        except Exception:
            return 503, {"error": "replacement_allocation_failed", "retryable": True}
        if not isinstance(target, dict):
            return 502, {"error": "invalid_replacement_allocation"}
        target_id = target.get("server_id")
        target_region = target.get("region")
        if not isinstance(target_id, str) or not target_id or target_id == source_server_id:
            return 502, {"error": "invalid_replacement_server"}
        if target_region != region:
            return 409, {"error": "cross_region_recovery_forbidden"}
        context = {**request, "target_server_id": target_id,
                   "restore_callback": self.restore_on_target}
        # Restore is explicitly bound to the failed source checkpoint, while the
        # adapter is instructed to apply it to the newly allocated target.
        def restore(state, ctx):
            return self.restore_on_target(state, {**ctx, "target_server": target}) is True
        status, result = self.checkpoint_store.restore_latest(
            match_id, source_server_id, context, restore_adapter=restore)
        if status != 200:
            return status, {**result, "recovery_id": recovery_id,
                            "target_server_id": target_id}
        return 200, {"recovered": True, "recovery_id": recovery_id,
                     "match_id": match_id, "region": region,
                     "source_server_id": source_server_id,
                     "target_server_id": target_id,
                     "checkpoint_id": result["checkpoint_id"],
                     "restored_at_checkpoint_created_at": result["created_at"]}
