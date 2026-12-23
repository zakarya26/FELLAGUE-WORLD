#!/usr/bin/env python3
"""Federated global leaderboard built from authenticated regional snapshots.

Regional services sign canonical snapshot payloads with region-specific HMAC
keys. The aggregator rejects stale/replayed snapshots and never publishes IDs.
"""
from __future__ import annotations
import hashlib
import hmac
import json
import re
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

REGION_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
SUBJECT_RE = re.compile(r"^[A-Za-z0-9_-]{16,80}$")
SQUAD_SUBJECT_RE = re.compile(r"^[A-Za-z0-9_-]{16,80}$")
SQUAD_METRICS = {"wins", "matches", "kills", "total_points"}
METRICS = {"wins", "kills", "assists", "damage", "xp", "matches"}
MAX_SNAPSHOT_AGE = 15 * 60
MAX_FUTURE_SKEW = 60
MAX_ENTRIES = 5000


def canonical_payload(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sign_snapshot(payload: dict, secret: bytes) -> str:
    if len(secret) < 32:
        raise ValueError("region_secret_must_be_at_least_32_bytes")
    return hmac.new(secret, canonical_payload(payload), hashlib.sha256).hexdigest()


class GlobalLeaderboard:
    def __init__(self, database_path: Path, region_secrets: dict[str, bytes], max_age: int = MAX_SNAPSHOT_AGE):
        if not region_secrets or any(not REGION_RE.fullmatch(r) or len(k) < 32 for r, k in region_secrets.items()):
            raise ValueError("valid_region_secrets_required")
        self.database_path = Path(database_path)
        self.region_secrets = dict(region_secrets)
        self.max_age = max(60, min(int(max_age), 86400))
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS regional_leaderboard_snapshots (
                region TEXT PRIMARY KEY, generated_at INTEGER NOT NULL,
                payload_json TEXT NOT NULL, signature TEXT NOT NULL, received_at INTEGER NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS regional_squad_leaderboard_snapshots (
                region TEXT PRIMARY KEY, generated_at INTEGER NOT NULL,
                payload_json TEXT NOT NULL, signature TEXT NOT NULL, received_at INTEGER NOT NULL
            )""")

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.database_path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def submit_snapshot(self, payload: dict, signature: str, now: int | None = None) -> tuple[int, dict]:
        now = int(time.time()) if now is None else int(now)
        if not isinstance(payload, dict):
            return 400, {"error": "invalid_snapshot"}
        region = payload.get("region")
        generated_at = payload.get("generated_at")
        entries = payload.get("entries")
        if not isinstance(region, str) or region not in self.region_secrets:
            return 403, {"error": "unknown_region"}
        if type(generated_at) is not int or generated_at > now + MAX_FUTURE_SKEW or generated_at < now - self.max_age:
            return 400, {"error": "snapshot_timestamp_out_of_range"}
        if not isinstance(entries, list) or len(entries) > MAX_ENTRIES:
            return 400, {"error": "invalid_snapshot_entries"}
        expected = sign_snapshot(payload, self.region_secrets[region])
        if not isinstance(signature, str) or not hmac.compare_digest(expected, signature):
            return 403, {"error": "invalid_snapshot_signature"}
        seen: set[str] = set()
        normalized = []
        for item in entries:
            if not isinstance(item, dict):
                return 400, {"error": "invalid_snapshot_entry"}
            subject, username, item_region = item.get("global_subject"), item.get("username"), item.get("region")
            if not isinstance(subject, str) or not SUBJECT_RE.fullmatch(subject) or subject in seen:
                return 400, {"error": "invalid_or_duplicate_global_subject"}
            if not isinstance(username, str) or not username.strip() or len(username) > 24 or item_region != region:
                return 400, {"error": "invalid_snapshot_entry"}
            row = {"global_subject": subject, "username": username.strip(), "region": region}
            for metric in METRICS:
                value = item.get(metric)
                if type(value) is not int or not 0 <= value <= 2_000_000_000:
                    return 400, {"error": "invalid_snapshot_metric", "metric": metric}
                row[metric] = value
            shots, hits = item.get("shots", 0), item.get("hits", 0)
            if type(shots) is not int or type(hits) is not int or not 0 <= hits <= shots <= 2_000_000_000:
                return 400, {"error": "invalid_snapshot_accuracy"}
            row["shots"], row["hits"] = shots, hits
            seen.add(subject)
            normalized.append(row)
        clean_payload = {"region": region, "generated_at": generated_at, "entries": normalized}
        encoded = canonical_payload(clean_payload).decode("utf-8")
        with self._db() as db:
            old = db.execute("SELECT generated_at FROM regional_leaderboard_snapshots WHERE region=?", (region,)).fetchone()
            if old and generated_at <= old["generated_at"]:
                return 409, {"error": "stale_or_replayed_snapshot"}
            db.execute("INSERT INTO regional_leaderboard_snapshots(region,generated_at,payload_json,signature,received_at) VALUES(?,?,?,?,?) ON CONFLICT(region) DO UPDATE SET generated_at=excluded.generated_at,payload_json=excluded.payload_json,signature=excluded.signature,received_at=excluded.received_at",
                       (region, generated_at, encoded, signature, now))
        return 200, {"accepted": True, "region": region, "entries": len(normalized), "generated_at": generated_at}

    def submit_squad_snapshot(self, payload: dict, signature: str, now: int | None = None) -> tuple[int, dict]:
        """Accept an authenticated regional squad snapshot with replay protection."""
        now = int(time.time()) if now is None else int(now)
        if not isinstance(payload, dict):
            return 400, {"error": "invalid_squad_snapshot"}
        region, generated_at, squads = payload.get("region"), payload.get("generated_at"), payload.get("squads")
        if not isinstance(region, str) or region not in self.region_secrets:
            return 403, {"error": "unknown_region"}
        if type(generated_at) is not int or generated_at > now + MAX_FUTURE_SKEW or generated_at < now - self.max_age:
            return 400, {"error": "squad_snapshot_timestamp_out_of_range"}
        if not isinstance(squads, list) or len(squads) > 1000:
            return 400, {"error": "invalid_squad_snapshot_entries"}
        expected = sign_snapshot(payload, self.region_secrets[region])
        if not isinstance(signature, str) or not hmac.compare_digest(expected, signature):
            return 403, {"error": "invalid_squad_snapshot_signature"}
        seen: set[str] = set()
        seen_members_global: set[str] = set()
        normalized = []
        for squad in squads:
            if not isinstance(squad, dict):
                return 400, {"error": "invalid_squad_entry"}
            subject, name = squad.get("global_squad_subject"), squad.get("squad_name")
            if not isinstance(subject, str) or not SQUAD_SUBJECT_RE.fullmatch(subject) or subject in seen:
                return 400, {"error": "invalid_or_duplicate_squad_subject"}
            if not isinstance(name, str) or not name.strip() or len(name.strip()) > 32 or squad.get("region") != region:
                return 400, {"error": "invalid_squad_entry"}
            row = {"global_squad_subject": subject, "squad_name": name.strip(), "region": region}
            for metric in SQUAD_METRICS:
                value = squad.get(metric)
                if type(value) is not int or not 0 <= value <= 2_000_000_000:
                    return 400, {"error": "invalid_squad_metric", "metric": metric}
                row[metric] = value
            roster = squad.get("roster", [])
            if not isinstance(roster, list) or len(roster) > 4:
                return 400, {"error": "invalid_squad_roster"}
            roster_seen: set[str] = set()
            clean_roster = []
            for member in roster:
                if not isinstance(member, dict):
                    return 400, {"error": "invalid_squad_roster_member"}
                member_subject, username = member.get("global_subject"), member.get("username")
                if (not isinstance(member_subject, str) or not SUBJECT_RE.fullmatch(member_subject)
                        or member_subject in roster_seen or member_subject in seen_members_global):
                    return 400, {"error": "invalid_or_duplicate_squad_member"}
                if not isinstance(username, str) or not username.strip() or len(username.strip()) > 24:
                    return 400, {"error": "invalid_squad_roster_member"}
                clean_member = {"username": username.strip()}
                for metric in ("kills", "assists", "damage"):
                    value = member.get(metric, 0)
                    if type(value) is not int or not 0 <= value <= 2_000_000_000:
                        return 400, {"error": "invalid_squad_member_metric", "metric": metric}
                    clean_member[metric] = value
                roster_seen.add(member_subject)
                seen_members_global.add(member_subject)
                clean_roster.append(clean_member)
            row["roster"] = clean_roster
            seen.add(subject)
            normalized.append(row)
        clean_payload = {"region": region, "generated_at": generated_at, "squads": normalized}
        encoded = canonical_payload(clean_payload).decode("utf-8")
        with self._db() as db:
            old = db.execute("SELECT generated_at FROM regional_squad_leaderboard_snapshots WHERE region=?", (region,)).fetchone()
            if old and generated_at <= old["generated_at"]:
                return 409, {"error": "stale_or_replayed_squad_snapshot"}
            db.execute("INSERT INTO regional_squad_leaderboard_snapshots(region,generated_at,payload_json,signature,received_at) VALUES(?,?,?,?,?) ON CONFLICT(region) DO UPDATE SET generated_at=excluded.generated_at,payload_json=excluded.payload_json,signature=excluded.signature,received_at=excluded.received_at",
                       (region, generated_at, encoded, signature, now))
        return 200, {"accepted": True, "region": region, "squads": len(normalized), "generated_at": generated_at}

    def squad_leaderboard(self, metric: str = "wins", limit: int = 20, offset: int = 0, now: int | None = None) -> tuple[int, dict]:
        now = int(time.time()) if now is None else int(now)
        if metric not in SQUAD_METRICS:
            return 400, {"error": "invalid_squad_leaderboard_metric", "allowed": sorted(SQUAD_METRICS)}
        if type(limit) is not int or not 1 <= limit <= 50 or type(offset) is not int or not 0 <= offset <= 10000:
            return 400, {"error": "invalid_pagination"}
        with self._db() as db:
            snapshots = db.execute("SELECT region,generated_at,payload_json FROM regional_squad_leaderboard_snapshots WHERE generated_at>=? AND generated_at<=? ORDER BY region", (now-self.max_age, now+MAX_FUTURE_SKEW)).fetchall()
        by_subject: dict[str, tuple[int, str, dict]] = {}
        for snap in snapshots:
            try:
                payload = json.loads(snap["payload_json"])
            except (TypeError, json.JSONDecodeError):
                continue
            for item in payload.get("squads", []):
                subject = item["global_squad_subject"]
                candidate = (int(snap["generated_at"]), snap["region"], item)
                current = by_subject.get(subject)
                if current is None or candidate[:2] > current[:2]:
                    by_subject[subject] = candidate
        entries = []
        for _, _, item in by_subject.values():
            entries.append({k: item[k] for k in ("squad_name", "region", "wins", "matches", "kills", "total_points", "roster")})
        entries.sort(key=lambda row: (-row[metric], -row["wins"], -row["total_points"], row["squad_name"].casefold(), row["region"]))
        included = sorted(s["region"] for s in snapshots)
        return 200, {"scope": "global_squads", "metric": metric, "limit": limit, "offset": offset,
                     "total": len(entries), "regions_included": included,
                     "stale_regions_excluded": sorted(set(self.region_secrets) - set(included)),
                     "entries": entries[offset:offset+limit]}

    def leaderboard(self, metric: str = "wins", limit: int = 20, offset: int = 0, now: int | None = None) -> tuple[int, dict]:
        now = int(time.time()) if now is None else int(now)
        if metric not in METRICS:
            return 400, {"error": "invalid_leaderboard_metric", "allowed": sorted(METRICS)}
        if type(limit) is not int or not 1 <= limit <= 50 or type(offset) is not int or not 0 <= offset <= 10000:
            return 400, {"error": "invalid_pagination"}
        with self._db() as db:
            snapshots = db.execute("SELECT region,generated_at,payload_json FROM regional_leaderboard_snapshots WHERE generated_at>=? AND generated_at<=? ORDER BY region", (now-self.max_age, now+MAX_FUTURE_SKEW)).fetchall()
        # A global identity may appear in multiple regions during migration. Keep
        # its newest authoritative regional row; ties resolve by region name.
        by_subject: dict[str, tuple[int, str, dict]] = {}
        for snap in snapshots:
            try:
                payload = json.loads(snap["payload_json"])
            except (TypeError, json.JSONDecodeError):
                continue
            for item in payload.get("entries", []):
                subject = item["global_subject"]
                candidate = (int(snap["generated_at"]), snap["region"], item)
                current = by_subject.get(subject)
                if current is None or candidate[:2] > current[:2]:
                    by_subject[subject] = candidate
        entries = []
        for _, _, item in by_subject.values():
            public = {k: item[k] for k in ("username", "region", "wins", "kills", "assists", "damage", "xp", "matches")}
            public["accuracy_percent"] = round(item["hits"] / item["shots"] * 100.0, 1) if item["shots"] else 0.0
            entries.append(public)
        entries.sort(key=lambda row: (-row[metric], -row["wins"], -row["kills"], row["username"].casefold(), row["region"]))
        return 200, {"scope": "global", "metric": metric, "limit": limit, "offset": offset,
                     "total": len(entries), "regions_included": sorted(s["region"] for s in snapshots),
                     "stale_regions_excluded": sorted(set(self.region_secrets) - {s["region"] for s in snapshots}),
                     "entries": entries[offset:offset+limit]}

# Optional standalone HTTP surface. Deploy behind HTTPS and restrict the
# internal snapshot route to regional-service egress networks.
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
import argparse
import os


class GlobalLeaderboardHandler(BaseHTTPRequestHandler):
    store: GlobalLeaderboard

    def log_message(self, fmt: str, *args) -> None:
        print(f"[global-board] {self.client_address[0]} {fmt % args}")

    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        is_squad = parsed.path == "/v1/global-squad-leaderboard"
        if parsed.path not in ("/v1/global-leaderboard", "/v1/global-squad-leaderboard"):
            self._send(404, {"error": "not_found"})
            return
        query = parse_qs(parsed.query, keep_blank_values=True)
        try:
            metric = query.get("metric", ["wins"])[0]
            limit = int(query.get("limit", ["20"])[0])
            offset = int(query.get("offset", ["0"])[0])
        except (TypeError, ValueError):
            self._send(400, {"error": "invalid_pagination"})
            return
        status, result = (self.store.squad_leaderboard(metric, limit, offset) if is_squad
                          else self.store.leaderboard(metric, limit, offset))
        self._send(status, result)

    def do_POST(self) -> None:
        route = urlparse(self.path).path
        if route not in ("/internal/v1/region-snapshot", "/internal/v1/region-squad-snapshot"):
            self._send(404, {"error": "not_found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 8 * 1024 * 1024:
                self._send(413, {"error": "invalid_body_size"})
                return
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                raise ValueError("object_required")
        except (ValueError, json.JSONDecodeError):
            self._send(400, {"error": "invalid_json"})
            return
        signature = self.headers.get("X-Fellague-Region-Signature", "")
        status, result = (self.store.submit_squad_snapshot(body.get("payload"), signature) if route.endswith("region-squad-snapshot")
                          else self.store.submit_snapshot(body.get("payload"), signature))
        self._send(status, result)


def main() -> None:
    parser = argparse.ArgumentParser(description="FELLAGUE WORLD global leaderboard federation API")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8090)
    parser.add_argument("--database", default="data/global_leaderboard.sqlite3")
    args = parser.parse_args()
    try:
        raw_keys = json.loads(os.environ.get("FELLAGUE_REGION_LEADERBOARD_KEYS", "{}"))
        region_keys = {str(region): str(secret).encode("utf-8") for region, secret in raw_keys.items()}
    except (TypeError, json.JSONDecodeError, AttributeError):
        raise SystemExit("FELLAGUE_REGION_LEADERBOARD_KEYS must be a JSON object of region-to-secret values.")
    if not region_keys or any(len(secret) < 32 for secret in region_keys.values()):
        raise SystemExit("Configure at least one region key with 32+ random bytes.")
    store = GlobalLeaderboard(Path(args.database), region_keys)
    handler = type("FellagueGlobalLeaderboardHandler", (GlobalLeaderboardHandler,), {"store": store})
    server = ThreadingHTTPServer((args.host, args.port), handler)
    print(f"FELLAGUE GLOBAL LEADERBOARD listening on {args.host}:{args.port}; DB={args.database}")
    server.serve_forever()


if __name__ == "__main__":
    main()
