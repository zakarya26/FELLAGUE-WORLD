#!/usr/bin/env python3
"""FELLAGUE WORLD regional account service (stdlib only).

Run one isolated instance per region. Put it behind an HTTPS reverse proxy in
production; the game client must never send passwords over plain public HTTP.
"""
from __future__ import annotations
import argparse
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import parse_qs, urlparse

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,24}$")
TOKEN_TTL_SECONDS = 12 * 60 * 60
RATE_WINDOW_SECONDS = 60
RATE_MAX_REQUESTS = 20
VEHICLE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{3,96}$")
VEHICLE_TYPE_RE = re.compile(r"^[A-Za-z0-9_-]{2,48}$")
VEHICLE_PAINTS = {"factory_white", "arctic_blue", "forest_green", "desert_tan", "signal_red", "graphite", "matte_black"}
VEHICLE_RIMS = {"factory", "black", "bronze", "white"}
VEHICLE_DECALS = {"none", "unit_stripe", "arctic_rescue", "field_ops"}


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def derive_password(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)


class AccountStore:
    def __init__(self, database_path: Path, region: str, secret: bytes):
        self.database_path = database_path
        self.region = region
        self.secret = secret
        database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS accounts (
                account_id TEXT PRIMARY KEY,
                username TEXT NOT NULL,
                username_key TEXT NOT NULL UNIQUE,
                password_salt BLOB NOT NULL,
                password_hash BLOB NOT NULL,
                region TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                level INTEGER NOT NULL DEFAULT 1,
                xp INTEGER NOT NULL DEFAULT 0,
                wins INTEGER NOT NULL DEFAULT 0,
                kills INTEGER NOT NULL DEFAULT 0,
                assists INTEGER NOT NULL DEFAULT 0,
                shots INTEGER NOT NULL DEFAULT 0,
                hits INTEGER NOT NULL DEFAULT 0,
                damage INTEGER NOT NULL DEFAULT 0,
                matches INTEGER NOT NULL DEFAULT 0
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS match_results (
                match_id TEXT NOT NULL,
                account_id TEXT NOT NULL REFERENCES accounts(account_id),
                kills INTEGER NOT NULL,
                assists INTEGER NOT NULL DEFAULT 0,
                shots INTEGER NOT NULL DEFAULT 0,
                hits INTEGER NOT NULL DEFAULT 0,
                damage INTEGER NOT NULL DEFAULT 0,
                placement INTEGER NOT NULL,
                won INTEGER NOT NULL DEFAULT 0,
                xp_awarded INTEGER NOT NULL,
                recorded_at INTEGER NOT NULL,
                PRIMARY KEY(match_id, account_id)
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_match_results_account ON match_results(account_id, recorded_at DESC)")
            db.execute("""CREATE TABLE IF NOT EXISTS vehicle_ownership (
                vehicle_id TEXT PRIMARY KEY,
                account_id TEXT NOT NULL REFERENCES accounts(account_id) ON DELETE CASCADE,
                vehicle_type TEXT NOT NULL,
                acquired_at INTEGER NOT NULL,
                source TEXT NOT NULL DEFAULT 'grant'
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_vehicle_ownership_account ON vehicle_ownership(account_id, acquired_at DESC)")
            db.execute("""CREATE TABLE IF NOT EXISTS vehicle_cosmetics (
                account_id TEXT NOT NULL REFERENCES accounts(account_id) ON DELETE CASCADE,
                vehicle_id TEXT NOT NULL REFERENCES vehicle_ownership(vehicle_id) ON DELETE CASCADE,
                paint_id TEXT NOT NULL,
                rim_finish_id TEXT NOT NULL,
                decal_id TEXT NOT NULL,
                revision INTEGER NOT NULL DEFAULT 1,
                updated_at INTEGER NOT NULL,
                PRIMARY KEY(account_id, vehicle_id)
            )""")
            account_columns = {row[1] for row in db.execute("PRAGMA table_info(accounts)")}
            if "assists" not in account_columns:
                db.execute("ALTER TABLE accounts ADD COLUMN assists INTEGER NOT NULL DEFAULT 0")
            for column in ("shots", "hits", "damage"):
                if column not in account_columns:
                    db.execute(f"ALTER TABLE accounts ADD COLUMN {column} INTEGER NOT NULL DEFAULT 0")
            result_columns = {row[1] for row in db.execute("PRAGMA table_info(match_results)")}
            if "assists" not in result_columns:
                db.execute("ALTER TABLE match_results ADD COLUMN assists INTEGER NOT NULL DEFAULT 0")
            for column in ("shots", "hits", "damage"):
                if column not in result_columns:
                    db.execute(f"ALTER TABLE match_results ADD COLUMN {column} INTEGER NOT NULL DEFAULT 0")
            if "won" not in result_columns:
                db.execute("ALTER TABLE match_results ADD COLUMN won INTEGER NOT NULL DEFAULT 0")
                # Preserve the historical meaning of already-recorded first places.
                db.execute("UPDATE match_results SET won=CASE WHEN placement=1 THEN 1 ELSE 0 END")

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database_path, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    @contextmanager
    def _db(self):
        db = self._connect()
        try:
            with db:
                yield db
        finally:
            db.close()

    def _issue_token(self, row: sqlite3.Row) -> str:
        now = int(time.time())
        header = {"alg": "HS256", "typ": "JWT"}
        payload = {
            "iss": "fellague-world-auth", "aud": "fellague-world",
            "sub": row["account_id"], "username": row["username"],
            "region": self.region, "iat": now, "exp": now + TOKEN_TTL_SECONDS,
        }
        unsigned = f"{b64url(json.dumps(header, separators=(',', ':')).encode())}.{b64url(json.dumps(payload, separators=(',', ':')).encode())}"
        signature = hmac.new(self.secret, unsigned.encode("ascii"), hashlib.sha256).digest()
        return f"{unsigned}.{b64url(signature)}"

    @staticmethod
    def public_profile(row: sqlite3.Row) -> dict:
        return {key: row[key] for key in ("account_id", "username", "region", "created_at", "level", "xp", "wins", "kills", "assists", "shots", "hits", "damage", "matches")}

    def register(self, username: str, password: str) -> tuple[int, dict]:
        username = username.strip()
        if not USERNAME_RE.fullmatch(username):
            return 400, {"error": "invalid_username", "message": "Username must be 3-24 letters, numbers or underscores."}
        if len(password) < 10 or len(password) > 128:
            return 400, {"error": "invalid_password", "message": "Password must be 10-128 characters."}
        salt = secrets.token_bytes(16)
        password_hash = derive_password(password, salt)
        account_id = str(uuid.uuid4())
        try:
            with self._db() as db:
                db.execute("INSERT INTO accounts(account_id,username,username_key,password_salt,password_hash,region,created_at) VALUES(?,?,?,?,?,?,?)",
                           (account_id, username, username.casefold(), salt, password_hash, self.region, int(time.time())))
                row = db.execute("SELECT * FROM accounts WHERE account_id=?", (account_id,)).fetchone()
        except sqlite3.IntegrityError:
            return 409, {"error": "username_taken", "message": "This username is already registered in this region."}
        return 201, {"access_token": self._issue_token(row), "token_type": "Bearer", "expires_in": TOKEN_TTL_SECONDS, "profile": self.public_profile(row)}

    def login(self, username: str, password: str) -> tuple[int, dict]:
        with self._db() as db:
            row = db.execute("SELECT * FROM accounts WHERE username_key=?", (username.strip().casefold(),)).fetchone()
        if row is None:
            return 401, {"error": "invalid_credentials", "message": "Username or password is incorrect."}
        candidate = derive_password(password, row["password_salt"])
        if not hmac.compare_digest(candidate, row["password_hash"]):
            return 401, {"error": "invalid_credentials", "message": "Username or password is incorrect."}
        return 200, {"access_token": self._issue_token(row), "token_type": "Bearer", "expires_in": TOKEN_TTL_SECONDS, "profile": self.public_profile(row)}

    @staticmethod
    def xp_for_result(kills: int, placement: int, won: bool | None = None) -> int:
        # Rewards are calculated by the account service, never accepted from clients.
        # `None` preserves the legacy API contract; new game servers send an explicit winner flag.
        is_winner = placement == 1 if won is None else won
        placement_bonus = max(0, 61 - placement) * 5
        return 100 + kills * 20 + placement_bonus + (150 if is_winner else 0)

    def record_match_results(self, match_id: str, results: list[dict]) -> tuple[int, dict]:
        if not re.fullmatch(r"[A-Za-z0-9_-]{8,80}", match_id):
            return 400, {"error": "invalid_match_id"}
        if not isinstance(results, list) or not 1 <= len(results) <= 60:
            return 400, {"error": "invalid_results", "message": "A match must contain between 1 and 60 results."}
        normalized: list[tuple[str, int, int, int, int, int, int, bool]] = []
        seen: set[str] = set()
        for item in results:
            if not isinstance(item, dict):
                return 400, {"error": "invalid_result_entry"}
            account_id = str(item.get("account_id", ""))
            try:
                uuid.UUID(account_id)
                # JSON counters must be actual integers. int() coercion would
                # silently accept booleans, fractional values, and numeric strings.
                counters = {
                    "kills": item.get("kills", -1),
                    "placement": item.get("placement", 0),
                    "assists": item.get("assists", 0),
                    "shots": item.get("shots", 0),
                    "hits": item.get("hits", 0),
                    "damage": item.get("damage", 0),
                }
                if any(type(value) is not int for value in counters.values()):
                    raise ValueError("combat counters must be JSON integers")
                kills = counters["kills"]
                placement = counters["placement"]
                assists = counters["assists"]
                shots = counters["shots"]
                hits = counters["hits"]
                damage = counters["damage"]
                won_value = item.get("won", None)
                if won_value is not None and type(won_value) is not bool:
                    raise ValueError("won must be boolean")
                won = placement == 1 if won_value is None else won_value
            except (ValueError, TypeError, AttributeError):
                return 400, {"error": "invalid_result_entry"}
            if account_id in seen or not 0 <= kills <= 60 or not 0 <= assists <= 60 or not 1 <= placement <= 60 or not 0 <= shots <= 10000 or not 0 <= hits <= shots or not 0 <= damage <= 100000 or (won and placement != 1):
                return 400, {"error": "invalid_result_entry"}
            seen.add(account_id)
            normalized.append((account_id, kills, assists, shots, hits, damage, placement, won))

        recorded: list[dict] = []
        try:
            with self._db() as db:
                for account_id, kills, assists, shots, hits, damage, placement, won in normalized:
                    account = db.execute("SELECT account_id FROM accounts WHERE account_id=? AND region=?", (account_id, self.region)).fetchone()
                    if account is None:
                        return 404, {"error": "account_not_found_in_region", "account_id": account_id}
                for account_id, kills, assists, shots, hits, damage, placement, won in normalized:
                    xp_awarded = self.xp_for_result(kills, placement, won)
                    try:
                        db.execute("INSERT INTO match_results(match_id,account_id,kills,assists,shots,hits,damage,placement,won,xp_awarded,recorded_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                                   (match_id, account_id, kills, assists, shots, hits, damage, placement, int(won), xp_awarded, int(time.time())))
                    except sqlite3.IntegrityError:
                        # Idempotent retry: never award a match twice.
                        existing = db.execute("SELECT kills,assists,shots,hits,damage,placement,won,xp_awarded FROM match_results WHERE match_id=? AND account_id=?", (match_id, account_id)).fetchone()
                        if existing is None or int(existing["kills"]) != kills or int(existing["assists"]) != assists or int(existing["shots"]) != shots or int(existing["hits"]) != hits or int(existing["damage"]) != damage or int(existing["placement"]) != placement or bool(existing["won"]) != won:
                            raise ValueError("conflicting_duplicate_match_result")
                        recorded.append({"account_id": account_id, "already_recorded": True, "xp_awarded": int(existing["xp_awarded"]), "won": won})
                        continue
                    db.execute("""UPDATE accounts SET
                        matches=matches+1, kills=kills+?, assists=assists+?, shots=shots+?, hits=hits+?, damage=damage+?, wins=wins+?, xp=xp+?,
                        level=1+CAST((xp+?)/1000 AS INTEGER)
                        WHERE account_id=? AND region=?""",
                        (kills, assists, shots, hits, damage, 1 if won else 0, xp_awarded, xp_awarded, account_id, self.region))
                    recorded.append({"account_id": account_id, "already_recorded": False, "xp_awarded": xp_awarded, "won": won})
        except ValueError as exc:
            return 409, {"error": "conflicting_match_result", "message": str(exc)}
        return 200, {"match_id": match_id, "region": self.region, "results": recorded}

    def grant_vehicle(self, account_id: str, vehicle_id: str, vehicle_type: str, source: str = "grant") -> tuple[int, dict]:
        if not VEHICLE_ID_RE.fullmatch(vehicle_id) or not VEHICLE_TYPE_RE.fullmatch(vehicle_type) or len(source) > 32:
            return 400, {"error": "invalid_vehicle_grant"}
        with self._db() as db:
            account = db.execute("SELECT account_id FROM accounts WHERE account_id=? AND region=?", (account_id, self.region)).fetchone()
            if account is None:
                return 404, {"error": "account_not_found"}
            existing = db.execute("SELECT account_id, vehicle_type FROM vehicle_ownership WHERE vehicle_id=?", (vehicle_id,)).fetchone()
            if existing:
                if existing["account_id"] == account_id and existing["vehicle_type"] == vehicle_type:
                    return 200, {"vehicle_id": vehicle_id, "already_owned": True}
                return 409, {"error": "vehicle_id_conflict"}
            db.execute("INSERT INTO vehicle_ownership(vehicle_id,account_id,vehicle_type,acquired_at,source) VALUES(?,?,?,?,?)",
                       (vehicle_id, account_id, vehicle_type, int(time.time()), source))
        return 201, {"vehicle_id": vehicle_id, "vehicle_type": vehicle_type, "already_owned": False}

    def owned_vehicles_from_token(self, token: str) -> tuple[int, dict]:
        status, profile_result = self.profile_from_token(token)
        if status != 200:
            return status, profile_result
        account_id = str(profile_result["profile"]["account_id"])
        with self._db() as db:
            rows = db.execute("""SELECT o.vehicle_id,o.vehicle_type,o.acquired_at,
                COALESCE(c.paint_id,'factory_white') AS paint_id,
                COALESCE(c.rim_finish_id,'factory') AS rim_finish_id,
                COALESCE(c.decal_id,'none') AS decal_id,
                COALESCE(c.revision,0) AS customization_revision
                FROM vehicle_ownership o LEFT JOIN vehicle_cosmetics c
                ON c.vehicle_id=o.vehicle_id AND c.account_id=o.account_id
                WHERE o.account_id=? ORDER BY o.acquired_at DESC,o.vehicle_id ASC LIMIT 128""", (account_id,)).fetchall()
        return 200, {"region": self.region, "vehicles": [dict(row) for row in rows]}

    def vehicle_cosmetics_from_token(self, token: str, vehicle_id: str) -> tuple[int, dict]:
        status, profile_result = self.profile_from_token(token)
        if status != 200:
            return status, profile_result
        account_id = str(profile_result["profile"]["account_id"])
        with self._db() as db:
            owned = db.execute("SELECT 1 FROM vehicle_ownership WHERE vehicle_id=? AND account_id=?", (vehicle_id, account_id)).fetchone()
            if owned is None:
                return 404, {"error": "vehicle_not_owned"}
            row = db.execute("SELECT paint_id,rim_finish_id,decal_id,revision,updated_at FROM vehicle_cosmetics WHERE vehicle_id=? AND account_id=?", (vehicle_id, account_id)).fetchone()
        cosmetics = dict(row) if row else {"paint_id": "factory_white", "rim_finish_id": "factory", "decal_id": "none", "revision": 0, "updated_at": 0}
        return 200, {"vehicle_id": vehicle_id, "customization": cosmetics}

    def save_vehicle_cosmetics_from_token(self, token: str, vehicle_id: str, paint_id: str, rim_finish_id: str, decal_id: str) -> tuple[int, dict]:
        status, profile_result = self.profile_from_token(token)
        if status != 200:
            return status, profile_result
        if not VEHICLE_ID_RE.fullmatch(vehicle_id) or paint_id not in VEHICLE_PAINTS or rim_finish_id not in VEHICLE_RIMS or decal_id not in VEHICLE_DECALS:
            return 400, {"error": "invalid_vehicle_cosmetics"}
        account_id = str(profile_result["profile"]["account_id"])
        now = int(time.time())
        with self._db() as db:
            owned = db.execute("SELECT 1 FROM vehicle_ownership WHERE vehicle_id=? AND account_id=?", (vehicle_id, account_id)).fetchone()
            if owned is None:
                return 404, {"error": "vehicle_not_owned"}
            db.execute("""INSERT INTO vehicle_cosmetics(account_id,vehicle_id,paint_id,rim_finish_id,decal_id,revision,updated_at)
                VALUES(?,?,?,?,?,1,?) ON CONFLICT(account_id,vehicle_id) DO UPDATE SET
                paint_id=excluded.paint_id,rim_finish_id=excluded.rim_finish_id,decal_id=excluded.decal_id,
                revision=vehicle_cosmetics.revision+1,updated_at=excluded.updated_at""",
                (account_id, vehicle_id, paint_id, rim_finish_id, decal_id, now))
            row = db.execute("SELECT revision,updated_at FROM vehicle_cosmetics WHERE account_id=? AND vehicle_id=?", (account_id, vehicle_id)).fetchone()
        return 200, {"vehicle_id": vehicle_id, "customization": {"paint_id": paint_id, "rim_finish_id": rim_finish_id, "decal_id": decal_id}, "revision": int(row["revision"]), "updated_at": int(row["updated_at"])}

    def leaderboard(self, metric: str = "wins", limit: int = 20, offset: int = 0) -> tuple[int, dict]:
        """Return a bounded, region-local public leaderboard; never expose account IDs."""
        allowed_metrics = {"wins", "kills", "assists", "damage", "xp", "matches"}
        if metric not in allowed_metrics:
            return 400, {"error": "invalid_leaderboard_metric", "allowed": sorted(allowed_metrics)}
        if not isinstance(limit, int) or not 1 <= limit <= 50 or not isinstance(offset, int) or not 0 <= offset <= 10000:
            return 400, {"error": "invalid_pagination", "message": "limit must be 1-50 and offset 0-10000."}
        with self._db() as db:
            rows = db.execute(
                f"SELECT username, region, level, xp, wins, kills, assists, shots, hits, damage, matches "
                f"FROM accounts WHERE region=? ORDER BY {metric} DESC, wins DESC, kills DESC, username_key ASC LIMIT ? OFFSET ?",
                (self.region, limit, offset),
            ).fetchall()
            total = int(db.execute("SELECT COUNT(*) FROM accounts WHERE region=?", (self.region,)).fetchone()[0])
        entries = []
        for row in rows:
            item = {key: row[key] for key in ("username", "region", "level", "xp", "wins", "kills", "assists", "shots", "hits", "damage", "matches")}
            item["accuracy_percent"] = round((row["hits"] / row["shots"] * 100.0), 1) if row["shots"] else 0.0
            entries.append(item)
        return 200, {"region": self.region, "metric": metric, "limit": limit, "offset": offset, "total": total, "entries": entries}

    def profile_from_token(self, token: str) -> tuple[int, dict]:
        try:
            header_part, payload_part, signature_part = token.split(".")
            unsigned = f"{header_part}.{payload_part}"
            supplied = base64.urlsafe_b64decode(signature_part + "=" * (-len(signature_part) % 4))
            expected = hmac.new(self.secret, unsigned.encode("ascii"), hashlib.sha256).digest()
            # Reject non-canonical base64url encodings as well as invalid MACs;
            # otherwise changing unused padding bits can decode to the same bytes.
            if b64url(supplied) != signature_part or not hmac.compare_digest(supplied, expected):
                raise ValueError("signature")
            payload = json.loads(base64.urlsafe_b64decode(payload_part + "=" * (-len(payload_part) % 4)))
            if payload.get("iss") != "fellague-world-auth" or payload.get("aud") != "fellague-world":
                raise ValueError("claims")
            if payload.get("region") != self.region or int(payload.get("exp", 0)) <= int(time.time()):
                raise ValueError("expired_or_wrong_region")
            with self._db() as db:
                row = db.execute("SELECT * FROM accounts WHERE account_id=?", (payload.get("sub", ""),)).fetchone()
            if row is None:
                raise ValueError("account")
            return 200, {"profile": self.public_profile(row)}
        except (ValueError, TypeError, KeyError, json.JSONDecodeError):
            return 401, {"error": "invalid_token", "message": "Session is invalid, expired or belongs to another region."}


class AuthHandler(BaseHTTPRequestHandler):
    store: AccountStore
    rate_log: dict[str, list[float]] = {}
    internal_api_key: str = ""

    def log_message(self, fmt: str, *args) -> None:
        print(f"[{self.log_date_time_string()}] {self.client_address[0]} {fmt % args}")

    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _limited(self) -> bool:
        now = time.time()
        ip = self.client_address[0]
        history = [stamp for stamp in self.rate_log.get(ip, []) if now - stamp < RATE_WINDOW_SECONDS]
        if len(history) >= RATE_MAX_REQUESTS:
            self.rate_log[ip] = history
            return True
        history.append(now)
        self.rate_log[ip] = history
        return False

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/health":
            try:
                with self.store._connect() as db:
                    db.execute("SELECT 1").fetchone()
                self._send(200, {"status": "ok", "database": "ok", "service": "fellague-auth", "region": self.store.region})
            except sqlite3.Error:
                self._send(503, {"status": "degraded", "database": "unavailable", "service": "fellague-auth", "region": self.store.region})
            return
        if path == "/v1/leaderboard":
            query = parse_qs(urlparse(self.path).query, keep_blank_values=True)
            try:
                metric = query.get("metric", ["wins"])[0]
                limit = int(query.get("limit", ["20"])[0])
                offset = int(query.get("offset", ["0"])[0])
            except (TypeError, ValueError):
                self._send(400, {"error": "invalid_pagination"})
                return
            status, result = self.store.leaderboard(metric, limit, offset)
            self._send(status, result)
            return
        if path == "/v1/vehicles":
            auth = self.headers.get("Authorization", "")
            if not auth.startswith("Bearer "):
                self._send(401, {"error": "missing_token"})
                return
            status, result = self.store.owned_vehicles_from_token(auth[7:].strip())
            self._send(status, result)
            return
        cosmetics_match = re.fullmatch(r"/v1/vehicles/([A-Za-z0-9_-]{3,96})/cosmetics", path)
        if cosmetics_match:
            auth = self.headers.get("Authorization", "")
            if not auth.startswith("Bearer "):
                self._send(401, {"error": "missing_token"})
                return
            status, result = self.store.vehicle_cosmetics_from_token(auth[7:].strip(), cosmetics_match.group(1))
            self._send(status, result)
            return
        if path == "/v1/profile":
            auth = self.headers.get("Authorization", "")
            if not auth.startswith("Bearer "):
                self._send(401, {"error": "missing_token"})
                return
            status, result = self.store.profile_from_token(auth[7:].strip())
            self._send(status, result)
            return
        self._send(404, {"error": "not_found"})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        # Internal match reports have their own shared-secret authorization and
        # should not consume the public login/register IP rate-limit budget.
        if path not in {"/internal/v1/match-result", "/internal/v1/vehicle-grant"} and self._limited():
            self._send(429, {"error": "rate_limited", "message": "Too many requests. Try again later."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 8192:
                self._send(413, {"error": "invalid_body_size"})
                return
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                raise ValueError("object required")
            username = str(body.get("username", ""))
            password = str(body.get("password", ""))
        except (ValueError, json.JSONDecodeError):
            self._send(400, {"error": "invalid_json"})
            return
        if path == "/internal/v1/vehicle-grant":
            supplied_key = self.headers.get("X-Fellague-Internal-Key", "")
            if not self.internal_api_key or not hmac.compare_digest(supplied_key, self.internal_api_key):
                self._send(403, {"error": "forbidden"})
                return
            status, result = self.store.grant_vehicle(str(body.get("account_id", "")), str(body.get("vehicle_id", "")), str(body.get("vehicle_type", "")), str(body.get("source", "grant")))
        elif path == "/v1/vehicles/cosmetics":
            auth = self.headers.get("Authorization", "")
            if not auth.startswith("Bearer "):
                self._send(401, {"error": "missing_token"})
                return
            status, result = self.store.save_vehicle_cosmetics_from_token(auth[7:].strip(), str(body.get("vehicle_id", "")), str(body.get("paint_id", "")), str(body.get("rim_finish_id", "")), str(body.get("decal_id", "")))
        elif path == "/v1/register":
            status, result = self.store.register(username, password)
        elif path == "/v1/login":
            status, result = self.store.login(username, password)
        elif path == "/internal/v1/match-result":
            supplied_key = self.headers.get("X-Fellague-Internal-Key", "")
            if not self.internal_api_key or not hmac.compare_digest(supplied_key, self.internal_api_key):
                self._send(403, {"error": "forbidden"})
                return
            match_id = str(body.get("match_id", ""))
            results = body.get("results", [])
            status, result = self.store.record_match_results(match_id, results)
        else:
            self._send(404, {"error": "not_found"})
            return
        self._send(status, result)


def main() -> None:
    parser = argparse.ArgumentParser(description="FELLAGUE WORLD regional account API")
    parser.add_argument("--region", required=True, help="Configured region ID (for example mena, europe, north_america)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--database", default="")
    args = parser.parse_args()
    if not args.region or len(args.region) > 32 or not all(ch.isalnum() or ch in "_-" for ch in args.region):
        raise SystemExit("--region must be a short alphanumeric region ID.")
    secret_text = os.environ.get("FELLAGUE_AUTH_SECRET", "")
    if len(secret_text.encode("utf-8")) < 32:
        raise SystemExit("FELLAGUE_AUTH_SECRET must be set to at least 32 random bytes.")
    internal_api_key = os.environ.get("FELLAGUE_INTERNAL_API_KEY", "")
    if len(internal_api_key.encode("utf-8")) < 32:
        raise SystemExit("FELLAGUE_INTERNAL_API_KEY must be set to at least 32 random bytes.")
    database = Path(args.database) if args.database else Path("data") / f"accounts_{args.region}.sqlite3"
    store = AccountStore(database, args.region, secret_text.encode("utf-8"))
    handler = type(f"{args.region.title()}AuthHandler", (AuthHandler,), {"store": store, "rate_log": {}, "internal_api_key": internal_api_key})
    server = ThreadingHTTPServer((args.host, args.port), handler)
    print(f"FELLAGUE AUTH {args.region.upper()} listening on {args.host}:{args.port}; DB={database}")
    server.serve_forever()


if __name__ == "__main__":
    main()
