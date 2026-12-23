import importlib.util
import tempfile
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).parents[2]
for name, path in (("fellague_identity", ROOT / "backend/auth/global_identity.py"),
                   ("fellague_route", ROOT / "backend/fleet/global_route_policy.py")):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[name] = module
    spec.loader.exec_module(module)

# Load gateway after route module is registered; make package imports work from repo root.
import sys
sys.path.insert(0, str(ROOT))
from backend.auth.global_identity import GlobalIdentityDirectory
from backend.fleet.global_play_gateway import GlobalPlayGateway
from backend.fleet.global_match_sessions import GlobalMatchSessions


class GlobalPlayGatewayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.clock_value = 1000.0
        self.directory = GlobalIdentityDirectory(Path(self.temp.name) / "global.db", b"global-gateway-test-secret-32-bytes-minimum")
        status, identity = self.directory.register_identity(str(uuid.uuid4()), "GlobalPlayer", "home")
        self.assertEqual(status, 201)
        self.subject = identity["global_subject"]
        _, ticket = self.directory.issue_ticket(self.subject)
        self.ticket = ticket["federation_ticket"]
        self.catalog = {"regions": [
            {"id": "near", "enabled": True, "configured": True, "available_for_new_matches": True, "health": "healthy", "active_matches": 1, "max_instances": 10},
            {"id": "far", "enabled": True, "configured": True, "available_for_new_matches": True, "health": "healthy", "active_matches": 2, "max_instances": 10},
            {"id": "offline", "enabled": True, "configured": False, "available_for_new_matches": False, "health": "open", "active_matches": 0, "max_instances": 0},
        ]}
        self.calls = []
        def admit(identity, request_id):
            self.calls.append((identity["global_subject"], request_id))
            return 200, {"match_id": "match_12345678", "join_token": "short-lived-join-token", "host": "game.example", "port": 29000}
        self.gateway = GlobalPlayGateway(self.directory, lambda: self.catalog, {"near": admit, "far": admit}, clock=lambda: self.clock_value)

    def tearDown(self):
        self.temp.cleanup()

    def play(self, **kwargs):
        return self.gateway.play(self.ticket, {"near": 24.0, "far": 110.0}, sample_timestamp=self.clock_value, **kwargs)

    def test_one_tap_routes_to_lowest_latency_eligible_region(self):
        status, result = self.play()
        self.assertEqual(status, 200)
        self.assertEqual(result["selected_region"], "near")
        self.assertFalse(result["player_server_choice_required"])
        self.assertEqual(len(self.calls), 1)

    def test_player_cannot_override_region_or_server_endpoint(self):
        status, result = self.gateway.play(self.ticket, {"near": 24.0, "far": 110.0, "attacker": 1}, sample_timestamp=1000)
        self.assertEqual(status, 200)
        self.assertEqual(result["selected_region"], "near")
        self.assertNotIn("attacker", result)

    def test_missing_ticket_rejected(self):
        self.assertEqual(self.gateway.play("", {"near": 20}, sample_timestamp=1000)[0], 401)

    def test_invalid_ticket_rejected(self):
        self.assertEqual(self.gateway.play("invalid", {"near": 20}, sample_timestamp=1000)[0], 401)

    def test_stale_measurements_rejected(self):
        self.assertEqual(self.gateway.play(self.ticket, {"near": 20}, sample_timestamp=1)[1]["error"], "stale_region_measurements")

    def test_future_measurements_rejected(self):
        self.assertEqual(self.gateway.play(self.ticket, {"near": 20}, sample_timestamp=2000)[0], 400)

    def test_no_measurements_fail_closed(self):
        self.assertEqual(self.gateway.play(self.ticket, {}, sample_timestamp=1000)[0], 503)

    def test_no_eligible_region_does_not_prompt_player_to_choose(self):
        self.catalog["regions"] = []
        status, result = self.play()
        self.assertEqual(status, 503)
        self.assertFalse(result["player_server_choice_required"])

    def test_missing_regional_adapter_fails_closed(self):
        self.gateway.regional_admitters = {}
        status, result = self.play()
        self.assertEqual(status, 503)
        self.assertEqual(result["error"], "regional_admission_not_configured")

    def test_region_admission_failure_is_reported_without_fake_success(self):
        self.gateway.regional_admitters["near"] = lambda identity, rid: (503, {"error": "capacity"})
        status, result = self.play()
        self.assertEqual(status, 503)
        self.assertEqual(result["error"], "match_admission_failed")

    def test_request_id_validation(self):
        status, result = self.play(request_id="bad")
        self.assertEqual(status, 400)
        self.assertEqual(result["error"], "invalid_request_id")

    def test_valid_request_id_forwarded_to_regional_adapter(self):
        rid = "request_123456789"
        status, result = self.play(request_id=rid)
        self.assertEqual(status, 200)
        self.assertEqual(self.calls[0][1], rid)
        self.assertEqual(result["request_id"], rid)

    def test_secrets_and_ranked_candidates_not_exposed(self):
        status, result = self.play()
        self.assertEqual(status, 200)
        self.assertNotIn("access_token", result)
        self.assertNotIn("federation_ticket", result)
        self.assertNotIn("ranked_candidates", result)

    def test_revoked_global_identity_rejected(self):
        self.directory.set_active(self.subject, False)
        self.assertEqual(self.play()[0], 401)

    def test_unavailable_catalog_returns_retryable_error(self):
        self.gateway.region_catalog = lambda: (_ for _ in ()).throw(RuntimeError("offline"))
        status, result = self.play()
        self.assertEqual(status, 503)
        self.assertTrue(result["retryable"])

    def test_successful_admission_registers_durable_reconnect_session(self):
        sessions = GlobalMatchSessions(Path(self.temp.name) / "sessions.sqlite3",
                                       clock=lambda: self.clock_value,
                                       refresh_join_credentials=lambda _: {"join_token": "fresh-rejoin-token", "host": "game.example", "port": 29000})
        gateway = GlobalPlayGateway(self.directory, lambda: self.catalog,
                                    {"near": lambda identity, rid: (200, {"match_id": "match_12345678", "region": "near", "join_token": "initial-token", "host": "game.example", "port": 29000})},
                                    clock=lambda: self.clock_value, match_sessions=sessions)
        status, result = gateway.play(self.ticket, {"near": 20}, sample_timestamp=self.clock_value)
        self.assertEqual(status, 200)
        self.assertTrue(result["reconnect_available"])
        self.assertTrue(result["reconnect_token"])
        re_status, rejoin = sessions.reconnect(result["reconnect_token"])
        self.assertEqual(re_status, 200)
        self.assertEqual(rejoin["join_token"], "fresh-rejoin-token")

    def test_session_registration_failure_does_not_claim_reconnect(self):
        class BrokenSessions:
            def create(self, *_):
                return 503, {"error": "storage_unavailable"}
        gateway = GlobalPlayGateway(self.directory, lambda: self.catalog,
                                    {"near": lambda identity, rid: (200, {"match_id": "match_12345678", "region": "near", "join_token": "initial-token"})},
                                    clock=lambda: self.clock_value, match_sessions=BrokenSessions())
        status, result = gateway.play(self.ticket, {"near": 20}, sample_timestamp=self.clock_value)
        self.assertEqual(status, 200)
        self.assertFalse(result["reconnect_available"])
        self.assertNotIn("reconnect_token", result)


if __name__ == "__main__":
    unittest.main(verbosity=2)
