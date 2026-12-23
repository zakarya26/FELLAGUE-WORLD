#!/usr/bin/env python3
"""Bounded server-authoritative instant-replay clip index.

Stores only references to authenticated replay batches, never client-provided
positions, camera commands, or private player data. A clip becomes ready only
when its post-roll window has arrived and its pre-roll is still buffered.
"""
from __future__ import annotations
import hashlib, hmac, json, re, time
from collections import defaultdict, deque

MATCH_RE = re.compile(r"^[A-Za-z0-9_-]{8,80}$")
HIGHLIGHT_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
PUBLIC_LABELS = {"Elimination", "Double elimination", "Triple elimination", "Squad eliminated"}
MAX_BUFFER_BATCHES = 256
MAX_CLIPS_PER_MATCH = 128
MAX_PRE_ROLL = 20
MAX_POST_ROLL = 15


def canonical(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sign_payload(payload: dict, secret: bytes) -> str:
    if not isinstance(secret, bytes) or len(secret) < 32:
        raise ValueError("match_server_secret_must_be_at_least_32_bytes")
    return hmac.new(secret, canonical(payload), hashlib.sha256).hexdigest()


class InstantReplayIndex:
    """Indexes authenticated replay batches into bounded pre/post-roll clips."""
    def __init__(self, match_server_secret: bytes, pre_roll_seconds: int = 8, post_roll_seconds: int = 6):
        if not isinstance(match_server_secret, bytes) or len(match_server_secret) < 32:
            raise ValueError("match_server_secret_must_be_at_least_32_bytes")
        if any(isinstance(v, bool) or not isinstance(v, int) for v in (pre_roll_seconds, post_roll_seconds)):
            raise ValueError("invalid_replay_window")
        if not 0 <= pre_roll_seconds <= MAX_PRE_ROLL or not 0 <= post_roll_seconds <= MAX_POST_ROLL:
            raise ValueError("invalid_replay_window")
        self.secret = match_server_secret
        self.pre_roll = pre_roll_seconds
        self.post_roll = post_roll_seconds
        self._batches = defaultdict(deque)
        self._last_sequence = {}
        self._last_timestamp = {}
        self._clips = defaultdict(dict)

    def ingest_batch(self, payload: dict, signature: str):
        required = {"match_id", "sequence", "captured_at", "events"}
        if not isinstance(payload, dict) or set(payload) != required:
            return 400, {"error": "invalid_replay_batch"}
        mid, seq, stamp, events = payload["match_id"], payload["sequence"], payload["captured_at"], payload["events"]
        if not isinstance(mid, str) or not MATCH_RE.fullmatch(mid):
            return 400, {"error": "invalid_match_id"}
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in (seq, stamp)):
            return 400, {"error": "invalid_sequence_or_timestamp"}
        if not isinstance(events, list) or len(events) > 128:
            return 400, {"error": "invalid_events"}
        try:
            raw = canonical(payload)
            if len(raw) > 48 * 1024 or any(not isinstance(e, dict) or len(canonical(e)) > 4096 for e in events):
                return 413, {"error": "replay_batch_too_large"}
        except (TypeError, ValueError):
            return 400, {"error": "non_json_payload"}
        expected = sign_payload(payload, self.secret)
        if not isinstance(signature, str) or not hmac.compare_digest(expected, signature):
            return 403, {"error": "invalid_match_server_signature"}
        previous = self._last_sequence.get(mid, -1)
        if seq != previous + 1:
            return 409, {"error": "replay_sequence_conflict"}
        if stamp < self._last_timestamp.get(mid, -1):
            return 409, {"error": "replay_timestamp_regression"}
        digest = hashlib.sha256(raw).hexdigest()
        buffer = self._batches[mid]
        buffer.append({"sequence": seq, "captured_at": stamp, "hash": digest})
        while len(buffer) > MAX_BUFFER_BATCHES:
            buffer.popleft()
        self._last_sequence[mid] = seq
        self._last_timestamp[mid] = stamp
        self._refresh(mid)
        return 201, {"match_id": mid, "sequence": seq, "batch_hash": digest}

    def request_clip(self, payload: dict, signature: str):
        required = {"match_id", "highlight_id", "trigger_sequence", "trigger_at", "label"}
        if not isinstance(payload, dict) or set(payload) != required:
            return 400, {"error": "invalid_highlight_clip_request"}
        mid, hid, seq, stamp, label = (payload[k] for k in ("match_id", "highlight_id", "trigger_sequence", "trigger_at", "label"))
        if not isinstance(mid, str) or not MATCH_RE.fullmatch(mid) or not isinstance(hid, str) or not HIGHLIGHT_RE.fullmatch(hid):
            return 400, {"error": "invalid_clip_identity"}
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in (seq, stamp)) or label not in PUBLIC_LABELS:
            return 400, {"error": "invalid_clip_trigger"}
        if not isinstance(signature, str) or not hmac.compare_digest(sign_payload(payload, self.secret), signature):
            return 403, {"error": "invalid_match_server_signature"}
        if mid not in self._last_sequence or seq > self._last_sequence[mid]:
            return 409, {"error": "trigger_sequence_not_received"}
        trigger_batch = next((b for b in self._batches[mid] if b["sequence"] == seq), None)
        if trigger_batch is None or trigger_batch["captured_at"] != stamp:
            return 409, {"error": "trigger_batch_not_buffered_or_timestamp_mismatch"}
        clips = self._clips[mid]
        if hid in clips:
            return 409, {"error": "duplicate_highlight_id"}
        if len(clips) >= MAX_CLIPS_PER_MATCH:
            return 429, {"error": "clip_capacity_reached"}
        clips[hid] = {"highlight_id": hid, "label": label, "trigger_sequence": seq,
                      "trigger_at": stamp, "start_at": max(0, stamp - self.pre_roll),
                      "end_at": stamp + self.post_roll, "status": "pending", "batch_refs": []}
        self._refresh(mid)
        _, clip = self.get_clip(mid, hid)
        return 202, clip

    def _refresh(self, mid: str):
        buffer = self._batches[mid]
        if not buffer:
            return
        oldest, newest = buffer[0]["captured_at"], buffer[-1]["captured_at"]
        for clip in self._clips[mid].values():
            if clip["status"] == "ready":
                continue
            if oldest > clip["start_at"]:
                clip["status"] = "expired_pre_roll"
                continue
            if newest < clip["end_at"]:
                clip["status"] = "pending"
                continue
            refs = [b for b in buffer if clip["start_at"] <= b["captured_at"] <= clip["end_at"]]
            if not refs or refs[0]["captured_at"] > clip["start_at"] or refs[-1]["captured_at"] < clip["end_at"]:
                clip["status"] = "incomplete_window"
                continue
            clip["batch_refs"] = [{"sequence": b["sequence"], "hash": b["hash"]} for b in refs]
            manifest = {"highlight_id": clip["highlight_id"], "label": clip["label"],
                        "trigger_sequence": clip["trigger_sequence"], "start_at": clip["start_at"],
                        "end_at": clip["end_at"], "batch_refs": clip["batch_refs"]}
            clip["manifest_hash"] = hashlib.sha256(canonical(manifest)).hexdigest()
            clip["status"] = "ready"

    def get_clip(self, match_id: str, highlight_id: str):
        clip = self._clips.get(match_id, {}).get(highlight_id)
        if clip is None:
            return 404, {"error": "clip_not_found"}
        return 200, {k: v for k, v in clip.items()}
