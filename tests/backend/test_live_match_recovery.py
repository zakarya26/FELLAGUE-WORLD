import tempfile
import unittest
from pathlib import Path
from backend.fleet.match_state_persistence import MatchStatePersistence
from backend.fleet.live_match_recovery import LiveMatchRecovery

class LiveMatchRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = MatchStatePersistence(Path(self.tmp.name) / 'state.db',
            capture_state=lambda ctx: {'players': [{'id': 'p1', 'hp': 55}], 'phase': 'combat'})
        self.store.capture_and_save('m-1', 'eu-old')
        self.received = {}
        self.recovery = LiveMatchRecovery(self.store,
            authorize_recovery=lambda req: True,
            allocate_replacement=lambda req: {'server_id': 'eu-new', 'region': 'eu-west'},
            restore_on_target=lambda state, ctx: self.received.update(state=state, ctx=ctx) or True)
    def tearDown(self): self.tmp.cleanup()
    def run_recovery(self):
        return self.recovery.recover(match_id='m-1', region='eu-west', source_server_id='eu-old', recovery_id='r-1')
    def test_same_region_recovery_restores_on_replacement(self):
        status, result = self.run_recovery()
        self.assertEqual(status, 200); self.assertTrue(result['recovered'])
        self.assertEqual(result['target_server_id'], 'eu-new')
        self.assertEqual(self.received['state']['players'][0]['hp'], 55)
        self.assertEqual(self.received['ctx']['target_server']['server_id'], 'eu-new')
    def test_cross_region_recovery_rejected(self):
        self.recovery.allocate_replacement = lambda req: {'server_id':'us-new','region':'us-east'}
        self.assertEqual(self.run_recovery()[0], 409)
    def test_authorization_required(self):
        self.recovery.authorize_recovery = lambda req: False
        self.assertEqual(self.run_recovery()[0], 403)
    def test_missing_adapters_retryable(self):
        self.recovery.restore_on_target = None
        status, result = self.run_recovery()
        self.assertEqual(status, 503); self.assertTrue(result['retryable'])
    def test_no_checkpoint_does_not_claim_recovery(self):
        status, result = self.recovery.recover(match_id='missing', region='eu-west', source_server_id='eu-old', recovery_id='r-2')
        self.assertEqual(status, 404); self.assertNotIn('recovered', result)
    def test_invalid_identity(self):
        self.assertEqual(self.recovery.recover(match_id='', region='eu-west', source_server_id='eu-old', recovery_id='r'), (400, {'error':'invalid_recovery_identity'}))
    def test_bad_allocation_rejected(self):
        self.recovery.allocate_replacement = lambda req: {'region':'eu-west'}
        self.assertEqual(self.run_recovery()[0], 502)
    def test_allocation_exception_retryable(self):
        self.recovery.allocate_replacement = lambda req: (_ for _ in ()).throw(RuntimeError())
        status, result = self.run_recovery()
        self.assertEqual(status, 503); self.assertTrue(result['retryable'])

if __name__ == '__main__': unittest.main()
