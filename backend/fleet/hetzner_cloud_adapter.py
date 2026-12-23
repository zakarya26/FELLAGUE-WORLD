#!/usr/bin/env python3
"""Hetzner Cloud adapter for FELLAGUE WORLD dedicated match servers.

Uses the official Hetzner Cloud REST API over HTTPS and Python stdlib only.
The operator supplies a token through an environment variable; credentials are
never written to disk or included in returned errors.
"""
from __future__ import annotations
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

_BASE = "https://api.hetzner.cloud/v1"
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


class HetznerCloudError(RuntimeError):
    pass


class HetznerCloudAdapter:
    """Maps validated fleet specs to Hetzner server_type/image/location IDs.

    server_class values are mapped through an operator-owned allowlist, e.g.
    {"match-standard": "cpx31", "match-small": "cpx21"}.
    region is a Hetzner location name (e.g. fsn1, nbg1, hel1), not a
    player-selectable game region.
    """
    def __init__(self, token=None, *, server_type_map=None, timeout=12, opener=None):
        self.token = token if token is not None else os.environ.get("HETZNER_CLOUD_TOKEN", "")
        if not isinstance(self.token, str) or len(self.token) < 20:
            raise ValueError("hetzner_cloud_token_required")
        self.server_type_map = dict(server_type_map or {})
        if not self.server_type_map or any(not _ID.fullmatch(k) or not _ID.fullmatch(v) for k, v in self.server_type_map.items()):
            raise ValueError("valid_server_type_allowlist_required")
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 1 <= timeout <= 60:
            raise ValueError("invalid_http_timeout")
        self.timeout = float(timeout)
        self.opener = opener or urllib.request.urlopen

    def _request(self, method, path, payload=None):
        url = _BASE + path
        data = None if payload is None else json.dumps(payload, separators=(",", ":")).encode()
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": "Bearer " + self.token,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "FELLAGUE-WORLD-fleet/2.12",
        })
        try:
            with self.opener(req, timeout=self.timeout) as response:
                raw = response.read(2_000_000)
            parsed = json.loads(raw.decode("utf-8")) if raw else {}
            if not isinstance(parsed, dict):
                raise HetznerCloudError("invalid_provider_response")
            return parsed
        except urllib.error.HTTPError as exc:
            # Never expose provider response bodies: they may contain account details.
            raise HetznerCloudError("provider_http_error") from exc
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            raise HetznerCloudError("provider_transport_error") from exc

    def _find_by_request_label(self, key):
        selector = urllib.parse.quote("fw_request=" + key, safe="")
        data = self._request("GET", "/servers?label_selector=" + selector)
        servers = data.get("servers", [])
        if not isinstance(servers, list):
            raise HetznerCloudError("invalid_provider_response")
        matches = [s for s in servers if isinstance(s, dict) and isinstance(s.get("id"), int)]
        if len(matches) > 1:
            raise HetznerCloudError("duplicate_idempotency_label")
        return matches[0] if matches else None

    def create_instance(self, spec, *, idempotency_key):
        if not isinstance(idempotency_key, str) or not re.fullmatch(r"[a-f0-9]{64}", idempotency_key):
            raise ValueError("invalid_idempotency_key")
        server_type = self.server_type_map.get(spec.get("server_class"))
        if not server_type:
            raise ValueError("unsupported_server_class")
        for field in ("region", "image_id"):
            if not isinstance(spec.get(field), str) or not _ID.fullmatch(spec[field]):
                raise ValueError("invalid_provider_spec")
        existing = self._find_by_request_label(idempotency_key)
        if existing:
            return {"instance_id": str(existing["id"])}
        # CPU/memory are validated by CloudProvisioner; Hetzner sizing is controlled
        # by server_type_map so provider capacity is never guessed from numeric specs.
        result = self._request("POST", "/servers", {
            "name": "fw-" + idempotency_key[:12],
            "server_type": server_type,
            "image": spec["image_id"],
            "location": spec["region"],
            "start_after_create": True,
            "labels": {"fw_managed": "true", "fw_request": idempotency_key},
        })
        server = result.get("server")
        if not isinstance(server, dict) or not isinstance(server.get("id"), int):
            raise HetznerCloudError("invalid_provider_response")
        return {"instance_id": str(server["id"])}

    def get_instance(self, instance_id):
        if not isinstance(instance_id, str) or not re.fullmatch(r"[1-9][0-9]{0,19}", instance_id):
            raise ValueError("invalid_instance_id")
        data = self._request("GET", "/servers/" + instance_id)
        server = data.get("server")
        status = server.get("status") if isinstance(server, dict) else None
        states = {"initializing": "pending", "starting": "starting", "running": "running",
                  "stopping": "stopped", "off": "stopped", "deleting": "stopped"}
        if status not in states:
            if status == "unknown":
                return {"state": "failed"}
            raise HetznerCloudError("unsupported_provider_state")
        return {"state": states[status]}
