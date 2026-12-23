import tempfile, unittest
from pathlib import Path
from backend.fleet.game_server_registry import GameServerRegistry

class Clock:
    def __init__(self): self.now=1000.0
    def __call__(self): return self.now
    def advance(self,n): self.now+=n

class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.clock=Clock()
        self.registry=GameServerRegistry(Path(self.tmp.name)/'registry.db',clock=self.clock,heartbeat_ttl=30)
    def tearDown(self): self.tmp.cleanup()
    def bootstrap(self):
        issued=self.registry.issue_bootstrap('match-01','north-africa')
        status,data=self.registry.register('match-01','north-africa',issued['bootstrap_token'],build='server-1.0')
        self.assertEqual(status,201); return data['server_secret']
    def test_one_time_bootstrap_and_secret_not_in_snapshot(self):
        issued=self.registry.issue_bootstrap('s1','zone-x')
        self.assertEqual(self.registry.register('s1','zone-x',issued['bootstrap_token'],build='b')[0],201)
        self.assertEqual(self.registry.register('s1','zone-x',issued['bootstrap_token'],build='b')[0],401)
        self.assertNotIn('server_secret',str(self.registry.snapshot()))
    def test_ready_heartbeat_makes_server_eligible(self):
        secret=self.bootstrap()
        code,_=self.registry.heartbeat('match-01',secret,state='ready',latency_ms=22,active_players=12,active_matches=1)
        self.assertEqual(code,200); self.assertEqual(self.registry.snapshot()['ready_count'],1)
    def test_bad_secret_rejected(self):
        self.bootstrap(); self.assertEqual(self.registry.heartbeat('match-01','z'*40,state='ready',latency_ms=1,active_players=0,active_matches=0)[0],401)
    def test_stale_heartbeat_removes_matchmaking_eligibility(self):
        secret=self.bootstrap(); self.registry.heartbeat('match-01',secret,state='ready',latency_ms=2,active_players=1,active_matches=1)
        self.clock.advance(31); snap=self.registry.snapshot()
        self.assertEqual(snap['servers'][0]['state'],'unhealthy'); self.assertEqual(snap['ready_count'],0)
    def test_invalid_metrics_rejected(self):
        secret=self.bootstrap(); self.assertEqual(self.registry.heartbeat('match-01',secret,state='ready',latency_ms=2,active_players=-1,active_matches=0)[0],400)
    def test_regions_are_dynamic(self):
        for sid,region in [('a','region-a'),('b','region-b'),('c','region-c')]:
            t=self.registry.issue_bootstrap(sid,region); self.assertEqual(self.registry.register(sid,region,t['bootstrap_token'],build='b')[0],201)
        self.assertEqual({s['region'] for s in self.registry.snapshot()['servers']},{'region-a','region-b','region-c'})

if __name__=='__main__': unittest.main()
