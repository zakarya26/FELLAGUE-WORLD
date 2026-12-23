"""Guarded global server failover coordinator.

This controller only orchestrates failover through injected production adapters.
It never migrates a live match by copying process memory or by starting a second
unfenced authority. The adapter must perform checkpoint validation, fencing and
restore (for example through CrossRegionDisasterRecovery).
"""
from __future__ import annotations

import sqlite3
import threading
import time
from pathlib import Path


class GlobalServerFailover:
    ACTIVE_STATES = {"running", "active", "degraded"}

    def __init__(self, database_path: Path, *, failure_threshold=3,
                 cooldown_seconds=120, clock=time.time):
        if isinstance(failure_threshold, bool) or not isinstance(failure_threshold, int) or failure_threshold < 2:
            raise ValueError("failure_threshold_must_be_at_least_two")
        if isinstance(cooldown_seconds, bool) or not isinstance(cooldown_seconds, (int, float)) or cooldown_seconds < 0:
            raise ValueError("invalid_failover_cooldown")
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = float(cooldown_seconds)
        self.clock = clock
        self.lock = threading.RLock()
        with self._db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS global_failover_state (
                match_id TEXT PRIMARY KEY, source_region TEXT NOT NULL,
                consecutive_failures INTEGER NOT NULL DEFAULT 0,
                last_probe_at REAL NOT NULL DEFAULT 0,
                last_attempt_at REAL NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'monitoring',
                target_region TEXT, target_server_id TEXT,
                last_error TEXT
            )""")

    def _db(self):
        db = sqlite3.connect(self.database_path, timeout=15)
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA synchronous=FULL")
        return _DBConnection(db)

    @staticmethod
    def _valid_id(value):
        return isinstance(value, str) and 1 <= len(value) <= 128

    @staticmethod
    def _active(match):
        return isinstance(match, dict) and match.get("state") in GlobalServerFailover.ACTIVE_STATES

    def _record_probe(self, match_id, source_region, healthy, now):
        with self._db() as db:
            row = db.execute("SELECT * FROM global_failover_state WHERE match_id=?", (match_id,)).fetchone()
            if row and row[1] != source_region:
                # A successful prior failover changes the authoritative source.
                if row[5] == "completed":
                    return "already_failed_over", 0, row[4]
                db.execute("DELETE FROM global_failover_state WHERE match_id=?", (match_id,))
                row = None
            if row is None:
                failures = 0 if healthy else 1
                db.execute("INSERT INTO global_failover_state(match_id,source_region,consecutive_failures,last_probe_at,status) VALUES(?,?,?,?,?)",
                           (match_id, source_region, failures, now, "monitoring"))
                return "monitoring", failures, 0.0
            failures = 0 if healthy else int(row[2]) + 1
            status = row[5]
            if healthy and status != "completed":
                status = "monitoring"
            db.execute("UPDATE global_failover_state SET consecutive_failures=?,last_probe_at=?,status=? WHERE match_id=?",
                       (failures, now, status, match_id))
            return status, failures, float(row[4])

    @staticmethod
    def _select_target(candidates, source_region, source_server_id):
        if not isinstance(candidates, list):
            return None
        eligible = []
        for item in candidates[:500]:
            if not isinstance(item, dict):
                continue
            region, server_id = item.get("region"), item.get("server_id")
            slots, latency = item.get("available_slots"), item.get("latency_ms")
            if (not GlobalServerFailover._valid_id(region) or region == source_region
                    or not GlobalServerFailover._valid_id(server_id) or server_id == source_server_id
                    or item.get("healthy") is not True
                    or isinstance(slots, bool) or not isinstance(slots, int) or slots < 1
                    or isinstance(latency, bool) or not isinstance(latency, (int, float))
                    or latency < 0 or latency > 10000):
                continue
            eligible.append((float(latency), -slots, region, server_id, item))
        eligible.sort(key=lambda row: row[:4])
        return eligible[0][4] if eligible else None

    def tick(self, matches, health_probe, candidate_provider, failover_adapter):
        """Probe active matches and fail over only after sustained confirmed failure.

        health_probe(match) -> True/False; exceptions mean UNKNOWN, not failure.
        candidate_provider(match) -> list of healthy cross-region targets.
        failover_adapter(match, target) -> True or {"recovered": True, "fencing_token": str}.
        """
        if not callable(health_probe) or not callable(candidate_provider) or not callable(failover_adapter):
            return {"error": "failover_adapter_unavailable", "retryable": True, "results": []}
        if not isinstance(matches, list):
            return {"error": "match_snapshot_invalid", "results": []}
        results = []
        now = float(self.clock())
        with self.lock:
            for match in matches[:5000]:
                if not self._active(match):
                    continue
                match_id, region, server_id = match.get("match_id"), match.get("region"), match.get("server_id", match.get("host"))
                if not self._valid_id(match_id) or not self._valid_id(region):
                    results.append({"status": "skipped", "reason": "invalid_match_identity"})
                    continue
                try:
                    probe = health_probe(match)
                    if not isinstance(probe, bool):
                        raise ValueError("health_probe_must_return_boolean")
                except Exception:
                    results.append({"match_id": match_id, "status": "unknown", "reason": "health_probe_unavailable"})
                    continue
                state, failures, last_attempt = self._record_probe(match_id, region, probe, now)
                if state in {"completed", "already_failed_over"}:
                    results.append({"match_id": match_id, "status": "already_failed_over"})
                    continue
                if probe:
                    results.append({"match_id": match_id, "status": "healthy", "consecutive_failures": 0})
                    continue
                if failures < self.failure_threshold:
                    results.append({"match_id": match_id, "status": "suspect", "consecutive_failures": failures})
                    continue
                if now - last_attempt < self.cooldown_seconds:
                    results.append({"match_id": match_id, "status": "cooldown", "consecutive_failures": failures})
                    continue
                try:
                    candidates = candidate_provider(match)
                except Exception:
                    candidates = None
                target = self._select_target(candidates, region, server_id)
                if target is None:
                    self._mark_attempt(match_id, now, "no_eligible_cross_region_target")
                    results.append({"match_id": match_id, "status": "blocked", "reason": "no_eligible_cross_region_target"})
                    continue
                self._mark_attempt(match_id, now, "failover_pending", target)
                try:
                    outcome = failover_adapter(match, target)
                except Exception:
                    outcome = False
                success = outcome is True or (isinstance(outcome, dict)
                    and outcome.get("recovered") is True
                    and self._valid_id(outcome.get("fencing_token")))
                if success:
                    self._complete(match_id, target)
                    results.append({"match_id": match_id, "status": "failed_over",
                                    "target_region": target["region"], "target_server_id": target["server_id"]})
                else:
                    self._mark_attempt(match_id, now, "failover_restore_failed", target)
                    results.append({"match_id": match_id, "status": "retryable_failure",
                                    "reason": "fenced_restore_not_confirmed"})
        return {"results": results, "processed_matches": len(results),
                "failure_threshold": self.failure_threshold,
                "automatic_failover_enabled": True,
                "requires_fenced_restore_adapter": True}

    def _mark_attempt(self, match_id, now, error, target=None):
        with self._db() as db:
            db.execute("UPDATE global_failover_state SET last_attempt_at=?,status='pending',last_error=?,target_region=?,target_server_id=? WHERE match_id=?",
                       (now, error, target.get("region") if target else None,
                        target.get("server_id") if target else None, match_id))

    def _complete(self, match_id, target):
        with self._db() as db:
            db.execute("UPDATE global_failover_state SET status='completed',source_region=?,target_region=?,target_server_id=?,last_error=NULL WHERE match_id=?",
                       (target["region"], target["region"], target["server_id"], match_id))

    def snapshot(self):
        with self._db() as db:
            rows = db.execute("SELECT match_id,source_region,consecutive_failures,last_probe_at,last_attempt_at,status,target_region,target_server_id,last_error FROM global_failover_state ORDER BY last_probe_at DESC LIMIT 500").fetchall()
        keys = ("match_id", "source_region", "consecutive_failures", "last_probe_at", "last_attempt_at",
                "status", "target_region", "target_server_id", "last_error")
        return {"tracked_matches": len(rows), "matches": [dict(zip(keys, row)) for row in rows],
                "failure_threshold": self.failure_threshold, "cooldown_seconds": self.cooldown_seconds}


class _DBConnection:
    def __init__(self, db): self.db = db
    def __enter__(self): return self.db.__enter__()
    def __exit__(self, *args):
        try: return self.db.__exit__(*args)
        finally: self.db.close()
