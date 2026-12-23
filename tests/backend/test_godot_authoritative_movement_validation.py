import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class GodotAuthoritativeMovementValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session = (ROOT / "systems/network/network_session.gd").read_text()

    def test_non_finite_vectors_and_angles_are_rejected_before_arithmetic(self):
        guard = "if not _is_finite_vector3(position) or not is_finite(yaw) or not is_finite(pitch)"
        self.assertIn(guard, self.session)
        self.assertLess(self.session.index(guard), self.session.index("var displacement := target - old_position"))

    def test_world_envelope_is_validated_for_every_sample(self):
        self.assertIn("const MAX_STATE_COORDINATE := 10000.0", self.session)
        self.assertIn("absf(position.x) > MAX_STATE_COORDINATE", self.session)
        self.assertIn("position.y < -100.0 or position.y > 2000.0", self.session)

    def test_server_enforces_packet_rate_ceiling(self):
        self.assertIn("const MIN_STATE_PACKET_INTERVAL := 1.0 / 120.0", self.session)
        self.assertIn("_last_state_packet_time.get(sender, -1.0)", self.session)
        self.assertIn("now - previous_packet_time < MIN_STATE_PACKET_INTERVAL", self.session)

    def test_rejected_samples_are_counted_without_trusting_client_state(self):
        self.assertIn("var _rejected_state_packet_count: int = 0", self.session)
        self.assertGreaterEqual(self.session.count("_rejected_state_packet_count += 1"), 4)

    def test_packet_rate_state_is_cleared_on_disconnect_and_session_reset(self):
        self.assertIn("_last_state_packet_time.erase(peer_id)", self.session)
        self.assertIn("_last_state_packet_time.clear()", self.session)

    def test_server_still_owns_alive_and_accepted_movement(self):
        self.assertIn('state["alive"] = bool(authoritative_combat.get("alive", true))', self.session)
        self.assertIn('state["position"] = target', self.session)
        self.assertIn('state["last_input_sequence"] = maxi(int(state.get("last_input_sequence", 0)), input_sequence)', self.session)


if __name__ == "__main__":
    unittest.main()
