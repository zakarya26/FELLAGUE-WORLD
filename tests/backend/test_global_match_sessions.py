import tempfile
import unittest
from pathlib import Path

from backend.fleet.global_match_sessions import GlobalMatchSessions


class GlobalMatchSessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.now = 1000.0
        self.credentials_calls = []
        def refresh(session):
            self.credentials_calls.append(session["match_id"])
            return {"join_token": "fresh-short-lived-token", "host": "match.example", "port": 29000}
        self.path = Path(self.temp.name) / "sessions.sqlite3"
        self.sessions = GlobalMatchSessions(self.path, clock=lambda: self.now,
                                            lease_seconds=60,
                                            refresh_join_credentials=refresh)

    def tearDown(self):
        self.temp.cleanup()

    def create(self, allocation=None):
        return self.sessions.create("global-subject-1", allocation or {
            "match_id": "match_123", "region": "asia_pacific", "host": "match.example",
            "port": 29000, "join_token": "must-not-be-persisted"})

    def test_create_returns_opaque_reconnect_token_and_metadata(self):
        status, result = self.create()
        self.assertEqual(status, 201)
        self.assertEqual(result["match_id"], "match_123")
        self.assertGreaterEqual(len(result["reconnect_token"]), 32)

    def test_reconnect_uses_same_match_and_fresh_join_token(self):
        _, created = self.create()
        status, result = self.sessions.reconnect(created["reconnect_token"])
        self.assertEqual(status, 200)
        self.assertEqual(result["match_id"], "match_123")
        self.assertTrue(result["reconnected"])
        self.assertEqual(result["join_token"], "fresh-short-lived-token")

    def test_successful_reconnect_rotates_token_and_invalidates_old_token(self):
        _, created = self.create()
        status, result = self.sessions.reconnect(created["reconnect_token"])
        self.assertEqual(status, 200)
        rotated = result["reconnect_token"]
        self.assertNotEqual(rotated, created["reconnect_token"])
        self.assertEqual(self.sessions.heartbeat(created["reconnect_token"])[0], 404)
        self.assertEqual(self.sessions.reconnect(rotated)[0], 200)

    def test_failed_credential_refresh_does_not_consume_reconnect_token(self):
        _, created = self.create()
        self.sessions.refresh_join_credentials = lambda _: (_ for _ in ()).throw(RuntimeError())
        self.assertEqual(self.sessions.reconnect(created["reconnect_token"])[0], 503)
        self.sessions.refresh_join_credentials = lambda _: {"join_token": "recovered-token"}
        self.assertEqual(self.sessions.reconnect(created["reconnect_token"])[0], 200)

    def test_concurrent_replay_cannot_claim_same_reconnect_token_twice(self):
        _, created = self.create()
        first_status, first = self.sessions.reconnect(created["reconnect_token"])
        self.assertEqual(first_status, 200)
        second_status, second = self.sessions.reconnect(created["reconnect_token"])
        self.assertEqual(second_status, 404)
        self.assertNotIn("join_token", second)

    def test_reconnect_token_is_not_stored_in_plaintext(self):
        _, created = self.create()
        raw = self.path.read_bytes()
        self.assertNotIn(created["reconnect_token"].encode(), raw)

    def test_join_token_is_not_persisted(self):
        self.create()
        raw = self.path.read_bytes()
        self.assertNotIn(b"must-not-be-persisted", raw)

    def test_session_survives_service_object_restart(self):
        _, created = self.create()
        restarted = GlobalMatchSessions(self.path, clock=lambda: self.now,
                                        lease_seconds=60,
                                        refresh_join_credentials=lambda _: {"join_token": "new-token"})
        self.assertEqual(restarted.reconnect(created["reconnect_token"])[0], 200)

    def test_heartbeat_extends_lease(self):
        _, created = self.create()
        self.now += 50
        status, result = self.sessions.heartbeat(created["reconnect_token"])
        self.assertEqual(status, 200)
        self.assertEqual(result["expires_in_seconds"], 60)
        self.now += 20
        self.assertEqual(self.sessions.reconnect(created["reconnect_token"])[0], 200)

    def test_expired_lease_is_rejected(self):
        _, created = self.create()
        self.now += 61
        self.assertEqual(self.sessions.reconnect(created["reconnect_token"])[0], 404)

    def test_release_invalidates_token(self):
        _, created = self.create()
        self.assertEqual(self.sessions.release(created["reconnect_token"])[0], 200)
        self.assertEqual(self.sessions.heartbeat(created["reconnect_token"])[0], 404)

    def test_new_session_supersedes_old_player_session(self):
        _, first = self.create()
        _, second = self.create({"match_id": "match_456", "region": "europe"})
        self.assertEqual(self.sessions.reconnect(first["reconnect_token"])[0], 404)
        self.assertEqual(self.sessions.reconnect(second["reconnect_token"])[0], 200)

    def test_missing_rejoin_adapter_fails_closed(self):
        _, created = self.create()
        no_adapter = GlobalMatchSessions(self.path, clock=lambda: self.now)
        status, result = no_adapter.reconnect(created["reconnect_token"])
        self.assertEqual(status, 503)
        self.assertEqual(result["error"], "rejoin_credentials_unavailable")

    def test_invalid_allocation_rejected(self):
        self.assertEqual(self.sessions.create("global-subject-1", {"region": "europe"})[0], 400)

    def test_invalid_subject_rejected(self):
        self.assertEqual(self.sessions.create("", {"match_id": "m", "region": "europe"})[0], 400)

    def test_refresh_failure_is_retryable(self):
        _, created = self.create()
        self.sessions.refresh_join_credentials = lambda _: (_ for _ in ()).throw(RuntimeError())
        status, result = self.sessions.reconnect(created["reconnect_token"])
        self.assertEqual(status, 503)
        self.assertTrue(result["retryable"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
