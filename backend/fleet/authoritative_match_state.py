#!/usr/bin/env python3
"""Durable authoritative match snapshots and guarded player reconnection.

This service stores server-approved state only. Game servers must call these
methods after validating gameplay; client-provided snapshots are never trusted.
"""
from __future__ import annotations
import json, sqlite3, time, secrets, hashlib
from pathlib import Path
from contextlib import contextmanager

class AuthoritativeMatchState:
    MAX_STATE_BYTES = 256_000
    def __init__(self, database_path: Path, *, clock=time.time, reconnect_seconds=120):
        self.path=Path(database_path); self.path.parent.mkdir(parents=True, exist_ok=True)
        self.clock=clock; self.reconnect_seconds=max(30,min(int(reconnect_seconds),900))
        with self._db() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS authoritative_matches(
                match_id TEXT PRIMARY KEY, region TEXT NOT NULL, revision INTEGER NOT NULL,
                status TEXT NOT NULL, state_json TEXT NOT NULL, updated_at REAL NOT NULL)''')
            db.execute('''CREATE TABLE IF NOT EXISTS authoritative_players(
                match_id TEXT NOT NULL, subject TEXT NOT NULL, team_id TEXT NOT NULL,
                slot_id TEXT NOT NULL, status TEXT NOT NULL, reconnect_hash TEXT NOT NULL,
                generation INTEGER NOT NULL, expires_at REAL NOT NULL, updated_at REAL NOT NULL,
                PRIMARY KEY(match_id,subject), UNIQUE(match_id,slot_id))''')
    @contextmanager
    def _db(self):
        db=sqlite3.connect(self.path,timeout=10,isolation_level=None); db.row_factory=sqlite3.Row
        try:
            db.execute('BEGIN IMMEDIATE'); yield db; db.commit()
        except Exception:
            db.rollback(); raise
        finally: db.close()
    @staticmethod
    def _hash(token): return hashlib.sha256(token.encode()).hexdigest()
    def create_match(self, match_id, region, state):
        if not isinstance(match_id,str) or not match_id or len(match_id)>128 or not isinstance(region,str) or not region or len(region)>64 or not isinstance(state,dict): return 400,{'error':'invalid_match'}
        try: encoded=json.dumps(state,separators=(',',':'),allow_nan=False)
        except (TypeError,ValueError): return 400,{'error':'invalid_state'}
        if len(encoded.encode())>self.MAX_STATE_BYTES: return 413,{'error':'state_too_large'}
        now=float(self.clock())
        try:
            with self._db() as db: db.execute('INSERT INTO authoritative_matches VALUES(?,?,1,?,?,?)',(match_id,region,'active',encoded,now))
        except sqlite3.IntegrityError: return 409,{'error':'match_exists'}
        return 201,{'match_id':match_id,'revision':1,'status':'active'}
    def snapshot(self, match_id):
        with self._db() as db: row=db.execute('SELECT * FROM authoritative_matches WHERE match_id=?',(match_id,)).fetchone()
        if row is None:return 404,{'error':'match_not_found'}
        return 200,{'match_id':match_id,'region':row['region'],'revision':row['revision'],'status':row['status'],'state':json.loads(row['state_json']),'updated_at':row['updated_at']}
    def commit_state(self, match_id, expected_revision, state, *, server_authorized=False):
        if not server_authorized:return 403,{'error':'authoritative_server_required'}
        if not isinstance(expected_revision,int) or expected_revision<1 or not isinstance(state,dict):return 400,{'error':'invalid_update'}
        try: encoded=json.dumps(state,separators=(',',':'),allow_nan=False)
        except (TypeError,ValueError):return 400,{'error':'invalid_state'}
        if len(encoded.encode())>self.MAX_STATE_BYTES:return 413,{'error':'state_too_large'}
        with self._db() as db:
            row=db.execute('SELECT revision,status FROM authoritative_matches WHERE match_id=?',(match_id,)).fetchone()
            if row is None:return 404,{'error':'match_not_found'}
            if row['status']!='active':return 409,{'error':'match_not_active'}
            if row['revision']!=expected_revision:return 409,{'error':'revision_conflict','current_revision':row['revision']}
            revision=expected_revision+1
            db.execute('UPDATE authoritative_matches SET revision=?,state_json=?,updated_at=? WHERE match_id=?',(revision,encoded,float(self.clock()),match_id))
        return 200,{'match_id':match_id,'revision':revision}
    def register_player(self, match_id, subject, team_id, slot_id):
        if not all(isinstance(v,str) and v and len(v)<=128 for v in (match_id,subject,team_id,slot_id)):return 400,{'error':'invalid_player'}
        now=float(self.clock()); token=secrets.token_urlsafe(32)
        with self._db() as db:
            match=db.execute("SELECT status FROM authoritative_matches WHERE match_id=?",(match_id,)).fetchone()
            if not match:return 404,{'error':'match_not_found'}
            if match['status']!='active':return 409,{'error':'match_not_active'}
            try: db.execute('INSERT INTO authoritative_players VALUES(?,?,?,?,?,?,?,?,?)',(match_id,subject,team_id,slot_id,'connected',self._hash(token),1,now+self.reconnect_seconds,now))
            except sqlite3.IntegrityError:return 409,{'error':'player_or_slot_already_registered'}
        return 201,{'match_id':match_id,'subject':subject,'team_id':team_id,'slot_id':slot_id,'reconnect_token':token,'generation':1}
    def disconnect_player(self, match_id, subject, *, server_authorized=False):
        if not server_authorized:return 403,{'error':'authoritative_server_required'}
        now=float(self.clock())
        with self._db() as db:
            cur=db.execute("UPDATE authoritative_players SET status='disconnected',expires_at=?,updated_at=? WHERE match_id=? AND subject=? AND status='connected'",(now+self.reconnect_seconds,now,match_id,subject))
            if cur.rowcount!=1:return 404,{'error':'connected_player_not_found'}
        return 200,{'status':'reconnect_window_open','expires_in_seconds':self.reconnect_seconds}
    def reconnect_player(self, match_id, subject, token):
        if not isinstance(token,str) or len(token)<32 or len(token)>256:return 401,{'error':'invalid_reconnect_token'}
        now=float(self.clock()); fresh=secrets.token_urlsafe(32)
        with self._db() as db:
            row=db.execute('SELECT * FROM authoritative_players WHERE match_id=? AND subject=?',(match_id,subject)).fetchone()
            if not row or row['status']!='disconnected' or row['expires_at']<=now or not secrets.compare_digest(row['reconnect_hash'],self._hash(token)):return 404,{'error':'reconnect_not_available'}
            generation=row['generation']+1
            db.execute("UPDATE authoritative_players SET status='connected',reconnect_hash=?,generation=?,expires_at=?,updated_at=? WHERE match_id=? AND subject=?",(self._hash(fresh),generation,now+self.reconnect_seconds,now,match_id,subject))
        return 200,{'match_id':match_id,'subject':subject,'team_id':row['team_id'],'slot_id':row['slot_id'],'reconnect_token':fresh,'generation':generation,'reconnected':True}
    def finish_match(self, match_id, *, server_authorized=False):
        if not server_authorized:return 403,{'error':'authoritative_server_required'}
        with self._db() as db:
            cur=db.execute("UPDATE authoritative_matches SET status='finished',revision=revision+1,updated_at=? WHERE match_id=? AND status='active'",(float(self.clock()),match_id))
            if cur.rowcount!=1:return 404,{'error':'active_match_not_found'}
            db.execute("UPDATE authoritative_players SET status='released',reconnect_hash='',updated_at=? WHERE match_id=?",(float(self.clock()),match_id))
        return 200,{'status':'finished'}
