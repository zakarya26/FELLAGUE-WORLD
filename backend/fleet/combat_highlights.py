#!/usr/bin/env python3
"""Server-authoritative highlight candidate detection for public esports broadcasts.

Call only from the trusted match-event gateway. This module never consumes client
claims or coordinates and emits only the allow-listed public highlight payload.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import re
import time
from collections import defaultdict, deque

MATCH_RE = re.compile(r"^[A-Za-z0-9_-]{8,80}$")
PUBLIC_ID_RE = re.compile(r"^[A-Za-z0-9_-]{4,40}$")
TEAM_RE = re.compile(r"^[A-Za-z0-9 _.-]{1,48}$")
WINDOW_SECONDS = 20
COOLDOWN_SECONDS = 8
MAX_MATCHES = 2048


def canonical_event(event: dict) -> bytes:
    return json.dumps(event, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sign_match_event(event: dict, secret: bytes) -> str:
    if not isinstance(secret, bytes) or len(secret) < 32:
        raise ValueError("match_event_secret_must_be_at_least_32_bytes")
    return hmac.new(secret, canonical_event(event), hashlib.sha256).hexdigest()


class CombatHighlightDetector:
    """Converts authenticated authoritative eliminations into broadcast highlights."""
    def __init__(self, match_server_secret: bytes):
        if not isinstance(match_server_secret, bytes) or len(match_server_secret) < 32:
            raise ValueError("match_event_secret_must_be_at_least_32_bytes")
        self.secret = match_server_secret
        self._last_sequence = {}
        self._recent_kills = defaultdict(deque)
        self._last_emitted = {}

    def ingest(self, event: dict, signature: str, now: int | None = None):
        required = {"match_id", "sequence", "captured_at", "event_type", "killer_public_id",
                    "victim_public_id", "killer_team", "victim_team", "victim_team_alive_after"}
        if not isinstance(event, dict) or set(event) != required:
            return 400, {"error": "invalid_authoritative_combat_event"}
        match_id = event["match_id"]
        seq, stamp = event["sequence"], event["captured_at"]
        if not isinstance(match_id, str) or not MATCH_RE.fullmatch(match_id):
            return 400, {"error": "invalid_match_id"}
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in (seq, stamp)):
            return 400, {"error": "invalid_sequence_or_timestamp"}
        if event["event_type"] != "elimination":
            return 400, {"error": "unsupported_combat_event"}
        killer, victim = event["killer_public_id"], event["victim_public_id"]
        killer_team, victim_team = event["killer_team"], event["victim_team"]
        alive = event["victim_team_alive_after"]
        if not isinstance(killer, str) or not PUBLIC_ID_RE.fullmatch(killer) or not isinstance(victim, str) or not PUBLIC_ID_RE.fullmatch(victim) or killer == victim:
            return 400, {"error": "invalid_public_actor_id"}
        if not isinstance(killer_team, str) or not TEAM_RE.fullmatch(killer_team) or not isinstance(victim_team, str) or not TEAM_RE.fullmatch(victim_team):
            return 400, {"error": "invalid_public_team_name"}
        if isinstance(alive, bool) or not isinstance(alive, int) or not 0 <= alive <= 4:
            return 400, {"error": "invalid_remaining_team_count"}
        if not isinstance(signature, str) or not hmac.compare_digest(sign_match_event(event, self.secret), signature):
            return 403, {"error": "invalid_match_server_signature"}
        key = (match_id, killer)
        previous = self._last_sequence.get(match_id, -1)
        if seq != previous + 1:
            return 409, {"error": "combat_event_sequence_conflict"}
        if match_id not in self._last_sequence and len(self._last_sequence) >= MAX_MATCHES:
            return 503, {"error": "highlight_capacity_reached"}
        self._last_sequence[match_id] = seq
        recent = self._recent_kills[key]
        while recent and stamp - recent[0] > WINDOW_SECONDS:
            recent.popleft()
        recent.append(stamp)

        candidates = []
        if alive == 0:
            candidates.append(("Squad eliminated", killer_team, killer))
        if len(recent) >= 3:
            candidates.append(("Triple elimination", killer_team, killer))
        elif len(recent) == 2:
            candidates.append(("Double elimination", killer_team, killer))
        else:
            candidates.append(("Elimination", killer_team, killer))

        output = []
        for label, team, actor in candidates:
            cooldown_key = (match_id, label, actor)
            if stamp - self._last_emitted.get(cooldown_key, -COOLDOWN_SECONDS) < COOLDOWN_SECONDS:
                continue
            self._last_emitted[cooldown_key] = stamp
            output.append({"label": label, "team_name": team, "public_actor_id": actor})
        return 200, {"highlights": output, "source_sequence": seq}
