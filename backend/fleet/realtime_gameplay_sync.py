#!/usr/bin/env python3
"""Bounded authoritative gameplay replication primitives.

This module is transport-agnostic: a WebSocket/ENet gateway can call it, while
only an authenticated game server may publish authoritative frames or consume
validated client inputs. It does not pretend to provide a live network socket.
"""
from __future__ import annotations
import json, sqlite3, time
from pathlib import Path
from contextlib import contextmanager

class RealtimeGameplaySync:
    MAX_FRAME_BYTES = 192_000
    MAX_INPUT_BYTES = 2_048
    MAX_BATCH = 64
    ALLOWED_INPUT_KEYS = {"move_x", "move_y", "look_x", "look_y", "fire", "aim", "jump", "crouch", "reload", "weapon_slot"}

    def __init__(self, database_path: Path, *, clock=time.time, max_inputs_per_second=30):
        self.path=Path(database_path); self.path.parent.mkdir(parents=True,exist_ok=True)
        self.clock=clock; self.max_inputs_per_second=max(1,min(int(max_inputs_per_second),120))
        with self._db() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS gameplay_frames(
                match_id TEXT NOT NULL, tick INTEGER NOT NULL, payload TEXT NOT NULL,
                created_at REAL NOT NULL, PRIMARY KEY(match_id,tick))''')
            db.execute('''CREATE TABLE IF NOT EXISTS gameplay_inputs(
                match_id TEXT NOT NULL, subject TEXT NOT NULL, sequence INTEGER NOT NULL,
                payload TEXT NOT NULL, received_at REAL NOT NULL,
                PRIMARY KEY(match_id,subject,sequence))''')

    @contextmanager
    def _db(self):
        db=sqlite3.connect(self.path,timeout=10,isolation_level=None); db.row_factory=sqlite3.Row
        try:
            db.execute('BEGIN IMMEDIATE'); yield db; db.commit()
        except Exception:
            db.rollback(); raise
        finally: db.close()

    @staticmethod
    def _encode(value):
        try: return json.dumps(value,separators=(',',':'),allow_nan=False)
        except (TypeError,ValueError): return None

    def publish_frame(self, match_id, tick, frame, *, server_authorized=False):
        if not server_authorized: return 403,{'error':'authoritative_server_required'}
        if not isinstance(match_id,str) or not match_id or len(match_id)>128 or not isinstance(tick,int) or isinstance(tick,bool) or tick<1 or not isinstance(frame,dict): return 400,{'error':'invalid_frame'}
        encoded=self._encode(frame)
        if encoded is None:return 400,{'error':'invalid_frame'}
        if len(encoded.encode())>self.MAX_FRAME_BYTES:return 413,{'error':'frame_too_large'}
        with self._db() as db:
            row=db.execute('SELECT MAX(tick) AS tick FROM gameplay_frames WHERE match_id=?',(match_id,)).fetchone()
            latest=row['tick'] or 0
            if tick<=latest:return 409,{'error':'stale_or_duplicate_tick','latest_tick':latest}
            db.execute('INSERT INTO gameplay_frames VALUES(?,?,?,?)',(match_id,tick,encoded,float(self.clock())))
        return 201,{'match_id':match_id,'tick':tick}

    def poll_frames(self, match_id, after_tick=0, limit=32):
        if not isinstance(after_tick,int) or isinstance(after_tick,bool) or after_tick<0:return 400,{'error':'invalid_cursor'}
        if not isinstance(limit,int) or isinstance(limit,bool) or limit<1:return 400,{'error':'invalid_limit'}
        limit=min(limit,self.MAX_BATCH)
        with self._db() as db:
            rows=db.execute('SELECT tick,payload,created_at FROM gameplay_frames WHERE match_id=? AND tick>? ORDER BY tick LIMIT ?',(match_id,after_tick,limit)).fetchall()
        return 200,{'match_id':match_id,'frames':[{'tick':r['tick'],'state':json.loads(r['payload']),'created_at':r['created_at']} for r in rows], 'next_tick':rows[-1]['tick'] if rows else after_tick}

    def submit_input(self, match_id, subject, sequence, payload, *, authenticated_player=False):
        if not authenticated_player:return 401,{'error':'player_authentication_required'}
        if not all(isinstance(v,str) and v and len(v)<=128 for v in (match_id,subject)) or not isinstance(sequence,int) or isinstance(sequence,bool) or sequence<1 or not isinstance(payload,dict):return 400,{'error':'invalid_input'}
        if not payload or set(payload)-self.ALLOWED_INPUT_KEYS:return 400,{'error':'unsupported_input_fields'}
        for key,value in payload.items():
            if key in ('move_x','move_y','look_x','look_y') and (not isinstance(value,(int,float)) or isinstance(value,bool) or not -1.0<=value<=1.0):return 400,{'error':'input_axis_out_of_range'}
            if key in ('fire','aim','jump','crouch','reload') and not isinstance(value,bool):return 400,{'error':'input_button_must_be_boolean'}
            if key=='weapon_slot' and (not isinstance(value,int) or isinstance(value,bool) or not 0<=value<=9):return 400,{'error':'invalid_weapon_slot'}
        encoded=self._encode(payload)
        if encoded is None or len(encoded.encode())>self.MAX_INPUT_BYTES:return 413,{'error':'input_too_large'}
        now=float(self.clock())
        with self._db() as db:
            recent=db.execute('SELECT COUNT(*) AS n FROM gameplay_inputs WHERE match_id=? AND subject=? AND received_at>?',(match_id,subject,now-1.0)).fetchone()['n']
            if recent>=self.max_inputs_per_second:return 429,{'error':'input_rate_limited'}
            row=db.execute('SELECT MAX(sequence) AS seq FROM gameplay_inputs WHERE match_id=? AND subject=?',(match_id,subject)).fetchone()
            latest=row['seq'] or 0
            if sequence<=latest:return 409,{'error':'duplicate_or_stale_input','latest_sequence':latest}
            db.execute('INSERT INTO gameplay_inputs VALUES(?,?,?,?,?)',(match_id,subject,sequence,encoded,now))
        return 202,{'match_id':match_id,'subject':subject,'sequence':sequence,'queued':True}

    def consume_inputs(self, match_id, subject, after_sequence=0, limit=32, *, server_authorized=False):
        if not server_authorized:return 403,{'error':'authoritative_server_required'}
        if not isinstance(after_sequence,int) or isinstance(after_sequence,bool) or after_sequence<0:return 400,{'error':'invalid_cursor'}
        limit=max(1,min(int(limit),self.MAX_BATCH))
        with self._db() as db:
            rows=db.execute('SELECT sequence,payload,received_at FROM gameplay_inputs WHERE match_id=? AND subject=? AND sequence>? ORDER BY sequence LIMIT ?',(match_id,subject,after_sequence,limit)).fetchall()
        return 200,{'inputs':[{'sequence':r['sequence'],'input':json.loads(r['payload']),'received_at':r['received_at']} for r in rows], 'next_sequence':rows[-1]['sequence'] if rows else after_sequence}
