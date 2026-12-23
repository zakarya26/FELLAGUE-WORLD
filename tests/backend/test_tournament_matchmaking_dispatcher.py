import tempfile
import unittest
from pathlib import Path
from backend.fleet.clan_service import ClanService
from backend.fleet.clan_tournaments import ClanTournamentService
from backend.fleet.tournament_matchmaking import TournamentMatchmakingDispatcher

class FakeFleet:
    def __init__(self, status=201):
        self.status=status; self.calls=[]
        self.regional_admitters={'zone-a':self.admit}
    def region_catalog(self):
        return {'regions':[{'id':'zone-a','enabled':True,'available_for_new_matches':True,
                            'connection_quality':'good','active_matches':0}]}
    def admit(self, identity, request_id):
        self.calls.append((identity,request_id))
        if self.status != 201: return self.status, {'error':'capacity_unavailable'}
        return 201, {'match_id':'server_match_123','server_secret':'private','internal_host':'10.0.0.1'}

class TournamentDispatcherTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); root=Path(self.tmp.name); db=root/'game.db'
        self.clans=ClanService(db); self.tournaments=ClanTournamentService(db,b'K'*32)
        ids=[]
        for i in range(2):
            leader=f'leader_account_{i:02d}'
            ids.append(self.clans.create_clan(leader,f'Clan {i}',f'C{i}',10+i)[1]['clan_id'])
        self.tid=self.tournaments.create_tournament('organizer_01','World Cup')[1]['tournament_id']
        for i,cid in enumerate(ids): self.tournaments.register_clan(f'leader_account_{i:02d}',self.tid,cid)
        self.tournaments.start_tournament('organizer_01',self.tid)
        self.fleet=FakeFleet()
        self.dispatcher=TournamentMatchmakingDispatcher(self.tournaments,self.fleet,root/'dispatch.db',clock=lambda:1234)
    def tearDown(self): self.tmp.cleanup()
    def test_dispatches_pending_pairing_without_player_region_choice(self):
        status,data=self.dispatcher.dispatch_pending(self.tid)
        self.assertEqual(status,200); self.assertEqual(data['queued'],1)
        self.assertFalse(data['player_server_choice_required'])
        identity,rid=self.fleet.calls[0]
        self.assertEqual(identity['mode'],'tournament'); self.assertEqual(len(rid),40)
        self.assertNotIn('server_secret',data['matches'][0])
    def test_repeat_dispatch_is_idempotent(self):
        self.dispatcher.dispatch_pending(self.tid); self.dispatcher.dispatch_pending(self.tid)
        self.assertEqual(len(self.fleet.calls),1)
        self.assertTrue(self.dispatcher.dispatch_pending(self.tid)[1]['matches'][0]['duplicate'])
    def test_capacity_failure_is_retryable_not_success(self):
        self.fleet.status=503
        status,data=self.dispatcher.dispatch_pending(self.tid)
        self.assertEqual(status,200); self.assertEqual(data['queued'],0); self.assertEqual(data['retryable'],1)
        self.assertEqual(self.dispatcher.get_dispatch_status(self.tid)[1]['dispatches'][0]['status'],'retryable')
    def test_invalid_and_missing_tournament(self):
        self.assertEqual(self.dispatcher.dispatch_pending('bad')[0],400)
        self.assertEqual(self.dispatcher.dispatch_pending('tourney_'+'f'*24)[0],404)
    def test_status_read_model(self):
        self.dispatcher.dispatch_pending(self.tid)
        code,data=self.dispatcher.get_dispatch_status(self.tid)
        self.assertEqual(code,200); self.assertEqual(data['dispatches'][0]['region'],'zone-a')

if __name__=='__main__': unittest.main()
