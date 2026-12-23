#!/usr/bin/env python3
"""Lease-based health monitoring for live match servers.

Consumes authenticated control-plane heartbeat samples. It detects stale servers,
latency degradation and overload, and emits idempotent incidents for an external
recovery controller. It does not probe or restart real servers by itself.
"""
from __future__ import annotations
import json, sqlite3, time, hashlib
from contextlib import contextmanager
from pathlib import Path

class LiveMatchHealthMonitor:
    STATUSES = {"healthy", "degraded", "overloaded", "stale"}

    def __init__(self, database_path: Path, *, clock=time.time,
                 heartbeat_timeout_seconds: int = 30,
                 degraded_latency_ms: float = 180.0,
                 critical_latency_ms: float = 350.0,
                 cpu_overload_percent: float = 90.0,
                 memory_overload_percent: float = 92.0):
        self.path=Path(database_path); self.path.parent.mkdir(parents=True, exist_ok=True)
        self.clock=clock
        self.timeout=max(5,min(int(heartbeat_timeout_seconds),300))
        self.degraded_latency=float(degraded_latency_ms); self.critical_latency=float(critical_latency_ms)
        self.cpu_limit=float(cpu_overload_percent); self.memory_limit=float(memory_overload_percent)
        with self._db() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS match_server_health (
                server_id TEXT PRIMARY KEY, region TEXT NOT NULL, last_seen REAL NOT NULL,
                latency_ms REAL NOT NULL, cpu_percent REAL NOT NULL, memory_percent REAL NOT NULL,
                active_matches INTEGER NOT NULL, active_players INTEGER NOT NULL,
                status TEXT NOT NULL, sample_id TEXT NOT NULL)''')
            db.execute('''CREATE TABLE IF NOT EXISTS match_health_incidents (
                incident_id TEXT PRIMARY KEY, server_id TEXT NOT NULL, region TEXT NOT NULL,
                status TEXT NOT NULL, opened_at REAL NOT NULL, updated_at REAL NOT NULL,
                resolved_at REAL)''')
            db.execute('CREATE INDEX IF NOT EXISTS idx_health_incident_open ON match_health_incidents(server_id,resolved_at)')

    @contextmanager
    def _db(self):
        db=sqlite3.connect(self.path,timeout=15); db.row_factory=sqlite3.Row
        try:
            db.execute('PRAGMA journal_mode=WAL'); db.execute('PRAGMA synchronous=FULL')
            with db: yield db
        finally: db.close()

    @staticmethod
    def _valid_id(value): return isinstance(value,str) and 1 <= len(value) <= 128

    def heartbeat(self, *, server_id, region, latency_ms, cpu_percent, memory_percent,
                  active_matches=0, active_players=0, sample_id=None):
        if not self._valid_id(server_id) or not self._valid_id(region):
            return 400, {"error":"invalid_server_or_region"}
        try:
            latency=float(latency_ms); cpu=float(cpu_percent); mem=float(memory_percent)
            matches=int(active_matches); players=int(active_players)
            if not all(map(lambda x: x == x and abs(x) != float('inf'),(latency,cpu,mem))): raise ValueError()
            if latency < 0 or not 0 <= cpu <= 100 or not 0 <= mem <= 100 or matches < 0 or players < 0: raise ValueError()
        except (TypeError,ValueError,OverflowError): return 400,{"error":"invalid_health_metrics"}
        sid=sample_id or hashlib.sha256(f'{server_id}:{self.clock()}:{latency}:{cpu}:{mem}'.encode()).hexdigest()[:32]
        if not self._valid_id(sid): return 400,{"error":"invalid_sample_id"}
        status=self._classify(latency,cpu,mem)
        now=float(self.clock())
        with self._db() as db:
            db.execute('''INSERT INTO match_server_health VALUES(?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(server_id) DO UPDATE SET region=excluded.region,last_seen=excluded.last_seen,
                latency_ms=excluded.latency_ms,cpu_percent=excluded.cpu_percent,memory_percent=excluded.memory_percent,
                active_matches=excluded.active_matches,active_players=excluded.active_players,
                status=excluded.status,sample_id=excluded.sample_id''',
                (server_id,region,now,latency,cpu,mem,matches,players,status,sid))
            incident=db.execute('SELECT incident_id FROM match_health_incidents WHERE server_id=? AND resolved_at IS NULL',(server_id,)).fetchone()
            if status in ('degraded','overloaded'):
                if incident:
                    db.execute('UPDATE match_health_incidents SET status=?,updated_at=? WHERE incident_id=?',(status,now,incident['incident_id']))
                    incident_id=incident['incident_id']
                else:
                    incident_id=hashlib.sha256(f'{server_id}:{now}:{sid}'.encode()).hexdigest()[:32]
                    db.execute('INSERT INTO match_health_incidents VALUES(?,?,?,?,?,?,NULL)',(incident_id,server_id,region,status,now,now))
            else:
                incident_id=incident['incident_id'] if incident else None
                if incident: db.execute('UPDATE match_health_incidents SET status="resolved",updated_at=?,resolved_at=? WHERE incident_id=?',(now,now,incident_id))
        return 202,{"accepted":True,"server_id":server_id,"region":region,"status":status,"incident_id":incident_id}

    def _classify(self,latency,cpu,mem):
        if cpu >= self.cpu_limit or mem >= self.memory_limit or latency >= self.critical_latency: return 'overloaded'
        if latency >= self.degraded_latency: return 'degraded'
        return 'healthy'

    def snapshot(self):
        now=float(self.clock()); output=[]
        with self._db() as db:
            rows=db.execute('SELECT * FROM match_server_health ORDER BY region,server_id').fetchall()
            for row in rows:
                item=dict(row)
                if now-item['last_seen'] > self.timeout: item['status']='stale'
                item['heartbeat_age_seconds']=max(0.0,now-item['last_seen'])
                output.append(item)
        return output

    def open_incidents(self):
        with self._db() as db:
            return [dict(r) for r in db.execute('SELECT * FROM match_health_incidents WHERE resolved_at IS NULL ORDER BY opened_at').fetchall()]
