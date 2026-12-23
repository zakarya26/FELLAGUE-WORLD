#!/usr/bin/env python3
"""Authenticated, allow-listed administrative API for the fleet control plane.

Deploy behind an HTTPS reverse proxy. This module never exposes shell access,
player routing, arbitrary object methods, or secret values in responses.
"""
from __future__ import annotations
import hashlib
import hmac
import json
import re
import sqlite3
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ADMIN_ID_RE = re.compile(r"^[A-Za-z0-9_.@-]{1,80}$")
ACTIONS = {"pause_server", "resume_server", "drain_server", "restart_server"}


class AdminAuditStore:
    def __init__(self, database_path: Path):
        self.path = Path(database_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS fleet_admin_audit (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                occurred_at REAL NOT NULL,
                admin_id TEXT NOT NULL,
                action TEXT NOT NULL,
                region TEXT NOT NULL,
                server_id TEXT NOT NULL,
                outcome TEXT NOT NULL,
                detail_code TEXT NOT NULL
            )""")

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    def record(self, admin_id, action, region, server_id, outcome, detail_code, at):
        with self._db() as db:
            db.execute("INSERT INTO fleet_admin_audit(occurred_at,admin_id,action,region,server_id,outcome,detail_code) VALUES(?,?,?,?,?,?,?)",
                       (float(at), admin_id, action, region, server_id, outcome, detail_code))

    def recent(self, limit=100):
        with self._db() as db:
            rows = db.execute("SELECT occurred_at,admin_id,action,region,server_id,outcome,detail_code FROM fleet_admin_audit ORDER BY event_id DESC LIMIT ?", (max(1, min(int(limit), 500)),)).fetchall()
        keys = ("occurred_at", "admin_id", "action", "region", "server_id", "outcome", "detail_code")
        return [dict(zip(keys, row)) for row in rows]


class FleetAdminService:
    def __init__(self, control_center, fleet_adapter, admin_token: str, audit_store: AdminAuditStore, *, clock=time.time):
        if control_center is None or not callable(getattr(control_center, "snapshot", None)):
            raise ValueError("control_center_snapshot_adapter_required")
        if fleet_adapter is None:
            raise ValueError("fleet_admin_adapter_required")
        if not isinstance(admin_token, str) or len(admin_token) < 32:
            raise ValueError("admin_token_must_be_at_least_32_characters")
        self.control_center = control_center
        self.fleet = fleet_adapter
        self._token_digest = hashlib.sha256(admin_token.encode("utf-8")).digest()
        self.audit = audit_store
        self.clock = clock

    def authenticate(self, authorization: str) -> bool:
        if not isinstance(authorization, str) or not authorization.startswith("Bearer "):
            return False
        supplied = authorization[7:].strip()
        candidate = hashlib.sha256(supplied.encode("utf-8")).digest()
        return hmac.compare_digest(candidate, self._token_digest)

    def snapshot(self, authorization: str):
        if not self.authenticate(authorization):
            return 401, {"error": "unauthorized"}
        try:
            return 200, self.control_center.snapshot()
        except Exception:
            return 503, {"error": "control_center_unavailable"}

    def perform_action(self, authorization: str, admin_id: str, payload):
        if not self.authenticate(authorization):
            return 401, {"error": "unauthorized"}
        if not isinstance(admin_id, str) or not ADMIN_ID_RE.fullmatch(admin_id):
            return 400, {"error": "invalid_admin_id"}
        if not isinstance(payload, dict) or set(payload) != {"action", "region", "server_id"}:
            return 400, {"error": "invalid_action_schema"}
        action, region, server_id = (payload.get(k) for k in ("action", "region", "server_id"))
        if action not in ACTIONS:
            return 400, {"error": "action_not_allowed"}
        if any(not isinstance(x, str) or not x or len(x) > 128 for x in (region, server_id)):
            return 400, {"error": "invalid_target"}
        method = getattr(self.fleet, action, None)
        if not callable(method):
            self.audit.record(admin_id, action, region, server_id, "rejected", "adapter_action_unavailable", self.clock())
            return 503, {"error": "admin_adapter_action_unavailable"}
        try:
            result = method(region=region, server_id=server_id)
            if result is not True:
                self.audit.record(admin_id, action, region, server_id, "rejected", "adapter_did_not_confirm", self.clock())
                return 409, {"error": "action_not_confirmed"}
        except Exception:
            self.audit.record(admin_id, action, region, server_id, "failed", "adapter_error", self.clock())
            return 502, {"error": "admin_adapter_failed"}
        self.audit.record(admin_id, action, region, server_id, "accepted", "adapter_confirmed", self.clock())
        return 202, {"status": "accepted", "action": action, "region": region, "server_id": server_id}

    def audit_log(self, authorization: str, limit=100):
        if not self.authenticate(authorization):
            return 401, {"error": "unauthorized"}
        return 200, {"events": self.audit.recent(limit)}


class FleetAdminHandler(BaseHTTPRequestHandler):
    service: FleetAdminService
    max_body_bytes = 8192

    def log_message(self, fmt, *args):
        # Avoid logging Authorization headers or request bodies.
        print(f"[{self.log_date_time_string()}] {self.client_address[0]} {fmt % args}")

    def _send(self, status, payload):
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        auth = self.headers.get("Authorization", "")
        if path == "/v1/admin/fleet":
            status, result = self.service.snapshot(auth)
        elif path == "/v1/admin/audit":
            status, result = self.service.audit_log(auth)
        else:
            status, result = 404, {"error": "not_found"}
        self._send(status, result)

    def do_POST(self):
        if urlparse(self.path).path != "/v1/admin/actions":
            self._send(404, {"error": "not_found"})
            return
        try:
            size = int(self.headers.get("Content-Length", "-1"))
            if size < 0 or size > self.max_body_bytes:
                self._send(413, {"error": "request_too_large"})
                return
            payload = json.loads(self.rfile.read(size))
        except (ValueError, json.JSONDecodeError):
            self._send(400, {"error": "invalid_json"})
            return
        status, result = self.service.perform_action(self.headers.get("Authorization", ""),
            self.headers.get("X-Admin-Id", ""), payload)
        self._send(status, result)


def build_server(host, port, service):
    handler = type("BoundFleetAdminHandler", (FleetAdminHandler,), {"service": service})
    return ThreadingHTTPServer((host, int(port)), handler)
