#!/usr/bin/env python3
"""Delayed spectator feed and tamper-evident match replay archive.

All writes are intended for authenticated API-gateway calls. Match-server
writes require HMAC signatures. Public spectators only receive delayed data;
full replay playback is available after the trusted server finalizes the match.
"""
from __future__ import annotations
import hashlib, hmac, json, re, sqlite3, time
from contextlib import contextmanager
from pathlib import Path

MATCH_RE = re.compile(r"^[A-Za-z0-9_-]{8,80}$")
TOURNAMENT_RE = re.compile(r"^tourney_[a-f0-9]{24}$")
MAX_BATCH_BYTES = 48 * 1024
MAX_EVENTS = 128
MAX_EVENT_BYTES = 4096
DEFAULT_DELAY_SECONDS = 30
MAX_DELAY_SECONDS = 600

def canonical_payload(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def sign_match_payload(payload: dict, secret: bytes) -> str:
    if not isinstance(secret, bytes) or len(secret) < 32:
        raise ValueError("match_server_secret_must_be_at_least_32_bytes")
    return hmac.new(secret, canonical_payload(payload), hashlib.sha256).hexdigest()

class SpectatorReplayService:
    def __init__(self, database_path: Path, match_server_secret: bytes, spectator_delay_seconds: int = DEFAULT_DELAY_SECONDS):
        if not isinstance(match_server_secret, bytes) or len(match_server_secret) < 32:
            raise ValueError("match_server_secret_must_be_at_least_32_bytes")
        if isinstance(spectator_delay_seconds, bool) or not isinstance(spectator_delay_seconds, int) or not 0 <= spectator_delay_seconds <= MAX_DELAY_SECONDS:
            raise ValueError("invalid_spectator_delay")
        self.database_path = Path(database_path); self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.secret = match_server_secret; self.delay = spectator_delay_seconds
        with self._db() as db:
            db.executescript("""
              CREATE TABLE IF NOT EXISTS spectator_matches(
                match_id TEXT PRIMARY KEY, tournament_id TEXT, status TEXT NOT NULL
                CHECK(status IN ('live','completed','cancelled')),
                created_at INTEGER NOT NULL, completed_at INTEGER, last_sequence INTEGER NOT NULL DEFAULT -1,
                last_hash TEXT NOT NULL DEFAULT '0000000000000000000000000000000000000000000000000000000000000000');
              CREATE TABLE IF NOT EXISTS match_replay_batches(
                match_id TEXT NOT NULL, sequence INTEGER NOT NULL, captured_at INTEGER NOT NULL,
                payload_json TEXT NOT NULL, payload_hash TEXT NOT NULL, previous_hash TEXT NOT NULL,
                PRIMARY KEY(match_id,sequence),
                FOREIGN KEY(match_id) REFERENCES spectator_matches(match_id) ON DELETE CASCADE);
              CREATE INDEX IF NOT EXISTS idx_replay_time ON match_replay_batches(match_id,captured_at,sequence);
            """)
    @contextmanager
    def _db(self):
        db=sqlite3.connect(self.database_path, timeout=15); db.row_factory=sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db: yield db
        finally: db.close()

    def register_match(self, match_id: str, created_at: int | None = None, tournament_id: str | None = None):
        """Register a live match from the trusted gateway before server streaming begins."""
        now=int(time.time()) if created_at is None else created_at
        if not isinstance(match_id,str) or not MATCH_RE.fullmatch(match_id): return 400,{"error":"invalid_match_id"}
        if isinstance(now,bool) or not isinstance(now,int) or now<0: return 400,{"error":"invalid_created_at"}
        if tournament_id is not None and (not isinstance(tournament_id,str) or not TOURNAMENT_RE.fullmatch(tournament_id)): return 400,{"error":"invalid_tournament_id"}
        with self._db() as db:
            try: db.execute("INSERT INTO spectator_matches(match_id,tournament_id,status,created_at) VALUES(?,?,'live',?)",(match_id,tournament_id,now))
            except sqlite3.IntegrityError: return 409,{"error":"match_already_registered"}
        return 201,{"match_id":match_id,"status":"live","spectator_delay_seconds":self.delay}

    def ingest_batch(self, payload: dict, signature: str):
        required={"match_id","sequence","captured_at","events"}
        if not isinstance(payload,dict) or set(payload)!=required: return 400,{"error":"invalid_batch_payload"}
        mid,seq,stamp,events=payload["match_id"],payload["sequence"],payload["captured_at"],payload["events"]
        if not isinstance(mid,str) or not MATCH_RE.fullmatch(mid): return 400,{"error":"invalid_match_id"}
        if isinstance(seq,bool) or not isinstance(seq,int) or seq<0 or isinstance(stamp,bool) or not isinstance(stamp,int) or stamp<0: return 400,{"error":"invalid_sequence_or_timestamp"}
        if not isinstance(events,list) or len(events)>MAX_EVENTS: return 400,{"error":"invalid_event_list"}
        try:
            raw=canonical_payload(payload)
            if len(raw)>MAX_BATCH_BYTES: return 413,{"error":"batch_too_large"}
            for event in events:
                if not isinstance(event,dict) or len(canonical_payload(event))>MAX_EVENT_BYTES: return 400,{"error":"invalid_event"}
        except (TypeError,ValueError): return 400,{"error":"non_json_payload"}
        if not isinstance(signature,str) or not hmac.compare_digest(sign_match_payload(payload,self.secret),signature): return 403,{"error":"invalid_match_server_signature"}
        digest=hashlib.sha256(raw).hexdigest()
        with self._db() as db:
            match=db.execute("SELECT status,last_sequence,last_hash,created_at FROM spectator_matches WHERE match_id=?",(mid,)).fetchone()
            if not match: return 404,{"error":"match_not_registered"}
            if match["status"]!="live": return 409,{"error":"match_not_live"}
            if stamp<match["created_at"]: return 400,{"error":"batch_before_match_start"}
            if seq<=match["last_sequence"]: return 409,{"error":"stale_or_duplicate_sequence"}
            if seq!=match["last_sequence"]+1: return 409,{"error":"sequence_gap"}
            previous=match["last_hash"]
            db.execute("INSERT INTO match_replay_batches(match_id,sequence,captured_at,payload_json,payload_hash,previous_hash) VALUES(?,?,?,?,?,?)",(mid,seq,stamp,raw.decode("utf-8"),digest,previous))
            db.execute("UPDATE spectator_matches SET last_sequence=?,last_hash=? WHERE match_id=?",(seq,digest,mid))
        return 201,{"match_id":mid,"sequence":seq,"payload_hash":digest}

    def finalize_match(self, payload: dict, signature: str):
        required={"match_id","completed_at","final_sequence","final_hash"}
        if not isinstance(payload,dict) or set(payload)!=required: return 400,{"error":"invalid_finalize_payload"}
        mid,completed,seq,digest=payload["match_id"],payload["completed_at"],payload["final_sequence"],payload["final_hash"]
        if not isinstance(mid,str) or not MATCH_RE.fullmatch(mid) or isinstance(completed,bool) or not isinstance(completed,int) or completed<0 or isinstance(seq,bool) or not isinstance(seq,int) or seq < -1 or not isinstance(digest,str) or not re.fullmatch(r"[a-f0-9]{64}",digest): return 400,{"error":"invalid_finalize_fields"}
        if not isinstance(signature,str) or not hmac.compare_digest(sign_match_payload(payload,self.secret),signature): return 403,{"error":"invalid_match_server_signature"}
        with self._db() as db:
            m=db.execute("SELECT status,last_sequence,last_hash,created_at FROM spectator_matches WHERE match_id=?",(mid,)).fetchone()
            if not m:return 404,{"error":"match_not_registered"}
            if m["status"]!="live":return 409,{"error":"match_not_live"}
            if completed<m["created_at"] or seq!=m["last_sequence"] or digest!=m["last_hash"]: return 409,{"error":"replay_finalization_mismatch"}
            db.execute("UPDATE spectator_matches SET status='completed',completed_at=? WHERE match_id=?",(completed,mid))
        return 200,{"match_id":mid,"status":"completed","final_sequence":seq}

    def get_spectator_feed(self, match_id: str, now: int | None = None, after_sequence: int = -1, limit: int = 50):
        now=int(time.time()) if now is None else now
        if not isinstance(match_id,str) or not MATCH_RE.fullmatch(match_id): return 400,{"error":"invalid_match_id"}
        if any(isinstance(x,bool) or not isinstance(x,int) for x in (now,after_sequence,limit)) or after_sequence < -1 or not 1<=limit<=100: return 400,{"error":"invalid_feed_cursor"}
        with self._db() as db:
            m=db.execute("SELECT status,created_at FROM spectator_matches WHERE match_id=?",(match_id,)).fetchone()
            if not m:return 404,{"error":"match_not_found"}
            cutoff=now if m["status"]=="completed" else now-self.delay
            rows=db.execute("SELECT sequence,captured_at,payload_json,payload_hash FROM match_replay_batches WHERE match_id=? AND sequence>? AND captured_at<=? ORDER BY sequence LIMIT ?",(match_id,after_sequence,cutoff,limit)).fetchall()
        return 200,{"match_id":match_id,"status":m["status"],"delay_seconds":0 if m["status"]=="completed" else self.delay,"batches":[{"sequence":r["sequence"],"captured_at":r["captured_at"],"events":json.loads(r["payload_json"])["events"],"hash":r["payload_hash"]} for r in rows],"next_sequence":rows[-1]["sequence"] if rows else after_sequence}

    def get_replay(self, match_id: str, after_sequence: int = -1, limit: int = 100):
        if not isinstance(match_id,str) or not MATCH_RE.fullmatch(match_id): return 400,{"error":"invalid_match_id"}
        if any(isinstance(x,bool) or not isinstance(x,int) for x in (after_sequence,limit)) or after_sequence < -1 or not 1<=limit<=250: return 400,{"error":"invalid_replay_cursor"}
        with self._db() as db:
            m=db.execute("SELECT status,completed_at,last_sequence,last_hash FROM spectator_matches WHERE match_id=?",(match_id,)).fetchone()
            if not m:return 404,{"error":"match_not_found"}
            if m["status"]!="completed":return 409,{"error":"replay_not_available_until_match_completion"}
            rows=db.execute("SELECT sequence,captured_at,payload_json,payload_hash,previous_hash FROM match_replay_batches WHERE match_id=? AND sequence>? ORDER BY sequence LIMIT ?",(match_id,after_sequence,limit)).fetchall()
        return 200,{"match_id":match_id,"completed_at":m["completed_at"],"final_sequence":m["last_sequence"],"final_hash":m["last_hash"],"batches":[{"sequence":r["sequence"],"captured_at":r["captured_at"],"events":json.loads(r["payload_json"])["events"],"hash":r["payload_hash"],"previous_hash":r["previous_hash"]} for r in rows],"next_sequence":rows[-1]["sequence"] if rows else after_sequence}

    def verify_replay_chain(self, match_id: str) -> tuple[bool,str]:
        with self._db() as db:
            rows=db.execute("SELECT sequence,payload_json,payload_hash,previous_hash FROM match_replay_batches WHERE match_id=? ORDER BY sequence",(match_id,)).fetchall()
            m=db.execute("SELECT last_sequence,last_hash FROM spectator_matches WHERE match_id=?",(match_id,)).fetchone()
        if not m:return False,"match_not_found"
        previous="0"*64; expected=0
        for row in rows:
            raw=row["payload_json"].encode("utf-8"); digest=hashlib.sha256(raw).hexdigest()
            if row["sequence"]!=expected or row["previous_hash"]!=previous or row["payload_hash"]!=digest:return False,"replay_chain_corrupt"
            previous=digest; expected+=1
        if m["last_sequence"]!=expected-1 or m["last_hash"]!=previous:return False,"replay_head_mismatch"
        return True,"ok"
