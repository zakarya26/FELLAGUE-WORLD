#!/usr/bin/env python3
"""Durable, integrity-checked checkpoints for authoritative match servers.

The store keeps a short rolling history so a damaged newest checkpoint does
not destroy the last known-good recovery point. Capture/restore of the live
simulation remains the responsibility of dedicated-server adapters.
"""
from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Callable


class MatchStatePersistence:
    SCHEMA_VERSION = 1
    MAX_CHECKPOINT_BYTES = 8 * 1024 * 1024

    def __init__(self, database_path: Path, *, clock=time.time,
                 retention_seconds: int = 6 * 60 * 60,
                 retained_checkpoints: int = 3,
                 capture_state: Callable[[dict], dict] | None = None,
                 restore_state: Callable[[dict, dict], bool] | None = None):
        self.database_path = Path(database_path)
        self.clock = clock
        self.retention_seconds = max(60, min(int(retention_seconds), 7 * 24 * 60 * 60))
        self.retained_checkpoints = max(2, min(int(retained_checkpoints), 10))
        self.capture_state = capture_state
        self.restore_state = restore_state
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS match_state_checkpoints (
                checkpoint_id TEXT PRIMARY KEY, match_id TEXT NOT NULL,
                server_id TEXT NOT NULL, schema_version INTEGER NOT NULL,
                payload_json TEXT NOT NULL, payload_sha256 TEXT NOT NULL,
                created_at REAL NOT NULL, expires_at REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'active'
            )""")
            columns = {row[1] for row in db.execute("PRAGMA table_info(match_state_checkpoints)")}
            if "generation" not in columns:
                db.execute("ALTER TABLE match_state_checkpoints ADD COLUMN generation INTEGER NOT NULL DEFAULT 1")
            if "idempotency_key" not in columns:
                db.execute("ALTER TABLE match_state_checkpoints ADD COLUMN idempotency_key TEXT")
            db.execute("CREATE INDEX IF NOT EXISTS idx_match_checkpoint_lookup ON match_state_checkpoints(match_id,server_id,status,created_at)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_match_checkpoint_generation ON match_state_checkpoints(match_id,server_id,generation DESC)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_match_checkpoint_expiry ON match_state_checkpoints(expires_at)")
            db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_match_checkpoint_idempotency ON match_state_checkpoints(match_id,server_id,idempotency_key) WHERE idempotency_key IS NOT NULL")

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.database_path, timeout=15)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL")
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _identity(match_id, server_id):
        return (isinstance(match_id, str) and 1 <= len(match_id) <= 128 and
                isinstance(server_id, str) and 1 <= len(server_id) <= 128)

    @staticmethod
    def _encode(payload):
        return json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)

    def save_checkpoint(self, match_id: str, server_id: str, state: dict,
                        *, idempotency_key: str | None = None) -> tuple[int, dict]:
        if not self._identity(match_id, server_id):
            return 400, {"error": "invalid_match_or_server_identity"}
        if idempotency_key is not None and (not isinstance(idempotency_key, str) or not 1 <= len(idempotency_key) <= 128):
            return 400, {"error": "invalid_idempotency_key"}
        if not isinstance(state, dict):
            return 400, {"error": "invalid_match_state"}
        try:
            encoded = self._encode(state)
        except (TypeError, ValueError):
            return 400, {"error": "match_state_not_json_serializable"}
        if len(encoded.encode("utf-8")) > self.MAX_CHECKPOINT_BYTES:
            return 413, {"error": "checkpoint_too_large"}
        now = float(self.clock())
        digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
        checkpoint_id = secrets.token_urlsafe(18)
        with self._db() as db:
            # Serialize concurrent writers and make generation allocation atomic.
            db.execute("BEGIN IMMEDIATE")
            if idempotency_key is not None:
                existing = db.execute(
                    "SELECT checkpoint_id,match_id,server_id,schema_version,expires_at,payload_sha256,generation "
                    "FROM match_state_checkpoints WHERE match_id=? AND server_id=? AND idempotency_key=?",
                    (match_id, server_id, idempotency_key)).fetchone()
                if existing is not None:
                    return 200, {"checkpoint_id": existing["checkpoint_id"], "match_id": match_id,
                                 "server_id": server_id, "schema_version": existing["schema_version"],
                                 "expires_at": existing["expires_at"], "sha256": existing["payload_sha256"],
                                 "generation": existing["generation"], "idempotent_replay": True}
            latest = db.execute(
                "SELECT COALESCE(MAX(generation),0) AS generation FROM match_state_checkpoints WHERE match_id=? AND server_id=?",
                (match_id, server_id)).fetchone()
            generation = int(latest["generation"]) + 1
            db.execute("""INSERT INTO match_state_checkpoints
                (checkpoint_id,match_id,server_id,schema_version,payload_json,payload_sha256,
                 created_at,expires_at,status,generation,idempotency_key)
                VALUES(?,?,?,?,?,?,?,?, 'active',?,?)""",
                (checkpoint_id, match_id, server_id, self.SCHEMA_VERSION, encoded, digest,
                 now, now + self.retention_seconds, generation, idempotency_key))
            db.execute("UPDATE match_state_checkpoints SET status='retained' WHERE match_id=? AND server_id=? AND status='active' AND checkpoint_id<>?",
                       (match_id, server_id, checkpoint_id))
            db.execute("""UPDATE match_state_checkpoints SET status='pruned'
                WHERE match_id=? AND server_id=? AND checkpoint_id NOT IN
                (SELECT checkpoint_id FROM match_state_checkpoints WHERE match_id=? AND server_id=?
                 AND status IN ('active','retained') ORDER BY generation DESC LIMIT ?)""",
                (match_id, server_id, match_id, server_id, self.retained_checkpoints))
        return 201, {"checkpoint_id": checkpoint_id, "match_id": match_id,
                     "server_id": server_id, "schema_version": self.SCHEMA_VERSION,
                     "expires_at": now + self.retention_seconds, "sha256": digest,
                     "generation": generation, "idempotent_replay": False}

    def capture_and_save(self, match_id: str, server_id: str, context: dict | None = None,
                         *, idempotency_key: str | None = None) -> tuple[int, dict]:
        if self.capture_state is None:
            return 503, {"error": "capture_adapter_unavailable", "retryable": True}
        try:
            state = self.capture_state({"match_id": match_id, "server_id": server_id, **(context or {})})
        except Exception:
            return 503, {"error": "capture_adapter_failed", "retryable": True}
        return self.save_checkpoint(match_id, server_id, state, idempotency_key=idempotency_key)

    def restore_latest(self, match_id: str, server_id: str, context: dict | None = None,
                       *, restore_adapter=None) -> tuple[int, dict]:
        if not self._identity(match_id, server_id):
            return 400, {"error": "invalid_match_or_server_identity"}
        now = float(self.clock())
        with self._db() as db:
            db.execute("UPDATE match_state_checkpoints SET status='expired' WHERE status IN ('active','retained') AND expires_at<=?", (now,))
            rows = db.execute("""SELECT * FROM match_state_checkpoints
                WHERE match_id=? AND server_id=? AND status IN ('active','retained')
                ORDER BY generation DESC""", (match_id, server_id)).fetchall()
        if not rows:
            return 404, {"error": "checkpoint_not_found"}
        # Fall back only for storage/schema corruption, never for a rejected live restore.
        selected = None
        state = None
        integrity_errors = []
        for row in rows:
            if int(row["schema_version"]) != self.SCHEMA_VERSION:
                integrity_errors.append("checkpoint_schema_version_unsupported")
                continue
            encoded = row["payload_json"]
            if hashlib.sha256(encoded.encode("utf-8")).hexdigest() != row["payload_sha256"]:
                integrity_errors.append("checkpoint_integrity_failure")
                continue
            try:
                candidate = json.loads(encoded)
            except (TypeError, ValueError):
                integrity_errors.append("checkpoint_payload_corrupt")
                continue
            if not isinstance(candidate, dict):
                integrity_errors.append("checkpoint_payload_invalid")
                continue
            selected, state = row, candidate
            break
        if selected is None:
            return 422, {"error": integrity_errors[0] if integrity_errors else "checkpoint_unavailable"}
        adapter = restore_adapter if restore_adapter is not None else self.restore_state
        if adapter is None:
            return 503, {"error": "restore_adapter_unavailable", "retryable": True,
                         "checkpoint_id": selected["checkpoint_id"]}
        restore_context = {"match_id": match_id, "server_id": server_id, **(context or {})}
        try:
            restored = adapter(state, restore_context)
        except Exception:
            return 503, {"error": "restore_adapter_failed", "retryable": True}
        if restored is not True:
            return 409, {"error": "restore_adapter_rejected_checkpoint"}
        return 200, {"restored": True, "checkpoint_id": selected["checkpoint_id"],
                     "generation": selected["generation"], "used_fallback": selected["checkpoint_id"] != rows[0]["checkpoint_id"],
                     "match_id": match_id, "server_id": server_id,
                     "created_at": selected["created_at"]}

    def health(self, match_id: str, server_id: str) -> tuple[int, dict]:
        if not self._identity(match_id, server_id):
            return 400, {"error": "invalid_match_or_server_identity"}
        now = float(self.clock())
        with self._db() as db:
            row = db.execute("""SELECT COUNT(*) AS count, MAX(generation) AS latest_generation,
                MAX(created_at) AS latest_created_at, MIN(expires_at) AS earliest_expiry
                FROM match_state_checkpoints WHERE match_id=? AND server_id=?
                AND status IN ('active','retained') AND expires_at>?""", (match_id, server_id, now)).fetchone()
        return 200, {"match_id": match_id, "server_id": server_id,
                     "retained_checkpoint_count": row["count"],
                     "latest_generation": row["latest_generation"],
                     "latest_created_at": row["latest_created_at"],
                     "earliest_expiry": row["earliest_expiry"]}

    def prune(self) -> int:
        now = float(self.clock())
        with self._db() as db:
            cur = db.execute("DELETE FROM match_state_checkpoints WHERE expires_at<=? OR status IN ('pruned','expired')", (now,))
            return cur.rowcount
