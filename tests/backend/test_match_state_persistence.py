import sqlite3
import tempfile
import unittest
from pathlib import Path

from backend.fleet.match_state_persistence import MatchStatePersistence


class MatchStatePersistenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'state.sqlite3'
        self.now = [1000.0]
        self.manager = MatchStatePersistence(self.path, clock=lambda: self.now[0], retention_seconds=120)

    def tearDown(self):
        self.tmp.cleanup()

    def save(self, state=None):
        return self.manager.save_checkpoint('match-A', 'server-EU-1', state or {'players': [{'id': 'p1', 'hp': 80}], 'phase': 'combat'})

    def test_save_and_restore_with_adapter(self):
        self.save()
        received = {}
        manager = MatchStatePersistence(self.path, clock=lambda: self.now[0], restore_state=lambda state, ctx: received.update(state=state, ctx=ctx) or True)
        status, result = manager.restore_latest('match-A', 'server-EU-1')
        self.assertEqual(status, 200)
        self.assertTrue(result['restored'])
        self.assertEqual(received['state']['phase'], 'combat')

    def test_identity_binding(self):
        self.save()
        self.assertEqual(self.manager.restore_latest('match-B', 'server-EU-1')[0], 404)
        self.assertEqual(self.manager.restore_latest('match-A', 'server-US-1')[0], 404)

    def test_adapter_unavailable_is_retryable(self):
        self.save()
        status, result = self.manager.restore_latest('match-A', 'server-EU-1')
        self.assertEqual(status, 503)
        self.assertTrue(result['retryable'])

    def test_expired_checkpoint_rejected(self):
        self.save()
        self.now[0] += 121
        self.assertEqual(self.manager.restore_latest('match-A', 'server-EU-1')[0], 404)

    def test_integrity_corruption_rejected(self):
        self.save()
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE match_state_checkpoints SET payload_json='{}'")
        self.assertEqual(self.manager.restore_latest('match-A', 'server-EU-1')[0], 422)

    def test_schema_mismatch_rejected(self):
        self.save()
        with sqlite3.connect(self.path) as db:
            db.execute('UPDATE match_state_checkpoints SET schema_version=999')
        self.assertEqual(self.manager.restore_latest('match-A', 'server-EU-1')[0], 422)

    def test_latest_checkpoint_retains_previous_recovery_point(self):
        self.save({'round': 1})
        self.now[0] += 1
        self.save({'round': 2})
        rows = sqlite3.connect(self.path).execute('SELECT status FROM match_state_checkpoints ORDER BY created_at').fetchall()
        self.assertEqual([r[0] for r in rows], ['retained', 'active'])

    def test_capture_adapter_and_save(self):
        manager = MatchStatePersistence(self.path, clock=lambda: self.now[0], capture_state=lambda ctx: {'server': ctx['server_id']})
        self.assertEqual(manager.capture_and_save('match-A', 'server-EU-1')[0], 201)

    def test_capture_adapter_missing(self):
        self.assertEqual(self.manager.capture_and_save('match-A', 'server-EU-1')[0], 503)

    def test_capture_adapter_failure(self):
        manager = MatchStatePersistence(self.path, capture_state=lambda ctx: (_ for _ in ()).throw(RuntimeError()))
        self.assertEqual(manager.capture_and_save('match-A', 'server-EU-1')[0], 503)

    def test_invalid_state_and_identity(self):
        self.assertEqual(self.manager.save_checkpoint('', 'server-EU-1', {})[0], 400)
        self.assertEqual(self.manager.save_checkpoint('match-A', 'server-EU-1', object())[0], 400)

    def test_non_json_and_oversized_state(self):
        self.assertEqual(self.manager.save_checkpoint('match-A', 'server-EU-1', {'x': float('nan')})[0], 400)
        self.assertEqual(self.manager.save_checkpoint('match-A', 'server-EU-1', {'x': 'a' * (8 * 1024 * 1024)})[0], 413)

    def test_restore_adapter_rejection(self):
        self.save()
        manager = MatchStatePersistence(self.path, clock=lambda: self.now[0], restore_state=lambda state, ctx: False)
        self.assertEqual(manager.restore_latest('match-A', 'server-EU-1')[0], 409)

    def test_prune_expired_and_pruned_history(self):
        self.save({'round': 1})
        self.now[0] += 1
        self.save({'round': 2})
        self.assertEqual(self.manager.prune(), 0)
        self.now[0] += 121
        self.assertEqual(self.manager.prune(), 2)


    def test_generation_increments_and_health_reports_history(self):
        first = self.save({'round': 1})[1]
        self.now[0] += 1
        second = self.save({'round': 2})[1]
        self.assertEqual((first['generation'], second['generation']), (1, 2))
        status, health = self.manager.health('match-A', 'server-EU-1')
        self.assertEqual(status, 200)
        self.assertEqual(health['retained_checkpoint_count'], 2)
        self.assertEqual(health['latest_generation'], 2)

    def test_idempotency_key_returns_existing_checkpoint(self):
        first_status, first = self.manager.save_checkpoint('match-A', 'server-EU-1', {'round': 1}, idempotency_key='tick-100')
        second_status, second = self.manager.save_checkpoint('match-A', 'server-EU-1', {'round': 999}, idempotency_key='tick-100')
        self.assertEqual(first_status, 201)
        self.assertEqual(second_status, 200)
        self.assertEqual(first['checkpoint_id'], second['checkpoint_id'])
        self.assertTrue(second['idempotent_replay'])

    def test_corrupt_latest_falls_back_to_previous_valid_checkpoint(self):
        older = self.save({'round': 1})[1]
        self.now[0] += 1
        newer = self.save({'round': 2})[1]
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE match_state_checkpoints SET payload_json='{}' WHERE checkpoint_id=?", (newer['checkpoint_id'],))
        received = {}
        manager = MatchStatePersistence(self.path, clock=lambda: self.now[0], restore_state=lambda state, ctx: received.update(state) or True)
        status, result = manager.restore_latest('match-A', 'server-EU-1')
        self.assertEqual(status, 200)
        self.assertTrue(result['used_fallback'])
        self.assertEqual(result['checkpoint_id'], older['checkpoint_id'])
        self.assertEqual(received['round'], 1)

    def test_history_is_bounded(self):
        manager = MatchStatePersistence(self.path, clock=lambda: self.now[0], retained_checkpoints=2)
        for number in range(4):
            manager.save_checkpoint('match-A', 'server-EU-1', {'round': number})
            self.now[0] += 1
        with sqlite3.connect(self.path) as db:
            rows = db.execute("SELECT status FROM match_state_checkpoints ORDER BY generation").fetchall()
        self.assertEqual([row[0] for row in rows], ['pruned', 'pruned', 'retained', 'active'])

    def test_invalid_idempotency_key_rejected(self):
        self.assertEqual(self.manager.save_checkpoint('match-A', 'server-EU-1', {}, idempotency_key='')[0], 400)

    def test_old_database_schema_is_migrated(self):
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE legacy_marker(value TEXT)")
        self.manager.save_checkpoint('match-A', 'server-EU-1', {'ok': True})
        with sqlite3.connect(self.path) as db:
            columns = {row[1] for row in db.execute('PRAGMA table_info(match_state_checkpoints)')}
        self.assertIn('generation', columns)
        self.assertIn('idempotency_key', columns)

if __name__ == '__main__':
    unittest.main()
