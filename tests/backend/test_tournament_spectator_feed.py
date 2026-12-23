import importlib.util, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).parents[2]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
clans=load('clans_for_spectator_feed',ROOT/'backend/fleet/clan_service.py')
tournaments=load('tournaments_for_spectator_feed',ROOT/'backend/fleet/clan_tournaments.py')
class TournamentSpectatorFeedTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); db=Path(self.tmp.name)/'game.sqlite3'
        self.clans=clans.ClanService(db); self.svc=tournaments.ClanTournamentService(db,b'Z'*32)
        self.ids=[]; self.leaders=[]
        for i in range(3):
            leader=f'leader_spectator_{i:02d}'; self.leaders.append(leader)
            self.ids.append(self.clans.create_clan(leader,f'Public Clan {i}',f'P{i:02d}',i)[1]['clan_id'])
    def tearDown(self): self.tmp.cleanup()
    def setup_tournament(self,n=2):
        tid=self.svc.create_tournament('organizer_001','Global Championship',10)[1]['tournament_id']
        for i in range(n): self.svc.register_clan(self.leaders[i],tid,self.ids[i])
        self.svc.start_tournament('organizer_001',tid,20)
        return tid
    def test_public_feed_contains_bracket_and_no_private_player_data(self):
        tid=self.setup_tournament(2); code,feed=self.svc.get_spectator_feed(tid)
        self.assertEqual(code,200); self.assertEqual(feed['feed_type'],'public_bracket_status')
        self.assertEqual(len(feed['upcoming_matches']),1)
        serialized=str(feed)
        self.assertNotIn('leader_spectator',serialized); self.assertNotIn('account_id',serialized)
        self.assertNotIn('position',serialized); self.assertFalse(feed['live_gameplay_stream'])
    def test_completed_final_has_champion_and_spotlight(self):
        tid=self.setup_tournament(2); match=self.svc.get_bracket(tid)[1]['matches'][0]
        payload={'match_id':'spectator_worldmatch_01','tournament_match_id':match['match_id'],'tournament_id':tid,'clan_a_score':3,'clan_b_score':1,'played_at':30}
        self.assertEqual(self.svc.record_match_result(payload,tournaments.sign_tournament_result(payload,b'Z'*32))[0],201)
        code,feed=self.svc.get_spectator_feed(tid)
        self.assertEqual(code,200); self.assertIsNotNone(feed['champion']); self.assertIsNotNone(feed['final_spotlight'])
        self.assertEqual(feed['tournament']['status'],'completed')
    def test_invalid_and_missing_ids(self):
        self.assertEqual(self.svc.get_spectator_feed('../bad')[0],400)
        self.assertEqual(self.svc.get_spectator_feed('tourney_'+'f'*24)[0],404)
if __name__=='__main__': unittest.main()
