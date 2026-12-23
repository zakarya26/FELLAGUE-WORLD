#!/usr/bin/env python3
"""Season lifecycle, federated competitive standings, and idempotent rewards.

This module is a backend service component. Production deployment must mount its
methods behind authenticated internal/admin HTTP routes and connect the region
snapshot producers; it does not provision cloud infrastructure by itself.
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
SEASON_RE = re.compile(r"^[A-Za-z0-9_-]{3,40}$")
SUBJECT_RE = re.compile(r"^[A-Za-z0-9_-]{16,80}$")
MAX_ENTRIES = 5000
MAX_FUTURE_SKEW = 60


def canonical_payload(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sign_season_snapshot(payload: dict, secret: bytes) -> str:
    if len(secret) < 32:
        raise ValueError("region_secret_must_be_at_least_32_bytes")
    return hmac.new(secret, canonical_payload(payload), hashlib.sha256).hexdigest()


class GlobalSeasonManager:
    def __init__(self, database_path: Path, region_secrets: dict[str, bytes]):
        if not region_secrets or any(not REGION_RE.fullmatch(r) or len(k) < 32 for r, k in region_secrets.items()):
            raise ValueError("valid_region_secrets_required")
        self.database_path = Path(database_path)
        self.region_secrets = dict(region_secrets)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS global_seasons (
                season_id TEXT PRIMARY KEY, starts_at INTEGER NOT NULL, ends_at INTEGER NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('scheduled','active','finalized')),
                created_at INTEGER NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS global_season_snapshots (
                season_id TEXT NOT NULL, region TEXT NOT NULL, generated_at INTEGER NOT NULL,
                payload_json TEXT NOT NULL, signature TEXT NOT NULL, received_at INTEGER NOT NULL,
                PRIMARY KEY(season_id, region))""")
            db.execute("""CREATE TABLE IF NOT EXISTS global_season_rewards (
                season_id TEXT NOT NULL, global_subject TEXT NOT NULL, rank INTEGER NOT NULL,
                reward_code TEXT NOT NULL, points INTEGER NOT NULL, issued_at INTEGER NOT NULL,
                PRIMARY KEY(season_id, global_subject),
                FOREIGN KEY(season_id) REFERENCES global_seasons(season_id))""")

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.database_path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def create_season(self, season_id: str, starts_at: int, ends_at: int,
                      now: int | None = None) -> tuple[int, dict]:
        now = int(time.time()) if now is None else int(now)
        if not isinstance(season_id, str) or not SEASON_RE.fullmatch(season_id):
            return 400, {"error": "invalid_season_id"}
        if type(starts_at) is not int or type(ends_at) is not int or starts_at < now - 86400 or ends_at <= starts_at:
            return 400, {"error": "invalid_season_window"}
        status = "scheduled" if now < starts_at else ("active" if now < ends_at else "finalized")
        with self._db() as db:
            try:
                db.execute("INSERT INTO global_seasons VALUES(?,?,?,?,?)",
                           (season_id, starts_at, ends_at, status, now))
            except sqlite3.IntegrityError:
                return 409, {"error": "season_already_exists"}
        return 201, {"season_id": season_id, "status": status, "starts_at": starts_at, "ends_at": ends_at}

    def season_status(self, season_id: str, now: int | None = None) -> tuple[int, dict]:
        now = int(time.time()) if now is None else int(now)
        with self._db() as db:
            row = db.execute("SELECT * FROM global_seasons WHERE season_id=?", (season_id,)).fetchone()
        if not row:
            return 404, {"error": "season_not_found"}
        status = "scheduled" if now < row["starts_at"] else ("active" if now < row["ends_at"] else "finalized")
        if row["status"] != "finalized" and status != row["status"]:
            with self._db() as db:
                db.execute("UPDATE global_seasons SET status=? WHERE season_id=?", (status, season_id))
        return 200, {"season_id": season_id, "status": status,
                     "starts_at": row["starts_at"], "ends_at": row["ends_at"]}

    def submit_snapshot(self, payload: dict, signature: str,
                        now: int | None = None) -> tuple[int, dict]:
        now = int(time.time()) if now is None else int(now)
        if not isinstance(payload, dict):
            return 400, {"error": "invalid_season_snapshot"}
        season_id, region = payload.get("season_id"), payload.get("region")
        generated_at, entries = payload.get("generated_at"), payload.get("entries")
        if not isinstance(season_id, str) or not SEASON_RE.fullmatch(season_id):
            return 400, {"error": "invalid_season_id"}
        if not isinstance(region, str) or region not in self.region_secrets:
            return 403, {"error": "unknown_region"}
        status, season = self.season_status(season_id, now)
        if status != 200:
            return status, season
        if season["status"] != "active":
            return 409, {"error": "season_not_active"}
        if type(generated_at) is not int or generated_at > now + MAX_FUTURE_SKEW or generated_at < season["starts_at"]:
            return 400, {"error": "invalid_snapshot_timestamp"}
        if not isinstance(entries, list) or len(entries) > MAX_ENTRIES:
            return 400, {"error": "invalid_season_entries"}
        expected = sign_season_snapshot(payload, self.region_secrets[region])
        if not isinstance(signature, str) or not hmac.compare_digest(expected, signature):
            return 403, {"error": "invalid_season_signature"}
        seen, normalized = set(), []
        for item in entries:
            if not isinstance(item, dict):
                return 400, {"error": "invalid_season_entry"}
            subject = item.get("global_subject")
            if not isinstance(subject, str) or not SUBJECT_RE.fullmatch(subject) or subject in seen:
                return 400, {"error": "invalid_or_duplicate_global_subject"}
            row = {"global_subject": subject}
            for metric in ("points", "wins", "kills"):
                value = item.get(metric)
                if type(value) is not int or not 0 <= value <= 2_000_000_000:
                    return 400, {"error": "invalid_season_metric", "metric": metric}
                row[metric] = value
            seen.add(subject)
            normalized.append(row)
        clean = {"season_id": season_id, "region": region,
                 "generated_at": generated_at, "entries": normalized}
        encoded = canonical_payload(clean).decode("utf-8")
        with self._db() as db:
            old = db.execute("SELECT generated_at FROM global_season_snapshots WHERE season_id=? AND region=?",
                             (season_id, region)).fetchone()
            if old and generated_at <= old["generated_at"]:
                return 409, {"error": "stale_or_replayed_snapshot"}
            db.execute("""INSERT INTO global_season_snapshots VALUES(?,?,?,?,?,?)
                ON CONFLICT(season_id,region) DO UPDATE SET generated_at=excluded.generated_at,
                payload_json=excluded.payload_json,signature=excluded.signature,received_at=excluded.received_at""",
                       (season_id, region, generated_at, encoded, signature, now))
        return 200, {"accepted": True, "season_id": season_id, "region": region, "entries": len(normalized)}

    def standings(self, season_id: str, limit: int = 20, offset: int = 0,
                  now: int | None = None) -> tuple[int, dict]:
        now = int(time.time()) if now is None else int(now)
        if type(limit) is not int or not 1 <= limit <= 100 or type(offset) is not int or not 0 <= offset <= 10000:
            return 400, {"error": "invalid_pagination"}
        status, season = self.season_status(season_id, now)
        if status != 200:
            return status, season
        with self._db() as db:
            snaps = db.execute("SELECT region,generated_at,payload_json FROM global_season_snapshots WHERE season_id=? ORDER BY region",
                               (season_id,)).fetchall()
        # A global identity is counted once; the newest region snapshot wins during migration.
        unique = {}
        for snap in snaps:
            payload = json.loads(snap["payload_json"])
            for item in payload["entries"]:
                key = item["global_subject"]
                candidate = (snap["generated_at"], snap["region"], item)
                if key not in unique or candidate[:2] > unique[key][:2]:
                    unique[key] = candidate
        rows = [{k: item[k] for k in ("points", "wins", "kills")} | {"region": region}
                for _, region, item in unique.values()]
        # Keep internal subject only for deterministic sorting and remove it from public output.
        rows_with_subject = []
        for subject, (_, region, item) in unique.items():
            rows_with_subject.append({"global_subject": subject, "region": region,
                                      "points": item["points"], "wins": item["wins"], "kills": item["kills"]})
        rows_with_subject.sort(key=lambda r: (-r["points"], -r["wins"], -r["kills"], r["global_subject"]))
        public = [{"rank": offset + i + 1, **{k: r[k] for k in ("region", "points", "wins", "kills")}}
                  for i, r in enumerate(rows_with_subject[offset:offset + limit])]
        return 200, {"season_id": season_id, "status": season["status"], "total": len(rows_with_subject),
                     "regions_included": sorted(s["region"] for s in snaps), "entries": public}

    def finalize_and_issue_rewards(self, season_id: str, reward_tiers: list[dict],
                                   now: int | None = None) -> tuple[int, dict]:
        now = int(time.time()) if now is None else int(now)
        status, season = self.season_status(season_id, now)
        if status != 200:
            return status, season
        if now < season["ends_at"]:
            return 409, {"error": "season_not_ended"}
        if not isinstance(reward_tiers, list) or not reward_tiers:
            return 400, {"error": "reward_tiers_required"}
        tiers = []
        for tier in reward_tiers:
            if not isinstance(tier, dict):
                return 400, {"error": "invalid_reward_tier"}
            rank_from, rank_to, code = tier.get("rank_from"), tier.get("rank_to"), tier.get("reward_code")
            if (type(rank_from) is not int or type(rank_to) is not int or rank_from < 1
                    or rank_to < rank_from or rank_to > 100000
                    or not isinstance(code, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,48}", code)):
                return 400, {"error": "invalid_reward_tier"}
            tiers.append((rank_from, rank_to, code))
        tiers.sort()
        for previous, current in zip(tiers, tiers[1:]):
            if current[0] <= previous[1]:
                return 400, {"error": "overlapping_reward_tiers"}
        _, board = self.standings(season_id, limit=100, offset=0, now=now)
        # Refuse partial reward issuance when the standings exceed the safe page size.
        if board["total"] > 100:
            return 409, {"error": "reward_finalization_requires_batched_review"}
        issued = 0
        with self._db() as db:
            for rank, row in enumerate(board["entries"], 1):
                code = next((c for lo, hi, c in tiers if lo <= rank <= hi), None)
                if code is None:
                    continue
                # Resolve the opaque identity from the same stable ordering, never publish it.
                subject = self._subject_at_rank(db, season_id, rank)
                cur = db.execute("INSERT OR IGNORE INTO global_season_rewards VALUES(?,?,?,?,?,?)",
                                 (season_id, subject, rank, code, row["points"], now))
                issued += cur.rowcount
            db.execute("UPDATE global_seasons SET status='finalized' WHERE season_id=?", (season_id,))
        return 200, {"season_id": season_id, "status": "finalized", "new_rewards_issued": issued}

    @staticmethod
    def _subject_at_rank(db: sqlite3.Connection, season_id: str, rank: int) -> str:
        snaps = db.execute("SELECT region,generated_at,payload_json FROM global_season_snapshots WHERE season_id=? ORDER BY region",
                           (season_id,)).fetchall()
        unique = {}
        for snap in snaps:
            for item in json.loads(snap["payload_json"])["entries"]:
                subject = item["global_subject"]
                candidate = (snap["generated_at"], snap["region"], item)
                if subject not in unique or candidate[:2] > unique[subject][:2]:
                    unique[subject] = candidate
        ordered = sorted(unique.items(), key=lambda pair: (-pair[1][2]["points"],
                         -pair[1][2]["wins"], -pair[1][2]["kills"], pair[0]))
        return ordered[rank - 1][0]

    def reward_history(self, season_id: str, global_subject: str) -> tuple[int, dict]:
        if not isinstance(global_subject, str) or not SUBJECT_RE.fullmatch(global_subject):
            return 400, {"error": "invalid_global_subject"}
        with self._db() as db:
            rows = db.execute("SELECT season_id,rank,reward_code,points,issued_at FROM global_season_rewards WHERE season_id=? AND global_subject=? ORDER BY issued_at",
                              (season_id, global_subject)).fetchall()
        return 200, {"season_id": season_id, "rewards": [dict(row) for row in rows]}
