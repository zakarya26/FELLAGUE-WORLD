#!/usr/bin/env python3
"""Server-authoritative seasonal pass, missions, and inventory entitlements.

This service deliberately accepts progress only from trusted backend callers.
Client-facing routes must authenticate the account and must never forward
client-supplied XP/progress amounts directly to these methods.
"""
from __future__ import annotations

import re
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

CODE_RE = re.compile(r"^[A-Za-z0-9_.-]{1,48}$")
ACCOUNT_RE = re.compile(r"^[A-Za-z0-9_-]{8,80}$")
SEASON_RE = re.compile(r"^[A-Za-z0-9_-]{3,40}$")
EVENT_RE = re.compile(r"^[A-Za-z0-9_.:-]{8,100}$")
MAX_XP_GRANT = 100_000
MAX_MISSION_TARGET = 1_000_000


class BattlePassManager:
    def __init__(self, database_path: Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS battle_pass_tiers (
                    season_id TEXT NOT NULL, tier INTEGER NOT NULL,
                    xp_required INTEGER NOT NULL,
                    free_reward_code TEXT NOT NULL,
                    premium_reward_code TEXT,
                    PRIMARY KEY(season_id, tier));
                CREATE TABLE IF NOT EXISTS battle_pass_progress (
                    season_id TEXT NOT NULL, account_id TEXT NOT NULL,
                    xp INTEGER NOT NULL DEFAULT 0,
                    premium INTEGER NOT NULL DEFAULT 0,
                    updated_at INTEGER NOT NULL,
                    PRIMARY KEY(season_id, account_id));
                CREATE TABLE IF NOT EXISTS battle_pass_xp_events (
                    season_id TEXT NOT NULL, account_id TEXT NOT NULL,
                    event_id TEXT NOT NULL, source TEXT NOT NULL,
                    amount INTEGER NOT NULL, created_at INTEGER NOT NULL,
                    PRIMARY KEY(season_id, account_id, event_id));
                CREATE TABLE IF NOT EXISTS battle_pass_claims (
                    season_id TEXT NOT NULL, account_id TEXT NOT NULL,
                    tier INTEGER NOT NULL, track TEXT NOT NULL,
                    reward_code TEXT NOT NULL, claimed_at INTEGER NOT NULL,
                    PRIMARY KEY(season_id, account_id, tier, track));
                CREATE TABLE IF NOT EXISTS inventory_entitlements (
                    entitlement_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_id TEXT NOT NULL, season_id TEXT NOT NULL,
                    reward_code TEXT NOT NULL, source_key TEXT NOT NULL UNIQUE,
                    granted_at INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS battle_pass_missions (
                    mission_id TEXT PRIMARY KEY, season_id TEXT NOT NULL,
                    cadence TEXT NOT NULL CHECK(cadence IN ('daily','weekly')),
                    period_id TEXT NOT NULL, metric TEXT NOT NULL,
                    target INTEGER NOT NULL, reward_xp INTEGER NOT NULL,
                    starts_at INTEGER NOT NULL, ends_at INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS battle_pass_mission_progress (
                    mission_id TEXT NOT NULL, account_id TEXT NOT NULL,
                    progress INTEGER NOT NULL DEFAULT 0,
                    claimed_at INTEGER,
                    PRIMARY KEY(mission_id, account_id));
                CREATE TABLE IF NOT EXISTS battle_pass_mission_events (
                    mission_id TEXT NOT NULL, account_id TEXT NOT NULL,
                    event_id TEXT NOT NULL, amount INTEGER NOT NULL,
                    PRIMARY KEY(mission_id, account_id, event_id));
                CREATE TABLE IF NOT EXISTS battle_pass_purchase_refs (
                    purchase_ref TEXT PRIMARY KEY, season_id TEXT NOT NULL,
                    account_id TEXT NOT NULL, activated_at INTEGER NOT NULL);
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
    def _valid_account(account_id: str) -> bool:
        return isinstance(account_id, str) and bool(ACCOUNT_RE.fullmatch(account_id))

    def configure_pass(self, season_id: str, tiers: list[dict]) -> tuple[int, dict]:
        if not isinstance(season_id, str) or not SEASON_RE.fullmatch(season_id):
            return 400, {"error": "invalid_season_id"}
        if not isinstance(tiers, list) or not 1 <= len(tiers) <= 200:
            return 400, {"error": "invalid_tier_catalog"}
        normalized, seen, previous_xp = [], set(), -1
        for row in tiers:
            if not isinstance(row, dict):
                return 400, {"error": "invalid_tier"}
            tier, xp = row.get("tier"), row.get("xp_required")
            free_code, premium_code = row.get("free_reward_code"), row.get("premium_reward_code")
            if (type(tier) is not int or not 1 <= tier <= 200 or tier in seen
                    or type(xp) is not int or xp < 0 or xp > 10_000_000 or xp <= previous_xp
                    or not isinstance(free_code, str) or not CODE_RE.fullmatch(free_code)
                    or (premium_code is not None and (not isinstance(premium_code, str) or not CODE_RE.fullmatch(premium_code)))):
                return 400, {"error": "invalid_tier"}
            seen.add(tier); previous_xp = xp
            normalized.append((season_id, tier, xp, free_code, premium_code))
        if sorted(seen) != list(range(1, len(seen) + 1)):
            return 400, {"error": "tiers_must_be_contiguous_from_one"}
        with self._db() as db:
            existing = db.execute("SELECT COUNT(*) n FROM battle_pass_claims WHERE season_id=?", (season_id,)).fetchone()["n"]
            if existing:
                return 409, {"error": "pass_already_has_claims"}
            db.execute("DELETE FROM battle_pass_tiers WHERE season_id=?", (season_id,))
            db.executemany("INSERT INTO battle_pass_tiers VALUES(?,?,?,?,?)", normalized)
        return 201, {"season_id": season_id, "tiers": len(normalized)}

    def grant_xp(self, season_id: str, account_id: str, event_id: str,
                 source: str, amount: int, now: int | None = None) -> tuple[int, dict]:
        now = int(time.time()) if now is None else int(now)
        if not isinstance(season_id, str) or not SEASON_RE.fullmatch(season_id) or not self._valid_account(account_id):
            return 400, {"error": "invalid_identity"}
        if not isinstance(event_id, str) or not EVENT_RE.fullmatch(event_id) or not isinstance(source, str) or not CODE_RE.fullmatch(source):
            return 400, {"error": "invalid_xp_event"}
        if type(amount) is not int or not 1 <= amount <= MAX_XP_GRANT:
            return 400, {"error": "invalid_xp_amount"}
        with self._db() as db:
            if not db.execute("SELECT 1 FROM battle_pass_tiers WHERE season_id=? LIMIT 1", (season_id,)).fetchone():
                return 404, {"error": "battle_pass_not_configured"}
            try:
                db.execute("INSERT INTO battle_pass_xp_events VALUES(?,?,?,?,?,?)", (season_id, account_id, event_id, source, amount, now))
            except sqlite3.IntegrityError:
                old = db.execute("SELECT source,amount FROM battle_pass_xp_events WHERE season_id=? AND account_id=? AND event_id=?", (season_id, account_id, event_id)).fetchone()
                if old and old["source"] == source and old["amount"] == amount:
                    row = db.execute("SELECT xp FROM battle_pass_progress WHERE season_id=? AND account_id=?", (season_id, account_id)).fetchone()
                    return 200, {"already_applied": True, "xp": int(row["xp"]) if row else 0}
                return 409, {"error": "conflicting_xp_event"}
            db.execute("INSERT INTO battle_pass_progress(season_id,account_id,xp,updated_at) VALUES(?,?,?,?) ON CONFLICT(season_id,account_id) DO UPDATE SET xp=xp+excluded.xp,updated_at=excluded.updated_at", (season_id, account_id, amount, now))
            row = db.execute("SELECT xp FROM battle_pass_progress WHERE season_id=? AND account_id=?", (season_id, account_id)).fetchone()
        return 200, {"already_applied": False, "xp": int(row["xp"])}

    def activate_premium(self, season_id: str, account_id: str, verified_purchase_ref: str,
                         now: int | None = None) -> tuple[int, dict]:
        """Call only after platform receipt verification by a trusted purchase adapter."""
        now = int(time.time()) if now is None else int(now)
        if not self._valid_account(account_id) or not isinstance(season_id, str) or not SEASON_RE.fullmatch(season_id):
            return 400, {"error": "invalid_identity"}
        if not isinstance(verified_purchase_ref, str) or not EVENT_RE.fullmatch(verified_purchase_ref):
            return 400, {"error": "verified_purchase_reference_required"}
        with self._db() as db:
            if not db.execute("SELECT 1 FROM battle_pass_tiers WHERE season_id=? LIMIT 1", (season_id,)).fetchone():
                return 404, {"error": "battle_pass_not_configured"}
            existing = db.execute("SELECT season_id,account_id FROM battle_pass_purchase_refs WHERE purchase_ref=?", (verified_purchase_ref,)).fetchone()
            if existing and (existing["season_id"] != season_id or existing["account_id"] != account_id):
                return 409, {"error": "purchase_reference_already_used"}
            db.execute("INSERT OR IGNORE INTO battle_pass_purchase_refs VALUES(?,?,?,?)", (verified_purchase_ref, season_id, account_id, now))
            db.execute("INSERT INTO battle_pass_progress(season_id,account_id,xp,premium,updated_at) VALUES(?,?,0,1,?) ON CONFLICT(season_id,account_id) DO UPDATE SET premium=1,updated_at=excluded.updated_at", (season_id, account_id, now))
        return 200, {"premium_active": True, "season_id": season_id}

    def progress(self, season_id: str, account_id: str) -> tuple[int, dict]:
        if not self._valid_account(account_id):
            return 400, {"error": "invalid_account_id"}
        with self._db() as db:
            p = db.execute("SELECT xp,premium FROM battle_pass_progress WHERE season_id=? AND account_id=?", (season_id, account_id)).fetchone()
            tiers = db.execute("SELECT tier,xp_required,free_reward_code,premium_reward_code FROM battle_pass_tiers WHERE season_id=? ORDER BY tier", (season_id,)).fetchall()
            claims = db.execute("SELECT tier,track FROM battle_pass_claims WHERE season_id=? AND account_id=?", (season_id, account_id)).fetchall()
        if not tiers:
            return 404, {"error": "battle_pass_not_configured"}
        xp = int(p["xp"]) if p else 0
        claimed = {(r["tier"], r["track"]) for r in claims}
        return 200, {"season_id": season_id, "xp": xp, "premium_active": bool(p["premium"]) if p else False,
                     "current_tier": max((r["tier"] for r in tiers if xp >= r["xp_required"]), default=0),
                     "tiers": [{"tier": r["tier"], "unlocked": xp >= r["xp_required"],
                                "free_claimed": (r["tier"], "free") in claimed,
                                "premium_claimed": (r["tier"], "premium") in claimed,
                                "free_reward_code": r["free_reward_code"],
                                "premium_reward_available": bool(r["premium_reward_code"])} for r in tiers]}

    def claim_tier_reward(self, season_id: str, account_id: str, tier: int,
                          track: str, now: int | None = None) -> tuple[int, dict]:
        now = int(time.time()) if now is None else int(now)
        if not self._valid_account(account_id) or type(tier) is not int or track not in ("free", "premium"):
            return 400, {"error": "invalid_claim"}
        with self._db() as db:
            row = db.execute("SELECT t.xp_required,t.free_reward_code,t.premium_reward_code,p.xp,p.premium FROM battle_pass_tiers t LEFT JOIN battle_pass_progress p ON p.season_id=t.season_id AND p.account_id=? WHERE t.season_id=? AND t.tier=?", (account_id, season_id, tier)).fetchone()
            if not row:
                return 404, {"error": "tier_not_found"}
            xp = int(row["xp"] or 0)
            if xp < row["xp_required"]:
                return 409, {"error": "tier_locked"}
            if track == "premium" and not row["premium"]:
                return 403, {"error": "premium_pass_required"}
            reward_code = row["free_reward_code"] if track == "free" else row["premium_reward_code"]
            if not reward_code:
                return 404, {"error": "reward_not_configured"}
            source_key = f"battlepass:{season_id}:{account_id}:{tier}:{track}"
            try:
                db.execute("INSERT INTO battle_pass_claims VALUES(?,?,?,?,?,?)", (season_id, account_id, tier, track, reward_code, now))
                db.execute("INSERT INTO inventory_entitlements(account_id,season_id,reward_code,source_key,granted_at) VALUES(?,?,?,?,?)", (account_id, season_id, reward_code, source_key, now))
            except sqlite3.IntegrityError:
                return 409, {"error": "reward_already_claimed"}
        return 201, {"claimed": True, "reward_code": reward_code, "inventory_entitlement_created": True}

    def create_mission(self, mission_id: str, season_id: str, cadence: str, period_id: str,
                       metric: str, target: int, reward_xp: int, starts_at: int,
                       ends_at: int) -> tuple[int, dict]:
        if (not isinstance(mission_id, str) or not CODE_RE.fullmatch(mission_id)
                or not isinstance(season_id, str) or not SEASON_RE.fullmatch(season_id)
                or cadence not in ("daily", "weekly") or not isinstance(period_id, str) or not CODE_RE.fullmatch(period_id)
                or not isinstance(metric, str) or not CODE_RE.fullmatch(metric)
                or type(target) is not int or not 1 <= target <= MAX_MISSION_TARGET
                or type(reward_xp) is not int or not 1 <= reward_xp <= MAX_XP_GRANT
                or type(starts_at) is not int or type(ends_at) is not int or ends_at <= starts_at):
            return 400, {"error": "invalid_mission"}
        with self._db() as db:
            if not db.execute("SELECT 1 FROM battle_pass_tiers WHERE season_id=? LIMIT 1", (season_id,)).fetchone():
                return 404, {"error": "battle_pass_not_configured"}
            try:
                db.execute("INSERT INTO battle_pass_missions VALUES(?,?,?,?,?,?,?,?,?)", (mission_id, season_id, cadence, period_id, metric, target, reward_xp, starts_at, ends_at))
            except sqlite3.IntegrityError:
                return 409, {"error": "mission_already_exists"}
        return 201, {"mission_id": mission_id, "cadence": cadence, "period_id": period_id}

    def record_mission_progress(self, mission_id: str, account_id: str, event_id: str,
                                metric: str, amount: int, now: int | None = None) -> tuple[int, dict]:
        now = int(time.time()) if now is None else int(now)
        if not self._valid_account(account_id) or not isinstance(event_id, str) or not EVENT_RE.fullmatch(event_id) or type(amount) is not int or not 1 <= amount <= 10000:
            return 400, {"error": "invalid_mission_event"}
        with self._db() as db:
            mission = db.execute("SELECT * FROM battle_pass_missions WHERE mission_id=?", (mission_id,)).fetchone()
            if not mission:
                return 404, {"error": "mission_not_found"}
            if now < mission["starts_at"] or now >= mission["ends_at"]:
                return 409, {"error": "mission_inactive"}
            if metric != mission["metric"]:
                return 400, {"error": "mission_metric_mismatch"}
            try:
                db.execute("INSERT INTO battle_pass_mission_events VALUES(?,?,?,?)", (mission_id, account_id, event_id, amount))
            except sqlite3.IntegrityError:
                old = db.execute("SELECT amount FROM battle_pass_mission_events WHERE mission_id=? AND account_id=? AND event_id=?", (mission_id, account_id, event_id)).fetchone()
                row = db.execute("SELECT progress FROM battle_pass_mission_progress WHERE mission_id=? AND account_id=?", (mission_id, account_id)).fetchone()
                if old is None or int(old["amount"]) != amount:
                    return 409, {"error": "conflicting_mission_event"}
                return 200, {"already_applied": True, "progress": int(row["progress"]) if row else 0}
            db.execute("INSERT INTO battle_pass_mission_progress(mission_id,account_id,progress) VALUES(?,?,?) ON CONFLICT(mission_id,account_id) DO UPDATE SET progress=MIN(progress+excluded.progress,?)", (mission_id, account_id, amount, mission["target"]))
            row = db.execute("SELECT progress FROM battle_pass_mission_progress WHERE mission_id=? AND account_id=?", (mission_id, account_id)).fetchone()
        return 200, {"already_applied": False, "progress": int(row["progress"]), "target": mission["target"], "completed": int(row["progress"]) >= mission["target"]}

    def claim_mission(self, mission_id: str, account_id: str, now: int | None = None) -> tuple[int, dict]:
        now = int(time.time()) if now is None else int(now)
        if not self._valid_account(account_id):
            return 400, {"error": "invalid_account_id"}
        with self._db() as db:
            mission = db.execute("SELECT * FROM battle_pass_missions WHERE mission_id=?", (mission_id,)).fetchone()
            progress = db.execute("SELECT progress,claimed_at FROM battle_pass_mission_progress WHERE mission_id=? AND account_id=?", (mission_id, account_id)).fetchone()
            if not mission:
                return 404, {"error": "mission_not_found"}
            if not progress or progress["progress"] < mission["target"]:
                return 409, {"error": "mission_not_completed"}
            if progress["claimed_at"] is not None:
                return 409, {"error": "mission_reward_already_claimed"}
            db.execute("UPDATE battle_pass_mission_progress SET claimed_at=? WHERE mission_id=? AND account_id=? AND claimed_at IS NULL", (now, mission_id, account_id))
            event_id = f"mission:{mission_id}:{account_id}"
            db.execute("INSERT INTO battle_pass_xp_events VALUES(?,?,?,?,?,?)", (mission["season_id"], account_id, event_id, "mission", mission["reward_xp"], now))
            db.execute("INSERT INTO battle_pass_progress(season_id,account_id,xp,updated_at) VALUES(?,?,?,?) ON CONFLICT(season_id,account_id) DO UPDATE SET xp=xp+excluded.xp,updated_at=excluded.updated_at", (mission["season_id"], account_id, mission["reward_xp"], now))
        return 200, {"claimed": True, "xp_awarded": mission["reward_xp"]}

    def inventory_entitlements(self, account_id: str) -> tuple[int, dict]:
        if not self._valid_account(account_id):
            return 400, {"error": "invalid_account_id"}
        with self._db() as db:
            rows = db.execute("SELECT entitlement_id,season_id,reward_code,granted_at FROM inventory_entitlements WHERE account_id=? ORDER BY entitlement_id", (account_id,)).fetchall()
        return 200, {"entitlements": [dict(row) for row in rows]}
