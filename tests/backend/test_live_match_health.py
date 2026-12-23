import tempfile, unittest
from pathlib import Path
from backend.fleet.live_match_health import LiveMatchHealthMonitor

class LiveMatchHealthTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.now=[1000.0]
  self.m=LiveMatchHealthMonitor(Path(self.tmp.name)/'health.db',clock=lambda:self.now[0],heartbeat_timeout_seconds=20)
 def tearDown(self): self.tmp.cleanup()
 def beat(self,**kw):
  d=dict(server_id='srv-1',region='region-x',latency_ms=40,cpu_percent=20,memory_percent=30,active_matches=2,active_players=40,sample_id='sample-1'); d.update(kw); return self.m.heartbeat(**d)
 def test_healthy_heartbeat(self):
  s,r=self.beat(); self.assertEqual(s,202); self.assertEqual(r['status'],'healthy'); self.assertEqual(self.m.snapshot()[0]['status'],'healthy')
 def test_latency_degraded_opens_incident(self):
  _,r=self.beat(latency_ms=220); self.assertEqual(r['status'],'degraded'); self.assertEqual(len(self.m.open_incidents()),1)
 def test_cpu_overload(self):
  _,r=self.beat(cpu_percent=96); self.assertEqual(r['status'],'overloaded')
 def test_stale_server_detected(self):
  self.beat(); self.now[0]+=21; self.assertEqual(self.m.snapshot()[0]['status'],'stale')
 def test_healthy_heartbeat_resolves_incident(self):
  self.beat(latency_ms=220); self.now[0]+=1; self.beat(sample_id='sample-2'); self.assertEqual(self.m.open_incidents(),[])
 def test_incident_is_stable_while_degraded(self):
  _,a=self.beat(latency_ms=220); self.now[0]+=1; _,b=self.beat(latency_ms=240,sample_id='sample-2'); self.assertEqual(a['incident_id'],b['incident_id'])
 def test_bad_metrics_rejected(self):
  self.assertEqual(self.beat(cpu_percent=101)[0],400)
 def test_bad_identity_rejected(self):
  self.assertEqual(self.beat(server_id='')[0],400)
 def test_persists_across_instances(self):
  self.beat(); other=LiveMatchHealthMonitor(Path(self.tmp.name)/'health.db',clock=lambda:self.now[0]); self.assertEqual(len(other.snapshot()),1)
 def test_multiple_regions_are_dynamic(self):
  self.beat(); self.now[0]+=1; self.beat(server_id='srv-2',region='region-y',sample_id='sample-2'); self.assertEqual({x['region'] for x in self.m.snapshot()},{'region-x','region-y'})
if __name__=='__main__': unittest.main()
