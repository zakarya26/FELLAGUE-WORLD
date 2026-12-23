#!/usr/bin/env python3
"""Guarded same-region recovery dispatch driven by live health observations.

This controller coordinates adapters; it does not restart processes or restore a
Godot world unless the configured regional recovery adapters actually do so.
"""
from __future__ import annotations
import hashlib, json, sqlite3, time
from contextlib import contextmanager
from pathlib import Path
from typing import Callable


class LiveMatchAutoRecovery:
    ACTIONABLE = {"stale", "overloaded"}

    def __init__(self, database_path: Path, health_monitor, recovery_service, *,
                 list_active_matches: Callable[[str], list] | None = None,
                 clock=time.time, retry_cooldown_seconds: int = 60,
                 degraded_recovery_enabled: bool = False):
        self.path = Path(database_path); self.path.parent.mkdir(parents=True, exist_ok=True)
        self.health = health_monitor; self.recovery = recovery_service
        self.list_active_matches = list_active_matches
        self.clock = clock
        self.cooldown = max(5, min(int(retry_cooldown_seconds), 3600))
        self.degraded_recovery_enabled = bool(degraded_recovery_enabled)
        with self._db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS auto_recovery_attempts (
                recovery_id TEXT PRIMARY KEY, match_id TEXT NOT NULL, region TEXT NOT NULL,
                source_server_id TEXT NOT NULL, fingerprint TEXT NOT NULL,
                state TEXT NOT NULL, attempts INTEGER NOT NULL, last_attempt_at REAL NOT NULL,
                result_json TEXT NOT NULL)""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_auto_recovery_source ON auto_recovery_attempts(source_server_id,state)")

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.path, timeout=15); db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA journal_mode=WAL"); db.execute("PRAGMA synchronous=FULL")
            with db: yield db
        finally: db.close()

    @staticmethod
    def _identity(value):
        return isinstance(value, str) and 1 <= len(value) <= 128

    def evaluate(self) -> dict:
        if self.list_active_matches is None:
            return {"dispatched": 0, "skipped": 0, "errors": [{"error": "match_lookup_adapter_unavailable"}]}
        dispatched = skipped = 0; errors = []
        for server in self.health.snapshot():
            status = server.get("status")
            if status not in self.ACTIONABLE and not (self.degraded_recovery_enabled and status == "degraded"):
                continue
            server_id, region = server.get("server_id"), server.get("region")
            if not self._identity(server_id) or not self._identity(region):
                errors.append({"error": "invalid_health_identity"}); continue
            try:
                matches = self.list_active_matches(server_id)
            except Exception:
                errors.append({"server_id": server_id, "error": "match_lookup_failed"}); continue
            if not isinstance(matches, list):
                errors.append({"server_id": server_id, "error": "invalid_match_lookup_result"}); continue
            for item in matches:
                if not isinstance(item, dict) or not self._identity(item.get("match_id")):
                    skipped += 1; continue
                match_id = item["match_id"]
                fingerprint = hashlib.sha256(json.dumps(
                    [match_id, server_id, region, status, server.get("last_seen")],
                    separators=(",", ":"), sort_keys=True).encode()).hexdigest()
                recovery_id = hashlib.sha256(f"fw-auto-recovery:{fingerprint}".encode()).hexdigest()[:40]
                now = float(self.clock())
                with self._db() as db:
                    prior = db.execute("SELECT * FROM auto_recovery_attempts WHERE recovery_id=?", (recovery_id,)).fetchone()
                    if prior and prior["state"] == "recovered":
                        skipped += 1; continue
                    if prior and now - float(prior["last_attempt_at"]) < self.cooldown:
                        skipped += 1; continue
                    attempts = (int(prior["attempts"]) if prior else 0) + 1
                    db.execute("""INSERT INTO auto_recovery_attempts VALUES(?,?,?,?,?,?,?,?,?)
                        ON CONFLICT(recovery_id) DO UPDATE SET state='dispatching',attempts=excluded.attempts,
                        last_attempt_at=excluded.last_attempt_at,result_json='{}'""",
                        (recovery_id, match_id, region, server_id, fingerprint, "dispatching", attempts, now, "{}"))
                try:
                    code, result = self.recovery.recover(match_id=match_id, region=region,
                        source_server_id=server_id, recovery_id=recovery_id)
                    if not isinstance(result, dict): result = {"error": "invalid_recovery_result"}
                except Exception:
                    code, result = 503, {"error": "recovery_dispatch_exception", "retryable": True}
                state = "recovered" if code == 200 and result.get("recovered") is True else "retryable" if code >= 500 or result.get("retryable") else "blocked"
                with self._db() as db:
                    db.execute("UPDATE auto_recovery_attempts SET state=?,result_json=? WHERE recovery_id=?",
                               (state, json.dumps({"status_code": code, **result}, sort_keys=True), recovery_id))
                if state == "recovered": dispatched += 1
                elif state == "retryable": errors.append({"match_id": match_id, "recovery_id": recovery_id, "error": result.get("error", "recovery_retryable")})
                else: skipped += 1
        return {"dispatched": dispatched, "skipped": skipped, "errors": errors}

    def attempts(self):
        with self._db() as db:
            return [dict(row) for row in db.execute("SELECT * FROM auto_recovery_attempts ORDER BY last_attempt_at DESC").fetchall()]
