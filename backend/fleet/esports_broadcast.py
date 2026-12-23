#!/usr/bin/env python3
"""Authenticated, delayed public broadcast metadata for spectator matches.

This service deliberately publishes commentary and public scoreboard data only.
It never accepts actor coordinates, hidden inventory, private identifiers, or
client-authored match results. Writes are intended for a trusted API gateway.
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

MATCH_RE = re.compile(r"^[A-Za-z0-9_-]{8,80}$")
PUBLIC_ID_RE = re.compile(r"^[A-Za-z0-9_-]{4,40}$")
MAX_EVENT_BYTES = 8192
MAX_TEXT = 500
MAX_DELAY_SECONDS = 600
ZERO_HASH = "0" * 64


def canonical_payload(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sign_broadcast_payload(payload: dict, secret: bytes) -> str:
    if not isinstance(secret, bytes) or len(secret) < 32:
        raise ValueError("broadcast_secret_must_be_at_least_32_bytes")
    return hmac.new(secret, canonical_payload(payload), hashlib.sha256).hexdigest()


class EsportsBroadcastService:
    """Append-only broadcast feed tied to an existing spectator match."""
    def __init__(self, database_path: Path, match_server_secret: bytes, spectator_delay_seconds: int = 30,
                 control_room_service=None):
        if not isinstance(match_server_secret, bytes) or len(match_server_secret) < 32:
            raise ValueError("broadcast_secret_must_be_at_least_32_bytes")
        if isinstance(spectator_delay_seconds, bool) or not isinstance(spectator_delay_seconds, int) or not 0 <= spectator_delay_seconds <= MAX_DELAY_SECONDS:
            raise ValueError("invalid_broadcast_delay")
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.secret = match_server_secret
        self.delay = spectator_delay_seconds
        # Optional dependency keeps older deployments compatible. Production
        # gateways should provide the control-room service so operator switches
        # are enforced at the final trusted publishing boundary.
        self.control_room_service = control_room_service
        with self._db() as db:
            db.executescript("""
              CREATE TABLE IF NOT EXISTS broadcast_heads(
                match_id TEXT PRIMARY KEY, last_sequence INTEGER NOT NULL DEFAULT -1,
                last_hash TEXT NOT NULL DEFAULT '0000000000000000000000000000000000000000000000000000000000000000');
              CREATE TABLE IF NOT EXISTS broadcast_events(
                match_id TEXT NOT NULL, sequence INTEGER NOT NULL, captured_at INTEGER NOT NULL,
                kind TEXT NOT NULL, data_json TEXT NOT NULL, payload_hash TEXT NOT NULL,
                previous_hash TEXT NOT NULL, PRIMARY KEY(match_id,sequence));
              CREATE INDEX IF NOT EXISTS idx_broadcast_public_feed
                ON broadcast_events(match_id,captured_at,sequence);
            """)

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.database_path, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _clean_text(value, maximum=MAX_TEXT):
        if not isinstance(value, str):
            return None
        value = " ".join(value.split())
        if not value or len(value) > maximum or any(ord(ch) < 32 for ch in value):
            return None
        return value

    def _validate_public_data(self, kind, data):
        if not isinstance(data, dict):
            return None
        if kind == "commentary":
            if set(data) != {"caster", "language", "text"}:
                return None
            caster = self._clean_text(data["caster"], 48)
            language = data["language"]
            text = self._clean_text(data["text"], MAX_TEXT)
            if not caster or language not in ("ar", "en", "fr", "es") or not text:
                return None
            return {"caster": caster, "language": language, "text": text}
        if kind == "scoreboard":
            if set(data) != {"teams"} or not isinstance(data["teams"], list) or not 1 <= len(data["teams"]) <= 32:
                return None
            teams = []
            seen_teams = set()
            for team in data["teams"]:
                if not isinstance(team, dict) or set(team) != {"team_id", "team_name", "score", "players"}:
                    return None
                tid = team["team_id"]
                name = self._clean_text(team["team_name"], 48)
                score = team["score"]
                players = team["players"]
                if not isinstance(tid, str) or not PUBLIC_ID_RE.fullmatch(tid) or tid in seen_teams:
                    return None
                if not name or isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 1000000:
                    return None
                if not isinstance(players, list) or len(players) > 4:
                    return None
                seen_teams.add(tid)
                clean_players = []
                seen_players = set()
                for player in players:
                    if not isinstance(player, dict) or set(player) != {"public_id", "display_name", "kills", "assists", "alive"}:
                        return None
                    pid = player["public_id"]
                    display = self._clean_text(player["display_name"], 32)
                    if not isinstance(pid, str) or not PUBLIC_ID_RE.fullmatch(pid) or pid in seen_players or not display:
                        return None
                    if any(isinstance(player[k], bool) or not isinstance(player[k], int) or not 0 <= player[k] <= 9999 for k in ("kills", "assists")) or not isinstance(player["alive"], bool):
                        return None
                    seen_players.add(pid)
                    clean_players.append({"public_id": pid, "display_name": display, "kills": player["kills"], "assists": player["assists"], "alive": player["alive"]})
                teams.append({"team_id": tid, "team_name": name, "score": score, "players": clean_players})
            return {"teams": teams}
        if kind == "highlight":
            if set(data) != {"label", "team_name", "public_actor_id"}:
                return None
            label = self._clean_text(data["label"], 80)
            team = self._clean_text(data["team_name"], 48)
            actor = data["public_actor_id"]
            if not label or not team or not isinstance(actor, str) or not PUBLIC_ID_RE.fullmatch(actor):
                return None
            return {"label": label, "team_name": team, "public_actor_id": actor}
        if kind == "status":
            if set(data) != {"label", "round"}:
                return None
            label = self._clean_text(data["label"], 80)
            rnd = data["round"]
            if not label or isinstance(rnd, bool) or not isinstance(rnd, int) or not 0 <= rnd <= 99:
                return None
            return {"label": label, "round": rnd}
        return None

    def publish_event(self, payload: dict, signature: str):
        required = {"match_id", "sequence", "captured_at", "kind", "data"}
        if not isinstance(payload, dict) or set(payload) != required:
            return 400, {"error": "invalid_broadcast_payload"}
        mid, seq, stamp, kind = payload["match_id"], payload["sequence"], payload["captured_at"], payload["kind"]
        if not isinstance(mid, str) or not MATCH_RE.fullmatch(mid):
            return 400, {"error": "invalid_match_id"}
        if isinstance(seq, bool) or not isinstance(seq, int) or seq < 0 or isinstance(stamp, bool) or not isinstance(stamp, int) or stamp < 0:
            return 400, {"error": "invalid_sequence_or_timestamp"}
        try:
            signed_raw = canonical_payload(payload)
        except (TypeError, ValueError):
            return 400, {"error": "non_json_broadcast_payload"}
        if len(signed_raw) > MAX_EVENT_BYTES:
            return 413, {"error": "broadcast_event_too_large"}
        if not isinstance(signature, str) or not hmac.compare_digest(sign_broadcast_payload(payload, self.secret), signature):
            return 403, {"error": "invalid_match_server_signature"}
        clean_data = self._validate_public_data(kind, payload["data"])
        if clean_data is None:
            return 400, {"error": "invalid_or_non_public_broadcast_data"}
        if self.control_room_service is not None and kind in ("commentary", "highlight"):
            control_code, controls = self.control_room_service.get_state(mid)
            if control_code != 200:
                return 503, {"error": "broadcast_control_state_unavailable"}
            enabled_key = "commentary_enabled" if kind == "commentary" else "highlights_enabled"
            if not controls[enabled_key]:
                return 409, {"error": f"{kind}_disabled_by_control_room"}
        clean_payload = {"match_id": mid, "sequence": seq, "captured_at": stamp, "kind": kind, "data": clean_data}
        raw = canonical_payload(clean_payload)
        digest = hashlib.sha256(raw).hexdigest()
        with self._db() as db:
            match = db.execute("SELECT status,created_at FROM spectator_matches WHERE match_id=?", (mid,)).fetchone()
            if not match:
                return 404, {"error": "match_not_registered"}
            if match["status"] != "live":
                return 409, {"error": "match_not_live"}
            if stamp < match["created_at"]:
                return 400, {"error": "event_before_match_start"}
            db.execute("INSERT OR IGNORE INTO broadcast_heads(match_id) VALUES(?)", (mid,))
            head = db.execute("SELECT last_sequence,last_hash FROM broadcast_heads WHERE match_id=?", (mid,)).fetchone()
            if seq <= head["last_sequence"]:
                return 409, {"error": "stale_or_duplicate_sequence"}
            if seq != head["last_sequence"] + 1:
                return 409, {"error": "sequence_gap"}
            previous_event = db.execute("SELECT captured_at FROM broadcast_events WHERE match_id=? ORDER BY sequence DESC LIMIT 1", (mid,)).fetchone()
            if previous_event is not None and stamp < previous_event["captured_at"]:
                return 409, {"error": "broadcast_timestamp_regression"}
            previous = head["last_hash"]
            db.execute("INSERT INTO broadcast_events(match_id,sequence,captured_at,kind,data_json,payload_hash,previous_hash) VALUES(?,?,?,?,?,?,?)", (mid, seq, stamp, kind, json.dumps(clean_data, sort_keys=True, separators=(",", ":"), ensure_ascii=False), digest, previous))
            db.execute("UPDATE broadcast_heads SET last_sequence=?,last_hash=? WHERE match_id=?", (seq, digest, mid))
        return 201, {"match_id": mid, "sequence": seq, "payload_hash": digest}

    def get_public_feed(self, match_id: str, now: int | None = None, after_sequence: int = -1, limit: int = 30, language: str | None = None):
        now = int(time.time()) if now is None else now
        if not isinstance(match_id, str) or not MATCH_RE.fullmatch(match_id):
            return 400, {"error": "invalid_match_id"}
        if any(isinstance(v, bool) or not isinstance(v, int) for v in (now, after_sequence, limit)) or now < 0 or after_sequence < -1 or not 1 <= limit <= 100:
            return 400, {"error": "invalid_broadcast_cursor"}
        if language is not None and language not in ("ar", "en", "fr", "es"):
            return 400, {"error": "unsupported_broadcast_language"}
        with self._db() as db:
            match = db.execute("SELECT status FROM spectator_matches WHERE match_id=?", (match_id,)).fetchone()
            if not match:
                return 404, {"error": "match_not_found"}
            cutoff = now if match["status"] == "completed" else now - self.delay
            # Scan a bounded page first, then apply language preference to commentary.
            # The cursor advances across filtered events too, avoiding repeated scans.
            rows = db.execute("SELECT sequence,captured_at,kind,data_json,payload_hash FROM broadcast_events WHERE match_id=? AND sequence>? AND captured_at<=? ORDER BY sequence LIMIT ?", (match_id, after_sequence, cutoff, limit)).fetchall()
        events = []
        for row in rows:
            data = json.loads(row["data_json"])
            if language is not None and row["kind"] == "commentary" and data.get("language") != language:
                continue
            events.append({"sequence": row["sequence"], "captured_at": row["captured_at"], "kind": row["kind"], "data": data, "hash": row["payload_hash"]})
        return 200, {"match_id": match_id, "status": match["status"], "delay_seconds": 0 if match["status"] == "completed" else self.delay,
                     "language": language or "all", "events": events,
                     "next_sequence": rows[-1]["sequence"] if rows else after_sequence}

    def get_broadcast_health(self, match_id: str):
        """Return read-only operational diagnostics without exposing private match state."""
        if not isinstance(match_id, str) or not MATCH_RE.fullmatch(match_id):
            return 400, {"error": "invalid_match_id"}
        with self._db() as db:
            match = db.execute("SELECT status FROM spectator_matches WHERE match_id=?", (match_id,)).fetchone()
            if match is None:
                return 404, {"error": "match_not_found"}
            head = db.execute("SELECT last_sequence,last_hash FROM broadcast_heads WHERE match_id=?", (match_id,)).fetchone()
            counts = db.execute("SELECT kind,COUNT(*) AS total FROM broadcast_events WHERE match_id=? GROUP BY kind", (match_id,)).fetchall()
            latest = db.execute("SELECT sequence,captured_at FROM broadcast_events WHERE match_id=? ORDER BY sequence DESC LIMIT 1", (match_id,)).fetchone()
        valid, reason = self.verify_chain(match_id) if head is not None else (True, "empty")
        totals = {row["kind"]: row["total"] for row in counts}
        return 200, {
            "match_id": match_id,
            "match_status": match["status"],
            "chain_valid": valid,
            "chain_status": reason,
            "last_sequence": head["last_sequence"] if head is not None else -1,
            "event_count": sum(totals.values()),
            "event_counts": totals,
            "latest_event": ({"sequence": latest["sequence"], "captured_at": latest["captured_at"]} if latest else None),
            "configured_delay_seconds": self.delay if match["status"] == "live" else 0,
        }

    def verify_chain(self, match_id: str):
        with self._db() as db:
            rows = db.execute("SELECT sequence,captured_at,kind,data_json,payload_hash,previous_hash FROM broadcast_events WHERE match_id=? ORDER BY sequence", (match_id,)).fetchall()
            head = db.execute("SELECT last_sequence,last_hash FROM broadcast_heads WHERE match_id=?", (match_id,)).fetchone()
        if head is None:
            return False, "broadcast_not_found"
        previous, expected = ZERO_HASH, 0
        for row in rows:
            payload = {"match_id": match_id, "sequence": row["sequence"], "captured_at": row["captured_at"], "kind": row["kind"], "data": json.loads(row["data_json"])}
            digest = hashlib.sha256(canonical_payload(payload)).hexdigest()
            if row["sequence"] != expected or row["previous_hash"] != previous or row["payload_hash"] != digest:
                return False, "broadcast_chain_corrupt"
            previous, expected = digest, expected + 1
        if head["last_sequence"] != expected - 1 or head["last_hash"] != previous:
            return False, "broadcast_head_mismatch"
        return True, "ok"
