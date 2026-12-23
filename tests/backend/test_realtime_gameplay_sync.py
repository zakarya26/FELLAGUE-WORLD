import tempfile, unittest
from pathlib import Path
from backend.fleet.realtime_gameplay_sync import RealtimeGameplaySync

class RealtimeGameplaySyncTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.now=1000.0
  self.sync=RealtimeGameplaySync(Path(self.tmp.name)/'sync.db',clock=lambda:self.now,max_inputs_per_second=2)
 def tearDown(self): self.tmp.cleanup()
 def test_only_server_publishes_frames(self): self.assertEqual(self.sync.publish_frame('m',1,{},)[0],403)
 def test_publish_and_poll_ordered_frames(self):
  self.assertEqual(self.sync.publish_frame('m',1,{'players':[]},server_authorized=True)[0],201)
  self.sync.publish_frame('m',2,{'players':[1]},server_authorized=True)
  code,result=self.sync.poll_frames('m',0,1); self.assertEqual(code,200); self.assertEqual(result['next_tick'],1)
  self.assertEqual(self.sync.poll_frames('m',1)[1]['frames'][0]['tick'],2)
 def test_duplicate_tick_rejected(self):
  self.sync.publish_frame('m',1,{},server_authorized=True); self.assertEqual(self.sync.publish_frame('m',1,{},server_authorized=True)[0],409)
 def test_client_cannot_publish_authoritative_frame(self): self.assertEqual(self.sync.publish_frame('m',1,{'health':0})[0],403)
 def test_nan_frame_rejected(self): self.assertEqual(self.sync.publish_frame('m',1,{'x':float('nan')},server_authorized=True)[0],400)
 def test_frame_size_limit(self): self.assertEqual(self.sync.publish_frame('m',1,{'blob':'x'*200000},server_authorized=True)[0],413)
 def test_input_requires_player_auth(self): self.assertEqual(self.sync.submit_input('m','p',1,{'fire':True})[0],401)
 def test_valid_input_queued_and_server_consumes(self):
  self.assertEqual(self.sync.submit_input('m','p',1,{'move_x':0.5,'fire':True},authenticated_player=True)[0],202)
  self.assertEqual(self.sync.consume_inputs('m','p')[0],403)
  code,result=self.sync.consume_inputs('m','p',server_authorized=True); self.assertEqual(code,200); self.assertEqual(result['inputs'][0]['input']['fire'],True)
 def test_replay_input_rejected(self):
  self.sync.submit_input('m','p',1,{'jump':True},authenticated_player=True); self.assertEqual(self.sync.submit_input('m','p',1,{'jump':True},authenticated_player=True)[0],409)
 def test_unknown_client_authority_fields_rejected(self): self.assertEqual(self.sync.submit_input('m','p',1,{'health':100},authenticated_player=True)[0],400)
 def test_axis_range_checked(self): self.assertEqual(self.sync.submit_input('m','p',1,{'move_x':2},authenticated_player=True)[0],400)
 def test_button_type_checked(self): self.assertEqual(self.sync.submit_input('m','p',1,{'fire':1},authenticated_player=True)[0],400)
 def test_input_rate_limited(self):
  self.sync.submit_input('m','p',1,{'jump':True},authenticated_player=True); self.sync.submit_input('m','p',2,{'jump':True},authenticated_player=True)
  self.assertEqual(self.sync.submit_input('m','p',3,{'jump':True},authenticated_player=True)[0],429)
 def test_poll_limit_capped(self):
  for n in range(1,4): self.sync.publish_frame('m',n,{'n':n},server_authorized=True)
  self.assertEqual(len(self.sync.poll_frames('m',0,999)[1]['frames']),3)
 def test_invalid_cursor_rejected(self): self.assertEqual(self.sync.poll_frames('m',-1)[0],400)

if __name__=='__main__': unittest.main()
