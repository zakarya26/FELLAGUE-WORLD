import importlib.util, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).parents[2]
spec=importlib.util.spec_from_file_location('spectator_replay',ROOT/'backend/fleet/spectator_replay.py')
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
class SpectatorReplayTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.secret=b'R'*32
  self.svc=mod.SpectatorReplayService(Path(self.tmp.name)/'replay.sqlite',self.secret,30)
  self.mid='globalmatch_0001'; self.assertEqual(self.svc.register_match(self.mid,100)[0],201)
 def tearDown(self): self.tmp.cleanup()
 def batch(self,seq,stamp,events=None):
  p={'match_id':self.mid,'sequence':seq,'captured_at':stamp,'events':events or [{'type':'score','value':seq}]}
  return p,mod.sign_match_payload(p,self.secret)
 def test_register_duplicate_rejected(self): self.assertEqual(self.svc.register_match(self.mid)[0],409)
 def test_feed_is_delayed(self):
  p,s=self.batch(0,120); self.assertEqual(self.svc.ingest_batch(p,s)[0],201)
  self.assertEqual(self.svc.get_spectator_feed(self.mid,now=149)[1]['batches'],[])
  self.assertEqual(len(self.svc.get_spectator_feed(self.mid,now=150)[1]['batches']),1)
 def test_bad_signature_rejected(self):
  p,_=self.batch(0,120); self.assertEqual(self.svc.ingest_batch(p,'0'*64)[0],403)
 def test_duplicate_sequence_rejected(self):
  p,s=self.batch(0,120); self.svc.ingest_batch(p,s); self.assertEqual(self.svc.ingest_batch(p,s)[0],409)
 def test_sequence_gap_rejected(self):
  p,s=self.batch(1,120); self.assertEqual(self.svc.ingest_batch(p,s)[1]['error'],'sequence_gap')
 def test_oversized_batch_rejected(self):
  p,s=self.batch(0,120,[{'blob':'x'*50000}]); self.assertEqual(self.svc.ingest_batch(p,s)[0],413)
 def test_invalid_event_rejected(self):
  p,s=self.batch(0,120,['not-object']); self.assertEqual(self.svc.ingest_batch(p,s)[0],400)
 def test_replay_hidden_until_completion(self):
  self.assertEqual(self.svc.get_replay(self.mid)[1]['error'],'replay_not_available_until_match_completion')
 def test_finalize_requires_valid_head(self):
  p={'match_id':self.mid,'completed_at':130,'final_sequence':-1,'final_hash':'0'*64}
  sig=mod.sign_match_payload(p,self.secret)
  self.assertEqual(self.svc.finalize_match(p,sig)[0],200)
 def test_completed_replay_available_and_verifiable(self):
  p,s=self.batch(0,120); self.svc.ingest_batch(p,s)
  f={'match_id':self.mid,'completed_at':160,'final_sequence':0,'final_hash':self.svc.get_spectator_feed(self.mid,now=160)[1]['batches'][0]['hash']}
  self.assertEqual(self.svc.finalize_match(f,mod.sign_match_payload(f,self.secret))[0],200)
  self.assertEqual(len(self.svc.get_replay(self.mid)[1]['batches']),1)
  self.assertEqual(self.svc.verify_replay_chain(self.mid),(True,'ok'))
 def test_cannot_ingest_after_finalize(self):
  f={'match_id':self.mid,'completed_at':130,'final_sequence':-1,'final_hash':'0'*64}
  self.svc.finalize_match(f,mod.sign_match_payload(f,self.secret)); p,s=self.batch(0,140)
  self.assertEqual(self.svc.ingest_batch(p,s)[1]['error'],'match_not_live')
 def test_wrong_final_hash_rejected(self):
  p,s=self.batch(0,120); self.svc.ingest_batch(p,s)
  f={'match_id':self.mid,'completed_at':130,'final_sequence':0,'final_hash':'f'*64}
  self.assertEqual(self.svc.finalize_match(f,mod.sign_match_payload(f,self.secret))[1]['error'],'replay_finalization_mismatch')
 def test_bad_secret_rejected(self):
  with self.assertRaises(ValueError): mod.SpectatorReplayService(Path(self.tmp.name)/'bad.sqlite',b'short')
if __name__=='__main__': unittest.main()
