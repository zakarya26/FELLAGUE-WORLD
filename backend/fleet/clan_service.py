#!/usr/bin/env python3
"""Server-authoritative global clan lifecycle and membership service.

Call only after authenticating the account at the API boundary. Never accept
member roles, clan scores, or invite expiry from an untrusted game client.
"""
from __future__ import annotations
import hashlib
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

ACCOUNT_RE = re.compile(r"^[A-Za-z0-9_-]{8,80}$")
CLAN_TAG_RE = re.compile(r"^[A-Z0-9]{2,5}$")
CLAN_NAME_RE = re.compile(r"^[A-Za-z0-9 _.-]{3,32}$")
MAX_MEMBERS = 100
INVITE_TTL = 7 * 24 * 60 * 60

class ClanService:
    def __init__(self, database_path: Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS clans (
                    clan_id TEXT PRIMARY KEY, name TEXT NOT NULL UNIQUE,
                    tag TEXT NOT NULL UNIQUE, leader_account TEXT NOT NULL,
                    created_at INTEGER NOT NULL, wins INTEGER NOT NULL DEFAULT 0,
                    kills INTEGER NOT NULL DEFAULT 0, matches INTEGER NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS clan_members (
                    account_id TEXT PRIMARY KEY, clan_id TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('leader','officer','member')),
                    joined_at INTEGER NOT NULL,
                    FOREIGN KEY(clan_id) REFERENCES clans(clan_id) ON DELETE CASCADE);
                CREATE INDEX IF NOT EXISTS idx_clan_members_clan ON clan_members(clan_id);
                CREATE TABLE IF NOT EXISTS clan_invites (
                    invite_hash TEXT PRIMARY KEY, clan_id TEXT NOT NULL,
                    invited_by TEXT NOT NULL, created_at INTEGER NOT NULL,
                    expires_at INTEGER NOT NULL, used_at INTEGER,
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
    def _account(value):
        return isinstance(value, str) and bool(ACCOUNT_RE.fullmatch(value))

    def create_clan(self, account_id: str, name: str, tag: str, now: int | None = None):
        now = int(time.time()) if now is None else int(now)
        if not self._account(account_id): return 400, {"error": "invalid_account_id"}
        if not isinstance(name, str) or not CLAN_NAME_RE.fullmatch(name.strip()): return 400, {"error": "invalid_clan_name"}
        if not isinstance(tag, str) or not CLAN_TAG_RE.fullmatch(tag): return 400, {"error": "invalid_clan_tag"}
        clan_id = "clan_" + secrets.token_hex(12)
        with self._db() as db:
            if db.execute("SELECT 1 FROM clan_members WHERE account_id=?", (account_id,)).fetchone():
                return 409, {"error": "already_in_clan"}
            try:
                db.execute("INSERT INTO clans(clan_id,name,tag,leader_account,created_at) VALUES(?,?,?,?,?)", (clan_id,name.strip(),tag,account_id,now))
                db.execute("INSERT INTO clan_members(account_id,clan_id,role,joined_at) VALUES(?,?, 'leader',?)", (account_id,clan_id,now))
            except sqlite3.IntegrityError:
                return 409, {"error": "clan_name_or_tag_taken"}
        return 201, {"clan_id": clan_id, "name": name.strip(), "tag": tag, "role": "leader"}

    def create_invite(self, account_id: str, clan_id: str, now: int | None = None):
        now = int(time.time()) if now is None else int(now)
        if not self._account(account_id): return 400, {"error": "invalid_account_id"}
        with self._db() as db:
            member = db.execute("SELECT role FROM clan_members WHERE account_id=? AND clan_id=?", (account_id,clan_id)).fetchone()
            if not member or member["role"] not in ("leader","officer"): return 403, {"error": "invite_permission_denied"}
            count = db.execute("SELECT COUNT(*) FROM clan_members WHERE clan_id=?", (clan_id,)).fetchone()[0]
            if count >= MAX_MEMBERS: return 409, {"error": "clan_full"}
            token = secrets.token_urlsafe(32)
            digest = hashlib.sha256(token.encode()).hexdigest()
            db.execute("INSERT INTO clan_invites(invite_hash,clan_id,invited_by,created_at,expires_at) VALUES(?,?,?,?,?)", (digest,clan_id,account_id,now,now+INVITE_TTL))
        return 201, {"invite_token": token, "expires_at": now+INVITE_TTL}

    def join_with_invite(self, account_id: str, invite_token: str, now: int | None = None):
        now = int(time.time()) if now is None else int(now)
        if not self._account(account_id): return 400, {"error": "invalid_account_id"}
        if not isinstance(invite_token,str) or not 20 <= len(invite_token) <= 100: return 400, {"error": "invalid_invite"}
        digest = hashlib.sha256(invite_token.encode()).hexdigest()
        with self._db() as db:
            if db.execute("SELECT 1 FROM clan_members WHERE account_id=?", (account_id,)).fetchone(): return 409, {"error": "already_in_clan"}
            invite = db.execute("SELECT * FROM clan_invites WHERE invite_hash=?", (digest,)).fetchone()
            if not invite or invite["used_at"] is not None or invite["expires_at"] < now: return 404, {"error": "invite_invalid_or_expired"}
            count = db.execute("SELECT COUNT(*) FROM clan_members WHERE clan_id=?", (invite["clan_id"],)).fetchone()[0]
            if count >= MAX_MEMBERS: return 409, {"error": "clan_full"}
            db.execute("INSERT INTO clan_members(account_id,clan_id,role,joined_at) VALUES(?,?, 'member',?)", (account_id,invite["clan_id"],now))
            db.execute("UPDATE clan_invites SET used_at=? WHERE invite_hash=? AND used_at IS NULL", (now,digest))
        return 200, {"clan_id": invite["clan_id"], "role": "member"}

    def set_member_role(self, actor_id: str, target_id: str, clan_id: str, role: str):
        if not self._account(actor_id) or not self._account(target_id): return 400, {"error": "invalid_account_id"}
        if role not in ("officer","member"): return 400, {"error": "invalid_role"}
        with self._db() as db:
            actor = db.execute("SELECT role FROM clan_members WHERE account_id=? AND clan_id=?",(actor_id,clan_id)).fetchone()
            target = db.execute("SELECT role FROM clan_members WHERE account_id=? AND clan_id=?",(target_id,clan_id)).fetchone()
            if not actor or actor["role"] != "leader": return 403, {"error": "leader_permission_required"}
            if not target: return 404, {"error": "member_not_found"}
            if target["role"] == "leader": return 409, {"error": "cannot_change_leader_role"}
            db.execute("UPDATE clan_members SET role=? WHERE account_id=? AND clan_id=?",(role,target_id,clan_id))
        return 200, {"account_id":target_id,"role":role}

    def leave_clan(self, account_id: str):
        if not self._account(account_id): return 400, {"error": "invalid_account_id"}
        with self._db() as db:
            member = db.execute("SELECT clan_id,role FROM clan_members WHERE account_id=?",(account_id,)).fetchone()
            if not member: return 404, {"error": "not_in_clan"}
            count = db.execute("SELECT COUNT(*) FROM clan_members WHERE clan_id=?",(member["clan_id"],)).fetchone()[0]
            if member["role"] == "leader" and count > 1: return 409, {"error": "transfer_leadership_before_leaving"}
            db.execute("DELETE FROM clan_members WHERE account_id=?",(account_id,))
            if member["role"] == "leader": db.execute("DELETE FROM clans WHERE clan_id=?",(member["clan_id"],))
        return 200, {"left": True}

    def clan_leaderboard(self, limit: int = 50):
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1 <= limit <= 100: return 400, {"error":"invalid_limit"}
        with self._db() as db:
            rows = db.execute("""SELECT c.clan_id,c.name,c.tag,c.wins,c.kills,c.matches,
                COUNT(m.account_id) AS members FROM clans c LEFT JOIN clan_members m
                ON m.clan_id=c.clan_id GROUP BY c.clan_id
                ORDER BY c.wins DESC,c.kills DESC,c.matches DESC,c.clan_id ASC LIMIT ?""",(limit,)).fetchall()
        return 200, {"scope":"global","entries":[dict(r) for r in rows]}
