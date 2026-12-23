import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from backend.fleet.match_state_persistence import MatchStatePersistence
from backend.fleet.match_checkpoint_replication import MatchCheckpointReplication


class MatchCheckpointReplicationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'match.db'
        self.store = MatchStatePersistence(self.path)
        self.replication = MatchCheckpointReplication(self.path)
        self.saved = self.store.save_checkpoint('match-1', 'server-a', {'phase': 'combat', 'players': ['p1']})[1]

    def tearDown(self): self.tmp.cleanup()

    def enqueue(self):
        return self.replication.enqueue_checkpoint(self.saved['checkpoint_id'], 'replica-eu-2')

    def test_enqueue_creates_durable_outbox_item(self):
        status, result = self.enqueue()
        self.assertEqual(status, 202)
        self.assertEqual(result['status'], 'pending')
        health = self.replication.health('replica-eu-2')[1]
        self.assertEqual(health['pending'], 1)

    def test_missing_checkpoint_rejected(self):
        self.assertEqual(self.replication.enqueue_checkpoint('missing', 'replica-1')[0], 404)

    def test_corrupt_local_checkpoint_rejected(self):
        import sqlite3
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE match_state_checkpoints SET payload_json='{}' WHERE checkpoint_id=?", (self.saved['checkpoint_id'],))
        self.assertEqual(self.enqueue()[0], 422)

    def test_delivery_requires_matching_digest_ack(self):
        self.enqueue()
        received = {}
        def transport(replica, envelope, key):
            received.update(replica=replica, envelope=envelope, key=key)
            encoded = json.dumps(envelope, sort_keys=True, separators=(',', ':'))
            return {'stored': True, 'envelope_sha256': hashlib.sha256(encoded.encode()).hexdigest()}
        status, result = self.replication.deliver_pending('replica-eu-2', transport)
        self.assertEqual(status, 200)
        self.assertEqual(result['replicated'], 1)
        self.assertEqual(received['envelope']['payload']['phase'], 'combat')
        self.assertEqual(self.replication.health('replica-eu-2')[1]['replicated'], 1)

    def test_transport_failure_remains_retryable(self):
        self.enqueue()
        status, result = self.replication.deliver_pending('replica-eu-2', lambda *_: (_ for _ in ()).throw(TimeoutError('offline')))
        self.assertEqual(status, 200)
        self.assertEqual(result['retryable_failures'], 1)
        self.assertEqual(self.replication.health('replica-eu-2')[1]['retry'], 1)

    def test_invalid_ack_is_not_marked_replicated(self):
        self.enqueue()
        self.replication.deliver_pending('replica-eu-2', lambda *_: {'stored': True, 'envelope_sha256': 'wrong'})
        self.assertEqual(self.replication.health('replica-eu-2')[1]['retry'], 1)

    def test_duplicate_enqueue_is_idempotent(self):
        first = self.enqueue()[1]
        second = self.enqueue()[1]
        self.assertEqual(first['outbox_id'], second['outbox_id'])
        self.assertEqual(self.replication.health('replica-eu-2')[1]['pending'], 1)

    def test_delivery_does_not_repeat_successful_items(self):
        self.enqueue()
        def transport(replica, envelope, key):
            encoded = json.dumps(envelope, sort_keys=True, separators=(',', ':'))
            return {'stored': True, 'envelope_sha256': hashlib.sha256(encoded.encode()).hexdigest()}
        self.replication.deliver_pending('replica-eu-2', transport)
        result = self.replication.deliver_pending('replica-eu-2', transport)[1]
        self.assertEqual(result['attempted'], 0)

if __name__ == '__main__': unittest.main()
