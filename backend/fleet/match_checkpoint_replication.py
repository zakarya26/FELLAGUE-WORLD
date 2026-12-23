"""Durable outbox for replicating match checkpoints to external storage.

This module deliberately supplies a transport adapter instead of pretending a
remote replica exists. Deployments must provide an authenticated, durable
remote put operation and configure replica identities/endpoints separately.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from pathlib import Path
from typing import Callable


class MatchCheckpointReplication:
    MAX_ENVELOPE_BYTES = 8 * 1024 * 1024 + 4096

    def __init__(self, database_path: Path, *, clock=time.time):
        self.database_path = Path(database_path)
        self.clock = clock
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS match_checkpoint_replica_outbox (
                outbox_id INTEGER PRIMARY KEY AUTOINCREMENT,
                checkpoint_id TEXT NOT NULL,
                replica_id TEXT NOT NULL,
                match_id TEXT NOT NULL,
                server_id TEXT NOT NULL,
                generation INTEGER NOT NULL,
                envelope_json TEXT NOT NULL,
                envelope_sha256 TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                attempts INTEGER NOT NULL DEFAULT 0,
                last_error TEXT,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                UNIQUE(checkpoint_id, replica_id)
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_checkpoint_replica_pending ON match_checkpoint_replica_outbox(status, replica_id, outbox_id)")

    def _db(self):
        db = sqlite3.connect(self.database_path, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA synchronous=FULL")
        return _Connection(db)

    @staticmethod
    def _valid_id(value):
        return isinstance(value, str) and 1 <= len(value) <= 128

    def enqueue_checkpoint(self, checkpoint_id: str, replica_id: str) -> tuple[int, dict]:
        if not self._valid_id(checkpoint_id) or not self._valid_id(replica_id):
            return 400, {"error": "invalid_checkpoint_or_replica_identity"}
        with self._db() as db:
            row = db.execute("SELECT * FROM match_state_checkpoints WHERE checkpoint_id=?", (checkpoint_id,)).fetchone()
            if row is None:
                return 404, {"error": "checkpoint_not_found"}
            raw = row["payload_json"]
            if hashlib.sha256(raw.encode("utf-8")).hexdigest() != row["payload_sha256"]:
                return 422, {"error": "checkpoint_integrity_failure"}
            envelope = {
                "format_version": 1,
                "checkpoint_id": row["checkpoint_id"],
                "match_id": row["match_id"],
                "source_server_id": row["server_id"],
                "schema_version": row["schema_version"],
                "generation": row["generation"],
                "created_at": row["created_at"],
                "expires_at": row["expires_at"],
                "payload": json.loads(raw),
                "payload_sha256": row["payload_sha256"],
            }
            encoded = json.dumps(envelope, sort_keys=True, separators=(",", ":"), allow_nan=False)
            if len(encoded.encode("utf-8")) > self.MAX_ENVELOPE_BYTES:
                return 413, {"error": "replica_envelope_too_large"}
            digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
            now = float(self.clock())
            db.execute("""INSERT OR IGNORE INTO match_checkpoint_replica_outbox
                (checkpoint_id,replica_id,match_id,server_id,generation,envelope_json,envelope_sha256,status,created_at,updated_at)
                VALUES(?,?,?,?,?,?,?,'pending',?,?)""",
                (checkpoint_id, replica_id, row["match_id"], row["server_id"], row["generation"], encoded, digest, now, now))
            queued = db.execute("SELECT outbox_id,status,envelope_sha256 FROM match_checkpoint_replica_outbox WHERE checkpoint_id=? AND replica_id=?",
                                (checkpoint_id, replica_id)).fetchone()
        return 202, {"outbox_id": queued["outbox_id"], "checkpoint_id": checkpoint_id,
                     "replica_id": replica_id, "status": queued["status"],
                     "envelope_sha256": queued["envelope_sha256"]}

    def deliver_pending(self, replica_id: str, put_replica: Callable[[str, dict, str], dict], *, limit: int = 25) -> tuple[int, dict]:
        if not self._valid_id(replica_id):
            return 400, {"error": "invalid_replica_identity"}
        limit = max(1, min(int(limit), 100))
        with self._db() as db:
            rows = db.execute("SELECT * FROM match_checkpoint_replica_outbox WHERE replica_id=? AND status IN ('pending','retry') ORDER BY outbox_id LIMIT ?",
                              (replica_id, limit)).fetchall()
        delivered = failed = 0
        for row in rows:
            encoded = row["envelope_json"]
            digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
            try:
                if digest != row["envelope_sha256"]:
                    raise ValueError("outbox_integrity_failure")
                envelope = json.loads(encoded)
                ack = put_replica(replica_id, envelope, row["checkpoint_id"])
                if not isinstance(ack, dict) or ack.get("stored") is not True or ack.get("envelope_sha256") != digest:
                    raise ValueError("replica_acknowledgement_invalid")
                status, error = "replicated", None
                delivered += 1
            except Exception as exc:
                status, error = "retry", str(exc)[:160] or "replica_transport_failed"
                failed += 1
            with self._db() as db:
                db.execute("""UPDATE match_checkpoint_replica_outbox SET status=?,attempts=attempts+1,
                    last_error=?,updated_at=? WHERE outbox_id=? AND status IN ('pending','retry')""",
                    (status, error, float(self.clock()), row["outbox_id"]))
        return 200, {"replica_id": replica_id, "attempted": len(rows), "replicated": delivered,
                     "retryable_failures": failed}

    def health(self, replica_id: str) -> tuple[int, dict]:
        if not self._valid_id(replica_id):
            return 400, {"error": "invalid_replica_identity"}
        with self._db() as db:
            rows = db.execute("SELECT status,COUNT(*) AS count,MAX(updated_at) AS last_update FROM match_checkpoint_replica_outbox WHERE replica_id=? GROUP BY status", (replica_id,)).fetchall()
        counts = {row["status"]: row["count"] for row in rows}
        return 200, {"replica_id": replica_id, "pending": counts.get("pending", 0),
                     "retry": counts.get("retry", 0), "replicated": counts.get("replicated", 0),
                     "last_update": max((r["last_update"] for r in rows if r["last_update"] is not None), default=None)}


class _Connection:
    """Small context wrapper that commits/rolls back and always closes SQLite."""
    def __init__(self, db): self.db = db
    def __enter__(self): return self.db.__enter__()
    def __exit__(self, *args):
        try: return self.db.__exit__(*args)
        finally: self.db.close()
