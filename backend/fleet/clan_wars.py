#!/usr/bin/env python3
"""Server-authoritative global clan-war scheduling and result accounting.

Only authenticated clan leaders may challenge/accept. Match results must be
signed by a trusted match-server integration; never accept client-reported scores.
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

CLAN_ID_RE = re.compile(r"^clan_[a-f0-9]{24}$")
WAR_ID_RE = re.compile(r"^war_[a-f0-9]{24}$")
MATCH_ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,80}$")
MAX_MATCHES_PER_WAR = 100


def canonical_payload(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sign_match_result(payload: dict, secret: bytes) -> str:
    if len(secret) < 32:
        raise ValueError("match_server_secret_must_be_at_least_32_bytes")
    return hmac.new(secret, canonical_payload(payload), hashlib.sha256).hexdigest()


class ClanWarsService:
    def __init__(self, database_path: Path, match_server_secret: bytes):
        if not isinstance(match_server_secret, bytes) or len(match_server_secret) < 32:
            raise ValueError("match_server_secret_must_be_at_least_32_bytes")
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.secret = match_server_secret
        with self._db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS clan_wars (
                    war_id TEXT PRIMARY KEY, challenger_clan TEXT NOT NULL,
                    opponent_clan TEXT NOT NULL, status TEXT NOT NULL
                      CHECK(status IN ('pending','accepted','completed','cancelled')),
                    created_by TEXT NOT NULL, created_at INTEGER NOT NULL,
                    accepted_at INTEGER, completed_at INTEGER,
                    FOREIGN KEY(challenger_clan) REFERENCES clans(clan_id) ON DELETE CASCADE,
                    FOREIGN KEY(opponent_clan) REFERENCES clans(clan_id) ON DELETE CASCADE);
                CREATE INDEX IF NOT EXISTS idx_clan_wars_status ON clan_wars(status, created_at);
                CREATE TABLE IF NOT EXISTS clan_war_results (
                    match_id TEXT PRIMARY KEY, war_id TEXT NOT NULL,
                    winner_clan TEXT, challenger_score INTEGER NOT NULL,
                    opponent_score INTEGER NOT NULL, played_at INTEGER NOT NULL,
                    FOREIGN KEY(war_id) REFERENCES clan_wars(war_id) ON DELETE CASCADE);
                CREATE TABLE IF NOT EXISTS clan_war_standings (
                    clan_id TEXT PRIMARY KEY, points INTEGER NOT NULL DEFAULT 0,
                    wins INTEGER NOT NULL DEFAULT 0, draws INTEGER NOT NULL DEFAULT 0,
                    losses INTEGER NOT NULL DEFAULT 0, matches INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY(clan_id) REFERENCES clans(clan_id) ON DELETE CASCADE);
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
    def _leader(db, account_id: str, clan_id: str) -> bool:
        row = db.execute("SELECT role FROM clan_members WHERE account_id=? AND clan_id=?", (account_id, clan_id)).fetchone()
        return bool(row and row["role"] == "leader")

    def create_challenge(self, actor_id: str, challenger_clan: str, opponent_clan: str, now: int | None = None):
        now = int(time.time()) if now is None else int(now)
        if not isinstance(actor_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{8,80}", actor_id):
            return 400, {"error": "invalid_account_id"}
        if not CLAN_ID_RE.fullmatch(str(challenger_clan)) or not CLAN_ID_RE.fullmatch(str(opponent_clan)) or challenger_clan == opponent_clan:
            return 400, {"error": "invalid_clan_pair"}
        war_id = "war_" + __import__("secrets").token_hex(12)
        with self._db() as db:
            if not self._leader(db, actor_id, challenger_clan):
                return 403, {"error": "challenger_leader_required"}
            if not db.execute("SELECT 1 FROM clans WHERE clan_id=?", (opponent_clan,)).fetchone():
                return 404, {"error": "opponent_clan_not_found"}
            active = db.execute("""SELECT 1 FROM clan_wars WHERE status IN ('pending','accepted')
                AND ((challenger_clan IN (?,?) AND opponent_clan IN (?,?))) LIMIT 1""",
                (challenger_clan, opponent_clan, challenger_clan, opponent_clan)).fetchone()
            if active:
                return 409, {"error": "active_war_between_clans"}
            db.execute("INSERT INTO clan_wars(war_id,challenger_clan,opponent_clan,status,created_by,created_at) VALUES(?,?,?,'pending',?,?)",
                       (war_id, challenger_clan, opponent_clan, actor_id, now))
        return 201, {"war_id": war_id, "status": "pending"}

    def accept_challenge(self, actor_id: str, war_id: str, now: int | None = None):
        now = int(time.time()) if now is None else int(now)
        with self._db() as db:
            war = db.execute("SELECT * FROM clan_wars WHERE war_id=?", (war_id,)).fetchone()
            if not war: return 404, {"error": "war_not_found"}
            if not self._leader(db, actor_id, war["opponent_clan"]): return 403, {"error": "opponent_leader_required"}
            if war["status"] != "pending": return 409, {"error": "war_not_pending"}
            db.execute("UPDATE clan_wars SET status='accepted',accepted_at=? WHERE war_id=? AND status='pending'", (now, war_id))
        return 200, {"war_id": war_id, "status": "accepted"}

    def cancel_challenge(self, actor_id: str, war_id: str):
        with self._db() as db:
            war = db.execute("SELECT * FROM clan_wars WHERE war_id=?", (war_id,)).fetchone()
            if not war: return 404, {"error": "war_not_found"}
            if not (self._leader(db, actor_id, war["challenger_clan"]) or self._leader(db, actor_id, war["opponent_clan"])):
                return 403, {"error": "clan_leader_required"}
            if war["status"] not in ("pending", "accepted"): return 409, {"error": "war_not_active"}
            db.execute("UPDATE clan_wars SET status='cancelled' WHERE war_id=?", (war_id,))
        return 200, {"war_id": war_id, "status": "cancelled"}

    def record_match_result(self, payload: dict, signature: str):
        required = {"match_id", "war_id", "challenger_score", "opponent_score", "played_at"}
        if not isinstance(payload, dict) or set(payload) != required:
            return 400, {"error": "invalid_result_payload"}
        match_id, war_id = payload["match_id"], payload["war_id"]
        a, b, played_at = payload["challenger_score"], payload["opponent_score"], payload["played_at"]
        if not isinstance(match_id, str) or not MATCH_ID_RE.fullmatch(match_id) or not isinstance(war_id, str) or not WAR_ID_RE.fullmatch(war_id):
            return 400, {"error": "invalid_match_or_war_id"}
        if any(isinstance(x, bool) or not isinstance(x, int) or x < 0 or x > 10000 for x in (a, b)) or isinstance(played_at, bool) or not isinstance(played_at, int) or played_at < 0:
            return 400, {"error": "invalid_score_or_timestamp"}
        expected = sign_match_result(payload, self.secret)
        if not isinstance(signature, str) or not hmac.compare_digest(expected, signature):
            return 403, {"error": "invalid_match_server_signature"}
        with self._db() as db:
            war = db.execute("SELECT * FROM clan_wars WHERE war_id=?", (war_id,)).fetchone()
            if not war: return 404, {"error": "war_not_found"}
            if war["status"] != "accepted": return 409, {"error": "war_not_accepted"}
            count = db.execute("SELECT COUNT(*) FROM clan_war_results WHERE war_id=?", (war_id,)).fetchone()[0]
            if count >= MAX_MATCHES_PER_WAR: return 409, {"error": "war_match_limit_reached"}
            winner = war["challenger_clan"] if a > b else war["opponent_clan"] if b > a else None
            try:
                db.execute("INSERT INTO clan_war_results(match_id,war_id,winner_clan,challenger_score,opponent_score,played_at) VALUES(?,?,?,?,?,?)",
                           (match_id, war_id, winner, a, b, played_at))
            except sqlite3.IntegrityError:
                return 409, {"error": "duplicate_match_result"}
            for clan_id, won, draw, lost in (
                (war["challenger_clan"], a > b, a == b, a < b),
                (war["opponent_clan"], b > a, a == b, b < a)):
                db.execute("INSERT INTO clan_war_standings(clan_id,points,wins,draws,losses,matches) VALUES(?,?,?,?,?,1) "
                           "ON CONFLICT(clan_id) DO UPDATE SET points=points+excluded.points,wins=wins+excluded.wins,draws=draws+excluded.draws,losses=losses+excluded.losses,matches=matches+1",
                           (clan_id, 3 if won else 1 if draw else 0, int(won), int(draw), int(lost)))
            db.execute("UPDATE clans SET wins=wins+? WHERE clan_id=?", (int(a > b), war["challenger_clan"]))
            db.execute("UPDATE clans SET wins=wins+? WHERE clan_id=?", (int(b > a), war["opponent_clan"]))
        return 201, {"match_id": match_id, "war_id": war_id, "winner_clan": winner, "points_awarded": {war["challenger_clan"]: 3 if a > b else 1 if a == b else 0, war["opponent_clan"]: 3 if b > a else 1 if a == b else 0}}

    def complete_war(self, actor_id: str, war_id: str):
        with self._db() as db:
            war = db.execute("SELECT * FROM clan_wars WHERE war_id=?", (war_id,)).fetchone()
            if not war: return 404, {"error": "war_not_found"}
            if not (self._leader(db, actor_id, war["challenger_clan"]) or self._leader(db, actor_id, war["opponent_clan"])):
                return 403, {"error": "clan_leader_required"}
            if war["status"] != "accepted": return 409, {"error": "war_not_accepted"}
            if db.execute("SELECT COUNT(*) FROM clan_war_results WHERE war_id=?", (war_id,)).fetchone()[0] == 0:
                return 409, {"error": "war_has_no_results"}
            db.execute("UPDATE clan_wars SET status='completed',completed_at=? WHERE war_id=?", (int(time.time()), war_id))
        return 200, {"war_id": war_id, "status": "completed"}

    def leaderboard(self, limit: int = 50):
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100: return 400, {"error": "invalid_limit"}
        with self._db() as db:
            rows = db.execute("""SELECT c.clan_id,c.name,c.tag,s.points,s.wins,s.draws,s.losses,s.matches
                FROM clan_war_standings s JOIN clans c ON c.clan_id=s.clan_id
                ORDER BY s.points DESC,s.wins DESC,s.matches DESC,c.clan_id ASC LIMIT ?""", (limit,)).fetchall()
        return 200, {"scope": "global", "entries": [dict(r) for r in rows]}
