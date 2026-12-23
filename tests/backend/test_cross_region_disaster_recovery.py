import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from backend.fleet.cross_region_disaster_recovery import CrossRegionDisasterRecovery


class CrossRegionDisasterRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.service = CrossRegionDisasterRecovery(Path(self.tmp.name) / 'recovery.db', clock=lambda: 1000)
        self.payload = {'phase': 'combat', 'players': [{'id': 'p1', 'hp': 75}]}
        encoded = json.dumps(self.payload, sort_keys=True, separators=(',', ':'))
        self.envelope = {'format_version': 1, 'checkpoint_id': 'cp-1', 'match_id': 'match-1',
                         'source_region': 'region-eu', 'source_server_id': 'server-eu-1',
                         'schema_version': 1, 'generation': 4, 'expires_at': 2000,
                         'payload': self.payload,
                         'payload_sha256': hashlib.sha256(encoded.encode()).hexdigest()}
        self.fence = lambda *_: {'granted': True, 'token': 'fence-44'}
        self.restore_calls = []
        self.restore = lambda state, ctx: self.restore_calls.append((state, ctx)) or True

    def tearDown(self): self.tmp.cleanup()

    def run_recovery(self, candidates=None, fence=None, restore=None):
        return self.service.recover('match-1', 'region-us', 'server-us-1',
            lambda _: [self.envelope] if candidates is None else candidates,
            fence or self.fence, restore or self.restore)

    def test_recovers_latest_valid_cross_region_checkpoint(self):
        status, result = self.run_recovery()
        self.assertEqual(status, 200)
        self.assertTrue(result['recovered'])
        self.assertEqual(self.restore_calls[0][0]['phase'], 'combat')
        self.assertEqual(self.restore_calls[0][1]['source_region'], 'region-eu')

    def test_rejects_same_region_replica(self):
        item = dict(self.envelope, source_region='region-us')
        self.assertEqual(self.run_recovery([item])[0], 422)

    def test_rejects_wrong_match_identity(self):
        item = dict(self.envelope, match_id='other-match')
        self.assertEqual(self.run_recovery([item])[0], 422)

    def test_rejects_expired_replica(self):
        item = dict(self.envelope, expires_at=999)
        self.assertEqual(self.run_recovery([item])[0], 422)

    def test_rejects_corrupt_payload_digest(self):
        item = dict(self.envelope, payload_sha256='0' * 64)
        self.assertEqual(self.run_recovery([item])[0], 422)

    def test_rejects_unsupported_schema(self):
        item = dict(self.envelope, schema_version=999)
        self.assertEqual(self.run_recovery([item])[0], 422)

    def test_fencing_must_be_granted(self):
        status, result = self.run_recovery(fence=lambda *_: {'granted': False})
        self.assertEqual(status, 409)
        self.assertEqual(result['error'], 'recovery_fencing_not_granted')
        self.assertEqual(self.restore_calls, [])

    def test_restore_failure_is_retryable(self):
        status, result = self.run_recovery(restore=lambda *_: False)
        self.assertEqual(status, 503)
        self.assertTrue(result['retryable'])

    def test_failed_restore_can_retry_same_fenced_checkpoint(self):
        status, _ = self.run_recovery(restore=lambda *_: False)
        self.assertEqual(status, 503)
        status, result = self.run_recovery()
        self.assertEqual(status, 200)
        self.assertFalse(result['idempotent_replay'])
        self.assertEqual(len(self.restore_calls), 1)

    def test_newest_generation_selected(self):
        newer = dict(self.envelope, checkpoint_id='cp-5', generation=5)
        status, result = self.run_recovery([self.envelope, newer])
        self.assertEqual(status, 200)
        self.assertEqual(result['checkpoint_id'], 'cp-5')

    def test_duplicate_same_fenced_recovery_is_idempotent(self):
        self.assertEqual(self.run_recovery()[0], 200)
        status, result = self.run_recovery()
        self.assertEqual(status, 200)
        self.assertTrue(result['idempotent_replay'])
        self.assertEqual(len(self.restore_calls), 1)

    def test_stale_generation_cannot_replace_recovery(self):
        self.run_recovery()
        older = dict(self.envelope, checkpoint_id='cp-old', generation=3)
        status, result = self.run_recovery([older], fence=lambda *_: {'granted': True, 'token': 'fence-45'})
        self.assertEqual(status, 409)
        self.assertEqual(result['error'], 'stale_or_conflicting_recovery_generation')

    def test_discovery_failure_is_retryable(self):
        status, result = self.service.recover('match-1', 'region-us', 'server-us-1',
            lambda _: (_ for _ in ()).throw(TimeoutError()), self.fence, self.restore)
        self.assertEqual(status, 503)
        self.assertTrue(result['retryable'])

if __name__ == '__main__': unittest.main()
