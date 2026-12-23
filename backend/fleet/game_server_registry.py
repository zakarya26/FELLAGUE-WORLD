#!/usr/bin/env python3
"""Authenticated bootstrap and heartbeat registry for dedicated game servers.

A provisioned VM is not matchmaking-eligible until it completes one-time
bootstrap registration and reports healthy heartbeats. Secrets are stored only
as SHA-256 digests. This module does not expose provider credentials.
"""
from __future__ import annotations
import hashlib, hmac, re, secrets, sqlite3, threading, time
from contextlib import contextmanager
from pathlib import Path

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_STATES = {"starting", "ready", "draining", "stopped", "unhealthy"}

class RegistryError(RuntimeError): pass

class GameServerRegistry:
    def __init__(self, state_path: Path, *, clock=time.time, heartbeat_ttl=45):
        if isinstance(heartbeat_ttl, bool) or not isinstance(heartbeat_ttl, int) or not 10 <= heartbeat_ttl <= 600:
            raise ValueError("invalid_heartbeat_ttl")
        self.path=Path(state_path); self.path.parent.mkdir(parents=True, exist_ok=True)
        self.clock=clock; self.heartbeat_ttl=heartbeat_ttl; self.lock=threading.RLock()
        with self._db() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS bootstrap_tokens(
                token_hash TEXT PRIMARY KEY, server_id TEXT NOT NULL, region TEXT NOT NULL,
                expires_at REAL NOT NULL, consumed_at REAL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS game_servers(
                server_id TEXT PRIMARY KEY, region TEXT NOT NULL, secret_hash TEXT NOT NULL,
                state TEXT NOT NULL, last_seen REAL NOT NULL, latency_ms REAL,
                active_players INTEGER NOT NULL, active_matches INTEGER NOT NULL,
                build TEXT NOT NULL, registered_at REAL NOT NULL)""")

    @contextmanager
    def _db(self):
        db=sqlite3.connect(self.path, timeout=10)
        try:
            with db:
                yield db
        finally: db.close()

    @staticmethod
    def _id(value): return isinstance(value,str) and bool(_ID.fullmatch(value))
    @staticmethod
    def _digest(value): return hashlib.sha256(value.encode()).hexdigest()

    def issue_bootstrap(self, server_id, region, *, ttl_seconds=900):
        if not self._id(server_id) or not self._id(region): raise ValueError("invalid_server_identity")
        if isinstance(ttl_seconds,bool) or not isinstance(ttl_seconds,int) or not 60 <= ttl_seconds <= 3600:
            raise ValueError("invalid_bootstrap_ttl")
        token=secrets.token_urlsafe(32); now=float(self.clock())
        with self.lock, self._db() as db:
            db.execute("INSERT INTO bootstrap_tokens VALUES(?,?,?,?,NULL)",(self._digest(token),server_id,region,now+ttl_seconds))
        return {"server_id":server_id,"region":region,"bootstrap_token":token,"expires_at":now+ttl_seconds}

    def register(self, server_id, region, bootstrap_token, *, build):
        if not all(self._id(v) for v in (server_id,region)) or not isinstance(build,str) or not 1 <= len(build) <= 80:
            return 400,{"error":"invalid_registration"}
        if not isinstance(bootstrap_token,str) or len(bootstrap_token)<32: return 401,{"error":"invalid_bootstrap_token"}
        now=float(self.clock()); digest=self._digest(bootstrap_token); secret=secrets.token_urlsafe(32)
        with self.lock, self._db() as db:
            row=db.execute("SELECT server_id,region,expires_at,consumed_at FROM bootstrap_tokens WHERE token_hash=?",(digest,)).fetchone()
            if not row or row[0]!=server_id or row[1]!=region or row[2]<now or row[3] is not None:
                return 401,{"error":"bootstrap_rejected"}
            db.execute("UPDATE bootstrap_tokens SET consumed_at=? WHERE token_hash=? AND consumed_at IS NULL",(now,digest))
            if db.total_changes < 1: return 409,{"error":"bootstrap_already_used"}
            db.execute("INSERT INTO game_servers VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(server_id) DO UPDATE SET region=excluded.region,secret_hash=excluded.secret_hash,state='starting',last_seen=excluded.last_seen,latency_ms=NULL,active_players=0,active_matches=0,build=excluded.build,registered_at=excluded.registered_at",
                       (server_id,region,self._digest(secret),"starting",now,None,0,0,build,now))
        return 201,{"server_id":server_id,"server_secret":secret,"heartbeat_ttl_seconds":self.heartbeat_ttl}

    def heartbeat(self, server_id, server_secret, *, state, latency_ms, active_players, active_matches, build=None):
        if not self._id(server_id) or not isinstance(server_secret,str) or len(server_secret)<32:
            return 401,{"error":"server_authentication_failed"}
        if state not in _STATES or isinstance(latency_ms,bool) or not isinstance(latency_ms,(int,float)) or not 0<=latency_ms<=60000:
            return 400,{"error":"invalid_heartbeat"}
        for name,value,high in (("active_players",active_players,500),("active_matches",active_matches,100)):
            if isinstance(value,bool) or not isinstance(value,int) or not 0<=value<=high:
                return 400,{"error":"invalid_heartbeat"}
        now=float(self.clock());
        with self.lock, self._db() as db:
            row=db.execute("SELECT secret_hash FROM game_servers WHERE server_id=?",(server_id,)).fetchone()
            if not row or not hmac.compare_digest(row[0],self._digest(server_secret)):
                return 401,{"error":"server_authentication_failed"}
            db.execute("UPDATE game_servers SET state=?,last_seen=?,latency_ms=?,active_players=?,active_matches=?,build=COALESCE(?,build) WHERE server_id=?",
                       (state,now,float(latency_ms),active_players,active_matches,build,server_id))
        return 200,{"accepted":True,"matchmaking_eligible":state=="ready"}

    def snapshot(self):
        now=float(self.clock())
        with self._db() as db:
            rows=db.execute("SELECT server_id,region,state,last_seen,latency_ms,active_players,active_matches,build FROM game_servers ORDER BY region,server_id").fetchall()
        servers=[]
        for r in rows:
            stale=now-r[3]>self.heartbeat_ttl
            state="unhealthy" if stale and r[2] not in {"stopped","draining"} else r[2]
            servers.append({"server_id":r[0],"region":r[1],"state":state,"last_seen":r[3],"latency_ms":r[4],"active_players":r[5],"active_matches":r[6],"build":r[7],"matchmaking_eligible":state=="ready" and not stale})
        return {"servers":servers,"server_count":len(servers),"ready_count":sum(s["matchmaking_eligible"] for s in servers)}


def build_registry_server(host, port, registry):
    """Build a small JSON HTTP service; deploy behind an HTTPS reverse proxy."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import json
    if not isinstance(registry, GameServerRegistry):
        raise ValueError("registry_required")
    class Handler(BaseHTTPRequestHandler):
        server_version = "FW-Game-Registry/2.13"
        def _send(self, code, payload):
            body=json.dumps(payload,separators=(",",":" )).encode()
            self.send_response(code); self.send_header("Content-Type","application/json; charset=utf-8")
            self.send_header("Content-Length",str(len(body))); self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff"); self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            if self.path == "/health": self._send(200,{"status":"ok"}); return
            if self.path == "/v1/servers": self._send(200,registry.snapshot()); return
            self._send(404,{"error":"not_found"})
        def do_POST(self):
            if self.path not in {"/v1/register","/v1/heartbeat"}:
                self._send(404,{"error":"not_found"}); return
            try:
                length=int(self.headers.get("Content-Length","0"))
                if length<1 or length>16384: raise ValueError()
                payload=json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(payload,dict): raise ValueError()
            except (ValueError,UnicodeError):
                self._send(400,{"error":"invalid_json"}); return
            if self.path == "/v1/register":
                status,data=registry.register(payload.get("server_id"),payload.get("region"),payload.get("bootstrap_token"),build=payload.get("build"))
            else:
                status,data=registry.heartbeat(payload.get("server_id"),payload.get("server_secret"),state=payload.get("state"),latency_ms=payload.get("latency_ms"),active_players=payload.get("active_players"),active_matches=payload.get("active_matches"),build=payload.get("build"))
            self._send(status,data)
        def log_message(self, fmt, *args): pass
    return ThreadingHTTPServer((host,port),Handler)
