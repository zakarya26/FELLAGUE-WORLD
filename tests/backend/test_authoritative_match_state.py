import tempfile, unittest
from pathlib import Path
from backend.fleet.authoritative_match_state import AuthoritativeMatchState

class AuthoritativeMatchStateTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.now=1000.0
  self.store=AuthoritativeMatchState(Path(self.tmp.name)/'state.db',clock=lambda:self.now,reconnect_seconds=60)
  self.assertEqual(self.store.create_match('m1','global-zone',{'phase':'combat','players':[]})[0],201)
 def tearDown(self): self.tmp.cleanup()
 def player(self): return self.store.register_player('m1','p1','team-a','slot-1')
 def test_snapshot_revision(self):
  code,s=self.store.snapshot('m1'); self.assertEqual((code,s['revision']),(200,1))
 def test_client_cannot_commit_authoritative_state(self):
  self.assertEqual(self.store.commit_state('m1',1,{'health':0})[0],403)
 def test_server_commit_increments_revision(self):
  self.assertEqual(self.store.commit_state('m1',1,{'phase':'closing'},server_authorized=True),(200,{'match_id':'m1','revision':2}))
 def test_stale_revision_rejected(self):
  self.store.commit_state('m1',1,{'x':1},server_authorized=True)
  self.assertEqual(self.store.commit_state('m1',1,{'x':2},server_authorized=True)[0],409)
 def test_duplicate_match_rejected(self): self.assertEqual(self.store.create_match('m1','x',{})[0],409)
 def test_player_slot_cannot_be_duplicated(self):
  self.player(); self.assertEqual(self.store.register_player('m1','p2','team-a','slot-1')[0],409)
 def test_disconnect_requires_server_authority(self): self.player(); self.assertEqual(self.store.disconnect_player('m1','p1')[0],403)
 def test_reconnect_preserves_team_and_slot_and_rotates_token(self):
  p=self.player()[1]; self.store.disconnect_player('m1','p1',server_authorized=True)
  code,r=self.store.reconnect_player('m1','p1',p['reconnect_token'])
  self.assertEqual(code,200); self.assertEqual((r['team_id'],r['slot_id']),('team-a','slot-1')); self.assertNotEqual(r['reconnect_token'],p['reconnect_token'])
 def test_old_token_cannot_replay_after_rotation(self):
  p=self.player()[1]; self.store.disconnect_player('m1','p1',server_authorized=True); self.store.reconnect_player('m1','p1',p['reconnect_token']); self.store.disconnect_player('m1','p1',server_authorized=True)
  self.assertEqual(self.store.reconnect_player('m1','p1',p['reconnect_token'])[0],404)
 def test_expired_reconnect_rejected(self):
  p=self.player()[1]; self.store.disconnect_player('m1','p1',server_authorized=True); self.now+=61
  self.assertEqual(self.store.reconnect_player('m1','p1',p['reconnect_token'])[0],404)
 def test_finished_match_blocks_state_updates_and_reconnect(self):
  p=self.player()[1]; self.store.disconnect_player('m1','p1',server_authorized=True); self.store.finish_match('m1',server_authorized=True)
  self.assertEqual(self.store.commit_state('m1',1,{},server_authorized=True)[0],409)
  self.assertEqual(self.store.reconnect_player('m1','p1',p['reconnect_token'])[0],404)
 def test_state_size_limit(self): self.assertEqual(self.store.commit_state('m1',1,{'blob':'x'*300000},server_authorized=True)[0],413)
 def test_invalid_state_nan_rejected(self): self.assertEqual(self.store.commit_state('m1',1,{'n':float('nan')},server_authorized=True)[0],400)

if __name__=='__main__': unittest.main()
