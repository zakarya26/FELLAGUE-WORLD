#!/usr/bin/env python3
"""Dispatch ready tournament bracket pairings to the healthy global server fleet.

This is an internal control-plane bridge. It stores idempotent dispatch records,
never accepts player-selected regions/endpoints, and only marks a pairing queued
when a regional reservation adapter confirms the allocation.
"""
from __future__ import annotations
import hashlib
import json
import re
import sqlite3
import time
from pathlib import Path

TOURNAMENT_RE = re.compile(r"^tourney_[a-f0-9]{24}$")


class TournamentMatchmakingDispatcher:
    def __init__(self, tournament_service, matchmaking_fleet, database_path: Path, *, clock=time.time):
        self.tournaments = tournament_service
        self.fleet = matchmaking_fleet
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.clock = clock
        with self._db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS tournament_dispatches(
                tournament_match_id TEXT PRIMARY KEY, tournament_id TEXT NOT NULL,
                request_id TEXT NOT NULL UNIQUE, status TEXT NOT NULL,
                region TEXT, server_match_id TEXT, updated_at INTEGER NOT NULL,
                last_error TEXT)""")

    def _db(self):
        db = sqlite3.connect(self.database_path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout=10000")
        return db

    @staticmethod
    def _request_id(tournament_match_id: str) -> str:
        # Stable across retries and safe for the fleet reservation API.
        digest = hashlib.sha256(tournament_match_id.encode()).hexdigest()[:32]
        return "tourney_" + digest

    def dispatch_pending(self, tournament_id: str) -> tuple[int, dict]:
        if not isinstance(tournament_id, str) or not TOURNAMENT_RE.fullmatch(tournament_id):
            return 400, {"error": "invalid_tournament_id"}
        try:
            with self.tournaments._db() as db:
                tournament = db.execute("SELECT status FROM clan_tournaments WHERE tournament_id=?", (tournament_id,)).fetchone()
                if tournament is None:
                    return 404, {"error": "tournament_not_found"}
                if tournament["status"] != "active":
                    return 409, {"error": "tournament_not_active"}
                rows = db.execute("""SELECT match_id,round_no,slot_no,clan_a,clan_b
                    FROM clan_tournament_matches WHERE tournament_id=? AND status='pending'
                    AND clan_a IS NOT NULL AND clan_b IS NOT NULL ORDER BY round_no,slot_no""", (tournament_id,)).fetchall()
        except Exception:
            return 503, {"error": "tournament_state_unavailable", "retryable": True}

        try:
            regions = self.fleet.region_catalog().get("regions", [])
        except Exception:
            return 503, {"error": "global_fleet_unavailable", "retryable": True}
        admitter_source = self.fleet.regional_admitters
        admitters = admitter_source() if callable(admitter_source) else dict(admitter_source)
        eligible = [r for r in regions if isinstance(r, dict) and r.get("enabled") and r.get("available_for_new_matches")
                    and r.get("id") in admitters]
        eligible.sort(key=lambda r: (r.get("connection_quality") != "good",
                                     r.get("active_matches", 0), str(r.get("id", ""))))
        if rows and not eligible:
            return 503, {"error": "no_healthy_region_capacity", "retryable": True}

        results = []
        for row in rows:
            match_id = row["match_id"]
            request_id = self._request_id(match_id)
            with self._db() as db:
                prior = db.execute("SELECT * FROM tournament_dispatches WHERE tournament_match_id=?", (match_id,)).fetchone()
                if prior and prior["status"] == "queued":
                    results.append({"tournament_match_id": match_id, "status": "queued", "region": prior["region"],
                                    "server_match_id": prior["server_match_id"], "duplicate": True})
                    continue
                db.execute("""INSERT INTO tournament_dispatches
                    (tournament_match_id,tournament_id,request_id,status,updated_at)
                    VALUES(?,?,?,'dispatching',?) ON CONFLICT(tournament_match_id) DO UPDATE SET
                    status='dispatching',last_error=NULL,updated_at=excluded.updated_at""",
                    (match_id, tournament_id, request_id, int(self.clock())))
            identity = {"mode": "tournament", "tournament_id": tournament_id,
                        "tournament_match_id": match_id, "round": row["round_no"],
                        "slot": row["slot_no"], "clan_a": row["clan_a"], "clan_b": row["clan_b"]}
            last_error = "reservation_unavailable"
            allocation = None
            selected_region = None
            for region in eligible:
                rid = region["id"]
                admitter = admitters.get(rid)
                if admitter is None:
                    continue
                try:
                    status, payload = admitter(identity, request_id)
                except Exception:
                    status, payload = 503, {}
                if status in (200, 201) and isinstance(payload, dict):
                    allocation, selected_region = payload, rid
                    break
                last_error = payload.get("error", "reservation_failed") if isinstance(payload, dict) else "invalid_reservation_response"
                if status not in (429, 502, 503, 504):
                    break
            if allocation is None:
                with self._db() as db:
                    db.execute("UPDATE tournament_dispatches SET status='retryable',last_error=?,updated_at=? WHERE tournament_match_id=?",
                               (str(last_error)[:120], int(self.clock()), match_id))
                results.append({"tournament_match_id": match_id, "status": "retryable", "error": str(last_error)[:120]})
                continue
            safe = {k: v for k, v in allocation.items() if k not in {
                "server_secret", "bootstrap_token", "provider_token", "internal_host",
                "ranked_candidates", "server_credentials", "access_token"}}
            server_match_id = safe.get("match_id") or safe.get("server_match_id")
            with self._db() as db:
                db.execute("UPDATE tournament_dispatches SET status='queued',region=?,server_match_id=?,last_error=NULL,updated_at=? WHERE tournament_match_id=?",
                           (selected_region, str(server_match_id)[:100] if server_match_id is not None else None,
                            int(self.clock()), match_id))
            results.append({"tournament_match_id": match_id, "status": "queued", "region": selected_region,
                            "server_match_id": server_match_id})
        queued = sum(1 for item in results if item["status"] == "queued")
        return 200, {"tournament_id": tournament_id, "dispatched": len(results), "queued": queued,
                     "retryable": len(results) - queued, "matches": results,
                     "player_server_choice_required": False}

    def get_dispatch_status(self, tournament_id: str) -> tuple[int, dict]:
        if not isinstance(tournament_id, str) or not TOURNAMENT_RE.fullmatch(tournament_id):
            return 400, {"error": "invalid_tournament_id"}
        with self._db() as db:
            rows = db.execute("SELECT tournament_match_id,status,region,server_match_id,updated_at,last_error FROM tournament_dispatches WHERE tournament_id=? ORDER BY updated_at,tournament_match_id", (tournament_id,)).fetchall()
        return 200, {"tournament_id": tournament_id, "dispatches": [dict(r) for r in rows]}
