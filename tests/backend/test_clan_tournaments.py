import importlib.util, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).parents[2]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
clans=load('clans_for_tournaments',ROOT/'backend/fleet/clan_service.py')
tournaments=load('clan_tournaments',ROOT/'backend/fleet/clan_tournaments.py')
class ClanTournamentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.db=Path(self.tmp.name)/'game.sqlite3'; self.secret=b'T'*32
        self.clans=clans.ClanService(self.db); self.svc=tournaments.ClanTournamentService(self.db,self.secret)
        self.leaders=[]; self.clan_ids=[]
        for i in range(5):
            leader=f'leader_account_{i:02d}'; self.leaders.append(leader)
            self.clan_ids.append(self.clans.create_clan(leader,f'Global Clan {i}',f'G{i:02d}',100+i)[1]['clan_id'])
    def tearDown(self): self.tmp.cleanup()
    def create_and_register(self,n=2):
        tid=self.svc.create_tournament('organizer_001','World Cup',100)[1]['tournament_id']
        for i in range(n): self.assertEqual(self.svc.register_clan(self.leaders[i],tid,self.clan_ids[i])[0],201)
        return tid
    def test_registration_requires_leader(self):
        tid=self.svc.create_tournament('organizer_001','World Cup')[1]['tournament_id']
        self.assertEqual(self.svc.register_clan('member_account_01',tid,self.clan_ids[0])[0],403)
    def test_duplicate_registration_rejected(self):
        tid=self.create_and_register(2); self.assertEqual(self.svc.register_clan(self.leaders[0],tid,self.clan_ids[0])[0],409)
    def test_creator_only_starts_tournament(self):
        tid=self.create_and_register(2); self.assertEqual(self.svc.start_tournament('other_account_01',tid)[0],403)
    def test_requires_two_entrants(self):
        tid=self.create_and_register(1); self.assertEqual(self.svc.start_tournament('organizer_001',tid)[0],409)
    def test_two_clan_final_and_champion(self):
        tid=self.create_and_register(2); self.assertEqual(self.svc.start_tournament('organizer_001',tid,200)[0],200)
        bracket=self.svc.get_bracket(tid)[1]; match=bracket['matches'][0]
        p={'match_id':'worldmatch_0001','tournament_match_id':match['match_id'],'tournament_id':tid,'clan_a_score':4,'clan_b_score':2,'played_at':300}
        sig=tournaments.sign_tournament_result(p,self.secret)
        self.assertEqual(self.svc.record_match_result(p,sig)[0],201)
        self.assertEqual(self.svc.record_match_result(p,sig)[1]['error'],'tournament_not_active')
        final=self.svc.get_bracket(tid)[1]['tournament']
        self.assertEqual(final['status'],'completed'); self.assertEqual(final['champion_clan'],match['clan_a'])
    def test_three_entrant_bye_advances_seed(self):
        tid=self.create_and_register(3); self.svc.start_tournament('organizer_001',tid,200)
        matches=self.svc.get_bracket(tid)[1]['matches']; first=[m for m in matches if m['round_no']==1]
        bye=next(m for m in first if m['status']=='bye'); pending=next(m for m in first if m['status']=='pending')
        self.assertTrue(bye['winner_clan'])
        p={'match_id':'worldmatch_0002','tournament_match_id':pending['match_id'],'tournament_id':tid,'clan_a_score':1,'clan_b_score':3,'played_at':300}
        self.assertEqual(self.svc.record_match_result(p,tournaments.sign_tournament_result(p,self.secret))[0],201)
        final=[m for m in self.svc.get_bracket(tid)[1]['matches'] if m['round_no']==2][0]
        self.assertEqual({final['clan_a'],final['clan_b']},{bye['winner_clan'],pending['clan_b']})
    def test_invalid_signature_rejected(self):
        tid=self.create_and_register(2); self.svc.start_tournament('organizer_001',tid)
        m=self.svc.get_bracket(tid)[1]['matches'][0]
        p={'match_id':'worldmatch_0003','tournament_match_id':m['match_id'],'tournament_id':tid,'clan_a_score':1,'clan_b_score':0,'played_at':1}
        self.assertEqual(self.svc.record_match_result(p,'0'*64)[0],403)
    def test_ties_rejected_for_elimination(self):
        tid=self.create_and_register(2); self.svc.start_tournament('organizer_001',tid)
        m=self.svc.get_bracket(tid)[1]['matches'][0]
        p={'match_id':'worldmatch_0004','tournament_match_id':m['match_id'],'tournament_id':tid,'clan_a_score':2,'clan_b_score':2,'played_at':1}
        self.assertEqual(self.svc.record_match_result(p,tournaments.sign_tournament_result(p,self.secret))[1]['error'],'tournament_matches_cannot_end_in_draw')
    def test_external_match_replay_across_bracket_is_rejected(self):
        tid=self.create_and_register(4); self.svc.start_tournament('organizer_001',tid)
        matches=[m for m in self.svc.get_bracket(tid)[1]['matches'] if m['round_no']==1]
        for i,m in enumerate(matches):
            p={'match_id':f'worldmatch_{i:04d}','tournament_match_id':m['match_id'],'tournament_id':tid,'clan_a_score':2,'clan_b_score':1,'played_at':10+i}
            self.assertEqual(self.svc.record_match_result(p,tournaments.sign_tournament_result(p,self.secret))[0],201)
        final=[m for m in self.svc.get_bracket(tid)[1]['matches'] if m['round_no']==2][0]
        p={'match_id':'worldmatch_0000','tournament_match_id':final['match_id'],'tournament_id':tid,'clan_a_score':2,'clan_b_score':1,'played_at':20}
        self.assertEqual(self.svc.record_match_result(p,tournaments.sign_tournament_result(p,self.secret))[1]['error'],'duplicate_external_match_result')
    def test_bracket_lookup_missing_tournament(self):
        self.assertEqual(self.svc.get_bracket('tourney_'+'a'*24)[0],404)
    def test_short_secret_rejected(self):
        with self.assertRaises(ValueError): tournaments.ClanTournamentService(self.db,b'short')
if __name__=='__main__': unittest.main()
