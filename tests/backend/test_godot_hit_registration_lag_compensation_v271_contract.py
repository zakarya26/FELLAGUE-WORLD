import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class GodotHitRegistrationLagCompensationV271ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session = (ROOT / "systems/network/network_session.gd").read_text()
        cls.history = cls.session[cls.session.index("func _historical_player_state"):cls.session.index("func _process_server_rtt_probes")]
        cls.shot = cls.session[cls.session.index("func _rpc_request_shot"):cls.session.index("func _finalize_player_elimination")]

    def test_history_is_bounded_by_maximum_edge_gap(self):
        self.assertIn("HISTORY_MAX_EDGE_GAP_SECONDS := 0.075", self.session)
        self.assertIn('return {"valid": false, "reason": "older_than_history"}', self.history)

    def test_stale_latest_history_is_rejected(self):
        self.assertIn("HISTORY_MAX_LATEST_AGE_SECONDS := 0.20", self.session)
        self.assertIn('return {"valid": false, "reason": "history_stale"}', self.history)

    def test_empty_history_is_not_treated_as_valid_rewind(self):
        self.assertIn('if history.is_empty():\n\t\treturn {"valid": false}', self.history)

    def test_history_interpolates_position_between_samples(self):
        self.assertIn("Vector3(older.get(\"position\", Vector3.ZERO)).lerp(Vector3(newer.get(\"position\", Vector3.ZERO)), weight)", self.history)

    def test_history_interpolates_yaw_using_shortest_angle(self):
        self.assertIn("lerp_angle(float(older.get(\"yaw\", 0.0)), float(newer.get(\"yaw\", 0.0)), weight)", self.history)

    def test_history_interpolates_pitch(self):
        self.assertIn("lerpf(float(older.get(\"pitch\", 0.0)), float(newer.get(\"pitch\", 0.0)), weight)", self.history)

    def test_history_returns_validity_and_sample_time(self):
        self.assertIn('"valid": true', self.history)
        self.assertIn('"sample_time": wanted_time', self.history)

    def test_shooter_missing_history_uses_current_authoritative_pose(self):
        self.assertIn('historical_shooter = {"valid": true, "position": shooter.get("position", Vector3.ZERO)', self.shot)

    def test_target_without_valid_history_is_not_hit_tested(self):
        self.assertIn('if not bool(historical_target.get("valid", false)):', self.shot)
        self.assertIn('\t\t\tcontinue', self.shot)

    def test_target_history_unavailability_is_counted(self):
        self.assertGreaterEqual(self.shot.count('_combat_network_metrics["history_unavailable_rejected"]'), 2)

    def test_rewind_uses_server_measured_rtt_only(self):
        self.assertIn('_peer_rtt_ms.get(sender, -1.0)', self.shot)
        self.assertIn('measured_rtt_ms / 2000.0', self.shot)
        self.assertNotIn('client_timestamp', self.shot)

    def test_history_metrics_are_reset_per_match(self):
        self.assertIn('"history_unavailable_rejected": 0, "rewind_evaluations": 0', self.session)


if __name__ == "__main__":
    unittest.main()
