#!/usr/bin/env python3
"""Vendor-neutral cloud provisioning boundary for regional game servers.

No cloud credentials or vendor SDK are bundled. Production deployments supply a
provider adapter implementing create_instance/get_instance. Provisioning is
explicitly disabled unless an operator enables it after configuring the adapter.
"""
from __future__ import annotations
import hashlib
import json
import re
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


class CloudProvisioningError(RuntimeError):
    pass


class CloudProvisioner:
    def __init__(self, provider_adapter, state_path: Path, *, enabled=False, clock=time.time):
        if provider_adapter is None or not callable(getattr(provider_adapter, "create_instance", None)) or not callable(getattr(provider_adapter, "get_instance", None)):
            raise ValueError("provider_adapter_contract_required")
        self.provider = provider_adapter
        self.enabled = enabled is True
        self.clock = clock
        self.lock = threading.RLock()
        self.path = Path(state_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS cloud_provision_requests (
                request_key TEXT PRIMARY KEY, region TEXT NOT NULL, state TEXT NOT NULL,
                provider_instance_id TEXT, created_at REAL NOT NULL, updated_at REAL NOT NULL,
                detail_code TEXT NOT NULL, spec_hash TEXT)""")
            # Upgrade databases created before specification-bound idempotency.
            columns = {row[1] for row in db.execute("PRAGMA table_info(cloud_provision_requests)")}
            if "spec_hash" not in columns:
                db.execute("ALTER TABLE cloud_provision_requests ADD COLUMN spec_hash TEXT")

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _validate(spec):
        required = {"region", "server_class", "image_id", "cpu", "memory_mb", "max_human_players"}
        if not isinstance(spec, dict) or set(spec) != required:
            raise ValueError("invalid_provision_spec")
        for key in ("region", "server_class", "image_id"):
            if not isinstance(spec[key], str) or not _ID.fullmatch(spec[key]):
                raise ValueError("invalid_" + key)
        for key, low, high in (("cpu", 1, 128), ("memory_mb", 512, 1048576), ("max_human_players", 1, 500)):
            value = spec[key]
            if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
                raise ValueError("invalid_" + key)
        return dict(spec)

    def provision(self, spec, request_id):
        try:
            spec = self._validate(spec)
        except (TypeError, ValueError):
            return 400, {"error": "invalid_provision_spec"}
        if not isinstance(request_id, str) or not _ID.fullmatch(request_id):
            return 400, {"error": "invalid_request_id"}
        if not self.enabled:
            return 503, {"error": "cloud_provisioning_disabled"}
        digest = hashlib.sha256(request_id.encode("utf-8")).hexdigest()
        spec_hash = hashlib.sha256(json.dumps(spec, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")).hexdigest()
        now = float(self.clock())
        with self.lock:
            with self._db() as db:
                row = db.execute("SELECT state,provider_instance_id,region,spec_hash FROM cloud_provision_requests WHERE request_key=?", (digest,)).fetchone()
                if row:
                    state, instance_id, region, stored_spec_hash = row
                    if stored_spec_hash is None:
                        # Legacy records cannot safely prove which complete spec was provisioned.
                        return 409, {"error": "idempotency_key_spec_unverifiable"}
                    if stored_spec_hash != spec_hash:
                        return 409, {"error": "idempotency_key_conflict"}
                    return 200, {"status": state, "instance_id": instance_id, "idempotent_replay": True}
                db.execute("INSERT INTO cloud_provision_requests (request_key,region,state,provider_instance_id,created_at,updated_at,detail_code,spec_hash) VALUES(?,?,?,?,?,?,?,?)",
                           (digest, spec["region"], "requested", None, now, now, "provider_request_pending", spec_hash))
            try:
                # The provider receives only the validated, allow-listed specification.
                result = self.provider.create_instance(dict(spec), idempotency_key=digest)
                if not isinstance(result, dict) or not isinstance(result.get("instance_id"), str) or not _ID.fullmatch(result["instance_id"]):
                    raise CloudProvisioningError("invalid_provider_response")
                instance_id = result["instance_id"]
                with self._db() as db:
                    db.execute("UPDATE cloud_provision_requests SET state='provisioning',provider_instance_id=?,updated_at=?,detail_code='provider_accepted' WHERE request_key=?",
                               (instance_id, float(self.clock()), digest))
                return 202, {"status": "provisioning", "instance_id": instance_id, "region": spec["region"]}
            except Exception:
                with self._db() as db:
                    db.execute("UPDATE cloud_provision_requests SET state='failed',updated_at=?,detail_code='provider_error' WHERE request_key=?",
                               (float(self.clock()), digest))
                return 502, {"error": "cloud_provider_request_failed"}

    def get_status(self, request_id):
        if not isinstance(request_id, str) or not _ID.fullmatch(request_id):
            return 400, {"error": "invalid_request_id"}
        digest = hashlib.sha256(request_id.encode("utf-8")).hexdigest()
        with self._db() as db:
            row = db.execute("SELECT region,state,provider_instance_id,created_at,updated_at,detail_code FROM cloud_provision_requests WHERE request_key=?", (digest,)).fetchone()
        if not row:
            return 404, {"error": "provision_request_not_found"}
        keys = ("region", "status", "instance_id", "created_at", "updated_at", "detail_code")
        return 200, dict(zip(keys, row))

    def refresh_status(self, request_id):
        status, data = self.get_status(request_id)
        if status != 200 or not data.get("instance_id"):
            return status, data
        try:
            provider_state = self.provider.get_instance(data["instance_id"])
            if not isinstance(provider_state, dict) or provider_state.get("state") not in {"pending", "starting", "running", "stopped", "failed"}:
                raise CloudProvisioningError("invalid_provider_state")
            state = provider_state["state"]
            digest = hashlib.sha256(request_id.encode("utf-8")).hexdigest()
            with self._db() as db:
                db.execute("UPDATE cloud_provision_requests SET state=?,updated_at=?,detail_code='provider_state_refreshed' WHERE request_key=?",
                           (state, float(self.clock()), digest))
            return self.get_status(request_id)
        except Exception:
            return 502, {"error": "cloud_provider_status_unavailable"}
