import tempfile
import unittest
from pathlib import Path
from backend.fleet.game_server_registry import GameServerRegistry
from backend.fleet.global_matchmaking_fleet import GlobalMatchmakingFleet

class Clock:
    def __init__(self): self.now=1000.0
    def __call__(self): return self.now
    def advance(self,n): self.now+=n

class GlobalMatchmakingFleetTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.clock=Clock()
        self.registry=GameServerRegistry(Path(self.tmp.name)/'r.db',clock=self.clock,heartbeat_ttl=30)
        self.calls=[]
        def reserve(identity, server, request_id):
            self.calls.append((identity,server['server_id'],request_id))
            return 201, {
                'match_id':'match_12345678',
                'region':server['region'],
                'host':'127.0.0.1',
                'port':29000,
                'join_token':'short-lived',
                'server_secret':'never-leak',
            }
        self.fleet=GlobalMatchmakingFleet(self.registry,reserve,max_players_per_server=100,max_matches_per_server=5)
    def tearDown(self): self.tmp.cleanup()
    def add(self,sid,region,players=0,matches=0,latency=20,state='ready'):
        t=self.registry.issue_bootstrap(sid,region)
        code,data=self.registry.register(sid,region,t['bootstrap_token'],build='test-build')
        self.assertEqual(code,201)
        self.registry.heartbeat(sid,data['server_secret'],state=state,latency_ms=latency,active_players=players,active_matches=matches)
    def test_only_ready_registered_servers_appear_in_dynamic_catalog(self):
        self.add('s1','region-one'); self.add('s2','region-two',state='starting')
        self.assertEqual([r['id'] for r in self.fleet.region_catalog()['regions']],['region-one'])
    def test_region_admitter_reserves_on_least_loaded_server(self):
        self.add('busy','global-zone',players=80,matches=4,latency=15)
        self.add('free','global-zone',players=2,matches=0,latency=40)
        status,data=self.fleet.regional_admitters()['global-zone']({'global_subject':'p1'},'request_123456')
        self.assertEqual(status,201); self.assertEqual(self.calls[0][1],'free')
        self.assertNotIn('server_secret',data)
    def test_no_ready_server_fails_closed(self):
        self.add('s1','zone',state='starting')
        status,data=self.fleet._make_admitter('zone')({'global_subject':'p'},'request_123456')
        self.assertEqual(status,503); self.assertEqual(data['error'],'no_healthy_server_capacity')
    def test_reservation_failure_does_not_claim_success(self):
        self.add('s1','zone')
        self.fleet.reserve_match=lambda *args:(503,{'error':'full'})
        status,data=self.fleet._make_admitter('zone')({'global_subject':'p'},'request_123456')
        self.assertEqual(status,503); self.assertEqual(data['error'],'full')
    def test_malformed_successful_reservation_is_rejected(self):
        self.add('s1','zone')
        cases = (
            {'match_id':'match_12345678','region':'other','host':'127.0.0.1','port':29000},
            {'match_id':'match_12345678','region':'zone','host':'','port':29000},
            {'match_id':'match_12345678','region':'zone','host':'127.0.0.1','port':0},
            {'match_id':'match_12345678','region':'zone','host':'https://bad.example','port':29000},
        )
        for payload in cases:
            with self.subTest(payload=payload):
                self.fleet.reserve_match=lambda *args,payload=payload:(201,payload)
                status,data=self.fleet._make_admitter('zone')({'global_subject':'p'},'request_123456')
                self.assertEqual(status,502)
                self.assertTrue(data.get('invalid_reservation_response'))
    def test_stale_server_is_removed_from_candidates(self):
        self.add('s1','zone'); self.clock.advance(31)
        self.assertEqual(self.fleet.region_catalog()['regions'],[])
    def test_capacity_full_server_not_eligible(self):
        self.add('s1','zone',players=100)
        self.assertEqual(self.fleet.region_catalog()['regions'],[])
    def test_allows_arbitrary_region_names_without_fixed_region_list(self):
        for i in range(12): self.add(f's{i}',f'zone-{i}')
        self.assertEqual(len(self.fleet.region_catalog()['regions']),12)

if __name__=='__main__': unittest.main(verbosity=2)
