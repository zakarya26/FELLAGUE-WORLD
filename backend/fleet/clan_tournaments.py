#!/usr/bin/env python3
"""Server-authoritative global single-elimination clan tournaments.

Tournament administration is authenticated at the API boundary. Clan leaders
register their clans; only signed match-server results can advance a bracket.
The service intentionally does not schedule cloud capacity or stream live games.
"""
from __future__ import annotations
import hashlib, hmac, json, re, secrets, sqlite3, time
from contextlib import contextmanager
from pathlib import Path

CLAN_RE = re.compile(r"^clan_[a-f0-9]{24}$")
TOURNAMENT_RE = re.compile(r"^tourney_[a-f0-9]{24}$")
MATCH_RE = re.compile(r"^[A-Za-z0-9_-]{8,80}$")
ACCOUNT_RE = re.compile(r"^[A-Za-z0-9_-]{8,80}$")
MAX_ENTRANTS = 128

def canonical_payload(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def sign_tournament_result(payload: dict, secret: bytes) -> str:
    if not isinstance(secret, bytes) or len(secret) < 32:
        raise ValueError("match_server_secret_must_be_at_least_32_bytes")
    return hmac.new(secret, canonical_payload(payload), hashlib.sha256).hexdigest()

class ClanTournamentService:
    def __init__(self, database_path: Path, match_server_secret: bytes):
        if not isinstance(match_server_secret, bytes) or len(match_server_secret) < 32:
            raise ValueError("match_server_secret_must_be_at_least_32_bytes")
        self.database_path = Path(database_path); self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.secret = match_server_secret
        with self._db() as db:
            db.executescript("""
              CREATE TABLE IF NOT EXISTS clan_tournaments(
                tournament_id TEXT PRIMARY KEY, name TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('registration','active','completed','cancelled')),
                created_by TEXT NOT NULL, created_at INTEGER NOT NULL, started_at INTEGER,
                completed_at INTEGER, champion_clan TEXT,
                FOREIGN KEY(champion_clan) REFERENCES clans(clan_id));
              CREATE TABLE IF NOT EXISTS clan_tournament_entries(
                tournament_id TEXT NOT NULL, clan_id TEXT NOT NULL, seed INTEGER,
                PRIMARY KEY(tournament_id,clan_id), UNIQUE(tournament_id,seed),
                FOREIGN KEY(tournament_id) REFERENCES clan_tournaments(tournament_id) ON DELETE CASCADE,
                FOREIGN KEY(clan_id) REFERENCES clans(clan_id) ON DELETE CASCADE);
              CREATE TABLE IF NOT EXISTS clan_tournament_matches(
                match_id TEXT PRIMARY KEY, external_match_id TEXT UNIQUE, tournament_id TEXT NOT NULL,
                round_no INTEGER NOT NULL, slot_no INTEGER NOT NULL,
                clan_a TEXT, clan_b TEXT, winner_clan TEXT, score_a INTEGER, score_b INTEGER,
                status TEXT NOT NULL CHECK(status IN ('pending','completed','bye')),
                played_at INTEGER,
                UNIQUE(tournament_id,round_no,slot_no),
                FOREIGN KEY(tournament_id) REFERENCES clan_tournaments(tournament_id) ON DELETE CASCADE,
                FOREIGN KEY(clan_a) REFERENCES clans(clan_id),
                FOREIGN KEY(clan_b) REFERENCES clans(clan_id),
                FOREIGN KEY(winner_clan) REFERENCES clans(clan_id));
              CREATE INDEX IF NOT EXISTS idx_tournament_matches ON clan_tournament_matches(tournament_id,round_no,slot_no);
            """)
            cols={r[1] for r in db.execute("PRAGMA table_info(clan_tournament_matches)")}
            if "external_match_id" not in cols:
                db.execute("ALTER TABLE clan_tournament_matches ADD COLUMN external_match_id TEXT")
                db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_tournament_external_match ON clan_tournament_matches(external_match_id) WHERE external_match_id IS NOT NULL")
    @contextmanager
    def _db(self):
        db=sqlite3.connect(self.database_path,timeout=15); db.row_factory=sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db: yield db
        finally: db.close()
    @staticmethod
    def _leader(db, account_id, clan_id):
        row=db.execute("SELECT role FROM clan_members WHERE account_id=? AND clan_id=?",(account_id,clan_id)).fetchone()
        return bool(row and row['role']=='leader')
    def create_tournament(self, actor_id: str, name: str, now: int|None=None):
        now=int(time.time()) if now is None else int(now)
        if not isinstance(actor_id,str) or not ACCOUNT_RE.fullmatch(actor_id): return 400,{"error":"invalid_account_id"}
        if not isinstance(name,str) or not 3<=len(name.strip())<=64: return 400,{"error":"invalid_tournament_name"}
        tid='tourney_'+secrets.token_hex(12)
        with self._db() as db:
            db.execute("INSERT INTO clan_tournaments(tournament_id,name,status,created_by,created_at) VALUES(?,?,'registration',?,?)",(tid,name.strip(),actor_id,now))
        return 201,{"tournament_id":tid,"status":"registration"}
    def register_clan(self, actor_id: str, tournament_id: str, clan_id: str):
        if not isinstance(actor_id,str) or not ACCOUNT_RE.fullmatch(actor_id) or not isinstance(tournament_id,str) or not TOURNAMENT_RE.fullmatch(tournament_id) or not isinstance(clan_id,str) or not CLAN_RE.fullmatch(clan_id): return 400,{"error":"invalid_registration"}
        with self._db() as db:
            t=db.execute("SELECT status FROM clan_tournaments WHERE tournament_id=?",(tournament_id,)).fetchone()
            if not t: return 404,{"error":"tournament_not_found"}
            if t['status']!='registration': return 409,{"error":"registration_closed"}
            if not self._leader(db,actor_id,clan_id): return 403,{"error":"clan_leader_required"}
            if db.execute("SELECT 1 FROM clans WHERE clan_id=?",(clan_id,)).fetchone() is None: return 404,{"error":"clan_not_found"}
            if db.execute("SELECT COUNT(*) FROM clan_tournament_entries WHERE tournament_id=?",(tournament_id,)).fetchone()[0]>=MAX_ENTRANTS: return 409,{"error":"tournament_full"}
            try: db.execute("INSERT INTO clan_tournament_entries(tournament_id,clan_id) VALUES(?,?)",(tournament_id,clan_id))
            except sqlite3.IntegrityError: return 409,{"error":"clan_already_registered"}
        return 201,{"tournament_id":tournament_id,"clan_id":clan_id,"registered":True}
    def start_tournament(self, actor_id: str, tournament_id: str, now: int|None=None):
        now=int(time.time()) if now is None else int(now)
        if not isinstance(actor_id,str) or not ACCOUNT_RE.fullmatch(actor_id) or not isinstance(tournament_id,str) or not TOURNAMENT_RE.fullmatch(tournament_id): return 400,{"error":"invalid_tournament_request"}
        with self._db() as db:
            t=db.execute("SELECT * FROM clan_tournaments WHERE tournament_id=?",(tournament_id,)).fetchone()
            if not t: return 404,{"error":"tournament_not_found"}
            if t['created_by']!=actor_id: return 403,{"error":"tournament_creator_required"}
            if t['status']!='registration': return 409,{"error":"tournament_not_in_registration"}
            has_standings=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='clan_war_standings'").fetchone()
            if has_standings:
                entries=db.execute("""SELECT e.clan_id FROM clan_tournament_entries e
                    LEFT JOIN clan_war_standings s ON s.clan_id=e.clan_id
                    WHERE e.tournament_id=? ORDER BY COALESCE(s.points,0) DESC,COALESCE(s.wins,0) DESC,e.clan_id ASC""",(tournament_id,)).fetchall()
            else:
                entries=db.execute("SELECT clan_id FROM clan_tournament_entries WHERE tournament_id=? ORDER BY clan_id ASC",(tournament_id,)).fetchall()
            n=len(entries)
            if n<2: return 409,{"error":"at_least_two_clans_required"}
            size=1
            while size<n: size*=2
            seeded=[r['clan_id'] for r in entries]
            for seed,cid in enumerate(seeded,1): db.execute("UPDATE clan_tournament_entries SET seed=? WHERE tournament_id=? AND clan_id=?",(seed,tournament_id,cid))
            # Seeded single-elimination bracket; first-round byes are assigned deterministically.
            slots=[None]*size
            order=[]
            def seed_order(k):
                if k==2: return [1,2]
                prev=seed_order(k//2); out=[]
                for x in prev: out.extend((x,k+1-x))
                return out
            order=seed_order(size)
            for pos,seed in enumerate(order):
                if seed<=n: slots[pos]=seeded[seed-1]
            rounds=size.bit_length()-1
            for slot in range(size//2):
                a,b=slots[slot*2],slots[slot*2+1]
                mid='tm_'+secrets.token_hex(12)
                if a and not b:
                    db.execute("INSERT INTO clan_tournament_matches(match_id,tournament_id,round_no,slot_no,clan_a,winner_clan,status,played_at) VALUES(?,?,1,?,?,?,'bye',?)",(mid,tournament_id,slot,a,a,now))
                elif b and not a:
                    db.execute("INSERT INTO clan_tournament_matches(match_id,tournament_id,round_no,slot_no,clan_b,winner_clan,status,played_at) VALUES(?,?,1,?,?,?,'bye',?)",(mid,tournament_id,slot,b,b,now))
                elif a and b:
                    db.execute("INSERT INTO clan_tournament_matches(match_id,tournament_id,round_no,slot_no,clan_a,clan_b,status) VALUES(?,?,1,?,?,?,'pending')",(mid,tournament_id,slot,a,b))
            # Propagate byes through subsequent rounds; actual winners fill their paired slots later.
            for rnd in range(2,rounds+1):
                for slot in range(size//(2**rnd)):
                    mid='tm_'+secrets.token_hex(12)
                    db.execute("INSERT INTO clan_tournament_matches(match_id,tournament_id,round_no,slot_no,status) VALUES(?,?,?,?,'pending')",(mid,tournament_id,rnd,slot))
            db.execute("UPDATE clan_tournaments SET status='active',started_at=? WHERE tournament_id=?",(now,tournament_id))
            self._propagate_byes(db,tournament_id,now)
        return 200,{"tournament_id":tournament_id,"status":"active","entrants":n,"bracket_size":size,"rounds":rounds}
    @staticmethod
    def _propagate_byes(db,tournament_id,now):
        changed=True
        while changed:
            changed=False
            rows=db.execute("SELECT * FROM clan_tournament_matches WHERE tournament_id=? AND status='bye' ORDER BY round_no,slot_no",(tournament_id,)).fetchall()
            for m in rows:
                if m['round_no']==1: winner=m['winner_clan']; next_round=2; next_slot=m['slot_no']//2
                else: continue
                if db.execute("SELECT 1 FROM clan_tournament_matches WHERE tournament_id=? AND round_no=? AND slot_no=?",(tournament_id,next_round,next_slot)).fetchone():
                    col='clan_a' if m['slot_no']%2==0 else 'clan_b'
                    db.execute(f"UPDATE clan_tournament_matches SET {col}=? WHERE tournament_id=? AND round_no=? AND slot_no=? AND {col} IS NULL",(winner,tournament_id,next_round,next_slot))
    def record_match_result(self,payload:dict,signature:str):
        required={'match_id','tournament_match_id','tournament_id','clan_a_score','clan_b_score','played_at'}
        if not isinstance(payload,dict) or set(payload)!=required: return 400,{"error":"invalid_result_payload"}
        mid,tid,matchid=payload['tournament_match_id'],payload['tournament_id'],payload['match_id']; a,b,played=payload['clan_a_score'],payload['clan_b_score'],payload['played_at']
        if not isinstance(mid,str) or not re.fullmatch(r"tm_[a-f0-9]{24}",mid) or not isinstance(tid,str) or not TOURNAMENT_RE.fullmatch(tid) or not isinstance(matchid,str) or not MATCH_RE.fullmatch(matchid): return 400,{"error":"invalid_match_id"}
        if any(isinstance(x,bool) or not isinstance(x,int) or not 0<=x<=10000 for x in (a,b)) or isinstance(played,bool) or not isinstance(played,int) or played<0: return 400,{"error":"invalid_score_or_timestamp"}
        if a==b: return 400,{"error":"tournament_matches_cannot_end_in_draw"}
        if not isinstance(signature,str) or not hmac.compare_digest(sign_tournament_result(payload,self.secret),signature): return 403,{"error":"invalid_match_server_signature"}
        with self._db() as db:
            t=db.execute("SELECT status FROM clan_tournaments WHERE tournament_id=?",(tid,)).fetchone()
            if not t: return 404,{"error":"tournament_not_found"}
            if t['status']!='active': return 409,{"error":"tournament_not_active"}
            m=db.execute("SELECT * FROM clan_tournament_matches WHERE match_id=? AND tournament_id=?",(mid,tid)).fetchone()
            if not m: return 404,{"error":"tournament_match_not_found"}
            if m['status']!='pending' or not m['clan_a'] or not m['clan_b']: return 409,{"error":"match_not_ready"}
            if db.execute("SELECT 1 FROM clan_tournament_matches WHERE external_match_id=?",(matchid,)).fetchone(): return 409,{"error":"duplicate_external_match_result"}
            if db.execute("SELECT 1 FROM clan_tournament_matches WHERE tournament_id=? AND match_id<>? AND status='pending' AND (clan_a=? OR clan_b=?) AND round_no<?",(tid,mid,m['clan_a'],m['clan_a'],m['round_no'])).fetchone(): return 409,{"error":"clan_previous_round_incomplete"}
            if db.execute("SELECT 1 FROM clan_tournament_matches WHERE tournament_id=? AND match_id<>? AND status='pending' AND (clan_a=? OR clan_b=?) AND round_no<?",(tid,mid,m['clan_b'],m['clan_b'],m['round_no'])).fetchone(): return 409,{"error":"clan_previous_round_incomplete"}
            winner=m['clan_a'] if a>b else m['clan_b']
            try: db.execute("UPDATE clan_tournament_matches SET external_match_id=?,winner_clan=?,score_a=?,score_b=?,status='completed',played_at=? WHERE match_id=? AND status='pending'",(matchid,winner,a,b,played,mid))
            except sqlite3.IntegrityError: return 409,{"error":"result_conflict"}
            next_round=m['round_no']+1; next_slot=m['slot_no']//2
            nxt=db.execute("SELECT * FROM clan_tournament_matches WHERE tournament_id=? AND round_no=? AND slot_no=?",(tid,next_round,next_slot)).fetchone()
            if nxt:
                col='clan_a' if m['slot_no']%2==0 else 'clan_b'
                db.execute(f"UPDATE clan_tournament_matches SET {col}=? WHERE match_id=? AND {col} IS NULL",(winner,nxt['match_id']))
                nxt=db.execute("SELECT * FROM clan_tournament_matches WHERE match_id=?",(nxt['match_id'],)).fetchone()
                # A single populated side in a later round is waiting for the
                # other feeder match; it is not itself a bye. Only round-one
                # bracket pairings can be auto-resolved as byes at creation.
            remaining=db.execute("SELECT COUNT(*) FROM clan_tournament_matches WHERE tournament_id=? AND status='pending'",(tid,)).fetchone()[0]
            if remaining==0:
                final=db.execute("SELECT winner_clan FROM clan_tournament_matches WHERE tournament_id=? ORDER BY round_no DESC,slot_no ASC LIMIT 1",(tid,)).fetchone()
                if final and final['winner_clan']: db.execute("UPDATE clan_tournaments SET status='completed',completed_at=?,champion_clan=? WHERE tournament_id=?",(played,final['winner_clan'],tid))
        return 201,{"tournament_id":tid,"tournament_match_id":mid,"winner_clan":winner}
    def get_spectator_feed(self, tournament_id: str):
        """Return a privacy-safe public tournament view for spectator clients.

        This is a bracket/status feed, not a live gameplay stream. It deliberately
        excludes account IDs, player positions, private match-server metadata and
        authentication material.
        """
        if not isinstance(tournament_id, str) or not TOURNAMENT_RE.fullmatch(tournament_id):
            return 400, {"error": "invalid_tournament_id"}
        with self._db() as db:
            tournament = db.execute(
                "SELECT tournament_id,name,status,started_at,completed_at,champion_clan "
                "FROM clan_tournaments WHERE tournament_id=?", (tournament_id,)
            ).fetchone()
            if tournament is None:
                return 404, {"error": "tournament_not_found"}
            rows = db.execute("""
                SELECT m.match_id,m.round_no,m.slot_no,m.status,m.score_a,m.score_b,m.played_at,
                       a.name AS clan_a_name,a.tag AS clan_a_tag,
                       b.name AS clan_b_name,b.tag AS clan_b_tag,
                       w.name AS winner_name,w.tag AS winner_tag
                FROM clan_tournament_matches m
                LEFT JOIN clans a ON a.clan_id=m.clan_a
                LEFT JOIN clans b ON b.clan_id=m.clan_b
                LEFT JOIN clans w ON w.clan_id=m.winner_clan
                WHERE m.tournament_id=? ORDER BY m.round_no,m.slot_no
            """, (tournament_id,)).fetchall()
            entries = db.execute("""
                SELECT c.name,c.tag,e.seed FROM clan_tournament_entries e
                JOIN clans c ON c.clan_id=e.clan_id
                WHERE e.tournament_id=? ORDER BY e.seed,c.tag
            """, (tournament_id,)).fetchall()
        matches = []
        wins = {r['tag']: 0 for r in entries}
        for row in rows:
            item = dict(row)
            if item['winner_tag']:
                wins[item['winner_tag']] = wins.get(item['winner_tag'], 0) + 1
            matches.append({
                "match_id": item['match_id'], "round": item['round_no'], "slot": item['slot_no'],
                "status": item['status'],
                "clan_a": ({"name": item['clan_a_name'], "tag": item['clan_a_tag']} if item['clan_a_tag'] else None),
                "clan_b": ({"name": item['clan_b_name'], "tag": item['clan_b_tag']} if item['clan_b_tag'] else None),
                "score_a": item['score_a'], "score_b": item['score_b'],
                "winner": ({"name": item['winner_name'], "tag": item['winner_tag']} if item['winner_tag'] else None),
                "played_at": item['played_at'],
            })
        leaderboard = sorted(
            ({"name": r['name'], "tag": r['tag'], "seed": r['seed'], "wins": wins.get(r['tag'], 0)} for r in entries),
            key=lambda x: (-x['wins'], x['seed'] if x['seed'] is not None else 9999, x['tag'])
        )
        upcoming = [m for m in matches if m['status'] == 'pending' and m['clan_a'] and m['clan_b']]
        completed = [m for m in matches if m['status'] == 'completed']
        tournament_data = dict(tournament)
        champion = None
        if tournament_data['champion_clan']:
            with self._db() as db:
                c = db.execute("SELECT name,tag FROM clans WHERE clan_id=?", (tournament_data['champion_clan'],)).fetchone()
            if c: champion = {"name": c['name'], "tag": c['tag']}
        tournament_data.pop('champion_clan', None)
        return 200, {
            "tournament": tournament_data, "matches": matches,
            "leaderboard": leaderboard,
            "upcoming_matches": upcoming,
            "completed_matches": completed,
            "final_spotlight": (completed[-1] if tournament_data['status'] == 'completed' and completed else None),
            "champion": champion,
            "feed_type": "public_bracket_status",
            "live_gameplay_stream": False,
        }
    def get_bracket(self,tournament_id:str):
        if not isinstance(tournament_id,str) or not TOURNAMENT_RE.fullmatch(tournament_id): return 400,{"error":"invalid_tournament_id"}
        with self._db() as db:
            t=db.execute("SELECT tournament_id,name,status,champion_clan,started_at,completed_at FROM clan_tournaments WHERE tournament_id=?",(tournament_id,)).fetchone()
            if not t:return 404,{"error":"tournament_not_found"}
            matches=db.execute("SELECT match_id,round_no,slot_no,clan_a,clan_b,winner_clan,score_a,score_b,status,played_at FROM clan_tournament_matches WHERE tournament_id=? ORDER BY round_no,slot_no",(tournament_id,)).fetchall()
        return 200,{"tournament":dict(t),"matches":[dict(x) for x in matches]}
