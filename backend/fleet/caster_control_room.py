#!/usr/bin/env python3
"""Server-side esports caster control-room state and audit log.

Authentication is deliberately delegated to the trusted API gateway. Callers
must pass its verified principal and role; this module never trusts client role
claims and never exposes broadcast signing credentials.
"""
from __future__ import annotations
import json
import re
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

MATCH_RE = re.compile(r"^[A-Za-z0-9_-]{8,80}$")
PRINCIPAL_RE = re.compile(r"^[A-Za-z0-9_-]{4,64}$")
ROLES = {"producer", "admin", "caster"}
PRODUCER_ACTIONS = {"assign_primary", "assign_secondary", "set_commentary_enabled", "set_highlights_enabled"}


class CasterControlRoomService:
    """Small, auditable control plane; it does not publish match events."""
    def __init__(self, database_path: Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.executescript("""
              CREATE TABLE IF NOT EXISTS caster_control_state(
                match_id TEXT PRIMARY KEY, primary_caster TEXT, secondary_caster TEXT,
                commentary_enabled INTEGER NOT NULL DEFAULT 1,
                highlights_enabled INTEGER NOT NULL DEFAULT 1,
                updated_at INTEGER NOT NULL);
              CREATE TABLE IF NOT EXISTS caster_control_audit(
                id INTEGER PRIMARY KEY AUTOINCREMENT, match_id TEXT NOT NULL,
                principal_id TEXT NOT NULL, role TEXT NOT NULL, action TEXT NOT NULL,
                value_json TEXT NOT NULL, created_at INTEGER NOT NULL);
              CREATE INDEX IF NOT EXISTS idx_caster_control_audit_match
                ON caster_control_audit(match_id,id);
            """)

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.database_path, timeout=15)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _valid_match(match_id):
        return isinstance(match_id, str) and MATCH_RE.fullmatch(match_id) is not None

    def apply_control(self, match_id: str, principal_id: str, verified_role: str,
                      action: str, value, now: int | None = None):
        """Apply one gateway-authorized action; verified_role must come from gateway auth."""
        if not self._valid_match(match_id):
            return 400, {"error": "invalid_match_id"}
        if not isinstance(principal_id, str) or not PRINCIPAL_RE.fullmatch(principal_id):
            return 400, {"error": "invalid_principal"}
        if not isinstance(verified_role, str) or verified_role not in ROLES:
            return 403, {"error": "unrecognized_control_role"}
        if not isinstance(action, str) or action not in PRODUCER_ACTIONS:
            return 400, {"error": "unsupported_control_action"}
        if verified_role not in ("producer", "admin"):
            return 403, {"error": "producer_permission_required"}
        if action in ("assign_primary", "assign_secondary"):
            if value is not None and (not isinstance(value, str) or not PRINCIPAL_RE.fullmatch(value)):
                return 400, {"error": "invalid_caster_id"}
        elif not isinstance(value, bool):
            return 400, {"error": "boolean_control_value_required"}
        stamp = int(time.time()) if now is None else now
        if isinstance(stamp, bool) or not isinstance(stamp, int) or stamp < 0:
            return 400, {"error": "invalid_control_timestamp"}
        with self._db() as db:
            db.execute("INSERT OR IGNORE INTO caster_control_state(match_id,updated_at) VALUES(?,?)", (match_id, stamp))
            column = {"assign_primary": "primary_caster", "assign_secondary": "secondary_caster",
                      "set_commentary_enabled": "commentary_enabled",
                      "set_highlights_enabled": "highlights_enabled"}[action]
            stored = int(value) if isinstance(value, bool) else value
            db.execute(f"UPDATE caster_control_state SET {column}=?,updated_at=? WHERE match_id=?", (stored, stamp, match_id))
            db.execute("INSERT INTO caster_control_audit(match_id,principal_id,role,action,value_json,created_at) VALUES(?,?,?,?,?,?)",
                       (match_id, principal_id, verified_role, action, json.dumps(value, ensure_ascii=False), stamp))
        return 200, self.get_state(match_id)[1]

    def get_state(self, match_id: str):
        if not self._valid_match(match_id):
            return 400, {"error": "invalid_match_id"}
        with self._db() as db:
            row = db.execute("SELECT * FROM caster_control_state WHERE match_id=?", (match_id,)).fetchone()
            audit = db.execute("SELECT id,principal_id,role,action,value_json,created_at FROM caster_control_audit WHERE match_id=? ORDER BY id DESC LIMIT 50", (match_id,)).fetchall()
        if row is None:
            return 200, {"match_id": match_id, "primary_caster": None, "secondary_caster": None,
                         "commentary_enabled": True, "highlights_enabled": True, "updated_at": None, "audit": []}
        return 200, {"match_id": match_id, "primary_caster": row["primary_caster"],
                     "secondary_caster": row["secondary_caster"],
                     "commentary_enabled": bool(row["commentary_enabled"]),
                     "highlights_enabled": bool(row["highlights_enabled"]), "updated_at": row["updated_at"],
                     "audit": [{"id": a["id"], "principal_id": a["principal_id"], "role": a["role"],
                                "action": a["action"], "value": json.loads(a["value_json"]), "created_at": a["created_at"]} for a in audit]}
