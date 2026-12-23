#!/usr/bin/env python3
"""Global identity directory and short-lived federation tickets.

This service stores identity routing metadata only. Regional auth services remain
responsible for password verification; passwords and password hashes are never
replicated by this directory. Deploy behind HTTPS and protect its signing secret.
"""
from __future__ import annotations
import base64
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

REGION_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
TICKET_TTL_SECONDS = 300


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(value: str) -> bytes:
    raw = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    if _b64(raw) != value:
        raise ValueError("non_canonical_base64")
    return raw


class GlobalIdentityDirectory:
    def __init__(self, database_path: Path, signing_secret: bytes):
        if len(signing_secret) < 32:
            raise ValueError("signing_secret_must_be_at_least_32_bytes")
        self.database_path = Path(database_path)
        self.secret = signing_secret
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS global_identities (
                global_subject TEXT PRIMARY KEY,
                regional_account_id TEXT NOT NULL UNIQUE,
                username TEXT NOT NULL,
                username_key TEXT NOT NULL UNIQUE,
                home_region TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1,
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_global_identity_region ON global_identities(home_region, active)")

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.database_path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def register_identity(self, regional_account_id: str, username: str, home_region: str) -> tuple[int, dict]:
        try:
            uuid.UUID(regional_account_id)
        except (ValueError, TypeError, AttributeError):
            return 400, {"error": "invalid_regional_account_id"}
        username = str(username).strip()
        region = str(home_region).strip().lower()
        if not username or len(username) > 24 or not REGION_RE.fullmatch(region):
            return 400, {"error": "invalid_identity_metadata"}
        now = int(time.time())
        subject = str(uuid.uuid4())
        try:
            with self._db() as db:
                db.execute("INSERT INTO global_identities(global_subject,regional_account_id,username,username_key,home_region,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                           (subject, regional_account_id, username, username.casefold(), region, now, now))
        except sqlite3.IntegrityError:
            return 409, {"error": "identity_already_registered_or_username_taken"}
        return 201, {"global_subject": subject, "username": username, "home_region": region, "active": True}

    def issue_ticket(self, global_subject: str) -> tuple[int, dict]:
        with self._db() as db:
            row = db.execute("SELECT * FROM global_identities WHERE global_subject=? AND active=1", (global_subject,)).fetchone()
        if row is None:
            return 404, {"error": "active_identity_not_found"}
        now = int(time.time())
        header = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
        payload = _b64(json.dumps({"iss": "fellague-global-identity", "aud": "fellague-world-gateway",
                                  "sub": row["global_subject"], "account_id": row["regional_account_id"],
                                  "username": row["username"], "home_region": row["home_region"],
                                  "iat": now, "exp": now + TICKET_TTL_SECONDS,
                                  "jti": secrets.token_urlsafe(12)}, separators=(",", ":")).encode())
        unsigned = header + "." + payload
        signature = _b64(hmac.new(self.secret, unsigned.encode("ascii"), hashlib.sha256).digest())
        return 200, {"federation_ticket": unsigned + "." + signature, "token_type": "Bearer",
                     "expires_in": TICKET_TTL_SECONDS, "home_region": row["home_region"]}

    def resolve_ticket(self, ticket: str) -> tuple[int, dict]:
        try:
            header_part, payload_part, signature_part = ticket.split(".")
            unsigned = header_part + "." + payload_part
            supplied = _unb64(signature_part)
            expected = hmac.new(self.secret, unsigned.encode("ascii"), hashlib.sha256).digest()
            if not hmac.compare_digest(supplied, expected):
                raise ValueError("signature")
            header = json.loads(_unb64(header_part))
            payload = json.loads(_unb64(payload_part))
            if header != {"alg": "HS256", "typ": "JWT"}:
                raise ValueError("header")
            if payload.get("iss") != "fellague-global-identity" or payload.get("aud") != "fellague-world-gateway":
                raise ValueError("claims")
            if int(payload.get("exp", 0)) <= int(time.time()) or int(payload.get("iat", 0)) > int(time.time()) + 30:
                raise ValueError("expired")
            with self._db() as db:
                row = db.execute("SELECT * FROM global_identities WHERE global_subject=? AND active=1", (payload.get("sub"),)).fetchone()
            if row is None or row["regional_account_id"] != payload.get("account_id") or row["home_region"] != payload.get("home_region"):
                raise ValueError("identity_revoked_or_changed")
            return 200, {"global_subject": row["global_subject"], "account_id": row["regional_account_id"],
                         "username": row["username"], "home_region": row["home_region"]}
        except (ValueError, TypeError, KeyError, json.JSONDecodeError, UnicodeDecodeError):
            return 401, {"error": "invalid_federation_ticket"}

    def set_active(self, global_subject: str, active: bool) -> bool:
        with self._db() as db:
            cursor = db.execute("UPDATE global_identities SET active=?, updated_at=? WHERE global_subject=?",
                                (1 if active else 0, int(time.time()), global_subject))
            return cursor.rowcount == 1
