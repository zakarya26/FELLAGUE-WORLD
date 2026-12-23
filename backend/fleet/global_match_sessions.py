#!/usr/bin/env python3
"""Durable global match-session leases for reconnect after client disconnects.

The directory persists routing metadata and a hash of a random reconnect
secret, never a live join token. The regional match service remains the source
of truth for combat/world state and must mint fresh join credentials.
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


class GlobalMatchSessions:
    def __init__(self, database_path: Path, *, clock=time.time,
                 lease_seconds: int = 120,
                 refresh_join_credentials: Callable[[dict], dict] | None = None):
        self.database_path = Path(database_path)
        self.clock = clock
        self.lease_seconds = max(30, min(int(lease_seconds), 900))
        self.refresh_join_credentials = refresh_join_credentials
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS global_match_sessions (
                session_id TEXT PRIMARY KEY,
                subject TEXT NOT NULL,
                reconnect_hash TEXT NOT NULL UNIQUE,
                match_id TEXT NOT NULL,
                region TEXT NOT NULL,
                allocation_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                created_at REAL NOT NULL,
                expires_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_global_sessions_subject ON global_match_sessions(subject, status)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_global_sessions_expiry ON global_match_sessions(expires_at)")

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.database_path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _hash(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def create(self, global_subject: str, allocation: dict) -> tuple[int, dict]:
        if not isinstance(global_subject, str) or not global_subject or len(global_subject) > 128:
            return 400, {"error": "invalid_global_subject"}
        if not isinstance(allocation, dict):
            return 400, {"error": "invalid_allocation"}
        match_id = str(allocation.get("match_id", ""))
        region = str(allocation.get("region", allocation.get("selected_region", "")))
        if not match_id or len(match_id) > 128 or not region or len(region) > 32:
            return 400, {"error": "allocation_missing_match_or_region"}
        # Never persist transient credentials or private adapter fields.
        safe = {k: v for k, v in allocation.items()
                if k not in {"join_token", "access_token", "federation_ticket", "password", "secret", "internal_host"}}
        try:
            encoded = json.dumps(safe, separators=(",", ":"), allow_nan=False)
        except (TypeError, ValueError):
            return 400, {"error": "allocation_not_json_serializable"}
        session_id = secrets.token_urlsafe(18)
        reconnect_token = secrets.token_urlsafe(32)
        now = float(self.clock())
        expires = now + self.lease_seconds
        with self._db() as db:
            db.execute("UPDATE global_match_sessions SET status='superseded', updated_at=? WHERE subject=? AND status='active'", (now, global_subject))
            db.execute("INSERT INTO global_match_sessions(session_id,subject,reconnect_hash,match_id,region,allocation_json,status,created_at,expires_at,updated_at) VALUES(?,?,?,?,?,?,'active',?,?,?)",
                       (session_id, global_subject, self._hash(reconnect_token), match_id, region, encoded, now, expires, now))
        return 201, {"session_id": session_id, "reconnect_token": reconnect_token,
                     "expires_in_seconds": self.lease_seconds, "match_id": match_id,
                     "region": region}

    def _active_row(self, db, token: str, now: float):
        if not isinstance(token, str) or len(token) < 32 or len(token) > 256:
            return None
        row = db.execute("SELECT * FROM global_match_sessions WHERE reconnect_hash=? AND status='active'",
                         (self._hash(token),)).fetchone()
        if row is None:
            return None
        if float(row["expires_at"]) <= now:
            db.execute("UPDATE global_match_sessions SET status='expired', updated_at=? WHERE session_id=?", (now, row["session_id"]))
            return None
        return row

    def heartbeat(self, reconnect_token: str) -> tuple[int, dict]:
        now = float(self.clock())
        with self._db() as db:
            row = self._active_row(db, reconnect_token, now)
            if row is None:
                return 404, {"error": "reconnect_window_expired"}
            expires = now + self.lease_seconds
            db.execute("UPDATE global_match_sessions SET expires_at=?, updated_at=? WHERE session_id=?",
                       (expires, now, row["session_id"]))
            return 200, {"status": "active", "match_id": row["match_id"],
                         "expires_in_seconds": self.lease_seconds}

    def reconnect(self, reconnect_token: str) -> tuple[int, dict]:
        now = float(self.clock())
        with self._db() as db:
            row = self._active_row(db, reconnect_token, now)
            if row is None:
                return 404, {"error": "reconnect_window_expired"}
            allocation = json.loads(row["allocation_json"])
            session = {"session_id": row["session_id"], "global_subject": row["subject"],
                       "match_id": row["match_id"], "region": row["region"], **allocation}
            expires = now + self.lease_seconds
            db.execute("UPDATE global_match_sessions SET expires_at=?, updated_at=? WHERE session_id=?",
                       (expires, now, row["session_id"]))
        if self.refresh_join_credentials is None:
            return 503, {"error": "rejoin_credentials_unavailable", "retryable": True}
        try:
            credentials = self.refresh_join_credentials(session)
        except Exception:
            return 503, {"error": "match_rejoin_unavailable", "retryable": True}
        if not isinstance(credentials, dict) or not credentials.get("join_token"):
            return 502, {"error": "invalid_rejoin_credentials"}
        # Rotate the opaque reconnect secret after successful credential minting.
        # The conditional update makes the old token single-use under concurrent
        # reconnect attempts: only one request can claim the new lease token.
        if not isinstance(credentials.get("join_token"), str) or not credentials["join_token"]:
            return 502, {"error": "invalid_rejoin_credentials"}
        next_token = secrets.token_urlsafe(32)
        with self._db() as db:
            cursor = db.execute(
                "UPDATE global_match_sessions SET reconnect_hash=?, expires_at=?, updated_at=? "
                "WHERE session_id=? AND reconnect_hash=? AND status='active' AND expires_at>?",
                (self._hash(next_token), now + self.lease_seconds, now,
                 row["session_id"], self._hash(reconnect_token), now))
            if cursor.rowcount != 1:
                return 409, {"error": "reconnect_token_already_used", "retryable": False}
        response = dict(allocation)
        response.update({k: v for k, v in credentials.items() if k not in {"federation_ticket", "access_token", "internal_host"}})
        response.update({"session_id": row["session_id"], "match_id": row["match_id"],
                         "region": row["region"], "reconnected": True,
                         "reconnect_token": next_token,
                         "expires_in_seconds": self.lease_seconds})
        return 200, response

    def release(self, reconnect_token: str) -> tuple[int, dict]:
        now = float(self.clock())
        with self._db() as db:
            row = self._active_row(db, reconnect_token, now)
            if row is None:
                return 404, {"error": "reconnect_window_expired"}
            db.execute("UPDATE global_match_sessions SET status='released', updated_at=? WHERE session_id=?",
                       (now, row["session_id"]))
            return 200, {"status": "released", "match_id": row["match_id"]}

    def expire_old_sessions(self) -> int:
        now = float(self.clock())
        with self._db() as db:
            cursor = db.execute("UPDATE global_match_sessions SET status='expired', updated_at=? WHERE status='active' AND expires_at<=?", (now, now))
            return cursor.rowcount
