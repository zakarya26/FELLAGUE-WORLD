"""Fail-closed cross-region match recovery orchestration.

Remote replica discovery, fencing and live simulation restore are injected adapters.
This module validates a candidate before it can reach the restore adapter; it does
not claim that a remote region or production failover exists by itself.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from pathlib import Path
from typing import Callable


class CrossRegionDisasterRecovery:
    MAX_ENVELOPE_BYTES = 8 * 1024 * 1024 + 4096

    def __init__(self, database_path: Path, *, clock=time.time):
        self.database_path = Path(database_path)
        self.clock = clock
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS match_region_recovery_audit (
                match_id TEXT NOT NULL, target_region TEXT NOT NULL,
                checkpoint_id TEXT NOT NULL, generation INTEGER NOT NULL,
                fencing_token TEXT NOT NULL, recovered_at REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                PRIMARY KEY(match_id, target_region)
            )""")

    def _db(self):
        db = sqlite3.connect(self.database_path, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA synchronous=FULL")
        return _Connection(db)

    @staticmethod
    def _id(value):
        return isinstance(value, str) and 1 <= len(value) <= 128

    def recover(self, match_id: str, target_region: str, target_server_id: str,
                fetch_candidates: Callable[[str], list],
                acquire_fence: Callable[[str, str, int], dict],
                restore_adapter: Callable[[dict, dict], bool], *,
                supported_schema_versions=(1,)) -> tuple[int, dict]:
        if not all(self._id(v) for v in (match_id, target_region, target_server_id)):
            return 400, {"error": "invalid_recovery_identity"}
        if not callable(fetch_candidates) or not callable(acquire_fence) or not callable(restore_adapter):
            return 503, {"error": "recovery_adapter_unavailable", "retryable": True}
        try:
            candidates = fetch_candidates(match_id)
        except Exception:
            return 503, {"error": "replica_discovery_failed", "retryable": True}
        if not isinstance(candidates, list):
            return 502, {"error": "replica_discovery_response_invalid"}

        now = float(self.clock())
        valid, rejected = [], []
        for item in candidates[:100]:
            try:
                if not isinstance(item, dict):
                    raise ValueError("replica_envelope_invalid")
                encoded = json.dumps(item, sort_keys=True, separators=(",", ":"), allow_nan=False)
                if len(encoded.encode("utf-8")) > self.MAX_ENVELOPE_BYTES:
                    raise ValueError("replica_envelope_too_large")
                if item.get("format_version") != 1:
                    raise ValueError("replica_format_unsupported")
                if item.get("match_id") != match_id:
                    raise ValueError("replica_match_identity_mismatch")
                source_region = item.get("source_region")
                if not self._id(source_region) or source_region == target_region:
                    raise ValueError("replica_not_cross_region")
                if item.get("source_server_id") == target_server_id:
                    raise ValueError("replica_source_server_conflict")
                if not self._id(item.get("checkpoint_id")):
                    raise ValueError("replica_checkpoint_identity_invalid")
                generation = item.get("generation")
                if isinstance(generation, bool) or not isinstance(generation, int) or generation < 1:
                    raise ValueError("replica_generation_invalid")
                if item.get("schema_version") not in supported_schema_versions:
                    raise ValueError("replica_schema_unsupported")
                expiry = item.get("expires_at")
                if isinstance(expiry, bool) or not isinstance(expiry, (int, float)) or expiry <= now:
                    raise ValueError("replica_checkpoint_expired")
                payload = item.get("payload")
                if not isinstance(payload, dict):
                    raise ValueError("replica_payload_invalid")
                payload_encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
                payload_digest = hashlib.sha256(payload_encoded.encode("utf-8")).hexdigest()
                if payload_digest != item.get("payload_sha256"):
                    raise ValueError("replica_payload_integrity_failure")
                valid.append((generation, item))
            except (TypeError, ValueError) as exc:
                rejected.append(str(exc)[:100])

        if not valid:
            return 422, {"error": "no_valid_cross_region_checkpoint", "rejected_candidates": len(rejected),
                         "reasons": sorted(set(rejected))[:8]}
        # Newest valid generation wins; stable checkpoint id tie-break prevents nondeterminism.
        valid.sort(key=lambda pair: (pair[0], pair[1]["checkpoint_id"]), reverse=True)
        generation, chosen = valid[0]
        try:
            fence = acquire_fence(match_id, target_region, generation)
        except Exception:
            return 503, {"error": "fencing_service_unavailable", "retryable": True}
        if not isinstance(fence, dict) or fence.get("granted") is not True or not self._id(fence.get("token")):
            return 409, {"error": "recovery_fencing_not_granted"}
        token = fence["token"]

        # Persist a durable idempotency/audit record before applying the live state.
        with self._db() as db:
            existing = db.execute("SELECT * FROM match_region_recovery_audit WHERE match_id=? AND target_region=?",
                                  (match_id, target_region)).fetchone()
            if existing is not None:
                if existing["checkpoint_id"] == chosen["checkpoint_id"] and existing["fencing_token"] == token and existing["status"] == "restored":
                    return 200, {"recovered": True, "idempotent_replay": True,
                                 "checkpoint_id": chosen["checkpoint_id"], "generation": generation,
                                 "target_region": target_region}
                if generation < int(existing["generation"]):
                    return 409, {"error": "stale_or_conflicting_recovery_generation"}
                if generation == int(existing["generation"]) and (existing["checkpoint_id"] != chosen["checkpoint_id"] or existing["fencing_token"] != token):
                    return 409, {"error": "stale_or_conflicting_recovery_generation"}
            db.execute("""INSERT INTO match_region_recovery_audit
                (match_id,target_region,checkpoint_id,generation,fencing_token,recovered_at,status)
                VALUES(?,?,?,?,?,?, 'pending') ON CONFLICT(match_id,target_region) DO UPDATE SET
                checkpoint_id=excluded.checkpoint_id,generation=excluded.generation,
                fencing_token=excluded.fencing_token,recovered_at=excluded.recovered_at,status='pending'""",
                (match_id, target_region, chosen["checkpoint_id"], generation, token, now))

        context = {"match_id": match_id, "target_region": target_region,
                   "target_server_id": target_server_id, "source_region": chosen["source_region"],
                   "checkpoint_id": chosen["checkpoint_id"], "generation": generation,
                   "fencing_token": token}
        try:
            restored = restore_adapter(chosen["payload"], context)
        except Exception:
            restored = False
        if restored is not True:
            # Keep a pending audit row; the same fenced checkpoint may be retried.
            return 503, {"error": "live_match_restore_failed", "retryable": True,
                         "checkpoint_id": chosen["checkpoint_id"], "generation": generation}
        with self._db() as db:
            db.execute("UPDATE match_region_recovery_audit SET status='restored' WHERE match_id=? AND target_region=? AND checkpoint_id=? AND fencing_token=?",
                       (match_id, target_region, chosen["checkpoint_id"], token))
        return 200, {"recovered": True, "idempotent_replay": False,
                     "checkpoint_id": chosen["checkpoint_id"], "generation": generation,
                     "source_region": chosen["source_region"], "target_region": target_region,
                     "rejected_candidates": len(rejected)}


class _Connection:
    def __init__(self, db): self.db = db
    def __enter__(self): return self.db.__enter__()
    def __exit__(self, *args):
        try: return self.db.__exit__(*args)
        finally: self.db.close()
