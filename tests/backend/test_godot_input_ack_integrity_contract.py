import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SESSION = (ROOT / "systems/network/network_session.gd").read_text(encoding="utf-8")


class InputAcknowledgementIntegrityTests(unittest.TestCase):
    def test_future_acknowledgements_are_rejected(self):
        self.assertIn("if acknowledged > _local_input_sequence:", SESSION)
        self.assertIn("_invalid_input_ack_count += 1", SESSION)

    def test_acknowledgements_remain_monotonic(self):
        self.assertIn("elif acknowledged > _last_acknowledged_input_sequence:", SESSION)
        self.assertIn("_last_acknowledged_input_sequence = acknowledged", SESSION)

    def test_missing_rolled_history_uses_authoritative_baseline(self):
        self.assertIn("var acknowledged_prediction: Vector3 = local_state.position", SESSION)
        self.assertIn("if not prediction_found:", SESSION)
        self.assertIn("_prediction_history_miss_count += 1", SESSION)

    def test_acknowledged_history_is_retired_only_after_validation(self):
        future_guard = SESSION.index("if acknowledged > _local_input_sequence:")
        retirement = SESSION.index("while not _local_prediction_history.is_empty() and int(_local_prediction_history[0].get(\"sequence\", 0)) <= acknowledged:")
        self.assertLess(future_guard, retirement)

    def test_diagnostics_reset_for_new_session(self):
        self.assertIn("_invalid_input_ack_count = 0", SESSION)
        self.assertIn("_prediction_history_miss_count = 0", SESSION)


if __name__ == "__main__":
    unittest.main()
